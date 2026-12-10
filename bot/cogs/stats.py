from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import func, select

from .. import ui
from ..db import Ticket
from ..utils import lune as lune_life

log = logging.getLogger("osbot.stats")


class Stats(commands.Cog):
    """Stats channels (counters shown in voice channel names)."""

    def __init__(self, bot):
        self.bot = bot
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    async def values(self, guild: discord.Guild) -> dict:
        async with self.bot.db.session() as s:
            tickets = await s.scalar(select(func.count()).select_from(Ticket).where(Ticket.guild_id == guild.id, Ticket.status == "open")) or 0
        bots = sum(1 for m in guild.members if m.bot)
        roblox = self.bot.get_cog("Roblox")
        players = roblox.total_playing(guild.id) if roblox else 0
        in_voice = sum(1 for vc in guild.voice_channels for m in vc.members if not m.bot)
        carer = await lune_life.last_carer(self.bot.db, guild.id)
        who = "—"
        if carer:
            m = guild.get_member(carer[0])
            who = (m.display_name if m else carer[1]) or "—"
            who = who.replace("\n", " ").strip()[:24] or "—"
        return {"voice": in_voice, "lune": who, "players": players, "members": guild.member_count or len(guild.members), "humans": (guild.member_count or len(guild.members)) - bots,
                "bots": bots, "boosts": guild.premium_subscription_count or 0, "channels": len(guild.channels), "tickets": tickets}

    async def update_guild(self, guild: discord.Guild) -> int:
        cfg = (await self.bot.settings.get(guild.id))["stats"]
        if not cfg["enabled"]:
            return 0
        vals, changed = await self.values(guild), 0
        for key, cid in (cfg.get("channels") or {}).items():
            item, ch = cfg["items"].get(key), guild.get_channel(cid)
            if not item or not item["enabled"] or ch is None:
                continue
            name = item["name"].replace("{n}", str(vals.get(key, 0)))[:100]
            if ch.name != name:
                try:
                    await ch.edit(name=name, reason="Statistics")
                    changed += 1
                except discord.HTTPException:
                    pass
        return changed

    async def build(self, guild: discord.Guild) -> int:
        """Create (or recreate) the stats channels for the enabled items."""
        data = await self.bot.settings.get(guild.id)
        cfg = data["stats"]
        cat = guild.get_channel(cfg.get("category") or 0)
        if not isinstance(cat, discord.CategoryChannel):
            cat = await guild.create_category("📊 Statistiques", position=0)
            cfg["category"] = cat.id
        deny = {guild.default_role: discord.PermissionOverwrite(connect=False, view_channel=True)}
        vals = await self.values(guild)
        chans = dict(cfg.get("channels") or {})
        for key, item in cfg["items"].items():
            existing = guild.get_channel(chans.get(key) or 0)
            if item["enabled"] and existing is None:
                ch = await guild.create_voice_channel(item["name"].replace("{n}", str(vals.get(key, 0))), category=cat, overwrites=deny)
                chans[key] = ch.id
            elif not item["enabled"] and existing is not None:
                await existing.delete(reason="Stat disabled")
                chans.pop(key, None)
        cfg["channels"], cfg["enabled"] = chans, True
        await self.bot.settings.save(guild.id, data)
        return len(chans)

    @app_commands.command(name="stats-setup", description="Create the server statistics channels")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def setup_cmd(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            n = await self.build(interaction.guild)
        except discord.HTTPException as e:
            return await ui.reply(interaction, ui.err(f"Failed: {e.text}"))
        await ui.reply(interaction, ui.ok(f"**{n}** stats channel(s) set up. Choose which ones to show in the web panel."))

    @app_commands.command(name="serverinfo", description="Show information about the server")
    @app_commands.guild_only()
    async def serverinfo(self, interaction: discord.Interaction):
        g, v = interaction.guild, await self.values(interaction.guild)
        await ui.reply(interaction, ui.card(
            g.name, f"**Owner:** <@{g.owner_id}>", f"**Created:** {discord.utils.format_dt(g.created_at, 'D')}",
            f"**Members:** {v['members']} ({v['humans']} humans • {v['bots']} bots)",
            f"**Channels:** {v['channels']} • **Roles:** {len(g.roles)} • **Boosts :** {v['boosts']}",
            f"**In voice:** {v['voice']} • **Last took care of Lune:** {v['lune']}",
            thumbnail=g.icon.url if g.icon else None, color=ui.MOON), ephemeral=False)

    @tasks.loop(minutes=10)
    async def loop(self):
        for g in self.bot.guilds:
            try:
                await self.update_guild(g)
            except Exception:
                log.exception("Stats %s", g.id)

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Stats(bot))
