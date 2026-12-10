"""Queries for the advanced statistics (used by the dashboard and by /serverstats)."""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func, select

from ..db import ActivityDay, ServerDay
from .times import PARIS


def day_list(days: int) -> list[str]:
    today = datetime.now(PARIS).date()
    return [(today - timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]


async def report(db, guild_id: int, days: int = 30) -> dict:
    ds = day_list(days)
    start = ds[0]
    async with db.session() as s:
        per_day = {d: (int(m or 0), int(v or 0), int(a or 0)) for d, m, v, a in (await s.execute(
            select(ActivityDay.day, func.sum(ActivityDay.messages), func.sum(ActivityDay.voice_minutes), func.count())
            .where(ActivityDay.guild_id == guild_id, ActivityDay.day >= start).group_by(ActivityDay.day))).all()}
        top_msg = (await s.execute(
            select(ActivityDay.user_id, func.sum(ActivityDay.messages).label("n")).where(ActivityDay.guild_id == guild_id, ActivityDay.day >= start)
            .group_by(ActivityDay.user_id).having(func.sum(ActivityDay.messages) > 0).order_by(func.sum(ActivityDay.messages).desc()).limit(10))).all()
        top_voice = (await s.execute(
            select(ActivityDay.user_id, func.sum(ActivityDay.voice_minutes).label("n")).where(ActivityDay.guild_id == guild_id, ActivityDay.day >= start)
            .group_by(ActivityDay.user_id).having(func.sum(ActivityDay.voice_minutes) > 0).order_by(func.sum(ActivityDay.voice_minutes).desc()).limit(10))).all()
        active = await s.scalar(select(func.count(func.distinct(ActivityDay.user_id))).where(ActivityDay.guild_id == guild_id, ActivityDay.day >= start)) or 0
        srv = {r.day: r for r in (await s.scalars(select(ServerDay).where(ServerDay.guild_id == guild_id, ServerDay.day >= start))).all()}
        before = await s.scalar(select(ServerDay.members).where(ServerDay.guild_id == guild_id, ServerDay.day < start).order_by(ServerDay.day.desc()).limit(1))
    members, last = [], before
    for d in ds:
        row = srv.get(d)
        if row and row.members:
            last = row.members
        members.append(last)
    first_known = next((m for m in members if m), None)
    members = [m if m else first_known for m in members]
    return {
        "days": ds,
        "messages": [per_day.get(d, (0, 0, 0))[0] for d in ds],
        "voice_min": [per_day.get(d, (0, 0, 0))[1] for d in ds],
        "active_per_day": [per_day.get(d, (0, 0, 0))[2] for d in ds],
        "members": members,
        "joins": sum(r.joins for r in srv.values()), "leaves": sum(r.leaves for r in srv.values()),
        "active": active, "top_msg": [(u, int(n)) for u, n in top_msg], "top_voice": [(u, int(n)) for u, n in top_voice],
    }
