"""Réglages par serveur (stockés en JSON dans la base) avec valeurs par défaut."""
import copy
import json

from sqlalchemy import select

from .db import Database, GuildSettings

DEFAULTS: dict = {
    "logs": {
        "enabled": True, "channel": None, "mod_channel": None,
        "messages": True, "members": True, "voice": True, "roles": True, "channels": True,
    },
    "welcome": {
        "enabled": False, "channel": None, "color": "#8F7CFF",
        "title": "Bienvenue à toi {username} !",
        "intro": "Bienvenue {user} !\nNous sommes maintenant **{count} membres**.",
        "body": "Pense à lire les règles juste ici : #règles\nÉchange avec la communauté : #général\nEt partage tes créations !",
        "footer": "Bienvenue sur le serveur !",
        "banner": "default", "banner_url": "",
        "autoroles": [],
        "dm_enabled": False, "dm_text": "Bienvenue sur **{server}** ! N'hésite pas à lire les règles.",
        "leave_enabled": False, "leave_channel": None, "leave_text": "**{username}** a quitté le serveur.",
    },
    "moderation": {
        "dm_users": True,
        "warn_actions": [
            {"warns": 3, "action": "timeout", "duration": 3600},
            {"warns": 5, "action": "kick", "duration": 0},
            {"warns": 7, "action": "ban", "duration": 0},
        ],
    },
    "security": {
        "whitelist_roles": [], "ignored_channels": [],
        "punish_action": "timeout", "punish_minutes": 10,
        "antispam": {"enabled": True, "messages": 6, "seconds": 5, "duplicates": 4},
        "antiinvite": {"enabled": True},
        "antilink": {"enabled": False, "allowed_domains": ["tenor.com", "giphy.com", "youtube.com", "youtu.be", "roblox.com"]},
        "badwords": {"enabled": False, "words": []},
        "mentions": {"enabled": True, "max": 6},
        "antiraid": {"enabled": True, "joins": 8, "seconds": 10, "action": "kick", "lockdown_minutes": 10, "alert_role": None},
        "account_age": {"enabled": False, "min_days": 3, "action": "kick"},
        "antinuke": {"enabled": True, "threshold": 3, "seconds": 30, "whitelist_users": []},
        "verification": {"enabled": False, "channel": None, "role": None, "remove_role": None, "captcha": True},
        "antiscam": {"enabled": True, "action": "timeout", "minutes": 1440, "purge": True, "images": True,
                     "distance": 16, "keywords": True, "lookalikes": True, "extra_domains": [], "extra_words": []},
    },
    "tickets": {
        "enabled": True, "panel_channel": None, "pre_category": None, "category": None,
        "staff_roles": [], "transcript_channel": None, "max_open": 2, "pre_timeout": 30,
        "dm_transcript": True,
        "panel_title": "Besoin d'aide ?",
        "panel_text": "Choisis le type de demande dans le menu ci-dessous. Le bot te posera quelques questions en privé, puis ton ticket sera créé avec tout ce qu'il faut.",
        "types": [
            {"key": "signalement", "label": "Signalement", "emoji": "🚨", "questions": [
                "Quel est l'**ID ou le pseudo** de la personne concernée ?",
                "**Que s'est-il passé ?** Décris la situation avec précision.",
                "As-tu des **preuves** (liens, captures d'écran) ? Sinon écris `non`.",
            ]},
            {"key": "bug-in-game", "label": "Bug in-game", "emoji": "🐛", "questions": [
                "Sur **quel jeu** as-tu rencontré le bug ?",
                "**Que s'est-il passé ?** Décris le bug avec précision.",
                "**Comment le reproduire ?** Étapes à suivre pour que ça arrive à nouveau.",
                "Tu joues sur **PC, mobile ou console** ?",
                "Quel est ton **pseudo Roblox** ?",
                "As-tu une **capture d'écran ou une vidéo** (lien) ? Sinon écris `non`.",
            ]},
            {"key": "aide", "label": "Aide / Question", "emoji": "❓", "questions": [
                "Quel est ton **problème** ou ta **question** ?",
            ]},
            {"key": "partenariat", "label": "Partenariat", "emoji": "🤝", "questions": [
                "Quel est le **nom** de ton projet ou de ton serveur ?",
                "Peux-tu donner le **lien** (serveur, jeu, site) ?",
                "Que **proposes-tu** et qu'attends-tu de nous ?",
            ]},
        ],
    },
    "rules": {
        "channel": None, "message_id": None, "color": "#8F7CFF", "title": "Règlement du serveur",
        "image_url": "", "footer": "En restant sur le serveur, tu acceptes ce règlement.",
        "body": ("**1. Respect**\nSois poli et bienveillant avec tout le monde. Pas d'insultes, de harcèlement ni de discrimination.\n"
                 "---\n**2. Pas de spam ni de pub**\nPas de flood, de publicité ou d'invitation vers d'autres serveurs sans accord du staff.\n"
                 "---\n**3. Contenu approprié**\nAucun contenu choquant, illégal ou NSFW. Reste dans le bon salon pour chaque sujet.\n"
                 "---\n**4. Écoute le staff**\nLes décisions de l'équipe sont à respecter. Pour contester, ouvre un ticket.\n"
                 "---\n**5. Règles de Discord**\nLes [conditions d'utilisation](https://discord.com/terms) et les [règles de la communauté](https://discord.com/guidelines) s'appliquent aussi ici."),
        "accept_enabled": False, "accept_role": None, "remove_role": None, "accept_label": "J'accepte le règlement",
    },
    "roblox": {
        "enabled": False, "channel": None, "message_id": None, "interval": 5, "color": "#8F7CFF",
        "games": [],
        "alert_updates": True, "alert_channel": None, "alert_role": None,
        "auto_draft": True, "button_label": "Jouer",
    },
    "devlog": {
        "channel": None, "ping_role": None, "color": "#8F7CFF", "footer": "Merci de jouer à nos jeux 💜",
        "default_game": "", "show_author": True, "thread": False,
    },
    "levels": {
        "enabled": False, "min_xp": 15, "max_xp": 25, "cooldown": 60,
        "voice_enabled": True, "voice_xp": 10, "announce": "channel", "channel": None,
        "message": "🎉 {user} passe au **niveau {level}** !",
        "rewards": [], "stack_rewards": False, "ignored_channels": [], "ignored_roles": [],
        "boost_roles": [], "boost_percent": 25,
    },
    "starboard": {
        "enabled": False, "channel": None, "emoji": "⭐", "threshold": 3, "self_star": False,
        "ignore_nsfw": True, "color": "#FFC53D", "ignored_channels": [],
    },
    "appeals": {
        "enabled": False, "channel": None, "ping_role": None, "cooldown_days": 7,
        "actions": ["ban", "timeout", "kick", "warn"], "dm_button": True,
    },
    "invites": {
        "enabled": False, "fake_days": 7, "log": True, "leaderboard_size": 10,
    },
    "socials": {"enabled": False, "interval": 10},
    "applications": {
        "enabled": False, "panel_channel": None, "review_channel": None, "category": None,
        "reviewer_roles": [], "cooldown_days": 14, "timeout": 30, "dm_result": True,
        "panel_title": "Rejoins l'équipe !",
        "panel_text": "Tu veux participer à l'aventure Os'Studio ? Choisis un poste ci-dessous : le bot te posera quelques questions en privé puis l'équipe étudiera ta candidature.",
        "types": [
            {"key": "staff", "label": "Staff / Modérateur", "emoji": "🛡️", "role_id": None, "open": True, "questions": [
                "Quel est ton **âge** ?",
                "Quel est ton **pseudo Discord et Roblox** ?",
                "**Pourquoi** veux-tu rejoindre le staff ?",
                "As-tu déjà de l'**expérience** en modération ? Si oui, où ?",
                "Quelle est ta **disponibilité** (jours / heures par semaine) ?",
                "Un membre insulte quelqu'un en vocal : **que fais-tu** ?",
            ]},
            {"key": "testeur", "label": "Testeur de jeux", "emoji": "🧪", "role_id": None, "open": True, "questions": [
                "Quel est ton **pseudo Roblox** ?",
                "Sur quels **appareils** peux-tu tester (PC, mobile, console) ?",
                "Pourquoi veux-tu **tester nos jeux** avant leur sortie ?",
                "Sais-tu **rédiger un bon rapport de bug** ? Donne un exemple.",
            ]},
            {"key": "content-creator", "label": "Content Creator", "emoji": "🎬", "role_id": None, "open": True, "questions": [
                "Quel est le **lien de ta chaîne** (YouTube, TikTok, Twitch) ?",
                "Combien d'**abonnés** as-tu et quel type de contenu fais-tu ?",
                "Pourquoi veux-tu **parler de nos jeux** ?",
                "Quelles **idées de vidéos** as-tu autour d'Os'Studio ?",
            ]},
        ],
    },
    "voice": {
        "enabled": False, "creators": [], "category": None,
        "name_template": "🔊 {username}", "user_limit": 0,
    },
    "stats": {
        "enabled": False, "category": None, "channels": {},
        "items": {
            "members": {"enabled": True, "name": "👥 Membres : {n}"},
            "humans": {"enabled": False, "name": "🙂 Humains : {n}"},
            "bots": {"enabled": False, "name": "🤖 Bots : {n}"},
            "boosts": {"enabled": False, "name": "🚀 Boosts : {n}"},
            "channels": {"enabled": False, "name": "💬 Salons : {n}"},
            "tickets": {"enabled": False, "name": "🎫 Tickets ouverts : {n}"},
            "players": {"enabled": False, "name": "🎮 En jeu : {n}"},
        },
    },
}


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict) and k not in ("channels",):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def get_path(data: dict, path: str, default=None):
    cur = data
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def set_path(data: dict, path: str, value) -> None:
    parts = path.split(".")
    cur = data
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


class SettingsStore:
    def __init__(self, db: Database):
        self.db = db
        self._cache: dict[int, dict] = {}

    async def get(self, guild_id: int) -> dict:
        if guild_id in self._cache:
            return self._cache[guild_id]
        async with self.db.session() as s:
            row = await s.scalar(select(GuildSettings).where(GuildSettings.guild_id == guild_id))
        try:
            stored = json.loads(row.data) if row else {}
        except ValueError:
            stored = {}
        data = deep_merge(DEFAULTS, stored)
        self._cache[guild_id] = data
        return data

    async def save(self, guild_id: int, data: dict) -> None:
        async with self.db.session() as s:
            row = await s.scalar(select(GuildSettings).where(GuildSettings.guild_id == guild_id))
            payload = json.dumps(data, ensure_ascii=False)
            if row:
                row.data = payload
            else:
                s.add(GuildSettings(guild_id=guild_id, data=payload))
            await s.commit()
        self._cache[guild_id] = data

    async def set(self, guild_id: int, path: str, value) -> None:
        data = await self.get(guild_id)
        set_path(data, path, value)
        await self.save(guild_id, data)
