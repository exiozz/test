"""Sanction appeals: button in the punishment DM -> request -> staff decision."""
from __future__ import annotations

import logging
from datetime import timedelta

import discord
from discord.ext import commands
from sqlalchemy import delete, select

from .. import ui
from ..db import Appeal, ModCase, Punishment, utcnow
from ..utils.checks import accept_error
from ..utils.helpers import fmt_duration, trunc

log = logging.getLogger("osbot.appeals")
STATUS = {"pending": ("🕓 Pending", ui.WARN), "accepted": ("✅ Accepted", ui.OK), "refused": ("❌ Refused", ui.BAD)}


def can_decide(member: discord.Member) -> bool:
    p = member.guild_permissions
    return p.administrator or p.manage_guild or p.ban_members or p.moderate_members


def review_view(a: Appeal, case: ModCase | None, user: discord.abc.User | None, reviewer_id: int | None = None) -> discord.ui.LayoutView:
    label, color = STATUS[a.status]
    lines = [f"**Member:** <@{a.user_id}> (`{a.user_id}`)", f"**Status:** {label}"]
    if case:
        dur = f" • {fmt_duration(case.duration)}" if case.duration else ""
        lines += [f"**Sanction:** case #{case.id} — {case.action}{dur}", f"**Moderator:** <@{case.mod_id}>",
                  f"**Sanction reason:** {trunc(case.reason or 'None', 300)}"]
    if a.status != "pending" and (reviewer_id or a.reviewer_id):
        lines.append(f"**Handled by:** <@{reviewer_id or a.reviewer_id}>")
    buttons = None
    if a.status == "pending":
        buttons = [ui.button("Accept (lift the sanction)", f"apl:ok:{a.id}", discord.ButtonStyle.success, "✅"),
                   ui.button("Refuse", f"apl:no:{a.id}", discord.ButtonStyle.danger, "✖️")]
    return ui.card(f"⚖️ Appeal #{a.id}", *lines, color=color, thumbnail=user.display_avatar.url if user else None,
                   items=[discord.ui.Separator(), discord.ui.TextDisplay(f"**Member message:**\n{trunc(a.text, 1500)}")],
                   buttons=buttons)


class AppealModal(discord.ui.Modal):
    def __init__(self, cog: "Appeals", guild_id: int, case_id: int):
        super().__init__(title="Appeal", timeout=600)
        self.cog, self.guild_id, self.case_id = cog, guild_id, case_id
        self.text = discord.ui.TextInput(style=discord.TextStyle.paragraph, min_length=20, max_length=1500,
                                         placeholder="Explain why the sanction should be lifted.")
        self.add_item(discord.ui.Label(text="Why should the sanction be lifted?", component=self.text))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        err = await self.cog.submit(interaction.user, self.guild_id, self.case_id, str(self.text.value))
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Your appeal has been sent to the team. You will get the answer by DM."))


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
            return await ui.reply(interaction, ui.err("Moderation team only."))
        await interaction.response.defer(ephemeral=True)
        err = await self.decide(interaction.guild, int(args[1]), a == "ok", interaction.user.id)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Accepted." if a == "ok" else "Refused."))

    # ------------------------------------------------------------ submission
    async def submit(self, user: discord.abc.User, guild_id: int, case_id: int, text: str) -> str | None:
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return "Server not found."
        cfg = (await self.bot.settings.get(guild_id))["appeals"]
        ch = guild.get_channel(cfg["channel"] or 0)
        if not cfg["enabled"] or not isinstance(ch, discord.TextChannel):
            return "Appeals are not open on this server."
        async with self.bot.db.session() as s:
            case = await s.get(ModCase, case_id)
            if not case or case.guild_id != guild_id or case.user_id != user.id:
                return "Sanction not found."
            if case.action not in cfg["actions"]:
                return "This sanction cannot be appealed."
            if case.action == "warn" and not case.active:
                return "This warning has already been removed."
            existing = await s.scalar(select(Appeal).where(Appeal.case_id == case_id))
            if existing:
                return "An appeal has already been filed for this sanction."
            last = await s.scalar(select(Appeal).where(Appeal.guild_id == guild_id, Appeal.user_id == user.id,
                                                       Appeal.status == "refused").order_by(Appeal.id.desc()))
            if last and last.decided_at and utcnow() - last.decided_at < timedelta(days=cfg["cooldown_days"]):
                return f"Your last appeal was refused: you can appeal again {discord.utils.format_dt(last.decided_at + timedelta(days=cfg['cooldown_days']), 'R')}."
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
            return f"Could not forward the appeal: {e.text}"
        async with self.bot.db.session() as s:
            row = await s.get(Appeal, a.id)
            row.review_channel_id, row.review_message_id = ch.id, msg.id
            await s.commit()
        return None

    # ------------------------------------------------------------ decision
    async def revert(self, guild: discord.Guild, case: ModCase, reviewer_id: int) -> str:
        """Lift the matching sanction. Returns a sentence describing what was done."""
        mod = self.bot.get_cog("Moderation")
        note = "Appeal accepted"
        if case.action == "ban":
            try:
                await guild.unban(discord.Object(case.user_id), reason=f"Appeal accepted (case #{case.id})")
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
                    inv = await ch.create_invite(max_uses=1, max_age=7 * 86400, unique=True, reason="Appeal accepted")
                    invite = f"\nYou can come back with this link (valid 7 days): {inv.url}"
                except discord.HTTPException:
                    pass
            return "Member unbanned." + invite
        if case.action == "timeout":
            m = guild.get_member(case.user_id)
            if m:
                try:
                    await m.timeout(None, reason="Appeal accepted")
                except discord.HTTPException:
                    pass
            if mod:
                await mod.add_case(guild.id, case.user_id, reviewer_id, "untimeout", note)
            return "Timeout removed."
        if case.action == "warn":
            async with self.bot.db.session() as s:
                row = await s.get(ModCase, case.id)
                if row:
                    row.active = False
                    await s.commit()
            if mod:
                await mod.add_case(guild.id, case.user_id, reviewer_id, "unwarn", f"{note} (case #{case.id})")
            return "Warning removed."
        return "Kick cancelled: the member can come back."

    async def decide(self, guild: discord.Guild, appeal_id: int, accept: bool, reviewer_id: int) -> str | None:
        if accept:
            err = accept_error(guild, reviewer_id, (await self.bot.settings.get(guild.id))["appeals"].get("accept_role"), "an appeal")
            if err:
                return err
        async with self.bot.db.session() as s:
            a = await s.get(Appeal, appeal_id)
            if not a or a.guild_id != guild.id:
                return "Appeal not found."
            if a.status != "pending":
                return "This appeal has already been handled."
            a.status, a.reviewer_id, a.decided_at = ("accepted" if accept else "refused"), reviewer_id, utcnow()
            await s.commit()
            case = await s.get(ModCase, a.case_id)
        detail = ""
        if accept and case:
            detail = await self.revert(guild, case, reviewer_id)
        user = guild.get_member(a.user_id) or await self.bot.fetch_user(a.user_id)
        try:
            await user.send(view=ui.card("⚖️ Appeal accepted" if accept else "⚖️ Appeal refused",
                                         f"Your appeal on **{guild.name}** was **{'accepted' if accept else 'refused'}**.",
                                         detail if accept else "The decision is final for this sanction.",
                                         color=ui.OK if accept else ui.BAD))
        except (discord.HTTPException, AttributeError):
            pass
        ch = guild.get_channel(a.review_channel_id or 0)
        if ch and a.review_message_id:
            try:
                await ch.get_partial_message(a.review_message_id).edit(view=review_view(a, case, user, reviewer_id))
            except discord.HTTPException:
                pass
        await self.bot.send_log(guild, f"⚖️ Appeal #{a.id} {'accepted' if accept else 'refused'}", f"**Member:** <@{a.user_id}>",
                                f"**By:** <@{reviewer_id}>", detail, color=ui.OK if accept else ui.BAD, mod=True)
        return None


async def setup(bot):
    await bot.add_cog(Appeals(bot))
