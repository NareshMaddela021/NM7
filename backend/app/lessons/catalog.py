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

# ---- D1: DSA, visually, chapters 1 to 5 (25 of its 83 lessons; D2 adds 6 to 11, D3 12 to 16, the quizzes and the
# certificate). Its Practise problems are Coding practice problems (frontend content/coding/problems), and a lesson is
# done only once one is solved (router.finish reads coding_progress, the same check as SQL).
PLANNED["dsa"] = 83
LESSONS["dsa"] = (
    "dsa-1-1", "dsa-1-2", "dsa-1-3", "dsa-1-4", "dsa-1-5",
    "dsa-2-1", "dsa-2-2", "dsa-2-3", "dsa-2-4", "dsa-2-5", "dsa-2-6",
    "dsa-3-1", "dsa-3-2", "dsa-3-3", "dsa-3-4", "dsa-3-5",
    "dsa-4-1", "dsa-4-2", "dsa-4-3", "dsa-4-4", "dsa-4-5", "dsa-4-6",
    "dsa-5-1", "dsa-5-2", "dsa-5-3",
)  # fmt: skip
PRACTICE.update(
    {
        "dsa-1-1": ("arrays-e7", "arrays-e1", "arrays-e2"),
        "dsa-1-2": ("basics-e13", "basics-e6", "basics-e2"),
        "dsa-1-3": ("arrays-e2", "arrays-e12", "arrays-e17"),
        "dsa-1-4": ("binary-search-e8", "binary-search-e1", "binary-search-e2"),
        "dsa-1-5": ("arrays-e5", "arrays-e16", "arrays-e18"),
        "dsa-2-1": ("arrays-e15", "arrays-e7", "arrays-e10"),
        "dsa-2-2": ("arrays-e1", "arrays-e12", "arrays-e3"),
        "dsa-2-3": ("arrays-e4", "arrays-e10", "arrays-m1"),
        "dsa-2-4": ("arrays-e9", "arrays-e10", "arrays-e20"),
        "dsa-2-5": ("strings-e1", "strings-e3", "strings-e8"),
        "dsa-2-6": ("arrays-m5", "arrays-e2", "arrays-e14"),
        "dsa-3-1": ("hashing-e6", "hashing-e2", "hashing-e10"),
        "dsa-3-2": ("hashing-e8", "hashing-e4", "hashing-m11"),
        "dsa-3-3": ("hashing-e9", "hashing-e11", "hashing-m1"),
        "dsa-3-4": ("hashing-e1", "hashing-e3", "hashing-e17"),
        "dsa-3-5": ("hashing-e12", "hashing-e15", "hashing-m10"),
        "dsa-4-1": ("two-pointers-e1", "two-pointers-e18", "two-pointers-m16"),
        "dsa-4-2": ("two-pointers-e12", "two-pointers-e2", "two-pointers-m19"),
        "dsa-4-3": ("two-pointers-e4", "two-pointers-e10", "two-pointers-m4"),
        "dsa-4-4": ("sliding-window-e1", "sliding-window-e2", "sliding-window-e4"),
        "dsa-4-5": ("sliding-window-m1", "sliding-window-m4", "sliding-window-e13"),
        "dsa-4-6": ("sliding-window-m3", "sliding-window-m6", "sliding-window-e6"),
        "dsa-5-1": ("prefix-sums-e1", "prefix-sums-e4", "prefix-sums-e6"),
        "dsa-5-2": ("prefix-sums-e2", "prefix-sums-e3", "prefix-sums-e12"),
        "dsa-5-3": ("prefix-sums-m4", "prefix-sums-m5", "prefix-sums-m6"),
    }
)  # fmt: skip
# ---- end D1 ----

# ---- W1: How the web works and APIs, chapters 0 to 3 (16 of its 44 lessons; W2 adds 4 to 6, W3 7 to 9, the quizzes
# and the certificate). Its Practise is API practice tasks (frontend content/courses/web/practice, checks in
# app/practice_api/tasks): a lesson is done only once one of its 3 tasks is solved on the server (router.finish reads
# api_practice for the courses in API_PRACTICE_COURSES instead of coding_progress).
API_PRACTICE_COURSES = {"web"}
PLANNED["web"] = 44
LESSONS["web"] = (
    "web-0-1", "web-0-2", "web-0-3", "web-0-4",
    "web-1-1", "web-1-2", "web-1-3", "web-1-4",
    "web-2-1", "web-2-2", "web-2-3", "web-2-4", "web-2-5",
    "web-3-1", "web-3-2", "web-3-3",
)  # fmt: skip
PRACTICE.update(
    {
        "web-0-1": ("api-e1", "api-e2", "api-e3"),
        "web-0-2": ("api-e9", "api-e4", "api-e5"),
        "web-0-3": ("api-e1", "api-e4", "api-e10"),
        "web-0-4": ("api-e10", "api-e12", "api-e18"),
        "web-1-1": ("api-e4", "api-e5", "api-e9"),
        "web-1-2": ("api-e7", "api-e6", "api-e1"),
        "web-1-3": ("api-e1", "api-e7", "api-e9"),
        "web-1-4": ("api-e2", "api-e3", "api-e9"),
        "web-2-1": ("api-e4", "api-e6", "api-e8"),
        "web-2-2": ("api-e19", "api-e25", "api-e28"),
        "web-2-3": ("api-e6", "api-e8", "api-e33"),
        "web-2-4": ("api-e23", "api-e31", "api-e32"),
        "web-2-5": ("api-e20", "api-e22", "api-e24"),
        "web-3-1": ("api-e4", "api-e6", "api-e7"),
        "web-3-2": ("api-e2", "api-e11", "api-e14"),
        "web-3-3": ("api-e16", "api-e15", "api-e18"),
    }
)  # fmt: skip
# ---- end W1 ----

# ---- W2: How the web works and APIs, chapters 4 to 6 (URLs and data, APIs, Logging in: 14 more lessons) and the
# Medium API practice tasks (api-m<n>, checks in app/practice_api/tasks/medium.json).
LESSONS["web"] += (
    "web-4-1", "web-4-2", "web-4-3", "web-4-4",
    "web-5-1", "web-5-2", "web-5-3", "web-5-4", "web-5-5",
    "web-6-1", "web-6-2", "web-6-3", "web-6-4", "web-6-5",
)  # fmt: skip
PRACTICE.update(
    {
        "web-4-1": ("api-e7", "api-m3", "api-m30"),
        "web-4-2": ("api-m1", "api-m2", "api-m4"),
        "web-4-3": ("api-m7", "api-m8", "api-m9"),
        "web-4-4": ("api-m10", "api-m11", "api-m20"),
        "web-5-1": ("api-e9", "api-m13", "api-m14"),
        "web-5-2": ("api-m12", "api-m6", "api-m15"),
        "web-5-3": ("api-m16", "api-m17", "api-m18"),
        "web-5-4": ("api-m23", "api-m24", "api-m5"),
        "web-5-5": ("api-m28", "api-m29", "api-m27"),
        "web-6-1": ("api-m31", "api-m35", "api-m34"),
        "web-6-2": ("api-m34", "api-m31", "api-m32"),
        "web-6-3": ("api-m33", "api-m35", "api-m32"),
        "web-6-4": ("api-m32", "api-m33", "api-m31"),
        "web-6-5": ("api-m33", "api-m32", "api-m34"),
    }
)  # fmt: skip
# ---- end W2 ----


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
