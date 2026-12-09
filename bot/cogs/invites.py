"""Invite tracking: who invited whom, leaderboard, fake account detection."""
from __future__ import annotations

import logging
from datetime import timezone

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import func, select, update

from .. import ui
from ..db import InviteJoin, utcnow

log = logging.getLogger("osbot.invites")


class Invites(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cache: dict[int, dict[str, tuple[int, int | None]]] = {}  # guild -> code -> (uses, inviter_id)

    # ------------------------------------------------------------ cache
    async def snapshot(self, guild: discord.Guild) -> dict[str, tuple[int, int | None]] | None:
        try:
            invs = await guild.invites()
        except discord.HTTPException:
            return None  # missing "Manage Server" permission
        snap = {i.code: (i.uses or 0, i.inviter.id if i.inviter else None) for i in invs}
        try:
            v = await guild.vanity_invite()
            if v:
                snap[v.code] = (v.uses or 0, None)
        except discord.HTTPException:
            pass
        return snap

    async def enabled(self, guild_id: int) -> bool:
        return (await self.bot.settings.get(guild_id))["invites"]["enabled"]

    @commands.Cog.listener()
    async def on_ready(self):
        for g in self.bot.guilds:
            if await self.enabled(g.id):
                snap = await self.snapshot(g)
                if snap is not None:
                    self.cache[g.id] = snap

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        if invite.guild and invite.guild.id in self.cache:
            self.cache[invite.guild.id][invite.code] = (invite.uses or 0, invite.inviter.id if invite.inviter else None)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite):
        pass  # keep the entry: an exhausted invite disappears at join time (useful for detection)

    # ------------------------------------------------------------ joins / leaves
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild = member.guild
        cfg = (await self.bot.settings.get(guild.id))["invites"]
        if not cfg["enabled"] or member.bot:
            return
        old = self.cache.get(guild.id)
        new = await self.snapshot(guild)
        if new is None:
            return
        self.cache[guild.id] = new
        code = inviter = None
        if old is not None:
            for c, (uses, inv) in new.items():
                if uses > old.get(c, (0, None))[0]:
                    code, inviter = c, inv
                    break
            if code is None:  # single-use invite exhausted: it vanished
                gone = [(c, v) for c, v in old.items() if c not in new]
                if len(gone) == 1:
                    code, inviter = gone[0][0], gone[0][1][1]
        age = (utcnow() - member.created_at.astimezone(timezone.utc).replace(tzinfo=None)).days
        async with self.bot.db.session() as s:
            s.add(InviteJoin(guild_id=guild.id, user_id=member.id, inviter_id=inviter, code=code or "", account_days=max(0, age)))
            await s.commit()
        if cfg["log"]:
            who = f"<@{inviter}>" if inviter else "unknown"
            fake = " ⚠️ new account" if age < cfg["fake_days"] else ""
            await self.bot.send_log(guild, "📥 Invite used", f"**Member:** {member.mention}{fake}",
                                    f"**Invited by:** {who}" + (f" • code `{code}`" if code else ""),
                                    category="members", color=ui.INFO)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        async with self.bot.db.session() as s:
            await s.execute(update(InviteJoin).where(InviteJoin.guild_id == member.guild.id, InviteJoin.user_id == member.id)
                            .values(left=True))
            await s.commit()

    async def count_since(self, guild_id: int, user_id: int, since, fake_days: int) -> int:
        """Temporary counter: members invited by `user_id` since `since` who are still here (and not brand-new accounts)."""
        async with self.bot.db.session() as s:
            n = await s.scalar(select(func.count()).select_from(InviteJoin).where(
                InviteJoin.guild_id == guild_id, InviteJoin.inviter_id == user_id, InviteJoin.joined_at >= since,
                InviteJoin.left.is_(False), InviteJoin.account_days >= fake_days))
        return int(n or 0)

    # ------------------------------------------------------------ statistics
    async def leaderboard(self, guild_id: int, fake_days: int, limit: int = 50) -> list[dict]:
        async with self.bot.db.session() as s:
            rows = (await s.execute(select(InviteJoin.inviter_id, InviteJoin.left, InviteJoin.account_days)
                                    .where(InviteJoin.guild_id == guild_id, InviteJoin.inviter_id.is_not(None)))).all()
        agg: dict[int, dict] = {}
        for inviter, left, days in rows:
            a = agg.setdefault(inviter, {"user_id": inviter, "total": 0, "left": 0, "fake": 0})
            a["total"] += 1
            a["left"] += 1 if left else 0
            a["fake"] += 1 if days < fake_days else 0
        for a in agg.values():
            a["real"] = max(0, a["total"] - a["left"] - a["fake"])
        return sorted(agg.values(), key=lambda a: (a["real"], a["total"]), reverse=True)[:limit]

    @app_commands.command(name="invites", description="How many members have you invited?")
    @app_commands.guild_only()
    async def invites(self, interaction: discord.Interaction, member: discord.Member | None = None):
        m = member or interaction.user
        cfg = (await self.bot.settings.get(interaction.guild_id))["invites"]
        if not cfg["enabled"]:
            return await ui.reply(interaction, ui.warn("Invite tracking is disabled on this server."))
        board = await self.leaderboard(interaction.guild_id, cfg["fake_days"], 1000)
        a = next((x for x in board if x["user_id"] == m.id), {"total": 0, "left": 0, "fake": 0, "real": 0})
        await ui.reply(interaction, ui.card(f"Invites of {m.display_name}",
                                            f"✅ **{a['real']}** active members", f"📊 {a['total']} invited in total",
                                            f"🚪 {a['left']} left • ⚠️ {a['fake']} new accounts (< {cfg['fake_days']} d)",
                                            thumbnail=m.display_avatar.url, color=ui.BRAND), ephemeral=False)

    @app_commands.command(name="invites-top", description="Leaderboard of the best recruiters")
    @app_commands.guild_only()
    async def invites_top(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["invites"]
        board = await self.leaderboard(interaction.guild_id, cfg["fake_days"], cfg["leaderboard_size"])
        if not board:
            return await ui.reply(interaction, ui.warn("No invites recorded yet."))
        medals = {1: "🥇", 2: "🥈", 3: "🥉"}
        await ui.reply(interaction, ui.card("🏆 Top recruiters", *[
            f"{medals.get(i, f'`#{i}`')} <@{a['user_id']}> — **{a['real']}** active ({a['total']} total, {a['left']} left)"
            for i, a in enumerate(board, 1)], color=ui.BRAND), ephemeral=False)


async def setup(bot):
    await bot.add_cog(Invites(bot))
