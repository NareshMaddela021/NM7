"""nm7 Courses (SCF-3): which lessons a student has finished, the one rule every page reads.

The SQL course uses the strict rule (Naresh's product decision): a lesson is finished only when every part the course
menu shows for it is really done, worked out on read from lesson_steps by steps.real_steps:
  Video          watched (watch: 90 per cent of real play) when an admin uploaded the lesson's video; without an
                 uploaded video the course menu counts the Video from Understand (the step-through read), and so does
                 this rule
  Cheat sheet    read
  MCQ practice   passed at full marks
  Coding practice every course practice question solved
  Assignment     its course question passed
(only the parts the lesson has: steps.applicable). When it was finished is the latest of those parts' times.

PLAN DSA-BEGINNER: the DSA course uses the same strict rule, with its own course problems (app/lessons/dsacourse.py),
and one more way to finish chapter 1: a student who passed the Start here quick check has every chapter 1 lesson
finished from the moment of that first pass (a lesson really finished earlier keeps its own time). The check is a
record in lesson_steps ("<uid>:dsa-start-check"), read in the same batched pass.

Every other course keeps its rule: a lesson_progress record (written by POST /api/me/lessons/{lesson}/done).

lesson_progress records of the SQL course are never deleted or rewritten: they keep the 5 points given once per
lesson (points.on_lesson, the ledger), the streak and the activity, the Try it runs (tries) and the old-way certificate
earned before the course exam went live. They are only no longer read as "finished" for the SQL course.

Reads are batched: one query on lesson_steps per chunk of students (SUMMARY projection: no submitted SQL, no quiz
answers, and only records that have every part a lesson always needs), one on lesson_progress, one on course_videos.
"""

from collections.abc import Iterable
from datetime import datetime
from typing import Any

from app.core.db import COURSE_VIDEOS, LESSON_PROGRESS, LESSON_STEPS
from app.core.time import now
from app.lessons import catalog as C
from app.lessons import steps as S

SQL = "sql"
DSA = "dsa"
STRICT = S.STRICT  # the course-mode courses: SQL, DSA and Python
PARTS = ("cheatsheet", "quiz", "practise", "assignment")  # besides the Video (watch or understand)
CHUNK = 500
QUICK_CHECK = "dsa-start-check"  # its record: lesson_steps "<uid>:dsa-start-check" (app/lessons/dsacourse.py)
# PLAN PY: every code course's Start here quick check and the chapter a pass finishes (the record "<uid>:<check id>");
# a code course with no quick check (Prompt engineering) is not here
CHECKS = {
    "dsa": ("dsa-start-check", "dsa-ch1"),
    "py": ("py-start-check", "py-ch0"),
    "js": ("js-start-check", "js-ch0"),
}


def stored_ids(course: str) -> list[str]:
    return [C.stored_id(x) for x in C.LESSONS.get(course, ())]


def any_ids(course: str) -> list[str]:
    """Every id a course's lesson_progress record may carry (the stored ids, and today's ids some old records used)."""
    return list(dict.fromkeys([*stored_ids(course), *C.LESSONS.get(course, ())]))


def sql_stored_ids() -> list[str]:
    return stored_ids(SQL)


def sql_any_ids() -> list[str]:
    return any_ids(SQL)


def strict(course: str | None) -> bool:
    return course in STRICT


def check_lessons(course: str = DSA) -> tuple[str, ...]:
    """The lessons a passed quick check of this code course finishes (DSA chapter 1, Python chapter 0; none in a course
    with no quick check, like Prompt engineering, which is not in CHECKS)."""
    if course not in CHECKS:
        return ()
    return C.CODE_CHAPTERS[course].get(CHECKS[course][1], ())


def needed(lesson: str, has_video: bool) -> list[str]:
    """The steps a SQL lesson needs before it is finished (in the order of the course menu)."""
    have = S.applicable(lesson)
    return ["watch" if has_video else "understand", *(k for k in PARTS if k in have)]


def finished_at(doc: dict[str, Any] | None, lesson: str, has_video: bool) -> datetime | None:
    """When the lesson was finished by the strict rule (the latest of its parts), or None while a part is left."""
    real = S.real_steps(doc, lesson)
    need = needed(lesson, has_video)
    if not all(k in real for k in need):
        return None
    times = [real[k] for k in need if isinstance(real[k], datetime)]
    return max(times) if times else ((doc or {}).get("updated_at") or now())


def missing(doc: dict[str, Any] | None, lesson: str, has_video: bool) -> list[str]:
    real = S.real_steps(doc, lesson)
    return [k for k in needed(lesson, has_video) if k not in real]


def all_parts_record(uid: str, lesson: str, at: datetime) -> dict[str, Any]:
    """A lesson_steps record with every part of a SQL lesson really done (the demo college's students, and tests): the
    Video watched, the Cheat sheet and step-through read, the MCQ at full marks, every coding question solved."""
    from app.lessons import sqlcourse  # it imports steps
    from app.lessons.codecourse import course_module

    course = C.course_of(lesson) or SQL
    n = len(S.extras_of(lesson).get("quiz") or [])
    k = (course_module(course) or sqlcourse).lesson_keys(lesson) or {"practice": [], "assignment": None}
    qs = [*k["practice"], *([k["assignment"]] if k["assignment"] else [])]
    return {"_id": f"{uid}:{C.stored_id(lesson)}", "user_id": uid, "course": course, "lesson": C.stored_id(lesson),
            "steps": {x: at for x in ("watch", "understand", *PARTS)},
            "quiz": {"best": n, "tries": 1, "attempts": [{"at": at, "right": n, "total": n}]},
            "watch": {"watched_s": 300.0, "duration_s": 300.0, "pct": 100, "at": at},
            "course_questions": {q: {"solved": True} for q in qs}, "created_at": at, "updated_at": at}  # fmt: skip


async def video_lessons(db) -> set[str]:
    """The SQL and DSA lessons with a video an admin uploaded (one query)."""
    ids = {x for c in STRICT for x in C.LESSONS.get(c, ())}
    rows = db[COURSE_VIDEOS].find({"course": {"$in": list(STRICT)}}, {"lesson_id": 1})
    return {x async for d in rows if (x := C.public_id(d.get("lesson_id") or "")) in ids}


def _always(course: str) -> list[str]:
    """The steps every lesson of the course needs on its record before real_steps is even asked (a cheap filter)."""
    return [k for k in PARTS if all(k in S.applicable(x) for x in C.LESSONS.get(course, ()))]


def _steps_match(extra: dict[str, Any], course: str = SQL) -> dict[str, Any]:
    return {
        **extra,
        "lesson": {"$in": stored_ids(course)},
        **{f"steps.{k}": {"$exists": True} for k in _always(course)},
    }


async def _scan(db, match: dict[str, Any], vids: set[str], course: str = SQL):
    """(uid, lesson, finished_at) of every strictly finished lesson of the course among the records `match` selects."""
    proj = {**S.SUMMARY, "user_id": 1, "updated_at": 1}
    rows = await db[LESSON_STEPS].aggregate([{"$match": _steps_match(match, course)}, {"$project": proj}])
    async for d in rows:
        lesson = C.public_id(d.get("lesson") or "")
        at = finished_at(d, lesson, lesson in vids)
        if at is not None:
            yield d["user_id"], lesson, at


async def _scan_sql(db, match: dict[str, Any], vids: set[str]):
    async for row in _scan(db, match, vids, SQL):
        yield row


async def _checks(db, uids: list[str], course: str = DSA):
    """(uid, passed at) of every student among these who passed this code course's quick check."""
    ids = [f"{u}:{CHECKS[course][0]}" for u in uids]
    async for d in db[LESSON_STEPS].find(
        {"_id": {"$in": ids}}, {"user_id": 1, "check.passed": 1, "check.passed_at": 1}
    ):
        c = d.get("check") or {}
        if c.get("passed"):
            yield d["user_id"], c.get("passed_at") or now()


def _chunks(uids: list[str]) -> Iterable[list[str]]:
    for i in range(0, len(uids), CHUNK):
        yield uids[i : i + CHUNK]


async def finished_maps(db, uids: Iterable[str], *, tries: bool = False) -> dict[str, dict[str, Any]]:
    """{uid: {lesson (today's id): finished at}} for these students, every course (SQL and DSA by the strict
    rule). tries: {uid: {lesson: {"at", "tries"}}} instead (the Try it runs from lesson_progress, 0 when there is
    no record)."""
    ids = list(dict.fromkeys(uids))
    out: dict[str, dict[str, Any]] = {u: {} for u in ids}
    if not ids:
        return out
    strict_ids = {x for c in STRICT for x in any_ids(c)}
    vids = await video_lessons(db)
    runs: dict[tuple[str, str], int] = {}
    for part in _chunks(ids):
        proj = {"user_id": 1, "course": 1, "lesson": 1, "done_at": 1, "tries": 1}
        async for d in db[LESSON_PROGRESS].find({"user_id": {"$in": part}}, proj):
            lesson = C.public_id(d["lesson"])
            if d["lesson"] in strict_ids or d.get("course") in STRICT:
                runs[(d["user_id"], lesson)] = int(d.get("tries") or 0)
                continue
            out[d["user_id"]][lesson] = {"at": d.get("done_at"), "tries": int(d.get("tries") or 0)}
        for course in STRICT:
            async for uid, lesson, at in _scan(db, {"user_id": {"$in": part}}, vids, course):
                out[uid][lesson] = {"at": at, "tries": runs.get((uid, lesson), 0)}
        # PLAN DSA-BEGINNER: a passed quick check finishes chapter 1 (a lesson finished before keeps its own time)
        for course in CHECKS:  # PLAN PY: and the Python course's check finishes chapter 0
            async for uid, at in _checks(db, part, course):
                for lesson in check_lessons(course):
                    out[uid].setdefault(lesson, {"at": at, "tries": runs.get((uid, lesson), 0)})
    if tries:
        return out
    return {u: {k: v["at"] for k, v in m.items()} for u, m in out.items()}


async def finished_map(db, uid: str) -> dict[str, Any]:
    """{lesson: finished at} for one student (GET /api/me/lessons done, and every page that reads it)."""
    return (await finished_maps(db, [uid]))[uid]


async def finished_sets(db, uids: Iterable[str]) -> dict[str, set[str]]:
    return {u: set(m) for u, m in (await finished_maps(db, uids)).items()}


async def _checked(db, uid: str, lesson: str) -> bool:
    """A DSA chapter 1 (or Python chapter 0) lesson finished by a passed quick check."""
    course = next((c for c in CHECKS if lesson in check_lessons(c)), None)
    if not course:
        return False
    d = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{CHECKS[course][0]}"}, {"check.passed": 1})
    return bool(((d or {}).get("check") or {}).get("passed"))


async def sql_lesson_finished(db, uid: str, lesson: str) -> bool:
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{C.stored_id(lesson)}"})
    if finished_at(doc, lesson, lesson in await video_lessons(db)) is not None:
        return True
    return await _checked(db, uid, lesson)


async def sql_missing(db, uid: str, lesson: str) -> list[str]:
    """The parts of a strict course's lesson not really done yet (empty: it is finished)."""
    if await _checked(db, uid, lesson):
        return []
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{C.stored_id(lesson)}"})
    return missing(doc, lesson, lesson in await video_lessons(db))


async def counts(db) -> tuple[dict[str, dict[str, float]], dict[str, int]]:
    """Admin -> Practice -> Courses, over everyone: ({lesson: {done, tries (average)}}, {course: students with a lesson
    finished}). Other courses in two aggregations on lesson_progress; SQL and DSA in one pass each over their
    lesson_steps records that have every always-needed part (plus their lesson_progress tries, for the average)."""
    sql = [x for c in STRICT for x in any_ids(c)]
    per: dict[str, dict[str, float]] = {}
    other = {"lesson": {"$nin": sql}, "course": {"$nin": list(STRICT)}}
    cur = await db[LESSON_PROGRESS].aggregate([
        {"$match": other},
        {"$group": {"_id": "$lesson", "done": {"$sum": 1}, "tries": {"$avg": {"$ifNull": ["$tries", 0]}}}},
    ])  # fmt: skip
    async for r in cur:
        per[C.public_id(r["_id"])] = {"done": int(r["done"]), "tries": float(r["tries"] or 0)}
    students: dict[str, int] = {}
    cur = await db[LESSON_PROGRESS].aggregate([
        {"$match": other},
        {"$group": {"_id": {"c": "$course", "u": "$user_id"}}}, {"$group": {"_id": "$_id.c", "n": {"$sum": 1}}},
    ])  # fmt: skip
    async for r in cur:
        students[r["_id"]] = int(r["n"])
    runs: dict[str, int] = {}
    async for d in db[LESSON_PROGRESS].find({"$or": [{"lesson": {"$in": sql}}, {"course": {"$in": list(STRICT)}}]},
                                            {"tries": 1}):  # fmt: skip
        runs[d["_id"]] = int(d.get("tries") or 0)
    vids = await video_lessons(db)
    for course in STRICT:
        users: set[str] = set()
        sums: dict[str, list[int]] = {}
        async for uid, lesson, _at in _scan(db, {}, vids, course):
            users.add(uid)
            sums.setdefault(lesson, []).append(runs.get(f"{uid}:{C.stored_id(lesson)}", 0))
        for lesson, ts in sums.items():
            per[lesson] = {"done": len(ts), "tries": sum(ts) / len(ts)}
        if users:
            students[course] = len(users)
    return per, students
