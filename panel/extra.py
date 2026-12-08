"""Pages supplémentaires du panel : devlogs, annonces, réseaux, candidatures, appels, invitations, niveaux, stats du staff."""
from __future__ import annotations

import json
from datetime import timedelta

import discord
from aiohttp import web
from sqlalchemy import delete, func, select

from bot.db import Announcement, Appeal, Application, DevlogPost, ModCase, SocialFeed, UserXP, utcnow
from bot.utils.helpers import parse_color
from bot.utils.times import paris_input_to_utc, utc_to_paris_input, utc_to_paris_text

from .app import bot_of, flash, need_guild, options, read_form, render, routes

SEC_KEYS = [("new", "✨", "Nouveautés"), ("improved", "⚡", "Améliorations"), ("fixed", "🐛", "Corrections"),
            ("balance", "⚖️", "Équilibrage"), ("removed", "🗑️", "Retraits")]


def namer(guild: discord.Guild):
    def name(uid):
        m = guild.get_member(int(uid)) if uid else None
        return m.display_name if m else (str(uid) if uid else "—")
    return name


def int_or_none(v) -> int | None:
    v = str(v or "").strip()
    return int(v) if v.isdigit() and int(v) > 0 else None


def valid_id(guild: discord.Guild, kind: str, v) -> int | None:
    n = int_or_none(v)
    ok = {i for i, _ in options(guild)[kind]}
    return n if n in ok else None


# ================================================================== devlogs
@routes.get("/guild/{gid}/devlog")
async def devlog_list(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        posts = (await s.scalars(select(DevlogPost).where(DevlogPost.guild_id == guild.id).order_by(DevlogPost.id.desc()).limit(100))).all()
    return await render(request, "devlog_list.html", guild=guild, posts=posts, name=namer(guild), when=utc_to_paris_text, active="page_devlog")


async def _editor(request, post: DevlogPost | None):
    user, guild = await need_guild(request)
    bot = bot_of(request)
    cfg = (await bot.settings.get(guild.id))["devlog"]
    roblox = bot.get_cog("Roblox")
    games = [g["name"] for g in (roblox.games.get(guild.id, []) if roblox else [])]
    if post is None:
        post = DevlogPost(guild_id=guild.id, status="draft", title="", version="", game=cfg.get("default_game", ""), summary="",
                          sections="{}", notes="", image_url="")
    return await render(request, "devlog_edit.html", guild=guild, post=post, parts=post.parts, secs=SEC_KEYS, cfg=cfg, games=games,
                        opts=options(guild), schedule=utc_to_paris_input(post.publish_at), active="page_devlog")


@routes.get("/guild/{gid}/devlog/new")
async def devlog_new(request):
    return await _editor(request, None)


@routes.get("/guild/{gid}/devlog/{pid}")
async def devlog_edit(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        post = await s.get(DevlogPost, int(request.match_info["pid"]))
    if not post or post.guild_id != guild.id:
        raise web.HTTPNotFound()
    return await _editor(request, post)


@routes.post("/guild/{gid}/devlog/save")
async def devlog_save(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot = bot_of(request)
    do = form.get("do", "save")
    pid = int_or_none(form.get("id"))
    ping_raw = str(form.get("ping", ""))
    ping = 0 if ping_raw == "none" else valid_id(guild, "role", ping_raw)
    sections = {k: str(form.get(f"sec_{k}", ""))[:2500] for k, _, _ in SEC_KEYS}
    async with bot.db.session() as s:
        post = await s.get(DevlogPost, pid) if pid else None
        if pid and (not post or post.guild_id != guild.id):
            raise web.HTTPNotFound()
        if post is None:
            post = DevlogPost(guild_id=guild.id, author_id=int(user["id"]))
            s.add(post)
        post.title = str(form.get("title", "")).strip()[:150]
        post.version = str(form.get("version", "")).strip()[:40]
        post.game = str(form.get("game", "")).strip()[:100]
        post.summary = str(form.get("summary", ""))[:1500]
        post.sections = json.dumps(sections, ensure_ascii=False)
        post.notes = str(form.get("notes", ""))[:1000]
        img = str(form.get("image_url", "")).strip()
        post.image_url = img[:500] if img.startswith("https://") else ""
        post.channel_id = valid_id(guild, "channel", form.get("channel")) if post.status != "published" else post.channel_id
        post.ping_role_id = ping
        post.updated_at = utcnow()
        msg, kind = "Devlog enregistré.", "ok"
        if do == "schedule":
            when = paris_input_to_utc(str(form.get("publish_at", "")))
            if not when or when <= utcnow() + timedelta(seconds=30):
                msg, kind = "Choisis une date de publication dans le futur (heure de Paris).", "err"
                post.status = "published" if post.status == "published" else "draft"
            elif not post.title:
                msg, kind = "Ajoute un titre avant de programmer.", "err"
            else:
                post.status, post.publish_at = "scheduled", when
                msg = f"Programmé pour le {utc_to_paris_text(when)} (heure de Paris)."
        elif post.status == "scheduled":
            post.status, post.publish_at = "draft", None
        await s.commit()
        await s.refresh(post)
        pid = post.id
    if do in ("publish", "update"):
        err = await bot.get_cog("Devlog").publish(pid)
        msg, kind = (err, "err") if err else ("Devlog publié sur Discord." if do == "publish" else "Message Discord mis à jour.", "ok")
    await flash(request, kind, msg)
    raise web.HTTPFound(f"/guild/{guild.id}/devlog/{pid}")


@routes.post("/guild/{gid}/devlog/{pid}/delete")
async def devlog_delete(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot = bot_of(request)
    async with bot.db.session() as s:
        post = await s.get(DevlogPost, int(request.match_info["pid"]))
        if not post or post.guild_id != guild.id:
            raise web.HTTPNotFound()
        if "del_msg" in form and post.message_id:
            await bot.get_cog("Devlog").delete_message(post)
        await s.delete(post)
        await s.commit()
    await flash(request, "ok", "Devlog supprimé.")
    raise web.HTTPFound(f"/guild/{guild.id}/devlog")


# ================================================================== annonces programmées
@routes.get("/guild/{gid}/announcements")
async def announcements_page(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(select(Announcement).where(Announcement.guild_id == guild.id).order_by(Announcement.id.desc()).limit(60))).all()
    return await render(request, "announcements.html", guild=guild, rows=rows, opts=options(guild), when=utc_to_paris_text,
                        active="announcements")


@routes.post("/guild/{gid}/announcements/{op}")
async def announcements_op(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot, op = bot_of(request), request.match_info["op"]
    cog = bot.get_cog("Announcements")
    msg, kind = "Fait.", "ok"
    async with bot.db.session() as s:
        if op == "create":
            ch = valid_id(guild, "channel", form.get("channel"))
            body = str(form.get("body", "")).strip()
            if not ch or not body:
                msg, kind = "Choisis un salon et écris un message.", "err"
            else:
                when = paris_input_to_utc(str(form.get("when", ""))) or utcnow()
                rep = form.get("repeat") if form.get("repeat") in ("none", "daily", "weekly") else "none"
                img = str(form.get("image_url", "")).strip()
                s.add(Announcement(guild_id=guild.id, channel_id=ch, title=str(form.get("title", ""))[:150], body=body[:3500],
                                   image_url=img[:500] if img.startswith("https://") else "",
                                   color=f"#{parse_color(str(form.get('color', '#8F7CFF'))):06X}",
                                   ping_role_id=valid_id(guild, "role", form.get("role")), repeat=rep, next_at=when,
                                   author_id=int(user["id"])))
                msg = "Annonce programmée." if when > utcnow() else "Annonce en cours d'envoi."
        else:
            a = await s.get(Announcement, int(form.get("id", 0) or 0))
            if not a or a.guild_id != guild.id:
                raise web.HTTPNotFound()
            if op == "send":
                err = await cog.send(a)
                msg, kind = (err, "err") if err else ("Envoyée maintenant.", "ok")
                if not err:
                    a.sent_count += 1
            elif op == "toggle":
                a.active = not a.active
                if a.active and a.next_at < utcnow():
                    a.next_at = utcnow() + timedelta(minutes=1)
                msg = "Annonce activée." if a.active else "Annonce mise en pause."
            elif op == "delete":
                await s.delete(a)
                msg = "Annonce supprimée."
        await s.commit()
    await flash(request, kind, msg)
    raise web.HTTPFound(f"/guild/{guild.id}/announcements")


# ================================================================== réseaux sociaux
@routes.get("/guild/{gid}/socials")
async def socials_page(request):
    user, guild = await need_guild(request)
    from bot import config
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(select(SocialFeed).where(SocialFeed.guild_id == guild.id).order_by(SocialFeed.id))).all()
    return await render(request, "socials.html", guild=guild, rows=rows, opts=options(guild), twitch_ok=bool(config.TWITCH_CLIENT_ID and config.TWITCH_CLIENT_SECRET),
                        rsshub=config.RSSHUB_URL, active="page_socials")


@routes.post("/guild/{gid}/socials/{op}")
async def socials_op(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot, op = bot_of(request), request.match_info["op"]
    msg, kind = "Fait.", "ok"
    if op == "add":
        ch = valid_id(guild, "channel", form.get("channel"))
        k = form.get("kind")
        if not ch or k not in ("youtube", "twitch", "rss") or not str(form.get("ref", "")).strip():
            msg, kind = "Choisis la plateforme, le lien et le salon.", "err"
        else:
            feed, err = await bot.get_cog("Socials").add_feed(guild.id, k, str(form["ref"]), ch, valid_id(guild, "role", form.get("role")),
                                                              str(form.get("template", ""))[:400])
            msg, kind = (err, "err") if err else (f"« {feed.label} » sera annoncé dans #{guild.get_channel(ch).name}.", "ok")
            if not err:
                data = await bot.settings.get(guild.id)
                if not data["socials"]["enabled"]:
                    data["socials"]["enabled"] = True
                    await bot.settings.save(guild.id, data)
    elif op == "delete":
        async with bot.db.session() as s:
            await s.execute(delete(SocialFeed).where(SocialFeed.id == int(form.get("id", 0) or 0), SocialFeed.guild_id == guild.id))
            await s.commit()
        msg = "Chaîne retirée."
    await flash(request, kind, msg)
    raise web.HTTPFound(f"/guild/{guild.id}/socials")


# ================================================================== candidatures
@routes.get("/guild/{gid}/applications")
async def applications_page(request):
    user, guild = await need_guild(request)
    st = request.query.get("status", "pending")
    q = select(Application).where(Application.guild_id == guild.id)
    if st in ("pending", "accepted", "refused"):
        q = q.where(Application.status == st)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(q.order_by(Application.id.desc()).limit(100))).all()
    return await render(request, "applications.html", guild=guild, rows=rows, st=st, name=namer(guild), when=utc_to_paris_text, active="page_applications")


@routes.get("/guild/{gid}/applications/{aid}")
async def application_page(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        app = await s.get(Application, int(request.match_info["aid"]))
    if not app or app.guild_id != guild.id:
        raise web.HTTPNotFound()
    return await render(request, "application.html", guild=guild, app=app, name=namer(guild), when=utc_to_paris_text,
                        member=guild.get_member(app.user_id), active="page_applications")


@routes.post("/guild/{gid}/applications/{aid}/decide")
async def application_decide(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot = bot_of(request)
    async with bot.db.session() as s:
        app = await s.get(Application, int(request.match_info["aid"]))
    if not app or app.guild_id != guild.id:
        raise web.HTTPNotFound()
    accept = form.get("decision") == "accept"
    res = await bot.get_cog("Applications").apply_decision(guild, app, accept, int(user["id"]), str(form.get("note", ""))[:500])
    await flash(request, "err" if res and "déjà" in res else "ok", res or ("Candidature acceptée." if accept else "Candidature refusée."))
    raise web.HTTPFound(f"/guild/{guild.id}/applications/{app.id}")


# ================================================================== appels de sanction
@routes.get("/guild/{gid}/appeals")
async def appeals_page(request):
    user, guild = await need_guild(request)
    st = request.query.get("status", "pending")
    q = select(Appeal).where(Appeal.guild_id == guild.id)
    if st in ("pending", "accepted", "refused"):
        q = q.where(Appeal.status == st)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(q.order_by(Appeal.id.desc()).limit(100))).all()
        cases = {c.id: c for c in (await s.scalars(select(ModCase).where(ModCase.id.in_([a.case_id for a in rows] or [0])))).all()}
    return await render(request, "appeals.html", guild=guild, rows=rows, cases=cases, st=st, name=namer(guild), when=utc_to_paris_text, active="appeals")


@routes.post("/guild/{gid}/appeals/{aid}/decide")
async def appeal_decide(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    err = await bot_of(request).get_cog("Appeals").decide(guild, int(request.match_info["aid"]), form.get("decision") == "accept", int(user["id"]))
    await flash(request, "err" if err else "ok", err or "Décision enregistrée et membre prévenu.")
    raise web.HTTPFound(f"/guild/{guild.id}/appeals")


# ================================================================== classements
@routes.get("/guild/{gid}/invites")
async def invites_page(request):
    user, guild = await need_guild(request)
    bot = bot_of(request)
    cfg = (await bot.settings.get(guild.id))["invites"]
    board = await bot.get_cog("Invites").leaderboard(guild.id, cfg["fake_days"], 100)
    return await render(request, "invites.html", guild=guild, board=board, cfg=cfg, name=namer(guild), active="page_invites")


@routes.get("/guild/{gid}/levels")
async def levels_page(request):
    user, guild = await need_guild(request)
    from bot.cogs.levels import progress
    bot = bot_of(request)
    rows = await bot.get_cog("Levels").top(guild.id, 100)
    async with bot.db.session() as s:
        total = await s.scalar(select(func.count()).select_from(UserXP).where(UserXP.guild_id == guild.id, UserXP.xp > 0)) or 0
    return await render(request, "levels.html", guild=guild, rows=rows, total=total, name=namer(guild), progress=progress, active="page_levels")


@routes.get("/guild/{gid}/staff")
async def staff_page(request):
    user, guild = await need_guild(request)
    from bot.cogs.staffstats import PERIODS, collect
    bot = bot_of(request)
    per = request.query.get("p", "30")
    per = per if per in PERIODS else "30"
    rows = await collect(bot.db, guild.id, PERIODS[per][1], {bot.user.id} if bot.user else set())
    return await render(request, "staff.html", guild=guild, rows=rows, periods=PERIODS, per=per, name=namer(guild), active="staff")
