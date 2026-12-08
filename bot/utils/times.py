"""Conversion between Paris time (entered in the panel) and UTC (stored in the database)."""
from __future__ import annotations

from datetime import datetime, timezone

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # pragma: no cover - tzdata manquant
    PARIS = timezone.utc


def paris_input_to_utc(text: str) -> datetime | None:
    """'2026-12-24T18:30' (Paris time) -> naive UTC datetime."""
    text = (text or "").strip().replace(" ", "T")
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt.replace(tzinfo=PARIS).astimezone(timezone.utc).replace(tzinfo=None)


def utc_to_paris_input(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.replace(tzinfo=timezone.utc).astimezone(PARIS).strftime("%Y-%m-%dT%H:%M")


def utc_to_paris_text(dt: datetime | None) -> str:
    if not dt:
        return "—"
    return dt.replace(tzinfo=timezone.utc).astimezone(PARIS).strftime("%d/%m/%Y %H:%M")


def paris_today() -> str:
    """Today's date in Paris time, 'YYYY-MM-DD' (day boundary of streaks and AI limits)."""
    return datetime.now(PARIS).strftime("%Y-%m-%d")


def paris_yesterday() -> str:
    from datetime import timedelta
    return (datetime.now(PARIS) - timedelta(days=1)).strftime("%Y-%m-%d")
