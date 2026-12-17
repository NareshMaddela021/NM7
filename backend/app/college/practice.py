"""Student practice for coordinators (PR E; the `practice_insights` feature, Campus plan). The rules are in
app/college/practice_rules.py; this module checks who may look, loads the records and writes the Activity log.

  GET /api/org/{org_id}/practice-insights?group=                  overview, combined grid, weakest topics, mocks
  GET /api/org/{org_id}/practice-insights/students?group=&q=&branch=&status=&sort=&page=&size=
  GET /api/org/{org_id}/practice-insights/students.csv?(same filters, no paging)

Who may look (server-side, every request): staff of this college organization through the Scope (app/orgs/scope.py;
anyone else gets 404), only while the feature is on (else 404, like any switched-off college feature), only for a
college or institute, and only owners, coordinators and Nm7 admins: a viewer (view and print only) gets 403. A
coordinator limited to some groups sees only those groups. The CSV needs the "export" right.

Who is shown: active members who agreed to share with the college (left, rejected and not-consenting members never
appear), one row per person even when they are in two groups.

Practice data only, read from the practice records (points_days, aptitude_answers, coding_progress, mock_attempts,
and lesson_progress for nm7 Courses: which lessons a student finished and the Try it runs it took, already counted
in their practice points): never resumes, applications, email addresses or phone numbers, and never code or answers.

Activity log: opening the page writes "practice_view" (at most once per person per organization every 30 minutes,
so paging and filters don't flood the log) and every CSV download writes "practice_export" with the row count.
Nothing else is stored: no new collection, so no new retention, export or erase entry (the audit log keeps its own).

Batches can be large: members are read up to MAX_STUDENTS, the records with aggregations in chunks of CHUNK people,
the activity streak from the last STREAK_DAYS days only, and the table is paged (at most 100 rows a page).
"""

from datetime import timedelta
from functools import cache
from typing import Any, Literal

from fastapi import APIRouter, Query, Request, Response

from app.college import joinrules as J
from app.college import practice_rules as R
from app.college.common import branch_key, log, org_with, scoped_groups
from app.college.invite_proof import apply_invites
from app.core.db import (
    APTITUDE_ANSWERS,
    AUDIT_LOG,
    CODING_PROGRESS,
    DB,
    LESSON_PROGRESS,
    MEMBERSHIPS,
    MOCK_ATTEMPTS,
    POINTS_DAYS,
    USERS,
)
from app.core.errors import ApiError
from app.core.exports import CSV_BOM
from app.core.time import now
from app.lessons.catalog import public_id
from app.orgs.scope import NOT_FOUND, OrgScope, Scope
from app.orgs.service import roll_key
from app.seek import points_rules as P

staff = APIRouter(prefix="/api/org/{org_id}/practice-insights", tags=["org-college"])

FEATURE = "practice_insights"
COLLEGE_TYPES = ("college", "institute")
MAX_STUDENTS = 5000
CHUNK = 1000
VIEW_LOG_EVERY = timedelta(minutes=30)
PRIVACY = (
    "Practice data only: points, streaks, topics, course lessons and mock test scores of students who agreed to "
    "share with your college. Never resumes, applications, email addresses, code or answers. Views and downloads "
    "are written to the Activity log."
)
COORDINATORS_ONLY = ApiError(
    403, "coordinators_only", "Student practice is for coordinators — your access is view and print only."
)


async def _org(db, scope: Scope) -> dict[str, Any]:
    o = await org_with(db, scope, FEATURE)  # switched off: 404
    if o.get("type") not in COLLEGE_TYPES:
        raise NOT_FOUND
    if scope.role not in ("owner", "coordinator", "admin"):
        raise COORDINATORS_ONLY
    return o


def _chunks(ids: list[str]) -> list[list[str]]:
    return [ids[i : i + CHUNK] for i in range(0, len(ids), CHUNK)]


# ---------- who ----------


async def members(db, groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The consenting members of these groups, one per person: {id, user_id, name, roll, branch, group, batch}
    (branch: the group's branch question, else the student's college card; batch: the passing year the student gave,
    academic.year, else the college card's year, or None). PR IV: a bulk invite fills the college card in."""
    if not groups:
        return []
    gby = {g["_id"]: g for g in groups}
    q = {"group_id": {"$in": list(gby)}, "left_at": None, "consent.given": True, "approval": {"$ne": "rejected"}}
    proj = {"user_id": 1, "group_id": 1, "field_values": 1, "left_at": 1, "consent": 1, "approval": 1,
            "academic.year": 1, "college": 1}  # fmt: skip
    found = await db[MEMBERSHIPS].find(q, proj).sort("_id", 1).to_list(MAX_STUDENTS)
    ms_ = R.consented(found)  # the same rule again, on what came back
    ms_ = await apply_invites(db, ms_)  # PR IV: branch and year from a bulk invite
    uids = [m["user_id"] for m in ms_]
    names: dict[str, str] = {}
    for part in _chunks(uids):
        async for u in db[USERS].find({"_id": {"$in": part}}, {"name": 1}):  # the name only: no email or phone
            names[u["_id"]] = u.get("name", "")
    out = []
    for m in ms_:
        g = gby[m["group_id"]]
        defs = g.get("custom_fields", [])
        vals = m.get("field_values") or {}
        rk, bk = roll_key(defs), branch_key(defs)
        out.append({"id": m["_id"], "user_id": m["user_id"], "group_id": g["_id"], "group": g["name"],
                    "name": names.get(m["user_id"], ""), "roll": str(vals.get(rk, "") if rk else ""),
                    "branch": J.member_branch(vals.get(bk, "") if bk else "", m),
                    "batch": J.member_year(m)})  # fmt: skip
    out.sort(key=lambda r: (r["roll"] or "~", r["name"].lower()))
    return out


def _year(v: Any) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) else None


# ---------- the practice records ----------


async def _agg(db, coll: str, pipeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cur = await db[coll].aggregate(pipeline, allowDiskUse=True)
    return [x async for x in cur]


async def activity(db, uids: list[str], today: str) -> tuple[dict[str, int], dict[str, dict[str, dict[str, Any]]]]:
    """({uid: all points}, {uid: {day: {points, count}}} for the last STREAK_DAYS days)."""
    since = P.shift(today, -R.STREAK_DAYS)
    totals: dict[str, int] = {}
    recent: dict[str, dict[str, dict[str, Any]]] = {}
    for part in _chunks(uids):
        for r in await _agg(db, POINTS_DAYS, [
            {"$match": {"user_id": {"$in": part}}},
            {"$group": {"_id": "$user_id", "points": {"$sum": "$points"}}},
        ]):  # fmt: skip
            totals[r["_id"]] = int(r["points"] or 0)
        for r in await _agg(db, POINTS_DAYS, [
            {"$match": {"user_id": {"$in": part}, "day": {"$gte": since, "$lte": today}, "count": {"$gt": 0}}},
            {"$group": {"_id": "$user_id", "days": {"$push": {"d": "$day", "p": "$points", "c": "$count"}}}},
        ]):  # fmt: skip
            recent[r["_id"]] = {x["d"]: {"points": int(x.get("p") or 0), "count": int(x.get("c") or 0)}
                                for x in r["days"]}  # fmt: skip
    return totals, recent


async def by_day(db, uids: list[str], start: str, today: str) -> dict[str, dict[str, Any]]:
    """The batch's days for the combined grid: {day: {points, count, students, n: {source}, p: {source}}}."""
    group: dict[str, Any] = {
        "_id": "$day",
        "points": {"$sum": "$points"},
        "count": {"$sum": "$count"},
        "students": {"$sum": {"$cond": [{"$gt": ["$count", 0]}, 1, 0]}},
    }
    for s in P.SOURCES:
        group[f"n_{s}"] = {"$sum": {"$ifNull": [f"$n.{s}", 0]}}
        group[f"p_{s}"] = {"$sum": {"$ifNull": [f"$p.{s}", 0]}}
    out: dict[str, dict[str, Any]] = {}
    for part in _chunks(uids):
        q = {"user_id": {"$in": part}, "day": {"$gte": start, "$lte": today}}
        for r in await _agg(db, POINTS_DAYS, [{"$match": q}, {"$group": group}]):
            d = out.setdefault(r["_id"], {"points": 0, "count": 0, "students": 0, "n": {}, "p": {}})
            for k in ("points", "count", "students"):
                d[k] += int(r[k] or 0)
            for s in P.SOURCES:
                for k in ("n", "p"):
                    v = int(r.get(f"{k}_{s}") or 0)
                    if v:
                        d[k][s] = d[k].get(s, 0) + v
    return out


@cache
def _problem_topics() -> dict[str, tuple[str, str]]:
    """{problem id: (kind, topic)} for coding, SQL and Programming basics problems (the server's question bank)."""
    from app.seek.mock.engine import bank

    b = bank()
    out = {p["id"]: ("coding", p["topic"]) for p in b["codingProblems"]}
    out.update({p["id"]: ("sql", p["topic"]) for p in b["sqlProblems"]})
    out.update({p["id"]: ("basics", p["topic"]) for p in b["basicsProblems"]})
    return out


async def topics(db, uids: list[str]) -> dict[str, dict[str, dict[str, int]]]:
    """{uid: {"kind:topic": {right, answered}}}: aptitude / technical MCQs (right the first time, of answered) and
    coding, SQL and basics problems (solved, of tried)."""
    out: dict[str, dict[str, dict[str, int]]] = {}

    def add(uid: str, key: str, right: int, answered: int) -> None:
        t = out.setdefault(uid, {}).setdefault(key, {"right": 0, "answered": 0})
        t["right"] += right
        t["answered"] += answered

    solved = {"$cond": [{"$ifNull": ["$solved_at", False]}, 1, 0]}
    first_right = {"$cond": [{"$and": [{"$eq": ["$solved", True]}, {"$eq": ["$solved_at", "$started_at"]}]}, 1, 0]}
    kinds = _problem_topics()
    for part in _chunks(uids):
        for r in await _agg(db, APTITUDE_ANSWERS, [
            {"$match": {"user_id": {"$in": part}}},
            {"$group": {"_id": {"u": "$user_id", "t": "$topic"}, "answered": {"$sum": 1},
                        "right": {"$sum": first_right}}},
        ]):  # fmt: skip
            if r["_id"].get("t"):
                add(r["_id"]["u"], f"aptitude:{r['_id']['t']}", int(r["right"]), int(r["answered"]))
        tried = {"user_id": {"$in": part}, "$or": [{"submissions.0": {"$exists": True}}, {"solved_at": {"$ne": None}}]}
        for r in await _agg(db, CODING_PROGRESS, [
            {"$match": tried},
            {"$project": {"_id": 0, "user_id": 1, "pid": 1, "solved": solved}},
        ]):  # fmt: skip
            found = kinds.get(r.get("pid"))
            if found:
                add(r["user_id"], f"{found[0]}:{found[1]}", int(r["solved"]), 1)
    return out


async def latest_mocks(db, uids: list[str]) -> dict[str, dict[str, float]]:
    """{uid: {test id: the latest finished score %}}."""
    out: dict[str, dict[str, float]] = {}
    for part in _chunks(uids):
        for r in await _agg(db, MOCK_ATTEMPTS, [
            {"$match": {"user_id": {"$in": part}, "status": "finished"}},
            {"$sort": {"finished_at": -1, "_id": -1}},
            {"$group": {"_id": {"u": "$user_id", "t": "$test_id"}, "pct": {"$first": "$summary.pct"}}},
        ]):  # fmt: skip
            pct = r.get("pct")
            if r["_id"].get("t") and isinstance(pct, int | float) and not isinstance(pct, bool):
                out.setdefault(r["_id"]["u"], {})[r["_id"]["t"]] = float(pct)
    return out


async def lessons(db, uids: list[str]) -> dict[str, dict[str, int]]:
    """{uid: {lesson: Try it runs before the right one}}: the nm7 Courses lessons each student finished."""
    out: dict[str, dict[str, int]] = {}
    for part in _chunks(uids):
        async for d in db[LESSON_PROGRESS].find({"user_id": {"$in": part}}, {"user_id": 1, "lesson": 1, "tries": 1}):
            out.setdefault(d["user_id"], {})[public_id(d["lesson"])] = int(d.get("tries") or 0)
    return out


def _test_names() -> dict[str, str]:
    from app.prep import rules as prep
    from app.seek.mock.engine import catalog

    names = {tid: t.get("name") or tid for tid, t in catalog().items()}
    for p in prep.default_packs().values():  # company prep pack mocks (app/prep): full mock and section tests
        names[prep.mock_id(p["id"])] = f"{p['name']} full mock"
        names.update({prep.mock_id(p["id"], s["id"]): f"{p['name']} section test: {s['name']}" for s in p["sections"]})
    return names


# ---------- putting it together ----------


async def _batch(db, scope: Scope, group: str | None) -> dict[str, Any]:
    groups = await scoped_groups(db, scope, [group] if group else None)
    people = await members(db, groups)
    uids = [p["user_id"] for p in people]
    today = P.ist_day(now())
    totals, recent = await activity(db, uids, today)
    tops = await topics(db, uids)
    mocks = await latest_mocks(db, uids)
    from app.lessons import overrides as O

    hidden = await O.hidden_ids(db)
    done = {u: {k: v for k, v in ls.items() if k not in hidden} for u, ls in (await lessons(db, uids)).items()}
    rows = [
        R.student_row(p, recent.get(p["user_id"], {}), mocks.get(p["user_id"], {}), tops.get(p["user_id"], {}),
                      today, totals.get(p["user_id"], 0), len(done.get(p["user_id"], {})))
        for p in people
    ]  # fmt: skip
    return {"groups": groups, "uids": uids, "today": today, "rows": rows, "topics": tops, "mocks": mocks,
            "lessons": done}  # fmt: skip


async def _log_view(db, scope: Scope, request: Request, group: str | None) -> None:
    recent = await db[AUDIT_LOG].find_one(
        {"action": "practice_view", "actor_id": scope.actor_id, "data.orgs": scope.org_id,
         "at": {"$gte": now() - VIEW_LOG_EVERY}},
        {"_id": 1},
    )  # fmt: skip
    if not recent:
        await log(db, scope, request, "practice_view", None, group=group)


@staff.get("")
async def overview(request: Request, db: DB, scope: OrgScope, group: str | None = Query(None, max_length=64)):
    await _org(db, scope)
    b = await _batch(db, scope, group)
    rows, today = b["rows"], b["today"]
    start = P.shift(P.monday(today), -7 * (P.GRID_WEEKS - 1))
    days = await by_day(db, b["uids"], start, today)
    await _log_view(db, scope, request, group)
    return {
        "today": today,
        "overview": R.overview(rows),
        "grid": R.college_grid(days, len(rows), today),
        "weakTopics": R.weakest_topics(b["topics"]),
        "mocks": R.mock_averages(b["mocks"], _test_names()),
        "courses": R.course_summary(b["lessons"]),
        "branches": sorted({r["branch"] for r in rows if r["branch"]}, key=str.lower),
        "groups": [{"id": g["_id"], "name": g["name"]} for g in b["groups"]],
        "rules": {"readyPct": R.READY_PCT, "quietDays": R.QUIET_DAYS},
        "privacy": PRIVACY,
    }


Status = Literal["all", "active", "ready", "quiet"]
Sort = Literal["points", "week", "streak", "lastActive", "mockAvg", "name"]


@staff.get("/students")
async def students(
    db: DB,
    scope: OrgScope,
    group: str | None = Query(None, max_length=64),
    q: str = Query("", max_length=80),
    branch: str = Query("", max_length=80),
    status: Status = "all",
    sort: Sort = "points",
    page: int = Query(1, ge=1, le=10_000),
    size: int = Query(25, ge=1, le=R.PAGE_MAX),
) -> dict[str, Any]:
    await _org(db, scope)
    b = await _batch(db, scope, group)
    rows = R.sort_rows(R.filter_rows(b["rows"], q, branch, status), sort)
    return {
        "rows": [R.public_row(r) for r in R.page_of(rows, page, size)],
        "total": len(rows),
        "page": page,
        "size": size,
        "pages": max(1, -(-len(rows) // size)),
    }


@staff.get("/students.csv")
async def students_csv(
    request: Request,
    db: DB,
    scope: OrgScope,
    group: str | None = Query(None, max_length=64),
    q: str = Query("", max_length=80),
    branch: str = Query("", max_length=80),
    status: Status = "all",
    sort: Sort = "points",
) -> Response:
    await _org(db, scope)
    scope.require("export")
    b = await _batch(db, scope, group)
    rows = R.sort_rows(R.filter_rows(b["rows"], q, branch, status), sort)
    await log(db, scope, request, "practice_export", None, count=len(rows), group=group, status=status,
              branch=branch or None, search=bool(q))  # fmt: skip
    return Response(
        CSV_BOM + R.csv_text(rows),  # the BOM makes Excel open Telugu / Hindi names as UTF-8
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="student_practice_{b["today"]}.csv"',
                 "Cache-Control": "no-store"},
    )  # fmt: skip
