"""Anti-arnaque : faux cadeaux (MrBeast, Nitro, Robux...), domaines imités et images d'arnaque connues."""
from __future__ import annotations

import difflib
import io
import logging
import re
import unicodedata
from datetime import timedelta
from urllib.parse import urlparse

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import delete, select

from .. import ui
from ..db import ScamImage
from ..utils.helpers import trunc

log = logging.getLogger("osbot.antiscam")

URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.I)
MAX_IMG = 8 * 1024 * 1024

# Marque -> domaines officiels (tout le reste qui contient le nom de la marque est suspect)
BRANDS = {
    "discord": {"discord.com", "discord.gg", "discordapp.com", "discordapp.net", "discord.gift", "discord.media",
                "discord.new", "discord.design", "discord.dev", "discordstatus.com", "discord.co"},
    "steam": {"steampowered.com", "steamcommunity.com", "steamstatic.com", "steam.com"},
    "roblox": {"roblox.com", "rbxcdn.com", "roblox.org", "robloxlabs.com"},
    "mrbeast": {"mrbeast.com", "shopmrbeast.com", "beastphilanthropy.org", "beastgames.com", "feastables.com", "beastburger.com"},
    "nitro": {"discord.com", "discord.gift"},
    "epicgames": {"epicgames.com", "fortnite.com", "unrealengine.com"},
    "twitch": {"twitch.tv", "twitchcdn.net", "twitch.com"},
}
# Noms de domaines (sans extension) à surveiller pour les fautes de frappe volontaires (discorcl, rob1ox...)
TYPO_LABELS = ["discord", "discordapp", "roblox", "steampowered", "steamcommunity", "mrbeast", "feastables", "epicgames"]
OFFICIAL_ALL = set().union(*BRANDS.values())

# Motifs qui suffisent à eux seuls (un seul coup = alerte)
STRONG = [
    (r"\b(free|gratuit\w*|gratis)\s+(discord\s+)?nitro\b|\bnitro\s+(free|gratuit\w*|gift\s+from)\b", "Faux Nitro gratuit"),
    (r"\b(free|gratuit\w*)\s+robux\b|\brobux\s+(free|gratuit\w*)\b|\bget\s+(free\s+)?robux\b", "Faux Robux gratuits"),
    (r"\bmr\.?\s?beast\b.{0,80}\b(give\s?away|gift|cadeau|offre|offering|gratuit|free|claim|r[eé]clam|winner|gagn)",
     "Faux cadeau MrBeast"),
    (r"\b(give\s?away|gift|cadeau|gratuit|free|claim|r[eé]clam|winner|gagn)\w*.{0,80}\bmr\.?\s?beast\b", "Faux cadeau MrBeast"),
    (r"\b(double|triple|multiply)\s+your\s+(btc|bitcoin|eth|crypto|money)\b", "Arnaque crypto"),
    (r"\b(crypto\s+)?air\s?drop\b.{0,60}\b(claim|connect\s+wallet|wallet)\b", "Faux airdrop crypto"),
    (r"\bsteam\s+(gift|cadeau)\b.{0,60}\b(free|gratuit|claim|r[eé]clam)", "Fausse carte Steam"),
    (r"\bi\s+(just\s+)?(got|received)\s+(a\s+)?(free\s+)?(gift|nitro)\b.{0,40}\b(here|link|check)\b", "Faux cadeau Discord"),
    (r"\b(hacked|piraté|compromised)\b.{0,60}\bdm\s+me\b", "Compte piraté"),
]
# Mots « appâts » : plusieurs d'entre eux + un lien = arnaque probable
BAIT = ["giveaway", "give away", "cadeau", "gratuit", "free", "claim", "reclame", "winner", "gagnant", "gagne", "robux",
        "nitro", "iphone", "$1000", "$10000", "1000$", "10000$", "limited time", "temps limite", "first 100", "100 premiers",
        "mrbeast", "mr beast", "100% real", "verified", "verifie", "click here", "clique ici", "airdrop", "wallet"]


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[​-‏⁠﻿]", "", t).lower()
    t = t.translate(str.maketrans("0134$@", "oleasa"))  # l33t basique (0->o, 1->l, 3->e, 4->a, $->s, @->a)
    return re.sub(r"\s+", " ", t)


def registrable(host: str) -> str:
    parts = host.lower().strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "org", "net", "gov") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def domains_in(text: str) -> list[str]:
    out = []
    for u in URL_RE.findall(text or ""):
        u = u if u.startswith("http") else "https://" + u
        host = (urlparse(u).hostname or "").lower()
        if host:
            out.append(host)
    return out


def check_text(text: str, cfg: dict) -> tuple[str | None, int]:
    """Retourne (raison, score). Raison None = rien de suspect."""
    n = norm(text)
    hosts = domains_in(text)
    if cfg.get("lookalikes", True):
        extra = {d.lower() for d in cfg.get("extra_domains", [])}
        for h in hosts:
            reg = registrable(h)
            if h.startswith("xn--") or ".xn--" in h:
                return f"Domaine déguisé ({reg})", 3
            if reg in extra:
                return f"Domaine interdit ({reg})", 3
            raw = reg.split(".")[0]
            main = norm(raw) if reg not in OFFICIAL_ALL and raw not in TYPO_LABELS else ""
            if main and (main in TYPO_LABELS or any(0.8 <= difflib.SequenceMatcher(None, main, t).ratio() < 1 for t in TYPO_LABELS)):
                return f"Faute de frappe volontaire dans le domaine ({reg})", 3
            flat = re.sub(r"[^a-z0-9]", "", h)
            for brand, official in BRANDS.items():
                if brand in flat and reg not in official and not any(reg.endswith("." + o) for o in official):
                    return f"Faux site « {brand} » ({reg})", 3
    if cfg.get("keywords", True):
        for pat, label in STRONG:
            if re.search(pat, n, re.S):
                return label, 3
        for w in cfg.get("extra_words", []):
            if w and w.lower() in n:
                return f"Mot interdit « {w} »", 3
        score = sum(1 for w in BAIT if w in n)
        if hosts and score >= 3:
            return "Message d'arnaque probable (cadeau gratuit + lien)", score
        if "@everyone" in text and score >= 2:
            return "Arnaque avec mention de masse", score
    return None, 0


# ---------------------------------------------------------------- empreintes d'images
def dhash_bytes(data: bytes) -> str | None:
    """Empreinte perceptuelle 128 bits (dHash) : résiste aux recompressions, redimensionnements et petits changements."""
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            im.seek(0)
            g = im.convert("L").resize((17, 8), Image.LANCZOS)
            px = list(g.getdata())
    except Exception:
        return None
    bits = 0
    for row in range(8):
        for col in range(16):
            bits = (bits << 1) | (1 if px[row * 17 + col] > px[row * 17 + col + 1] else 0)
    return f"{bits:032x}"


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


class AntiScam(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.hashes: dict[int, list[tuple[int, str, str]]] = {}  # guild -> [(id, hash, label)]
        self.menu = app_commands.ContextMenu(name="Ajouter aux images arnaques", callback=self.add_from_message)
        self.menu.default_permissions = discord.Permissions(manage_messages=True)
        self.menu.guild_only = True

    async def cog_load(self):
        self.bot.tree.add_command(self.menu)

    async def cog_unload(self):
        self.bot.tree.remove_command(self.menu.name, type=self.menu.type)

    async def load(self, guild_id: int) -> list[tuple[int, str, str]]:
        if guild_id not in self.hashes:
            async with self.bot.db.session() as s:
                rows = (await s.scalars(select(ScamImage).where(ScamImage.guild_id == guild_id))).all()
            self.hashes[guild_id] = [(r.id, r.phash, r.label) for r in rows]
        return self.hashes[guild_id]

    async def match_image(self, guild_id: int, h: str, distance: int) -> tuple[int, int, str] | None:
        best = None
        for rid, ph, label in await self.load(guild_id):
            d = hamming(h, ph)
            if d <= distance and (best is None or d < best[1]):
                best = (rid, d, label)
        return best

    # ------------------------------------------------------------ détection
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or not isinstance(message.author, discord.Member):
            return
        sec = (await self.bot.settings.get(message.guild.id))["security"]
        cfg = sec["antiscam"]
        if not cfg["enabled"] or message.author.id == message.guild.owner_id:
            return
        if set(sec.get("whitelist_roles") or []) & {r.id for r in message.author.roles}:
            return
        reason, score = check_text(message.content, cfg)
        proof = None
        if not reason and cfg["images"] and message.attachments:
            reason, proof = await self.check_images(message, cfg)
        if reason:
            await self.act(message, cfg, reason, proof)

    async def check_images(self, message: discord.Message, cfg: dict) -> tuple[str | None, str | None]:
        if not await self.load(message.guild.id):
            return None, None
        for a in message.attachments[:4]:
            if not (a.content_type or "").startswith("image/") or a.size > MAX_IMG:
                continue
            try:
                h = dhash_bytes(await a.read())
            except discord.HTTPException:
                continue
            if not h:
                continue
            m = await self.match_image(message.guild.id, h, cfg["distance"])
            if m:
                return f"Image d'arnaque connue ({m[2] or '#' + str(m[0])})", a.url
        return None, None

    async def act(self, message: discord.Message, cfg: dict, reason: str, proof: str | None) -> None:
        guild, member = message.guild, message.author
        try:
            await message.delete()
        except discord.HTTPException:
            pass
        purged = 0
        if cfg["purge"]:
            cutoff = discord.utils.utcnow() - timedelta(minutes=15)
            for m in list(self.bot.cached_messages):
                if m.guild and m.guild.id == guild.id and m.author.id == member.id and m.id != message.id and m.created_at > cutoff:
                    try:
                        await m.delete()
                        purged += 1
                    except discord.HTTPException:
                        pass
                    if purged >= 40:
                        break
        mod = self.bot.get_cog("Moderation")
        action = cfg["action"]
        if mod and action in ("timeout", "kick", "ban"):
            await mod.punish(member, action, f"Anti-arnaque : {reason}", int(cfg["minutes"]) * 60 if action == "timeout" else 0)
        try:
            await member.send(view=ui.card(
                "⚠️ Ton message a été supprimé",
                f"Il ressemblait à une **arnaque** ({reason}) sur **{guild.name}**.",
                "Si tu n'as pas écrit ce message, **ton compte est peut-être piraté** : change ton mot de passe, "
                "active la double authentification et déconnecte les appareils inconnus.", color=ui.WARN))
        except discord.HTTPException:
            pass
        try:
            await message.channel.send(view=ui.card(None, f"🛡️ Message d'arnaque de {member.mention} supprimé.", color=ui.WARN),
                                       delete_after=8, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            pass
        await self.bot.send_log(guild, "🎣 Anti-arnaque", f"**Membre :** {member.mention} (`{member.id}`)",
                                f"**Salon :** {message.channel.mention}", f"**Raison :** {reason}",
                                f"**Action :** {action}{f' • {purged} autre(s) message(s) effacé(s)' if purged else ''}",
                                f"**Message :** {trunc(discord.utils.escape_markdown(message.content or '(image)'), 300)}",
                                color=ui.BAD, mod=True)

    # ------------------------------------------------------------ gestion des images connues
    async def add_images(self, guild_id: int, atts: list[discord.Attachment], label: str, user_id: int) -> tuple[int, int]:
        added = dup = 0
        async with self.bot.db.session() as s:
            for a in atts[:6]:
                if not (a.content_type or "").startswith("image/") or a.size > MAX_IMG:
                    continue
                h = dhash_bytes(await a.read())
                if not h:
                    continue
                if await self.match_image(guild_id, h, 4):
                    dup += 1
                    continue
                s.add(ScamImage(guild_id=guild_id, phash=h, label=label[:100], added_by=user_id))
                added += 1
                self.hashes.setdefault(guild_id, []).append((0, h, label[:100]))
            await s.commit()
        self.hashes.pop(guild_id, None)  # recharge avec les vrais ids
        return added, dup

    async def add_from_message(self, interaction: discord.Interaction, message: discord.Message):
        await interaction.response.defer(ephemeral=True)
        atts = [a for a in message.attachments if (a.content_type or "").startswith("image/")]
        if not atts:
            return await ui.reply(interaction, ui.err("Ce message ne contient pas d'image jointe."))
        added, dup = await self.add_images(interaction.guild_id, atts, f"Message de {message.author.name}", interaction.user.id)
        await ui.reply(interaction, ui.ok(f"**{added}** image(s) ajoutée(s) à la liste d'arnaques"
                                          + (f" ({dup} déjà connue(s))" if dup else "") + ". Les copies seront supprimées automatiquement."))

    scam = app_commands.Group(name="antiscam", description="Anti-arnaque", guild_only=True,
                              default_permissions=discord.Permissions(manage_messages=True))

    @scam.command(name="ajouter-image", description="Apprend une image d'arnaque (ex : faux cadeau MrBeast)")
    @app_commands.describe(image="L'image d'arnaque", nom="Un nom pour la retrouver (ex : MrBeast cadeau)")
    async def add_image(self, interaction: discord.Interaction, image: discord.Attachment, nom: str = ""):
        await interaction.response.defer(ephemeral=True)
        added, dup = await self.add_images(interaction.guild_id, [image], nom or image.filename, interaction.user.id)
        if added:
            await ui.reply(interaction, ui.ok("Image apprise : ses copies seront supprimées (même recompressées ou redimensionnées)."))
        elif dup:
            await ui.reply(interaction, ui.warn("Cette image est déjà dans la liste."))
        else:
            await ui.reply(interaction, ui.err("Fichier non reconnu comme image."))

    @scam.command(name="liste", description="Liste les images d'arnaque connues")
    async def list_images(self, interaction: discord.Interaction):
        rows = await self.load(interaction.guild_id)
        if not rows:
            return await ui.reply(interaction, ui.warn("Aucune image apprise. Fais un clic droit sur un message d'arnaque → Applications → "
                                                       "**Ajouter aux images arnaques**, ou utilise `/antiscam ajouter-image`."))
        await ui.reply(interaction, ui.card("Images d'arnaque connues", *[f"`#{i}` {trunc(l or 'sans nom', 60)}" for i, _, l in rows[:30]]))

    @scam.command(name="retirer", description="Oublie une image (numéro donné par /antiscam liste)")
    async def remove_image(self, interaction: discord.Interaction, numero: int):
        async with self.bot.db.session() as s:
            res = await s.execute(delete(ScamImage).where(ScamImage.id == numero, ScamImage.guild_id == interaction.guild_id))
            await s.commit()
        self.hashes.pop(interaction.guild_id, None)
        await ui.reply(interaction, ui.ok("Image retirée.") if res.rowcount else ui.err("Numéro introuvable."))

    @scam.command(name="tester", description="Teste un texte pour voir s'il serait considéré comme une arnaque")
    async def test(self, interaction: discord.Interaction, texte: str):
        cfg = (await self.bot.settings.get(interaction.guild_id))["security"]["antiscam"]
        reason, score = check_text(texte, cfg)
        await ui.reply(interaction, ui.warn(f"Détecté : **{reason}** (score {score})") if reason else ui.ok("Rien de suspect."))


async def setup(bot):
    await bot.add_cog(AntiScam(bot))
