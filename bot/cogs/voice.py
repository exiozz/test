from __future__ import annotations

import asyncio
import json
import logging
import time

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import delete, select

from .. import ui
from ..db import TempVoice, VoicePref

log = logging.getLogger("osbot.voice")

BITRATES = [8, 16, 32, 64, 96, 128, 256, 384]
REGIONS = [("auto", "Automatique (recommandé)"), ("rotterdam", "Europe — Rotterdam"), ("finland", "Europe — Finlande"),
           ("madrid", "Europe — Madrid"), ("milan", "Europe — Milan"), ("stockholm", "Europe — Stockholm"),
           ("us-east", "USA — Est"), ("us-west", "USA — Ouest"), ("brazil", "Brésil"), ("singapore", "Singapour"),
           ("japan", "Japon"), ("sydney", "Australie"), ("india", "Inde"), ("southafrica", "Afrique du Sud")]
B = discord.ButtonStyle


def has_vc(components) -> bool:
    for c in components or []:
        if str(getattr(c, "custom_id", "") or "").startswith("vc:"):
            return True
        if has_vc(getattr(c, "children", None)) or has_vc(getattr(c, "components", None)):
            return True
    return False


def is_protected(m: discord.Member, owner_id: int | None = None) -> bool:
    """Ces membres ne peuvent pas être blacklistés / expulsés du vocal."""
    p = m.guild_permissions
    return m.bot or m.id == owner_id or p.administrator or p.manage_channels or p.move_members


# ============================================================== fenêtres de saisie
class RenameModal(discord.ui.Modal):
    def __init__(self, cog: "Voice", channel: discord.VoiceChannel, msg_id: int):
        super().__init__(title="Renommer le salon", timeout=300)
        self.cog, self.channel, self.msg_id = cog, channel, msg_id
        self.name = discord.ui.TextInput(default=channel.name, min_length=1, max_length=90)
        self.add_item(discord.ui.Label(text="Nouveau nom", component=self.name))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        name = str(self.name.value).strip()[:90]
        try:  # Discord limite les renommages (2 par 10 min) : on n'attend pas indéfiniment
            await asyncio.wait_for(self.channel.edit(name=name), 8)
        except asyncio.TimeoutError:
            return await ui.reply(interaction, ui.warn("Discord limite les renommages (2 toutes les 10 minutes). Réessaie un peu plus tard."))
        await self.cog.save_pref(interaction.guild_id, interaction.user.id, name=name)
        await self.cog.refresh_panel(interaction.guild, self.channel.id, self.msg_id)
        await ui.reply(interaction, ui.ok("Salon renommé."))


class LimitModal(discord.ui.Modal):
    def __init__(self, cog: "Voice", channel: discord.VoiceChannel, msg_id: int):
        super().__init__(title="Limite de places", timeout=300)
        self.cog, self.channel, self.msg_id = cog, channel, msg_id
        self.limit = discord.ui.TextInput(default=str(channel.user_limit), min_length=1, max_length=2)
        self.add_item(discord.ui.Label(text="Nombre de places (0 = illimité, max 99)", component=self.limit))

    async def on_submit(self, interaction: discord.Interaction):
        v = str(self.limit.value).strip()
        if not v.isdigit():
            return await ui.reply(interaction, ui.err("Entre un nombre."))
        await interaction.response.defer(ephemeral=True)
        n = min(int(v), 99)
        await self.channel.edit(user_limit=n)
        await self.cog.save_pref(interaction.guild_id, interaction.user.id, limit=n)
        await self.cog.refresh_panel(interaction.guild, self.channel.id, self.msg_id)
        await ui.reply(interaction, ui.ok(f"Limite : **{n or 'illimitée'}**."))


class StatusModal(discord.ui.Modal):
    def __init__(self, cog: "Voice", channel: discord.VoiceChannel, msg_id: int):
        super().__init__(title="Statut du salon", timeout=300)
        self.cog, self.channel, self.msg_id = cog, channel, msg_id
        self.status = discord.ui.TextInput(default=cog.statuses.get(channel.id, ""), required=False, max_length=120,
                                           placeholder="Ex : Session ranked 🔥  (vide = effacer)")
        self.add_item(discord.ui.Label(text="Statut affiché sous le nom du salon", component=self.status))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        text = str(self.status.value).strip()
        try:
            await self.cog.bot.http.request(discord.http.Route("PUT", "/channels/{channel_id}/voice-status", channel_id=self.channel.id),
                                            json={"status": text or None})
        except discord.HTTPException as e:
            return await ui.reply(interaction, ui.err(f"Discord a refusé : {e.text} (le bot a-t-il « Définir le statut des salons vocaux » ?)"))
        self.cog.statuses[self.channel.id] = text
        await self.cog.refresh_panel(interaction.guild, self.channel.id, self.msg_id)
        await ui.reply(interaction, ui.ok("Statut mis à jour." if text else "Statut effacé."))


# ============================================================== le module
class Voice(commands.Cog):
    """Salons vocaux temporaires « Join to create » avec panneau de contrôle complet."""

    def __init__(self, bot):
        self.bot = bot
        self.cool: dict[int, float] = {}
        self.statuses: dict[int, str] = {}
        bot.routes["vc"] = self.on_component

    async def cog_load(self):
        asyncio.create_task(self.startup_cleanup())

    async def startup_cleanup(self):
        await self.bot.wait_until_ready()
        async with self.bot.db.session() as s:
            for r in (await s.scalars(select(TempVoice))).all():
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

    # ---------------------------------------------------------- préférences enregistrées (suivent le membre)
    async def get_pref(self, guild_id: int, user_id: int) -> dict:
        async with self.bot.db.session() as s:
            row = await s.get(VoicePref, (guild_id, user_id))
        try:
            return json.loads(row.data) if row else {}
        except ValueError:
            return {}

    async def save_pref(self, guild_id: int, user_id: int, **changes) -> None:
        async with self.bot.db.session() as s:
            row = await s.get(VoicePref, (guild_id, user_id))
            data = json.loads(row.data) if row and row.data else {}
            data.update(changes)
            payload = json.dumps(data)
            if row:
                row.data = payload
            else:
                s.add(VoicePref(guild_id=guild_id, user_id=user_id, data=payload))
            await s.commit()

    async def clear_pref(self, guild_id: int, user_id: int) -> None:
        async with self.bot.db.session() as s:
            await s.execute(delete(VoicePref).where(VoicePref.guild_id == guild_id, VoicePref.user_id == user_id))
            await s.commit()

    async def owner_of(self, channel_id: int) -> int | None:
        async with self.bot.db.session() as s:
            r = await s.get(TempVoice, channel_id)
        return r.owner_id if r else None

    # ---------------------------------------------------------- création / suppression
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
        pref = await self.get_pref(guild.id, member.id)
        category = guild.get_channel(cfg.get("category") or 0) or creator.category
        name = (pref.get("name") or cfg["name_template"].replace("{username}", member.display_name)
                .replace("{server}", guild.name))[:90]
        overwrites: dict = {member: discord.PermissionOverwrite(manage_channels=True, move_members=True, connect=True, view_channel=True)}
        for uid in pref.get("blacklist", []):
            m = guild.get_member(uid)
            if m and not is_protected(m):
                overwrites[m] = discord.PermissionOverwrite(connect=False, view_channel=False)
        for uid in pref.get("permit", []):
            m = guild.get_member(uid)
            if m and m not in overwrites:
                overwrites[m] = discord.PermissionOverwrite(connect=True, view_channel=True)
        kwargs = {"user_limit": pref.get("limit", cfg.get("user_limit", 0))}
        if pref.get("bitrate"):
            kwargs["bitrate"] = min(int(pref["bitrate"]), guild.bitrate_limit)
        if pref.get("region"):
            kwargs["rtc_region"] = pref["region"]
        try:
            ch = await guild.create_voice_channel(name, category=category if isinstance(category, discord.CategoryChannel) else None,
                                                  overwrites=overwrites, reason=f"Vocal temporaire de {member}", **kwargs)
            await member.move_to(ch)
        except discord.HTTPException as e:
            log.warning("Vocal temporaire impossible : %s", e)
            return
        async with self.bot.db.session() as s:
            s.add(TempVoice(channel_id=ch.id, guild_id=guild.id, owner_id=member.id))
            await s.commit()
        try:
            await ch.send(content=member.mention, delete_after=1)
            await ch.send(view=self.panel_view(ch, member))
        except discord.HTTPException:
            pass

    async def maybe_cleanup(self, channel: discord.abc.GuildChannel, leaver: discord.Member):
        owner = await self.owner_of(channel.id)
        if owner is None:
            return
        humans = [m for m in channel.members if not m.bot]
        if not channel.members:
            await self.forget(channel.id)
            try:
                await channel.delete(reason="Vocal temporaire vide")
            except discord.HTTPException:
                pass
        elif owner == leaver.id and humans:
            await self.transfer(channel, humans[0])

    async def forget(self, channel_id: int):
        self.statuses.pop(channel_id, None)
        async with self.bot.db.session() as s:
            await s.execute(delete(TempVoice).where(TempVoice.channel_id == channel_id))
            await s.commit()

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
        await self.refresh_panel(channel.guild, channel.id)

    # ---------------------------------------------------------- panneau
    @staticmethod
    def lists(ch: discord.VoiceChannel, owner_id: int) -> tuple[list[int], list[int]]:
        banned, permitted = [], []
        for target, ow in ch.overwrites.items():
            if not isinstance(target, discord.Member) or target.bot or target.id == owner_id:
                continue
            if ow.connect is False:
                banned.append(target.id)
            elif ow.connect is True:
                permitted.append(target.id)
        return banned, permitted

    def panel_view(self, ch: discord.VoiceChannel, owner: discord.abc.User) -> discord.ui.LayoutView:
        everyone = ch.overwrites_for(ch.guild.default_role)
        locked, hidden = everyone.connect is False, everyone.view_channel is False
        banned, permitted = self.lists(ch, owner.id)
        kbps = round(ch.bitrate / 1000)
        region = next((n for k, n in REGIONS if k == ch.rtc_region), ch.rtc_region) if ch.rtc_region else "Automatique"
        status = discord.utils.escape_markdown(self.statuses.get(ch.id, "")) or "—"
        lines = [
            f"{'🔒' if locked else '🔓'} **Accès :** {'verrouillé' if locked else 'ouvert à tous'}   •   "
            f"{'🙈' if hidden else '👁️'} **Visibilité :** {'masqué' if hidden else 'visible'}",
            f"👥 **Places :** {len(ch.members)}/{ch.user_limit or '∞'}   •   🎚️ **Audio :** {kbps} kbps   •   🌍 **Région :** {region}",
            f"📝 **Statut :** {status}",
            f"⛔ **Blacklist :** {len(banned)}   •   ✅ **Autorisés :** {len(permitted)}",
        ]
        c = discord.ui.Container(accent_colour=ui.BAD if locked else ui.BRAND)
        c.add_item(discord.ui.Section(f"## 🎛️ {discord.utils.escape_markdown(ch.name)}", f"👑 **Propriétaire :** {owner.mention}",
                                      accessory=discord.ui.Thumbnail(owner.display_avatar.url)))
        c.add_item(discord.ui.Separator())
        c.add_item(discord.ui.TextDisplay("\n".join(lines)))
        c.add_item(discord.ui.Separator())
        c.add_item(discord.ui.ActionRow(
            ui.button("Déverrouiller" if locked else "Verrouiller", "vc:lock", B.danger if locked else B.secondary, "🔓" if locked else "🔒"),
            ui.button("Afficher" if hidden else "Masquer", "vc:hide", B.danger if hidden else B.secondary, "👁️" if hidden else "🙈"),
            ui.button("Renommer", "vc:rename", B.primary, "✏️"), ui.button("Limite", "vc:limit", B.primary, "👥"),
            ui.button("Statut", "vc:status", B.primary, "📝")))
        c.add_item(discord.ui.ActionRow(
            ui.button("Blacklist", "vc:ban", B.secondary, "⛔"), ui.button("Autoriser", "vc:permit", B.secondary, "✅"),
            ui.button("Expulser", "vc:kick", B.secondary, "👢"), ui.button("Transférer", "vc:transfer", B.secondary, "🤝"),
            ui.button("Récupérer", "vc:claim", B.success, "👑")))
        limit_kbps = max(8, ch.guild.bitrate_limit // 1000)
        opts = [discord.SelectOption(label=f"{b} kbps" + (" (par défaut)" if b == 64 else ""), value=str(b), default=(b == kbps))
                for b in BITRATES if b <= limit_kbps]
        c.add_item(discord.ui.ActionRow(discord.ui.Select(custom_id="vc:bitrate", placeholder="🎚️ Qualité audio", options=opts[:25])))
        c.add_item(discord.ui.ActionRow(discord.ui.Select(
            custom_id="vc:region", placeholder="🌍 Région du salon",
            options=[discord.SelectOption(label=n, value=k, default=(k == (ch.rtc_region or "auto"))) for k, n in REGIONS])))
        c.add_item(discord.ui.ActionRow(
            ui.button("Vider les listes", "vc:clear", B.secondary, "🧹"), ui.button("Réinitialiser", "vc:reset", B.secondary, "♻️"),
            ui.button("Supprimer", "vc:delete", B.danger, "🗑️")))
        v = discord.ui.LayoutView(timeout=None)
        v.add_item(c)
        return v

    async def find_panel(self, ch: discord.VoiceChannel) -> discord.Message | None:
        async for m in ch.history(limit=40):
            if m.author.id == self.bot.user.id and has_vc(m.components):
                return m
        return None

    async def refresh_panel(self, guild: discord.Guild, channel_id: int, message_id: int | None = None):
        try:
            ch = await guild.fetch_channel(channel_id)
            owner_id = await self.owner_of(channel_id)
            owner = guild.get_member(owner_id) if owner_id else None
            if not isinstance(ch, discord.VoiceChannel) or owner is None:
                return
            msg = ch.get_partial_message(message_id) if message_id else await self.find_panel(ch)
            if msg:
                await msg.edit(view=self.panel_view(ch, owner))
        except discord.HTTPException as e:
            log.warning("Panneau vocal non mis à jour : %s", e)

    # ---------------------------------------------------------- interactions
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        action = args[0]
        if action == "pick":  # sélection de membres (message éphémère)
            return await self.on_pick(interaction, args[1], int(args[2]))
        ch = interaction.channel
        owner_id = await self.owner_of(ch.id)
        if owner_id is None or not isinstance(ch, discord.VoiceChannel):
            return await ui.reply(interaction, ui.err("Ce panneau n'est plus lié à un salon actif."))
        user, guild, msg_id = interaction.user, interaction.guild, interaction.message.id
        if action == "claim":
            if user.voice is None or user.voice.channel != ch:
                return await ui.reply(interaction, ui.err("Tu dois être dans le salon."))
            if owner_id in [m.id for m in ch.members]:
                return await ui.reply(interaction, ui.err("Le propriétaire est toujours présent."))
            await interaction.response.defer()
            return await self.transfer(ch, user)
        if user.id != owner_id and not user.guild_permissions.manage_channels:
            return await ui.reply(interaction, ui.err("Seul le propriétaire du salon peut faire ça."))

        if action == "rename":
            return await interaction.response.send_modal(RenameModal(self, ch, msg_id))
        if action == "limit":
            return await interaction.response.send_modal(LimitModal(self, ch, msg_id))
        if action == "status":
            return await interaction.response.send_modal(StatusModal(self, ch, msg_id))
        if action in ("ban", "permit", "kick", "transfer"):
            titles = {"ban": ("⛔ Blacklist", "Choisis les membres à **bloquer** (ils ne pourront plus voir ni rejoindre le salon). "
                                              "Re-sélectionne un membre bloqué pour le **débloquer**."),
                      "permit": ("✅ Autoriser", "Choisis les membres à **autoriser** même si le salon est verrouillé. "
                                                "Re-sélectionne un membre autorisé pour retirer son accès."),
                      "kick": ("👢 Expulser", "Choisis les membres à **déconnecter** du salon."),
                      "transfer": ("🤝 Transférer", "Choisis le **nouveau propriétaire** du salon.")}
            title, text = titles[action]
            sel = discord.ui.UserSelect(custom_id=f"vc:pick:{action}:{msg_id}", placeholder="Sélectionne un membre…",
                                        min_values=1, max_values=1 if action == "transfer" else 10)
            return await ui.reply(interaction, ui.card(title, text, rows=[[sel]]))

        await interaction.response.defer()
        everyone = guild.default_role
        try:
            if action == "lock":
                locked = ch.overwrites_for(everyone).connect is False
                await ch.set_permissions(everyone, connect=None if locked else False)
            elif action == "hide":
                hidden = ch.overwrites_for(everyone).view_channel is False
                await ch.set_permissions(everyone, view_channel=None if hidden else False)
            elif action == "bitrate":
                kbps = int(interaction.data["values"][0])
                await ch.edit(bitrate=min(kbps * 1000, guild.bitrate_limit))
                await self.save_pref(guild.id, owner_id, bitrate=kbps * 1000)
            elif action == "region":
                val = interaction.data["values"][0]
                await ch.edit(rtc_region=None if val == "auto" else val)
                await self.save_pref(guild.id, owner_id, region=None if val == "auto" else val)
            elif action == "clear":
                for target in list(ch.overwrites):
                    if isinstance(target, discord.Member) and target.id != owner_id and not target.bot:
                        await ch.set_permissions(target, overwrite=None)
                await self.save_pref(guild.id, owner_id, blacklist=[], permit=[])
            elif action == "reset":
                await self.reset(ch, guild.get_member(owner_id))
            elif action == "delete":
                await self.forget(ch.id)
                return await ch.delete(reason=f"Supprimé par {user}")
            else:
                return
        except discord.HTTPException as e:
            await ui.reply(interaction, ui.err(f"Discord a refusé : {e.text}"))
        await self.refresh_panel(guild, ch.id, msg_id)

    async def reset(self, ch: discord.VoiceChannel, owner: discord.Member):
        cfg = (await self.bot.settings.get(ch.guild.id))["voice"]
        name = cfg["name_template"].replace("{username}", owner.display_name).replace("{server}", ch.guild.name)[:90]
        ow = {owner: discord.PermissionOverwrite(manage_channels=True, move_members=True, connect=True, view_channel=True),
              ch.guild.me: discord.PermissionOverwrite(manage_channels=True, move_members=True, connect=True, view_channel=True)}
        try:
            await asyncio.wait_for(ch.edit(name=name, user_limit=cfg.get("user_limit", 0), bitrate=min(64000, ch.guild.bitrate_limit),
                                           rtc_region=None, overwrites=ow), 10)
        except asyncio.TimeoutError:
            await ch.edit(user_limit=cfg.get("user_limit", 0), bitrate=min(64000, ch.guild.bitrate_limit), rtc_region=None, overwrites=ow)
        await self.clear_pref(ch.guild.id, owner.id)

    async def on_pick(self, interaction: discord.Interaction, action: str, msg_id: int):
        ch = interaction.channel
        owner_id = await self.owner_of(ch.id)
        guild, user = interaction.guild, interaction.user
        if owner_id is None or not isinstance(ch, discord.VoiceChannel) or (user.id != owner_id and not user.guild_permissions.manage_channels):
            return await ui.reply(interaction, ui.err("Seul le propriétaire du salon peut faire ça."))
        members = [m for m in (guild.get_member(int(v)) for v in interaction.data.get("values", [])) if m]
        await interaction.response.defer()
        done, skipped = [], []
        pref = await self.get_pref(guild.id, owner_id)
        black, permit = set(pref.get("blacklist", [])), set(pref.get("permit", []))
        try:
            if action == "transfer":
                m = members[0]
                if m.bot or m == user and user.id == owner_id:
                    skipped.append(m.mention)
                else:
                    await self.transfer(ch, m)
                    done.append(m.mention)
            else:
                for m in members:
                    if action in ("ban", "kick") and is_protected(m, owner_id):
                        skipped.append(m.mention)
                        continue
                    if m.bot or m.id == owner_id:
                        skipped.append(m.mention)
                        continue
                    ow = ch.overwrites_for(m)
                    if action == "ban":
                        if ow.connect is False:
                            await ch.set_permissions(m, overwrite=None); black.discard(m.id); done.append(f"{m.mention} débloqué")
                        else:
                            await ch.set_permissions(m, connect=False, view_channel=False); black.add(m.id); permit.discard(m.id)
                            if m.voice and m.voice.channel == ch:
                                await m.move_to(None, reason="Blacklist du salon")
                            done.append(f"{m.mention} bloqué")
                    elif action == "permit":
                        if ow.connect is True:
                            await ch.set_permissions(m, overwrite=None); permit.discard(m.id); done.append(f"{m.mention} retiré")
                        else:
                            await ch.set_permissions(m, connect=True, view_channel=True); permit.add(m.id); black.discard(m.id)
                            done.append(f"{m.mention} autorisé")
                    elif action == "kick":
                        if m.voice and m.voice.channel == ch:
                            await m.move_to(None, reason="Expulsé du salon par son propriétaire"); done.append(f"{m.mention} expulsé")
                        else:
                            skipped.append(m.mention)
                if action in ("ban", "permit"):
                    await self.save_pref(guild.id, owner_id, blacklist=sorted(black), permit=sorted(permit))
        except discord.HTTPException as e:
            return await interaction.edit_original_response(view=ui.err(f"Discord a refusé : {e.text}"))
        lines = ["• " + d for d in done] + ([f"⚠️ Ignorés (protégés ou invalides) : {', '.join(skipped)}"] if skipped else [])
        await interaction.edit_original_response(view=ui.card("Fait" if done else "Rien à faire", *(lines or ["Aucun changement."]),
                                                              color=ui.OK if done else ui.WARN))
        if action != "transfer":
            await self.refresh_panel(guild, ch.id, msg_id)

    # ---------------------------------------------------------- commandes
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

    @app_commands.command(name="vocal-panneau", description="Réaffiche le panneau de contrôle de ton salon vocal")
    @app_commands.guild_only()
    async def panel_cmd(self, interaction: discord.Interaction):
        ch = interaction.user.voice.channel if interaction.user.voice else None
        owner_id = await self.owner_of(ch.id) if ch else None
        if owner_id is None or (owner_id != interaction.user.id and not interaction.user.guild_permissions.manage_channels):
            return await ui.reply(interaction, ui.err("Rejoins ton salon vocal temporaire (dont tu es propriétaire) pour utiliser cette commande."))
        await interaction.response.defer(ephemeral=True)
        owner = interaction.guild.get_member(owner_id)
        old = await self.find_panel(ch)
        if old:
            try:
                await old.delete()
            except discord.HTTPException:
                pass
        await ch.send(view=self.panel_view(ch, owner))
        await ui.reply(interaction, ui.ok("Panneau republié dans le chat de ton salon vocal."))


async def setup(bot):
    await bot.add_cog(Voice(bot))
