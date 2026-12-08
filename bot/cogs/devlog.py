"""Devlogs / patch notes : brouillons, programmation, publication et modification depuis le panel ou Discord."""
from __future__ import annotations

import json
import logging
from datetime import timezone

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import select

from .. import ui
from ..db import DevlogPost, utcnow
from ..utils.helpers import parse_color, trunc
from ..utils.checks import is_staff

log = logging.getLogger("osbot.devlog")

SECTIONS = [
    ("new", "✨", "Nouveautés"),
    ("improved", "⚡", "Améliorations"),
    ("fixed", "🐛", "Corrections"),
    ("balance", "⚖️", "Équilibrage"),
    ("removed", "🗑️", "Retraits"),
]
TEXT_BUDGET = 3700  # Discord limite à ~4000 caractères de texte par message en composants V2


def bullets(text: str) -> str:
    out = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(("###", "##")):
            out.append(f"**{line.lstrip('# ').strip()}**")
            continue
        out.append("• " + line.lstrip("-*•· ").strip())
    return "\n".join(out)


def build_devlog(post: DevlogPost, cfg: dict, icon: str | None = None, author: str | None = None,
                 ping_role: int | None = None) -> discord.ui.LayoutView:
    """Construit le message V2 d'un devlog (utilisé pour publier et pour l'aperçu)."""
    view = discord.ui.LayoutView(timeout=None)
    if ping_role:
        view.add_item(discord.ui.TextDisplay(f"<@&{ping_role}>"))
    c = discord.ui.Container(accent_colour=parse_color(cfg.get("color") or "#8F7CFF"))
    when = post.published_at or utcnow()
    meta = " • ".join(x for x in (f"**{post.game}**" if post.game else "", f"`{post.version}`" if post.version else "",
                                  f"<t:{int(when.replace(tzinfo=timezone.utc).timestamp())}:D>") if x)
    head = f"## 📝 {trunc(post.title or 'Nouveau devlog', 150)}"
    budget = TEXT_BUDGET - len(head) - len(meta)
    if icon:
        c.add_item(discord.ui.Section(head, meta, accessory=discord.ui.Thumbnail(icon)))
    else:
        c.add_item(discord.ui.TextDisplay(f"{head}\n{meta}"))
    if post.summary.strip():
        t = trunc(post.summary.strip(), min(1200, max(200, budget)))
        budget -= len(t)
        c.add_item(discord.ui.TextDisplay(t))
    parts = post.parts
    shown = 0
    for key, emoji, label in SECTIONS:
        body = bullets(parts.get(key, ""))
        if not body:
            continue
        if budget < 120:
            c.add_item(discord.ui.TextDisplay("-# … suite tronquée (message trop long)"))
            break
        body = trunc(body, min(1500, budget - len(label) - 10))
        budget -= len(body) + len(label) + 10
        c.add_item(discord.ui.Separator())
        c.add_item(discord.ui.TextDisplay(f"### {emoji} {label}\n{body}"))
        shown += 1
    if post.notes.strip() and budget > 80:
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.TextDisplay("\n".join("> " + l for l in trunc(post.notes.strip(), min(700, budget)).splitlines())))
    if post.image_url:
        c.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(post.image_url)))
    foot = cfg.get("footer") or ""
    if author and cfg.get("show_author", True):
        foot = f"Par {author}" + (f" • {foot}" if foot else "")
    if foot:
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.TextDisplay(f"-# {trunc(foot, 200)}"))
    view.add_item(c)
    return view


def effective_ping(post: DevlogPost, cfg: dict) -> int | None:
    """None = rôle par défaut, 0 = aucun ping."""
    if post.ping_role_id == 0:
        return None
    return post.ping_role_id or cfg.get("ping_role") or None


class QuickDevlog(discord.ui.Modal):
    def __init__(self, cog: "Devlog", game: str, version: str):
        super().__init__(title="Nouveau devlog", timeout=900)
        self.cog, self.game, self.version = cog, game, version
        self.t_title = discord.ui.TextInput(max_length=150, placeholder="Ex : Mise à jour d'hiver")
        self.t_new = discord.ui.TextInput(style=discord.TextStyle.paragraph, required=False, max_length=1000,
                                          placeholder="Une ligne par nouveauté")
        self.t_imp = discord.ui.TextInput(style=discord.TextStyle.paragraph, required=False, max_length=1000)
        self.t_fix = discord.ui.TextInput(style=discord.TextStyle.paragraph, required=False, max_length=1000)
        self.t_notes = discord.ui.TextInput(style=discord.TextStyle.paragraph, required=False, max_length=500)
        for label, comp in (("Titre", self.t_title), ("✨ Nouveautés (1 par ligne)", self.t_new),
                            ("⚡ Améliorations", self.t_imp), ("🐛 Corrections", self.t_fix), ("💬 Note de l'équipe", self.t_notes)):
            self.add_item(discord.ui.Label(text=label, component=comp))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        cfg = (await self.cog.bot.settings.get(interaction.guild_id))["devlog"]
        async with self.cog.bot.db.session() as s:
            post = DevlogPost(guild_id=interaction.guild_id, status="draft", title=str(self.t_title.value),
                              game=self.game or cfg.get("default_game", ""), version=self.version,
                              sections=json.dumps({"new": str(self.t_new.value), "improved": str(self.t_imp.value),
                                                   "fixed": str(self.t_fix.value)}, ensure_ascii=False),
                              notes=str(self.t_notes.value), author_id=interaction.user.id)
            s.add(post)
            await s.commit()
            await s.refresh(post)
        err = await self.cog.publish(post.id)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Devlog publié ! Tu peux le modifier depuis le panel web."))


class Devlog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    def icon_for(self, guild_id: int, game: str) -> str | None:
        roblox = self.bot.get_cog("Roblox")
        if not roblox or not game:
            return None
        for g in roblox.games.get(guild_id, []):
            if g["name"].lower() == game.lower():
                return g.get("icon")
        return None

    async def publish(self, post_id: int) -> str | None:
        """Publie (ou met à jour) un devlog. Retourne un message d'erreur, sinon None."""
        async with self.bot.db.session() as s:
            post = await s.get(DevlogPost, post_id)
            if not post:
                return "Devlog introuvable."
            guild = self.bot.get_guild(post.guild_id)
            if not guild:
                return "Serveur introuvable."
            cfg = (await self.bot.settings.get(guild.id))["devlog"]
            ch = guild.get_channel(post.channel_id or cfg.get("channel") or 0)
            if not isinstance(ch, (discord.TextChannel, discord.Thread)):
                return "Choisis un salon de publication (dans le devlog ou dans les réglages)."
            if not post.title.strip():
                return "Le devlog doit avoir un titre."
            author = guild.get_member(post.author_id)
            ping = effective_ping(post, cfg)
            editing = post.status == "published" and post.message_id
            if not editing:
                post.published_at = utcnow()
            view = build_devlog(post, cfg, self.icon_for(guild.id, post.game), author.display_name if author else None, ping)
            mentions = discord.AllowedMentions(roles=[discord.Object(ping)]) if ping else discord.AllowedMentions.none()
            try:
                if editing:
                    try:
                        old_ch = guild.get_channel(post.channel_id) or ch
                        await old_ch.get_partial_message(post.message_id).edit(view=view, allowed_mentions=mentions)
                        post.updated_at = utcnow()
                        await s.commit()
                        return None
                    except discord.NotFound:
                        pass  # le message a été supprimé : on en republie un
                msg = await ch.send(view=view, allowed_mentions=mentions)
            except discord.Forbidden:
                return f"Je n'ai pas le droit d'écrire dans #{ch.name}."
            except discord.HTTPException as e:
                return f"Discord a refusé l'envoi : {e.text}"
            post.status, post.message_id, post.channel_id = "published", msg.id, ch.id
            post.published_at = post.published_at or utcnow()
            post.updated_at = utcnow()
            await s.commit()
        if cfg.get("thread") and isinstance(ch, discord.TextChannel):
            try:
                await msg.create_thread(name=trunc(post.title, 90), auto_archive_duration=4320)
            except discord.HTTPException:
                pass
        return None

    async def delete_message(self, post: DevlogPost) -> None:
        guild = self.bot.get_guild(post.guild_id)
        ch = guild.get_channel(post.channel_id or 0) if guild else None
        if ch and post.message_id:
            try:
                await ch.get_partial_message(post.message_id).delete()
            except discord.HTTPException:
                pass

    @tasks.loop(seconds=30)
    async def loop(self):
        async with self.bot.db.session() as s:
            due = (await s.scalars(select(DevlogPost.id).where(DevlogPost.status == "scheduled",
                                                              DevlogPost.publish_at <= utcnow()))).all()
        for pid in due:
            err = await self.publish(pid)
            if err:
                log.warning("Devlog programmé #%s non publié : %s", pid, err)
                async with self.bot.db.session() as s:
                    p = await s.get(DevlogPost, pid)
                    if p:
                        p.status, p.notes = "draft", (p.notes + f"\n[Publication programmée échouée : {err}]").strip()
                        await s.commit()

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------ commandes
    @app_commands.command(name="devlog", description="Écris et publie un devlog / patch note")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(jeu="Nom du jeu concerné", version="Numéro de version (ex : 1.4.2)")
    async def devlog(self, interaction: discord.Interaction, jeu: str = "", version: str = ""):
        if not is_staff(interaction.user, await self.bot.settings.get(interaction.guild_id)):
            return await ui.reply(interaction, ui.err("Réservé à l'équipe."))
        await interaction.response.send_modal(QuickDevlog(self, jeu[:100], version[:40]))

    @devlog.autocomplete("jeu")
    async def _games(self, interaction: discord.Interaction, current: str):
        roblox = self.bot.get_cog("Roblox")
        names = [g["name"] for g in (roblox.games.get(interaction.guild_id, []) if roblox else [])]
        return [app_commands.Choice(name=n[:100], value=n[:100]) for n in names if current.lower() in n.lower()][:25]


async def setup(bot):
    await bot.add_cog(Devlog(bot))
