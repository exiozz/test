"""Role icons: puts the bundled icons (bot/assets/role_icons) on the matching roles of the server."""
from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from .. import ui

log = logging.getLogger("osbot.roleicons")
ICONS = Path(__file__).resolve().parent.parent / "assets" / "role_icons"


def role_key(name: str) -> str:
    """'> Os’Developer' -> "os'developer", '--- Bot ---' -> 'bot', '· Founder' -> 'founder'."""
    n = name.replace("’", "'").replace("‘", "'").lower()
    return re.sub(r"^[^a-z0-9']+|[^a-z0-9']+$", "", n)


# other names a role can have -> icon to use
ALIASES = {
    "os'gestion": "os'bot", "osgestion": "os'bot", "gestion": "os'bot",
    "cm": "community manager", "community mod": "community manager", "tester": "beta tester", "testers": "beta tester", "qa": "beta tester",
    "beta": "beta tester", "developer": "os'developer", "dev": "os'developer", "scripters": "scripter", "artist": "designer",
    "graphic designer": "designer", "ui designer": "designer", "3d artist": "modeler", "modeller": "modeler", "builders": "builder",
    "animators": "animator", "youtuber": "content creator", "streamer": "content creator", "creator": "content creator",
    "events": "event manager", "event host": "event manager", "partners": "partner", "giveaway winner": "winner", "champion": "winner",
    "supporter": "early supporter", "helpers": "helper", "composer": "sound designer", "musician": "sound designer",
    "co-founder": "founder", "co founder": "founder", "owner": "founder", "mod": "moderator", "admin": "administrator",
}


def icon_file(key: str) -> Path:
    key = ALIASES.get(key, key)
    return ICONS / (key.replace("'", "").replace(" ", "_") + ".png")


def matches(guild: discord.Guild) -> list[tuple[discord.Role, Path]]:
    out = []
    for role in reversed(guild.roles):
        if role.is_default():
            continue
        f = icon_file(role_key(role.name))
        if f.exists():
            out.append((role, f))
    return out


class RoleIcons(commands.Cog):
    group = app_commands.Group(name="role-icons", description="Role icons of the server", guild_only=True,
                               default_permissions=discord.Permissions(manage_roles=True))

    def __init__(self, bot):
        self.bot = bot

    @group.command(name="check", description="Show which roles would get an icon")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def check(self, interaction: discord.Interaction):
        found = matches(interaction.guild)
        names = {r.id for r, _ in found}
        lines = [f"✅ {r.mention}" for r, _ in found] or ["No role matches the bundled icons."]
        others = [r.name for r in reversed(interaction.guild.roles) if not r.is_default() and r.id not in names]
        boost = "ROLE_ICONS" in interaction.guild.features
        await ui.reply(interaction, ui.card(
            "Role icons", *lines,
            f"\n**Left untouched:** {', '.join(others[:15]) or '—'}" if others else "",
            "✅ This server can use role icons." if boost else "⚠️ This server cannot use role icons yet: it needs **Boost level 2**.",
            color=ui.MOON))

    @group.command(name="apply", description="Put the bundled icons on the matching roles")
    @app_commands.checks.has_permissions(manage_roles=True)
    @app_commands.checks.bot_has_permissions(manage_roles=True)
    async def apply(self, interaction: discord.Interaction):
        guild = interaction.guild
        if "ROLE_ICONS" not in guild.features:
            return await ui.reply(interaction, ui.warn("This server cannot use role icons yet: it needs **Boost level 2**."))
        await interaction.response.defer(ephemeral=True)
        done, failed = [], []
        for role, f in matches(guild):
            if role >= guild.me.top_role:
                failed.append(f"{role.name} — above my own role: set it by hand")
                continue
            try:
                await role.edit(display_icon=f.read_bytes(), reason=f"Role icon applied by {interaction.user}")
                done.append(role.mention)
            except discord.Forbidden:
                failed.append(f"{role.name} — I am not allowed to edit it")
            except discord.HTTPException as e:
                failed.append(f"{role.name} — {e.text}")
            await asyncio.sleep(1.2)
        lines = [f"**Icons applied ({len(done)}):** " + (", ".join(done) or "none")]
        if failed:
            lines.append("**Not applied:**\n" + "\n".join(f"• {x}" for x in failed))
        await ui.reply(interaction, ui.card("Role icons", *lines, color=ui.OK if done else ui.WARN))


async def setup(bot):
    await bot.add_cog(RoleIcons(bot))
