from __future__ import annotations

import json
import logging

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from .. import ui
from ..db import RolePanel
from ..utils.helpers import trunc

log = logging.getLogger("osbot.roles")
DANGEROUS = ("administrator", "manage_guild", "manage_roles", "manage_channels", "ban_members", "kick_members",
             "manage_messages", "mention_everyone", "moderate_members", "manage_webhooks")


def role_problem(guild: discord.Guild, role: discord.Role) -> str | None:
    if role.is_default() or role.managed:
        return "Ce rôle ne peut pas être attribué (everyone / rôle de bot)."
    if role >= guild.me.top_role:
        return "Ce rôle est au-dessus du mien : monte le rôle du bot dans la liste."
    bad = [p for p in DANGEROUS if getattr(role.permissions, p)]
    if bad:
        return "Ce rôle a des permissions sensibles (" + ", ".join(bad[:3]) + ") et ne peut pas être auto-attribué."
    return None


class Roles(commands.Cog):
    """Panneaux de rôles : boutons, menu déroulant ou réactions."""

    rp = app_commands.Group(name="rolepanel", description="Panneaux de rôles", guild_only=True,
                            default_permissions=discord.Permissions(manage_roles=True))

    def __init__(self, bot):
        self.bot = bot
        bot.routes["rl"] = self.on_component

    # ------------------------------------------------------------ construction
    @staticmethod
    def build_view(panel: RolePanel, guild: discord.Guild) -> discord.ui.LayoutView:
        items = panel.items
        lines = [panel.description] if panel.description else []
        if panel.mode == "reactions":
            lines += [f"{i.get('emoji', '•')} → <@&{i['role_id']}>" for i in items]
            return ui.card(panel.title, *lines, footer="Réagis pour obtenir ou retirer un rôle.")
        if panel.mode == "select":
            options = []
            for i in items[:25]:
                role = guild.get_role(i["role_id"])
                if role:
                    options.append(discord.SelectOption(label=trunc(i.get("label") or role.name, 100), value=str(role.id),
                                                        emoji=i.get("emoji") or None))
            if not options:
                return ui.card(panel.title, *lines, "*Aucun rôle configuré.*")
            sel = discord.ui.Select(custom_id=f"rl:{panel.id}", placeholder="Choisis tes rôles…", options=options,
                                    min_values=0, max_values=1 if panel.exclusive else len(options))
            return ui.card(panel.title, *lines, rows=[[sel]])
        rows, cur = [], []
        for i in items[:25]:
            role = guild.get_role(i["role_id"])
            if not role:
                continue
            cur.append(ui.button(trunc(i.get("label") or role.name, 80), f"rl:{panel.id}:{role.id}",
                                 discord.ButtonStyle.secondary, i.get("emoji") or None))
            if len(cur) == 5:
                rows.append(cur); cur = []
        if cur:
            rows.append(cur)
        return ui.card(panel.title, *lines, rows=rows or None)

    async def publish(self, panel_id: int, channel: discord.TextChannel) -> str | None:
        async with self.bot.db.session() as s:
            panel = await s.get(RolePanel, panel_id)
            if not panel or panel.guild_id != channel.guild.id:
                return "Panneau introuvable."
            if not panel.items:
                return "Ajoute au moins un rôle avant de publier."
            try:
                msg = await channel.send(view=self.build_view(panel, channel.guild))
                if panel.mode == "reactions":
                    for i in panel.items[:20]:
                        try:
                            await msg.add_reaction(i.get("emoji") or "✅")
                        except discord.HTTPException:
                            pass
            except discord.HTTPException as e:
                return f"Envoi impossible : {e.text}"
            panel.channel_id, panel.message_id = channel.id, msg.id
            await s.commit()
        return None

    async def refresh(self, panel_id: int, guild: discord.Guild) -> None:
        """Met à jour le message publié après modification du panneau."""
        async with self.bot.db.session() as s:
            panel = await s.get(RolePanel, panel_id)
        if not panel or not panel.message_id:
            return
        ch = guild.get_channel(panel.channel_id or 0)
        if not isinstance(ch, discord.TextChannel):
            return
        try:
            msg = await ch.fetch_message(panel.message_id)
            await msg.edit(view=self.build_view(panel, guild))
            if panel.mode == "reactions":
                for i in panel.items[:20]:
                    await msg.add_reaction(i.get("emoji") or "✅")
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------ commandes
    @rp.command(name="creer", description="Crée un panneau de rôles (vide)")
    @app_commands.choices(mode=[app_commands.Choice(name="Boutons", value="buttons"),
                                app_commands.Choice(name="Menu déroulant", value="select"),
                                app_commands.Choice(name="Réactions", value="reactions")])
    async def create(self, interaction: discord.Interaction, titre: str, mode: app_commands.Choice[str],
                     description: str = "", exclusif: bool = False):
        async with self.bot.db.session() as s:
            p = RolePanel(guild_id=interaction.guild_id, mode=mode.value, title=titre[:100], description=description,
                          exclusive=exclusif, entries="[]")
            s.add(p)
            await s.commit()
            await s.refresh(p)
        await ui.reply(interaction, ui.ok(f"Panneau **#{p.id}** créé. Ajoute des rôles avec `/rolepanel ajouter`, puis `/rolepanel publier`."))

    @rp.command(name="ajouter", description="Ajoute un rôle à un panneau")
    async def add(self, interaction: discord.Interaction, panneau: int, role: discord.Role, libelle: str = "", emoji: str = ""):
        if (e := role_problem(interaction.guild, role)):
            return await ui.reply(interaction, ui.err(e))
        async with self.bot.db.session() as s:
            p = await s.get(RolePanel, panneau)
            if not p or p.guild_id != interaction.guild_id:
                return await ui.reply(interaction, ui.err("Panneau introuvable."))
            items = [i for i in p.items if i["role_id"] != role.id]
            if len(items) >= 25:
                return await ui.reply(interaction, ui.err("Maximum 25 rôles par panneau."))
            items.append({"role_id": role.id, "label": libelle or role.name, "emoji": emoji.strip() or None})
            p.entries = json.dumps(items, ensure_ascii=False)
            await s.commit()
        await self.refresh(panneau, interaction.guild)
        await ui.reply(interaction, ui.ok(f"{role.mention} ajouté au panneau #{panneau}."))

    @rp.command(name="retirer", description="Retire un rôle d'un panneau")
    async def remove(self, interaction: discord.Interaction, panneau: int, role: discord.Role):
        async with self.bot.db.session() as s:
            p = await s.get(RolePanel, panneau)
            if not p or p.guild_id != interaction.guild_id:
                return await ui.reply(interaction, ui.err("Panneau introuvable."))
            p.entries = json.dumps([i for i in p.items if i["role_id"] != role.id], ensure_ascii=False)
            await s.commit()
        await self.refresh(panneau, interaction.guild)
        await ui.reply(interaction, ui.ok("Rôle retiré du panneau."))

    @rp.command(name="publier", description="Publie un panneau dans ce salon")
    async def publish_cmd(self, interaction: discord.Interaction, panneau: int):
        await interaction.response.defer(ephemeral=True)
        err = await self.publish(panneau, interaction.channel)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Panneau publié."))

    @rp.command(name="liste", description="Liste les panneaux du serveur")
    async def list_cmd(self, interaction: discord.Interaction):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(RolePanel).where(RolePanel.guild_id == interaction.guild_id))).all()
        lines = [f"`#{p.id}` **{p.title}** • {p.mode} • {len(p.items)} rôle(s)" + (f" • <#{p.channel_id}>" if p.channel_id else "") for p in rows]
        await ui.reply(interaction, ui.card("Panneaux de rôles", *(lines or ["Aucun panneau."])))

    @rp.command(name="supprimer", description="Supprime un panneau (et son message)")
    async def delete(self, interaction: discord.Interaction, panneau: int):
        async with self.bot.db.session() as s:
            p = await s.get(RolePanel, panneau)
            if not p or p.guild_id != interaction.guild_id:
                return await ui.reply(interaction, ui.err("Panneau introuvable."))
            ch = interaction.guild.get_channel(p.channel_id or 0)
            if ch and p.message_id:
                try:
                    await (await ch.fetch_message(p.message_id)).delete()
                except discord.HTTPException:
                    pass
            await s.delete(p)
            await s.commit()
        await ui.reply(interaction, ui.ok("Panneau supprimé."))

    # ------------------------------------------------------------ boutons / menus
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        member = interaction.user
        async with self.bot.db.session() as s:
            panel = await s.get(RolePanel, int(args[0]))
        if not panel or panel.guild_id != interaction.guild_id:
            return await ui.reply(interaction, ui.err("Ce panneau n'existe plus."))
        allowed = {i["role_id"] for i in panel.items}
        await interaction.response.defer(ephemeral=True)
        if len(args) == 2:  # bouton : bascule un rôle
            rid = int(args[1])
            role = interaction.guild.get_role(rid)
            if not role or rid not in allowed or role_problem(interaction.guild, role):
                return await ui.reply(interaction, ui.err("Ce rôle n'est plus disponible."))
            if role in member.roles:
                await member.remove_roles(role, reason="Panneau de rôles")
                return await ui.reply(interaction, ui.ok(f"Rôle {role.mention} retiré."))
            if panel.exclusive:
                others = [r for r in member.roles if r.id in allowed and r.id != rid]
                if others:
                    await member.remove_roles(*others, reason="Panneau exclusif")
            await member.add_roles(role, reason="Panneau de rôles")
            return await ui.reply(interaction, ui.ok(f"Rôle {role.mention} ajouté."))
        # menu : l'état final = la sélection
        chosen = {int(v) for v in interaction.data.get("values", [])} & allowed
        have = {r.id for r in member.roles}
        add = [interaction.guild.get_role(i) for i in chosen - have]
        rem = [interaction.guild.get_role(i) for i in (allowed & have) - chosen]
        add = [r for r in add if r and not role_problem(interaction.guild, r)]
        rem = [r for r in rem if r]
        if add:
            await member.add_roles(*add, reason="Panneau de rôles")
        if rem:
            await member.remove_roles(*rem, reason="Panneau de rôles")
        await ui.reply(interaction, ui.ok("Tes rôles ont été mis à jour."))

    # ------------------------------------------------------------ réactions
    async def _react(self, payload: discord.RawReactionActionEvent, add: bool):
        if not payload.guild_id or payload.user_id == self.bot.user.id:
            return
        async with self.bot.db.session() as s:
            panel = await s.scalar(select(RolePanel).where(RolePanel.message_id == payload.message_id,
                                                           RolePanel.mode == "reactions"))
        if not panel:
            return
        guild = self.bot.get_guild(payload.guild_id)
        member = guild.get_member(payload.user_id) if guild else None
        if not member or member.bot:
            return
        entry = next((i for i in panel.items if i.get("emoji") == str(payload.emoji)), None)
        role = guild.get_role(entry["role_id"]) if entry else None
        if not role or role_problem(guild, role):
            return
        try:
            if add:
                if panel.exclusive:
                    others = [r for r in member.roles if r.id in {i["role_id"] for i in panel.items} and r.id != role.id]
                    if others:
                        await member.remove_roles(*others, reason="Panneau exclusif")
                await member.add_roles(role, reason="Réaction")
            else:
                await member.remove_roles(role, reason="Réaction retirée")
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        await self._react(payload, True)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload):
        await self._react(payload, False)


async def setup(bot):
    await bot.add_cog(Roles(bot))
