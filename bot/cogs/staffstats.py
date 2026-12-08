"""Statistiques du staff : sanctions, tickets traités, candidatures et appels examinés."""
from __future__ import annotations

from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from .. import ui
from ..db import Appeal, Application, ModCase, Ticket, utcnow

PERIODS = {"7": ("7 derniers jours", 7), "30": ("30 derniers jours", 30), "all": ("depuis toujours", None)}


async def collect(db, guild_id: int, days: int | None, exclude: set[int] | None = None) -> list[dict]:
    """Retourne une ligne par membre du staff actif, triée par activité."""
    since = utcnow() - timedelta(days=days) if days else None
    rows: dict[int, dict] = {}

    def row(uid: int) -> dict:
        return rows.setdefault(uid, {"user_id": uid, "warn": 0, "timeout": 0, "kick": 0, "ban": 0, "claims": 0, "closed": 0,
                                     "apps": 0, "appeals": 0, "total": 0})

    async with db.session() as s:
        q = select(ModCase.mod_id, ModCase.action).where(ModCase.guild_id == guild_id,
                                                         ModCase.action.in_(("warn", "timeout", "kick", "ban")))
        if since:
            q = q.where(ModCase.created_at >= since)
        for uid, action in (await s.execute(q)).all():
            row(uid)[action] += 1
        q = select(Ticket.claimed_by).where(Ticket.guild_id == guild_id, Ticket.claimed_by.is_not(None))
        if since:
            q = q.where(Ticket.created_at >= since)
        for (uid,) in (await s.execute(q)).all():
            row(uid)["claims"] += 1
        q = select(Ticket.closed_by).where(Ticket.guild_id == guild_id, Ticket.closed_by.is_not(None), Ticket.status == "closed")
        if since:
            q = q.where(Ticket.closed_at >= since)
        for (uid,) in (await s.execute(q)).all():
            row(uid)["closed"] += 1
        q = select(Application.reviewer_id).where(Application.guild_id == guild_id, Application.reviewer_id.is_not(None))
        if since:
            q = q.where(Application.decided_at >= since)
        for (uid,) in (await s.execute(q)).all():
            row(uid)["apps"] += 1
        q = select(Appeal.reviewer_id).where(Appeal.guild_id == guild_id, Appeal.reviewer_id.is_not(None))
        if since:
            q = q.where(Appeal.decided_at >= since)
        for (uid,) in (await s.execute(q)).all():
            row(uid)["appeals"] += 1
    for uid in list(rows):
        if exclude and uid in exclude:
            del rows[uid]
            continue
        r = rows[uid]
        r["total"] = sum(r[k] for k in ("warn", "timeout", "kick", "ban", "claims", "closed", "apps", "appeals"))
    return sorted(rows.values(), key=lambda r: r["total"], reverse=True)


class StaffStats(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="staff-stats", description="Activité de l'équipe (sanctions, tickets, candidatures)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.choices(periode=[app_commands.Choice(name=v[0], value=k) for k, v in PERIODS.items()])
    async def staff_stats(self, interaction: discord.Interaction, periode: str = "30"):
        label, days = PERIODS[periode]
        await interaction.response.defer(ephemeral=True)
        rows = await collect(self.bot.db, interaction.guild_id, days, {self.bot.user.id})
        if not rows:
            return await ui.reply(interaction, ui.warn("Aucune activité enregistrée sur cette période."))
        lines = []
        for i, r in enumerate(rows[:15], 1):
            lines.append(f"`#{i}` <@{r['user_id']}> — **{r['total']}** actions\n"
                         f"-# ⚠️ {r['warn']} • 🔇 {r['timeout']} • 👢 {r['kick']} • 🔨 {r['ban']} • 🎫 {r['claims']} pris / {r['closed']} fermés • "
                         f"📋 {r['apps']} • ⚖️ {r['appeals']}")
        await ui.reply(interaction, ui.card(f"📊 Activité du staff — {label}", *lines, color=ui.BRAND))


async def setup(bot):
    await bot.add_cog(StaffStats(bot))
