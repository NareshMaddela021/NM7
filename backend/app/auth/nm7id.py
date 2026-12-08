"""The permanent nm7 ID (PR U1): NM7-YY-NNNNNN, e.g. NM7-26-001234, one per account, every account type.

- YY is the two-digit year the account was created, in India time (IST).
- NNNNNN counts up within that year from 000001; it grows to 7 digits only if a year passes 999,999.
- Given at sign-up by `assign` (the one shared function every place that makes an account calls): one counter
  document per year in `counters` (_id "nm7_id:2026"), incremented with $inc, so two sign-ups at the same moment
  never get the same number. A unique index on `nm7_id` (users and recruiters) is the second guard.
- Never reused (the counter only goes up; a number taken by a sign-up that is later dropped stays unused) and never
  changed: it is written only where the account has none, whatever happens to the email, phone or name.
- Sign-up never fails because of it: the account is saved first, the ID is added right after (3 tries); if that still
  fails the error is logged and the account works without it until `GET /api/auth/me` (which tries again) or the
  backfill gives it one.

Because the numbers count up, the ID is never a way in: it is not a sign-in name, no public page looks anyone up by
it, and the only lookup (Admin → Users search and the user page) needs admin two-step login and is audit-logged.

Backfill for accounts made before this existed: `backfill` numbers them by the year of their created date, in
sign-up order (created date, then id), and skips anyone who already has one, so running it again changes nothing.
It runs once as a start-up migration (`run_migration`, a marker in `settings`) and on demand with
`python -m app.cli nm7-id-backfill --dry-run | --apply`.
"""

import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.db import COUNTERS, RECRUITERS, SETTINGS, USERS
from app.core.time import IST, now

log = logging.getLogger("nm7.nm7id")

FIELD = "nm7_id"
TRIES = 3
ACCOUNT_COLLECTIONS = (USERS, RECRUITERS)  # people, and company / college recruiter accounts
MIGRATION_ID = "migration:nm7_id_backfill"
STALE = timedelta(hours=1)  # a migration that started this long ago without finishing is taken over
_ID_RE = re.compile(r"^NM7(\d{2})(\d{6,7})$")


def year_of(created_at: datetime | None) -> int:
    """The IST calendar year an account was created (a stored time without a zone is UTC)."""
    t = created_at or now()
    if t.tzinfo is None:
        t = t.replace(tzinfo=UTC)
    return t.astimezone(IST).year


def format_id(year: int, n: int) -> str:
    """NM7-26-000001. Six digits, seven only past 999,999."""
    if n < 1:
        raise ValueError("the number starts at 1")
    return f"NM7-{year % 100:02d}-{n:06d}"


def normalize(q: str | None) -> str | None:
    """A typed nm7 ID in its stored form, or None if it isn't one. Any case, with or without dashes or spaces:
    'nm7 26 001234', 'NM726001234' and 'nm7-26-001234' all give 'NM7-26-001234'."""
    s = re.sub(r"[\s\-_.]", "", str(q or "")).upper()
    m = _ID_RE.match(s)
    if not m:
        return None
    n = int(m.group(2))
    if n < 1 or (len(m.group(2)) == 7 and n <= 999_999):  # a 7-digit form exists only past 999,999
        return None
    return f"NM7-{m.group(1)}-{m.group(2)}"


def counter_id(year: int) -> str:
    return f"nm7_id:{year}"


async def take_numbers(db, year: int, count: int = 1) -> int:
    """Reserves `count` numbers of `year` at once ($inc on the year's counter) and returns the LAST one; the block
    is last-count+1 .. last. Two callers never get overlapping blocks."""
    for attempt in range(TRIES):
        try:
            doc = await db[COUNTERS].find_one_and_update(
                {"_id": counter_id(year)},
                {"$inc": {"value": count}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            return int(doc["value"])
        except DuplicateKeyError:  # two first sign-ups of a year made the counter at the same moment: go again
            if attempt == TRIES - 1:
                raise
    raise RuntimeError("unreachable")


async def _assign_once(db, coll: str, doc_id: Any) -> str | None:
    doc = await db[coll].find_one({"_id": doc_id}, {FIELD: 1, "created_at": 1})
    if not doc:
        return None
    if doc.get(FIELD):
        return doc[FIELD]
    year = year_of(doc.get("created_at"))
    nid = format_id(year, await take_numbers(db, year))
    r = await db[coll].update_one({"_id": doc_id, FIELD: None}, {"$set": {FIELD: nid}})
    if r.modified_count:
        return nid
    # someone else gave it one in between (that number of ours stays unused: never reused)
    return ((await db[coll].find_one({"_id": doc_id}, {FIELD: 1})) or {}).get(FIELD)


async def assign(db, doc_id: Any, coll: str = USERS) -> str | None:
    """Gives the account its nm7 ID if it has none and returns it (the existing one if it has one). Never raises:
    after TRIES failures it logs and returns None, so a sign-up is never broken by it."""
    for attempt in range(TRIES):
        try:
            return await _assign_once(db, coll, doc_id)
        except Exception:  # noqa: BLE001 — a duplicate number (unique index) or a hiccup: try again, then log
            if attempt == TRIES - 1:
                log.exception("nm7 ID not assigned for an account in %s (the backfill or next sign-in retries)", coll)
    return None


def plan_backfill(rows: list[dict[str, Any]]) -> dict[int, list[tuple[str, Any]]]:
    """{year: [(collection, id) in sign-up order]} for the accounts without an ID (rows: {_id, created_at, nm7_id?,
    _coll?}). Sign-up order is the created date, then the id (two accounts made in the same instant)."""
    todo = [r for r in rows if not r.get(FIELD)]
    todo.sort(key=lambda r: (_utc(r.get("created_at")), str(r["_id"])))
    out: dict[int, list[Any]] = {}
    for r in todo:
        out.setdefault(year_of(r.get("created_at")), []).append((r.get("_coll", USERS), r["_id"]))
    return out


def _utc(t: datetime | None) -> datetime:
    if t is None:
        return datetime.max.replace(tzinfo=UTC)
    return t if t.tzinfo else t.replace(tzinfo=UTC)


async def backfill(db, apply: bool = False) -> dict[str, Any]:
    """Numbers every real account that has no nm7 ID (made-up demo and test people are left out). Per year: one $inc
    reserves the whole block, then the accounts get it in sign-up order. Idempotent: an account that has an ID (or
    gets one meanwhile from a sign-in) is skipped. Dry run (apply=False): counts only, nothing written."""
    rows: list[dict[str, Any]] = []
    for coll in ACCOUNT_COLLECTIONS:
        # a linked admin sign-in (PR U2) is not a second person: the nm7 ID is on the account it is linked to
        q = {FIELD: None, "demo": {"$ne": True}, "test_user": {"$ne": True}, "deleted_at": None, "linked_user_id": None}
        rows += [{**r, "_coll": coll} async for r in db[coll].find(q, {"_id": 1, "created_at": 1})]
    plan = plan_backfill(rows)
    stats: dict[str, Any] = {"accounts": sum(len(v) for v in plan.values()), "assigned": 0, "years": {}}
    for year in sorted(plan):
        ids = plan[year]
        stats["years"][str(year)] = len(ids)
        if not apply:
            continue
        last = await take_numbers(db, year, len(ids))
        n = last - len(ids)
        for coll, doc_id in ids:
            n += 1
            try:
                r = await db[coll].update_one({"_id": doc_id, FIELD: None}, {"$set": {FIELD: format_id(year, n)}})
            except DuplicateKeyError:  # can't happen with a counter that only goes up; never overwrite
                log.error("nm7 ID %s already taken; account skipped (run the backfill again)", format_id(year, n))
                continue
            stats["assigned"] += r.modified_count
    return stats


async def run_migration(db) -> bool:
    """Start-up: the backfill once (a marker in `settings`; a run that died more than an hour ago is taken over).
    The CLI runs it again any time. Returns True when it ran now."""
    t = now()
    try:
        await db[SETTINGS].insert_one({"_id": MIGRATION_ID, "started_at": t})
    except DuplicateKeyError:
        r = await db[SETTINGS].update_one(
            {"_id": MIGRATION_ID, "done_at": None, "started_at": {"$lt": t - STALE}}, {"$set": {"started_at": t}}
        )
        if not r.modified_count:
            return False
    st = await backfill(db, apply=True)
    await db[SETTINGS].update_one({"_id": MIGRATION_ID}, {"$set": {"done_at": now(), "assigned": st["assigned"]}})
    log.info("nm7 ID backfill: %s account(s) numbered", st["assigned"])
    return True
