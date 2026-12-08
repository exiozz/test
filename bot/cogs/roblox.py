"""Statistiques de tes jeux Roblox en direct + détection des mises à jour."""
from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import ui
from ..db import DevlogPost
from ..utils.helpers import parse_color, trunc

log = logging.getLogger("osbot.roblox")

GAMES_API = "https://games.roblox.com/v1/games"
VOTES_API = "https://games.roblox.com/v1/games/votes"
ICONS_API = "https://thumbnails.roblox.com/v1/games/icons"
PLACE_API = "https://apis.roblox.com/universes/v1/places/{}/universe"
_NUM = re.compile(r"\d{5,}")


def fmt_n(n: int | None) -> str:
    return f"{int(n or 0):,}".replace(",", " ")


def parse_ref(line: str) -> tuple[str, str] | None:
    """'https://www.roblox.com/games/123/Nom' -> ('place','123') ; '456' -> ('any','456')."""
    line = (line or "").strip()
    if not line:
        return None
    m = re.search(r"roblox\.com/(?:[a-z\-]+/)?games/(\d+)", line)
    if m:
        return "place", m.group(1)
    m = _NUM.search(line)
    return ("any", m.group(0)) if m else None


def iso_to_dt(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None)
    except ValueError:
        return None


class Roblox(commands.Cog):
    """Carte live des jeux, alertes de mise à jour et brouillons de devlog automatiques."""

    def __init__(self, bot):
        self.bot = bot
        self.http: aiohttp.ClientSession | None = None
        self.universes: dict[str, int | None] = {}     # référence saisie -> universe id
        self.games: dict[int, list[dict]] = {}          # guild -> jeux (dernier relevé)
        self.last_run: dict[int, float] = {}
        self.loop.start()

    async def cog_load(self):
        self.http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15), headers={"User-Agent": "OsBot/1.0"})

    async def cog_unload(self):
        self.loop.cancel()
        if self.http:
            await self.http.close()

    # ------------------------------------------------------------ API Roblox
    async def _json(self, url: str, **params):
        try:
            async with self.http.get(url, params=params or None) as r:
                if r.status != 200:
                    log.warning("Roblox %s -> HTTP %s", url, r.status)
                    return None
                return await r.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as e:
            log.warning("Roblox %s injoignable : %s", url, e)
            return None

    async def resolve(self, line: str) -> int | None:
        """Transforme un lien / ID de jeu en universe id."""
        ref = parse_ref(line)
        if not ref:
            return None
        key = f"{ref[0]}:{ref[1]}"
        if key in self.universes and self.universes[key]:
            return self.universes[key]
        uid = None
        if ref[0] == "any":
            d = await self._json(GAMES_API, universeIds=ref[1])
            if d and d.get("data"):
                uid = int(ref[1])
        if uid is None:
            d = await self._json(PLACE_API.format(ref[1]))
            if d and d.get("universeId"):
                uid = int(d["universeId"])
        self.universes[key] = uid
        return uid

    async def fetch(self, lines: list[str]) -> list[dict]:
        ids: list[int] = []
        for ln in lines[:5]:
            u = await self.resolve(ln)
            if u and u not in ids:
                ids.append(u)
        if not ids:
            return []
        q = ",".join(map(str, ids))
        info = await self._json(GAMES_API, universeIds=q)
        if not info:
            return []
        votes = await self._json(VOTES_API, universeIds=q) or {}
        icons = await self._json(ICONS_API, universeIds=q, size="256x256", format="Png", isCircular="false") or {}
        vmap = {v["id"]: v for v in votes.get("data", [])}
        imap = {i["targetId"]: i.get("imageUrl") for i in icons.get("data", [])}
        out = []
        for g in info.get("data", []):
            v = vmap.get(g["id"], {})
            up, down = v.get("upVotes", 0), v.get("downVotes", 0)
            out.append({
                "universe": g["id"], "place": g.get("rootPlaceId"), "name": g.get("name", "?"),
                "playing": g.get("playing", 0), "visits": g.get("visits", 0), "favorites": g.get("favoritedCount", 0),
                "max_players": g.get("maxPlayers"), "updated": g.get("updated"), "created": g.get("created"),
                "likes": round(up * 100 / (up + down)) if (up + down) else None, "votes": up + down,
                "icon": imap.get(g["id"]),
                "url": f"https://www.roblox.com/games/{g.get('rootPlaceId')}",
            })
        order = {u: i for i, u in enumerate(ids)}
        out.sort(key=lambda g: order.get(g["universe"], 99))
        return out

    def total_playing(self, guild_id: int) -> int:
        return sum(g["playing"] for g in self.games.get(guild_id, []))

    # ------------------------------------------------------------ carte
    def board_view(self, games: list[dict], cfg: dict) -> discord.ui.LayoutView:
        view = discord.ui.LayoutView(timeout=None)
        c = discord.ui.Container(accent_colour=parse_color(cfg["color"]))
        total = sum(g["playing"] for g in games)
        c.add_item(discord.ui.TextDisplay(f"## 🎮 Nos jeux en direct\n**{fmt_n(total)}** joueur(s) connecté(s) en ce moment"))
        for g in games:
            c.add_item(discord.ui.Separator())
            likes = f"👍 **{g['likes']}%**" if g["likes"] is not None else "👍 —"
            upd = f"<t:{int(iso_to_dt(g['updated']).replace(tzinfo=timezone.utc).timestamp())}:R>" if iso_to_dt(g["updated"]) else "—"
            text = (f"### [{trunc(g['name'], 80)}]({g['url']})\n"
                    f"👥 **{fmt_n(g['playing'])}** en jeu • {likes} • ⭐ {fmt_n(g['favorites'])}\n"
                    f"👁️ {fmt_n(g['visits'])} visites • 🛠️ Mis à jour {upd}")
            if g.get("peak"):
                text += f"\n🏆 Record : **{fmt_n(g['peak'])}** joueurs"
            if g.get("icon"):
                c.add_item(discord.ui.Section(text, accessory=discord.ui.Thumbnail(g["icon"])))
            else:
                c.add_item(discord.ui.TextDisplay(text))
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.ActionRow(*[ui.link_button(trunc(f"{cfg['button_label']} {g['name']}", 78), g["url"], "▶️") for g in games[:5]]))
        c.add_item(discord.ui.TextDisplay(f"-# Mis à jour <t:{int(time.time())}:R> • données publiques Roblox"))
        view.add_item(c)
        return view

    async def refresh_guild(self, guild: discord.Guild, force: bool = False) -> str | None:
        """Relève les stats, met à jour la carte et détecte les mises à jour. Retourne un message d'erreur éventuel."""
        data = await self.bot.settings.get(guild.id)
        cfg = data["roblox"]
        if not cfg["games"]:
            return "Ajoute au moins un jeu dans le panel (Roblox → Jeux)."
        games = await self.fetch(cfg["games"])
        if not games:
            return "Impossible de lire les jeux (lien invalide ou Roblox injoignable)."
        state = cfg.setdefault("state", {})
        dirty = False
        for g in games:
            st = state.setdefault(str(g["universe"]), {})
            if g["playing"] > st.get("peak", 0):
                st["peak"], dirty = g["playing"], True
            g["peak"] = st.get("peak", 0)
            prev = st.get("updated")
            if prev and g["updated"] and prev != g["updated"]:
                await self.on_update(guild, cfg, g)
            if g["updated"] and prev != g["updated"]:
                st["updated"], dirty = g["updated"], True
        self.games[guild.id] = games
        if dirty:
            await self.bot.settings.save(guild.id, data)
        ch = guild.get_channel(cfg["channel"] or 0)
        if cfg["enabled"] and isinstance(ch, discord.TextChannel):
            view = self.board_view(games, cfg)
            msg_id = cfg.get("message_id")
            try:
                if msg_id:
                    try:
                        await ch.get_partial_message(msg_id).edit(view=view)
                    except discord.NotFound:
                        msg_id = None
                if not msg_id:
                    msg = await ch.send(view=view)
                    cfg["message_id"] = msg.id
                    await self.bot.settings.save(guild.id, data)
            except discord.HTTPException as e:
                return f"Discord a refusé : {e.text}"
        return None

    async def on_update(self, guild: discord.Guild, cfg: dict, g: dict) -> None:
        """Une mise à jour du jeu a été publiée sur Roblox."""
        log.info("Mise à jour détectée : %s (%s)", g["name"], guild.name)
        if cfg["auto_draft"]:
            try:
                async with self.bot.db.session() as s:
                    s.add(DevlogPost(guild_id=guild.id, status="draft", game=g["name"][:100],
                                     title=f"Mise à jour de {g['name']}"[:150],
                                     summary="Une nouvelle version vient d'arriver sur Roblox ! (brouillon créé automatiquement)",
                                     author_id=self.bot.user.id))
                    await s.commit()
            except Exception:
                log.exception("Brouillon de devlog automatique impossible")
        if not cfg["alert_updates"]:
            return
        ch = guild.get_channel(cfg["alert_channel"] or 0)
        if not isinstance(ch, discord.abc.Messageable):
            return
        lines = [f"**{g['name']}** vient de recevoir une mise à jour sur Roblox.",
                 f"👥 {fmt_n(g['playing'])} joueur(s) en ce moment."]
        if cfg["auto_draft"]:
            lines.append("📝 Un brouillon de devlog a été créé dans le panel.")
        view = ui.card("🛠️ Mise à jour détectée", *lines, color=ui.BRAND, thumbnail=g.get("icon"),
                       buttons=[ui.link_button("Jouer", g["url"], "▶️")])
        if cfg["alert_role"]:
            view.add_item(discord.ui.TextDisplay(f"<@&{cfg['alert_role']}>"))
        try:
            await ch.send(view=view, allowed_mentions=discord.AllowedMentions(roles=[discord.Object(cfg["alert_role"])]) if cfg["alert_role"] else discord.AllowedMentions.none())
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------ boucle
    @tasks.loop(seconds=60)
    async def loop(self):
        now = time.time()
        for guild in list(self.bot.guilds):
            try:
                cfg = (await self.bot.settings.get(guild.id))["roblox"]
                if not cfg["games"] or not (cfg["enabled"] or cfg["alert_updates"] or cfg["auto_draft"]):
                    continue
                if now - self.last_run.get(guild.id, 0) < max(2, cfg["interval"]) * 60:
                    continue
                self.last_run[guild.id] = now
                await self.refresh_guild(guild)
            except Exception:
                log.exception("Rafraîchissement Roblox (%s)", guild.id)

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------ commandes
    @app_commands.command(name="jeux", description="Affiche les stats en direct de nos jeux Roblox")
    @app_commands.guild_only()
    async def jeux(self, interaction: discord.Interaction):
        await interaction.response.defer()
        cfg = (await self.bot.settings.get(interaction.guild_id))["roblox"]
        games = await self.fetch(cfg["games"]) if cfg["games"] else []
        if not games:
            return await ui.reply(interaction, ui.warn("Aucun jeu configuré. Un admin peut en ajouter dans le panel (Roblox)."), ephemeral=True)
        state = cfg.get("state", {})
        for g in games:
            g["peak"] = state.get(str(g["universe"]), {}).get("peak", 0)
        await interaction.followup.send(view=self.board_view(games, cfg))

    @app_commands.command(name="jeux-panneau", description="Publie la carte des jeux en direct dans ce salon (mise à jour automatique)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def jeux_panneau(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        data = await self.bot.settings.get(interaction.guild_id)
        cfg = data["roblox"]
        if not cfg["games"]:
            return await ui.reply(interaction, ui.warn("Ajoute d'abord des jeux dans le panel (menu Roblox)."))
        cfg.update(enabled=True, channel=interaction.channel_id, message_id=None)
        await self.bot.settings.save(interaction.guild_id, data)
        err = await self.refresh_guild(interaction.guild)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Carte publiée. Elle se mettra à jour toute seule."))


async def setup(bot):
    await bot.add_cog(Roblox(bot))
