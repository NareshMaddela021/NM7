"""Hotfix 1 Dec: heavy public reads are shared (a short cache, one load per key at a time, a cap on loads at once)."""

import asyncio
from datetime import UTC, datetime, timedelta

from app.core import shortcache as SC
from app.core.shortcache import ShortCache, key_of


async def test_keeps_for_ttl_and_shares_one_load():
    c = ShortCache(ttl=60)
    calls = 0

    async def load():
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.05)
        return [1, 2, 3]

    got = await asyncio.gather(*(c.get("k", load) for _ in range(20)))  # 20 at once: one database read
    assert calls == 1 and all(g == [1, 2, 3] for g in got)
    assert await c.get("k", load) == [1, 2, 3] and calls == 1  # still fresh
    assert await c.get("other", load) and calls == 2


async def test_expires_and_ttl_zero_keeps_nothing(monkeypatch):
    c = ShortCache(ttl=60)
    n = 0

    async def load():
        nonlocal n
        n += 1
        return n

    t = [1000.0]
    monkeypatch.setattr(SC.time, "monotonic", lambda: t[0])
    assert await c.get("k", load) == 1
    t[0] += 59
    assert await c.get("k", load) == 1
    t[0] += 2
    assert await c.get("k", load) == 2  # past 60 s: read again
    z = ShortCache(ttl=0)
    assert await z.get("k", load) == 3 and await z.get("k", load) == 4  # off: every call reads


async def test_a_failed_load_is_not_kept_and_waiters_get_the_error():
    c = ShortCache(ttl=60)
    n = 0

    async def bad():
        nonlocal n
        n += 1
        await asyncio.sleep(0.01)
        raise RuntimeError("db down")

    res = await asyncio.gather(*(c.get("k", bad) for _ in range(5)), return_exceptions=True)
    assert n == 1 and all(isinstance(r, RuntimeError) for r in res)

    async def good():
        return "ok"

    assert await c.get("k", good) == "ok"  # the failure was not cached


async def test_limit_caps_loads_running_together():
    c = ShortCache(ttl=60, limit=2)
    running = peak = 0

    async def load():
        nonlocal running, peak
        running += 1
        peak = max(peak, running)
        await asyncio.sleep(0.02)
        running -= 1
        return 1

    await asyncio.gather(*(c.get(f"k{i}", load) for i in range(8)))  # 8 different keys
    assert peak == 2


async def test_oldest_entries_drop_past_the_size():
    c = ShortCache(ttl=60, max_entries=3)

    async def load():
        return 1

    for i in range(5):
        await c.get(f"k{i}", load)
    assert list(c._data) == ["k2", "k3", "k4"]


def test_key_ignores_the_clock_but_not_the_filters():
    a = {"$and": [{"status": "active"}, {"closes_at": {"$gt": datetime.now(UTC)}}]}
    b = {"$and": [{"status": "active"}, {"closes_at": {"$gt": datetime.now(UTC) + timedelta(seconds=5)}}]}
    assert key_of("r", a) == key_of("r", b)  # "now" moves every request: same key
    assert key_of("r", a) != key_of("r", {"$and": [{"status": "closed"}]})
    assert key_of("r", {"x": 1, "y": 2}) == key_of("r", {"y": 2, "x": 1})


def test_seconds_only_in_production_with_an_off_switch(monkeypatch):
    from app.core.config import get_settings

    assert SC.seconds() == 0  # tests (and the e2e stack): nothing kept, results always fresh

    class Prod:
        app_env = "prod"

    monkeypatch.setattr("app.core.config.get_settings", lambda: Prod())
    monkeypatch.delenv("JOBS_CACHE_SECONDS", raising=False)
    assert SC.seconds() == 60 and SC.seconds(600) == 600
    monkeypatch.setenv("JOBS_CACHE_SECONDS", "0")
    assert SC.seconds() == 0  # the off switch on Render
    monkeypatch.setenv("JOBS_CACHE_SECONDS", "junk")
    assert SC.seconds() == 60
    assert get_settings  # the real one is untouched outside this test


async def test_stale_answer_is_served_at_once_while_one_refresh_runs(monkeypatch):
    """Hotfix 2: after expiry the old answer comes back straight away and ONE background load refreshes it."""
    c = ShortCache(ttl=60, stale=1800)
    t = [1000.0]
    monkeypatch.setattr(SC.time, "monotonic", lambda: t[0])
    n = 0
    gate = asyncio.Event()

    async def load():
        nonlocal n
        n += 1
        if n > 1:
            await gate.wait()  # the refresh is slow (the database)
        return n

    assert await c.get("k", load) == 1
    t[0] += 61  # expired, inside the stale window
    got = await asyncio.gather(*(c.get("k", load) for _ in range(10)))
    assert got == [1] * 10  # nobody waits
    await asyncio.sleep(0)
    assert n == 2  # one refresh, not ten
    gate.set()
    await asyncio.sleep(0.01)
    assert await c.get("k", load) == 2  # refreshed
    t[0] += 61 + 1800  # past the stale window: a normal (waiting) load
    gate.set()
    assert await c.get("k", load) == 3


async def test_a_failed_refresh_keeps_the_old_answer(monkeypatch):
    c = ShortCache(ttl=60, stale=1800)
    t = [1000.0]
    monkeypatch.setattr(SC.time, "monotonic", lambda: t[0])

    async def ok():
        return "old"

    async def bad():
        raise RuntimeError("db slow")

    assert await c.get("k", ok) == "old"
    t[0] += 61
    assert await c.get("k", bad) == "old"
    await asyncio.sleep(0.01)
    assert await c.get("k", bad) == "old"  # still served; the next visit tries again
