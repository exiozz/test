"""Suivi des invitations : qui a invité qui, classement, détection des faux comptes."""
from __future__ import annotations

import logging
from datetime import timezone

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select, update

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
            return None  # permission « Gérer le serveur » manquante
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
        pass  # on garde l'entrée : une invitation épuisée disparaît au moment du join (utile pour la détection)

    # ------------------------------------------------------------ arrivées / départs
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
            if code is None:  # invitation à usage unique épuisée : elle a disparu
                gone = [(c, v) for c, v in old.items() if c not in new]
                if len(gone) == 1:
                    code, inviter = gone[0][0], gone[0][1][1]
        age = (utcnow() - member.created_at.astimezone(timezone.utc).replace(tzinfo=None)).days
        async with self.bot.db.session() as s:
            s.add(InviteJoin(guild_id=guild.id, user_id=member.id, inviter_id=inviter, code=code or "", account_days=max(0, age)))
            await s.commit()
        if cfg["log"]:
            who = f"<@{inviter}>" if inviter else "inconnu"
            fake = " ⚠️ compte récent" if age < cfg["fake_days"] else ""
            await self.bot.send_log(guild, "📥 Invitation utilisée", f"**Membre :** {member.mention}{fake}",
                                    f"**Invité par :** {who}" + (f" • code `{code}`" if code else ""),
                                    category="members", color=ui.INFO)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        async with self.bot.db.session() as s:
            await s.execute(update(InviteJoin).where(InviteJoin.guild_id == member.guild.id, InviteJoin.user_id == member.id)
                            .values(left=True))
            await s.commit()

    # ------------------------------------------------------------ statistiques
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

    @app_commands.command(name="invites", description="Combien de membres as-tu invités ?")
    @app_commands.guild_only()
    async def invites(self, interaction: discord.Interaction, membre: discord.Member | None = None):
        m = membre or interaction.user
        cfg = (await self.bot.settings.get(interaction.guild_id))["invites"]
        if not cfg["enabled"]:
            return await ui.reply(interaction, ui.warn("Le suivi des invitations est désactivé sur ce serveur."))
        board = await self.leaderboard(interaction.guild_id, cfg["fake_days"], 1000)
        a = next((x for x in board if x["user_id"] == m.id), {"total": 0, "left": 0, "fake": 0, "real": 0})
        await ui.reply(interaction, ui.card(f"Invitations de {m.display_name}",
                                            f"✅ **{a['real']}** membres actifs", f"📊 {a['total']} invités au total",
                                            f"🚪 {a['left']} sont partis • ⚠️ {a['fake']} comptes récents (< {cfg['fake_days']} j)",
                                            thumbnail=m.display_avatar.url, color=ui.BRAND), ephemeral=False)

    @app_commands.command(name="invites-top", description="Classement des meilleurs recruteurs")
    @app_commands.guild_only()
    async def invites_top(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["invites"]
        board = await self.leaderboard(interaction.guild_id, cfg["fake_days"], cfg["leaderboard_size"])
        if not board:
            return await ui.reply(interaction, ui.warn("Aucune invitation enregistrée pour l'instant."))
        medals = {1: "🥇", 2: "🥈", 3: "🥉"}
        await ui.reply(interaction, ui.card("🏆 Meilleurs recruteurs", *[
            f"{medals.get(i, f'`#{i}`')} <@{a['user_id']}> — **{a['real']}** actifs ({a['total']} au total, {a['left']} partis)"
            for i, a in enumerate(board, 1)], color=ui.BRAND), ephemeral=False)


async def setup(bot):
    await bot.add_cog(Invites(bot))
