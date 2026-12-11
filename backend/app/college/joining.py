"""College joining check (PR C): every student can find and join their college's organization, and the membership
says how it was checked. No new college model: a college is an organization of type "college" and a student's
college is their membership in it (app/orgs/members.py does the join itself, consent step included).

Ways in (app/college/joinrules.py has the rules):
  - the college email: the account's own confirmed email, or another address proved with an emailed code (the
    sign-up code flow, app/auth/service.py) whose domain the college lists              -> verified ("domain")
  - the college code the college got from Nm7 (rotatable)                                -> verified ("code")
  - picked from the list                                                                 -> unverified ("list")
  - a group join code (the existing /join/<code>)                                         -> unverified ("group_code")
  - "My college isn't listed": a request Nm7's admin approves (creates or links the org) -> unverified ("request"),
    or verified when the account's confirmed email is on the college's domain
  - a personal bulk-invite link from the college's student list (app/college/bulk_invite.py) -> verified ("invite"),
    with the list's department and batch as branch and year where the student gave none (read time for earlier
    joins: app/college/invite_proof.py)
Stored on the membership as `college` {method, status, domain (the matched domain only, never the address),
verified_at, branch, year, updated_at}. One college per student: a membership in another college must be left first.

Joining puts the student in the college's join group (organizations.college.join_group_id, set by the admin; a
"Students" group is made the first time when none is set), so the college's consent text, questions, approval and
plan limits apply exactly as with a group code.

Student (/api/me/college):
  GET ""                    my college (or null), the suggestion from my confirmed email, my requests, the lists
  PATCH ""                  {branch, branchOther, year}
  GET /search?q=            active colleges by name or city
  GET /orgs/{org_id}        what joining this college asks (questions, consent text)
  POST /code/check          {code}: the college this code belongs to
  POST /email/code          {email}: an emailed code to prove a college address
  POST /email/verify        {email, code}
  POST /join                {method, orgId, code, consent, resumeId, fields, recruiterOptIn, branch, branchOther, year}
  POST /verify              {method: domain | code, code}: check an existing (unverified) membership
  POST /requests            {name, city, state, website, domain, consent, resumeId}
Admin (/api/admin; Organizations permission, two-step login):
  GET|PUT /orgs/{org_id}/college    {emailDomains, joinGroupId}; POST /orgs/{org_id}/college/code rotates the code
  GET /college-requests?status=     the approval queue
  POST /college-requests/{id}/approve {orgId} (link) or {name, city, state, emailDomains} (create)
  POST /college-requests/{id}/reject  {reason}
Every admin change and every verification goes to the organization's Activity log (app/orgs/router.py ORG_ACTIONS).
"""

import logging
import re
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any, Literal

from fastapi import APIRouter, Query, Request
from pydantic import Field
from pymongo.errors import DuplicateKeyError

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.models import User, new_id
from app.auth.service import INVALID_CODE, check_code, issue_code, may_send_code
from app.auth.sessions import client_ip
from app.college import joinrules as J
from app.college.invite_proof import apply_invites
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import COLLEGE_REQUESTS, DB, MEMBERSHIPS, ORG_GROUPS, ORGANIZATIONS, RESUMES, USERS
from app.core.email import Email, MailerDep, require_email, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import keyed_hash
from app.core.time import IST, now
from app.me.service import ms
from app.orgs.scope import NOT_FOUND, AdminScope
from app.orgs.service import consent_text, group_problem, holds_id_number, new_code

log = logging.getLogger("nm7.college.joining")

me = APIRouter(prefix="/api/me/college", tags=["college joining"])
admin = APIRouter(prefix="/api/admin", tags=["college joining"])

SEARCH_RULES = [(300, timedelta(hours=1))]
CODE_TRY_RULES = [(10, timedelta(minutes=15))]  # wrong college codes per person
REQUEST_RULES = [(3, timedelta(days=1))]  # "add my college" requests per person per day
MAX_PENDING = 3  # open requests per person at a time
PROOF_TTL = timedelta(minutes=30)  # a proved college email, until the join
REQUEST_CONSENT = (
    "When Nm7 adds my college, join me to it and share my resume with my college and Nm7 for printing and placement "
    "support."
)
NOT_COLLEGE = ApiError(404, "not_found", "We couldn’t find that college.")


def _ip(request: Request | None) -> str | None:
    return client_ip(request) if request else None


def _this_year() -> int:
    return now().astimezone(IST).year


def _as(uid: str) -> Any:
    """The members' join (app/orgs/members.py) reads only the user id from its auth."""
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _email_purpose(email: str) -> str:
    """The emailed code is tied to the person and this address; the address itself is not stored with the code."""
    return "college-email:" + keyed_hash("college-email", email.strip().lower())[:24]


def _settings(o: dict[str, Any]) -> dict[str, Any]:
    return o.get("college") or {}


def _brief(o: dict[str, Any]) -> dict[str, Any]:
    st = _settings(o)
    return {
        "id": o["_id"],
        "name": o["name"],
        "city": o.get("city", ""),
        "state": o.get("state", ""),
        "hasDomains": bool(st.get("email_domains")),
    }


async def _college(db, org_id: str | None) -> dict[str, Any]:
    o = org_id and await db[ORGANIZATIONS].find_one({"_id": org_id})
    if not o or o.get("type") != "college" or o.get("status", "active") != "active" or o.get("demo"):
        raise NOT_COLLEGE
    return o


async def _by_domain(db, email: str) -> dict[str, Any] | None:
    cands = J.domain_candidates(email)
    if not cands:
        return None
    q = {"college.email_domains": {"$in": cands}, "type": "college", "status": "active", "demo": {"$ne": True}}
    return await db[ORGANIZATIONS].find_one(q)


async def _join_group(db, o: dict[str, Any], *, create: bool, actor: str | None = None) -> dict[str, Any] | None:
    """The group students join the college through. Made once ("Students") when the admin hasn't picked one; Nm7
    makes it, so the plan's group limit doesn't stop students joining their own college."""
    gid = _settings(o).get("join_group_id")
    g = gid and await db[ORG_GROUPS].find_one({"_id": gid, "org_id": o["_id"]})
    if g or not create:
        return g or None
    t = now()
    for _ in range(3):
        g = {
            "_id": new_id(),
            "org_id": o["_id"],
            "name": "Students",
            "code": await new_code(db, o["name"]),
            "starts_on": None,
            "ends_on": None,
            "member_limit": None,
            "custom_fields": [],
            "settings": {"active": True},
            "created_by": actor,
            "created_at": t,
            "updated_at": t,
        }
        try:
            await db[ORG_GROUPS].insert_one(g)
            break
        except DuplicateKeyError:  # the generated code was just taken: try another
            g = None
    if not g:
        raise ApiError(503, "try_again", "Please try again in a minute.")
    # only the first one sticks when two students join at the same moment
    res = await db[ORGANIZATIONS].update_one(
        {"_id": o["_id"], "college.join_group_id": {"$in": [None, gid]}}, {"$set": {"college.join_group_id": g["_id"]}}
    )
    if not res.modified_count:
        await db[ORG_GROUPS].delete_one({"_id": g["_id"]})
        o = await db[ORGANIZATIONS].find_one({"_id": o["_id"]})
        return await db[ORG_GROUPS].find_one({"_id": _settings(o).get("join_group_id")})
    data = {"orgs": [o["_id"]], "name": g["name"], "code": g["code"], "college_join": True}
    await audit(db, actor, "group_create", target=g["_id"], data=data)
    return g


async def join_info(db, o: dict[str, Any]) -> dict[str, Any]:
    """What joining this college asks: its questions, approval, the recruiter question and the consent words."""
    from app.orgs.service import active_members
    from app.orgs.shapes import recruiters_on

    g = await _join_group(db, o, create=False)
    problem = g and group_problem(g, o, await active_members(db, g["_id"]))
    return {
        "org": _brief(o),
        "group": {
            "name": g["name"] if g else "Students",
            "customFields": (g or {}).get("custom_fields", []),
            "requireApproval": bool((g or {}).get("settings", {}).get("require_approval")),
            "shareWithRecruiters": recruiters_on(g, o),
        },
        "problem": problem[1] if problem else None,
        "consentText": consent_text(o["name"]),
    }


async def _memberships(db, uid: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """The person's active memberships in colleges, with the college: checked ones first, then the newest."""
    ms_ = await apply_invites(db, await db[MEMBERSHIPS].find({"user_id": uid, "left_at": None}).to_list(None))
    orgs = {
        o["_id"]: o
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": [m["org_id"] for m in ms_]}, "type": "college"})
    }
    pairs = [(m, orgs[m["org_id"]]) for m in ms_ if m["org_id"] in orgs]
    pairs.sort(key=lambda p: (bool(p[0].get("college")), p[0].get("joined_at") or now()), reverse=True)
    return pairs


def college_out(m: dict[str, Any], o: dict[str, Any], g: dict[str, Any] | None = None) -> dict[str, Any]:
    c = m.get("college") or {"method": "group_code", "status": J.UNVERIFIED}
    return {
        "membershipId": m["_id"],
        "orgId": o["_id"],
        "orgName": o["name"],
        "city": o.get("city", ""),
        "state": o.get("state", ""),
        "groupName": (g or {}).get("name", ""),
        "method": c.get("method", "group_code"),
        "status": c.get("status", J.UNVERIFIED),
        "domain": c.get("domain", ""),
        "verifiedAt": ms(c.get("verified_at")),
        "branch": c.get("branch", ""),
        "year": c.get("year"),
        "approval": m.get("approval") or "approved",
        "canVerifyByEmail": bool(_settings(o).get("email_domains")),
    }


def request_out(r: dict[str, Any], org_name: str = "") -> dict[str, Any]:
    return {
        "id": r["_id"],
        "name": r["name"],
        "city": r.get("city", ""),
        "state": r.get("state", ""),
        "website": r.get("website", ""),
        "domain": r.get("domain", ""),
        "status": r["status"],
        "reason": r.get("reason", ""),
        "orgId": r.get("org_id"),
        "orgName": org_name,
        "joined": bool(r.get("joined")),
        "createdAt": ms(r["created_at"]),
        "decidedAt": ms(r.get("decided_at")),
    }


async def _proof(db, user: User, o: dict[str, Any]) -> str | None:
    """The college domain this person has proved for this college: the account's own confirmed email, or a college
    address confirmed with a code in the last 30 minutes. None when neither."""
    domains = _settings(o).get("email_domains") or []
    if user.email_verified_at and (d := J.domain_matches(user.email, domains)):
        return d
    u = await db[USERS].find_one({"_id": user.id}, {"college_email_proof": 1})
    p = (u or {}).get("college_email_proof") or {}
    exp = p.get("exp")
    if p.get("org_id") == o["_id"] and exp and _aware(exp) > now() and p.get("domain") in domains:
        return p["domain"]
    return None


def _aware(t: datetime) -> datetime:
    """Mongo hands datetimes back without a zone (they are UTC)."""
    return t if t.tzinfo else t.replace(tzinfo=UTC)


async def _code_ok(db, uid: str, given: str, o: dict[str, Any] | None = None) -> dict[str, Any]:
    """The college whose current code this is (wrong codes count against the person: 10 per 15 minutes)."""
    key = f"college-code:{uid}"
    await rate_limit.check(db, key, CODE_TRY_RULES, "Too many wrong codes. Please wait 15 minutes.")
    code = J.normalize_college_code(given)
    found = None
    if len(code) == J.CODE_LENGTH:
        found = await db[ORGANIZATIONS].find_one(
            {"college.code": code, "type": "college", "status": "active", "demo": {"$ne": True}}
        )
    if not found or not J.college_code_matches(code, _settings(found).get("code")) or (o and found["_id"] != o["_id"]):
        await rate_limit.record(db, key)
        raise ApiError(400, "wrong_college_code", "That college code doesn’t work. Check it with your college.")
    return found


def _profile(branch: str | None, other: str | None, year: int | None) -> dict[str, Any]:
    sets: dict[str, Any] = {}
    if branch is not None:
        try:
            b = J.clean_branch(branch, other or "")
        except ValueError as e:
            raise ApiError(400, "bad_branch", str(e)) from None
        if holds_id_number(b):
            raise ApiError(400, "id_number", "That looks like an ID number. Nm7 never stores those.")
        sets["branch"] = b
    if year is not None:
        if year not in J.year_choices(_this_year()):
            raise ApiError(400, "bad_year", "Please pick your year of passing from the list.")
        sets["year"] = year
    return sets


async def _set_college(db, m: dict[str, Any], method: str, domain: str | None, extra: dict[str, Any]) -> dict:
    old = m.get("college") or {}
    method, status = J.keep_best(old, method)
    t = now()
    c = {**old, **extra, "method": method, "status": status, "updated_at": t}
    if status == J.VERIFIED and old.get("status") != J.VERIFIED:
        c["verified_at"] = t
    if domain and method == "domain":
        c["domain"] = domain
    await db[MEMBERSHIPS].update_one({"_id": m["_id"]}, {"$set": {"college": c, "updated_at": t}})
    return c


# ---------- student ----------
class ProfileIn(CamelModel):
    branch: str | None = Field(None, max_length=60)
    branch_other: str | None = Field(None, max_length=60)
    year: int | None = None


class CodeIn(CamelModel):
    code: str = Field(min_length=1, max_length=20)


class CollegeEmailIn(CamelModel):
    email: str = Field(min_length=5, max_length=200, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")


class CollegeEmailCodeIn(CollegeEmailIn):
    code: str = Field(min_length=4, max_length=10)


class JoinCollegeIn(ProfileIn):
    method: Literal["domain", "code", "list"]
    org_id: str | None = Field(None, max_length=64)
    code: str | None = Field(None, max_length=20)  # the college code (method "code")
    consent: bool = False
    recruiter_opt_in: bool = False
    fields: dict[str, Any] = Field(default_factory=dict)
    resume_id: str = Field(max_length=64)


class VerifyIn(CamelModel):
    method: Literal["domain", "code"]
    code: str | None = Field(None, max_length=20)


class RequestIn(CamelModel):
    name: str = Field(min_length=3, max_length=120)
    city: str = Field(min_length=2, max_length=60)
    state: str = Field(min_length=2, max_length=60)
    website: str = Field("", max_length=200)
    domain: str = Field("", max_length=100)
    consent: bool = False
    resume_id: str = Field(max_length=64)


@me.get("")
async def my_college(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    pairs = await _memberships(db, uid)
    college = None
    if pairs:
        m, o = pairs[0]
        g = await db[ORG_GROUPS].find_one({"_id": m["group_id"]}, {"name": 1})
        college = college_out(m, o, g)
    suggested = None
    if not college and auth.user.email_verified_at:
        o = await _by_domain(db, auth.user.email)
        if o:
            suggested = {**_brief(o), "domain": J.domain_matches(auth.user.email, _settings(o)["email_domains"])}
    reqs = await db[COLLEGE_REQUESTS].find({"user_id": uid}).sort("created_at", -1).limit(10).to_list(None)
    names = {
        o["_id"]: o["name"]
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": [r.get("org_id") for r in reqs]}}, {"name": 1})
    }
    return {
        "college": college,
        "suggested": suggested,
        "requests": [request_out(r, names.get(r.get("org_id"), "")) for r in reqs],
        "branches": list(J.BRANCHES),
        "years": J.year_choices(_this_year()),
    }


@me.patch("")
async def change_profile(body: ProfileIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    pairs = await _memberships(db, auth.user.id)
    if not pairs:
        raise ApiError(404, "no_college", "Join your college first.")
    m, _ = pairs[0]
    sets = _profile(body.branch, body.branch_other, body.year)
    if sets:
        c = m.get("college") or {"method": "group_code", "status": J.UNVERIFIED}
        await db[MEMBERSHIPS].update_one(
            {"_id": m["_id"]}, {"$set": {"college": {**c, **sets, "updated_at": now()}, "updated_at": now()}}
        )
    return await my_college(auth, db)


@me.get("/search")
async def search(auth: CustomerAuth, db: DB, q: str = Query("", max_length=80)) -> list[dict[str, Any]]:
    key = f"college-search:{auth.user.id}"
    await rate_limit.check(db, key, SEARCH_RULES)
    words = " ".join(q.split())
    if len(words) < 2:
        return []
    await rate_limit.record(db, key)
    rx = {"$regex": re.escape(words), "$options": "i"}
    query = {"type": "college", "status": "active", "demo": {"$ne": True}, "$or": [{"name": rx}, {"city": rx}]}
    rows = await db[ORGANIZATIONS].find(query).sort("name", 1).limit(20).to_list(None)
    return [_brief(o) for o in rows]


@me.get("/orgs/{org_id}")
async def college_info(org_id: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await join_info(db, await _college(db, org_id))


@me.post("/code/check")
async def check_college_code(body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await join_info(db, await _code_ok(db, auth.user.id, body.code))


@me.post("/email/code")
async def college_email_code(
    body: CollegeEmailIn, request: Request, auth: CustomerAuth, db: DB, mailer: MailerDep
) -> dict[str, Any]:
    email = body.email.strip().lower()
    d = J.normalize_domain(email)
    if d in J.PUBLIC_DOMAINS or J.domain_problem(d):
        raise ApiError(400, "not_college_email", "Use the email your college gave you, not Gmail, Yahoo or Outlook.")
    o = await _by_domain(db, email)
    if not o:
        raise ApiError(
            404,
            "no_college_for_domain",
            "No college on Nm7 uses this email domain yet. Pick your college from the list, or ask us to add it.",
        )
    require_email(mailer)
    ip = _ip(request)
    await may_send_code(db, email, ip)
    code = await issue_code(db, auth.user, _email_purpose(email), ip)
    text = (
        f"Your Nm7 code: {code}\n\nIt confirms {email} as your college email for {o['name']} and works for 10 "
        "minutes. If you didn't ask for it, ignore this email.\n\nNm7 · nm7.si"
    )
    html = (
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5;color:#111">'
        f'<p>Your Nm7 code:</p><p style="font-size:26px;font-weight:700;letter-spacing:4px">{code}</p>'
        f"<p>It confirms your college email for {o['name']} and works for 10 minutes.</p></div>"
    )
    await send_safely(mailer, Email(email, auth.user.name, f"Your Nm7 code: {code}", text, html))
    return {"sent": True, "org": _brief(o)}


@me.post("/email/verify")
async def college_email_verify(body: CollegeEmailCodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    email = body.email.strip().lower()
    if not await check_code(db, auth.user, _email_purpose(email), body.code):
        raise INVALID_CODE
    o = await _by_domain(db, email)
    if not o:
        raise ApiError(404, "no_college_for_domain", "No college on Nm7 uses this email domain any more.")
    domain = J.domain_matches(email, _settings(o).get("email_domains") or [])
    # only the domain is kept (never the college address), until the join or for 30 minutes
    proof = {"org_id": o["_id"], "domain": domain, "exp": now() + PROOF_TTL}
    await db[USERS].update_one({"_id": auth.user.id}, {"$set": {"college_email_proof": proof}})
    return {**await join_info(db, o), "domain": domain}


@me.post("/join", status_code=201)
async def join_college(body: JoinCollegeIn, request: Request, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.orgs.members import _join
    from app.orgs.shapes import JoinIn

    uid = auth.user.id
    domain = None
    if body.method == "code":
        o = await _code_ok(db, uid, body.code or "", await _college(db, body.org_id) if body.org_id else None)
    else:
        o = await _college(db, body.org_id)
        if body.method == "domain":
            domain = await _proof(db, auth.user, o)
            if not domain:
                raise ApiError(400, "email_not_proved", "Please confirm your college email first.")
    profile = _profile(body.branch, body.branch_other, body.year)
    pairs = await _memberships(db, uid)
    other = next((o2 for m2, o2 in pairs if o2["_id"] != o["_id"] and m2.get("college")), None)
    if other:
        msg = f"You’re a member of {other['name']}. Leave it in My groups before joining another college."
        raise ApiError(409, "other_college", msg)
    same = next((m2 for m2, o2 in pairs if o2["_id"] == o["_id"]), None)
    via = {"college": body.method, "verified": J.status_for(body.method) == J.VERIFIED}
    if same:  # already in this college through one of its groups: the check is added to that membership
        if not body.consent and not (same.get("consent") or {}).get("given"):
            msg = "Please tick the box to agree to share your resume with this college."
            raise ApiError(400, "consent_required", msg)
        c = await _set_college(db, same, body.method, domain, profile)
        data = {"orgs": [o["_id"]], "method": c["method"], "status": c["status"]}
        await audit(db, uid, "college_verify", target=same["_id"], data=data, ip=_ip(request))
    else:
        g = await _join_group(db, o, create=True)
        jb = JoinIn(
            code=g["code"],
            consent=body.consent,
            recruiter_opt_in=body.recruiter_opt_in,
            fields=body.fields,
            resume_id=body.resume_id,
        )
        row = await _join(jb, request, auth, db, via=via)
        m = await db[MEMBERSHIPS].find_one({"_id": row["id"]})
        await _set_college(db, m, body.method, domain, profile)
    if domain:
        await db[USERS].update_one({"_id": uid}, {"$unset": {"college_email_proof": ""}})
    return await my_college(auth, db)


@me.post("/verify")
async def verify_membership(body: VerifyIn, request: Request, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """Check a membership that is still unverified (picked from the list, a group code, a request)."""
    uid = auth.user.id
    pairs = await _memberships(db, uid)
    if not pairs:
        raise ApiError(404, "no_college", "Join your college first.")
    m, o = pairs[0]
    domain = None
    if body.method == "code":
        await _code_ok(db, uid, body.code or "", o)
    else:
        domain = await _proof(db, auth.user, o)
        if not domain:
            raise ApiError(400, "email_not_proved", "Please confirm your college email first.")
        await db[USERS].update_one({"_id": uid}, {"$unset": {"college_email_proof": ""}})
    c = await _set_college(db, m, body.method, domain, {})
    data = {"orgs": [o["_id"]], "method": c["method"], "status": c["status"]}
    await audit(db, uid, "college_verify", target=m["_id"], data=data, ip=_ip(request))
    return await my_college(auth, db)


@me.post("/requests", status_code=201)
async def request_college(body: RequestIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    key = f"college-request:{uid}"
    await rate_limit.check(db, key, REQUEST_RULES, "You can ask for 3 colleges a day. Please try again tomorrow.")
    if not body.consent:
        raise ApiError(400, "consent_required", "Please tick the box so we can join you once your college is added.")
    if not await db[RESUMES].find_one({"user_id": uid, "key": body.resume_id}):
        raise ApiError(404, "resume_not_found", "Please choose one of your resumes to share.")
    name = " ".join(body.name.split())
    city, state = " ".join(body.city.split()), " ".join(body.state.split())
    for v in (name, city, state, body.website, body.domain):
        if holds_id_number(v):
            raise ApiError(400, "id_number", "That looks like an ID number. Nm7 never stores those.")
    website = body.website.strip()
    if website and not re.match(r"^(https?://)?[a-z0-9.-]+\.[a-z]{2,}(/\S*)?$", website, re.I):
        raise ApiError(400, "bad_website", "Write the website like www.college.ac.in, or leave it empty.")
    domain = ""
    if body.domain.strip():
        if problem := J.domain_problem(body.domain):
            raise ApiError(400, "bad_domain", problem)
        domain = J.normalize_domain(body.domain)
    if await db[COLLEGE_REQUESTS].count_documents({"user_id": uid, "status": "pending"}) >= MAX_PENDING:
        raise ApiError(429, "too_many_pending", "You already have 3 requests waiting. We’ll answer them soon.")
    if await db[COLLEGE_REQUESTS].find_one(
        {"user_id": uid, "status": "pending", "name": {"$regex": f"^{re.escape(name)}$", "$options": "i"}}
    ):
        raise ApiError(409, "already_requested", "You’ve already asked for this college. We’ll answer soon.")
    await rate_limit.record(db, key)
    t = now()
    r = {
        "_id": new_id(),
        "user_id": uid,
        "name": name,
        "city": city,
        "state": state,
        "website": website,
        "domain": domain,
        "consent": {"given": True, "text": REQUEST_CONSENT, "at": t},
        "resume_id": body.resume_id,
        "status": "pending",
        "created_at": t,
        "updated_at": t,
    }
    await db[COLLEGE_REQUESTS].insert_one(r)
    log.info("college request %s", r["_id"])
    return request_out(r)


# ---------- admin ----------
class CollegeSettingsIn(CamelModel):
    email_domains: list[str] = Field(default_factory=list, max_length=20)
    join_group_id: str | None = Field(None, max_length=64)


class ApproveIn(CamelModel):
    org_id: str | None = Field(None, max_length=64)  # link to this college; else a new one is made
    name: str | None = Field(None, min_length=3, max_length=120)
    city: str | None = Field(None, max_length=60)
    state: str | None = Field(None, max_length=60)
    email_domains: list[str] = Field(default_factory=list, max_length=20)


class RejectIn(CamelModel):
    reason: str = Field(min_length=3, max_length=300)


async def _admin_college(db, org_id: str) -> dict[str, Any]:
    o = await db[ORGANIZATIONS].find_one({"_id": org_id})
    if not o:
        raise NOT_FOUND
    if o.get("type") != "college":
        raise ApiError(400, "not_college", "College joining is for organizations of type College.")
    return o


def settings_out(o: dict[str, Any]) -> dict[str, Any]:
    st = _settings(o)
    return {
        "emailDomains": st.get("email_domains", []),
        "code": st.get("code", ""),
        "codeRotatedAt": ms(st.get("code_rotated_at")),
        "joinGroupId": st.get("join_group_id"),
    }


async def _domains_free(db, domains: list[str], but: str | None) -> list[str]:
    try:
        domains = J.clean_domains(domains)
    except ValueError as e:
        raise ApiError(400, "bad_domain", str(e)) from None
    if domains:
        other = await db[ORGANIZATIONS].find_one({"college.email_domains": {"$in": domains}, "_id": {"$ne": but}})
        if other:
            used = sorted(set(domains) & set(_settings(other).get("email_domains", [])))
            raise ApiError(409, "domain_taken", f"{', '.join(used)} is already listed for {other['name']}.")
    return domains


@admin.get("/orgs/{org_id}/college")
async def college_settings(org_id: str, db: DB, _: AdminScope) -> dict[str, Any]:
    return settings_out(await _admin_college(db, org_id))


@admin.put("/orgs/{org_id}/college")
async def put_settings(org_id: str, body: CollegeSettingsIn, request: Request, db: DB, scope: AdminScope) -> dict:
    o = await _admin_college(db, org_id)
    domains = await _domains_free(db, body.email_domains, org_id)
    sets: dict[str, Any] = {"college.email_domains": domains, "updated_at": now()}
    old = _settings(o)
    if body.join_group_id and body.join_group_id != old.get("join_group_id"):
        if not await db[ORG_GROUPS].find_one({"_id": body.join_group_id, "org_id": org_id}):
            raise NOT_FOUND
        sets["college.join_group_id"] = body.join_group_id
    await db[ORGANIZATIONS].update_one({"_id": org_id}, {"$set": sets})
    if domains != old.get("email_domains", []):
        data = scope.audit_data([org_id], domains={"from": old.get("email_domains", []), "to": domains})
        await audit(db, scope.actor_id, "college_domains", target=org_id, data=data, ip=_ip(request))
    if "college.join_group_id" in sets:
        data = scope.audit_data([org_id], group=body.join_group_id)
        await audit(db, scope.actor_id, "college_join_group", target=org_id, data=data, ip=_ip(request))
    return settings_out(await db[ORGANIZATIONS].find_one({"_id": org_id}))


@admin.post("/orgs/{org_id}/college/code")
async def rotate_code(org_id: str, request: Request, db: DB, scope: AdminScope) -> dict[str, Any]:
    """A new college code; the old one stops working at once. The code itself is not written to the log."""
    o = await _admin_college(db, org_id)
    old = _settings(o).get("code")
    for _ in range(5):
        code = J.rotate_code(old)
        if not await db[ORGANIZATIONS].find_one({"college.code": code}):
            break
    else:
        raise ApiError(503, "try_again", "Please try again.")
    t = now()
    await db[ORGANIZATIONS].update_one(
        {"_id": org_id}, {"$set": {"college.code": code, "college.code_rotated_at": t, "updated_at": t}}
    )
    data = scope.audit_data([org_id], first=not old)
    await audit(db, scope.actor_id, "college_code_rotate", target=org_id, data=data, ip=_ip(request))
    return settings_out(await db[ORGANIZATIONS].find_one({"_id": org_id}))


@admin.get("/college-requests")
async def list_requests(
    db: DB, _: AdminScope, status: Literal["pending", "approved", "rejected"] = "pending"
) -> list[dict[str, Any]]:
    order = 1 if status == "pending" else -1
    rows = await db[COLLEGE_REQUESTS].find({"status": status}).sort("created_at", order).limit(200).to_list(None)
    users = {
        u["_id"]: u
        async for u in db[USERS].find({"_id": {"$in": list({r["user_id"] for r in rows})}}, {"name": 1, "email": 1})
    }
    names = {
        o["_id"]: o["name"]
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": [r.get("org_id") for r in rows]}}, {"name": 1})
    }
    out = []
    for r in rows:
        u = users.get(r["user_id"]) or {}
        # possible matches already on Nm7 (same first word in the name), so the admin can link instead of duplicate
        first = (r["name"].split() or [""])[0]
        like = []
        if len(first) >= 3:
            q = {"type": "college", "name": {"$regex": re.escape(first), "$options": "i"}, "demo": {"$ne": True}}
            like = [_brief(o) async for o in db[ORGANIZATIONS].find(q).limit(5)]
        out.append(
            {
                **request_out(r, names.get(r.get("org_id"), "")),
                "student": {"name": u.get("name", ""), "email": u.get("email", "")},
                "similar": like,
            }
        )
    return out


async def _pending(db, rid: str) -> dict[str, Any]:
    r = await db[COLLEGE_REQUESTS].find_one({"_id": rid})
    if not r:
        raise NOT_FOUND
    if r["status"] != "pending":
        raise ApiError(409, "already_decided", "This request was already answered.")
    return r


async def _tell(mailer, user: dict[str, Any] | None, subject: str, lines: list[str]) -> None:
    if not user or not user.get("email"):
        return
    link = f"{get_settings().site_url}/me/groups"
    text = "\n\n".join([f"Hi {user.get('name') or 'there'},", *lines, f"My groups: {link}", "Nm7 · nm7.si"])
    body = "".join(f"<p>{x}</p>" for x in lines)
    html = (
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5;color:#111">'
        f'<p>Hi {user.get("name") or "there"},</p>{body}<p><a href="{link}">Open My groups</a></p></div>'
    )
    await send_safely(mailer, Email(user["email"], user.get("name", ""), subject, text, html))


@admin.post("/college-requests/{rid}/approve")
async def approve(rid: str, body: ApproveIn, request: Request, db: DB, scope: AdminScope, mailer: MailerDep) -> dict:
    from app.orgs.members import _join
    from app.orgs.shapes import JoinIn

    r = await _pending(db, rid)
    ip = _ip(request)
    if body.org_id:
        o = await _admin_college(db, body.org_id)
        if o.get("status") != "active":
            raise ApiError(400, "archived", "This college is archived. Open it again first, or create a new one.")
        made = False
    else:
        domains = await _domains_free(db, body.email_domains or ([r["domain"]] if r.get("domain") else []), None)
        t = now()
        o = {
            "_id": new_id(),
            "name": " ".join((body.name or r["name"]).split()),
            "type": "college",
            "city": (body.city if body.city is not None else r.get("city", ""))[:60],
            "state": (body.state if body.state is not None else r.get("state", ""))[:60],
            "logo_url": "",
            "status": "active",
            "roles": [],
            "college": {"email_domains": domains},
            "created_by": scope.actor_id,
            "created_at": t,
            "updated_at": t,
        }
        await db[ORGANIZATIONS].insert_one(o)
        await audit(db, scope.actor_id, "org_create", target=o["_id"],
                    data=scope.audit_data([o["_id"]], name=o["name"], request=rid), ip=ip)  # fmt: skip
        made = True
    uid = r["user_id"]
    u = await db[USERS].find_one({"_id": uid})
    domain = None
    if u and u.get("email_verified_at"):
        domain = J.domain_matches(u.get("email", ""), _settings(o).get("email_domains") or [])
    method = "domain" if domain else "request"
    joined, problem = False, ""
    pairs = await _memberships(db, uid) if u else []
    other = next((o2 for m2, o2 in pairs if o2["_id"] != o["_id"] and m2.get("college")), None)
    same = next((m2 for m2, o2 in pairs if o2["_id"] == o["_id"]), None)
    if not u:
        problem = "account gone"
    elif other:
        problem = f"already a member of {other['name']}"
    elif same:
        await _set_college(db, same, method, domain, {})
        joined = True
    elif (r.get("consent") or {}).get("given"):
        try:
            g = await _join_group(db, o, create=True, actor=scope.actor_id)
            jb = JoinIn(code=g["code"], consent=True, fields={}, resume_id=r.get("resume_id") or "")
            via = {"college": method, "verified": method == "domain", "request": rid}
            row = await _join(jb, None, _as(uid), db, via=via, consent_words=r["consent"]["text"])
            await _set_college(db, await db[MEMBERSHIPS].find_one({"_id": row["id"]}), method, domain, {})
            joined = True
        except ApiError as e:  # e.g. the shared resume was deleted, or the college asks questions first
            problem = e.message
    t = now()
    await db[COLLEGE_REQUESTS].update_one(
        {"_id": rid},
        {"$set": {"status": "approved", "org_id": o["_id"], "joined": joined, "created_org": made,
                  "decided_by": scope.actor_id, "decided_at": t, "updated_at": t}},
    )  # fmt: skip
    data = scope.audit_data([o["_id"]], request=rid, created=made, joined=joined)
    await audit(db, scope.actor_id, "college_request_approve", target=rid, data=data, ip=ip)
    if joined:
        status = "verified" if method == "domain" else "not verified yet"
        lines = [
            f"Good news: {o['name']} is now on Nm7, and you’ve joined it (status: {status}).",
            "Add your branch and year in My groups. To get verified, confirm your college email or enter the "
            "college code your college gives you.",
        ]
    else:
        lines = [f"Good news: {o['name']} is now on Nm7. Open My groups to finish joining it."]
    await _tell(mailer, u, f"{o['name']} is on Nm7", lines)
    out = await db[COLLEGE_REQUESTS].find_one({"_id": rid})
    return {**request_out(out, o["name"]), "problem": problem}


@admin.post("/college-requests/{rid}/reject")
async def reject(rid: str, body: RejectIn, request: Request, db: DB, scope: AdminScope, mailer: MailerDep) -> dict:
    r = await _pending(db, rid)
    t = now()
    reason = " ".join(body.reason.split())
    await db[COLLEGE_REQUESTS].update_one(
        {"_id": rid},
        {"$set": {"status": "rejected", "reason": reason, "decided_by": scope.actor_id, "decided_at": t,
                  "updated_at": t}},
    )  # fmt: skip
    await audit(db, scope.actor_id, "college_request_reject", target=rid, data=scope.audit_data([], request=rid),
                ip=_ip(request))  # fmt: skip
    u = await db[USERS].find_one({"_id": r["user_id"]}, {"name": 1, "email": 1})
    await _tell(mailer, u, "About the college you asked us to add",
                [f"We couldn’t add “{r['name']}” to Nm7.", f"Why: {reason}",
                 "You can pick your college from the list, or send a new request with more details."])  # fmt: skip
    return request_out(await db[COLLEGE_REQUESTS].find_one({"_id": rid}))
