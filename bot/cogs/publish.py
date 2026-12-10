"""/say and /embed: the bot carries a message (plain text or embed) to a channel. Nothing is stored."""
from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from .. import ui
from ..utils import publish as pub

log = logging.getLogger("osbot.publish")


class EmbedModal(discord.ui.Modal, title="Publish an embed"):
    etitle = discord.ui.TextInput(label="Title (optional)", required=False, max_length=256)
    desc = discord.ui.TextInput(label="Text", style=discord.TextStyle.paragraph, required=True, max_length=4000,
                                placeholder="Discord formatting works: **bold**, *italic*, > quote, [link](https://…)")
    color = discord.ui.TextInput(label="Color (hex, e.g. #8F7CFF)", required=False, max_length=7, placeholder="#8F7CFF")
    image = discord.ui.TextInput(label="Big image link (https://…, optional)", required=False, max_length=1900)
    footer = discord.ui.TextInput(label="Small text at the bottom (optional)", required=False, max_length=2048)

    def __init__(self, channel: discord.TextChannel, text: str | None, thumbnail: str | None, pings: bool):
        super().__init__()
        self.channel, self.text, self.thumbnail, self.pings = channel, text, thumbnail, pings

    async def on_submit(self, interaction: discord.Interaction):
        emb, err = pub.build(title=self.etitle.value, description=self.desc.value, color=self.color.value, image=self.image.value,
                             thumbnail=self.thumbnail or "", footer=self.footer.value)
        if err or not emb:
            return await ui.reply(interaction, ui.err(err or "The embed is empty."))
        await send(interaction, self.channel, self.text, emb, self.pings)


async def send(interaction: discord.Interaction, channel: discord.abc.Messageable, text: str | None, embed: discord.Embed | None, pings: bool):
    member = interaction.user
    if not pub.can_post(member, channel, embed is not None):
        return await ui.reply(interaction, ui.err("You are not allowed to write (or to send embeds) in that channel yourself."))
    try:
        msg = await channel.send(content=(text or None), embed=embed, allowed_mentions=pub.mentions(pings, member))
    except discord.Forbidden:
        return await ui.reply(interaction, ui.err("I am not allowed to write in that channel. Give me **View Channel**, **Send Messages** and **Embed Links** there."))
    except discord.HTTPException as e:
        return await ui.reply(interaction, ui.err(f"Discord refused the message: {e.text}"))
    await ui.reply(interaction, ui.ok(f"Sent in {channel.mention}. [Open the message]({msg.jump_url})"))


class Publish(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="say", description="Make the bot send a plain text message in a channel")
    @app_commands.describe(channel="Where to send it", text="The message (Discord formatting works; use \\n for a new line)",
                           pings="Allow @role / @everyone pings (needs the Mention Everyone right)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.checks.has_permissions(manage_messages=True)
    async def say(self, interaction: discord.Interaction, channel: discord.TextChannel, text: app_commands.Range[str, 1, 2000], pings: bool = False):
        await interaction.response.defer(ephemeral=True)
        await send(interaction, channel, text.replace("\\n", "\n"), None, pings)

    @app_commands.command(name="embed", description="Make the bot publish an embed (a nice announcement box) in a channel")
    @app_commands.describe(channel="Where to send it", text="Plain text shown above the embed (optional)",
                           thumbnail="Small image link at the top right (https://…, optional)", pings="Allow @role / @everyone pings (needs the Mention Everyone right)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.checks.has_permissions(manage_messages=True)
    async def embed(self, interaction: discord.Interaction, channel: discord.TextChannel, text: app_commands.Range[str, 0, 2000] | None = None,
                    thumbnail: str | None = None, pings: bool = False):
        if thumbnail and not pub.clean_url(thumbnail):
            return await ui.reply(interaction, ui.err("The thumbnail link must start with https://"))
        if not pub.can_post(interaction.user, channel, True):
            return await ui.reply(interaction, ui.err("You are not allowed to write (or to send embeds) in that channel yourself."))
        await interaction.response.send_modal(EmbedModal(channel, text, thumbnail, pings))


async def setup(bot):
    await bot.add_cog(Publish(bot))
