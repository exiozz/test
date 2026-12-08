from __future__ import annotations

import logging
import random
import re
import string
import time
from collections import defaultdict, deque
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from .. import ui

log = logging.getLogger("osbot.security")

INVITE_RE = re.compile(r"(?:discord(?:app)?\.com/invite|discord\.gg|discord\.me|dsc\.gg)/[\w-]+", re.I)
URL_RE = re.compile(r"https?://([^\s/<>]+)", re.I)


class Security(commands.Cog):
    """Anti-spam, anti-invites, anti-links, banned words, anti-raid, anti-nuke, verification."""

    def __init__(self, bot):
        self.bot = bot
        self.msgs: dict[tuple[int, int], deque] = defaultdict(deque)
        self.joins: dict[int, deque] = defaultdict(deque)
        self.audit_hits: dict[tuple[int, int, str], deque] = defaultdict(deque)
        self.lockdown: dict[int, float] = {}
        self.captchas: dict[tuple[int, int], str] = {}
        bot.routes["vf"] = self.on_component

    # ------------------------------------------------------------ utilitaires
    def exempt(self, member: discord.Member, sec: dict) -> bool:
        if member.guild_permissions.administrator or member.guild_permissions.manage_messages:
            return True
        wl = set(sec.get("whitelist_roles") or [])
        return bool(wl & {r.id for r in member.roles})

    async def punish(self, member: discord.Member, sec: dict, reason: str) -> None:
        mod = self.bot.get_cog("Moderation")
        if mod:
            await mod.punish(member, sec.get("punish_action", "timeout"), reason, int(sec.get("punish_minutes", 10)) * 60)

    # ------------------------------------------------------------ messages
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or not isinstance(message.author, discord.Member):
            return
        settings = await self.bot.settings.get(message.guild.id)
        sec = settings["security"]
        if message.channel.id in (sec.get("ignored_channels") or []) or self.exempt(message.author, sec):
            return
        content = message.content or ""

        reason = None
        if sec["antiinvite"]["enabled"] and INVITE_RE.search(content):
            reason = "Unauthorized Discord invite"
        elif sec["antilink"]["enabled"]:
            allowed = [d.lower() for d in sec["antilink"]["allowed_domains"]]
            for host in URL_RE.findall(content):
                host = host.lower().split(":")[0]
                if not any(host == d or host.endswith("." + d) for d in allowed):
                    reason = "Unauthorized link"
                    break
        if not reason and sec["badwords"]["enabled"] and sec["badwords"]["words"]:
            low = content.lower()
            if any(re.search(rf"(?<!\w){re.escape(w.lower())}(?!\w)", low) for w in sec["badwords"]["words"]):
                reason = "Banned language"
        if not reason and sec["mentions"]["enabled"]:
            n = len(set(message.mentions)) + len(set(message.role_mentions))
            if n >= sec["mentions"]["max"]:
                reason = f"Mass mentions ({n})"
        if reason:
            await self.delete_and_warn(message, sec, reason, punish=reason.startswith("Mentions"))
            return

        sp = sec["antispam"]
        if sp["enabled"]:
            now = time.monotonic()
            dq = self.msgs[(message.guild.id, message.author.id)]
            dq.append((now, content.strip().lower(), message))
            while dq and now - dq[0][0] > sp["seconds"]:
                dq.popleft()
            same = sum(1 for _, c, _ in dq if c and c == content.strip().lower())
            if len(dq) >= sp["messages"] or same >= sp["duplicates"]:
                batch = [m for _, _, m in dq]
                dq.clear()
                await self.bulk_delete(message.channel, batch)
                await self.punish(message.author, sec, "Anti-spam")
                try:
                    await message.channel.send(view=ui.card(None, f"🛡️ {message.author.mention} was punished for spam."),
                                               delete_after=8)
                except discord.HTTPException:
                    pass

    async def bulk_delete(self, channel, messages):
        try:
            await channel.delete_messages(messages) if len(messages) > 1 else await messages[0].delete()
        except discord.HTTPException:
            pass

    async def delete_and_warn(self, message: discord.Message, sec: dict, reason: str, punish: bool = False):
        try:
            await message.delete()
        except discord.HTTPException:
            pass
        try:
            await message.channel.send(view=ui.card(None, f"🛡️ {message.author.mention} — {reason}.", color=ui.WARN),
                                       delete_after=6)
        except discord.HTTPException:
            pass
        await self.bot.send_log(message.guild, "AutoMod", f"**Member:** {message.author.mention}",
                                f"**Channel:** {message.channel.mention}", f"**Reason:** {reason}", color=ui.WARN, mod=True)
        if punish:
            await self.punish(message.author, sec, reason)

    # ------------------------------------------------------------ joins: anti-raid, account age, verification
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.bot:
            return
        settings = await self.bot.settings.get(member.guild.id)
        sec = settings["security"]

        # manual / automatic raid mode
        until = self.lockdown.get(member.guild.id, 0)
        if until > time.time():
            await self._kick(member, "Raid mode active")
            return

        ar = sec["antiraid"]
        if ar["enabled"]:
            now = time.monotonic()
            dq = self.joins[member.guild.id]
            dq.append(now)
            while dq and now - dq[0] > ar["seconds"]:
                dq.popleft()
            if len(dq) >= ar["joins"]:
                await self.start_lockdown(member.guild, ar["lockdown_minutes"], "Mass joins detected")
                await self._kick(member, "Anti-raid")
                return

        aa = sec["account_age"]
        if aa["enabled"]:
            age = (discord.utils.utcnow() - member.created_at).days
            if age < aa["min_days"]:
                await self._kick(member, f"Account too new ({age} d)", dm=f"Your account must be at least {aa['min_days']} days old to join this server.")
                return

        ver = sec["verification"]
        if ver["enabled"] and ver.get("role"):
            return  # access is handled by the verification role (see README)

    async def _kick(self, member: discord.Member, reason: str, dm: str | None = None):
        if dm:
            try:
                await member.send(view=ui.card("Access denied", dm, color=ui.BAD))
            except discord.HTTPException:
                pass
        try:
            await member.kick(reason=reason)
        except discord.HTTPException:
            return
        await self.bot.send_log(member.guild, "Security", f"**{member}** kicked — {reason}", color=ui.BAD, mod=True)

    async def start_lockdown(self, guild: discord.Guild, minutes: int, reason: str):
        self.lockdown[guild.id] = time.time() + minutes * 60
        sec = (await self.bot.settings.get(guild.id))["security"]["antiraid"]
        ping = f"<@&{sec['alert_role']}> " if sec.get("alert_role") else ""
        s = (await self.bot.settings.get(guild.id))["logs"]
        ch = guild.get_channel(s.get("mod_channel") or s.get("channel") or 0)
        if ch:
            try:
                await ch.send(content=None, view=ui.card("🚨 Raid mode enabled", f"{ping}{reason}.",
                                                         f"New members will be kicked for **{minutes} min**.",
                                                         color=ui.BAD),
                              allowed_mentions=discord.AllowedMentions(roles=True))
            except discord.HTTPException:
                pass

    # ------------------------------------------------------------ anti-nuke
    async def _nuke_check(self, guild: discord.Guild, action: discord.AuditLogAction, key: str):
        cfg = (await self.bot.settings.get(guild.id))["security"]["antinuke"]
        if not cfg["enabled"] or not guild.me.guild_permissions.view_audit_log:
            return
        try:
            entry = None
            async for e in guild.audit_logs(limit=1, action=action):
                entry = e
        except discord.HTTPException:
            return
        if not entry or entry.user is None or (discord.utils.utcnow() - entry.created_at).total_seconds() > 10:
            return
        uid = entry.user.id
        if uid in (guild.owner_id, self.bot.user.id) or uid in cfg["whitelist_users"]:
            return
        now = time.monotonic()
        dq = self.audit_hits[(guild.id, uid, key)]
        dq.append(now)
        while dq and now - dq[0] > cfg["seconds"]:
            dq.popleft()
        if len(dq) >= cfg["threshold"]:
            dq.clear()
            member = guild.get_member(uid)
            if not member:
                return
            removed = []
            for r in member.roles:
                if r.is_default() or r.managed or r >= guild.me.top_role:
                    continue
                if r.permissions.administrator or r.permissions.manage_channels or r.permissions.manage_roles \
                        or r.permissions.ban_members or r.permissions.kick_members or r.permissions.manage_guild:
                    removed.append(r)
            try:
                if removed:
                    await member.remove_roles(*removed, reason="Anti-nuke")
                else:
                    await member.timeout(timedelta(hours=1), reason="Anti-nuke")
            except discord.HTTPException:
                pass
            await self.bot.send_log(guild, "🚨 Anti-nuke", f"**{member}** performed too many `{key}` actions in a short time.",
                                    "Their dangerous roles were removed." if removed else "Timed out for 1h.",
                                    color=ui.BAD, mod=True)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        await self._nuke_check(channel.guild, discord.AuditLogAction.channel_delete, "channel deletions")

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        await self._nuke_check(role.guild, discord.AuditLogAction.role_delete, "role deletions")

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        await self._nuke_check(guild, discord.AuditLogAction.ban, "bans")

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        await self._nuke_check(member.guild, discord.AuditLogAction.kick, "kicks")

    @commands.Cog.listener()
    async def on_webhooks_update(self, channel):
        await self._nuke_check(channel.guild, discord.AuditLogAction.webhook_create, "webhook creations")

    # ------------------------------------------------------------ verification
    @app_commands.command(name="verification", description="Post the verification panel in this channel")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(role="Role given after verification", remove="Role removed after verification (optional)")
    async def verification(self, interaction: discord.Interaction, role: discord.Role, remove: discord.Role | None = None):
        if role >= interaction.guild.me.top_role:
            return await ui.reply(interaction, ui.err("My role must be above the verification role."))
        await self.bot.settings.set(interaction.guild_id, "security.verification",
                                    {**(await self.bot.settings.get(interaction.guild_id))["security"]["verification"],
                                     "enabled": True, "channel": interaction.channel_id, "role": role.id,
                                     "remove_role": remove.id if remove else None})
        view = ui.card("🔐 Verification", "Click the button below to prove you are not a robot "
                       "and get access to the server.", color=ui.BRAND,
                       buttons=[ui.button("Verify me", "vf:start", discord.ButtonStyle.success, "✅")])
        await interaction.channel.send(view=view)
        await ui.reply(interaction, ui.ok("Verification panel posted."))

    @app_commands.command(name="raidmode", description="Enable or disable raid mode (kicks new joins)")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def raidmode(self, interaction: discord.Interaction, enabled: bool, minutes: app_commands.Range[int, 1, 720] = 30):
        if enabled:
            self.lockdown[interaction.guild_id] = time.time() + minutes * 60
            await ui.reply(interaction, ui.warn(f"Raid mode enabled for **{minutes} min**."))
        else:
            self.lockdown.pop(interaction.guild_id, None)
            await ui.reply(interaction, ui.ok("Raid mode disabled."))

    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        ver = (await self.bot.settings.get(interaction.guild_id))["security"]["verification"]
        role = interaction.guild.get_role(ver.get("role") or 0)
        if not ver["enabled"] or not role:
            return await ui.reply(interaction, ui.err("Verification is not configured."))
        member = interaction.user
        if args[0] == "start":
            if role in member.roles:
                return await ui.reply(interaction, ui.ok("You are already verified!"))
            if not ver.get("captcha", True):
                return await self._grant(interaction, ver, role)
            code = "".join(random.choices(string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789", k=5))
            self.captchas[(interaction.guild_id, member.id)] = code
            await interaction.response.send_modal(CaptchaModal(self, code))
        return None

    async def _grant(self, interaction, ver, role):
        member = interaction.user
        try:
            await member.add_roles(role, reason="Verification")
            rm = interaction.guild.get_role(ver.get("remove_role") or 0)
            if rm and rm in member.roles:
                await member.remove_roles(rm, reason="Verification")
        except discord.HTTPException:
            return await ui.reply(interaction, ui.err("I could not give you the role (bot permissions)."))
        await ui.reply(interaction, ui.ok("Welcome! You are verified 🌙"))


class CaptchaModal(discord.ui.Modal):
    def __init__(self, cog: Security, code: str):
        super().__init__(title="Anti-robot verification", timeout=300)
        self.cog, self.code = cog, code
        self.input = discord.ui.TextInput(placeholder="Code", min_length=5, max_length=5)
        self.add_item(discord.ui.Label(text=f"Type this code: {code}", component=self.input))

    async def on_submit(self, interaction: discord.Interaction):
        val = str(self.input.value).strip().upper()
        if val != self.code:
            return await ui.reply(interaction, ui.err("Wrong code, try again."))
        ver = (await self.cog.bot.settings.get(interaction.guild_id))["security"]["verification"]
        role = interaction.guild.get_role(ver["role"])
        await self.cog._grant(interaction, ver, role)


async def setup(bot):
    await bot.add_cog(Security(bot))
