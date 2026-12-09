"""Starboard: messages that get enough ⭐ are highlighted in a dedicated channel."""
from __future__ import annotations

import logging

import discord
from discord.ext import commands

from .. import ui
from ..db import StarPost
from ..utils.helpers import parse_color, trunc

log = logging.getLogger("osbot.starboard")


class Starboard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def board_view(self, msg: discord.Message, stars: int, cfg: dict) -> discord.ui.LayoutView:
        emoji = cfg["emoji"]
        c = discord.ui.Container(accent_colour=parse_color(cfg["color"]))
        c.add_item(discord.ui.TextDisplay(f"### {emoji} **{stars}** • {msg.channel.mention}"))
        body = msg.content or ""
        if msg.stickers:
            body += "\n" + " ".join(f"*[{s.name}]*" for s in msg.stickers)
        head = f"**{msg.author.display_name}**"
        text = f"{head}\n{trunc(body, 1500)}" if body else head
        c.add_item(discord.ui.Section(text, accessory=discord.ui.Thumbnail(msg.author.display_avatar.url)))
        images = [a for a in msg.attachments if (a.content_type or "").startswith("image/")][:4]
        if images:
            c.add_item(discord.ui.MediaGallery(*[discord.MediaGalleryItem(a.url) for a in images]))
        others = [a for a in msg.attachments if a not in images]
        if others:
            c.add_item(discord.ui.TextDisplay("\n".join(f"📎 [{trunc(a.filename, 60)}]({a.url})" for a in others[:5])))
        c.add_item(discord.ui.ActionRow(ui.link_button("Jump to message", msg.jump_url, "🔗")))
        view = discord.ui.LayoutView(timeout=None)
        view.add_item(c)
        return view

    async def count(self, msg: discord.Message, cfg: dict) -> int:
        for r in msg.reactions:
            if str(r.emoji) == cfg["emoji"]:
                n = r.count
                if not cfg["self_star"]:
                    async for u in r.users(limit=100):
                        if u.id == msg.author.id:
                            n -= 1
                            break
                return n
        return 0

    async def handle(self, payload: discord.RawReactionActionEvent) -> None:
        if not payload.guild_id:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            return
        cfg = (await self.bot.settings.get(guild.id))["starboard"]
        if not cfg["enabled"] or str(payload.emoji) != cfg["emoji"]:
            return
        board = guild.get_channel(cfg["channel"] or 0)
        if not isinstance(board, discord.TextChannel) or payload.channel_id == board.id or payload.channel_id in cfg["ignored_channels"]:
            return
        ch = guild.get_channel_or_thread(payload.channel_id)
        if ch is None or (cfg["ignore_nsfw"] and getattr(ch, "is_nsfw", lambda: False)()):
            return
        try:
            msg = await ch.fetch_message(payload.message_id)
        except discord.HTTPException:
            return
        stars = await self.count(msg, cfg)
        async with self.bot.db.session() as s:
            post = await s.get(StarPost, (guild.id, msg.id))
            if post is None:
                if stars < cfg["threshold"]:
                    return
                post = StarPost(guild_id=guild.id, message_id=msg.id, channel_id=ch.id, author_id=msg.author.id, stars=stars)
                s.add(post)
                try:
                    sent = await board.send(view=self.board_view(msg, stars, cfg), allowed_mentions=discord.AllowedMentions.none(), silent=bool(cfg.get("silent")))
                except discord.HTTPException:
                    return
                post.board_message_id = sent.id
                await s.commit()
                return
            post.stars = stars
            if stars <= 0:
                if post.board_message_id:
                    try:
                        await board.get_partial_message(post.board_message_id).delete()
                    except discord.HTTPException:
                        pass
                await s.delete(post)
            elif post.board_message_id:
                try:
                    await board.get_partial_message(post.board_message_id).edit(view=self.board_view(msg, stars, cfg))
                except discord.NotFound:
                    sent = await board.send(view=self.board_view(msg, stars, cfg), allowed_mentions=discord.AllowedMentions.none(), silent=bool(cfg.get("silent")))
                    post.board_message_id = sent.id
                except discord.HTTPException:
                    pass
            await s.commit()

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        await self.handle(payload)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        await self.handle(payload)


async def setup(bot):
    await bot.add_cog(Starboard(bot))
