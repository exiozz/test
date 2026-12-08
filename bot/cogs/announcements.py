"""Annonces programmées (une fois, tous les jours ou toutes les semaines)."""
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
REPEAT = {"none": "Une seule fois", "daily": "Tous les jours", "weekly": "Toutes les semaines"}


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
            return "Salon introuvable."
        mentions = discord.AllowedMentions(roles=[discord.Object(a.ping_role_id)]) if a.ping_role_id else discord.AllowedMentions.none()
        try:
            await ch.send(view=build_announcement(a), allowed_mentions=mentions)
        except discord.HTTPException as e:
            return f"Discord a refusé : {e.text}"
        return None

    @tasks.loop(seconds=30)
    async def loop(self):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(Announcement).where(Announcement.active.is_(True),
                                                               Announcement.next_at <= utcnow()))).all()
            for a in rows:
                err = await self.send(a)
                if err:
                    log.warning("Annonce #%s : %s", a.id, err)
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

    @app_commands.command(name="annonce", description="Programme une annonce (ou envoie-la tout de suite)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(salon="Où publier", texte="Le message (utilise \\n pour un retour à la ligne)", titre="Titre (optionnel)",
                           dans="Dans combien de temps : 30m, 2h, 1d... (vide = maintenant)",
                           repetition="Répéter l'annonce", role="Rôle à mentionner")
    @app_commands.choices(repetition=[app_commands.Choice(name=v, value=k) for k, v in REPEAT.items()])
    async def annonce(self, interaction: discord.Interaction, salon: discord.TextChannel, texte: str, titre: str = "",
                      dans: str = "", repetition: str = "none", role: discord.Role | None = None):
        secs = parse_duration(dans) if dans else 0
        if dans and not secs:
            return await ui.reply(interaction, ui.err("Durée invalide. Exemples : `30m`, `2h`, `1d`."))
        async with self.bot.db.session() as s:
            a = Announcement(guild_id=interaction.guild_id, channel_id=salon.id, title=titre[:150], body=texte.replace("\\n", "\n"),
                             ping_role_id=role.id if role else None, repeat=repetition,
                             next_at=utcnow() + timedelta(seconds=secs or 0), author_id=interaction.user.id)
            s.add(a)
            await s.commit()
        when = f"dans **{fmt_duration(secs)}**" if secs else "dans quelques secondes"
        await ui.reply(interaction, ui.ok(f"Annonce programmée {when} dans {salon.mention} ({REPEAT[repetition].lower()}). "
                                          "Tu peux la gérer dans le panel web."))


async def setup(bot):
    await bot.add_cog(Announcements(bot))
