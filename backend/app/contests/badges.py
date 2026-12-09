"""Contest badges (C3), given once per contest when its results are final (rating.on_final), from the same final ranks
as the rating (disqualified entries and deleted accounts left out first):

  top10    "Top 10%"   rank <= ceil(M / 10) (scoring.top10_cut, the activity bonus cut), at least one problem
                       solved, and at least TOP10_MIN people ranked (in a contest of 3, rank 1 is not "top 10%")
  top100   "Top 100"   rank <= 100, at least one problem solved, and more than 100 people ranked (otherwise everyone
                       who took part would be "top 100")
  streak4  "4-week contest streak"   took part in the Weekly Coding Contest 4 IST weeks in a row: a final, not
                       disqualified entry in a "coding" contest in this IST week (Monday to Sunday, India time) and in
                       each of the 3 weeks before it. Given when a run reaches 4 (the week 4 weeks back had none), so
                       one run gives it once; a new run after a missed week can give it again.

Per-contest badges are given for every kind (a Beginner Contest's Top 10% too); the streak counts only "coding".
Stored in contest_badges, _id = user:badge:contest, so giving them again changes nothing.

DPDP: contest_badges is in the retention schedule (3 years), in "Download my data" and erased with the account
(app/contests/record.py).
"""

from datetime import UTC, date, datetime, timedelta
from typing import Any

from pymongo.errors import DuplicateKeyError

from app.contests import scoring as S
from app.contests.schedule import ist_day
from app.core.db import CONTEST_BADGES, CONTEST_ENTRIES, CONTESTS
from app.core.time import IST, now
from app.trust import retention as R

TOP10_MIN = 10  # people ranked before a Top 10% badge means anything
TOP100 = 100
STREAK = 4  # IST weeks in a row
STREAK_KIND = "coding"
LABELS = {"top10": "Top 10%", "top100": "Top 100", "streak4": "4-week contest streak"}
ORDER = tuple(LABELS)

R.register(R.DataType("contest_badges", "Contest badges (Top 10%, Top 100, 4-week contest streak)",
                      1095, 365, 1825, CONTEST_BADGES, field="at",
                      note="Deleted 3 years after the contest, or with the account"))  # fmt: skip


def week_of(at: datetime) -> str:
    """The Monday (IST day, 'YYYY-MM-DD') of the IST week a moment falls in."""
    d = date.fromisoformat(ist_day(at))
    return (d - timedelta(days=d.weekday())).isoformat()


def weeks_back(monday: str, n: int) -> str:
    return (date.fromisoformat(monday) - timedelta(weeks=n)).isoformat()


def week_start_utc(monday: str) -> datetime:
    return datetime.combine(date.fromisoformat(monday), datetime.min.time(), IST).astimezone(UTC)


def top_badges(rank: int, total: int, score: int) -> list[str]:
    """The per-contest badges of one final row."""
    out = []
    if score <= 0:
        return out
    if total >= TOP10_MIN and rank <= S.top10_cut(total):
        out.append("top10")
    if total > TOP100 and rank <= TOP100:
        out.append("top100")
    return out


def streak_reached(weeks: set[str], this_week: str) -> bool:
    """True when `weeks` (IST Mondays with an entry) has this week and the 3 before it, but not the week 4 back."""
    run = all(weeks_back(this_week, i) in weeks for i in range(STREAK))
    return run and weeks_back(this_week, STREAK) not in weeks


async def _weeks_taken(db, uids: list[str], this_week: str, this_id: str) -> dict[str, set[str]]:
    """{uid: IST Mondays with a final, not disqualified coding entry} over this week and the STREAK weeks before."""
    lo, hi = week_start_utc(weeks_back(this_week, STREAK)), week_start_utc(weeks_back(this_week, -1))
    q = {"kind": STREAK_KIND, "status": "final", "org_id": None, "start_at": {"$gte": lo, "$lt": hi}}  # public only
    weeks = {c["_id"]: week_of(c["start_at"]) async for c in db[CONTESTS].find(q, {"start_at": 1})}
    weeks.pop(this_id, None)
    out: dict[str, set[str]] = {u: {this_week} for u in uids}
    if not weeks or not uids:
        return out
    eq = {"contest_id": {"$in": sorted(weeks)}, "user_id": {"$in": uids}}
    async for e in db[CONTEST_ENTRIES].find(eq, {"contest_id": 1, "user_id": 1, "disqualified": 1}):
        if not e.get("disqualified") and e["user_id"] in out:
            out[e["user_id"]].add(weeks[e["contest_id"]])
    return out


async def _give(db, uid: str, key: str, c: dict[str, Any], t: datetime, **more: Any) -> bool:
    doc = {"_id": f"{uid}:{key}:{c['_id']}", "user_id": uid, "key": key, "contest_id": c["_id"], "kind": c.get("kind"),
           "title": c.get("title") or "", "contest_start": c.get("start_at"), "at": t, **more}  # fmt: skip
    try:
        await db[CONTEST_BADGES].insert_one(doc)
    except DuplicateKeyError:
        return False
    return True


async def award(db, c: dict[str, Any], at: datetime | None = None) -> int:
    """Give this final contest's badges. Returns how many new ones (0 on a re-run)."""
    from app.contests.rating import final_ranks

    t = at or now()
    ranked, total = await final_ranks(db, c)
    n = 0
    for r in ranked:
        res = r["result"]
        for key in top_badges(r["rank"], total, res.score):
            n += await _give(db, res.uid, key, c, t, rank=r["rank"], total=total)
    if c.get("kind") == STREAK_KIND and ranked:
        this_week = week_of(c["start_at"])
        taken = await _weeks_taken(db, [r["result"].uid for r in ranked], this_week, c["_id"])
        for uid, weeks in sorted(taken.items()):
            if streak_reached(weeks, this_week):
                n += await _give(db, uid, "streak4", c, t, week=this_week)
    return n


async def badges_of(db, uid: str) -> list[dict[str, Any]]:
    from app.me.service import ms

    rows = [b async for b in db[CONTEST_BADGES].find({"user_id": uid}).sort("at", -1)]
    return [{"key": b["key"], "label": LABELS.get(b["key"], b["key"]), "contestId": b.get("contest_id"),
             "title": b.get("title") or "", "rank": b.get("rank"), "total": b.get("total"), "week": b.get("week"),
             "at": ms(b.get("contest_start") or b.get("at"))} for b in rows]  # fmt: skip


def counts(badges: list[dict[str, Any]]) -> dict[str, int]:
    out = dict.fromkeys(ORDER, 0)
    for b in badges:
        if b["key"] in out:
            out[b["key"]] += 1
    return out
