from __future__ import annotations

import logging
from collections import Counter
from datetime import datetime, timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete

from .. import ui
from ..db import ActivityDay, ServerDay
from ..utils import activityq
from ..utils.times import PARIS

log = logging.getLogger("osbot.activity")


def today() -> str:
    return datetime.now(PARIS).date().isoformat()


class Activity(commands.Cog):
    """Counts messages, voice minutes, joins and leaves per day for the advanced statistics.
    Everything is kept in memory and written to the database once a minute."""

    def __init__(self, bot):
        self.bot = bot
        self.msgs: Counter = Counter()      # (guild, user, day) -> messages
        self.voice: Counter = Counter()     # (guild, user, day) -> minutes
        self.joins: Counter = Counter()     # (guild, day)
        self.leaves: Counter = Counter()
        self.voice_loop.start()
        self.flush_loop.start()
        self.clean_loop.start()

    def cog_unload(self):
        self.voice_loop.cancel()
        self.flush_loop.cancel()
        self.clean_loop.cancel()

    # ------------------------------------------------------------------ collection
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.guild and not message.author.bot:
            self.msgs[(message.guild.id, message.author.id, today())] += 1

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if not member.bot:
            self.joins[(member.guild.id, today())] += 1

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if not member.bot:
            self.leaves[(member.guild.id, today())] += 1

    @tasks.loop(minutes=1)
    async def voice_loop(self):
        day = today()
        for guild in self.bot.guilds:
            for vc in guild.voice_channels + list(getattr(guild, "stage_channels", [])):
                if vc == guild.afk_channel:
                    continue
                for m in vc.members:
                    if not m.bot:
                        self.voice[(guild.id, m.id, day)] += 1

    @tasks.loop(minutes=1)
    async def flush_loop(self):
        await self.flush()

    async def flush(self) -> None:
        msgs, voice, joins, leaves = self.msgs, self.voice, self.joins, self.leaves
        self.msgs, self.voice, self.joins, self.leaves = Counter(), Counter(), Counter(), Counter()
        try:
            async with self.bot.db.session() as s:
                for (g, u, d), n in msgs.items():
                    row = await s.get(ActivityDay, (g, u, d))
                    if row is None:
                        s.add(ActivityDay(guild_id=g, user_id=u, day=d, messages=n, voice_minutes=0))
                        await s.flush()
                    else:
                        row.messages += n
                for (g, u, d), n in voice.items():
                    row = await s.get(ActivityDay, (g, u, d))
                    if row is None:
                        s.add(ActivityDay(guild_id=g, user_id=u, day=d, messages=0, voice_minutes=n))
                        await s.flush()
                    else:
                        row.voice_minutes += n
                day = today()
                keys = {(g.id, day) for g in self.bot.guilds} | set(joins) | set(leaves)
                for (g, d) in keys:
                    guild = self.bot.get_guild(g)
                    row = await s.get(ServerDay, (g, d))
                    if row is None:
                        row = ServerDay(guild_id=g, day=d, members=0, joins=0, leaves=0)
                        s.add(row)
                    if d == day and guild:
                        row.members = guild.member_count or len(guild.members)
                    row.joins = (row.joins or 0) + joins.get((g, d), 0)
                    row.leaves = (row.leaves or 0) + leaves.get((g, d), 0)
                await s.commit()
        except Exception:   # never lose the counters because of a temporary database problem
            log.exception("Could not save the activity counters, will retry")
            self.msgs.update(msgs)
            self.voice.update(voice)
            self.joins.update(joins)
            self.leaves.update(leaves)

    @tasks.loop(hours=12)
    async def clean_loop(self):
        limit = (datetime.now(PARIS).date() - timedelta(days=400)).isoformat()
        async with self.bot.db.session() as s:
            await s.execute(delete(ActivityDay).where(ActivityDay.day < limit))
            await s.execute(delete(ServerDay).where(ServerDay.day < limit))
            await s.commit()

    @flush_loop.before_loop
    @voice_loop.before_loop
    @clean_loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------------ command
    @app_commands.command(name="serverstats", description="Server activity over the last 7 days (team only)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    async def serverstats(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_messages:
            return await ui.reply(interaction, ui.err("Team only."))
        await interaction.response.defer(ephemeral=True)
        await self.flush()
        r = await activityq.report(self.bot.db, interaction.guild_id, 7)
        guild = interaction.guild

        def name(uid: int) -> str:
            m = guild.get_member(uid)
            return m.display_name if m else f"<@{uid}>"
        top = "\n".join(f"**{i}.** {name(u)} — {n} messages" for i, (u, n) in enumerate(r["top_msg"][:5], 1)) or "—"
        vtop = "\n".join(f"**{i}.** {name(u)} — {n // 60}h{n % 60:02d}" for i, (u, n) in enumerate(r["top_voice"][:5], 1)) or "—"
        net = r["joins"] - r["leaves"]
        await ui.reply(interaction, ui.card(
            "📊 Last 7 days",
            f"💬 **{sum(r['messages'])}** messages • 🙋 **{r['active']}** active members",
            f"🎙️ **{sum(r['voice_min']) // 60}h** in voice • 👥 **{'+' if net >= 0 else ''}{net}** members ({r['joins']} joined, {r['leaves']} left)",
            items=[discord.ui.Separator(), discord.ui.TextDisplay(f"**Most active in text**\n{top}"),
                   discord.ui.TextDisplay(f"**Most active in voice**\n{vtop}")],
            footer="More charts in the web dashboard (Server activity).", color=ui.INFO))


async def setup(bot):
    await bot.add_cog(Activity(bot))
