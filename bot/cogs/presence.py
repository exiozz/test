"""Bot profile: online status + activity ("Playing / Watching / ..."), editable from the panel or /presence."""
from __future__ import annotations

import json
import logging
import time

import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import config, ui
from ..db import BotConfig

log = logging.getLogger("osbot.presence")

STATUSES = {"online": "Online", "idle": "Idle", "dnd": "Do not disturb", "invisible": "Invisible"}
TYPES = {"playing": "Playing", "watching": "Watching", "listening": "Listening to", "competing": "Competing in",
         "streaming": "Streaming", "custom": "Custom status"}
DEFAULT = {"enabled": True, "status": "online", "type": "playing", "lines": ["Os'Studio • /help"],
           "interval": 60, "stream_url": ""}
VARIABLES = "{servers} {members} {players}"


def clean(raw: dict | None) -> dict:
    """Validate a stored / submitted config and fill in defaults."""
    d = dict(DEFAULT)
    raw = raw or {}
    d["enabled"] = bool(raw.get("enabled", d["enabled"]))
    d["status"] = raw.get("status") if raw.get("status") in STATUSES else d["status"]
    d["type"] = raw.get("type") if raw.get("type") in TYPES else d["type"]
    lines = raw.get("lines", d["lines"])
    if isinstance(lines, str):
        lines = lines.splitlines()
    d["lines"] = [str(x).strip()[:128] for x in lines if str(x).strip()][:10] or list(DEFAULT["lines"])
    try:
        d["interval"] = min(3600, max(20, int(raw.get("interval", d["interval"]))))
    except (TypeError, ValueError):
        pass
    url = str(raw.get("stream_url", "") or "").strip()
    d["stream_url"] = url[:200] if url.startswith(("https://www.twitch.tv/", "https://twitch.tv/", "https://www.youtube.com/", "https://youtube.com/")) else ""
    return d


class Presence(commands.Cog):
    """Status and activity of the bot."""

    def __init__(self, bot):
        self.bot = bot
        self.cfg: dict = dict(DEFAULT)
        self.index = 0
        self.last_change = 0.0
        self.shown: tuple | None = None
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    # ------------------------------------------------------------ storage
    async def load(self) -> dict:
        async with self.bot.db.session() as s:
            row = await s.get(BotConfig, "presence")
        try:
            self.cfg = clean(json.loads(row.data) if row else None)
        except ValueError:
            self.cfg = clean(None)
        return self.cfg

    async def save(self, raw: dict) -> dict:
        self.cfg = clean(raw)
        async with self.bot.db.session() as s:
            row = await s.get(BotConfig, "presence")
            payload = json.dumps(self.cfg, ensure_ascii=False)
            if row:
                row.data = payload
            else:
                s.add(BotConfig(key="presence", data=payload))
            await s.commit()
        self.index, self.shown = 0, None
        await self.apply()
        return self.cfg

    # ------------------------------------------------------------ rendering
    def fill(self, text: str) -> str:
        roblox = self.bot.get_cog("Roblox")
        players = sum(roblox.total_playing(g.id) for g in self.bot.guilds) if roblox else 0
        members = sum(g.member_count or 0 for g in self.bot.guilds)
        return (text.replace("{servers}", str(len(self.bot.guilds))).replace("{members}", f"{members:,}")
                .replace("{players}", f"{players:,}"))[:128]

    def current_text(self) -> str:
        lines = self.cfg["lines"]
        return self.fill(lines[self.index % len(lines)])

    def build_activity(self) -> discord.BaseActivity | None:
        c = self.cfg
        if not c["enabled"]:
            return None
        text = self.current_text()
        if c["type"] == "custom":
            return discord.CustomActivity(name=text)
        if c["type"] == "streaming" and c["stream_url"]:
            return discord.Streaming(name=text, url=c["stream_url"])
        kind = {"playing": discord.ActivityType.playing, "watching": discord.ActivityType.watching,
                "listening": discord.ActivityType.listening, "competing": discord.ActivityType.competing,
                "streaming": discord.ActivityType.playing}[c["type"]]
        return discord.Activity(type=kind, name=text)

    async def apply(self) -> None:
        if not self.bot.is_ready():
            return
        act = self.build_activity()
        status = self.cfg["status"]
        if getattr(self.bot, "maintenance_on", False):      # maintenance mode overrides the normal presence
            act, status = discord.CustomActivity(name="🛠️ Maintenance in progress"), "dnd"
        key = (status, getattr(act, "name", None), getattr(act, "type", None))
        if key == self.shown:
            return
        try:
            await self.bot.change_presence(status=discord.Status(status), activity=act)
            self.shown = key
        except Exception:
            log.exception("Could not update the presence")

    # ------------------------------------------------------------ loop
    @tasks.loop(seconds=15)
    async def loop(self):
        now = time.monotonic()
        if self.cfg["enabled"] and len(self.cfg["lines"]) > 1 and now - self.last_change >= self.cfg["interval"]:
            self.index += 1
            self.last_change = now
        elif self.last_change == 0:
            self.last_change = now
        await self.apply()   # also refreshes {servers}/{members}/{players} when they change

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()
        await self.load()

    # ------------------------------------------------------------ command (bot owners only)
    group = app_commands.Group(name="presence", description="Bot status and activity (bot owners only)", guild_only=False,
                               default_permissions=discord.Permissions(administrator=True))

    @staticmethod
    async def owner_check(interaction: discord.Interaction) -> bool:
        if interaction.user.id in config.OWNER_IDS:
            return True
        await ui.reply(interaction, ui.err("Only the bot owners can change the bot's presence."))
        return False

    @group.command(name="show", description="Show the current presence settings")
    async def show(self, interaction: discord.Interaction):
        if not await self.owner_check(interaction):
            return
        c = self.cfg
        await ui.reply(interaction, ui.card(
            "🎭 Bot presence",
            f"**Activity:** {'enabled' if c['enabled'] else 'disabled'}",
            f"**Status:** {STATUSES[c['status']]}",
            f"**Type:** {TYPES[c['type']]}",
            "**Texts:**\n" + "\n".join(f"• {x}" for x in c["lines"]),
            f"**Rotation:** every {c['interval']}s" if len(c["lines"]) > 1 else "",
            footer=f"Variables: {VARIABLES} • full editor in the web panel"))

    @group.command(name="set", description="Change the status, activity type and/or text")
    @app_commands.describe(status="Online status", type="Activity type", text="Text of the activity (use \\n for several rotating texts)")
    @app_commands.choices(status=[app_commands.Choice(name=v, value=k) for k, v in STATUSES.items()],
                          type=[app_commands.Choice(name=v, value=k) for k, v in TYPES.items()])
    async def set_cmd(self, interaction: discord.Interaction, status: app_commands.Choice[str] | None = None,
                      type: app_commands.Choice[str] | None = None, text: str | None = None):
        if not await self.owner_check(interaction):
            return
        await interaction.response.defer(ephemeral=True)
        c = dict(self.cfg)
        if status:
            c["status"] = status.value
        if type:
            c["type"] = type.value
        if text:
            c["lines"] = text.replace("\\n", "\n").splitlines()
        c["enabled"] = True if (type or text) else c["enabled"]
        await self.save(c)
        await ui.reply(interaction, ui.ok("Presence updated."))

    @group.command(name="toggle", description="Turn the activity on or off (the status stays)")
    @app_commands.describe(enabled="Show the activity?")
    async def toggle(self, interaction: discord.Interaction, enabled: bool):
        if not await self.owner_check(interaction):
            return
        await interaction.response.defer(ephemeral=True)
        await self.save({**self.cfg, "enabled": enabled})
        await ui.reply(interaction, ui.ok("Activity enabled." if enabled else "Activity disabled."))


async def setup(bot):
    await bot.add_cog(Presence(bot))
