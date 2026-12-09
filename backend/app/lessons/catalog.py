"""nm7 Courses: which lessons exist, with no database. The lessons themselves are frontend data
(frontend/src/content/courses/<course>/lessons/<id>.json, format in frontend/src/content/courses/README.md); the server
keeps only the ids of the live ones, to accept a "lesson done" only for a real lesson and to work out a course's
progress. tests/test_lessons.py checks this list against the lesson files, so adding a lesson file means adding its id
here (K2: chapters 4 to 10).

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
