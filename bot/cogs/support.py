"""Support: help card when someone writes to the bot in DM + member reports (staff channel, DM, web panel)."""
from __future__ import annotations

import logging
import re
import time
from datetime import timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import func, select

from .. import config, ui
from ..db import Report, utcnow
from ..utils.helpers import trunc

log = logging.getLogger("osbot.support")
STATUS = {"open": ("🕓 Open", ui.WARN), "handled": ("✅ Handled", ui.OK), "dismissed": ("🗑️ Dismissed", ui.BAD)}
_ID = re.compile(r"\d{15,20}")


def can_handle(member: discord.abc.User) -> bool:
    p = getattr(member, "guild_permissions", None)
    return bool(p and (p.administrator or p.manage_guild or p.moderate_members or p.ban_members or p.kick_members))


def report_view(r: Report, reporter: discord.abc.User | None = None, panel_url: str | None = None,
                buttons: bool = True) -> discord.ui.LayoutView:
    label, color = STATUS[r.status]
    target = f"<@{r.target_id}> (`{r.target_id}`)" if r.target_id else f"**{trunc(r.target_text or '?', 100)}** (account not found)"
    lines = [f"**Reported:** {target}", f"**Reporter:** <@{r.reporter_id}> (`{r.reporter_id}`)",
             f"**Status:** {label}", f"**Sent:** <t:{int(r.created_at.replace(tzinfo=timezone.utc).timestamp())}:R>" if r.created_at else "**Sent:** —"]
    if r.status != "open" and r.handler_id:
        lines.append(f"**Handled by:** <@{r.handler_id}>")
    items = [discord.ui.Separator(), discord.ui.TextDisplay(f"**What happened:**\n{trunc(r.reason, 1500)}")]
    if r.proof:
        items.append(discord.ui.TextDisplay(f"**Proof:**\n{trunc(r.proof, 800)}"))
    if r.note:
        items.append(discord.ui.TextDisplay(f"**Staff note:**\n{trunc(r.note, 500)}"))
    row: list = []
    if buttons and r.status == "open":
        row += [ui.button("Mark as handled", f"sp:rp:{r.id}:ok", discord.ButtonStyle.success, "✅"),
                ui.button("Dismiss", f"sp:rp:{r.id}:no", discord.ButtonStyle.secondary, "🗑️")]
    if panel_url:
        row.append(ui.link_button("Open in the panel", panel_url, "🌙"))
    return ui.card(f"🚨 Report #{r.id}", *lines, color=color, thumbnail=reporter.display_avatar.url if reporter else None,
                   items=items, buttons=row or None)


class ReportModal(discord.ui.Modal):
    def __init__(self, cog: "Support", guild_id: int, target: discord.Member | None = None, source: str = "dm"):
        super().__init__(title="Report a member", timeout=900)
        self.cog, self.guild_id, self.target, self.source = cog, guild_id, target, source
        self.who = discord.ui.TextInput(max_length=100, placeholder="Username, @mention or user ID",
                                        default=(str(target.id) if target else None))
        self.what = discord.ui.TextInput(style=discord.TextStyle.paragraph, min_length=10, max_length=1500,
                                         placeholder="Describe the situation: what was said or done, where, and when.")
        self.proof = discord.ui.TextInput(style=discord.TextStyle.paragraph, required=False, max_length=800,
                                          placeholder="Links to screenshots or videos (optional).")
        if not target:
            self.add_item(discord.ui.Label(text="Who are you reporting?", component=self.who))
        self.add_item(discord.ui.Label(text="What happened?", component=self.what))
        self.add_item(discord.ui.Label(text="Proof (optional)", component=self.proof))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        r, err = await self.cog.submit(interaction.user, self.guild_id, str(self.who.value), str(self.what.value),
                                       str(self.proof.value or ""), self.source, self.target)
        if err:
            return await ui.reply(interaction, ui.err(err))
        await ui.reply(interaction, ui.ok(f"Your report **#{r.id}** was sent to the team. Thank you!\n"
                                          "It stays private: the reported member is not told who sent it."))


class Support(commands.Cog):
    """DM help card + reports."""

    def __init__(self, bot):
        self.bot = bot
        self.last_card: dict[tuple[int, int], float] = {}
        bot.routes["sp"] = self.on_component
        self.menu = app_commands.ContextMenu(name="Report member", callback=self.report_from_menu)
        self.menu.guild_only = True

    async def cog_load(self):
        self.bot.tree.add_command(self.menu)

    async def cog_unload(self):
        self.bot.tree.remove_command(self.menu.name, type=self.menu.type)

    # ------------------------------------------------------------ help card (DM)
    @staticmethod
    def parse_links(lines: list[str]) -> list[tuple[str, str]]:
        out = []
        for ln in lines or []:
            label, _, url = str(ln).partition("|")
            label, url = label.strip(), url.strip()
            if label and url.startswith(("http://", "https://")):
                out.append((label[:60], url))
        return out[:3]

    def help_view(self, guild: discord.Guild, cfg: dict, tickets: dict, rules: dict) -> discord.ui.LayoutView:
        text = cfg["text"].replace("{server}", guild.name)
        rows: list[list] = []
        first = []
        if cfg["report_enabled"]:
            first.append(ui.button("Report a member", f"sp:rep:{guild.id}", discord.ButtonStyle.danger, "🚨"))
        first.append(ui.button("What can the bot do?", "sp:cmds", discord.ButtonStyle.secondary, "❓"))
        rows.append(first)
        links = []
        if cfg["show_ticket"] and tickets.get("panel_channel"):
            links.append(ui.link_button("Open a ticket", f"https://discord.com/channels/{guild.id}/{tickets['panel_channel']}", "🎫"))
        if cfg["show_rules"] and rules.get("channel"):
            links.append(ui.link_button("Server rules", f"https://discord.com/channels/{guild.id}/{rules['channel']}", "📖"))
        for label, url in self.parse_links(cfg["links"]):
            links.append(ui.link_button(label, url, "🔗"))
        if links:
            rows.append(links[:5])
        return ui.card(cfg["title"], text, rows=rows, thumbnail=guild.icon.url if guild.icon else None,
                       footer=f"{guild.name} • I only answer with this help card in private messages")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is not None:
            return
        sent = 0
        for guild in list(self.bot.guilds):
            if not guild.get_member(message.author.id):
                continue
            data = await self.bot.settings.get(guild.id)
            cfg = data["support"]
            if not cfg["enabled"]:
                continue
            key = (message.author.id, guild.id)
            if time.time() - self.last_card.get(key, 0) < max(1, cfg["cooldown_min"]) * 60:
                continue
            self.last_card[key] = time.time()
            try:
                await message.channel.send(view=self.help_view(guild, cfg, data["tickets"], data["rules"]))
            except discord.HTTPException:
                return
            sent += 1
            if sent >= 3:
                break

    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        a = args[0]
        if a == "rep":
            gid = int(args[1])
            guild = self.bot.get_guild(gid)
            if not guild or not guild.get_member(interaction.user.id):
                return await ui.reply(interaction, ui.err("You are not on this server."))
            if not (await self.bot.settings.get(gid))["support"]["report_enabled"]:
                return await ui.reply(interaction, ui.err("Reports are not open on this server."))
            return await interaction.response.send_modal(ReportModal(self, gid))
        if a == "cmds":
            return await ui.reply(interaction, ui.card(
                "What can the bot do?",
                "`/report` — report a member to the team", "`/rank` `/leaderboard` — your level and the top members",
                "`/games` — live stats of our Roblox games", "`/serverinfo` `/userinfo` — information",
                "`/invites` — your invitations", "`/ticket` — in the server, to get help from the team",
                color=ui.MOON, footer="Commands work inside the server, not in private messages."))
        if a == "rp":
            if interaction.guild is None or not can_handle(interaction.user):
                return await ui.reply(interaction, ui.err("Moderation team only."))
            await interaction.response.defer(ephemeral=True)
            err = await self.resolve(interaction.guild, int(args[1]), args[2] == "ok", interaction.user.id)
            await ui.reply(interaction, ui.err(err) if err else ui.ok("Marked as handled." if args[2] == "ok" else "Report dismissed."))

    # ------------------------------------------------------------ slash command + context menu
    @app_commands.command(name="report", description="Report a member to the staff (private)")
    @app_commands.describe(member="The member you are reporting", reason="What happened?", proof="A screenshot (optional)")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 20)
    async def report(self, interaction: discord.Interaction, member: discord.Member, reason: app_commands.Range[str, 10, 1500],
                     proof: discord.Attachment | None = None):
        await interaction.response.defer(ephemeral=True)
        r, err = await self.submit(interaction.user, interaction.guild_id, str(member.id), reason,
                                   proof.url if proof else "", "command", member)
        await ui.reply(interaction, ui.err(err) if err else ui.ok(f"Your report **#{r.id}** was sent to the team. Thank you!"))

    async def report_from_menu(self, interaction: discord.Interaction, member: discord.Member):
        if not (await self.bot.settings.get(interaction.guild_id))["support"]["report_enabled"]:
            return await ui.reply(interaction, ui.err("Reports are not open on this server."))
        await interaction.response.send_modal(ReportModal(self, interaction.guild_id, target=member, source="menu"))

    # ------------------------------------------------------------ submission
    def find_target(self, guild: discord.Guild, text: str) -> discord.Member | None:
        text = text.strip()
        m = _ID.search(text)
        if m:
            found = guild.get_member(int(m.group(0)))
            if found:
                return found
        name = text.lstrip("@").strip().lower()
        if not name:
            return None
        found = guild.get_member_named(name)
        if found:
            return found
        return next((x for x in guild.members if x.display_name.lower() == name or x.name.lower() == name), None)

    async def submit(self, user: discord.abc.User, guild_id: int | None, who: str, reason: str, proof: str, source: str,
                     target: discord.Member | None = None) -> tuple[Report | None, str | None]:
        guild = self.bot.get_guild(guild_id or 0)
        if not guild:
            return None, "Server not found."
        cfg = (await self.bot.settings.get(guild.id))["support"]
        if not cfg["report_enabled"]:
            return None, "Reports are not open on this server."
        member = target or self.find_target(guild, who)
        if member and member.id == user.id:
            return None, "You cannot report yourself."
        if member and member.bot:
            return None, "Bots cannot be reported here: please contact the team through a ticket."
        tid = member.id if member else (int(_ID.search(who).group(0)) if _ID.search(who) else None)
        if tid == user.id:
            return None, "You cannot report yourself."
        async with self.bot.db.session() as s:
            since = utcnow() - timedelta(days=1)
            n = await s.scalar(select(func.count()).select_from(Report).where(Report.guild_id == guild.id, Report.reporter_id == user.id, Report.created_at >= since))
            if n >= max(1, cfg["report_max_per_day"]):
                return None, "You have sent too many reports today. Please try again tomorrow, or open a ticket."
            if tid:
                dup = await s.scalar(select(Report.id).where(Report.guild_id == guild.id, Report.reporter_id == user.id,
                                                             Report.target_id == tid, Report.status == "open"))
                if dup:
                    return None, f"You already have an open report about this member (#{dup}). The team will handle it."
            r = Report(guild_id=guild.id, reporter_id=user.id, target_id=tid, target_text=who.strip()[:120],
                       reason=reason.strip(), proof=proof.strip(), source=source)
            s.add(r)
            await s.commit()
            await s.refresh(r)
        await self.notify(guild, cfg, r, user)
        return r, None

    async def notify(self, guild: discord.Guild, cfg: dict, r: Report, reporter: discord.abc.User) -> None:
        panel = f"{config.PANEL_URL}/guild/{guild.id}/reports"
        ch = guild.get_channel(cfg["report_channel"] or 0)
        if isinstance(ch, discord.TextChannel):
            try:
                msg = await ch.send(view=report_view(r, reporter, panel))
                if cfg["report_ping_role"]:
                    await ch.send(content=f"<@&{cfg['report_ping_role']}> new report", allowed_mentions=discord.AllowedMentions(roles=[discord.Object(cfg["report_ping_role"])]),
                                  delete_after=5)
                async with self.bot.db.session() as s:
                    row = await s.get(Report, r.id)
                    row.channel_id, row.message_id = ch.id, msg.id
                    await s.commit()
            except discord.HTTPException as e:
                log.warning("Report channel refused the message: %s", e)
        # direct messages to the people who must know
        ids: list[int] = []
        if cfg["report_dm_owner"] and guild.owner_id:
            ids.append(guild.owner_id)
        ids += [int(x) for x in (str(v).strip() for v in cfg["report_dm_users"]) if x.isdigit()]
        for uid in dict.fromkeys(ids):
            if uid == reporter.id:
                continue
            try:
                user = guild.get_member(uid) or await self.bot.fetch_user(uid)
                await user.send(view=report_view(r, reporter, panel, buttons=False))
            except discord.HTTPException:
                pass
        await self.bot.send_log(guild, f"🚨 Report #{r.id}", f"**Reported:** <@{r.target_id}>" if r.target_id else f"**Reported:** {r.target_text}",
                                f"**Reporter:** <@{r.reporter_id}>", color=ui.WARN, mod=True)

    # ------------------------------------------------------------ decision
    async def resolve(self, guild: discord.Guild, report_id: int, handled: bool, by: int, note: str = "") -> str | None:
        async with self.bot.db.session() as s:
            r = await s.get(Report, report_id)
            if not r or r.guild_id != guild.id:
                return "Report not found."
            if r.status != "open":
                return "This report has already been handled."
            r.status, r.handler_id, r.handled_at = ("handled" if handled else "dismissed"), by, utcnow()
            if note:
                r.note = note[:500]
            await s.commit()
            await s.refresh(r)
        cfg = (await self.bot.settings.get(guild.id))["support"]
        reporter = guild.get_member(r.reporter_id)
        ch = guild.get_channel(r.channel_id or 0)
        if ch and r.message_id:
            try:
                await ch.get_partial_message(r.message_id).edit(view=report_view(r, reporter, f"{config.PANEL_URL}/guild/{guild.id}/reports"))
            except discord.HTTPException:
                pass
        if cfg["report_confirm_dm"]:
            try:
                user = reporter or await self.bot.fetch_user(r.reporter_id)
                await user.send(view=ui.card(f"🚨 Report #{r.id} reviewed",
                                             f"The team of **{guild.name}** reviewed your report. Thank you for helping keep the community safe.",
                                             color=ui.OK if handled else ui.MOON))
            except (discord.HTTPException, AttributeError):
                pass
        await self.bot.send_log(guild, f"🚨 Report #{r.id} {'handled' if handled else 'dismissed'}", f"**By:** <@{by}>", color=ui.OK if handled else ui.MOON, mod=True)
        return None


async def setup(bot):
    await bot.add_cog(Support(bot))
