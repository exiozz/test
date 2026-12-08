"""Generates the role icons (256x256 PNG, round badge + white symbol) into bot/assets/role_icons/.

Run:  python tools/make_role_icons.py      (needs `rsvg-convert`)
Edit the colors / shapes below, run it again, then use /role-icons apply on Discord.
"""
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "bot" / "assets" / "role_icons"
W = "#ffffff"

# key -> (light color, dark color, symbol drawn in white on a 256x256 canvas; {c} = badge color for cut-outs)
ICONS = {
    "os'bot": ("#A79BFF", "#6F5DF0", f'''
        <path fill="{W}" fill-rule="evenodd" d="M150 62A70 70 0 1 0 196 158A58 58 0 0 1 150 62Z"/>
        <path fill="{W}" d="M186 70l5 13 13 5-13 5-5 13-5-13-13-5 13-5z"/>'''),
    "founder": ("#FFD36B", "#F29A1F", f'''
        <path fill="{W}" d="M62 166L54 92l40 32 34-50 34 50 40-32-8 74z"/>
        <rect fill="{W}" x="62" y="176" width="132" height="16" rx="8"/>'''),
    "os'developer": ("#6F82C9", "#394A8F", f'''
        <g fill="none" stroke="{W}" stroke-width="17" stroke-linecap="round" stroke-linejoin="round">
        <polyline points="98,90 60,128 98,166"/><polyline points="158,90 196,128 158,166"/><line x1="140" y1="82" x2="116" y2="174"/></g>'''),
    "administrator": ("#B58BFF", "#7A45E8", f'''
        <path fill="{W}" d="M128 56L192 80V126C192 164 166 192 128 206C90 192 64 164 64 126V80Z"/>
        <path fill="{{c}}" d="M128 94l10.5 21.5 23.5 3.4-17 16.6 4 23.5-21-11-21 11 4-23.5-17-16.6 23.5-3.4z"/>'''),
    "moderator": ("#9C86F4", "#6445DB", f'''
        <path fill="{W}" d="M128 56L192 80V126C192 164 166 192 128 206C90 192 64 164 64 126V80Z"/>
        <polyline fill="none" stroke="{{c}}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" points="98,130 120,152 160,106"/>'''),
    "trial moderator": ("#B6A6F6", "#7E68E0", f'''
        <defs><clipPath id="h"><rect x="0" y="0" width="128" height="256"/></clipPath></defs>
        <path fill="{W}" clip-path="url(#h)" d="M128 56L192 80V126C192 164 166 192 128 206C90 192 64 164 64 126V80Z"/>
        <path fill="none" stroke="{W}" stroke-width="12" stroke-linejoin="round" d="M128 56L192 80V126C192 164 166 192 128 206C90 192 64 164 64 126V80Z"/>'''),
    "support": ("#A79FC8", "#6F6794", f'''
        <path fill="none" stroke="{W}" stroke-width="14" stroke-linecap="round" d="M70 138V124a58 58 0 0 1 116 0V138"/>
        <rect fill="{W}" x="58" y="128" width="30" height="54" rx="14"/><rect fill="{W}" x="168" y="128" width="30" height="54" rx="14"/>
        <path fill="none" stroke="{W}" stroke-width="10" stroke-linecap="round" d="M184 180q0 24-38 28"/>
        <circle fill="{W}" cx="138" cy="208" r="10"/>'''),
    "contributor": ("#FF6FA8", "#D8246F", f'''
        <path fill="{W}" d="M128 196C64 154 56 108 86 88C108 74 128 90 128 104C128 90 148 74 170 88C200 108 192 154 128 196Z"/>'''),
    "vip": ("#FFE066", "#EDB60F", f'''
        <path fill="{W}" d="M90 88H166L200 126L128 200L56 126Z"/>
        <g fill="none" stroke="{{c}}" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" opacity=".85">
        <path d="M56 126H200"/><path d="M90 88L108 126L128 200L148 126L166 88"/><path d="M108 126H148"/></g>'''),
    "os'booster": ("#C07CFF", "#8A3DF0", f'''
        <path fill="{W}" d="M146 54L84 142H122L108 202L174 112H136Z"/>'''),
    "dreamer": ("#8EC5FF", "#4D8FE8", f'''
        <g fill="{W}"><circle cx="100" cy="150" r="30"/><circle cx="136" cy="126" r="42"/><circle cx="172" cy="152" r="28"/>
        <rect x="100" y="150" width="72" height="30" rx="2"/><rect x="100" y="150" width="72" height="30"/>
        <path d="M192 62l5 13 13 5-13 5-5 13-5-13-13-5 13-5z"/><path d="M78 82l3.5 9 9 3.5-9 3.5-3.5 9-3.5-9-9-3.5 9-3.5z"/></g>'''),
    "bot": ("#9AA3B5", "#5B6478", f'''
        <line x1="128" y1="52" x2="128" y2="84" stroke="{W}" stroke-width="12" stroke-linecap="round"/><circle fill="{W}" cx="128" cy="50" r="12"/>
        <rect fill="{W}" x="62" y="86" width="132" height="98" rx="28"/><rect fill="{W}" x="46" y="116" width="14" height="38" rx="7"/><rect fill="{W}" x="196" y="116" width="14" height="38" rx="7"/>
        <circle fill="{{c}}" cx="102" cy="128" r="13"/><circle fill="{{c}}" cx="154" cy="128" r="13"/>
        <rect fill="{{c}}" x="104" y="154" width="48" height="10" rx="5"/>'''),
    "unverified": ("#A0A7B4", "#646C7B", f'''
        <path fill="none" stroke="{W}" stroke-width="16" stroke-linecap="round" d="M96 112V96a32 32 0 0 1 64 0V112"/>
        <rect fill="{W}" x="76" y="108" width="104" height="82" rx="18"/>
        <circle fill="{{c}}" cx="128" cy="140" r="11"/><rect fill="{{c}}" x="123" y="140" width="10" height="28" rx="5"/>'''),
    "verified": ("#5FDB8A", "#25A25A", f'''
        <polyline fill="none" stroke="{W}" stroke-width="24" stroke-linecap="round" stroke-linejoin="round" points="76,132 114,170 184,92"/>'''),
}


def svg(key: str) -> str:
    light, dark, body = ICONS[key]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{dark}"/></linearGradient></defs>
<circle cx="128" cy="128" r="124" fill="url(#g)"/>{body.replace("{c}", dark)}</svg>'''


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for key in ICONS:
        name = key.replace("'", "").replace(" ", "_")
        png = OUT / f"{name}.png"
        subprocess.run(["rsvg-convert", "-w", "256", "-h", "256", "-o", str(png)], input=svg(key).encode(), check=True)
        print(png.name, png.stat().st_size // 1024, "KB")
