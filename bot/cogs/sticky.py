"""Sticky messages: a message the bot keeps at the bottom of a channel.
Each time someone writes, the bot waits a few seconds (so it does not spam) and posts it again.
Mode "replace" deletes the previous copy, mode "keep" leaves the old ones in place."""
from __future__ import annotations

import asyncio
import logging

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from .. import ui
from ..db import StickyMessage
from ..utils.helpers import parse_color

log = logging.getLogger("osbot.sticky")
MAX_PER_GUILD = 25


class Sticky(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.tasks: dict[int, asyncio.Task] = {}
        self.cache: dict[int, int] = {}          # channel_id -> sticky id (fast check in on_message)
        self.ready = False
        self.locks: dict[int, asyncio.Lock] = {}

    async def cog_load(self):
        async with self.bot.db.session() as s:
            for row in (await s.scalars(select(StickyMessage).where(StickyMessage.enabled == True))).all():  # noqa: E712
                self.cache[row.channel_id] = row.id
        self.ready = True

    async def cog_unload(self):
        for t in self.tasks.values():
            t.cancel()

    # ------------------------------------------------------------ rendering
    @staticmethod
    def render(row: StickyMessage) -> dict:
        """kwargs for channel.send()."""
        if row.style == "plain":
            text = (f"**{row.title}**\n" if row.title else "") + row.content
            return {"content": text[:2000], "allowed_mentions": discord.AllowedMentions.none()}
        view = ui.card(row.title or None, row.content, color=parse_color(row.color), image=row.image_url or None,
                       footer="📌 Sticky message")
        return {"view": view, "allowed_mentions": discord.AllowedMentions.none()}

    async def post(self, row_id: int) -> str | None:
        """(Re)post a sticky at the bottom of its channel. Returns an error text or None."""
        async with self.locks.setdefault(row_id, asyncio.Lock()):
            return await self._post(row_id)

    async def _post(self, row_id: int) -> str | None:
        async with self.bot.db.session() as s:
            row = await s.get(StickyMessage, row_id)
            if row is None or not row.enabled:
                return None
            guild = self.bot.get_guild(row.guild_id)
            ch = guild.get_channel(row.channel_id) if guild else None
            if not isinstance(ch, (discord.TextChannel, discord.Thread, discord.VoiceChannel)):
                return "Channel not found."
            me = ch.permissions_for(guild.me)
            if not (me.view_channel and me.send_messages):
                return "I can't write in this channel (missing permission)."
            if row.mode == "replace" and row.last_message_id:
                try:
                    await ch.get_partial_message(row.last_message_id).delete()
                except discord.NotFound:
                    pass
                except discord.HTTPException as e:
                    log.warning("Sticky: could not delete the old message: %s", e)
            try:
                msg = await ch.send(**self.render(row))
            except discord.HTTPException as e:
                log.warning("Sticky: could not post in #%s: %s", ch.name, e)
                return "Discord refused the message."
            row.last_message_id = msg.id
            await s.commit()
        return None

    async def delayed(self, row_id: int, delay: int):
        try:
            await asyncio.sleep(delay)
            await asyncio.shield(self.post(row_id))      # a new message never interrupts a post in progress
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Sticky repost failed")

    def schedule(self, row_id: int, channel_id: int, delay: int):
        old = self.tasks.pop(channel_id, None)
        if old:
            old.cancel()
        task = asyncio.create_task(self.delayed(row_id, max(0, min(int(delay), 60))))
        self.tasks[channel_id] = task
        task.add_done_callback(lambda t, c=channel_id: self.tasks.get(c) is t and self.tasks.pop(c, None))

    # ------------------------------------------------------------ listener
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not message.guild or message.channel.id not in self.cache:
            return
        if message.author.id == self.bot.user.id:
            return
        sid = self.cache[message.channel.id]
        async with self.bot.db.session() as s:
            row = await s.get(StickyMessage, sid)
        if row is None or not row.enabled:
            self.cache.pop(message.channel.id, None)
            return
        self.schedule(row.id, row.channel_id, row.delay)

    # ------------------------------------------------------------ used by the panel and the commands
    async def save(self, guild: discord.Guild, data: dict, row_id: int | None = None) -> tuple[str | None, int | None]:
        """Create or edit a sticky. Returns (error, id)."""
        ch = guild.get_channel(int(data["channel_id"])) if data.get("channel_id") else None
        if not isinstance(ch, (discord.TextChannel, discord.VoiceChannel)):
            return "Pick a text channel.", None
        content = str(data.get("content", "")).strip()[:3000]
        if not content:
            return "The message can't be empty.", None
        async with self.bot.db.session() as s:
            row = await s.get(StickyMessage, row_id) if row_id else None
            if row and row.guild_id != guild.id:
                return "Sticky not found.", None
            other = await s.scalar(select(StickyMessage).where(StickyMessage.channel_id == ch.id))
            if other and (row is None or other.id != row.id):
                return f"#{ch.name} already has a sticky message: edit it instead.", None
            if row is None:
                count = len((await s.scalars(select(StickyMessage.id).where(StickyMessage.guild_id == guild.id))).all())
                if count >= MAX_PER_GUILD:
                    return f"Limit reached ({MAX_PER_GUILD} sticky messages).", None
                row = StickyMessage(guild_id=guild.id, channel_id=ch.id)
                s.add(row)
            elif row.channel_id != ch.id and row.last_message_id:      # moved to another channel: clean up the old one
                await self.remove_last(guild, row)
                row.last_message_id = None
            self.cache.pop(row.channel_id, None)
            row.channel_id = ch.id
            row.title = str(data.get("title", "")).strip()[:100]
            row.content = content
            row.style = "plain" if data.get("style") == "plain" else "card"
            row.mode = "keep" if data.get("mode") == "keep" else "replace"
            row.color = str(data.get("color") or "#8F7CFF")[:9]
            row.image_url = str(data.get("image_url", "")).strip()[:500]
            try:
                row.delay = max(0, min(int(data.get("delay", 3)), 60))
            except (TypeError, ValueError):
                row.delay = 3
            row.enabled = bool(data.get("enabled", True))
            await s.commit()
            rid = row.id
            if row.enabled:
                self.cache[row.channel_id] = rid
        err = await self.post(rid) if data.get("enabled", True) else None
        return err, rid

    async def remove_last(self, guild: discord.Guild, row: StickyMessage):
        ch = guild.get_channel(row.channel_id)
        if ch and row.last_message_id:
            try:
                await ch.get_partial_message(row.last_message_id).delete()
            except discord.HTTPException:
                pass

    async def delete(self, guild: discord.Guild, row_id: int) -> bool:
        async with self.bot.db.session() as s:
            row = await s.get(StickyMessage, row_id)
            if row is None or row.guild_id != guild.id:
                return False
            await self.remove_last(guild, row)
            self.cache.pop(row.channel_id, None)
            task = self.tasks.pop(row.channel_id, None)
            if task:
                task.cancel()
            await s.delete(row)
            await s.commit()
        return True

    # ------------------------------------------------------------ commands
    group = app_commands.Group(name="sticky", description="Messages kept at the bottom of a channel",
                               guild_only=True, default_permissions=discord.Permissions(manage_messages=True))

    @group.command(name="set", description="Create or replace the sticky message of a channel")
    @app_commands.describe(channel="Channel (default: this one)", text="The message", title="Optional title",
                           keep_old="Keep the old copies instead of deleting them")
    async def set_(self, interaction: discord.Interaction, text: app_commands.Range[str, 1, 2000],
                   title: app_commands.Range[str, 1, 100] | None = None,
                   channel: discord.TextChannel | None = None, keep_old: bool = False):
        ch = channel or interaction.channel
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            row = await s.scalar(select(StickyMessage).where(StickyMessage.channel_id == ch.id))
            base = {"style": row.style, "color": row.color, "image_url": row.image_url, "delay": row.delay} if row else {}
        err, _ = await self.save(interaction.guild, {**base, "channel_id": ch.id, "content": text.replace("\\n", "\n"),
                                                     "title": title or "", "mode": "keep" if keep_old else "replace"},
                                 row_id=None if not row else row.id)
        await ui.reply(interaction, ui.err(err) if err else ui.ok(f"Sticky message saved in {ch.mention}."))

    @group.command(name="remove", description="Remove the sticky message of a channel")
    async def remove(self, interaction: discord.Interaction, channel: discord.TextChannel | None = None):
        ch = channel or interaction.channel
        async with self.bot.db.session() as s:
            row = await s.scalar(select(StickyMessage).where(StickyMessage.channel_id == ch.id))
        if not row or not await self.delete(interaction.guild, row.id):
            return await ui.reply(interaction, ui.err(f"No sticky message in {ch.mention}."))
        await ui.reply(interaction, ui.ok(f"Sticky message removed from {ch.mention}."))

    @group.command(name="list", description="List the sticky messages of the server")
    async def list_(self, interaction: discord.Interaction):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(StickyMessage).where(StickyMessage.guild_id == interaction.guild_id))).all()
        lines = [f"<#{r.channel_id}> — {'on' if r.enabled else 'off'} • {'replaces' if r.mode == 'replace' else 'keeps old'} • "
                 f"{(r.title or r.content)[:50]}" for r in rows]
        await ui.reply(interaction, ui.card("📌 Sticky messages", "\n".join(lines) or "None yet. Create one with `/sticky set` or in the web panel."))


async def setup(bot):
    await bot.add_cog(Sticky(bot))
