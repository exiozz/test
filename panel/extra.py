"""Extra panel pages: devlogs, announcements, socials, applications, appeals, invites, levels, staff stats."""
from __future__ import annotations

import json
from datetime import timedelta

import discord
from aiohttp import web
from sqlalchemy import delete, func, select

from bot import config
from bot.db import Announcement, Appeal, Application, DevlogPost, ModCase, Report, SocialFeed, StickyMessage, UserXP, utcnow
from bot.utils.helpers import parse_color
from bot.utils.times import paris_input_to_utc, utc_to_paris_input, utc_to_paris_text

from .app import ADMIN, MEMBER, STAFF, bot_of, flash, need_guild, need_user, options, read_form, render, routes

SEC_KEYS = [("new", "✨", "New"), ("improved", "⚡", "Improvements"), ("fixed", "🐛", "Fixes"),
            ("balance", "⚖️", "Balance"), ("removed", "🗑️", "Removals")]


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
    data = await bot_of(request).settings.get(guild.id)
    rb = data["roblox"]
    roblox = bot_of(request).get_cog("Roblox")
    games = [g["name"] for g in (roblox.games.get(guild.id, []) if roblox else [])]
    auto = {"on": bool(rb["auto_draft"]), "followed": len(rb["games"]), "watching": len(rb.get("state", {})),
            "channel": bool(data["devlog"]["channel"])}
    return await render(request, "devlog_list.html", guild=guild, posts=posts, name=namer(guild), when=utc_to_paris_text,
                        games=games, auto=auto, active="page_devlog")


async def _editor(request, post: DevlogPost | None):
    user, guild = await need_guild(request)
    bot = bot_of(request)
    cfg = (await bot.settings.get(guild.id))["devlog"]
    roblox = bot.get_cog("Roblox")
    games = [g["name"] for g in (roblox.games.get(guild.id, []) if roblox else [])]
    if post is None:
        post = DevlogPost(guild_id=guild.id, status="draft", title="", version="",
                          game=(request.query.get("game") or cfg.get("default_game", ""))[:100], summary="",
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
        msg, kind = "Devlog saved.", "ok"
        if do == "schedule":
            when = paris_input_to_utc(str(form.get("publish_at", "")))
            if not when or when <= utcnow() + timedelta(seconds=30):
                msg, kind = "Pick a publishing date in the future (Paris time).", "err"
                post.status = "published" if post.status == "published" else "draft"
            elif not post.title:
                msg, kind = "Add a title before scheduling.", "err"
            else:
                post.status, post.publish_at = "scheduled", when
                msg = f"Scheduled for {utc_to_paris_text(when)} (Paris time)."
        elif post.status == "scheduled":
            post.status, post.publish_at = "draft", None
        await s.commit()
        await s.refresh(post)
        pid = post.id
    if do in ("publish", "update"):
        err = await bot.get_cog("Devlog").publish(pid)
        msg, kind = (err, "err") if err else ("Devlog posted on Discord." if do == "publish" else "Discord message updated.", "ok")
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
    await flash(request, "ok", "Devlog deleted.")
    raise web.HTTPFound(f"/guild/{guild.id}/devlog")


# ================================================================== scheduled announcements
@routes.get("/guild/{gid}/announcements")
async def announcements_page(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(select(Announcement).where(Announcement.guild_id == guild.id).order_by(Announcement.id.desc()).limit(60))).all()
    edit = None
    if str(request.query.get("edit", "")).isdigit():
        edit = next((r for r in rows if r.id == int(request.query["edit"])), None)
    return await render(request, "announcements.html", guild=guild, rows=rows, opts=options(guild), when=utc_to_paris_text,
                        edit=edit, edit_when=utc_to_paris_input(edit.next_at) if edit else "", active="announcements")


@routes.post("/guild/{gid}/announcements/{op}")
async def announcements_op(request):
    user, guild = await need_guild(request)
    form = await read_form(request)
    bot, op = bot_of(request), request.match_info["op"]
    cog = bot.get_cog("Announcements")
    msg, kind = "Done.", "ok"
    async with bot.db.session() as s:
        if op == "create":
            ch = valid_id(guild, "channel", form.get("channel"))
            body = str(form.get("body", "")).strip()
            if not ch or not body:
                msg, kind = "Pick a channel and write a message.", "err"
            else:
                when = paris_input_to_utc(str(form.get("when", ""))) or utcnow()
                rep = form.get("repeat") if form.get("repeat") in ("none", "daily", "weekly") else "none"
                img = str(form.get("image_url", "")).strip()
                s.add(Announcement(guild_id=guild.id, channel_id=ch, title=str(form.get("title", ""))[:150], body=body[:3500],
                                   image_url=img[:500] if img.startswith("https://") else "",
                                   color=f"#{parse_color(str(form.get('color', '#8F7CFF'))):06X}",
                                   ping_role_id=valid_id(guild, "role", form.get("role")), repeat=rep, next_at=when,
                                   author_id=int(user["id"])))
                msg = "Announcement scheduled." if when > utcnow() else "Announcement being sent."
        else:
            a = await s.get(Announcement, int(form.get("id", 0) or 0))
            if not a or a.guild_id != guild.id:
                raise web.HTTPNotFound()
            if op == "update":
                ch = valid_id(guild, "channel", form.get("channel"))
                body = str(form.get("body", "")).strip()
                if not ch or not body:
                    await flash(request, "err", "Pick a channel and write a message.")
                    raise web.HTTPFound(f"/guild/{guild.id}/announcements?edit={a.id}")
                a.channel_id, a.body = ch, body[:3500]
                a.title = str(form.get("title", ""))[:150]
                img = str(form.get("image_url", "")).strip()
                a.image_url = img[:500] if img.startswith("https://") else ""
                a.color = f"#{parse_color(str(form.get('color', '#8F7CFF'))):06X}"
                a.ping_role_id = valid_id(guild, "role", form.get("role"))
                a.repeat = form.get("repeat") if form.get("repeat") in ("none", "daily", "weekly") else "none"
                when = paris_input_to_utc(str(form.get("when", "")))
                if when:
                    a.next_at = when
                    if when > utcnow():
                        a.active = True
                msg = "Announcement updated."
            elif op == "send":
                err = await cog.send(a)
                msg, kind = (err, "err") if err else ("Sent now.", "ok")
                if not err:
                    a.sent_count += 1
            elif op == "toggle":
                a.active = not a.active
                if a.active and a.next_at < utcnow():
                    a.next_at = utcnow() + timedelta(minutes=1)
                msg = "Announcement resumed." if a.active else "Announcement paused."
            elif op == "delete":
                await s.delete(a)
                msg = "Announcement deleted."
        await s.commit()
    await flash(request, kind, msg)
    raise web.HTTPFound(f"/guild/{guild.id}/announcements")


# ================================================================== social networks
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
    msg, kind = "Done.", "ok"
    if op == "add":
        ch = valid_id(guild, "channel", form.get("channel"))
        k = form.get("kind")
        if not ch or k not in ("youtube", "twitch", "rss") or not str(form.get("ref", "")).strip():
            msg, kind = "Pick the platform, the link and the channel.", "err"
        else:
            feed, err = await bot.get_cog("Socials").add_feed(guild.id, k, str(form["ref"]), ch, valid_id(guild, "role", form.get("role")),
                                                              str(form.get("template", ""))[:400])
            msg, kind = (err, "err") if err else (f"\"{feed.label}\" will be announced in #{guild.get_channel(ch).name}.", "ok")
            if not err:
                data = await bot.settings.get(guild.id)
                if not data["socials"]["enabled"]:
                    data["socials"]["enabled"] = True
                    await bot.settings.save(guild.id, data)
    elif op == "delete":
        async with bot.db.session() as s:
            await s.execute(delete(SocialFeed).where(SocialFeed.id == int(form.get("id", 0) or 0), SocialFeed.guild_id == guild.id))
            await s.commit()
        msg = "Channel removed."
    await flash(request, kind, msg)
    raise web.HTTPFound(f"/guild/{guild.id}/socials")


# ================================================================== candidatures
@routes.get("/guild/{gid}/applications")
async def applications_page(request):
    user, guild = await need_guild(request, STAFF)
    st = request.query.get("status", "pending")
    q = select(Application).where(Application.guild_id == guild.id)
    if st in ("pending", "accepted", "refused"):
        q = q.where(Application.status == st)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(q.order_by(Application.id.desc()).limit(100))).all()
    return await render(request, "applications.html", guild=guild, rows=rows, st=st, name=namer(guild), when=utc_to_paris_text, active="page_applications")


@routes.get("/guild/{gid}/applications/{aid}")
async def application_page(request):
    user, guild = await need_guild(request, STAFF)
    async with bot_of(request).db.session() as s:
        app = await s.get(Application, int(request.match_info["aid"]))
    if not app or app.guild_id != guild.id:
        raise web.HTTPNotFound()
    return await render(request, "application.html", guild=guild, app=app, name=namer(guild), when=utc_to_paris_text,
                        member=guild.get_member(app.user_id), active="page_applications")


@routes.post("/guild/{gid}/applications/{aid}/decide")
async def application_decide(request):
    user, guild = await need_guild(request, STAFF)
    form = await read_form(request)
    bot = bot_of(request)
    async with bot.db.session() as s:
        app = await s.get(Application, int(request.match_info["aid"]))
    if not app or app.guild_id != guild.id:
        raise web.HTTPNotFound()
    accept = form.get("decision") == "accept"
    res = await bot.get_cog("Applications").apply_decision(guild, app, accept, int(user["id"]), str(form.get("note", ""))[:500])
    await flash(request, "err" if res and "already" in res else "ok", res or ("Application accepted." if accept else "Application refused."))
    raise web.HTTPFound(f"/guild/{guild.id}/applications/{app.id}")


@routes.post("/guild/{gid}/applications/{aid}/delete")
async def application_delete(request):
    """Removes an application from the list (and its card in the review channel). Does not touch the member or roles."""
    user, guild = await need_guild(request, STAFF)
    form = await read_form(request)
    bot = bot_of(request)
    async with bot.db.session() as s:
        app = await s.get(Application, int(request.match_info["aid"]))
        if not app or app.guild_id != guild.id:
            raise web.HTTPNotFound()
        ref = (app.review_channel_id, app.review_message_id, app.id, app.user_id, app.type_label)
        await s.delete(app)
        await s.commit()
    ch = guild.get_channel(ref[0] or 0)
    if ch and ref[1]:
        try:
            await ch.get_partial_message(ref[1]).delete()
        except discord.HTTPException:
            pass
    await bot.send_log(guild, f"🗑️ Application #{ref[2]} deleted", f"**Applicant:** <@{ref[3]}> • {ref[4]}", f"**By:** <@{user['id']}>",
                       color=0xED4245, mod=True)
    await flash(request, "ok", "Application deleted.")
    back = str(form.get("back", "") or "")
    raise web.HTTPFound(f"/guild/{guild.id}/applications" + (f"?status={back}" if back in ("pending", "accepted", "refused", "all") else ""))


# ================================================================== sanction appeals
@routes.get("/guild/{gid}/appeals")
async def appeals_page(request):
    user, guild = await need_guild(request, STAFF)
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
    user, guild = await need_guild(request, STAFF)
    form = await read_form(request)
    err = await bot_of(request).get_cog("Appeals").decide(guild, int(request.match_info["aid"]), form.get("decision") == "accept", int(user["id"]))
    await flash(request, "err" if err else "ok", err or "Decision saved and member notified.")
    raise web.HTTPFound(f"/guild/{guild.id}/appeals")


# ================================================================== public appeal page (banned members cannot DM the bot)
async def appeal_cases(bot, uid: int) -> list[dict]:
    """Sanctions of this member that can still be appealed, on every server where appeals are open."""
    out = []
    for guild in bot.guilds:
        data = await bot.settings.get(guild.id)
        cfg = data["appeals"]
        if not cfg["enabled"] or not cfg["channel"]:
            continue
        async with bot.db.session() as s:
            cases = (await s.scalars(select(ModCase).where(ModCase.guild_id == guild.id, ModCase.user_id == uid,
                                                           ModCase.action.in_(cfg["actions"])).order_by(ModCase.id.desc()).limit(10))).all()
            done = set((await s.scalars(select(Appeal.case_id).where(Appeal.guild_id == guild.id, Appeal.user_id == uid))).all())
        for c in cases:
            if c.id in done or (c.action == "warn" and not c.active):
                continue
            if c.action == "ban":
                try:
                    await guild.fetch_ban(discord.Object(uid))
                except discord.NotFound:
                    continue
                except discord.HTTPException:
                    pass
            elif c.action == "timeout":
                m = guild.get_member(uid)
                if not (m and m.is_timed_out()):
                    continue
            out.append({"guild": guild, "case": c, "when": utc_to_paris_text(c.created_at)})
            break                                   # only the latest sanction per server
    return out


@routes.get("/appeal")
async def appeal_page(request):
    user = await need_user(request)
    items = await appeal_cases(bot_of(request), int(user["id"]))
    return await render(request, "appeal_public.html", guild=None, items=items)


@routes.post("/appeal/submit")
async def appeal_submit(request):
    user = await need_user(request)
    f = await read_form(request)
    bot = bot_of(request)
    try:
        gid, cid = int(f.get("guild", 0)), int(f.get("case", 0))
    except ValueError:
        raise web.HTTPBadRequest()
    text = str(f.get("text", "")).strip()
    if len(text) < 20:
        await flash(request, "err", "Please explain in at least 20 characters.")
        raise web.HTTPFound("/appeal")
    if not any(i["guild"].id == gid and i["case"].id == cid for i in await appeal_cases(bot, int(user["id"]))):
        await flash(request, "err", "This sanction cannot be appealed.")
        raise web.HTTPFound("/appeal")
    try:
        discord_user = await bot.fetch_user(int(user["id"]))
    except discord.HTTPException:
        await flash(request, "err", "Could not reach Discord, try again.")
        raise web.HTTPFound("/appeal")
    err = await bot.get_cog("Appeals").submit(discord_user, gid, cid, text[:1500])
    await flash(request, "err" if err else "ok", err or "Your appeal has been sent to the team. You will get the answer by DM if possible.")
    raise web.HTTPFound("/appeal")


# ================================================================== member reports
@routes.get("/guild/{gid}/reports")
async def reports_page(request):
    user, guild = await need_guild(request, STAFF)
    st = request.query.get("status", "open")
    q = select(Report).where(Report.guild_id == guild.id)
    if st in ("open", "handled", "dismissed"):
        q = q.where(Report.status == st)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(q.order_by(Report.id.desc()).limit(100))).all()
        n_open = await s.scalar(select(func.count()).select_from(Report).where(Report.guild_id == guild.id, Report.status == "open"))
    cfg = (await bot_of(request).settings.get(guild.id))["support"]
    return await render(request, "reports.html", guild=guild, rows=rows, st=st, n_open=n_open, cfg=cfg, name=namer(guild),
                        when=utc_to_paris_text, active="reports")


@routes.post("/guild/{gid}/reports/{rid}/resolve")
async def report_resolve(request):
    user, guild = await need_guild(request, STAFF)
    form = await read_form(request)
    d = form.get("decision")
    if d == "delete":
        async with bot_of(request).db.session() as s:
            row = await s.get(Report, int(request.match_info["rid"]))
            if row and row.guild_id == guild.id:
                await s.delete(row)
                await s.commit()
        await flash(request, "ok", "Report deleted.")
    else:
        err = await bot_of(request).get_cog("Support").resolve(guild, int(request.match_info["rid"]), d == "handle",
                                                                 int(user["id"]), str(form.get("note", ""))[:500])
        await flash(request, "err" if err else "ok", err or "Report saved.")
    raise web.HTTPFound(f"/guild/{guild.id}/reports")


# ================================================================== sticky messages
@routes.get("/guild/{gid}/sticky")
async def sticky_page(request):
    user, guild = await need_guild(request)
    async with bot_of(request).db.session() as s:
        rows = (await s.scalars(select(StickyMessage).where(StickyMessage.guild_id == guild.id).order_by(StickyMessage.id))).all()
    chname = {c.id: f"#{c.name}" for c in guild.text_channels}
    return await render(request, "sticky.html", guild=guild, rows=rows, chname=chname, opts=options(guild), active="sticky")


@routes.post("/guild/{gid}/sticky/save")
async def sticky_save(request):
    user, guild = await need_guild(request)
    f = await read_form(request)
    rid = int_or_none(f.get("id"))
    data = {"channel_id": f.get("channel"), "title": f.get("title", ""), "content": f.get("content", ""), "style": f.get("style"),
            "mode": f.get("mode"), "color": f.get("color") or "#8F7CFF", "image_url": f.get("image_url", ""),
            "delay": f.get("delay", 3), "enabled": f.get("enabled") == "1"}
    err, _ = await bot_of(request).get_cog("Sticky").save(guild, data, rid)
    await flash(request, "err" if err else "ok", err or "Sticky message saved and posted.")
    raise web.HTTPFound(f"/guild/{guild.id}/sticky")


@routes.post("/guild/{gid}/sticky/{sid}/{action}")
async def sticky_action(request):
    user, guild = await need_guild(request)
    await read_form(request)
    cog, sid, action = bot_of(request).get_cog("Sticky"), int(request.match_info["sid"]), request.match_info["action"]
    if action == "delete":
        ok = await cog.delete(guild, sid)
        await flash(request, "ok" if ok else "err", "Sticky message deleted." if ok else "Sticky message not found.")
    elif action == "repost":
        err = await cog.post(sid)
        await flash(request, "err" if err else "ok", err or "Message posted again.")
    raise web.HTTPFound(f"/guild/{guild.id}/sticky")


# ================================================================== classements
@routes.get("/guild/{gid}/invites")
async def invites_page(request):
    user, guild = await need_guild(request, STAFF)
    bot = bot_of(request)
    cfg = (await bot.settings.get(guild.id))["invites"]
    board = await bot.get_cog("Invites").leaderboard(guild.id, cfg["fake_days"], 100)
    return await render(request, "invites.html", guild=guild, board=board, cfg=cfg, name=namer(guild), active="page_invites")


@routes.get("/guild/{gid}/levels")
async def levels_page(request):
    user, guild = await need_guild(request, MEMBER)
    from bot.cogs.levels import progress
    bot = bot_of(request)
    rows = await bot.get_cog("Levels").top(guild.id, 100)
    async with bot.db.session() as s:
        total = await s.scalar(select(func.count()).select_from(UserXP).where(UserXP.guild_id == guild.id, UserXP.xp > 0)) or 0
    from bot.cogs.streaks import effective
    from bot.utils.times import paris_today, paris_yesterday
    streaks = await bot.get_cog("Streaks").top(guild.id, 20)
    t, y = paris_today(), paris_yesterday()
    return await render(request, "levels.html", guild=guild, rows=rows, total=total, name=namer(guild), progress=progress,
                        streaks=[(r, effective(r, t, y)) for r in streaks], active="page_levels")


@routes.get("/guild/{gid}/staff")
async def staff_page(request):
    user, guild = await need_guild(request)
    from bot.cogs.staffstats import PERIODS, collect
    bot = bot_of(request)
    per = request.query.get("p", "30")
    per = per if per in PERIODS else "30"
    rows = await collect(bot.db, guild.id, PERIODS[per][1], {bot.user.id} if bot.user else set())
    return await render(request, "staff.html", guild=guild, rows=rows, periods=PERIODS, per=per, name=namer(guild), active="staff")


# ================================================================== bot profile (owners only)
async def need_owner(request):
    from .app import need_user
    user = await need_user(request)
    if int(user["id"]) not in config.OWNER_IDS:
        raise web.HTTPForbidden(text="Only the bot owners can edit the bot profile.")
    return user


@routes.get("/bot")
async def presence_page(request):
    await need_owner(request)
    from bot.cogs.presence import STATUSES, TYPES, VARIABLES
    cog = bot_of(request).get_cog("Presence")
    bot = bot_of(request)
    return await render(request, "presence.html", cfg=cog.cfg, statuses=STATUSES, types=TYPES, variables=VARIABLES,
                        preview=cog.current_text(), bot_name=bot.user.name if bot.user else "Bot", guild=None, active="page_presence")


@routes.post("/bot")
async def presence_save(request):
    await need_owner(request)
    form = await read_form(request)
    cog = bot_of(request).get_cog("Presence")
    await cog.save({"enabled": "enabled" in form, "status": form.get("status"), "type": form.get("type"),
                    "lines": str(form.get("lines", "")), "interval": form.get("interval"), "stream_url": form.get("stream_url", "")})
    await flash(request, "ok", "Bot profile saved and applied.")
    raise web.HTTPFound("/bot")
