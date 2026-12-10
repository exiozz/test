"""Build and check a message / embed that the bot publishes on request (used by /say, /embed and the panel page "Publish").

Nothing is stored anywhere: the bot just carries the message.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

import discord

COLOR_RE = re.compile(r"#?([0-9a-fA-F]{6})")
LIMITS = {"title": 256, "description": 4096, "footer": 2048, "author": 256, "fname": 256, "fvalue": 1024, "text": 2000}
MAX_FIELDS = 5


def clean_url(raw: str | None) -> str | None:
    """Only https links (Discord refuses the others)."""
    raw = (raw or "").strip()
    return raw if re.fullmatch(r"https://[^\s]{3,1900}", raw) else None


def color_of(raw: str | None, default: int = 0x8F7CFF) -> int:
    m = COLOR_RE.fullmatch((raw or "").strip())
    return int(m.group(1), 16) if m else default


def build(*, title: str = "", description: str = "", color: str | None = None, url: str = "", image: str = "", thumbnail: str = "",
          footer: str = "", author: str = "", fields: list[tuple[str, str, bool]] | None = None, timestamp: bool = False) -> tuple[discord.Embed | None, str | None]:
    """Returns (embed, error). embed is None when nothing was filled in. error is a short English sentence."""
    title, description, footer, author = (title or "").strip(), (description or "").strip(), (footer or "").strip(), (author or "").strip()
    fields = [(n.strip(), v.strip(), bool(i)) for n, v, i in (fields or []) if n.strip() and v.strip()][:MAX_FIELDS]
    for label, bad in (("Image", image and not clean_url(image)), ("Thumbnail", thumbnail and not clean_url(thumbnail)), ("Title link", url and not clean_url(url))):
        if bad:
            return None, f"{label}: the link must start with https://"
    if not (title or description or footer or author or fields or image or thumbnail):
        return None, None
    for key, value in (("title", title), ("description", description), ("footer", footer), ("author", author)):
        if len(value) > LIMITS[key]:
            return None, f"The {key} is too long (max {LIMITS[key]} characters)."
    for n, v, _ in fields:
        if len(n) > LIMITS["fname"] or len(v) > LIMITS["fvalue"]:
            return None, f"A field is too long (name max {LIMITS['fname']}, text max {LIMITS['fvalue']})."
    if len(title) + len(description) + len(footer) + len(author) + sum(len(n) + len(v) for n, v, _ in fields) > 6000:
        return None, "The embed is too long (Discord allows 6000 characters in total)."
    emb = discord.Embed(title=title or None, description=description or None, color=color_of(color),
                        url=clean_url(url) if title else None)
    if author:
        emb.set_author(name=author)
    for n, v, inline in fields:
        emb.add_field(name=n, value=v, inline=inline)
    if clean_url(image):
        emb.set_image(url=clean_url(image))
    if clean_url(thumbnail):
        emb.set_thumbnail(url=clean_url(thumbnail))
    if footer:
        emb.set_footer(text=footer)
    if timestamp:
        emb.timestamp = datetime.now(timezone.utc)
    return emb, None


def can_post(member: discord.Member, channel: discord.abc.GuildChannel, embed: bool) -> bool:
    """The person must be allowed to write there themselves: the bot never lends its rights to write somewhere they could not."""
    p = channel.permissions_for(member)
    return p.view_channel and p.send_messages and (p.embed_links or not embed)


def mentions(allowed: bool, member: discord.Member | None = None) -> discord.AllowedMentions:
    """Mentions are off unless asked for; @everyone / @here and role pings also need the matching right of the person."""
    if not allowed:
        return discord.AllowedMentions.none()
    can_all = member is None or member.guild_permissions.mention_everyone
    return discord.AllowedMentions(everyone=can_all, roles=can_all, users=True)
