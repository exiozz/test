"""Appels de sanction : bouton dans le message privé de sanction -> demande -> décision du staff."""
from __future__ import annotations

import logging
from datetime import timedelta

import discord
from discord.ext import commands
from sqlalchemy import delete, select

from .. import ui
from ..db import Appeal, ModCase, Punishment, utcnow
from ..utils.helpers import fmt_duration, trunc

log = logging.getLogger("osbot.appeals")
STATUS = {"pending": ("🕓 En attente", ui.WARN), "accepted": ("✅ Acceptée", ui.OK), "refused": ("❌ Refusée", ui.BAD)}


def can_decide(member: discord.Member) -> bool:
    p = member.guild_permissions
    return p.administrator or p.manage_guild or p.ban_members or p.moderate_members


def review_view(a: Appeal, case: ModCase | None, user: discord.abc.User | None, reviewer_id: int | None = None) -> discord.ui.LayoutView:
    label, color = STATUS[a.status]
    lines = [f"**Membre :** <@{a.user_id}> (`{a.user_id}`)", f"**Statut :** {label}"]
    if case:
        dur = f" • {fmt_duration(case.duration)}" if case.duration else ""
        lines += [f"**Sanction :** cas #{case.id} — {case.action}{dur}", f"**Modérateur :** <@{case.mod_id}>",
                  f"**Raison de la sanction :** {trunc(case.reason or 'Aucune', 300)}"]
    if a.status != "pending" and (reviewer_id or a.reviewer_id):
        lines.append(f"**Traité par :** <@{reviewer_id or a.reviewer_id}>")
    buttons = None
    if a.status == "pending":
        buttons = [ui.button("Accepter (lever la sanction)", f"apl:ok:{a.id}", discord.ButtonStyle.success, "✅"),
                   ui.button("Refuser", f"apl:no:{a.id}", discord.ButtonStyle.danger, "✖️")]
    return ui.card(f"⚖️ Appel #{a.id}", *lines, color=color, thumbnail=user.display_avatar.url if user else None,
                   items=[discord.ui.Separator(), discord.ui.TextDisplay(f"**Message du membre :**\n{trunc(a.text, 1500)}")],
                   buttons=buttons)


class AppealModal(discord.ui.Modal):
    def __init__(self, cog: "Appeals", guild_id: int, case_id: int):
        super().__init__(title="Faire appel", timeout=600)
        self.cog, self.guild_id, self.case_id = cog, guild_id, case_id
        self.text = discord.ui.TextInput(style=discord.TextStyle.paragraph, min_length=20, max_length=1500,
                                         placeholder="Explique pourquoi la sanction devrait être levée.")
        self.add_item(discord.ui.Label(text="Pourquoi lever la sanction ?", component=self.text))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        err = await self.cog.submit(interaction.user, self.guild_id, self.case_id, str(self.text.value))
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Ton appel a été transmis à l'équipe. Tu auras la réponse en message privé."))


class Appeals(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.routes["apl"] = self.on_component

    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        a = args[0]
        if a == "new":
            return await interaction.response.send_modal(AppealModal(self, int(args[1]), int(args[2])))
        if interaction.guild is None:
            return
        if not can_decide(interaction.user):
            return await ui.reply(interaction, ui.err("Réservé à l'équipe de modération."))
        await interaction.response.defer(ephemeral=True)
        err = await self.decide(interaction.guild, int(args[1]), a == "ok", interaction.user.id)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Acceptée." if a == "ok" else "Refusée."))

    # ------------------------------------------------------------ dépôt
    async def submit(self, user: discord.abc.User, guild_id: int, case_id: int, text: str) -> str | None:
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return "Serveur introuvable."
        cfg = (await self.bot.settings.get(guild_id))["appeals"]
        ch = guild.get_channel(cfg["channel"] or 0)
        if not cfg["enabled"] or not isinstance(ch, discord.TextChannel):
            return "Les appels ne sont pas ouverts sur ce serveur."
        async with self.bot.db.session() as s:
            case = await s.get(ModCase, case_id)
            if not case or case.guild_id != guild_id or case.user_id != user.id:
                return "Sanction introuvable."
            if case.action not in cfg["actions"]:
                return "Cette sanction ne peut pas faire l'objet d'un appel."
            if case.action == "warn" and not case.active:
                return "Cet avertissement a déjà été retiré."
            existing = await s.scalar(select(Appeal).where(Appeal.case_id == case_id))
            if existing:
                return "Un appel a déjà été déposé pour cette sanction."
            last = await s.scalar(select(Appeal).where(Appeal.guild_id == guild_id, Appeal.user_id == user.id,
                                                       Appeal.status == "refused").order_by(Appeal.id.desc()))
            if last and last.decided_at and utcnow() - last.decided_at < timedelta(days=cfg["cooldown_days"]):
                return f"Ton dernier appel a été refusé : tu pourras en refaire un {discord.utils.format_dt(last.decided_at + timedelta(days=cfg['cooldown_days']), 'R')}."
            a = Appeal(guild_id=guild_id, case_id=case_id, user_id=user.id, text=text.strip())
            s.add(a)
            await s.commit()
            await s.refresh(a)
        try:
            msg = await ch.send(view=review_view(a, case, user))
            if cfg["ping_role"]:
                await ch.send(content=f"<@&{cfg['ping_role']}>", allowed_mentions=discord.AllowedMentions(roles=[discord.Object(cfg['ping_role'])]),
                              delete_after=3)
        except discord.HTTPException as e:
            return f"Impossible de transmettre l'appel : {e.text}"
        async with self.bot.db.session() as s:
            row = await s.get(Appeal, a.id)
            row.review_channel_id, row.review_message_id = ch.id, msg.id
            await s.commit()
        return None

    # ------------------------------------------------------------ décision
    async def revert(self, guild: discord.Guild, case: ModCase, reviewer_id: int) -> str:
        """Lève la sanction correspondante. Retourne une phrase décrivant ce qui a été fait."""
        mod = self.bot.get_cog("Moderation")
        note = "Appel accepté"
        if case.action == "ban":
            try:
                await guild.unban(discord.Object(case.user_id), reason=f"Appel accepté (cas #{case.id})")
            except discord.NotFound:
                pass
            async with self.bot.db.session() as s:
                await s.execute(delete(Punishment).where(Punishment.guild_id == guild.id, Punishment.user_id == case.user_id))
                await s.commit()
            if mod:
                await mod.add_case(guild.id, case.user_id, reviewer_id, "unban", note)
            invite = ""
            ch = guild.system_channel or next((c for c in guild.text_channels if c.permissions_for(guild.me).create_instant_invite), None)
            if ch:
                try:
                    inv = await ch.create_invite(max_uses=1, max_age=7 * 86400, unique=True, reason="Appel accepté")
                    invite = f"\nTu peux revenir avec ce lien (valable 7 jours) : {inv.url}"
                except discord.HTTPException:
                    pass
            return "Membre débanni." + invite
        if case.action == "timeout":
            m = guild.get_member(case.user_id)
            if m:
                try:
                    await m.timeout(None, reason="Appel accepté")
                except discord.HTTPException:
                    pass
            if mod:
                await mod.add_case(guild.id, case.user_id, reviewer_id, "untimeout", note)
            return "Timeout retiré."
        if case.action == "warn":
            async with self.bot.db.session() as s:
                row = await s.get(ModCase, case.id)
                if row:
                    row.active = False
                    await s.commit()
            if mod:
                await mod.add_case(guild.id, case.user_id, reviewer_id, "unwarn", f"{note} (cas #{case.id})")
            return "Avertissement retiré."
        return "Expulsion annulée : le membre peut revenir."

    async def decide(self, guild: discord.Guild, appeal_id: int, accept: bool, reviewer_id: int) -> str | None:
        async with self.bot.db.session() as s:
            a = await s.get(Appeal, appeal_id)
            if not a or a.guild_id != guild.id:
                return "Appel introuvable."
            if a.status != "pending":
                return "Cet appel a déjà été traité."
            a.status, a.reviewer_id, a.decided_at = ("accepted" if accept else "refused"), reviewer_id, utcnow()
            await s.commit()
            case = await s.get(ModCase, a.case_id)
        detail = ""
        if accept and case:
            detail = await self.revert(guild, case, reviewer_id)
        user = guild.get_member(a.user_id) or await self.bot.fetch_user(a.user_id)
        try:
            await user.send(view=ui.card("⚖️ Appel accepté" if accept else "⚖️ Appel refusé",
                                         f"Ta demande d'appel sur **{guild.name}** a été **{'acceptée' if accept else 'refusée'}**.",
                                         detail if accept else "La décision est définitive pour cette sanction.",
                                         color=ui.OK if accept else ui.BAD))
        except (discord.HTTPException, AttributeError):
            pass
        ch = guild.get_channel(a.review_channel_id or 0)
        if ch and a.review_message_id:
            try:
                await ch.get_partial_message(a.review_message_id).edit(view=review_view(a, case, user, reviewer_id))
            except discord.HTTPException:
                pass
        await self.bot.send_log(guild, f"⚖️ Appel #{a.id} {'accepté' if accept else 'refusé'}", f"**Membre :** <@{a.user_id}>",
                                f"**Par :** <@{reviewer_id}>", detail, color=ui.OK if accept else ui.BAD, mod=True)
        return None


async def setup(bot):
    await bot.add_cog(Appeals(bot))
