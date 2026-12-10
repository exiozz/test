"""Maintenance mode: announce a planned stop, lock some channels, show a "maintenance" status, then open everything again."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import ui
from ..db import MaintenanceState, utcnow
from ..utils.helpers import fmt_duration, parse_duration

log = logging.getLogger("osbot.maintenance")

# permissions switched off in a locked channel (the previous value is saved and restored)
TEXT_KEYS = ("send_messages", "send_messages_in_threads", "add_reactions", "create_public_threads", "create_private_threads")
VOICE_KEYS = ("connect",)


def keys_for(ch: discord.abc.GuildChannel) -> tuple[str, ...]:
    return VOICE_KEYS if isinstance(ch, (discord.VoiceChannel, discord.StageChannel)) else TEXT_KEYS


def ts(dt: datetime | None, style: str = "R") -> str:
    return f"<t:{int(dt.replace(tzinfo=timezone.utc).timestamp())}:{style}>" if dt else "until further notice"


class Maintenance(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.maintenance_on = False
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    # ------------------------------------------------------------ state
    async def get(self, guild_id: int) -> MaintenanceState | None:
        async with self.bot.db.session() as s:
            return await s.get(MaintenanceState, guild_id)

    async def refresh_flag(self) -> None:
        from sqlalchemy import select
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(MaintenanceState).where(MaintenanceState.active.is_(True)))).all()
        self._any = bool(rows)
        self.bot.maintenance_on = await self.status_wanted(rows)
        pres = self.bot.get_cog("Presence")
        if pres:
            await pres.apply()

    async def status_wanted(self, rows) -> bool:
        for r in rows:
            if (await self.bot.settings.get(r.guild_id))["maintenance"]["set_status"]:
                return True
        return False

    def any_active(self) -> bool:
        return bool(getattr(self, "_any", False))

    @tasks.loop(seconds=30)
    async def loop(self):
        """Ends a timed maintenance by itself."""
        from sqlalchemy import select
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(MaintenanceState).where(MaintenanceState.active.is_(True)))).all()
        now = utcnow()
        self._any = bool(rows)
        self.bot.maintenance_on = await self.status_wanted(rows)
        for r in rows:
            if r.until and r.until <= now:
                guild = self.bot.get_guild(r.guild_id)
                if guild:
                    try:
                        await self.end(guild, auto=True)
                    except Exception:
                        log.exception("Could not end the maintenance of %s", r.guild_id)

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()
        await self.refresh_flag()

    # ------------------------------------------------------------ start / end
    async def start(self, guild: discord.Guild, reason: str = "", seconds: int | None = None, by: int | None = None) -> str | None:
        """Starts the maintenance. Returns an error text or None."""
        old = await self.get(guild.id)
        if old and old.active:
            return "A maintenance is already running. End it first."
        cfg = (await self.bot.settings.get(guild.id))["maintenance"]
        until = utcnow() + timedelta(seconds=seconds) if seconds else None
        reason = (reason or "").strip()[:300]
        locked: dict[str, dict] = {}
        notices: list[list[int]] = []
        problems = 0
        if cfg["lock"]:
            notice = ui.card("🔒 Locked during the maintenance", reason or "The bot is being worked on.",
                             f"Back: {ts(until)}", color=ui.WARN)
            for cid in cfg["lock_channels"]:
                ch = guild.get_channel(cid)
                if not isinstance(ch, discord.abc.GuildChannel):
                    continue
                ow = ch.overwrites_for(guild.default_role)
                if getattr(ow, keys_for(ch)[0]) is False:
                    continue        # already locked (by hand or by the watchdog bot): leave it exactly as it is
                saved = {k: getattr(ow, k) for k in keys_for(ch)}
                try:
                    ow.update(**{k: False for k in keys_for(ch)})
                    await ch.set_permissions(guild.default_role, overwrite=ow, reason="Maintenance mode")
                except discord.HTTPException:
                    problems += 1
                    continue
                locked[str(cid)] = saved
                if isinstance(ch, discord.abc.Messageable) and not isinstance(ch, (discord.VoiceChannel, discord.StageChannel)):
                    try:
                        m = await ch.send(view=notice)
                        notices.append([ch.id, m.id])
                    except discord.HTTPException:
                        pass
        paused = False
        if cfg.get("pause_invites", True) and not guild.invites_paused():
            try:
                await guild.edit(invites_disabled=True, reason="Maintenance mode: invites paused (anti-raid)")
                paused = True
                locked["_invites"] = {"paused_by_us": True}
            except discord.HTTPException:
                problems += 1
        async with self.bot.db.session() as s:
            st = await s.get(MaintenanceState, guild.id) or MaintenanceState(guild_id=guild.id)
            st.active, st.reason, st.started_at, st.until, st.started_by = True, reason, utcnow(), until, by
            st.locked, st.notices = json.dumps(locked), json.dumps(notices)
            s.add(st)
            await s.commit()
        self._any = True
        self.bot.maintenance_on = bool(cfg["set_status"])
        await self.announce(guild, cfg, "start", reason, until, paused)
        await self.bot.send_log(guild, "🛠️ Maintenance started", f"**Reason:** {reason or '—'}", f"**Back:** {ts(until)}",
                                f"**Invites paused:** {'yes' if paused else 'no'}",
                                f"**Locked channels:** {len(locked) - (1 if paused else 0)}" + (f" ({problems} failed: check my permissions)" if problems else ""),
                                color=ui.WARN, category=None, mod=True)
        pres = self.bot.get_cog("Presence")
        if pres:
            await pres.apply()
        return None

    async def end(self, guild: discord.Guild, by: int | None = None, auto: bool = False) -> str | None:
        st = await self.get(guild.id)
        if not st or not st.active:
            return "There is no maintenance running."
        cfg = (await self.bot.settings.get(guild.id))["maintenance"]
        try:
            locked = json.loads(st.locked or "{}")
            notices = json.loads(st.notices or "[]")
        except ValueError:
            locked, notices = {}, []
        resumed = bool(locked.pop("_invites", None))
        if resumed:
            try:
                await guild.edit(invites_disabled=False, reason="End of maintenance: invites back")
            except discord.HTTPException:
                log.warning("Could not resume the invites")
                resumed = False
        for cid, saved in locked.items():
            ch = guild.get_channel(int(cid))
            if not isinstance(ch, discord.abc.GuildChannel):
                continue
            ow = ch.overwrites_for(guild.default_role)
            ow.update(**{k: saved.get(k) for k in keys_for(ch)})
            try:
                await ch.set_permissions(guild.default_role, overwrite=None if ow.is_empty() else ow, reason="End of maintenance")
            except discord.HTTPException:
                log.warning("Could not unlock channel %s", cid)
        for cid, mid in notices:
            ch = guild.get_channel(cid)
            if isinstance(ch, discord.abc.Messageable):
                try:
                    await ch.get_partial_message(mid).delete()
                except discord.HTTPException:
                    pass
        began = st.started_at
        async with self.bot.db.session() as s:
            row = await s.get(MaintenanceState, guild.id)
            row.active, row.locked, row.notices = False, "{}", "[]"
            await s.commit()
        await self.refresh_flag()
        await self.announce(guild, cfg, "end", "", None, resumed)
        took = int((utcnow() - began).total_seconds()) if began else 0
        await self.bot.send_log(guild, "✅ Maintenance finished", f"**Duration:** {fmt_duration(took)}", ("Invites are open again." if resumed else ""),
                                "Ended automatically (time is up)." if auto else (f"Ended by <@{by}>." if by else ""), color=ui.OK, mod=True)
        return None

    async def announce(self, guild, cfg: dict, kind: str, reason: str, until: datetime | None, invites: bool = False) -> None:
        text = cfg["start_message" if kind == "start" else "end_message"].replace("{reason}", reason or "").replace("{until}", ts(until))
        if invites:
            text += "\n🔗 Invites are paused to protect the server from raids." if kind == "start" else "\n🔗 Invites are open again."
        ping = f"<@&{cfg['ping_role']}>" if cfg.get("ping_role") and kind == "start" else None
        for cid in cfg["announce_channels"]:
            ch = guild.get_channel(cid)
            if isinstance(ch, discord.abc.Messageable):
                try:
                    if ping:
                        await ch.send(ping, allowed_mentions=discord.AllowedMentions(roles=True))
                    await ch.send(view=ui.card("🛠️ Maintenance" if kind == "start" else "✅ We are back", text,
                                               color=ui.WARN if kind == "start" else ui.OK))
                except discord.HTTPException:
                    pass

    # ------------------------------------------------------------ commands
    group = app_commands.Group(name="maintenance", description="Announce and run a maintenance", guild_only=True,
                               default_permissions=discord.Permissions(manage_guild=True))

    @group.command(name="start", description="Start a maintenance: announce it, lock the chosen channels, change the bot status")
    @app_commands.describe(duration="How long, e.g. 30m, 2h (empty = until you end it)", reason="Why (shown to the members)")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def start_cmd(self, interaction: discord.Interaction, duration: str | None = None, reason: str | None = None):
        secs = parse_duration(duration) if duration else None
        if duration and not secs:
            return await ui.reply(interaction, ui.err("I did not understand the duration. Examples: `30m`, `2h`, `1h30m`."))
        await interaction.response.defer(ephemeral=True)
        err = await self.start(interaction.guild, reason or "", secs, interaction.user.id)
        await ui.reply(interaction, ui.err(err) if err else ui.ok(
            f"Maintenance started{' for ' + fmt_duration(secs) if secs else ''}. Use `/maintenance end` (or the panel) to finish it."))

    @group.command(name="end", description="End the maintenance: reopen the channels and announce it")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def end_cmd(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        err = await self.end(interaction.guild, interaction.user.id)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Maintenance finished. The channels are open again."))

    @group.command(name="status", description="Is a maintenance running?")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def status_cmd(self, interaction: discord.Interaction):
        st = await self.get(interaction.guild_id)
        if not st or not st.active:
            return await ui.reply(interaction, ui.card("🛠️ Maintenance", "No maintenance is running.", color=ui.OK))
        await ui.reply(interaction, ui.card("🛠️ Maintenance running", f"**Reason:** {st.reason or '—'}", f"**Started:** {ts(st.started_at)}",
                                            f"**Back:** {ts(st.until)}", color=ui.WARN))


async def setup(bot):
    await bot.add_cog(Maintenance(bot))
