"""nm7 Courses: which lessons exist, with no database. The lessons themselves are frontend data
(frontend/src/content/courses/<course>/lessons/<id>.json, format in frontend/src/content/courses/README.md); the server
keeps only the ids of the live ones, to accept a "lesson done" only for a real lesson and to work out a course's
progress. tests/test_lessons.py checks this list against the lesson files, so adding a lesson file means adding its id
here (K2: chapters 4 to 10).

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
QUIZZES: dict[str, dict[str, str]] = {"sql": {}}  # K2: chapter quizzes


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
