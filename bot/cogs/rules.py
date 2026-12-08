from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from .. import ui
from ..utils.helpers import parse_color

log = logging.getLogger("osbot.rules")


def build_rules(cfg: dict) -> discord.ui.LayoutView:
    """Règlement en composants V2 : un bloc de texte par article, séparés par des filets."""
    view = discord.ui.LayoutView(timeout=None)
    c = discord.ui.Container(accent_colour=parse_color(cfg.get("color")))
    c.add_item(discord.ui.TextDisplay(f"## 📜 {cfg['title']}"))
    if cfg.get("image_url", "").startswith("http"):
        c.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(cfg["image_url"])))
    budget = 3300  # limite de texte d'un message V2 : 4000 caractères au total
    for block in [b.strip() for b in cfg.get("body", "").replace("\r", "").split("\n---\n") if b.strip()]:
        block = block[: max(0, min(1500, budget))]
        if not block:
            break
        budget -= len(block)
        c.add_item(discord.ui.Separator())
        c.add_item(discord.ui.TextDisplay(block))
    if cfg.get("accept_enabled") and cfg.get("accept_role"):
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.ActionRow(ui.button((cfg.get("accept_label") or "J'accepte")[:80], "rg:accept",
                                                  discord.ButtonStyle.success, "✅")))
    if cfg.get("footer"):
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.TextDisplay(f"-# {cfg['footer'][:200]}"))
    view.add_item(c)
    return view


class Rules(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.routes["rg"] = self.on_component

    async def publish(self, guild: discord.Guild) -> str | None:
        """Publie le règlement, ou met à jour le message existant. Retourne une erreur éventuelle."""
        data = await self.bot.settings.get(guild.id)
        cfg = data["rules"]
        ch = guild.get_channel(cfg["channel"] or 0)
        if not isinstance(ch, discord.TextChannel):
            return "Choisis (et enregistre) un salon pour le règlement."
        view = build_rules(cfg)
        try:
            if cfg.get("message_id"):
                try:
                    await ch.get_partial_message(cfg["message_id"]).edit(view=view)
                    return None
                except discord.NotFound:
                    pass
            msg = await ch.send(view=view)
        except discord.HTTPException as e:
            return f"Discord a refusé : {e.text}"
        await self.bot.settings.set(guild.id, "rules.message_id", msg.id)
        return None

    @app_commands.command(name="reglement", description="Publie ou met à jour le règlement dans le salon configuré")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def reglement(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        err = await self.publish(interaction.guild)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Règlement publié. Modifie-le dans le panel web (onglet Règlement)."))

    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        cfg = (await self.bot.settings.get(interaction.guild_id))["rules"]
        role = interaction.guild.get_role(cfg.get("accept_role") or 0)
        if not role or role >= interaction.guild.me.top_role:
            return await ui.reply(interaction, ui.err("Le rôle d'acceptation n'est pas configuré correctement."))
        member = interaction.user
        if role in member.roles:
            return await ui.reply(interaction, ui.ok("Tu as déjà accepté le règlement 🌙"))
        try:
            await member.add_roles(role, reason="Règlement accepté")
            rm = interaction.guild.get_role(cfg.get("remove_role") or 0)
            if rm and rm in member.roles:
                await member.remove_roles(rm, reason="Règlement accepté")
        except discord.HTTPException:
            return await ui.reply(interaction, ui.err("Je n'ai pas pu te donner le rôle (permissions du bot)."))
        await ui.reply(interaction, ui.ok("Merci ! Bienvenue sur le serveur 🌙"))


async def setup(bot):
    await bot.add_cog(Rules(bot))
