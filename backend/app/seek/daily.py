"""Nm7 Practice: daily practice. Every IST day one set of 5 items, the same for everyone (2 aptitude, 1 pseudocode,
1 SQL and 1 coding); the rules are in app/seek/daily_rules.py.

  GET /api/me/daily     today's set with what I have done today ("N of 5"), my current and best streak, whether this
                        week's freeze is used, and the last 30 days (done / frozen / today / missed)

The set is picked the first time a day is asked for and stored (daily_sets, _id = the IST day, no personal data), so
it never changes during the day and the 30-day no-repeat rule holds even when content changes. Stored sets expire
after 90 days (a TTL index): only the last 30 are needed.

Done is worked out on the server, with server time in Asia/Kolkata: aptitude answers (app/seek/aptitude.py) and coding
/ SQL solves (app/seek/coding.py) call `mark_solved` when an item is solved, and the GET checks today's items against
the same practice records (in case a mark was missed). Finishing the set earns practice points (app/seek/points.py:
15, +5 when every item was right the first time). A person's done items per day are kept in daily_progress
(_id = user:day). DPDP: in the retention schedule (3 years after the last change, like coding practice), erased with
the account (app/me/erase.py) and in "Download my data". Owner-only: every read is the signed-in person's own.
"""

import logging
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter
from pymongo.errors import DuplicateKeyError

from app.auth.deps import CustomerAuth
from app.core.db import APTITUDE_ANSWERS, CODING_PROGRESS, DAILY_PROGRESS, DAILY_SETS, DB
from app.core.time import now
from app.seek import daily_rules as D
from app.seek import points
from app.trust import retention as R

log = logging.getLogger("nm7.daily")

me = APIRouter(prefix="/api/me/daily", tags=["job seekers"])

KEEP_SETS = timedelta(days=90)

R.register(R.DataType("daily_practice", "Daily practice (the daily set items you finished, per day, for your streak)",
                      1095, 90, 1825, DAILY_PROGRESS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip

_sets: dict[str, list[dict[str, str]]] = {}  # a stored set never changes: kept in memory once read


def _bank() -> dict[str, Any]:
    from app.seek.mock.engine import bank

    return bank()


async def set_for(db, day: str, at: datetime | None = None) -> list[dict[str, str]]:
    """The day's set: the stored one, or picked now (from the live content and the sets of the 30 days before) and
    stored. Two requests at once pick the same set; the second insert loses and reads the first one back."""
    if day in _sets:
        return _sets[day]
    doc = await db[DAILY_SETS].find_one({"_id": day})
    if not doc:
        first = D.shift(day, -D.NO_REPEAT_DAYS)
        before = [s async for s in db[DAILY_SETS].find({"_id": {"$gte": first, "$lt": day}})]
        items = D.pick(day, D.pools(_bank()), D.recent_ids(before, day))
        t = at or now()
        doc = {"_id": day, "items": items, "created_at": t, "expires_at": t + KEEP_SETS}
        try:
            await db[DAILY_SETS].insert_one(doc)
        except DuplicateKeyError:
            doc = await db[DAILY_SETS].find_one({"_id": day}) or doc
    if len(_sets) > 7:
        _sets.clear()
    _sets[day] = doc["items"]
    return doc["items"]


async def _add_done(db, uid: str, day: str, ids: list[str], items: list[dict[str, str]], t: datetime) -> list[str]:
    doc = await db[DAILY_PROGRESS].find_one_and_update(
        {"_id": f"{uid}:{day}"},
        {
            "$addToSet": {"done": {"$each": ids}},
            "$set": {"updated_at": t, "total": len(items)},
            "$setOnInsert": {"user_id": uid, "day": day, "created_at": t},
        },
        upsert=True,
        return_document=True,
    )
    done = doc.get("done") or []
    if items and not doc.get("complete") and {x["id"] for x in items} <= set(done):
        await db[DAILY_PROGRESS].update_one({"_id": doc["_id"]}, {"$set": {"complete": True, "completed_at": t}})
        await points.on_daily(db, uid, day, items, t)  # practice points: 15 (+5 all right first time), never raises
    return done


async def mark_solved(db, uid: str, item_id: str, at: datetime | None = None) -> bool:
    """Called by the practice endpoints when an item is solved (an aptitude answer right, a coding / SQL problem
    accepted). Counts it for today (server time, IST) when it is in today's set. Never raises: practice saving must
    not fail because of daily practice."""
    try:
        t = at or now()
        day = D.ist_date(t)
        items = await set_for(db, day, t)
        if item_id not in {x["id"] for x in items}:
            return False
        await _add_done(db, uid, day, [item_id], items, t)
        return True
    except Exception:  # noqa: BLE001
        log.exception("daily practice: could not mark %s", item_id)
        return False


async def _check_records(db, uid: str, day: str, items: list[dict[str, str]], done: set[str]) -> list[str]:
    """Today's items not yet marked that the practice records show solved today."""
    left = [x for x in items if x["id"] not in done]
    if not left:
        return []
    mcq = [f"{uid}:{x['id']}" for x in left if x["kind"] in ("aptitude", "pseudocode")]
    code = [f"{uid}:{x['id']}" for x in left if x["kind"] in ("sql", "coding")]
    docs: dict[str, dict] = {}
    if mcq:
        docs |= {d["qid"]: d async for d in db[APTITUDE_ANSWERS].find({"_id": {"$in": mcq}})}
    if code:
        docs |= {d["pid"]: d async for d in db[CODING_PROGRESS].find({"_id": {"$in": code}})}
    return [x["id"] for x in left if D.done_from(x, docs.get(x["id"]), day)]


@me.get("")
async def today(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    t = now()
    day = D.ist_date(t)
    items = await set_for(db, day, t)
    mine = await db[DAILY_PROGRESS].find_one({"_id": f"{uid}:{day}"}) or {}
    done = set(mine.get("done") or [])
    found = await _check_records(db, uid, day, items, done)
    if found:
        done |= set(await _add_done(db, uid, day, found, items, t))
    complete = {d["day"] async for d in db[DAILY_PROGRESS].find({"user_id": uid, "complete": True}, {"day": 1})}
    st = D.streaks(complete, day)
    return {
        "day": day,
        "items": [{**x, "done": x["id"] in done} for x in items],
        "done": sum(1 for x in items if x["id"] in done),
        "total": len(items),
        "streak": {"current": st["current"], "best": st["best"], "freezeUsedThisWeek": st["freeze_used_this_week"]},
        "calendar": D.calendar(complete, st["frozen"], day),
    }
