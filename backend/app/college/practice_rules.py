"""Student practice for coordinators (PR E, Campus plan), the rules with no database. app/college/practice.py loads
the records and calls these; the tests run them with fake data.

What a coordinator sees, for the consenting members of their college (or of their groups):
  overview   joined, active this week (an activity since Monday, IST, like the student's own "this week"), total
             points, placement-ready (a mock average of 60% or more), quiet (no activity for 14 days or more, or never
             practised)
  grid       the combined college activity grid (53 weeks, Monday first, like the student's own grid); its shade is the
             share of joined students who practised that day: 0, under 10%, 10-24%, 25-49%, 50%+
  topics     the weakest topics of the batch: right the first time / answered, over everyone's answers (a topic needs
             answers from at least 3 students and 10 answers in all), lowest first, at most 5
  mocks      per company mock test: the average of each student's latest finished score, and how many students
  students   one row per student: points (all time and this week), activity streak, last active day, mock average,
             strongest and weakest topic, course lessons finished. Filters, sorting and paging run on the server; CSV
             export too (its columns are unchanged).
  courses    nm7 Courses: students with a lesson finished, the average lessons finished among them, and the hardest
             lessons (the most Try it runs before the right one, on average; a lesson needs BATCH_LESSON_STUDENTS
             students who finished it; lessons an admin hid are left out)

A student's mock average is the average of their latest finished score on each company test they took. A topic is
a student's strongest or weakest only after 3 answers in it (aptitude / technical MCQs: right the first time; coding,
SQL and Programming basics problems: solved of the ones tried).

Practice data only: never resumes, applications, email addresses or phone numbers. The CSV has exactly CSV_FIELDS,
and every text cell is guarded against spreadsheet formulas (a leading =, +, -, @, tab or carriage return).
"""

import csv
import io
from datetime import date
from typing import Any

from app.core.exports import csv_safe
from app.seek import points_rules as P

READY_PCT = 60  # a mock average at or above this is placement-ready
QUIET_DAYS = 14  # no activity for this many days or more is quiet
TOPIC_MIN = 3  # a student's topic counts for strongest / weakest after this many answers
BATCH_TOPIC_STUDENTS = 3  # a batch topic needs answers from this many students
BATCH_TOPIC_ANSWERS = 10  # and this many answers in all
WEAK_MAX = 5
BATCH_LESSON_STUDENTS = 3  # a lesson shows among the hardest once this many students finished it
HARDEST_MAX = 5
STREAK_DAYS = 400  # the days read for the activity streak (a longer streak shows as this many)
GRID_SHARES = (0.10, 0.25, 0.50)  # the least share of joined students active for shade 2, 3, 4 (any activity: 1)
PAGE_MAX = 100
STATUSES = ("all", "active", "ready", "quiet")
SORTS = ("points", "week", "streak", "lastActive", "mockAvg", "name")

KIND_NAME = {"aptitude": "Aptitude", "coding": "Coding", "sql": "SQL", "basics": "Basics"}
# topic ids whose words don't read well on their own (the rest: hyphens become spaces, first letter capital)
TOPIC_WORDS = {
    "profit-loss": "Profit and loss",
    "ratio-proportion": "Ratio and proportion",
    "averages-ages": "Averages and ages",
    "time-work": "Time and work",
    "time-speed-distance": "Time, speed and distance",
    "pnc-probability": "Permutations, combinations and probability",
    "di-tables": "Data interpretation (tables)",
    "di-charts": "Data interpretation (charts)",
    "coding-decoding": "Coding and decoding",
    "ms-office": "MS Office",
    "networking-security": "Networking and security",
    "cs-fundamentals": "CS fundamentals",
    "ai-literacy": "AI literacy",
    "basics": "Basics and math",
    "stack-queue": "Stack and queue",
    "recursion-backtracking": "Recursion and backtracking",
    "heaps-priority-queue": "Heaps and priority queues",
    "graphs-bfs-dfs": "Graphs (BFS and DFS)",
    "shortest-paths-advanced-graphs": "Shortest paths and advanced graphs",
    "dynamic-programming-1d": "Dynamic programming 1D",
    "dp-2d-bits-tries": "DP 2D, bits and tries",
    "ctes": "CTEs",
    "hello-output": "Hello world and output",
    "if-else": "If and else",
    "dicts-sets": "Dictionaries and sets",
    "scope-recursion": "Scope and recursion",
    "errors-debugging": "Errors and debugging",
    "builtins-libraries": "Built-ins and libraries",
    "oop": "OOP",
}

# The CSV's columns: practice fields only (tests check no resume, application, email or phone field is here)
CSV_FIELDS = (
    ("name", "Name"),
    ("roll", "Roll number"),
    ("branch", "Branch"),
    ("group", "Group"),
    ("points", "Points"),
    ("weekPoints", "Points this week"),
    ("streak", "Activity streak (days)"),
    ("lastActive", "Last active (IST)"),
    ("mockAvg", "Mock average %"),
    ("mockTests", "Mock tests taken"),
    ("strongest", "Strongest topic"),
    ("weakest", "Weakest topic"),
)


def topic_label(kind: str, topic: str) -> str:
    words = TOPIC_WORDS.get(topic) or topic.replace("-", " ").strip().capitalize()
    return f"{KIND_NAME.get(kind, kind.capitalize())}: {words}"


# ---------- who is counted ----------


def consented(memberships: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Active members who agreed to share with the college, one per person (the first membership kept): left
    members, members without consent and rejected members are never counted."""
    seen: set[str] = set()
    out = []
    for m in memberships:
        if m.get("left_at") is not None or not (m.get("consent") or {}).get("given"):
            continue
        if m.get("approval") == "rejected" or m.get("user_id") in seen:
            continue
        seen.add(m["user_id"])
        out.append(m)
    return out


# ---------- per student ----------


def days_since(day: str | None, today: str) -> int | None:
    return (date.fromisoformat(today) - date.fromisoformat(day)).days if day else None


def is_quiet(last_active: str | None, today: str) -> bool:
    """No activity for QUIET_DAYS days or more (never practised counts as quiet)."""
    d = days_since(last_active, today)
    return d is None or d >= QUIET_DAYS


def is_active(last_active: str | None, today: str) -> bool:
    """An activity this week (Monday to today, IST)."""
    return bool(last_active) and P.monday(today) <= last_active <= today


def is_ready(mock_avg: float | None) -> bool:
    return mock_avg is not None and mock_avg >= READY_PCT


def mock_average(latest: dict[str, float]) -> float | None:
    """The average of a student's latest score per test ({test id: pct}); None with no finished test."""
    vals = [float(v) for v in latest.values() if isinstance(v, int | float) and not isinstance(v, bool)]
    return round(sum(vals) / len(vals), 1) if vals else None


def topic_ends(topics: dict[str, dict[str, int]]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """(strongest, weakest) of one student's topics ({"kind:topic": {right, answered}}), each {key, label, pct};
    only topics with TOPIC_MIN answers count, and with one such topic there is no weakest."""
    rows = []
    for key, t in topics.items():
        n = int(t.get("answered") or 0)
        if n < TOPIC_MIN:
            continue
        kind, _, topic = key.partition(":")
        pct = round(100 * int(t.get("right") or 0) / n)
        rows.append({"key": key, "label": topic_label(kind, topic), "pct": pct, "answered": n})
    if not rows:
        return None, None
    rows.sort(key=lambda r: (-r["pct"], -r["answered"], r["key"]))
    strong = rows[0]
    weak = min(rows, key=lambda r: (r["pct"], -r["answered"], r["key"])) if len(rows) > 1 else None
    return _end(strong), _end(weak)


def _end(r: dict[str, Any] | None) -> dict[str, Any] | None:
    return {k: r[k] for k in ("key", "label", "pct")} if r else None


def student_row(member: dict[str, Any], days: dict[str, dict[str, Any]], latest_mocks: dict[str, float],
                topics: dict[str, dict[str, int]], today: str, total: int | None = None,
                lessons: int = 0) -> dict[str, Any]:  # fmt: skip
    """One table row. member = {id, name, roll, branch, group}; days = the person's recent {day: {points, count}}
    rows (the last STREAK_DAYS days); total = all their points (default: the points in `days`); lessons = course
    lessons finished."""
    active = {d for d, r in days.items() if int(r.get("count") or 0) > 0 and d <= today}
    week_start = P.monday(today)
    last = max(active) if active else None
    avg = mock_average(latest_mocks)
    strong, weak = topic_ends(topics)
    return {
        "id": member["id"],
        "name": member.get("name", ""),
        "roll": member.get("roll", ""),
        "branch": member.get("branch", ""),
        "group": member.get("group", ""),
        "points": int(total) if total is not None else sum(int(r.get("points") or 0) for d, r in days.items()),
        "weekPoints": sum(int(r.get("points") or 0) for d, r in days.items() if week_start <= d <= today),
        "streak": P.streaks(active, today)["current"],
        "lastActive": last,
        "mockAvg": avg,
        "mockTests": len(latest_mocks),
        "strongest": strong,
        "weakest": weak,
        "lessons": int(lessons),
        "ready": is_ready(avg),
        "quiet": is_quiet(last, today),
        "active": is_active(last, today),
    }


# ---------- the batch ----------


def overview(rows: list[dict[str, Any]], total_points: int | None = None) -> dict[str, int]:
    return {
        "joined": len(rows),
        "activeWeek": sum(1 for r in rows if r["active"]),
        "totalPoints": total_points if total_points is not None else sum(r["points"] for r in rows),
        "placementReady": sum(1 for r in rows if r["ready"]),
        "quiet": sum(1 for r in rows if r["quiet"]),
        "withMock": sum(1 for r in rows if r["mockAvg"] is not None),
    }


def weakest_topics(per_student: dict[str, dict[str, dict[str, int]]], limit: int = WEAK_MAX) -> list[dict[str, Any]]:
    """The batch's weakest topics from {uid: {"kind:topic": {right, answered}}}: right / answered over everyone's
    answers, a topic needs BATCH_TOPIC_STUDENTS students and BATCH_TOPIC_ANSWERS answers; lowest first."""
    acc: dict[str, dict[str, int]] = {}
    for topics in per_student.values():
        for key, t in topics.items():
            n = int(t.get("answered") or 0)
            if n <= 0:
                continue
            a = acc.setdefault(key, {"right": 0, "answered": 0, "students": 0})
            a["right"] += int(t.get("right") or 0)
            a["answered"] += n
            a["students"] += 1
    out = []
    for key, a in acc.items():
        if a["students"] < BATCH_TOPIC_STUDENTS or a["answered"] < BATCH_TOPIC_ANSWERS:
            continue
        kind, _, topic = key.partition(":")
        out.append({"key": key, "kind": kind, "topic": topic, "label": topic_label(kind, topic),
                    "pct": round(100 * a["right"] / a["answered"]), **a})  # fmt: skip
    out.sort(key=lambda r: (r["pct"], -r["students"], r["key"]))
    return out[:limit]


def course_summary(per_student: dict[str, dict[str, int]], hidden: set[str] | frozenset[str] = frozenset(),
                   limit: int = HARDEST_MAX) -> dict[str, Any]:  # fmt: skip
    """nm7 Courses for the batch, from {uid: {lesson: Try it runs before the right one}}: students with a lesson
    finished, the average lessons finished among them, and the hardest lessons (most runs on average first; a lesson
    needs BATCH_LESSON_STUDENTS students; hidden lessons left out)."""
    acc: dict[str, list[int]] = {}
    started = 0
    finished = 0
    for lessons in per_student.values():
        shown = {k: v for k, v in lessons.items() if k not in hidden}
        if not shown:
            continue
        started += 1
        finished += len(shown)
        for k, tries in shown.items():
            acc.setdefault(k, []).append(max(0, int(tries or 0)))
    hardest = [{"lesson": k, "students": len(v), "avgTries": round(sum(v) / len(v), 1)}
               for k, v in acc.items() if len(v) >= BATCH_LESSON_STUDENTS]  # fmt: skip
    hardest.sort(key=lambda r: (-r["avgTries"], r["students"], r["lesson"]))
    return {"students": started, "avgLessons": round(finished / started, 1) if started else 0,
            "hardest": hardest[:limit]}  # fmt: skip


def mock_averages(latest: dict[str, dict[str, float]], names: dict[str, str]) -> list[dict[str, Any]]:
    """Per company test, from {uid: {test id: latest pct}}: the average of the students' latest scores, how many
    students took it and how many reached READY_PCT. Most taken first."""
    by: dict[str, list[float]] = {}
    for tests in latest.values():
        for tid, pct in tests.items():
            if isinstance(pct, int | float) and not isinstance(pct, bool):
                by.setdefault(tid, []).append(float(pct))
    out = [
        {"testId": tid, "name": names.get(tid) or tid, "students": len(v), "average": round(sum(v) / len(v), 1),
         "ready": sum(1 for x in v if x >= READY_PCT)}
        for tid, v in by.items()
    ]  # fmt: skip
    out.sort(key=lambda r: (-r["students"], r["name"].lower()))
    return out


def grid_level(students_active: int, joined: int) -> int:
    """The combined grid's shade (0 to 4): the share of joined students who practised that day."""
    if students_active <= 0 or joined <= 0:
        return 0
    share = students_active / joined
    return 1 + sum(1 for s in GRID_SHARES if share >= s)


def college_grid(by_day: dict[str, dict[str, Any]], joined: int, today: str) -> dict[str, Any]:
    """points_rules.grid over the batch's days ({day: {points, count, n, p, students}}), with each day's shade from
    the share of students active instead of the number of activities."""
    g = P.grid(by_day, today)
    for week in g["weeks"]:
        for c in week:
            if c is not None:
                c["students"] = int((by_day.get(c["date"]) or {}).get("students") or 0)
                c["level"] = grid_level(c["students"], joined)
    return g


# ---------- the table: filters, sorting, paging, CSV ----------


def filter_rows(rows: list[dict[str, Any]], q: str = "", branch: str = "", status: str = "all") -> list[dict[str, Any]]:
    q = (q or "").strip().lower()
    out = []
    for r in rows:
        if q and q not in r["name"].lower() and q not in str(r["roll"]).lower():
            continue
        if branch and r["branch"] != branch:
            continue
        if status in ("active", "ready", "quiet") and not r[status]:
            continue
        out.append(r)
    return out


def sort_rows(rows: list[dict[str, Any]], sort: str = "points") -> list[dict[str, Any]]:
    if sort == "name":
        return sorted(rows, key=lambda r: (r["name"].lower(), r["roll"]))
    key = {"week": "weekPoints"}.get(sort, sort if sort in SORTS else "points")
    # biggest first; no value (never active, no mock) last; then by name
    return sorted(rows, key=lambda r: (r[key] is None, -_num(r[key]), r["name"].lower()))


def _num(v: Any) -> float:
    if v is None:
        return 0.0
    if isinstance(v, str):  # a day: later first
        return float(date.fromisoformat(v).toordinal())
    return float(v)


def page_of(rows: list[dict[str, Any]], page: int, size: int) -> list[dict[str, Any]]:
    size = max(1, min(PAGE_MAX, size))
    page = max(1, page)
    return rows[(page - 1) * size : page * size]


def public_row(r: dict[str, Any]) -> dict[str, Any]:
    keep = ("id", "name", "roll", "branch", "group", "points", "weekPoints", "streak", "lastActive", "mockAvg",
            "mockTests", "strongest", "weakest", "lessons", "ready", "quiet", "active")  # fmt: skip
    return {k: r[k] for k in keep}


def csv_cells(r: dict[str, Any]) -> list[Any]:
    """One CSV line: exactly CSV_FIELDS, text cells guarded against formulas."""
    out = []
    for key, _ in CSV_FIELDS:
        v = r.get(key)
        if key in ("strongest", "weakest"):
            v = f"{v['label']} ({v['pct']}%)" if v else ""
        elif v is None:
            v = ""
        out.append(csv_safe(v) if isinstance(v, str) else v)
    return out


def csv_head() -> list[str]:
    return [label for _, label in CSV_FIELDS]


def csv_text(rows: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(csv_head())
    for r in rows:
        w.writerow(csv_cells(r))
    return buf.getvalue()
