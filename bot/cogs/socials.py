"""Notifications YouTube / Twitch / TikTok (via flux RSS) dans un salon Discord."""
from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
import socket
import time
from urllib.parse import quote, urlparse

import aiohttp
import discord
from defusedxml import ElementTree as ET
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import delete, select

from .. import config, ui
from ..db import SocialFeed
from ..utils.helpers import trunc

log = logging.getLogger("osbot.socials")
KINDS = {"youtube": "YouTube", "twitch": "Twitch", "rss": "TikTok / flux RSS"}
ICONS = {"youtube": "🎬", "twitch": "🟣", "rss": "🎵"}
UA = {"User-Agent": "Mozilla/5.0 (compatible; OsBot/1.0)", "Accept-Language": "fr,en;q=0.8"}


async def is_public_url(url: str) -> bool:
    """Refuse les adresses locales / privées (protection contre le SSRF)."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(p.hostname, p.port or 443, type=socket.SOCK_STREAM)
    except OSError:
        return False
    return bool(infos) and all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


def _txt(el, *names) -> str:
    for n in names:
        for child in el:
            if child.tag.split("}")[-1] == n:
                return (child.text or "").strip() if child.text else child.attrib.get("href", "")
    return ""


def parse_feed(xml: bytes) -> list[dict]:
    """Lit un flux Atom (YouTube) ou RSS 2.0 (RSSHub) -> [{id,title,url,author,thumb}], du plus récent au plus ancien."""
    root = ET.fromstring(xml)
    out = []
    tag = root.tag.split("}")[-1]
    entries = root.findall("{*}entry") if tag == "feed" else root.findall("./channel/item")
    for e in entries:
        link = ""
        for child in e:
            if child.tag.split("}")[-1] == "link":
                link = child.attrib.get("href") or (child.text or "").strip()
                if link:
                    break
        vid = _txt(e, "videoId")
        uid = vid or _txt(e, "id", "guid") or link
        thumb = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else ""
        if not thumb:
            for el in e.iter():
                if el.tag.split("}")[-1] in ("thumbnail", "content", "enclosure") and el.attrib.get("url", "").startswith("http") \
                        and any(x in el.attrib.get("url", "").lower() for x in (".jpg", ".jpeg", ".png", ".webp")):
                    thumb = el.attrib["url"]
                    break
        out.append({"id": uid, "title": _txt(e, "title"), "url": link, "thumb": thumb, "author": ""})
    if tag == "feed":
        a = root.find("{*}author/{*}name")
        for o in out:
            o["author"] = (a.text or "").strip() if a is not None and a.text else ""
    return [o for o in out if o["id"]]


class Socials(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.http: aiohttp.ClientSession | None = None
        self.twitch_token: tuple[str, float] | None = None
        self.last_run: dict[int, float] = {}
        self.loop.start()

    async def cog_load(self):
        self.http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20), headers=UA)

    async def cog_unload(self):
        self.loop.cancel()
        if self.http:
            await self.http.close()

    # ------------------------------------------------------------ ajout / résolution
    async def resolve_youtube(self, ref: str) -> tuple[str, str] | None:
        """Lien de chaîne, @handle ou ID UC... -> (channel_id, nom)."""
        ref = ref.strip()
        m = re.search(r"(UC[\w-]{22})", ref)
        cid = m.group(1) if m else None
        if not cid:
            url = ref if ref.startswith("http") else f"https://www.youtube.com/{ref if ref.startswith('@') else '@' + ref}"
            if "youtube.com" not in urlparse(url).netloc:
                return None
            try:
                async with self.http.get(url, cookies={"CONSENT": "YES+1", "SOCS": "CAI"}) as r:
                    html = await r.text()
            except (aiohttp.ClientError, TimeoutError):
                return None
            m = re.search(r'"channelId":"(UC[\w-]{22})"', html) or re.search(r'channel/(UC[\w-]{22})', html)
            cid = m.group(1) if m else None
        if not cid:
            return None
        items = await self.fetch_feed(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", with_author=True)
        if items is None:
            return None
        return cid, (items[0]["author"] if items else cid)

    async def fetch_feed(self, url: str, with_author: bool = False) -> list[dict] | None:
        try:
            async with self.http.get(url) as r:
                if r.status != 200:
                    return None
                body = await r.read()
            return parse_feed(body[:2_000_000])
        except (aiohttp.ClientError, TimeoutError, ET.ParseError, ValueError) as e:
            log.warning("Flux %s illisible : %s", url, e)
            return None

    def rss_url(self, ref: str) -> str:
        ref = ref.strip()
        if ref.startswith("http"):
            return ref
        user = ref.removeprefix("tiktok:").lstrip("@")
        return f"{config.RSSHUB_URL}/tiktok/user/{quote(user)}"

    async def twitch_headers(self) -> dict | None:
        if not config.TWITCH_CLIENT_ID or not config.TWITCH_CLIENT_SECRET:
            return None
        if not self.twitch_token or self.twitch_token[1] < time.time() + 60:
            try:
                async with self.http.post("https://id.twitch.tv/oauth2/token", data={
                        "client_id": config.TWITCH_CLIENT_ID, "client_secret": config.TWITCH_CLIENT_SECRET,
                        "grant_type": "client_credentials"}) as r:
                    d = await r.json()
                self.twitch_token = (d["access_token"], time.time() + int(d.get("expires_in", 3600)))
            except (aiohttp.ClientError, KeyError, ValueError, TimeoutError):
                self.twitch_token = None
                return None
        return {"Authorization": f"Bearer {self.twitch_token[0]}", "Client-Id": config.TWITCH_CLIENT_ID}

    async def add_feed(self, guild_id: int, kind: str, ref: str, channel_id: int, role_id: int | None = None,
                       template: str = "") -> tuple[SocialFeed | None, str | None]:
        ref = ref.strip()
        label, last_id = ref, ""
        if kind == "youtube":
            res = await self.resolve_youtube(ref)
            if not res:
                return None, "Chaîne YouTube introuvable. Colle le lien de la chaîne ou son @pseudo."
            ref, label = res
            items = await self.fetch_feed(f"https://www.youtube.com/feeds/videos.xml?channel_id={ref}") or []
            last_id = items[0]["id"] if items else ""
        elif kind == "twitch":
            h = await self.twitch_headers()
            if not h:
                return None, "Twitch n'est pas configuré : ajoute TWITCH_CLIENT_ID et TWITCH_CLIENT_SECRET dans le .env."
            login = ref.rstrip("/").split("/")[-1].lstrip("@").lower()
            async with self.http.get("https://api.twitch.tv/helix/users", params={"login": login}, headers=h) as r:
                d = await r.json()
            if not d.get("data"):
                return None, "Chaîne Twitch introuvable."
            ref, label = login, d["data"][0]["display_name"]
        elif kind == "rss":
            url = self.rss_url(ref)
            if not await is_public_url(url):
                return None, "Adresse refusée (elle doit être publique, en http/https)."
            items = await self.fetch_feed(url)
            if items is None:
                return None, ("Flux illisible. Pour TikTok, il faut un flux RSSHub qui fonctionne "
                              "(RSSHUB_URL dans le .env) ; sinon colle directement l'URL d'un flux RSS.")
            ref, last_id = url, items[0]["id"] if items else ""
            label = ref.split("/tiktok/user/")[-1] if "/tiktok/user/" in ref else urlparse(ref).netloc
        else:
            return None, "Type inconnu."
        async with self.bot.db.session() as s:
            feed = SocialFeed(guild_id=guild_id, kind=kind, ref=ref[:300], label=label[:100], channel_id=channel_id,
                              ping_role_id=role_id, template=template[:400], last_id=last_id[:300])
            s.add(feed)
            await s.commit()
            await s.refresh(feed)
        return feed, None

    # ------------------------------------------------------------ envoi
    async def notify(self, feed: SocialFeed, *, title: str, url: str, thumb: str = "", extra: str = "", live: bool = False) -> None:
        guild = self.bot.get_guild(feed.guild_id)
        ch = guild.get_channel(feed.channel_id) if guild else None
        if not isinstance(ch, discord.abc.Messageable):
            return
        name = feed.label or feed.ref
        default = {"youtube": "**{name}** vient de publier une vidéo !", "twitch": "**{name}** est en live !",
                   "rss": "**{name}** vient de publier un nouveau contenu !"}[feed.kind]
        text = (feed.template or default).replace("{name}", name).replace("{title}", title).replace("{url}", url)
        head = ("🔴 " if live else ICONS[feed.kind] + " ") + (KINDS[feed.kind] if not live else "En direct")
        lines = [text, f"**{trunc(title, 200)}**" if title else "", extra]
        view = ui.card(head, *lines, color={"youtube": 0xFF0033, "twitch": 0x9146FF, "rss": 0x25F4EE}[feed.kind],
                       image=thumb or None, buttons=[ui.link_button("Regarder" if feed.kind != "rss" else "Voir", url, "▶️")])
        mentions = discord.AllowedMentions.none()
        if feed.ping_role_id:
            view.add_item(discord.ui.TextDisplay(f"<@&{feed.ping_role_id}>"))
            mentions = discord.AllowedMentions(roles=[discord.Object(feed.ping_role_id)])
        try:
            await ch.send(view=view, allowed_mentions=mentions)
        except discord.HTTPException as e:
            log.warning("Notification %s impossible : %s", feed.id, e)

    # ------------------------------------------------------------ vérifications
    async def check_feed_items(self, feed: SocialFeed, items: list[dict]) -> None:
        if not items:
            return
        if not feed.last_id:
            feed.last_id = items[0]["id"][:300]
            return
        new = []
        for it in items:
            if it["id"] == feed.last_id:
                break
            new.append(it)
        else:
            new = new[:1]  # ancienne référence disparue : on ne notifie que le plus récent
        feed.last_id = items[0]["id"][:300]
        for it in reversed(new[:3]):
            await self.notify(feed, title=it["title"], url=it["url"], thumb=it["thumb"])

    async def check_twitch(self, feeds: list[SocialFeed]) -> None:
        h = await self.twitch_headers()
        if not h:
            return
        for i in range(0, len(feeds), 100):
            chunk = feeds[i:i + 100]
            params = [("user_login", f.ref) for f in chunk]
            try:
                async with self.http.get("https://api.twitch.tv/helix/streams", params=params, headers=h) as r:
                    if r.status != 200:
                        continue
                    d = await r.json()
            except (aiohttp.ClientError, TimeoutError, ValueError):
                continue
            live = {s["user_login"].lower(): s for s in d.get("data", []) if s.get("type") == "live"}
            for f in chunk:
                s = live.get(f.ref.lower())
                if s and not f.live:
                    f.live, f.last_id = True, s["id"]
                    thumb = s["thumbnail_url"].replace("{width}", "640").replace("{height}", "360") + f"?t={int(time.time())}"
                    await self.notify(f, title=s["title"], url=f"https://twitch.tv/{f.ref}", thumb=thumb, live=True,
                                      extra=f"🎮 {s.get('game_name') or '—'} • 👥 {s.get('viewer_count', 0)} spectateurs")
                elif not s and f.live:
                    f.live = False

    @tasks.loop(minutes=2)
    async def loop(self):
        now = time.time()
        async with self.bot.db.session() as s:
            feeds = (await s.scalars(select(SocialFeed))).all()
            by_guild: dict[int, list[SocialFeed]] = {}
            for f in feeds:
                by_guild.setdefault(f.guild_id, []).append(f)
            for gid, glist in by_guild.items():
                cfg = (await self.bot.settings.get(gid))["socials"]
                if not cfg["enabled"] or now - self.last_run.get(gid, 0) < max(3, cfg["interval"]) * 60:
                    continue
                self.last_run[gid] = now
                try:
                    for f in glist:
                        if f.kind == "youtube":
                            await self.check_feed_items(f, await self.fetch_feed(f"https://www.youtube.com/feeds/videos.xml?channel_id={f.ref}") or [])
                        elif f.kind == "rss":
                            if await is_public_url(f.ref):
                                await self.check_feed_items(f, await self.fetch_feed(f.ref) or [])
                    await self.check_twitch([f for f in glist if f.kind == "twitch"])
                except Exception:
                    log.exception("Notifications réseaux (%s)", gid)
            await s.commit()

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------ commandes
    notif = app_commands.Group(name="notif", description="Notifications YouTube / Twitch / TikTok", guild_only=True,
                               default_permissions=discord.Permissions(manage_guild=True))

    @notif.command(name="ajouter", description="Suit une chaîne et annonce ses nouveautés")
    @app_commands.describe(reseau="Plateforme", lien="Lien / @pseudo (TikTok : @pseudo ou URL de flux RSS)", salon="Où annoncer",
                           role="Rôle à mentionner (optionnel)")
    @app_commands.choices(reseau=[app_commands.Choice(name=v, value=k) for k, v in KINDS.items()])
    async def notif_add(self, interaction: discord.Interaction, reseau: str, lien: str, salon: discord.TextChannel,
                        role: discord.Role | None = None):
        await interaction.response.defer(ephemeral=True)
        feed, err = await self.add_feed(interaction.guild_id, reseau, lien, salon.id, role.id if role else None)
        if err:
            return await ui.reply(interaction, ui.err(err))
        data = await self.bot.settings.get(interaction.guild_id)
        if not data["socials"]["enabled"]:
            data["socials"]["enabled"] = True
            await self.bot.settings.save(interaction.guild_id, data)
        await ui.reply(interaction, ui.ok(f"**{feed.label}** ({KINDS[reseau]}) sera annoncé dans {salon.mention}. "
                                          "Seules les prochaines publications seront annoncées."))

    @notif.command(name="liste", description="Liste les chaînes suivies")
    async def notif_list(self, interaction: discord.Interaction):
        async with self.bot.db.session() as s:
            feeds = (await s.scalars(select(SocialFeed).where(SocialFeed.guild_id == interaction.guild_id))).all()
        if not feeds:
            return await ui.reply(interaction, ui.warn("Aucune chaîne suivie. Utilise `/notif ajouter`."))
        await ui.reply(interaction, ui.card("Chaînes suivies", *[
            f"`#{f.id}` {ICONS[f.kind]} **{f.label}** → <#{f.channel_id}>" for f in feeds]))

    @notif.command(name="retirer", description="Arrête de suivre une chaîne (numéro donné par /notif liste)")
    async def notif_remove(self, interaction: discord.Interaction, numero: int):
        async with self.bot.db.session() as s:
            res = await s.execute(delete(SocialFeed).where(SocialFeed.id == numero, SocialFeed.guild_id == interaction.guild_id))
            await s.commit()
        await ui.reply(interaction, ui.ok("Chaîne retirée.") if res.rowcount else ui.err("Numéro introuvable."))


async def setup(bot):
    await bot.add_cog(Socials(bot))
