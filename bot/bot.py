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
    "bot.cogs.antiscam", "bot.cogs.presence", "bot.cogs.support", "bot.cogs.roleicons", "bot.cogs.ai", "bot.cogs.counting", "bot.cogs.streaks", "bot.cogs.sticky", "bot.cogs.translate", "bot.cogs.activity", "bot.cogs.monitor", "bot.cogs.maintenance", "bot.cogs.resilience", "bot.cogs.publish", "bot.cogs.music", "bot.cogs.musicdiag",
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
            status=discord.Status.online,
        )
        self.db = Database(config.DATABASE_URL)
        self.settings = SettingsStore(self.db)
        self.routes: dict[str, Route] = {}
        self.panel_runner = None
        self.started_at = utcnow()
        self.tree.on_error = self.on_app_command_error

    # ------------------------------------------------------------------ cycle de vie
    async def sync_global_commands(self) -> None:
        """tree.sync(), but safe once the Discord Activity is enabled: Discord then adds an 'Entry Point' (Launch) command to the
        app, and a bulk update that forgets it is refused with error 50240. In that case we resend our commands plus the Entry Point."""
        try:
            await self.tree.sync()
            return
        except discord.HTTPException as e:
            if e.code != 50240:
                raise
        existing = await self.http.get_global_commands(self.application_id)
        keep = []
        for c in existing:
            if c.get("type") == 4:                      # PRIMARY_ENTRY_POINT
                keep.append({k: c[k] for k in ("id", "name", "description", "type", "handler", "integration_types", "contexts",
                                                "default_member_permissions", "nsfw", "name_localizations", "description_localizations") if k in c})
        payload = [cmd.to_dict(self.tree) for cmd in self.tree._get_all_commands(guild=None)] + keep
        await self.http.bulk_upsert_global_commands(self.application_id, payload)
        log.info("Slash commands synced (kept %s Activity entry point command).", len(keep))

    async def setup_hook(self) -> None:
        await self.db.init()
        for ext in EXTENSIONS:
            try:
                await self.load_extension(ext)
                log.info("Module loaded: %s", ext)
            except Exception:
                log.error("Impossible de charger %s\n%s", ext, traceback.format_exc())
        try:
            if config.DEV_GUILD_ID:
                guild = discord.Object(config.DEV_GUILD_ID)
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
            await self.sync_global_commands()
            log.info("Slash commands synced.")
        except Exception:
            log.error("Could not sync commands\n%s", traceback.format_exc())
        if config.PANEL_ENABLED:
            try:
                from panel.app import start_panel
                self.panel_runner = await start_panel(self)
                log.info("Web panel started on port %s (%s)", config.PANEL_PORT, config.PANEL_URL)
            except Exception:
                log.error("The web panel could not start\n%s", traceback.format_exc())

    async def close(self) -> None:
        if self.panel_runner:
            await self.panel_runner.cleanup()
        await super().close()
        await self.db.close()

    async def on_ready(self) -> None:
        log.info("Logged in as %s (%s servers)", self.user, len(self.guilds))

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
            log.error("Error in component %s\n%s", cid, traceback.format_exc())
            try:
                await ui.reply(interaction, ui.err("Something went wrong. Please try again in a moment."))
            except Exception:
                pass

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        if isinstance(error, app_commands.MissingPermissions):
            msg = "You don't have permission to use this command."
        elif isinstance(error, app_commands.BotMissingPermissions):
            msg = "I'm missing permissions: " + ", ".join(error.missing_permissions)
        elif isinstance(error, app_commands.CommandOnCooldown):
            msg = f"Slow down! Try again in {error.retry_after:.0f}s."
        elif isinstance(error, app_commands.NoPrivateMessage):
            msg = "This command only works in a server."
        else:
            log.error("Command error\n%s", "".join(traceback.format_exception(error)))
            msg = "Something went wrong while running the command."
        try:
            await ui.reply(interaction, ui.err(msg))
        except Exception:
            pass

    # ------------------------------------------------------------------ shared helpers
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
