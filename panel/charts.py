"""Tiny server-side SVG charts (no JavaScript, no external library)."""
from __future__ import annotations

from html import escape

from markupsafe import Markup

BLUE, GREEN, ORANGE, GRAY, TXT, MUT = "#3b6cf6", "#12b981", "#ff9f5a", "#e3e7f1", "#151a2c", "#8a93a8"


def _nice_max(v: int) -> int:
    """Top of the scale: a multiple of 4 so the 5 grid lines show whole numbers."""
    return max(4, ((int(v) + 3) // 4) * 4)


def line(labels: list[str], values: list[float], w: int = 560, h: int = 230, floor: bool = False, color: str = BLUE, unit: str = "") -> Markup:
    """Area line chart. floor=True zooms on the range of the values (useful for a member count that never starts from 0)."""
    n = len(values)
    vmax, vmin = (max(values), min(values)) if values else (0, 0)
    if floor:
        pad = max(2.0, (vmax - vmin) * 0.25)
        lo, top = max(0.0, vmin - pad), vmax + pad
    else:
        whole = all(float(v).is_integer() for v in values)
        lo, top = 0.0, float(_nice_max(int(vmax + 0.999)) if whole else max(vmax * 1.25, 1))
    span = (top - lo) or 1
    gid = "lg" + color.strip("#")
    l, r, t, b = 38, 14, 14, 30
    iw, ih = w - l - r, h - t - b
    pts = [(l + (iw * i / max(n - 1, 1)), t + ih - ih * (v - lo) / span) for i, v in enumerate(values)]

    whole_ticks = floor or top >= 8 or all(float(v).is_integer() for v in values)

    def tick(v: float) -> str:
        return str(round(v)) if top >= 8 or floor or whole_ticks else f"{v:.1f}"
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" class="chart" preserveAspectRatio="xMidYMid meet"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="{color}" stop-opacity=".22"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>']
    for k in range(5):
        y = t + ih * k / 4
        out.append(f'<line x1="{l}" x2="{w - r}" y1="{y:.1f}" y2="{y:.1f}" stroke="#eef0f6"/><text x="{l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="{MUT}">{tick(lo + span * (4 - k) / 4)}</text>')
    if pts:
        area = f"M{pts[0][0]:.1f},{t + ih} " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in pts) + f" L{pts[-1][0]:.1f},{t + ih} Z"
        out.append(f'<path d="{area}" fill="url(#{gid})"/>')
        out.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
        show_all = n <= 31
        for i, (x, y) in enumerate(pts):
            if i in (0, n - 1) or (show_all and (values[i] or floor)):
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4 if show_all else 3}" fill="#fff" stroke="{color}" stroke-width="2"><title>{escape(labels[i])}: {round(values[i], 1)}{unit}</title></circle>')
    step = max(1, n // 6)
    for i in range(0, n, step):
        out.append(f'<text x="{l + iw * i / max(n - 1, 1):.1f}" y="{h - 8}" text-anchor="middle" font-size="11" fill="{MUT}">{escape(labels[i])}</text>')
    out.append("</svg>")
    return Markup("".join(out))


def bars(labels: list[str], values: list[int], w: int = 420, h: int = 230, color: str = GREEN) -> Markup:
    n = len(values)
    top = _nice_max(max(values) if values else 0)
    l, r, t, b = 30, 8, 16, 34
    iw, ih = w - l - r, h - t - b
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" class="chart" preserveAspectRatio="xMidYMid meet">']
    for k in range(5):
        y = t + ih * k / 4
        out.append(f'<line x1="{l}" x2="{w - r}" y1="{y:.1f}" y2="{y:.1f}" stroke="#eef0f6"/><text x="{l - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="{MUT}">{round(top * (4 - k) / 4)}</text>')
    slot = iw / max(n, 1)
    bw = min(46, slot * 0.55)
    for i, v in enumerate(values):
        x = l + slot * i + (slot - bw) / 2
        bh = ih * v / top
        out.append(f'<rect x="{x:.1f}" y="{t + ih - bh:.1f}" width="{bw:.1f}" height="{max(bh, 0):.1f}" rx="7" fill="{color}"><title>{escape(labels[i])}: {v}</title></rect>')
        if v:
            out.append(f'<text x="{x + bw / 2:.1f}" y="{t + ih - bh - 6:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{TXT}">{v}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" fill="{MUT}">{escape(labels[i][:10])}</text>')
    out.append("</svg>")
    return Markup("".join(out))


def donut(parts: list[tuple[str, int, str]], size: int = 150) -> Markup:
    """parts = [(label, value, color)]. Returns the ring with the total in the middle."""
    total = sum(v for _, v, _ in parts)
    r, c = 52, 2 * 3.14159265 * 52
    out = [f'<svg viewBox="0 0 140 140" width="{size}" height="{size}" role="img" class="donut"><circle cx="70" cy="70" r="{r}" fill="none" stroke="{GRAY}" stroke-width="18"/>']
    off = 0.0
    if total:
        for label, v, col in parts:
            if not v:
                continue
            ln = c * v / total
            out.append(f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="{col}" stroke-width="18" stroke-dasharray="{ln:.2f} {c - ln:.2f}" stroke-dashoffset="{-off:.2f}" transform="rotate(-90 70 70)"><title>{escape(label)}: {v}</title></circle>')
            off += ln
    out.append(f'<text x="70" y="77" text-anchor="middle" font-size="26" font-weight="800" fill="{TXT}">{total}</text></svg>')
    return Markup("".join(out))
