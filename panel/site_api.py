"""API used by the Os'Studio website (hosted on Vercel).

Every request is signed with HMAC-SHA256 using SITE_API_KEY (the key itself never travels), so only the website's
server can talk to it. Nothing here gives access to the panel or to sensitive data: it only returns what the site
displays (news, team, open positions) and lets the site hand over an application or a Discord login code.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re
import time

import aiohttp
import discord
from aiohttp import web
from sqlalchemy import select

from bot import config
from bot.db import DevlogPost

from .app import API, bot_of, routes

log = logging.getLogger("osbot.site")
SEC_KEYS = [("new", "✨", "New"), ("improved", "⚡", "Improvements"), ("fixed", "🐛", "Fixes"),
            ("balance", "⚖️", "Balance"), ("removed", "🗑️", "Removals")]
_cache: dict[str, tuple[float, object]] = {}


def jr(data, status: int = 200) -> web.Response:
    return web.json_response(data, status=status, dumps=lambda o: json.dumps(o, ensure_ascii=False),
                             headers={"Cache-Control": "no-store"})


async def verify(request: web.Request) -> bytes:
    """Checks the signature of the request and returns its body."""
    if not config.SITE_API_KEY:
        raise web.HTTPServiceUnavailable(text="site api disabled")
    body = await request.read()
    ts = request.headers.get("X-Site-Ts", "")
    sig = request.headers.get("X-Site-Sig", "")
    if not ts.isdigit() or abs(time.time() - int(ts)) > 120:
        raise web.HTTPUnauthorized(text="stale")
    msg = f"{ts}\n{request.method}\n{request.path}\n{hashlib.sha256(body).hexdigest()}".encode()
    good = hmac.new(config.SITE_API_KEY.encode(), msg, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good, sig):
        raise web.HTTPUnauthorized(text="bad signature")
    return body


def site_guild(bot) -> discord.Guild | None:
    if config.SITE_GUILD_ID:
        return bot.get_guild(config.SITE_GUILD_ID)
    return max(bot.guilds, key=lambda g: g.member_count or 0, default=None)


def clean_md(text: str, guild: discord.Guild) -> str:
    """Plain text for the site: no mentions, no pings."""
    text = re.sub(r"<@!?(\d+)>", lambda m: "@" + (guild.get_member(int(m.group(1))).display_name if guild.get_member(int(m.group(1))) else "user"), text)
    text = re.sub(r"<@&(\d+)>", lambda m: "@" + (guild.get_role(int(m.group(1))).name if guild.get_role(int(m.group(1))) else "role"), text)
    text = re.sub(r"<#(\d+)>", lambda m: "#" + (guild.get_channel(int(m.group(1))).name if guild.get_channel(int(m.group(1))) else "channel"), text)
    text = re.sub(r"<a?:(\w+):\d+>", r":\1:", text)
    return text.replace("@everyone", "everyone").replace("@here", "here").strip()


def strip_md(s: str) -> str:
    return re.sub(r"[*_`~>#]+", "", s).strip()


async def news_items(bot, guild: discord.Guild, cfg: dict) -> list[dict]:
    items: list[dict] = []
    limit = int(cfg.get("news_limit") or 6)
    if cfg.get("use_devlogs", True):
        async with bot.db.session() as s:
            rows = (await s.scalars(select(DevlogPost).where(DevlogPost.guild_id == guild.id, DevlogPost.status == "published")
                                    .order_by(DevlogPost.published_at.desc()).limit(limit))).all()
        for p in rows:
            try:
                sec = json.loads(p.sections or "{}")
            except ValueError:
                sec = {}
            parts = []
            for key, emo, label in SEC_KEYS:
                lines = [strip_md(x).lstrip("-• ").strip() for x in str(sec.get(key, "")).splitlines() if x.strip()]
                if lines:
                    parts.append({"key": key, "label": label, "items": [clean_md(x, guild)[:200] for x in lines[:6]]})
            items.append({"kind": "devlog", "id": f"d{p.id}", "title": clean_md(p.title, guild)[:150], "version": p.version, "game": p.game,
                          "text": clean_md(p.summary, guild)[:600], "sections": parts, "image": p.image_url or None,
                          "date": (p.published_at or p.created_at).isoformat() + "Z"})
    ch = guild.get_channel(cfg.get("news_channel") or 0)
    if isinstance(ch, discord.TextChannel):
        try:
            async for m in ch.history(limit=max(limit * 2, 10)):
                if m.author.bot and not m.webhook_id and m.author.id != bot.user.id:
                    continue
                body = clean_md(m.content or "", guild)
                if not body and m.embeds:
                    e = m.embeds[0]
                    body = clean_md("\n".join(x for x in (e.title or "", e.description or "") if x), guild)
                if not body:
                    continue
                lines = body.splitlines()
                title = strip_md(lines[0])[:120] or "Announcement"
                text = "\n".join(lines[1:]).strip() if len(lines) > 1 else ""
                img = next((a.url for a in m.attachments if (a.content_type or "").startswith("image/")), None)
                items.append({"kind": "announce", "id": f"m{m.id}", "title": title, "text": text[:600], "sections": [], "version": "",
                              "game": "", "image": img, "date": m.created_at.replace(tzinfo=None).isoformat() + "Z"})
        except discord.HTTPException:
            pass
    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:limit]


def team_groups(guild: discord.Guild, cfg: dict) -> list[dict]:
    roles = [r for r in (guild.get_role(i) for i in cfg.get("team_roles") or []) if r]
    roles.sort(key=lambda r: r.position, reverse=True)
    out = []
    taken: set[int] = set()
    for r in roles:
        members = [m for m in r.members if not m.bot and m.id not in taken][:40]
        taken.update(m.id for m in members)
        if not members:
            continue
        out.append({"role": r.name, "color": f"#{r.color.value:06x}" if r.color.value else None,
                    "members": [{"id": str(m.id), "name": m.display_name,
                                 "avatar": m.display_avatar.with_size(256).with_format("png").url} for m in members]})
    return out


@routes.get("/api/site/summary")
async def summary(request: web.Request):
    await verify(request)
    bot = bot_of(request)
    guild = site_guild(bot)
    if not guild:
        return jr({"error": "no_guild"}, 503)
    s = await bot.settings.get(guild.id)
    cfg, apps = s["site"], s["applications"]
    key = f"summary:{guild.id}"
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < 120:
        return jr(hit[1])
    types = [{"key": t["key"], "label": t["label"], "emoji": t.get("emoji") or "", "questions": [strip_md(q) for q in t["questions"]]}
             for t in apps["types"] if t.get("open", True)]
    data = {
        "enabled": bool(cfg.get("enabled", True)),
        "client_id": config.CLIENT_ID,
        "guild": {"name": guild.name, "members": guild.member_count},
        "news": await news_items(bot, guild, cfg) if cfg.get("enabled", True) else [],
        "team": team_groups(guild, cfg) if cfg.get("enabled", True) else [],
        "apply": {"open": bool(apps["enabled"] and types), "types": types, "restricted": bool(apps.get("apply_roles")),
                  "cooldown_days": apps.get("cooldown_days", 0)},
    }
    _cache[key] = (time.time(), data)
    return jr(data)


@routes.post("/api/site/oauth")
async def oauth(request: web.Request):
    """Exchanges a Discord login code (the client secret stays in the bot) and returns who the visitor is."""
    body = await verify(request)
    try:
        j = json.loads(body or b"{}")
    except ValueError:
        return jr({"error": "bad_request"}, 400)
    code, redirect = str(j.get("code", "")), str(j.get("redirect_uri", ""))
    if not code or redirect != f"{config.SITE_URL}/api/auth/callback" or not config.CLIENT_ID or not config.CLIENT_SECRET:
        return jr({"error": "bad_request"}, 400)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as http:
        async with http.post(f"{API}/oauth2/token", data={"client_id": config.CLIENT_ID, "client_secret": config.CLIENT_SECRET,
                                                          "grant_type": "authorization_code", "code": code, "redirect_uri": redirect}) as r:
            if r.status != 200:
                return jr({"error": "token"}, 400)
            tok = (await r.json()).get("access_token")
        async with http.get(f"{API}/users/@me", headers={"Authorization": f"Bearer {tok}"}) as r:
            if r.status != 200:
                return jr({"error": "user"}, 400)
            u = await r.json()
    return jr({"id": u["id"], "name": u.get("global_name") or u["username"], "avatar": u.get("avatar")})


@routes.post("/api/site/apply")
async def apply(request: web.Request):
    body = await verify(request)
    bot = bot_of(request)
    guild = site_guild(bot)
    cog = bot.get_cog("Applications")
    try:
        j = json.loads(body or b"{}")
        uid = int(j["user_id"])
        key = str(j["type"])
        answers = j["answers"]
        assert isinstance(answers, list) and len(answers) <= 25
    except (ValueError, KeyError, AssertionError, TypeError):
        return jr({"error": "invalid"}, 400)
    if not guild or not cog:
        return jr({"error": "closed"}, 503)
    code = await cog.submit_external(guild, uid, key, answers)
    return jr({"ok": code == "ok", "code": code}, 200 if code == "ok" else 409)


@routes.post("/api/site/status")
async def status(request: web.Request):
    body = await verify(request)
    bot = bot_of(request)
    guild = site_guild(bot)
    cog = bot.get_cog("Applications")
    try:
        uid = int(json.loads(body or b"{}")["user_id"])
    except (ValueError, KeyError, TypeError):
        return jr({"error": "invalid"}, 400)
    if not guild or not cog:
        return jr({"status": {}, "member": False})
    member = guild.get_member(uid)
    return jr({"status": await cog.external_status(guild, uid), "member": member is not None})
