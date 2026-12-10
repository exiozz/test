"""Counting game: members count 1, 2, 3... one after the other. A mistake sends the count back to 0.
The message of the best score is pinned."""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from .. import ui
from ..db import CountingState

log = logging.getLogger("osbot.counting")
NUMBER = re.compile(r"^\d{1,9}$")


class Counting(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.locks: dict[int, asyncio.Lock] = {}

    # ------------------------------------------------------------ helpers
    async def state(self, s, guild_id: int) -> CountingState:
        row = await s.get(CountingState, guild_id)
        if row is None:
            row = CountingState(guild_id=guild_id, current=0, record=0, fails=0)
            s.add(row)
        return row

    async def finish_run(self, channel: discord.TextChannel, st: CountingState, cfg: dict) -> str:
        """End of a run (mistake or manual reset): keep the best score and pin its message. Returns an extra line."""
        extra = ""
        if st.current > st.record and st.last_message_id:
            st.record, st.record_user_id = st.current, st.last_user_id
            old_msg, old_ch = st.record_message_id, st.record_channel_id
            st.record_message_id, st.record_channel_id = st.last_message_id, channel.id
            extra = f"\n🏆 **New record: {st.record}!**"
            if cfg["pin_record"]:
                try:
                    if old_msg and old_ch == channel.id:
                        await channel.get_partial_message(old_msg).unpin(reason="Counting: new record")
                except discord.HTTPException:
                    pass
                try:
                    await channel.get_partial_message(st.last_message_id).pin(reason=f"Counting: record {st.record}")
                except discord.HTTPException as e:
                    log.warning("Could not pin the record message: %s", e)
                    extra += "\n⚠️ I could not pin it: I need the **Manage Messages** permission in this channel."
        st.current, st.last_user_id, st.last_message_id = 0, None, None
        return extra

    # ------------------------------------------------------------ listener
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        cfg = (await self.bot.settings.get(message.guild.id))["counting"]
        if not cfg["enabled"] or message.channel.id != cfg["channel"] or not isinstance(message.channel, discord.TextChannel):
            return
        text = message.content.strip()
        if not NUMBER.match(text):
            if cfg["strict"] and not message.author.guild_permissions.manage_messages:
                try:
                    await message.delete()
                except discord.HTTPException:
                    pass
            return
        number = int(text)
        async with self.locks.setdefault(message.guild.id, asyncio.Lock()):
            async with self.bot.db.session() as s:
                st = await self.state(s, message.guild.id)
                expected = st.current + 1
                same = (not cfg["allow_same_user"]) and st.last_user_id == message.author.id and st.current > 0
                if number == expected and not same:
                    st.current, st.last_user_id, st.last_message_id = number, message.author.id, message.id
                    await s.commit()
                    ok = True
                elif st.current == 0:          # nothing to break yet: just say the game starts at 1
                    try:
                        await message.add_reaction("❌")
                        await message.reply("The count starts at **1**!", mention_author=False, delete_after=8)
                    except discord.HTTPException:
                        pass
                    return
                else:
                    ok = False
                    reason = "You can't count twice in a row." if number == expected else f"Wrong number: **{expected}** was expected."
                    broken_at = st.current
                    extra = await self.finish_run(message.channel, st, cfg)
                    st.fails += 1
                    await s.commit()
                    record = st.record
        if ok:
            if cfg["react"]:
                try:
                    await message.add_reaction("✅")
                    if number % 100 == 0:
                        await message.add_reaction("💯")
                except discord.HTTPException:
                    pass
            return
        try:
            await message.add_reaction("❌")
        except discord.HTTPException:
            pass
        text = (cfg["fail_message"].replace("{user}", message.author.display_name).replace("{reason}", reason)
                .replace("{number}", str(number)).replace("{count}", str(broken_at)).replace("{record}", str(record)))
        await message.channel.send(text + extra, allowed_mentions=discord.AllowedMentions.none(), silent=bool(cfg.get("silent")))

    # ------------------------------------------------------------ catch-up after a downtime
    async def catch_up(self, guild: discord.Guild, since: datetime, gap_text: str = "") -> dict | None:
        """Replays the numbers typed while the bot was offline, so the count never gets lost.
        Valid numbers advance the count; wrong ones are NOT punished (nobody was there to judge them)."""
        cfg = (await self.bot.settings.get(guild.id))["counting"]
        ch = guild.get_channel(cfg["channel"] or 0)
        if not cfg["enabled"] or not isinstance(ch, discord.TextChannel):
            return None
        async with self.locks.setdefault(guild.id, asyncio.Lock()):
            async with self.bot.db.session() as s:
                st = await self.state(s, guild.id)
                start = st.current
                after = discord.Object(st.last_message_id) if st.last_message_id else since.replace(tzinfo=timezone.utc)
                done, ignored, nums = [], 0, []
                try:
                    async for m in ch.history(limit=1000, after=after, oldest_first=True):
                        if m.author.bot or not NUMBER.match(m.content.strip()):
                            continue
                        n = int(m.content.strip())
                        nums.append((n, m.author.id))
                        same = (not cfg["allow_same_user"]) and st.last_user_id == m.author.id and st.current > 0
                        if n == st.current + 1 and not same:
                            st.current, st.last_user_id, st.last_message_id = n, m.author.id, m.id
                            done.append(m)
                        else:
                            ignored += 1
                except discord.HTTPException as e:
                    log.warning("Counting catch-up: could not read the history: %s", e)
                    return None
                # the channel kept going from another number (someone slipped while nobody judged): follow the last run
                if ignored and len(nums) >= 2 and nums[-1][0] == nums[-2][0] + 1 and nums[-1][1] != nums[-2][1] and nums[-1][0] > st.current:
                    st.current, st.last_user_id, st.last_message_id = nums[-1][0], nums[-1][1], None
                await s.commit()
                now = st.current
        if not done and not ignored:
            return {"counted": 0, "ignored": 0, "now": now, "changed": False}
        if cfg["react"]:
            for m in done[-25:]:                       # a few reactions, never a flood (rate limits)
                try:
                    await m.add_reaction("✅")
                    await asyncio.sleep(0.4)
                except discord.HTTPException:
                    break
        note = (f"🛠️ I was offline{gap_text}. I caught up: the count is at **{now}** — next number: **{now + 1}**."
                + (f"\n_{ignored} message(s) with a wrong number were ignored (no one was here to judge them)._" if ignored else ""))
        try:
            await ch.send(note, allowed_mentions=discord.AllowedMentions.none(), silent=bool(cfg.get("silent")))
        except discord.HTTPException:
            pass
        return {"counted": len(done), "ignored": ignored, "now": now, "changed": True, "from": start}

    # ------------------------------------------------------------ cheating: deleted / edited number
    async def warn_cheat(self, guild_id: int, channel: discord.abc.Messageable, user_id: int | None, what: str) -> None:
        silent = bool((await self.bot.settings.get(guild_id))["counting"].get("silent"))
        async with self.bot.db.session() as s:
            st = await s.get(CountingState, guild_id)
        if st:
            try:
                await channel.send(f"👀 <@{user_id}> {what} The last number was **{st.current}**, next is **{st.current + 1}**.",
                                   allowed_mentions=discord.AllowedMentions.none(), silent=silent)
            except discord.HTTPException:
                pass

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        cfg = (await self.bot.settings.get(message.guild.id))["counting"]
        if not cfg["enabled"] or message.channel.id != cfg["channel"]:
            return
        async with self.bot.db.session() as s:
            st = await s.get(CountingState, message.guild.id)
        if st and st.last_message_id == message.id:
            await self.warn_cheat(message.guild.id, message.channel, message.author.id, "deleted their number!")

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if after.author.bot or not after.guild or before.content == after.content:
            return
        cfg = (await self.bot.settings.get(after.guild.id))["counting"]
        if not cfg["enabled"] or after.channel.id != cfg["channel"]:
            return
        async with self.bot.db.session() as s:
            st = await s.get(CountingState, after.guild.id)
        if st and st.last_message_id == after.id and after.content.strip() != str(st.current):
            await self.warn_cheat(after.guild.id, after.channel, after.author.id, "edited their number!")

    # ------------------------------------------------------------ commands
    group = app_commands.Group(name="counting", description="Counting game", guild_only=True)

    @group.command(name="status", description="Current number and best score of the counting game")
    async def status(self, interaction: discord.Interaction):
        cfg = (await self.bot.settings.get(interaction.guild_id))["counting"]
        async with self.bot.db.session() as s:
            st = await s.get(CountingState, interaction.guild_id)
        if not cfg["enabled"] or not cfg["channel"]:
            return await ui.reply(interaction, ui.warn("The counting game is not set up on this server."))
        cur, rec = (st.current if st else 0), (st.record if st else 0)
        lines = [f"**Channel:** <#{cfg['channel']}>", f"**Current number:** {cur} → next is **{cur + 1}**", f"**Best score:** {rec}"]
        if st and st.record_user_id:
            lines.append(f"**Record set by:** <@{st.record_user_id}>")
        if st and st.record_message_id and st.record_channel_id:
            lines.append(f"[Jump to the record message](https://discord.com/channels/{interaction.guild_id}/{st.record_channel_id}/{st.record_message_id})")
        lines.append(f"**Mistakes so far:** {st.fails if st else 0}")
        await ui.reply(interaction, ui.card("🔢 Counting game", *lines, color=ui.BRAND), ephemeral=False)

    @group.command(name="reset", description="Send the count back to 0 (the best score is kept)")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.checks.has_permissions(manage_guild=True)
    async def reset(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        err = await self.reset_count(interaction.guild)
        await ui.reply(interaction, ui.err(err) if err else ui.ok("The count is back to 0."))

    @group.command(name="set", description="Force the current number (to fix a desync)")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.checks.has_permissions(manage_guild=True)
    async def set_number(self, interaction: discord.Interaction, number: app_commands.Range[int, 0, 999999999]):
        async with self.bot.db.session() as s:
            st = await self.state(s, interaction.guild_id)
            st.current, st.last_user_id, st.last_message_id = number, None, None
            await s.commit()
        await ui.reply(interaction, ui.ok(f"Current number set to **{number}**: the next one is **{number + 1}**."))

    async def reset_count(self, guild: discord.Guild) -> str | None:
        cfg = (await self.bot.settings.get(guild.id))["counting"]
        ch = guild.get_channel(cfg["channel"] or 0)
        if not isinstance(ch, discord.TextChannel):
            return "Pick (and save) the counting channel first."
        async with self.bot.db.session() as s:
            st = await self.state(s, guild.id)
            extra = await self.finish_run(ch, st, cfg)
            await s.commit()
        try:
            await ch.send(f"🔄 The count was reset by the team. Next number: **1**.{extra}", allowed_mentions=discord.AllowedMentions.none(),
                          silent=bool(cfg.get("silent")))
        except discord.HTTPException as e:
            return f"Discord refused: {e.text}"
        return None


async def setup(bot):
    await bot.add_cog(Counting(bot))
