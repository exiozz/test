"""Daily streaks: send a message in the chosen channel every day to keep your streak and earn XP."""
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from .. import ui
from ..db import Streak
from ..utils.times import paris_today, paris_yesterday

log = logging.getLogger("osbot.streaks")


def effective(row: Streak | None, today: str, yesterday: str) -> int:
    """Streak that is still alive (a streak not continued yesterday or today is broken)."""
    return row.current if row and row.last_day in (today, yesterday) else 0


class Streaks(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.seen: dict[tuple[int, int], str] = {}      # (guild, user) -> day already counted (saves database reads)

    def xp_for(self, cfg: dict, streak: int) -> int:
        return cfg["xp_base"] + min(cfg["xp_max_bonus"], cfg["xp_per_day"] * max(0, streak - 1))

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or not isinstance(message.author, discord.Member):
            return
        cfg = (await self.bot.settings.get(message.guild.id))["streak"]
        if not cfg["enabled"] or (cfg["channel"] and message.channel.id != cfg["channel"]):
            return
        if len(message.content.strip()) < cfg["min_chars"] and not message.attachments:
            return
        today, key = paris_today(), (message.guild.id, message.author.id)
        if self.seen.get(key) == today:
            return
        yesterday = paris_yesterday()
        async with self.bot.db.session() as s:
            row = await s.get(Streak, (message.guild.id, message.author.id))
            if row is None:
                row = Streak(guild_id=message.guild.id, user_id=message.author.id, current=0, best=0, last_day="", total_days=0, xp_earned=0)
                s.add(row)
            if row.last_day == today:
                self.seen[key] = today
                return
            lost = row.current if row.last_day and row.last_day != yesterday else 0
            row.current = row.current + 1 if row.last_day == yesterday else 1
            row.best, row.last_day, row.total_days = max(row.best, row.current), today, row.total_days + 1
            gain = self.xp_for(cfg, row.current)
            row.xp_earned += gain
            await s.commit()
            current = row.current
        self.seen[key] = today
        levels = self.bot.get_cog("Levels")
        if levels and gain:
            await levels.add_xp(message.guild, message.author, gain, channel=message.channel)
        try:
            if cfg["react"]:
                await message.add_reaction(cfg["emoji"] or "🔥")
            every = cfg["milestone_every"]
            if every and current % every == 0:
                await message.channel.send(f"{cfg['emoji'] or '🔥'} {message.author.mention} is on a **{current}-day streak**! (+{gain} XP today)",
                                           allowed_mentions=discord.AllowedMentions(users=[message.author]), silent=bool(cfg.get("silent")))
            elif lost >= 3:
                await message.reply(f"💔 Your **{lost}-day** streak was broken, but a new one starts today! (+{gain} XP)",
                                    mention_author=False, delete_after=15)
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------ commands
    @app_commands.command(name="streak", description="Show your daily streak (or another member's)")
    @app_commands.guild_only()
    async def streak(self, interaction: discord.Interaction, member: discord.Member | None = None):
        m = member or interaction.user
        cfg = (await self.bot.settings.get(interaction.guild_id))["streak"]
        async with self.bot.db.session() as s:
            row = await s.get(Streak, (interaction.guild_id, m.id))
        today, yesterday = paris_today(), paris_yesterday()
        cur = effective(row, today, yesterday)
        lines = [f"🔥 **Current streak: {cur} day(s)**", f"🏅 Best streak: **{row.best if row else 0}** day(s)",
                 f"📅 Days with a message: {row.total_days if row else 0} • ✨ {row.xp_earned if row else 0} XP earned"]
        if cfg["enabled"] and m.id == interaction.user.id:
            where = f"in <#{cfg['channel']}>" if cfg["channel"] else "on the server"
            if row and row.last_day == today:
                lines.append(f"✅ Done for today. Come back tomorrow {where} to keep it going!")
            elif cur:
                lines.append(f"⏳ Send a message {where} **before midnight (Paris time)** to keep your streak!")
            else:
                lines.append(f"Send a message {where} to start a streak: +{self.xp_for(cfg, 1)} XP today, more every day!")
        await ui.reply(interaction, ui.card(m.display_name, *lines, thumbnail=m.display_avatar.url, color=ui.BRAND), ephemeral=False)

    async def top(self, guild_id: int, limit: int = 10) -> list[Streak]:
        async with self.bot.db.session() as s:
            return list((await s.scalars(select(Streak).where(Streak.guild_id == guild_id, Streak.best > 0)
                                         .order_by(Streak.best.desc(), Streak.current.desc()).limit(limit))).all())


async def setup(bot):
    await bot.add_cog(Streaks(bot))
