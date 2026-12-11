from __future__ import annotations

import logging
import re
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from .. import ui
from ..utils.helpers import parse_color

log = logging.getLogger("osbot.welcome")
ASSETS = Path(__file__).resolve().parents[2] / "assets"
CHAN_RE = re.compile(r"(?<![\w<])#([\w\-éèêàâîôûùçÀ-ÿ]+)")


def fill(text: str, member: discord.Member) -> str:
    g = member.guild
    out = (text or "").replace("{user}", member.mention).replace("{username}", member.display_name) \
        .replace("{server}", g.name).replace("{count}", str(g.member_count or len(g.members)))

    def chan(m: re.Match) -> str:
        name = m.group(1).lower()
        for c in g.channels:
            if c.name.lower() == name or c.name.lower().endswith(name):
                return c.mention
        return m.group(0)
    return CHAN_RE.sub(chan, out)


def build_welcome(member: discord.Member, cfg: dict) -> tuple[discord.ui.LayoutView, list[discord.File]]:
    """Welcome message using V2 components: title + avatar, text, banner, footer."""
    files: list[discord.File] = []
    image = None
    banner = cfg.get("banner", "default")
    if banner == "default" and (ASSETS / "banner.png").exists():
        files.append(discord.File(ASSETS / "banner.png", filename="banner.png"))
        image = "attachment://banner.png"
    elif banner == "custom" and cfg.get("banner_url"):
        image = cfg["banner_url"]
    body = fill(cfg.get("body", ""), member)
    items = [discord.ui.Separator()]
    if body:
        items.append(discord.ui.TextDisplay(body))
    view = ui.card(fill(cfg["title"], member), fill(cfg["intro"], member), color=parse_color(cfg.get("color")),
                   thumbnail=member.display_avatar.url, image=image, items=items, footer=fill(cfg.get("footer", ""), member) or None)
    return view, files


class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        try:
            await self._join(member)
        except Exception:
            log.exception("Welcome failed for %s (%s)", member, member.id)

    async def _join(self, member: discord.Member):
        cfg = (await self.bot.settings.get(member.guild.id))["welcome"]
        if cfg["autoroles"] and not member.bot:
            roles = [r for r in (member.guild.get_role(i) for i in cfg["autoroles"]) if r and r < member.guild.me.top_role]
            if roles:
                try:
                    await member.add_roles(*roles, reason="Automatic roles")
                except discord.HTTPException as e:
                    log.warning("Automatic roles not given to %s: %s", member, e)
        if not cfg["enabled"]:
            return
        ch = member.guild.get_channel(cfg["channel"] or 0)
        if not isinstance(ch, discord.abc.Messageable):
            log.warning("Welcome is on but its channel (%s) was not found: pick it again in the panel", cfg["channel"])
        else:
            perms = ch.permissions_for(member.guild.me)
            if not (perms.view_channel and perms.send_messages):
                log.warning("Welcome: I cannot write in #%s (missing View Channel / Send Messages)", ch)
            else:
                await self._send_welcome(ch, member, cfg, perms.attach_files)
        if cfg["dm_enabled"] and not member.bot:
            try:
                await member.send(view=ui.card(f"Welcome to {member.guild.name}", fill(cfg["dm_text"], member), color=parse_color(cfg.get("color"))))
            except discord.HTTPException:
                pass

    async def _send_welcome(self, ch, member: discord.Member, cfg: dict, can_attach: bool):
        """Sends the welcome. If it is refused (banner file, permissions...), tries again without the banner image."""
        for attempt in (1, 2):
            try:
                view, files = build_welcome(member, cfg if attempt == 1 and can_attach else {**cfg, "banner": "none"})
                await ch.send(view=view, files=files, allowed_mentions=discord.AllowedMentions(users=True), silent=bool(cfg.get("silent")))
                return
            except discord.HTTPException as e:
                log.warning("Welcome message failed (attempt %s): %s", attempt, e)
        log.error("Welcome message for %s could not be sent", member)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        cfg = (await self.bot.settings.get(member.guild.id))["welcome"]
        if not cfg["leave_enabled"]:
            return
        ch = member.guild.get_channel(cfg["leave_channel"] or 0)
        if isinstance(ch, discord.abc.Messageable):
            try:
                await ch.send(view=ui.card(None, "👋 " + fill(cfg["leave_text"], member), color=ui.WARN),
                              allowed_mentions=discord.AllowedMentions.none(), silent=bool(cfg.get("silent")))
            except discord.HTTPException:
                pass

    @app_commands.command(name="welcome-test", description="Preview the welcome message with your profile")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def test(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["welcome"]
        view, files = build_welcome(interaction.user, cfg)
        await interaction.response.send_message(view=view, files=files, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Welcome(bot))
