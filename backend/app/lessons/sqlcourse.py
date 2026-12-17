"""SQL course mode (PR CM4): course coding questions marked on the server.

Each SQL course lesson has its own coding questions (3 practice questions and 1 assignment; the frontend files are
content/sqlcourse/questions/<lesson>.json, copied here by scripts/sqlcourse_keys.py with their solutions). They are a
separate set from Practice > SQL: nothing here reads or writes Practice progress (coding_progress), and solving one
gives no practice points.

  GET  /api/me/sqlcourse/lessons/{lesson}            my course question progress for the lesson:
                                                     {lesson, questions: {id: {best, checks, solved, tries, solvedAt,
                                                     submissions}}, practiceDone, assignmentDone, steps}
  POST /api/me/sqlcourse/questions/{id}/submit {sql} the student query and the stored solution each run on a fresh
                                                     copy of the question's sample database (app/lessons/sqlcourse_db/
                                                     <db>.sql, PR CM2) with Python's sqlite3, then 3 checks: the same
                                                     columns (names, case does not matter), the same number of rows, the
                                                     same rows (in order when the question says so). Score out of 10:
                                                     0, 3, 6 or 10. -> {questionId, checks: [{id, label, ok}], passed,
                                                     score, solved, error, got, progress}

A lesson's Practise step (the Coding practice) is done when every one of its practice questions is solved, and its
Assignment step when its assignment passes all 3 checks; both are recorded in lesson_steps like the other steps
(app/lessons/steps.py), the first time only. POST /api/me/lessons/{lesson}/done accepts the course questions for its
Practise rule (app/lessons/router.py solved_practice).

The runner: a fresh in-memory database per run; the student may write several statements (chapter 8 changes tables)
but cannot ATTACH, DETACH, use virtual tables, call file or extension functions or run PRAGMAs other than a short
list. A wall-clock limit (WALL_S), SQLite's hard heap limit, length limits (MAX_SQL characters, MAX_STATEMENTS
statements, at most 1000 rows read back) and at most RUNNERS runs at once (503 judge_busy when every one is busy).
Submissions are rate limited per person (SUBMIT_RULES).

Owner only. DPDP: stored in lesson_steps (per question: best score, best checks passed, solved, tries, when solved and
the last SUBMISSIONS_KEPT submissions with the query, the checks and the score), which is in the retention schedule
(3 years after the last change), erased with the account (app/me/erase.py) and in Download my data
(app/hire/vetting/trust.py).
"""

import asyncio
import json
import sqlite3
import threading
import time
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.contests import sqljudge as J
from app.core import rate_limit
from app.core.db import DB, LESSON_STEPS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.lessons import catalog as C
from app.lessons import steps as S
from app.me.service import ms

me = APIRouter(prefix="/api/me/sqlcourse", tags=["job seekers"])

DB_DIR = Path(__file__).with_name("sqlcourse_db")
WALL_S = 2.0
MAX_SQL = 5000
MAX_STATEMENTS = 20
RUNNERS = 2
BUSY_WAIT_S = 10.0
SUBMISSIONS_KEPT = 20
SUBMIT_RULES = [(20, timedelta(minutes=1)), (500, timedelta(days=1))]
CHECKS = (("columns", "Same columns"), ("rows", "Same number of rows"), ("exact", "Same rows"))
SCORES = (0, 3, 6, 10)

# sqlite3 authorizer action codes (sqlite.org/c3ref/c_alter_table.html)
_PRAGMA, _ATTACH, _DETACH, _FUNCTION, _CREATE_VTABLE, _DROP_VTABLE = 19, 24, 25, 31, 29, 30
PRAGMAS_OK = frozenset({"foreign_keys", "table_info", "table_xinfo", "index_list", "index_info", "foreign_key_list",
                        "foreign_key_check"})  # fmt: skip

_slots = threading.BoundedSemaphore(RUNNERS)


@lru_cache(maxsize=1)
def keys() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("sqlcourse_keys.json").read_text(encoding="utf-8"))


def question(qid: str) -> dict[str, Any] | None:
    return keys()["questions"].get(qid)


def lesson_keys(lesson: str) -> dict[str, Any] | None:
    """{practice: [ids], assignment: id} for a lesson with course questions."""
    return keys()["lessons"].get(lesson)


@lru_cache(maxsize=16)
def db_sql(name: str) -> str | None:
    """A sample database's CREATE and INSERT script (None until it is copied in)."""
    f = DB_DIR / f"{name}.sql"
    return f.read_text(encoding="utf-8") if f.is_file() else None


# ---------- running SQL ----------


def statements(sql: str) -> list[str]:
    """The SQL split into whole statements (sqlite3.complete_statement knows strings, comments and triggers)."""
    out, buf = [], ""
    for ch in sql:
        buf += ch
        if ch == ";" and sqlite3.complete_statement(buf):
            out.append(buf.strip())
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    return [s for s in out if s.strip(" ;\n\t\r")]


def _authorizer(action: int, arg1: str | None, arg2: str | None, _db: str | None, _trigger: str | None) -> int:
    if action in (_ATTACH, _DETACH, _CREATE_VTABLE, _DROP_VTABLE):
        return sqlite3.SQLITE_DENY
    if action == _PRAGMA and (arg1 or "").lower() not in PRAGMAS_OK:
        return sqlite3.SQLITE_DENY
    if action == _FUNCTION and (arg2 or "").lower() in J.DENIED_FUNCTIONS:
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _limits(con: sqlite3.Connection) -> None:
    con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    con.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL)
    con.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 100)
    con.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 100)
    con.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 20)
    con.setlimit(sqlite3.SQLITE_LIMIT_LIKE_PATTERN_LENGTH, 1000)
    con.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
    con.setlimit(sqlite3.SQLITE_LIMIT_TRIGGER_DEPTH, 1)


def run_script(setup: str, sql: str, *, wall_s: float = WALL_S) -> J.Outcome:
    """Runs setup (the sample database, trusted), then the SQL; the last statement that returns columns is the
    result, even with no rows (as the browser's lib/sql/sqlcore.js runAll). Blocking: call it in a worker thread."""
    text = str(sql or "")
    if not text.strip():
        return J.Outcome("error", error="Write a query first.")
    if len(text) > MAX_SQL:
        return J.Outcome("error", error=f"SQL can be at most {MAX_SQL:,} characters.")
    parts = statements(text)
    if len(parts) > MAX_STATEMENTS:
        return J.Outcome("error", error=f"Use at most {MAX_STATEMENTS} statements.")
    con = sqlite3.connect(":memory:", isolation_level=None)
    try:
        con.execute(f"PRAGMA hard_heap_limit = {J.HEAP_MB * 1024 * 1024}")
        con.execute("PRAGMA temp_store = MEMORY")
        con.executescript(setup)
        _limits(con)
        con.set_authorizer(_authorizer)
        deadline = time.monotonic() + wall_s
        con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, J.PROGRESS_EVERY)
        last = None
        try:
            for part in parts:
                cur = con.execute(part)
                if cur.description is None:
                    continue
                rows = cur.fetchmany(J.MAX_ROWS + 1)
                if len(rows) > J.MAX_ROWS:
                    return J.Outcome("too_many_rows", error=f"Your query returned more than {J.MAX_ROWS} rows.")
                last = ([d[0] for d in cur.description], rows)
        except sqlite3.DatabaseError as e:
            msg = str(e)
            if "interrupted" in msg:
                return J.Outcome("time_limit", error=f"Your SQL took longer than {wall_s:g} seconds and was stopped.")
            if "not authorized" in msg or "prohibited" in msg:
                return J.Outcome("denied", error="That is not allowed here (ATTACH, most PRAGMAs and file functions).")
            return J.Outcome("error", error=msg[:300])
        except (sqlite3.Warning, sqlite3.ProgrammingError) as e:
            return J.Outcome("error", error=str(e)[:300])
        except MemoryError:
            return J.Outcome("error", error="Your SQL needed too much memory.")
        if last is None:
            return J.Outcome("error", error="Your SQL ran but gave no table to compare. End with a SELECT.")
        return J.Outcome("ok", last[0], [[J._cell(v) for v in r] for r in last[1]])
    finally:
        con.close()


def grade(expected: J.Outcome, got: J.Outcome, ordered: bool) -> dict[str, Any]:
    """The 3 checks and the score, as the browser's lib/sqlcourse/checker.js grade."""
    bad = not got.ok
    a = [str(c).strip().lower() for c in expected.columns]
    b = [str(c).strip().lower() for c in got.columns]
    ok = {"columns": not bad and a == b, "rows": not bad and len(got.rows) == len(expected.rows)}
    ok["exact"] = ok["columns"] and J.same_result(got, expected, ordered)
    checks = [{"id": i, "label": label, "ok": bool(ok[i])} for i, label in CHECKS]
    passed = sum(c["ok"] for c in checks)
    return {"checks": checks, "passed": passed, "score": SCORES[passed], "solved": passed == 3,
            "error": (got.error or got.status) if bad else None}  # fmt: skip


@lru_cache(maxsize=512)
def expected_of(qid: str) -> J.Outcome:
    q = question(qid)
    return run_script(db_sql(q["db"]) or "", q["solution"], wall_s=WALL_S * 2)


def mark(qid: str, sql: str) -> dict[str, Any]:
    """Runs and grades one submission (blocking). Raises sqljudge.SqlBusy when every runner is busy."""
    q = question(qid)
    if not _slots.acquire(timeout=BUSY_WAIT_S):
        raise J.SqlBusy("every course runner is busy")
    try:
        expected = expected_of(qid)
        got = run_script(db_sql(q["db"]) or "", sql)
    finally:
        _slots.release()
    if not expected.ok:
        raise RuntimeError(f"the solution of {qid} does not run: {expected.error}")
    return {**grade(expected, got, q["orderMatters"]), "got": got.show()}


# ---------- progress ----------


def _question_view(d: dict[str, Any] | None) -> dict[str, Any]:
    x = d or {}
    subs = [{"at": ms(s.get("at")), "sql": s.get("sql") or "", "checks": [bool(c) for c in s.get("checks") or []],
             "score": int(s.get("score") or 0)} for s in x.get("submissions") or []]  # fmt: skip
    return {"best": int(x.get("best") or 0), "checks": int(x.get("checks") or 0), "solved": bool(x.get("solved")),
            "tries": int(x.get("tries") or 0), "solvedAt": ms(x.get("solved_at")), "submissions": subs}  # fmt: skip


def _solved(doc: dict[str, Any] | None, ids: list[str]) -> bool:
    qs = (doc or {}).get("course_questions") or {}
    return bool(ids) and all((qs.get(i) or {}).get("solved") for i in ids)


def lesson_view(doc: dict[str, Any] | None, lesson: str) -> dict[str, Any]:
    k = lesson_keys(lesson) or {"practice": [], "assignment": None}
    ids = [*k["practice"], *([k["assignment"]] if k["assignment"] else [])]
    qs = (doc or {}).get("course_questions") or {}
    return {"lesson": lesson, "questions": {i: _question_view(qs.get(i)) for i in ids},
            "practiceDone": _solved(doc, k["practice"]),
            "assignmentDone": _solved(doc, [k["assignment"]] if k["assignment"] else []),
            "steps": S.view(doc)["steps"]}  # fmt: skip


async def practice_done(db, uid: str, lesson: str) -> bool:
    """Every practice question of the lesson is solved (the Practise rule for a lesson with course questions)."""
    k = lesson_keys(lesson)
    if not k:
        return False
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{C.stored_id(lesson)}"})
    return _solved(doc, k["practice"])


async def _live_lesson(db, lesson: str) -> str:
    course = await S._live(db, lesson)
    if not lesson_keys(lesson):
        raise ApiError(404, "not_found", "This lesson has no course questions yet.")
    return course


@me.get("/lessons/{lesson}")
async def my_lesson(lesson: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await _live_lesson(db, lesson)
    doc = await db[LESSON_STEPS].find_one({"_id": f"{auth.user.id}:{C.stored_id(lesson)}"})
    return lesson_view(doc, lesson)


class SubmitIn(CamelModel):
    sql: str = Field(min_length=1, max_length=MAX_SQL)


@me.post("/questions/{qid}/submit")
async def submit(qid: str, body: SubmitIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    q = question(qid)
    if not q:
        raise ApiError(404, "not_found", "This question isn't here.")
    lesson = q["lesson"]
    course = await _live_lesson(db, lesson)
    if db_sql(q["db"]) is None:
        raise ApiError(503, "not_ready", "This question's database is not on the server yet.")
    uid, t = auth.user.id, now()
    key = f"sqlcourse-submit:{uid}"
    await rate_limit.check(db, key, SUBMIT_RULES, "Too many submissions. Please wait a minute.")
    await rate_limit.record(db, key)
    try:
        r = await asyncio.to_thread(mark, qid, body.sql)
    except J.SqlBusy as e:
        raise ApiError(503, "judge_busy", "The checker is busy. Please try again in a moment.") from e
    _id = f"{uid}:{C.stored_id(lesson)}"
    p = f"course_questions.{qid}"
    sub = {"at": t, "sql": body.sql, "checks": [c["ok"] for c in r["checks"]], "score": r["score"]}
    upd: dict[str, Any] = {
        "$set": {"updated_at": t, f"{p}.last_at": t},
        "$setOnInsert": {"user_id": uid, "course": course, "lesson": C.stored_id(lesson), "created_at": t},
        "$max": {f"{p}.best": r["score"], f"{p}.checks": r["passed"]},
        "$inc": {f"{p}.tries": 1},
        "$push": {f"{p}.submissions": {"$each": [sub], "$slice": -SUBMISSIONS_KEPT}},
    }
    before = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    if r["solved"] and not ((before.get("course_questions") or {}).get(qid) or {}).get("solved"):
        upd["$set"].update({f"{p}.solved": True, f"{p}.solved_at": t})
    await db[LESSON_STEPS].update_one({"_id": _id}, upd, upsert=True)
    # the lesson steps this completes, the first time only (Practise: every practice question; Assignment: its one)
    doc = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    k = lesson_keys(lesson)
    done = doc.get("steps") or {}
    newly = {}
    if "practise" not in done and _solved(doc, k["practice"]):
        newly["steps.practise"] = t
    if "assignment" not in done and k["assignment"] and _solved(doc, [k["assignment"]]):
        newly["steps.assignment"] = t
    newly = {f: v for f, v in newly.items() if f.split(".")[1] in S.applicable(lesson)}
    if newly:
        await db[LESSON_STEPS].update_one({"_id": _id}, {"$set": newly})
        doc = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    return {"questionId": qid, **r, "progress": lesson_view(doc, lesson)}
