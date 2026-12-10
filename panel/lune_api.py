"""API of the Discord Activity "Lune vit" (called by the Vercel site, signed with SITE_API_KEY like the rest of the site API).

The Activity page runs inside Discord and talks to the Vercel site, which relays here. The client secret never leaves the bot.
A member is trusted only after their Discord token has been checked here and the bot has seen them in the server.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from datetime import timedelta

import aiohttp
from aiohttp import web
from sqlalchemy import delete, func, select

from bot import config
from bot.db import LuneCarer, LuneEvent, LuneState, utcnow
from bot.utils import lune as L

from .app import API, bot_of, routes
from .site_api import jr, site_guild, verify

log = logging.getLogger("osbot.lune")
_tokens: dict[str, tuple[float, dict]] = {}     # access token -> (expires, user) : avoids asking Discord on every poll
_last: dict[tuple[int, int], float] = {}        # (guild, user) -> time of the last action
_locks: dict[int, asyncio.Lock] = {}


def _lock(gid: int) -> asyncio.Lock:
    return _locks.setdefault(gid, asyncio.Lock())


async def _body(request: web.Request) -> dict:
    raw = await verify(request)
    try:
        j = json.loads(raw or b"{}")
        return j if isinstance(j, dict) else {}
    except ValueError:
        return {}


async def _discord_user(token: str) -> dict | None:
    hit = _tokens.get(token)
    if hit and hit[0] > time.time():
        return hit[1]
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12)) as http:
        async with http.get(f"{API}/users/@me", headers={"Authorization": f"Bearer {token}"}) as r:
            if r.status != 200:
                return None
            u = await r.json()
    user = {"id": int(u["id"])}
    _tokens[token] = (time.time() + 600, user)
    if len(_tokens) > 500:
        for k in [k for k, v in _tokens.items() if v[0] < time.time()]:
            _tokens.pop(k, None)
    return user


async def _member(request: web.Request, j: dict):
    """Returns (guild, member) of a verified server member, or a ready JSON error."""
    bot = bot_of(request)
    guild = site_guild(bot)
    token = str(j.get("token", ""))
    if not guild or not token:
        return None, None, jr({"error": "closed"}, 503)
    user = await _discord_user(token)
    if not user:
        return None, None, jr({"error": "auth"}, 401)
    member = guild.get_member(user["id"])
    if member is None:
        try:
            member = await guild.fetch_member(user["id"])
        except Exception:
            member = None
    if member is None or member.bot:
        return None, None, jr({"error": "not_member"}, 403)
    return guild, member, None


def _needs(row: LuneState) -> L.Needs:
    return L.Needs(row.satiety, row.joy, row.energy, bool(row.sleeping), row.bond_xp)


async def _row(s, gid: int) -> LuneState:
    row = await s.get(LuneState, gid)
    if row is None:
        row = LuneState(guild_id=gid, born_at=utcnow(), updated_at=utcnow())
        s.add(row)
        await s.flush()
    return row


def _ago(dt) -> int:
    return max(0, int((utcnow() - dt).total_seconds()))


async def _payload(s, guild, member, row: LuneState, n: L.Needs, code: str = "", ok: bool = True) -> dict:
    events = (await s.scalars(select(LuneEvent).where(LuneEvent.guild_id == guild.id).order_by(LuneEvent.id.desc()).limit(8))).all()
    carers = (await s.scalars(select(LuneCarer).where(LuneCarer.guild_id == guild.id).order_by(LuneCarer.count.desc()).limit(5))).all()
    return {
        "needs": {"satiety": round(n.satiety, 1), "joy": round(n.joy, 1), "energy": round(n.energy, 1)},
        "sleeping": n.sleeping, "mood": L.mood(n),
        "bond": {"xp": n.bond_xp, "level": L.level_of(n.bond_xp), "progress": round(L.level_progress(n.bond_xp), 3)},
        "age_days": max(0, (utcnow() - row.born_at).days), "actions": row.actions,
        "events": [{"name": e.name, "action": e.action, "ago": _ago(e.created_at)} for e in events],
        "carers": [{"name": c.name, "count": c.count} for c in carers],
        "you": {"id": str(member.id), "name": member.display_name, "avatar": member.display_avatar.with_size(128).with_format("png").url},
        "cooldown": L.COOLDOWN, "ok": ok, "code": code,
    }


@routes.post("/api/lune/config")
async def lune_config(request: web.Request):
    """The Activity needs the public id of the Discord application to start the SDK."""
    await _body(request)
    return jr({"client_id": config.CLIENT_ID}) if config.CLIENT_ID else jr({"error": "closed"}, 503)


@routes.post("/api/lune/auth")
async def auth(request: web.Request):
    """Exchanges the code given by the Discord SDK for an access token (the client secret stays here)."""
    j = await _body(request)
    code = str(j.get("code", ""))
    if not code or not config.CLIENT_ID or not config.CLIENT_SECRET:
        return jr({"error": "bad_request"}, 400)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as http:
        async with http.post(f"{API}/oauth2/token", data={"client_id": config.CLIENT_ID, "client_secret": config.CLIENT_SECRET,
                                                          "grant_type": "authorization_code", "code": code}) as r:
            if r.status != 200:
                log.warning("Activity token exchange refused (%s): %s", r.status, (await r.text())[:200])
                return jr({"error": "token"}, 400)
            tok = (await r.json()).get("access_token")
    return jr({"access_token": tok})


@routes.post("/api/lune/state")
async def state(request: web.Request):
    j = await _body(request)
    guild, member, err = await _member(request, j)
    if err:
        return err
    bot = bot_of(request)
    async with _lock(guild.id), bot.db.session() as s:
        row = await s.get(LuneState, guild.id)
        if row is None:       # first visit ever: show her as newborn without writing anything
            now = utcnow()
            row = LuneState(guild_id=guild.id, satiety=80.0, joy=80.0, energy=90.0, sleeping=False, bond_xp=0, actions=0, born_at=now, updated_at=now)
        n = L.tick(_needs(row), row.updated_at, utcnow())      # read only: nothing is saved while people just watch
        return jr(await _payload(s, guild, member, row, n))


@routes.post("/api/lune/act")
async def act(request: web.Request):
    j = await _body(request)
    guild, member, err = await _member(request, j)
    if err:
        return err
    action = str(j.get("action", ""))
    bot = bot_of(request)
    key = (guild.id, member.id)
    async with _lock(guild.id), bot.db.session() as s:
        row = await _row(s, guild.id)
        now = utcnow()
        n = L.tick(_needs(row), row.updated_at, now)
        wait = L.COOLDOWN - (time.time() - _last.get(key, 0))
        if wait > 0:
            data = await _payload(s, guild, member, row, n, "cooldown", ok=False)
            await s.rollback()
            return jr(data)
        done, code = L.act(n, action)
        if done:
            _last[key] = time.time()
            row.satiety, row.joy, row.energy, row.sleeping, row.bond_xp = n.satiety, n.joy, n.energy, n.sleeping, n.bond_xp
            row.actions += 1
            row.updated_at = now
            name = member.display_name[:60]
            s.add(LuneEvent(guild_id=guild.id, user_id=member.id, name=name, action=action, created_at=now))
            car = await s.get(LuneCarer, (guild.id, member.id))
            if car is None:
                s.add(LuneCarer(guild_id=guild.id, user_id=member.id, name=name, count=1))
            else:
                car.count += 1
                car.name = name
            await s.flush()
            old = (await s.scalars(select(LuneEvent.id).where(LuneEvent.guild_id == guild.id).order_by(LuneEvent.id.desc()).offset(40).limit(1))).first()
            if old:
                await s.execute(delete(LuneEvent).where(LuneEvent.guild_id == guild.id, LuneEvent.id <= old))
            await s.commit()
        else:
            await s.rollback()
        row = await s.get(LuneState, guild.id)
        n2 = L.tick(_needs(row), row.updated_at, utcnow()) if done else n
        return jr(await _payload(s, guild, member, row, n2, code, ok=done))
