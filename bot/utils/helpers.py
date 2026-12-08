"""Petites fonctions utilitaires."""
import re
import unicodedata
from datetime import datetime, timezone

_DUR = re.compile(r"(\d+)\s*([smhdw])", re.I)
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


def parse_duration(text: str | None) -> int | None:
    """'1h30m' -> 5400 secondes. Retourne None si le texte est vide ou invalide."""
    if not text:
        return None
    text = text.strip().lower()
    if text.isdigit():
        return int(text) * 60  # un nombre seul = minutes
    parts = _DUR.findall(text)
    if not parts or "".join(f"{n}{u}" for n, u in parts) != re.sub(r"\s+", "", text):
        return None
    return sum(int(n) * _UNITS[u.lower()] for n, u in parts)


def fmt_duration(seconds: int | None) -> str:
    if not seconds:
        return "définitif"
    out = []
    for name, size in (("j", 86400), ("h", 3600), ("min", 60), ("s", 1)):
        if seconds >= size:
            out.append(f"{seconds // size}{name}")
            seconds %= size
    return " ".join(out) or "0s"


def ts(dt: datetime, style: str = "R") -> str:
    """Horodatage Discord (<t:...>) depuis un datetime UTC naïf ou aware."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return f"<t:{int(dt.timestamp())}:{style}>"


def trunc(text: str, n: int) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 1] + "…"


def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def slug(text: str) -> str:
    text = _ascii(text)
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:90] or "x"


def channel_name(text: str, fallback: str = "user") -> str:
    text = _ascii(text)
    s = re.sub(r"[^a-z0-9_-]+", "-", text.lower()).strip("-")
    return s[:40] or fallback


def parse_color(value: str | None, default: int = 0x8F7CFF) -> int:
    try:
        return int((value or "").lstrip("#"), 16)
    except ValueError:
        return default
