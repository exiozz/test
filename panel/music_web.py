"""Web panel: the Music page (members) and its JSON API.

Members: search, add to the queue, see what plays (only when they are in the bot's voice channel), control it from there,
keep likes and playlists. Owners (founder level): force the bot into a voice channel or out of it, and see what is missing on the host.
"""
from __future__ import annotations

import re
import time
from pathlib import Path
import types

import discord
from aiohttp import web

from bot import config
from bot.utils import music as M
from bot.utils import musicdb as MDB

from . import i18n
from .app import ADMIN, MEMBER, bot_of, get_lang, need_guild, render, routes, session_of

LAST: dict[tuple[int, str], float] = {}


def _csrf_ok(request, s) -> bool:
    import secrets
    return secrets.compare_digest(request.headers.get("X-CSRF", ""), str(s.get("csrf", "x")))


def _slow(uid: int, what: str, gap: float) -> bool:
    """True when this member did the same thing less than `gap` seconds ago."""
    now = time.monotonic()
    k = (uid, what)
    if now - LAST.get(k, 0) < gap:
        return True
    LAST[k] = now
    if len(LAST) > 5000:
        for kk in [kk for kk, t in LAST.items() if now - t > 60]:
            LAST.pop(kk, None)
    return False


def _plain(text: str, guild: discord.Guild | None = None) -> str:
    """Messages are written for Discord (bold, channel mentions): make them plain text for the web page."""
    def chan(m):
        ch = guild.get_channel(int(m.group(1))) if guild else None
        return f"#{ch.name}" if ch else "the voice channel"
    return re.sub(r"<#(\d+)>", chan, text).replace("**", "")


def _member(guild: discord.Guild, uid: int, level: int):
    """The member, or (for a bot owner who is not on the server) a stand-in that counts as a manager."""
    m = guild.get_member(uid)
    if m:
        return m
    if level >= ADMIN:
        return types.SimpleNamespace(id=uid, guild=guild, display_name="Owner", voice=None, bot=False,
                                     guild_permissions=types.SimpleNamespace(administrator=True, manage_guild=True))
    return None


def _track(d) -> M.Track | None:
    """A track sent by the browser: never trust it, only keep a link we accept."""
    if not isinstance(d, dict):
        return None
    url = str(d.get("url") or "")[:500]
    if not M.is_url(url) or not M.host_allowed(url):
        return None
    try:
        dur = max(0, min(int(d.get("duration") or 0), 86400))
    except (TypeError, ValueError):
        dur = 0
    thumb = str(d.get("thumb") or "")[:500]
    if thumb and not thumb.startswith("https://"):
        thumb = ""
    return M.Track(key=M.key_for(url), title=str(d.get("title") or "Unknown title")[:300], url=url, duration=dur, thumb=thumb)


def _tr(request, text: str, guild: discord.Guild | None = None) -> str:
    text = _plain(text, guild)
    return i18n.tr(text) if get_lang(request) == "fr" else text


def _fr(request) -> bool:
    return get_lang(request) == "fr"


_JS = Path(__file__).parent / "static" / "music.js"


@routes.get("/music-app.js")
async def music_js(request):
    """The page script, translated like the pages (a static file would stay in English)."""
    js = _JS.read_text(encoding="utf-8")
    if get_lang(request) == "fr":
        js = i18n.to_french("<script>" + js + "</script>")[len("<script>"):-len("</script>")]
    return web.Response(text=js, content_type="application/javascript", charset="utf-8",
                        headers={"Cache-Control": "no-cache", "Vary": "Cookie, Accept-Language"})


@routes.get("/guild/{gid}/music")
async def music_page(request):
    user, guild = await need_guild(request, MEMBER)
    return await render(request, "music.html", guild=guild, active="page_music", gid=guild.id)


@routes.get("/guild/{gid}/music/state")
async def music_state(request):
    user, guild = await need_guild(request, MEMBER)
    cog = bot_of(request).get_cog("Music")
    if not cog:
        return web.json_response({"error": "off"})
    member = _member(guild, int(user["id"]), request["level"])
    data = await cog.snapshot(guild, member)
    data["ts"] = time.time()
    return web.json_response(data, headers={"Cache-Control": "no-store"})


@routes.get("/guild/{gid}/music/library")
async def music_library(request):
    user, guild = await need_guild(request, MEMBER)
    bot, uid = bot_of(request), int(user["id"])
    return web.json_response({"likes": await MDB.likes(bot.db, guild.id, uid), "playlists": await MDB.playlists(bot.db, guild.id, uid)},
                             headers={"Cache-Control": "no-store"})


@routes.post("/guild/{gid}/music/act")
async def music_act(request):
    user, guild = await need_guild(request, MEMBER)
    s = await session_of(request)
    if not _csrf_ok(request, s):
        return web.json_response({"ok": False, "msg": "Invalid security token, reload the page."}, status=403)
    try:
        j = await request.json()
    except Exception:
        return web.json_response({"ok": False, "msg": "Bad request."}, status=400)
    bot, uid, level = bot_of(request), int(user["id"]), request["level"]
    cog = bot.get_cog("Music")
    if not cog:
        return web.json_response({"ok": False, "msg": "Music is not loaded on the bot."})
    member = _member(guild, uid, level)
    if member is None:
        return web.json_response({"ok": False, "msg": "You are not on this server."}, status=403)
    act = str(j.get("action") or "")
    ctx = {"cog": cog, "bot": bot, "guild": guild, "member": member, "uid": uid, "level": level}

    def out(ok: bool, msg: str, **extra):
        return web.json_response({"ok": ok, "msg": _tr(request, msg, guild), **extra})

    cfg = (await bot.settings.get(guild.id)).get("music") or {}
    needs_on = {"search", "add", "add_like", "add_playlist", "join"}
    if act in needs_on and not cfg.get("enabled", True):
        return out(False, "Music is turned off on this server.")

    # ---------------------------------------------------------- finding and adding
    if act == "search":
        q = str(j.get("q") or "").strip()[:200]
        if not q:
            return out(False, "Type something to search.")
        if _slow(uid, "search", 1.5):
            return out(False, "Slow down a little.")
        try:
            res = await M.search(q, 6)
        except M.MusicError as e:
            return out(False, str(e))
        return web.json_response({"ok": True, "results": [t.public() for t in res if not t.live]})
    if act == "add":
        q = str(j.get("q") or "").strip()[:500]
        if not q:
            return out(False, "Type a song or paste a link.")
        if _slow(uid, "add", 1.5):
            return out(False, "Slow down a little.")
        ok, msg = await cog.add_query(guild, member, q, None)
        return out(ok, msg)
    if act == "add_track":
        t = _track(j.get("track"))
        if not t:
            return out(False, "That track can't be added.")
        if _slow(uid, "add", 1.0):
            return out(False, "Slow down a little.")
        ok, msg = await cog.enqueue(guild, member, [t], None)
        return out(ok, msg)
    if act == "add_like":
        t = await MDB.like_track(bot.db, guild.id, uid, str(j.get("key") or ""))
        if not t:
            return out(False, "That track is not in your likes.")
        ok, msg = await cog.enqueue(guild, member, [t], None)
        return out(ok, msg)
    if act == "add_likes":
        rows = (await MDB.likes(bot.db, guild.id, uid))[:50]
        if not rows:
            return out(False, "You have no liked tracks yet.")
        ok, msg = await cog.enqueue(guild, member, [M.Track(key=r["key"], title=r["title"], url=r["url"], duration=r["duration"], thumb=r["thumb"]) for r in rows], None)
        return out(ok, msg)
    if act == "add_playlist":
        try:
            got = await MDB.playlist_tracks(bot.db, guild.id, uid, int(j.get("id")))
        except (TypeError, ValueError):
            got = None
        if not got or not got[1]:
            return out(False, "That playlist is empty or does not exist.")
        ok, msg = await cog.enqueue(guild, member, got[1], None)
        return out(ok, msg)

    # ---------------------------------------------------------- controls
    if act == "ctl":
        op = str(j.get("op") or "")
        if op not in ("pause", "resume", "skip", "stop", "clear", "shuffle", "loop", "volume", "remove", "jump"):
            return out(False, "Unknown action.")
        ok, msg = await cog.do(guild, member, op, j.get("arg"))
        return out(ok, msg)
    if act == "join":
        ok, msg = await cog.join_me(guild, member)
        return out(ok, msg)
    if act == "leave":
        denied = cog.can_control(guild, member)
        if denied:
            return out(False, denied)
        await cog.leave(guild)
        return out(True, "I left the voice channel.")
    if act == "like":
        ok, msg = await cog.like_current(guild, member)
        return out(ok, msg)

    # ---------------------------------------------------------- owners
    if act in ("forcejoin", "forceleave"):
        if level < ADMIN:
            return out(False, "Only the owners can do that.")
        if act == "forcejoin":
            try:
                cid = int(j.get("channel"))
            except (TypeError, ValueError):
                return out(False, "Choose a voice channel.")
            ok, msg = await cog.force_join(guild, member, cid)
        else:
            ok, msg = await cog.force_leave(guild, member)
        return out(ok, msg)

    # ---------------------------------------------------------- likes and playlists
    if act == "like_add":
        t = _track(j.get("track"))
        if not t:
            return out(False, "That track can't be saved.")
        ok, msg = await MDB.like(bot.db, guild.id, uid, t)
        return out(ok, msg)
    if act == "unlike":
        done = await MDB.unlike(bot.db, guild.id, uid, str(j.get("key") or ""))
        return out(done, "Removed from your likes." if done else "Not found.")
    if act == "pl_create":
        pid, msg = await MDB.create_playlist(bot.db, guild.id, uid, str(j.get("name") or ""))
        return out(pid is not None, msg, id=pid)
    if act == "pl_delete":
        try:
            done = await MDB.delete_playlist(bot.db, guild.id, uid, int(j.get("id")))
        except (TypeError, ValueError):
            done = False
        return out(done, "Playlist deleted." if done else "Playlist not found.")
    if act == "pl_add":
        try:
            pid = int(j.get("id"))
        except (TypeError, ValueError):
            return out(False, "Playlist not found.")
        if j.get("track") == "now":
            pl = cog.players.get(guild.id)
            if cog.can_control(guild, member) and not cog.is_manager(member):
                return out(False, "Join my voice channel to save what is playing.")
            t = pl.queue.current if pl else None
        else:
            t = _track(j.get("track"))
        if not t:
            return out(False, "That track can't be saved.")
        ok, msg = await MDB.add_item(bot.db, guild.id, uid, pid, t)
        return out(ok, msg)
    if act == "pl_remove":
        try:
            done = await MDB.remove_item(bot.db, guild.id, uid, int(j.get("id")), int(j.get("item")))
        except (TypeError, ValueError):
            done = False
        return out(done, "Removed from the playlist." if done else "Not found.")
    return out(False, "Unknown action.")
