"""Base de données (SQLAlchemy async) : MySQL/MariaDB en production, SQLite pour tester."""
import json
import os
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, Text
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
    """Une action de modération (warn, ban, kick, timeout...). Les warns restent `active` tant qu'ils ne sont pas retirés."""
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
    """Sanctions temporaires à lever automatiquement (ban temporaire)."""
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
    """Pré-ticket : salon temporaire où le bot pose les questions une par une."""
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
    """Préférences sauvegardées d'un membre pour ses salons vocaux (nom, limite, blacklist...)."""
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
    title: Mapped[str] = mapped_column(String(100), default="Choisis tes rôles")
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
    host_id: Mapped[int] = mapped_column(BigInteger)
    winners: Mapped[int] = mapped_column(Integer, default=1)
    required_role: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    ended: Mapped[bool] = mapped_column(Boolean, default=False)
    winner_ids: Mapped[str] = mapped_column(Text, default="[]")


class GiveawayEntry(Base):
    __tablename__ = "giveaway_entries"
    giveaway_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)


class DevlogPost(Base):
    """Un devlog / patch note : brouillon, programmé ou publié."""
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
    """Annonce programmée (une fois ou répétée)."""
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


class StarPost(Base):
    """Message mis en avant par le starboard."""
    __tablename__ = "star_posts"
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    message_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    channel_id: Mapped[int] = mapped_column(BigInteger)
    author_id: Mapped[int] = mapped_column(BigInteger)
    board_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    stars: Mapped[int] = mapped_column(Integer, default=0)


class SocialFeed(Base):
    """Une chaîne / un flux suivi (YouTube, Twitch, flux RSS pour TikTok...)."""
    __tablename__ = "social_feeds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    kind: Mapped[str] = mapped_column(String(10))  # youtube | twitch | rss
    ref: Mapped[str] = mapped_column(String(300))  # id de chaîne / login / URL du flux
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

    @property
    def qa(self) -> list[dict]:
        try:
            return json.loads(self.answers or "[]")
        except ValueError:
            return []


class AppDraft(Base):
    """Candidature en cours de rédaction dans un salon temporaire."""
    __tablename__ = "app_drafts"
    channel_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    type_key: Mapped[str] = mapped_column(String(64))
    step: Mapped[int] = mapped_column(Integer, default=0)
    answers: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Appeal(Base):
    """Demande d'appel d'une sanction."""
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


class InviteJoin(Base):
    """Qui a invité qui (suivi des invitations)."""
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
    """Empreinte d'une image d'arnaque connue (hash perceptuel)."""
    __tablename__ = "scam_images"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, index=True)
    phash: Mapped[str] = mapped_column(String(32))
    label: Mapped[str] = mapped_column(String(100), default="")
    added_by: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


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

    def session(self) -> AsyncSession:
        return self.sm()

    async def close(self) -> None:
        await self.engine.dispose()
