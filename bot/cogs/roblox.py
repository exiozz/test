"""Live stats of your Roblox games + update detection."""
from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import ui
from ..db import DevlogPost
from ..utils.helpers import parse_color, trunc

log = logging.getLogger("osbot.roblox")

GAMES_API = "https://games.roblox.com/v1/games"
VOTES_API = "https://games.roblox.com/v1/games/votes"
ICONS_API = "https://thumbnails.roblox.com/v1/games/icons"
PLACE_API = "https://apis.roblox.com/universes/v1/places/{}/universe"
_NUM = re.compile(r"\d{5,}")


def fmt_n(n: int | None) -> str:
    return f"{int(n or 0):,}"


def parse_ref(line: str) -> tuple[str, str] | None:
    """'https://www.roblox.com/games/123/Name' -> ('place','123') ; '456' -> ('any','456')."""
    line = (line or "").strip()
    if not line:
        return None
    m = re.search(r"roblox\.com/(?:[a-z\-]+/)?games/(\d+)", line)
    if m:
        return "place", m.group(1)
    m = _NUM.search(line)
    return ("any", m.group(0)) if m else None


def iso_to_dt(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None)
    except ValueError:
        return None


class Roblox(commands.Cog):
    """Live games board, update alerts and automatic devlog drafts."""

    def __init__(self, bot):
        self.bot = bot
        self.http: aiohttp.ClientSession | None = None
        self.universes: dict[str, int | None] = {}     # typed reference -> universe id
        self.games: dict[int, list[dict]] = {}          # guild -> games (latest reading)
        self.last_run: dict[int, float] = {}
        self.loop.start()

    async def cog_load(self):
        self.http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15), headers={"User-Agent": "OsBot/1.0"})

    async def cog_unload(self):
        self.loop.cancel()
        if self.http:
            await self.http.close()

    # ------------------------------------------------------------ Roblox API
    async def _json(self, url: str, **params):
        try:
            async with self.http.get(url, params=params or None) as r:
                if r.status != 200:
                    log.warning("Roblox %s -> HTTP %s", url, r.status)
                    return None
                return await r.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as e:
            log.warning("Roblox %s unreachable: %s", url, e)
            return None

    async def resolve(self, line: str) -> int | None:
        """Turn a game link / ID into a universe id."""
        ref = parse_ref(line)
        if not ref:
            return None
        key = f"{ref[0]}:{ref[1]}"
        if key in self.universes and self.universes[key]:
            return self.universes[key]
        uid = None
        if ref[0] == "any":
            d = await self._json(GAMES_API, universeIds=ref[1])
            if d and d.get("data"):
                uid = int(ref[1])
        if uid is None:
            d = await self._json(PLACE_API.format(ref[1]))
            if d and d.get("universeId"):
                uid = int(d["universeId"])
        self.universes[key] = uid
        return uid

    async def fetch(self, lines: list[str]) -> list[dict]:
        ids: list[int] = []
        for ln in lines[:5]:
            u = await self.resolve(ln)
            if u and u not in ids:
                ids.append(u)
        if not ids:
            return []
        q = ",".join(map(str, ids))
        info = await self._json(GAMES_API, universeIds=q)
        if not info:
            return []
        votes = await self._json(VOTES_API, universeIds=q) or {}
        icons = await self._json(ICONS_API, universeIds=q, size="256x256", format="Png", isCircular="false") or {}
        vmap = {v["id"]: v for v in votes.get("data", [])}
        imap = {i["targetId"]: i.get("imageUrl") for i in icons.get("data", [])}
        out = []
        for g in info.get("data", []):
            v = vmap.get(g["id"], {})
            up, down = v.get("upVotes", 0), v.get("downVotes", 0)
            out.append({
                "universe": g["id"], "place": g.get("rootPlaceId"), "name": g.get("name", "?"),
                "playing": g.get("playing", 0), "visits": g.get("visits", 0), "favorites": g.get("favoritedCount", 0),
                "max_players": g.get("maxPlayers"), "updated": g.get("updated"), "created": g.get("created"),
                "likes": round(up * 100 / (up + down)) if (up + down) else None, "votes": up + down,
                "icon": imap.get(g["id"]),
                "url": f"https://www.roblox.com/games/{g.get('rootPlaceId')}",
            })
        order = {u: i for i, u in enumerate(ids)}
        out.sort(key=lambda g: order.get(g["universe"], 99))
        return out

    def total_playing(self, guild_id: int) -> int:
        return sum(g["playing"] for g in self.games.get(guild_id, []))

    # ------------------------------------------------------------ board
    def game_view(self, g: dict, cfg: dict) -> discord.ui.LayoutView:
        """One card (= one message) for one game."""
        view = discord.ui.LayoutView(timeout=None)
        c = discord.ui.Container(accent_colour=parse_color(cfg["color"]))
        likes = f"👍 **{g['likes']}%**" if g["likes"] is not None else "👍 —"
        dt = iso_to_dt(g["updated"])
        upd = f"<t:{int(dt.replace(tzinfo=timezone.utc).timestamp())}:R>" if dt else "—"
        text = (f"## [{trunc(g['name'], 80)}]({g['url']})\n"
                f"👥 **{fmt_n(g['playing'])}** playing right now\n"
                f"{likes} • ⭐ {fmt_n(g['favorites'])} favorites • 👁️ {fmt_n(g['visits'])} visits\n"
                f"🛠️ Updated {upd}")
        if g.get("peak"):
            text += f"\n🏆 Record: **{fmt_n(g['peak'])}** players"
        if g.get("icon"):
            c.add_item(discord.ui.Section(text, accessory=discord.ui.Thumbnail(g["icon"])))
        else:
            c.add_item(discord.ui.TextDisplay(text))
        c.add_item(discord.ui.Separator(visible=False))
        c.add_item(discord.ui.ActionRow(ui.link_button(trunc(f"{cfg['button_label']} {g['name']}", 78), g["url"], "▶️")))
        c.add_item(discord.ui.TextDisplay(f"-# Updated <t:{int(time.time())}:R> • public Roblox data"))
        view.add_item(c)
        return view

    async def refresh_guild(self, guild: discord.Guild, force: bool = False) -> str | None:
        """Read the stats, update the board (one message per game) and detect game updates. Returns an error message if any."""
        data = await self.bot.settings.get(guild.id)
        cfg = data["roblox"]
        if not cfg["games"]:
            return "Add at least one game in the panel (Roblox → Games)."
        games = await self.fetch(cfg["games"])
        if not games:
            return "Could not read the games (invalid link or Roblox unreachable)."
        state = cfg.setdefault("state", {})
        dirty = False
        for g in games:
            st = state.setdefault(str(g["universe"]), {})
            if g["playing"] > st.get("peak", 0):
                st["peak"], dirty = g["playing"], True
            g["peak"] = st.get("peak", 0)
            prev = st.get("updated")
            if prev and g["updated"] and prev != g["updated"]:
                await self.on_update(guild, cfg, g)
            if g["updated"] and prev != g["updated"]:
                st["updated"], dirty = g["updated"], True
        self.games[guild.id] = games
        ch = guild.get_channel(cfg["channel"] or 0)
        err = None
        if cfg["enabled"] and isinstance(ch, discord.TextChannel):
            changed, err = await self._sync_board(ch, cfg, games)
            dirty = dirty or changed
        if dirty:
            await self.bot.settings.save(guild.id, data)
        return err

    async def _sync_board(self, ch: discord.TextChannel, cfg: dict, games: list[dict]) -> tuple[bool, str | None]:
        """Edit/send one message per game, remove the ones of games that are no longer followed. Returns (ids changed, error)."""
        changed, error = False, None
        msgs: dict = cfg.setdefault("messages", {})
        # old layout: a single combined message -> remove it once
        old = cfg.get("message_id")
        if old:
            try:
                await ch.get_partial_message(old).delete()
            except discord.HTTPException:
                pass
            cfg["message_id"] = None
            changed = True
        wanted = {str(g["universe"]) for g in games}
        for key in [k for k in msgs if k not in wanted]:
            try:
                await ch.get_partial_message(msgs[key]).delete()
            except discord.HTTPException:
                pass
            del msgs[key]
            changed = True
        for g in games:
            key = str(g["universe"])
            view = self.game_view(g, cfg)
            try:
                if msgs.get(key):
                    try:
                        await ch.get_partial_message(msgs[key]).edit(view=view)
                        continue
                    except discord.NotFound:
                        msgs.pop(key, None)
                msg = await ch.send(view=view)
                msgs[key] = msg.id
                changed = True
            except discord.HTTPException as e:
                error = f"Discord refused: {e.text}"
                break
        return changed, error

    async def on_update(self, guild: discord.Guild, cfg: dict, g: dict) -> None:
        """A game update was published on Roblox."""
        log.info("Update detected: %s (%s)", g["name"], guild.name)
        if cfg["auto_draft"]:
            try:
                async with self.bot.db.session() as s:
                    s.add(DevlogPost(guild_id=guild.id, status="draft", game=g["name"][:100],
                                     title=f"{g['name']} update"[:150],
                                     summary="A new version just landed on Roblox! (draft created automatically)",
                                     author_id=self.bot.user.id))
                    await s.commit()
            except Exception:
                log.exception("Could not create the automatic devlog draft")
        if not cfg["alert_updates"]:
            return
        ch = guild.get_channel(cfg["alert_channel"] or 0)
        if not isinstance(ch, discord.abc.Messageable):
            return
        lines = [f"**{g['name']}** just received an update on Roblox.",
                 f"👥 {fmt_n(g['playing'])} player(s) right now."]
        if cfg["auto_draft"]:
            lines.append("📝 A devlog draft was created in the panel.")
        view = ui.card("🛠️ Update detected", *lines, color=ui.BRAND, thumbnail=g.get("icon"),
                       buttons=[ui.link_button("Play", g["url"], "▶️")])
        if cfg["alert_role"]:
            view.add_item(discord.ui.TextDisplay(f"<@&{cfg['alert_role']}>"))
        try:
            await ch.send(view=view, allowed_mentions=discord.AllowedMentions(roles=[discord.Object(cfg["alert_role"])]) if cfg["alert_role"] else discord.AllowedMentions.none())
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------ loop
    @tasks.loop(seconds=60)
    async def loop(self):
        now = time.time()
        for guild in list(self.bot.guilds):
            try:
                cfg = (await self.bot.settings.get(guild.id))["roblox"]
                if not cfg["games"] or not (cfg["enabled"] or cfg["alert_updates"] or cfg["auto_draft"]):
                    continue
                if now - self.last_run.get(guild.id, 0) < max(2, cfg["interval"]) * 60:
                    continue
                self.last_run[guild.id] = now
                await self.refresh_guild(guild)
            except Exception:
                log.exception("Roblox refresh (%s)", guild.id)

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------ commands
    @app_commands.command(name="games", description="Show live stats of our Roblox games")
    @app_commands.guild_only()
    async def games(self, interaction: discord.Interaction):
        await interaction.response.defer()
        cfg = (await self.bot.settings.get(interaction.guild_id))["roblox"]
        games = await self.fetch(cfg["games"]) if cfg["games"] else []
        if not games:
            return await ui.reply(interaction, ui.warn("No game configured. An admin can add some in the panel (Roblox)."), ephemeral=True)
        state = cfg.get("state", {})
        for g in games:
            g["peak"] = state.get(str(g["universe"]), {}).get("peak", 0)
        await interaction.followup.send(view=self.game_view(games[0], cfg))
        for g in games[1:]:
            await interaction.channel.send(view=self.game_view(g, cfg))

    @app_commands.command(name="games-panel", description="Post the live games board in this channel (auto-updated)")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def games_panel(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        data = await self.bot.settings.get(interaction.guild_id)
        cfg = data["roblox"]
        if not cfg["games"]:
            return await ui.reply(interaction, ui.warn("Add games in the panel first (Roblox menu)."))
        cfg.update(enabled=True, channel=interaction.channel_id, message_id=None, messages={})
        await self.bot.settings.save(interaction.guild_id, data)
        err = await self.refresh_guild(interaction.guild)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("Board posted (one card per game). It will update by itself."))


async def setup(bot):
    await bot.add_cog(Roblox(bot))
