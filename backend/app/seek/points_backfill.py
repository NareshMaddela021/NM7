"""Practice points backfill: the points people earned before the ledger existed, from their practice history.

    python -m app.cli points-backfill --dry-run        # what would be awarded; writes nothing
    python -m app.cli points-backfill --apply          # award it (idempotent: safe to run again, or after a stop)
    python -m app.cli points-backfill --apply --user <user id>   # one person only

Never run on deploy: an admin runs it once, by hand, like `jobs-quality`. It reads, per person:
  coding_progress    solved problems in the bank (coding or SQL by the bank, points by level), at solved_at
  aptitude_answers   questions solved (right in practice) that are in the bank: 2 each, at solved_at
  mock_attempts      finished attempts: score %, halved with 3+ tab-switch warnings, the first one per test per IST day
  daily_progress     finished daily sets: 15, +5 when every done item was right the first time, at completed_at
  roadmap_progress   tasks done with proof: 25, at done_at
  essays             essays with AI feedback: overall x 3 (at most 30), at checked_at
Each becomes an award at its historical time (`points.award`), in time order, so the 300-a-day cap applies per
historical IST day, and the award keys are the live hooks' keys, so nothing is ever awarded twice (by a second run, or
by a live hook and the backfill). Old records without the exact time fall back to their last change.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from app.core.db import (
    APTITUDE_ANSWERS,
    CODING_PROGRESS,
    DAILY_PROGRESS,
    ESSAYS,
    MOCK_ATTEMPTS,
    POINTS_DAYS,
    POINTS_LEDGER,
    ROADMAP_PROGRESS,
)
from app.seek import points
from app.seek import points_rules as P

SOURCES = {  # collection: the fields read (never code, answers or essay text)
    CODING_PROGRESS: {"pid": 1, "solved": 1, "solved_at": 1, "updated_at": 1, "submissions.verdict": 1},
    APTITUDE_ANSWERS: {"qid": 1, "solved": 1, "solved_at": 1, "started_at": 1, "updated_at": 1},
    MOCK_ATTEMPTS: {"test_id": 1, "status": 1, "finished_at": 1, "summary": 1, "honesty": 1},
    DAILY_PROGRESS: {"day": 1, "done": 1, "complete": 1, "completed_at": 1, "updated_at": 1},
    ROADMAP_PROGRESS: {"slug": 1, "tasks": 1, "updated_at": 1},
    ESSAYS: {"state": 1, "feedback.scores": 1, "checked_at": 1, "created_at": 1},
}


def _at(*vals: Any) -> datetime | None:
    for v in vals:
        if isinstance(v, datetime):
            return v if v.tzinfo else v.replace(tzinfo=UTC)
    return None


def _ev(source: str, item: str, want: int, at: datetime | None, **kw: Any) -> dict[str, Any] | None:
    return {"source": source, "item": item, "want": want, "at": at, **kw} if at else None


def collect(docs: dict[str, list[dict[str, Any]]], proof_of: Callable[[dict], Any] | None = None) -> list[dict]:
    """The awards one person's history earns, oldest first: [{source, item, want, at, per_day?, meta?}]."""
    if proof_of is None:
        from app.seek.roadmap_proofs import proof_of
    out: list[dict[str, Any] | None] = []
    code = {d["pid"]: d for d in docs.get(CODING_PROGRESS, []) if d.get("pid")}
    mcq = {d["qid"]: d for d in docs.get(APTITUDE_ANSWERS, []) if d.get("qid")}
    for pid, d in code.items():
        found = points.problem_of(pid)
        if d.get("solved") and found:
            kind, level = found
            out.append(_ev(kind, pid, P.problem_points(kind, level), _at(d.get("solved_at"), d.get("updated_at")),
                           meta={"level": level}))  # fmt: skip
    questions = points._content()[2]
    for qid, d in mcq.items():
        if d.get("solved") and qid in questions:
            out.append(_ev("mcq", qid, P.MCQ, _at(d.get("solved_at"), d.get("updated_at"))))
    for a in docs.get(MOCK_ATTEMPTS, []):
        if a.get("status") == "finished" and a.get("test_id"):
            pct, tabs = (a.get("summary") or {}).get("pct"), int((a.get("honesty") or {}).get("tab") or 0)
            out.append(_ev("mock", a["test_id"], P.mock_points(pct, tabs), _at(a.get("finished_at")), per_day=True,
                           meta={"attempt": str(a.get("_id")), "pct": pct, "tabWarnings": tabs}))  # fmt: skip
    for d in docs.get(DAILY_PROGRESS, []):
        if d.get("complete") and d.get("day"):
            items = [{"id": i, "kind": "aptitude" if i.startswith("apt-") else "coding"} for i in d.get("done") or []]
            bonus = P.first_try_right(items, mcq, code)
            out.append(_ev("daily", d["day"], P.daily_points(bonus), _at(d.get("completed_at"), d.get("updated_at")),
                           meta={"allRight": bonus}))  # fmt: skip
    for d in docs.get(ROADMAP_PROGRESS, []):
        for tid, raw in (d.get("tasks") or {}).items():
            if isinstance(raw, dict) and raw.get("done") and proof_of(raw) and d.get("slug"):
                at = _at(raw.get("done_at"), (raw.get("proof") or {}).get("at"), d.get("updated_at"))
                out.append(_ev("proof", f"{d['slug']}:{tid}", P.PROOF, at))
    for d in docs.get(ESSAYS, []):
        overall = (((d.get("feedback") or {}).get("scores")) or {}).get("overall")
        if d.get("state") == "checked" and overall is not None:
            at = _at(d.get("checked_at"), d.get("created_at"))
            out.append(_ev("essay", str(d["_id"]), P.essay_points(overall), at, meta={"overall": overall}))
    evs = [e for e in out if e]
    evs.sort(key=lambda e: (e["at"], e["source"], e["item"]))
    return evs


async def apply(db, uid: str, events: list[dict[str, Any]], write: bool) -> dict[str, int]:
    """Awards the events (write) or works out what they would give (dry run: the same keys and cap, nothing saved)."""
    if write:
        given = awards = 0
        for e in events:
            key = P.award_key(uid, e["source"], e["item"], P.ist_day(e["at"]) if e.get("per_day") else None)
            if await db[POINTS_LEDGER].find_one({"_id": key}, {"_id": 1}):
                continue
            awards += 1
            given += await points.award(db, uid, e["source"], e["item"], e["want"], e["at"],
                                        per_day=bool(e.get("per_day")), meta=e.get("meta"))  # fmt: skip
        return {"awards": awards, "points": given}
    have = {d["_id"] async for d in db[POINTS_LEDGER].find({"user_id": uid}, {"_id": 1})}
    used = {d["day"]: int(d.get("points") or 0) async for d in db[POINTS_DAYS].find({"user_id": uid})}
    given = awards = 0
    for e in events:
        day = P.ist_day(e["at"])
        key = P.award_key(uid, e["source"], e["item"], day if e.get("per_day") else None)
        if key in have:
            continue
        have.add(key)
        got = P.grant(e["want"], used.get(day, 0))
        used[day] = used.get(day, 0) + got
        awards, given = awards + 1, given + got
    return {"awards": awards, "points": given}


async def _people(db, user: str | None) -> list[str]:
    if user:
        return [user]
    seen: set[str] = set()
    for coll in SOURCES:
        seen |= {u for u in await db[coll].distinct("user_id") if u}
    return sorted(seen)


async def load(db, uid: str) -> dict[str, list[dict[str, Any]]]:
    return {coll: [d async for d in db[coll].find({"user_id": uid}, fields)] for coll, fields in SOURCES.items()}


async def run(db, mode: str, user: str | None = None) -> dict[str, int]:
    """mode "dry" (nothing written) or "apply". One person at a time (their history fits in memory)."""
    st = {"people": 0, "awards": 0, "points": 0}
    for uid in await _people(db, user):
        r = await apply(db, uid, collect(await load(db, uid)), write=mode == "apply")
        st["people"] += 1
        st["awards"] += r["awards"]
        st["points"] += r["points"]
    return st
