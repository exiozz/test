"""Life of Lune, the shared virtual pet of the Discord Activity.

Pure functions (no Discord, no database) so the rules are easy to read and to test:
- `tick()` makes the needs fall (or rise while she sleeps) with the real time elapsed since the last update;
- `act()` applies what a member does (feed, play, cuddle, sleep) and says why when it is refused;
- `mood()` turns the needs into one word the Activity draws.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

ACTIONS = ("feed", "play", "cuddle", "sleep")
COOLDOWN = 6          # seconds between two actions of the same member
MAX_CATCHUP_H = 72.0  # she never "dies": after a long absence the needs stop at the floor


@dataclass
class Needs:
    satiety: float = 80.0
    joy: float = 80.0
    energy: float = 90.0
    sleeping: bool = False
    bond_xp: int = 0


def clamp(v: float) -> float:
    return max(0.0, min(100.0, v))


def tick(n: Needs, since: datetime, now: datetime) -> Needs:
    """Applies the time that passed. Awake: hunger and boredom grow, she gets tired. Asleep: she recovers, then wakes up by herself."""
    hours = max(0.0, min((now - since).total_seconds() / 3600.0, MAX_CATCHUP_H))
    if hours <= 0:
        return n
    if n.sleeping:
        need = (100.0 - n.energy) / 14.0          # hours of sleep still needed
        slept = min(hours, need)
        n.energy = clamp(n.energy + 14.0 * slept)
        n.satiety = clamp(n.satiety - 2.0 * slept)
        n.joy = clamp(n.joy - 1.0 * slept)
        if n.energy >= 99.5:
            n.sleeping = False
            awake = hours - slept
            if awake > 0:
                return tick_awake(n, awake)
        return n
    return tick_awake(n, hours)


def tick_awake(n: Needs, hours: float) -> Needs:
    n.satiety = clamp(n.satiety - 4.0 * hours)
    n.joy = clamp(n.joy - 3.0 * hours - (2.0 * hours if n.satiety < 20 else 0.0))
    n.energy = clamp(n.energy - 2.5 * hours)
    if n.energy <= 5:
        n.sleeping = True
    return n


def level_of(xp: int) -> int:
    return int(math.sqrt(max(xp, 0) / 30.0)) + 1


def level_progress(xp: int) -> float:
    lv = level_of(xp)
    lo, hi = 30 * (lv - 1) ** 2, 30 * lv ** 2
    return (xp - lo) / (hi - lo)


def mood(n: Needs) -> str:
    if n.sleeping:
        return "sleep"
    if n.satiety < 20:
        return "hungry"
    if n.joy < 20:
        return "sad"
    if n.energy < 20:
        return "tired"
    if (n.satiety + n.joy + n.energy) / 3 >= 75:
        return "happy"
    return "calm"


def act(n: Needs, action: str) -> tuple[bool, str]:
    """Applies an action. Returns (done, code): `code` is a short key the Activity turns into a sentence."""
    if action not in ACTIONS:
        return False, "unknown"
    if action == "sleep":
        if n.sleeping:
            grumpy = n.energy < 60
            n.sleeping = False
            if grumpy:
                n.joy = clamp(n.joy - 8)
            n.bond_xp += 0 if grumpy else 4
            return True, "woke_grumpy" if grumpy else "woke"
        if n.energy > 90:
            return False, "not_tired"
        n.sleeping = True
        n.bond_xp += 5
        return True, "sleeping"
    if n.sleeping:
        if action == "cuddle":
            n.joy = clamp(n.joy + 4)
            n.bond_xp += 3
            return True, "cuddle_asleep"
        return False, "asleep"
    if action == "feed":
        if n.satiety > 90:
            return False, "full"
        n.satiety = clamp(n.satiety + 28)
        n.joy = clamp(n.joy + 3)
        n.bond_xp += 6
        return True, "fed"
    if action == "play":
        if n.energy < 15:
            return False, "too_tired"
        n.joy = clamp(n.joy + 24)
        n.energy = clamp(n.energy - 10)
        n.satiety = clamp(n.satiety - 6)
        n.bond_xp += 7
        return True, "played"
    n.joy = clamp(n.joy + 10)           # cuddle
    n.bond_xp += 5
    return True, "cuddled"


async def last_carer(db, guild_id: int):
    """Who took care of Lune last: (user_id, name, action, when) or None. Shared by the stats channels and the panel."""
    from sqlalchemy import select
    from ..db import LuneEvent
    async with db.session() as s:
        row = (await s.scalars(select(LuneEvent).where(LuneEvent.guild_id == guild_id).order_by(LuneEvent.id.desc()).limit(1))).first()
    return (row.user_id, row.name, row.action, row.created_at) if row else None
