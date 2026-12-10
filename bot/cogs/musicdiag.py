"""/musicdiag: owner-only sound check for the music system (tone, real decode of a stream, voice encryption state)."""
from __future__ import annotations

import asyncio
import re
import time

import discord
from discord import app_commands
from discord.ext import commands

from .. import config
from ..utils import music as M


class MusicDiag(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="musicdiag", description="(Owners) Sound check of the music system")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def musicdiag(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id not in config.OWNER_IDS:
            return await interaction.followup.send("Only the bot owners can use this.", ephemeral=True)
        lines = []
        ff = M.ffmpeg_path()
        lines.append(f"ffmpeg: `{ff}`")
        vc = interaction.guild.voice_client
        if vc and vc.is_connected():
            st = vc._connection
            ds = getattr(st, "dave_session", None)
            lines.append("voice: connected, DAVE version `%s`, mode `%s`, can_encrypt `%s`, session ready `%s`, privacy code `%s`, pending `%s`, downgraded `%s`, latency `%.0f ms`" % (
                getattr(st, "dave_protocol_version", "?"), getattr(st, "mode", "?"), getattr(st, "can_encrypt", "?"),
                getattr(ds, "ready", "no session"), getattr(ds, "voice_privacy_code", "?") if ds else "-",
                getattr(st, "dave_pending_transitions", "?"), getattr(st, "dave_downgraded", "?"), (vc.latency or 0) * 1000))
            try:
                lines.append("channel members: %s" % ", ".join("%s%s%s" % (m.display_name, " [muted]" if m.voice and (m.voice.mute or m.voice.self_mute) else "", " [deaf]" if m.voice and (m.voice.deaf or m.voice.self_deaf) else "") for m in vc.channel.members))
            except Exception:
                pass
        else:
            lines.append("voice: bot is not connected (join a voice channel and use /music join first)")
        # 1) decode a real stream with ffmpeg and measure the loudness
        try:
            info = await M.stream("ytsearch1:daft punk one more time")
            lines.append("yt-dlp stream: OK (%s)" % (info.get("title") or "?")[:60])
            args = [ff, "-hide_banner", "-nostats", "-t", "6", "-i", info["url"], "-vn", "-af", "volumedetect", "-f", "null", "-"]
            p = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            try:
                _o, err = await asyncio.wait_for(p.communicate(), 40)
            except asyncio.TimeoutError:
                p.kill()
                err = b"timeout (40 s)"
            text = err.decode("utf-8", "replace")
            mv = re.search(r"mean_volume: (-?[\d.]+|-inf) dB", text)
            mx = re.search(r"max_volume: (-?[\d.]+|-inf) dB", text)
            lines.append("ffmpeg decode: return code %s, mean volume %s dB, max %s dB" % (p.returncode, mv.group(1) if mv else "?", mx.group(1) if mx else "?"))
            if not mv:
                lines.append("ffmpeg said: ```%s```" % text[-700:])
        except Exception as e:
            lines.append("yt-dlp / ffmpeg decode: FAILED: %s" % str(e)[:300])
        await interaction.followup.send("\n".join(lines)[:1900], ephemeral=True)
        # 2) a clear test tone in the voice channel (no internet involved)
        if vc and vc.is_connected() and not vc.is_playing():
            try:
                src = discord.FFmpegPCMAudio("sine=frequency=440:duration=4", executable=ff, before_options="-f lavfi", options="-vn")
                vc.play(discord.PCMVolumeTransformer(src, volume=0.5))
                player = vc._player
                await interaction.followup.send("🔔 Playing a 4-second beep in the voice channel now. Do you hear it?", ephemeral=True)
                await asyncio.sleep(5)
                await interaction.followup.send("beep sent: `%s` audio packets (about 200 expected), encrypted with DAVE: `%s`" % (
                    getattr(player, "loops", "?"), getattr(vc._connection, "can_encrypt", "?")), ephemeral=True)
            except Exception as e:
                await interaction.followup.send("Could not play the beep: %s" % str(e)[:300], ephemeral=True)


async def setup(bot):
    await bot.add_cog(MusicDiag(bot))
