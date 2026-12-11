"""Downtime recovery: the bot notes that it is alive every 30 s. After a stop (host maintenance, crash, restart) it
knows how long it was away, catches up what it missed (counting, welcomes) and tells the team."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands, tasks

from .. import ui
from ..db import BotState, utcnow
from ..utils.helpers import fmt_duration

log = logging.getLogger("osbot.resilience")
KEY = "last_seen"
MAX_WELCOMES = 30


class Resilience(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.prev_seen: datetime | None = None      # last heartbeat of the previous run
        self.down_since: datetime | None = None     # set when the Discord connection drops
        self.handled_boot = False
        self.beat.start()

    def cog_unload(self):
        self.beat.cancel()

    # ------------------------------------------------------------ heartbeat
    async def read_seen(self) -> datetime | None:
        async with self.bot.db.session() as s:
            row = await s.get(BotState, KEY)
        try:
            return datetime.fromisoformat(row.value) if row and row.value else None
        except ValueError:
            return None

    @tasks.loop(seconds=30)
    async def beat(self):
        async with self.bot.db.session() as s:
            row = await s.get(BotState, KEY)
            if row:
                row.value = utcnow().isoformat()
            else:
                s.add(BotState(key=KEY, value=utcnow().isoformat()))
            await s.commit()

    @beat.before_loop
    async def _before(self):
        self.prev_seen = await self.read_seen()

    # ------------------------------------------------------------ connection events
    @commands.Cog.listener()
    async def on_disconnect(self):
        if self.down_since is None:
            self.down_since = utcnow()

    @commands.Cog.listener()
    async def on_resumed(self):
        self.down_since = None      # Discord replays what we missed on a resume: nothing to catch up

    @commands.Cog.listener()
    async def on_ready(self):
        if not self.handled_boot:
            self.handled_boot = True
            since = self.prev_seen
        else:
            since = self.down_since
        self.down_since = None
        if since is None:
            return
        gap = int((utcnow() - since).total_seconds())
        try:
            await self.recover(since, gap)
        except Exception:
            log.exception("Downtime recovery failed")

    # ------------------------------------------------------------ recovery
    async def recover(self, since: datetime, gap: int) -> None:
        for guild in self.bot.guilds:
            cfg = (await self.bot.settings.get(guild.id))["resilience"]
            if not cfg["enabled"]:
                continue
            big = gap >= cfg["min_gap"]                 # long stop: counting + report. Welcomes are caught up even after a short restart.
            gap_text = f" for {fmt_duration(gap)}"
            lines = [f"**Offline:** {fmt_duration(gap)} (since <t:{int(since.replace(tzinfo=timezone.utc).timestamp())}:t>)"]
            if big and cfg["counting"]:
                counting = self.bot.get_cog("Counting")
                res = await counting.catch_up(guild, since, gap_text) if counting else None
                if res and res["changed"]:
                    lines.append(f"🔢 Counting: caught up **{res['counted']}** number(s), now at **{res['now']}**"
                                 + (f" ({res['ignored']} wrong number(s) ignored)" if res["ignored"] else ""))
            n = 0
            if cfg["welcome"] and gap >= 10:
                n = await self.catch_up_joins(guild, since)
                if n:
                    lines.append(f"👋 Welcome: **{n}** member(s) who joined while I was away got their welcome and roles")
            if cfg["report"] and (big or n):
                await self.bot.send_log(guild, "✅ Back online", *lines, color=ui.OK)

    async def catch_up_joins(self, guild: discord.Guild, since: datetime) -> int:
        welcome = self.bot.get_cog("Welcome")
        if not welcome:
            return 0
        cut = since.replace(tzinfo=timezone.utc)
        missed = [m for m in guild.members if not m.bot and m.joined_at and m.joined_at >= cut][:MAX_WELCOMES]
        done = 0
        for m in sorted(missed, key=lambda x: x.joined_at):
            try:
                await welcome.on_member_join(m)
                done += 1
            except Exception:
                log.exception("Could not welcome %s", m)
        return done


async def setup(bot):
    await bot.add_cog(Resilience(bot))
