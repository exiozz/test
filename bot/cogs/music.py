"""Music in voice channels (yt-dlp + ffmpeg), driven by /music commands, buttons and the web panel.

One player per server (queue in memory). Likes and playlists are stored in the database (utils/musicdb.py).
Rules in one place:
  * anybody can add music while they are in a voice channel (the bot joins them if it is free);
  * to control the playback (pause, skip, volume...) you must be in the bot's voice channel;
  * managers (bot owners, server owner, administrators, Manage Server) can do everything and can force the bot to come or leave.
"""
from __future__ import annotations

import asyncio
import logging
import shlex
import time

import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import config, ui
from ..utils import music as M
from ..utils import musicdb as MDB

log = logging.getLogger("osbot.music")

LOOP_LABEL = {"off": "Off", "track": "This track", "queue": "The whole queue"}
LOOP_EMOJI = {"off": "➡️", "track": "🔂", "queue": "🔁"}


class Player:
    """Everything the bot knows about the music of one server."""

    def __init__(self, guild_id: int, max_len: int, volume: int):
        self.guild_id = guild_id
        self.queue = M.Queue(max_len)
        self.volume = volume
        self.gen = 0                              # changes every time a track starts: lets us ignore the "finished" signal of a stopped track
        self.started = 0.0
        self.paused_at: float | None = None
        self.paused_total = 0.0
        self.lock = asyncio.Lock()
        self.text_channel_id: int | None = None
        self.np: tuple[int, int] | None = None   # (channel id, message id) of the "now playing" message
        self.alone_since: float | None = None
        self.idle_since: float | None = time.monotonic()

    def position(self) -> int:
        if not self.queue.current:
            return 0
        now = self.paused_at if self.paused_at else time.monotonic()
        pos = max(0.0, now - self.started - self.paused_total)
        d = self.queue.current.duration
        return int(min(pos, d) if d else pos)


class PlayerView(discord.ui.View):
    """Buttons under the "now playing" message."""

    def __init__(self, cog: "Music", guild_id: int):
        super().__init__(timeout=None)
        self.cog, self.gid = cog, guild_id

    async def _go(self, interaction: discord.Interaction, action: str, arg=None):
        ok, msg = await self.cog.do(interaction.guild, interaction.user, action, arg)
        await interaction.response.send_message(("✅ " if ok else "❌ ") + msg, ephemeral=True)

    @discord.ui.button(emoji="⏯️", style=discord.ButtonStyle.primary, row=0)
    async def b_pause(self, interaction: discord.Interaction, _b):
        vc = interaction.guild.voice_client
        await self._go(interaction, "resume" if vc and vc.is_paused() else "pause")

    @discord.ui.button(emoji="⏭️", style=discord.ButtonStyle.secondary, row=0)
    async def b_skip(self, interaction: discord.Interaction, _b):
        await self._go(interaction, "skip")

    @discord.ui.button(emoji="⏹️", style=discord.ButtonStyle.danger, row=0)
    async def b_stop(self, interaction: discord.Interaction, _b):
        await self._go(interaction, "stop")

    @discord.ui.button(emoji="🔁", style=discord.ButtonStyle.secondary, row=0)
    async def b_loop(self, interaction: discord.Interaction, _b):
        pl = self.cog.players.get(self.gid)
        nxt = M.LOOP_MODES[(M.LOOP_MODES.index(pl.queue.loop) + 1) % 3] if pl else "off"
        await self._go(interaction, "loop", nxt)

    @discord.ui.button(emoji="🔀", style=discord.ButtonStyle.secondary, row=0)
    async def b_shuffle(self, interaction: discord.Interaction, _b):
        await self._go(interaction, "shuffle")

    @discord.ui.button(emoji="❤️", label="Like", style=discord.ButtonStyle.secondary, row=1)
    async def b_like(self, interaction: discord.Interaction, _b):
        ok, msg = await self.cog.like_current(interaction.guild, interaction.user)
        await interaction.response.send_message(("❤️ " if ok else "❌ ") + msg, ephemeral=True)


class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.players: dict[int, Player] = {}
        self.watch.start()

    def cog_unload(self):
        self.watch.cancel()

    # ------------------------------------------------------------ small helpers
    async def cfg(self, guild: discord.Guild) -> dict:
        return (await self.bot.settings.get(guild.id)).get("music") or {}

    async def player(self, guild: discord.Guild) -> Player:
        pl = self.players.get(guild.id)
        if pl is None:
            c = await self.cfg(guild)
            pl = self.players[guild.id] = Player(guild.id, int(c.get("max_queue", 100)), int(c.get("default_volume", 50)))
        return pl

    @staticmethod
    def is_manager(member: discord.Member | None) -> bool:
        if member is None:
            return False
        if member.id in config.OWNER_IDS:
            return True
        g = member.guild
        return bool(g.owner_id == member.id or member.guild_permissions.administrator or member.guild_permissions.manage_guild)

    @staticmethod
    def voice_of(member: discord.Member | None):
        return member.voice.channel if member and member.voice and member.voice.channel else None

    @staticmethod
    def connected(guild: discord.Guild) -> discord.VoiceClient | None:
        vc = guild.voice_client
        return vc if vc and vc.is_connected() else None

    def humans_in(self, ch) -> int:
        return sum(1 for m in ch.members if not m.bot) if ch else 0

    def can_control(self, guild: discord.Guild, member: discord.Member) -> str | None:
        """None = allowed, otherwise the reason (shown to the member)."""
        if self.is_manager(member):
            return None
        vc = self.connected(guild)
        if not vc:
            return "I am not in a voice channel."
        mine = self.voice_of(member)
        if not mine or mine.id != vc.channel.id:
            return f"Join {vc.channel.mention} to control the music."
        return None

    # ------------------------------------------------------------ voice connection
    async def ensure_voice(self, guild: discord.Guild, member: discord.Member | None, force: discord.abc.GuildChannel | None = None):
        """Makes the bot be in the right voice channel. Returns (VoiceClient | None, error | None)."""
        ready, missing = M.voice_ready()
        if not ready:
            return None, f"Music is not ready on the host: missing {missing}."
        target = force or self.voice_of(member)
        if target is None:
            return None, "Join a voice channel first."
        if not hasattr(target, "connect"):                # text channels, categories... have no voice
            return None, "That is not a voice channel."
        perms = target.permissions_for(guild.me)
        if not (perms.view_channel and perms.connect and perms.speak):
            return None, f"I need View Channel, Connect and Speak in {target.mention}."
        vc = self.connected(guild)
        pl = await self.player(guild)
        if vc:
            if vc.channel.id == target.id:
                return vc, None
            busy = (vc.is_playing() or vc.is_paused() or pl.queue.items) and self.humans_in(vc.channel) > 0
            if busy and not force:
                return None, f"I am already playing in {vc.channel.mention}. Join it, or ask a manager to move me."
            try:
                await vc.move_to(target)
            except (asyncio.TimeoutError, discord.ClientException, discord.HTTPException):
                return None, "I could not move to that channel."
            return vc, None
        try:
            vc = await target.connect(self_deaf=False, timeout=25, reconnect=True)
        except asyncio.TimeoutError:
            return None, "Joining the voice channel took too long (the host may block voice traffic)."
        except (discord.ClientException, discord.HTTPException) as e:
            return None, f"I could not join the voice channel: {e}"
        if isinstance(target, discord.StageChannel):
            try:
                await guild.me.edit(suppress=False)
            except discord.HTTPException:
                pass
        pl.alone_since, pl.idle_since = None, time.monotonic()
        return vc, None

    async def leave(self, guild: discord.Guild) -> None:
        pl = self.players.get(guild.id)
        if pl:
            async with pl.lock:
                pl.gen += 1
                pl.queue.clear()
                pl.queue.current = None
                pl.queue.history = []
                pl.queue.loop = "off"
                pl.paused_at = None
                await self._drop_np(guild, pl)
        vc = guild.voice_client
        if vc:
            try:
                vc.stop()
                await vc.disconnect(force=True)
            except Exception:
                log.exception("disconnect")

    # ------------------------------------------------------------ playing
    def _source(self, info: dict, volume: int):
        if info.get("file"):                                   # downloaded by yt-dlp: a plain local file, nothing can go wrong in the middle
            src = discord.FFmpegPCMAudio(info["file"], executable=M.ffmpeg_path(), options="-vn")
            return discord.PCMVolumeTransformer(src, volume=max(0, min(volume, 200)) / 100)
        ua = (info.get("headers") or {}).get("User-Agent")
        before = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"
        if ua:
            before += f" -user_agent {shlex.quote(ua)}"
        src = discord.FFmpegPCMAudio(info["url"], executable=M.ffmpeg_path(), before_options=before, options="-vn")
        return discord.PCMVolumeTransformer(src, volume=max(0, min(volume, 200)) / 100)

    def _after(self, guild_id: int, gen: int, error):
        if error:
            log.warning("player error in %s: %s", guild_id, error)
        asyncio.run_coroutine_threadsafe(self._finished(guild_id, gen), self.bot.loop)

    async def _finished(self, guild_id: int, gen: int):
        pl = self.players.get(guild_id)
        guild = self.bot.get_guild(guild_id)
        if not pl or not guild or pl.gen != gen:
            return                                   # a skip / stop already moved on
        async with pl.lock:
            if pl.gen == gen:
                await self._play_next(guild, pl)

    async def _play_next(self, guild: discord.Guild, pl: Player, skipped: bool = False) -> None:
        """Starts the next playable track. The caller holds pl.lock."""
        c = await self.cfg(guild)
        while True:
            vc = self.connected(guild)
            if not vc:
                pl.queue.current = None
                return
            t = pl.queue.advance(skipped=skipped)
            skipped = False
            if t is None:
                pl.idle_since = time.monotonic()
                pl.paused_at, pl.paused_total = None, 0.0
                await self._drop_np(guild, pl)
                return
            try:
                info = await M.stream(t.url)
                src = self._source(info, pl.volume)
            except M.MusicError as e:
                await self._say(guild, pl, f"⚠️ Skipped **{t.title[:80]}**: {e}")
                skipped = True
                continue
            except Exception:
                log.exception("source")
                await self._say(guild, pl, f"⚠️ Skipped **{t.title[:80]}**: I could not start it.")
                skipped = True
                continue
            pl.gen += 1
            gen = pl.gen
            try:
                vc.play(src, after=lambda e, g=gen, gid=guild.id: self._after(gid, g, e))
            except discord.ClientException:
                log.exception("play")
                skipped = True
                continue
            pl.started, pl.paused_at, pl.paused_total, pl.idle_since = time.monotonic(), None, 0.0, None
            if not t.duration and info.get("duration"):
                t.duration = info["duration"]
            if not t.thumb and info.get("thumb"):
                t.thumb = info["thumb"]
            if c.get("announce", True):
                await self._announce(guild, pl)
            return

    async def _say(self, guild: discord.Guild, pl: Player, text: str) -> None:
        ch = guild.get_channel(pl.text_channel_id or 0)
        if ch:
            try:
                await ch.send(text, allowed_mentions=discord.AllowedMentions.none())
            except discord.HTTPException:
                pass

    def np_embed(self, guild: discord.Guild, pl: Player) -> discord.Embed:
        t = pl.queue.current
        vc = guild.voice_client
        paused = bool(vc and vc.is_paused())
        emb = discord.Embed(title=("⏸️ Paused" if paused else "🎶 Now playing"), color=0x8F7CFF,
                            description=f"**[{t.title}]({t.url})**" + (f"\n{t.uploader}" if t.uploader else ""))
        if t.thumb:
            emb.set_thumbnail(url=t.thumb)
        emb.add_field(name="Length", value=M.fmt_duration(t.duration), inline=True)
        emb.add_field(name="Asked by", value=t.requested_name or "—", inline=True)
        emb.add_field(name="Loop", value=f"{LOOP_EMOJI[pl.queue.loop]} {LOOP_LABEL[pl.queue.loop]}", inline=True)
        n = len(pl.queue.items)
        emb.set_footer(text=f"Volume {pl.volume}% • {n} track{'s' if n != 1 else ''} waiting")
        return emb

    async def _drop_np(self, guild: discord.Guild, pl: Player) -> None:
        if pl.np:
            ch = guild.get_channel(pl.np[0])
            if ch:
                try:
                    await ch.get_partial_message(pl.np[1]).delete()
                except discord.HTTPException:
                    pass
            pl.np = None

    async def _announce(self, guild: discord.Guild, pl: Player) -> None:
        c = await self.cfg(guild)
        ch = guild.get_channel(pl.text_channel_id or 0) or guild.get_channel(int(c.get("channel") or 0))
        if not isinstance(ch, discord.abc.Messageable):
            return
        await self._drop_np(guild, pl)
        try:
            m = await ch.send(embed=self.np_embed(guild, pl), view=PlayerView(self, guild.id))
            pl.np = (ch.id, m.id)
            pl.text_channel_id = ch.id
        except discord.HTTPException:
            pass

    async def _refresh_np(self, guild: discord.Guild, pl: Player) -> None:
        if pl.np and pl.queue.current:
            ch = guild.get_channel(pl.np[0])
            if ch:
                try:
                    await ch.get_partial_message(pl.np[1]).edit(embed=self.np_embed(guild, pl))
                except discord.HTTPException:
                    pl.np = None

    # ------------------------------------------------------------ adding music
    async def enqueue(self, guild: discord.Guild, member: discord.Member, tracks: list[M.Track], text_channel_id: int | None = None) -> tuple[bool, str]:
        c = await self.cfg(guild)
        if not c.get("enabled", True):
            return False, "Music is turned off on this server."
        vc, err = await self.ensure_voice(guild, member)
        if err:
            return False, err
        pl = await self.player(guild)
        limit = int(c.get("max_duration_min", 25)) * 60
        good, refused = [], 0
        for t in tracks:
            if t.live or (limit and t.duration and t.duration > limit):
                refused += 1
                continue
            t.requested_by, t.requested_name = member.id, member.display_name[:40]
            good.append(t)
        if not good:
            why = "Live streams are not supported." if all(t.live for t in tracks) else f"Tracks longer than {c.get('max_duration_min', 25)} min are not allowed here."
            return False, why
        async with pl.lock:
            if text_channel_id:
                pl.text_channel_id = text_channel_id
            was_idle = pl.queue.current is None and not (vc.is_playing() or vc.is_paused())
            added = pl.queue.add(good)
            if added == 0:
                return False, f"The queue is full ({pl.queue.max_len} tracks)."
            if was_idle:
                await self._play_next(guild, pl)
        pl.alone_since = None
        extra = f" ({refused} skipped: too long or live)" if refused else ""
        if added == 1:
            msg = f"**{good[0].title[:100]}** " + ("is starting now." if was_idle else f"is in the queue (position {len(pl.queue.items)}).")
        else:
            msg = f"**{added}** tracks added to the queue."
        return True, msg + extra

    async def add_query(self, guild: discord.Guild, member: discord.Member, query: str, text_channel_id: int | None = None) -> tuple[bool, str]:
        c = await self.cfg(guild)
        try:
            tracks = await M.resolve(query, max_items=min(50, int(c.get("max_queue", 100))))
        except M.MusicError as e:
            return False, str(e)
        return await self.enqueue(guild, member, tracks, text_channel_id)

    # ------------------------------------------------------------ controls (one door for commands, buttons and the panel)
    async def do(self, guild: discord.Guild, member: discord.Member, action: str, arg=None) -> tuple[bool, str]:
        denied = self.can_control(guild, member)
        if denied:
            return False, denied
        vc = self.connected(guild)
        if not vc:
            return False, "I am not in a voice channel."
        pl = await self.player(guild)
        c = await self.cfg(guild)
        async with pl.lock:
            playing = vc.is_playing() or vc.is_paused()
            if action == "pause":
                if not vc.is_playing():
                    return False, "Nothing is playing."
                vc.pause()
                pl.paused_at = time.monotonic()
                msg = "Paused."
            elif action == "resume":
                if not vc.is_paused():
                    return False, "The music is not paused."
                vc.resume()
                if pl.paused_at:
                    pl.paused_total += time.monotonic() - pl.paused_at
                pl.paused_at = None
                msg = "Resumed."
            elif action == "skip":
                if not pl.queue.current:
                    return False, "Nothing is playing."
                name = pl.queue.current.title
                pl.gen += 1
                vc.stop()
                await self._play_next(guild, pl, skipped=True)
                msg = f"Skipped **{name[:80]}**."
            elif action == "stop":
                n = pl.queue.clear()
                pl.gen += 1
                vc.stop()
                pl.queue.current = None
                pl.idle_since, pl.paused_at, pl.paused_total = time.monotonic(), None, 0.0
                await self._drop_np(guild, pl)
                msg = "Stopped and emptied the queue." if n or playing else "Nothing was playing."
            elif action == "clear":
                n = pl.queue.clear()
                msg = f"Removed {n} waiting track{'s' if n != 1 else ''}."
            elif action == "shuffle":
                if len(pl.queue.items) < 2:
                    return False, "Not enough tracks in the queue to shuffle."
                pl.queue.shuffle()
                msg = "Queue shuffled."
            elif action == "loop":
                if arg not in M.LOOP_MODES:
                    return False, "Unknown loop mode."
                pl.queue.loop = arg
                msg = f"Loop: {LOOP_LABEL[arg]}."
            elif action == "volume":
                try:
                    v = int(arg)
                except (TypeError, ValueError):
                    return False, "Volume must be a number."
                top = int(c.get("max_volume", 100))
                v = max(0, min(v, top))
                pl.volume = v
                if vc.source and hasattr(vc.source, "volume"):
                    vc.source.volume = v / 100
                msg = f"Volume: {v}%."
            elif action == "remove":
                try:
                    t = pl.queue.remove(int(arg))
                except (TypeError, ValueError):
                    t = None
                if not t:
                    return False, "No track at that position."
                msg = f"Removed **{t.title[:80]}**."
            elif action == "jump":
                try:
                    ok = pl.queue.move_to_front(int(arg))
                except (TypeError, ValueError):
                    ok = False
                if not ok:
                    return False, "No track at that position."
                pl.gen += 1
                vc.stop()
                await self._play_next(guild, pl, skipped=True)
                msg = "Playing it now."
            else:
                return False, "Unknown action."
        await self._refresh_np(guild, pl)
        return True, msg

    async def force_join(self, guild: discord.Guild, member: discord.Member, channel_id: int) -> tuple[bool, str]:
        if not self.is_manager(member):
            return False, "Only the owners can do that."
        ch = guild.get_channel(int(channel_id))
        vc, err = await self.ensure_voice(guild, member, force=ch)
        return (True, f"I am now in {ch.mention}.") if vc else (False, err or "Failed.")

    async def force_leave(self, guild: discord.Guild, member: discord.Member) -> tuple[bool, str]:
        if not self.is_manager(member):
            return False, "Only the owners can do that."
        if not guild.voice_client:
            return False, "I am not in a voice channel."
        await self.leave(guild)
        return True, "I left the voice channel."

    async def join_me(self, guild: discord.Guild, member: discord.Member) -> tuple[bool, str]:
        vc, err = await self.ensure_voice(guild, member)
        return (True, f"I am in {vc.channel.mention}.") if vc else (False, err or "Failed.")

    # ------------------------------------------------------------ likes
    async def like_current(self, guild: discord.Guild, member: discord.Member) -> tuple[bool, str]:
        pl = self.players.get(guild.id)
        if not pl or not pl.queue.current:
            return False, "Nothing is playing."
        return await MDB.like(self.bot.db, guild.id, member.id, pl.queue.current)

    # ------------------------------------------------------------ state for the panel
    async def snapshot(self, guild: discord.Guild, member: discord.Member | None) -> dict:
        c = await self.cfg(guild)
        diag = M.diagnostics()
        ready, missing = M.voice_ready(diag)
        vc = self.connected(guild)
        pl = self.players.get(guild.id)
        mine = self.voice_of(member)
        manager = self.is_manager(member)
        same = bool(vc and mine and mine.id == vc.channel.id)
        playing = bool(vc and (vc.is_playing() or vc.is_paused()))
        out = {
            "enabled": bool(c.get("enabled", True)), "ready": ready, "missing": missing, "diag": diag if manager else None,
            "connected": bool(vc), "channel": ({"id": vc.channel.id, "name": vc.channel.name, "listeners": self.humans_in(vc.channel)} if vc else None),
            "playing": playing, "paused": bool(vc and vc.is_paused()),
            "me": {"in_voice": bool(mine), "channel": mine.name if mine else None, "same": same, "manager": manager,
                   "can_control": manager or same, "can_add": bool(mine) or False},
            "now": None, "queue": [], "queue_total": 0, "queue_seconds": 0, "volume": pl.volume if pl else int(c.get("default_volume", 50)),
            "loop": pl.queue.loop if pl else "off", "max_volume": int(c.get("max_volume", 100)),
            "max_duration_min": int(c.get("max_duration_min", 25)), "visible": False,
        }
        if pl and (manager or same):
            out["visible"] = True
            if pl.queue.current:
                t = pl.queue.current
                out["now"] = {**t.public(), "position": pl.position(), "paused": out["paused"]}
            out["queue"] = [t.public() for t in list(pl.queue.items)[:60]]
            out["queue_total"] = len(pl.queue.items)
            out["queue_seconds"] = pl.queue.total_seconds()
        out["voice_channels"] = ([{"id": v.id, "name": v.name} for v in guild.voice_channels] if manager else [])
        return out

    # ------------------------------------------------------------ housekeeping
    @tasks.loop(seconds=30)
    async def watch(self):
        now = time.monotonic()
        for guild in list(self.bot.guilds):
            vc = self.connected(guild)
            pl = self.players.get(guild.id)
            if not vc or not pl:
                continue
            c = await self.cfg(guild)
            if self.humans_in(vc.channel) == 0:
                pl.alone_since = pl.alone_since or now
                if now - pl.alone_since > int(c.get("alone_leave_min", 2)) * 60:
                    await self._say(guild, pl, "👋 Everybody left, so I left too.")
                    await self.leave(guild)
                continue
            pl.alone_since = None
            if not (vc.is_playing() or vc.is_paused()) and pl.queue.current is None and not pl.queue.items:
                pl.idle_since = pl.idle_since or now
                if now - pl.idle_since > int(c.get("idle_leave_min", 5)) * 60:
                    await self._say(guild, pl, "💤 Nothing to play for a while, so I left the voice channel.")
                    await self.leave(guild)

    @watch.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before, after):
        if self.bot.user and member.id == self.bot.user.id and before.channel and after.channel is None:
            pl = self.players.pop(member.guild.id, None)          # kicked / disconnected by hand: forget everything
            if pl:
                pl.gen += 1

    # ================================================================ slash commands
    music = app_commands.Group(name="music", description="Play music in a voice channel", guild_only=True)

    async def _ack(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

    async def _need_enabled(self, interaction: discord.Interaction) -> bool:
        if not (await self.cfg(interaction.guild)).get("enabled", True):
            await ui.reply(interaction, ui.err("Music is turned off on this server."))
            return False
        return True

    @music.command(name="play", description="Play a song or a playlist (name, YouTube link, SoundCloud link...)")
    @app_commands.describe(query="A song name or a link")
    async def play(self, interaction: discord.Interaction, query: app_commands.Range[str, 1, 300]):
        await self._ack(interaction)
        if not await self._need_enabled(interaction):
            return
        ok, msg = await self.add_query(interaction.guild, interaction.user, query, interaction.channel_id)
        await ui.reply(interaction, ui.ok(msg) if ok else ui.err(msg))

    async def _simple(self, interaction: discord.Interaction, action: str, arg=None):
        await self._ack(interaction)
        ok, msg = await self.do(interaction.guild, interaction.user, action, arg)
        await ui.reply(interaction, ui.ok(msg) if ok else ui.err(msg))

    @music.command(name="pause", description="Pause the music")
    async def pause(self, interaction: discord.Interaction):
        await self._simple(interaction, "pause")

    @music.command(name="resume", description="Resume the music")
    async def resume(self, interaction: discord.Interaction):
        await self._simple(interaction, "resume")

    @music.command(name="skip", description="Skip the current track")
    async def skip(self, interaction: discord.Interaction):
        await self._simple(interaction, "skip")

    @music.command(name="stop", description="Stop the music and empty the queue")
    async def stop(self, interaction: discord.Interaction):
        await self._simple(interaction, "stop")

    @music.command(name="clear", description="Remove all the waiting tracks (the current one keeps playing)")
    async def clear(self, interaction: discord.Interaction):
        await self._simple(interaction, "clear")

    @music.command(name="shuffle", description="Shuffle the waiting tracks")
    async def shuffle(self, interaction: discord.Interaction):
        await self._simple(interaction, "shuffle")

    @music.command(name="volume", description="Change the volume")
    @app_commands.describe(level="0 to 100")
    async def volume(self, interaction: discord.Interaction, level: app_commands.Range[int, 0, 200]):
        await self._simple(interaction, "volume", level)

    @music.command(name="loop", description="Repeat the track, the queue, or nothing")
    @app_commands.choices(mode=[app_commands.Choice(name="Off", value="off"), app_commands.Choice(name="This track", value="track"),
                                app_commands.Choice(name="The whole queue", value="queue")])
    async def loop(self, interaction: discord.Interaction, mode: app_commands.Choice[str]):
        await self._simple(interaction, "loop", mode.value)

    @music.command(name="remove", description="Remove a waiting track")
    @app_commands.describe(position="Its number in /music queue")
    async def remove(self, interaction: discord.Interaction, position: app_commands.Range[int, 1, 500]):
        await self._simple(interaction, "remove", position)

    @music.command(name="jump", description="Play a waiting track right now")
    @app_commands.describe(position="Its number in /music queue")
    async def jump(self, interaction: discord.Interaction, position: app_commands.Range[int, 1, 500]):
        await self._simple(interaction, "jump", position)

    @music.command(name="join", description="Ask the bot to join your voice channel")
    async def join(self, interaction: discord.Interaction):
        await self._ack(interaction)
        ok, msg = await self.join_me(interaction.guild, interaction.user)
        await ui.reply(interaction, ui.ok(msg) if ok else ui.err(msg))

    @music.command(name="leave", description="Make the bot leave the voice channel")
    async def leave_cmd(self, interaction: discord.Interaction):
        await self._ack(interaction)
        denied = self.can_control(interaction.guild, interaction.user)
        if denied:
            return await ui.reply(interaction, ui.err(denied))
        await self.leave(interaction.guild)
        await ui.reply(interaction, ui.ok("I left the voice channel."))

    @music.command(name="forcejoin", description="(Owners) Force the bot to come to a voice channel, even if it is busy")
    @app_commands.describe(channel="The voice channel")
    @app_commands.default_permissions(manage_guild=True)
    async def forcejoin(self, interaction: discord.Interaction, channel: discord.VoiceChannel):
        await self._ack(interaction)
        ok, msg = await self.force_join(interaction.guild, interaction.user, channel.id)
        await ui.reply(interaction, ui.ok(msg) if ok else ui.err(msg))

    @music.command(name="nowplaying", description="Show what is playing")
    async def nowplaying(self, interaction: discord.Interaction):
        pl = self.players.get(interaction.guild_id)
        if not pl or not pl.queue.current:
            return await ui.reply(interaction, ui.err("Nothing is playing."))
        await interaction.response.send_message(embed=self.np_embed(interaction.guild, pl), view=PlayerView(self, interaction.guild_id), ephemeral=True)

    @music.command(name="queue", description="Show the waiting tracks")
    async def queue(self, interaction: discord.Interaction):
        pl = self.players.get(interaction.guild_id)
        if not pl or (not pl.queue.current and not pl.queue.items):
            return await ui.reply(interaction, ui.err("The queue is empty."))
        lines = []
        if pl.queue.current:
            t = pl.queue.current
            lines.append(f"**Now:** [{t.title[:70]}]({t.url}) `{M.fmt_duration(t.duration)}`")
        for i, t in enumerate(list(pl.queue.items)[:15], 1):
            lines.append(f"`{i}.` {t.title[:70]} `{M.fmt_duration(t.duration)}` — {t.requested_name or '—'}")
        more = len(pl.queue.items) - 15
        if more > 0:
            lines.append(f"…and {more} more")
        await ui.reply(interaction, ui.card("🎶 Queue", *lines, footer=f"Loop: {LOOP_LABEL[pl.queue.loop]} • Volume {pl.volume}%"))

    @music.command(name="like", description="Add the current track to your likes")
    async def like(self, interaction: discord.Interaction):
        await self._ack(interaction)
        ok, msg = await self.like_current(interaction.guild, interaction.user)
        await ui.reply(interaction, ui.ok(msg) if ok else ui.err(msg))

    @music.command(name="likes", description="Play your liked tracks (or just list them)")
    @app_commands.describe(play="Add them all to the queue")
    async def likes(self, interaction: discord.Interaction, play: bool = False):
        await self._ack(interaction)
        rows = await MDB.likes(self.bot.db, interaction.guild_id, interaction.user.id)
        if not rows:
            return await ui.reply(interaction, ui.err("You have no liked tracks yet. Press ❤️ on a track or use /music like."))
        if play:
            tracks = [M.Track(key=r["key"], title=r["title"], url=r["url"], duration=r["duration"], thumb=r["thumb"]) for r in rows[:50]]
            ok, msg = await self.enqueue(interaction.guild, interaction.user, tracks, interaction.channel_id)
            return await ui.reply(interaction, ui.ok(msg) if ok else ui.err(msg))
        lines = [f"{i}. {r['title'][:70]} `{M.fmt_duration(r['duration'])}`" for i, r in enumerate(rows[:20], 1)]
        await ui.reply(interaction, ui.card(f"❤️ Your likes ({len(rows)})", *lines, footer="Manage them in the web panel, page Music"))

    @music.command(name="playlist", description="Play one of your playlists (made in the web panel)")
    @app_commands.describe(name="Name of the playlist")
    async def playlist(self, interaction: discord.Interaction, name: app_commands.Range[str, 1, 60]):
        await self._ack(interaction)
        pid = await MDB.find_playlist(self.bot.db, interaction.guild_id, interaction.user.id, name)
        got = await MDB.playlist_tracks(self.bot.db, interaction.guild_id, interaction.user.id, pid) if pid else None
        if not got or not got[1]:
            return await ui.reply(interaction, ui.err("I can't find a playlist with tracks by that name."))
        ok, msg = await self.enqueue(interaction.guild, interaction.user, got[1], interaction.channel_id)
        await ui.reply(interaction, ui.ok(f"“{got[0]}”: {msg}") if ok else ui.err(msg))

    @playlist.autocomplete("name")
    async def playlist_names(self, interaction: discord.Interaction, current: str):
        pls = await MDB.playlists(self.bot.db, interaction.guild_id, interaction.user.id)
        return [app_commands.Choice(name=p["name"][:100], value=p["name"][:60]) for p in pls if current.lower() in p["name"].lower()][:25]


async def setup(bot):
    await bot.add_cog(Music(bot))
