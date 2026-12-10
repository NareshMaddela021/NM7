"""The college Dashboard's reports (Plan C, C5): pure rules, no database. app/college/reports.py loads the students
(only through readiness.consenting_students) and their records, then these functions shape the CSV rows, the NAAC /
NIRF-friendly stats, the top performers and the weekly email's numbers.

- Student CSV: one row per consenting student in the view. Every text cell goes through csv_safe, so a cell that
  starts with = + - @ (or a tab / carriage return) is quoted and never runs as a spreadsheet formula.
- Stats: aggregate counts only (no names): students sharing against the plan's seats, active this week, readiness by
  band and by department, placement-ready count and percentage, practice activities completed and plans given. They
  are nm7 activity data, not official placement figures, and every place that shows them says so.
- Top performers: the highest Overall readiness (then total points, then name) among students with an Overall score.
- Weekly email: once per college per ISO week, from Monday 09:00 IST, only between 09:00 and 21:00 IST and only on
  Monday to Wednesday (a missed Monday is caught up, a late-week email is not sent). Counts, the change from last
  week's email, the top 3 departments by average readiness and the names (no scores) of the top performers.
"""

from datetime import datetime, timedelta
from typing import Any

from app.college import dashboard_rules as D
from app.college import readiness_rules as R
from app.core.exports import csv_safe
from app.core.time import IST

CSV_HEAD = (
    "Name", "Department", "Batch", "Group", "nm7 ID", *(R.SKILL_NAMES[k] for k in R.SKILLS), "Overall", "Band",
    "Total points", "Points this week", "Last active", "At-risk reasons", "Catch-up plan", "Drive prep sprints",
)  # fmt: skip
NOTE = "nm7 activity data (practice on Nm7 by students who share with the college), not official placement figures."
TOP = 5  # top performers in the PDF
EMAIL_TOP = 3  # names in the weekly email, and departments
WEEKLY_FROM_HOUR = 9  # Monday 09:00 IST
WEEKLY_TO_HOUR = 21  # never at night
WEEKLY_LAST_DAY = 2  # Monday (0) to Wednesday (2)
BAND_ORDER = (*(key for _, key, _ in R.BANDS), R.NO_DATA[0])
BAND_LABELS = {key: label for _, key, label in R.BANDS} | {R.NO_DATA[0]: R.NO_DATA[1]}
CHANGE_KEYS = ("joined", "active", "ready", "atRisk", "weekPoints")


def pct(n: int, of: int) -> int:
    return round(100 * n / of) if of else 0


def cell(v: Any) -> Any:
    """One CSV cell: None as empty, text made formula-safe."""
    if v is None:
        return ""
    return csv_safe(v) if isinstance(v, str) else v


def plan_text(plan: tuple[dict[str, Any], dict[str, Any]] | None) -> str:
    """The student's latest catch-up plan from this college: "45% done, day 6 of 14" (or finished / stopped)."""
    if not plan:
        return ""
    p, prog = plan
    if prog["status"] == "active":
        return f"{prog['pct']}% done, day {max(1, prog['day'])} of {len(p.get('days') or [])}"
    return f"{prog['pct']}% done, {prog['status']}"


def sprint_text(items: list[tuple[dict[str, Any], dict[str, Any]]]) -> str:
    """The student's drive prep sprints: "TCS, drive 2027-01-10: 40% done, behind; …"."""
    out = []
    for s, prog in items:
        out.append(
            f"{s['company']}, drive {s['drive_date']}: {prog['pct']}% done" + (", behind" if prog["behind"] else "")
        )
    return "; ".join(out)


def student_row(f: dict[str, Any], chips: list[dict[str, Any]], nm7_id: str | None,
                plan: tuple[dict[str, Any], dict[str, Any]] | None,
                sprints: list[tuple[dict[str, Any], dict[str, Any]]]) -> list[Any]:  # fmt: skip
    """One CSV row. f: atrisk.facts() for the student; chips: their at-risk reasons ([] when not at risk)."""
    p = f["person"]
    snap = f["snap"] or {}
    scores = snap.get("scores") or {}
    _, label = R.band(f["overall"])
    row = [
        p.get("name", ""),
        " ".join(str(p.get("branch") or "").split()),
        p.get("batch"),
        p.get("group", ""),
        nm7_id,
        *(scores.get(k) for k in R.SKILLS),
        f["overall"],
        label,
        int((snap.get("points") or {}).get("total") or 0),
        f["weekPoints"],
        f["lastActive"] or "Never",
        "; ".join(c["label"] for c in chips),
        plan_text(plan),
        sprint_text(sprints),
    ]
    return [cell(v) for v in row]


def sort_rows(fs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Department, then name (a register-like order)."""
    return sorted(fs, key=lambda f: (D.norm(f["person"].get("branch")) or "~", D.norm(f["person"].get("name"))))


def top_performers(fs: list[dict[str, Any]], n: int = TOP) -> list[dict[str, Any]]:
    """The students with the highest Overall (then total points, then name). fs: dashboard_rules.facts() rows with the
    person's name and department added as `name` and `branch`."""
    scored = [f for f in fs if f["overall"] is not None]
    pts = lambda f: int(((f["snap"] or {}).get("points") or {}).get("total") or 0)  # noqa: E731
    scored.sort(key=lambda f: (-f["overall"], -pts(f), D.norm(f.get("name"))))
    return [{"name": f.get("name") or "", "dept": f["branch"] or D.NO_DEPT, "overall": f["overall"], "points": pts(f)}
            for f in scored[:n]]  # fmt: skip


def stats(fs: list[dict[str, Any]], seats: int | None, acts: dict[str, int]) -> dict[str, Any]:
    """Aggregate counts only, for NAAC / NIRF-style reports. fs: dashboard_rules.facts() rows; acts: practice
    activities and plans counted by reports.py."""
    joined = len(fs)
    bands = {k: 0 for k in BAND_ORDER}
    for f in fs:
        bands[R.band(f["overall"])[0]] += 1
    by: dict[str, list[dict[str, Any]]] = {}
    names: dict[str, str] = {}
    for f in fs:
        key = f["branch"].casefold()
        names.setdefault(key, f["branch"] or D.NO_DEPT)
        by.setdefault(key, []).append(f)
    keys = sorted((k for k in by if k), key=lambda k: names[k].casefold()) + ([""] if "" in by else [])
    depts = []
    for k in keys:
        rows = by[k]
        scored = [f["overall"] for f in rows if f["overall"] is not None]
        ready = sum(1 for o in scored if o >= R.BANDS[0][0])
        depts.append({
            "dept": names[k], "students": len(rows), "active": sum(1 for f in rows if f["active"]), "ready": ready,
            "readyPct": pct(ready, len(rows)), "avg": round(sum(scored) / len(scored)) if scored else None,
        })  # fmt: skip
    active = sum(1 for f in fs if f["active"])
    return {
        "students": joined,
        "seats": seats,
        "active": active,
        "activePct": pct(active, joined),
        "ready": bands["ready"],
        "readyPct": pct(bands["ready"], joined),
        "bands": [{"key": k, "label": BAND_LABELS[k], "n": bands[k], "pct": pct(bands[k], joined)} for k in BAND_ORDER],
        "departments": depts,
        "activities": acts,
        "note": NOTE,
    }


def stats_rows(s: dict[str, Any], label: str) -> list[list[Any]]:
    """The stats CSV: a title line, the note, the measures, then the department table (numbers only)."""
    a = s["activities"]
    rows: list[list[Any]] = [
        [cell(label)],
        [NOTE],
        [],
        ["Measure", "Value"],
        ["Students sharing with the college", s["students"]],
        ["Licence seats", "" if s["seats"] is None else s["seats"]],
        ["Active this week (practised in the last 7 days)", s["active"]],
        ["Active this week %", s["activePct"]],
        ["Placement-ready (Overall 75+)", s["ready"]],
        ["Placement-ready %", s["readyPct"]],
        *[[f"Readiness: {b['label']}", b["n"]] for b in s["bands"]],
        ["Practice activities completed, last 30 days", a["recent"]],
        ["Practice activities completed, this academic year", a["year"]],
        ["Student practice days, this academic year", a["days"]],
        ["Catch-up plans given, this academic year", a["plans"]],
        ["Drive prep sprint places, this academic year", a["sprints"]],
        [],
        ["Department", "Students", "Active this week", "Placement-ready", "Placement-ready %", "Average readiness"],
    ]
    for d in s["departments"]:
        rows.append([cell(d["dept"]), d["students"], d["active"], d["ready"], d["readyPct"],
                     "" if d["avg"] is None else d["avg"]])  # fmt: skip
    return rows


# ---------- the weekly email ----------


def week_key(t: datetime) -> str:
    c = t.astimezone(IST).isocalendar()
    return f"{c.year}-W{c.week:02d}"


def weekly_due(t: datetime) -> str | None:
    """This ISO week's key when the weekly email may go out now (Monday 09:00 IST or later, Monday to Wednesday,
    09:00 to 21:00 IST), else None."""
    i = t.astimezone(IST)
    if i.weekday() > WEEKLY_LAST_DAY or not (WEEKLY_FROM_HOUR <= i.hour < WEEKLY_TO_HOUR):
        return None
    return week_key(t)


def last_week(t: datetime) -> str:
    return week_key(t - timedelta(days=7))


def changes(now_: dict[str, Any], before: dict[str, Any] | None) -> dict[str, int | None]:
    """This week's numbers against last week's email (None: no email last week to compare with)."""
    out: dict[str, int | None] = {}
    for k in CHANGE_KEYS:
        out[k] = None if not before or before.get(k) is None or now_.get(k) is None else now_[k] - before[k]
    out["avg"] = now_.get("avgChange")  # the same students now against a week ago (the Dashboard's rule)
    return out


def top_departments(grid: dict[str, Any], n: int = EMAIL_TOP) -> list[dict[str, Any]]:
    """The departments with the highest average Overall (named departments with 3+ students with a score)."""
    rows = [r for r in grid["rows"] if r["filter"] and r["cells"]["overall"]["score"] is not None
            and r["cells"]["overall"]["n"] >= D.SMALL_GROUP]  # fmt: skip
    # a department with fewer than 3 scored students is left out: its average would be one person's score
    rows.sort(key=lambda r: (-r["cells"]["overall"]["score"], -r["n"], r["dept"].casefold()))
    return [{"dept": r["dept"], "avg": r["cells"]["overall"]["score"], "n": r["n"]} for r in rows[:n]]


def weekly_summary(dash: dict[str, Any], before: dict[str, Any] | None, top: list[dict[str, Any]]) -> dict[str, Any]:
    """What the weekly email says: counts, changes, top departments, top performers' names (no scores)."""
    n = dash["numbers"]
    return {
        "numbers": {k: n[k] for k in ("joined", "seats", "active", "avg", "ready", "atRisk", "weekPoints")},
        "changes": changes(n, before),
        "departments": top_departments(dash["grid"]),
        "names": [t["name"] for t in top[:EMAIL_TOP] if t["name"]],
    }


def change_words(v: int | None, unit: str = "") -> str:
    if v is None:
        return ""
    if v == 0:
        return " (same as last week)"
    return f" ({'up' if v > 0 else 'down'} {abs(v)}{unit} from last week)"


def email_lines(s: dict[str, Any]) -> list[str]:
    """The weekly email's lines (plain words, counts only)."""
    n, c = s["numbers"], s["changes"]
    lines = [
        f"Students sharing with the college: {n['joined']}"
        + (f" of {n['seats']} seats" if n["seats"] else "")
        + change_words(c["joined"]),
        f"Active this week: {n['active']} ({pct(n['active'], n['joined'])}%)" + change_words(c["active"]),
        "Average readiness: "
        + ("not enough data yet" if n["avg"] is None else f"{n['avg']}/100")
        + change_words(c["avg"]),
        f"Placement-ready (Overall 75+): {n['ready']}" + change_words(c["ready"]),
        f"At risk (below 40, or inactive 7+ days): {n['atRisk']}" + change_words(c["atRisk"]),
        f"Points this week: {n['weekPoints']:,}" + change_words(c["weekPoints"]),
    ]
    if s["departments"]:
        lines.append("Top departments by average readiness: "
                     + ", ".join(f"{d['dept']} ({d['avg']})" for d in s["departments"]))  # fmt: skip
    if s["names"]:
        lines.append("Top performers: " + ", ".join(s["names"]))
    return lines
