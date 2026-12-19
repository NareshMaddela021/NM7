"""Plan SQL-COURSE-FIX (A1): one-off. Recomputes every student's SQL course part status from their real records.

The SQL course mode shows each part of a lesson (Video, Cheat sheet, MCQ practice, Coding practice, Assignment) as
Done only from its own completion (app/lessons/steps.py real_steps, which already applies on every read). Older rules
wrote some steps without it: a quiz step at any score (before PR L7), a Practise step from one Practice > SQL problem,
an Assignment step from a browser-checked task, a Watch step with no play time. This script makes the stored
lesson_steps records say the same as real_steps:

  removes  steps.quiz        without a full-marks attempt (best below the number of questions)
           steps.practise    without every course practice question of the lesson solved (app/lessons/sqlcourse.py)
           steps.assignment  without the lesson's course assignment question passed
           steps.watch       without watch.pct >= 90 (real play time)
  adds     steps.quiz / steps.practise / steps.assignment where the real record is there but the step is not

It never touches: lesson_progress (a lesson finished on the old rule stays finished: its 5 points, the streak and
activity grid, the course exam lock and the certificate are unchanged; the course mode no longer shows such a lesson's
parts as Done from it), points_ledger, the quiz attempts, the course question submissions, the Cheat sheet and the
reading steps (topic, intro, understand: reading cannot be checked, and they were the student's own Mark as complete).
Points are never given or taken here (steps give no points of their own).

Dry run by default: prints, per lesson, how many records it would change and how. Only with --apply does it write,
and only at go-live on Naresh's word:

    cd backend && uv run python scripts/recompute_course_parts.py            # dry run
    cd backend && uv run python scripts/recompute_course_parts.py --apply    # writes

It prints counts only (no user ids, no names) and never the database address.
"""

import argparse
import asyncio
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.db import LESSON_PROGRESS, LESSON_STEPS  # noqa: E402
from app.core.time import now  # noqa: E402
from app.lessons import sqlcourse as Q  # noqa: E402
from app.lessons import steps as S  # noqa: E402

CHECKED = ("quiz", "practise", "assignment", "watch")


def should_have(doc: dict[str, Any], lesson: str) -> set[str]:
    """The checked steps the real records support (quiz at full marks, the course questions solved)."""
    out = set()
    if S.quiz_full(doc.get("quiz"), len(S.extras_of(lesson).get("quiz") or [])) and "quiz" in S.applicable(lesson):
        out.add("quiz")
    k = Q.lesson_keys(lesson)
    qs = doc.get("course_questions") or {}
    if k:
        if k["practice"] and all((qs.get(i) or {}).get("solved") for i in k["practice"]):
            out.add("practise")
        if k["assignment"] and (qs.get(k["assignment"]) or {}).get("solved") and "assignment" in S.applicable(lesson):
            out.add("assignment")
    return out


def plan(doc: dict[str, Any]) -> tuple[list[str], list[str]]:
    """(steps to remove, steps to add) for one lesson_steps record."""
    lesson = S.lesson_of(doc)
    raw = doc.get("steps") or {}
    real = S.real_steps(doc, lesson)
    remove = sorted(k for k in raw if k in CHECKED and k not in real)
    add = sorted(k for k in should_have(doc, lesson) if k not in raw)
    return remove, add


async def recompute(db, apply: bool = False) -> dict[str, Any]:
    """Goes through every SQL course lesson_steps record. -> {records, changed, lessons: {lesson: {"-quiz": n, ...}},
    kept_complete: {lesson: n}} (kept_complete: lessons finished on the old rule whose parts are not all done)."""
    per: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    records = changed = 0
    real_by: dict[str, set[str]] = {}
    async for d in db[LESSON_STEPS].find({"course": "sql"}):
        records += 1
        lesson = S.lesson_of(d)
        remove, add = plan(d)
        real_by[d["_id"]] = (set(S.real_steps(d, lesson)) - set(remove)) | set(add)
        if not remove and not add:
            continue
        changed += 1
        for k in remove:
            per[lesson][f"-{k}"] += 1
        for k in add:
            per[lesson][f"+{k}"] += 1
        if apply:
            upd: dict[str, Any] = {}
            if remove:
                upd["$unset"] = {f"steps.{k}": "" for k in remove}
            if add:
                upd["$set"] = {f"steps.{k}": now() for k in add}
            await db[LESSON_STEPS].update_one({"_id": d["_id"]}, upd)
    kept: dict[str, int] = defaultdict(int)
    async for p in db[LESSON_PROGRESS].find({"course": "sql"}):
        lesson = S.lesson_of(p)
        need = {k for k in S.applicable(lesson) if k in CHECKED}
        if not need <= real_by.get(p["_id"], set()):
            kept[lesson] += 1
    return {"records": records, "changed": changed, "lessons": {k: dict(v) for k, v in sorted(per.items())},
            "kept_complete": dict(sorted(kept.items()))}  # fmt: skip


def report(r: dict[str, Any], apply: bool) -> str:
    lines = [f"{'APPLIED' if apply else 'DRY RUN (nothing written; --apply writes)'}: {r['records']} SQL course "
             f"lesson records, {r['changed']} {'changed' if apply else 'to change'}"]  # fmt: skip
    for lesson, c in r["lessons"].items():
        lines.append(f"  {lesson}: " + ", ".join(f"{k} {n}" for k, n in sorted(c.items())))
    if r["kept_complete"]:
        lines.append("Lessons finished on the old rule, kept finished (points, exam lock, certificate unchanged), "
                     "now with parts shown from real records:")  # fmt: skip
        for lesson, n in r["kept_complete"].items():
            lines.append(f"  {lesson}: {n}")
    return "\n".join(lines)


async def main(apply: bool) -> None:
    from app.core.db import close_client, get_database

    try:
        print(report(await recompute(get_database(), apply), apply))
    finally:
        await close_client()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="write the changes (default: a dry run that only prints)")
    asyncio.run(main(ap.parse_args().apply))
