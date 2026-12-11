"""Database (async SQLAlchemy): MySQL/MariaDB in production, SQLite for testing."""
import json
import os
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.dialects import mysql
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

LongText = Text().with_variant(mysql.LONGTEXT(), "mysql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class GuildSettings(Base):
    __tablename__ = "guild_settings"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    data: Mapped[str] = mapped_column(LongText, default="{}")


class ModCase(Base):
    """A moderation action (warn, ban, kick, timeout...). Warns stay `active` until removed."""
    __tablename__ = "mod_cases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    mod_id: Mapped[int] = mapped_column(BigInteger)
    action: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(Text, default="")
    duration: Mapped[int | None] = mapped_column(Integer, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Punishment(Base):
    """Temporary sanctions to lift automatically (temp ban)."""
    __tablename__ = "punishments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    kind: Mapped[str] = mapped_column(String(20))
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    number: Mapped[int] = mapped_column(Integer)
    channel_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    type_key: Mapped[str] = mapped_column(String(64))
    type_label: Mapped[str] = mapped_column(String(100))
    answers: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(10), default="open")
    claimed_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    transcript: Mapped[str | None] = mapped_column(LongText, nullable=True)

    @property
    def qa(self) -> list[dict]:
        try:
            return json.loads(self.answers or "[]")
        except ValueError:
            return []


class PreTicket(Base):
    """Pre-ticket: temporary channel where the bot asks the questions one by one."""
    __tablename__ = "pre_tickets"
    channel_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    type_key: Mapped[str] = mapped_column(String(64))
    step: Mapped[int] = mapped_column(Integer, default=0)
    answers: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class TempVoice(Base):
    __tablename__ = "temp_voices"
    channel_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    owner_id: Mapped[int] = mapped_column(BigInteger)


class VoicePref(Base):
    """A member's saved preferences for their voice channels (name, limit, blacklist...)."""
    __tablename__ = "voice_prefs"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    data: Mapped[str] = mapped_column(Text, default="{}")


class RolePanel(Base):
    __tablename__ = "role_panels"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    channel_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    mode: Mapped[str] = mapped_column(String(10), default="buttons")  # buttons | select | reactions
    title: Mapped[str] = mapped_column(String(100), default="Choose your roles")
    description: Mapped[str] = mapped_column(Text, default="")
    entries: Mapped[str] = mapped_column(Text, default="[]")  # [{"role_id":..,"label":..,"emoji":..}]
    exclusive: Mapped[bool] = mapped_column(Boolean, default=False)

    @property
    def items(self) -> list[dict]:
        try:
            return json.loads(self.entries or "[]")
        except ValueError:
            return []


class Giveaway(Base):
    __tablename__ = "giveaways"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    channel_id: Mapped[int] = mapped_column(BigInteger)
    message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    prize: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    host_id: Mapped[int] = mapped_column(BigInteger)
    winners: Mapped[int] = mapped_column(Integer, default=1)
    required_role: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    required_invites: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)   # invites made since the giveaway started
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=utcnow)
    ends_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    ended: Mapped[bool] = mapped_column(Boolean, default=False)
    winner_ids: Mapped[str] = mapped_column(Text, default="[]")


class GiveawayEntry(Base):
    __tablename__ = "giveaway_entries"
    giveaway_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)


class DevlogPost(Base):
    """A devlog / patch note: draft, scheduled or published."""
    __tablename__ = "devlog_posts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    status: Mapped[str] = mapped_column(String(12), default="draft", index=True)  # draft | scheduled | published
    title: Mapped[str] = mapped_column(String(150), default="")
    version: Mapped[str] = mapped_column(String(40), default="")
    game: Mapped[str] = mapped_column(String(100), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    sections: Mapped[str] = mapped_column(LongText, default="{}")  # {"new": "...", "improved": "...", ...}
    notes: Mapped[str] = mapped_column(Text, default="")
    image_url: Mapped[str] = mapped_column(String(500), default="")
    channel_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    ping_role_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    publish_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    author_id: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    @property
    def parts(self) -> dict:
        try:
            d = json.loads(self.sections or "{}")
            return d if isinstance(d, dict) else {}
        except ValueError:
            return {}


class Announcement(Base):
    """Scheduled announcement (once or repeated)."""
    __tablename__ = "announcements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    channel_id: Mapped[int] = mapped_column(BigInteger)
    title: Mapped[str] = mapped_column(String(150), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    image_url: Mapped[str] = mapped_column(String(500), default="")
    color: Mapped[str] = mapped_column(String(9), default="#8F7CFF")
    ping_role_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    repeat: Mapped[str] = mapped_column(String(10), default="none")  # none | daily | weekly
    next_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    author_id: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserXP(Base):
    __tablename__ = "user_xp"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    xp: Mapped[int] = mapped_column(Integer, default=0, index=True)
    level: Mapped[int] = mapped_column(Integer, default=0)
    messages: Mapped[int] = mapped_column(Integer, default=0)
    voice_minutes: Mapped[int] = mapped_column(Integer, default=0)


class ActivityDay(Base):
    """Messages and voice minutes of one member on one day (Paris time). Feeds the advanced statistics."""
    __tablename__ = "activity_days"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    messages: Mapped[int] = mapped_column(Integer, default=0)
    voice_minutes: Mapped[int] = mapped_column(Integer, default=0)


class ServerDay(Base):
    """One row per server and day: member count at the end of the day, joins and leaves."""
    __tablename__ = "server_days"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    members: Mapped[int] = mapped_column(Integer, default=0)
    joins: Mapped[int] = mapped_column(Integer, default=0)
    leaves: Mapped[int] = mapped_column(Integer, default=0)


class MonitorSample(Base):
    """Health of the bot, sampled every minute (CPU, memory, latency)."""
    __tablename__ = "monitor_samples"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    cpu: Mapped[float] = mapped_column(Float, default=0)          # % of one core used by the bot
    ram_mb: Mapped[float] = mapped_column(Float, default=0)       # memory used by the bot
    ram_limit_mb: Mapped[float] = mapped_column(Float, default=0) # memory limit of the host / container (0 = unknown)
    gateway_ms: Mapped[float] = mapped_column(Float, default=0)   # Discord latency
    db_ms: Mapped[float] = mapped_column(Float, default=0)        # database round trip
    lag_ms: Mapped[float] = mapped_column(Float, default=0)       # delay of the bot's own loop (overload sign)


class StarPost(Base):
    """Message highlighted by the starboard."""
    __tablename__ = "star_posts"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    message_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    channel_id: Mapped[int] = mapped_column(BigInteger)
    author_id: Mapped[int] = mapped_column(BigInteger)
    board_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    stars: Mapped[int] = mapped_column(Integer, default=0)


class SocialFeed(Base):
    """A followed channel / feed (YouTube, Twitch, RSS feed for TikTok...)."""
    __tablename__ = "social_feeds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    kind: Mapped[str] = mapped_column(String(10))  # youtube | twitch | rss
    ref: Mapped[str] = mapped_column(String(300))  # channel id / login / feed URL
    label: Mapped[str] = mapped_column(String(100), default="")
    channel_id: Mapped[int] = mapped_column(BigInteger)
    ping_role_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    template: Mapped[str] = mapped_column(String(400), default="")
    last_id: Mapped[str] = mapped_column(String(300), default="")
    live: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Application(Base):
    """Candidature (staff, testeur, content creator...)."""
    __tablename__ = "applications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    type_key: Mapped[str] = mapped_column(String(64))
    type_label: Mapped[str] = mapped_column(String(100))
    answers: Mapped[str] = mapped_column(LongText, default="[]")
    status: Mapped[str] = mapped_column(String(10), default="pending", index=True)  # pending | accepted | refused
    review_channel_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    review_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    reviewer_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    reviewer_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    lang: Mapped[str | None] = mapped_column(String(5), nullable=True)      # language the applicant chose (en | fr)

    @property
    def qa(self) -> list[dict]:
        try:
            return json.loads(self.answers or "[]")
        except ValueError:
            return []


class AppDraft(Base):
    """Application being written in a temporary channel."""
    __tablename__ = "app_drafts"
    channel_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    type_key: Mapped[str] = mapped_column(String(64))
    step: Mapped[int] = mapped_column(Integer, default=0)
    answers: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    lang: Mapped[str | None] = mapped_column(String(5), nullable=True)


class Appeal(Base):
    """Appeal request for a sanction."""
    __tablename__ = "appeals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    case_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    text: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(10), default="pending", index=True)
    review_channel_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    review_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    reviewer_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Report(Base):
    """Member report (sent from the DM help card or /report)."""
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    reporter_id: Mapped[int] = mapped_column(BigInteger, index=True)
    target_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    target_text: Mapped[str] = mapped_column(String(120), default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    proof: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(10), default="dm")
    status: Mapped[str] = mapped_column(String(10), default="open", index=True)   # open / handled / dismissed
    handler_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    channel_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    handled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AiUsage(Base):
    """AI questions per member and per day (user_id 0 = the whole server)."""
    __tablename__ = "ai_usage"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=0)


class BotState(Base):
    """Small key/value store of the bot itself (heartbeat, ...)."""
    __tablename__ = "bot_state"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")


class MaintenanceState(Base):
    """Maintenance mode of a server (planned stop announced by the team)."""
    __tablename__ = "maintenance_state"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    active: Mapped[bool] = mapped_column(Boolean, default=False)
    reason: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    started_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    locked: Mapped[str] = mapped_column(Text, default="{}")      # {channel_id: {permission: True/False/None}} to restore
    notices: Mapped[str] = mapped_column(Text, default="[]")     # [[channel_id, message_id]] lock notices to delete


class LuneState(Base):
    """Lune, the shared virtual pet of the Activity (one per server). Needs go from 0 to 100 and fall with real time."""
    __tablename__ = "lune_state"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    satiety: Mapped[float] = mapped_column(Float, default=80.0)
    joy: Mapped[float] = mapped_column(Float, default=80.0)
    energy: Mapped[float] = mapped_column(Float, default=90.0)
    sleeping: Mapped[bool] = mapped_column(Boolean, default=False)
    bond_xp: Mapped[int] = mapped_column(Integer, default=0)
    actions: Mapped[int] = mapped_column(Integer, default=0)
    born_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class LuneEvent(Base):
    """Latest things members did with Lune (kept short, trimmed automatically)."""
    __tablename__ = "lune_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    name: Mapped[str] = mapped_column(String(64), default="")
    action: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class LuneCarer(Base):
    """How many times each member took care of Lune (leaderboard of the Activity)."""
    __tablename__ = "lune_carers"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(64), default="")
    count: Mapped[int] = mapped_column(Integer, default=0)


class MusicLike(Base):
    """A track a member liked (one row per member and track)."""
    __tablename__ = "music_likes"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(300), default="")
    url: Mapped[str] = mapped_column(String(500), default="")
    duration: Mapped[int] = mapped_column(Integer, default=0)
    thumb: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class MusicPlaylist(Base):
    """A playlist a member built in the panel."""
    __tablename__ = "music_playlists"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    name: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class MusicPlaylistItem(Base):
    __tablename__ = "music_playlist_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    playlist_id: Mapped[int] = mapped_column(Integer, index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    key: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(300), default="")
    url: Mapped[str] = mapped_column(String(500), default="")
    duration: Mapped[int] = mapped_column(Integer, default=0)
    thumb: Mapped[str] = mapped_column(String(500), default="")


class CountingState(Base):
    """State of the counting game (one per server)."""
    __tablename__ = "counting_state"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    current: Mapped[int] = mapped_column(Integer, default=0)
    record: Mapped[int] = mapped_column(Integer, default=0)
    record_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    record_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    record_channel_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    last_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    last_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    fails: Mapped[int] = mapped_column(Integer, default=0)


class Streak(Base):
    """Daily message streak of a member."""
    __tablename__ = "streaks"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    current: Mapped[int] = mapped_column(Integer, default=0)
    best: Mapped[int] = mapped_column(Integer, default=0, index=True)
    last_day: Mapped[str] = mapped_column(String(10), default="")
    total_days: Mapped[int] = mapped_column(Integer, default=0)
    xp_earned: Mapped[int] = mapped_column(Integer, default=0)


class StickyMessage(Base):
    """Sticky message: the bot re-posts it at the bottom of a channel each time someone writes."""
    __tablename__ = "sticky_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    channel_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    title: Mapped[str] = mapped_column(String(100), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    style: Mapped[str] = mapped_column(String(8), default="card")        # card | plain
    mode: Mapped[str] = mapped_column(String(8), default="replace")      # replace (delete the old one) | keep
    color: Mapped[str] = mapped_column(String(9), default="#8F7CFF")
    image_url: Mapped[str] = mapped_column(String(500), default="")
    delay: Mapped[int] = mapped_column(Integer, default=3)               # seconds to wait after the last message
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class InviteJoin(Base):
    """Who invited whom (invite tracking)."""
    __tablename__ = "invite_joins"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    inviter_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    code: Mapped[str] = mapped_column(String(40), default="")
    account_days: Mapped[int] = mapped_column(Integer, default=0)
    left: Mapped[bool] = mapped_column(Boolean, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ScamImage(Base):
    """Fingerprint of a known scam image (perceptual hash)."""
    __tablename__ = "scam_images"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    phash: Mapped[str] = mapped_column(String(32))
    label: Mapped[str] = mapped_column(String(100), default="")
    added_by: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class BotConfig(Base):
    """Global (not per-server) bot settings stored as JSON, e.g. the presence."""
    __tablename__ = "bot_config"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    data: Mapped[str] = mapped_column(Text, default="{}")


class Database:
    def __init__(self, url: str):
        self.url = url
        kwargs = {}
        if url.startswith("mysql"):
            kwargs.update(pool_pre_ping=True, pool_recycle=1800, pool_size=10, max_overflow=10)
        if url.startswith("sqlite+aiosqlite:///") and not url.startswith("sqlite+aiosqlite:///:memory:"):
            path = url.split("///", 1)[1]
            if os.path.dirname(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
        self.engine = create_async_engine(url, **kwargs)
        self.sm = async_sessionmaker(self.engine, expire_on_commit=False, class_=AsyncSession)

    async def init(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(self._add_missing_columns)

    # (table, column, SQL type): columns added after the first release. create_all never alters an existing table.
    NEW_COLUMNS = [("giveaways", "description", "TEXT"), ("giveaways", "required_invites", "INTEGER"),
                   ("giveaways", "created_at", "DATETIME"),
                   ("applications", "lang", "VARCHAR(5)"), ("app_drafts", "lang", "VARCHAR(5)")]

    @classmethod
    def _add_missing_columns(cls, conn) -> None:
        from sqlalchemy import inspect, text
        insp = inspect(conn)
        for table, column, sql_type in cls.NEW_COLUMNS:
            if table in insp.get_table_names() and column not in {c["name"] for c in insp.get_columns(table)}:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type} NULL"))

    def session(self) -> AsyncSession:
        return self.sm()

    async def close(self) -> None:
        await self.engine.dispose()
