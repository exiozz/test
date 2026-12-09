"""Levels and XP (messages + voice), role rewards, leaderboard."""
from __future__ import annotations

import logging
import random
import time

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .. import ui
from ..db import UserXP


log = logging.getLogger("osbot.levels")


def xp_to_next(level: int) -> int:
    """XP needed to go from `level` to the next one (classic 5n²+50n+100 formula)."""
    return 5 * level * level + 50 * level + 100


def total_xp(level: int) -> int:
    return sum(xp_to_next(n) for n in range(level))


def level_of(xp: int) -> int:
    lvl, rest = 0, max(0, xp)
    while rest >= xp_to_next(lvl):
        rest -= xp_to_next(lvl)
        lvl += 1
    return lvl


def progress(xp: int) -> tuple[int, int, int]:
    """(level, xp within the level, xp required for the next level)."""
    lvl = level_of(xp)
    return lvl, xp - total_xp(lvl), xp_to_next(lvl)


def bar(cur: int, total: int, size: int = 12) -> str:
    n = round(size * cur / total) if total else 0
    return "▰" * n + "▱" * (size - n)


class Levels(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cooldowns: dict[tuple[int, int], float] = {}
        self.voice_loop.start()

    def cog_unload(self):
        self.voice_loop.cancel()

    # ------------------------------------------------------------ data
    async def add_xp(self, guild: discord.Guild, member: discord.Member, amount: int, *, messages: int = 0,
                     voice: int = 0, channel: discord.abc.Messageable | None = None) -> UserXP:
        async with self.bot.db.session() as s:
            row = await s.get(UserXP, (guild.id, member.id))
            if row is None:
                row = UserXP(guild_id=guild.id, user_id=member.id, xp=0, level=0, messages=0, voice_minutes=0)
                s.add(row)
            old = row.level
            row.xp = max(0, row.xp + amount)
            row.messages += messages
            row.voice_minutes += voice
            row.level = level_of(row.xp)
            try:
                await s.commit()
            except IntegrityError:  # two simultaneous messages: retry once
                await s.rollback()
                row = await s.get(UserXP, (guild.id, member.id))
                row.xp = max(0, row.xp + amount)
                row.level = level_of(row.xp)
                await s.commit()
        if row.level != old:
            await self.on_level_change(guild, member, row, old, channel)
        return row

    async def rank_of(self, guild_id: int, xp: int) -> int:
        async with self.bot.db.session() as s:
            return (await s.scalar(select(func.count()).select_from(UserXP).where(UserXP.guild_id == guild_id, UserXP.xp > xp)) or 0) + 1

    async def top(self, guild_id: int, limit: int = 10, offset: int = 0) -> list[UserXP]:
        async with self.bot.db.session() as s:
            return list((await s.scalars(select(UserXP).where(UserXP.guild_id == guild_id, UserXP.xp > 0)
                                         .order_by(UserXP.xp.desc()).limit(limit).offset(offset))).all())

    async def apply_rewards(self, guild: discord.Guild, member: discord.Member, level: int, cfg: dict) -> list[discord.Role]:
        rewards = sorted((r for r in cfg["rewards"] if r.get("level") and r.get("role_id")), key=lambda r: r["level"])
        earned = [r for r in rewards if r["level"] <= level]
        if not earned:
            return []
        keep = earned if cfg["stack_rewards"] else [earned[-1]]
        keep_ids = {r["role_id"] for r in keep}
        gained = []
        for r in keep:
            role = guild.get_role(r["role_id"])
            if role and role not in member.roles and role < guild.me.top_role and not role.managed:
                try:
                    await member.add_roles(role, reason=f"Level {level}")
                    gained.append(role)
                except discord.HTTPException:
                    pass
        if not cfg["stack_rewards"]:
            for r in rewards:
                if r["role_id"] not in keep_ids:
                    role = guild.get_role(r["role_id"])
                    if role and role in member.roles and role < guild.me.top_role:
                        try:
                            await member.remove_roles(role, reason="Higher level reached")
                        except discord.HTTPException:
                            pass
        return gained

    async def on_level_change(self, guild, member, row: UserXP, old: int, channel) -> None:
        cfg = (await self.bot.settings.get(guild.id))["levels"]
        gained = await self.apply_rewards(guild, member, row.level, cfg)
        if row.level <= old or cfg["announce"] == "off":
            return
        text = cfg["message"].replace("{user}", member.mention).replace("{username}", member.display_name) \
            .replace("{level}", str(row.level)).replace("{xp}", str(row.xp))
        if gained:
            text += "\n🎁 Reward: " + ", ".join(r.mention for r in gained)
        view = ui.card(None, text, color=ui.BRAND, thumbnail=member.display_avatar.url)
        target = None
        if cfg["announce"] == "dm":
            target = member
        elif cfg["announce"] == "channel":
            target = guild.get_channel(cfg["channel"] or 0) or channel
        else:
            target = channel
        if target is None:
            return
        try:
            await target.send(view=view, allowed_mentions=discord.AllowedMentions(users=[member]), silent=bool(cfg.get("silent")))
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------ XP gain
    def multiplier(self, member: discord.Member, cfg: dict) -> float:
        boost = set(cfg.get("boost_roles") or [])
        if boost and boost & {r.id for r in member.roles}:
            return 1 + cfg.get("boost_percent", 0) / 100
        return 1.0

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or not isinstance(message.author, discord.Member):
            return
        cfg = (await self.bot.settings.get(message.guild.id))["levels"]
        if not cfg["enabled"] or message.channel.id in cfg["ignored_channels"]:
            return
        if len(message.content) < 3 and not message.attachments:
            return
        if set(cfg["ignored_roles"]) & {r.id for r in message.author.roles}:
            return
        key, now = (message.guild.id, message.author.id), time.monotonic()
        if now - self.cooldowns.get(key, 0) < cfg["cooldown"]:
            return
        self.cooldowns[key] = now
        lo, hi = sorted((cfg["min_xp"], cfg["max_xp"]))
        gain = round(random.randint(max(0, lo), max(1, hi)) * self.multiplier(message.author, cfg))
        await self.add_xp(message.guild, message.author, gain, messages=1, channel=message.channel)

    @tasks.loop(minutes=1)
    async def voice_loop(self):
        for guild in list(self.bot.guilds):
            try:
                cfg = (await self.bot.settings.get(guild.id))["levels"]
                if not cfg["enabled"] or not cfg["voice_enabled"]:
                    continue
                for vc in guild.voice_channels:
                    if vc == guild.afk_channel or vc.id in cfg["ignored_channels"]:
                        continue
                    humans = [m for m in vc.members if not m.bot]
                    if len(humans) < 2:
                        continue
                    for m in humans:
                        vs = m.voice
                        if not vs or vs.self_mute or vs.self_deaf or vs.mute or vs.deaf:
                            continue
                        if set(cfg["ignored_roles"]) & {r.id for r in m.roles}:
                            continue
                        gain = round(cfg["voice_xp"] * self.multiplier(m, cfg))
                        await self.add_xp(guild, m, gain, voice=1)
            except Exception:
                log.exception("Voice XP (%s)", guild.id)

    @voice_loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------ commands
    @app_commands.command(name="rank", description="Show your level and XP")
    @app_commands.guild_only()
    async def rank(self, interaction: discord.Interaction, member: discord.Member | None = None):
        m = member or interaction.user
        async with self.bot.db.session() as s:
            row = await s.get(UserXP, (interaction.guild_id, m.id))
        xp = row.xp if row else 0
        lvl, cur, need = progress(xp)
        pos = await self.rank_of(interaction.guild_id, xp) if xp else None
        await ui.reply(interaction, ui.card(
            m.display_name,
            f"**Level {lvl}**" + (f" • rank **#{pos}**" if pos else ""),
            f"{bar(cur, need)} `{cur}/{need} XP`",
            f"💬 {row.messages if row else 0} messages • 🎙️ {row.voice_minutes if row else 0} min in voice • ✨ {xp} XP total",
            thumbnail=m.display_avatar.url, color=ui.BRAND), ephemeral=False)

    @app_commands.command(name="leaderboard", description="Best XP and best daily streaks of the server")
    @app_commands.describe(category="What to show (default: both)", page="Page of the XP ranking")
    @app_commands.choices(category=[app_commands.Choice(name="XP and streaks", value="all"),
                                    app_commands.Choice(name="XP only", value="xp"),
                                    app_commands.Choice(name="Streaks only", value="streak")])
    @app_commands.guild_only()
    async def leaderboard(self, interaction: discord.Interaction, category: app_commands.Choice[str] | None = None,
                          page: app_commands.Range[int, 1, 50] = 1):
        what = category.value if category else "all"
        medals = {1: "🥇", 2: "🥈", 3: "🥉"}
        blocks: list[str] = []
        if what in ("all", "xp"):
            rows = await self.top(interaction.guild_id, 10, (page - 1) * 10)
            lines = [f"{medals.get(i, f'`#{i}`')} <@{r.user_id}> — level **{r.level}** • {r.xp} XP"
                     for i, r in enumerate(rows, (page - 1) * 10 + 1)]
            blocks.append("### ✨ Best XP\n" + ("\n".join(lines) if lines else "Nobody has any XP yet."))
        if what in ("all", "streak"):
            streaks = self.bot.get_cog("Streaks")
            rows = await streaks.top(interaction.guild_id, 10) if streaks else []
            from ..utils.times import paris_today, paris_yesterday
            from .streaks import effective
            t, y = paris_today(), paris_yesterday()
            lines = []
            for i, r in enumerate(rows, 1):
                cur = effective(r, t, y)
                lines.append(f"{medals.get(i, f'`#{i}`')} <@{r.user_id}> — best **{r.best}** day(s)" + (f" • 🔥 now {cur}" if cur else ""))
            blocks.append("### 🔥 Best streaks\n" + ("\n".join(lines) if lines else "No streak yet."))
        await ui.reply(interaction, ui.card("🏆 Leaderboard", *blocks, color=ui.BRAND,
                                            footer="/rank = your level • /streak = your streak"), ephemeral=False)

    xp = app_commands.Group(name="xp", description="Manage members' XP", guild_only=True,
                            default_permissions=discord.Permissions(manage_guild=True))

    @xp.command(name="add", description="Add XP (or remove it with a negative number)")
    async def xp_add(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        await interaction.response.defer(ephemeral=True)
        row = await self.add_xp(interaction.guild, member, amount, channel=interaction.channel)
        await ui.reply(interaction, ui.ok(f"{member.mention}: **{row.xp} XP** (level {row.level})."))

    @xp.command(name="reset", description="Reset a member's XP to zero")
    async def xp_reset(self, interaction: discord.Interaction, member: discord.Member):
        async with self.bot.db.session() as s:
            row = await s.get(UserXP, (interaction.guild_id, member.id))
            if row:
                await s.delete(row)
                await s.commit()
        await ui.reply(interaction, ui.ok(f"XP of {member.mention} reset to zero."))


async def setup(bot):
    await bot.add_cog(Levels(bot))
