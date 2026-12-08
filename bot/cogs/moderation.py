from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete, func, select

from .. import config, ui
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

    # ------------------------------------------------------------ bans made outside the bot (Discord right click)
    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.abc.User):
        """A ban done with Discord's own menu: record it as a case so it shows in the logs and can be appealed on the web."""
        await asyncio.sleep(2)                                  # let /ban finish its own bookkeeping first
        async with self.bot.db.session() as s:
            recent = await s.scalar(select(ModCase.id).where(
                ModCase.guild_id == guild.id, ModCase.user_id == user.id, ModCase.action == "ban",
                ModCase.created_at > utcnow() - timedelta(minutes=2)))
        if recent:
            return
        mod_id, reason = 0, ""
        try:
            async for e in guild.audit_logs(limit=5, action=discord.AuditLogAction.ban):
                if e.target and e.target.id == user.id:
                    mod_id, reason = (e.user.id if e.user else 0), (e.reason or "")
                    break
        except discord.HTTPException:
            pass
        if mod_id == self.bot.user.id:
            return
        case = await self.add_case(guild.id, user.id, mod_id, "ban", reason)
        await self.announce(guild, case, user)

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
        dur = f"\n**Duration:** {fmt_duration(case.duration)}" if case.duration else ""
        await self.bot.send_log(
            guild, f"{ICONS.get(case.action, '🛡️')} {case.action.capitalize()} • case #{case.id}",
            f"**Member:** {getattr(target, 'mention', target)} (`{case.user_id}`)",
            f"**Moderator:** <@{case.mod_id}>{dur}", f"**Reason:** {trunc(case.reason or 'None', 800)}",
            color=ui.WARN, mod=True)

    async def dm(self, guild, user, action: str, reason: str, duration: int | None = None, case_id: int | None = None) -> bool | None:
        """DM the sanctioned member. True = sent, False = failed (DMs closed...), None = turned off in the settings."""
        settings = await self.bot.settings.get(guild.id)
        if not settings["moderation"]["dm_users"]:
            return None
        dur = f"\n**Duration:** {fmt_duration(duration)}" if duration else ""
        ap = settings["appeals"]
        buttons = None
        if case_id and ap["enabled"] and ap["dm_button"] and action in ap["actions"]:
            buttons = [ui.button("Appeal", f"apl:new:{guild.id}:{case_id}", discord.ButtonStyle.primary, "⚖️")]
        try:
            await user.send(view=ui.card(f"{ICONS.get(action, '🛡️')} Punishment on {guild.name}",
                                         f"**Action:** {action}{dur}", f"**Reason:** {trunc(reason or 'None', 800)}",
                                         (f"*Think this is a mistake? You can appeal below, or on the web (works even if you are banned): {config.PANEL_URL}/appeal*" if buttons else ""),
                                         color=ui.WARN, buttons=buttons))
            return True
        except (discord.Forbidden, discord.HTTPException) as e:
            log.warning("Could not DM %s about their %s: %s", getattr(user, "id", user), action, e)
            return False

    @staticmethod
    def dm_note(sent: bool | None, in_server: bool = True) -> str:
        """Short sentence added to the staff reply so you know if the member was told."""
        if not in_server:
            return "\n-# The member is not on the server: no DM sent."
        if sent is False:
            return "\n⚠️ **I could not DM them** (their DMs are closed or they blocked the bot). Give them the appeal link yourself."
        if sent:
            return "\n-# The member was notified by DM."
        return "\n-# DM notifications are turned off in the settings."

    async def drop_case(self, case: ModCase) -> None:
        """Delete a case created in advance when the punishment finally failed."""
        async with self.bot.db.session() as s:
            await s.execute(delete(ModCase).where(ModCase.id == case.id))
            await s.commit()

    async def active_warns(self, guild_id: int, user_id: int) -> int:
        async with self.bot.db.session() as s:
            return await s.scalar(select(func.count()).select_from(ModCase).where(
                ModCase.guild_id == guild_id, ModCase.user_id == user_id,
                ModCase.action == "warn", ModCase.active.is_(True))) or 0

    async def punish(self, member: discord.Member, action: str, reason: str, seconds: int = 0, mod_id: int | None = None) -> ModCase | None:
        """Reusable punishment (security, automatic warns)."""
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
            log.warning("Could not apply %s to %s: %s", action, member, e)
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
                        await guild.unban(discord.Object(p.user_id), reason="Temporary ban ended")
                        case = await self.add_case(p.guild_id, p.user_id, self.bot.user.id, "unban", "Temporary ban ended")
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
        await self.punish(member, r["action"], f"Automatic punishment: {n} warnings", r.get("duration") or 0)
        return f"automatic {r['action']} ({n} warns)"

    # ------------------------------------------------------------ commandes
    @app_commands.command(name="warn", description="Warn a member")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="The member to warn", reason="Why?")
    async def warn(self, interaction: discord.Interaction, member: discord.Member, reason: str):
        if (e := hierarchy_error(interaction.user, member)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        case = await self.add_case(interaction.guild_id, member.id, interaction.user.id, "warn", reason, active=True)
        sent = await self.dm(interaction.guild, member, "warn", reason, case_id=case.id)
        await self.announce(interaction.guild, case, member)
        extra = await self.auto_escalate(interaction.guild, member)
        n = await self.active_warns(interaction.guild_id, member.id)
        await ui.reply(interaction, ui.ok(f"{member.mention} warned (case #{case.id}) — **{n}** active warning(s)."
                                          + (f"\n➜ {extra}" if extra else "") + self.dm_note(sent)))

    @app_commands.command(name="warns", description="Show a member's moderation history")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def warns(self, interaction: discord.Interaction, member: discord.User):
        async with self.bot.db.session() as s:
            cases = (await s.scalars(select(ModCase).where(ModCase.guild_id == interaction.guild_id,
                                                           ModCase.user_id == member.id)
                                     .order_by(ModCase.id.desc()).limit(15))).all()
        if not cases:
            return await ui.reply(interaction, ui.card(f"History of {member}", "No punishments. 🌙", color=ui.OK))
        lines = [f"`#{c.id}` {ICONS.get(c.action, '🛡️')} **{c.action}**{' (active)' if c.active else ''} • "
                 f"{ts(c.created_at, 'd')} • "
                 f"{trunc(c.reason or '—', 80)}" for c in cases]
        await ui.reply(interaction, ui.card(f"History of {member}", *lines, color=ui.WARN,
                                            thumbnail=member.display_avatar.url))

    @app_commands.rename(case_id="case")
    @app_commands.command(name="unwarn", description="Remove a warning (by case number)")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def unwarn(self, interaction: discord.Interaction, case_id: int):
        async with self.bot.db.session() as s:
            c = await s.scalar(select(ModCase).where(ModCase.id == case_id, ModCase.guild_id == interaction.guild_id,
                                                     ModCase.action == "warn"))
            if not c or not c.active:
                return await ui.reply(interaction, ui.err("This warning does not exist or was already removed."))
            c.active = False
            await s.commit()
        await self.add_case(interaction.guild_id, c.user_id, interaction.user.id, "unwarn", f"Removal of case #{case_id}")
        await ui.reply(interaction, ui.ok(f"Warning #{case_id} removed."))

    @app_commands.command(name="timeout", description="Time a member out")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(duration="E.g. 10m, 2h, 1d (max 28d)", reason="Why?")
    async def timeout(self, interaction: discord.Interaction, member: discord.Member, duration: str, reason: str = ""):
        secs = parse_duration(duration)
        if not secs:
            return await ui.reply(interaction, ui.err("Invalid duration. Examples: `10m`, `2h`, `1d`."))
        if (e := hierarchy_error(interaction.user, member)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        secs = min(secs, 28 * 86400)
        try:
            await member.timeout(timedelta(seconds=secs), reason=reason or None)
        except discord.HTTPException as ex:
            return await ui.reply(interaction, ui.err(f"Failed: {ex.text}"))
        case = await self.add_case(interaction.guild_id, member.id, interaction.user.id, "timeout", reason, secs)
        sent = await self.dm(interaction.guild, member, "timeout", reason, secs, case.id)
        await self.announce(interaction.guild, case, member)
        await ui.reply(interaction, ui.ok(f"{member.mention} is timed out for **{fmt_duration(secs)}** (case #{case.id})." + self.dm_note(sent)))

    @app_commands.command(name="untimeout", description="Remove a member's timeout")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def untimeout(self, interaction: discord.Interaction, member: discord.Member):
        await member.timeout(None)
        case = await self.add_case(interaction.guild_id, member.id, interaction.user.id, "untimeout")
        await self.announce(interaction.guild, case, member)
        await ui.reply(interaction, ui.ok(f"Timeout removed for {member.mention}."))

    @app_commands.command(name="kick", description="Kick a member")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = ""):
        if (e := hierarchy_error(interaction.user, member)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        case = await self.add_case(interaction.guild_id, member.id, interaction.user.id, "kick", reason)
        sent = await self.dm(interaction.guild, member, "kick", reason, case_id=case.id)
        try:
            await member.kick(reason=reason or None)
        except discord.HTTPException as ex:
            await self.drop_case(case)
            return await ui.reply(interaction, ui.err(f"Failed: {ex.text}"))
        await self.announce(interaction.guild, case, member)
        await ui.reply(interaction, ui.ok(f"{member} was kicked (case #{case.id})." + self.dm_note(sent)))

    @app_commands.command(name="ban", description="Ban a member (temporarily if a duration is given)")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @app_commands.describe(duration="Optional: 7d for a 7-day ban", delete_days="Days of messages to delete (0-7)")
    async def ban(self, interaction: discord.Interaction, member: discord.User, reason: str = "",
                  duration: str = "", delete_days: app_commands.Range[int, 0, 7] = 0):
        secs = parse_duration(duration) if duration else 0
        if duration and not secs:
            return await ui.reply(interaction, ui.err("Invalid duration. Examples: `1d`, `7d`."))
        m = interaction.guild.get_member(member.id)
        if m and (e := hierarchy_error(interaction.user, m)):
            return await ui.reply(interaction, ui.err(e))
        await interaction.response.defer(ephemeral=True)
        case = await self.add_case(interaction.guild_id, member.id, interaction.user.id, "ban", reason, secs or None)
        sent = await self.dm(interaction.guild, m, "ban", reason, secs or None, case.id) if m else None
        try:
            await interaction.guild.ban(member, reason=reason or None, delete_message_days=delete_days)
        except discord.HTTPException as ex:
            await self.drop_case(case)
            return await ui.reply(interaction, ui.err(f"Failed: {ex.text}"))
        if secs:
            await self.schedule_unban(interaction.guild_id, member.id, secs)
        await self.announce(interaction.guild, case, member)
        await ui.reply(interaction, ui.ok(f"{member} was banned{' for ' + fmt_duration(secs) if secs else ''} (case #{case.id})." + self.dm_note(sent, in_server=m is not None)))

    @app_commands.command(name="unban", description="Unban a user (by ID)")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user_id: str, reason: str = ""):
        try:
            uid = int(user_id)
            await interaction.guild.unban(discord.Object(uid), reason=reason or None)
        except (ValueError, discord.NotFound):
            return await ui.reply(interaction, ui.err("This user is not banned (or the ID is invalid)."))
        async with self.bot.db.session() as s:
            await s.execute(delete(Punishment).where(Punishment.guild_id == interaction.guild_id, Punishment.user_id == uid))
            await s.commit()
        case = await self.add_case(interaction.guild_id, uid, interaction.user.id, "unban", reason)
        await self.announce(interaction.guild, case, f"<@{uid}>")
        await ui.reply(interaction, ui.ok(f"<@{uid}> was unbanned."))

    @app_commands.command(name="purge", description="Bulk delete messages")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(amount="How many messages (1-100)", member="Only this member's messages")
    async def purge(self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100],
                    member: discord.Member | None = None):
        await interaction.response.defer(ephemeral=True)
        if not hasattr(interaction.channel, "purge"):
            return await ui.reply(interaction, ui.err("I can't delete messages in this kind of channel."))
        if member:
            check = lambda m: m.author.id == member.id  # noqa: E731
        else:
            check = lambda m: not m.pinned  # noqa: E731  (pinned messages are kept)
        try:
            deleted = await interaction.channel.purge(limit=amount, check=check, bulk=True)
        except discord.Forbidden:
            return await ui.reply(interaction, ui.err("I'm missing the **Manage Messages** and **Read Message History** permissions in this channel."))
        await ui.reply(interaction, ui.ok(f"**{len(deleted)}** message(s) deleted." + ("" if member else " (pinned messages are kept)")))

    @app_commands.command(name="slowmode", description="Set the channel slowmode")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    async def slowmode(self, interaction: discord.Interaction, seconds: app_commands.Range[int, 0, 21600]):
        await interaction.channel.edit(slowmode_delay=seconds)
        await ui.reply(interaction, ui.ok("Slowmode disabled." if not seconds else f"Slowmode: **{seconds}s**."))

    @app_commands.command(name="lock", description="Lock the channel (members can no longer write)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    async def lock(self, interaction: discord.Interaction):
        ow = interaction.channel.overwrites_for(interaction.guild.default_role)
        ow.send_messages = False
        await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=ow)
        await ui.reply(interaction, ui.ok("Channel locked 🔒"), ephemeral=False)

    @app_commands.command(name="unlock", description="Unlock the channel")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_channels=True)
    async def unlock(self, interaction: discord.Interaction):
        ow = interaction.channel.overwrites_for(interaction.guild.default_role)
        ow.send_messages = None
        await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=ow)
        await ui.reply(interaction, ui.ok("Channel unlocked 🔓"), ephemeral=False)

    @app_commands.command(name="userinfo", description="Show info about a member")
    @app_commands.guild_only()
    async def userinfo(self, interaction: discord.Interaction, member: discord.Member | None = None):
        m = member or interaction.user
        roles = ", ".join(r.mention for r in reversed(m.roles[1:])) or "None"
        warns = await self.active_warns(interaction.guild_id, m.id)
        await ui.reply(interaction, ui.card(
            str(m), f"**ID :** `{m.id}`", f"**Account created:** {discord.utils.format_dt(m.created_at, 'R')}",
            f"**Joined:** {discord.utils.format_dt(m.joined_at, 'R') if m.joined_at else '?'}",
            f"**Active warnings:** {warns}", f"**Roles:** {trunc(roles, 600)}",
            thumbnail=m.display_avatar.url, color=ui.MOON))


async def setup(bot):
    await bot.add_cog(Moderation(bot))
