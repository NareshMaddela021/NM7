"""nm7 Courses: which lessons exist, with no database. The lessons themselves are frontend data
(frontend/src/content/courses/<course>/lessons/<id>.json, format in frontend/src/content/courses/README.md); the server
keeps only the ids of the live ones, to accept a "lesson done" only for a real lesson and to work out a course's
progress, and each lesson's 3 Practise problems (PRACTICE), to accept a "lesson done" only after one is solved.
tests/test_lessons.py checks both against the lesson files, so adding a lesson file means adding its id and its
practice ids here (K2: chapters 4 to 10).

Extension points (K2): chapter quizzes (QUIZZES: course -> {chapter id: quiz id}, 10 points each through the same
ledger, source "lesson", item "quiz:<id>") and the course certificate (certificate(): every planned lesson and quiz
done; shown on the Job Profile only when the student turns it on, like the Programming basics certificate)."""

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
QUIZZES: dict[str, dict[str, str]] = {"sql": {}}  # K2: chapter quizzes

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
