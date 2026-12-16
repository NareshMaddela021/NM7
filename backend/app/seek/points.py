"""Nm7 Practice points and the activity grid. The rules (points per source, the 300-a-day cap, the grid, the streaks)
are in app/seek/points_rules.py; this module keeps the ledger and gives everyone else small helpers.

  GET /api/me/points    my total points, this week's (ISO week, IST), my activity streak (current and best), my
                        activities in the last year, the 53-week grid with each day's activities and points per
                        source, and whether "Show my activity" is on for my Job Profile

Kept on the server only, never sent by the browser: the practice endpoints call one `on_*` hook after they save
(coding.py, aptitude.py, daily.py, mock/router.py, roadmap_proofs.py, essay/router.py, basics.py,
app/lessons/router.py, app/prompt_challenges/router.py), like
`daily.mark_solved`.
A hook never raises: practice saving must not fail because of points. After an award the hooks also tell PR B's share
cards and friend challenges (`_after`: milestones for the Share prompt, "You vs friend" results; app/social).

Two collections:
  points_ledger  one row per award, _id = user:source:item (mock tests: user:mock:test:IST day), so a re-solve, a
                 repeated request or two requests at once can never award twice (the insert of the same _id fails).
                 {user_id, source, item, day (IST), want (the points before the cap), points (given), at, meta}
  points_days    one row per person per IST day, _id = user:day: {points, count, n: {source: activities},
                 p: {source: points}}. It holds the cap: the points are added with a compare-and-set on the day's
                 total (the update only matches the total that was read), so awards at the same time can never get
                 past 300 together. An award over the cap gets the part up to it (a partial award).
The grid, the stats and every helper below read points_days only (at most one row per day).

Helpers for the features built on this (share cards, leaderboards, the coordinator view):
  day_rows(db, uid, start, end)          {day: row} for one person
  rows_by_user(db, uids, start, end)     {uid: {day: row}} for many people
  points_between(db, uids, start, end)   {uid: points} (IST days, both ends included)
  activity_by_day(db, uids, start, end)  {day: {points, count, n, p}} added up over many people (a combined grid)
  summary(db, uid, today, weeks)         {today, stats, grid}: points_rules.grid / stats over the person's rows
  recent(db, uid, limit)                 the person's latest awards (source, item, points, day)

DPDP: purpose (show the person their own practice; on the Job Profile only when they turn on "Show my activity",
off by default), in the retention schedule (3 years after the award, like the practice records it comes from),
erased with the account (app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py). Owner only: the GET
reads the signed-in person's own rows; the Job Profile shares the grid only with the toggle on (app/work/router.py).
"""

import logging
from datetime import UTC, datetime
from functools import cache
from typing import Any

from fastapi import APIRouter
from pymongo.errors import DuplicateKeyError

from app.auth.deps import CustomerAuth
from app.core.db import APTITUDE_ANSWERS, CODING_PROGRESS, DB, JOB_PROFILES, POINTS_DAYS, POINTS_LEDGER
from app.core.time import now
from app.seek import points_rules as P
from app.trust import retention as R

log = logging.getLogger("nm7.points")

me = APIRouter(prefix="/api/me/points", tags=["job seekers"])

TRIES = 25  # compare-and-set rounds for one award before it gives up (0 points, logged): far more than ever needed

R.register(R.DataType("practice_points", "Practice points (one record per award: what it was for and the points)",
                      1095, 90, 1825, POINTS_LEDGER, field="created_at",
                      note="Deleted by the daily job 3 years after the award, or with the account"))  # fmt: skip
R.register(R.DataType("practice_activity", "Practice activity grid (points and activities per day)",
                      1095, 90, 1825, POINTS_DAYS, field="updated_at",
                      note="Deleted 3 years after the day's last award, or with the account"))  # fmt: skip


# ---------- the content (levels from the server's copy of the question bank) ----------


@cache
def _content() -> tuple[dict[str, str], dict[str, str], frozenset[str]]:
    from app.seek.mock.engine import bank

    b = bank()
    coding = {p["id"]: p["level"] for p in b["codingProblems"]}
    sql = {p["id"]: p["level"] for p in b["sqlProblems"]}
    return coding, sql, frozenset(q["id"] for q in b["questions"])


@cache
def _basics() -> dict[str, str]:
    from app.seek.mock.engine import bank

    return {p["id"]: p["level"] for p in bank()["basicsProblems"]}


def problem_of(pid: str) -> tuple[str, str] | None:
    """(kind, level) of a coding, SQL or Programming basics practice problem; None when it is not in the bank (no
    points). Kind is "coding", "sql" or "basics"."""
    coding, sql, _ = _content()
    if pid in sql:
        return "sql", sql[pid]
    if pid in coding:
        return "coding", coding[pid]
    basics = _basics()
    if pid in basics:
        return "basics", basics[pid]
    return None


# ---------- awarding ----------


def _utc(at: datetime) -> datetime:
    return at if at.tzinfo else at.replace(tzinfo=UTC)  # Mongo hands back naive UTC datetimes


async def _take(db, uid: str, day: str, source: str, want: int, at: datetime) -> int:
    """Adds one activity to the person's day and as many of `want` points as the cap allows (compare-and-set on the
    day's total); returns the points given."""
    _id = f"{uid}:{day}"
    for _ in range(TRIES):
        doc = await db[POINTS_DAYS].find_one({"_id": _id}, {"points": 1})
        used = int((doc or {}).get("points") or 0)
        got = P.grant(want, used)
        upd = {
            "$inc": {"points": got, "count": 1, f"n.{source}": 1, f"p.{source}": got},
            "$max": {"updated_at": at},
            "$setOnInsert": {"user_id": uid, "day": day},
        }
        try:
            r = await db[POINTS_DAYS].update_one({"_id": _id, "points": used}, upd, upsert=doc is None)
        except DuplicateKeyError:  # another award made the day's row first: read it again
            continue
        if r.matched_count or getattr(r, "upserted_id", None) is not None:
            return got
    log.warning("points: gave up on the day total for one award (%s)", source)
    return 0


async def award(db, uid: str, source: str, item: str, want: int, at: datetime | None = None, *,
                per_day: bool = False, meta: dict[str, Any] | None = None) -> int:  # fmt: skip
    """One award: the ledger row first (its unique _id makes a second award of the same item a no-op), then the
    day's total under the cap. Returns the points given (0 for a repeat). Never raises."""
    try:
        t = _utc(at or now())
        day = P.ist_day(t)
        key = P.award_key(uid, source, item, day if per_day else None)
        row = {"_id": key, "user_id": uid, "source": source, "item": item, "day": day, "want": int(want),
               "points": 0, "at": t, "created_at": t}  # fmt: skip
        if meta:
            row["meta"] = meta
        try:
            await db[POINTS_LEDGER].insert_one(row)
        except DuplicateKeyError:
            return 0
        got = await _take(db, uid, day, source, int(want), t)
        if got:
            await db[POINTS_LEDGER].update_one({"_id": key}, {"$set": {"points": got}})
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: could not award %s", source)
        return 0


# ---------- the hooks (one line each in the practice endpoints) ----------


async def _after(db, uid: str, source: str, *, pid: str | None = None, attempt: dict[str, Any] | None = None) -> None:
    """Share prompts (milestones reached) and friend challenges (a challenged problem solved), app/social."""
    try:
        from app.social import friends, shares

        if pid:
            await friends.after_solve(db, uid, pid)
        await shares.after_award(db, uid, source, attempt)
    except Exception:  # noqa: BLE001
        log.exception("points: share prompts")


async def on_solve(db, uid: str, pid: str, at: datetime | None = None, *, saw_solution: bool = False) -> int:
    """A coding, SQL or Programming basics practice problem accepted (every test / dataset passed). A basics problem
    whose solution was opened before this first solve gets 0 points (still an activity for the streak and grid)."""
    try:
        found = problem_of(pid)
        if not found:
            return 0
        kind, level = found
        want = 0 if kind == "basics" and saw_solution else P.problem_points(kind, level)
        meta: dict[str, Any] = {"level": level}
        if kind == "basics" and saw_solution:
            meta["solutionShown"] = True
        got = await award(db, uid, kind, pid, want, at, meta=meta)
        await _after(db, uid, kind, pid=pid)
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: solve")
        return 0


async def on_checkpoint(db, uid: str, topic: str, at: datetime | None = None) -> int:
    """A Programming basics topic checkpoint passed: 10, once per topic (the ledger key makes a re-pass a no-op)."""
    try:
        got = await award(db, uid, "basics", f"checkpoint:{topic}", P.CHECKPOINT, at, meta={"checkpoint": topic})
        await _after(db, uid, "basics")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: checkpoint")
        return 0


async def on_lesson(db, uid: str, lesson: str, at: datetime | None = None) -> int:
    """An nm7 Courses lesson finished (app/lessons/router.py): 5, once per lesson ever (the ledger key makes a repeat
    a no-op). It counts for the activity streak and the grid like any award."""
    try:
        got = await award(db, uid, "lesson", lesson, P.LESSON, at)
        await _after(db, uid, "lesson")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: lesson")
        return 0


async def on_prompt(db, uid: str, challenge: str, at: datetime | None = None) -> int:
    """A Prompt challenge scored 90 or more for the first time (app/prompt_challenges/router.py): 10, once per
    challenge ever (the ledger key makes a repeat a no-op). It counts for the activity streak and the grid."""
    try:
        got = await award(db, uid, "prompt", challenge, P.PROMPT, at)
        await _after(db, uid, "prompt")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: prompt challenge")
        return 0


async def on_quiz(db, uid: str, quiz: str, at: datetime | None = None) -> int:
    """An nm7 Courses chapter quiz passed (app/lessons/router.py): 10, once per quiz ever (source "lesson", item
    "quiz:<id>", so a second pass is a no-op). It counts for the activity streak and the grid like any award."""
    try:
        got = await award(db, uid, "lesson", f"quiz:{quiz}", P.COURSE_QUIZ, at)
        await _after(db, uid, "lesson")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: quiz")
        return 0


async def on_grand(db, uid: str, chapter: str, at: datetime | None = None) -> int:
    """An nm7 Courses grand assignment passed (app/lessons/exams.py): 10, once per chapter ever (source "lesson", item
    "grand:<chapter>"). It counts for the activity streak and the grid like any award."""
    try:
        got = await award(db, uid, "lesson", f"grand:{chapter}", P.GRAND, at)
        await _after(db, uid, "lesson")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: grand assignment")
        return 0


async def on_exam(db, uid: str, course: str, at: datetime | None = None) -> int:
    """An nm7 Courses course exam passed (app/lessons/exams.py): 25, once per course ever (source "lesson", item
    "exam:<course>"; a later try can never pass again, and the ledger key makes a repeat a no-op)."""
    try:
        got = await award(db, uid, "lesson", f"exam:{course}", P.COURSE_EXAM, at)
        await _after(db, uid, "lesson")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: course exam")
        return 0


async def on_answer(db, uid: str, qid: str, at: datetime | None = None) -> int:
    """An aptitude or technical multiple-choice practice answer marked right."""
    try:
        if qid not in _content()[2]:
            return 0
        return await award(db, uid, "mcq", qid, P.MCQ, at)
    except Exception:  # noqa: BLE001
        log.exception("points: answer")
        return 0


async def first_try_right(db, uid: str, items: list[dict[str, str]]) -> bool:
    mcq_ids = [f"{uid}:{x['id']}" for x in items if x.get("kind") in ("aptitude", "pseudocode")]
    code_ids = [f"{uid}:{x['id']}" for x in items if x.get("kind") not in ("aptitude", "pseudocode")]
    mcq = {d["qid"]: d async for d in db[APTITUDE_ANSWERS].find({"_id": {"$in": mcq_ids}})} if mcq_ids else {}
    code = {d["pid"]: d async for d in db[CODING_PROGRESS].find({"_id": {"$in": code_ids}})} if code_ids else {}
    return P.first_try_right(items, mcq, code)


async def on_daily(db, uid: str, day: str, items: list[dict[str, str]], at: datetime | None = None) -> int:
    """The daily practice set of `day` finished: 15, +5 when every item was right the first time."""
    try:
        if await db[POINTS_LEDGER].find_one({"_id": P.award_key(uid, "daily", day)}, {"_id": 1}):
            return 0
        bonus = await first_try_right(db, uid, items)
        got = await award(db, uid, "daily", day, P.daily_points(bonus), at, meta={"allRight": bonus})
        await _after(db, uid, "daily")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: daily")
        return 0


async def on_mock(db, uid: str, a: dict[str, Any]) -> int:
    """A mock test finished (submitted or its time ran out): its score %, once per test per IST day, halved with 3+
    tab-switch warnings."""
    try:
        if a.get("status") != "finished" or not a.get("test_id"):
            return 0
        pct = (a.get("summary") or {}).get("pct")
        tabs = int((a.get("honesty") or {}).get("tab") or 0)
        meta = {"attempt": str(a.get("_id")), "pct": pct, "tabWarnings": tabs}
        item = str(a["test_id"]).split("~")[0]  # a prep pack's section test counts as its pack's mock test
        got = await award(db, uid, "mock", item, P.mock_points(pct, tabs), a.get("finished_at"),
                          per_day=True, meta=meta)  # fmt: skip
        await _after(db, uid, "mock", attempt=a)
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: mock")
        return 0


async def on_proof(db, uid: str, slug: str, tid: str, at: datetime | None = None) -> int:
    """A learning-path task marked done with proof (once per task, even after an undo)."""
    return await award(db, uid, "proof", f"{slug}:{tid}", P.PROOF, at)


async def on_essay(db, uid: str, essay_id: Any, feedback: dict[str, Any] | None, at: datetime | None = None) -> int:
    """A practice essay got real AI feedback (also queued feedback that lands later): overall x 3, at most 30."""
    try:
        overall = ((feedback or {}).get("scores") or {}).get("overall")
        if overall is None:
            return 0
        got = await award(db, uid, "essay", str(essay_id), P.essay_points(overall), at, meta={"overall": overall})
        await _after(db, uid, "essay")
        return got
    except Exception:  # noqa: BLE001
        log.exception("points: essay")
        return 0


# ---------- reading (helpers for the dashboard, the Job Profile, share cards, leaderboards, coordinators) ----------


def _row(d: dict[str, Any]) -> dict[str, Any]:
    return {"points": int(d.get("points") or 0), "count": int(d.get("count") or 0),
            "n": dict(d.get("n") or {}), "p": dict(d.get("p") or {})}  # fmt: skip


def _days_q(start: str | None, end: str | None) -> dict[str, Any]:
    q: dict[str, Any] = {}
    if start:
        q["$gte"] = start
    if end:
        q["$lte"] = end
    return {"day": q} if q else {}


async def day_rows(db, uid: str, start: str | None = None, end: str | None = None) -> dict[str, dict[str, Any]]:
    """{IST day: {points, count, n, p}} for one person (all kept days by default)."""
    cur = db[POINTS_DAYS].find({"user_id": uid, **_days_q(start, end)})
    return {d["day"]: _row(d) async for d in cur}


async def rows_by_user(db, uids: list[str], start: str | None = None, end: str | None = None) -> dict[str, dict]:
    """{uid: {day: row}} for many people (people with no rows are left out)."""
    out: dict[str, dict[str, Any]] = {}
    async for d in db[POINTS_DAYS].find({"user_id": {"$in": list(uids)}, **_days_q(start, end)}):
        out.setdefault(d["user_id"], {})[d["day"]] = _row(d)
    return out


async def points_between(db, uids: list[str], start: str, end: str) -> dict[str, int]:
    """{uid: points} over the IST days start..end (both included); every uid asked for is in the answer."""
    out = dict.fromkeys(uids, 0)
    rows = db[POINTS_DAYS].aggregate([
        {"$match": {"user_id": {"$in": list(uids)}, "day": {"$gte": start, "$lte": end}}},
        {"$group": {"_id": "$user_id", "points": {"$sum": "$points"}}},
    ])  # fmt: skip
    async for r in await rows:
        out[r["_id"]] = int(r["points"])
    return out


async def activity_by_day(db, uids: list[str], start: str, end: str) -> dict[str, dict[str, Any]]:
    """{day: row} added up over many people, for a combined grid (points_rules.grid takes it as it is)."""
    out: dict[str, dict[str, Any]] = {}
    async for d in db[POINTS_DAYS].find({"user_id": {"$in": list(uids)}, "day": {"$gte": start, "$lte": end}}):
        r = out.setdefault(d["day"], {"points": 0, "count": 0, "n": {}, "p": {}})
        r["points"] += int(d.get("points") or 0)
        r["count"] += int(d.get("count") or 0)
        for k in ("n", "p"):
            for s, v in (d.get(k) or {}).items():
                r[k][s] = r[k].get(s, 0) + int(v or 0)
    return out


async def summary(db, uid: str, today: str | None = None, weeks: int = P.GRID_WEEKS) -> dict[str, Any]:
    """{today, stats, grid} for one person: total, this week, the activity streaks, the year's activities, the grid."""
    today = today or P.ist_day(now())
    rows = await day_rows(db, uid, end=today)
    return {"today": today, "stats": P.stats(rows, today), "grid": P.grid(rows, today, weeks)}


async def recent(db, uid: str, limit: int = 20) -> list[dict[str, Any]]:
    cur = db[POINTS_LEDGER].find({"user_id": uid}).sort("at", -1).limit(limit)
    return [
        {"source": d["source"], "item": d["item"], "points": d.get("points", 0), "day": d["day"], "meta": d.get("meta")}
        async for d in cur
    ]


async def shows_activity(db, uid: str) -> bool:
    """ "Show my activity" on the Job Profile (privacy.activity, off by default)."""
    doc = await db[JOB_PROFILES].find_one({"_id": uid}, {"privacy": 1})
    return bool(((doc or {}).get("privacy") or {}).get("activity"))


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    return {**await summary(db, uid), "cap": P.CAP, "showOnJobProfile": await shows_activity(db, uid)}


async def export(db, uid: str) -> dict[str, Any]:
    """For "Download my data": every award, the per-day totals and the Job Profile setting."""

    def iso(v):
        return v.isoformat() if isinstance(v, datetime) else v

    awards = [
        {"source": d["source"], "item": d["item"], "day": d["day"], "points": d.get("points", 0),
         "pointsBeforeCap": d.get("want", 0), "at": iso(d.get("at")), "details": d.get("meta") or {}}
        async for d in db[POINTS_LEDGER].find({"user_id": uid}).sort("at", 1)
    ]  # fmt: skip
    days = [{"day": d, **r} for d, r in sorted((await day_rows(db, uid)).items())]
    return {"showOnJobProfile": await shows_activity(db, uid), "awards": awards, "days": days}
