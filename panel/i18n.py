"""FR/EN switch for the web panel.

The panel is written in English. When the visitor picks French, the finished HTML page is translated
with the dictionary in i18n_fr.py (text, placeholders, tooltips). A sentence that is not in the
dictionary simply stays in English, so nothing can break: to add a translation, add one line to i18n_fr.py.
"""
from __future__ import annotations

import html
import re

from .i18n_fr import FR
from .i18n_fr_extra import FR_EXTRA

FR.update(FR_EXTRA)

_WS = re.compile(r"\s+")
_NODE = re.compile(r">([^<>]+)<")
_ATTR = re.compile(r'(\b(?:placeholder|title|alt|aria-label)=")([^"]*)(")')
_SCRIPT = re.compile(r"(<script[^>]*>)(.*?)(</script>)", re.S)
_STR = re.compile(r"""(['"])((?:(?!\1)[^\\\n]){3,200})\1""")

EXACT: dict[str, str] = {}
LONG: dict[str, str] = {}           # sentences that can be replaced inside a longer text
PATTERNS: list[tuple[re.Pattern, str]] = []   # sentences with {variables}
RULES = [(re.compile(r"(\d[\d,]*) members\b"), r"\1 membres"), (re.compile(r"^Error (\d+)"), r"Erreur \1"),
         (re.compile(r"^Application #(\d+)"), r"Candidature #\1"),
         (re.compile(r"^(\d[\d,.]*(?: h)?) in total$"), r"\1 au total"),
         (re.compile(r"^(\d+) joined · (\d+) left$"), r"\1 arrivées · \2 départs"),
         (re.compile(r"^of (\d+) MB$"), r"sur \1 Mo"), (re.compile(r"^(\d+) server\(s\)$"), r"\1 serveur(s)"),
         (re.compile(r"^(\d+) MB$"), r"\1 Mo")]


def _build() -> None:
    for en, fr in FR.items():
        if "{" in en and "}" in en:
            names = re.findall(r"\{[^{}]*\}", en)
            pat = re.escape(en)
            repl = fr
            for i, n in enumerate(dict.fromkeys(names), 1):
                pat = pat.replace(re.escape(n), f"(?P<v{i}>.+?)")
                repl = repl.replace(n, f"\\g<v{i}>")
            try:
                PATTERNS.append((re.compile("^" + pat + "$"), repl))
            except re.error:
                pass
            continue
        EXACT[en] = fr
        if len(en) >= 14:
            LONG[en] = fr


_build()
_LONG_RE = re.compile("|".join(re.escape(k) for k in sorted(LONG, key=len, reverse=True))) if LONG else None


def _core(core: str) -> str:
    """Translate a whitespace-normalised sentence; returns it unchanged if unknown."""
    if core in EXACT:
        return EXACT[core]
    for pat, repl in PATTERNS:
        m = pat.match(core)
        if m:      # the variable parts (e.g. a channel label) are translated too
            return re.sub(r"\\g<(v\d+)>", lambda g: _core(m.group(g.group(1))), repl)
    out = _LONG_RE.sub(lambda m: LONG[m.group(0)], core) if _LONG_RE else core
    for rx, repl in RULES:
        out = rx.sub(repl, out)
    if out == core and " • " in core:           # "Devlogs • Os'Gestion" (page titles)
        out = " • ".join(_core(p) for p in core.split(" • "))
    return out


def tr(text: str) -> str:
    """Translate one piece of text (keeps the spaces around it)."""
    raw = html.unescape(text)
    core = _WS.sub(" ", raw).strip()
    if not core or not re.search(r"[A-Za-z]{2}", core):
        return text
    out = _core(core)
    if out == core:
        return text
    lead = raw[: len(raw) - len(raw.lstrip())]
    tail = raw[len(raw.rstrip()):]
    return html.escape(lead + out + tail, quote=False)


def _lit(s: re.Match) -> str:
    """A quoted string inside a <script> (only exact known sentences are translated)."""
    q, body = s.group(1), s.group(2)
    t = EXACT.get(body)
    if t is None:
        return s.group(0)
    return q + t.replace("\\", "\\\\").replace(q, "\\" + q) + q


def to_french(page: str) -> str:
    parts = _SCRIPT.split(page)       # [html, <script>, body, </script>, html, ...]
    out = []
    for i, chunk in enumerate(parts):
        if i % 4 == 2:
            out.append(_STR.sub(_lit, chunk))
            continue
        if i % 4 in (1, 3):
            out.append(chunk)
            continue
        chunk = _ATTR.sub(lambda m: m.group(1) + tr(m.group(2)) + m.group(3), chunk)
        out.append(_NODE.sub(lambda m: ">" + tr(m.group(1)) + "<", chunk))
    return "".join(out)
