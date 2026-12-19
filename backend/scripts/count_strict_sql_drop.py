"""SCF-3: READ ONLY. How many students would see a lower SQL course lesson count under the strict rule.

Before SCF-3 a SQL course lesson counted as finished with a lesson_progress record (POST /done on the older rules: one
Practice > SQL problem, a quiz at any score, no video). With SCF-3 every page counts it only when every part is really
done (app/lessons/finished.py: the Video watched when uploaded, Cheat sheet, MCQ at full marks, every coding practice
question, the Assignment). This script compares the two for every student with a SQL lesson_progress record and prints:

  students with any SQL lesson_progress record
  students whose strict count is lower (and by how many lessons, as a distribution)
  lessons affected (SQL records not finished by the strict rule), and per lesson
  students whose strict count is higher (parts all done, no record yet: they never pressed finish)

It writes nothing: only find and aggregate (no insert, update, delete or index). It prints counts only (no user ids,
no names) and never the database address. Run it only when Naresh asks; on whichever database MONGODB_URI names:

    cd backend && uv run python scripts/count_strict_sql_drop.py
"""

import asyncio
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.db import LESSON_PROGRESS  # noqa: E402
from app.lessons import catalog as C  # noqa: E402
from app.lessons import finished as F  # noqa: E402

BUCKETS = ((1, 1), (2, 5), (6, 10), (11, 20), (21, 40), (41, 64))


def bucket(n: int) -> str:
    for lo, hi in BUCKETS:
        if lo <= n <= hi:
            return f"{lo}" if lo == hi else f"{lo}-{hi}"
    return f"{BUCKETS[-1][1] + 1}+"


async def count(db) -> dict[str, Any]:
    """{students, lower, higher, same, lessons_affected, drop: {bucket: students}, per_lesson: {lesson: n},
    old_total, strict_total}. Reads lesson_progress (SQL), lesson_steps (through finished.finished_maps, batched) and
    course_videos."""
    live = set(C.LESSONS[F.SQL])
    old: dict[str, set[str]] = {}
    q = {"$or": [{"course": F.SQL}, {"lesson": {"$in": F.sql_any_ids()}}]}
    async for d in db[LESSON_PROGRESS].find(q, {"user_id": 1, "lesson": 1}):
        lesson = C.public_id(d["lesson"])
        if lesson in live:
            old.setdefault(d["user_id"], set()).add(lesson)
    strict = {u: {x for x in m if x in live} for u, m in (await F.finished_maps(db, list(old))).items()}
    lower = higher = same = affected = 0
    drop: Counter[str] = Counter()
    per_lesson: Counter[str] = Counter()
    for u, had in old.items():
        now_ = strict.get(u, set())
        lost = had - now_
        affected += len(lost)
        per_lesson.update(lost)
        if len(now_) < len(had):
            lower += 1
            drop[bucket(len(had) - len(now_))] += 1
        elif len(now_) > len(had):
            higher += 1
        else:
            same += 1
    order = {x: i for i, x in enumerate(C.LESSONS[F.SQL])}
    return {"students": len(old), "lower": lower, "higher": higher, "same": same, "lessons_affected": affected,
            "old_total": sum(len(v) for v in old.values()), "strict_total": sum(len(v) for v in strict.values()),
            "drop": {b: drop[b] for b in [bucket(lo) for lo, _ in BUCKETS] if drop[b]},
            "per_lesson": {x: per_lesson[x] for x in sorted(per_lesson, key=order.__getitem__)}}  # fmt: skip


def report(r: dict[str, Any]) -> str:
    lines = [
        "READ ONLY (nothing written). SQL course: lesson counts, old rule (lesson_progress) vs strict rule (SCF-3)",
        f"  students with any SQL lesson_progress record: {r['students']}",
        f"  students whose strict count is lower:          {r['lower']}",
        f"  students with the same count:                  {r['same']}",
        f"  students whose strict count is higher:         {r['higher']}",
        f"  lessons affected (records not strictly done):  {r['lessons_affected']}",
        f"  lessons counted, old rule -> strict rule:      {r['old_total']} -> {r['strict_total']}",
    ]
    if r["drop"]:
        lines.append("  students by how many lessons they lose:")
        lines += [f"    {b} lesson(s): {n}" for b, n in r["drop"].items()]
    if r["per_lesson"]:
        lines.append("  per lesson, records not strictly done:")
        lines += [f"    {x}: {n}" for x, n in r["per_lesson"].items()]
    return "\n".join(lines)


async def main() -> None:
    from app.core.db import close_client, get_database

    try:
        print(report(await count(get_database())))
    finally:
        await close_client()


if __name__ == "__main__":
    asyncio.run(main())
