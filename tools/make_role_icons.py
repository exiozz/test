"""Generates the role icons in the Os'Studio neon style (white outline + blue glow + small sparkle).

Run:  python tools/make_role_icons.py      (needs `rsvg-convert`)
Output: bot/assets/role_icons/<role>.png (256x256, transparent). Founder and Dreamer (member) are the original logos.
Edit a shape below, run it again, then use /role-icons apply on Discord.
"""
import math
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "bot" / "assets" / "role_icons"

DEFS = ('<defs><filter id="b18" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="18"/></filter>'
        '<filter id="b8" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>'
        '<filter id="b3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter></defs>')
SPARK = ('<g filter="url(#b8)" opacity=".9"><path d="M402 78 L408.8 111.2 L442 118 L408.8 124.8 L402 158 L395.2 124.8 L362 118 L395.2 111.2 Z" fill="#9fb6ff"/></g>'
         '<path d="M402 84 L407.78 112.22 L436 118 L407.78 123.78 L402 152 L396.22 123.78 L368 118 L396.22 112.22 Z" fill="#ffffff"/>')


def star(cx, cy, r, inner=0.42):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * inner
        pts.append(f"{cx + rr * math.cos(a):.1f} {cy + rr * math.sin(a):.1f}")
    return "M" + " L".join(pts) + " Z"


KEEP = {"founder", "dreamer"}   # original logos, already in the folder: never overwritten
SHIELD = "M256 128 L390 180 V282 C390 354 334 402 256 430 C178 402 122 354 122 282 V180 Z"

# role -> list of SVG elements (no fill/stroke attributes needed: they are given by the groups)
GLYPHS = {
    "founder": '<path d="M104 364 L86 196 L184 272 L256 150 L328 272 L426 196 L408 364 Z"/><path d="M118 418 H394"/>',
    "dreamer": '<circle cx="236" cy="196" r="62"/><path d="M100 412 C100 318 160 290 236 290 C312 290 372 318 372 412 Z"/>',
    "os'bot": '<path d="M296 134 A138 138 0 1 0 408 340 A112 112 0 0 1 296 134 Z"/>',
    "os'developer": '<path d="M196 196 L106 284 L196 372"/><path d="M316 196 L406 284 L316 372"/><path d="M280 168 L232 400"/>',
    "administrator": f'<path d="{SHIELD}"/><path d="{star(256, 288, 58)}"/>',
    "moderator": f'<path d="{SHIELD}"/><path d="M190 286 L240 336 L326 236"/>',
    "trial moderator": f'<path d="{SHIELD}"/><circle cx="256" cy="288" r="56"/><path d="M256 256 V288 H282"/>',
    "support": ('<path d="M130 292 V262 A126 126 0 0 1 382 262 V292"/><rect x="108" y="270" width="52" height="98" rx="22"/>'
                '<rect x="352" y="270" width="52" height="98" rx="22"/><path d="M378 368 Q378 424 304 428"/>'),
    "contributor": '<path d="M256 418 C120 332 108 232 160 196 C204 168 256 194 256 234 C256 194 308 168 352 196 C404 232 392 332 256 418 Z"/>',
    "vip": '<path d="M168 192 H344 L416 282 L256 424 L96 282 Z"/><path d="M96 282 H416"/><path d="M168 192 L206 282 L256 424"/><path d="M344 192 L306 282 L256 424"/>',
    "os'booster": '<path d="M292 130 L166 294 H246 L220 420 L352 246 H274 Z"/>',
    "bot": ('<rect x="120" y="196" width="272" height="188" rx="46"/><path d="M256 196 V146"/><circle cx="256" cy="130" r="16"/>'
            '<circle cx="204" cy="282" r="22"/><circle cx="308" cy="282" r="22"/><path d="M218 340 H294"/>'
            '<path d="M94 262 V318"/><path d="M418 262 V318"/>'),
    "unverified": ('<rect x="140" y="254" width="232" height="168" rx="36"/><path d="M196 254 V212 A60 60 0 0 1 316 212 V254"/>'
                   '<circle cx="256" cy="322" r="18"/><path d="M256 340 V374"/>'),
    "verified": '<circle cx="256" cy="284" r="142"/><path d="M188 288 L240 340 L332 232"/>',
}


def svg(key: str) -> str:
    g = GLYPHS[key]
    layer = lambda stroke, w, op, f: (f'<g fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" '
                                      f'opacity="{op}"{f" filter=\"url(#{f})\"" if f else ""}>{g}</g>')
    body = (layer("#7f96ff", 40, 0.75, "b18") + layer("#b4c8ff", 30, 0.9, "b8") + layer("#e4edff", 22, 0.95, "b3")
            + layer("#ffffff", 13, 1, None))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">{DEFS}{body}{SPARK}</svg>'


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for key in GLYPHS:
        if key in KEEP:
            continue
        png = OUT / (key.replace("'", "").replace(" ", "_") + ".png")
        subprocess.run(["rsvg-convert", "-w", "256", "-h", "256", "-o", str(png)], input=svg(key).encode(), check=True)
        print(png.name, png.stat().st_size // 1024, "KB")
