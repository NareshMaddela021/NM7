"""nm7 Courses (PR L3): the course exam's and the grand assignment's rules, with no database. app/lessons/exams.py loads
and stores the records and calls these; tests/test_course_exams.py runs them with made-up data.

The questions are frontend content files (content/courses/<course>/exam.json and content/courses/<course>/grand/
<chapter>.json, format in content/courses/EXTRAS.md), copied to course_tests.json by scripts/lesson_extras.py. No app
code in the browser imports them: the server sends a question without its answer, and marks it here.

Exam
  * A paper: settings.count questions picked from the bank (40 to 60) by settings.mix, a list of rules
    {chapters, mcq, practical}: that many multiple-choice and practical questions from those chapters. The pick is a
    random generator seeded by the attempt's own seed (stored with it, so a refresh shows the same paper), and the
    questions used least in my earlier tries come first, so each try gets a different mix while the bank allows.
  * Marks: 1 per multiple-choice question (exactly one right option), settings.practicalMarks per practical question,
    given when every check passes on the server (app/contests/sqljudge.py, the same SQLite as the browser, locked down).
  * PASS_MARK 85: passed when marks x 100 >= 85 x total (whole numbers, so 84.9% fails and 85.0% passes). The percent
    shown is rounded down to one decimal, so it never shows 85.0 for a fail.
  * Time is the server's: the deadline is the start plus settings.minutes (60 to 90). An answer later than the deadline
    plus GRACE is refused, and a try past it is submitted by the server with the answers it has.
  * TRIES 3 in all, WAIT 24 hours from the end of one try to the start of the next. After a pass, no more tries.
  * After a failed try: the chapters to revise, the ones with wrong answers, most wrong first.

Grand assignment (one per chapter): a bigger task on its own tables, checked on the server with the same check types
as a lesson's Assignment; done when every check passes.
"""

import math
import random
import re
from collections import Counter
from datetime import datetime, timedelta
from typing import Any

from app.contests import sqljudge as J

PASS_MARK = 85
TRIES = 3
WAIT = timedelta(hours=24)
GRACE = timedelta(seconds=3)  # network delay: an answer this late is still taken
MIN_MINUTES, MAX_MINUTES = 60, 90
BANK_MIN, BANK_MAX = 40, 60
CHECK_TYPES = ("result", "columns", "rowCount", "uses", "avoids")
ENGINES = ("sql",)
MAX_ANSWER = 10_000  # characters of SQL


# ---------- score ----------


def passes(earned: int, total: int) -> bool:
    """85% or more: whole-number arithmetic, never a float edge."""
    return total > 0 and earned * 100 >= PASS_MARK * total


def percent(earned: int, total: int) -> float:
    """The percent shown, rounded down to one decimal (84.96 shows as 84.9, a fail)."""
    return (earned * 1000 // total) / 10 if total > 0 else 0.0


def passes_percent(p: float) -> bool:
    """For a percent already worked out (84.9 fails, 85.0 passes)."""
    return math.isfinite(p) and round(p * 10) >= PASS_MARK * 10


# ---------- tries and time ----------


def deadline(started: datetime, minutes: int) -> datetime:
    return started + timedelta(minutes=minutes)


def too_late(t: datetime, dl: datetime) -> bool:
    """An answer (or a try still open) after the deadline plus GRACE."""
    return t > dl + GRACE


def next_try(attempts: list[dict[str, Any]], t: datetime) -> dict[str, Any]:
    """What may happen next: {can, why, nextAt, used, left}. attempts: my finished and open tries, oldest first."""
    used = len(attempts)
    left = max(0, TRIES - used)
    if any(a.get("passed") for a in attempts):
        return {"can": False, "why": "passed", "nextAt": None, "used": used, "left": left}
    if any(not a.get("submitted_at") for a in attempts):
        return {"can": False, "why": "open", "nextAt": None, "used": used, "left": left}
    if used >= TRIES:
        return {"can": False, "why": "no_tries", "nextAt": None, "used": used, "left": 0}
    if attempts:
        at = attempts[-1]["submitted_at"] + WAIT
        if t < at:
            return {"can": False, "why": "wait", "nextAt": at, "used": used, "left": left}
    return {"can": True, "why": "", "nextAt": None, "used": used, "left": left}


# ---------- the paper ----------


def pick_paper(bank: dict[str, Any], seed: str, used: Counter | None = None) -> list[str]:
    """The question ids of one paper: every mix rule's multiple-choice questions first (rule order), then the
    practical ones. Stable for the same seed and earlier use; least used first, so a new try gets a new mix."""
    used = used or Counter()
    rng = random.Random(seed)
    qs = bank["questions"]
    mcq: list[str] = []
    prac: list[str] = []
    for rule in bank["settings"]["mix"]:
        chapters = set(rule["chapters"])
        for kind, out in (("mcq", mcq), ("practical", prac)):
            pool = [q["id"] for q in qs if q["chapter"] in chapters and q["type"] == kind]
            rng.shuffle(pool)
            pool.sort(key=lambda i: used.get(i, 0))  # stable sort: least used first, random within the same use
            out.extend(pool[: int(rule.get(kind) or 0)])
    return mcq + prac


def question_view(q: dict[str, Any]) -> dict[str, Any]:
    """A question as the browser gets it during the exam: never the right option, the solution or the checks' data."""
    if q["type"] == "mcq":
        return {"id": q["id"], "type": "mcq", "chapter": q["chapter"], "q": q["q"], "options": list(q["options"])}
    return {"id": q["id"], "type": "practical", "chapter": q["chapter"], "engine": q["engine"], "prompt": q["prompt"],
            "tables": q["tables"], "starter": q.get("starter") or "",
            "checks": [c["label"] for c in q["checks"]]}  # fmt: skip


# ---------- SQL checks (as the browser's lib/lessons/extras/sqlChecks.js) ----------


def sql_value(v: Any) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int | float):
        return (str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)) if math.isfinite(v) else "NULL"
    return "'" + str(v).replace("'", "''") + "'"


def setup_sql(tables: list[dict[str, Any]]) -> str:
    """CREATE TABLE and INSERT statements for the tables, as frontend lib/lessons/engine.js setupSql."""
    out = []
    for t in tables or []:
        cols = ", ".join(f"{n} {ty or 'TEXT'}" for n, ty in t["columns"])
        create = f"CREATE TABLE {t['name']} ({cols});"
        if not t["rows"]:
            out.append(create)
            continue
        rows = ",\n".join("(" + ", ".join(sql_value(v) for v in r) + ")" for r in t["rows"])
        out.append(f"{create}\nINSERT INTO {t['name']} VALUES\n{rows};")
    return "\n".join(out)


def _matches(pattern: str, sql: str) -> bool:
    try:
        return re.search(pattern, str(sql or ""), re.I) is not None
    except re.error:
        return False


def check_one(check: dict[str, Any], sql: str, got: J.Outcome, expected: J.Outcome) -> bool:
    kind = check.get("type")
    if kind == "result":
        return J.same_result(got, expected, bool(check.get("ordered")))
    if kind == "columns":
        want = check.get("columns") or []
        return (
            got.ok
            and len(got.columns) == len(want)
            and all(str(a).lower() == str(b).lower() for a, b in zip(got.columns, want, strict=True))
        )
    if kind == "rowCount":
        return got.ok and len(got.rows) == check.get("n")
    if kind == "uses":
        return _matches(check.get("pattern", ""), sql)
    if kind == "avoids":
        return not _matches(check.get("pattern", ""), sql)
    return False


def run_task(task: dict[str, Any], sql: str, *, guarded: bool = True) -> dict[str, Any]:
    """Runs a practical question or grand assignment on its tables (blocking: call it in a worker thread).
    -> {results: [{label, pass}], passed, got: shown rows | {error}}. Raises sqljudge.SqlBusy when every runner is
    busy (guarded only)."""
    schema = setup_sql(task.get("tables") or [])
    got = J.run_guarded(schema, "", sql) if guarded else J.run(schema, "", sql)
    expected = J.run(schema, "", task["solution"], trusted=True)
    results = [{"label": c["label"], "pass": check_one(c, sql, got, expected)} for c in task["checks"]]
    return {"results": results, "passed": bool(results) and all(r["pass"] for r in results), "got": got.show()}


# ---------- marking a paper ----------


def mark(bank: dict[str, Any], paper: list[str], answers: dict[str, Any], practical: dict[str, bool]) -> dict[str, Any]:
    """{earned, total, percent, passed, right: {qid: bool}, chapters: {chapter: {right, total}}, revise: [chapter]}.
    answers: {qid: option index | SQL}; practical: {qid: every check passed} (worked out by run_task)."""
    by_id = {q["id"]: q for q in bank["questions"]}
    pm = int(bank["settings"].get("practicalMarks") or 1)
    earned = total = 0
    right: dict[str, bool] = {}
    chapters: dict[str, dict[str, int]] = {}
    for qid in paper:
        q = by_id.get(qid)
        if not q:
            continue
        worth = 1 if q["type"] == "mcq" else pm
        ok = answers.get(qid) == q["answer"] if q["type"] == "mcq" else bool(practical.get(qid))
        if q["type"] == "mcq" and isinstance(answers.get(qid), bool):
            ok = False  # True == 1 in Python: a stray boolean is never an option index
        right[qid] = ok
        total += worth
        earned += worth if ok else 0
        c = chapters.setdefault(q["chapter"], {"right": 0, "total": 0})
        c["total"] += 1
        c["right"] += int(ok)
    wrong = sorted(((c["total"] - c["right"], ch) for ch, c in chapters.items() if c["right"] < c["total"]),
                   key=lambda x: (-x[0], paper_order(paper, by_id, x[1])))  # fmt: skip
    ok = passes(earned, total)
    return {"earned": earned, "total": total, "percent": percent(earned, total), "passed": ok, "right": right,
            "chapters": chapters, "revise": [] if ok else [ch for _, ch in wrong]}  # fmt: skip


def paper_order(paper: list[str], by_id: dict[str, dict[str, Any]], chapter: str) -> int:
    return next((k for k, qid in enumerate(paper) if by_id.get(qid, {}).get("chapter") == chapter), len(paper))
