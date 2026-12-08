from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from .. import ui
from ..utils.helpers import parse_color

log = logging.getLogger("osbot.rules")


def build_rules(cfg: dict) -> discord.ui.LayoutView:
    """Rules in V2 components: one text block per article, separated by dividers."""
    view = discord.ui.LayoutView(timeout=None)
    c = discord.ui.Container(accent_colour=parse_color(cfg.get("color")))
    c.add_item(discord.ui.TextDisplay(f"## 📜 {cfg['title']}"))
    if cfg.get("image_url", "").startswith("http"):
        c.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(cfg["image_url"])))
    budget = 3300  # V2 message text limit: 4000 characters in total
    for block in [b.strip() for b in cfg.get("body", "").replace("\r", "").split("\n---\n") if b.strip()]:
        block = block[: max(0, min(1500, budget))]
        if not block:
            break
        budget -= len(block)
        c.add_item(discord.ui.Separator())
        c.add_item(discord.ui.TextDisplay(block))
    if cfg.get("accept_enabled") and cfg.get("accept_role"):
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.ActionRow(ui.button((cfg.get("accept_label") or "I accept")[:80], "rg:accept",
                                                  discord.ButtonStyle.success, "✅")))
    if cfg.get("footer"):
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.TextDisplay(f"-# {cfg['footer'][:200]}"))
    view.add_item(c)
    return view


class Rules(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.routes["rg"] = self.on_component

    async def publish(self, guild: discord.Guild) -> str | None:
        """Post the rules, or update the existing message. Returns an error message if any."""
        data = await self.bot.settings.get(guild.id)
        cfg = data["rules"]
        ch = guild.get_channel(cfg["channel"] or 0)
        if not isinstance(ch, discord.TextChannel):
            return "Pick (and save) a channel for the rules."
        view = build_rules(cfg)
        try:
            if cfg.get("message_id"):
                try:
                    await ch.get_partial_message(cfg["message_id"]).edit(view=view)
                    return None
                except discord.NotFound:
                    pass
            msg = await ch.send(view=view)
        except discord.HTTPException as e:
            return f"Discord refused: {e.text}"
        await self.bot.settings.set(guild.id, "rules.message_id", msg.id)
        return None

    @app_commands.command(name="rules", description="Post or update the rules in the configured channel")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def rules_cmd(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        err = await self.publish(interaction.guild)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Rules posted. Edit them in the web panel (Rules tab)."))

    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        cfg = (await self.bot.settings.get(interaction.guild_id))["rules"]
        role = interaction.guild.get_role(cfg.get("accept_role") or 0)
        if not role or role >= interaction.guild.me.top_role:
            return await ui.reply(interaction, ui.err("The acceptance role is not configured correctly."))
        member = interaction.user
        if role in member.roles:
            return await ui.reply(interaction, ui.ok("You have already accepted the rules 🌙"))
        try:
            await member.add_roles(role, reason="Rules accepted")
            rm = interaction.guild.get_role(cfg.get("remove_role") or 0)
            if rm and rm in member.roles:
                await member.remove_roles(rm, reason="Rules accepted")
        except discord.HTTPException:
            return await ui.reply(interaction, ui.err("I could not give you the role (bot permissions)."))
        await ui.reply(interaction, ui.ok("Thanks! Welcome to the server 🌙"))


async def setup(bot):
    await bot.add_cog(Rules(bot))
