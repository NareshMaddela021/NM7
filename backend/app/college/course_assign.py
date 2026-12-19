"""nm7 Courses for colleges (PR L4): per-batch course numbers, assigning a course with a deadline, week-by-week chapter
unlock, "Behind on <course>" in the at-risk list, and the student's side. The rules are in
app/college/course_assign_rules.py; how the 6-step lessons and the course exam feed Placement readiness is in
app/college/readiness_rules.py (sources course_lessons and course_exams).

Staff (/api/org/{org_id}/courses; staff of a college or institute, every plan; other organizations or kinds: 404). On
the college's Student practice page:
  GET    ""?group=&batch=&dept=        per course: students, started, average % complete, Quiz average, Assignments
                                       submitted / passed, exam pass rate; the assignments this viewer may see
  GET    /assignments/{id}             one assignment and its students (lessons done, expected by today, behind)
  POST   /assignments                  {course, deadline, group?, batch?, dept?, weekly?: {opens, perWeek}}
  PUT    /assignments/{id}             same body (students picked again; the start day is kept)
  DELETE /assignments/{id}

Students (/api/me):
  GET /course-assignments              my assigned courses (progress, deadline, behind) and the locked chapters per
                                       course ({course: {chapter: opens on}}); the same list is `courses` in
                                       GET /api/me/readiness (the My readiness card on Home)

Who may look and change (server-side, every request): every staff role looks (the "readiness" switch for a
coordinator); assigning, changing and deleting need the "manage" right and the "plans" switch (owners and
coordinators). A coordinator limited to some groups sees assignments that touch their groups and only their students;
a department coordinator (PR D, app/orgs/coord.py) sees only their departments' students, assigns only to one of
their departments and changes only those assignments.

Who is counted, assigned and shown: only readiness.consenting_students (active, agreed to share, not rejected,
account not disabled), filtered like the Dashboard (group, batch, department). A student who stops sharing or leaves
drops out of every number at once and no longer sees the assignment or its locks (the stored row stays until 180 days
after the deadline or the account is erased, never shown meanwhile).

Notice: email only (never WhatsApp or SMS), once per student per assignment, to newly assigned students: the fixed
template app/orgs/emails.py course_assigned, the group's "Stop reminders" link respected, demo students and demo
colleges, bounced and missing addresses skipped, never between 21:00 and 09:00 IST (queued, then sent by the automation
pass). The assignment is also on the student's Home.

Collections:
  college_course_assignments  {_id, kind "course", org_id, course, start, deadline, unlock: {chapter: day} | null,
                               per_week, opens, group, group_ids, batch, dept, created_by, created_at, updated_*}
  college_course_students     _id = assignment:user {kind, assign_id, org_id, user_id, membership_id, group_id,
                               course, assigned_at, ends_at (the deadline, for retention), notify: queued | sent |
                               failed | skipped}
Activity log: course_assign_create, course_assign_update, course_assign_delete.
DPDP: college_course_students is in the retention schedule (180 days after the deadline, 30 days to 2 years), in
"Download my data" (with progress worked out then) and erased with the account. Progress is never stored: it is
worked out from lesson_steps (the SQL course's strict rule, app/lessons/finished.py), lesson_progress (the other
courses) and the course exam on read.
"""

from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.college import atrisk_rules as A
from app.college import course_assign_rules as R
from app.college import dashboard_rules as D
from app.college import readiness as RD
from app.college.common import at_ist, log, scoped_groups
from app.college.dashboard import _org
from app.core.db import (
    COURSE_ASSIGN_STUDENTS,
    COURSE_ASSIGNS,
    DB,
    LESSON_STEPS,
    MEMBERSHIPS,
    ORG_GROUPS,
    ORGANIZATIONS,
    USERS,
)
from app.core.email import MailerDep, send_batch
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.lessons import catalog as C
from app.orgs import coord
from app.orgs.scope import ACTIONS, NOT_FOUND, OrgScope, Scope
from app.seek import points_rules as P
from app.trust import retention as RT

staff = APIRouter(prefix="/api/org/{org_id}/courses", tags=["org-college"])
me = APIRouter(prefix="/api/me/course-assignments", tags=["job seekers"])

CHUNK = 500
MAX_SEND = 2000
SHOW_AFTER_DEADLINE = 30  # days an assignment still counts for "behind" (and shows on Home) after its deadline
ERRORS = {
    "past": "Pick a deadline after today.",
    "too_soon": f"Give students at least {R.MIN_DAYS} days: pick a later deadline.",
    "too_far": f"Pick a deadline within {R.MAX_AHEAD} days.",
}

RT.register(
    RT.DataType(
        "college_course_students",
        "Courses your college gave you (which course, its deadline)",
        180,
        30,
        730,
        COURSE_ASSIGN_STUDENTS,
        field="ends_at",
        note="Deleted by the daily job 180 days after the deadline, or with the account",
    )
)


class WeeklyIn(CamelModel):
    opens: date
    per_week: int = Field(1, ge=1, le=R.MAX_PER_WEEK)


class AssignIn(CamelModel):
    course: str = Field(min_length=2, max_length=20)
    deadline: date
    group: str | None = Field(None, max_length=64)
    batch: int | None = Field(None, ge=1990, le=2100)
    dept: str = Field("", max_length=80)
    weekly: WeeklyIn | None = None


def _today() -> str:
    return P.ist_day(now())


def _chunks(ids: list[str]) -> list[list[str]]:
    return [ids[i : i + CHUNK] for i in range(0, len(ids), CHUNK)]


# ---------- what the courses are ----------


async def live_lessons(db) -> dict[str, list[str]]:
    """{course: its live lessons in course order} (lessons the Admin hid are left out)."""
    from app.lessons import overrides as O

    hidden = await O.hidden_ids(db)
    return {c: [x for x in ids if x not in hidden] for c, ids in C.LESSONS.items()}


def catalog(lessons: dict[str, list[str]]) -> list[dict[str, Any]]:
    return [
        {"id": c, "name": R.course_name(c), "lessons": len(ids), "chapters": R.chapters(ids)}
        for c, ids in lessons.items()
        if ids
    ]


# ---------- records (read only; pass only consenting uids, or the signed-in student's own) ----------


async def done_lessons(db, uids: list[str]) -> dict[str, set[str]]:
    """{uid: lessons finished} (SCF-3: the SQL course's strict rule, app/lessons/finished.py; batched per chunk)."""
    from app.lessons import finished as F

    return {u: ls for u, ls in (await F.finished_sets(db, uids)).items() if ls}


async def step_records(db, uids: list[str]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    proj = {"user_id": 1, "lesson": 1, "course": 1, "quiz": 1, "assignment": 1, "updated_at": 1, "created_at": 1}
    for part in _chunks(uids):
        async for d in db[LESSON_STEPS].find({"user_id": {"$in": part}}, proj):
            out.setdefault(d["user_id"], []).append(d)
    return out


async def exam_results(db, uids: list[str]) -> dict[str, list[dict[str, Any]]]:
    """{uid: [exam_result rows]} from L3's exam tries (nothing when that collection is not there yet)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for part in _chunks(uids):
        async for d in db[R.EXAM_COLLECTION].find({"user_id": {"$in": part}}):
            r = R.exam_result(d)
            if r:
                out.setdefault(d["user_id"], []).append(r)
    return out


# ---------- assignments ----------


def _visible(scope: Scope, a: dict[str, Any]) -> bool:
    if scope.group_ids is not None and not set(a["group_ids"]) & set(scope.group_ids):
        return False
    return coord.sees_dept(scope, a.get("dept"))


async def _assignment(db, scope: Scope, aid: str) -> dict[str, Any]:
    a = await db[COURSE_ASSIGNS].find_one({"_id": aid, "org_id": scope.org_id, "kind": R.KIND})
    if not a or not _visible(scope, a):
        raise NOT_FOUND
    return a


def _can_manage(scope: Scope) -> bool:
    return "manage" in ACTIONS[scope.role] and coord.can(scope, "plans")


def _writable(scope: Scope, a: dict[str, Any]) -> None:
    scope.require("manage")
    coord.require(scope, "plans")
    if scope.group_ids is not None and not set(a["group_ids"]) <= set(scope.group_ids):
        raise ApiError(403, "some_groups", "This course is given to groups you don’t manage. Ask your Owner.")
    if not coord.owns_dept(scope, a.get("dept")):
        raise ApiError(403, "dept_outside", "This course is given to departments you don’t manage. Ask your Owner.")


async def _audience(db, scope: Scope, body: AssignIn) -> tuple[list[dict[str, Any]], list[str]]:
    coord.require_dept(scope, body.dept)
    groups = await scoped_groups(db, scope, [body.group] if body.group else None)
    people = D.apply_filters(
        await RD.consenting_students(db, scope, [body.group] if body.group else None), body.batch, body.dept
    )
    if not people:
        raise ApiError(
            422, "no_students", "No students who share with your college match this group, batch and department yet."
        )
    return people, [g["_id"] for g in groups]


def _fields(body: AssignIn, lessons: list[str], start: str) -> dict[str, Any]:
    w = body.weekly
    return {
        "course": body.course,
        "start": start,
        "deadline": body.deadline.isoformat(),
        "unlock": R.unlock_dates(R.chapters(lessons), w.opens.isoformat(), w.per_week) if w else None,
        "opens": w.opens.isoformat() if w else None,
        "per_week": w.per_week if w else None,
        "group": body.group,
        "batch": body.batch,
        "dept": " ".join(body.dept.split()),
    }


async def _assign(db, a: dict[str, Any], people: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Rows = exactly these people (others removed). Returns the newly assigned people (for the notice)."""
    uids = [p["user_id"] for p in people]
    await db[COURSE_ASSIGN_STUDENTS].delete_many({"assign_id": a["_id"], "user_id": {"$nin": uids}})
    had = set(await db[COURSE_ASSIGN_STUDENTS].distinct("user_id", {"assign_id": a["_id"]}))
    ends = at_ist(a["deadline"], "00:00")
    t = now()
    for p in people:
        await db[COURSE_ASSIGN_STUDENTS].update_one(
            {"_id": f"{a['_id']}:{p['user_id']}"},
            {
                "$set": {
                    "kind": R.KIND,
                    "assign_id": a["_id"],
                    "org_id": a["org_id"],
                    "user_id": p["user_id"],
                    "membership_id": p["id"],
                    "group_id": p["group_id"],
                    "course": a["course"],
                    "ends_at": ends,
                },
                "$setOnInsert": {"assigned_at": t, "notify": "queued"},
            },
            upsert=True,
        )
    return [p for p in people if p["user_id"] not in had]


async def _assigned(db, ids: list[str], allowed: set[str]) -> dict[str, list[str]]:
    """{assignment id: [uid]} of the assigned students who may be shown (allowed = consenting uids in the scope)."""
    out: dict[str, list[str]] = {i: [] for i in ids}
    async for r in db[COURSE_ASSIGN_STUDENTS].find({"assign_id": {"$in": ids}}, {"assign_id": 1, "user_id": 1}):
        if r["user_id"] in allowed:
            out[r["assign_id"]].append(r["user_id"])
    return out


async def _group_names(db, scope: Scope) -> dict[str, str]:
    return {g["_id"]: g["name"] async for g in db[ORG_GROUPS].find({"org_id": scope.org_id}, {"name": 1})}


def _out(a: dict[str, Any], rows: list[dict[str, Any]], today: str, names: dict[str, str]) -> dict[str, Any]:
    return {
        "id": a["_id"],
        "course": a["course"],
        "name": R.course_name(a["course"]),
        "start": a["start"],
        "deadline": a["deadline"],
        "status": R.status(a["start"], a["deadline"], today),
        "weekly": {"opens": a["opens"], "perWeek": a["per_week"]} if a.get("unlock") else None,
        "unlock": a.get("unlock"),
        "group": a.get("group"),
        "groups": [names.get(g, "") for g in a["group_ids"]],
        "batch": a.get("batch"),
        "dept": a.get("dept") or None,
        **R.summary(rows),
    }


# ---------- behind (the at-risk list and the Dashboard) ----------


async def behind_map(db, org_id: str, uids: list[str], today: str | None = None) -> dict[str, list[str]]:
    """{uid: [course names this student is behind on]} for this college's running assignments (and those whose
    deadline passed in the last SHOW_AFTER_DEADLINE days). Pass only consenting uids."""
    today = today or _today()
    if not uids:
        return {}
    q = {
        "org_id": org_id,
        "kind": R.KIND,
        "start": {"$lte": today},
        "deadline": {"$gte": R.shift(today, -SHOW_AFTER_DEADLINE)},
    }
    assigns = {a["_id"]: a async for a in db[COURSE_ASSIGNS].find(q)}
    if not assigns:
        return {}
    want = set(uids)
    rows: dict[str, list[str]] = {}
    async for r in db[COURSE_ASSIGN_STUDENTS].find(
        {"assign_id": {"$in": list(assigns)}}, {"assign_id": 1, "user_id": 1}
    ):
        if r["user_id"] in want:
            rows.setdefault(r["user_id"], []).append(r["assign_id"])
    if not rows:
        return {}
    lessons = await live_lessons(db)
    done = await done_lessons(db, list(rows))
    out: dict[str, list[str]] = {}
    for u, ids in rows.items():
        names = []
        for i in sorted(ids, key=lambda i: assigns[i]["deadline"]):
            a = assigns[i]
            pc = R.pace(
                lessons.get(a["course"], []), done.get(u, set()), a["start"], a["deadline"], today, a.get("unlock")
            )
            if pc["behind"] and R.course_name(a["course"]) not in names:
                names.append(R.course_name(a["course"]))
        if names:
            out[u] = names
    return out


# ---------- staff ----------


@staff.get("")
async def overview(
    db: DB,
    scope: OrgScope,
    group: str | None = Query(None, max_length=64),
    batch: int | None = Query(None, ge=1990, le=2100),
    dept: str = Query("", max_length=80),
) -> dict[str, Any]:
    await _org(db, scope)
    today = _today()
    everyone = await RD.consenting_students(db, scope, [group] if group else None)  # the only door; others 404
    people = D.apply_filters(everyone, batch, dept)
    uids = [p["user_id"] for p in people]
    lessons = await live_lessons(db)
    done = await done_lessons(db, uids)
    steps = await step_records(db, uids)
    exams = await exam_results(db, uids)
    courses = [R.course_stats(c, ids, uids, done, steps, exams) for c, ids in lessons.items() if ids]
    q: dict[str, Any] = {"org_id": scope.org_id, "kind": R.KIND}
    if scope.group_ids is not None:
        q["group_ids"] = {"$in": scope.group_ids}
    docs = [
        a
        for a in await db[COURSE_ASSIGNS].find(q).sort("deadline", 1).limit(R.MAX_ASSIGNS).to_list(None)
        if _visible(scope, a)
    ]
    shown = {p["user_id"] for p in people}  # the filters apply to the assignments' numbers too
    assigned = await _assigned(db, [a["_id"] for a in docs], shown)
    names = await _group_names(db, scope)
    rows = []
    for a in docs:
        prs = [
            R.pace(lessons.get(a["course"], []), done.get(u, set()), a["start"], a["deadline"], today, a.get("unlock"))
            for u in assigned[a["_id"]]
        ]
        rows.append(_out(a, prs, today, names))
    return {
        "today": today,
        "filters": {"group": group, "batch": batch, "dept": " ".join(dept.split()) or None},
        "options": {
            "groups": [{"id": g["_id"], "name": g["name"]} for g in await scoped_groups(db, scope)],
            **D.options(everyone),
        },
        "students": len(people),
        "courses": courses,
        "assignments": rows,
        "catalog": catalog(lessons),
        "canManage": _can_manage(scope),
        "rules": R.rules(),
    }


async def _detail(db, scope: Scope, a: dict[str, Any], today: str) -> dict[str, Any]:
    people = {p["user_id"]: p for p in await RD.consenting_students(db, scope)}
    uids = (await _assigned(db, [a["_id"]], set(people)))[a["_id"]]
    lessons = (await live_lessons(db)).get(a["course"], [])
    done = await done_lessons(db, uids)
    steps = await step_records(db, uids)
    exams = await exam_results(db, uids)
    students = []
    for u in uids:
        p = people[u]
        pc = R.pace(lessons, done.get(u, set()), a["start"], a["deadline"], today, a.get("unlock"))
        mine = R.course_stats(a["course"], lessons, [u], done, steps, exams)
        students.append(
            {
                "id": p["id"],
                "name": p["name"],
                "roll": p["roll"],
                "branch": p["branch"],
                "group": p["group"],
                **{k: pc[k] for k in ("done", "total", "pct", "expected", "behind", "overdue", "finished")},
                "quizAvg": mine["quizAvg"],
                "assignments": mine["assignmentsSubmitted"],
                "examPassed": bool(mine["examPassed"]) if mine["examTook"] else None,
            }
        )
    students.sort(key=lambda r: (not r["behind"], r["pct"], r["roll"] or "~", r["name"].casefold()))
    return {
        **_out(
            a,
            [{k: s[k] for k in ("pct", "behind", "finished")} for s in students],
            today,
            await _group_names(db, scope),
        ),
        "today": today,
        "lessons": len(lessons),
        "course": a["course"],
        "students": students,
        "canManage": _can_manage(scope),
        "stats": R.course_stats(a["course"], lessons, uids, done, steps, exams),
    }


@staff.get("/assignments/{aid}")
async def get_assignment(aid: str, db: DB, scope: OrgScope) -> dict[str, Any]:
    await _org(db, scope)
    return await _detail(db, scope, await _assignment(db, scope, aid), _today())


async def _lessons_of(db, course: str) -> list[str]:
    ids = (await live_lessons(db)).get(course) or []
    if not ids:
        raise ApiError(422, "course", "Pick one of the nm7 courses.")
    return ids


def _check(today: str, body: AssignIn) -> None:
    try:
        R.check_deadline(today, body.deadline.isoformat())
    except R.AssignError as e:
        raise ApiError(422, e.code, ERRORS[e.code]) from None
    if body.weekly and not (today <= body.weekly.opens.isoformat() <= body.deadline.isoformat()):
        raise ApiError(422, "opens", "The first chapter opens between today and the deadline.")


@staff.post("/assignments", status_code=201)
async def create(body: AssignIn, request: Request, db: DB, mailer: MailerDep, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    scope.require("manage")
    coord.require(scope, "plans")
    today = _today()
    lessons = await _lessons_of(db, body.course)
    _check(today, body)
    if await db[COURSE_ASSIGNS].count_documents({"org_id": scope.org_id, "kind": R.KIND}) >= R.MAX_ASSIGNS:
        raise ApiError(422, "too_many", f"At most {R.MAX_ASSIGNS} course assignments: delete an old one first.")
    people, group_ids = await _audience(db, scope, body)
    t = now()
    a = {
        "_id": new_id(),
        "kind": R.KIND,
        "org_id": scope.org_id,
        **_fields(body, lessons, today),
        "group_ids": group_ids,
        "created_by": scope.actor_id,
        "created_at": t,
        "updated_at": t,
    }
    await db[COURSE_ASSIGNS].insert_one(a)
    fresh = await _assign(db, a, people)
    sent = await notify(db, mailer, o, a, fresh)
    await log(
        db,
        scope,
        request,
        "course_assign_create",
        a["_id"],
        course=a["course"],
        deadline=a["deadline"],
        students=len(people),
        weekly=bool(a["unlock"]),
        **sent,
    )
    return {**await _detail(db, scope, a, today), "notice": sent}


@staff.put("/assignments/{aid}")
async def edit(
    aid: str, body: AssignIn, request: Request, db: DB, mailer: MailerDep, scope: OrgScope
) -> dict[str, Any]:
    o = await _org(db, scope)
    a = await _assignment(db, scope, aid)
    _writable(scope, a)
    today = _today()
    lessons = await _lessons_of(db, body.course)
    _check(today, body)
    people, group_ids = await _audience(db, scope, body)
    if scope.group_ids is not None and not set(group_ids) <= set(scope.group_ids):
        raise ApiError(403, "some_groups", "Pick only groups you manage.")
    sets = {
        **_fields(body, lessons, a["start"]),
        "group_ids": group_ids,
        "updated_by": scope.actor_id,
        "updated_at": now(),
    }
    if body.course != a["course"]:
        await db[COURSE_ASSIGN_STUDENTS].delete_many({"assign_id": aid})  # another course: a new notice for all
    await db[COURSE_ASSIGNS].update_one({"_id": aid}, {"$set": sets})
    a = {**a, **sets}
    fresh = await _assign(db, a, people)
    sent = await notify(db, mailer, o, a, fresh)
    await log(
        db,
        scope,
        request,
        "course_assign_update",
        aid,
        course=a["course"],
        deadline=a["deadline"],
        students=len(people),
        weekly=bool(a["unlock"]),
        **sent,
    )
    return {**await _detail(db, scope, a, today), "notice": sent}


@staff.delete("/assignments/{aid}", status_code=204)
async def delete(aid: str, request: Request, db: DB, scope: OrgScope) -> Response:
    await _org(db, scope)
    a = await _assignment(db, scope, aid)
    _writable(scope, a)
    await db[COURSE_ASSIGNS].delete_one({"_id": aid})
    await db[COURSE_ASSIGN_STUDENTS].delete_many({"assign_id": aid})
    await log(db, scope, request, "course_assign_delete", aid, course=a["course"], deadline=a["deadline"])
    return Response(status_code=204)


# ---------- the email notice ----------


def _email(u: dict[str, Any], org_name: str, a: dict[str, Any], mid: str):
    from app.core.config import get_settings
    from app.orgs import emails
    from app.orgs.service import opt_out_token

    stop = f"{get_settings().site_url}/groups/stop?t={opt_out_token(mid)}"
    d = date.fromisoformat(a["deadline"])
    when = f"{d.day} {d:%b %Y}"
    return emails.course_assigned(
        u["email"], u.get("name") or "", org_name, R.course_name(a["course"]), when, bool(a.get("unlock")), stop
    )


async def _send(db, mailer, o: dict[str, Any], a: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, int]:
    """Send the notice for these college_course_students rows (status queued); each is checked first."""
    out = {"sent": 0, "skipped": 0, "failed": 0}
    if not rows:
        return out
    uids = [r["user_id"] for r in rows]
    users = {
        u["_id"]: u
        async for u in db[USERS].find(
            {"_id": {"$in": uids}, "disabled_at": None}, {"email": 1, "name": 1, "demo": 1, "email_bounced": 1}
        )
    }
    ok_m = {
        m["_id"]
        async for m in db[MEMBERSHIPS].find(
            {"_id": {"$in": [r["membership_id"] for r in rows]}, **RD.SHARE_Q, "reminders_opt_out": {"$ne": True}},
            {"_id": 1},
        )
    }
    todo = []
    for r in rows:
        u = users.get(r["user_id"]) or {}
        skip = (
            o.get("demo")
            or u.get("demo")
            or not u.get("email")
            or u.get("email_bounced")
            or r["membership_id"] not in ok_m
        )
        claimed = await db[COURSE_ASSIGN_STUDENTS].update_one(
            {"_id": r["_id"], "notify": "queued"}, {"$set": {"notify": "skipped" if skip else "sending"}}
        )
        if not claimed.modified_count:
            continue
        if skip:
            out["skipped"] += 1
        else:
            todo.append((r, u))
    if todo:
        results = await send_batch(mailer, [_email(u, o.get("name") or "", a, r["membership_id"]) for r, u in todo])
        for (r, _), ok in zip(todo, results, strict=True):
            await db[COURSE_ASSIGN_STUDENTS].update_one(
                {"_id": r["_id"]},
                {"$set": {"notify": "sent" if ok else "failed", "notified_at": now() if ok else None}},
            )
            out["sent" if ok else "failed"] += 1
    return out


async def notify(db, mailer, o: dict[str, Any], a: dict[str, Any], people: list[dict[str, Any]]) -> dict[str, int]:
    """The notice to newly assigned students: now, or queued during quiet hours (21:00 to 09:00 IST)."""
    if not people:
        return {"sent": 0, "queued": 0, "skipped": 0, "failed": 0}
    if A.quiet(now().astimezone(IST).hour):
        return {"sent": 0, "queued": len(people), "skipped": 0, "failed": 0}
    ids = [f"{a['_id']}:{p['user_id']}" for p in people[:MAX_SEND]]
    rows = await db[COURSE_ASSIGN_STUDENTS].find({"_id": {"$in": ids}, "notify": "queued"}).to_list(None)
    return {**await _send(db, mailer, o, a, rows), "queued": max(0, len(people) - MAX_SEND)}


async def send_queued(db, mailer, at: datetime | None = None, cap: int = MAX_SEND) -> int:
    """The automation pass: notices left queued (quiet hours, or over the limit) go out from 09:00 IST."""
    t = at or now()
    if A.quiet(t.astimezone(IST).hour):
        return 0
    rows = await db[COURSE_ASSIGN_STUDENTS].find({"notify": "queued"}).sort("assigned_at", 1).limit(cap).to_list(None)
    n = 0
    by: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by.setdefault(r["assign_id"], []).append(r)
    for aid, rs in by.items():
        a = await db[COURSE_ASSIGNS].find_one({"_id": aid})
        o = await db[ORGANIZATIONS].find_one({"_id": (a or {}).get("org_id")}, {"name": 1, "demo": 1}) if a else None
        if not a or not o:
            await db[COURSE_ASSIGN_STUDENTS].update_many(
                {"_id": {"$in": [r["_id"] for r in rs]}}, {"$set": {"notify": "skipped"}}
            )
            continue
        n += (await _send(db, mailer, o, a, rs))["sent"]
    return n


# ---------- the student's own ----------


async def _mine(db, uid: str, today: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """[(assignment, row)] given to me by colleges I share with now, shown until SHOW_AFTER_DEADLINE days after the
    deadline."""
    rows = await db[COURSE_ASSIGN_STUDENTS].find({"user_id": uid, "kind": R.KIND}).to_list(None)
    if not rows:
        return []
    sharing = {
        m["_id"]
        async for m in db[MEMBERSHIPS].find(
            {"_id": {"$in": [r["membership_id"] for r in rows]}, "user_id": uid, **RD.SHARE_Q}, {"_id": 1}
        )
    }
    rows = [r for r in rows if r["membership_id"] in sharing]
    q = {
        "_id": {"$in": [r["assign_id"] for r in rows]},
        "kind": R.KIND,
        "deadline": {"$gte": R.shift(today, -SHOW_AFTER_DEADLINE)},
    }
    assigns = {a["_id"]: a async for a in db[COURSE_ASSIGNS].find(q)}
    return [(assigns[r["assign_id"]], r) for r in rows if r["assign_id"] in assigns]


def merged_locks(pairs: list[tuple[dict[str, Any], dict[str, Any]]], today: str) -> dict[str, dict[str, str]]:
    """{course: {chapter: opens on}} for the courses I have from running assignments (deadline not passed)."""
    by: dict[str, list[dict[str, str] | None]] = {}
    for a, _ in pairs:
        if a["deadline"] >= today:
            by.setdefault(a["course"], []).append(a.get("unlock"))
    out = {}
    for c, us in by.items():
        shut = R.locked(R.merge_unlocks(us), today)
        if shut:
            out[c] = shut
    return out


async def my_courses(db, uid: str, today: str | None = None) -> dict[str, Any]:
    """{courses: [my assigned courses, soonest deadline first], locks: {course: {chapter: opens on}}}."""
    today = today or _today()
    pairs = await _mine(db, uid, today)
    if not pairs:
        return {"courses": [], "locks": {}}
    lessons = await live_lessons(db)
    done = (await done_lessons(db, [uid])).get(uid, set())
    names = {
        o["_id"]: o.get("name") or ""
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": list({a["org_id"] for a, _ in pairs})}}, {"name": 1})
    }
    out = []
    for a, _ in sorted(pairs, key=lambda p: (p[0]["deadline"], p[0]["course"])):
        ls = lessons.get(a["course"], [])
        pc = R.pace(ls, done, a["start"], a["deadline"], today, a.get("unlock"))
        shut = R.locked(a.get("unlock"), today) if a["deadline"] >= today else {}
        nxt = min(shut.items(), key=lambda kv: kv[1]) if shut else None
        out.append(
            {
                "id": a["_id"],
                "course": a["course"],
                "name": R.course_name(a["course"]),
                "college": names.get(a["org_id"], ""),
                "start": a["start"],
                "deadline": a["deadline"],
                "status": R.status(a["start"], a["deadline"], today),
                "progress": pc,
                "nextOpen": {"chapter": int(nxt[0]), "date": nxt[1]} if nxt else None,
            }
        )
    return {"courses": out, "locks": merged_locks(pairs, today)}


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    today = _today()
    return {"today": today, **await my_courses(db, auth.user.id, today)}


# ---------- DPDP ----------


async def export(db, uid: str) -> list[dict[str, Any]]:
    """For "Download my data": every course assignment, with its dates and my progress worked out now."""
    rows = await db[COURSE_ASSIGN_STUDENTS].find({"user_id": uid}).sort("assigned_at", 1).to_list(None)
    if not rows:
        return []
    assigns = {a["_id"]: a async for a in db[COURSE_ASSIGNS].find({"_id": {"$in": [r["assign_id"] for r in rows]}})}
    today = _today()
    lessons = await live_lessons(db)
    done = (await done_lessons(db, [uid])).get(uid, set())
    out = []
    for r in rows:
        a = assigns.get(r["assign_id"]) or {}
        pc = R.pace(lessons.get(a["course"], []), done, a["start"], a["deadline"], today) if a else None
        out.append(
            {
                "course": r.get("course"),
                "start": a.get("start"),
                "deadline": a.get("deadline"),
                "weekly": a.get("unlock"),
                "assignedAt": r["assigned_at"].isoformat() if isinstance(r.get("assigned_at"), datetime) else None,
                "notice": r.get("notify"),
                "progress": {k: pc[k] for k in ("done", "total", "pct")} if pc else None,
            }
        )
    return out


async def erase(db, uid: str) -> dict[str, int]:
    return {"college_course_students": (await db[COURSE_ASSIGN_STUDENTS].delete_many({"user_id": uid})).deleted_count}
