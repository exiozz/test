from __future__ import annotations

import logging
import traceback
from typing import Awaitable, Callable

import discord
from discord import app_commands
from discord.ext import commands

from . import config, ui
from .db import Database, utcnow
from .settings import SettingsStore

log = logging.getLogger("osbot")

EXTENSIONS = [
    "bot.cogs.core", "bot.cogs.logs", "bot.cogs.moderation", "bot.cogs.security", "bot.cogs.welcome", "bot.cogs.rules",
    "bot.cogs.tickets", "bot.cogs.voice", "bot.cogs.roles", "bot.cogs.giveaways", "bot.cogs.stats",
    "bot.cogs.roblox", "bot.cogs.devlog", "bot.cogs.announcements", "bot.cogs.levels", "bot.cogs.starboard",
    "bot.cogs.socials", "bot.cogs.applications", "bot.cogs.appeals", "bot.cogs.invites", "bot.cogs.staffstats",
    "bot.cogs.antiscam",
]

Route = Callable[[discord.Interaction, list[str]], Awaitable[None]]


class OsBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=True, replied_user=False),
            activity=discord.Game("Os'Studio • /aide"),
        )
        self.db = Database(config.DATABASE_URL)
        self.settings = SettingsStore(self.db)
        self.routes: dict[str, Route] = {}
        self.panel_runner = None
        self.started_at = utcnow()
        self.tree.on_error = self.on_app_command_error

    # ------------------------------------------------------------------ cycle de vie
    async def setup_hook(self) -> None:
        await self.db.init()
        for ext in EXTENSIONS:
            try:
                await self.load_extension(ext)
                log.info("Module chargé : %s", ext)
            except Exception:
                log.error("Impossible de charger %s\n%s", ext, traceback.format_exc())
        try:
            if config.DEV_GUILD_ID:
                guild = discord.Object(config.DEV_GUILD_ID)
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
            await self.tree.sync()
            log.info("Commandes slash synchronisées.")
        except Exception:
            log.error("Synchronisation des commandes impossible\n%s", traceback.format_exc())
        if config.PANEL_ENABLED:
            try:
                from panel.app import start_panel
                self.panel_runner = await start_panel(self)
                log.info("Panel web démarré sur le port %s (%s)", config.PANEL_PORT, config.PANEL_URL)
            except Exception:
                log.error("Le panel web n'a pas pu démarrer\n%s", traceback.format_exc())

    async def close(self) -> None:
        if self.panel_runner:
            await self.panel_runner.cleanup()
        await super().close()
        await self.db.close()

    async def on_ready(self) -> None:
        log.info("Connecté en tant que %s (%s serveurs)", self.user, len(self.guilds))

    # ------------------------------------------------------------------ boutons persistants
    async def on_interaction(self, interaction: discord.Interaction) -> None:
        if interaction.type is not discord.InteractionType.component:
            return
        cid = (interaction.data or {}).get("custom_id", "")
        prefix, _, rest = cid.partition(":")
        handler = self.routes.get(prefix)
        if not handler:
            return
        try:
            await handler(interaction, rest.split(":") if rest else [])
        except Exception:
            log.error("Erreur dans le composant %s\n%s", cid, traceback.format_exc())
            try:
                await ui.reply(interaction, ui.err("Une erreur est survenue. Réessaie dans un instant."))
            except Exception:
                pass

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        if isinstance(error, app_commands.MissingPermissions):
            msg = "Tu n'as pas la permission d'utiliser cette commande."
        elif isinstance(error, app_commands.BotMissingPermissions):
            msg = "Il me manque des permissions : " + ", ".join(error.missing_permissions)
        elif isinstance(error, app_commands.CommandOnCooldown):
            msg = f"Doucement ! Réessaie dans {error.retry_after:.0f}s."
        elif isinstance(error, app_commands.NoPrivateMessage):
            msg = "Cette commande ne fonctionne que sur un serveur."
        else:
            log.error("Erreur de commande\n%s", "".join(traceback.format_exception(error)))
            msg = "Une erreur est survenue pendant la commande."
        try:
            await ui.reply(interaction, ui.err(msg))
        except Exception:
            pass

    # ------------------------------------------------------------------ outils partagés
    async def send_log(self, guild: discord.Guild, title: str, *lines: str, color: int = ui.INFO,
                       category: str | None = None, mod: bool = False) -> None:
        s = (await self.settings.get(guild.id))["logs"]
        if not s["enabled"] or (category and not s.get(category, True)):
            return
        ch_id = (s.get("mod_channel") if mod else None) or s.get("channel")
        ch = guild.get_channel(ch_id) if ch_id else None
        if not isinstance(ch, discord.abc.Messageable):
            return
        try:
            await ch.send(view=ui.card(title, *lines, color=color), allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            pass
