"""Tiny server-side SVG charts (no JavaScript, no external library)."""
from __future__ import annotations

from html import escape

from markupsafe import Markup

BLUE, GREEN, ORANGE, VIOLET, PINK = "var(--c-blue)", "var(--c-green)", "var(--c-orange)", "var(--c-violet)", "var(--c-pink)"
GRAY = "var(--track)"


def _gid(prefix: str, color: str) -> str:
    return prefix + "".join(ch for ch in color if ch.isalnum())


def _num(v):
    """Database drivers can return Decimal (SUM): turn anything numeric into int or float."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return 0
    return int(f) if f == int(f) else f


def _nice_max(v: int) -> int:
    """Top of the scale: a multiple of 4 so the 5 grid lines show whole numbers."""
    return max(4, ((int(v) + 3) // 4) * 4)


def _smooth(pts: list[tuple[float, float]]) -> str:
    """Smooth curve through the points (Catmull-Rom turned into cubic Béziers)."""
    if len(pts) < 3:
        return " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def line(labels: list[str], values: list[float], w: int = 560, h: int = 230, floor: bool = False, color: str = BLUE, unit: str = "") -> Markup:
    """Area line chart. floor=True zooms on the range of the values (useful for a member count that never starts from 0)."""
    values = [_num(v) for v in values]
    n = len(values)
    vmax, vmin = (max(values), min(values)) if values else (0, 0)
    if floor:
        pad = max(2.0, (vmax - vmin) * 0.25)
        lo, top = max(0.0, vmin - pad), vmax + pad
    else:
        whole = all(float(v).is_integer() for v in values)
        lo, top = 0.0, float(_nice_max(int(vmax + 0.999)) if whole else max(vmax * 1.25, 1))
    span = (top - lo) or 1
    gid = _gid("lg", color)
    l, r, t, b = 38, 14, 14, 30
    iw, ih = w - l - r, h - t - b
    pts = [(l + (iw * i / max(n - 1, 1)), t + ih - ih * (v - lo) / span) for i, v in enumerate(values)]

    whole_ticks = floor or top >= 8 or all(float(v).is_integer() for v in values)

    def tick(v: float) -> str:
        return str(round(v)) if top >= 8 or floor or whole_ticks else f"{v:.1f}"
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" class="chart" preserveAspectRatio="xMidYMid meet"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" style="stop-color:{color};stop-opacity:.34"/><stop offset="1" style="stop-color:{color};stop-opacity:0"/></linearGradient></defs>']
    for k in range(5):
        y = t + ih * k / 4
        out.append(f'<line class="gl" x1="{l}" x2="{w - r}" y1="{y:.1f}" y2="{y:.1f}" stroke-dasharray="3 5"/><text class="tx" x="{l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11">{tick(lo + span * (4 - k) / 4)}</text>')
    if pts:
        area = f"M{pts[0][0]:.1f},{t + ih} L{pts[0][0]:.1f},{pts[0][1]:.1f} " + _smooth(pts)[len(f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"):] + f" L{pts[-1][0]:.1f},{t + ih} Z"
        out.append(f'<path d="{area}" fill="url(#{gid})"/>')
        out.append(f'<path class="ln" style="stroke:{color};--lnglow:{color}" d="{_smooth(pts)}" fill="none" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>')
        show_all = n <= 31
        for i, (x, y) in enumerate(pts):
            if i in (0, n - 1) or (show_all and (values[i] or floor)):
                out.append(f'<circle class="pt" cx="{x:.1f}" cy="{y:.1f}" r="{4 if show_all else 3}" style="stroke:{color}" stroke-width="2.5"><title>{escape(labels[i])}: {round(values[i], 1)}{unit}</title></circle>')
    step = max(1, n // 6)
    for i in range(0, n, step):
        out.append(f'<text class="tx" x="{l + iw * i / max(n - 1, 1):.1f}" y="{h - 8}" text-anchor="middle" font-size="11">{escape(labels[i])}</text>')
    out.append("</svg>")
    return Markup("".join(out))


def bars(labels: list[str], values: list[int], w: int = 420, h: int = 230, color: str = GREEN) -> Markup:
    values = [_num(v) for v in values]
    n = len(values)
    top = _nice_max(max(values) if values else 0)
    l, r, t, b = 30, 8, 16, 34
    iw, ih = w - l - r, h - t - b
    gid = _gid("bg", color)
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" class="chart" preserveAspectRatio="xMidYMid meet"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" style="stop-color:{color}"/><stop offset="1" style="stop-color:{color};stop-opacity:.45"/></linearGradient></defs>']
    for k in range(5):
        y = t + ih * k / 4
        out.append(f'<line class="gl" x1="{l}" x2="{w - r}" y1="{y:.1f}" y2="{y:.1f}" stroke-dasharray="3 5"/><text class="tx" x="{l - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="11">{round(top * (4 - k) / 4)}</text>')
    slot = iw / max(n, 1)
    bw = min(46, slot * 0.55)
    for i, v in enumerate(values):
        x = l + slot * i + (slot - bw) / 2
        bh = ih * v / top
        out.append(f'<rect class="bar" x="{x:.1f}" y="{t + ih - bh:.1f}" width="{bw:.1f}" height="{max(bh, 0):.1f}" rx="9" fill="url(#{gid})"><title>{escape(labels[i])}: {v}</title></rect>')
        if v:
            out.append(f'<text class="tv" x="{x + bw / 2:.1f}" y="{t + ih - bh - 6:.1f}" text-anchor="middle" font-size="11" font-weight="700">{v}</text>')
        out.append(f'<text class="tx" x="{x + bw / 2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11">{escape(labels[i][:10])}</text>')
    out.append("</svg>")
    return Markup("".join(out))


def donut(parts: list[tuple[str, int, str]], size: int = 150) -> Markup:
    """parts = [(label, value, color)]. Returns the ring with the total in the middle."""
    parts = [(a, _num(v), c) for a, v, c in parts]
    total = sum(v for _, v, _ in parts)
    sw, gap = 16, 5
    r, c = 52, 2 * 3.14159265 * 52
    out = [f'<svg viewBox="0 0 140 140" width="{size}" height="{size}" role="img" class="donut"><circle class="tr" cx="70" cy="70" r="{r}" fill="none" stroke-width="{sw}"/>']
    off = 0.0
    live = [p for p in parts if p[1]]
    if total:
        for label, v, col in live:
            ln = c * v / total
            if len(live) == 1:
                dash, start, cap = c, 0.0, "butt"
            else:
                dash, start, cap = max(ln - sw - gap, 0.1), off + (sw + gap) / 2, "round"
            out.append(f'<circle class="sg" cx="70" cy="70" r="{r}" fill="none" style="stroke:{col};color:{col}" stroke-width="{sw}" stroke-linecap="{cap}" '
                       f'stroke-dasharray="{dash:.2f} {c - dash:.2f}" stroke-dashoffset="{-start:.2f}" transform="rotate(-90 70 70)"><title>{escape(label)}: {v}</title></circle>')
            off += ln
    out.append(f'<text class="tv" x="70" y="78" text-anchor="middle" font-size="26" font-weight="800">{total}</text></svg>')
    return Markup("".join(out))
