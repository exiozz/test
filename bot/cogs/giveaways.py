from __future__ import annotations

import json
import logging
import random
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import func, select

from .. import ui
from ..db import Giveaway, GiveawayEntry, utcnow
from ..utils.helpers import fmt_duration, parse_duration, trunc, ts

log = logging.getLogger("osbot.giveaways")


class Giveaways(commands.Cog):
    gw = app_commands.Group(name="giveaway", description="Concours", guild_only=True,
                            default_permissions=discord.Permissions(manage_guild=True))

    def __init__(self, bot):
        self.bot = bot
        bot.routes["gw"] = self.on_component
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    # ------------------------------------------------------------ rendu
    async def entries_count(self, gid: int) -> int:
        async with self.bot.db.session() as s:
            return await s.scalar(select(func.count()).select_from(GiveawayEntry).where(GiveawayEntry.giveaway_id == gid)) or 0

    async def view(self, g: Giveaway) -> discord.ui.LayoutView:
        n = await self.entries_count(g.id)
        if g.ended:
            winners = json.loads(g.winner_ids or "[]")
            wtxt = ", ".join(f"<@{w}>" for w in winners) if winners else "Aucun participant valide"
            return ui.card(f"🎉 {g.prize}", f"**Terminé** {ts(g.ends_at)}", f"**Gagnant(s) :** {wtxt}",
                           f"**Organisateur :** <@{g.host_id}>", footer=f"{n} participant(s)", color=ui.MOON,
                           buttons=[ui.button("Concours terminé", f"gw:{g.id}", discord.ButtonStyle.secondary, "🏁", disabled=True)])
        req = f"\n**Rôle requis :** <@&{g.required_role}>" if g.required_role else ""
        return ui.card(f"🎉 {g.prize}", f"**Fin :** {ts(g.ends_at)} ({ts(g.ends_at, 'F')})",
                       f"**Gagnants :** {g.winners}\n**Organisateur :** <@{g.host_id}>{req}",
                       footer=f"{n} participant(s) • clique à nouveau pour te retirer", color=ui.BRAND,
                       buttons=[ui.button("Participer", f"gw:{g.id}", discord.ButtonStyle.success, "🎉")])

    async def refresh(self, g: Giveaway):
        ch = self.bot.get_channel(g.channel_id)
        if not ch or not g.message_id:
            return
        try:
            msg = ch.get_partial_message(g.message_id)
            await msg.edit(view=await self.view(g))
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------ commandes
    @gw.command(name="start", description="Lance un concours dans ce salon")
    @app_commands.describe(lot="Ce qu'on gagne", duree="Ex : 1h, 2d, 1w", gagnants="Nombre de gagnants", role_requis="Rôle obligatoire pour participer")
    async def start(self, interaction: discord.Interaction, lot: str, duree: str,
                    gagnants: app_commands.Range[int, 1, 20] = 1, role_requis: discord.Role | None = None):
        secs = parse_duration(duree)
        if not secs or secs < 10:
            return await ui.reply(interaction, ui.err("Durée invalide. Exemples : `30m`, `2h`, `3d`."))
        await interaction.response.defer(ephemeral=True)
        g = await self.create(interaction.channel, lot, secs, gagnants, role_requis.id if role_requis else None, interaction.user.id)
        await ui.reply(interaction, ui.ok(f"Concours **#{g.id}** lancé pour {fmt_duration(secs)}."))

    async def create(self, channel, prize: str, secs: int, winners: int, required_role: int | None, host_id: int) -> Giveaway:
        async with self.bot.db.session() as s:
            g = Giveaway(guild_id=channel.guild.id, channel_id=channel.id, prize=prize[:200], host_id=host_id, winners=winners,
                         required_role=required_role, ends_at=utcnow() + timedelta(seconds=secs))
            s.add(g)
            await s.commit()
            await s.refresh(g)
            msg = await channel.send(view=await self.view(g), allowed_mentions=discord.AllowedMentions.none())
            g.message_id = msg.id
            await s.commit()
        return g

    @gw.command(name="end", description="Termine un concours maintenant")
    async def end_cmd(self, interaction: discord.Interaction, numero: int):
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            g = await s.get(Giveaway, numero)
        if not g or g.guild_id != interaction.guild_id or g.ended:
            return await ui.reply(interaction, ui.err("Concours introuvable ou déjà terminé."))
        await self.finish(g)
        await ui.reply(interaction, ui.ok("Concours terminé."))

    @gw.command(name="reroll", description="Tire de nouveaux gagnants")
    async def reroll(self, interaction: discord.Interaction, numero: int):
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            g = await s.get(Giveaway, numero)
        if not g or g.guild_id != interaction.guild_id or not g.ended:
            return await ui.reply(interaction, ui.err("Ce concours n'est pas terminé (ou introuvable)."))
        await self.finish(g, reroll=True)
        await ui.reply(interaction, ui.ok("Nouveau tirage effectué."))

    @gw.command(name="list", description="Concours en cours")
    async def list_cmd(self, interaction: discord.Interaction):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(Giveaway).where(Giveaway.guild_id == interaction.guild_id, Giveaway.ended.is_(False)))).all()
        lines = [f"`#{g.id}` **{trunc(g.prize, 60)}** • fin {ts(g.ends_at)} • <#{g.channel_id}>" for g in rows]
        await ui.reply(interaction, ui.card("Concours en cours", *(lines or ["Aucun concours en cours."])))

    # ------------------------------------------------------------ participation
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        gid = int(args[0])
        async with self.bot.db.session() as s:
            g = await s.get(Giveaway, gid)
            if not g or g.ended:
                return await ui.reply(interaction, ui.err("Ce concours est terminé."))
            if g.required_role and g.required_role not in [r.id for r in interaction.user.roles]:
                return await ui.reply(interaction, ui.err(f"Il te faut le rôle <@&{g.required_role}> pour participer."))
            entry = await s.get(GiveawayEntry, (gid, interaction.user.id))
            if entry:
                await s.delete(entry)
                msg = "Tu ne participes plus à ce concours."
            else:
                s.add(GiveawayEntry(giveaway_id=gid, user_id=interaction.user.id))
                msg = "C'est noté, bonne chance ! 🍀"
            await s.commit()
        await ui.reply(interaction, ui.ok(msg))
        await self.refresh(g)

    # ------------------------------------------------------------ fin
    async def finish(self, g: Giveaway, reroll: bool = False):
        guild = self.bot.get_guild(g.guild_id)
        async with self.bot.db.session() as s:
            ids = list((await s.scalars(select(GiveawayEntry.user_id).where(GiveawayEntry.giveaway_id == g.id))).all())
        pool = []
        for uid in ids:
            m = guild.get_member(uid) if guild else None
            if m and (not g.required_role or g.required_role in [r.id for r in m.roles]):
                pool.append(uid)
        previous = set(json.loads(g.winner_ids or "[]")) if reroll else set()
        pool = [u for u in pool if u not in previous] or pool
        winners = random.sample(pool, min(g.winners, len(pool)))
        async with self.bot.db.session() as s:
            row = await s.get(Giveaway, g.id)
            row.ended, row.winner_ids = True, json.dumps(winners)
            await s.commit()
            g = row
        await self.refresh(g)
        ch = self.bot.get_channel(g.channel_id)
        if ch:
            text = (f"🎉 Félicitations {', '.join(f'<@{w}>' for w in winners)} ! Vous avez gagné **{g.prize}**."
                    if winners else f"😕 Aucun participant valide pour **{g.prize}**.")
            try:
                await ch.send(view=ui.card(None, text, color=ui.OK if winners else ui.WARN),
                              allowed_mentions=discord.AllowedMentions(users=True),
                              reference=discord.MessageReference(message_id=g.message_id, channel_id=g.channel_id, fail_if_not_exists=False) if g.message_id else None)
            except discord.HTTPException:
                pass

    @tasks.loop(seconds=15)
    async def loop(self):
        async with self.bot.db.session() as s:
            due = (await s.scalars(select(Giveaway).where(Giveaway.ended.is_(False), Giveaway.ends_at <= utcnow()))).all()
        for g in due:
            try:
                await self.finish(g)
            except Exception:
                log.exception("Fin du concours %s impossible", g.id)

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Giveaways(bot))
