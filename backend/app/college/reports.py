"""The college Dashboard's reports (Plan C, C5): a printable readiness report (PDF), a student CSV, NAAC / NIRF-friendly
stats and the Monday email to the college's Owner. Rules are in app/college/reports_rules.py.

  GET /api/org/{org_id}/readiness/reports?group=&batch=&dept=     what the Reports card shows: rights, the stats
                                                                   (counts only) and my weekly email switch
  GET /api/org/{org_id}/readiness/report.pdf?group=&batch=&dept=  the readiness report of this view ("print")
  GET /api/org/{org_id}/readiness/export.csv?group=&batch=&dept=  one row per student in this view ("export")
  GET /api/org/{org_id}/readiness/stats.csv?group=&batch=&dept=   the stats as a CSV, counts only ("print")
  PUT /api/org/{org_id}/readiness/weekly-email {on}                my Monday email on / off (Owner, or a coordinator
                                                                   who sees every group)

Who may (server-side, every request): staff of this college or institute through the Scope (anyone else, and any
other kind of organization: 404), every plan. A coordinator limited to some groups sees only those groups' students
in every report. The PDF and the stats need "print" (every staff role), the student CSV needs "export" (Owner and
coordinators; viewers get 403). Every download is written to the college's Activity log.

Who is in a report: only readiness.consenting_students (active, agreed to share, not rejected, account not
disabled), then the Dashboard's batch and department filters. Nobody who stopped sharing or left ever appears.

The weekly email (automation pass, `weekly_if_due`): once per college per ISO week, claimed atomically in
readiness_weekly (_id = org:week) before anything is sent, from Monday 09:00 IST (09:00 to 21:00, Monday to
Wednesday). Email only, through the existing mailer: never WhatsApp or SMS. It goes to the college's Owners and
coordinators who see every group, unless they turned it off (org_staff.readiness_weekly_off); demo colleges and demo,
disabled or bounced accounts are skipped, and a college with no sharing students gets no email that week. The log row
keeps counts only (no names, no recipients) and is deleted after 400 days.
PR D (department coordinators): every coordinator whose "see readiness" switch is on also gets it, worked out for
their own scope (their groups and departments, app/orgs/coord.py); one with no student of theirs sharing that week gets
none. Their numbers are kept per staff row in the same log row for next week's change (counts only).
"""

import csv
import io
from datetime import date, datetime, time, timedelta
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from pymongo.errors import DuplicateKeyError

from app.college import atrisk as AR
from app.college import atrisk_rules as A
from app.college import dashboard as DB_
from app.college import dashboard_rules as D
from app.college import readiness as RD
from app.college import reports_rules as RR
from app.college.common import log, scoped_groups
from app.core.db import (
    DB,
    ORG_STAFF,
    ORGANIZATIONS,
    POINTS_DAYS,
    READINESS_PLANS,
    READINESS_WEEKLY,
    SPRINT_STUDENTS,
    SPRINTS,
    USERS,
)
from app.core.email import Mailer, send_batch
from app.core.errors import ApiError
from app.core.exports import CSV_BOM
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.orgs import coord
from app.orgs.scope import ACTIONS, OrgScope, Scope, staff_scope
from app.seek import points_rules as P

staff = APIRouter(prefix="/api/org/{org_id}/readiness", tags=["org-college"])

CHUNK = 500
WEEKLY_CAP = 40  # colleges per automation pass (the rest follow in the next passes)
WEEKLY_KEEP_DAYS = 400
NOT_ELIGIBLE = ApiError(
    403, "not_eligible", "The weekly email goes to the college’s Owner and coordinators who can see readiness."
)


class WeeklyIn(CamelModel):
    on: bool


def _chunks(ids: list[str]) -> list[list[str]]:
    return [ids[i : i + CHUNK] for i in range(0, len(ids), CHUNK)]


def _filters(group: str | None, batch: int | None, dept: str) -> dict[str, Any]:
    return {"group": group, "batch": batch, "dept": " ".join(dept.split()) or None}


async def _label(db, scope: Scope, o: dict[str, Any], group: str | None, batch: int | None, dept: str) -> str:
    """ "Sri Venkateswara College · B.Tech 2027 · Batch 2027 · CSE" (the view the report describes)."""
    parts = [o.get("name") or ""]
    parts.append((await scoped_groups(db, scope, [group]))[0]["name"] if group else "All groups")
    if batch:
        parts.append(f"Batch {batch}")
    if " ".join(dept.split()):
        parts.append(" ".join(dept.split()))
    return " · ".join(p for p in parts if p)


async def view(db, scope: Scope, o: dict[str, Any], people: list[dict[str, Any]], today: str) -> dict[str, Any]:
    """The Dashboard's numbers for these (consenting, filtered) students, plus each student's facts with their name."""
    uids = [p["user_id"] for p in people]
    snaps = await RD.latest_snapshots(db, uids, today)
    history = await RD.snapshots_between(db, uids, P.shift(today, -7 * D.TREND_WEEKS), today)
    live = await DB_.live_days(db, uids, min(P.monday(today), P.shift(today, -D.INACTIVE_DAYS)), today)
    from app.billing.subscription import limits_of
    from app.college import course_assign as CA

    behind = await CA.behind_map(db, scope.org_id, uids, today)  # PR L4: the at-risk list's rule
    fs = [{**D.facts(p, snaps.get(p["user_id"]), history.get(p["user_id"], []), live.get(p["user_id"], {}), today,
                     behind.get(p["user_id"])), "name": p.get("name", "")} for p in people]  # fmt: skip
    seats = limits_of(o)["members"]
    return {
        "fs": fs,
        "seats": seats,
        "numbers": D.numbers(fs, seats),
        "bar": D.bar(fs),
        "grid": D.grid(fs),
        "trend": D.trend(history, uids, today),
        "small": 0 < len(fs) < D.SMALL_GROUP,
    }


async def activities(db, org_id: str, uids: list[str], today: str) -> dict[str, int]:
    """Counts for the stats: practice activities (last 30 days and this academic year, June to May), student practice
    days this academic year, catch-up plans given and drive prep sprint places this academic year."""
    from app.college.report import academic_year

    ay = academic_year(date.fromisoformat(today))
    start = f"{ay}-06-01"
    start_t = datetime.combine(date(ay, 6, 1), time.min, IST)
    recent = P.shift(today, -29)
    out = {"recent": 0, "year": 0, "days": 0, "plans": 0, "sprints": 0}
    for part in _chunks(uids):
        cur = await db[POINTS_DAYS].aggregate([
            {"$match": {"user_id": {"$in": part}, "day": {"$gte": min(start, recent), "$lte": today},
                        "count": {"$gt": 0}}},
            {"$group": {"_id": None,
                        "year": {"$sum": {"$cond": [{"$gte": ["$day", start]}, "$count", 0]}},
                        "days": {"$sum": {"$cond": [{"$gte": ["$day", start]}, 1, 0]}},
                        "recent": {"$sum": {"$cond": [{"$gte": ["$day", recent]}, "$count", 0]}}}},
        ])  # fmt: skip
        async for r in cur:
            for k in ("year", "days", "recent"):
                out[k] += int(r.get(k) or 0)
        q = {"org_id": org_id, "user_id": {"$in": part}}
        plans = {**q, "kind": "catchup", "created_at": {"$gte": start_t}}
        out["plans"] += await db[READINESS_PLANS].count_documents(plans)
        out["sprints"] += await db[SPRINT_STUDENTS].count_documents({**q, "assigned_at": {"$gte": start_t}})
    return out


async def sprint_progress(db, org_id: str, uids: list[str], today: str) -> dict[str, list[tuple[dict, dict]]]:
    """{uid: [(sprint, progress)]} of this college's drive prep sprints up to their drive day."""
    from app.college import sprint_rules as SR
    from app.college import sprints as SP

    rows: list[dict[str, Any]] = []
    for part in _chunks(uids):
        rows += await db[SPRINT_STUDENTS].find({"org_id": org_id, "user_id": {"$in": part}, "kind": SR.KIND},
                                               {"plan_id": 1, "user_id": 1}).to_list(None)  # fmt: skip
    if not rows:
        return {}
    q = {"_id": {"$in": list({r["plan_id"] for r in rows})}, "org_id": org_id, "drive_date": {"$gte": today}}
    sprints = {s["_id"]: s for s in await db[SPRINTS].find(q).sort("drive_date", 1).to_list(None)}
    rows = [r for r in rows if r["plan_id"] in sprints]
    if not rows:
        return {}
    first = min(sprints[r["plan_id"]]["start"] for r in rows)
    who = list({r["user_id"] for r in rows})
    acts = await SP.activity_days(db, who, first, today) if first <= today else {}
    out: dict[str, list[tuple[dict, dict]]] = {}
    for r in sorted(rows, key=lambda r: sprints[r["plan_id"]]["drive_date"]):
        s = sprints[r["plan_id"]]
        out.setdefault(r["user_id"], []).append((s, SR.progress(s["plan"]["days"], acts.get(r["user_id"], {}), today)))
    return out


async def student_rows(db, scope: Scope, people: list[dict[str, Any]], today: str) -> list[list[Any]]:
    """The student CSV's rows (formula-safe), department then name."""
    fs = await AR.facts(db, people, today, scope.org_id)
    uids = [p["user_id"] for p in people]
    x = await AR._extras(db, scope.org_id, uids, today)
    sp = await sprint_progress(db, scope.org_id, uids, today)
    rows = []
    for f in RR.sort_rows(fs):
        u = f["person"]["user_id"]
        snap = f["snap"] or {}
        chips = (A.reasons(snap.get("scores") or {}, f["lastActive"], today, u in x["resume"], u in x["mock"],
                           f["behind"]) if f["atRisk"] else [])  # fmt: skip
        rows.append(RR.student_row(f, chips, x["nm7"].get(u), x["plans"].get(u), sp.get(u, [])))
    return rows


def _csv(rows: list[list[Any]]) -> str:
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    return CSV_BOM + buf.getvalue()


def _file(body: str | bytes, media: str, name: str) -> Response:
    headers = {"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"}
    return Response(body, media_type=media, headers=headers)


# ---------- the weekly email switch ----------


def weekly_eligible(scope: Scope) -> bool:
    """The college's Owner, or a coordinator who may see readiness (PR D: their own groups and departments)."""
    return bool(scope.is_staff and scope.staff_id) and (
        scope.role == "owner" or (scope.role == "coordinator" and scope.can("readiness"))
    )


async def _weekly_state(db, scope: Scope) -> dict[str, Any]:
    on = False
    if weekly_eligible(scope):
        st = await db[ORG_STAFF].find_one({"_id": scope.staff_id}, {"readiness_weekly_off": 1}) or {}
        on = not st.get("readiness_weekly_off")
    last = await db[READINESS_WEEKLY].find_one({"org_id": scope.org_id, "status": "sent"}, sort=[("created_at", -1)])
    return {
        "eligible": weekly_eligible(scope),
        "on": on,
        "when": "Mondays from 9 AM IST",
        "lastSent": last["sent_at"].isoformat() if last and isinstance(last.get("sent_at"), datetime) else None,
    }


# ---------- endpoints ----------


async def _people(db, scope: Scope, group: str | None, batch: int | None, dept: str) -> list[dict[str, Any]]:
    return await AR._people(db, scope, group, batch, dept)  # readiness.consenting_students + the Dashboard filters


Group = Query(None, max_length=64)
Batch = Query(None, ge=1990, le=2100)
Dept = Query("", max_length=80)


@staff.get("/reports")
async def reports(db: DB, scope: OrgScope, group: str | None = Group, batch: int | None = Batch,
                  dept: str = Dept) -> dict[str, Any]:  # fmt: skip
    o = await DB_._org(db, scope)
    today = P.ist_day(now())
    people = await _people(db, scope, group, batch, dept)
    v = await view(db, scope, o, people, today)
    acts = await activities(db, scope.org_id, [p["user_id"] for p in people], today)
    return {
        "today": today,
        "filters": _filters(group, batch, dept),
        "can": {
            "pdf": "print" in ACTIONS[scope.role],
            "csv": "export" in ACTIONS[scope.role],
            "stats": "print" in ACTIONS[scope.role],
        },  # fmt: skip
        "stats": RR.stats(v["fs"], v["seats"], acts),
        "weekly": await _weekly_state(db, scope),
    }


@staff.get("/report.pdf")
async def report_pdf(request: Request, db: DB, scope: OrgScope, group: str | None = Group, batch: int | None = Batch,
                     dept: str = Dept) -> Response:  # fmt: skip
    o = await DB_._org(db, scope)
    scope.require("print")
    today = P.ist_day(now())
    people = await _people(db, scope, group, batch, dept)
    v = await view(db, scope, o, people, today)
    label = await _label(db, scope, o, group, batch, dept)
    from app.college import reports_pdf

    pdf = reports_pdf.render(label, today, v, RR.top_performers(v["fs"]))
    data = _filters(group, batch, dept)
    await log(db, scope, request, "readiness_report", None, format="pdf", students=len(people), **data)
    return _file(pdf, "application/pdf", f"readiness_report_{today}.pdf")


@staff.get("/export.csv")
async def export_csv(request: Request, db: DB, scope: OrgScope, group: str | None = Group, batch: int | None = Batch,
                     dept: str = Dept) -> Response:  # fmt: skip
    await DB_._org(db, scope)
    scope.require("export")
    today = P.ist_day(now())
    people = await _people(db, scope, group, batch, dept)
    rows = await student_rows(db, scope, people, today)
    data = _filters(group, batch, dept)
    await log(db, scope, request, "readiness_export", None, format="csv", rows=len(rows), **data)
    return _file(_csv([list(RR.CSV_HEAD), *rows]), "text/csv; charset=utf-8", f"readiness_students_{today}.csv")


@staff.get("/stats.csv")
async def stats_csv(request: Request, db: DB, scope: OrgScope, group: str | None = Group, batch: int | None = Batch,
                    dept: str = Dept) -> Response:  # fmt: skip
    o = await DB_._org(db, scope)
    scope.require("print")
    today = P.ist_day(now())
    people = await _people(db, scope, group, batch, dept)
    v = await view(db, scope, o, people, today)
    s = RR.stats(v["fs"], v["seats"], await activities(db, scope.org_id, [p["user_id"] for p in people], today))
    label = f"{await _label(db, scope, o, group, batch, dept)} · {today}"
    await log(db, scope, request, "readiness_stats_export", None, format="csv", **_filters(group, batch, dept))
    return _file(_csv(RR.stats_rows(s, label)), "text/csv; charset=utf-8", f"readiness_stats_{today}.csv")


@staff.put("/weekly-email")
async def weekly_email(body: WeeklyIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    await DB_._org(db, scope)
    if not weekly_eligible(scope):
        raise NOT_ELIGIBLE
    await db[ORG_STAFF].update_one({"_id": scope.staff_id}, {"$set": {"readiness_weekly_off": not body.on}})
    await log(db, scope, request, "readiness_weekly_email", None, on=body.on)
    return await _weekly_state(db, scope)


# ---------- the Monday email (automation pass) ----------


def _whole(st: dict[str, Any]) -> bool:
    """Sees the whole college: an Owner, or a coordinator with every group and every department."""
    return st["role"] == "owner" or (st.get("group_ids") is None and coord.departments_of(st) is None)


async def _recipients(db, org_id: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """[(staff row, user)]: the college's Owners and the coordinators who may see readiness (PR D: every coordinator
    with that switch on, whatever their groups and departments) who did not turn the email off, with an address."""
    q = {
        "org_id": org_id,
        "status": "active",
        "user_id": {"$ne": None},
        "readiness_weekly_off": {"$ne": True},
        "role": {"$in": ["owner", "coordinator"]},
    }
    rows = [s async for s in db[ORG_STAFF].find(q)]
    rows = [s for s in rows if s["role"] == "owner" or (coord.perms_of(s) or {}).get("readiness")]
    if not rows:
        return []
    uq = {"_id": {"$in": list({s["user_id"] for s in rows})}, "disabled_at": None, "demo": {"$ne": True},
          "email_bounced": {"$ne": True}}  # fmt: skip
    users = {u["_id"]: u async for u in db[USERS].find(uq, {"email": 1, "name": 1}) if u.get("email")}
    out, seen = [], set()
    for s in sorted(rows, key=lambda s: (not _whole(s), s["_id"])):  # one email per person: the widest view first
        if s["user_id"] in users and s["user_id"] not in seen:
            seen.add(s["user_id"])
            out.append((s, users[s["user_id"]]))
    return out


async def summary(db, o: dict[str, Any], t: datetime, scope: Scope | None = None,
                  before: dict[str, Any] | None = None) -> dict[str, Any]:  # fmt: skip
    """The weekly email's numbers for the whole college, or (PR D) for one coordinator's scope (consenting students
    only, through readiness.consenting_students: their groups and departments)."""
    whole = scope is None
    scope = scope or Scope(actor_id="system:readiness_weekly", role="admin", org_id=o["_id"])
    today = P.ist_day(t)
    people = await RD.consenting_students(db, scope)
    v = await view(db, scope, o, people, today)
    if whole:
        before = (await db[READINESS_WEEKLY].find_one({"_id": f"{o['_id']}:{RR.last_week(t)}"}, {"numbers": 1})
                  or {}).get("numbers")  # fmt: skip
    return RR.weekly_summary(v, before, RR.top_performers(v["fs"]))


async def weekly_if_due(db, mailer: Mailer, t: datetime | None = None, cap: int = WEEKLY_CAP) -> int:
    """Send this week's readiness email to colleges that have not had it yet. Returns the number of emails sent."""
    t = t or now()
    week = RR.weekly_due(t)
    if not week:
        return 0
    from app.core.config import get_settings
    from app.orgs import emails

    done = set(await db[READINESS_WEEKLY].distinct("org_id", {"week": week}))
    q = {"type": {"$in": list(DB_.COLLEGE_TYPES)}, "demo": {"$ne": True}, "status": {"$ne": "archived"}}
    sent = claimed = 0
    async for o in db[ORGANIZATIONS].find(q):
        if claimed >= cap:
            break
        if o["_id"] in done:
            continue
        people = await _recipients(db, o["_id"])
        if not people:
            continue  # nobody to tell: no claim, so an Owner who turns it on later this week still gets it
        try:  # the claim: one email per college per week, whichever instance gets here first
            await db[READINESS_WEEKLY].insert_one({"_id": f"{o['_id']}:{week}", "org_id": o["_id"], "week": week,
                                                   "status": "sending", "created_at": now()})  # fmt: skip
        except DuplicateKeyError:
            continue
        claimed += 1
        s = await summary(db, o, t)
        if not s["numbers"]["joined"]:  # quiet: no sharing students, nothing to report this week
            await db[READINESS_WEEKLY].update_one({"_id": f"{o['_id']}:{week}"},
                                                  {"$set": {"status": "skipped", "numbers": s["numbers"]}})  # fmt: skip
            continue
        url = f"{get_settings().site_url}/org/{o['_id']}/dashboard"
        lines = RR.email_lines(s)
        mails = [emails.readiness_weekly(u["email"], u.get("name") or "", o.get("name") or "", lines, url)
                 for st, u in people if _whole(st)]  # fmt: skip
        # PR D: each limited coordinator's own numbers (their groups and departments), change vs their last week
        prev = (await db[READINESS_WEEKLY].find_one({"_id": f"{o['_id']}:{RR.last_week(t)}"}, {"coords": 1})
                or {}).get("coords") or {}  # fmt: skip
        coords: dict[str, Any] = {}
        for st, u in people:
            if _whole(st):
                continue
            cs = await summary(db, o, t, staff_scope(st), prev.get(st["_id"]))
            coords[st["_id"]] = cs["numbers"]
            if cs["numbers"]["joined"]:
                mails.append(emails.readiness_weekly(u["email"], u.get("name") or "", o.get("name") or "",
                                                     RR.email_lines(cs), url))  # fmt: skip
        oks = await send_batch(mailer, mails)
        n = sum(1 for ok in oks if ok)
        sent += n
        await db[READINESS_WEEKLY].update_one(
            {"_id": f"{o['_id']}:{week}"},
            {"$set": {"status": "sent" if n else ("failed" if mails else "skipped"), "sent": n, "numbers": s["numbers"],
                      "coords": coords,
                      "sent_at": now() if n else None}},
        )  # fmt: skip
    await db[READINESS_WEEKLY].delete_many({"created_at": {"$lt": t - timedelta(days=WEEKLY_KEEP_DAYS)}})
    return sent


# ---------- DPDP (the staff member's own switch) ----------


async def export(db, uid: str) -> list[dict[str, Any]]:
    """Download my data: my weekly readiness email choice per college where I am staff."""
    rows = await db[ORG_STAFF].find({"user_id": uid, "readiness_weekly_off": {"$exists": True}},
                                    {"org_id": 1, "readiness_weekly_off": 1}).to_list(None)  # fmt: skip
    names = {o["_id"]: o.get("name") or "" async for o in db[ORGANIZATIONS].find(
        {"_id": {"$in": [r["org_id"] for r in rows]}}, {"name": 1})}  # fmt: skip
    return [{"college": names.get(r["org_id"], ""), "weeklyEmail": "off" if r.get("readiness_weekly_off") else "on"}
            for r in rows]  # fmt: skip
