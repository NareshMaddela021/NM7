"""The college Dashboard's at-risk list, email reminders, catch-up plans and the student readiness card (Plan C, C3).
Rules (who is at risk, reason chips, order, reminder limits, the plan) are in app/college/atrisk_rules.py; plan
storage, progress and the student's side are in app/college/plans.py.

  GET    /api/org/{org_id}/readiness/at-risk?group=&batch=&dept=&limit=   at-risk students, most urgent first
  GET    /api/org/{org_id}/readiness/students/{membership_id}             a student's readiness card (for the TPO)
  POST   /api/org/{org_id}/readiness/remind        {ids}                  email reminder to these students
  POST   /api/org/{org_id}/readiness/remind-all    {group, batch, dept}   to every at-risk student in this view
  POST   /api/org/{org_id}/readiness/plans         {ids}                  a 14-day catch-up plan for these students
  POST   /api/org/{org_id}/readiness/plans/all     {group, batch, dept}   for every at-risk student in this view
  DELETE /api/org/{org_id}/readiness/plans/{plan_id}                      stop a plan

Who may (server-side, every request): staff of this college or institute through the Scope (anyone else, and any
other kind of organization: 404), every plan. Every staff role sees the list and the card (like the Dashboard);
reminders need "remind" and plans need "manage" (Owner, Coordinator). A coordinator limited to some groups sees and
acts only on those (a group outside: 404).

Who: only readiness.consenting_students (active, sharing, not rejected, account not disabled). A student who stopped
sharing or left is never listed, never emailed (checked again when a queued reminder goes out) and their card is 404.

Reminders are email only (never WhatsApp or SMS): the existing mailer and organization email templates
(app/orgs/emails.py readiness_reminder), the group's "Stop reminders" link (memberships.reminders_opt_out), one per
student per 3 days from this college, never 21:00 to 09:00 IST (queued, then sent by the automation pass), demo
students and bounced addresses skipped. Every send, plan and stop is written to the organization's Activity log.
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import Field

from app.auth.models import new_id
from app.college import atrisk_rules as A
from app.college import dashboard as DB_
from app.college import dashboard_rules as D
from app.college import plans as PL
from app.college import readiness as RD
from app.college import readiness_rules as R
from app.college.common import log
from app.core.db import (
    DB,
    MEMBERSHIPS,
    MOCK_ATTEMPTS,
    ORGANIZATIONS,
    POINTS_DAYS,
    READINESS_PLANS,
    READINESS_REMINDERS,
    RESUMES,
    USERS,
)
from app.core.email import MailerDep, send_batch
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.me.service import ms
from app.orgs.scope import ACTIONS, NOT_FOUND, OrgScope, Scope
from app.orgs.service import opt_out_token
from app.seek import points_rules as P

staff = APIRouter(prefix="/api/org/{org_id}/readiness", tags=["org-college"])

CHUNK = 500
MAX_SEND = 500  # students per reminder or plan request
SHOW = 25  # rows the list shows before "Show all"
SENT = ("queued", "sending", "sent")  # reminder states that count for the 3-day gap


class IdsIn(CamelModel):
    ids: list[str] = Field(min_length=1, max_length=MAX_SEND)


class ViewIn(CamelModel):
    group: str | None = Field(None, max_length=64)
    batch: int | None = Field(None, ge=1990, le=2100)
    dept: str = Field("", max_length=80)


def _chunks(ids: list[str]) -> list[list[str]]:
    return [ids[i : i + CHUNK] for i in range(0, len(ids), CHUNK)]


async def _people(db, scope: Scope, group: str | None, batch: int | None, dept: str) -> list[dict[str, Any]]:
    everyone = await RD.consenting_students(db, scope, [group] if group else None)  # the only door; other groups 404
    return D.apply_filters(everyone, batch, dept)


async def _last_days(db, uids: list[str], today: str) -> dict[str, str]:
    """{uid: the latest IST day with a practice activity}."""
    out: dict[str, str] = {}
    for part in _chunks(uids):
        cur = await db[POINTS_DAYS].aggregate(
            [
                {"$match": {"user_id": {"$in": part}, "day": {"$lte": today}, "count": {"$gt": 0}}},
                {"$group": {"_id": "$user_id", "day": {"$max": "$day"}}},
            ]
        )
        async for r in cur:
            out[r["_id"]] = r["day"]
    return out


async def facts(db, people: list[dict[str, Any]], today: str, org_id: str | None = None) -> list[dict[str, Any]]:
    """Per student: the latest snapshot, last active day, points this week, Overall, the courses of this college
    (org_id) they are behind on (PR L4) and whether at risk."""
    uids = [p["user_id"] for p in people]
    from app.college import course_assign as CA

    behind = await CA.behind_map(db, org_id, uids, today) if org_id else {}
    snaps = await RD.latest_snapshots(db, uids, today)
    recent = await RD.snapshots_between(db, uids, P.shift(today, -D.INACTIVE_DAYS), today)
    week = await DB_.live_days(db, uids, P.monday(today), today)
    last = await _last_days(db, uids, today)
    out = []
    for p in people:
        u = p["user_id"]
        snap = snaps.get(u)
        live = {**week.get(u, {}), **({last[u]: 1} if u in last else {})}
        la = D.last_active(live, [*recent.get(u, []), *([snap] if snap else [])], today)
        overall = (snap or {}).get("overall")
        out.append(
            {
                "person": p,
                "snap": snap,
                "overall": overall,
                "lastActive": la,
                "weekPoints": D.week_points(week.get(u, {}), snap, today),
                "behind": behind.get(u, []),
                "atRisk": A.at_risk(overall, la, today, behind.get(u, [])),
            }
        )
    return out


async def _extras(db, org_id: str, uids: list[str], today: str) -> dict[str, Any]:
    """For the at-risk rows: who has a resume, a recent mock test, their nm7 ID, their plan and last reminder."""
    t = now()
    has_resume: set[str] = set()
    mock: set[str] = set()
    nm7: dict[str, str] = {}
    reminded: dict[str, Any] = {}
    for part in _chunks(uids):
        inn = {"$in": part}
        has_resume |= set(await db[RESUMES].distinct("user_id", {"user_id": inn, "tailored_from": None}))
        q = {"user_id": inn, "status": "finished", "finished_at": {"$gte": t - timedelta(days=A.MOCK_DAYS)}}
        mock |= set(await db[MOCK_ATTEMPTS].distinct("user_id", q))
        async for u in db[USERS].find({"_id": inn}, {"nm7_id": 1}):
            if u.get("nm7_id"):
                nm7[u["_id"]] = u["nm7_id"]
        q = {"org_id": org_id, "user_id": inn, "status": {"$in": list(SENT)}}
        async for r in db[READINESS_REMINDERS].find(q, {"user_id": 1, "created_at": 1}).sort("created_at", 1):
            reminded[r["user_id"]] = r["created_at"]
    latest = await PL.latest_plans(db, org_id, uids, today)
    progress = {p["user_id"]: (p, prog) for p, prog in await PL.with_progress(db, list(latest.values()), today)}
    return {"resume": has_resume, "mock": mock, "nm7": nm7, "reminded": reminded, "plans": progress}


def _can_remind(at: Any, t) -> bool:
    return not at or at < t - timedelta(days=A.REMIND_GAP_DAYS)


def _row(f: dict[str, Any], x: dict[str, Any], today: str, t) -> dict[str, Any]:
    p = f["person"]
    u = p["user_id"]
    snap = f["snap"] or {}
    chips = A.reasons(snap.get("scores") or {}, f["lastActive"], today, u in x["resume"], u in x["mock"], f["behind"])
    b, label = R.band(f["overall"])
    plan = x["plans"].get(u)
    at = x["reminded"].get(u)
    return {
        "id": p["id"],
        "name": p.get("name", ""),
        "dept": " ".join(str(p.get("branch") or "").split()),
        "group": p.get("group", ""),
        "nm7Id": x["nm7"].get(u),
        "overall": f["overall"],
        "band": b,
        "label": label,
        "points": int((snap.get("points") or {}).get("total") or 0),
        "weekPoints": f["weekPoints"],
        "lastActive": f["lastActive"],
        "inactiveDays": A.inactive_days(f["lastActive"], today),
        "reasons": chips,
        "urgency": A.urgency(f["overall"], f["lastActive"], today, chips),
        "plan": A.plan_short(*plan) if plan else None,
        "remindedAt": ms(at) if at else None,
        "canRemind": _can_remind(at, t),
    }


async def at_risk_rows(db, scope: Scope, people: list[dict[str, Any]], today: str) -> list[dict[str, Any]]:
    fs = [f for f in await facts(db, people, today, scope.org_id) if f["atRisk"]]
    x = await _extras(db, scope.org_id, [f["person"]["user_id"] for f in fs], today)
    t = now()
    return sorted((_row(f, x, today, t) for f in fs), key=A.sort_key)


@staff.get("/at-risk")
async def at_risk(
    db: DB,
    scope: OrgScope,
    group: str | None = Query(None, max_length=64),
    batch: int | None = Query(None, ge=1990, le=2100),
    dept: str = Query("", max_length=80),
    limit: int = Query(SHOW, ge=1, le=5000),
) -> dict[str, Any]:
    await DB_._org(db, scope)
    today = P.ist_day(now())
    rows = await at_risk_rows(db, scope, await _people(db, scope, group, batch, dept), today)
    return {
        "today": today,
        "filters": {"group": group, "batch": batch, "dept": " ".join(dept.split()) or None},
        "total": len(rows),
        "rows": rows[:limit],
        "can": {
            "remind": "remind" in ACTIONS[scope.role] and scope.can("plans"),
            "assign": "manage" in ACTIONS[scope.role] and scope.can("plans"),
        },
        "rules": {
            "atRiskBelow": A.AT_RISK_BELOW,
            "inactiveDays": A.INACTIVE_DAYS,
            "weakBelow": A.WEAK_BELOW,
            "mockDays": A.MOCK_DAYS,
            "remindGapDays": A.REMIND_GAP_DAYS,
            "planDays": A.PLAN_DAYS,
            "quiet": {"from": A.QUIET_FROM, "to": A.QUIET_TO},
            "show": SHOW,
        },
    }


async def _one(db, scope: Scope, membership_id: str) -> dict[str, Any]:
    """The consenting student behind this membership, inside the viewer's groups (else 404)."""
    p = next((r for r in await RD.consenting_students(db, scope) if r["id"] == membership_id), None)
    if not p:
        raise NOT_FOUND
    return p


@staff.get("/students/{membership_id}")
async def card(membership_id: str, db: DB, scope: OrgScope) -> dict[str, Any]:
    await DB_._org(db, scope)
    p = await _one(db, scope, membership_id)
    today = P.ist_day(now())
    (f,) = await facts(db, [p], today, scope.org_id)
    x = await _extras(db, scope.org_id, [p["user_id"]], today)
    row = _row(f, x, today, now())
    view = R.snapshot_view(f["snap"]) if f["snap"] else None
    if view:
        view["sources"] = sorted(view["sources"], key=lambda s: -int(s["points"] or 0))
    plan = x["plans"].get(p["user_id"])
    return {
        **{
            k: row[k]
            for k in (
                "id",
                "name",
                "dept",
                "group",
                "nm7Id",
                "lastActive",
                "inactiveDays",
                "weekPoints",
                "remindedAt",
                "canRemind",
            )
        },
        "roll": p.get("roll", ""),
        "atRisk": f["atRisk"],
        "reasons": row["reasons"] if f["atRisk"] else [],
        "readiness": view,
        "points": {"total": row["points"], "week": f["weekPoints"]},
        "streak": (view or {}).get("streak", {}).get("current", 0),
        "plan": A.plan_view(*plan) if plan else None,
    }


# ---------- reminders (email only) ----------


async def _opted_out(db, org_id: str, uids: list[str]) -> set[str]:
    q = {"org_id": org_id, "user_id": {"$in": uids}, "reminders_opt_out": True}
    return set(await db[MEMBERSHIPS].distinct("user_id", q))


async def _recent(db, org_id: str, uids: list[str], t) -> set[str]:
    q = {
        "org_id": org_id,
        "user_id": {"$in": uids},
        "status": {"$in": list(SENT)},
        "created_at": {"$gte": t - timedelta(days=A.REMIND_GAP_DAYS)},
    }
    return set(await db[READINESS_REMINDERS].distinct("user_id", q))


async def _claim(db, mid: str, t) -> Any:
    """Takes this student's 3-day slot atomically (two sends at once never email the same person twice). Returns the
    previous mark (to give back if the email fails), or False when the slot was taken."""
    before = await db[MEMBERSHIPS].find_one({"_id": mid}, {"readiness_reminded_at": 1})
    prev = (before or {}).get("readiness_reminded_at")
    q = {
        "_id": mid,
        "left_at": None,
        "consent.given": True,
        "reminders_opt_out": {"$ne": True},
        "$or": [
            {"readiness_reminded_at": None},
            {"readiness_reminded_at": {"$lt": t - timedelta(days=A.REMIND_GAP_DAYS)}},
        ],
    }
    r = await db[MEMBERSHIPS].update_one(q, {"$set": {"readiness_reminded_at": t}})
    return prev if r.modified_count else False


async def _has_plans(db, org_id: str, uids: list[str], today: str, kind: str | None = None) -> set[str]:
    """Students with an active plan from this college; `kind` limits it to one kind of plan, so "one active plan per
    student per college" holds per kind (a catch-up plan and a drive prep sprint can run side by side)."""
    q = {"org_id": org_id, "user_id": {"$in": uids}, **PL.active_q(today, kind)}
    return set(await db[READINESS_PLANS].distinct("user_id", q))


def _email(u: dict[str, Any], org_name: str, mid: str, has_plan: bool):
    from app.core.config import get_settings
    from app.orgs import emails

    stop = f"{get_settings().site_url}/groups/stop?t={opt_out_token(mid)}"
    return emails.readiness_reminder(u["email"], u.get("name") or "", org_name, has_plan, stop)


async def remind_people(db, mailer, scope: Scope, o: dict[str, Any], people: list[dict[str, Any]]) -> dict[str, Any]:
    """Email these (consenting) students, within the limits. Returns {sent, queued, skipped, reasons, quiet}."""
    t = now()
    today = P.ist_day(t)
    quiet = A.quiet(t.astimezone(IST).hour)
    reasons = {"optedOut": 0, "recent": 0, "noEmail": 0, "demo": 0, "failed": 0, "overLimit": 0}
    people = list({p["user_id"]: p for p in people}.values())
    if len(people) > MAX_SEND:
        reasons["overLimit"] = len(people) - MAX_SEND
        people = people[:MAX_SEND]
    uids = [p["user_id"] for p in people]
    users = {
        u["_id"]: u
        async for u in db[USERS].find(
            {"_id": {"$in": uids}, "disabled_at": None}, {"email": 1, "name": 1, "demo": 1, "email_bounced": 1}
        )
    }
    opted = await _opted_out(db, o["_id"], uids)
    recent = await _recent(db, o["_id"], uids, t)
    planned = await _has_plans(db, o["_id"], uids, today)
    todo = []
    for p in people:
        u = users.get(p["user_id"]) or {}
        if u.get("demo") or o.get("demo"):  # made-up students are never emailed
            reasons["demo"] += 1
        elif p["user_id"] in opted:
            reasons["optedOut"] += 1
        elif not u.get("email") or u.get("email_bounced"):
            reasons["noEmail"] += 1
        elif p["user_id"] in recent:
            reasons["recent"] += 1
        else:
            prev = await _claim(db, p["id"], t)
            if prev is False:
                reasons["recent"] += 1
            else:
                todo.append((p, u, prev))
    docs = [
        {
            "_id": new_id(),
            "org_id": o["_id"],
            "user_id": p["user_id"],
            "membership_id": p["id"],
            "group_id": p["group_id"],
            "kind": "readiness",
            "by": scope.actor_id,
            "status": "queued" if quiet else "sending",
            "created_at": t,
        }
        for p, _, _ in todo
    ]
    if docs:
        await db[READINESS_REMINDERS].insert_many(docs)
    sent = 0
    if todo and not quiet:
        results = await send_batch(mailer, [_email(u, o["name"], p["id"], p["user_id"] in planned) for p, u, _ in todo])
        for (p, _, prev), doc, ok in zip(todo, docs, results, strict=True):
            await db[READINESS_REMINDERS].update_one(
                {"_id": doc["_id"]}, {"$set": {"status": "sent" if ok else "failed", "sent_at": now() if ok else None}}
            )
            if ok:
                sent += 1
            else:
                reasons["failed"] += 1
                await db[MEMBERSHIPS].update_one({"_id": p["id"]}, {"$set": {"readiness_reminded_at": prev}})
    queued = len(todo) if quiet else 0
    return {"sent": sent, "queued": queued, "skipped": sum(reasons.values()), "reasons": reasons, "quiet": quiet}


async def send_queued(db, mailer, at=None, cap: int = MAX_SEND) -> int:
    """The automation pass: reminders asked for during quiet hours go out from 09:00 IST. Each student is checked
    again first (still an active, sharing member who has not opted out); anyone else is skipped, never emailed."""
    t = at or now()
    if A.quiet(t.astimezone(IST).hour):
        return 0
    n = 0
    orgs: dict[str, dict[str, Any]] = {}
    async for r in db[READINESS_REMINDERS].find({"status": "queued"}).sort("created_at", 1).limit(cap):
        got = await db[READINESS_REMINDERS].update_one(
            {"_id": r["_id"], "status": "queued"}, {"$set": {"status": "sending"}}
        )
        if not got.modified_count:
            continue
        m = await db[MEMBERSHIPS].find_one(
            {
                "_id": r["membership_id"],
                "user_id": r["user_id"],
                "left_at": None,
                "consent.given": True,
                "approval": {"$ne": "rejected"},
                "reminders_opt_out": {"$ne": True},
            }
        )
        u = await db[USERS].find_one(
            {"_id": r["user_id"], "disabled_at": None}, {"email": 1, "name": 1, "demo": 1, "email_bounced": 1}
        )
        if r["org_id"] not in orgs:
            orgs[r["org_id"]] = await db[ORGANIZATIONS].find_one({"_id": r["org_id"]}, {"name": 1, "demo": 1}) or {}
        o = orgs[r["org_id"]]
        if not m or not u or not u.get("email") or u.get("email_bounced") or u.get("demo") or not o or o.get("demo"):
            await db[READINESS_REMINDERS].update_one({"_id": r["_id"]}, {"$set": {"status": "skipped"}})
            continue
        planned = await _has_plans(db, r["org_id"], [r["user_id"]], P.ist_day(t))
        (ok,) = await send_batch(mailer, [_email(u, o.get("name") or "", r["membership_id"], bool(planned))])
        await db[READINESS_REMINDERS].update_one(
            {"_id": r["_id"]}, {"$set": {"status": "sent" if ok else "failed", "sent_at": now() if ok else None}}
        )
        n += ok
    return n


async def _at_risk_people(db, scope: Scope, body: ViewIn, today: str) -> list[dict[str, Any]]:
    people = await _people(db, scope, body.group, body.batch, body.dept)
    rows = await at_risk_rows(db, scope, people, today)
    by = {p["id"]: p for p in people}
    return [by[r["id"]] for r in rows]


async def _chosen(db, scope: Scope, ids: list[str]) -> list[dict[str, Any]]:
    want = set(ids)
    return [p for p in await RD.consenting_students(db, scope) if p["id"] in want]


@staff.post("/remind")
async def remind(body: IdsIn, request: Request, db: DB, mailer: MailerDep, scope: OrgScope) -> dict[str, Any]:
    o = await DB_._org(db, scope)
    scope.require("remind")
    people = await _chosen(db, scope, body.ids)
    out = await remind_people(db, mailer, scope, o, people)
    out["reasons"]["notFound"] = len(set(body.ids)) - len(people)
    await log(
        db,
        scope,
        request,
        "readiness_remind",
        None,
        mode="chosen",
        channel="email",
        count=len(people),
        sent=out["sent"],
        queued=out["queued"],
        skipped=out["reasons"],
        memberships=[p["id"] for p in people][:200],
    )
    return out


@staff.post("/remind-all")
async def remind_all(body: ViewIn, request: Request, db: DB, mailer: MailerDep, scope: OrgScope) -> dict[str, Any]:
    o = await DB_._org(db, scope)
    scope.require("remind")
    people = await _at_risk_people(db, scope, body, P.ist_day(now()))
    out = await remind_people(db, mailer, scope, o, people)
    await log(
        db,
        scope,
        request,
        "readiness_remind",
        None,
        mode="all_at_risk",
        channel="email",
        count=len(people),
        sent=out["sent"],
        queued=out["queued"],
        skipped=out["reasons"],
        filters={"group": body.group, "batch": body.batch, "dept": body.dept or None},
    )
    return {**out, "count": len(people)}


# ---------- catch-up plans ----------


async def assign_people(db, scope: Scope, o: dict[str, Any], people: list[dict[str, Any]]) -> dict[str, Any]:
    """A catch-up plan for each of these (consenting) students who has no active one from this college."""
    t = now()
    today = P.ist_day(t)
    people = list({p["user_id"]: p for p in people}.values())
    skipped = {"hasPlan": 0, "overLimit": max(0, len(people) - MAX_SEND)}
    people = people[:MAX_SEND]
    uids = [p["user_id"] for p in people]
    has = await _has_plans(db, o["_id"], uids, today, "catchup") if uids else set()
    todo = [p for p in people if p["user_id"] not in has]
    skipped["hasPlan"] = len(people) - len(todo)
    tuids = [p["user_id"] for p in todo]
    snaps = await RD.latest_snapshots(db, tuids, today)
    live = await RD.compute(db, [u for u in tuids if u not in snaps], t) if len(snaps) < len(tuids) else {}
    demo = {u["_id"] async for u in db[USERS].find({"_id": {"$in": tuids}, "demo": True}, {"_id": 1})}
    docs = []
    for p in todo:
        u = p["user_id"]
        if u in snaps:
            scores, overall = snaps[u].get("scores") or {}, snaps[u].get("overall")
        else:
            v = R.view(live[u])
            scores = {s["key"]: s["score"] for s in v["skills"]}
            overall = v["overall"]["score"]
        ctx = await PL.context(db, u)
        docs.append(
            A.plan_doc(
                pid=new_id(),
                kind="catchup",
                org_id=o["_id"],
                user_id=u,
                membership_id=p["id"],
                group_id=p["group_id"],
                scores=scores,
                overall=overall,
                ctx=ctx,
                start=today,
                by=scope.actor_id,
                at=t,
                demo=u in demo or bool(o.get("demo")),
            )
        )
    if docs:
        await db[READINESS_PLANS].insert_many(docs)
    return {
        "assigned": len(docs),
        "skipped": sum(skipped.values()),
        "reasons": skipped,
        "ids": [d["_id"] for d in docs],
    }


@staff.post("/plans", status_code=201)
async def assign(body: IdsIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await DB_._org(db, scope)
    scope.require("manage")
    people = await _chosen(db, scope, body.ids)
    out = await assign_people(db, scope, o, people)
    out["reasons"]["notFound"] = len(set(body.ids)) - len(people)
    await log(
        db,
        scope,
        request,
        "readiness_plan",
        None,
        mode="chosen",
        kind="catchup",
        count=len(people),
        assigned=out["assigned"],
        skipped=out["reasons"],
        plans=out["ids"][:200],
    )
    return out


@staff.post("/plans/all", status_code=201)
async def assign_all(body: ViewIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await DB_._org(db, scope)
    scope.require("manage")
    people = await _at_risk_people(db, scope, body, P.ist_day(now()))
    out = await assign_people(db, scope, o, people)
    await log(
        db,
        scope,
        request,
        "readiness_plan",
        None,
        mode="all_at_risk",
        kind="catchup",
        count=len(people),
        assigned=out["assigned"],
        skipped=out["reasons"],
        filters={"group": body.group, "batch": body.batch, "dept": body.dept or None},
    )
    return {**out, "count": len(people)}


@staff.delete("/plans/{plan_id}")
async def stop_plan(plan_id: str, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    await DB_._org(db, scope)
    scope.require("manage")
    p = await db[READINESS_PLANS].find_one({"_id": plan_id, "org_id": scope.org_id, "status": "active"})
    if not p or p["user_id"] not in {r["user_id"] for r in await RD.consenting_students(db, scope)}:
        raise NOT_FOUND
    await db[READINESS_PLANS].update_one(
        {"_id": plan_id}, {"$set": {"status": "stopped", "stopped_at": now(), "updated_at": now()}}
    )
    await log(db, scope, request, "readiness_plan_stop", plan_id, kind=p.get("kind", "catchup"))
    return {"id": plan_id, "status": "stopped"}
