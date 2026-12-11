"""College hiring drives (PR H): a college invites a company, the company posts the drive, eligible students opt in,
the college shares the opted-in list, the company shortlists, interviews and makes offers (which land on the college's
Offers page). Rules: app/college/hiring_drive_rules.py. Feature: `drives` (Drive and Campus plans).

College (/api/org/{org_id}/hiring-drives; only people `can_run_drives` allows: Owners, and coordinators with
PR D's "run hiring drives" switch, each seeing only their own departments):
  GET    ""                     {canRun, drives: [summary with funnel]}
  POST   ""                     {company, role, contactName, contactEmail}: emails the company contact an invite link
  POST   /{id}/resend           a new invite link (the old one stops working)
  GET    /{id}                  summary + the eligible list (readiness, nm7 ID, status) + rounds
  POST   /{id}/share            "Share list with company": only students who opted in to this drive are shared
  POST   /{id}/rounds           {name, date, time, place, ids}: emails the students in that round (email only)
  DELETE /{id}                  cancel the drive

Company (/api/hiring-drive/{token}; the invited contact only, signed in to their own nm7 recruiter account):
  GET    ""                     what the invite is for; whether this browser is signed in as the invited contact
  POST   /code                  email a one-time code to the invited address (nobody else)
  POST   /session {code}        sign in. If the contact has no nm7 recruiter account, this is where they make it
                                themselves by proving the address; nm7 never makes or signs in to one for them.
  PUT    /post                  {role, salaryLpa, salaryMaxLpa, city, batch, departments, minReadiness, driveDate}
  GET    /students              students who opted in AND were shared by the college (skill scores, nm7 ID)
  GET    /students/{cid}        one student's shared resume (no contact details or photo) and scores
  PUT    /students/{cid}/stage  {stage: none | shortlisted | interviewed | not_selected} (by hand only)
  POST   /students/{cid}/offer  {ctcLpa, type, offerDate}: an offer on the college's Offers page

Students (/api/me/hiring-drives):
  GET    ""                     posted drives I am eligible for (and ones I opted in to), with what the company sees
  POST   /{id}/opt-in · POST /{id}/withdraw

Privacy: students come only from readiness.consenting_students (joined the college and share with it). No student
data goes to a company unless that student opted in to that drive and the college shared the list; withdrawing, leaving
or stopping sharing removes them from the company's view at once. Invites, sign-ins, posts, shares, rounds, views,
stage changes and offers are in the college's Activity log. Collections: hiring_drives (the drive, the company contact's
work email), hiring_drive_students (_id drive:user; opt-in, sharing, stage). DPDP: retention type
hiring_drive_students (1 year after the drive), Download my data key hiringDrives, erased with the account.
"""

import secrets
from datetime import date, datetime, time, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Header, Request, Response
from pydantic import EmailStr, Field, field_validator

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.college import hiring_drive_rules as H
from app.college import joinrules as J
from app.college import readiness
from app.college import readiness_rules as R
from app.college.common import branch_key, log, org_with
from app.college.invite_proof import apply_invites
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import (
    DB,
    HIRING_DRIVE_STUDENTS,
    HIRING_DRIVES,
    MEMBERSHIPS,
    OFFERS,
    ORG_GROUPS,
    ORGANIZATIONS,
    RECRUITERS,
    USERS,
)
from app.core.email import Email, MailerDep, send_batch, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import keyed_hash, new_code, same
from app.core.time import IST, now
from app.me.service import ms
from app.orgs.emails import STYLE, _button
from app.orgs.recruiter import NO_STORE
from app.orgs.recruiter_account import account_for, issue_session
from app.orgs.scope import NOT_FOUND, OrgScope, Scope, features_of
from app.orgs.service import roll_key
from app.seek import points_rules as P
from app.trust import retention as RT

staff = APIRouter(prefix="/api/org/{org_id}/hiring-drives", tags=["hiring drives"])
company = APIRouter(prefix="/api/hiring-drive/{token}", tags=["hiring drives"])
me = APIRouter(prefix="/api/me/hiring-drives", tags=["hiring drives"])

FEATURE = "drives"
COLLEGE_TYPES = ("college", "institute")
CODE_MINUTES = 10
CODE_SEND_RULES = [(5, timedelta(days=1))]
CODE_TRY_RULES = [(8, timedelta(minutes=15))]
INVITE_RULES = [(30, timedelta(hours=1))]
NO_ACCESS = ApiError(403, "no_drive_access", "Only the Owner or a coordinator who can run hiring drives can do this.")
GONE = ApiError(410, "drive_closed", "This drive was cancelled by the college.")
EXPIRED = ApiError(410, "invite_expired", "This invite has expired. Ask the college to send a new one.")
SIGN_IN = ApiError(401, "session_required", "Please sign in with the code we email to the invited address.")

RT.register(
    RT.DataType(
        "hiring_drive_students",
        "Hiring drives you opted in to (which drive, when you opted in or withdrew, the company's stage)",
        365,
        90,
        1095,
        HIRING_DRIVE_STUDENTS,
        field="ends_at",
        note="Deleted by the daily job 1 year after the drive day, or with the account",
    )
)


async def _no_user_rows(db, uid: str) -> int:
    return 0  # a drive belongs to the college; a student's own rows are in hiring_drive_students


RT.register(
    RT.DataType(
        "hiring_drives",
        "College hiring drives (company, role, the company contact's work email, the post, rounds)",
        730,
        180,
        1095,
        HIRING_DRIVES,
        field="ends_at",
        erase=_no_user_rows,
        note="Deleted by the daily job 2 years after the drive day (or after an unanswered invite)",
    )
)


# ---------- models ----------
class InviteIn(CamelModel):
    company: str = Field(min_length=2, max_length=80)
    role: str = Field(min_length=2, max_length=80)
    contact_name: str = Field("", max_length=80)
    contact_email: EmailStr

    _t = field_validator("company", "role", "contact_name")(classmethod(lambda cls, v: H.tidy(v)))


class PostIn(CamelModel):
    role: str = Field(min_length=2, max_length=80)
    salary_lpa: float = Field(ge=0, le=500)
    salary_max_lpa: float | None = Field(None, ge=0, le=500)
    city: str = Field(min_length=2, max_length=60)
    batch: int | None = Field(None, ge=1990, le=2100)
    departments: list[str] = Field(default_factory=list, max_length=40)
    min_readiness: int = Field(0, ge=0, le=100)
    drive_date: date
    about: str = Field("", max_length=600)

    _t = field_validator("role", "city", "about")(classmethod(lambda cls, v: H.tidy(v)))

    @field_validator("departments")
    @classmethod
    def _depts(cls, v):
        return list(dict.fromkeys(H.tidy(d)[:80] for d in v if H.tidy(d)))


class RoundIn(CamelModel):
    name: str = Field(min_length=2, max_length=60)
    date: date
    time: str = Field("", pattern=r"^$|^([01]\d|2[0-3]):[0-5]\d$")
    place: str = Field("", max_length=120)
    ids: list[str] = Field(min_length=1, max_length=H.MAX_ROUND)

    _t = field_validator("name", "place")(classmethod(lambda cls, v: H.tidy(v)))


class CodeIn(CamelModel):
    code: str = Field(min_length=4, max_length=10)
    totp: str | None = Field(None, max_length=6)


class StageIn(CamelModel):
    stage: Literal["none", "shortlisted", "interviewed", "not_selected"]


class OfferIn(CamelModel):
    ctc_lpa: float | None = Field(None, ge=0, le=500)
    type: Literal["full_time", "internship", "ppo"] = "full_time"
    offer_date: date | None = None


# ---------- shared helpers ----------
def _today() -> str:
    return P.ist_day(now())


def _ends_at(day: str | None, fallback: datetime) -> datetime:
    return datetime.combine(date.fromisoformat(day), time(), tzinfo=IST) if day else fallback


def _token_hash(token: str) -> str:
    return keyed_hash("hiring-drive", token)


def _site() -> str:
    return get_settings().site_url


def college_ok(o: dict[str, Any] | None) -> bool:
    return bool(o and o.get("type") in COLLEGE_TYPES and o.get("status") != "archived" and features_of(o)[FEATURE])


def _org_scope(org_id: str, actor: str = "system") -> Scope:
    """For reads the company and student endpoints make about one college: the whole college, still through
    readiness.consenting_students (the only door to students)."""
    return Scope(actor_id=actor, role="admin", org_id=org_id)


async def _sharing(db, org_id: str, scope: Scope | None = None) -> list[dict[str, Any]]:
    """The college's students who share with it now, each with `overall` (latest snapshot) and `nm7Id`. With a staff
    `scope`, only the groups (departments) that person may see (PR D: a coordinator never sees other departments)."""
    rows = await readiness.college_readiness(db, scope or _org_scope(org_id))
    nm7 = await _nm7(db, [r["user_id"] for r in rows])
    for r in rows:
        rd = r.get("readiness") or {}
        r["overall"] = (rd.get("overall") or {}).get("score")
        r["nm7Id"] = nm7.get(r["user_id"])
    return rows


async def _nm7(db, uids: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(uids), 500):
        async for u in db[USERS].find({"_id": {"$in": uids[i : i + 500]}}, {"nm7_id": 1}):
            if u.get("nm7_id"):
                out[u["_id"]] = u["nm7_id"]
    return out


async def _docs(db, drive_id: str) -> dict[str, dict[str, Any]]:
    """{user_id: hiring_drive_students row} for one drive."""
    return {d["user_id"]: d async for d in db[HIRING_DRIVE_STUDENTS].find({"drive_id": drive_id})}


def _skills(r: dict[str, Any]) -> list[dict[str, Any]]:
    rd = r.get("readiness") or {}
    return [{"key": s["key"], "name": s["name"], "score": s["score"]} for s in rd.get("skills") or []]


async def _org_name(db, org_id: str) -> str:
    return ((await db[ORGANIZATIONS].find_one({"_id": org_id}, {"name": 1})) or {}).get("name", "")


# ---------- emails (email only: never WhatsApp or SMS) ----------
def invite_email(to: str, name: str, org_name: str, d: dict[str, Any], token: str) -> Email:
    url = f"{_site()}/recruiter/drive/{token}"
    first = (name or "").split(" ")[0] or "there"
    text = (
        f"Hi {first},\n\n{org_name} invites {d['company']} to run a campus hiring drive for {d['role']} on nm7.\n\n"
        f"Open the link to post the drive (role, salary, city, batch, departments, minimum readiness and the drive "
        f"date). Students who match choose for themselves whether to share their profile with you.\n\n{url}\n\n"
        "If you don't have an nm7 recruiter account yet, the link lets you make one with this email address (we "
        f"email you a one-time code; no password). The link works for {H.INVITE_DAYS} days.\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {_esc(first)},</p><p><b>{_esc(org_name)}</b> invites <b>{_esc(d["company"])}'
        f"</b> to run a campus hiring drive for <b>{_esc(d['role'])}</b> on nm7.</p><p>Post the drive (role, salary, "
        "city, batch, departments, minimum readiness and the drive date). Students who match choose for themselves "
        "whether to share their profile with you.</p>"
        + _button(url, "Post the drive")
        + "<p>No nm7 recruiter account yet? The link lets you make one with this email address (a one-time code, no "
        f"password). The link works for {H.INVITE_DAYS} days.</p></div>"
    )
    return Email(to, name or to, f"{org_name}: campus hiring drive for {d['role']}", text, html)


def round_email(to: str, name: str, org_name: str, d: dict[str, Any], rnd: dict[str, Any]) -> Email:
    first = (name or "").split(" ")[0] or "there"
    when = rnd["date"] + (f" at {rnd['time']}" if rnd.get("time") else "")
    where = f"\nPlace: {rnd['place']}" if rnd.get("place") else ""
    url = f"{_site()}/me"
    text = (
        f"Hi {first},\n\n{org_name} has scheduled {rnd['name']} for the {d['company']} drive ({d['role']}).\n\n"
        f"When: {when}{where}\n\nSee the drive on your nm7 Home: {url}\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {_esc(first)},</p><p><b>{_esc(org_name)}</b> has scheduled '
        f"<b>{_esc(rnd['name'])}</b> for the {_esc(d['company'])} drive ({_esc(d['role'])}).</p>"
        f"<p>When: {_esc(when)}"
        + (f"<br>Place: {_esc(rnd['place'])}" if rnd.get("place") else "")
        + "</p>"
        + _button(url, "Open my Home")
        + "</div>"
    )
    return Email(to, name or to, f"{d['company']} drive: {rnd['name']} on {rnd['date']}", text, html)


def _code_email(to: str, code: str, d: dict[str, Any]) -> Email:
    text = (
        f"Your nm7 sign-in code: {code}\n\nIt works for {CODE_MINUTES} minutes and opens the {d['company']} hiring "
        "drive. If you didn't ask for it, ignore this email.\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Your nm7 sign-in code:</p><p style="font-size:26px;font-weight:700;'
        f'letter-spacing:4px">{code}</p><p>It works for {CODE_MINUTES} minutes.</p></div>'
    )
    return Email(to, to, f"Your sign-in code: {code}", text, html)


def _esc(s: str) -> str:
    from html import escape

    return escape(s or "")


# ---------- college ----------
async def _college(db, scope: Scope) -> dict[str, Any]:
    o = await org_with(db, scope, FEATURE)
    if o.get("type") not in COLLEGE_TYPES:
        raise NOT_FOUND
    return o


async def _drive(db, scope: Scope, drive_id: str) -> dict[str, Any]:
    d = await db[HIRING_DRIVES].find_one({"_id": drive_id, "org_id": scope.org_id})
    if not d:
        raise NOT_FOUND
    return d


def _summary(d: dict[str, Any], fn: dict[str, int] | None = None) -> dict[str, Any]:
    return {
        "id": d["_id"],
        "company": d["company"],
        "role": (d.get("post") or {}).get("role") or d["role"],
        "contactName": d.get("contact_name", ""),
        "contactEmail": d.get("contact_email", ""),
        "status": d["status"],
        "statusName": H.DRIVE_STATES.get(d["status"], d["status"]),
        "inviteExpiresAt": ms(d.get("invite_expires_at")),
        "post": H.post_view(d.get("post")),
        "salary": H.salary_text(d.get("post")),
        "sharedAt": ms(d.get("shared_at")),
        "rounds": [
            {k: r.get(k) for k in ("id", "name", "date", "time", "place")}
            | {"students": len(r.get("membership_ids", []))}
            for r in d.get("rounds") or []
        ],
        "funnel": fn,
        "createdAt": ms(d["created_at"]),
    }


async def _people(
    db, d: dict[str, Any], scope: Scope | None = None
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """(rows to show the college, {user_id: student row}) for one drive. Rows: students who share with the college
    now and are eligible, plus any who opted in (they stay listed while they share)."""
    sharing = await _sharing(db, d["org_id"], scope)
    docs = await _docs(db, d["_id"])
    rows = [
        r
        for r in sharing
        if H.eligible(r, r["overall"], d.get("post")) or (docs.get(r["user_id"]) or {}).get("opted_in")
    ]
    return rows, docs


async def _funnel(db, d: dict[str, Any], scope: Scope | None = None) -> dict[str, int]:
    rows, docs = await _people(db, d, scope)
    elig = sum(1 for r in rows if H.eligible(r, r["overall"], d.get("post")))
    return H.funnel(elig, [docs[r["user_id"]] for r in rows if r["user_id"] in docs])


@staff.get("")
async def list_drives(db: DB, scope: OrgScope) -> dict[str, Any]:
    await _college(db, scope)
    if not H.can_run_drives(scope):
        return {"canRun": False, "drives": [], "companySees": H.COMPANY_SEES}
    rows = await db[HIRING_DRIVES].find({"org_id": scope.org_id}).sort("created_at", -1).limit(200).to_list(None)
    sharing = await _sharing(db, scope.org_id, scope) if rows else []
    out = []
    for d in rows:
        docs = await _docs(db, d["_id"])
        shown = [
            r
            for r in sharing
            if H.eligible(r, r["overall"], d.get("post")) or (docs.get(r["user_id"]) or {}).get("opted_in")
        ]
        elig = sum(1 for r in shown if H.eligible(r, r["overall"], d.get("post")))
        out.append(_summary(d, H.funnel(elig, [docs[r["user_id"]] for r in shown if r["user_id"] in docs])))
    return {"canRun": True, "drives": out, "companySees": H.COMPANY_SEES}


@staff.post("", status_code=201)
async def invite(body: InviteIn, request: Request, db: DB, scope: OrgScope, mailer: MailerDep) -> dict[str, Any]:
    o = await _college(db, scope)
    if not H.can_run_drives(scope):
        raise NO_ACCESS
    key = f"hiring-invite:{scope.org_id}"
    await rate_limit.check(db, key, INVITE_RULES, "Too many invites in an hour. Please try again later.")
    await rate_limit.record(db, key)
    open_n = await db[HIRING_DRIVES].count_documents({"org_id": scope.org_id, "status": {"$ne": "cancelled"}})
    if open_n >= H.MAX_ACTIVE:
        raise ApiError(409, "too_many", f"A college can have up to {H.MAX_ACTIVE} hiring drives open.")
    token = secrets.token_urlsafe(32)
    t = now()
    email = str(body.contact_email).strip()
    d = {
        "_id": new_id(),
        "org_id": scope.org_id,
        "company": body.company,
        "role": body.role,
        "contact_name": body.contact_name,
        "contact_email": email,
        "contact_email_lc": email.lower(),
        "token_hash": _token_hash(token),
        "invite_expires_at": t + timedelta(days=H.INVITE_DAYS),
        "status": "invited",
        "post": None,
        "rounds": [],
        "shared_at": None,
        "ends_at": t + timedelta(days=H.INVITE_DAYS),
        "created_by": scope.actor_id,
        "created_at": t,
        "updated_at": t,
    }
    await db[HIRING_DRIVES].insert_one(d)
    await send_safely(mailer, invite_email(email, body.contact_name, o["name"], d, token))
    await log(db, scope, request, "hiring_drive_invite", d["_id"], company=d["company"], role=d["role"])
    return _summary(d, H.funnel(0, []))


@staff.post("/{drive_id}/resend")
async def resend(drive_id: str, request: Request, db: DB, scope: OrgScope, mailer: MailerDep) -> dict[str, Any]:
    o = await _college(db, scope)
    if not H.can_run_drives(scope):
        raise NO_ACCESS
    d = await _drive(db, scope, drive_id)
    if d["status"] == "cancelled":
        raise GONE
    token = secrets.token_urlsafe(32)
    sets = {"token_hash": _token_hash(token), "invite_expires_at": now() + timedelta(days=H.INVITE_DAYS)}
    await db[HIRING_DRIVES].update_one({"_id": drive_id}, {"$set": sets})
    await send_safely(mailer, invite_email(d["contact_email"], d.get("contact_name", ""), o["name"], d, token))
    await log(db, scope, request, "hiring_drive_invite", drive_id, company=d["company"], resent=True)
    return _summary({**d, **sets}, await _funnel(db, d, scope))


@staff.get("/{drive_id}")
async def get_drive(drive_id: str, db: DB, scope: OrgScope) -> dict[str, Any]:
    await _college(db, scope)
    if not H.can_run_drives(scope):
        raise NO_ACCESS
    d = await _drive(db, scope, drive_id)
    rows, docs = await _people(db, d, scope)
    post = d.get("post")
    elig = sum(1 for r in rows if H.eligible(r, r["overall"], post))
    students = []
    for r in rows:
        doc = docs.get(r["user_id"])
        st = H.status(doc)
        rd = r.get("readiness") or {}
        students.append(
            {
                "id": r["id"],
                "name": r["name"],
                "nm7Id": r["nm7Id"],
                "dept": r.get("branch", ""),
                "batch": r.get("batch"),
                "group": r.get("group", ""),
                "overall": r["overall"],
                "band": (rd.get("overall") or {}).get("band", "no_data"),
                "status": st,
                "statusName": H.STATUS_NAMES[st],
                "eligible": H.eligible(r, r["overall"], post),
                "inCompanyList": H.visible(doc),
            }
        )
    order = {"offered": 0, "interviewed": 1, "shortlisted": 2, "shared": 3, "opted_in": 4, "eligible": 5}
    students.sort(key=lambda s: (order.get(s["status"], 6), -(s["overall"] or -1), s["name"].lower()))
    return {
        **_summary(d, H.funnel(elig, [docs[r["user_id"]] for r in rows if r["user_id"] in docs])),
        "students": students,
        "toShare": sum(1 for s in students if s["status"] == "opted_in"),
        "companySees": H.COMPANY_SEES,
    }


@staff.post("/{drive_id}/share")
async def share(drive_id: str, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    """Share list with company: every student who opted in to this drive, still shares with the college and is
    eligible. Nobody who did not opt in is ever shared."""
    await _college(db, scope)
    if not H.can_run_drives(scope):
        raise NO_ACCESS
    d = await _drive(db, scope, drive_id)
    if d["status"] != "posted":
        raise ApiError(409, "not_posted", "The company hasn’t posted this drive yet.")
    rows, docs = await _people(db, d, scope)
    ids = [
        docs[r["user_id"]]["_id"]
        for r in rows
        if (docs.get(r["user_id"]) or {}).get("opted_in")
        and not docs[r["user_id"]].get("shared_at")
        and H.eligible(r, r["overall"], d.get("post"))
    ]
    t = now()
    if ids:
        await db[HIRING_DRIVE_STUDENTS].update_many(
            {"_id": {"$in": ids}, "opted_in": True}, {"$set": {"shared_at": t, "shared_by": scope.actor_id}}
        )
    await db[HIRING_DRIVES].update_one({"_id": drive_id}, {"$set": {"shared_at": t, "updated_at": t}})
    await log(db, scope, request, "hiring_drive_share", drive_id, company=d["company"], count=len(ids))
    return {"shared": len(ids), **(await get_drive(drive_id, db, scope))}


@staff.post("/{drive_id}/rounds", status_code=201)
async def schedule_round(
    drive_id: str, body: RoundIn, request: Request, db: DB, scope: OrgScope, mailer: MailerDep
) -> dict[str, Any]:
    """Emails each student in the round (only students on the company's list: opted in, shared, still sharing)."""
    o = await _college(db, scope)
    if not H.can_run_drives(scope):
        raise NO_ACCESS
    d = await _drive(db, scope, drive_id)
    if d["status"] != "posted":
        raise ApiError(409, "not_posted", "The company hasn’t posted this drive yet.")
    rows, docs = await _people(db, d, scope)
    by_mid = {r["id"]: r for r in rows if H.visible(docs.get(r["user_id"]))}
    chosen = [by_mid[i] for i in dict.fromkeys(body.ids) if i in by_mid]
    if not chosen:
        raise ApiError(422, "no_students", "Pick students from the company’s list (they opted in and were shared).")
    rnd = {
        "id": new_id(),
        "name": body.name,
        "date": body.date.isoformat(),
        "time": body.time,
        "place": body.place,
        "membership_ids": [r["id"] for r in chosen],
        "by": scope.actor_id,
        "at": now(),
    }
    users = {
        u["_id"]: u
        async for u in db[USERS].find(
            {"_id": {"$in": [r["user_id"] for r in chosen]}}, {"email": 1, "name": 1, "demo": 1, "email_bounced": 1}
        )
    }
    msgs = [
        round_email(u["email"], u.get("name", ""), o["name"], d, rnd)
        for r in chosen
        if (u := users.get(r["user_id"])) and u.get("email") and not u.get("demo") and not u.get("email_bounced")
    ]
    sent = sum(1 for ok in await send_batch(mailer, msgs) if ok) if msgs else 0
    rnd["sent"] = sent
    await db[HIRING_DRIVES].update_one({"_id": drive_id}, {"$push": {"rounds": rnd}, "$set": {"updated_at": now()}})
    await log(
        db, scope, request, "hiring_drive_round", drive_id, round=rnd["name"], date=rnd["date"], count=len(chosen),
        sent=sent, channel="email",
    )  # fmt: skip
    return {
        "round": {k: rnd[k] for k in ("id", "name", "date", "time", "place")},
        "students": len(chosen),
        "sent": sent,
    }


@staff.delete("/{drive_id}", status_code=204)
async def cancel(drive_id: str, request: Request, db: DB, scope: OrgScope) -> Response:
    await _college(db, scope)
    if not H.can_run_drives(scope):
        raise NO_ACCESS
    d = await _drive(db, scope, drive_id)
    await db[HIRING_DRIVES].update_one(
        {"_id": drive_id}, {"$set": {"status": "cancelled", "token_hash": None, "updated_at": now()}}
    )
    await log(db, scope, request, "hiring_drive_cancel", drive_id, company=d["company"])
    return Response(status_code=204)


# ---------- company ----------
async def _by_token(db, token: str) -> tuple[dict[str, Any], dict[str, Any]]:
    if not token or len(token) > 100:
        raise NOT_FOUND
    d = await db[HIRING_DRIVES].find_one({"token_hash": _token_hash(token)})
    if not d:
        raise NOT_FOUND
    o = await db[ORGANIZATIONS].find_one({"_id": d["org_id"]})
    if not college_ok(o):
        raise NOT_FOUND
    if d["status"] == "cancelled":
        raise GONE
    if d["status"] == "invited" and d["invite_expires_at"] <= now():
        raise EXPIRED
    return d, o


async def _signed(db, token: str, session: str | None) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    d, o = await _by_token(db, token)
    acc = await account_for(db, session)
    if not acc or acc.get("email_lc") != d["contact_email_lc"]:
        raise SIGN_IN
    return d, o, acc


def _company_audit(d: dict[str, Any], acc: dict[str, Any] | None, **extra: Any) -> dict[str, Any]:
    return {"orgs": [d["org_id"]], "by": "recruiter", "account": (acc or {}).get("_id"), **extra}


@company.get("")
async def company_info(
    token: str, response: Response, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    response.headers.update(NO_STORE)
    d, o = await _by_token(db, token)
    acc = await account_for(db, x_recruiter_account)
    signed = bool(acc and acc.get("email_lc") == d["contact_email_lc"])
    user, _, domain = d["contact_email_lc"].partition("@")
    out: dict[str, Any] = {
        "college": o["name"],
        "company": d["company"],
        "role": d["role"],
        "status": d["status"],
        "emailHint": f"{user[:2]}{'•' * max(1, len(user) - 2)}@{domain}",
        "signedIn": signed,
        "companySees": H.COMPANY_SEES,
        "stages": H.STAGE_NAMES,
    }
    if signed:
        sharing = await _sharing(db, d["org_id"])
        out.update(
            post=H.post_view(d.get("post")),
            options={  # names only, never counts or people
                "batches": sorted({r["batch"] for r in sharing if r.get("batch")}),
                "departments": sorted({H.tidy(r["branch"]) for r in sharing if H.tidy(r.get("branch") or "")}),
            },
            rounds=[{k: r.get(k) for k in ("name", "date", "time", "place")} for r in d.get("rounds") or []],
        )
    return out


@company.post("/code")
async def company_code(token: str, response: Response, db: DB, mailer: MailerDep) -> dict[str, Any]:
    response.headers.update(NO_STORE)
    d, _ = await _by_token(db, token)
    key = f"hiring-code:{d['_id']}"
    await rate_limit.check(db, key, CODE_SEND_RULES, "Too many codes today. Please try again tomorrow.")
    await rate_limit.record(db, key)
    code = new_code()
    await db[HIRING_DRIVES].update_one(
        {"_id": d["_id"]},
        {
            "$set": {
                "code_hash": keyed_hash("hiring-drive-code", d["_id"], code),
                "code_exp": now() + timedelta(minutes=CODE_MINUTES),
            }
        },
    )
    await send_safely(mailer, _code_email(d["contact_email"], code, d))
    return {"sent": True}


@company.post("/session")
async def company_session(token: str, body: CodeIn, request: Request, response: Response, db: DB) -> dict[str, Any]:
    """The invited contact proves the address with the emailed code. If they have no nm7 recruiter account, this is
    the moment they make it themselves (issue_session makes it on first use); nm7 never does it without them."""
    response.headers.update(NO_STORE)
    d, _ = await _by_token(db, token)
    key = f"hiring-try:{d['_id']}"
    await rate_limit.check(db, key, CODE_TRY_RULES, "Too many wrong codes. Please wait 15 minutes.")
    exp = d.get("code_exp")
    ok = (
        d.get("code_hash")
        and exp
        and exp > now()
        and same(keyed_hash("hiring-drive-code", d["_id"], body.code.strip()), d["code_hash"])
    )
    if not ok:
        await rate_limit.record(db, key)
        raise ApiError(401, "wrong_code", "That code is wrong or has expired. Ask for a new one.")
    acc = await db[RECRUITERS].find_one({"email_lc": d["contact_email_lc"]})
    if acc and acc.get("totp_on"):  # the account's own 2-step stays on
        from app.companies.security import claim

        if not body.totp:
            raise ApiError(401, "totp_required", "Enter the 6-digit code from your authenticator app.")
        if not await claim(db, acc, body.totp.strip()):
            await rate_limit.record(db, key)
            raise ApiError(401, "wrong_totp", "That authenticator code didn’t match. Try the newest one.")
    await db[HIRING_DRIVES].update_one({"_id": d["_id"]}, {"$set": {"code_hash": None, "code_exp": None}})
    made = acc is None  # the contact makes their own recruiter account here, by proving the address
    session = await issue_session(db, d["contact_email_lc"], d.get("contact_name", ""), request)
    acc = await db[RECRUITERS].find_one({"email_lc": d["contact_email_lc"]})
    await audit(db, None, "hiring_drive_signin", target=d["_id"], data=_company_audit(d, acc, accountMade=made))
    return {"session": session}


@company.put("/post")
async def company_post(
    token: str, body: PostIn, response: Response, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    response.headers.update(NO_STORE)
    d, o, acc = await _signed(db, token, x_recruiter_account)
    if body.drive_date.isoformat() <= _today():
        raise ApiError(422, "past", "Pick a drive date after today.")
    if body.salary_max_lpa is not None and body.salary_max_lpa < body.salary_lpa:
        raise ApiError(422, "salary", "The top of the salary range must be at least the lowest.")
    post = {**body.model_dump(exclude={"drive_date"}), "drive_date": body.drive_date.isoformat()}
    ends = _ends_at(post["drive_date"], now())
    first = d["status"] == "invited"
    await db[HIRING_DRIVES].update_one(
        {"_id": d["_id"]},
        {"$set": {"post": post, "status": "posted", "ends_at": ends, "posted_by": acc["_id"], "updated_at": now(),
                  **({"posted_at": now()} if first else {})}},
    )  # fmt: skip
    await db[HIRING_DRIVE_STUDENTS].update_many({"drive_id": d["_id"]}, {"$set": {"ends_at": ends}})
    await audit(db, None, "hiring_drive_post", target=d["_id"], data=_company_audit(d, acc, first=first))
    return await company_info(token, response, db, x_recruiter_account)


async def _company_list(db, d: dict[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """(student row, drive row) for students the company may see: opted in to THIS drive, shared by the college, and
    still sharing with the college (consenting_students). Checked on every request."""
    docs = {k: v for k, v in (await _docs(db, d["_id"])).items() if H.visible(v)}
    if not docs:
        return []
    return [(r, docs[r["user_id"]]) for r in await _sharing(db, d["org_id"]) if r["user_id"] in docs]


def _card(r: dict[str, Any], doc: dict[str, Any]) -> dict[str, Any]:
    st = doc.get("stage") or "none"
    return {
        "cid": doc["cid"],
        "name": r["name"],
        "nm7Id": r["nm7Id"],
        "dept": r.get("branch", ""),
        "batch": r.get("batch"),
        "overall": r["overall"],
        "skills": _skills(r),
        "stage": st,
        "stageName": H.STAGE_NAMES.get(st, st),
    }


@company.get("/students")
async def company_students(
    token: str, response: Response, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    response.headers.update(NO_STORE)
    d, _, acc = await _signed(db, token, x_recruiter_account)
    rows = [_card(r, doc) for r, doc in await _company_list(db, d)]
    rows.sort(key=lambda c: (-(c["overall"] or -1), c["name"].lower()))
    await audit(db, None, "hiring_drive_list", target=d["_id"], data=_company_audit(d, acc, count=len(rows)))
    return {"students": rows, "funnel": H.funnel(0, [doc for _, doc in await _company_list(db, d)])}


async def _one(db, d: dict[str, Any], cid: str) -> tuple[dict[str, Any], dict[str, Any]]:
    for r, doc in await _company_list(db, d):
        if same(doc["cid"], cid or ""):
            return r, doc
    raise NOT_FOUND


@company.get("/students/{cid}")
async def company_student(
    token: str, cid: str, response: Response, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    response.headers.update(NO_STORE)
    d, _, acc = await _signed(db, token, x_recruiter_account)
    r, doc = await _one(db, d, cid)
    from app.orgs.recruiter import recruiter_data
    from app.orgs.service import shared_rows

    found = await shared_rows(db, {"_id": r["id"]}, with_data=True)
    resume = recruiter_data(found[0], include_contact=False) if found else None
    await audit(db, None, "hiring_drive_view", target=d["_id"], data=_company_audit(d, acc, student=r["id"]))
    return {**_card(r, doc), "resume": resume}


@company.put("/students/{cid}/stage")
async def company_stage(
    token: str, cid: str, body: StageIn, response: Response, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    response.headers.update(NO_STORE)
    d, _, acc = await _signed(db, token, x_recruiter_account)
    r, doc = await _one(db, d, cid)
    if doc.get("stage") == "offered":
        raise ApiError(409, "offered", "An offer was made. Ask the college to change it on their Offers page.")
    await db[HIRING_DRIVE_STUDENTS].update_one({"_id": doc["_id"]}, {"$set": {"stage": body.stage, "stage_at": now()}})
    await audit(
        db, None, "hiring_drive_stage", target=d["_id"], data=_company_audit(d, acc, student=r["id"], stage=body.stage)
    )
    return _card(r, {**doc, "stage": body.stage})


@company.post("/students/{cid}/offer", status_code=201)
async def company_offer(
    token: str, cid: str, body: OfferIn, response: Response, db: DB, x_recruiter_account: str | None = Header(None)
) -> dict[str, Any]:
    """An offer goes onto the college's existing Offers page (the offers collection), marked as from this drive."""
    response.headers.update(NO_STORE)
    d, _, acc = await _signed(db, token, x_recruiter_account)
    r, doc = await _one(db, d, cid)
    if doc.get("offer_id"):
        raise ApiError(409, "offered", "An offer was already made to this student for this drive.")
    t = now()
    offer = {
        "_id": new_id(),
        "org_id": d["org_id"],
        "membership_id": r["id"],
        "user_id": r["user_id"],
        "group_id": r["group_id"],
        "company": d["company"],
        "role": (d.get("post") or {}).get("role") or d["role"],
        "ctc_lpa": body.ctc_lpa,
        "type": body.type,
        "offer_date": (body.offer_date or date.fromisoformat(_today())).isoformat(),
        "status": "offered",
        "source": "hiring_drive",
        "drive_id": d["_id"],
        "created_by": f"recruiter:{acc['_id']}",
        "created_at": t,
        "updated_at": t,
    }
    await db[OFFERS].insert_one(offer)
    await db[HIRING_DRIVE_STUDENTS].update_one(
        {"_id": doc["_id"]}, {"$set": {"stage": "offered", "stage_at": t, "offer_id": offer["_id"]}}
    )
    await audit(
        db, None, "hiring_drive_offer", target=d["_id"],
        data=_company_audit(d, acc, student=r["id"], offer=offer["_id"], type=body.type),
    )  # fmt: skip
    return _card(r, {**doc, "stage": "offered"})


# ---------- students ----------
async def my_rows(db, uid: str) -> list[dict[str, Any]]:
    """My memberships in colleges with hiring drives that I share with now, each as a row like consenting_students
    gives (id, user_id, group_id, group, branch, batch, org_id), with my Overall readiness."""
    from app.college.practice_rules import consented

    user = await db[USERS].find_one({"_id": uid, "disabled_at": None}, {"_id": 1})
    if not user:
        return []
    found = await db[MEMBERSHIPS].find({"user_id": uid, **readiness.SHARE_Q}).to_list(50)
    if not found:
        return []
    found = await apply_invites(db, found)  # PR IV: branch and year from a bulk invite
    orgs = {o["_id"]: o async for o in db[ORGANIZATIONS].find({"_id": {"$in": list({m["org_id"] for m in found})}})}
    groups = {g["_id"]: g async for g in db[ORG_GROUPS].find({"_id": {"$in": list({m["group_id"] for m in found})}})}
    snap = (await readiness.latest_snapshots(db, [uid], _today())).get(uid)
    overall = R.snapshot_view(snap)["overall"]["score"] if snap else None
    out, seen = [], set()
    for m in found:
        o, g = orgs.get(m["org_id"]), groups.get(m["group_id"])
        if not (college_ok(o) and g) or m["org_id"] in seen or not consented([m]):
            continue
        seen.add(m["org_id"])
        defs = g.get("custom_fields", [])
        vals = m.get("field_values") or {}
        bk, rk = branch_key(defs), roll_key(defs)
        out.append({"id": m["_id"], "user_id": uid, "org_id": m["org_id"], "org": o["name"], "group_id": g["_id"],
                    "group": g["name"], "roll": str(vals.get(rk, "") if rk else ""),
                    "branch": J.member_branch(vals.get(bk, "") if bk else "", m),
                    "batch": J.member_year(m), "overall": overall})  # fmt: skip
    return out


def _mine_out(d: dict[str, Any], row: dict[str, Any], doc: dict[str, Any] | None, ok: bool) -> dict[str, Any]:
    post = d.get("post") or {}
    rounds = [
        {k: r.get(k) for k in ("name", "date", "time", "place")}
        for r in d.get("rounds") or []
        if row["id"] in r.get("membership_ids", []) and H.visible(doc)
    ]
    st = (doc or {}).get("stage") or "none"
    return {
        "id": d["_id"],
        "college": row["org"],
        "company": d["company"],
        "role": post.get("role") or d["role"],
        "salary": H.salary_text(post),
        "city": post.get("city", ""),
        "driveDate": post.get("drive_date"),
        "about": post.get("about", ""),
        "minReadiness": int(post.get("min_readiness") or 0),
        "optedIn": bool((doc or {}).get("opted_in")),
        "shared": H.visible(doc),
        "stage": st if H.visible(doc) else None,
        "stageName": H.STAGE_NAMES.get(st) if H.visible(doc) else None,
        "eligible": ok,
        "rounds": rounds,
    }


async def _my_drives(db, uid: str) -> list[tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None, bool]]:
    rows = {r["org_id"]: r for r in await my_rows(db, uid)}
    if not rows:
        return []
    out = []
    today = _today()
    q = {"org_id": {"$in": list(rows)}, "status": "posted", "post.drive_date": {"$gte": today}}
    drives = await db[HIRING_DRIVES].find(q).sort("post.drive_date", 1).to_list(200)
    docs = {
        x["drive_id"]: x
        async for x in db[HIRING_DRIVE_STUDENTS].find({"user_id": uid, "drive_id": {"$in": [d["_id"] for d in drives]}})
    }
    for d in drives:
        row = rows[d["org_id"]]
        doc = docs.get(d["_id"])
        ok = H.eligible(row, row["overall"], d.get("post"))
        if ok or (doc or {}).get("opted_in"):
            out.append((d, row, doc, ok))
    return out


@me.get("")
async def my_drives(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    items = await _my_drives(db, auth.user.id)
    return {"drives": [_mine_out(d, row, doc, ok) for d, row, doc, ok in items], "companySees": H.COMPANY_SEES}


async def _mine(db, uid: str, drive_id: str):
    for d, row, doc, ok in await _my_drives(db, uid):
        if d["_id"] == drive_id:
            return d, row, doc, ok
    raise NOT_FOUND


@me.post("/{drive_id}/opt-in")
async def opt_in(drive_id: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    d, row, doc, ok = await _mine(db, uid, drive_id)
    if not ok:
        raise ApiError(409, "not_eligible", "This drive is no longer open to you.")
    t = now()
    sets = {"opted_in": True, "opted_at": t, "withdrawn_at": None, "membership_id": row["id"],
            "group_id": row["group_id"], "ends_at": _ends_at((d.get("post") or {}).get("drive_date"), t)}  # fmt: skip
    await db[HIRING_DRIVE_STUDENTS].update_one(
        {"_id": f"{drive_id}:{uid}"},
        {
            "$set": sets,
            "$setOnInsert": {
                "drive_id": drive_id,
                "org_id": d["org_id"],
                "user_id": uid,
                "cid": secrets.token_urlsafe(12),
                "stage": "none",
                "shared_at": None,
                "created_at": t,
            },
        },  # fmt: skip
        upsert=True,
    )
    await audit(db, uid, "hiring_drive_opt_in", target=drive_id, data={"orgs": [d["org_id"]], "student": row["id"]})
    doc = await db[HIRING_DRIVE_STUDENTS].find_one({"_id": f"{drive_id}:{uid}"})
    return _mine_out(d, row, doc, ok)


@me.post("/{drive_id}/withdraw")
async def withdraw(drive_id: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """Withdrawing takes me off the company's list at once (opt in again later and the college shares again)."""
    uid = auth.user.id
    d, row, doc, ok = await _mine(db, uid, drive_id)
    if not doc or not doc.get("opted_in"):
        raise ApiError(409, "not_opted_in", "You haven’t opted in to this drive.")
    await db[HIRING_DRIVE_STUDENTS].update_one(
        {"_id": doc["_id"]}, {"$set": {"opted_in": False, "shared_at": None, "withdrawn_at": now()}}
    )
    await audit(db, uid, "hiring_drive_withdraw", target=drive_id, data={"orgs": [d["org_id"]], "student": row["id"]})
    return _mine_out(d, row, {**doc, "opted_in": False, "shared_at": None}, ok)


# ---------- DPDP ----------
async def export(db, uid: str) -> list[dict[str, Any]]:
    """For Download my data: each drive I opted in to (or withdrew from), its company and dates, my stage."""
    out = []
    async for x in db[HIRING_DRIVE_STUDENTS].find({"user_id": uid}).sort("created_at", 1):
        d = await db[HIRING_DRIVES].find_one({"_id": x["drive_id"]}) or {}
        out.append(
            {
                "college": await _org_name(db, x["org_id"]),
                "company": d.get("company", ""),
                "role": (d.get("post") or {}).get("role") or d.get("role", ""),
                "driveDate": (d.get("post") or {}).get("drive_date"),
                "optedIn": bool(x.get("opted_in")),
                "optedAt": _iso(x.get("opted_at")),
                "withdrawnAt": _iso(x.get("withdrawn_at")),
                "sharedWithCompanyAt": _iso(x.get("shared_at")),
                "stage": x.get("stage") or "none",
                "rounds": [
                    {k: r.get(k) for k in ("name", "date", "time", "place")}
                    for r in d.get("rounds") or []
                    if x.get("membership_id") in r.get("membership_ids", [])
                ],
            }
        )
    return out


def _iso(v: Any) -> str | None:
    return v.isoformat() if isinstance(v, datetime) else None


async def erase(db, uid: str) -> dict[str, int]:
    mids = [x["membership_id"] async for x in db[HIRING_DRIVE_STUDENTS].find({"user_id": uid}, {"membership_id": 1})]
    if mids:
        await db[HIRING_DRIVES].update_many(
            {"rounds.membership_ids": {"$in": mids}}, {"$pull": {"rounds.$[].membership_ids": {"$in": mids}}}
        )
    return {"hiring_drive_students": (await db[HIRING_DRIVE_STUDENTS].delete_many({"user_id": uid})).deleted_count}
