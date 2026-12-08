from __future__ import annotations

import logging
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete, func, select

from .. import ui
from ..db import ModCase, Punishment, utcnow
from ..utils.checks import hierarchy_error
from ..utils.helpers import fmt_duration, parse_duration, trunc, ts

log = logging.getLogger("osbot.mod")

ICONS = {"warn": "⚠️", "kick": "👢", "ban": "🔨", "timeout": "🔇", "unban": "🕊️", "untimeout": "🔊", "unwarn": "🧽"}


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.expire_loop.start()

    def cog_unload(self):
        self.expire_loop.cancel()

    # ------------------------------------------------------------ outils
    async def add_case(self, guild_id, user_id, mod_id, action, reason="", duration=None, active=False) -> ModCase:
        async with self.bot.db.session() as s:
            case = ModCase(guild_id=guild_id, user_id=user_id, mod_id=mod_id, action=action,
                           reason=reason or "", duration=duration, active=active)
            s.add(case)
            await s.commit()
            await s.refresh(case)
        return case

    async def announce(self, guild: discord.Guild, case: ModCase, target) -> None:
        dur = f"\n**Durée :** {fmt_duration(case.duration)}" if case.duration else ""
        await self.bot.send_log(
            guild, f"{ICONS.get(case.action, '🛡️')} {case.action.capitalize()} • cas #{case.id}",
            f"**Membre :** {getattr(target, 'mention', target)} (`{case.user_id}`)",
            f"**Modérateur :** <@{case.mod_id}>{dur}", f"**Raison :** {trunc(case.reason or 'Aucune', 800)}",
            color=ui.WARN, mod=True)

    async def dm(self, guild, user, action: str, reason: str, duration: int | None = None, case_id: int | None = None) -> None:
        settings = await self.bot.settings.get(guild.id)
        if not settings["moderation"]["dm_users"]:
            return
        dur = f"\n**Durée :** {fmt_duration(duration)}" if duration else ""
        ap = settings["appeals"]
        buttons = None
        if case_id and ap["enabled"] and ap["dm_button"] and action in ap["actions"]:
            buttons = [ui.button("Faire appel", f"apl:new:{guild.id}:{case_id}", discord.ButtonStyle.primary, "⚖️")]
        try:
            await user.send(view=ui.card(f"{ICONS.get(action, '🛡️')} Sanction sur {guild.name}",
                                         f"**Action :** {action}{dur}", f"**Raison :** {trunc(reason or 'Aucune', 800)}",
                                         "*Tu penses que c'est une erreur ? Tu peux faire appel ci-dessous.*" if buttons else "",
                                         color=ui.WARN, buttons=buttons))
        except (discord.Forbidden, discord.HTTPException):
            pass

    async def drop_case(self, case: ModCase) -> None:
        """Supprime un cas créé à l'avance quand la sanction a finalement échoué."""
        async with self.bot.db.session() as s:
            await s.execute(delete(ModCase).where(ModCase.id == case.id))
            await s.commit()

    async def active_warns(self, guild_id: int, user_id: int) -> int:
        async with self.bot.db.session() as s:
            return await s.scalar(select(func.count()).select_from(ModCase).where(
                ModCase.guild_id == guild_id, ModCase.user_id == user_id,
                ModCase.action == "warn", ModCase.active.is_(True))) or 0

    async def punish(self, member: discord.Member, action: str, reason: str, seconds: int = 0, mod_id: int | None = None) -> ModCase | None:
        """Sanction réutilisable (sécurité, warns automatiques)."""
        guild = member.guild
        mod_id = mod_id or self.bot.user.id
        case = None
        try:
            if action == "timeout":
                seconds = min(seconds or 600, 28 * 86400)
                await member.timeout(timedelta(seconds=seconds), reason=reason)
                case = await self.add_case(guild.id, member.id, mod_id, action, reason, seconds or None)
                await self.dm(guild, member, "timeout", reason, seconds, case.id)
            elif action in ("kick", "ban"):
                case = await self.add_case(guild.id, member.id, mod_id, action, reason, seconds or None)
                await self.dm(guild, member, action, reason, seconds or None, case.id)
                try:
                    if action == "kick":
                        await member.kick(reason=reason)
                    else:
                        await member.ban(reason=reason, delete_message_days=0)
                        if seconds:
                            await self.schedule_unban(guild.id, member.id, seconds)
                except discord.HTTPException:
                    await self.drop_case(case)
                    raise
            else:
                return None
        except discord.HTTPException as e:
            log.warning("Sanction %s impossible sur %s : %s", action, member, e)
            return None
        await self.announce(guild, case, member)
        return case

    async def schedule_unban(self, guild_id: int, user_id: int, seconds: int) -> None:
        async with self.bot.db.session() as s:
            await s.execute(delete(Punishment).where(Punishment.guild_id == guild_id, Punishment.user_id == user_id,
                                                     Punishment.kind == "ban"))
            s.add(Punishment(guild_id=guild_id, user_id=user_id, kind="ban", expires_at=utcnow() + timedelta(seconds=seconds)))
            await s.commit()

    @tasks.loop(seconds=30)
    async def expire_loop(self):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(Punishment).where(Punishment.expires_at <= utcnow()))).all()
            for p in rows:
                guild = self.bot.get_guild(p.guild_id)
                if guild and p.kind == "ban":
                    try:
                        await guild.unban(discord.Object(p.user_id), reason="Ban temporaire terminé")
                        case = await self.add_case(p.guild_id, p.user_id, self.bot.user.id, "unban", "Ban temporaire terminé")
                        await self.announce(guild, case, f"<@{p.user_id}>")
                    except discord.HTTPException:
                        pass
                await s.delete(p)
            await s.commit()

    @expire_loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    async def auto_escalate(self, guild: discord.Guild, member: discord.Member) -> str | None:
        rules = sorted((await self.bot.settings.get(guild.id))["moderation"]["warn_actions"], key=lambda r: r["warns"])
        n = await self.active_warns(guild.id, member.id)
        match = [r for r in rules if r["warns"] == n]
        if not match:
            return None
        r = match[0]
        await self.punish(member, r["action"], f"Sanction automatique : {n} avertissements", r.get("duration") or 0)
        return f"{r['action']} automatique ({n} warns)"

    # ------------------------------------------------------------ commandes
    @app_commands.command(name="warn", description="Avertit un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(membre="Le membre à avertir", raison="Pourquoi ?")
    async def warn(self, interaction: discord.Interaction, membre: discord.Member, raison: str):
        if (e := hierarchy_error(interaction.user, membre)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        case = await self.add_case(interaction.guild_id, membre.id, interaction.user.id, "warn", raison, active=True)
        await self.dm(interaction.guild, membre, "warn", raison, case_id=case.id)
        await self.announce(interaction.guild, case, membre)
        extra = await self.auto_escalate(interaction.guild, membre)
        n = await self.active_warns(interaction.guild_id, membre.id)
        await ui.reply(interaction, ui.ok(f"{membre.mention} averti (cas #{case.id}) — **{n}** avertissement(s) actif(s)."
                                          + (f"\n➜ {extra}" if extra else "")))

    @app_commands.command(name="warns", description="Liste l'historique de modération d'un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def warns(self, interaction: discord.Interaction, membre: discord.User):
        async with self.bot.db.session() as s:
            cases = (await s.scalars(select(ModCase).where(ModCase.guild_id == interaction.guild_id,
                                                           ModCase.user_id == membre.id)
                                     .order_by(ModCase.id.desc()).limit(15))).all()
        if not cases:
            return await ui.reply(interaction, ui.card(f"Historique de {membre}", "Aucune sanction. 🌙", color=ui.OK))
        lines = [f"`#{c.id}` {ICONS.get(c.action, '🛡️')} **{c.action}**{' (actif)' if c.active else ''} • "
                 f"{ts(c.created_at, 'd')} • "
                 f"{trunc(c.reason or '—', 80)}" for c in cases]
        await ui.reply(interaction, ui.card(f"Historique de {membre}", *lines, color=ui.WARN,
                                            thumbnail=membre.display_avatar.url))

    @app_commands.command(name="unwarn", description="Retire un avertissement (par numéro de cas)")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def unwarn(self, interaction: discord.Interaction, cas: int):
        async with self.bot.db.session() as s:
            c = await s.scalar(select(ModCase).where(ModCase.id == cas, ModCase.guild_id == interaction.guild_id,
                                                     ModCase.action == "warn"))
            if not c or not c.active:
                return await ui.reply(interaction, ui.err("Cet avertissement n'existe pas ou est déjà retiré."))
            c.active = False
            await s.commit()
        await self.add_case(interaction.guild_id, c.user_id, interaction.user.id, "unwarn", f"Retrait du cas #{cas}")
        await ui.reply(interaction, ui.ok(f"Avertissement #{cas} retiré."))

    @app_commands.command(name="timeout", description="Réduit un membre au silence")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(duree="Ex : 10m, 2h, 1d (max 28j)", raison="Pourquoi ?")
    async def timeout(self, interaction: discord.Interaction, membre: discord.Member, duree: str, raison: str = ""):
        secs = parse_duration(duree)
        if not secs:
            return await ui.reply(interaction, ui.err("Durée invalide. Exemples : `10m`, `2h`, `1d`."))
        if (e := hierarchy_error(interaction.user, membre)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        secs = min(secs, 28 * 86400)
        try:
            await membre.timeout(timedelta(seconds=secs), reason=raison or None)
        except discord.HTTPException as ex:
            return await ui.reply(interaction, ui.err(f"Impossible : {ex.text}"))
        case = await self.add_case(interaction.guild_id, membre.id, interaction.user.id, "timeout", raison, secs)
        await self.dm(interaction.guild, membre, "timeout", raison, secs, case.id)
        await self.announce(interaction.guild, case, membre)
        await ui.reply(interaction, ui.ok(f"{membre.mention} est en timeout pour **{fmt_duration(secs)}** (cas #{case.id})."))

    @app_commands.command(name="untimeout", description="Retire le timeout d'un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def untimeout(self, interaction: discord.Interaction, membre: discord.Member):
        await membre.timeout(None)
        case = await self.add_case(interaction.guild_id, membre.id, interaction.user.id, "untimeout")
        await self.announce(interaction.guild, case, membre)
        await ui.reply(interaction, ui.ok(f"Timeout retiré pour {membre.mention}."))

    @app_commands.command(name="kick", description="Expulse un membre")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, membre: discord.Member, raison: str = ""):
        if (e := hierarchy_error(interaction.user, membre)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        case = await self.add_case(interaction.guild_id, membre.id, interaction.user.id, "kick", raison)
        await self.dm(interaction.guild, membre, "kick", raison, case_id=case.id)
        try:
            await membre.kick(reason=raison or None)
        except discord.HTTPException as ex:
            await self.drop_case(case)
            return await ui.reply(interaction, ui.err(f"Impossible : {ex.text}"))
        await self.announce(interaction.guild, case, membre)
        await ui.reply(interaction, ui.ok(f"{membre} a été expulsé (cas #{case.id})."))

    @app_commands.command(name="ban", description="Bannit un membre (temporairement si une durée est donnée)")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @app_commands.describe(duree="Optionnel : 7d pour un ban de 7 jours", supprimer_messages="Jours de messages à effacer (0-7)")
    async def ban(self, interaction: discord.Interaction, membre: discord.User, raison: str = "",
                  duree: str = "", supprimer_messages: app_commands.Range[int, 0, 7] = 0):
        secs = parse_duration(duree) if duree else 0
        if duree and not secs:
            return await ui.reply(interaction, ui.err("Durée invalide. Exemples : `1d`, `7d`."))
        m = interaction.guild.get_member(membre.id)
        if m and (e := hierarchy_error(interaction.user, m)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        case = await self.add_case(interaction.guild_id, membre.id, interaction.user.id, "ban", raison, secs or None)
        if m:
            await self.dm(interaction.guild, m, "ban", raison, secs or None, case.id)
        try:
            await interaction.guild.ban(membre, reason=raison or None, delete_message_days=supprimer_messages)
        except discord.HTTPException as ex:
            await self.drop_case(case)
            return await ui.reply(interaction, ui.err(f"Impossible : {ex.text}"))
        if secs:
            await self.schedule_unban(interaction.guild_id, membre.id, secs)
        await self.announce(interaction.guild, case, membre)
        await ui.reply(interaction, ui.ok(f"{membre} a été banni{' pour ' + fmt_duration(secs) if secs else ''} (cas #{case.id})."))

    @app_commands.command(name="unban", description="Débannit un utilisateur (par ID)")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, utilisateur_id: str, raison: str = ""):
        try:
            uid = int(utilisateur_id)
            await interaction.guild.unban(discord.Object(uid), reason=raison or None)
        except (ValueError, discord.NotFound):
            return await ui.reply(interaction, ui.err("Cet utilisateur n'est pas banni (ou l'ID est invalide)."))
        async with self.bot.db.session() as s:
            await s.execute(delete(Punishment).where(Punishment.guild_id == interaction.guild_id, Punishment.user_id == uid))
            await s.commit()
        case = await self.add_case(interaction.guild_id, uid, interaction.user.id, "unban", raison)
        await self.announce(interaction.guild, case, f"<@{uid}>")
        await ui.reply(interaction, ui.ok(f"<@{uid}> a été débanni."))

    @app_commands.command(name="purge", description="Supprime des messages en masse")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(nombre="Combien de messages (1-100)", membre="Seulement ceux de ce membre")
    async def purge(self, interaction: discord.Interaction, nombre: app_commands.Range[int, 1, 100],
                    membre: discord.Member | None = None):
        await interaction.response.defer(ephemeral=True)
        check = (lambda m: m.author.id == membre.id) if membre else None
        deleted = await interaction.channel.purge(limit=nombre, check=check, bulk=True)
        await ui.reply(interaction, ui.ok(f"**{len(deleted)}** message(s) supprimé(s)."))

    @app_commands.command(name="slowmode", description="Définit le mode lent du salon")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    async def slowmode(self, interaction: discord.Interaction, secondes: app_commands.Range[int, 0, 21600]):
        await interaction.channel.edit(slowmode_delay=secondes)
        await ui.reply(interaction, ui.ok("Mode lent désactivé." if not secondes else f"Mode lent : **{secondes}s**."))

    @app_commands.command(name="lock", description="Verrouille le salon (les membres ne peuvent plus écrire)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    async def lock(self, interaction: discord.Interaction):
        ow = interaction.channel.overwrites_for(interaction.guild.default_role)
        ow.send_messages = False
        await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=ow)
        await ui.reply(interaction, ui.ok("Salon verrouillé 🔒"), ephemeral=False)

    @app_commands.command(name="unlock", description="Déverrouille le salon")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    async def unlock(self, interaction: discord.Interaction):
        ow = interaction.channel.overwrites_for(interaction.guild.default_role)
        ow.send_messages = None
        await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=ow)
        await ui.reply(interaction, ui.ok("Salon déverrouillé 🔓"), ephemeral=False)

    @app_commands.command(name="userinfo", description="Infos sur un membre")
    @app_commands.guild_only()
    async def userinfo(self, interaction: discord.Interaction, membre: discord.Member | None = None):
        m = membre or interaction.user
        roles = ", ".join(r.mention for r in reversed(m.roles[1:])) or "Aucun"
        warns = await self.active_warns(interaction.guild_id, m.id)
        await ui.reply(interaction, ui.card(
            str(m), f"**ID :** `{m.id}`", f"**Compte créé :** {discord.utils.format_dt(m.created_at, 'R')}",
            f"**A rejoint :** {discord.utils.format_dt(m.joined_at, 'R') if m.joined_at else '?'}",
            f"**Avertissements actifs :** {warns}", f"**Rôles :** {trunc(roles, 600)}",
            thumbnail=m.display_avatar.url, color=ui.MOON))


async def setup(bot):
    await bot.add_cog(Moderation(bot))
