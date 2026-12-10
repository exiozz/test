"""Music: tracks, per-server queue and the yt-dlp helpers.

The queue (`Queue`) is plain Python, with no Discord and no network, so its rules are easy to test.
The yt-dlp parts run in a thread (they block) and are only used by the Music cog.
"""
from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import logging
import os
import random
import re
import shutil
import time
from collections import deque
from dataclasses import dataclass, field

log = logging.getLogger("osbot.music")

LOOP_MODES = ("off", "track", "queue")
URL_RE = re.compile(r"^https?://", re.I)
# Only these sites are accepted for links (yt-dlp knows hundreds, we keep it to the usual ones: fewer surprises, no private network).
ALLOWED_HOSTS = ("youtube.com", "youtu.be", "music.youtube.com", "soundcloud.com", "bandcamp.com", "vimeo.com", "twitch.tv", "mixcloud.com")


# ---------------------------------------------------------------- tracks
@dataclass
class Track:
    key: str                      # stable id of the track ("yt:<id>" or a short hash of the link)
    title: str
    url: str                      # page of the track (the stream link is looked up right before playing: it expires)
    duration: int = 0             # seconds, 0 = unknown
    thumb: str = ""
    uploader: str = ""
    requested_by: int = 0
    requested_name: str = ""
    live: bool = False

    def public(self) -> dict:
        return {"key": self.key, "title": self.title, "url": self.url, "duration": self.duration, "thumb": self.thumb,
                "uploader": self.uploader, "by": self.requested_name}


def key_for(url: str, vid: str | None = None) -> str:
    if not vid:
        m = re.search(r"(?:youtu\.be/|[?&]v=|/shorts/)([\w-]{11})", url)
        vid = m.group(1) if m else None
    if vid and re.fullmatch(r"[\w-]{6,20}", vid) and ("youtube" in url or "youtu.be" in url):
        return f"yt:{vid}"
    return "u:" + hashlib.sha1(url.encode()).hexdigest()[:20]


def fmt_duration(sec: int | float | None) -> str:
    sec = int(sec or 0)
    if sec <= 0:
        return "live"
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def is_url(text: str) -> bool:
    return bool(URL_RE.match(text.strip()))


def host_allowed(url: str) -> bool:
    m = re.match(r"^https?://([^/:?#]+)", url.strip(), re.I)
    if not m:
        return False
    host = m.group(1).lower()
    return any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS)


# ---------------------------------------------------------------- queue
class Queue:
    """Waiting tracks + current one + loop/shuffle rules. `advance()` says what plays next."""

    def __init__(self, max_len: int = 100):
        self.items: deque[Track] = deque()
        self.current: Track | None = None
        self.loop = "off"
        self.max_len = max_len
        self.history: list[Track] = []          # played tracks, used by loop=queue

    def add(self, tracks: list[Track]) -> int:
        """Adds as many tracks as there is room for. Returns how many were added."""
        room = max(0, self.max_len - len(self.items))
        take = tracks[:room]
        self.items.extend(take)
        return len(take)

    def advance(self, skipped: bool = False) -> Track | None:
        """Moves to the next track and returns it (None = nothing left)."""
        prev = self.current
        if prev and self.loop == "track" and not skipped:
            return prev
        if prev:
            self.history.append(prev)
            self.history = self.history[-200:]
        if not self.items and self.loop == "queue" and self.history:
            self.items.extend(self.history)
            self.history = []
        self.current = self.items.popleft() if self.items else None
        return self.current

    def shuffle(self) -> None:
        lst = list(self.items)
        random.shuffle(lst)
        self.items = deque(lst)

    def remove(self, index: int) -> Track | None:
        """index starts at 1 (first waiting track)."""
        if 1 <= index <= len(self.items):
            lst = list(self.items)
            t = lst.pop(index - 1)
            self.items = deque(lst)
            return t
        return None

    def move_to_front(self, index: int) -> bool:
        if 1 <= index <= len(self.items):
            lst = list(self.items)
            t = lst.pop(index - 1)
            self.items = deque([t] + lst)
            return True
        return False

    def clear(self) -> int:
        n = len(self.items)
        self.items.clear()
        return n

    def total_seconds(self) -> int:
        return sum(t.duration for t in self.items)


# ---------------------------------------------------------------- environment checks
def ffmpeg_path() -> str | None:
    """ffmpeg of the machine, otherwise the one shipped by the `imageio-ffmpeg` package (works on hosts without ffmpeg)."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def diagnostics() -> dict:
    def has(mod: str) -> bool:
        try:
            return importlib.util.find_spec(mod) is not None
        except (ImportError, ValueError):
            return False
    ver = None
    if has("yt_dlp"):
        try:
            import yt_dlp.version as v
            ver = v.__version__
        except Exception:
            ver = "?"
    ff = ffmpeg_path()
    cookies = os.getenv("YTDLP_COOKIES", "").strip()
    return {"ytdlp": ver, "ffmpeg": bool(ff), "nacl": has("nacl"), "davey": has("davey"),
            "cookies": bool(cookies and os.path.exists(cookies))}


def voice_ready(d: dict | None = None) -> tuple[bool, str]:
    d = d or diagnostics()
    missing = [n for n, ok in (("yt-dlp", d["ytdlp"]), ("ffmpeg (or imageio-ffmpeg)", d["ffmpeg"]), ("PyNaCl", d["nacl"]), ("davey", d["davey"])) if not ok]
    return (not missing, ", ".join(missing))


# ---------------------------------------------------------------- yt-dlp (blocking, run in a thread)
def _opts(**extra) -> dict:
    o = {"quiet": True, "no_warnings": True, "noplaylist": True, "socket_timeout": 15, "retries": 2, "source_address": "0.0.0.0",
         "skip_download": True, "ignoreerrors": False, "cachedir": False}
    cookies = os.getenv("YTDLP_COOKIES", "").strip()
    if cookies and os.path.exists(cookies):
        o["cookiefile"] = cookies
    o.update(extra)
    return o


def _entry_to_track(e: dict, base_url: str = "") -> Track | None:
    if not e:
        return None
    url = e.get("webpage_url") or e.get("original_url") or e.get("url") or ""
    vid = e.get("id")
    if url and not URL_RE.match(url):
        url = ""
    if not url and vid and (e.get("ie_key") or "").lower().startswith("youtube"):
        url = f"https://www.youtube.com/watch?v={vid}"
    if not url:
        return None
    thumb = e.get("thumbnail") or ""
    if not thumb and e.get("thumbnails"):
        thumb = (e["thumbnails"][-1] or {}).get("url", "")
    if not thumb and vid and "youtube" in url:
        thumb = f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"
    dur = e.get("duration")
    return Track(key=key_for(url, vid), title=str(e.get("title") or "Unknown title")[:300], url=url[:500], duration=int(dur) if dur else 0,
                 thumb=str(thumb)[:500], uploader=str(e.get("uploader") or e.get("channel") or "")[:100],
                 live=bool(e.get("is_live")) or e.get("live_status") == "is_live")


def _search_blocking(query: str, n: int) -> list[Track]:
    import yt_dlp
    with yt_dlp.YoutubeDL(_opts(extract_flat="in_playlist")) as y:
        info = y.extract_info(f"ytsearch{n}:{query}", download=False)
    out = [_entry_to_track(e) for e in (info or {}).get("entries", []) if e]
    return [t for t in out if t]


def _resolve_blocking(link: str, max_items: int) -> list[Track]:
    """A link to one track or to a playlist -> list of tracks (playlist = flat, so it is fast)."""
    import yt_dlp
    with yt_dlp.YoutubeDL(_opts(extract_flat="in_playlist", noplaylist=False, playlistend=max_items)) as y:
        info = y.extract_info(link, download=False)
    if not info:
        return []
    if info.get("entries") is not None:
        out = [_entry_to_track(e) for e in info["entries"] if e]
        return [t for t in out if t][:max_items]
    t = _entry_to_track(info)
    return [t] if t else []


CACHE_DIR = os.getenv("MUSIC_CACHE", os.path.join("data", "music_cache"))
CACHE_MAX_MB = 400
CACHE_MAX_AGE = 12 * 3600


def _clean_cache(keep: str = "") -> None:
    """Old or too many downloaded songs are deleted (the folder is only a convenience: replaying a song is instant)."""
    try:
        files = []
        for n in os.listdir(CACHE_DIR):
            f = os.path.join(CACHE_DIR, n)
            if os.path.isfile(f):
                files.append((os.path.getmtime(f), os.path.getsize(f), f))
        now = time.time()
        files.sort()
        total = sum(sz for _m, sz, _f in files)
        for m, sz, f in files:
            if f == keep:
                continue
            if now - m > CACHE_MAX_AGE or total > CACHE_MAX_MB * 1024 * 1024:
                try:
                    os.remove(f)
                    total -= sz
                except OSError:
                    pass
    except OSError:
        pass


def _stream_blocking(url: str) -> dict:
    """Downloads the audio with yt-dlp (it knows how to talk to YouTube) and returns the local file.
    Giving ffmpeg the raw stream address often ends in "403 Forbidden", and downloading also makes a replay instant."""
    import yt_dlp
    os.makedirs(CACHE_DIR, exist_ok=True)
    opts = _opts(format="bestaudio/best", noplaylist=True, skip_download=False, max_filesize=120 * 1024 * 1024,
                 outtmpl=os.path.join(CACHE_DIR, "%(extractor)s-%(id)s.%(ext)s"), overwrites=False, continuedl=True)
    with yt_dlp.YoutubeDL(opts) as y:
        info = y.extract_info(url, download=True)
        if info and info.get("entries"):
            info = next((e for e in info["entries"] if e), None)
        if not info:
            raise RuntimeError("no audio stream found")
        path = ""
        for d in info.get("requested_downloads") or []:
            path = d.get("filepath") or d.get("_filename") or path
        if not path:
            path = y.prepare_filename(info)
    if not path or not os.path.exists(path):
        raise RuntimeError("the download did not produce a file")
    os.utime(path, None)
    _clean_cache(keep=path)
    return {"file": path, "url": info.get("url") or "", "headers": info.get("http_headers") or {}, "duration": int(info.get("duration") or 0),
            "title": info.get("title") or "", "thumb": info.get("thumbnail") or ""}


class MusicError(Exception):
    """Something users can understand (shown as is)."""


def explain(e: Exception) -> str:
    t = str(e).lower()
    if "sign in" in t or "confirm you" in t and "bot" in t:
        return "YouTube asks this server to prove it is not a bot. The owner can fix it with a cookies file (YTDLP_COOKIES)."
    if "private" in t or "members-only" in t or "members only" in t:
        return "That video is private or for members only."
    if "unavailable" in t or "not available" in t or "removed" in t or "terminated" in t:
        return "That video is not available."
    if "age" in t and "restrict" in t:
        return "That video is age-restricted."
    if "unsupported url" in t:
        return "I can't read that link."
    if "no module named" in t and "yt_dlp" in t:
        return "yt-dlp is not installed on the host."
    return "I couldn't get that track. Try another one."


async def search(query: str, n: int = 6) -> list[Track]:
    try:
        return await asyncio.to_thread(_search_blocking, query.strip()[:200], max(1, min(n, 10)))
    except Exception as e:
        log.warning("search failed: %s", e)
        raise MusicError(explain(e)) from None


async def resolve(query: str, max_items: int = 50) -> list[Track]:
    """Free text -> best result; link -> track or playlist."""
    query = query.strip()[:500]
    if is_url(query):
        if not host_allowed(query):
            raise MusicError("I only read links from YouTube, SoundCloud, Bandcamp, Vimeo, Twitch and Mixcloud.")
        try:
            tracks = await asyncio.to_thread(_resolve_blocking, query, max_items)
        except Exception as e:
            log.warning("resolve failed: %s", e)
            raise MusicError(explain(e)) from None
        if not tracks:
            raise MusicError("Nothing playable found at that link.")
        return tracks
    found = await search(query, 1)
    if not found:
        raise MusicError("No result for that search.")
    return found[:1]


async def stream(url: str) -> dict:
    try:
        return await asyncio.to_thread(_stream_blocking, url)
    except Exception as e:
        log.warning("stream failed for %s: %s", url, e)
        raise MusicError(explain(e)) from None
