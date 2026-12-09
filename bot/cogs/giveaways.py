from __future__ import annotations

import json
import logging
import random
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks
from sqlalchemy import func, select

from .. import ui
from ..db import Giveaway, GiveawayEntry, utcnow
from ..utils.helpers import fmt_duration, parse_duration, trunc, ts

log = logging.getLogger("osbot.giveaways")


class Giveaways(commands.Cog):
    gw = app_commands.Group(name="giveaway", description="Giveaways", guild_only=True,
                            default_permissions=discord.Permissions(manage_guild=True))

    def __init__(self, bot):
        self.bot = bot
        bot.routes["gw"] = self.on_component
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    # ------------------------------------------------------------ rendering
    async def entries_count(self, gid: int) -> int:
        async with self.bot.db.session() as s:
            return await s.scalar(select(func.count()).select_from(GiveawayEntry).where(GiveawayEntry.giveaway_id == gid)) or 0

    async def view(self, g: Giveaway) -> discord.ui.LayoutView:
        n = await self.entries_count(g.id)
        if g.ended:
            winners = json.loads(g.winner_ids or "[]")
            wtxt = ", ".join(f"<@{w}>" for w in winners) if winners else "No valid participant"
            return ui.card(f"🎉 {g.prize}", trunc(g.description or "", 1500), f"**Ended** {ts(g.ends_at)}", f"**Winner(s):** {wtxt}",
                           f"**Host:** <@{g.host_id}>", footer=f"{n} participant(s)", color=ui.MOON,
                           buttons=[ui.button("Giveaway ended", f"gw:{g.id}", discord.ButtonStyle.secondary, "🏁", disabled=True)])
        req = f"\n**Required role:** <@&{g.required_role}>" if g.required_role else ""
        if g.required_invites:
            req += f"\n**Invites required:** {g.required_invites} (only invites made since this giveaway started count)"
        return ui.card(f"🎉 {g.prize}", trunc(g.description or "", 1500), f"**Ends:** {ts(g.ends_at)} ({ts(g.ends_at, 'F')})",
                       f"**Winners:** {g.winners}\n**Host:** <@{g.host_id}>{req}",
                       footer=f"{n} participant(s) • click again to leave", color=ui.BRAND,
                       buttons=[ui.button("Enter", f"gw:{g.id}", discord.ButtonStyle.success, "🎉")])

    async def refresh(self, g: Giveaway):
        ch = self.bot.get_channel(g.channel_id)
        if not ch or not g.message_id:
            return
        try:
            msg = ch.get_partial_message(g.message_id)
            await msg.edit(view=await self.view(g))
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------ commands
    @gw.command(name="start", description="Start a giveaway in this channel")
    @app_commands.describe(prize="What is being won", duration="E.g. 1h, 2d, 1w", winners="Number of winners",
                           required_role="Role required to enter", description="Explain the giveaway: rules, details... (optional)",
                           invites="Invites to make AFTER the start to enter (temporary counter, 0 = none)",
                           ping="Mention the giveaway role (set in the panel)")
    async def start(self, interaction: discord.Interaction, prize: str, duration: str,
                    winners: app_commands.Range[int, 1, 20] = 1, required_role: discord.Role | None = None,
                    description: app_commands.Range[str, 1, 1500] | None = None,
                    invites: app_commands.Range[int, 0, 100] = 0, ping: bool = True):
        secs = parse_duration(duration)
        if not secs or secs < 10:
            return await ui.reply(interaction, ui.err("Invalid duration. Examples: `30m`, `2h`, `3d`."))
        if invites and not await self.invites_enabled(interaction.guild_id):
            return await ui.reply(interaction, ui.err("Turn on **Invites** in the panel first (Team → Invites): the bot cannot count invites otherwise."))
        await interaction.response.defer(ephemeral=True)
        g = await self.create(interaction.channel, prize, secs, winners, required_role.id if required_role else None, interaction.user.id,
                              description or "", invites, ping)
        await ui.reply(interaction, ui.ok(f"Giveaway **#{g.id}** started for {fmt_duration(secs)}."))

    async def invites_enabled(self, guild_id: int) -> bool:
        return bool((await self.bot.settings.get(guild_id))["invites"]["enabled"])

    async def create(self, channel, prize: str, secs: int, winners: int, required_role: int | None, host_id: int,
                     description: str = "", required_invites: int = 0, ping: bool = True) -> Giveaway:
        cfg = (await self.bot.settings.get(channel.guild.id))["giveaways"]
        now = utcnow()
        async with self.bot.db.session() as s:
            g = Giveaway(guild_id=channel.guild.id, channel_id=channel.id, prize=prize[:200], description=description.strip()[:1500] or None,
                         host_id=host_id, winners=winners, required_role=required_role, required_invites=max(0, required_invites),
                         created_at=now, ends_at=now + timedelta(seconds=secs))
            s.add(g)
            await s.commit()
            await s.refresh(g)
            msg = await channel.send(view=await self.view(g), allowed_mentions=discord.AllowedMentions.none(), silent=bool(cfg.get("silent")))
            g.message_id = msg.id
            await s.commit()
        role = channel.guild.get_role(cfg.get("ping_role") or 0)
        if ping and cfg.get("ping_on_start", True) and role:
            try:   # a view cannot carry text, so the mention is a short separate message
                await channel.send(content=f"🎉 {role.mention} a new giveaway just started!", delete_after=15,
                                   allowed_mentions=discord.AllowedMentions(roles=[role]))
            except discord.HTTPException:
                pass
        return g

    @gw.command(name="end", description="End a giveaway now")
    async def end_cmd(self, interaction: discord.Interaction, number: int):
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            g = await s.get(Giveaway, number)
        if not g or g.guild_id != interaction.guild_id or g.ended:
            return await ui.reply(interaction, ui.err("Giveaway not found or already ended."))
        await self.finish(g)
        await ui.reply(interaction, ui.ok("Giveaway ended."))

    @gw.command(name="reroll", description="Draw new winners")
    async def reroll(self, interaction: discord.Interaction, number: int):
        await interaction.response.defer(ephemeral=True)
        async with self.bot.db.session() as s:
            g = await s.get(Giveaway, number)
        if not g or g.guild_id != interaction.guild_id or not g.ended:
            return await ui.reply(interaction, ui.err("This giveaway has not ended (or was not found)."))
        await self.finish(g, reroll=True)
        await ui.reply(interaction, ui.ok("New draw done."))

    @gw.command(name="list", description="Running giveaways")
    async def list_cmd(self, interaction: discord.Interaction):
        async with self.bot.db.session() as s:
            rows = (await s.scalars(select(Giveaway).where(Giveaway.guild_id == interaction.guild_id, Giveaway.ended.is_(False)))).all()
        lines = [f"`#{g.id}` **{trunc(g.prize, 60)}** • ends {ts(g.ends_at)} • <#{g.channel_id}>" for g in rows]
        await ui.reply(interaction, ui.card("Running giveaways", *(lines or ["No running giveaways."])))

    # ------------------------------------------------------------ entries
    async def on_component(self, interaction: discord.Interaction, args: list[str]):
        gid = int(args[0])
        async with self.bot.db.session() as s:
            g = await s.get(Giveaway, gid)
            if not g or g.ended:
                return await ui.reply(interaction, ui.err("This giveaway has ended."))
            if g.required_role and g.required_role not in [r.id for r in interaction.user.roles]:
                return await ui.reply(interaction, ui.err(f"You need the <@&{g.required_role}> role to enter."))
            entry = await s.get(GiveawayEntry, (gid, interaction.user.id))
            if not entry and g.required_invites:
                have = await self.invite_count(g, interaction.user.id)
                if have < g.required_invites:
                    return await ui.reply(interaction, ui.err(
                        f"You need **{g.required_invites} invite(s)** made since this giveaway started (you have **{have}**). "
                        "Invite your friends with your own server invite link, then click again!"))
            if entry:
                await s.delete(entry)
                msg = "You left this giveaway."
            else:
                s.add(GiveawayEntry(giveaway_id=gid, user_id=interaction.user.id))
                msg = "You're in, good luck! 🍀"
            await s.commit()
        await ui.reply(interaction, ui.ok(msg))
        await self.refresh(g)

    async def invite_count(self, g: Giveaway, user_id: int) -> int:
        """Temporary counter: invites made since the giveaway started."""
        inv = self.bot.get_cog("Invites")
        if not inv:
            return 0
        fake = (await self.bot.settings.get(g.guild_id))["invites"]["fake_days"]
        return await inv.count_since(g.guild_id, user_id, g.created_at or g.ends_at, fake)

    # ------------------------------------------------------------ ending
    async def finish(self, g: Giveaway, reroll: bool = False):
        guild = self.bot.get_guild(g.guild_id)
        async with self.bot.db.session() as s:
            ids = list((await s.scalars(select(GiveawayEntry.user_id).where(GiveawayEntry.giveaway_id == g.id))).all())
        pool = []
        for uid in ids:
            m = guild.get_member(uid) if guild else None
            if m and (not g.required_role or g.required_role in [r.id for r in m.roles]):
                if g.required_invites and await self.invite_count(g, uid) < g.required_invites:
                    continue   # friends invited during the giveaway left again
                pool.append(uid)
        previous = set(json.loads(g.winner_ids or "[]")) if reroll else set()
        pool = [u for u in pool if u not in previous] or pool
        winners = random.sample(pool, min(g.winners, len(pool)))
        async with self.bot.db.session() as s:
            row = await s.get(Giveaway, g.id)
            row.ended, row.winner_ids = True, json.dumps(winners)
            await s.commit()
            g = row
        await self.refresh(g)
        ch = self.bot.get_channel(g.channel_id)
        if ch:
            text = (f"🎉 Congratulations {', '.join(f'<@{w}>' for w in winners)}! You won **{g.prize}**."
                    if winners else f"😕 No valid participant for **{g.prize}**.")
            try:
                await ch.send(view=ui.card(None, text, color=ui.OK if winners else ui.WARN),
                              allowed_mentions=discord.AllowedMentions(users=True),
                              reference=discord.MessageReference(message_id=g.message_id, channel_id=g.channel_id, fail_if_not_exists=False) if g.message_id else None)
            except discord.HTTPException:
                pass

    @tasks.loop(seconds=15)
    async def loop(self):
        async with self.bot.db.session() as s:
            due = (await s.scalars(select(Giveaway).where(Giveaway.ended.is_(False), Giveaway.ends_at <= utcnow()))).all()
        for g in due:
            try:
                await self.finish(g)
            except Exception:
                log.exception("Could not end giveaway %s", g.id)

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Giveaways(bot))
