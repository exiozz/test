from __future__ import annotations

import asyncio
import io
import json
import logging
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete, func, select

from .. import ui
from ..db import PreTicket, Ticket, utcnow
from ..utils.checks import is_staff
from ..utils.helpers import channel_name, trunc
from ..utils.transcript import build_transcript

log = logging.getLogger("osbot.tickets")
MAX_FILE = 8 * 1024 * 1024


class Tickets(commands.Cog):
    """Tickets en deux phases : pré-ticket (questions une par une) puis ticket final avec tout déjà rempli."""

    ticket = app_commands.Group(name="ticket", description="Gestion des tickets", guild_only=True,
                                default_permissions=discord.Permissions(manage_channels=True))

    def __init__(self, bot):
        self.bot = bot
        self.pre: dict[int, int] = {}                     # channel_id -> user_id
        self.files: dict[int, list[tuple[str, bytes]]] = {}  # pièces jointes en mémoire
        self.locks: dict[int, asyncio.Lock] = {}
        bot.routes["tk"] = self.on_component
        self.cleanup_loop.start()

    def cog_unload(self):
        self.cleanup_loop.cancel()

    async def cog_load(self):
        async with self.bot.db.session() as s:
            for p in (await s.scalars(select(PreTicket))).all():
                self.pre[p.channel_id] = p.user_id

    # ------------------------------------------------------------------ panneau
    @ticket.command(name="panel", description="Publie le panneau de création de tickets dans ce salon")
    async def panel(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if not cfg["types"]:
            return await ui.reply(interaction, ui.err("Aucun type de ticket configuré (voir le panel web)."))
        await interaction.channel.send(view=self.panel_view(cfg))
        await ui.reply(interaction, ui.ok("Panneau publié."))

    @staticmethod
    def panel_view(cfg: dict) -> discord.ui.LayoutView:
        opts = [discord.SelectOption(label=t["label"][:100], value=t["key"], emoji=t.get("emoji") or None,
                                     description=trunc(f"{len(t['questions'])} question(s)", 100)) for t in cfg["types"][:25]]
        select = discord.ui.Select(custom_id="tk:new", placeholder="Choisis le type de demande…", options=opts)
        return ui.card(f"🎫 {cfg['panel_title']}", cfg["panel_text"], rows=[[select]])

    async def post_panel(self, guild: discord.Guild, channel_id: int) -> bool:
        ch = guild.get_channel(channel_id)
        if not isinstance(ch, discord.TextChannel):
            return False
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        await ch.send(view=self.panel_view(cfg))
        return True

    # ------------------------------------------------------------------ routeur
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        action = args[0]
        if action == "new":
            return await self.start_pre(interaction, interaction.data["values"][0])
        if action == "cancel":
            return await self.cancel_pre(interaction)
        if action == "claim":
            return await self.claim(interaction)
        if action == "close":
            return await self.ask_close(interaction)
        if action == "closeok":
            return await self.close_ticket(interaction)
        if action == "closeno":
            return await interaction.response.edit_message(view=ui.card(None, "Fermeture annulée.", color=ui.INFO))

    # ------------------------------------------------------------------ phase 1 : pré-ticket
    async def start_pre(self, interaction: discord.Interaction, key: str):
        guild, user = interaction.guild, interaction.user
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        ttype = next((t for t in cfg["types"] if t["key"] == key), None)
        if not cfg["enabled"] or not ttype:
            return await ui.reply(interaction, ui.err("Ce type de ticket n'est pas disponible."))
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            opened = await s.scalar(select(func.count()).select_from(Ticket).where(
                Ticket.guild_id == guild.id, Ticket.user_id == user.id, Ticket.status == "open")) or 0
            pre = await s.scalar(select(PreTicket).where(PreTicket.guild_id == guild.id, PreTicket.user_id == user.id))
        if pre and guild.get_channel(pre.channel_id):
            return await ui.reply(interaction, ui.warn(f"Tu as déjà une demande en cours : <#{pre.channel_id}>"))
        if opened >= cfg["max_open"]:
            return await ui.reply(interaction, ui.warn(f"Tu as déjà **{opened}** ticket(s) ouvert(s). Ferme-en un avant d'en créer un autre."))

        category = guild.get_channel(cfg.get("pre_category") or cfg.get("category") or 0)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_messages=True,
                                                  manage_channels=True, read_message_history=True, attach_files=True),
        }
        try:
            ch = await guild.create_text_channel(f"demande-{channel_name(user.name)}", category=category if isinstance(category, discord.CategoryChannel) else None,
                                                 overwrites=overwrites, reason=f"Pré-ticket de {user}")
        except discord.HTTPException as e:
            return await ui.reply(interaction, ui.err(f"Impossible de créer le salon : {e.text}"))
        async with self.bot.db.session() as s:
            s.add(PreTicket(channel_id=ch.id, guild_id=guild.id, user_id=user.id, type_key=key, step=0, answers="[]"))
            await s.commit()
        self.pre[ch.id] = user.id
        await ch.send(content=user.mention, delete_after=1)
        await ch.send(view=self.question_view(ttype, 0))
        await ui.reply(interaction, ui.ok(f"Ta demande a démarré dans {ch.mention} — réponds aux questions là-bas."))

    def question_view(self, ttype: dict, step: int) -> discord.ui.LayoutView:
        total = len(ttype["questions"])
        return ui.card(f"{ttype.get('emoji', '🎫')} {ttype['label']} — question {step + 1}/{total}",
                       ttype["questions"][step], footer="Écris ta réponse dans ce salon. Les messages seront effacés au fur et à mesure.",
                       buttons=[ui.button("Annuler", "tk:cancel", discord.ButtonStyle.danger, "✖️")])

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        uid = self.pre.get(message.channel.id)
        if uid is None or message.author.id != uid:
            return
        lock = self.locks.setdefault(message.channel.id, asyncio.Lock())
        async with lock:
            if message.channel.id not in self.pre:
                return
            await self.handle_answer(message)

    async def handle_answer(self, message: discord.Message):
        ch, guild = message.channel, message.guild
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        async with self.bot.db.session() as s:
            pre = await s.get(PreTicket, ch.id)
        if not pre:
            return
        ttype = next((t for t in cfg["types"] if t["key"] == pre.type_key), None)
        if not ttype:
            return
        answers = json.loads(pre.answers or "[]")
        names = []
        for a in message.attachments[:5]:
            if a.size <= MAX_FILE:
                try:
                    self.files.setdefault(ch.id, []).append((a.filename, await a.read()))
                    names.append(a.filename)
                except discord.HTTPException:
                    pass
        text = trunc(message.content.strip(), 1500) or ("*(pièce jointe)*" if names else "*(vide)*")
        answers.append({"q": ttype["questions"][pre.step], "a": text, "files": names})
        step = pre.step + 1
        async with self.bot.db.session() as s:
            row = await s.get(PreTicket, ch.id)
            row.step, row.answers = step, json.dumps(answers, ensure_ascii=False)
            await s.commit()

        try:  # efface tout (réponse + question précédente)
            await ch.purge(limit=100, bulk=True)
        except discord.HTTPException:
            pass

        if step < len(ttype["questions"]):
            await ch.send(view=self.question_view(ttype, step))
        else:
            await self.finalize(ch, message.author, ttype, answers)

    async def cancel_pre(self, interaction: discord.Interaction):
        uid = self.pre.get(interaction.channel_id)
        if uid != interaction.user.id and not is_staff(interaction.user):
            return await ui.reply(interaction, ui.err("Ce n'est pas ta demande."))
        await interaction.response.defer()
        await self.drop_pre(interaction.channel)

    async def drop_pre(self, channel: discord.abc.GuildChannel):
        self.pre.pop(channel.id, None)
        self.files.pop(channel.id, None)
        async with self.bot.db.session() as s:
            await s.execute(delete(PreTicket).where(PreTicket.channel_id == channel.id))
            await s.commit()
        try:
            await channel.delete(reason="Pré-ticket terminé")
        except discord.HTTPException:
            pass

    @tasks.loop(minutes=2)
    async def cleanup_loop(self):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(PreTicket))).all()
        for p in rows:
            guild = self.bot.get_guild(p.guild_id)
            if not guild:
                continue
            cfg = (await self.bot.settings.get(guild.id))["tickets"]
            ch = guild.get_channel(p.channel_id)
            if ch is None:
                self.pre.pop(p.channel_id, None)
                async with self.bot.db.session() as s:
                    await s.execute(delete(PreTicket).where(PreTicket.channel_id == p.channel_id))
                    await s.commit()
            elif utcnow() - p.created_at > timedelta(minutes=cfg["pre_timeout"]):
                await self.drop_pre(ch)

    @cleanup_loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------------ phase 2 : ticket final
    async def finalize(self, pre_ch: discord.TextChannel, user: discord.Member, ttype: dict, answers: list[dict]):
        guild = pre_ch.guild
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        async with self.bot.db.session() as s:
            number = (await s.scalar(select(func.max(Ticket.number)).where(Ticket.guild_id == guild.id)) or 0) + 1
        category = guild.get_channel(cfg.get("category") or 0)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True,
                                                  manage_messages=True, read_message_history=True, attach_files=True),
        }
        staff_mentions = []
        for rid in cfg["staff_roles"]:
            role = guild.get_role(rid)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True,
                                                               read_message_history=True, manage_messages=True)
                staff_mentions.append(role.mention)
        try:
            ch = await guild.create_text_channel(
                f"{channel_name(ttype['key'])}-{number:04d}", category=category if isinstance(category, discord.CategoryChannel) else None,
                overwrites=overwrites, topic=f"Ticket #{number} • {ttype['label']} • {user} ({user.id})", reason="Ticket créé")
        except discord.HTTPException as e:
            await pre_ch.send(view=ui.err(f"Impossible de créer le ticket : {e.text}"))
            return

        async with self.bot.db.session() as s:
            s.add(Ticket(guild_id=guild.id, number=number, channel_id=ch.id, user_id=user.id, type_key=ttype["key"],
                         type_label=ttype["label"], answers=json.dumps(answers, ensure_ascii=False)))
            await s.commit()

        lines = []
        for i, qa in enumerate(answers, 1):
            q = qa["q"].replace("**", "").replace("`", "")
            files = f"\n📎 {', '.join(qa['files'])}" if qa.get("files") else ""
            lines.append(f"**{i}. {trunc(q, 200)}**\n{qa['a']}{files}")
        buttons = [ui.button("Prendre en charge", "tk:claim", discord.ButtonStyle.success, "🙋"),
                   ui.button("Fermer", "tk:close", discord.ButtonStyle.danger, "🔒")]
        head = f"{user.mention} {' '.join(staff_mentions)}".strip()
        await ch.send(content=head, allowed_mentions=discord.AllowedMentions(users=True, roles=True), delete_after=1)
        await ch.send(view=ui.card(f"{ttype.get('emoji', '🎫')} {ttype['label']} • Ticket #{number:04d}",
                                   f"**Ouvert par :** {user.mention}", f"**Date :** {discord.utils.format_dt(discord.utils.utcnow(), 'F')}",
                                   thumbnail=user.display_avatar.url, color=ui.BRAND,
                                   items=[discord.ui.Separator(), discord.ui.TextDisplay("\n\n".join(lines)[:3800])],
                                   buttons=buttons))
        files = self.files.pop(pre_ch.id, [])
        if files:
            await ch.send(content="📎 **Pièces jointes envoyées pendant la demande :**",
                          files=[discord.File(io.BytesIO(data), filename=name) for name, data in files[:10]])
        await ch.send(view=ui.card(None, "Un membre de l'équipe va te répondre dès que possible. "
                                   "Tu peux ajouter des précisions ici en attendant.", color=ui.INFO))

        try:
            await pre_ch.send(view=ui.ok(f"Ton ticket est prêt : {ch.mention}"))
        except discord.HTTPException:
            pass
        await asyncio.sleep(4)
        await self.drop_pre(pre_ch)
        await self.bot.send_log(guild, "🎫 Ticket ouvert", f"**#{number:04d}** — {ttype['label']}",
                                f"**Par :** {user.mention} • {ch.mention}", color=ui.OK, mod=True)

    async def get_ticket(self, channel_id: int) -> Ticket | None:
        async with self.bot.db.session() as s:
            return await s.scalar(select(Ticket).where(Ticket.channel_id == channel_id))

    async def claim(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if not is_staff(interaction.user, {"tickets": cfg}):
            return await ui.reply(interaction, ui.err("Réservé à l'équipe."))
        async with self.bot.db.session() as s:
            t = await s.scalar(select(Ticket).where(Ticket.channel_id == interaction.channel_id))
            if not t:
                return await ui.reply(interaction, ui.err("Ticket introuvable."))
            if t.claimed_by:
                return await ui.reply(interaction, ui.warn(f"Déjà pris en charge par <@{t.claimed_by}>."))
            t.claimed_by = interaction.user.id
            await s.commit()
        await interaction.response.send_message(view=ui.card(None, f"🙋 {interaction.user.mention} prend ce ticket en charge.", color=ui.OK))

    async def ask_close(self, interaction: discord.Interaction):
        t = await self.get_ticket(interaction.channel_id)
        if not t:
            return await ui.reply(interaction, ui.err("Ticket introuvable."))
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if interaction.user.id != t.user_id and not is_staff(interaction.user, {"tickets": cfg}):
            return await ui.reply(interaction, ui.err("Tu ne peux pas fermer ce ticket."))
        await interaction.response.send_message(view=ui.card(
            "Fermer le ticket ?", "La transcription sera sauvegardée puis le salon supprimé.", color=ui.WARN,
            buttons=[ui.button("Confirmer", "tk:closeok", discord.ButtonStyle.danger, "🔒"),
                     ui.button("Annuler", "tk:closeno", discord.ButtonStyle.secondary)]))

    async def close_ticket(self, interaction: discord.Interaction, closer: discord.abc.User | None = None):
        closer = closer or interaction.user
        t = await self.get_ticket(interaction.channel_id)
        if not t or t.status != "open":
            return await ui.reply(interaction, ui.err("Ticket introuvable ou déjà fermé."))
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if closer.id != t.user_id and not is_staff(closer, {"tickets": cfg}):
            return await ui.reply(interaction, ui.err("Tu ne peux pas fermer ce ticket."))
        await interaction.response.edit_message(view=ui.card(None, "🔒 Fermeture en cours…", color=ui.WARN))
        await self.finish(interaction.channel, t, closer)

    async def finish(self, channel: discord.TextChannel, t: Ticket, closer):
        guild = channel.guild
        cfg = (await self.bot.settings.get(guild.id))["tickets"]
        doc, count = await build_transcript(channel, f"Ticket #{t.number:04d} — {t.type_label}",
                                            f"Ouvert par {t.user_id} le {t.created_at:%d/%m/%Y %H:%M} UTC")
        async with self.bot.db.session() as s:
            row = await s.get(Ticket, t.id)
            row.status, row.closed_at, row.closed_by, row.transcript = "closed", utcnow(), closer.id, doc
            await s.commit()
        data = doc.encode()
        fname = f"transcript-{t.number:04d}.html"
        summary = [f"**Type :** {t.type_label}", f"**Ouvert par :** <@{t.user_id}>", f"**Fermé par :** <@{closer.id}>",
                   f"**Messages :** {count}"]
        tc = guild.get_channel(cfg.get("transcript_channel") or 0)
        if isinstance(tc, discord.abc.Messageable):
            try:
                await tc.send(view=ui.card(f"📄 Transcription • Ticket #{t.number:04d}", *summary, color=ui.INFO),
                              allowed_mentions=discord.AllowedMentions.none())
                await tc.send(file=discord.File(io.BytesIO(data), filename=fname))
            except discord.HTTPException:
                pass
        if cfg.get("dm_transcript"):
            user = guild.get_member(t.user_id) or await self.bot.fetch_user(t.user_id)
            try:
                await user.send(view=ui.card(f"Ton ticket #{t.number:04d} a été fermé", *summary, color=ui.INFO))
                await user.send(file=discord.File(io.BytesIO(data), filename=fname))
            except (discord.HTTPException, AttributeError):
                pass
        await self.bot.send_log(guild, "🔒 Ticket fermé", *summary, color=ui.WARN, mod=True)
        await asyncio.sleep(3)
        try:
            await channel.delete(reason=f"Ticket fermé par {closer}")
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------------ commandes dans un ticket
    @ticket.command(name="close", description="Ferme le ticket actuel")
    async def close_cmd(self, interaction: discord.Interaction):
        t = await self.get_ticket(interaction.channel_id)
        if not t or t.status != "open":
            return await ui.reply(interaction, ui.err("Ce salon n'est pas un ticket ouvert."))
        cfg = (await self.bot.settings.get(interaction.guild_id))["tickets"]
        if not is_staff(interaction.user, {"tickets": cfg}) and interaction.user.id != t.user_id:
            return await ui.reply(interaction, ui.err("Tu ne peux pas fermer ce ticket."))
        await interaction.response.send_message(view=ui.card(None, "🔒 Fermeture en cours…", color=ui.WARN))
        await self.finish(interaction.channel, t, interaction.user)

    @ticket.command(name="add", description="Ajoute un membre au ticket")
    async def add(self, interaction: discord.Interaction, membre: discord.Member):
        if not await self.get_ticket(interaction.channel_id):
            return await ui.reply(interaction, ui.err("Ce salon n'est pas un ticket."))
        await interaction.channel.set_permissions(membre, view_channel=True, send_messages=True, read_message_history=True)
        await ui.reply(interaction, ui.ok(f"{membre.mention} ajouté au ticket."), ephemeral=False)

    @ticket.command(name="remove", description="Retire un membre du ticket")
    async def remove(self, interaction: discord.Interaction, membre: discord.Member):
        t = await self.get_ticket(interaction.channel_id)
        if not t:
            return await ui.reply(interaction, ui.err("Ce salon n'est pas un ticket."))
        if membre.id == t.user_id:
            return await ui.reply(interaction, ui.err("Tu ne peux pas retirer l'auteur du ticket."))
        await interaction.channel.set_permissions(membre, overwrite=None)
        await ui.reply(interaction, ui.ok(f"{membre.mention} retiré du ticket."), ephemeral=False)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        if channel.id in self.pre:
            self.pre.pop(channel.id, None)
            self.files.pop(channel.id, None)
            async with self.bot.db.session() as s:
                await s.execute(delete(PreTicket).where(PreTicket.channel_id == channel.id))
                await s.commit()


async def setup(bot):
    await bot.add_cog(Tickets(bot))
