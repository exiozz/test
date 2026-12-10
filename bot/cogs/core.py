import discord
from discord import app_commands
from discord.ext import commands

from .. import config, ui
from ..utils.helpers import fmt_duration
from ..db import utcnow


class Core(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ping", description="Show the bot latency")
    async def ping(self, interaction: discord.Interaction):
        up = int((utcnow() - self.bot.started_at).total_seconds())
        await ui.reply(interaction, ui.card("Pong 🌙", f"Latency: **{round(self.bot.latency * 1000)} ms**",
                                            f"Online for: **{fmt_duration(up)}**", color=ui.MOON))

    @app_commands.command(name="panel", description="Open the bot configuration panel")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def panel(self, interaction: discord.Interaction):
        url = f"{config.PANEL_URL}/guild/{interaction.guild_id}"
        await ui.reply(interaction, ui.card("Panel Os'Studio", "Configure the bot from your browser: moderation, "
                                            "security, tickets, welcome, roles, giveaways...",
                                            buttons=[ui.link_button("Open the panel", url, "🌙")]))

    @app_commands.command(name="help", description="List what the bot can do")
    async def help(self, interaction: discord.Interaction):
        await ui.reply(interaction, ui.card(
            "Os'Gestion — help",
            "**Moderation**: `/warn` `/warns` `/unwarn` `/timeout` `/kick` `/ban` `/unban` `/purge` `/slowmode` `/lock` `/userinfo` `/sticky`",
            "**Security**: anti-spam, anti-raid, anti-links, anti-nuke, anti-scam, verification (`/verification`, `/raidmode`)",
            "**Tickets**: `/ticket panel` — multi-step tickets with transcripts, automatic help first, `/humain` to call the team",
            "**Voice**: join-to-create channels with a control panel (`/voice-setup`, `/voice-panel`)",
            "**Roles**: `/rolepanel` — buttons, menus or reactions • **Rules**: `/rules`",
            "**Giveaways**: `/giveaway` • **Stats**: `/stats-setup` `/serverinfo`",
            "**Levels**: `/rank` `/leaderboard` • **Invites**: `/invites` `/invites-top`",
            "**Roblox games**: `/games` • **Devlogs**: `/devlog` • **Announcements**: `/announce`",
            "**Social alerts**: `/notify add` • **Applications**: `/applications-panel`",
            "**Anti-scam**: `/antiscam add-image` • **Team**: `/staff-stats` `/serverstats`",
            "**Publish**: `/say` (plain message) • `/embed` (announcement box) — also in the dashboard page *Publish a message*",
            "**Maintenance**: `/maintenance start|end|status` — locks chosen channels, announces it, and the bot catches up (counting, welcomes) after a downtime",
            "**Translation**: react with 🇫🇷 or 🇬🇧 under any message to get it translated",
            "**Support**: write to the bot in private for the help card • `/report` a member\n"
            "**Web panel**: `/panel` • **Bot owners**: `/presence` (status & activity)",
            color=ui.MOON))


async def setup(bot):
    await bot.add_cog(Core(bot))
