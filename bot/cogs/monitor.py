from __future__ import annotations

import asyncio
import logging
import os
import time
from datetime import timedelta

from discord.ext import commands, tasks
from sqlalchemy import delete, text

from ..db import MonitorSample, utcnow

log = logging.getLogger("osbot.monitor")
KEEP_DAYS = 3


def read_ram_mb() -> float:
    """Memory used by the bot process, in MB."""
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024
    except OSError:
        pass
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except Exception:
        return 0.0


def read_ram_limit_mb() -> float:
    """Memory limit of the container (or of the machine). 0 = unknown."""
    for path in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            raw = open(path).read().strip()
            if raw.isdigit() and int(raw) < 1 << 42:
                return int(raw) / 1048576
        except OSError:
            pass
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) / 1024
    except OSError:
        pass
    return 0.0


class Monitor(commands.Cog):
    """Samples the health of the bot every minute (CPU, memory, latency) for the dashboard."""

    def __init__(self, bot):
        self.bot = bot
        self.started = time.time()
        self.last: dict = {}
        self.n = 0
        self._cpu = (time.process_time(), time.monotonic())
        self.loop.start()

    def cog_unload(self):
        self.loop.cancel()

    async def sample(self) -> dict:
        t0 = time.perf_counter()
        await asyncio.sleep(0.25)
        lag = max(0.0, (time.perf_counter() - t0 - 0.25) * 1000)
        cpu_t, mono = time.process_time(), time.monotonic()
        cpu = max(0.0, (cpu_t - self._cpu[0]) / max(mono - self._cpu[1], 0.001) * 100)
        self._cpu = (cpu_t, mono)
        t1 = time.perf_counter()
        try:
            async with self.bot.db.session() as s:
                await s.execute(text("SELECT 1"))
            db_ms = (time.perf_counter() - t1) * 1000
        except Exception:
            db_ms = -1
        lat = self.bot.latency
        gw = round(lat * 1000, 1) if lat == lat and lat != float("inf") else 0.0
        self.last = {"cpu": round(cpu, 1), "ram_mb": round(read_ram_mb(), 1), "ram_limit_mb": round(read_ram_limit_mb(), 1),
                     "gateway_ms": gw, "db_ms": round(db_ms, 1), "lag_ms": round(lag, 1)}
        return self.last

    @tasks.loop(minutes=1)
    async def loop(self):
        data = await self.sample()
        async with self.bot.db.session() as s:
            s.add(MonitorSample(ts=utcnow(), **data))
            self.n += 1
            if self.n % 360 == 1:   # every 6 hours
                await s.execute(delete(MonitorSample).where(MonitorSample.ts < utcnow() - timedelta(days=KEEP_DAYS)))
            await s.commit()

    @loop.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()
        self._cpu = (time.process_time(), time.monotonic())


async def setup(bot):
    await bot.add_cog(Monitor(bot))
