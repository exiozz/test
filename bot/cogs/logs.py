import discord
from discord.ext import commands

from .. import ui
from ..utils.helpers import trunc


class Logs(commands.Cog):
    """Journaux : messages, membres, vocaux, rôles, salons."""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if not message.guild or message.author.bot:
            return
        text = trunc(message.content or "*(aucun texte)*", 900)
        files = f"\n📎 {len(message.attachments)} fichier(s)" if message.attachments else ""
        await self.bot.send_log(message.guild, "Message supprimé", f"**Auteur :** {message.author.mention}",
                                f"**Salon :** {message.channel.mention}", f">>> {text}{files}",
                                color=ui.BAD, category="messages")

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if not after.guild or after.author.bot or before.content == after.content:
            return
        await self.bot.send_log(after.guild, "Message modifié", f"**Auteur :** {after.author.mention}",
                                f"**Salon :** {after.jump_url}", f"**Avant :** {trunc(before.content, 450)}",
                                f"**Après :** {trunc(after.content, 450)}", color=ui.WARN, category="messages")

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        age = discord.utils.format_dt(member.created_at, "R")
        await self.bot.send_log(member.guild, "Nouveau membre", f"{member.mention} (`{member.id}`)",
                                f"Compte créé {age}", color=ui.OK, category="members")

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        await self.bot.send_log(member.guild, "Membre parti", f"**{member}** (`{member.id}`)",
                                color=ui.WARN, category="members")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if before.channel == after.channel:
            return
        if before.channel and after.channel:
            txt = f"{member.mention} : {before.channel.mention} ➜ {after.channel.mention}"
        elif after.channel:
            txt = f"{member.mention} a rejoint {after.channel.mention}"
        else:
            txt = f"{member.mention} a quitté {before.channel.mention}"
        await self.bot.send_log(member.guild, "Vocal", txt, color=ui.MOON, category="voice")

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        added = [r for r in after.roles if r not in before.roles]
        removed = [r for r in before.roles if r not in after.roles]
        if added or removed:
            lines = [f"**Membre :** {after.mention}"]
            if added:
                lines.append("**Ajoutés :** " + ", ".join(r.mention for r in added))
            if removed:
                lines.append("**Retirés :** " + ", ".join(r.mention for r in removed))
            await self.bot.send_log(after.guild, "Rôles modifiés", *lines, color=ui.INFO, category="roles")
        if before.nick != after.nick:
            await self.bot.send_log(after.guild, "Pseudo modifié", f"{after.mention}",
                                    f"`{before.nick}` ➜ `{after.nick}`", color=ui.INFO, category="members")

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        await self.bot.send_log(channel.guild, "Salon créé", f"{channel.mention} (`{channel.name}`)",
                                color=ui.OK, category="channels")

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        await self.bot.send_log(channel.guild, "Salon supprimé", f"`#{channel.name}`",
                                color=ui.BAD, category="channels")


async def setup(bot):
    await bot.add_cog(Logs(bot))
