"""Nm7 Practice points, the rules with no database (app/seek/points.py loads and saves; these decide).

Points per award (one award per person, source and item; a re-solve of the same item earns nothing):
  coding   a coding problem solved (every test passed) for the first time: Easy 10 / Medium 20 / Hard 40
  sql      an SQL problem solved for the first time: Easy 10 / Medium 20 / Hard 30
  mcq      an aptitude or technical multiple-choice question answered right in practice for the first time: 2
  daily    the daily practice set finished: 15, +5 when every item was right the first time
  mock     a mock company test finished: its score % (at most 100), once per test per IST day; half (rounded down)
           with 3 or more tab-switch warnings
  proof    a learning-path task marked done with proof: 25
  essay    a practice essay checked by the AI: overall score (0 to 10) x 3, at most 30
  basics   a Programming basics problem solved for the first time: 5 (0 when its solution was opened before the
           solve; it still counts as an activity); a basics topic checkpoint passed for the first time: 10
  contest  a contest's final results (app/contests): 20 for taking part, +50 / 30 / 20 for the top 3, +10 for the top
           10%; once per contest (app/contests/scoring.py works it out)
  lesson   an nm7 Courses lesson finished for the first time (Watch to the end and Try it right): 5, once per lesson
           ever (app/lessons); a chapter quiz passed (4 of 5 right) uses the same source (item quiz:<id>): 10, once
           per quiz; a chapter's grand assignment passed (item grand:<chapter>): 10, once per chapter; a course exam
           passed with 85% or more (item exam:<course>): 25, once per course
  prompt   a Prompt challenge scored 90 or more for the first time (app/prompt_challenges): 10, once per challenge

Cap: 300 points per person per IST day. An award that would go over the cap gets the part up to the cap (the rest is
dropped, never carried over); once the cap is reached an award still counts as an activity, with 0 points.

Days are IST (Asia/Kolkata, server time, never the browser's date). The activity grid is 53 weeks x 7 days, Monday
first, ending with this week; its shade comes from the day's number of activities (0, 1-2, 3-5, 6-9, 10+). The
activity streak counts days with at least one award (not the Daily practice streak, which needs all 5 items); today
never breaks it while it is still going.
"""

from datetime import date, datetime, timedelta
from typing import Any

from app.core.time import IST

CAP = 300
CODING = {"easy": 10, "medium": 20, "hard": 40}
SQL = {"easy": 10, "medium": 20, "hard": 30}
MCQ = 2
DAILY = 15
DAILY_BONUS = 5
PROOF = 25
ESSAY_TIMES = 3
ESSAY_MAX = 30
MOCK_MAX = 100
MOCK_TAB_WARNINGS = 3  # this many tab-switch warnings or more halve a mock test's points
BASICS = 5
CHECKPOINT = 10
LESSON = 5  # nm7 Courses: a lesson finished, once (frontend lib/lessons POINTS_PER_LESSON)
COURSE_QUIZ = 10  # nm7 Courses: a chapter quiz of 5 questions passed (4 right), once
GRAND = 10  # nm7 Courses (L3): a chapter's grand assignment passed (every check), once per chapter
COURSE_EXAM = 25  # nm7 Courses (L3): a course exam passed (85% or more), once per course
PROMPT = 10  # nm7 Practice: a Prompt challenge scored 90+ for the first time, once per challenge
SOURCES = ("coding", "sql", "mcq", "daily", "mock", "proof", "essay", "basics", "contest", "lesson", "prompt")
GRID_WEEKS = 53
LEVELS = (0, 1, 3, 6, 10)  # the least activities for shade 0, 1, 2, 3, 4
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


# ---------- points ----------


def problem_points(kind: str, level: str | None) -> int:
    """A coding or SQL problem's points by its level, a basics problem's flat 5 (0 for an unknown kind or level)."""
    if kind == "basics":
        return BASICS if level in CODING else 0
    table = SQL if kind == "sql" else CODING if kind == "coding" else {}
    return table.get(level or "", 0)


def mock_points(pct: Any, tab_warnings: Any) -> int:
    try:
        p = int(round(float(pct or 0)))
    except (TypeError, ValueError):
        p = 0
    p = max(0, min(MOCK_MAX, p))
    try:
        tabs = int(tab_warnings or 0)
    except (TypeError, ValueError):
        tabs = 0
    return p // 2 if tabs >= MOCK_TAB_WARNINGS else p


def essay_points(overall: Any) -> int:
    try:
        o = int(overall)
    except (TypeError, ValueError):
        return 0
    return max(0, min(ESSAY_MAX, o * ESSAY_TIMES))


def daily_points(all_right_first_time: bool) -> int:
    return DAILY + (DAILY_BONUS if all_right_first_time else 0)


def grant(want: int, used: int, cap: int = CAP) -> int:
    """The points an award gets with `used` already given today: all of them, or the part up to the cap."""
    return max(0, min(int(want), cap - int(used)))


def award_key(uid: str, source: str, item: str, day: str | None = None) -> str:
    """The award's unique id: one per person, source and item (and IST day, for mock tests)."""
    return f"{uid}:{source}:{item}" + (f":{day}" if day else "")


def first_try_right(items: list[dict[str, str]], mcq: dict[str, dict], code: dict[str, dict]) -> bool:
    """Whether every item of a finished daily set was right the first time: a multiple-choice question whose first
    answer was right (it was solved in the same save that created its record), a coding / SQL problem whose earliest
    kept submission was accepted. Anything not known (no record, no submissions) is not a bonus."""
    if not items:
        return False
    for x in items:
        if x.get("kind") in ("aptitude", "pseudocode"):
            d = mcq.get(x["id"]) or {}
            if not d.get("solved") or not d.get("started_at") or d.get("solved_at") != d.get("started_at"):
                return False
        else:
            subs = (code.get(x["id"]) or {}).get("submissions") or []
            if not subs or subs[0].get("verdict") != "accepted":
                return False
    return True


# ---------- days ----------


def ist_day(at: datetime) -> str:
    return at.astimezone(IST).date().isoformat()


def shift(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def monday(day: str) -> str:
    d = date.fromisoformat(day)
    return (d - timedelta(days=d.weekday())).isoformat()


def level_of(count: int) -> int:
    """The grid shade (0 to 4) of a day's number of activities: 0, 1-2, 3-5, 6-9, 10+."""
    return sum(1 for n in LEVELS[1:] if count >= n)


# ---------- the grid, the streaks and the stats (from the day rows: {day: {points, count, n, p}}) ----------


def cell(day: str, row: dict[str, Any] | None) -> dict[str, Any]:
    row = row or {}
    count, points = int(row.get("count") or 0), int(row.get("points") or 0)
    out: dict[str, Any] = {"date": day, "count": count, "points": points, "level": level_of(count)}
    n, p = row.get("n") or {}, row.get("p") or {}
    if count:
        out["sources"] = [
            {"source": s, "count": int(n.get(s) or 0), "points": int(p.get(s) or 0)} for s in SOURCES if n.get(s)
        ]
    return out


def grid(rows: dict[str, dict[str, Any]], today: str, weeks: int = GRID_WEEKS) -> dict[str, Any]:
    """`weeks` columns of 7 days, Monday first, the last column holding today (days after today are None), with the
    month labels: a column is labelled with its month when its Monday starts a new month (the first column is
    labelled too, unless a label follows within 2 columns, so they never overlap). B's share card uses weeks=12."""
    start = shift(monday(today), -7 * (weeks - 1))
    cols: list[list[dict[str, Any] | None]] = []
    months: list[dict[str, Any]] = []
    for w in range(weeks):
        first = shift(start, 7 * w)
        cols.append([cell(d, rows.get(d)) if d <= today else None for d in (shift(first, k) for k in range(7))])
        if w == 0 or first[5:7] != shift(first, -7)[5:7]:
            months.append({"week": w, "label": MONTHS[int(first[5:7]) - 1]})
    if len(months) > 1 and months[0]["week"] == 0 and months[1]["week"] <= 2:
        months.pop(0)
    return {"start": start, "end": today, "weeks": cols, "months": months}


def streaks(active: set[str], today: str) -> dict[str, int]:
    """Current: the days in a row with an award, ending today (or yesterday, while today has none yet). Best: the
    longest run ever kept."""
    cur, d = 0, today if today in active else shift(today, -1)
    while d in active:
        cur, d = cur + 1, shift(d, -1)
    best, run, prev = 0, 0, None
    for d in sorted(x for x in active if x <= today):
        run = run + 1 if prev and shift(prev, 1) == d else 1
        best, prev = max(best, run), d
    return {"current": cur, "best": max(best, cur)}


def stats(rows: dict[str, dict[str, Any]], today: str, weeks: int = GRID_WEEKS) -> dict[str, int]:
    """Total points, this ISO week's points (Monday to today, IST), the activity streaks and the activities in the
    grid's year."""
    start, week = shift(monday(today), -7 * (weeks - 1)), monday(today)
    active = {d for d, r in rows.items() if int(r.get("count") or 0) > 0}
    st = streaks(active, today)
    return {
        "total": sum(int(r.get("points") or 0) for r in rows.values()),
        "week": sum(int(r.get("points") or 0) for d, r in rows.items() if week <= d <= today),
        "currentStreak": st["current"],
        "bestStreak": st["best"],
        "activitiesYear": sum(int(r.get("count") or 0) for d, r in rows.items() if start <= d <= today),
    }
