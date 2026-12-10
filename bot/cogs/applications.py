"""Applications (staff, testers, content creators...): private questions, team review."""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete, select

from .. import ui
from ..db import AppDraft, Application, utcnow
from ..utils.helpers import channel_name, trunc

log = logging.getLogger("osbot.apps")
STATUS = {"pending": ("🕓 Pending", ui.WARN), "accepted": ("✅ Accepted", ui.OK), "refused": ("❌ Refused", ui.BAD)}


def can_review(member: discord.Member, cfg: dict) -> bool:
    p = member.guild_permissions
    return p.administrator or p.manage_guild or bool(set(cfg["reviewer_roles"]) & {r.id for r in member.roles})


def qa_text(app: Application, budget: int = 3200) -> str:
    qa = app.qa
    per = max(200, budget // max(1, len(qa)))
    return "\n\n".join(f"**{i}. {trunc(x['q'].replace('**', '').replace('`', ''), 120)}**\n{trunc(x['a'], per - 140)}"
                       for i, x in enumerate(qa, 1))


def review_view(app: Application, user: discord.abc.User | None, cfg: dict, member: discord.Member | None = None,
                reviewer_id: int | None = None) -> discord.ui.LayoutView:
    label, color = STATUS[app.status]
    who = user.mention if user else f"<@{app.user_id}>"
    lines = [f"**Applicant:** {who} (`{app.user_id}`)", f"**Status:** {label}"]
    if user:
        lines.append(f"**Account created:** {discord.utils.format_dt(user.created_at, 'R')}")
    if member and member.joined_at:
        lines.append(f"**Joined:** {discord.utils.format_dt(member.joined_at, 'R')}")
    if app.status != "pending" and (reviewer_id or app.reviewer_id):
        lines.append(f"**Handled by:** <@{reviewer_id or app.reviewer_id}>")
        if app.reviewer_note:
            lines.append(f"**Message:** {trunc(app.reviewer_note, 300)}")
    buttons = None
    if app.status == "pending":
        buttons = [ui.button("Accept", f"app:ok:{app.id}", discord.ButtonStyle.success, "✅"),
                   ui.button("Refuse", f"app:no:{app.id}", discord.ButtonStyle.danger, "✖️")]
    return ui.card(f"📋 Application #{app.id} • {app.type_label}", *lines, color=color,
                   thumbnail=(user.display_avatar.url if user else None),
                   items=[discord.ui.Separator(), discord.ui.TextDisplay(qa_text(app))], buttons=buttons)


class RefuseModal(discord.ui.Modal):
    def __init__(self, cog: "Applications", app_id: int):
        super().__init__(title="Refuse the application", timeout=300)
        self.cog, self.app_id = cog, app_id
        self.reason = discord.ui.TextInput(style=discord.TextStyle.paragraph, required=False, max_length=500,
                                           placeholder="Politely explain the decision (sent to the applicant)")
        self.add_item(discord.ui.Label(text="Message to the applicant (optional)", component=self.reason))

    async def on_submit(self, interaction: discord.Interaction):
        await self.cog.decide(interaction, self.app_id, False, str(self.reason.value))


class Applications(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.drafts: dict[int, int] = {}  # channel_id -> user_id
        self.locks: dict[int, asyncio.Lock] = {}
        bot.routes["app"] = self.on_component
        self.cleanup_loop.start()

    def cog_unload(self):
        self.cleanup_loop.cancel()

    async def cog_load(self):
        async with self.bot.db.session() as s:
            for d in (await s.scalars(select(AppDraft))).all():
                self.drafts[d.channel_id] = d.user_id

    # ------------------------------------------------------------ panel
    @staticmethod
    def panel_view(cfg: dict) -> discord.ui.LayoutView:
        types = [t for t in cfg["types"] if t.get("open", True)][:25]
        if not types:
            return ui.card(f"📋 {cfg['panel_title']}", "Applications are closed for now. Come back soon!", color=ui.WARN)
        opts = [discord.SelectOption(label=t["label"][:100], value=t["key"], emoji=t.get("emoji") or None,
                                     description=f"{len(t['questions'])} question(s)") for t in types]
        sel = discord.ui.Select(custom_id="app:new", placeholder="Choose a position…", options=opts)
        return ui.card(f"📋 {cfg['panel_title']}", cfg["panel_text"], rows=[[sel]])

    async def post_panel(self, guild: discord.Guild) -> str | None:
        cfg = (await self.bot.settings.get(guild.id))["applications"]
        ch = guild.get_channel(cfg["panel_channel"] or 0)
        if not isinstance(ch, discord.TextChannel):
            return "Pick (and save) a channel for the applications panel."
        if not cfg["types"]:
            return "No position configured."
        try:
            await ch.send(view=self.panel_view(cfg))
        except discord.HTTPException as e:
            return f"Discord refused: {e.text}"
        return None

    @app_commands.command(name="applications-panel", description="Post the applications panel in this channel")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def panel_cmd(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["applications"]
        if not cfg["types"]:
            return await ui.reply(interaction, ui.err("No position configured (see the web panel)."))
        await interaction.channel.send(view=self.panel_view(cfg))
        await ui.reply(interaction, ui.ok("Panel posted."))

    # ------------------------------------------------------------ router
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        a = args[0]
        if a == "new":
            return await self.start(interaction, interaction.data["values"][0])
        if a == "cancel":
            return await self.cancel(interaction)
        if a == "ok":
            return await self.decide(interaction, int(args[1]), True)
        if a == "no":
            cfg = (await self.bot.settings.get(interaction.guild_id))["applications"]
            if not can_review(interaction.user, cfg):
                return await ui.reply(interaction, ui.err("Recruitment team only."))
            return await interaction.response.send_modal(RefuseModal(self, int(args[1])))

    # ------------------------------------------------------------ application
    async def start(self, interaction: discord.Interaction, key: str):
        guild, user = interaction.guild, interaction.user
        cfg = (await self.bot.settings.get(guild.id))["applications"]
        t = next((x for x in cfg["types"] if x["key"] == key), None)
        if not cfg["enabled"] or not t or not t.get("open", True):
            return await ui.reply(interaction, ui.err("This position is not available right now."))
        if not isinstance(guild.get_channel(cfg["review_channel"] or 0), discord.TextChannel):
            return await ui.reply(interaction, ui.err("Applications are not configured yet (review channel missing)."))
        allowed = [r for r in (guild.get_role(i) for i in cfg.get("apply_roles") or []) if r]
        if allowed and not (set(r.id for r in allowed) & {r.id for r in user.roles}):
            return await ui.reply(interaction, ui.err("Applications are reserved for members with: " + ", ".join(r.mention for r in allowed) + "."))
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            draft = await s.scalar(select(AppDraft).where(AppDraft.guild_id == guild.id, AppDraft.user_id == user.id))
            last = await s.scalar(select(Application).where(Application.guild_id == guild.id, Application.user_id == user.id,
                                                            Application.type_key == key).order_by(Application.id.desc()))
        if draft and guild.get_channel(draft.channel_id):
            return await ui.reply(interaction, ui.warn(f"You already have an application in progress: <#{draft.channel_id}>"))
        if last:
            if last.status == "pending":
                return await ui.reply(interaction, ui.warn("Your application for this position is already under review. Be patient!"))
            if last.status == "accepted":
                return await ui.reply(interaction, ui.warn("Your application for this position was already accepted 🎉"))
            wait = last.created_at + timedelta(days=cfg["cooldown_days"]) - utcnow()
            if wait.total_seconds() > 0:
                return await ui.reply(interaction, ui.warn(f"You can apply again for this position {discord.utils.format_dt(utcnow() + wait, 'R')}."))
        cat = guild.get_channel(cfg.get("category") or 0)
        ow = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_messages=True, manage_channels=True,
                                                  read_message_history=True),
        }
        try:
            ch = await guild.create_text_channel(f"application-{channel_name(user.name)}", overwrites=ow,
                                                 category=cat if isinstance(cat, discord.CategoryChannel) else None,
                                                 reason=f"Application of {user}")
        except discord.HTTPException as e:
            return await ui.reply(interaction, ui.err(f"Could not create the channel: {e.text}"))
        async with self.bot.db.session() as s:
            s.add(AppDraft(channel_id=ch.id, guild_id=guild.id, user_id=user.id, type_key=key, step=0, answers="[]"))
            await s.commit()
        self.drafts[ch.id] = user.id
        await ch.send(content=user.mention, delete_after=1)
        await ch.send(view=self.question_view(t, 0))
        await ui.reply(interaction, ui.ok(f"Your application starts in {ch.mention} — answer the questions there."))

    def question_view(self, t: dict, step: int) -> discord.ui.LayoutView:
        return ui.card(f"{t.get('emoji') or '📋'} {t['label']} — question {step + 1}/{len(t['questions'])}", t["questions"][step],
                       footer="Type your answer in this channel. Take your time and be honest!",
                       buttons=[ui.button("Cancel", "app:cancel", discord.ButtonStyle.danger, "✖️")])

    async def cancel(self, interaction: discord.Interaction):
        if self.drafts.get(interaction.channel_id) != interaction.user.id:
            return await ui.reply(interaction, ui.err("This is not your application."))
        await interaction.response.defer()
        await self.drop(interaction.channel)

    async def drop(self, channel):
        self.drafts.pop(channel.id, None)
        async with self.bot.db.session() as s:
            await s.execute(delete(AppDraft).where(AppDraft.channel_id == channel.id))
            await s.commit()
        try:
            await channel.delete(reason="Application finished")
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or self.drafts.get(message.channel.id) != message.author.id:
            return
        lock = self.locks.setdefault(message.channel.id, asyncio.Lock())
        async with lock:
            if message.channel.id in self.drafts:
                await self.answer(message)

    async def answer(self, message: discord.Message):
        ch, guild = message.channel, message.guild
        cfg = (await self.bot.settings.get(guild.id))["applications"]
        async with self.bot.db.session() as s:
            d = await s.get(AppDraft, ch.id)
        if not d:
            return
        t = next((x for x in cfg["types"] if x["key"] == d.type_key), None)
        if not t:
            return
        answers = json.loads(d.answers or "[]")
        text = trunc(message.content.strip(), 1500) or ("(attachment: " + message.attachments[0].url + ")" if message.attachments else "(empty)")
        answers.append({"q": t["questions"][d.step], "a": text})
        step = d.step + 1
        async with self.bot.db.session() as s:
            row = await s.get(AppDraft, ch.id)
            row.step, row.answers = step, json.dumps(answers, ensure_ascii=False)
            await s.commit()
        try:
            await ch.purge(limit=100, bulk=True)
        except discord.HTTPException:
            pass
        if step < len(t["questions"]):
            await ch.send(view=self.question_view(t, step))
        else:
            await self.submit(ch, message.author, t, answers)

    async def post_review(self, guild: discord.Guild, app: Application, user: discord.abc.User, cfg: dict):
        """Post the review card (and ping the recruiters) for a new application."""
        review = guild.get_channel(cfg["review_channel"] or 0)
        if not isinstance(review, discord.TextChannel):
            return
        try:
            ping = " ".join(f"<@&{r}>" for r in cfg["reviewer_roles"][:3])
            msg = await review.send(view=review_view(app, user, cfg, user if isinstance(user, discord.Member) else None))
            if ping:
                await review.send(content=ping, allowed_mentions=discord.AllowedMentions(roles=True), delete_after=3)
            async with self.bot.db.session() as s:
                row = await s.get(Application, app.id)
                row.review_channel_id, row.review_message_id = review.id, msg.id
                await s.commit()
        except discord.HTTPException as e:
            log.warning("Review channel unreachable: %s", e)

    async def submit(self, ch: discord.TextChannel, user: discord.Member, t: dict, answers: list[dict]):
        guild = ch.guild
        cfg = (await self.bot.settings.get(guild.id))["applications"]
        async with self.bot.db.session() as s:
            app = Application(guild_id=guild.id, user_id=user.id, type_key=t["key"], type_label=t["label"],
                              answers=json.dumps(answers, ensure_ascii=False))
            s.add(app)
            await s.commit()
            await s.refresh(app)
        await self.post_review(guild, app, user, cfg)
        try:
            await ch.send(view=ui.ok("Application sent! The team will review it and you will get the answer by DM. Thank you 💜"))
        except discord.HTTPException:
            pass
        await asyncio.sleep(6)
        await self.drop(ch)

    async def submit_external(self, guild: discord.Guild, user_id: int, key: str, answers: list[str]) -> str:
        """Application sent from the website. Returns "ok" or an error code the site translates."""
        cfg = (await self.bot.settings.get(guild.id))["applications"]
        t = next((x for x in cfg["types"] if x["key"] == key), None)
        if not cfg["enabled"] or not t or not t.get("open", True):
            return "closed"
        if not isinstance(guild.get_channel(cfg["review_channel"] or 0), discord.TextChannel):
            return "closed"
        member = guild.get_member(user_id)
        if member is None:
            try:
                member = await guild.fetch_member(user_id)
            except discord.HTTPException:
                return "not_member"
        allowed = set(cfg.get("apply_roles") or [])
        if allowed and not (allowed & {r.id for r in member.roles}):
            return "role_required"
        clean = [trunc(str(x or "").strip(), 1500) for x in answers]
        if len(clean) != len(t["questions"]) or not all(clean):
            return "invalid"
        async with self.bot.db.session() as s:
            draft = await s.scalar(select(AppDraft).where(AppDraft.guild_id == guild.id, AppDraft.user_id == user_id))
            last = await s.scalar(select(Application).where(Application.guild_id == guild.id, Application.user_id == user_id,
                                                            Application.type_key == key).order_by(Application.id.desc()))
        if draft and guild.get_channel(draft.channel_id):
            return "in_progress"
        if last:
            if last.status == "pending":
                return "pending"
            if last.status == "accepted":
                return "accepted"
            if last.created_at + timedelta(days=cfg["cooldown_days"]) > utcnow():
                return "cooldown"
        qa = [{"q": q, "a": a} for q, a in zip(t["questions"], clean)]
        async with self.bot.db.session() as s:
            app = Application(guild_id=guild.id, user_id=user_id, type_key=t["key"], type_label=t["label"],
                              answers=json.dumps(qa, ensure_ascii=False))
            s.add(app)
            await s.commit()
            await s.refresh(app)
        await self.post_review(guild, app, member, cfg)
        await self.bot.send_log(guild, f"📋 Application #{app.id} received from the website",
                                f"**Applicant:** <@{user_id}> • {app.type_label}", color=ui.INFO)
        return "ok"

    async def external_status(self, guild: discord.Guild, user_id: int) -> dict[str, str]:
        """Latest status per position for this user: {type_key: pending|accepted|refused}."""
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(Application).where(Application.guild_id == guild.id, Application.user_id == user_id)
                                    .order_by(Application.id))).all()
        return {r.type_key: r.status for r in rows}

    @tasks.loop(minutes=3)
    async def cleanup_loop(self):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(AppDraft))).all()
        for d in rows:
            guild = self.bot.get_guild(d.guild_id)
            if not guild:
                continue
            cfg = (await self.bot.settings.get(guild.id))["applications"]
            ch = guild.get_channel(d.channel_id)
            if ch is None:
                self.drafts.pop(d.channel_id, None)
                async with self.bot.db.session() as s:
                    await s.execute(delete(AppDraft).where(AppDraft.channel_id == d.channel_id))
                    await s.commit()
            elif utcnow() - d.created_at > timedelta(minutes=cfg["timeout"]):
                await self.drop(ch)

    @cleanup_loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------ decision
    async def apply_decision(self, guild: discord.Guild, app: Application, accept: bool, reviewer_id: int, note: str = "") -> str | None:
        """Apply the decision (usable by the panel). Returns an error message if any."""
        cfg = (await self.bot.settings.get(guild.id))["applications"]
        t = next((x for x in cfg["types"] if x["key"] == app.type_key), None)
        role_note = ""
        async with self.bot.db.session() as s:
            row = await s.get(Application, app.id)
            if row.status != "pending":
                return "This application was already handled."
            row.status = "accepted" if accept else "refused"
            row.reviewer_id, row.reviewer_note, row.decided_at = reviewer_id, note[:500], utcnow()
            await s.commit()
            app = row
        member = guild.get_member(app.user_id)
        if accept and t and t.get("role_id"):
            role = guild.get_role(t["role_id"])
            if member and role and role < guild.me.top_role and not role.managed:
                try:
                    await member.add_roles(role, reason=f"Application #{app.id} accepted")
                except discord.HTTPException:
                    role_note = " (role not assigned: missing permission)"
            elif role:
                role_note = " (role not assigned: member absent or role too high)"
        user = member or await self.bot.fetch_user(app.user_id)
        if cfg["dm_result"] and user:
            head = "🎉 Application accepted!" if accept else "Application refused"
            body = (f"Congratulations! Your **{app.type_label}** application on **{guild.name}** was **accepted**." if accept else
                    f"Your **{app.type_label}** application on **{guild.name}** was not selected this time.")
            try:
                await user.send(view=ui.card(head, body, f"**Message from the team:** {note}" if note else "",
                                             color=ui.OK if accept else ui.BAD))
            except discord.HTTPException:
                role_note += " (DMs closed: the applicant was not notified)"
        # update the review card
        ch = guild.get_channel(app.review_channel_id or 0)
        if ch and app.review_message_id:
            try:
                await ch.get_partial_message(app.review_message_id).edit(view=review_view(app, user, cfg, member, reviewer_id))
            except discord.HTTPException:
                pass
        await self.bot.send_log(guild, f"📋 Application #{app.id} {'accepted' if accept else 'refused'}",
                                f"**Applicant:** <@{app.user_id}> • {app.type_label}", f"**By:** <@{reviewer_id}>{role_note}",
                                color=ui.OK if accept else ui.BAD, mod=True)
        return role_note.strip() or None

    async def decide(self, interaction: discord.Interaction, app_id: int, accept: bool, note: str = ""):
        cfg = (await self.bot.settings.get(interaction.guild_id))["applications"]
        if not can_review(interaction.user, cfg):
            return await ui.reply(interaction, ui.err("Recruitment team only."))
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            app = await s.get(Application, app_id)
        if not app or app.guild_id != interaction.guild_id:
            return await ui.reply(interaction, ui.err("Application not found."))
        extra = await self.apply_decision(interaction.guild, app, accept, interaction.user.id, note)
        if extra and "already" in extra:
            return await ui.reply(interaction, ui.warn(extra))
        await ui.reply(interaction, ui.ok(("Accepted." if accept else "Refused.") + (f" {extra}" if extra else "")))


async def setup(bot):
    await bot.add_cog(Applications(bot))
