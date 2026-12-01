"""A short in-memory cache for heavy public reads (the job search's candidate list, the board's city list, a job
page's similar jobs), so many visitors in the same minute share one database read.

- Each entry lives for `ttl` seconds; the oldest entries are dropped past `max_entries`.
- Single flight: when several requests miss the same key at once, one of them loads it and the rest wait for that
  result instead of each running the same query.
- `limit` caps how many different loads run at the same time (a semaphore), so a burst of heavy searches waits its
  turn instead of crowding out sign-in, /me and job pages.

Values are shared between requests: callers must not change them (copy a list before sorting it in place).
Per process only (the API runs one process); a restart simply starts empty.
"""

import asyncio
import json
import os
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from datetime import date, datetime
from typing import Any


def _clock() -> float:
    """The cache's clock (tests replace this, never time.monotonic itself: asyncio's own timers use that)."""
    return time.monotonic()


def seconds(default: int = 60) -> int:
    """How long heavy public reads are kept: JOBS_CACHE_SECONDS (0 turns keeping off), and only in production, where
    a result up to a minute old is fine; tests and the e2e stack add jobs and search for them straight away."""
    from app.core.config import get_settings

    if get_settings().app_env != "prod":
        return 0
    try:
        return max(0, int(os.environ.get("JOBS_CACHE_SECONDS", default)))
    except ValueError:
        return default


def key_of(*parts: Any) -> str:
    """A stable key for query parts. Dates and times become one placeholder: "now" in a filter (e.g. a closing date
    after now) must not make every request a new key; a result at most `ttl` seconds old is fine."""

    def plain(o: Any) -> str:
        return "<t>" if isinstance(o, (datetime, date)) else repr(o)

    return json.dumps(parts, default=plain, sort_keys=True, separators=(",", ":"))


class ShortCache:
    """`stale`: for this many seconds after an entry expires it is still served at once while ONE background load
    refreshes it (stale-while-revalidate), so after the first load visitors never wait on the database. 0 = off."""

    def __init__(self, ttl: float, max_entries: int = 256, limit: int | None = None, stale: float = 0) -> None:
        self.ttl = ttl
        self.stale = stale
        self.max_entries = max_entries
        self._data: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._inflight: dict[str, asyncio.Future] = {}
        self._tasks: set[asyncio.Task] = set()
        self._limit = asyncio.Semaphore(limit) if limit else None
        self.hits = 0
        self.misses = 0

    def clear(self) -> None:
        self._data.clear()

    def _lookup(self, key: str) -> tuple[str, Any]:
        """("fresh" | "stale" | "none", value)."""
        got = self._data.get(key)
        if not got:
            return "none", None
        t = _clock()
        if got[0] > t:
            return "fresh", got[1]
        if self.ttl > 0 and self.stale > 0 and got[0] + self.stale > t:
            return "stale", got[1]
        self._data.pop(key, None)
        return "none", None

    async def get(self, key: str, load: Callable[[], Awaitable[Any]]) -> Any:
        state, value = self._lookup(key)
        if state == "fresh":
            self.hits += 1
            return value
        if state == "stale":  # answer now, refresh behind the scenes (once)
            self.hits += 1
            if key not in self._inflight:  # claim the refresh now, so the next visitor doesn't start another
                self._inflight[key] = asyncio.get_running_loop().create_future()
                task = asyncio.create_task(self._refresh(key, load))
                self._tasks.add(task)
                task.add_done_callback(self._tasks.discard)
            return value
        if (waiting := self._inflight.get(key)) is not None:  # someone is loading it: share their answer
            self.hits += 1
            return await asyncio.shield(waiting)
        self.misses += 1
        return await self._load(key, load)

    async def _refresh(self, key: str, load: Callable[[], Awaitable[Any]]) -> None:
        try:
            await self._load(key, load)
        except Exception:  # a failed refresh keeps the old answer until it is too old; the next visit tries again
            pass

    async def _load(self, key: str, load: Callable[[], Awaitable[Any]]) -> Any:
        fut = self._inflight.get(key)  # a background refresh claimed it already
        if fut is None or fut.done():
            fut = asyncio.get_running_loop().create_future()
            self._inflight[key] = fut
        try:
            if self._limit:
                async with self._limit:
                    value = await load()
            else:
                value = await load()
        except BaseException as e:  # the waiters get the same error; nothing is cached
            if not fut.done():
                fut.set_exception(e)
                fut.exception()  # mark it retrieved, so an unawaited failure is not logged as "never retrieved"
            raise
        finally:
            self._inflight.pop(key, None)
        if self.ttl > 0:  # ttl 0: no keeping, only the shared load and the limit
            self._data[key] = (_clock() + self.ttl, value)
            self._data.move_to_end(key)
            while len(self._data) > self.max_entries:
                self._data.popitem(last=False)
        if not fut.done():
            fut.set_result(value)
        return value
