"""Scheduled announcements (once, daily or weekly)."""
from __future__ import annotations

import logging
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import select

from .. import ui
from ..db import Announcement, utcnow
from ..utils.helpers import fmt_duration, parse_color, parse_duration, trunc

log = logging.getLogger("osbot.announce")
REPEAT = {"none": "Once", "daily": "Every day", "weekly": "Every week"}


def build_announcement(a: Announcement) -> discord.ui.LayoutView:
    view = ui.card(a.title or None, trunc(a.body, 3500), color=parse_color(a.color or "#8F7CFF"), image=a.image_url or None)
    if a.ping_role_id:
        view.add_item(discord.ui.TextDisplay(f"<@&{a.ping_role_id}>"))
    return view


class Announcements(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    async def send(self, a: Announcement) -> str | None:
        guild = self.bot.get_guild(a.guild_id)
        ch = guild.get_channel(a.channel_id) if guild else None
        if not isinstance(ch, discord.abc.Messageable):
            return "Channel not found."
        mentions = discord.AllowedMentions(roles=[discord.Object(a.ping_role_id)]) if a.ping_role_id else discord.AllowedMentions.none()
        try:
            await ch.send(view=build_announcement(a), allowed_mentions=mentions)
        except discord.HTTPException as e:
            return f"Discord refused: {e.text}"
        return None

    @tasks.loop(seconds=30)
    async def loop(self):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(Announcement).where(Announcement.active.is_(True),
                                                               Announcement.next_at <= utcnow()))).all()
            for a in rows:
                err = await self.send(a)
                if err:
                    log.warning("Announcement #%s: %s", a.id, err)
                a.sent_count += 1
                if a.repeat in ("daily", "weekly"):
                    step = timedelta(days=1 if a.repeat == "daily" else 7)
                    while a.next_at <= utcnow():
                        a.next_at += step
                else:
                    a.active = False
            await s.commit()

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="announce", description="Schedule an announcement (or send it right away)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(channel="Where to post", text="The message (use \\n for a line break)", title="Title (optional)",
                           delay="In how long: 30m, 2h, 1d... (empty = now)",
                           repeat="Repeat the announcement", role="Role to mention")
    @app_commands.choices(repeat=[app_commands.Choice(name=v, value=k) for k, v in REPEAT.items()])
    async def announce(self, interaction: discord.Interaction, channel: discord.TextChannel, text: str, title: str = "",
                       delay: str = "", repeat: str = "none", role: discord.Role | None = None):
        secs = parse_duration(delay) if delay else 0
        if delay and not secs:
            return await ui.reply(interaction, ui.err("Invalid duration. Examples: `30m`, `2h`, `1d`."))
        async with self.bot.db.session() as s:
            a = Announcement(guild_id=interaction.guild_id, channel_id=channel.id, title=title[:150], body=text.replace("\\n", "\n"),
                             ping_role_id=role.id if role else None, repeat=repeat,
                             next_at=utcnow() + timedelta(seconds=secs or 0), author_id=interaction.user.id)
            s.add(a)
            await s.commit()
        when = f"in **{fmt_duration(secs)}**" if secs else "in a few seconds"
        await ui.reply(interaction, ui.ok(f"Announcement scheduled {when} in {channel.mention} ({REPEAT[repeat].lower()}). "
                                          "You can manage it in the web panel."))


async def setup(bot):
    await bot.add_cog(Announcements(bot))
