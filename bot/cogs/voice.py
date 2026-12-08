from __future__ import annotations

import asyncio
import logging
import time

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import delete, select

from .. import ui
from ..db import TempVoice

log = logging.getLogger("osbot.voice")


class RenameModal(discord.ui.Modal):
    def __init__(self, channel: discord.VoiceChannel):
        super().__init__(title="Renommer le salon", timeout=300)
        self.channel = channel
        self.name = discord.ui.TextInput(default=channel.name, min_length=1, max_length=90)
        self.add_item(discord.ui.Label(text="Nouveau nom", component=self.name))

    async def on_submit(self, interaction: discord.Interaction):
        await self.channel.edit(name=str(self.name.value)[:90])
        await ui.reply(interaction, ui.ok("Salon renommé."))


class LimitModal(discord.ui.Modal):
    def __init__(self, channel: discord.VoiceChannel):
        super().__init__(title="Limite de places", timeout=300)
        self.channel = channel
        self.limit = discord.ui.TextInput(default=str(channel.user_limit), min_length=1, max_length=2)
        self.add_item(discord.ui.Label(text="Nombre de places (0 = illimité, max 99)", component=self.limit))

    async def on_submit(self, interaction: discord.Interaction):
        v = str(self.limit.value).strip()
        if not v.isdigit():
            return await ui.reply(interaction, ui.err("Entre un nombre."))
        await self.channel.edit(user_limit=min(int(v), 99))
        await ui.reply(interaction, ui.ok(f"Limite : **{min(int(v), 99) or 'illimitée'}**."))


class Voice(commands.Cog):
    """Salons vocaux temporaires : « Join to create »."""

    def __init__(self, bot):
        self.bot = bot
        self.cool: dict[int, float] = {}
        bot.routes["vc"] = self.on_component

    async def cog_load(self):
        asyncio.create_task(self.startup_cleanup())

    async def startup_cleanup(self):
        await self.bot.wait_until_ready()
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(TempVoice))).all()
            for r in rows:
                ch = self.bot.get_channel(r.channel_id)
                if ch is None:
                    await s.delete(r)
                elif isinstance(ch, discord.VoiceChannel) and not ch.members:
                    try:
                        await ch.delete(reason="Vocal temporaire vide")
                    except discord.HTTPException:
                        pass
                    await s.delete(r)
            await s.commit()

    async def owner_of(self, channel_id: int) -> int | None:
        async with self.bot.db.session() as s:
            r = await s.get(TempVoice, channel_id)
        return r.owner_id if r else None

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if before.channel == after.channel:
            return
        cfg = (await self.bot.settings.get(member.guild.id))["voice"]
        if cfg["enabled"] and after.channel and after.channel.id in cfg["creators"]:
            await self.create_for(member, after.channel, cfg)
        if before.channel:
            await self.maybe_cleanup(before.channel, member)

    async def create_for(self, member: discord.Member, creator: discord.VoiceChannel, cfg: dict):
        now = time.monotonic()
        if now - self.cool.get(member.id, 0) < 5:
            try:
                await member.move_to(None, reason="Anti-spam vocal")
            except discord.HTTPException:
                pass
            return
        self.cool[member.id] = now
        guild = member.guild
        category = guild.get_channel(cfg.get("category") or 0) or creator.category
        name = cfg["name_template"].replace("{username}", member.display_name).replace("{server}", guild.name)[:90]
        overwrites = {member: discord.PermissionOverwrite(manage_channels=True, move_members=True, connect=True, view_channel=True)}
        try:
            ch = await guild.create_voice_channel(name, category=category if isinstance(category, discord.CategoryChannel) else None,
                                                  user_limit=cfg.get("user_limit", 0), overwrites=overwrites,
                                                  reason=f"Vocal temporaire de {member}")
            await member.move_to(ch)
        except discord.HTTPException as e:
            log.warning("Vocal temporaire impossible : %s", e)
            return
        async with self.bot.db.session() as s:
            s.add(TempVoice(channel_id=ch.id, guild_id=guild.id, owner_id=member.id))
            await s.commit()
        try:
            await ch.send(content=member.mention, delete_after=1)
            await ch.send(view=self.panel(member))
        except discord.HTTPException:
            pass

    @staticmethod
    def panel(owner: discord.abc.User) -> discord.ui.LayoutView:
        B = discord.ButtonStyle
        return ui.card("🎛️ Ton salon vocal", f"Propriétaire : {owner.mention}",
                       "Utilise les boutons pour gérer ton salon. S'il se vide, il est supprimé automatiquement.",
                       rows=[[ui.button("Verrouiller", "vc:lock", B.secondary, "🔒"), ui.button("Déverrouiller", "vc:unlock", B.secondary, "🔓"),
                              ui.button("Masquer", "vc:hide", B.secondary, "🙈"), ui.button("Afficher", "vc:show", B.secondary, "👁️")],
                             [ui.button("Renommer", "vc:rename", B.primary, "✏️"), ui.button("Limite", "vc:limit", B.primary, "👥"),
                              ui.button("Récupérer", "vc:claim", B.success, "👑")]])

    async def maybe_cleanup(self, channel: discord.abc.GuildChannel, leaver: discord.Member):
        owner = await self.owner_of(channel.id)
        if owner is None:
            return
        humans = [m for m in channel.members if not m.bot]
        if not channel.members:
            async with self.bot.db.session() as s:
                await s.execute(delete(TempVoice).where(TempVoice.channel_id == channel.id))
                await s.commit()
            try:
                await channel.delete(reason="Vocal temporaire vide")
            except discord.HTTPException:
                pass
        elif owner == leaver.id and humans:
            await self.transfer(channel, humans[0])

    async def transfer(self, channel: discord.VoiceChannel, new_owner: discord.Member):
        old = await self.owner_of(channel.id)
        async with self.bot.db.session() as s:
            r = await s.get(TempVoice, channel.id)
            r.owner_id = new_owner.id
            await s.commit()
        try:
            await channel.set_permissions(new_owner, manage_channels=True, move_members=True, connect=True, view_channel=True)
            if old and (om := channel.guild.get_member(old)):
                await channel.set_permissions(om, overwrite=None)
            await channel.send(view=ui.card(None, f"👑 {new_owner.mention} est maintenant propriétaire du salon.", color=ui.INFO))
        except discord.HTTPException:
            pass

    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        ch = interaction.channel
        owner = await self.owner_of(ch.id)
        if owner is None or not isinstance(ch, discord.VoiceChannel):
            return await ui.reply(interaction, ui.err("Ce panneau n'est plus lié à un salon actif."))
        action, user = args[0], interaction.user
        if action == "claim":
            if user.voice is None or user.voice.channel != ch:
                return await ui.reply(interaction, ui.err("Tu dois être dans le salon."))
            if owner in [m.id for m in ch.members]:
                return await ui.reply(interaction, ui.err("Le propriétaire est toujours présent."))
            await self.transfer(ch, user)
            return await ui.reply(interaction, ui.ok("Tu es maintenant propriétaire."))
        if user.id != owner:
            return await ui.reply(interaction, ui.err("Seul le propriétaire du salon peut faire ça."))
        everyone = interaction.guild.default_role
        if action == "lock":
            await ch.set_permissions(everyone, connect=False); msg = "Salon verrouillé 🔒"
        elif action == "unlock":
            await ch.set_permissions(everyone, connect=None); msg = "Salon déverrouillé 🔓"
        elif action == "hide":
            await ch.set_permissions(everyone, view_channel=False); msg = "Salon masqué 🙈"
        elif action == "show":
            await ch.set_permissions(everyone, view_channel=None); msg = "Salon visible 👁️"
        elif action == "rename":
            return await interaction.response.send_modal(RenameModal(ch))
        elif action == "limit":
            return await interaction.response.send_modal(LimitModal(ch))
        else:
            return
        await ui.reply(interaction, ui.ok(msg))

    @app_commands.command(name="vocal-setup", description="Crée le salon « Join to create » et active les vocaux temporaires")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def setup_cmd(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        g = interaction.guild
        cat = await g.create_category("🔊 Salons vocaux")
        creator = await g.create_voice_channel("➕ Crée ton salon", category=cat)
        cfg = (await self.bot.settings.get(g.id))["voice"]
        cfg.update(enabled=True, creators=sorted(set(cfg["creators"]) | {creator.id}), category=cat.id)
        await self.bot.settings.set(g.id, "voice", cfg)
        await ui.reply(interaction, ui.ok(f"Rejoins {creator.mention} pour créer ton salon temporaire."))


async def setup(bot):
    await bot.add_cog(Voice(bot))
