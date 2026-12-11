"""College bulk invite: a college's Owner or coordinator uploads the student list (.xlsx or .csv, up to 5,000 rows) and
Nm7 emails every student a personal one-click join link on the college's behalf.

Steps (the page is /org/{org_id}/invite-students, linked from My groups and the setup checklist):
  1. Upload   the browser reads the file and guesses the column mapping (frontend/src/lib/bulkInvite)
  2. Check    the server checks every row (app/college/bulk_rules.py): red problems, orange automatic fixes,
              rows already invited or already joined are skipped
  3. Invite   groups are reused or made by department + batch ("CSE 2026"); EMAIL ONLY (never WhatsApp or SMS),
              through the existing mailer, with the college's editable message
  4. Track    joined / opened / not opened / bounced, per student; Resend, Fix email, Resend to all not joined,
              Export CSV (cells that would run as a formula are quoted)

The join link: personal (only the invited, confirmed email address can use it), no join code needed, single use,
expires after 14 days by default (the coordinator picks 3 to 30). The link's token is derived from a random nonce
with the server's secret and only its keyed hash is stored, so the database alone can't rebuild a link; the
3-day reminder reuses the same link and Resend makes a new one (the old one stops working).
Opening the link shares nothing: the student signs in with the invited address and then goes through the same join
step as a join code (app/orgs/members.py), consent box included. Until they tick it, the college sees nothing.
Joining through the link (PR IV): the student is verified by the college's list (method "invite", app/college/
joinrules.py), and the invite's department and batch become their branch and year of passing (the join page shows
them filled in and the student can change them), never over a branch or year the student already gave. Students who
joined before that get the same view at read time from this invite record (app/college/invite_proof.py).

Sending: at most HOURLY_CAP emails per college per hour; the first SEND_NOW go out at once and the rest are queued
for the automation pass, which also sends the one reminder (3 days after the invite, to students who haven't
joined) outside the quiet hours 21:00 to 09:00 IST, never after the student's "Stop these emails" link, never to an
address that bounced. Bounces come from the Resend webhook (app/autoapply/inbound.py) and mark the invite bounced.

Seats: invites count against the plan's member limit (students joined + invites still waiting); sending more than
the remaining seats is refused, up to the remaining seats is allowed.

Who: the organization's Owner and coordinators (a coordinator limited to some groups invites only into those
groups and can't make new ones); viewers 403; anyone else 404 (app/orgs/scope.py). Colleges only, never the demo.
Uploads, sends, resends, email fixes and exports are written to the college's Activity log.

Privacy (DPDP): only the uploaded fields are kept (roll number, name, email, department, batch, phone). Retention
(app/trust/retention.py, "student_invites"): an invite that wasn't used is deleted 30 days (7 to 90) after its link
expires; a used one a year after the student joined. A student's invites are in Download my data and are erased with
their account (matched by the account and its confirmed email). The branch and year copied onto the membership
(PR IV) come from the fields the college uploaded; they are part of the membership, which is in Download my data and
erased with the account.

Staff (/api/org/{org_id}/bulk-invite):
  GET  ""                     seats, departments, defaults, counts
  POST /check                 {rows, extraDepartments, fileName}: every row checked (fileName: logged as an upload)
  POST /send                  {rows, extraDepartments, skipProblems, message, expiryDays, reminder}
  GET  /invites               ?status=&q=&page=: counts and the per-student list
  POST /invites/{id}/resend   a new link
  PATCH /invites/{id}         {email}: fix a bounced (or wrong) address, then send again
  POST /resend-not-joined     a new link to everyone not joined (not bounced, not stopped)
  GET  /invites.csv           the list as a CSV
Student:
  GET  /api/public/college-invites/{token}          what the link is for (marks it opened)
  POST /api/public/college-invites/{token}/stop     no more emails about this invite
  POST /api/me/college-invites/{token}/join         {consent, resumeId, recruiterOptIn, fields, branch, branchOther,
                                                     year}: the usual join (branch / year only when changed)
"""

import csv
import io
import logging
import re
import secrets
from datetime import datetime, timedelta
from html import escape
from typing import Any, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import Field, field_validator

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.auth.sessions import client_ip
from app.billing.subscription import check_limit, limits_of, usage
from app.college import bulk_rules as B
from app.college import joinrules as J
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import (
    DB,
    MEMBERSHIPS,
    ORG_GROUPS,
    ORGANIZATIONS,
    STUDENT_INVITE_BATCHES,
    STUDENT_INVITES,
    USERS,
)
from app.core.email import Email, Mailer, MailerDep, send_safely
from app.core.errors import ApiError
from app.core.exports import CSV_BOM, csv_safe
from app.core.schemas import CamelModel
from app.core.security import keyed_hash
from app.core.time import IST, now
from app.me.service import ms
from app.orgs import router as org_router
from app.orgs.scope import NOT_FOUND, OrgScope, Scope
from app.orgs.service import consent_text, roll_key
from app.orgs.shapes import FieldDef, GroupIn, JoinIn, recruiters_on
from app.trust.retention import DataType, register

log = logging.getLogger("nm7.college.bulk_invite")

staff = APIRouter(prefix="/api/org/{org_id}/bulk-invite", tags=["college bulk invite"])
public = APIRouter(prefix="/api/public/college-invites", tags=["college bulk invite"])
me = APIRouter(prefix="/api/me/college-invites", tags=["college bulk invite"])

EXPIRY_DAYS, MIN_EXPIRY, MAX_EXPIRY = 14, 3, 30
REMIND_AFTER = timedelta(days=3)
HOURLY_CAP = 300  # emails per college per hour
SEND_NOW = 40  # sent while the coordinator waits; the rest by the automation pass
PASS_CAP = 400  # emails per automation pass (every college together)
QUIET_FROM, QUIET_TO = 21, 9  # IST: nothing automatic from 9 PM to 9 AM
JOINED_KEEP = timedelta(days=365)
CHECK_RULES = [(120, timedelta(hours=1))]
SEND_RULES = [(20, timedelta(hours=1))]
RESEND_ALL_RULES = [(3, timedelta(days=1))]
LINK_RULES = [(60, timedelta(hours=1))]
JOIN_RULES = [(20, timedelta(hours=1))]
PAGE = 50
WAITING = ("queued", "sent")
MAIL_KEY = "bulk-invite-mail"
ACTIONS = (
    "bulk_invite_upload",
    "bulk_invite_send",
    "bulk_invite_resend",
    "bulk_invite_resend_all",
    "bulk_invite_fix_email",
    "bulk_invite_export",
)
for _a in ACTIONS:  # the college's Activity log lists these (kept here so the organizations router stays as it is)
    if _a not in org_router.ORG_ACTIONS:
        org_router.ORG_ACTIONS.append(_a)

DEFAULT_MESSAGE = (
    "Dear {name},\n\n{college} uses Nm7 for placements. Please join your group {group} to get placement updates and "
    "keep your resume ready for campus drives."
)
CONSENT_NOTE = (
    "You choose what to share. Opening this link or signing in shares nothing: your college sees your resume only "
    "after you pick one and agree on the join page. You can leave the group at any time."
)
INVALID = ApiError(404, "invalid_link", "This invite link doesn’t work. Ask your college for a new one.")
USED = ApiError(410, "invite_used", "This invite link has already been used. Open My groups to see your college.")
EXPIRED = ApiError(410, "invite_expired", "This invite link has expired. Ask your college to send a new one.")
STYLE = "font-family:Arial,sans-serif;font-size:15px;line-height:1.5;color:#111"


# ---------- models ----------
Cell = str | int | float | None


class RowIn(CamelModel):
    roll_no: Cell = None
    name: Cell = None
    email: Cell = None
    department: Cell = None
    batch: Cell = None
    phone: Cell = None


class RowsIn(CamelModel):
    rows: list[RowIn] = Field(min_length=1, max_length=B.MAX_ROWS)
    extra_departments: list[str] = Field(default_factory=list, max_length=50)
    file_name: str | None = Field(None, max_length=200)

    @field_validator("extra_departments")
    @classmethod
    def _extra(cls, v):
        return [d for d in (B.clean_text(x, 40) for x in v) if len(d) >= 2]


class SendIn(RowsIn):
    skip_problems: bool = False
    message: str = Field(DEFAULT_MESSAGE, min_length=10, max_length=1500)
    expiry_days: int = Field(EXPIRY_DAYS, ge=MIN_EXPIRY, le=MAX_EXPIRY)
    reminder: bool = True


class EmailIn(CamelModel):
    email: str = Field(min_length=5, max_length=200)


class InviteJoinIn(CamelModel):
    consent: bool = False
    resume_id: str = Field(max_length=64)
    recruiter_opt_in: bool = False
    fields: dict[str, Any] = Field(default_factory=dict)
    # PR IV: sent only when the student changed the branch / year the join page filled in from the invite
    branch: str | None = Field(None, max_length=60)
    branch_other: str | None = Field(None, max_length=60)
    year: int | None = None


# ---------- helpers ----------
def quiet(t: datetime) -> bool:
    h = t.astimezone(IST).hour
    return h >= QUIET_FROM or h < QUIET_TO


def token_of(inv: dict[str, Any]) -> str:
    """The link's token, rebuilt from the invite's nonce with the server secret (never stored)."""
    return keyed_hash("student-invite", inv["_id"], inv["nonce"])[:40]


def token_hash(token: str) -> str:
    return keyed_hash("student-invite-token", token)


def join_url(token: str) -> str:
    return f"{get_settings().site_url}/college-invite/{token}"


def _mask(email: str) -> str:
    user, _, dom = email.partition("@")
    return f"{user[:1]}{'*' * max(1, min(len(user) - 1, 6))}@{dom}"


def _ip(request: Request | None) -> str | None:
    return client_ip(request) if request else None


async def _org(db, scope: Scope) -> dict[str, Any]:
    o = await db[ORGANIZATIONS].find_one({"_id": scope.org_id})
    if not o or o.get("type") != "college" or o.get("demo"):
        raise NOT_FOUND
    if scope.role not in ("admin", "owner", "coordinator"):
        raise ApiError(403, "viewer_only", "Only your college’s Owner and coordinators can invite students.")
    return o


async def _log(db, scope: Scope, request: Request | None, action: str, target: str | None = None, **data: Any):
    await audit(db, scope.actor_id, action, target=target, data=scope.audit_data(**data), ip=_ip(request))


def _group_key(g: dict[str, Any]) -> str | None:
    """The department + batch a group stands for: set when bulk invite made it, else read from its name."""
    if g.get("bulk_key"):
        return g["bulk_key"]
    m = re.fullmatch(r"(.+?)\s+(\d{4})", (g.get("name") or "").strip())
    dept, _ = B.department_of(m.group(1) if m else g.get("name") or "")
    if not dept:
        return None
    return B.group_key(dept, int(m.group(2)) if m else None)


async def _groups_by_key(db, org_id: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    async for g in db[ORG_GROUPS].find({"org_id": org_id}).sort("created_at", 1):
        k = _group_key(g)
        if k and (k not in out or g.get("bulk_key")):
            out[k] = g
    return out


async def _allowed_keys(db, scope: Scope) -> set[str] | None:
    if scope.group_ids is None:
        return None
    gs = await db[ORG_GROUPS].find({"org_id": scope.org_id, "_id": {"$in": scope.group_ids}}).to_list(None)
    return {k for k in (_group_key(g) for g in gs) if k}


def _scope_match(scope: Scope) -> dict[str, Any]:
    m: dict[str, Any] = {"org_id": scope.org_id}
    if scope.group_ids is not None:
        m["group_id"] = {"$in": scope.group_ids}
    return m


async def seats(db, o: dict[str, Any]) -> dict[str, int | None]:
    """The plan's member limit, students joined, invites still waiting and what's left (None: no limit)."""
    limit = limits_of(o)["members"]
    used = (await usage(db, o["_id"]))["members"]
    waiting = await db[STUDENT_INVITES].count_documents(
        {"org_id": o["_id"], "status": {"$in": list(WAITING)}, "expires_at": {"$gt": now()}}
    )
    left = None if limit is None else max(0, limit - used - waiting)
    return {"limit": limit, "used": used, "waiting": waiting, "remaining": left}


async def _known_departments(db, org_id: str) -> list[str]:
    extra = await db[ORG_GROUPS].distinct("bulk_department", {"org_id": org_id})
    return sorted({*B.DEPARTMENTS, *[d for d in extra if d]})


async def _check(db, scope: Scope, body: RowsIn) -> list[dict[str, Any]]:
    extra = [*body.extra_departments, *(await db[ORG_GROUPS].distinct("bulk_department", {"org_id": scope.org_id}))]
    rows = B.check_rows(
        [r.model_dump() for r in body.rows], extra_departments=extra, allowed_keys=await _allowed_keys(db, scope)
    )
    emails = list({r["email"] for r in rows if not r["problems"]})
    if not emails:
        return rows
    t = now()
    taken: dict[str, str] = {}
    q = {"org_id": scope.org_id, "email_lc": {"$in": emails}}
    async for inv in db[STUDENT_INVITES].find(q, {"email_lc": 1, "status": 1, "expires_at": 1}):
        if inv["status"] == "joined":
            taken[inv["email_lc"]] = "already_joined"
        elif inv["status"] in WAITING and inv["expires_at"] > t or inv["status"] == "bounced":
            taken.setdefault(inv["email_lc"], "already_invited")
    users = {
        u["_id"]: u["email_lc"]
        async for u in db[USERS].find(
            {"email_lc": {"$in": emails}, "email_verified_at": {"$ne": None}}, {"email_lc": 1}
        )
    }
    if users:
        q = {"org_id": scope.org_id, "user_id": {"$in": list(users)}, "left_at": None}
        async for m in db[MEMBERSHIPS].find(q, {"user_id": 1}):
            taken[users[m["user_id"]]] = "already_joined"
    for r in rows:
        if not r["problems"] and r["email"] in taken:
            r["notice"] = taken[r["email"]]
    return rows


def _summary(rows: list[dict[str, Any]]) -> dict[str, int]:
    c = B.counts(rows)
    skip = sum(1 for r in rows if not r["problems"] and r.get("notice"))
    return {**c, "skipped": skip, "ready": c["ok"] - skip}


def invite_out(inv: dict[str, Any], groups: dict[str, str], t: datetime) -> dict[str, Any]:
    return {
        "id": inv["_id"],
        "rollNo": inv.get("roll_no", ""),
        "name": inv.get("name", ""),
        "email": inv.get("email", ""),
        "department": inv.get("department", ""),
        "batch": inv.get("batch"),
        "phone": inv.get("phone", ""),
        "group": groups.get(inv.get("group_id"), ""),
        "state": state_of(inv, t),
        "sentAt": ms(inv.get("sent_at")),
        "openedAt": ms(inv.get("opened_at")),
        "joinedAt": ms(inv.get("joined_at")),
        "expiresAt": ms(inv.get("expires_at")),
        "remindedAt": ms(inv.get("reminded_at")),
        "stopped": bool(inv.get("opted_out")),
    }


def state_of(inv: dict[str, Any], t: datetime) -> str:
    s = inv["status"]
    if s in ("joined", "bounced", "queued"):
        return s
    if inv["expires_at"] <= t:
        return "expired"
    return "opened" if inv.get("opened_at") else "not_opened"


STATE_QUERY = {
    "joined": lambda t: {"status": "joined"},
    "bounced": lambda t: {"status": "bounced"},
    "queued": lambda t: {"status": "queued"},
    "expired": lambda t: {"status": "sent", "expires_at": {"$lte": t}},
    "opened": lambda t: {"status": "sent", "expires_at": {"$gt": t}, "opened_at": {"$ne": None}},
    "not_opened": lambda t: {"status": "sent", "expires_at": {"$gt": t}, "opened_at": None},
}


# ---------- emails ----------
def invite_email(inv: dict[str, Any], org_name: str, group_name: str, message: str, kind: str) -> Email:
    url = join_url(token_of(inv))
    stop = f"{get_settings().site_url}/college-invite/{token_of(inv)}?stop=1"
    words = {"name": inv.get("name") or "Student", "college": org_name, "group": group_name}
    body = re.sub(r"\{(name|college|group)\}", lambda m: words[m.group(1)], message)
    days = max(1, round((inv["expires_at"] - now()).total_seconds() / 86400))
    head = "A reminder from " if kind == "reminder" else ""
    subject = f"{'Reminder: ' if kind == 'reminder' else ''}{org_name} invites you to join on Nm7"
    text = (
        f"{head}{org_name}\n\n{body}\n\nJoin with one click (sign in or create a free account with {inv['email']}):\n"
        f"{url}\n\n{CONSENT_NOTE}\n\nThis link is only for you, works once and expires in {days} days.\n\n"
        f"Sent by Nm7 on behalf of {org_name}. No more emails about this invite: {stop}\nNm7 · nm7.si"
    )
    paras = "".join(f"<p>{escape(p).replace(chr(10), '<br>')}</p>" for p in body.split("\n\n") if p.strip())
    html = (
        f'<div style="{STYLE}">{f"<p><b>{escape(head + org_name)}</b></p>" if head else ""}{paras}'
        f'<p><a href="{escape(url)}" style="background:#111;color:#fff;padding:10px 18px;border-radius:8px;'
        f'text-decoration:none;display:inline-block">Join {escape(group_name)} on Nm7</a></p>'
        f'<p style="color:#444">{escape(CONSENT_NOTE)}</p>'
        f'<p style="color:#666">Sign in or create a free account with {escape(inv["email"])}. The link is only for '
        f"you, works once and expires in {days} days.</p>"
        f'<p style="color:#888;font-size:12px">Sent by Nm7 on behalf of {escape(org_name)}. '
        f'<a href="{escape(stop)}">No more emails about this invite</a></p></div>'
    )
    return Email(inv["email"], inv.get("name") or inv["email"], subject, text, html)


async def _mail_left(db, org_id: str) -> int:
    return max(0, HOURLY_CAP - await rate_limit.count(db, f"{MAIL_KEY}:{org_id}", timedelta(hours=1)))


async def _send(db, mailer: Mailer, inv: dict[str, Any], kind: str, cache: dict[str, Any]) -> bool:
    """One email (invite, resend or reminder). Counts against the college's hourly cap."""
    o = cache.get(inv["org_id"]) or await db[ORGANIZATIONS].find_one({"_id": inv["org_id"]}, {"name": 1})
    cache[inv["org_id"]] = o
    gk = f"g:{inv['group_id']}"
    g = cache.get(gk) or await db[ORG_GROUPS].find_one({"_id": inv["group_id"]}, {"name": 1})
    cache[gk] = g
    bk = f"b:{inv['batch_id']}"
    b = cache.get(bk) or await db[STUDENT_INVITE_BATCHES].find_one({"_id": inv["batch_id"]}, {"message": 1})
    cache[bk] = b
    msg = invite_email(
        inv, (o or {}).get("name", ""), (g or {}).get("name", ""), (b or {}).get("message") or DEFAULT_MESSAGE, kind
    )
    await rate_limit.record(db, f"{MAIL_KEY}:{inv['org_id']}")
    ok = await send_safely(mailer, msg)
    t = now()
    sets: dict[str, Any] = {"updated_at": t}
    if ok:
        sets["provider_id"] = msg.provider_id
        if kind == "reminder":
            sets["reminded_at"] = t
        else:
            sets.update(status="sent", sent_at=t)
    await db[STUDENT_INVITES].update_one({"_id": inv["_id"]}, {"$set": sets, "$inc": {"sends": 1 if ok else 0}})
    return ok


async def send_queued(db, mailer: Mailer, org_id: str | None = None, limit: int = SEND_NOW) -> int:
    """Queued invites, oldest first, within each college's hourly cap."""
    q: dict[str, Any] = {"status": "queued", "opted_out": {"$ne": True}}
    if org_id:
        q["org_id"] = org_id
    sent, left, cache = 0, {}, {}
    async for inv in db[STUDENT_INVITES].find(q).sort("created_at", 1).limit(limit * 3):
        if sent >= limit:
            break
        oid = inv["org_id"]
        if oid not in left:
            left[oid] = await _mail_left(db, oid)
        if left[oid] <= 0:
            continue
        left[oid] -= 1
        sent += int(await _send(db, mailer, inv, "invite", cache))
    return sent


async def _bounced_addresses(db, emails: list[str]) -> set[str]:
    q = {"email_lc": {"$in": emails}, "email_bounced": {"$nin": [None, False]}}
    return {u["email_lc"] async for u in db[USERS].find(q, {"email_lc": 1})}


async def send_reminders(db, mailer: Mailer, t: datetime, limit: int) -> int:
    """One reminder, 3 days after the invite, to students who haven't joined (link still valid, not stopped)."""
    q = {
        "status": "sent",
        "reminder": True,
        "reminded_at": None,
        "opted_out": {"$ne": True},
        "sent_at": {"$lte": t - REMIND_AFTER},
        "expires_at": {"$gt": t + timedelta(hours=12)},
    }
    rows = await db[STUDENT_INVITES].find(q).limit(limit).to_list(None)
    bounced = await _bounced_addresses(db, [r["email_lc"] for r in rows])
    sent, left, cache = 0, {}, {}
    for inv in rows:
        if inv["email_lc"] in bounced:
            await db[STUDENT_INVITES].update_one({"_id": inv["_id"]}, {"$set": {"reminded_at": t, "reminder": False}})
            continue
        oid = inv["org_id"]
        if oid not in left:
            left[oid] = await _mail_left(db, oid)
        if left[oid] <= 0:
            continue
        left[oid] -= 1
        sent += int(await _send(db, mailer, inv, "reminder", cache))
    return sent


async def run(db, mailer: Mailer, t: datetime | None = None) -> dict[str, int]:
    """The automation pass: queued invites, then reminders. Nothing in the quiet hours."""
    t = t or now()
    if quiet(t):
        return {}
    sent = await send_queued(db, mailer, limit=PASS_CAP)
    reminded = await send_reminders(db, mailer, t, max(0, PASS_CAP - sent))
    return {k: v for k, v in (("sent", sent), ("reminded", reminded)) if v}


def _renew(inv: dict[str, Any], days: int) -> dict[str, Any]:
    """A new link (the old one stops working) valid for `days` from now."""
    nonce = secrets.token_urlsafe(12)
    t = now()
    new = {**inv, "nonce": nonce}
    return {"nonce": nonce, "token_hash": token_hash(token_of(new)), "expires_at": t + timedelta(days=days),
            "updated_at": t}  # fmt: skip


# ---------- staff ----------
@staff.get("")
async def overview(db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    t = now()
    match = _scope_match(scope)
    return {
        "orgName": o["name"],
        "seats": await seats(db, o),
        "departments": [{"code": c, "name": B.DEPARTMENTS.get(c, c)} for c in await _known_departments(db, o["_id"])],
        "maxRows": B.MAX_ROWS,
        "fields": list(B.FIELDS),
        "defaults": {"message": DEFAULT_MESSAGE, "expiryDays": EXPIRY_DAYS, "minExpiryDays": MIN_EXPIRY,
                     "maxExpiryDays": MAX_EXPIRY, "remindAfterDays": REMIND_AFTER.days, "hourlyCap": HOURLY_CAP},
        "counts": await _counts(db, match, t),
        "consentNote": CONSENT_NOTE,
        "limitedGroups": scope.group_ids is not None,
    }  # fmt: skip


async def _counts(db, match: dict[str, Any], t: datetime) -> dict[str, int]:
    return {k: await db[STUDENT_INVITES].count_documents({**match, **f(t)}) for k, f in STATE_QUERY.items()}


@staff.post("/check")
async def check(body: RowsIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    scope.require("manage")
    key = f"bulk-invite-check:{scope.actor_id}"
    await rate_limit.check(db, key, CHECK_RULES)
    await rate_limit.record(db, key)
    rows = await _check(db, scope, body)
    summary = _summary(rows)
    if body.file_name:  # the first check after an upload: the file name and counts, never its rows
        await _log(db, scope, request, "bulk_invite_upload", None, file=B.clean_text(body.file_name, 120), **summary)
    return {"rows": [B.row_out(r) for r in rows], "summary": summary, "seats": await seats(db, o)}


async def _make_groups(db, scope: Scope, o: dict[str, Any], keys: dict[str, tuple[str, int | None]], ip: str | None):
    have = await _groups_by_key(db, o["_id"])
    missing = {k: v for k, v in keys.items() if k not in have}
    if missing:
        if scope.group_ids is not None:  # check_rows already refused these rows; never make groups for them
            raise ApiError(403, "groups_limited", "Your access covers some groups only. Ask your Owner to add a group.")
        await check_limit(db, o, "groups", adding=len(missing), bypass=not scope.is_staff)
    made = 0
    for k, (dept, batch) in missing.items():
        body = GroupIn(name=B.group_name(dept, batch), custom_fields=[FieldDef(key="roll", label="Roll number")])
        g = await org_router.create_group_in(db, scope, o, body, ip)
        sets = {"bulk_key": k, "bulk_department": dept, "bulk_batch": batch}
        await db[ORG_GROUPS].update_one({"_id": g["id"]}, {"$set": sets})
        have[k] = {"_id": g["id"], "name": g["name"]}
        made += 1
    return have, made


@staff.post("/send")
async def send(body: SendIn, request: Request, db: DB, mailer: MailerDep, scope: OrgScope) -> dict[str, Any]:
    o = await _org(db, scope)
    scope.require("manage")
    key = f"bulk-invite-send:{scope.actor_id}"
    await rate_limit.check(db, key, SEND_RULES)
    rows = await _check(db, scope, body)
    bad = [r for r in rows if r["problems"]]
    if bad and not body.skip_problems:
        raise ApiError(
            400,
            "rows_have_problems",
            f"{len(bad)} rows have problems. Fix them, or choose “Skip rows with problems”.",
            extra={"rows": len(bad)},
        )
    todo = [r for r in rows if not r["problems"] and not r.get("notice")]
    if not todo:
        raise ApiError(400, "nothing_to_send", "There’s nobody new to invite in this list.")
    st = await seats(db, o)
    if st["remaining"] is not None and len(todo) > st["remaining"]:
        raise ApiError(
            409,
            "seats_exceeded",
            f"Your plan has {st['remaining']} seats left and this list has {len(todo)} students to invite. Remove "
            f"rows to invite up to {st['remaining']}, or ask your Owner to upgrade the plan.",
            extra={"remaining": st["remaining"], "wanted": len(todo)},
        )
    await rate_limit.record(db, key)
    groups, made = await _make_groups(
        db, scope, o, {r["key"]: (r["department"], r["batch"]) for r in todo}, _ip(request)
    )
    t = now()
    bid = new_id()
    await db[STUDENT_INVITE_BATCHES].insert_one(
        {"_id": bid, "org_id": o["_id"], "created_by": scope.actor_id, "created_at": t, "message": body.message,
         "expiry_days": body.expiry_days, "reminder": body.reminder, "rows": len(todo)}
    )  # fmt: skip
    docs = []
    for r in todo:
        inv = {"_id": new_id(), "org_id": o["_id"], "group_id": groups[r["key"]]["_id"], "batch_id": bid,
               "roll_no": r["roll_no"], "name": r["name"], "email": r["email"], "email_lc": r["email"].lower(),
               "department": r["department"], "batch": r["batch"], "phone": r["phone"], "status": "queued",
               "expiry_days": body.expiry_days, "reminder": body.reminder, "reminded_at": None, "opened_at": None,
               "opted_out": False, "sends": 0, "created_by": scope.actor_id, "created_at": t}  # fmt: skip
        docs.append({**inv, **_renew(inv, body.expiry_days)})
    for i in range(0, len(docs), 500):
        await db[STUDENT_INVITES].insert_many(docs[i : i + 500])
    sent = await send_queued(db, mailer, o["_id"], SEND_NOW)
    skipped = len(rows) - len(todo)
    await _log(db, scope, request, "bulk_invite_send", bid, invites=len(todo), skipped=skipped, groupsMade=made,
               emailsNow=sent, expiryDays=body.expiry_days, reminder=body.reminder)  # fmt: skip
    return {"batchId": bid, "invited": len(todo), "sentNow": sent, "queued": len(todo) - sent, "skipped": skipped,
            "groupsMade": made, "seats": await seats(db, o)}  # fmt: skip


@staff.get("/invites")
async def invites(
    db: DB,
    scope: OrgScope,
    state: Literal["all", "joined", "opened", "not_opened", "bounced", "queued", "expired"] = "all",
    q: str = Query("", max_length=80),
    page: int = Query(1, ge=1, le=1000),
) -> dict[str, Any]:
    await _org(db, scope)
    t = now()
    match = _scope_match(scope)
    find = {**match, **(STATE_QUERY[state](t) if state != "all" else {})}
    if q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        find["$or"] = [{"name": rx}, {"email_lc": rx}, {"roll_no": rx}]
    total = await db[STUDENT_INVITES].count_documents(find)
    rows = (
        await db[STUDENT_INVITES]
        .find(find)
        .sort([("created_at", -1), ("roll_no", 1)])
        .skip((page - 1) * PAGE)
        .limit(PAGE)
        .to_list(None)
    )
    gs = {g["_id"]: g["name"] async for g in db[ORG_GROUPS].find({"org_id": scope.org_id}, {"name": 1})}
    return {
        "counts": await _counts(db, match, t),
        "rows": [invite_out(r, gs, t) for r in rows],
        "total": total,
        "page": page,
        "pages": max(1, -(-total // PAGE)),
    }


async def _invite(db, scope: Scope, invite_id: str) -> dict[str, Any]:
    inv = await db[STUDENT_INVITES].find_one({"_id": invite_id, **_scope_match(scope)})
    if not inv:
        raise NOT_FOUND
    return inv


async def _resend_one(db, mailer: Mailer, inv: dict[str, Any], sets: dict[str, Any] | None = None) -> bool:
    if await _mail_left(db, inv["org_id"]) <= 0:
        raise ApiError(429, "hourly_cap", f"Your college can send {HOURLY_CAP} invite emails an hour. Try again later.")
    new = {**inv, **(sets or {}), **_renew(inv, inv.get("expiry_days") or EXPIRY_DAYS), "status": "queued",
           "opened_at": None, "reminded_at": None, "bounced_at": None}  # fmt: skip
    await db[STUDENT_INVITES].update_one({"_id": inv["_id"]}, {"$set": {k: v for k, v in new.items() if k != "_id"}})
    return await _send(db, mailer, new, "invite", {})


@staff.post("/invites/{invite_id}/resend")
async def resend(invite_id: str, request: Request, db: DB, mailer: MailerDep, scope: OrgScope) -> dict[str, Any]:
    await _org(db, scope)
    scope.require("manage")
    inv = await _invite(db, scope, invite_id)
    if inv["status"] == "joined":
        raise ApiError(409, "already_joined", "This student has already joined.")
    if inv["status"] == "bounced":
        raise ApiError(409, "bounced", "This address bounced. Fix the email first.")
    if inv.get("opted_out"):
        raise ApiError(409, "stopped", "This student asked for no more emails about this invite.")
    ok = await _resend_one(db, mailer, inv)
    await _log(db, scope, request, "bulk_invite_resend", invite_id, group=inv["group_id"], sent=ok)
    return {"ok": ok}


@staff.patch("/invites/{invite_id}")
async def fix_email(
    invite_id: str, body: EmailIn, request: Request, db: DB, mailer: MailerDep, scope: OrgScope
) -> dict[str, Any]:
    await _org(db, scope)
    scope.require("manage")
    inv = await _invite(db, scope, invite_id)
    if inv["status"] == "joined":
        raise ApiError(409, "already_joined", "This student has already joined.")
    email = body.email.strip().lower()
    if not B.EMAIL.match(email):
        raise ApiError(400, "email_invalid", B.MESSAGES["email_invalid"])
    other = await db[STUDENT_INVITES].find_one(
        {"org_id": inv["org_id"], "email_lc": email, "_id": {"$ne": inv["_id"]}, "status": {"$ne": "bounced"}}
    )
    if other:
        raise ApiError(409, "email_duplicate", "Another student in your list already has this email.")
    ok = await _resend_one(db, mailer, inv, {"email": email, "email_lc": email, "opted_out": False})
    await _log(db, scope, request, "bulk_invite_fix_email", invite_id, group=inv["group_id"], sent=ok)
    gs = {g["_id"]: g["name"] async for g in db[ORG_GROUPS].find({"_id": inv["group_id"]}, {"name": 1})}
    return invite_out(await db[STUDENT_INVITES].find_one({"_id": invite_id}), gs, now())


@staff.post("/resend-not-joined")
async def resend_not_joined(request: Request, db: DB, mailer: MailerDep, scope: OrgScope) -> dict[str, Any]:
    await _org(db, scope)
    scope.require("manage")
    key = f"bulk-invite-resend-all:{scope.org_id}"
    await rate_limit.check(db, key, RESEND_ALL_RULES, "You can resend to everyone 3 times a day. Try again tomorrow.")
    await rate_limit.record(db, key)
    q = {**_scope_match(scope), "status": "sent", "opted_out": {"$ne": True}}
    n = 0
    async for inv in db[STUDENT_INVITES].find(q, {"_id": 1, "nonce": 1, "expiry_days": 1}):
        sets = {**_renew(inv, inv.get("expiry_days") or EXPIRY_DAYS), "status": "queued", "opened_at": None,
                "reminded_at": None}  # fmt: skip
        await db[STUDENT_INVITES].update_one({"_id": inv["_id"]}, {"$set": sets})
        n += 1
    sent = await send_queued(db, mailer, scope.org_id, SEND_NOW) if n else 0
    await _log(db, scope, request, "bulk_invite_resend_all", None, invites=n, emailsNow=sent)
    return {"queued": n - sent, "sentNow": sent, "invites": n}


CSV_HEAD = ["roll_no", "name", "email", "department", "batch", "phone", "group", "status", "sent", "opened", "joined",
            "expires"]  # fmt: skip


def _day(dt: datetime | None) -> str:
    return dt.astimezone(IST).strftime("%Y-%m-%d %H:%M") if dt else ""


def csv_text(rows: list[dict[str, Any]], groups: dict[str, str], t: datetime) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(CSV_HEAD)
    for r in rows:
        w.writerow(
            [csv_safe(str(x if x is not None else "")) for x in (
                r.get("roll_no"), r.get("name"), r.get("email"), r.get("department"), r.get("batch"), r.get("phone"),
                groups.get(r.get("group_id"), ""), state_of(r, t), _day(r.get("sent_at")), _day(r.get("opened_at")),
                _day(r.get("joined_at")), _day(r.get("expires_at")))]
        )  # fmt: skip
    return buf.getvalue()


@staff.get("/invites.csv")
async def invites_csv(request: Request, db: DB, scope: OrgScope) -> Response:
    await _org(db, scope)
    scope.require("export")
    t = now()
    rows = await db[STUDENT_INVITES].find(_scope_match(scope)).sort("roll_no", 1).to_list(None)
    gs = {g["_id"]: g["name"] async for g in db[ORG_GROUPS].find({"org_id": scope.org_id}, {"name": 1})}
    await _log(db, scope, request, "bulk_invite_export", None, count=len(rows))
    day = t.astimezone(IST).date().isoformat()
    return Response(
        CSV_BOM + csv_text(rows, gs, t),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="student_invites_{day}.csv"',
            "Cache-Control": "no-store",
        },
    )


# ---------- the student ----------
async def _by_token(db, token: str) -> dict[str, Any]:
    if not token or len(token) > 80:
        raise INVALID
    inv = await db[STUDENT_INVITES].find_one({"token_hash": token_hash(token)})
    if not inv:
        raise INVALID
    if inv["status"] == "joined":
        raise USED
    if inv["expires_at"] <= now():
        raise EXPIRED
    return inv


@public.get("/{token}")
async def link_info(token: str, request: Request, db: DB) -> dict[str, Any]:
    key = f"college-invite-link:{_ip(request) or '-'}"
    await rate_limit.check(db, key, LINK_RULES)
    await rate_limit.record(db, key)
    inv = await _by_token(db, token)
    if not inv.get("opened_at"):
        await db[STUDENT_INVITES].update_one({"_id": inv["_id"], "opened_at": None}, {"$set": {"opened_at": now()}})
    o = await db[ORGANIZATIONS].find_one({"_id": inv["org_id"]}) or {}
    g = await db[ORG_GROUPS].find_one({"_id": inv["group_id"]}) or {}
    defs = g.get("custom_fields", [])
    rk = roll_key(defs)
    this_year = now().astimezone(IST).year
    prof = J.invite_profile(inv, this_year)
    return {
        "orgName": o.get("name", ""),
        "city": o.get("city", ""),
        "logoUrl": o.get("logo_url", ""),
        "groupName": g.get("name", ""),
        "email": _mask(inv["email"]),
        "expiresAt": ms(inv["expires_at"]),
        "customFields": defs,
        "prefill": {rk: inv.get("roll_no", "")} if rk else {},
        # PR IV: the branch and year of passing from the college's list (the student can change them before joining)
        "branch": prof.get("branch", ""),
        "year": prof.get("year"),
        "branches": list(J.BRANCHES),
        "years": J.year_choices(this_year),
        "requireApproval": g.get("settings", {}).get("require_approval", False),
        "shareWithRecruiters": recruiters_on(g, o) if g and o else False,
        "consentText": consent_text(o.get("name", "")),
        "consentNote": CONSENT_NOTE,
        "stopped": bool(inv.get("opted_out")),
    }


@public.post("/{token}/stop")
async def stop(token: str, request: Request, db: DB) -> dict[str, Any]:
    key = f"college-invite-link:{_ip(request) or '-'}"
    await rate_limit.check(db, key, LINK_RULES)
    await rate_limit.record(db, key)
    inv = await _by_token(db, token)
    await db[STUDENT_INVITES].update_one({"_id": inv["_id"]}, {"$set": {"opted_out": True, "updated_at": now()}})
    return {"ok": True}


@me.post("/{token}/join", status_code=201)
async def join(token: str, body: InviteJoinIn, request: Request, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.college.joining import _profile
    from app.orgs.members import _join, _my

    key = f"college-invite-join:{auth.user.id}"
    await rate_limit.check(db, key, JOIN_RULES)
    await rate_limit.record(db, key)
    inv = await _by_token(db, token)
    u = auth.user
    if not u.email_verified_at:
        raise ApiError(403, "email_unverified", "Please confirm your email address first.")
    if (u.email or "").strip().lower() != inv["email_lc"]:
        raise ApiError(
            403,
            "email_mismatch",
            f"This invite is for {_mask(inv['email'])}. Sign in with that email address to join.",
        )
    g = await db[ORG_GROUPS].find_one({"_id": inv["group_id"]})
    if not g:
        raise INVALID
    fields = dict(body.fields)
    rk = roll_key(g.get("custom_fields", []))
    if rk and not str(fields.get(rk) or "").strip():
        fields[rk] = inv.get("roll_no", "")
    jb = JoinIn(code=g["code"], consent=body.consent, recruiter_opt_in=body.recruiter_opt_in, fields=fields,
                resume_id=body.resume_id)  # fmt: skip
    # the usual join: the consent box, the plan's member limit, the group's questions and approval all apply
    own = _profile(body.branch, body.branch_other, body.year)  # checked before anything is written
    out = await _join(jb, request, auth, db, via={"invite": inv["_id"]})
    t = now()
    await db[STUDENT_INVITES].update_one(  # single use: a joined invite's link only answers "already used"
        {"_id": inv["_id"], "token_hash": inv["token_hash"], "status": {"$ne": "joined"}},
        {"$set": {"status": "joined", "joined_at": t, "user_id": u.id, "membership_id": out["id"],
                  "opened_at": inv.get("opened_at") or t, "updated_at": t}},
    )  # fmt: skip
    await _invite_college(db, u.id, out["id"], inv, own, t)
    return next((x for x in await _my(db, u.id) if x["id"] == out["id"]), out)


async def _invite_college(db, uid: str, membership_id: str, inv: dict[str, Any], own: dict[str, Any], t: datetime):
    """PR IV: the membership is verified by the college's list (unless it already is another way) and gets the
    invite's department and batch as branch and year of passing, only where the student hasn't given their own:
    what they typed on the join page, else what their college card already says for this college."""
    m = await db[MEMBERSHIPS].find_one({"_id": membership_id, "user_id": uid})
    if not m:
        return
    old = m.get("college") or {}
    mine = (
        await db[MEMBERSHIPS]
        .find({"user_id": uid, "org_id": m["org_id"], "left_at": None, "_id": {"$ne": membership_id}}, {"college": 1})
        .to_list(50)
    )
    c = dict(old)
    for x in mine:  # the student's own branch / year on another group of the same college
        c = J.fill_missing(c, x.get("college") or {})
    c = {**J.fill_missing(c, J.invite_profile(inv, now().astimezone(IST).year)), **own}  # typed on the join page wins
    if J.is_verified(old):  # already verified another way (college email or code): kept as it is
        c.update(updated_at=t)
    else:
        c.update(method="invite", status=J.status_for("invite"), verified_at=t, updated_at=t)
    await db[MEMBERSHIPS].update_one({"_id": membership_id}, {"$set": {"college": c, "updated_at": t}})


# ---------- bounces (the Resend webhook), Download my data, erase, retention ----------
async def on_bounce(db, data: dict[str, Any]) -> int:
    """A bounced invite email: marked bounced so the college can fix the address. Matched by the provider's id."""
    eid = data.get("email_id") or data.get("id")
    if not eid:
        return 0
    t = now()
    r = await db[STUDENT_INVITES].update_many(
        {"provider_id": eid, "status": {"$ne": "joined"}},
        {"$set": {"status": "bounced", "bounced_at": t, "updated_at": t}},
    )
    return r.modified_count


SECRET_FIELDS = ("token_hash", "nonce", "provider_id", "created_by", "org_id", "group_id", "batch_id", "user_id")


async def _mine(db, uid: str) -> dict[str, Any]:
    u = await db[USERS].find_one({"_id": uid}, {"email_lc": 1, "email_verified_at": 1}) or {}
    ors: list[dict[str, Any]] = [{"user_id": uid}]
    if u.get("email_verified_at") and u.get("email_lc"):  # only a confirmed address is the person's own
        ors.append({"email_lc": u["email_lc"]})
    return {"$or": ors}


async def export(db, uid: str) -> list[dict[str, Any]]:
    """Download my data: invites from colleges to this person (the uploaded fields and what happened)."""
    q = await _mine(db, uid)
    rows = await db[STUDENT_INVITES].find(q).to_list(None)
    orgs = {
        o["_id"]: o["name"]
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": [r["org_id"] for r in rows]}}, {"name": 1})
    }
    out = []
    for r in rows:
        x = {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in r.items() if k not in SECRET_FIELDS}
        out.append({**x, "college": orgs.get(r["org_id"], "")})
    return out


async def _erase(db, uid: str) -> int:
    return (await db[STUDENT_INVITES].delete_many(await _mine(db, uid))).deleted_count


async def _keep_proof(db, ids: list[str]) -> None:
    """PR IV: before joined invites are deleted, a membership that still reads its college check from one (joined
    before the check was stored) keeps it: verified by the college's list, branch and year where missing."""
    from app.college.invite_proof import joined_invites

    q = {"_id": {"$in": ids}, "status": "joined", "membership_id": {"$ne": None}}
    mids = [d["membership_id"] async for d in db[STUDENT_INVITES].find(q, {"membership_id": 1})]
    if not mids:
        return
    ms_ = await db[MEMBERSHIPS].find({"_id": {"$in": mids}}, {"user_id": 1, "college": 1}).to_list(None)
    found = await joined_invites(db, ms_)
    year, t = now().astimezone(IST).year, now()
    for m in ms_:
        if m["_id"] in found:
            c = {**J.with_invite(m.get("college"), found[m["_id"]], year), "updated_at": t}
            await db[MEMBERSHIPS].update_one({"_id": m["_id"]}, {"$set": {"college": c}})


async def _clean(db, cutoff: datetime, cap: int) -> int:
    """Invites not used: `days` after the link expired. Used: a year after joining. Old uploads' messages too."""
    t = now()
    q = {"$or": [{"status": {"$ne": "joined"}, "expires_at": {"$lt": cutoff}},
                 {"status": "joined", "joined_at": {"$lt": t - JOINED_KEEP}}]}  # fmt: skip
    ids = [d["_id"] async for d in db[STUDENT_INVITES].find(q, {"_id": 1}).limit(cap)]
    await _keep_proof(db, ids)
    n = 0
    for i in range(0, len(ids), 200):
        n += (await db[STUDENT_INVITES].delete_many({"_id": {"$in": ids[i : i + 200]}})).deleted_count
    bq = {"created_at": {"$lt": t - JOINED_KEEP - timedelta(days=MAX_EXPIRY)}}
    old = [b["_id"] async for b in db[STUDENT_INVITE_BATCHES].find(bq, {"_id": 1}).limit(cap)]
    for b in old:
        if not await db[STUDENT_INVITES].find_one({"batch_id": b}, {"_id": 1}):
            await db[STUDENT_INVITE_BATCHES].delete_one({"_id": b})
    return n


register(
    DataType(
        "student_invites",
        "College invites to students (roll number, name, email, department, batch, phone)",
        30,
        7,
        90,
        STUDENT_INVITES,
        clean=_clean,
        erase=_erase,
        note="Not joined: deleted this many days after the link expires. Joined: a year after joining.",
    )
)
