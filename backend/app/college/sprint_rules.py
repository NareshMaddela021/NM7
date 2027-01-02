"""Drive prep sprints (Plan C, C4): the rules with no database (app/college/sprints.py loads, checks and saves).

A sprint is a plan of daily tasks a college gives a batch or group before a company's campus drive. The company name
is only a label for the drive (no logo, no link to the company, no implied partnership). Every task opens an nm7
page (TASK_LINKS): nm7 Courses, aptitude practice, mock company tests (the company's own pattern-style test when the
mock catalog has one, else the General campus test), coding, Programming basics and SQL practice, interview practice
and the resume / ATS check. Never an outside site.

Length: 30 days, ending the day before the drive. A drive more than 30 days away starts the plan 30 days before it;
a sooner drive gets a shorter plan (from today), at least MIN_DAYS days. A drive under MIN_DAYS days away, in the
past or more than MAX_AHEAD days away is refused.

Steps (milestones): four, in order, sized 7 / 8 / 7 / 8 of 30 (scaled to the plan's length, each at least 1 day):
Aptitude basics, Coding and SQL, Mock test, Interview and resume. Each step's last day is its checkpoint task.

Progress, from existing activity only (nothing new is recorded): a task is done when the student has a day with an
activity of the task's kind on or after the sprint's start (each active day of a kind completes the earliest open
task of that kind, so working ahead counts). Progress % = done tasks / all tasks. Due = tasks dated before today.
Overdue = due tasks not done. Behind = BEHIND_AFTER (2) or more overdue tasks (one missed day is not "behind").
"""

from datetime import date
from typing import Any

KIND = "sprint"  # the plan kind (C3's catch-up plans use "catchup")
MAX_DAYS = 30
MIN_DAYS = 7
MAX_AHEAD = 365
BEHIND_AFTER = 2
COMPANIES = ("TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini")
GENERAL_MOCK = "general-campus"

# the kinds of task, and the activity that completes one (sprints.activity_days reads these)
KINDS = ("aptitude", "coding", "sql", "mock", "course", "interview", "resume")

# every page a task may open (nm7 only)
TASK_LINKS = frozenset({
    "/me/courses/ag", "/me/courses/aptitude", "/me/courses/da", "/me/courses/dsa", "/me/courses/ge", "/me/courses/js",
    "/me/courses/excel", "/me/courses/pb", "/me/courses/pe", "/me/courses/pm", "/me/courses/py", "/me/courses/sql",
    "/me/courses/dl", "/me/courses/ml", "/me/courses/nl", "/me/courses/mlops",
    "/me/courses/st",
    "/me/practice/aptitude",
    "/me/practice/aptitude/test", "/me/practice/mock", "/me/practice/coding", "/me/practice/basics",
    "/me/practice/sql", "/me/simple/practice", "/me/jobs", "/me/ats", "/me/resumes",
})  # fmt: skip

# (key, step title, weight of 30)
STEPS = (
    ("aptitude", "Aptitude basics", 7),
    ("coding", "Coding and SQL", 8),
    ("mock", "Mock test", 7),
    ("interview", "Interview and resume", 8),
)

MOCK = "{mock}"  # replaced by the mock test's name
# per step: the tasks in turn (kind, title, link, minutes), and the checkpoint on its last day
ROTATION: dict[str, list[tuple[str, str, str, int]]] = {
    "aptitude": [
        ("course", "Aptitude course: the next lesson", "/me/courses/aptitude", 20),
        ("aptitude", "Aptitude practice: 10 questions on one topic", "/me/practice/aptitude", 20),
        ("aptitude", "Aptitude practice: 10 questions on a new topic", "/me/practice/aptitude", 20),
    ],
    "coding": [
        ("coding", "Coding practice: solve 1 problem", "/me/practice/coding", 30),
        ("sql", "SQL practice: solve 2 problems", "/me/practice/sql", 25),
        ("course", "DSA course: the next lesson", "/me/courses/dsa", 20),
        ("coding", "Programming basics: solve 2 problems", "/me/practice/basics", 20),
        ("course", "SQL course: the next lesson", "/me/courses/sql", 20),
    ],
    "mock": [
        ("mock", f"Mock test: {MOCK}", "/me/practice/mock", 60),
        ("aptitude", "Aptitude practice: the topics your mock report shows as weak", "/me/practice/aptitude", 20),
        ("coding", "Coding practice: solve 1 problem", "/me/practice/coding", 30),
        ("sql", "SQL practice: solve 2 problems", "/me/practice/sql", 25),
        ("aptitude", "Timed aptitude test", "/me/practice/aptitude/test", 30),
        ("coding", "Coding practice: solve 1 problem", "/me/practice/coding", 30),
    ],
    "interview": [
        ("resume", "Resume: run the ATS check and fix the top issue", "/me/ats", 20),
        ("interview", "Interview practice: answer the 5 common questions", "/me/simple/practice", 20),
        ("resume", "Resume: update your projects and skills", "/me/resumes", 20),
        ("interview", "Interview practice: a saved job's interview questions", "/me/jobs", 25),
    ],
}
CHECKPOINT = {
    "aptitude": ("aptitude", "Checkpoint: timed aptitude test", "/me/practice/aptitude/test", 30),
    "coding": ("coding", "Checkpoint: solve 1 coding problem and 1 SQL problem", "/me/practice/coding", 40),
    "mock": ("mock", f"Checkpoint: mock test: {MOCK}", "/me/practice/mock", 60),
    "interview": ("interview", "Checkpoint: answer the 5 common questions again", "/me/simple/practice", 20),
}


class PlanError(ValueError):
    """A drive date the plan can't fit: code is too_soon, past or too_far."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _d(day: str) -> date:
    return date.fromisoformat(day)


def _shift(day: str, n: int) -> str:
    return date.fromordinal(_d(day).toordinal() + n).isoformat()


def gap(a: str, b: str) -> int:
    """Days from a to b."""
    return _d(b).toordinal() - _d(a).toordinal()


def clean_company(name: str) -> str:
    """The label as typed (spaces tidied); a preset keeps its own spelling (any case)."""
    n = " ".join(str(name or "").split())[:60]
    for c in COMPANIES:
        if n.casefold() == c.casefold():
            return c
    return n


def mock_for(company: str, catalog: dict[str, dict[str, Any]]) -> dict[str, str]:
    """{id, name} of the company's own mock test in nm7's catalog, else the General campus test."""
    key = company.casefold()
    for tid, t in catalog.items():
        c = str(t.get("company") or "").casefold()
        if c and (key == c or key.startswith(c + " ")):
            return {"id": tid, "name": t.get("name") or tid}
    g = catalog.get(GENERAL_MOCK) or {}
    return {"id": GENERAL_MOCK, "name": g.get("name") or "General campus test"}


def window(today: str, drive: str, start: str | None = None) -> tuple[str, int]:
    """(first day, number of days) for a drive on `drive`. `start`: an existing sprint's first day, kept once it has
    begun (so progress carries on after an edit)."""
    ahead = gap(today, drive)
    if ahead <= 0:
        raise PlanError("past")
    if ahead > MAX_AHEAD:
        raise PlanError("too_far")
    if start and start <= today:
        first = start
    else:
        first = today if ahead <= MAX_DAYS else _shift(drive, -MAX_DAYS)
    length = min(MAX_DAYS, gap(first, drive))
    if length < MIN_DAYS:
        raise PlanError("too_soon")
    return first, length


def step_lengths(length: int, weights: list[int] | None = None) -> list[int]:
    """The steps' days for a plan of `length` days (largest remainder of the weights, 7 / 8 / 7 / 8 unless given, each
    at least 1)."""
    weights = weights or [w for _, _, w in STEPS]
    total = sum(weights)
    raw = [length * w / total for w in weights]
    out = [max(1, int(r)) for r in raw]
    order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - int(raw[i])), i))
    i = 0
    while sum(out) < length:
        out[order[i % len(order)]] += 1
        i += 1
    while sum(out) > length:  # only when many steps were raised to 1
        j = max(range(len(out)), key=lambda k: out[k])
        out[j] -= 1
    return out


def default_steps() -> list[tuple[str, str, int, list[tuple[str, str, str, int]], tuple[str, str, str, int]]]:
    """nm7's standard plan as steps: (key, title, weight, rotation, checkpoint)."""
    return [(key, title, w, ROTATION[key], CHECKPOINT[key]) for key, title, w in STEPS]


def plan(start: str, length: int, mock: dict[str, str], steps: list[tuple] | None = None) -> dict[str, Any]:
    """{days: [{day, date, week, step, kind, title, link, minutes, milestone}], milestones: [{day, date, step, n,
    title}]} for `length` days from `start`. steps: another plan's steps (a company prep pack's four weeks,
    app/prep/rules.sprint_steps), else nm7's standard plan."""
    steps = steps or default_steps()
    days: list[dict[str, Any]] = []
    milestones: list[dict[str, Any]] = []
    n = 0
    sizes = step_lengths(length, [w for _, _, w, _, _ in steps])
    for s, ((key, title, _, rotation, checkpoint), size) in enumerate(zip(steps, sizes, strict=True)):
        for i in range(size):
            last = i == size - 1
            kind, text, link, minutes = checkpoint if last else rotation[i % len(rotation)]
            n += 1
            day = _shift(start, n - 1)
            days.append({
                "day": n, "date": day, "week": (n - 1) // 7 + 1, "step": key, "kind": kind,
                "title": text.replace(MOCK, mock["name"]), "link": link, "minutes": minutes,
                "milestone": title if last else None,
            })  # fmt: skip
            if last:
                milestones.append({"day": n, "date": day, "step": key, "n": s + 1, "title": title})
    return {"days": days, "milestones": milestones}


def status(days: list[dict[str, Any]], today: str) -> str:
    if not days or today < days[0]["date"]:
        return "upcoming"
    return "finished" if today > days[-1]["date"] else "running"


def next_milestone(milestones: list[dict[str, Any]], today: str) -> dict[str, Any] | None:
    return next((m for m in milestones if m["date"] >= today), None)


def progress(days: list[dict[str, Any]], acts: dict[str, set[str]], today: str) -> dict[str, Any]:
    """One student's progress on a plan. acts = {kind: {IST days with an activity of that kind}}."""
    if not days:
        return {"pct": 0, "done": 0, "total": 0, "due": 0, "overdue": 0, "behind": False, "doneDays": []}
    first, last = days[0]["date"], days[-1]["date"]
    end = min(today, last)
    done: set[int] = set()
    for kind in KINDS:
        tasks = [d for d in days if d["kind"] == kind]
        if not tasks:
            continue
        n = len({a for a in acts.get(kind, ()) if first <= a <= end})
        done |= {d["day"] for d in tasks[:n]}
    due = [d for d in days if d["date"] < today]
    overdue = sum(1 for d in due if d["day"] not in done)
    return {
        "pct": round(100 * len(done) / len(days)),
        "done": len(done),
        "total": len(days),
        "due": len(due),
        "overdue": overdue,
        "behind": overdue >= BEHIND_AFTER,
        "doneDays": sorted(done),
    }


def today_task(days: list[dict[str, Any]], acts: dict[str, set[str]], today: str) -> dict[str, Any] | None:
    """Today's task, with done = an activity of its kind today."""
    for d in days:
        if d["date"] == today:
            return {**{k: d[k] for k in ("day", "date", "kind", "title", "link", "minutes", "milestone")},
                    "done": today in acts.get(d["kind"], set())}  # fmt: skip
    return None


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Assigned, average % and behind for a sprint from its students' progress rows."""
    n = len(rows)
    return {
        "assigned": n,
        "avgProgress": round(sum(r["pct"] for r in rows) / n) if n else None,
        "behind": sum(1 for r in rows if r["behind"]),
    }


def rules() -> dict[str, Any]:
    return {"maxDays": MAX_DAYS, "minDays": MIN_DAYS, "maxAhead": MAX_AHEAD, "behindAfter": BEHIND_AFTER,
            "companies": list(COMPANIES), "steps": [{"key": k, "title": t} for k, t, _ in STEPS]}  # fmt: skip
