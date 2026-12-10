"""Os'Gestion web panel: Discord login (OAuth2), per-server settings, sanctions, tickets, roles, giveaways."""
from __future__ import annotations

import json
import logging
import secrets
from pathlib import Path
from urllib.parse import urlencode

import aiohttp
import aiohttp_jinja2
import aiohttp_session
import discord
import jinja2
from aiohttp import web
from aiohttp_session.cookie_storage import EncryptedCookieStorage
from sqlalchemy import select, func

from bot import config
from bot.db import Appeal, Application, DevlogPost, Giveaway, ModCase, RolePanel, Ticket
from bot.settings import get_path, set_path
from bot.utils.helpers import parse_color, parse_duration

from . import i18n, schema

log = logging.getLogger("osbot.panel")
HERE = Path(__file__).parent
API = "https://discord.com/api/v10"
INVITE_PERMS = 1 | 2 | 4 | 16 | 32 | 64 | 128 | 1024 | 2048 | 8192 | 16384 | 32768 | 65536 | (1 << 20) | (1 << 24) | 268435456 | (1 << 40) | (1 << 38) | (1 << 48)
routes = web.RouteTableDef()


# ================================================================== utilitaires
def bot_of(request) -> "discord.Client":
    return request.app["bot"]


async def session_of(request):
    return await aiohttp_session.get_session(request)


def avatar_url(u: dict) -> str:
    if u.get("avatar"):
        return f"https://cdn.discordapp.com/avatars/{u['id']}/{u['avatar']}.png?size=64"
    return "https://cdn.discordapp.com/embed/avatars/0.png"


def can_manage(bot, guild: discord.Guild | None, uid: int) -> bool:
    if uid in config.OWNER_IDS:
        return True
    if not guild:
        return False
    m = guild.get_member(uid)
    return bool(m and (guild.owner_id == uid or m.guild_permissions.administrator or m.guild_permissions.manage_guild))


def get_lang(request) -> str:
    """Panel language: 'fr' or 'en' (cookie, otherwise the browser language)."""
    c = request.cookies.get("lang")
    if c in ("fr", "en"):
        return c
    return "fr" if request.headers.get("Accept-Language", "").lower().startswith("fr") else "en"


async def render(request, template: str, /, **ctx):
    s = await session_of(request)
    if "csrf" not in s:
        s["csrf"] = secrets.token_urlsafe(24)
    flash = s.pop("flash", None)
    user = s.get("user")
    base = {"lang": get_lang(request), "user": user, "avatar": avatar_url(user) if user else None, "csrf": s["csrf"], "flash": flash,
            "brand": config.BRAND_NAME, "is_owner": bool(user and int(user["id"]) in config.OWNER_IDS), "sections": schema.SECTIONS, "groups": schema.GROUPS, "request": request}
    return aiohttp_jinja2.render_template(template, request, {**base, **ctx})


async def flash(request, kind: str, msg: str):
    (await session_of(request))["flash"] = [kind, msg]


async def need_user(request) -> dict:
    s = await session_of(request)
    if not s.get("user"):
        s["next"] = str(request.rel_url)
        raise web.HTTPFound("/login")
    return s["user"]


async def need_guild(request) -> tuple[dict, discord.Guild]:
    user = await need_user(request)
    try:
        gid = int(request.match_info["gid"])
    except (KeyError, ValueError):
        raise web.HTTPNotFound()
    guild = bot_of(request).get_guild(gid)
    if guild is None:
        raise web.HTTPServiceUnavailable(text="The bot is starting or is not on this server. Reload in a few seconds.")
    if not can_manage(bot_of(request), guild, int(user["id"])):
        raise web.HTTPForbidden(text="You do not have access to this server.")
    return user, guild


async def read_form(request) -> aiohttp.MultiDictProxy:
    form = await request.post()
    s = await session_of(request)
    if not secrets.compare_digest(str(form.get("csrf", "")), str(s.get("csrf", "x"))):
        raise web.HTTPForbidden(text="Invalid security token, reload the page.")
    return form


def options(guild: discord.Guild) -> dict:
    return {
        "channel": [(c.id, f"#{c.name}") for c in guild.text_channels],
        "voice": [(c.id, f"🔊 {c.name}") for c in guild.voice_channels],
        "category": [(c.id, c.name) for c in guild.categories],
        "role": [(r.id, r.name) for r in reversed(guild.roles)
                 if not r.is_default() and (not r.managed or r.is_premium_subscriber())],      # the Booster role is managed but useful (who can use the AI, required role...)
    }


def opt_key(ftype: str) -> str:
    return {"channels": "channel", "voices": "voice", "roles": "role"}.get(ftype, ftype)


# ================================================================== middlewares
@web.middleware
async def security_headers(request, handler):
    try:
        resp = await handler(request)
    except web.HTTPRedirection:
        raise
    except web.HTTPException as e:
        resp = await render(request, "error.html", code=e.status, message=e.text or e.reason)
        resp.set_status(e.status)
    if get_lang(request) == "fr" and resp.content_type == "text/html" and resp.text:
        resp.text = i18n.to_french(resp.text)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    resp.headers.setdefault("Content-Security-Policy",
                            "default-src 'self'; img-src 'self' https: data:; style-src 'self' 'unsafe-inline'; "
                            "font-src 'self'; script-src 'self' 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
    return resp


@routes.get("/lang/{code}")
async def set_lang(request):
    code = request.match_info["code"]
    if code not in ("fr", "en"):
        raise web.HTTPNotFound()
    ref = request.headers.get("Referer", "")
    base = f"{request.scheme}://{request.host}"
    target = ref[len(base):] if ref.startswith(base + "/") else "/"
    resp = web.HTTPFound(target if target.startswith("/") and not target.startswith("//") else "/")
    resp.set_cookie("lang", code, max_age=365 * 86400, samesite="Lax", httponly=True)
    raise resp


# ================================================================== authentification
@routes.get("/")
async def index(request):
    s = await session_of(request)
    if s.get("user"):
        raise web.HTTPFound("/dashboard")
    return await render(request, "login.html")


@routes.get("/login")
async def login(request):
    if not config.CLIENT_ID or not config.CLIENT_SECRET:
        raise web.HTTPServiceUnavailable(text="DISCORD_CLIENT_ID / DISCORD_CLIENT_SECRET missing from the .env file")
    s = await session_of(request)
    s["oauth_state"] = state = secrets.token_urlsafe(16)
    q = urlencode({"client_id": config.CLIENT_ID, "redirect_uri": f"{config.PANEL_URL}/callback", "response_type": "code",
                   "scope": "identify guilds", "state": state, "prompt": "none"})
    raise web.HTTPFound(f"https://discord.com/oauth2/authorize?{q}")


@routes.get("/callback")
async def callback(request):
    s = await session_of(request)
    code, state = request.query.get("code"), request.query.get("state")
    if not code or not state or state != s.pop("oauth_state", None):
        raise web.HTTPBadRequest(text="Invalid login, try again.")
    async with aiohttp.ClientSession() as http:
        async with http.post(f"{API}/oauth2/token", data={
                "client_id": config.CLIENT_ID, "client_secret": config.CLIENT_SECRET, "grant_type": "authorization_code",
                "code": code, "redirect_uri": f"{config.PANEL_URL}/callback"}) as r:
            tok = await r.json()
        if "access_token" not in tok:
            raise web.HTTPBadRequest(text="Discord refused the login (check the redirect URL in the developer portal).")
        headers = {"Authorization": f"Bearer {tok['access_token']}"}
        async with http.get(f"{API}/users/@me", headers=headers) as r:
            u = await r.json()
    s["user"] = {"id": u["id"], "name": u.get("global_name") or u["username"], "avatar": u.get("avatar")}
    s["csrf"] = secrets.token_urlsafe(24)
    raise web.HTTPFound(s.pop("next", "/dashboard"))


@routes.get("/logout")
async def logout(request):
    s = await session_of(request)
    s.invalidate()
    raise web.HTTPFound("/")


# ================================================================== tableau de bord
@routes.get("/dashboard")
async def dashboard(request):
    user = await need_user(request)
    bot, uid = bot_of(request), int(user["id"])
    guilds = [g for g in bot.guilds if can_manage(bot, g, uid)]
    invite = "https://discord.com/oauth2/authorize?" + urlencode({
        "client_id": config.CLIENT_ID, "scope": "bot applications.commands", "permissions": INVITE_PERMS})
    return await render(request, "dashboard.html", guilds=guilds, invite=invite)


@routes.get("/guild/{gid}")
async def guild_home(request):
    user, guild = await need_guild(request)
    db = bot_of(request).db
    async with db.session() as s:
        cases = await s.scalar(select(func.count()).select_from(ModCase).where(ModCase.guild_id == guild.id)) or 0
        warns = await s.scalar(select(func.count()).select_from(ModCase).where(ModCase.guild_id == guild.id, ModCase.active.is_(True))) or 0
        open_t = await s.scalar(select(func.count()).select_from(Ticket).where(Ticket.guild_id == guild.id, Ticket.status == "open")) or 0
        all_t = await s.scalar(select(func.count()).select_from(Ticket).where(Ticket.guild_id == guild.id)) or 0
        gws = await s.scalar(select(func.count()).select_from(Giveaway).where(Giveaway.guild_id == guild.id, Giveaway.ended.is_(False))) or 0
        apps = await s.scalar(select(func.count()).select_from(Application).where(Application.guild_id == guild.id, Application.status == "pending")) or 0
        apls = await s.scalar(select(func.count()).select_from(Appeal).where(Appeal.guild_id == guild.id, Appeal.status == "pending")) or 0
        drafts = await s.scalar(select(func.count()).select_from(DevlogPost).where(DevlogPost.guild_id == guild.id, DevlogPost.status.in_(("draft", "scheduled")))) or 0
    roblox = bot_of(request).get_cog("Roblox")
    stats = {"Members": guild.member_count, "Sanctions": cases, "Active warns": warns, "Open tickets": open_t,
             "Total tickets": all_t, "Running giveaways": gws, "Players in game": roblox.total_playing(guild.id) if roblox else 0,
             "Pending applications": apps, "Pending appeals": apls, "Draft devlogs": drafts}
    return await render(request, "guild_home.html", guild=guild, stats=stats, active="home")


# ================================================================== settings
@routes.get("/guild/{gid}/settings/{section}")
async def settings_page(request):
    user, guild = await need_guild(request)
    sec = schema.BY_ID.get(request.match_info["section"])
    if not sec:
        raise web.HTTPNotFound()
    data = await bot_of(request).settings.get(guild.id)
    values = {}
    for g in sec["groups"]:
        for f in g["fields"]:
            v = get_path(data, f["path"])
            if f["type"] == "warns":
                v = schema.warns_to_text(v or [])
            elif f["type"] == "tickettypes":
                v = schema.types_to_text(v or [])
            elif f["type"] == "apptypes":
                v = schema.apptypes_to_text(v or [], guild)
            elif f["type"] == "rewards":
                v = (sorted(v or [], key=lambda r: r.get("level", 0)) + [{}] * schema.REWARD_ROWS)[:schema.REWARD_ROWS]
            elif f["type"] == "lines":
                v = "\n".join(v or [])
            values[f["path"]] = v
    return await render(request, "settings.html", guild=guild, sec=sec, values=values, opts=options(guild),
                        opt_key=opt_key, active=sec["id"])


def parse_value(f: dict, form, valid: dict, current, guild=None):
    t, name = f["type"], f["path"]
    if t == "bool":
        return name in form
    if t == "int":
        try:
            n = int(str(form.get(name, "")).strip())
        except ValueError:
            return current
        return max(f.get("min", 0), min(f.get("max", 10**9), n))
    if t in ("text", "textarea"):
        return str(form.get(name, ""))[:4000 if t == "textarea" else 300]
    if t == "color":
        v = str(form.get(name, ""))
        return f"#{parse_color(v):06X}"
    if t == "select":
        v = form.get(name)
        return v if v in [c[0] for c in f["choices"]] else current
    if t in ("channel", "voice", "category", "role"):
        v = str(form.get(name, "")).strip()
        return int(v) if v.isdigit() and int(v) in valid[t] else None
    if t in ("channels", "voices", "roles"):
        ids = {int(x) for x in form.getall(name, []) if str(x).isdigit()}
        return sorted(ids & valid[opt_key(t)])
    if t == "lines":
        return [l.strip() for l in str(form.get(name, "")).splitlines() if l.strip()][:200]
    if t == "warns":
        return schema.text_to_warns(str(form.get(name, "")))
    if t == "tickettypes":
        parsed = schema.text_to_types(str(form.get(name, "")))
        return parsed or current
    if t == "apptypes":
        parsed = schema.text_to_apptypes(str(form.get(name, "")), guild)
        return parsed or current
    if t == "rewards":
        out, seen = [], set()
        for i in range(schema.REWARD_ROWS):
            lvl, rid = str(form.get(f"{name}__lvl_{i}", "")).strip(), str(form.get(f"{name}__role_{i}", "")).strip()
            if lvl.isdigit() and 1 <= int(lvl) <= 500 and rid.isdigit() and int(rid) in valid["role"] and int(lvl) not in seen:
                seen.add(int(lvl))
                out.append({"level": int(lvl), "role_id": int(rid)})
        return sorted(out, key=lambda r: r["level"])
    return current


@routes.post("/guild/{gid}/settings/{section}")
async def settings_save(request):
    user, guild = await need_guild(request)
    sec = schema.BY_ID.get(request.match_info["section"])
    if not sec:
        raise web.HTTPNotFound()
    form = await read_form(request)
    bot = bot_of(request)
    data = await bot.settings.get(guild.id)
    valid = {k: {i for i, _ in v} for k, v in options(guild).items()}
    for g in sec["groups"]:
        for f in g["fields"]:
            set_path(data, f["path"], parse_value(f, form, valid, get_path(data, f["path"]), guild))
    await bot.settings.save(guild.id, data)
    await flash(request, "ok", "Settings saved.")
    raise web.HTTPFound(f"/guild/{guild.id}/settings/{sec['id']}")


@routes.post("/guild/{gid}/action/{action}")
async def run_action(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot, action = bot_of(request), request.match_info["action"]
    back = form.get("back") or f"/guild/{guild.id}"
    if not back.startswith("/guild/"):
        back = f"/guild/{guild.id}"
    data = await bot.settings.get(guild.id)
    try:
        if action == "ticket_panel":
            cid = data["tickets"]["panel_channel"]
            ok = bool(cid) and await bot.get_cog("Tickets").post_panel(guild, cid)
            await flash(request, "ok" if ok else "err", "Panel posted." if ok else "Pick (and save) a valid panel channel.")
        elif action == "welcome_test":
            from bot.cogs.welcome import build_welcome
            ch = guild.get_channel(data["welcome"]["channel"] or 0)
            member = guild.get_member(int(user["id"]))
            if not ch or not member:
                await flash(request, "err", "Pick (and save) a welcome channel.")
            else:
                view, files = build_welcome(member, data["welcome"])
                await ch.send(view=view, files=files)
                await flash(request, "ok", f"Preview sent in #{ch.name}.")
        elif action == "rules_publish":
            err = await bot.get_cog("Rules").publish(guild)
            await flash(request, "err" if err else "ok", err or "Rules posted.")
        elif action == "roblox_refresh":
            cfg = data["roblox"]
            if cfg["channel"] and not cfg["enabled"]:
                cfg["enabled"] = True
                await bot.settings.save(guild.id, data)
            err = await bot.get_cog("Roblox").refresh_guild(guild, force=True)
            await flash(request, "err" if err else "ok", err or "Games board updated.")
        elif action == "applications_panel":
            err = await bot.get_cog("Applications").post_panel(guild)
            await flash(request, "err" if err else "ok", err or "Applications panel posted.")
        elif action == "support_test":
            sup = bot.get_cog("Support")
            member = guild.get_member(int(user["id"]))
            try:
                await (member or await bot.fetch_user(int(user["id"]))).send(
                    view=sup.help_view(guild, data["support"], data["tickets"], data["rules"]))
                await flash(request, "ok", "Help card sent to you in DM.")
            except discord.HTTPException:
                await flash(request, "err", "I could not DM you: allow direct messages from server members.")
        elif action == "ai_test":
            ai = bot.get_cog("AI")
            if not ai.has_key():
                await flash(request, "err", "GEMINI_API_KEY is missing from the bot's .env file.")
            else:
                text, err = await ai.generate("You are a test. Answer in one short sentence.",
                                              [{"role": "user", "parts": [{"text": "Say hello to the Os'Studio community."}]}], data["ai"])
                from bot.cogs.ai import NOTICES
                await flash(request, "err" if err else "ok", NOTICES.get(err, "Error.") if err else f"The AI works: {text[:150]}")
        elif action == "counting_reset":
            err = await bot.get_cog("Counting").reset_count(guild)
            await flash(request, "err" if err else "ok", err or "The count is back to 0.")
        elif action == "stats_build":
            n = await bot.get_cog("Stats").build(guild)
            await flash(request, "ok", f"{n} statistics channel(s) in place.")
        else:
            raise web.HTTPNotFound()
    except discord.HTTPException as e:
        await flash(request, "err", f"Discord refused: {e.text}")
    raise web.HTTPFound(back)


# ================================================================== sanctions
@routes.get("/guild/{gid}/cases")
async def cases_page(request):
    user, guild = await need_guild(request)
    q = request.query.get("user", "").strip()
    page = int(request.query["page"]) if request.query.get("page", "").isdigit() and int(request.query["page"]) > 0 else 1
    stmt = select(ModCase).where(ModCase.guild_id == guild.id)
    if q.isdigit():
        stmt = stmt.where(ModCase.user_id == int(q))
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(stmt.order_by(ModCase.id.desc()).limit(51).offset((page - 1) * 50))).all()

    def name(uid):
        m = guild.get_member(uid)
        return str(m) if m else str(uid)
    return await render(request, "cases.html", guild=guild, cases=rows[:50], more=len(rows) > 50, page=page, q=q,
                        name=name, mod_name=name, active="cases")


@routes.post("/guild/{gid}/cases/{cid}/revoke")
async def case_revoke(request):
    user, guild = await need_guild(request)
    await read_form(request)
    async with bot_of(request).db.session() as s:
        c = await s.get(ModCase, int(request.match_info["cid"]))
        if c and c.guild_id == guild.id and c.active:
            c.active = False
            await s.commit()
    await flash(request, "ok", "Warning removed.")
    raise web.HTTPFound(f"/guild/{guild.id}/cases")


# ================================================================== tickets
@routes.get("/guild/{gid}/tickets")
async def tickets_page(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(select(Ticket).where(Ticket.guild_id == guild.id).order_by(Ticket.id.desc()).limit(100))).all()
    def name(uid):
        m = guild.get_member(uid)
        return str(m) if m else str(uid)
    return await render(request, "tickets.html", guild=guild, tickets=rows, name=name, active="tickets")


@routes.get("/guild/{gid}/tickets/{tid}/transcript")
async def transcript(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        t = await s.get(Ticket, int(request.match_info["tid"]))
    if not t or t.guild_id != guild.id or not t.transcript:
        raise web.HTTPNotFound(text="No transcript for this ticket (still open?).")
    return web.Response(text=t.transcript, content_type="text/html", headers={
        "Content-Security-Policy": "sandbox; default-src 'none'; img-src https: data:; style-src 'unsafe-inline'",
        "X-Content-Type-Options": "nosniff"})


# ================================================================== role panels
@routes.get("/guild/{gid}/roles")
async def roles_page(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        panels = (await s.scalars(select(RolePanel).where(RolePanel.guild_id == guild.id).order_by(RolePanel.id))).all()
    return await render(request, "roles.html", guild=guild, panels=panels, opts=options(guild), active="roles")


@routes.get("/guild/{gid}/bulkroles")
async def bulkroles_page(request):
    user, guild = await need_guild(request)
    job = bot_of(request).get_cog("Roles").jobs.get(guild.id)
    return await render(request, "bulkroles.html", guild=guild, opts=options(guild), job=job, active="bulkroles",
                        role_of=lambda i: guild.get_role(i or 0))


@routes.post("/guild/{gid}/bulkroles/start")
async def bulkroles_start(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    cog = bot_of(request).get_cog("Roles")
    role = guild.get_role(int(form.get("role") or 0))
    source = guild.get_role(int(form.get("source") or 0))
    target = form.get("target") if form.get("target") in ("everyone", "with_role", "without_role") else "everyone"
    action = "remove" if form.get("action") == "remove" else "give"
    if not role:
        await flash(request, "err", "Choose the role to give or remove.")
    else:
        err, n = await cog.start_bulk(guild, role, target, source, action, bool(form.get("bots")), int(user["id"]))
        await flash(request, "err" if err else "ok", err or f"Started: {n} member(s) will be processed in the background.")
    raise web.HTTPFound(f"/guild/{guild.id}/bulkroles")


@routes.post("/guild/{gid}/roles/{op}")
async def roles_op(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot, op = bot_of(request), request.match_info["op"]
    cog = bot.get_cog("Roles")
    from bot.cogs.roles import role_problem
    msg, kind = "Done.", "ok"
    async with bot.db.session() as s:
        if op == "create":
            mode = form.get("mode") if form.get("mode") in ("buttons", "select", "reactions") else "buttons"
            s.add(RolePanel(guild_id=guild.id, mode=mode, title=str(form.get("title", "Choose your roles"))[:100] or "Choose your roles",
                            description=str(form.get("description", ""))[:1500], exclusive="exclusive" in form, entries="[]"))
            await s.commit()
            msg = "Panel created. Add roles, then post it."
        else:
            p = await s.get(RolePanel, int(form.get("panel", 0) or 0))
            if not p or p.guild_id != guild.id:
                raise web.HTTPNotFound()
            if op == "add":
                role = guild.get_role(int(form.get("role", 0) or 0))
                prob = role_problem(guild, role) if role else "Role not found."
                items = p.items
                if prob:
                    msg, kind = prob, "err"
                elif len(items) >= 25:
                    msg, kind = "Maximum 25 roles.", "err"
                else:
                    items = [i for i in items if i["role_id"] != role.id]
                    items.append({"role_id": role.id, "label": str(form.get("label", "") or role.name)[:80],
                                  "emoji": str(form.get("emoji", "")).strip() or None})
                    p.entries = json.dumps(items, ensure_ascii=False)
                    await s.commit()
                    msg = "Role added."
            elif op == "remove":
                rid = int(form.get("role", 0) or 0)
                p.entries = json.dumps([i for i in p.items if i["role_id"] != rid], ensure_ascii=False)
                await s.commit()
            elif op == "publish":
                ch = guild.get_channel(int(form.get("channel", 0) or 0))
                if not isinstance(ch, discord.TextChannel):
                    msg, kind = "Pick a channel.", "err"
                else:
                    await s.commit()
                    err = await cog.publish(p.id, ch)
                    msg, kind = (err, "err") if err else ("Panel posted.", "ok")
            elif op == "delete":
                ch = guild.get_channel(p.channel_id or 0)
                if ch and p.message_id:
                    try:
                        await ch.get_partial_message(p.message_id).delete()
                    except discord.HTTPException:
                        pass
                await s.delete(p)
                await s.commit()
                msg = "Panel deleted."
    if op in ("add", "remove") and kind == "ok":
        await cog.refresh(int(form.get("panel", 0)), guild)
    await flash(request, kind, msg)
    raise web.HTTPFound(f"/guild/{guild.id}/roles")


# ================================================================== giveaways
@routes.get("/guild/{gid}/giveaways")
async def giveaways_page(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(select(Giveaway).where(Giveaway.guild_id == guild.id).order_by(Giveaway.id.desc()).limit(50))).all()
    gcfg = (await bot_of(request).settings.get(guild.id))["giveaways"]
    return await render(request, "giveaways.html", guild=guild, giveaways=rows, opts=options(guild), active="giveaways",
                        ping_role=guild.get_role(gcfg.get("ping_role") or 0))


@routes.post("/guild/{gid}/giveaways/{op}")
async def giveaways_op(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot, op = bot_of(request), request.match_info["op"]
    cog = bot.get_cog("Giveaways")
    msg, kind = "Done.", "ok"
    try:
        if op == "create":
            ch = guild.get_channel(int(form.get("channel", 0) or 0))
            secs = parse_duration(str(form.get("duration", "")))
            prize = str(form.get("prize", "")).strip()
            if not isinstance(ch, discord.TextChannel) or not secs or secs < 10 or not prize:
                msg, kind = "Channel, prize and a valid duration (e.g. 2h, 3d) are required.", "err"
            else:
                role = int(form.get("role") or 0) or None
                need = max(0, min(100, int(form.get("invites") or 0)))
                if need and not await cog.invites_enabled(guild.id):
                    raise ValueError("Turn on Invites first (Team → Invites): the bot cannot count invites otherwise.")
                await cog.create(ch, prize, secs, max(1, min(20, int(form.get("winners") or 1))), role, int(user["id"]),
                                 str(form.get("description", ""))[:1500], need, bool(form.get("ping")))
                msg = "Giveaway started."
        else:
            async with bot.db.session() as s:
                g = await s.get(Giveaway, int(form.get("id", 0) or 0))
            if not g or g.guild_id != guild.id:
                raise web.HTTPNotFound()
            if op == "end" and not g.ended:
                await cog.finish(g)
            elif op == "reroll" and g.ended:
                await cog.finish(g, reroll=True)
            else:
                msg, kind = "Action not possible in this state.", "err"
    except discord.HTTPException as e:
        msg, kind = f"Discord refused: {e.text}", "err"
    except ValueError as e:
        msg, kind = str(e), "err"
    await flash(request, kind, msg)
    raise web.HTTPFound(f"/guild/{guild.id}/giveaways")


# ================================================================== startup
async def start_panel(bot) -> web.AppRunner:
    app = web.Application(client_max_size=1024 * 1024)
    app["bot"] = bot
    aiohttp_session.setup(app, EncryptedCookieStorage(config.SESSION_KEY, cookie_name="osbot_session", max_age=7 * 86400,
                                                      httponly=True, samesite="Lax", secure=config.PANEL_URL.startswith("https")))
    app.middlewares.append(security_headers)
    aiohttp_jinja2.setup(app, loader=jinja2.FileSystemLoader(HERE / "templates"), autoescape=True)
    from . import extra  # noqa: F401  (registers the extra routes)
    from . import site_api  # noqa: F401  (API used by the website)
    app.add_routes(routes)
    app.router.add_static("/static/", HERE / "static", append_version=True)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, config.PANEL_HOST, config.PANEL_PORT).start()
    return runner
