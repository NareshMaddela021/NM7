"""The college Dashboard's at-risk list and catch-up plans (Plan C, C3): pure rules, no database. app/college/atrisk.py
(staff endpoints, reminders) and app/college/plans.py (plan storage, progress, the student's side) load the data.

At risk (the same rule as the Dashboard's numbers, dashboard_rules.status): Overall below 40, or inactive 7+ days
(never active included). Each at-risk student gets reason chips, most urgent first:
- "Inactive N days": no practice activity for N days (N >= 7); "No activity yet" when never active.
- weak skill, e.g. "SQL 28": every skill scored below 40, lowest first, at most WEAK_CHIPS of them.
- "No resume": no resume on Nm7 at all (tailored copies do not count).
- "Mock test missed": no finished mock company test in the last MOCK_DAYS (30) days.
- "Behind on <course>" (PR L4): below the expected pace of an nm7 course the college gave with a deadline
  (app/college/course_assign_rules.pace); such a student is at risk even when Overall and activity are fine.
Order (most urgent first): an urgency number = days inactive (capped at 30; never active counts 30) + how far Overall
is below 40 + 10 for no resume + 5 for a missed mock test + BEHIND_URGENCY (5) per course behind on; ties: lower
Overall first (no score last), then name.

Reminders: email only, at most one per student per REMIND_GAP_DAYS (3) days from this college (any staff member,
single or "send to all"); never between 21:00 and 09:00 IST (asked then: queued and sent from 09:00 by the automation
pass); opted-out students (the group's "Stop reminders" link), bounced addresses and demo students are skipped.

Catch-up plan (kind "catchup"; C4's drive sprints use kind "sprint" in the same collection): 14 days from the day it is
assigned (IST). Each day: the Daily practice set, and one focus task for one of the student's two weakest skills, in
turn (A, B, A, B, ...). Weakest = lowest score of the latest snapshot (no score yet counts as 35); ties keep the
skill order (aptitude, coding, sql, resume, interview). Tasks come only from nm7 content (each `path` is an nm7 page):
- aptitude: the next Aptitude course lessons not finished, practice on the aptitude topics with the fewest solved
  answers (5 right answers on that topic), an aptitude test on day 7 and a mock company test on day 14
- coding: the next DSA course lessons, coding problems not solved yet (Programming basics problems for a student who
  has not solved a coding problem yet), Easy first, spread over topics
- sql: the next SQL course lessons, SQL problems not solved yet, Easy first, spread over topics
- resume: improve the resume and its ATS check, complete the Job Profile, the LinkedIn check (then the other skill)
- interview: skill checks and interview self-reviews, in turn (at most 3 each, then the other skill)
Done (from activity the student already does, nothing extra to tick): a lesson finished (any time), a problem solved,
N right answers on the topic since the plan began, a test / mock / skill check / self-review since the plan began (the
k-th such task needs k of them), the resume / Job Profile / LinkedIn check updated since the plan began, the day's
Daily practice set all done on that day. Progress = (tasks done + Daily practice days done) / (tasks + 14).
"""

from typing import Any

from app.college import readiness_rules as R
from app.lessons.catalog import public_id, stored_id
from app.seek import points_rules as P

AT_RISK_BELOW = 40
INACTIVE_DAYS = 7
WEAK_BELOW = 40
WEAK_CHIPS = 2
BEHIND_URGENCY = 5  # PR L4: per course the student is behind on
MOCK_DAYS = 30
NEVER_ACTIVE = 30  # urgency of "never active" (and the cap on days inactive)
REMIND_GAP_DAYS = 3
QUIET_FROM, QUIET_TO = 21, 9  # IST hours: no reminder emails from 21:00 to 09:00
PLAN_DAYS = 14
NO_SCORE_AS = 35  # a skill with no score yet ranks as 35 when picking the weakest skills
APTITUDE_ANSWERS_PER_TASK = 5
CAPS = {"resume": 3, "skill_check": 3, "self_review": 3}
KINDS = ("catchup", "sprint")  # catchup: C3 (this file); sprint: C4's drive prep sprints
COURSE_OF = {"aptitude": "aptitude", "coding": "dsa", "sql": "sql"}
COURSE_NAME = {"aptitude": "Aptitude", "dsa": "DSA", "sql": "SQL"}
LEVEL_NAME = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}
DAILY_PATH = "/me/practice/daily"


# ---------- the at-risk list ----------


def days_between(a: str, b: str) -> int:
    from datetime import date

    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def inactive_days(last_active: str | None, today: str) -> int | None:
    """Days since the last active day (None: never active)."""
    return None if not last_active else max(0, days_between(last_active, today))


def at_risk(overall: int | None, last_active: str | None, today: str, behind: list[str] | tuple[str, ...] = ()) -> bool:
    gone = inactive_days(last_active, today)
    return (gone is None or gone >= INACTIVE_DAYS or (overall is not None and overall < AT_RISK_BELOW)
            or bool(behind))  # fmt: skip


def reasons(
    scores: dict[str, Any],
    last_active: str | None,
    today: str,
    has_resume: bool,
    mock_recent: bool,
    behind: list[str] | tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """The chips for one at-risk student: [{key, label, ...}], inactive, weak skills, resume, mock, behind on a
    course (behind: the course names, PR L4)."""
    out: list[dict[str, Any]] = []
    gone = inactive_days(last_active, today)
    if gone is None:
        out.append({"key": "inactive", "days": None, "label": "No activity yet"})
    elif gone >= INACTIVE_DAYS:
        out.append({"key": "inactive", "days": gone, "label": f"Inactive {gone} days"})
    weak = [(v, i, k) for i, k in enumerate(R.SKILLS) if _num(v := scores.get(k)) and v < WEAK_BELOW]
    for v, _, k in sorted(weak)[:WEAK_CHIPS]:
        out.append({"key": "weak", "skill": k, "score": int(v), "label": f"{R.SKILL_NAMES[k]} {int(v)}"})
    if not has_resume:
        out.append({"key": "no_resume", "label": "No resume"})
    if not mock_recent:
        out.append({"key": "mock_missed", "label": "Mock test missed"})
    for c in behind:
        out.append({"key": "behind", "course": c, "label": f"Behind on {c}"})
    return out


def urgency(overall: int | None, last_active: str | None, today: str, chips: list[dict[str, Any]]) -> int:
    gone = inactive_days(last_active, today)
    n = NEVER_ACTIVE if gone is None else min(gone, NEVER_ACTIVE) if gone >= INACTIVE_DAYS else 0
    if overall is not None and overall < AT_RISK_BELOW:
        n += AT_RISK_BELOW - overall
    keys = {c["key"] for c in chips}
    behind = sum(1 for c in chips if c["key"] == "behind")
    return n + (10 if "no_resume" in keys else 0) + (5 if "mock_missed" in keys else 0) + BEHIND_URGENCY * behind


def sort_key(row: dict[str, Any]) -> tuple:
    o = row.get("overall")
    return (-row["urgency"], o is None, o if o is not None else 0, (row.get("name") or "").casefold())


def _num(v: Any) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool)


# ---------- reminders ----------


def quiet(hour_ist: int) -> bool:
    return hour_ist >= QUIET_FROM or hour_ist < QUIET_TO


# ---------- catch-up plans ----------


def weakest(scores: dict[str, Any], n: int = 2) -> list[str]:
    """The n weakest skills: lowest score first (no score yet counts as NO_SCORE_AS, just under the at-risk line, so a
    real low score like SQL 28 comes first), ties in skill order."""
    ranked = sorted(range(len(R.SKILLS)), key=lambda i: (_score(scores.get(R.SKILLS[i])), i))
    return [R.SKILLS[i] for i in ranked[:n]]


def _score(v: Any) -> float:
    return float(v) if _num(v) else NO_SCORE_AS


TOPIC_NAMES = {"ctes": "CTEs", "di": "Data interpretation"}


def _topic_name(topic: str) -> str:
    return TOPIC_NAMES.get(topic) or topic.replace("-", " ").strip().capitalize()


def _lesson_label(lesson: str) -> str:
    parts = lesson.split("-")[1:]
    return ".".join(parts) if parts else lesson


def _spread(items: list[dict[str, str]], solved: set[str], order: list[str] | None = None) -> list[dict[str, str]]:
    """Unsolved items, Easy before Medium, taking one topic at a time in turn (topics in course order, then the rest
    in first-seen order)."""
    out: list[dict[str, str]] = []
    for level in ("easy", "medium"):
        by: dict[str, list[dict[str, str]]] = {}
        for x in items:
            if x["level"] == level and x["id"] not in solved:
                by.setdefault(x["topic"], []).append(x)
        rank = {t: i for i, t in enumerate(order or [])}
        queues = [by[t] for t in sorted(by, key=lambda t: rank.get(t, len(rank)))]
        while any(queues):
            for q in queues:
                if q:
                    out.append(q.pop(0))
    return out


def _lessons(ctx: dict[str, Any], skill: str) -> list[dict[str, Any]]:
    course = COURSE_OF[skill]
    done = ctx.get("lessons_done") or set()
    hidden = ctx.get("lessons_hidden") or set()
    return [
        {
            "skill": skill,
            "type": "lesson",
            "course": course,
            "ref": stored_id(lid),  # PR L6-SQL: saved like lesson progress, under the stored id (catalog.STORED)
            "title": f"{COURSE_NAME[course]} course: lesson {_lesson_label(lid)}",
            "path": f"/me/courses/{course}/{lid}",
        }
        for lid in (ctx.get("lessons") or {}).get(course, ())
        if lid not in done and lid not in hidden
    ]


def _problems(ctx: dict[str, Any], kind: str, skill: str) -> list[dict[str, Any]]:
    page = {"coding": "coding", "sql": "sql", "basics": "basics"}[kind]
    what = {"coding": "Coding problem", "sql": "SQL problem", "basics": "Programming basics problem"}[kind]
    out = []
    pool = (ctx.get("pools") or {}).get(kind) or []
    for p in _spread(pool, ctx.get("solved") or set(), (ctx.get("topic_order") or {}).get(kind)):
        title = f"{what}: {_topic_name(p['topic'])} ({LEVEL_NAME.get(p['level'], p['level'])})"
        out.append(
            {
                "skill": skill,
                "type": "problem",
                "kind": kind,
                "ref": p["id"],
                "title": title,
                "path": f"/me/practice/{page}/{p['id']}",
            }
        )
    return out


def _alternate(*lists: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    qs = [list(x) for x in lists]
    while any(qs):
        for q in qs:
            if q:
                out.append(q.pop(0))
    return out


def tasks_for(skill: str, ctx: dict[str, Any]) -> list[dict[str, Any]]:
    """Every task this skill could give, in the order they would be used (pure: ctx holds the content and what the
    student already did). Only nm7 pages."""
    if skill == "aptitude":
        counts = ctx.get("aptitude_solved") or {}
        topics = sorted(
            ctx.get("aptitude_topics") or [],
            key=lambda t: (counts.get(t, 0), (ctx.get("aptitude_topics") or []).index(t)),
        )
        practice = [
            {
                "skill": skill,
                "type": "aptitude_topic",
                "ref": t,
                "n": APTITUDE_ANSWERS_PER_TASK,
                "title": f"Aptitude practice: {_topic_name(t)} ({APTITUDE_ANSWERS_PER_TASK} right answers)",
                "path": f"/me/practice/aptitude/{t}",
            }
            for t in topics
        ]
        return _alternate(_lessons(ctx, skill), practice)
    if skill == "coding":
        kind = "basics" if ctx.get("new_coder") else "coding"
        return _alternate(_lessons(ctx, skill), _problems(ctx, kind, skill))
    if skill == "sql":
        return _alternate(_lessons(ctx, skill), _problems(ctx, "sql", skill))
    if skill == "resume":
        return [
            {
                "skill": skill,
                "type": "resume",
                "title": "Improve your resume and check its ATS score",
                "path": "/me/ats",
            },
            {"skill": skill, "type": "profile", "title": "Complete your Job Profile", "path": "/me/profile"},
            {
                "skill": skill,
                "type": "linkedin",
                "title": "Add your LinkedIn link to your Job Profile",
                "path": "/me/profile",
            },
        ]
    if skill == "interview":
        checks = [
            {"skill": skill, "type": "skill_check", "title": "Take a skill check", "path": "/me/skill-checks"}
            for _ in range(CAPS["skill_check"])
        ]
        notes = [
            {
                "skill": skill,
                "type": "self_review",
                "title": "Write a self-review of an interview or practice round",
                "path": "/me/feedback",
            }
            for _ in range(CAPS["self_review"])
        ]
        return _alternate(checks, notes)
    return []


def _checkpoint(skill: str, n: int) -> dict[str, Any] | None:
    """Day 7 and day 14 of an aptitude focus: a test instead of a lesson or topic."""
    if skill != "aptitude":
        return None
    if n == 7:
        return {
            "skill": skill,
            "type": "aptitude_test",
            "title": "Take an aptitude test",
            "path": "/me/practice/aptitude/test",
        }
    if n == PLAN_DAYS:
        return {"skill": skill, "type": "mock_test", "title": "Take a mock company test", "path": "/me/practice/mock"}
    return None


def build_days(skills: list[str], ctx: dict[str, Any], start: str) -> list[dict[str, Any]]:
    """The 14 days of a catch-up plan: [{n, day, daily: True, tasks: [task]}]; focus skills in turn. A skill that runs
    out of tasks gives its days to the next one (then to the remaining skills, weakest first)."""
    order = list(dict.fromkeys([*skills, *weakest(ctx.get("scores") or {}, len(R.SKILLS))]))
    queues = {k: tasks_for(k, ctx) for k in order}
    days = []
    tid = 0
    for i in range(PLAN_DAYS):
        n = i + 1
        want = skills[i % len(skills)] if skills else order[0]
        task = _checkpoint(want, n)
        if task is None:
            for k in [want, *[s for s in order if s != want]]:
                if queues.get(k):
                    task = queues[k].pop(0)
                    break
        tasks = []
        if task:
            tid += 1
            tasks.append({"id": f"t{tid}", **task})
        days.append({"n": n, "day": P.shift(start, i), "daily": True, "tasks": tasks})
    return days


def plan_doc(
    *,
    pid: str,
    kind: str,
    org_id: str,
    user_id: str,
    membership_id: str,
    group_id: str,
    scores: dict[str, Any],
    overall: int | None,
    ctx: dict[str, Any],
    start: str,
    by: str,
    at: Any,
    demo: bool = False,
) -> dict[str, Any]:
    skills = weakest(scores)
    doc = {
        "_id": pid,
        "kind": kind,
        "org_id": org_id,
        "user_id": user_id,
        "membership_id": membership_id,
        "group_id": group_id,
        "title": "14-day catch-up plan: " + " and ".join(R.SKILL_NAMES[k] for k in skills),
        "skills": skills,
        "start": start,
        "end": P.shift(start, PLAN_DAYS - 1),
        "days": build_days(skills, {**ctx, "scores": scores}, start),
        "baseline": {"overall": overall, "scores": {k: scores.get(k) for k in R.SKILLS}},
        "status": "active",
        "created_by": by,
        "created_at": at,
        "updated_at": at,
        "version": 1,
    }
    if demo:
        doc["demo"] = True
    return doc


# ---------- progress ----------


def lesson_task(task: dict[str, Any]) -> dict[str, Any]:
    """A lesson task as shown: its title and link worked out from its saved ref on read, so a plan made before SQL
    chapter 8 was renumbered (PR L6-SQL) still names and opens the lesson it meant."""
    if task.get("type") != "lesson" or not task.get("ref"):
        return task
    lid, course = public_id(task["ref"]), task.get("course") or ""
    if lid == task["ref"] or course not in COURSE_NAME:
        return task
    title = f"{COURSE_NAME[course]} course: lesson {_lesson_label(lid)}"
    return {**task, "title": title, "path": f"/me/courses/{course}/{lid}"}


def task_done(task: dict[str, Any], k: int, facts: dict[str, Any], start: str) -> bool:
    """k: this task is the k-th of its type (and topic) in the plan. facts: what the student did (plans.activity)."""
    t = task.get("type")
    if t == "lesson":
        return task.get("ref") in (facts.get("lessons") or set())
    if t == "problem":
        return task.get("ref") in (facts.get("solved") or set())
    if t == "aptitude_topic":
        days = (facts.get("aptitude") or {}).get(task.get("ref"), {})
        got = sum(n for d, n in days.items() if d >= start)
        return got >= k * int(task.get("n") or APTITUDE_ANSWERS_PER_TASK)
    if t in ("aptitude_test", "mock_test", "skill_check", "self_review", "resume", "profile", "linkedin"):
        return sum(1 for d in (facts.get("events") or {}).get(t, []) if d >= start) >= k
    return False


def progress(plan: dict[str, Any], facts: dict[str, Any], today: str) -> dict[str, Any]:
    """{pct, tasks: {done, total}, daily: {done, total}, day (1..14, or 0 before / 15 after), status, days: [...]}
    worked out now from the student's own activity."""
    start = plan["start"]
    seen: dict[tuple, int] = {}
    days_out = []
    tasks_done = tasks_total = daily_done = 0
    daily_days = facts.get("daily") or set()
    for d in plan.get("days") or []:
        items = []
        for task in d.get("tasks") or []:
            key = (task.get("type"), task.get("ref") if task.get("type") == "aptitude_topic" else None)
            seen[key] = seen.get(key, 0) + 1
            ok = task_done(task, seen[key], facts, start)
            tasks_total += 1
            tasks_done += ok
            items.append({**lesson_task(task), "done": ok})
        dd = d["day"] in daily_days
        daily_done += dd
        days_out.append({"n": d["n"], "day": d["day"], "dailyDone": dd, "tasks": items})
    total = tasks_total + len(plan.get("days") or [])
    done = tasks_done + daily_done
    if plan.get("status") == "stopped":
        status = "stopped"
    elif today > plan["end"]:
        status = "finished"
    else:
        status = "active"
    n = days_between(start, today) + 1
    return {
        "pct": round(100 * done / total) if total else 0,
        "tasks": {"done": tasks_done, "total": tasks_total},
        "daily": {"done": daily_done, "total": len(plan.get("days") or [])},
        "day": 0 if n < 1 else min(n, PLAN_DAYS + 1),
        "status": status,
        "days": days_out,
    }


def plan_view(plan: dict[str, Any], prog: dict[str, Any], org_name: str | None = None) -> dict[str, Any]:
    """A plan as the student and staff see it."""
    out = {
        "id": plan["_id"],
        "kind": plan.get("kind", "catchup"),
        "title": plan.get("title", ""),
        "skills": [{"key": k, "name": R.SKILL_NAMES.get(k, k)} for k in plan.get("skills") or []],
        "start": plan["start"],
        "end": plan["end"],
        "status": prog["status"],
        "pct": prog["pct"],
        "tasks": prog["tasks"],
        "daily": prog["daily"],
        "day": prog["day"],
        "days": prog["days"],
        "dailyPath": DAILY_PATH,
    }
    if org_name is not None:
        out["from"] = org_name
    return out


def plan_short(plan: dict[str, Any], prog: dict[str, Any]) -> dict[str, Any]:
    """The list's plan column: id, pct, day, status, end."""
    return {
        "id": plan["_id"],
        "kind": plan.get("kind", "catchup"),
        "pct": prog["pct"],
        "day": prog["day"],
        "status": prog["status"],
        "end": plan["end"],
    }


def today_tasks(view: dict[str, Any], today: str) -> dict[str, Any] | None:
    """The plan's day for `today` (for Daily practice): {n, day, dailyDone, tasks} or None outside the 14 days."""
    return next((d for d in view.get("days") or [] if d["day"] == today), None)
