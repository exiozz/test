import discord
from discord import app_commands
from discord.ext import commands

from .. import config, ui
from ..utils.helpers import fmt_duration
from ..db import utcnow


class Core(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ping", description="Affiche la latence du bot")
    async def ping(self, interaction: discord.Interaction):
        up = int((utcnow() - self.bot.started_at).total_seconds())
        await ui.reply(interaction, ui.card("Pong 🌙", f"Latence : **{round(self.bot.latency * 1000)} ms**",
                                            f"En ligne depuis : **{fmt_duration(up)}**", color=ui.MOON))

    @app_commands.command(name="panel", description="Ouvre le panel de configuration du bot")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def panel(self, interaction: discord.Interaction):
        url = f"{config.PANEL_URL}/guild/{interaction.guild_id}"
        await ui.reply(interaction, ui.card("Panel Os'Studio", "Configure le bot depuis ton navigateur : modération, "
                                            "sécurité, tickets, accueil, rôles, concours...",
                                            buttons=[ui.link_button("Ouvrir le panel", url, "🌙")]))

    @app_commands.command(name="aide", description="Liste ce que sait faire le bot")
    async def aide(self, interaction: discord.Interaction):
        await ui.reply(interaction, ui.card(
            "Os'Bot — aide",
            "**Modération** : `/ban` `/kick` `/timeout` `/warn` `/warns` `/unwarn` `/purge` `/slowmode` `/lock`",
            "**Sécurité** : anti-spam, anti-raid, anti-liens, anti-nuke, vérification (`/verification`, `/raidmode`)",
            "**Tickets** : `/ticket panel` — tickets en plusieurs étapes avec transcription",
            "**Vocaux** : salon « Join to create » avec panneau de contrôle",
            "**Rôles** : `/rolepanel` — boutons, menus ou réactions",
            "**Concours** : `/giveaway start`",
            "**Stats** : `/stats setup`",
            "**Niveaux** : `/rank` `/leaderboard` • **Invitations** : `/invites` `/invites-top`",
            "**Jeux Roblox** : `/jeux` • **Devlogs** : `/devlog` • **Annonces** : `/annonce`",
            "**Réseaux** : `/notif ajouter` • **Candidatures** : `/candidatures-panneau`",
            "**Anti-arnaque** : `/antiscam ajouter-image` • **Équipe** : `/staff-stats`",
            "**Panel web** : `/panel`",
            color=ui.MOON))


async def setup(bot):
    await bot.add_cog(Core(bot))
