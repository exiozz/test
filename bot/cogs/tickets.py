from __future__ import annotations

import asyncio
import io
import json
import logging
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete, func, select

from .. import ui
from ..db import PreTicket, Ticket, utcnow
from ..utils import autosupport
from ..utils.checks import is_staff
from ..utils.helpers import channel_name, trunc
from ..utils.transcript import build_transcript

log = logging.getLogger("osbot.tickets")
MAX_FILE = 8 * 1024 * 1024
NO_AUTO_WORDS = ("candid", "applic", "recrut", "hiring", "staff-app")   # these types are always handled by a human
HELP_STEP = -1                                                           # PreTicket.step while the bot is helping


class Tickets(commands.Cog):
    """Two-phase tickets: pre-ticket (questions one by one), then the final ticket with everything filled in."""

    ticket = app_commands.Group(name="ticket", description="Ticket management", guild_only=True,
                                default_permissions=discord.Permissions(manage_channels=True))

    def __init__(self, bot):
        self.bot = bot
        self.pre: dict[int, int] = {}                     # channel_id -> user_id
        self.files: dict[int, list[tuple[str, bytes]]] = {}  # attachments held in memory
        self.locks: dict[int, asyncio.Lock] = {}
        self.help: dict[int, list[dict]] = {}              # channel_id -> automatic help conversation
        self.help_n: dict[int, int] = {}                   # channel_id -> number of automatic answers given
        self.last_help: dict[int, float] = {}              # anti-spam
        self.pinged: dict[int, float] = {}                 # ticket channel -> last /humain ping
        bot.routes["tk"] = self.on_component
        self.cleanup_loop.start()

    def cog_unload(self):
        self.cleanup_loop.cancel()

    async def cog_load(self):
        async with self.bot.db.session() as s:
            for p in (await s.scalars(select(PreTicket))).all():
                self.pre[p.channel_id] = p.user_id

    # ------------------------------------------------------------------ panel
    @ticket.command(name="panel", description="Post the ticket creation panel in this channel")
    async def panel(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if not cfg["types"]:
            return await ui.reply(interaction, ui.err("No ticket type configured (see the web panel)."))
        await interaction.channel.send(view=self.panel_view(cfg))
        await ui.reply(interaction, ui.ok("Panel posted."))

    @staticmethod
    def panel_view(cfg: dict) -> discord.ui.LayoutView:
        opts = [discord.SelectOption(label=t["label"][:100], value=t["key"], emoji=t.get("emoji") or None,
                                     description=trunc(f"{len(t['questions'])} question(s)", 100)) for t in cfg["types"][:25]]
        select = discord.ui.Select(custom_id="tk:new", placeholder="Choose the request type…", options=opts)
        return ui.card(f"🎫 {cfg['panel_title']}", cfg["panel_text"], rows=[[select]])

    async def post_panel(self, guild: discord.Guild, channel_id: int) -> bool:
        ch = guild.get_channel(channel_id)
        if not isinstance(ch, discord.TextChannel):
            return False
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        await ch.send(view=self.panel_view(cfg))
        return True

    # ------------------------------------------------------------------ router
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        action = args[0]
        if action == "new":
            return await self.start_pre(interaction, interaction.data["values"][0])
        if action == "cancel":
            return await self.cancel_pre(interaction)
        if action == "human":
            return await self.human_button(interaction)
        if action == "solved":
            return await self.solved(interaction)
        if action == "claim":
            return await self.claim(interaction)
        if action == "close":
            return await self.ask_close(interaction)
        if action == "closeok":
            return await self.close_ticket(interaction)
        if action == "closeno":
            return await interaction.response.edit_message(view=ui.card(None, "Closing cancelled.", color=ui.INFO))

    # ------------------------------------------------------------------ phase 1: pre-ticket
    async def start_pre(self, interaction: discord.Interaction, key: str):
        guild, user = interaction.guild, interaction.user
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        ttype = next((t for t in cfg["types"] if t["key"] == key), None)
        if not cfg["enabled"] or not ttype:
            return await ui.reply(interaction, ui.err("This ticket type is not available."))
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            opened = await s.scalar(select(func.count()).select_from(Ticket).where(
                Ticket.guild_id == guild.id, Ticket.user_id == user.id, Ticket.status == "open")) or 0
            pre = await s.scalar(select(PreTicket).where(PreTicket.guild_id == guild.id, PreTicket.user_id == user.id))
        if pre and guild.get_channel(pre.channel_id):
            return await ui.reply(interaction, ui.warn(f"You already have a request in progress: <#{pre.channel_id}>"))
        if opened >= cfg["max_open"]:
            return await ui.reply(interaction, ui.warn(f"You already have **{opened}** open ticket(s). Close one before creating another."))

        category = guild.get_channel(cfg.get("pre_category") or cfg.get("category") or 0)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_messages=True,
                                                  manage_channels=True, read_message_history=True, attach_files=True),
        }
        try:
            ch = await guild.create_text_channel(f"request-{channel_name(user.name)}", category=category if isinstance(category, discord.CategoryChannel) else None,
                                                 overwrites=overwrites, reason=f"Pre-ticket of {user}")
        except discord.HTTPException as e:
            return await ui.reply(interaction, ui.err(f"Could not create the channel: {e.text}"))
        auto = bool(self.faq_for(cfg, await self.bot.settings.get(guild.id), ttype))
        async with self.bot.db.session() as s:
            s.add(PreTicket(channel_id=ch.id, guild_id=guild.id, user_id=user.id, type_key=key,
                            step=HELP_STEP if auto else 0, answers="[]"))
            await s.commit()
        self.pre[ch.id] = user.id
        await ch.send(content=user.mention, delete_after=1)
        if auto:
            await ch.send(view=self.help_intro(ttype))
            await ui.reply(interaction, ui.ok(f"Your request has started in {ch.mention} — I may be able to help you right away."))
        else:
            await ch.send(view=self.question_view(ttype, 0))
            await ui.reply(interaction, ui.ok(f"Your request has started in {ch.mention} — answer the questions there."))

    # ------------------------------------------------------------------ automatic help (before the questions)
    @staticmethod
    def auto_allowed(cfg: dict, ttype: dict) -> bool:
        if not cfg.get("auto_help") or ttype.get("auto") is False:
            return False
        name = f"{ttype.get('key', '')} {ttype.get('label', '')}".lower()
        return not any(w in name for w in NO_AUTO_WORDS)

    def faq_for(self, cfg: dict, settings: dict, ttype: dict) -> list[tuple[str, str]]:
        if not self.auto_allowed(cfg, ttype):
            return []
        dash = settings.get("dashboard", {})
        return autosupport.parse_faq(cfg.get("auto_faq", ""), dash.get("faq", "") if dash.get("f_faq", True) else "")

    @staticmethod
    def help_intro(ttype: dict) -> discord.ui.LayoutView:
        return ui.card(f"🤖 Automatic help • {ttype['label']}",
                       "Tell me **what you need** in one message: I can answer common questions right away.",
                       "If I can't help, press **Talk to a human** or type `/humain`: the team will take over.",
                       footer="Your messages stay in this private channel.",
                       buttons=[ui.button("Talk to a human", "tk:human", discord.ButtonStyle.primary, "👤"),
                                ui.button("Cancel", "tk:cancel", discord.ButtonStyle.danger, "✖️")])

    async def handle_help(self, message: discord.Message, pre: PreTicket):
        ch, guild = message.channel, message.guild
        settings = await self.bot.settings.get(guild.id)
        cfg = settings["tickets"]
        ttype = next((t for t in cfg["types"] if t["key"] == pre.type_key), None)
        if not ttype:
            return
        text = trunc(message.content.strip(), 600)
        if not text:
            return
        now = asyncio.get_event_loop().time()
        if now - self.last_help.get(ch.id, -1e9) < 3:
            return
        self.last_help[ch.id] = now
        hist = self.help.setdefault(ch.id, [])
        hist.append({"role": "user", "text": text})
        faq = self.faq_for(cfg, settings, ttype)
        if autosupport.wants_human(text) or not faq:
            return await self.escalate(ch, message.author, ttype, reason="asked")
        if self.help_n.get(ch.id, 0) >= cfg.get("auto_max", 6):
            return await ch.send(view=ui.card(None, "I can't go further on my own. Press **Talk to a human** below, the team will take over.",
                                              color=ui.WARN, buttons=[ui.button("Talk to a human", "tk:human", discord.ButtonStyle.primary, "👤")]))
        async with ch.typing():
            ans = await autosupport.answer(self.bot, guild, hist, faq, cfg.get("auto_ai", True))
        if ans:
            self.help_n[ch.id] = self.help_n.get(ch.id, 0) + 1
            hist.append({"role": "model", "text": ans})
            await ch.send(view=ui.card(None, ans, color=ui.INFO, footer="Automatic answer • did it solve your problem?",
                                       buttons=[ui.button("Solved, thanks", "tk:solved", discord.ButtonStyle.success, "✅"),
                                                ui.button("Talk to a human", "tk:human", discord.ButtonStyle.primary, "👤")]),
                          allowed_mentions=discord.AllowedMentions.none())
        else:
            hist.append({"role": "model", "text": "(no answer found)"})
            await ch.send(view=ui.card(None, "I don't have an answer for that. A team member will take it from here: "
                                       "press **Talk to a human** and answer a few questions so the team has everything.",
                                       color=ui.WARN, buttons=[ui.button("Talk to a human", "tk:human", discord.ButtonStyle.primary, "👤")]))

    async def escalate(self, ch: discord.TextChannel, user: discord.abc.User, ttype: dict, reason: str = "button"):
        """The member wants a human: go on to the questions. The conversation so far is kept for the team."""
        async with self.bot.db.session() as s:
            row = await s.get(PreTicket, ch.id)
            if not row or row.step != HELP_STEP:
                return
            answers = json.loads(row.answers or "[]")
            hist = self.help.pop(ch.id, [])
            if hist:
                lines = [("Member: " if h["role"] == "user" else "Bot: ") + h["text"].replace("\n", " ") for h in hist]
                answers.insert(0, {"q": "🤖 Automatic help (before the ticket)", "a": trunc("\n".join(lines), 1500), "files": []})
            row.step, row.answers = 0, json.dumps(answers, ensure_ascii=False)
            await s.commit()
        self.help_n.pop(ch.id, None)
        self.last_help.pop(ch.id, None)
        try:
            await ch.purge(limit=100, bulk=True)
        except discord.HTTPException:
            pass
        await ch.send(view=ui.card(None, "👤 Got it, a team member will take over. Answer the questions below so they have everything.", color=ui.OK))
        await ch.send(view=self.question_view(ttype, 0))

    async def human_button(self, interaction: discord.Interaction):
        uid = self.pre.get(interaction.channel_id)
        if uid != interaction.user.id:
            return await ui.reply(interaction, ui.err("This is not your request."))
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        async with self.bot.db.session() as s:
            row = await s.get(PreTicket, interaction.channel_id)
        ttype = next((t for t in cfg["types"] if row and t["key"] == row.type_key), None)
        if not row or not ttype or row.step != HELP_STEP:
            return await ui.reply(interaction, ui.warn("Just answer the questions in the channel."))
        await interaction.response.defer()
        await self.escalate(interaction.channel, interaction.user, ttype)

    async def solved(self, interaction: discord.Interaction):
        if self.pre.get(interaction.channel_id) != interaction.user.id:
            return await ui.reply(interaction, ui.err("This is not your request."))
        await interaction.response.edit_message(view=ui.card(None, "✅ Glad it helped! This channel will close in a few seconds.", color=ui.OK))
        guild = interaction.guild
        hist = self.help.get(interaction.channel_id, [])
        await self.bot.send_log(guild, "🤖 Solved by automatic help", f"**By:** {interaction.user.mention}",
                                f"**Question:** {trunc(hist[0]['text'], 300) if hist else '-'}", color=ui.OK, mod=True)
        self.help.pop(interaction.channel_id, None)
        self.help_n.pop(interaction.channel_id, None)
        await asyncio.sleep(4)
        await self.drop_pre(interaction.channel)

    @app_commands.command(name="humain", description="Ask for a human: the team takes over your request or ticket")
    @app_commands.guild_only()
    async def humain(self, interaction: discord.Interaction):
        ch, user = interaction.channel, interaction.user
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if self.pre.get(ch.id) == user.id:                      # in the request channel
            async with self.bot.db.session() as s:
                row = await s.get(PreTicket, ch.id)
            if row and row.step == HELP_STEP:
                ttype = next((t for t in cfg["types"] if t["key"] == row.type_key), None)
                if ttype:
                    await interaction.response.send_message(view=ui.ok("On it."), ephemeral=True)
                    return await self.escalate(ch, user, ttype, reason="command")
            return await ui.reply(interaction, ui.ok("A team member will see your ticket as soon as you have answered the questions."))
        t = await self.get_ticket(ch.id)
        if not t or t.status != "open":
            return await ui.reply(interaction, ui.err("Use this command in your request channel or in your ticket."))
        if user.id != t.user_id and not is_staff(user, {"tickets": cfg}):
            return await ui.reply(interaction, ui.err("Only the ticket author can use this."))
        now = asyncio.get_event_loop().time()
        if now - self.pinged.get(ch.id, -1e9) < 300:
            return await ui.reply(interaction, ui.warn("The team was already pinged a moment ago. Please be patient."))
        self.pinged[ch.id] = now
        if t.claimed_by:
            pings = f"<@{t.claimed_by}>"
        else:
            pings = " ".join(f"<@&{r}>" for r in cfg["staff_roles"] if interaction.guild.get_role(r))
        await interaction.response.send_message(
            content=pings or None, view=ui.card(None, f"🙋 {user.mention} asks for a human to take over this ticket.", color=ui.WARN),
            allowed_mentions=discord.AllowedMentions(users=True, roles=True))

    def question_view(self, ttype: dict, step: int) -> discord.ui.LayoutView:
        total = len(ttype["questions"])
        return ui.card(f"{ttype.get('emoji', '🎫')} {ttype['label']} — question {step + 1}/{total}",
                       ttype["questions"][step], footer="Type your answer in this channel. Messages are deleted as you go.",
                       buttons=[ui.button("Cancel", "tk:cancel", discord.ButtonStyle.danger, "✖️")])

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        uid = self.pre.get(message.channel.id)
        if uid is None or message.author.id != uid:
            return
        lock = self.locks.setdefault(message.channel.id, asyncio.Lock())
        async with lock:
            if message.channel.id not in self.pre:
                return
            await self.handle_answer(message)

    async def handle_answer(self, message: discord.Message):
        ch, guild = message.channel, message.guild
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        async with self.bot.db.session() as s:
            pre = await s.get(PreTicket, ch.id)
        if not pre:
            return
        ttype = next((t for t in cfg["types"] if t["key"] == pre.type_key), None)
        if not ttype:
            return
        if pre.step == HELP_STEP:
            return await self.handle_help(message, pre)
        answers = json.loads(pre.answers or "[]")
        names = []
        for a in message.attachments[:5]:
            if a.size <= MAX_FILE:
                try:
                    self.files.setdefault(ch.id, []).append((a.filename, await a.read()))
                    names.append(a.filename)
                except discord.HTTPException:
                    pass
        text = trunc(message.content.strip(), 1500) or ("*(attachment)*" if names else "*(empty)*")
        answers.append({"q": ttype["questions"][pre.step], "a": text, "files": names})
        step = pre.step + 1
        async with self.bot.db.session() as s:
            row = await s.get(PreTicket, ch.id)
            row.step, row.answers = step, json.dumps(answers, ensure_ascii=False)
            await s.commit()

        try:  # wipe everything (answer + previous question)
            await ch.purge(limit=100, bulk=True)
        except discord.HTTPException:
            pass

        if step < len(ttype["questions"]):
            await ch.send(view=self.question_view(ttype, step))
        else:
            await self.finalize(ch, message.author, ttype, answers)

    async def cancel_pre(self, interaction: discord.Interaction):
        uid = self.pre.get(interaction.channel_id)
        if uid != interaction.user.id and not is_staff(interaction.user):
            return await ui.reply(interaction, ui.err("This is not your request."))
        await interaction.response.defer()
        await self.drop_pre(interaction.channel)

    async def drop_pre(self, channel: discord.abc.GuildChannel):
        self.pre.pop(channel.id, None)
        self.files.pop(channel.id, None)
        self.help.pop(channel.id, None)
        self.help_n.pop(channel.id, None)
        async with self.bot.db.session() as s:
            await s.execute(delete(PreTicket).where(PreTicket.channel_id == channel.id))
            await s.commit()
        try:
            await channel.delete(reason="Pre-ticket finished")
        except discord.HTTPException:
            pass

    @tasks.loop(minutes=2)
    async def cleanup_loop(self):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(PreTicket))).all()
        for p in rows:
            guild = self.bot.get_guild(p.guild_id)
            if not guild:
                continue
            cfg = (await self.bot.settings.get(guild.id))["tickets"]
            ch = guild.get_channel(p.channel_id)
            if ch is None:
                self.pre.pop(p.channel_id, None)
                async with self.bot.db.session() as s:
                    await s.execute(delete(PreTicket).where(PreTicket.channel_id == p.channel_id))
                    await s.commit()
            elif utcnow() - p.created_at > timedelta(minutes=cfg["pre_timeout"]):
                await self.drop_pre(ch)

    @cleanup_loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------------ phase 2: final ticket
    async def finalize(self, pre_ch: discord.TextChannel, user: discord.Member, ttype: dict, answers: list[dict]):
        guild = pre_ch.guild
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        async with self.bot.db.session() as s:
            number = (await s.scalar(select(func.max(Ticket.number)).where(Ticket.guild_id == guild.id)) or 0) + 1
        category = guild.get_channel(cfg.get("category") or 0)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True,
                                                  manage_messages=True, read_message_history=True, attach_files=True),
        }
        staff_mentions = []
        for rid in cfg["staff_roles"]:
            role = guild.get_role(rid)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True,
                                                               read_message_history=True, manage_messages=True)
                staff_mentions.append(role.mention)
        try:
            ch = await guild.create_text_channel(
                f"{channel_name(ttype['key'])}-{number:04d}", category=category if isinstance(category, discord.CategoryChannel) else None,
                overwrites=overwrites, topic=f"Ticket #{number} • {ttype['label']} • {user} ({user.id})", reason="Ticket created")
        except discord.HTTPException as e:
            await pre_ch.send(view=ui.err(f"Could not create the ticket: {e.text}"))
            return

        async with self.bot.db.session() as s:
            s.add(Ticket(guild_id=guild.id, number=number, channel_id=ch.id, user_id=user.id, type_key=ttype["key"],
                         type_label=ttype["label"], answers=json.dumps(answers, ensure_ascii=False)))
            await s.commit()

        lines = []
        for i, qa in enumerate(answers, 1):
            q = qa["q"].replace("**", "").replace("`", "")
            files = f"\n📎 {', '.join(qa['files'])}" if qa.get("files") else ""
            lines.append(f"**{i}. {trunc(q, 200)}**\n{qa['a']}{files}")
        buttons = [ui.button("Claim", "tk:claim", discord.ButtonStyle.success, "🙋"),
                   ui.button("Close", "tk:close", discord.ButtonStyle.danger, "🔒")]
        auto_note = "\n🤖 *The member first tried the automatic help (conversation in answer 1) and asked for a human.*" \
            if answers and answers[0]["q"].startswith("🤖") else ""
        head = f"{user.mention} {' '.join(staff_mentions)}".strip()
        await ch.send(content=head, allowed_mentions=discord.AllowedMentions(users=True, roles=True), delete_after=1)
        await ch.send(view=ui.card(f"{ttype.get('emoji', '🎫')} {ttype['label']} • Ticket #{number:04d}",
                                   f"**Opened by:** {user.mention}{auto_note}", f"**Date:** {discord.utils.format_dt(discord.utils.utcnow(), 'F')}",
                                   thumbnail=user.display_avatar.url, color=ui.BRAND,
                                   items=[discord.ui.Separator(), discord.ui.TextDisplay("\n\n".join(lines)[:3800])],
                                   buttons=buttons))
        files = self.files.pop(pre_ch.id, [])
        if files:
            await ch.send(content="📎 **Attachments sent during the request:**",
                          files=[discord.File(io.BytesIO(data), filename=name) for name, data in files[:10]])
        await ch.send(view=ui.card(None, "A team member will reply as soon as possible. "
                                   "Feel free to add more details here in the meantime.", color=ui.INFO))

        try:
            await pre_ch.send(view=ui.ok(f"Your ticket is ready: {ch.mention}"))
        except discord.HTTPException:
            pass
        await asyncio.sleep(4)
        await self.drop_pre(pre_ch)
        await self.bot.send_log(guild, "🎫 Ticket opened", f"**#{number:04d}** — {ttype['label']}",
                                f"**By:** {user.mention} • {ch.mention}", color=ui.OK, mod=True)

    async def get_ticket(self, channel_id: int) -> Ticket | None:
        async with self.bot.db.session() as s:
            return await s.scalar(select(Ticket).where(Ticket.channel_id == channel_id))

    async def claim(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if not is_staff(interaction.user, {"tickets": cfg}):
            return await ui.reply(interaction, ui.err("Staff only."))
        async with self.bot.db.session() as s:
            t = await s.scalar(select(Ticket).where(Ticket.channel_id == interaction.channel_id))
            if not t:
                return await ui.reply(interaction, ui.err("Ticket not found."))
            if t.claimed_by:
                return await ui.reply(interaction, ui.warn(f"Already claimed by <@{t.claimed_by}>."))
            t.claimed_by = interaction.user.id
            await s.commit()
        await interaction.response.send_message(view=ui.card(None, f"🙋 {interaction.user.mention} is handling this ticket.", color=ui.OK))
        if cfg.get("rename_on_claim"):
            await self.rename_claimed(interaction.channel, t, interaction.user, cfg.get("claim_name") or "{number}-{type}-{claimer}")

    @staticmethod
    def claim_channel_name(template: str, t: Ticket, claimer: discord.abc.User) -> str:
        """{number} = 0007, {type} = ticket type, {claimer} = username of the member who took the ticket."""
        raw = (template.replace("{number}", f"{t.number:04d}").replace("{type}", channel_name(t.type_key, "ticket"))
               .replace("{claimer}", channel_name(claimer.name, "staff")))
        return channel_name(raw, f"ticket-{t.number:04d}")[:100]

    async def rename_claimed(self, channel: discord.TextChannel, t: Ticket, claimer: discord.abc.User, template: str) -> None:
        name = self.claim_channel_name(template, t, claimer)
        if channel.name == name:
            return
        try:   # Discord only allows 2 renames per 10 minutes per channel: do not wait for a long rate limit
            await asyncio.wait_for(channel.edit(name=name, reason=f"Ticket claimed by {claimer}"), timeout=8)
        except (asyncio.TimeoutError, discord.HTTPException):
            try:
                await channel.send(view=ui.card(None, "The channel could not be renamed right now (Discord limits renames). It does not change anything else.", color=ui.WARN))
            except discord.HTTPException:
                pass

    async def ask_close(self, interaction: discord.Interaction):
        t = await self.get_ticket(interaction.channel_id)
        if not t:
            return await ui.reply(interaction, ui.err("Ticket not found."))
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if interaction.user.id != t.user_id and not is_staff(interaction.user, {"tickets": cfg}):
            return await ui.reply(interaction, ui.err("You cannot close this ticket."))
        await interaction.response.send_message(view=ui.card(
            "Close the ticket?", "The transcript will be saved, then the channel deleted.", color=ui.WARN,
            buttons=[ui.button("Confirm", "tk:closeok", discord.ButtonStyle.danger, "🔒"),
                     ui.button("Cancel", "tk:closeno", discord.ButtonStyle.secondary)]))

    async def close_ticket(self, interaction: discord.Interaction, closer: discord.abc.User | None = None):
        closer = closer or interaction.user
        t = await self.get_ticket(interaction.channel_id)
        if not t or t.status != "open":
            return await ui.reply(interaction, ui.err("Ticket not found or already closed."))
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if closer.id != t.user_id and not is_staff(closer, {"tickets": cfg}):
            return await ui.reply(interaction, ui.err("You cannot close this ticket."))
        await interaction.response.edit_message(view=ui.card(None, "🔒 Closing…", color=ui.WARN))
        await self.finish(interaction.channel, t, closer)

    async def finish(self, channel: discord.TextChannel, t: Ticket, closer):
        guild = channel.guild
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        doc, count = await build_transcript(channel, f"Ticket #{t.number:04d} — {t.type_label}",
                                            f"Opened by {t.user_id} on {t.created_at:%Y-%m-%d %H:%M} UTC")
        async with self.bot.db.session() as s:
            row = await s.get(Ticket, t.id)
            row.status, row.closed_at, row.closed_by, row.transcript = "closed", utcnow(), closer.id, doc
            await s.commit()
        data = doc.encode()
        fname = f"transcript-{t.number:04d}.html"
        summary = [f"**Type:** {t.type_label}", f"**Opened by:** <@{t.user_id}>", f"**Closed by:** <@{closer.id}>",
                   f"**Messages:** {count}"]
        tc = guild.get_channel(cfg.get("transcript_channel") or 0)
        if isinstance(tc, discord.abc.Messageable):
            try:
                await tc.send(view=ui.card(f"📄 Transcript • Ticket #{t.number:04d}", *summary, color=ui.INFO),
                              allowed_mentions=discord.AllowedMentions.none())
                await tc.send(file=discord.File(io.BytesIO(data), filename=fname))
            except discord.HTTPException:
                pass
        if cfg.get("dm_transcript"):
            user = guild.get_member(t.user_id) or await self.bot.fetch_user(t.user_id)
            try:
                await user.send(view=ui.card(f"Your ticket #{t.number:04d} has been closed", *summary, color=ui.INFO))
                await user.send(file=discord.File(io.BytesIO(data), filename=fname))
            except (discord.HTTPException, AttributeError):
                pass
        await self.bot.send_log(guild, "🔒 Ticket closed", *summary, color=ui.WARN, mod=True)
        await asyncio.sleep(3)
        try:
            await channel.delete(reason=f"Ticket closed by {closer}")
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------------ commands inside a ticket
    @ticket.command(name="close", description="Close the current ticket")
    async def close_cmd(self, interaction: discord.Interaction):
        t = await self.get_ticket(interaction.channel_id)
        if not t or t.status != "open":
            return await ui.reply(interaction, ui.err("This channel is not an open ticket."))
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if not is_staff(interaction.user, {"tickets": cfg}) and interaction.user.id != t.user_id:
            return await ui.reply(interaction, ui.err("You cannot close this ticket."))
        await interaction.response.send_message(view=ui.card(None, "🔒 Closing…", color=ui.WARN))
        await self.finish(interaction.channel, t, interaction.user)

    @ticket.command(name="add", description="Add a member to the ticket")
    async def add(self, interaction: discord.Interaction, member: discord.Member):
        if not await self.get_ticket(interaction.channel_id):
            return await ui.reply(interaction, ui.err("This channel is not a ticket."))
        await interaction.channel.set_permissions(member, view_channel=True, send_messages=True, read_message_history=True)
        await ui.reply(interaction, ui.ok(f"{member.mention} added to the ticket."), ephemeral=False)

    @ticket.command(name="remove", description="Remove a member from the ticket")
    async def remove(self, interaction: discord.Interaction, member: discord.Member):
        t = await self.get_ticket(interaction.channel_id)
        if not t:
            return await ui.reply(interaction, ui.err("This channel is not a ticket."))
        if member.id == t.user_id:
            return await ui.reply(interaction, ui.err("You cannot remove the ticket author."))
        await interaction.channel.set_permissions(member, overwrite=None)
        await ui.reply(interaction, ui.ok(f"{member.mention} removed from the ticket."), ephemeral=False)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        if channel.id in self.pre:
            self.pre.pop(channel.id, None)
            self.files.pop(channel.id, None)
            async with self.bot.db.session() as s:
                await s.execute(delete(PreTicket).where(PreTicket.channel_id == channel.id))
                await s.commit()


async def setup(bot):
    await bot.add_cog(Tickets(bot))
