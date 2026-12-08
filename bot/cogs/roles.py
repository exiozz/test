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
        return "This role cannot be assigned (everyone / bot role)."
    if role >= guild.me.top_role:
        return "This role is above mine: move the bot role higher in the list."
    bad = [p for p in DANGEROUS if getattr(role.permissions, p)]
    if bad:
        return "This role has sensitive permissions (" + ", ".join(bad[:3]) + ") and cannot be self-assigned."
    return None


class Roles(commands.Cog):
    """Role panels: buttons, dropdown menu or reactions."""

    rp = app_commands.Group(name="rolepanel", description="Role panels", guild_only=True,
                            default_permissions=discord.Permissions(manage_roles=True))

    def __init__(self, bot):
        self.bot = bot
        bot.routes["rl"] = self.on_component

    # ------------------------------------------------------------ build
    @staticmethod
    def build_view(panel: RolePanel, guild: discord.Guild) -> discord.ui.LayoutView:
        items = panel.items
        lines = [panel.description] if panel.description else []
        if panel.mode == "reactions":
            lines += [f"{i.get('emoji', '•')} → <@&{i['role_id']}>" for i in items]
            return ui.card(panel.title, *lines, footer="React to get or remove a role.")
        if panel.mode == "select":
            options = []
            for i in items[:25]:
                role = guild.get_role(i["role_id"])
                if role:
                    options.append(discord.SelectOption(label=trunc(i.get("label") or role.name, 100), value=str(role.id),
                                                        emoji=i.get("emoji") or None))
            if not options:
                return ui.card(panel.title, *lines, "*No role configured.*")
            sel = discord.ui.Select(custom_id=f"rl:{panel.id}", placeholder="Choose your roles…", options=options,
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
                return "Panel not found."
            if not panel.items:
                return "Add at least one role before publishing."
            try:
                msg = await channel.send(view=self.build_view(panel, channel.guild))
                if panel.mode == "reactions":
                    for i in panel.items[:20]:
                        try:
                            await msg.add_reaction(i.get("emoji") or "✅")
                        except discord.HTTPException:
                            pass
            except discord.HTTPException as e:
                return f"Could not send: {e.text}"
            panel.channel_id, panel.message_id = channel.id, msg.id
            await s.commit()
        return None

    async def refresh(self, panel_id: int, guild: discord.Guild) -> None:
        """Update the published message after the panel was edited."""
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

    # ------------------------------------------------------------ commands
    @rp.command(name="create", description="Create a role panel (empty)")
    @app_commands.choices(mode=[app_commands.Choice(name="Buttons", value="buttons"),
                                app_commands.Choice(name="Dropdown menu", value="select"),
                                app_commands.Choice(name="Reactions", value="reactions")])
    async def create(self, interaction: discord.Interaction, title: str, mode: app_commands.Choice[str],
                     description: str = "", exclusive: bool = False):
        async with self.bot.db.session() as s:
            p = RolePanel(guild_id=interaction.guild_id, mode=mode.value, title=title[:100], description=description,
                          exclusive=exclusive, entries="[]")
            s.add(p)
            await s.commit()
            await s.refresh(p)
        await ui.reply(interaction, ui.ok(f"Panel **#{p.id}** created. Add roles with `/rolepanel add`, then `/rolepanel publish`."))

    @rp.command(name="add", description="Add a role to a panel")
    async def add(self, interaction: discord.Interaction, panel: int, role: discord.Role, label: str = "", emoji: str = ""):
        if (e := role_problem(interaction.guild, role)):
            return await ui.reply(interaction, ui.err(e))
        async with self.bot.db.session() as s:
            p = await s.get(RolePanel, panel)
            if not p or p.guild_id != interaction.guild_id:
                return await ui.reply(interaction, ui.err("Panel not found."))
            items = [i for i in p.items if i["role_id"] != role.id]
            if len(items) >= 25:
                return await ui.reply(interaction, ui.err("Maximum 25 roles per panel."))
            items.append({"role_id": role.id, "label": label or role.name, "emoji": emoji.strip() or None})
            p.entries = json.dumps(items, ensure_ascii=False)
            await s.commit()
        await self.refresh(panel, interaction.guild)
        await ui.reply(interaction, ui.ok(f"{role.mention} added to panel #{panel}."))

    @rp.command(name="remove", description="Remove a role from a panel")
    async def remove(self, interaction: discord.Interaction, panel: int, role: discord.Role):
        async with self.bot.db.session() as s:
            p = await s.get(RolePanel, panel)
            if not p or p.guild_id != interaction.guild_id:
                return await ui.reply(interaction, ui.err("Panel not found."))
            p.entries = json.dumps([i for i in p.items if i["role_id"] != role.id], ensure_ascii=False)
            await s.commit()
        await self.refresh(panel, interaction.guild)
        await ui.reply(interaction, ui.ok("Role removed from the panel."))

    @rp.command(name="publish", description="Post a panel in this channel")
    async def publish_cmd(self, interaction: discord.Interaction, panel: int):
        await interaction.response.defer(ephemeral=True)
        err = await self.publish(panel, interaction.channel)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Panel posted."))

    @rp.command(name="list", description="List the server's panels")
    async def list_cmd(self, interaction: discord.Interaction):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(RolePanel).where(RolePanel.guild_id == interaction.guild_id))).all()
        lines = [f"`#{p.id}` **{p.title}** • {p.mode} • {len(p.items)} role(s)" + (f" • <#{p.channel_id}>" if p.channel_id else "") for p in rows]
        await ui.reply(interaction, ui.card("Role panels", *(lines or ["No panels."])))

    @rp.command(name="delete", description="Delete a panel (and its message)")
    async def delete(self, interaction: discord.Interaction, panel: int):
        async with self.bot.db.session() as s:
            p = await s.get(RolePanel, panel)
            if not p or p.guild_id != interaction.guild_id:
                return await ui.reply(interaction, ui.err("Panel not found."))
            ch = interaction.guild.get_channel(p.channel_id or 0)
            if ch and p.message_id:
                try:
                    await (await ch.fetch_message(p.message_id)).delete()
                except discord.HTTPException:
                    pass
            await s.delete(p)
            await s.commit()
        await ui.reply(interaction, ui.ok("Panel deleted."))

    # ------------------------------------------------------------ buttons / menus
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        member = interaction.user
        async with self.bot.db.session() as s:
            panel = await s.get(RolePanel, int(args[0]))
        if not panel or panel.guild_id != interaction.guild_id:
            return await ui.reply(interaction, ui.err("This panel no longer exists."))
        allowed = {i["role_id"] for i in panel.items}
        await interaction.response.defer(ephemeral=True)
        if len(args) == 2:  # button: toggle a role
            rid = int(args[1])
            role = interaction.guild.get_role(rid)
            if not role or rid not in allowed or role_problem(interaction.guild, role):
                return await ui.reply(interaction, ui.err("This role is no longer available."))
            if role in member.roles:
                await member.remove_roles(role, reason="Role panel")
                return await ui.reply(interaction, ui.ok(f"Role {role.mention} removed."))
            if panel.exclusive:
                others = [r for r in member.roles if r.id in allowed and r.id != rid]
                if others:
                    await member.remove_roles(*others, reason="Exclusive panel")
            await member.add_roles(role, reason="Role panel")
            return await ui.reply(interaction, ui.ok(f"Role {role.mention} added."))
        # menu: final state = the selection
        chosen = {int(v) for v in interaction.data.get("values", [])} & allowed
        have = {r.id for r in member.roles}
        add = [interaction.guild.get_role(i) for i in chosen - have]
        rem = [interaction.guild.get_role(i) for i in (allowed & have) - chosen]
        add = [r for r in add if r and not role_problem(interaction.guild, r)]
        rem = [r for r in rem if r]
        if add:
            await member.add_roles(*add, reason="Role panel")
        if rem:
            await member.remove_roles(*rem, reason="Role panel")
        await ui.reply(interaction, ui.ok("Your roles have been updated."))

    # ------------------------------------------------------------ reactions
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
                        await member.remove_roles(*others, reason="Exclusive panel")
                await member.add_roles(role, reason="Reaction")
            else:
                await member.remove_roles(role, reason="Reaction removed")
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
