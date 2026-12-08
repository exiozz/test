"""Messages en composants Discord V2 (Container, Section, TextDisplay, MediaGallery...)."""
from __future__ import annotations

import discord

BRAND = 0x8F7CFF
OK = 0x57F287
WARN = 0xFEE75C
BAD = 0xED4245
INFO = 0x5865F2
MOON = 0xBFD6FF


def button(label: str | None, custom_id: str, style=discord.ButtonStyle.secondary, emoji: str | None = None,
           disabled: bool = False) -> discord.ui.Button:
    return discord.ui.Button(label=label, custom_id=custom_id, style=style, emoji=emoji, disabled=disabled)


def link_button(label: str, url: str, emoji: str | None = None) -> discord.ui.Button:
    return discord.ui.Button(label=label, url=url, style=discord.ButtonStyle.link, emoji=emoji)


def card(title: str | None = None, *lines: str, color: int = BRAND, thumbnail: str | None = None,
         image: str | None = None, footer: str | None = None, buttons: list | None = None,
         rows: list | None = None, items: list | None = None) -> discord.ui.LayoutView:
    """Construit un message V2 propre : titre, texte, miniature, image, boutons.

    `buttons` : une seule rangée de boutons. `rows` : plusieurs rangées (listes de boutons / select).
    `items` : composants V2 supplémentaires ajoutés avant les boutons.
    """
    view = discord.ui.LayoutView(timeout=None)
    c = discord.ui.Container(accent_colour=color)
    body = "\n".join(l for l in lines if l)
    head = f"## {title}" if title else ""
    if thumbnail and (head or body):
        c.add_item(discord.ui.Section(*(t for t in (head, body) if t), accessory=discord.ui.Thumbnail(thumbnail)))
    else:
        if head:
            c.add_item(discord.ui.TextDisplay(head))
        if body:
            c.add_item(discord.ui.TextDisplay(body))
    for it in items or []:
        c.add_item(it)
    if image:
        c.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(image)))
    all_rows = list(rows or [])
    if buttons:
        all_rows.append(buttons)
    if all_rows:
        c.add_item(discord.ui.Separator(visible=False))
    for r in all_rows:
        c.add_item(discord.ui.ActionRow(*r))
    if footer:
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.TextDisplay(f"-# {footer}"))
    view.add_item(c)
    return view


def ok(text: str, title: str | None = None) -> discord.ui.LayoutView:
    return card(title, f"✅ {text}", color=OK)


def err(text: str, title: str | None = None) -> discord.ui.LayoutView:
    return card(title, f"❌ {text}", color=BAD)


def warn(text: str, title: str | None = None) -> discord.ui.LayoutView:
    return card(title, f"⚠️ {text}", color=WARN)


async def reply(interaction: discord.Interaction, view: discord.ui.LayoutView, ephemeral: bool = True, **kw) -> None:
    """Répond (ou fait un followup) à une interaction avec un message V2."""
    if interaction.response.is_done():
        await interaction.followup.send(view=view, ephemeral=ephemeral, **kw)
    else:
        await interaction.response.send_message(view=view, ephemeral=ephemeral, **kw)


def extract_text(components) -> str:
    """Récupère le texte d'un message V2 (pour les transcriptions)."""
    out: list[str] = []

    def walk(c):
        content = getattr(c, "content", None)
        if isinstance(content, str) and content:
            out.append(content)
        for attr in ("children", "components"):
            for ch in getattr(c, attr, None) or []:
                walk(ch)
        acc = getattr(c, "accessory", None)
        if acc is not None and not hasattr(acc, "url"):
            walk(acc)

    for comp in components or []:
        walk(comp)
    return "\n".join(out)
