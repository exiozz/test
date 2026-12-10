"""Per-server settings (stored as JSON in the database) with default values."""
import copy
import json

from sqlalchemy import select

from .db import Database, GuildSettings
from .legacy_fr import LEGACY_FR

DEFAULTS: dict = {
    "logs": {
        "enabled": True, "channel": None, "mod_channel": None,
        "messages": True, "members": True, "voice": True, "roles": True, "channels": True,
    },
    "welcome": {
        "enabled": False, "channel": None, "color": "#8F7CFF", "silent": False,
        "title": "Welcome {username}!",
        "intro": "Welcome {user}!\nWe are now **{count} members**.",
        "body": "Remember to read the rules right here: #rules\nChat with the community: #general\nAnd share your creations!",
        "footer": "Welcome to the server!",
        "banner": "default", "banner_url": "",
        "autoroles": [],
        "dm_enabled": False, "dm_text": "Welcome to **{server}**! Feel free to read the rules.",
        "leave_enabled": False, "leave_channel": None, "leave_text": "**{username}** left the server.",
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
        "auto_help": True, "auto_ai": True, "auto_max": 6, "auto_faq": "",
        "rename_on_claim": True, "claim_name": "{number}-{type}-{claimer}",
        "panel_title": "Need help?",
        "panel_text": "Choose the request type in the menu below. The bot will ask you a few questions in private, then your ticket will be created with everything needed.",
        "types": [
            {"key": "report", "label": "Report", "emoji": "🚨", "questions": [
                "What is the **ID or username** of the person concerned?",
                "**What happened?** Describe the situation precisely.",
                "Do you have any **proof** (links, screenshots)? If not, type `no`.",
            ]},
            {"key": "bug-in-game", "label": "Bug in-game", "emoji": "🐛", "questions": [
                "In **which game** did you run into the bug?",
                "**What happened?** Describe the bug precisely.",
                "**How to reproduce it?** Steps to make it happen again.",
                "Are you playing on **PC, mobile or console**?",
                "What is your **Roblox username**?",
                "Do you have a **screenshot or video** (link)? If not, type `no`.",
            ]},
            {"key": "help", "label": "Help / Question", "emoji": "❓", "questions": [
                "What is your **problem** or **question**?",
            ]},
            {"key": "partnership", "label": "Partnership", "emoji": "🤝", "questions": [
                "What is the **name** of your project or server?",
                "Can you give the **link** (server, game, website)?",
                "What do you **offer** and what do you expect from us?",
            ]},
        ],
    },
    "rules": {
        "channel": None, "message_id": None, "color": "#8F7CFF", "title": "Server rules",
        "image_url": "", "footer": "By staying on the server, you accept these rules.",
        "body": ("**1. Respect**\nBe polite and kind to everyone. No insults, harassment or discrimination.\n"
                 "---\n**2. No spam or advertising**\nNo flooding, advertising or invites to other servers without staff approval.\n"
                 "---\n**3. Appropriate content**\nNo shocking, illegal or NSFW content. Use the right channel for each topic.\n"
                 "---\n**4. Listen to the staff**\nThe team's decisions must be respected. To contest one, open a ticket.\n"
                 "---\n**5. Discord rules**\nDiscord's [Terms of Service](https://discord.com/terms) and [Community Guidelines](https://discord.com/guidelines) also apply here."),
        "accept_enabled": False, "accept_role": None, "remove_role": None, "accept_label": "I accept the rules",
    },
    "roblox": {
        "enabled": False, "channel": None, "message_id": None, "messages": {}, "interval": 5, "color": "#8F7CFF",
        "games": [],
        "alert_updates": True, "alert_channel": None, "alert_role": None,
        "auto_draft": True, "button_label": "Play",
    },
    "devlog": {
        "channel": None, "ping_role": None, "color": "#8F7CFF", "footer": "Thanks for playing our games 💜",
        "default_game": "", "show_author": True, "thread": False,
    },
    "levels": {
        "enabled": False, "min_xp": 15, "max_xp": 25, "cooldown": 60,
        "voice_enabled": True, "voice_xp": 10, "announce": "channel", "channel": None, "silent": False,
        "message": "🎉 {user} reached **level {level}**!",
        "rewards": [], "stack_rewards": False, "ignored_channels": [], "ignored_roles": [],
        "boost_roles": [], "boost_percent": 25,
    },
    "starboard": {
        "enabled": False, "channel": None, "emoji": "⭐", "threshold": 3, "self_star": False,
        "ignore_nsfw": True, "color": "#FFC53D", "ignored_channels": [], "silent": False,
    },
    "appeals": {
        "enabled": False, "channel": None, "ping_role": None, "cooldown_days": 7,
        "actions": ["ban", "timeout", "kick", "warn"], "dm_button": True,
    },
    "support": {
        "enabled": True, "cooldown_min": 30,
        "title": "Hi, I'm Os'Gestion 👋",
        "text": ("I'm the assistant of **{server}**. I can't chat in private, but here is how I can help you:\n\n"
                 "**🎫 Need help?** Open a ticket in the support channel and the team will answer you.\n"
                 "**🚨 Someone is breaking the rules?** Use **Report a member** below. Your report goes straight to the staff and stays private.\n"
                 "**📖 Rules:** please read the rules channel before posting.\n"
                 "**🎮 Our games:** follow the announcements to never miss an update."),
        "links": [], "show_ticket": True, "show_rules": True,
        "report_enabled": True, "report_channel": None, "report_ping_role": None,
        "report_dm_owner": True, "report_dm_users": [], "report_max_per_day": 5, "report_confirm_dm": True,
    },
    "ai": {
        "enabled": False, "channels": [], "reply_on_mention": True,
        "model": "gemini-3.5-flash-lite", "fallback_model": "gemini-3.1-flash-lite", "tone": "balanced", "max_chars": 800, "memory_turns": 4,
        "persona": ("You are Os'Gestion, the friendly assistant of Os'Studio, a studio that makes Roblox games. "
                    "You help the community with questions about the games, the server and Roblox, and you chat in a warm, concise way."),
        "user_cooldown": 10, "daily_limit": 30, "server_daily_limit": 500, "max_input_chars": 600,
        "staff_unlimited": True, "allowed_roles": [], "blocked_roles": [],
        "limit_message": "You reached your limit of **{limit}** questions for today. Come back tomorrow! 🌙",
    },
    "counting": {
        "enabled": False, "channel": None, "allow_same_user": False, "react": True, "strict": False, "pin_record": True, "silent": False,
        "fail_message": "💥 **{user}** broke the chain! {reason}\nThe count goes back to **0**. Next number: **1**. Best score: **{record}**.",
    },
    "maintenance": {
        "announce_channels": [], "lock_channels": [], "ping_role": None, "lock": True, "pause_invites": True, "set_status": True,
        "start_message": "🛠️ **Maintenance** — the bot and some channels are paused.\n{reason}\nBack: {until}",
        "end_message": "✅ **Maintenance finished** — everything is back. Thanks for your patience!",
    },
    "resilience": {
        "enabled": True, "report": True, "min_gap": 120, "counting": True, "welcome": True,
    },
    "streak": {
        "enabled": False, "channel": None, "min_chars": 3, "xp_base": 20, "xp_per_day": 5, "xp_max_bonus": 100,
        "react": True, "emoji": "🔥", "milestone_every": 7, "silent": False,
    },
    "invites": {
        "enabled": False, "fake_days": 7, "log": True, "leaderboard_size": 10,
    },
    "giveaways": {"ping_role": None, "ping_on_start": True, "silent": False},
    "socials": {"enabled": False, "interval": 10},
    "site": {"enabled": True, "news_channel": None, "news_limit": 6, "use_devlogs": True, "team_roles": []},
    "dashboard": {"staff_roles": [], "member_access": True, "assistant_enabled": True, "assistant_member_daily": 10, "assistant_staff_daily": 100,
                  "p_assistant": True, "p_moderator": True, "p_support": True,
                  "f_memory": True, "f_summary": True, "f_translate": True, "f_content": True, "f_moderation": True, "f_faq": True, "f_embeds": True,
                  "faq": ""},
    "applications": {
        "enabled": False, "panel_channel": None, "review_channel": None, "category": None,
        "reviewer_roles": [], "apply_roles": [], "cooldown_days": 14, "timeout": 30, "dm_result": True,
        "panel_title": "Join the team!",
        "panel_text": "Want to be part of the Os'Studio adventure? Pick a position below: the bot will ask you a few questions in private, then the team will review your application.",
        "types": [
            {"key": "staff", "label": "Staff / Moderator", "emoji": "🛡️", "role_id": None, "open": True, "questions": [
                "How **old** are you?",
                "What are your **Discord and Roblox usernames**?",
                "**Why** do you want to join the staff?",
                "Do you have any **experience** in moderation? If so, where?",
                "What is your **availability** (days / hours per week)?",
                "A member insults someone in voice chat: **what do you do**?",
            ]},
            {"key": "tester", "label": "Game Tester", "emoji": "🧪", "role_id": None, "open": True, "questions": [
                "What is your **Roblox username**?",
                "On which **devices** can you test (PC, mobile, console)?",
                "Why do you want to **test our games** before release?",
                "Can you **write a good bug report**? Give an example.",
            ]},
            {"key": "content-creator", "label": "Content Creator", "emoji": "🎬", "role_id": None, "open": True, "questions": [
                "What is your **channel link** (YouTube, TikTok, Twitch)?",
                "How many **subscribers** do you have and what kind of content do you make?",
                "Why do you want to **talk about our games**?",
                "What **video ideas** do you have around Os'Studio?",
            ]},
        ],
    },
    "translate": {
        "enabled": True, "fr": True, "en": True, "delete_after": 120, "cooldown": 8, "daily_limit": 40,
        "blocked_channels": [], "staff_unlimited": True,
    },
    "voice": {
        "enabled": False, "creators": [], "category": None,
        "name_template": "🔊 {username}", "user_limit": 0,
    },
    "music": {
        "enabled": True, "max_duration_min": 25, "max_queue": 100, "default_volume": 50, "max_volume": 100,
        "idle_leave_min": 5, "alone_leave_min": 2, "announce": True, "channel": None,
    },
    "stats": {
        "enabled": False, "category": None, "channels": {},
        "items": {
            "members": {"enabled": True, "name": "👥 Members: {n}"},
            "humans": {"enabled": False, "name": "🙂 Humans: {n}"},
            "bots": {"enabled": False, "name": "🤖 Bots: {n}"},
            "boosts": {"enabled": False, "name": "🚀 Boosts: {n}"},
            "channels": {"enabled": False, "name": "💬 Channels: {n}"},
            "tickets": {"enabled": False, "name": "🎫 Open tickets: {n}"},
            "players": {"enabled": False, "name": "🎮 In game: {n}"},
            "voice": {"enabled": True, "name": "🔊 In voice: {n}"},
            "lune": {"enabled": True, "name": "🌙 Lune cared by: {n}"},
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


def migrate_legacy(value):
    """Replace old French default texts (saved before the bot went English-only). Returns (value, changed)."""
    if isinstance(value, str):
        new = LEGACY_FR.get(value)
        return (new, True) if new is not None else (value, False)
    if isinstance(value, list):
        out, changed = [], False
        for v in value:
            nv, c = migrate_legacy(v)
            out.append(nv)
            changed = changed or c
        return out, changed
    if isinstance(value, dict):
        out, changed = {}, False
        for k, v in value.items():
            nv, c = migrate_legacy(v)
            out[k] = nv
            changed = changed or c
        return out, changed
    return value, False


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
        stored, migrated = migrate_legacy(stored)
        data = deep_merge(DEFAULTS, stored)
        self._cache[guild_id] = data
        if migrated:
            await self.save(guild_id, data)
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
