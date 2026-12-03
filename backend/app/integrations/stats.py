"""Integrations: small daily counts for Admin → Integrations (counts only, never a person's data).

One document per IST day and kind in `integration_stats`, kept 120 days (a TTL index on expires_at):
  {day}|mail              mails to Nm7 application addresses that were refused, by reason (spam_words, rate_address …)
  {day}|boards|{system}   public company job boards read: found, India, created, updated, review, rejected, skipped
"""

from datetime import timedelta
from typing import Any

from app.core.db import INTEGRATION_STATS
from app.core.time import ist_day, now

KEEP = timedelta(days=120)


async def _inc(db, key: str, day: str, inc: dict[str, int], extra: dict[str, Any] | None = None) -> None:
    inc = {k: int(v) for k, v in inc.items() if v}
    if not inc:
        return
    await db[INTEGRATION_STATS].update_one(
        {"_id": key},
        {"$inc": inc, "$set": {"day": day, "expires_at": now() + KEEP, **(extra or {})}},
        upsert=True,
    )


async def note_mail(db, reason: str) -> None:
    """A mail to an Integrations address was refused (nothing of it is stored; only this count)."""
    day = ist_day()
    safe = "".join(ch for ch in str(reason or "other") if ch.isalnum() or ch == "_")[:30] or "other"
    await _inc(db, f"{day}|mail", day, {f"refused.{safe}": 1, "refused_total": 1}, {"kind": "mail"})


async def note_boards(db, system: str, counts: dict[str, int]) -> None:
    day = ist_day()
    await _inc(db, f"{day}|boards|{system}", day, counts, {"kind": "boards", "system": system})


async def days(db, kind: str, n: int = 14) -> list[dict[str, Any]]:
    start = ist_day(now() - timedelta(days=n - 1))
    return await db[INTEGRATION_STATS].find({"kind": kind, "day": {"$gte": start}}).sort("day", -1).to_list(500)
