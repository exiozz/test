"""Generate a standalone HTML transcript of a channel (ticket)."""
from __future__ import annotations

import html
import re

import discord

from .. import ui

CSS = """
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:#0b0b1f;color:#e6e8ff;font:15px/1.5 system-ui,Segoe UI,sans-serif}
header{padding:28px 32px;background:linear-gradient(135deg,#14143a,#2a1a5e);border-bottom:1px solid #3a3a8a}
header h1{margin:0 0 6px;font-size:22px}header p{margin:0;color:#aab;font-size:13px}
main{max-width:900px;margin:0 auto;padding:20px 24px 60px}
.msg{display:flex;gap:12px;padding:8px 0}.msg img.av{width:40px;height:40px;border-radius:50%;flex:none;background:#222}
.who{font-weight:600}.bot{background:#5865f2;color:#fff;font-size:10px;padding:1px 5px;border-radius:4px;margin-left:6px}
.time{color:#7c80a8;font-size:12px;margin-left:8px;font-weight:400}.body{white-space:pre-wrap;word-wrap:anywhere}
.att a{color:#8fb3ff}.card{border-left:3px solid #8f7cff;background:#14143a;padding:8px 12px;margin-top:4px;border-radius:4px}
.att img{max-width:360px;max-height:260px;border-radius:6px;display:block;margin-top:4px}
"""


def _fmt(text: str) -> str:
    t = html.escape(text or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", t)
    t = re.sub(r"^#{1,3} (.+)$", r"<b>\1</b>", t, flags=re.M)
    return t


async def build_transcript(channel: discord.TextChannel, title: str, meta: str) -> tuple[str, int]:
    rows: list[str] = []
    count = 0
    async for m in channel.history(limit=None, oldest_first=True):
        count += 1
        body = m.clean_content
        extra = ui.extract_text(m.components) if m.flags.components_v2 else ""
        parts = []
        if body:
            parts.append(f'<div class="body">{_fmt(body)}</div>')
        if extra:
            parts.append(f'<div class="card body">{_fmt(extra)}</div>')
        for e in m.embeds:
            txt = "\n".join(x for x in (e.title, e.description) if x)
            if txt:
                parts.append(f'<div class="card body">{_fmt(txt)}</div>')
        for a in m.attachments:
            url = html.escape(a.url, quote=True)
            if (a.content_type or "").startswith("image/"):
                parts.append(f'<div class="att"><a href="{url}"><img src="{url}" loading="lazy"></a></div>')
            else:
                parts.append(f'<div class="att">📎 <a href="{url}">{html.escape(a.filename)}</a></div>')
        if not parts:
            continue
        bot = '<span class="bot">BOT</span>' if m.author.bot else ""
        rows.append(
            f'<div class="msg"><img class="av" src="{html.escape(m.author.display_avatar.url, quote=True)}">'
            f'<div><span class="who">{html.escape(m.author.display_name)}</span>{bot}'
            f'<span class="time">{m.created_at.strftime("%d/%m/%Y %H:%M")} UTC</span>{"".join(parts)}</div></div>')
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>{html.escape(title)}</title><style>{CSS}</style></head><body>'
           f'<header><h1>{html.escape(title)}</h1><p>{html.escape(meta)} • {count} message(s)</p></header>'
           f'<main>{"".join(rows)}</main></body></html>')
    return doc, count
