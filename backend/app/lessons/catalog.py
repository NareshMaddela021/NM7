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
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

# course -> its planned lessons in order (all 64 for SQL: frontend content/courses/sql/course.json), and the live ones
PLANNED: dict[str, int] = {"sql": 64}
# ---- PR CM3: SQL course mode's order (64 lessons; frontend content/sqlcourse/order.json and course.json, which
# tests/test_lessons.py compares). Lesson ids are internal and never change, so progress, points and old links stay
# with their lesson; only the order and the chapter a lesson sits in moved (CASE basics, COALESCE and The order a query
# runs in to chapter 2, EXISTS and Row explosion to chapter 5, Grouping by date to chapter 7), and 3 lessons are new:
# sql-1-types (1.3 Data types), sql-5-views (5.9 Views) and sql-8-ddl (8.1 CREATE, ALTER and DROP TABLE). A lesson's
# chapter comes from SQL_CHAPTERS (chapter_id), never from the digits in its id.
SQL_CHAPTERS: dict[str, tuple[str, ...]] = {
    "sql-ch1": ("sql-1-1", "sql-1-2", "sql-1-types", "sql-1-3", "sql-1-4", "sql-1-5", "sql-1-6"),
    "sql-ch2": ("sql-2-1", "sql-2-2", "sql-2-5", "sql-2-6", "sql-2-3", "sql-2-4", "sql-1-7", "sql-7-5", "sql-1-8"),
    "sql-ch3": ("sql-3-1", "sql-3-2", "sql-3-3", "sql-3-4", "sql-3-5", "sql-3-6"),
    "sql-ch4": ("sql-4-1", "sql-4-2", "sql-4-3", "sql-4-4", "sql-4-5", "sql-4-7"),
    "sql-ch5": ("sql-5-1", "sql-5-2", "sql-3-7", "sql-5-3", "sql-4-6", "sql-5-5", "sql-5-6", "sql-5-4", "sql-5-views"),
    "sql-ch6": ("sql-6-1", "sql-6-2", "sql-6-3", "sql-6-4", "sql-6-5", "sql-6-6"),
    "sql-ch7": ("sql-7-1", "sql-4-8", "sql-7-2", "sql-7-3", "sql-7-4"),
    "sql-ch8": ("sql-8-ddl", "sql-8-1", "sql-8-3", "sql-8-2", "sql-8-4", "sql-8-5", "sql-8-6"),
    "sql-ch9": ("sql-9-1", "sql-9-2", "sql-9-3", "sql-9-4"),
    "sql-ch10": ("sql-10-1", "sql-10-2", "sql-10-3", "sql-10-4", "sql-10-5"),
}  # fmt: skip
LESSONS: dict[str, tuple[str, ...]] = {"sql": tuple(x for ids in SQL_CHAPTERS.values() for x in ids)}
# course -> {lesson: chapter id}, for the courses whose chapters are not the digits of the lesson id
CHAPTER_OF: dict[str, dict[str, str]] = {"sql": {x: ch for ch, ids in SQL_CHAPTERS.items() for x in ids}}


def chapter_id(lesson: str) -> str:
    """The chapter a lesson sits in: sql-1-7 -> sql-ch2 (SQL course mode order); any other course's lesson from its id,
    dsa-3-2 -> dsa-ch3."""
    course = lesson.split("-", 1)[0]
    return CHAPTER_OF.get(course, {}).get(lesson) or f"{course}-ch{lesson.rsplit('-', 2)[-2]}"


def chapter_number(lesson: str) -> int:
    """The chapter number a lesson sits in (sql-1-7 -> 2, aptitude-0-1 -> 0; 0 for an unknown id)."""
    try:
        return int(chapter_id(lesson).rsplit("ch", 1)[-1])
    except (IndexError, ValueError):
        return 0


# ---- end CM3 ----
# K2: the chapter quizzes, course -> {chapter id: quiz id} (frontend course.json chapter.quiz). The questions are
# frontend data (content/courses/<course>/quizzes/<id>.json, no answers); the answer key and explanations are here only
# (quiz_keys.json), so the browser never has them before the answers are sent. 4 of 5 right passes.
QUIZZES: dict[str, dict[str, str]] = {"sql": {f"sql-ch{n}": f"sql-q{n}" for n in range(1, 11)}}
QUIZ_QUESTIONS = 5
QUIZ_PASS = 4
# PR APT-L: the long-format Aptitude course's chapter quizzes are 15 questions (aptitude-q<20 + chapter>, chapters 1 to
# 22), passed with 12 right (80%, as 4 of 5); every other quiz, the old Aptitude ones (aptitude-q0 to q10) too, is 5.
LONG_QUIZZES = frozenset(f"aptitude-q{20 + n}" for n in range(1, 23))
LONG_QUIZ_QUESTIONS = 15
LONG_QUIZ_PASS = 12
MAX_QUIZ_QUESTIONS = LONG_QUIZ_QUESTIONS


def quiz_size(quiz: str) -> tuple[int, int]:
    """(questions, right answers that pass) of a chapter quiz."""
    return (LONG_QUIZ_QUESTIONS, LONG_QUIZ_PASS) if quiz in LONG_QUIZZES else (QUIZ_QUESTIONS, QUIZ_PASS)


@lru_cache(maxsize=1)
def _keys() -> dict[str, list[dict[str, Any]]]:
    return json.loads((Path(__file__).with_name("quiz_keys.json")).read_text(encoding="utf-8"))["quizzes"]


def quiz_course(quiz: str) -> str | None:
    """The course a quiz belongs to (None for an unknown id). A quiz the first certificate rule still names
    (CERT_QUIZZES: the 11 old 5-question Aptitude quizzes, now that each chapter has its 15-question quiz) is still
    marked, so an old link keeps working and a pass stays counted for that rule."""
    every = [*QUIZZES.items(), *CERT_QUIZZES.items()]
    return next((c for c, qs in every if quiz in qs.values()), None)


def quiz_key(quiz: str) -> list[dict[str, Any]]:
    """[{answer, why}] per question of a quiz ([] for an unknown one)."""
    return list(_keys().get(quiz) or [])


def mark_quiz(answers: list[int], key: list[dict[str, Any]], need: int = QUIZ_PASS) -> dict[str, Any]:
    """{results: [bool], right, total, passed}: QUIZ_PASS of QUIZ_QUESTIONS right passes (need: quiz_size's pass mark,
    12 of 15 for the long-format Aptitude quizzes)."""
    results = [k < len(answers) and answers[k] == q["answer"] for k, q in enumerate(key)]
    right = sum(results)
    return {"results": results, "right": right, "total": len(key), "passed": bool(key) and right >= need}


def _utc(v: datetime) -> datetime:
    return v if v.tzinfo else v.replace(tzinfo=UTC)


def certificate(course: str, done: dict[str, Any], passed: dict[str, Any],
                added: dict[str, datetime] | None = None) -> dict[str, Any]:  # fmt: skip
    """{earned, at, lessons, quizzes}: every planned lesson done and every chapter quiz passed (never while lessons are
    still to come). done: {lesson: done_at}, passed: {quiz: passed_at}; `at` is the latest of those times. added:
    {lesson: when it went live} for the ADDED_LATER lessons (router.added_times); a lesson with no stored time is
    asked of everyone."""
    ids = CERT_LESSONS.get(course) or LESSONS.get(course, ())
    planned = len(ids) if course in CERT_LESSONS else PLANNED.get(course)  # the Excel certificate's 49, Aptitude's 46
    quizzes = list((CERT_QUIZZES.get(course) or QUIZZES.get(course, {})).values())  # PR EXCEL-L, PR APT-L: old quizzes
    # PR L6-SQL: a lesson added to a finished course never takes a certificate away. A certificate whose every other
    # lesson and quiz was done before the new lesson went live (ADDED_LATER, its stored time) stays earned without it.
    late = {x: at for x, at in (added or {}).items() if x in ADDED_LATER and x in ids and x not in done}
    need = [x for x in ids if x not in late]
    times = [v for v in [*(done.get(x) for x in need), *(passed.get(q) for q in quizzes)] if isinstance(v, datetime)]
    start = min((_utc(v) for v in late.values()), default=None)
    before = start is not None and len(times) == len(need) + len(quizzes) and all(_utc(v) < start for v in times)
    every = all(x in done for x in need) and all(q in passed for q in quizzes) and (not late or before)
    earned = len(ids) == planned and every
    return {"earned": bool(earned), "at": max(times) if earned and times else None, "lessons": planned or 0,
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
    # PR CM3: the 3 new lessons
    "sql-1-types": ("sql-select-e3", "sql-select-e4", "sql-select-e13"),
    "sql-5-views": ("sql-ctes-e3", "sql-ctes-e10", "sql-ctes-e16"),
    "sql-8-ddl": ("sql-interview-m2", "sql-interview-m3", "sql-interview-m15"),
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
        "sql-8-3": ("sql-interview-e4", "sql-interview-m3", "sql-interview-h6"),  # PR L6-SQL: All types of keys
        "sql-8-4": ("sql-joins-e12", "sql-joins-e13", "sql-joins-e16"),
        "sql-8-5": ("sql-interview-m15", "sql-interview-m3", "sql-interview-m2"),
        "sql-8-6": ("sql-interview-m2", "sql-interview-m15", "sql-aggregates-h1"),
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
        "dsa-1-5": ("arrays-e5", "arrays-e16", "arrays-e18"),
        "dsa-2-1": ("arrays-e15", "arrays-e7", "arrays-e10"),
        "dsa-2-2": ("arrays-e1", "arrays-e12", "arrays-e3"),
        "dsa-2-3": ("arrays-e4", "arrays-e10", "arrays-m1"),
        "dsa-2-4": ("arrays-e9", "arrays-e10", "arrays-e20"),
        "dsa-2-6": ("arrays-m5", "arrays-e2", "arrays-e14"),
    }
)  # fmt: skip
# ---- end D1 ----

# ---- D2: DSA, visually, chapters 6 to 11 (35 more lessons: sorting, binary search, stack and queue, linked lists,
# recursion and backtracking, trees and BST). Same rules as D1.
LESSONS["dsa"] += (
    "dsa-6-1", "dsa-6-2", "dsa-6-3", "dsa-6-4", "dsa-6-5", "dsa-6-6",
    "dsa-7-1", "dsa-7-2", "dsa-7-3", "dsa-7-4", "dsa-7-5",
    "dsa-8-1", "dsa-8-2", "dsa-8-3", "dsa-8-4", "dsa-8-5", "dsa-8-6",
    "dsa-9-1", "dsa-9-2", "dsa-9-3", "dsa-9-4", "dsa-9-5",
    "dsa-10-1", "dsa-10-2", "dsa-10-3", "dsa-10-4", "dsa-10-5", "dsa-10-6",
    "dsa-11-1", "dsa-11-2", "dsa-11-3", "dsa-11-4", "dsa-11-5", "dsa-11-6", "dsa-11-7",
)  # fmt: skip
PRACTICE.update(
    {
        "dsa-8-1": ("stack-queue-e5", "stack-queue-e4", "stack-queue-e13"),
        "dsa-8-2": ("stack-queue-e2", "stack-queue-e9", "stack-queue-e8"),
        "dsa-8-3": ("stack-queue-m1", "stack-queue-e15", "stack-queue-m2"),
        "dsa-8-4": ("stack-queue-e6", "stack-queue-e7", "stack-queue-e19"),
        "dsa-8-5": ("stack-queue-e11", "stack-queue-e18", "stack-queue-m4"),
        "dsa-8-6": ("sliding-window-m10", "sliding-window-m14", "sliding-window-m17"),
        "dsa-9-1": ("linked-list-e1", "linked-list-e2", "linked-list-e6"),
        "dsa-9-2": ("linked-list-e3", "linked-list-e4", "linked-list-e5"),
        "dsa-9-3": ("linked-list-e15", "linked-list-m1", "linked-list-e17"),
        "dsa-9-4": ("linked-list-m10", "linked-list-e7", "linked-list-e19"),
        "dsa-9-5": ("linked-list-h2", "linked-list-h3", "linked-list-e9"),
        "dsa-10-4": ("recursion-backtracking-m2", "recursion-backtracking-m3", "recursion-backtracking-e10"),
        "dsa-10-5": ("recursion-backtracking-m4", "recursion-backtracking-m5", "recursion-backtracking-m19"),
        "dsa-10-6": ("recursion-backtracking-m11", "recursion-backtracking-h1", "recursion-backtracking-m10"),
        "dsa-11-1": ("trees-e1", "trees-e3", "trees-e4"),
        "dsa-11-2": ("trees-e9", "trees-e10", "trees-e11"),
        "dsa-11-3": ("trees-m1", "trees-m4", "trees-m5"),
        "dsa-11-4": ("trees-e2", "trees-m7", "trees-e8"),
        "dsa-11-5": ("binary-search-trees-e1", "binary-search-trees-e3", "binary-search-trees-e14"),
        "dsa-11-6": ("binary-search-trees-m1", "binary-search-trees-m13", "binary-search-trees-e16"),
        "dsa-11-7": ("binary-search-trees-e13", "binary-search-trees-m11", "binary-search-trees-m9"),
    }
)  # fmt: skip
# ---- end D2 ----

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
# ---- E2: Excel chapters 5 to 8 (dates, lookups, conditions, cleaning); Practise items are Medium tasks.
LESSONS["excel"] += (
    "excel-5-1",
    "excel-5-2",
    "excel-5-3",
    "excel-6-1",
    "excel-6-2",
    "excel-6-3",
    "excel-6-4",
    "excel-6-5",
    "excel-7-1",
    "excel-7-2",
    "excel-7-3",
    "excel-7-4",
    "excel-8-1",
    "excel-8-2",
    "excel-8-3",
    "excel-8-4",
)  # fmt: skip
PRACTICE.update(
    {
        "excel-5-1": ("excel-m1", "excel-m2", "excel-m3"),
        "excel-5-2": ("excel-m4", "excel-m5", "excel-m6"),
        "excel-5-3": ("excel-m7", "excel-m8", "excel-m9"),
        "excel-6-1": ("excel-m10", "excel-m11", "excel-m12"),
        "excel-6-2": ("excel-m13", "excel-m14", "excel-m15"),
        "excel-6-3": ("excel-m16", "excel-m17", "excel-m18"),
        "excel-6-4": ("excel-m19", "excel-m20", "excel-m21"),
        "excel-6-5": ("excel-m22", "excel-m23", "excel-m24"),
        "excel-7-1": ("excel-m25", "excel-m26", "excel-m27"),
        "excel-7-2": ("excel-m28", "excel-m29", "excel-m30"),
        "excel-7-3": ("excel-m31", "excel-m32", "excel-m33"),
        "excel-7-4": ("excel-m34", "excel-m35", "excel-m36"),
        "excel-8-1": ("excel-m37", "excel-m38", "excel-m39"),
        "excel-8-2": ("excel-m40", "excel-m41", "excel-m42"),
        "excel-8-3": ("excel-m43", "excel-m44", "excel-m45"),
        "excel-8-4": ("excel-m46", "excel-m47", "excel-m48"),
    }
)  # fmt: skip
# ---- end E2 ----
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
# PR EXCEL-L: the Excel course moved into course mode (excelcourse_keys.json below: 18 chapters, 71 planned lessons, the
# 49 above live). Its certificate stays what it was, every one of these 49 lessons and the 11 chapter quizzes, so a
# certificate earned before (or the old way, until the course has an exam) is never taken away by the new lessons.
CERT_LESSONS: dict[str, tuple[str, ...]] = {"excel": LESSONS["excel"]}
CERT_QUIZZES: dict[str, dict[str, str]] = {"excel": dict(QUIZZES["excel"])}  # the 11 old quizzes (PR APT-L too)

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

# ---- W3: How the web works and APIs, chapters 7 to 9 (14 lessons: speed, security, real apps and interviews), its Hard
# API practice tasks (app/practice_api/tasks/hard.json), the 10 chapter quizzes (answer keys in quiz_keys.json, like
# SQL's and DSA's) and so the certificate. W2 adds chapters 4 to 6; the certificate needs all 44 planned lessons live,
# so it can be earned only once W1, W2 and W3 are all in.
LESSONS["web"] = LESSONS["web"] + (
    "web-7-1", "web-7-2", "web-7-3", "web-7-4",
    "web-8-1", "web-8-2", "web-8-3", "web-8-4", "web-8-5",
    "web-9-1", "web-9-2", "web-9-3", "web-9-4", "web-9-5",
)  # fmt: skip
# course order (chapter, lesson) whichever of W2 and W3 adds its lessons first: Today's lesson walks it in this order
LESSONS["web"] = tuple(sorted(dict.fromkeys(LESSONS["web"]), key=lambda x: tuple(int(n) for n in x.split("-")[1:])))
PRACTICE.update(
    {
        "web-7-1": ("api-h1", "api-h3", "api-h29"),
        "web-7-2": ("api-h4", "api-h2", "api-e16"),
        "web-7-3": ("api-h5", "api-h10", "api-h8"),
        "web-7-4": ("api-h9", "api-h6", "api-h31"),
        "web-8-1": ("api-h11", "api-h15", "api-h13"),
        "web-8-2": ("api-h16", "api-h20", "api-h14"),
        "web-8-3": ("api-h17", "api-h22", "api-e20"),
        "web-8-4": ("api-h18", "api-h19", "api-h30"),
        "web-8-5": ("api-h33", "api-h7", "api-h25"),
        "web-9-1": ("api-h26", "api-h32", "api-e13"),
        "web-9-2": ("api-h24", "api-e9", "api-e8"),
        "web-9-3": ("api-h12", "api-h28", "api-e4"),
        "web-9-4": ("api-h27", "api-h30", "api-h21"),
        "web-9-5": ("api-h23", "api-h24", "api-h21"),
    }
)  # fmt: skip
QUIZZES["web"] = {f"web-ch{n}": f"web-q{n}" for n in range(0, 10)}
# ---- end W3 ----

# ---- A1: Aptitude, visually (46 planned lessons, chapters count from 0: ids aptitude-<chapter>-<n>). A1 has chapters
# 0 to 3 (19 lessons) and the reference lesson aptitude-4-1; A2 adds chapters 4 to 7 (not 4-1), A3 8 to 10, the
# quizzes and the certificate, each in its own block below in course order. Practise questions are Placement aptitude
# questions (frontend content/aptitude/questions, or the course-only sets in content/aptitude/extra), and a lesson is
# done only once one is answered right (router.finish reads aptitude_answers for this course).
PLANNED["aptitude"] = 46
PRACTICE_STORE = {"aptitude": "aptitude"}  # course -> where its practice solves are kept (default: coding_progress)
LESSONS["aptitude"] = (
    "aptitude-0-1", "aptitude-0-2", "aptitude-0-3", "aptitude-0-4", "aptitude-0-5",
    "aptitude-1-1", "aptitude-1-2", "aptitude-1-3", "aptitude-1-4", "aptitude-2-1",
    "aptitude-2-2", "aptitude-2-3", "aptitude-2-4", "aptitude-2-5", "aptitude-3-1",
    "aptitude-3-2", "aptitude-3-3", "aptitude-3-4", "aptitude-3-5", "aptitude-4-1",
)  # fmt: skip
PRACTICE.update(
    {
        "aptitude-0-1": ("apt-number-basics-e1", "apt-number-basics-e2", "apt-number-basics-m1"),
        "aptitude-0-2": ("apt-number-basics-e3", "apt-number-basics-e4", "apt-number-basics-m2"),
        "aptitude-0-3": ("apt-percentages-e1", "apt-percentages-e3", "apt-percentages-e15"),
        "aptitude-0-4": ("apt-number-basics-e5", "apt-number-basics-e6", "apt-number-basics-m3"),
        "aptitude-0-5": ("apt-number-basics-e7", "apt-number-basics-e8", "apt-number-basics-m4"),
        "aptitude-1-1": ("apt-number-system-e1", "apt-number-system-e2", "apt-number-system-m1"),
        "aptitude-1-2": ("apt-number-system-e3", "apt-number-system-e4", "apt-number-system-m2"),
        "aptitude-1-3": ("apt-number-system-e5", "apt-number-system-e6", "apt-number-system-m3"),
        "aptitude-1-4": ("apt-number-system-e7", "apt-number-system-e8", "apt-number-system-m4"),
        "aptitude-2-1": ("apt-percentages-e2", "apt-percentages-e13", "apt-percentages-e33"),
        "aptitude-2-2": ("apt-percentages-e5", "apt-percentages-e6", "apt-percentages-e8"),
        "aptitude-2-3": ("apt-percentages-e30", "apt-percentages-e28", "apt-percentages-m3"),
        "aptitude-2-4": ("apt-profit-loss-e1", "apt-profit-loss-e2", "apt-profit-loss-e13"),
        "aptitude-2-5": ("apt-profit-loss-e6", "apt-profit-loss-e7", "apt-profit-loss-e8"),
        "aptitude-3-1": ("apt-ratio-proportion-e18", "apt-ratio-proportion-e24", "apt-ratio-proportion-e6"),
        "aptitude-3-2": ("apt-ratio-proportion-e1", "apt-ratio-proportion-e12", "apt-ratio-proportion-e19"),
        "aptitude-3-3": ("apt-averages-ages-e1", "apt-averages-ages-e4", "apt-averages-ages-e5"),
        "aptitude-3-4": ("apt-averages-ages-e11", "apt-averages-ages-e13", "apt-averages-ages-e15"),
        "aptitude-3-5": ("apt-ratio-proportion-m9", "apt-ratio-proportion-e15", "apt-ratio-proportion-e36"),
        "aptitude-4-1": ("apt-time-work-e1", "apt-time-work-e11", "apt-time-work-e7"),
    }
)  # fmt: skip
# ---- end A1 ----

# ---- A2: Aptitude, visually, chapters 4 to 7 (15 lessons; aptitude-4-1 is in A1). Appended after A1's ids
# (chapters 0 to 3, then 4-1), so LESSONS["aptitude"] stays in course order. ----
LESSONS["aptitude"] = LESSONS["aptitude"] + (
    "aptitude-4-2",
    "aptitude-4-3",
    "aptitude-4-4",
    "aptitude-5-1",
    "aptitude-5-2",
    "aptitude-5-3",
    "aptitude-5-4",
    "aptitude-5-5",
    "aptitude-6-1",
    "aptitude-6-2",
    "aptitude-6-3",
    "aptitude-7-1",
    "aptitude-7-2",
    "aptitude-7-3",
    "aptitude-7-4",
)  # fmt: skip
PRACTICE.update(
    {
        "aptitude-4-2": ("apt-time-work-m1", "apt-time-work-m31", "apt-time-work-m37"),
        "aptitude-4-3": ("apt-time-work-e5", "apt-time-work-e38", "apt-time-work-m7"),
        "aptitude-4-4": ("apt-time-work-e8", "apt-time-work-e37", "apt-time-work-m5"),
        "aptitude-5-1": ("apt-time-speed-distance-e1", "apt-time-speed-distance-e2", "apt-time-speed-distance-e10"),
        "aptitude-5-2": ("apt-time-speed-distance-e6", "apt-time-speed-distance-e32", "apt-time-speed-distance-m8"),
        "aptitude-5-3": ("apt-time-speed-distance-e8", "apt-time-speed-distance-e15", "apt-time-speed-distance-e34"),
        "aptitude-5-4": ("apt-time-speed-distance-e4", "apt-time-speed-distance-e5", "apt-time-speed-distance-e24"),
        "aptitude-5-5": ("apt-time-speed-distance-e7", "apt-time-speed-distance-e12", "apt-time-speed-distance-e16"),
        "aptitude-6-1": ("apt-interest-e1", "apt-interest-e3", "apt-interest-e5"),
        "aptitude-6-2": ("apt-interest-e10", "apt-interest-e11", "apt-interest-e30"),
        "aptitude-6-3": ("apt-interest-e12", "apt-interest-m18", "apt-interest-m36"),
        "aptitude-7-1": ("apt-pnc-probability-e14", "apt-pnc-probability-e15", "apt-pnc-probability-e16"),
        "aptitude-7-2": ("apt-pnc-probability-e1", "apt-pnc-probability-e13", "apt-pnc-probability-e26"),
        "aptitude-7-3": ("apt-pnc-probability-e2", "apt-pnc-probability-e11", "apt-pnc-probability-e20"),
        "aptitude-7-4": ("apt-pnc-probability-e5", "apt-pnc-probability-e6", "apt-pnc-probability-e22"),
    }
)  # fmt: skip
# ---- end A2 ----

# ---- A3: Aptitude, visually, chapters 8 to 10 (11 lessons: logical reasoning, data interpretation, test strategy), the
# 11 chapter quizzes (answer keys in quiz_keys.json, like SQL's and DSA's) and so the certificate. A2's block (chapters
# 4 to 7) sits after A1's above, and this one after A2's. The certificate needs all 46 planned
# lessons live, so it can be earned only once A1, A2 and A3 are all in.
LESSONS["aptitude"] = LESSONS["aptitude"] + (
    "aptitude-8-1", "aptitude-8-2", "aptitude-8-3", "aptitude-8-4", "aptitude-8-5", "aptitude-8-6",
    "aptitude-9-1", "aptitude-9-2", "aptitude-9-3",
    "aptitude-10-1", "aptitude-10-2",
)  # fmt: skip
# course order (chapter, lesson) whichever draft adds its lessons first: Today's lesson walks it in this order
LESSONS["aptitude"] = tuple(
    sorted(dict.fromkeys(LESSONS["aptitude"]), key=lambda x: tuple(int(n) for n in x.split("-")[1:]))
)
PRACTICE.update(
    {
        "aptitude-8-1": ("apt-series-e1", "apt-series-e16", "apt-series-e10"),
        "aptitude-8-2": ("apt-coding-decoding-e1", "apt-coding-decoding-e13", "apt-coding-decoding-e7"),
        "aptitude-8-3": ("apt-blood-relations-e1", "apt-blood-relations-e19", "apt-blood-relations-e22"),
        "aptitude-8-4": ("apt-directions-e1", "apt-directions-e4", "apt-directions-e13"),
        "aptitude-8-5": ("apt-seating-e1", "apt-seating-e22", "apt-seating-e10"),
        "aptitude-8-6": ("apt-syllogisms-e4", "apt-syllogisms-e13", "apt-syllogisms-e1"),
        "aptitude-9-1": ("apt-di-tables-e1", "apt-di-tables-e7", "apt-di-tables-e31"),
        "aptitude-9-2": ("apt-di-charts-e1", "apt-di-charts-e19", "apt-di-charts-e3"),
        "aptitude-9-3": ("apt-di-charts-e7", "apt-di-charts-e10", "apt-di-charts-e31"),
        "aptitude-10-1": ("apt-test-strategy-e1", "apt-test-strategy-e2", "apt-test-strategy-e3"),
        "aptitude-10-2": ("apt-test-strategy-e4", "apt-test-strategy-e5", "apt-test-strategy-m1"),
    }
)  # fmt: skip
QUIZZES["aptitude"] = {f"aptitude-ch{n}": f"aptitude-q{n}" for n in range(11)}
# ---- end A3 ----
# PR APT-L: Aptitude, visually moved into course mode as the long-format Aptitude course (aptitudecourse_keys.json
# below: 22 chapters, 120 planned lessons; the 46 lessons above keep their ids and are live in their new places, a
# lesson's chapter now comes from CHAPTER_OF, never from the digits of its id). Its certificate stays what it was:
# every one of these 46 lessons and the 11 chapter quizzes aptitude-q0 to aptitude-q10 (each is now the interim quiz of
# the new chapter that holds its lessons), so a certificate earned before is never taken away and the old way to earn
# it still works until the whole course is written and has its course exam.
CERT_LESSONS["aptitude"] = LESSONS["aptitude"]
CERT_QUIZZES["aptitude"] = dict(QUIZZES["aptitude"])
# Aptitude quizzes and exam: every chapter now has its 15-question quiz (aptitude-q21 to aptitude-q42, QUIZZES from
# aptitudecourse_keys.json below), which completes the chapter for the exam lock. The 11 old quizzes stay in
# CERT_QUIZZES only: still marked (quiz_course), their passes and points kept. The course has its exam bank
# (content/courses/aptitude/exam.json), so the certificate is now earned by the exam (exams.merge_certificate).


# ---- I1: AI basics for everyone, chapters 1 to 4 (the plan's Chapter 0 to 3; I2 adds 5 to 8, the quizzes and the
# certificate). Its Practise items are Placement aptitude AI literacy questions (frontend
# content/aptitude/questions/ai-literacy.json), and a lesson is done only once one is answered right (router.finish
# reads aptitude_answers for the courses PRACTICE_STORE marks "aptitude"). Every scene and Try it answer is lesson
# data: no model is ever called for a student.
PRACTICE_STORE["ai"] = "aptitude"
PLANNED["ai"] = 34
LESSONS["ai"] = (
    "ai-1-1", "ai-1-2", "ai-1-3", "ai-1-4",
    "ai-2-1", "ai-2-2", "ai-2-3", "ai-2-4", "ai-2-5",
    "ai-3-1", "ai-3-2", "ai-3-3", "ai-3-4", "ai-3-5",
    "ai-4-1", "ai-4-2", "ai-4-3", "ai-4-4",
)  # fmt: skip
PRACTICE.update(
    {
        "ai-1-1": ("apt-ai-literacy-e10", "apt-ai-literacy-h6", "apt-ai-literacy-e9"),
        "ai-1-2": ("apt-ai-literacy-e11", "apt-ai-literacy-e14", "apt-ai-literacy-e13"),
        "ai-1-3": ("apt-ai-literacy-m15", "apt-ai-literacy-e15", "apt-ai-literacy-e4"),
        "ai-1-4": ("apt-ai-literacy-e10", "apt-ai-literacy-e11", "apt-ai-literacy-e1"),
        "ai-2-1": ("apt-ai-literacy-e1", "apt-ai-literacy-m15", "apt-ai-literacy-e10"),
        "ai-2-2": ("apt-ai-literacy-e2", "apt-ai-literacy-m1", "apt-ai-literacy-e1"),
        "ai-2-3": ("apt-ai-literacy-h6", "apt-ai-literacy-e10", "apt-ai-literacy-m7"),
        "ai-2-4": ("apt-ai-literacy-m14", "apt-ai-literacy-m3", "apt-ai-literacy-e1"),
        "ai-2-5": ("apt-ai-literacy-m1", "apt-ai-literacy-m2", "apt-ai-literacy-m8"),
        "ai-3-1": ("apt-ai-literacy-e6", "apt-ai-literacy-e16", "apt-ai-literacy-m8"),
        "ai-3-2": ("apt-ai-literacy-e7", "apt-ai-literacy-e6", "apt-ai-literacy-m7"),
        "ai-3-3": ("apt-ai-literacy-m8", "apt-ai-literacy-e6", "apt-ai-literacy-e16"),
        "ai-3-4": ("apt-ai-literacy-m13", "apt-ai-literacy-e16", "apt-ai-literacy-e6"),
        "ai-3-5": ("apt-ai-literacy-e16", "apt-ai-literacy-m2", "apt-ai-literacy-m13"),
        "ai-4-1": ("apt-ai-literacy-e3", "apt-ai-literacy-h3", "apt-ai-literacy-e4"),
        "ai-4-2": ("apt-ai-literacy-e4", "apt-ai-literacy-m15", "apt-ai-literacy-m16"),
        "ai-4-3": ("apt-ai-literacy-e5", "apt-ai-literacy-m5", "apt-ai-literacy-m4"),
        "ai-4-4": ("apt-ai-literacy-h4", "apt-ai-literacy-e15", "apt-ai-literacy-m12"),
    }
)  # fmt: skip
# ---- end I1 ----

# ---- I2: AI basics for everyone, chapters 5 to 8 (the plan's Chapter 4 to 7: AI at work, safety and ethics, beyond
# chat, interview questions on AI; 16 more lessons, 34 in all), the 8 chapter quizzes (keys in quiz_keys.json, like
# SQL) and so the certificate (every lesson and quiz, catalog.certificate). Same rules as I1: Practise items are AI
# literacy questions checked in aptitude_answers, and every answer is pre-written data.
LESSONS["ai"] += (
    "ai-5-1", "ai-5-2", "ai-5-3", "ai-5-4", "ai-5-5",
    "ai-6-1", "ai-6-2", "ai-6-3", "ai-6-4",
    "ai-7-1", "ai-7-2", "ai-7-3", "ai-7-4",
    "ai-8-1", "ai-8-2", "ai-8-3",
)  # fmt: skip
PRACTICE.update(
    {
        "ai-5-1": ("apt-ai-literacy-e15", "apt-ai-literacy-e16", "apt-ai-literacy-e6"),
        "ai-5-2": ("apt-ai-literacy-m15", "apt-ai-literacy-e4", "apt-ai-literacy-m13"),
        "ai-5-3": ("apt-ai-literacy-h7", "apt-ai-literacy-e15", "apt-ai-literacy-m13"),
        "ai-5-4": ("apt-ai-literacy-e15", "apt-ai-literacy-e4", "apt-ai-literacy-e6"),
        "ai-5-5": ("apt-ai-literacy-e16", "apt-ai-literacy-e6", "apt-ai-literacy-m8"),
        "ai-6-1": ("apt-ai-literacy-e8", "apt-ai-literacy-m11", "apt-ai-literacy-e15"),
        "ai-6-2": ("apt-ai-literacy-e9", "apt-ai-literacy-m10", "apt-ai-literacy-h4"),
        "ai-6-3": ("apt-ai-literacy-e12", "apt-ai-literacy-m9", "apt-ai-literacy-m16"),
        "ai-6-4": ("apt-ai-literacy-e8", "apt-ai-literacy-e15", "apt-ai-literacy-m11"),
        "ai-7-1": ("apt-ai-literacy-e11", "apt-ai-literacy-e13", "apt-ai-literacy-e10"),
        "ai-7-2": ("apt-ai-literacy-e14", "apt-ai-literacy-m12", "apt-ai-literacy-h7"),
        "ai-7-3": ("apt-ai-literacy-m4", "apt-ai-literacy-m5", "apt-ai-literacy-m6"),
        "ai-7-4": ("apt-ai-literacy-m8", "apt-ai-literacy-m3", "apt-ai-literacy-h8"),
        "ai-8-1": ("apt-ai-literacy-e1", "apt-ai-literacy-e2", "apt-ai-literacy-h6"),
        "ai-8-2": ("apt-ai-literacy-e15", "apt-ai-literacy-e16", "apt-ai-literacy-h8"),
        "ai-8-3": ("apt-ai-literacy-e3", "apt-ai-literacy-h1", "apt-ai-literacy-h4"),
    }
)  # fmt: skip
QUIZZES["ai"] = {f"ai-ch{n}": f"ai-q{n}" for n in range(1, 9)}
# ---- end I2 ----

# ---- G1: Git and GitHub basics, chapters 1 to 4 (13 of its 32 lessons; G2 adds 5 to 7, G3 8 to 10 and the
# certificate). Its Practise items are Git practice tasks in the safe practice terminal (frontend content/git/tasks,
# judged in the browser on the simulated Git), and a lesson is done only once one is solved (router.solved_practice
# reads git_tasks for this course, app/lessons/gittasks.py). G2 and G3: add a block after this one,
# LESSONS["git"] += (...), PRACTICE.update({...}), then repeat the sort below. Chapter quizzes: QUIZZES["git"] (chapter
# id -> quiz id) once a chapter's quiz file and key exist; a chapter with "quiz": null in course.json shows Coming soon.
PLANNED["git"] = 32
LESSONS["git"] = (
    "git-1-1",
    "git-1-2",
    "git-1-3",
    "git-2-1",
    "git-2-2",
    "git-2-3",
    "git-2-4",
    "git-3-1",
    "git-3-2",
    "git-3-3",
    "git-4-1",
    "git-4-2",
    "git-4-3",
)  # fmt: skip
PRACTICE.update(
    {
        "git-1-1": ("git-e1", "git-e2", "git-e3"),
        "git-1-2": ("git-e4", "git-e5", "git-e1"),
        "git-1-3": ("git-e4", "git-e5", "git-e3"),
        "git-2-1": ("git-e6", "git-e4", "git-e5"),
        "git-2-2": ("git-e7", "git-e8", "git-e6"),
        "git-2-3": ("git-e9", "git-e10", "git-e11"),
        "git-2-4": ("git-e12", "git-e11", "git-e9"),
        "git-3-1": ("git-e13", "git-e12", "git-e10"),
        "git-3-2": ("git-e14", "git-e15", "git-e13"),
        "git-3-3": ("git-e16", "git-e17", "git-e18"),
        "git-4-1": ("git-e19", "git-e20", "git-e18"),
        "git-4-2": ("git-e21", "git-e22", "git-e20"),
        "git-4-3": ("git-e23", "git-e24", "git-e25"),
    }
)  # fmt: skip
LESSONS["git"] = tuple(sorted(dict.fromkeys(LESSONS["git"]), key=lambda x: tuple(int(n) for n in x.split("-")[1:])))
QUIZZES["git"] = {f"git-ch{n}": f"git-q{n}" for n in range(1, 5)}
# ---- end G1 ----

# ---- G2: Git and GitHub basics, chapters 5 to 7 (merge conflicts, GitHub basics, working with others: 10 lessons),
# the Medium practice tasks (git-m1 to git-m21) and the quizzes of chapters 5 to 7. QUIZZES["git"] is merged so the
# G1 and G3 quizzes can sit beside these whichever lands first.
LESSONS["git"] += ("git-5-1", "git-5-2", "git-5-3", "git-6-1", "git-6-2", "git-6-3", "git-6-4")  # fmt: skip
LESSONS["git"] += ("git-7-1", "git-7-2", "git-7-3")  # fmt: skip
PRACTICE.update(
    {
        "git-5-1": ("git-m1", "git-m2", "git-m3"),
        "git-5-2": ("git-m4", "git-m5", "git-m1"),
        "git-5-3": ("git-m6", "git-m7", "git-m5"),
        "git-6-1": ("git-m8", "git-m9", "git-m7"),
        "git-6-2": ("git-m10", "git-m11", "git-m8"),
        "git-6-3": ("git-m12", "git-m13", "git-m11"),
        "git-6-4": ("git-m14", "git-m15", "git-m12"),
        "git-7-1": ("git-m16", "git-m17", "git-m15"),
        "git-7-2": ("git-m18", "git-m19", "git-m17"),
        "git-7-3": ("git-m20", "git-m21", "git-m19"),
    }
)  # fmt: skip
QUIZZES["git"] = {**QUIZZES.get("git", {}), **{f"git-ch{n}": f"git-q{n}" for n in range(5, 8)}}
LESSONS["git"] = tuple(sorted(dict.fromkeys(LESSONS["git"]), key=lambda x: tuple(int(n) for n in x.split("-")[1:])))
# ---- end G2 ----

# ---- G3: Git and GitHub basics, chapters 8 to 10 (good habits, show your work, interview questions: 9 lessons), the 10
# chapter quizzes (keys in quiz_keys.json, like SQL) and so the certificate (every lesson and quiz, catalog.certificate;
# earned only once all 32 lessons are live, after G1 and G2). Practise items are Git practice tasks, like G1 (the Hard
# tasks are frontend content/git/tasks/hard.json). G2's block (chapters 5 to 7) goes between G1's and this one.
LESSONS["git"] += (
    "git-8-1", "git-8-2", "git-8-3", "git-9-1", "git-9-2", "git-9-3", "git-10-1", "git-10-2", "git-10-3",
)  # fmt: skip
PRACTICE.update(
    {
        "git-8-1": ("git-h7", "git-h8", "git-h1"),
        "git-8-2": ("git-h9", "git-h10", "git-h11"),
        "git-8-3": ("git-h12", "git-h9", "git-h7"),
        "git-9-1": ("git-h13", "git-h14", "git-h12"),
        "git-9-2": ("git-h15", "git-h14", "git-h13"),
        "git-9-3": ("git-h16", "git-h15", "git-h12"),
        "git-10-1": ("git-h17", "git-h4", "git-h7"),
        "git-10-2": ("git-h18", "git-h19", "git-h1"),
        "git-10-3": ("git-h20", "git-h6", "git-h19"),
    }
)  # fmt: skip
LESSONS["git"] = tuple(sorted(dict.fromkeys(LESSONS["git"]), key=lambda x: tuple(int(n) for n in x.split("-")[1:])))
QUIZZES["git"] = {f"git-ch{n}": f"git-q{n}" for n in range(1, 11)}
# ---- end G3 ----


# ---- PR L6-SQL: SQL chapter 8 got a new lesson 8.3, All types of keys, so Foreign keys, Upserts and Transactions
# moved one place on (8.3 -> 8.4, 8.4 -> 8.5, 8.5 -> 8.6) and SQL has 61 lessons. Progress is kept by keeping the id
# every record was saved under (its "stored" id) and translating at the edges: the API, the pages and every count use
# the lesson ids of today (course.json), and the database keeps the ids it always had (nothing is rewritten). A moved
# lesson is stored under its old id, so its finished record, steps, notes, admin words and 5 points (the ledger item)
# move with it; the new lesson is stored under an id no lesson ever had, so it starts empty and old records can never
# land on it. Keep in step with the frontend's lib/lessons/renumber.js (tests/test_lesson_renumber.py checks).
STORED: dict[str, str] = {"sql-8-3": "sql-8-keys", "sql-8-4": "sql-8-3", "sql-8-5": "sql-8-4", "sql-8-6": "sql-8-5"}
PUBLIC: dict[str, str] = {v: k for k, v in STORED.items()}
# A lesson added to a course after its certificate could be earned -> the settings doc that stores when it went live
# (router.mark_added fills it at the first server start with the lesson, never overwrites it): certificate() does not
# ask the lesson of a certificate whose other lessons and quizzes were all done before then.
ADDED_LATER: dict[str, str] = {"sql-8-3": "sql_lesson_8_3_live_at"}


def stored_id(lesson: str) -> str:
    """The id a lesson's records are saved under (its id of today for every lesson that never moved)."""
    return STORED.get(lesson, lesson)


def public_id(stored: str) -> str:
    """The lesson id of today for a record's saved id."""
    return PUBLIC.get(stored, stored)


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


# ---- D3: DSA, visually, chapters 12 to 16 (23 lessons: heaps, graphs, greedy, dynamic programming, bits and tries),
# the 16 chapter quizzes (answer keys in quiz_keys.json, like SQL's) and so the certificate. D2 adds chapters 6 to 11;
# the certificate needs all 83 planned lessons live, so it can be earned only once both are in.
LESSONS["dsa"] = LESSONS["dsa"] + (
    "dsa-12-1", "dsa-12-2", "dsa-12-3",
    "dsa-13-1", "dsa-13-2", "dsa-13-3", "dsa-13-4", "dsa-13-5", "dsa-13-6", "dsa-13-7",
    "dsa-14-1", "dsa-14-2", "dsa-14-3",
    "dsa-15-1", "dsa-15-2", "dsa-15-3", "dsa-15-4", "dsa-15-5", "dsa-15-6", "dsa-15-7",
    "dsa-16-1", "dsa-16-2", "dsa-16-3",
)  # fmt: skip
# course order (chapter, lesson) whichever of D2 and D3 adds its lessons first: Today's lesson walks it in this order
LESSONS["dsa"] = tuple(sorted(dict.fromkeys(LESSONS["dsa"]), key=lambda x: tuple(int(n) for n in x.split("-")[1:])))
PRACTICE.update(
    {
        "dsa-12-1": ("heaps-priority-queue-e2", "heaps-priority-queue-e8", "heaps-priority-queue-e10"),
        "dsa-12-2": ("heaps-priority-queue-e2", "heaps-priority-queue-e4", "heaps-priority-queue-e16"),
        "dsa-12-3": ("heaps-priority-queue-e1", "heaps-priority-queue-e6", "heaps-priority-queue-e14"),
        "dsa-13-1": ("graphs-bfs-dfs-e3", "graphs-bfs-dfs-e4", "graphs-bfs-dfs-e10"),
        "dsa-13-2": ("graphs-bfs-dfs-e13", "graphs-bfs-dfs-e11", "graphs-bfs-dfs-e14"),
        "dsa-13-3": ("graphs-bfs-dfs-e12", "graphs-bfs-dfs-e1", "graphs-bfs-dfs-e20"),
        "dsa-13-4": ("graphs-bfs-dfs-e6", "graphs-bfs-dfs-e7", "graphs-bfs-dfs-e8"),
        "dsa-13-5": ("graphs-bfs-dfs-m4", "graphs-bfs-dfs-m5", "graphs-bfs-dfs-m6"),
        "dsa-13-6": tuple(f"shortest-paths-advanced-graphs-{x}" for x in ("m1", "e16", "e17")),
        "dsa-13-7": tuple(f"shortest-paths-advanced-graphs-{x}" for x in ("e12", "e9", "e3")),
        "dsa-14-1": ("greedy-m1", "greedy-e3", "greedy-e20"),
        "dsa-14-2": ("greedy-e1", "greedy-e9", "greedy-e2"),
        "dsa-14-3": ("greedy-m4", "greedy-e4", "greedy-m10"),
        "dsa-15-1": ("dynamic-programming-1d-e4", "dynamic-programming-1d-e6", "dynamic-programming-1d-e19"),
        "dsa-15-2": ("dynamic-programming-1d-e1", "dynamic-programming-1d-e2", "dynamic-programming-1d-e3"),
        "dsa-15-3": ("dynamic-programming-1d-e5", "dynamic-programming-1d-e7", "dynamic-programming-1d-m2"),
        "dsa-15-4": ("dynamic-programming-1d-e10", "dynamic-programming-1d-e9", "dynamic-programming-1d-e8"),
        "dsa-15-5": ("dynamic-programming-1d-e17", "dynamic-programming-1d-m8", "dynamic-programming-1d-m12"),
        "dsa-15-6": ("dp-2d-bits-tries-e2", "dp-2d-bits-tries-e1", "dp-2d-bits-tries-e17"),
        "dsa-15-7": ("dp-2d-bits-tries-e3", "dp-2d-bits-tries-m1", "dp-2d-bits-tries-m5"),
        "dsa-16-1": ("dp-2d-bits-tries-e7", "dp-2d-bits-tries-e6", "dp-2d-bits-tries-e18"),
        "dsa-16-2": ("dp-2d-bits-tries-m9", "dp-2d-bits-tries-m10", "dp-2d-bits-tries-e10"),
        "dsa-16-3": ("dp-2d-bits-tries-e11", "dp-2d-bits-tries-e12", "dp-2d-bits-tries-e14"),
    }
)  # fmt: skip
# ---- end D3 ----

# ---- PLAN DSA-BEGINNER (DSA-0): the DSA course in course mode, a beginner course of 20 chapters and 109 lessons
# (Start here, then chapter 1 Coding basics in Python ... chapter 20 placement prep). The order, the live lessons and
# the chapter quizzes come from dsacourse_keys.json (written by scripts/dsacourse_keys.py from the frontend's
# content/dsacourse/order.json and course.json; tests/test_dsacourse.py keeps it in step). Lesson ids never change:
# the 82 lessons kept from before keep their ids (dsa-2-2 is now 3.3), new lessons are dsa-b<chapter>-<k>; a lesson's
# chapter comes from DSA_CHAPTERS (chapter_id), never from the digits in its id. The old chapter quizzes (dsa-q1 to
# dsa-q16) are gone; chapter n's quiz is dsa-q<20+n>, added with its file. The D1 to D3 PRACTICE lists above stay for
# the old lesson page's Practise of the 82 kept lessons.


# PLAN PY: the Python course is the second code course built the same way (pycourse_keys.json, written by
# scripts/dsacourse_keys.py --course py from content/pycourse/). CODE_CHAPTERS[course] lists every planned lesson of a
# code course by chapter, live or not (videos can be uploaded before a lesson's content exists).
# (and JavaScript, Prompt engineering, GenAI engineering, Agentic AI, AI product management, Data analysis
# Statistics, Power BI and Aptitude)
CODE_KEYS = {
    "dsa": "dsacourse_keys.json",
    "py": "pycourse_keys.json",
    "js": "jscourse_keys.json",
    "pe": "pecourse_keys.json",
    "ge": "gecourse_keys.json",
    "ag": "agcourse_keys.json",
    "pm": "pmcourse_keys.json",
    "da": "dacourse_keys.json",
    "st": "stcourse_keys.json",
    "pb": "pbcourse_keys.json",
    "excel": "excelcourse_keys.json",  # PR EXCEL-L: the Excel course in course mode (its old blocks E1 to E3 above)
    "aptitude": "aptitudecourse_keys.json",  # PR APT-L: the Aptitude course in course mode (old blocks A1 to A3 above)
    "ml": "mlcourse_keys.json",  # the Machine learning course (Python with numpy, pandas and scikit-learn)
    "dl": "dlcourse_keys.json",  # the Deep learning course (numpy practice; PyTorch shown to read, run in Colab)
    "nl": "nlcourse_keys.json",  # the NLP course (plain Python practice; spaCy, Hugging Face to read, in Colab)
    "mlops": "mlopscourse_keys.json",  # the MLOps course (plain Python, numpy, pandas; MLflow, DVC, Docker to read)
}


@lru_cache(maxsize=8)
def code_keys(course: str) -> dict[str, Any]:
    return json.loads(Path(__file__).with_name(CODE_KEYS[course]).read_text(encoding="utf-8"))


def dsa_keys() -> dict[str, Any]:
    return code_keys("dsa")


CODE_CHAPTERS: dict[str, dict[str, tuple[str, ...]]] = {}
CODE_START: dict[str, tuple[str, ...]] = {}
for _c in CODE_KEYS:
    CODE_CHAPTERS[_c] = {ch: tuple(ids) for ch, ids in code_keys(_c)["chapters"].items()}
    CODE_START[_c] = tuple(code_keys(_c)["start"])
    PLANNED[_c] = sum(len(ids) for ids in CODE_CHAPTERS[_c].values())
    LESSONS[_c] = tuple(code_keys(_c)["live"])
    CHAPTER_OF[_c] = {x: ch for ch, ids in CODE_CHAPTERS[_c].items() for x in ids}
    QUIZZES[_c] = dict(code_keys(_c)["quizzes"])
DSA_CHAPTERS = CODE_CHAPTERS["dsa"]
DSA_START = CODE_START["dsa"]
# ---- end DSA-BEGINNER ----
