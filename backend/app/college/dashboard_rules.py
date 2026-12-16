"""The college Dashboard's readiness parts (Plan C, C2): pure rules, no database. app/college/dashboard.py loads the
students (only through readiness.consenting_students) and their snapshots, then these functions work out the numbers.

Per student ("facts"): the latest snapshot on or before today, Overall a week ago (the latest snapshot on or before
today - 7), the last active day and the points earned this week.
- Last active: the latest day with a practice activity (points ledger), or, from a snapshot whose activity streak was
  above 0, the day before that snapshot (a streak counts today or yesterday). Active this week = active in the last 7
  days (today included); "inactive 7+ days" is the rest, never active included.
- Points this week (Monday to today, IST, as everywhere on Nm7): the points ledger now, or this week's snapshot if
  that says more (seeded demo students have snapshots only).

Numbers: students joined (the consenting students in the view) against the plan's member seats; active this week;
average Overall readiness /100 (students with an Overall score) with its change over the week (the same students, now
against a week ago); placement-ready (Overall 75+); at risk (Overall under 40, or inactive 7+ days, or behind on a
course the college gave with a deadline, PR L4: the at-risk list's rule); points this week.

Ready bar: one place per student, at risk first (under 40 or inactive 7+ days), then Ready 75+, Almost 60-74, Needs
work 40-59; active students without an Overall score yet are "Not enough data" (shown neutrally).

Department x skill grid: per department (branch), the average score of each skill and of Overall over the students who
have that score; no such student: "Not enough data". Avg points: the average all-time points of students with a
snapshot. A "Not given" row collects students without a branch; an "All departments" row closes the grid.

Trend: 8 weekly points (today and every 7 days back): the average Overall of the students' latest snapshot on or
before each point (within the 8 weeks read).

Small groups: no small-group rule exists in the college code (staff already see named students), so a view with fewer
than SMALL_GROUP students keeps every number and only says so (`small`).
"""

from typing import Any

from app.college import readiness_rules as R
from app.seek import points_rules as P

INACTIVE_DAYS = 7
TREND_WEEKS = 8
SMALL_GROUP = 3
AT_RISK_BELOW = 40
NO_DEPT = "Not given"
ALL_DEPTS = "All departments"
STATUSES = (("ready", "Ready"), ("almost", "Almost"), ("needs_work", "Needs work"), ("at_risk", "At risk"),
            ("no_data", "Not enough data"))  # fmt: skip
GRID_COLUMNS = (*R.SKILLS, "overall")


def norm(s: Any) -> str:
    return " ".join(str(s or "").split()).casefold()


def apply_filters(rows: list[dict[str, Any]], batch: int | None = None, dept: str = "") -> list[dict[str, Any]]:
    """The students of this batch (passing year) and department (branch, any case / spacing); empty: all."""
    out = rows
    if batch is not None:
        out = [r for r in out if r.get("batch") == batch]
    if norm(dept):
        out = [r for r in out if norm(r.get("branch")) == norm(dept)]
    return out


def options(rows: list[dict[str, Any]]) -> dict[str, list[Any]]:
    """The batches and departments the picker offers (from the students in the group view, before batch / dept)."""
    depts: dict[str, str] = {}
    for r in rows:
        b = " ".join(str(r.get("branch") or "").split())
        if b:
            depts.setdefault(b.casefold(), b)
    return {
        "batches": sorted({r["batch"] for r in rows if isinstance(r.get("batch"), int)}),
        "departments": sorted(depts.values(), key=str.casefold),
    }


def last_active(live: dict[str, int], snaps: list[dict[str, Any]], today: str) -> str | None:
    """The latest active day: live = {day: points} of days with an activity; snaps = stored snapshots."""
    days = [d for d in live if d <= today]
    days += [P.shift(s["day"], -1) for s in snaps if int(s.get("streak") or 0) > 0 and s.get("day")]
    days = [d for d in days if d <= today]
    return max(days) if days else None


def is_active(last: str | None, today: str) -> bool:
    return bool(last) and last > P.shift(today, -INACTIVE_DAYS)


def week_points(live: dict[str, int], snap: dict[str, Any] | None, today: str) -> int:
    monday = P.monday(today)
    now_ = sum(int(v or 0) for d, v in live.items() if monday <= d <= today)
    this_week = bool(snap) and snap.get("day", "") >= monday
    snap_week = int((snap.get("points") or {}).get("week") or 0) if this_week else 0
    return max(now_, snap_week)


def overall_on(snaps: list[dict[str, Any]], day: str) -> int | None:
    """Overall of the latest snapshot on or before `day` (snaps oldest first)."""
    got = None
    for s in snaps:
        if s.get("day", "") <= day:
            got = s
    return got.get("overall") if got else None


def facts(person: dict[str, Any], snap: dict[str, Any] | None, history: list[dict[str, Any]], live: dict[str, int],
          today: str, behind: list[str] | None = None) -> dict[str, Any]:  # fmt: skip
    """One student's numbers for the dashboard (behind: the courses they are behind on, PR L4)."""
    last = last_active(live, [*history, *([snap] if snap else [])], today)
    return {
        "user_id": person["user_id"],
        "branch": " ".join(str(person.get("branch") or "").split()),
        "snap": snap,
        "overall": (snap or {}).get("overall"),
        "weekAgo": overall_on(history, P.shift(today, -7)),
        "lastActive": last,
        "active": is_active(last, today),
        "weekPoints": week_points(live, snap, today),
        "behind": list(behind or []),
    }


def status(f: dict[str, Any]) -> str:
    o = f["overall"]
    if not f["active"] or (o is not None and o < AT_RISK_BELOW) or f.get("behind"):
        return "at_risk"
    if o is None:
        return "no_data"
    return {"ready": "ready", "on_track": "almost"}.get(R.band(o)[0], "needs_work")


def _mean(vals: list[float]) -> float | None:
    return sum(vals) / len(vals) if vals else None


def _round(v: float | None) -> int | None:
    return None if v is None else int(v + 0.5) if v >= 0 else -int(-v + 0.5)


def numbers(fs: list[dict[str, Any]], seats: int | None) -> dict[str, Any]:
    scored = [f["overall"] for f in fs if f["overall"] is not None]
    pairs = [(f["overall"], f["weekAgo"]) for f in fs if f["overall"] is not None and f["weekAgo"] is not None]
    change = _mean([a - b for a, b in pairs])
    return {
        "joined": len(fs),
        "seats": seats,
        "active": sum(1 for f in fs if f["active"]),
        "avg": _round(_mean(scored)),
        "avgOf": len(scored),
        "avgChange": _round(change),
        "ready": sum(1 for o in scored if o >= R.BANDS[0][0]),
        "atRisk": sum(1 for f in fs if status(f) == "at_risk"),
        "weekPoints": sum(f["weekPoints"] for f in fs),
    }


def bar(fs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts = {k: 0 for k, _ in STATUSES}
    for f in fs:
        counts[status(f)] += 1
    return [{"key": k, "label": label, "n": counts[k]} for k, label in STATUSES]


def _cell(vals: list[int]) -> dict[str, Any]:
    score = _round(_mean(vals))
    b, label = R.band(score)
    return {"score": score, "band": b, "label": label, "n": len(vals)}


def _row(dept: str, fs: list[dict[str, Any]]) -> dict[str, Any]:
    cells = {}
    for k in GRID_COLUMNS:
        if k == "overall":
            vals = [f["overall"] for f in fs if f["overall"] is not None]
        else:
            vals = [((f["snap"] or {}).get("scores") or {}).get(k) for f in fs]
            vals = [v for v in vals if isinstance(v, int | float) and not isinstance(v, bool)]
        cells[k] = _cell(vals)
    pts = [int(((f["snap"] or {}).get("points") or {}).get("total") or 0) for f in fs if f["snap"]]
    return {"dept": dept, "n": len(fs), "cells": cells, "points": _round(_mean(pts))}


def grid(fs: list[dict[str, Any]]) -> dict[str, Any]:
    by: dict[str, list[dict[str, Any]]] = {}
    names: dict[str, str] = {}
    for f in fs:
        key = f["branch"].casefold()
        names.setdefault(key, f["branch"])
        by.setdefault(key, []).append(f)
    keys = sorted((k for k in by if k), key=lambda k: names[k].casefold())
    rows = [{**_row(names[k], by[k]), "filter": names[k]} for k in keys]
    if "" in by:
        rows.append({**_row(NO_DEPT, by[""]), "filter": None})
    return {
        "columns": [{"key": k, "name": R.SKILL_NAMES.get(k, "Overall")} for k in GRID_COLUMNS],
        "rows": rows,
        "total": {**_row(ALL_DEPTS, fs), "filter": None} if fs else None,
    }


def trend(history: dict[str, list[dict[str, Any]]], uids: list[str], today: str) -> list[dict[str, Any]]:
    out = []
    for k in range(TREND_WEEKS - 1, -1, -1):
        day = P.shift(today, -7 * k)
        vals = [o for u in uids if (o := overall_on(history.get(u, []), day)) is not None]
        avg = _mean(vals)
        out.append({"day": day, "avg": None if avg is None else round(avg, 1), "n": len(vals)})
    return out


def rules() -> dict[str, Any]:
    return {
        "bands": [{"from": low, "band": key, "label": label} for low, key, label in R.BANDS],
        "atRiskBelow": AT_RISK_BELOW,
        "inactiveDays": INACTIVE_DAYS,
        "trendWeeks": TREND_WEEKS,
        "smallGroup": SMALL_GROUP,
    }


def dashboard(people: list[dict[str, Any]], snaps: dict[str, dict[str, Any]], history: dict[str, list[dict[str, Any]]],
              live: dict[str, dict[str, int]], today: str, seats: int | None,
              behind: dict[str, list[str]] | None = None) -> dict[str, Any]:  # fmt: skip
    """Everything the readiness parts show, for these (already filtered, consenting) students."""
    behind = behind or {}
    fs = [facts(p, snaps.get(p["user_id"]), history.get(p["user_id"], []), live.get(p["user_id"], {}), today,
                behind.get(p["user_id"])) for p in people]  # fmt: skip
    return {
        "numbers": numbers(fs, seats),
        "bar": bar(fs),
        "grid": grid(fs),
        "trend": trend(history, [p["user_id"] for p in people], today),
        "small": 0 < len(fs) < SMALL_GROUP,
    }
