"""nm7 Courses for colleges (PR L4): pure rules, no database. app/college/course_assign.py loads the records and calls
these; the tests run them with made-up data.

Course progress: a lesson counts once it is finished (app/lessons/finished.py: in the SQL course every part really
done, SCF-3; other courses a lesson_progress record: the 6-step rule of L1, or finished
before the 6 steps; lessons the Admin hid do not count). Total = the course's live lessons.

Assigning a course (owners and coordinators): to a group (or every group the viewer may see), a batch and a
department, with a deadline (MIN_DAYS to MAX_AHEAD days away). Pace: from the day it was assigned (start) to the
deadline, a student is expected to have finished floor(total x days gone / days in all) lessons, and never more than
the lessons already open (week-by-week unlock below). Behind = not finished and fewer lessons done than expected; after
the deadline everyone not finished is behind (overdue). Behind students count in the at-risk list with the reason
"Behind on <course>".

Week-by-week chapter unlock (optional, chosen by the college for one assignment): from an opening day, `perWeek`
chapters open each week, in course order (the first ones on the opening day). Students of that assignment see a
locked chapter as "Chapter N opens on <date>". A lock never takes progress away: a lesson the student already finished
stays open and counted. When a student has the same course from two assignments, a chapter opens on the earlier of
the two days, and an assignment without weekly unlock opens everything.

Batch numbers per course (consenting students only): students, started (1+ lesson), average % complete, the 6-step
lessons' Quiz average (each student's average of their best scores, then the average over students), Assignments
submitted (lessons with at least one Assignment try) and passed, and the course exam (L3) pass rate: passed / took.

The course exam (L3, built in parallel): `exam_result(doc)` is the one adapter that reads an exam try, whatever L3
names its fields: {course, pct (0-100), passed, at}, or None for a try that is not finished. EXAM_COLLECTION is the
collection it reads; with no such collection the numbers simply show "No exam yet".
"""

from datetime import date, datetime, timedelta
from typing import Any

from app.lessons import catalog as C

KIND = "course"
MIN_DAYS = 7
MAX_AHEAD = 365
MAX_ASSIGNS = 50  # per organization
MAX_PER_WEEK = 5
EXAM_COLLECTION = "course_exam_attempts"  # L3's exam tries; read through exam_result() only
EXAM_PASS = 85  # L3's pass mark, used only when a try does not say whether it passed
COURSE_NAMES = {
    "sql": "SQL",
    "dsa": "DSA",
    "python": "Python basics",
    "py": "Python",
    "js": "JavaScript",
    "pe": "Prompt engineering",
    "ge": "GenAI engineering",
    "ag": "Agentic AI",
    "pm": "AI product management",
    "da": "Data analysis",
    "st": "Statistics",
    "pb": "Power BI",
    "ml": "Machine learning",
    "dl": "Deep learning",
    "nl": "NLP",
    "mlops": "MLOps",
    "aptitude": "Aptitude",
    "excel": "Excel",
    "web": "Web & APIs",
    "ai": "AI",
    "git": "Git",
}


class AssignError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def course_name(course: str) -> str:
    return COURSE_NAMES.get(course, course.upper())


def gap(a: str, b: str) -> int:
    """Days from a to b (IST days, YYYY-MM-DD)."""
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def shift(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def check_deadline(today: str, deadline: str) -> None:
    n = gap(today, deadline)
    if n < 0:
        raise AssignError("past")
    if n < MIN_DAYS:
        raise AssignError("too_soon")
    if n > MAX_AHEAD:
        raise AssignError("too_far")


def chapter_of(lesson: str) -> int:
    """sql-3-2 -> 3 (aptitude-0-1 -> 1 since PR APT-L: 1.1 of the long-format course). PR CM3: the chapter a
    lesson sits in comes from the catalog (sql-1-7, CASE basics, is in chapter 2), never from the digits of its id."""
    return C.chapter_number(str(lesson))


def chapters(lessons: list[str]) -> list[int]:
    return sorted({chapter_of(x) for x in lessons})


def unlock_dates(chs: list[int], opens: str, per_week: int) -> dict[str, str]:
    """{chapter: the day it opens}: per_week chapters a week, in course order, the first ones on `opens`."""
    per = max(1, min(MAX_PER_WEEK, int(per_week or 1)))
    return {str(c): shift(opens, 7 * (i // per)) for i, c in enumerate(sorted(chs))}


def merge_unlocks(unlocks: list[dict[str, str] | None]) -> dict[str, str] | None:
    """One course given by several assignments: a chapter opens on the earliest day; any assignment without weekly
    unlock (None) opens everything (None)."""
    if not unlocks or any(u is None for u in unlocks):
        return None
    out: dict[str, str] = {}
    for u in unlocks:
        for ch, d in (u or {}).items():
            out[ch] = min(out.get(ch, d), d)
    return out


def locked(unlock: dict[str, str] | None, today: str) -> dict[str, str]:
    """{chapter: opens on} of the chapters not open yet."""
    return {ch: d for ch, d in (unlock or {}).items() if d > today}


def lesson_locked(lesson: str, unlock: dict[str, str] | None, today: str, done: set[str]) -> str | None:
    """The day this lesson's chapter opens, or None when the student may open it (open chapter, or already done)."""
    if lesson in done:
        return None
    return locked(unlock, today).get(str(chapter_of(lesson)))


def open_lessons(lessons: list[str], unlock: dict[str, str] | None, today: str) -> int:
    shut = locked(unlock, today)
    return sum(1 for x in lessons if str(chapter_of(x)) not in shut)


def pace(
    lessons: list[str], done: set[str], start: str, deadline: str, today: str, unlock: dict[str, str] | None = None
) -> dict[str, Any]:
    """{done, total, pct, expected, behind, overdue, finished} for one student and one assignment."""
    total = len(lessons)
    n = sum(1 for x in lessons if x in done)
    finished = total > 0 and n >= total
    span = max(1, gap(start, deadline))
    gone = max(0, min(span, gap(start, today)))
    expected = min(total * gone // span, open_lessons(lessons, unlock, today))
    overdue = not finished and today > deadline
    return {
        "done": n,
        "total": total,
        "pct": round(100 * n / total) if total else 0,
        "expected": expected,
        "behind": overdue or (not finished and n < expected),
        "overdue": overdue,
        "finished": finished,
    }


def status(start: str, deadline: str, today: str) -> str:
    return "upcoming" if today < start else "finished" if today > deadline else "running"


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """{assigned, avgPct, behind, finished} for one assignment's (shown) students."""
    n = len(rows)
    return {
        "assigned": n,
        "avgPct": round(sum(r["pct"] for r in rows) / n) if n else None,
        "behind": sum(1 for r in rows if r["behind"]),
        "finished": sum(1 for r in rows if r["finished"]),
    }


# ---------- 6-step lesson results and the course exam ----------


def quiz_pct(doc: dict[str, Any]) -> float | None:
    """A lesson's Quiz best score as a % (None when never tried)."""
    q = doc.get("quiz") or {}
    if not q or int(q.get("tries") or 0) <= 0:
        return None
    total = len(q.get("last") or []) or 5
    return 100.0 * min(int(q.get("best") or 0), total) / total


def exam_result(doc: dict[str, Any]) -> dict[str, Any] | None:
    """THE adapter for L3's exam tries: {course, pct, passed, at} or None (not finished / no score). L3
    (app/lessons/exams.py, collection course_exam_attempts) stores `score: {earned, total, percent, passed}`, `passed`
    and `submitted_at` (None while the try is running). Older or other shapes are read too: `pct`, `score_pct`,
    `result.pct` or score/max, `passed` (else pct >= EXAM_PASS) and finished_at / submitted_at."""
    if doc.get("status") not in (None, "finished", "submitted", "passed", "failed"):
        return None
    if "submitted_at" in doc and doc["submitted_at"] is None:
        return None  # L3: a try still running (or never handed in)
    res = doc.get("result") if isinstance(doc.get("result"), dict) else {}
    sc = doc.get("score") if isinstance(doc.get("score"), dict) else {}
    pct = next(
        (
            v
            for v in (sc.get("percent"), doc.get("pct"), doc.get("score_pct"), res.get("pct"))
            if isinstance(v, int | float) and not isinstance(v, bool)
        ),
        None,
    )
    if pct is None:
        score, top = doc.get("score", res.get("score")), doc.get("max", res.get("max"))
        if isinstance(score, int | float) and isinstance(top, int | float) and top > 0:
            pct = 100.0 * score / top
    course = doc.get("course") or res.get("course")
    if pct is None or not course:
        return None
    passed = doc.get("passed", sc.get("passed", res.get("passed")))
    at = next(
        (
            v
            for v in (doc.get("finished_at"), doc.get("submitted_at"), doc.get("created_at"))
            if isinstance(v, datetime)
        ),
        None,
    )
    pct = max(0.0, min(100.0, float(pct)))
    return {
        "course": str(course),
        "pct": pct,
        "passed": bool(passed) if passed is not None else pct >= EXAM_PASS,
        "at": at,
    }


def course_stats(
    course: str,
    lessons: list[str],
    people: list[str],
    done: dict[str, set[str]],
    steps: dict[str, list[dict[str, Any]]],
    exams: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    """The batch's numbers for one course. people: user ids (consenting, in the view); done: {uid: lessons done};
    steps: {uid: lesson_steps records}; exams: {uid: exam_result() rows}."""
    ids = set(lessons)
    pcts, quiz_avgs = [], []
    started = submitted = passed = took = exam_passed = 0
    for u in people:
        n = len(done.get(u, set()) & ids)
        started += n > 0
        pcts.append(100 * n / len(lessons) if lessons else 0)
        mine = [d for d in steps.get(u, []) if d.get("lesson") in ids]
        qs = [q for d in mine if (q := quiz_pct(d)) is not None]
        if qs:
            quiz_avgs.append(sum(qs) / len(qs))
        for d in mine:
            a = d.get("assignment") or {}
            if int(a.get("tries") or 0) > 0:
                submitted += 1
                passed += bool(a.get("passed"))
        tries = [e for e in exams.get(u, []) if e.get("course") == course]
        if tries:
            took += 1
            exam_passed += any(e["passed"] for e in tries)
    return {
        "course": course,
        "name": course_name(course),
        "lessons": len(lessons),
        "students": len(people),
        "started": started,
        "avgPct": round(sum(pcts) / len(pcts)) if pcts else None,
        "quizAvg": round(sum(quiz_avgs) / len(quiz_avgs)) if quiz_avgs else None,
        "quizStudents": len(quiz_avgs),
        "assignmentsSubmitted": submitted,
        "assignmentsPassed": passed,
        "examTook": took,
        "examPassed": exam_passed,
        "examPassRate": round(100 * exam_passed / took) if took else None,
    }


def rules() -> dict[str, Any]:
    return {"minDays": MIN_DAYS, "maxAhead": MAX_AHEAD, "maxPerWeek": MAX_PER_WEEK, "examPass": EXAM_PASS}
