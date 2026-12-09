"""nm7 Courses: which lessons exist, with no database. The lessons themselves are frontend data
(frontend/src/content/courses/<course>/lessons/<id>.json, format in frontend/src/content/courses/README.md); the server
keeps only the ids of the live ones, to accept a "lesson done" only for a real lesson and to work out a course's
progress, and each lesson's 3 Practise problems (PRACTICE), to accept a "lesson done" only after one is solved.
tests/test_lessons.py checks both against the lesson files, so adding a lesson file means adding its id and its
practice ids here (K2: chapters 4 to 10).

Extension points (K2): chapter quizzes (QUIZZES: course -> {chapter id: quiz id}, 10 points each through the same
ledger, source "lesson", item "quiz:<id>") and the course certificate (certificate(): every planned lesson and quiz
done; shown on the Job Profile only when the student turns it on, like the Programming basics certificate)."""

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

# course -> its planned lessons in order (all 60 for SQL: frontend content/courses/sql/course.json), and the live ones
PLANNED: dict[str, int] = {"sql": 60}
LESSONS: dict[str, tuple[str, ...]] = {
    "sql": (
        "sql-1-1", "sql-1-2", "sql-1-3", "sql-1-4", "sql-1-5", "sql-1-6", "sql-1-7", "sql-1-8",
        "sql-2-1", "sql-2-2", "sql-2-3", "sql-2-4", "sql-2-5", "sql-2-6",
        "sql-3-1", "sql-3-2", "sql-3-3", "sql-3-4", "sql-3-5", "sql-3-6", "sql-3-7",
    ),
}  # fmt: skip

# ---- K2: SQL chapters 4 to 10 (39 lessons), added after K1's chapters 1 to 3 ----
K2_LESSONS: dict[str, tuple[str, ...]] = {
    "sql": (
        "sql-4-1", "sql-4-2", "sql-4-3", "sql-4-4", "sql-4-5", "sql-4-6", "sql-4-7", "sql-4-8",
        "sql-5-1", "sql-5-2", "sql-5-3", "sql-5-4", "sql-5-5", "sql-5-6",
        "sql-6-1", "sql-6-2", "sql-6-3", "sql-6-4", "sql-6-5", "sql-6-6",
        "sql-7-1", "sql-7-2", "sql-7-3", "sql-7-4", "sql-7-5",
        "sql-8-1", "sql-8-2", "sql-8-3", "sql-8-4", "sql-8-5",
        "sql-9-1", "sql-9-2", "sql-9-3", "sql-9-4",
        "sql-10-1", "sql-10-2", "sql-10-3", "sql-10-4", "sql-10-5",
    ),
}  # fmt: skip
for _course, _ids in K2_LESSONS.items():
    LESSONS[_course] = LESSONS.get(_course, ()) + _ids
# ---- end K2 ----
# K2: the chapter quizzes, course -> {chapter id: quiz id} (frontend course.json chapter.quiz). The questions are
# frontend data (content/courses/<course>/quizzes/<id>.json, no answers); the answer key and explanations are here only
# (quiz_keys.json), so the browser never has them before the answers are sent. 4 of 5 right passes.
QUIZZES: dict[str, dict[str, str]] = {"sql": {f"sql-ch{n}": f"sql-q{n}" for n in range(1, 11)}}
QUIZ_QUESTIONS = 5
QUIZ_PASS = 4


@lru_cache(maxsize=1)
def _keys() -> dict[str, list[dict[str, Any]]]:
    return json.loads((Path(__file__).with_name("quiz_keys.json")).read_text(encoding="utf-8"))["quizzes"]


def quiz_course(quiz: str) -> str | None:
    """The course a quiz belongs to (None for an unknown id)."""
    return next((c for c, qs in QUIZZES.items() if quiz in qs.values()), None)


def quiz_key(quiz: str) -> list[dict[str, Any]]:
    """[{answer, why}] per question of a quiz ([] for an unknown one)."""
    return list(_keys().get(quiz) or [])


def mark_quiz(answers: list[int], key: list[dict[str, Any]]) -> dict[str, Any]:
    """{results: [bool], right, total, passed}: QUIZ_PASS of QUIZ_QUESTIONS right passes."""
    results = [k < len(answers) and answers[k] == q["answer"] for k, q in enumerate(key)]
    right = sum(results)
    return {"results": results, "right": right, "total": len(key), "passed": bool(key) and right >= QUIZ_PASS}


def certificate(course: str, done: dict[str, Any], passed: dict[str, Any]) -> dict[str, Any]:
    """{earned, at, lessons, quizzes}: every planned lesson done and every chapter quiz passed (never while lessons are
    still to come). done: {lesson: done_at}, passed: {quiz: passed_at}; `at` is the latest of those times."""
    ids = LESSONS.get(course, ())
    quizzes = list(QUIZZES.get(course, {}).values())
    earned = len(ids) == PLANNED.get(course) and all(x in done for x in ids) and all(q in passed for q in quizzes)
    times = [v for v in [*(done.get(x) for x in ids), *(passed.get(q) for q in quizzes)] if isinstance(v, datetime)]
    return {"earned": bool(earned), "at": max(times) if earned and times else None, "lessons": PLANNED.get(course, 0),
            "quizzes": len(quizzes)}  # fmt: skip


# lesson -> its 3 Practise problems (the lesson file's "practice"; tests/test_lessons.py compares them). A lesson is
# done only once one of them is solved (router.finish checks coding_progress).
PRACTICE: dict[str, tuple[str, str, str]] = {
    "sql-1-1": ("sql-select-e1", "sql-select-e9", "sql-select-m1"),
    "sql-1-2": ("sql-select-e1", "sql-select-e2", "sql-select-e16"),
    "sql-1-3": ("sql-select-e3", "sql-select-e15", "sql-select-e12"),
    "sql-1-4": ("sql-select-e7", "sql-select-e9", "sql-select-m3"),
    "sql-1-5": ("sql-select-e5", "sql-select-e6", "sql-select-m4"),
    "sql-1-6": ("sql-select-e10", "sql-select-e13", "sql-select-e18"),
    "sql-1-7": ("sql-strings-e8", "sql-strings-e9", "sql-strings-e14"),
    "sql-1-8": ("sql-select-m1", "sql-select-m2", "sql-select-h1"),
    "sql-2-1": ("sql-filtering-e1", "sql-filtering-e2", "sql-filtering-e13"),
    "sql-2-2": ("sql-filtering-e3", "sql-filtering-e4", "sql-filtering-m1"),
    "sql-2-3": ("sql-filtering-e8", "sql-filtering-e12", "sql-filtering-m3"),
    "sql-2-4": ("sql-filtering-e9", "sql-filtering-e17", "sql-filtering-m17"),
    "sql-2-5": ("sql-filtering-e5", "sql-filtering-e6", "sql-filtering-e20"),
    "sql-2-6": ("sql-filtering-e11", "sql-filtering-m8", "sql-filtering-m18"),
    "sql-3-1": ("sql-joins-e1", "sql-joins-e2", "sql-joins-e10"),
    "sql-3-2": ("sql-joins-e3", "sql-joins-e5", "sql-joins-e8"),
    "sql-3-3": ("sql-joins-e11", "sql-joins-e12", "sql-joins-e15"),
    "sql-3-4": ("sql-joins-m5", "sql-joins-m8", "sql-joins-m9"),
    "sql-3-5": ("sql-joins-e11", "sql-joins-e13", "sql-joins-e16"),
    "sql-3-6": ("sql-joins-e19", "sql-joins-m1", "sql-joins-m18"),
    "sql-3-7": ("sql-subqueries-e5", "sql-subqueries-e6", "sql-subqueries-m5"),
}  # fmt: skip
# K2: chapters 4 to 10, the practice problems of each lesson
PRACTICE.update(
    {
        "sql-4-1": ("sql-aggregates-e2", "sql-aggregates-e3", "sql-aggregates-e5"),
        "sql-4-2": ("sql-aggregates-e6", "sql-aggregates-e8", "sql-aggregates-e15"),
        "sql-4-3": ("sql-aggregates-e20", "sql-aggregates-m1", "sql-aggregates-m5"),
        "sql-4-4": ("sql-aggregates-m7", "sql-aggregates-m16", "sql-aggregates-h3"),
        "sql-4-5": ("sql-aggregates-e1", "sql-joins-m5", "sql-joins-m6"),
        "sql-4-6": ("sql-joins-m15", "sql-aggregates-h1", "sql-joins-h4"),
        "sql-4-7": ("sql-strings-m5", "sql-aggregates-m3", "sql-interview-e18"),
        "sql-4-8": ("sql-dates-e8", "sql-aggregates-m12", "sql-dates-e20"),
        "sql-5-1": ("sql-subqueries-e1", "sql-subqueries-e2", "sql-subqueries-e3"),
        "sql-5-2": ("sql-subqueries-m1", "sql-subqueries-m7", "sql-subqueries-m13"),
        "sql-5-3": ("sql-ctes-e1", "sql-ctes-m1", "sql-ctes-e20"),
        "sql-5-4": ("sql-ctes-e17", "sql-ctes-m3", "sql-ctes-m4"),
        "sql-5-5": ("sql-strings-m12", "sql-strings-h9", "sql-ctes-h9"),
        "sql-5-6": ("sql-subqueries-e7", "sql-subqueries-e10", "sql-joins-h3"),
        "sql-6-1": ("sql-windows-e7", "sql-windows-e17", "sql-windows-m15"),
        "sql-6-2": ("sql-windows-e8", "sql-windows-e9", "sql-windows-m13"),
        "sql-6-3": ("sql-windows-e1", "sql-windows-e3", "sql-windows-e12"),
        "sql-6-4": ("sql-windows-m1", "sql-windows-m18", "sql-interview-m6"),
        "sql-6-5": ("sql-windows-e5", "sql-windows-m6", "sql-windows-m11"),
        "sql-6-6": ("sql-windows-e6", "sql-windows-m4", "sql-windows-e20"),
        "sql-7-1": ("sql-dates-e1", "sql-dates-e3", "sql-dates-e7"),
        "sql-7-2": ("sql-windows-m5", "sql-dates-h4", "sql-ctes-h6"),
        "sql-7-3": ("sql-strings-e1", "sql-strings-e17", "sql-strings-m2"),
        "sql-7-4": ("sql-strings-e8", "sql-strings-e18", "sql-strings-m13"),
        "sql-7-5": ("sql-filtering-e20", "sql-strings-e7", "sql-aggregates-m6"),
        "sql-8-1": ("sql-interview-m2", "sql-interview-m3", "sql-interview-m15"),
        "sql-8-2": ("sql-interview-m15", "sql-interview-h6", "sql-interview-e4"),
        "sql-8-3": ("sql-joins-e12", "sql-joins-e13", "sql-joins-e16"),
        "sql-8-4": ("sql-interview-m15", "sql-interview-m3", "sql-interview-m2"),
        "sql-8-5": ("sql-interview-m2", "sql-interview-m15", "sql-aggregates-h1"),
        "sql-9-1": ("sql-filtering-e2", "sql-filtering-e9", "sql-filtering-h1"),
        "sql-9-2": ("sql-filtering-m1", "sql-filtering-m11", "sql-windows-m3"),
        "sql-9-3": ("sql-interview-m15", "sql-filtering-m1", "sql-joins-e1"),
        "sql-9-4": ("sql-joins-e2", "sql-joins-e3", "sql-select-m3"),
        "sql-10-1": ("sql-filtering-e9", "sql-filtering-h4", "sql-interview-e2"),
        "sql-10-2": ("sql-joins-e2", "sql-joins-e3", "sql-joins-e6"),
        "sql-10-3": ("sql-select-m3", "sql-select-h1", "sql-select-m12"),
        "sql-10-4": ("sql-interview-e1", "sql-interview-m1", "sql-interview-e12"),
        "sql-10-5": ("sql-interview-m4", "sql-joins-m5", "sql-interview-m13"),
    }
)  # fmt: skip

# ---- E1: Excel for data analysts, chapters 1 to 4 (of its 49 lessons; E2 adds 5 to 8, E3 9 to 11, the quizzes and
# the certificate). Its Practise items are Excel practice tasks (frontend content/excel/tasks), and a lesson is done
# only once one is solved (router.solved_practice reads excel_tasks for this course, app/lessons/excel.py).
PLANNED["excel"] = 49
LESSONS["excel"] = (
    "excel-1-1",
    "excel-1-2",
    "excel-1-3",
    "excel-1-4",
    "excel-1-5",
    "excel-2-1",
    "excel-2-2",
    "excel-2-3",
    "excel-2-4",
    "excel-2-5",
    "excel-3-1",
    "excel-3-2",
    "excel-3-3",
    "excel-3-4",
    "excel-3-5",
    "excel-3-6",
    "excel-4-1",
    "excel-4-2",
    "excel-4-3",
    "excel-4-4",
)  # fmt: skip
PRACTICE.update(
    {
        "excel-1-1": ("excel-e1", "excel-e2", "excel-e3"),
        "excel-1-2": ("excel-e4", "excel-e5", "excel-e6"),
        "excel-1-3": ("excel-e7", "excel-e8", "excel-e9"),
        "excel-1-4": ("excel-e10", "excel-e11", "excel-e12"),
        "excel-1-5": ("excel-e13", "excel-e14", "excel-e15"),
        "excel-2-1": ("excel-e16", "excel-e17", "excel-e18"),
        "excel-2-2": ("excel-e19", "excel-e20", "excel-e21"),
        "excel-2-3": ("excel-e22", "excel-e23", "excel-e24"),
        "excel-2-4": ("excel-e25", "excel-e26", "excel-e27"),
        "excel-2-5": ("excel-e28", "excel-e29", "excel-e30"),
        "excel-3-1": ("excel-e31", "excel-e32", "excel-e33"),
        "excel-3-2": ("excel-e34", "excel-e35", "excel-e36"),
        "excel-3-3": ("excel-e37", "excel-e38", "excel-e39"),
        "excel-3-4": ("excel-e40", "excel-e41", "excel-e42"),
        "excel-3-5": ("excel-e43", "excel-e44", "excel-e45"),
        "excel-3-6": ("excel-e46", "excel-e47", "excel-e48"),
        "excel-4-1": ("excel-e49", "excel-e50", "excel-e51"),
        "excel-4-2": ("excel-e52", "excel-e53", "excel-e54"),
        "excel-4-3": ("excel-e55", "excel-e56", "excel-e57"),
        "excel-4-4": ("excel-e58", "excel-e59", "excel-e60"),
    }
)  # fmt: skip
# ---- end E1 ----
# ---- E3: Excel chapters 9 to 11 (pivot tables, charts and dashboards, analyst toolkit; Practise items are the Hard
# tasks, content/excel/tasks/hard.json), the 11 chapter quizzes (answers in quiz_keys.json) and the certificate (every
# one of the 49 lessons and every quiz). Lessons are kept in course order whatever order the blocks add them in.
LESSONS["excel"] = tuple(
    sorted(
        set(LESSONS.get("excel", ())) | {
            "excel-9-1",
            "excel-9-2",
            "excel-9-3",
            "excel-9-4",
            "excel-9-5",
            "excel-10-1",
            "excel-10-2",
            "excel-10-3",
            "excel-10-4",
            "excel-11-1",
            "excel-11-2",
            "excel-11-3",
            "excel-11-4",
        },
        key=lambda x: tuple(int(p) for p in x.split("-")[1:]),
    )
)  # fmt: skip
PRACTICE.update(
    {
        "excel-9-1": ("excel-h1", "excel-h2", "excel-h3"),
        "excel-9-2": ("excel-h4", "excel-h5", "excel-h6"),
        "excel-9-3": ("excel-h7", "excel-h8", "excel-h9"),
        "excel-9-4": ("excel-h10", "excel-h11", "excel-h12"),
        "excel-9-5": ("excel-h13", "excel-h14", "excel-h15"),
        "excel-10-1": ("excel-h16", "excel-h17", "excel-h18"),
        "excel-10-2": ("excel-h19", "excel-h20", "excel-h21"),
        "excel-10-3": ("excel-h22", "excel-h23", "excel-h24"),
        "excel-10-4": ("excel-h25", "excel-h26", "excel-h27"),
        "excel-11-1": ("excel-h28", "excel-h29", "excel-h30"),
        "excel-11-2": ("excel-h31", "excel-h32", "excel-h33"),
        "excel-11-3": ("excel-h34", "excel-h35", "excel-h36"),
        "excel-11-4": ("excel-h37", "excel-h38", "excel-h39"),
    }
)  # fmt: skip
QUIZZES["excel"] = {f"excel-ch{n}": f"excel-q{n}" for n in range(1, 12)}
# ---- end E3 ----


def course_of(lesson: str) -> str | None:
    """The course a live lesson belongs to (None for an unknown id)."""
    return next((c for c, ids in LESSONS.items() if lesson in ids), None)


def progress(done: set[str]) -> dict[str, dict[str, Any]]:
    """{course: {done, live, total, finished}}: lessons done of the planned total; finished when every planned lesson
    is done (never while lessons are still to come)."""
    out: dict[str, dict[str, Any]] = {}
    for c, ids in LESSONS.items():
        n = sum(1 for x in ids if x in done)
        out[c] = {"done": n, "live": len(ids), "total": PLANNED[c], "finished": n == PLANNED[c] == len(ids)}
    return out
