"""Drive prep sprints (Plan C, C4): a college gives a batch or group a day-by-day plan before a company's campus drive,
and sees how far each student has got. The plan and progress rules are in app/college/sprint_rules.py.

Staff (/api/org/{org_id}/sprints; staff of a college or institute, every plan, other organizations or kinds: 404):
  GET    ""                 the sprints this viewer may see: assigned, average % progress, next milestone, behind
  GET    /plan?company=&driveDate=   the plan a new sprint would get (nothing stored)
  POST   ""                 {company, driveDate, group?, batch?, dept?, pack?}: makes the plan, assigns the students
                            (pack: a company prep pack, app/prep: "Assign this pack" takes its company, its 4-week
                            plan as the sprint's four steps and its full mock)
  GET    /{id}              one sprint: its plan and its students with their progress
  PUT    /{id}              same body: changes it (the plan keeps its first day once begun; students re-picked)
  DELETE /{id}

Students (/api/me):
  GET /sprints              my sprints (until the drive day) with today's task, progress and the plan
  The same list fills `plans` in GET /api/me/readiness (the My readiness card on Home).

Who may look: every staff role (viewers only look). Making, changing and deleting need the "manage" right; a
coordinator limited to some groups sees sprints that touch their groups and only their students in them, and may
change only sprints inside their groups (else 403, like drive days).

Who is assigned and shown: only readiness.consenting_students (active, agreed to share, not rejected, account not
disabled), in the chosen group (or every group the viewer may see), batch (passing year) and department. A student
who stops sharing or leaves drops out of every count, list and their own Home at once (the stored assignment stays
until the drive is long over or the account is erased, and is never shown while they don't share).

The company name is only a label for the drive: no logo, no link to the company, no implied partnership. If the
organization has drive days (Drives feature) and an upcoming one lists that company, the sprint links to it.

Collections (kind "sprint" on both, so a shared plans store can take them later; C3's catch-up plans use "catchup"):
  college_sprints          {_id, kind, org_id, company, drive_date, start, length, plan: {days, milestones},
                            mock: {id, name}, pack: {id, name} or null,
                            group, group_ids, batch, dept, created_by, created_at, updated_*}
  college_sprint_students  _id = sprint:user {kind, plan_id, org_id, user_id, membership_id, group_id, assigned_at,
                            ends_at (the drive day, for retention)}

Activity log: sprint_create, sprint_update, sprint_delete (like other college actions).
DPDP: assignments are in the retention schedule (180 days after the drive, 30 days to 2 years), in "Download my
data" (with progress worked out at that time) and erased with the account. Progress itself is never stored: it is
worked out from the practice records the student already has.
"""

from datetime import UTC, date, datetime
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.college import dashboard_rules as D
from app.college import readiness as RD
from app.college import sprint_rules as R
from app.college.common import at_ist, log, scoped_groups
from app.college.dashboard import _org
from app.core.db import (
    APTITUDE_TESTS,
    ATS_CHECKS,
    DB,
    DRIVES,
    INTERVIEW_REVIEWS,
    JOB_MATCHES,
    MEMBERSHIPS,
    ORG_GROUPS,
    ORGANIZATIONS,
    POINTS_DAYS,
    RESUMES,
    SKILL_ATTEMPTS,
    SPRINT_STUDENTS,
    SPRINTS,
    USERS,
)
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.orgs import coord
from app.orgs.scope import ACTIONS, NOT_FOUND, OrgScope, Scope, features_of
from app.seek import points_rules as P
from app.trust import retention as RT

staff = APIRouter(prefix="/api/org/{org_id}/sprints", tags=["org-college"])
me = APIRouter(prefix="/api/me", tags=["job seekers"])

CHUNK = 500
MAX_SPRINTS = 50  # per organization
# points_days activity sources -> task kind
SOURCE_KIND = {"mcq": "aptitude", "coding": "coding", "basics": "coding", "sql": "sql", "mock": "mock",
               "lesson": "course"}  # fmt: skip
PLAN_ERRORS = {
    "past": "Pick a drive date after today.",
    "too_soon": f"The drive is too soon for a plan: pick a date at least {R.MIN_DAYS} days away.",
    "too_far": f"Pick a drive date within {R.MAX_AHEAD} days.",
}

RT.register(
    RT.DataType(
        "college_sprint_students",
        "Drive prep sprints your college gave you (which sprint, its dates)",
        180,
        30,
        730,
        SPRINT_STUDENTS,
        field="ends_at",
        note="Deleted by the daily job 180 days after the drive, or with the account",
    )
)


class SprintIn(CamelModel):
    company: str = Field(min_length=2, max_length=60)
    pack: str | None = Field(None, max_length=40)  # a company prep pack: its company, plan and mock (app/prep)
    drive_date: date
    group: str | None = Field(None, max_length=64)
    batch: int | None = Field(None, ge=1990, le=2100)
    dept: str = Field("", max_length=80)


# ---------- activity (read only) ----------


def _day(v: Any) -> str | None:
    if isinstance(v, datetime):
        return P.ist_day(v if v.tzinfo else v.replace(tzinfo=UTC))  # Mongo hands back naive UTC
    if isinstance(v, int | float) and not isinstance(v, bool) and v > 0:  # epoch milliseconds
        return P.ist_day(datetime.fromtimestamp(v / 1000, UTC))
    return None


async def activity_days(db, uids: list[str], start: str, end: str) -> dict[str, dict[str, set[str]]]:
    """{uid: {kind: {IST days start..end with an activity of that kind}}} from existing practice records only (pass
    only uids from consenting_students, or the signed-in student's own)."""
    out: dict[str, dict[str, set[str]]] = {u: {k: set() for k in R.KINDS} for u in uids}
    lo = at_ist(start, "00:00")
    hi = at_ist(P.shift(end, 1), "00:00")

    def add(uid: str, kind: str, v: Any) -> None:
        d = _day(v)
        if d and start <= d <= end and uid in out:
            out[uid][kind].add(d)

    for i in range(0, len(uids), CHUNK):
        inn = {"$in": uids[i : i + CHUNK]}
        q = {"user_id": inn, "day": {"$gte": start, "$lte": end}, "count": {"$gt": 0}}
        async for d in db[POINTS_DAYS].find(q, {"user_id": 1, "day": 1, "n": 1}):
            for source, n in (d.get("n") or {}).items():
                if source in SOURCE_KIND and n:
                    out[d["user_id"]][SOURCE_KIND[source]].add(d["day"])
        span = {"$gte": lo, "$lt": hi}
        async for d in db[APTITUDE_TESTS].find({"user_id": inn, "created_at": span}, {"user_id": 1, "created_at": 1}):
            add(d["user_id"], "aptitude", d.get("created_at"))
        async for d in db[ATS_CHECKS].find({"user_id": inn, "at": span}, {"user_id": 1, "at": 1}):
            add(d["user_id"], "resume", d.get("at"))
        async for d in db[RESUMES].find({"user_id": inn, "updated_at": span}, {"user_id": 1, "updated_at": 1}):
            add(d["user_id"], "resume", d.get("updated_at"))
        async for d in db[SKILL_ATTEMPTS].find({"user_id": inn, "submitted_at": span},
                                               {"user_id": 1, "submitted_at": 1}):  # fmt: skip
            add(d["user_id"], "interview", d.get("submitted_at"))
        q = {"user_id": inn, "$or": [{"at": span}, {"created_at": span}]}
        async for d in db[INTERVIEW_REVIEWS].find(q, {"user_id": 1, "at": 1, "created_at": 1}):
            add(d["user_id"], "interview", d.get("at") or d.get("created_at"))
        q = {"user_id": inn, "interview.practised": {"$exists": True}}
        async for d in db[JOB_MATCHES].find(q, {"user_id": 1, "interview.practised": 1}):
            for e in ((d.get("interview") or {}).get("practised") or {}).values():
                if isinstance(e, dict):
                    add(d["user_id"], "interview", e.get("at"))
        async for u in db[USERS].find({"_id": inn, "simple.practised": {"$exists": True}}, {"simple.practised": 1}):
            for e in ((u.get("simple") or {}).get("practised") or {}).values():
                if isinstance(e, dict):
                    add(u["_id"], "interview", e.get("at"))
    return out


# ---------- helpers ----------


def _today() -> str:
    return P.ist_day(now())


def _plan_error(e: R.PlanError) -> ApiError:
    return ApiError(422, e.code, PLAN_ERRORS[e.code])


def _mock(company: str) -> dict[str, str]:
    from app.seek.mock.engine import catalog

    return R.mock_for(company, catalog())


async def _pack(db, pid: str | None) -> dict[str, Any] | None:
    """A company prep pack students can see (422 when unknown or hidden), None without one."""
    if not pid:
        return None
    from app.prep import service as prep

    p = await prep.pack(db, pid)
    if not p:
        raise ApiError(422, "pack", "This prep pack isn't available. Pick another or none.")
    return p


def _make(company: str, start: str, length: int, p: dict[str, Any] | None) -> dict[str, Any]:
    """{company, plan, mock, pack} for a sprint: from the prep pack (its company, four weeks and full mock) or nm7's
    standard plan with the company's mock test."""
    if not p:
        mock = _mock(company)
        return {"company": company, "plan": R.plan(start, length, mock), "mock": mock, "pack": None}
    from app.prep import rules as PR

    mock = {"id": PR.mock_id(p["id"]), "name": f"{p['name']} full mock"}
    return {"company": p["company"], "plan": R.plan(start, length, mock, PR.sprint_steps(p)), "mock": mock,
            "pack": {"id": p["id"], "name": p["name"]}}  # fmt: skip


async def _pack_list(db) -> list[dict[str, Any]]:
    from app.prep import service as prep

    return [{"id": p["id"], "name": p["name"], "company": p["company"], "role": p["role"]}
            for p in await prep.live_packs(db)]  # fmt: skip


async def _sprint(db, scope: Scope, sprint_id: str) -> dict[str, Any]:
    s = await db[SPRINTS].find_one({"_id": sprint_id, "org_id": scope.org_id, "kind": R.KIND})
    if not s:
        raise NOT_FOUND
    if scope.group_ids is not None and not set(s["group_ids"]) & set(scope.group_ids):
        raise NOT_FOUND
    if not coord.sees_dept(scope, s.get("dept")):  # PR D: another department's sprint
        raise NOT_FOUND
    return s


def _writable(scope: Scope, s: dict[str, Any]) -> None:
    scope.require("manage")
    if scope.group_ids is not None and not set(s["group_ids"]) <= set(scope.group_ids):
        raise ApiError(403, "some_groups", "This sprint includes groups you don’t manage. Ask your Owner to change it.")
    if not coord.owns_dept(scope, s.get("dept")):
        raise ApiError(403, "dept_outside", "This sprint includes departments you don’t manage. Ask your Owner.")
    if s.get("pack"):
        coord.require(scope, "tests")  # a prep pack assign needs the "assign prep packs" switch


async def _audience(db, scope: Scope, body: SprintIn) -> tuple[list[dict[str, Any]], list[str]]:
    """(the consenting students the sprint goes to, its group ids). Unknown group or outside the limit: 404."""
    coord.require_dept(scope, body.dept)  # PR D: a department coordinator assigns only to one of their departments
    if body.pack:
        coord.require(scope, "tests")  # assigning a company prep pack
    groups = await scoped_groups(db, scope, [body.group] if body.group else None)
    people = D.apply_filters(await RD.consenting_students(db, scope, [body.group] if body.group else None),
                             body.batch, body.dept)  # fmt: skip
    if not people:
        raise ApiError(422, "no_students", "No students who share with your college match this group, batch and "
                                           "department yet.")  # fmt: skip
    return people, [g["_id"] for g in groups]


async def _assign(db, s: dict[str, Any], people: list[dict[str, Any]]) -> None:
    """Assignments = exactly these people (rows of others are removed); ends_at follows the drive date."""
    ends = at_ist(s["drive_date"], "00:00")
    uids = [p["user_id"] for p in people]
    await db[SPRINT_STUDENTS].delete_many({"plan_id": s["_id"], "user_id": {"$nin": uids}})
    t = now()
    for p in people:
        _id = f"{s['_id']}:{p['user_id']}"
        await db[SPRINT_STUDENTS].update_one(
            {"_id": _id},
            {"$set": {"kind": R.KIND, "plan_id": s["_id"], "org_id": s["org_id"], "user_id": p["user_id"],
                      "membership_id": p["id"], "group_id": p["group_id"], "ends_at": ends},
             "$setOnInsert": {"assigned_at": t}},
            upsert=True,
        )  # fmt: skip


async def _drives(db, scope: Scope, o: dict[str, Any], today: str) -> list[dict[str, Any]] | None:
    """Upcoming drive days this viewer may open (None when the organization has no Drives)."""
    if not features_of(o).get("drives"):
        return None
    q: dict[str, Any] = {"org_id": scope.org_id, "date": {"$gte": today}}
    if scope.group_ids is not None:
        q["group_ids"] = {"$in": scope.group_ids}
    return await db[DRIVES].find(q, {"name": 1, "date": 1, "companies": 1}).sort("date", 1).limit(200).to_list(None)


def drive_for(company: str, drive_date: str, drives: list[dict[str, Any]] | None) -> dict[str, Any] | None:
    """The upcoming drive day that lists this company (closest to the sprint's drive date), as {id, name, date}."""
    key = company.casefold()
    hits = [d for d in drives or [] if any(str(c.get("name", "")).casefold() == key for c in d.get("companies", []))]
    if not hits:
        return None
    d = min(hits, key=lambda d: (abs(R.gap(d["date"], drive_date)), d["date"]))
    return {"id": d["_id"], "name": d["name"], "date": d["date"]}


async def _assigned(db, ids: list[str], allowed: set[str]) -> dict[str, list[str]]:
    """{sprint id: [uid]} of the assigned students who may be shown (allowed = consenting uids in the scope)."""
    out: dict[str, list[str]] = {i: [] for i in ids}
    async for a in db[SPRINT_STUDENTS].find({"plan_id": {"$in": ids}}, {"plan_id": 1, "user_id": 1}):
        if a["user_id"] in allowed:
            out[a["plan_id"]].append(a["user_id"])
    return out


def _out(s: dict[str, Any], rows: list[dict[str, Any]], today: str, names: dict[str, str],
         drives: list[dict[str, Any]] | None) -> dict[str, Any]:  # fmt: skip
    days = s["plan"]["days"]
    st = R.status(days, today)
    return {
        "id": s["_id"],
        "kind": R.KIND,
        "company": s["company"],
        "driveDate": s["drive_date"],
        "start": s["start"],
        "end": days[-1]["date"] if days else s["start"],
        "days": len(days),
        "status": st,
        "dayOf": R.gap(s["start"], today) + 1 if st == "running" else None,
        "mock": s.get("mock"),
        "pack": s.get("pack"),
        "group": s.get("group"),
        "groups": [names.get(g, "") for g in s["group_ids"]],
        "batch": s.get("batch"),
        "dept": s.get("dept") or None,
        **R.summary(rows),
        "nextMilestone": R.next_milestone(s["plan"]["milestones"], today),
        "drive": drive_for(s["company"], s["drive_date"], drives),
        "drivesOn": drives is not None,
        "createdAt": s["created_at"].isoformat() if isinstance(s.get("created_at"), datetime) else None,
    }


async def _group_names(db, scope: Scope) -> dict[str, str]:
    return {g["_id"]: g["name"] async for g in db[ORG_GROUPS].find({"org_id": scope.org_id}, {"name": 1})}


async def _one_out(db, scope: Scope, o: dict[str, Any], s: dict[str, Any], today: str) -> dict[str, Any]:
    people = {p["user_id"]: p for p in await RD.consenting_students(db, scope)}
    uids = (await _assigned(db, [s["_id"]], set(people)))[s["_id"]]
    acts = await activity_days(db, uids, s["start"], today) if s["start"] <= today else {u: {} for u in uids}
    rows = [R.progress(s["plan"]["days"], acts.get(u, {}), today) for u in uids]
    return _out(s, rows, today, await _group_names(db, scope), await _drives(db, scope, o, today))


# ---------- staff ----------


@staff.get("")
async def list_sprints(db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    today = _today()
    q: dict[str, Any] = {"org_id": scope.org_id, "kind": R.KIND}
    if scope.group_ids is not None:
        q["group_ids"] = {"$in": scope.group_ids}
    docs = await db[SPRINTS].find(q).sort("drive_date", -1).limit(MAX_SPRINTS).to_list(None)
    docs = [s for s in docs if coord.sees_dept(scope, s.get("dept"))]  # PR D: a coordinator's departments
    people = {p["user_id"]: p for p in await RD.consenting_students(db, scope)}
    assigned = await _assigned(db, [s["_id"] for s in docs], set(people))
    started = [s for s in docs if s["start"] <= today]
    uids = sorted({u for s in started for u in assigned[s["_id"]]})
    acts = await activity_days(db, uids, min(s["start"] for s in started), today) if started and uids else {}
    names = await _group_names(db, scope)
    drives = await _drives(db, scope, o, today)
    out = []
    for s in docs:
        rows = [R.progress(s["plan"]["days"], acts.get(u, {}), today) for u in assigned[s["_id"]]]
        out.append(_out(s, rows, today, names, drives))
    # current and upcoming first (soonest drive first), then past drives (latest first)
    live = sorted((x for x in out if x["driveDate"] >= today), key=lambda x: x["driveDate"])
    done = sorted((x for x in out if x["driveDate"] < today), key=lambda x: x["driveDate"], reverse=True)
    return {"today": today, "sprints": live + done, "canManage": _can_manage(scope), "rules": R.rules(),
            "packs": await _pack_list(db)}  # fmt: skip


def _can_manage(scope: Scope) -> bool:
    return "manage" in ACTIONS[scope.role] and scope.can("plans")


@staff.get("/plan")
async def preview(
    db: DB,
    scope: OrgScope,
    company: str = Query(..., min_length=2, max_length=60),
    drive_date: str = Query(..., alias="driveDate", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    pack: str | None = Query(None, max_length=40),
) -> dict[str, Any]:
    await _org(db, scope)
    today = _today()
    name = R.clean_company(company)
    p = await _pack(db, pack)
    try:
        start, length = R.window(today, date.fromisoformat(drive_date).isoformat())
    except ValueError as e:
        if not isinstance(e, R.PlanError):
            raise ApiError(422, "date", "Pick a valid drive date.") from None
        raise _plan_error(e) from None
    m = _make(name, start, length, p)
    return {"company": m["company"], "start": start, "days": length, "mock": m["mock"], "pack": m["pack"],
            "plan": m["plan"]}  # fmt: skip


@staff.post("", status_code=201)
async def create_sprint(body: SprintIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    scope.require("manage")
    p = await _pack(db, body.pack)
    company = p["company"] if p else R.clean_company(body.company)
    if len(company) < 2:
        raise ApiError(422, "company", "Type the company name.")
    if await db[SPRINTS].count_documents({"org_id": scope.org_id, "kind": R.KIND}) >= MAX_SPRINTS:
        raise ApiError(422, "too_many", f"At most {MAX_SPRINTS} sprints: delete an old one first.")
    today = _today()
    try:
        start, length = R.window(today, body.drive_date.isoformat())
    except R.PlanError as e:
        raise _plan_error(e) from None
    people, group_ids = await _audience(db, scope, body)
    m = _make(company, start, length, p)
    t = now()
    s = {
        "_id": new_id(),
        "kind": R.KIND,
        "org_id": scope.org_id,
        "company": m["company"],
        "drive_date": body.drive_date.isoformat(),
        "start": start,
        "length": length,
        "plan": m["plan"],
        "mock": m["mock"],
        "pack": m["pack"],
        "group": body.group,
        "group_ids": group_ids,
        "batch": body.batch,
        "dept": " ".join(body.dept.split()),
        "created_by": scope.actor_id,
        "created_at": t,
        "updated_at": t,
    }
    await db[SPRINTS].insert_one(s)
    await _assign(db, s, people)
    await log(db, scope, request, "sprint_create", s["_id"], company=company, drive=s["drive_date"],
              students=len(people), **({"pack": p["id"]} if p else {}))  # fmt: skip
    return await _one_out(db, scope, o, s, today)


@staff.get("/{sprint_id}")
async def get_sprint(sprint_id: str, db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    s = await _sprint(db, scope, sprint_id)
    today = _today()
    people = {p["user_id"]: p for p in await RD.consenting_students(db, scope)}
    uids = (await _assigned(db, [s["_id"]], set(people)))[s["_id"]]
    acts = await activity_days(db, uids, s["start"], today) if s["start"] <= today else {}
    students = []
    for u in uids:
        p = people[u]
        pr = R.progress(s["plan"]["days"], acts.get(u, {}), today)
        students.append({"id": p["id"], "name": p["name"], "roll": p["roll"], "branch": p["branch"],
                         "group": p["group"], **{k: pr[k] for k in ("pct", "done", "total", "due", "overdue",
                                                                    "behind")}})  # fmt: skip
    students.sort(key=lambda r: (not r["behind"], r["pct"], r["roll"] or "~", r["name"].casefold()))
    rows = [{"pct": r["pct"], "behind": r["behind"]} for r in students]
    return {
        **_out(s, rows, today, await _group_names(db, scope), await _drives(db, scope, o, today)),
        "today": today,
        "plan": s["plan"],
        "students": students,
        "canManage": _can_manage(scope),
        "rules": R.rules(),
    }


@staff.put("/{sprint_id}")
async def edit_sprint(sprint_id: str, body: SprintIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    s = await _sprint(db, scope, sprint_id)
    _writable(scope, s)
    p = await _pack(db, body.pack)
    company = p["company"] if p else R.clean_company(body.company)
    if len(company) < 2:
        raise ApiError(422, "company", "Type the company name.")
    today = _today()
    try:
        start, length = R.window(today, body.drive_date.isoformat(), s["start"])
    except R.PlanError as e:
        raise _plan_error(e) from None
    people, group_ids = await _audience(db, scope, body)
    if scope.group_ids is not None and not set(group_ids) <= set(scope.group_ids):
        raise ApiError(403, "some_groups", "Pick only groups you manage.")
    m = _make(company, start, length, p)
    sets = {
        "company": m["company"],
        "drive_date": body.drive_date.isoformat(),
        "start": start,
        "length": length,
        "plan": m["plan"],
        "mock": m["mock"],
        "pack": m["pack"],
        "group": body.group,
        "group_ids": group_ids,
        "batch": body.batch,
        "dept": " ".join(body.dept.split()),
        "updated_by": scope.actor_id,
        "updated_at": now(),
    }
    await db[SPRINTS].update_one({"_id": sprint_id}, {"$set": sets})
    s = {**s, **sets}
    await _assign(db, s, people)
    await log(db, scope, request, "sprint_update", sprint_id, company=company, drive=sets["drive_date"],
              students=len(people), **({"pack": p["id"]} if p else {}))  # fmt: skip
    return await _one_out(db, scope, o, s, today)


@staff.delete("/{sprint_id}", status_code=204)
async def delete_sprint(sprint_id: str, request: Request, db: DB, scope: OrgScope) -> Response:
    await _org(db, scope)
    s = await _sprint(db, scope, sprint_id)
    _writable(scope, s)
    await db[SPRINTS].delete_one({"_id": sprint_id})
    await db[SPRINT_STUDENTS].delete_many({"plan_id": sprint_id})
    await log(db, scope, request, "sprint_delete", sprint_id, company=s["company"], drive=s["drive_date"])
    return Response(status_code=204)


# ---------- the student's own ----------


async def my_plans(db, uid: str, today: str | None = None) -> list[dict[str, Any]]:
    """My sprints up to their drive day, from colleges I share with now, soonest drive first."""
    today = today or _today()
    rows = await db[SPRINT_STUDENTS].find({"user_id": uid, "kind": R.KIND}).to_list(None)
    if not rows:
        return []
    orgs = list({r["org_id"] for r in rows})
    sharing = {m["org_id"] async for m in db[MEMBERSHIPS].find({"user_id": uid, "org_id": {"$in": orgs}, **RD.SHARE_Q},
                                                              {"org_id": 1})}  # fmt: skip
    ids = [r["plan_id"] for r in rows if r["org_id"] in sharing]
    q = {"_id": {"$in": ids}, "kind": R.KIND, "drive_date": {"$gte": today}}
    sprints = await db[SPRINTS].find(q).sort("drive_date", 1).to_list(None)
    if not sprints:
        return []
    names = {o["_id"]: o.get("name") or "" async for o in db[ORGANIZATIONS].find({"_id": {"$in": orgs}}, {"name": 1})}
    first = min(s["start"] for s in sprints)
    acts = (await activity_days(db, [uid], first, today))[uid] if first <= today else {}
    out = []
    for s in sprints:
        days = s["plan"]["days"]
        pr = R.progress(days, acts, today)
        done = set(pr.pop("doneDays"))
        st = R.status(days, today)
        out.append({
            "id": s["_id"], "kind": R.KIND, "company": s["company"], "college": names.get(s["org_id"], ""),
            "driveDate": s["drive_date"], "start": s["start"], "end": days[-1]["date"] if days else s["start"],
            "days": len(days), "status": st, "dayOf": R.gap(s["start"], today) + 1 if st == "running" else None,
            "progress": pr, "today": R.today_task(days, acts, today),
            "nextMilestone": R.next_milestone(s["plan"]["milestones"], today),
            "milestones": s["plan"]["milestones"], "mock": s.get("mock"),
            "plan": [{**d, "done": d["day"] in done} for d in days],
        })  # fmt: skip
    return out


@me.get("/sprints")
async def my_sprints(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    today = _today()
    return {"today": today, "sprints": await my_plans(db, auth.user.id, today)}


# ---------- DPDP ----------


async def export(db, uid: str) -> list[dict[str, Any]]:
    """For "Download my data": every sprint assignment, with its sprint's dates and my progress worked out now."""
    rows = await db[SPRINT_STUDENTS].find({"user_id": uid}).sort("assigned_at", 1).to_list(None)
    if not rows:
        return []
    sprints = {s["_id"]: s async for s in db[SPRINTS].find({"_id": {"$in": [r["plan_id"] for r in rows]}})}
    today = _today()
    starts = [s["start"] for s in sprints.values() if s["start"] <= today]
    acts = (await activity_days(db, [uid], min(starts), today))[uid] if starts else {}
    out = []
    for r in rows:
        s = sprints.get(r["plan_id"]) or {}
        pr = R.progress((s.get("plan") or {}).get("days") or [], acts, today) if s else None
        out.append({
            "kind": r.get("kind"), "company": s.get("company"), "driveDate": s.get("drive_date"),
            "start": s.get("start"), "days": s.get("length"),
            "assignedAt": r["assigned_at"].isoformat() if isinstance(r.get("assigned_at"), datetime) else None,
            "progress": {k: pr[k] for k in ("pct", "done", "total")} if pr else None,
        })  # fmt: skip
    return out


async def erase(db, uid: str) -> dict[str, int]:
    return {"college_sprint_students": (await db[SPRINT_STUDENTS].delete_many({"user_id": uid})).deleted_count}
