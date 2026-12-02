"""College default: Auto Apply 2.0 and skill checks for a college's students (Drive and Campus plans).

A student who is an active member of a college (organization type "college") on the Drive or Campus plan gets, on
their dashboard:
  - Auto Apply 2.0 set up in "Approve each" mode (rules mode `approve`: nothing is sent until they approve it in the
    morning list). Sending is NOT turned on for them: until they give the Auto Apply consent themselves, the card
    shows one button, "Turn on Auto Apply (you approve each)", with the consent words next to it. Tapping it is their
    own opt-in (the same consent, gate and audit as Auto Apply's own page, app/autoapply/v2.give_consent).
  - a skill-check prompt (the existing skill checks; V2 when the vetting switch lets this person see it).
Everything respects the Auto Apply 2.0 launch switch (app/autoapply/access.for_user): while it is OFF only admins,
demo accounts and the listed testers see the card; everyone else sees nothing new.

The college's coordinators see progress per batch (group) and per student in the college dashboard — counts and
yes / no only: profile setup done, Auto Apply consented, kits ready, applications sent, skill checks passed. Never a
student's answers, cover notes, tailored resumes or test answers. Only active members who joined with consent are
counted (members who left, never consented or were rejected are not), as everywhere else in the college view.

The college's Owner (or an Nm7 admin) can turn the default off for their college. Students who already turned Auto
Apply on keep their own choice (it is their consent, not the college's); only the prompt and the set-up stop.

Student (signed in):
  GET  /api/me/college-auto-apply                 {show: false} or the card: college, set up, consented, gate, skills
  POST /api/me/college-auto-apply/turn-on {agree, roles?}   the student's own one-tap opt-in ("Approve each")
Staff (/api/org/{org_id}/auto-apply):
  GET  ""?group=                                  {available, on, canChange, launched, batches, students}
  PUT  "" {on}                                    the college's default on / off (Owner or admin)
"""

from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import Field, field_validator

from app.auth.deps import CustomerAuth
from app.autoapply import access, rules
from app.autoapply import v2 as aa_v2
from app.autoapply.settings import gate
from app.billing.subscription import in_effect
from app.college.common import log, members_of, scoped_groups
from app.core.db import AUTO_ITEMS, DB, MEMBERSHIPS, ORGANIZATIONS, SKILL_ATTEMPTS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.hire.vetting import access as vetting_access
from app.hire.vetting.engine import PASS_MCQ
from app.orgs.scope import NOT_FOUND, OrgScope
from app.site import get_site

me = APIRouter(prefix="/api/me/college-auto-apply", tags=["college auto apply"])
staff = APIRouter(prefix="/api/org/{org_id}/auto-apply", tags=["college auto apply"])

PLANS = ("drive", "campus")  # the plans that include the college default
KIT_STATES = ("ready",)  # one-tap kits waiting for the student (app/autoapply/onetap.py)
SENT_STATES = ("applied", "sent", "opened")  # sent to the company (any channel), as the tracker counts them


# ---------- who gets it ----------
def plan_ok(o: dict[str, Any] | None) -> bool:
    """A college on a paid Drive or Campus plan today (grace included, like every other plan feature)."""
    return bool(o) and o.get("type") == "college" and in_effect(o).get("plan_id") in PLANS


def default_on(o: dict[str, Any] | None) -> bool:
    return plan_ok(o) and not o.get("auto_apply_default_off")


async def college_for(db, uid: str) -> dict[str, Any] | None:
    """The first college this student is an active, consented, approved member of that has the default on."""
    q = {"user_id": uid, "left_at": None, "consent.given": True, "approval": {"$nin": ["pending", "rejected"]}}
    org_ids = await db[MEMBERSHIPS].distinct("org_id", q)
    if not org_ids:
        return None
    async for o in (
        db[ORGANIZATIONS]
        .find(
            {"_id": {"$in": org_ids}, "type": "college", "status": {"$ne": "archived"}},
            {"name": 1, "type": 1, "subscription": 1, "auto_apply_default_off": 1},
        )
        .sort("_id", 1)
    ):
        if default_on(o):
            return o
    return None


async def passed_skills(db, uids: list[str]) -> dict[str, int]:
    """Skill checks passed per student: distinct skills with a finished official check at the pass mark (V2)."""
    if not uids:
        return {}
    rows = await db[SKILL_ATTEMPTS].aggregate(
        [
            {
                "$match": {
                    "user_id": {"$in": uids},
                    "submitted_at": {"$ne": None},
                    "late": {"$ne": True},
                    "score": {"$gte": PASS_MCQ},
                }
            },  # fmt: skip
            {"$group": {"_id": {"u": "$user_id", "s": "$skill"}}},
            {"$group": {"_id": "$_id.u", "n": {"$sum": 1}}},
        ]
    )
    return {r["_id"]: r["n"] async for r in rows}


async def item_counts(db, uids: list[str], states: tuple[str, ...]) -> dict[str, int]:
    if not uids:
        return {}
    rows = await db[AUTO_ITEMS].aggregate(
        [
            {"$match": {"user_id": {"$in": uids}, "state": {"$in": list(states)}}},
            {"$group": {"_id": "$user_id", "n": {"$sum": 1}}},
        ]
    )
    return {r["_id"]: r["n"] async for r in rows}


def profile_done(u: dict[str, Any]) -> bool:
    """Profile setup finished (the setup checklist stored when it first became complete, for any role)."""
    return any(isinstance(v, dict) and v.get("check_done_at") for v in (u.get("setup") or {}).values())


# ---------- the student ----------
class TurnOnIn(CamelModel):
    agree: bool
    roles: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("roles")
    @classmethod
    def _roles(cls, v: list[str]) -> list[str]:
        return rules.RulesIn(roles=v).roles


async def _card(db, uid: str) -> dict[str, Any]:
    site = await get_site(db)
    if not await access.for_user(db, uid, site):
        return {"show": False}
    o = await college_for(db, uid)
    if not o:
        return {"show": False}
    u = await db[USERS].find_one({"_id": uid}, {"auto_apply": 1}) or {}
    a = u.get("auto_apply") or {}
    if not a.get("mode") and not a.get("v2_consent_at"):
        # set up by default: "Approve each" (sending stays off until the student consents themselves)
        await db[USERS].update_one(
            {"_id": uid, "auto_apply.mode": {"$exists": False}},
            {
                "$set": {
                    "auto_apply.mode": rules.DEFAULT_MODE,
                    "auto_apply.college_setup_at": now(),
                    "auto_apply.college_org_id": o["_id"],
                }
            },  # fmt: skip
        )
        a = {**a, "mode": rules.DEFAULT_MODE}
    g = await gate(db, uid, site)
    return {
        "show": True,
        "college": o["name"],
        "mode": rules.mode_of(a),
        "consented": bool(a.get("v2_consent_at")),
        "on": bool(a.get("v2_consent_at") and a.get("on")),
        "roles": a.get("roles") or [],
        "consentText": aa_v2.CONSENT_TEXT,
        "gate": {"ok": g["ok"], "score": g["score"], "need": g["need"]},
        "skills": {
            "v2": await vetting_access.for_user(db, uid),
            "passed": (await passed_skills(db, [uid])).get(uid, 0),
        },
    }


@me.get("")
async def card(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await _card(db, auth.user.id)


@me.post("/turn-on")
async def turn_on(body: TurnOnIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """The student's own tap. Saves the roles they typed (if none were saved), keeps "Approve each" unless they chose
    another mode on Auto Apply's page, then gives the same consent as Auto Apply's own page."""
    uid = auth.user.id
    site = await get_site(db)
    if not await access.for_user(db, uid, site):
        raise ApiError(404, "not_found", "Not found.")
    o = await college_for(db, uid)
    if not o:
        raise ApiError(404, "not_found", "Not found.")
    if not body.agree:
        raise ApiError(400, "consent", "Tap the button yourself so Nm7 may apply for you.")
    a = (await db[USERS].find_one({"_id": uid}, {"auto_apply": 1}) or {}).get("auto_apply") or {}
    sets: dict[str, Any] = {}
    if not a.get("roles"):
        if not body.roles:
            raise ApiError(400, "roles", "Add at least one role, like “Data analyst” or “Java developer”.")
        sets["auto_apply.roles"] = body.roles
    if not a.get("mode"):
        sets["auto_apply.mode"] = rules.DEFAULT_MODE
    if sets:
        await db[USERS].update_one({"_id": uid}, {"$set": {**sets, "auto_apply.updated_at": now()}})
    await aa_v2.give_consent(db, uid, site, {"via": "college_default", "org": o["_id"]})
    return await _card(db, uid)


# ---------- the college ----------
class DefaultIn(CamelModel):
    on: bool


def _tally(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "students": len(rows),
        "profileDone": sum(1 for r in rows if r["profileDone"]),
        "consented": sum(1 for r in rows if r["consented"]),
        "kitsReady": sum(r["kitsReady"] for r in rows),
        "sent": sum(r["sent"] for r in rows),
        "skillPassed": sum(1 for r in rows if r["skillPassed"]),
    }


@staff.get("")
async def progress(db: DB, scope: OrgScope, group: str | None = Query(None, max_length=64)) -> dict[str, Any]:
    o = await db[ORGANIZATIONS].find_one({"_id": scope.org_id})
    if not o:
        raise NOT_FOUND
    can_change = scope.role in ("owner", "admin")
    if not plan_ok(o):
        return {"available": False, "canChange": can_change}
    groups = await scoped_groups(db, scope, [group] if group else None)
    mems = [r for r in await members_of(db, groups) if (r["_m"].get("approval") or "approved") != "rejected"]
    uids = list({r["user_id"] for r in mems})
    proj = {"setup": 1, "auto_apply.v2_consent_at": 1}  # only these: nothing else of the account is read
    users = {u["_id"]: u async for u in db[USERS].find({"_id": {"$in": uids}}, proj)}
    kits, sent, skills = (
        await item_counts(db, uids, KIT_STATES),
        await item_counts(db, uids, SENT_STATES),
        await passed_skills(db, uids),
    )
    students = []
    for r in mems:
        u = users.get(r["user_id"]) or {}
        students.append(
            {
                "id": r["id"],
                "name": r["name"],
                "roll": r["roll"],
                "group": r["group"],
                "groupId": r["group_id"],
                "profileDone": profile_done(u),
                "consented": bool((u.get("auto_apply") or {}).get("v2_consent_at")),
                "kitsReady": kits.get(r["user_id"], 0),
                "sent": sent.get(r["user_id"], 0),
                "skillPassed": skills.get(r["user_id"], 0),
            }
        )
    batches = [
        {"id": g["_id"], "name": g["name"], **_tally([s for s in students if s["groupId"] == g["_id"]])}
        for g in sorted(groups, key=lambda g: g["name"].lower())
    ]
    return {
        "available": True,
        "on": default_on(o),
        "canChange": can_change,
        "launched": await access.is_public(db),
        "totals": _tally(students),
        "batches": batches,
        "students": students,
    }


@staff.put("")
async def set_default(body: DefaultIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    scope.require("team")  # the college's Owner (or an Nm7 admin): coordinators can't change it
    o = await db[ORGANIZATIONS].find_one({"_id": scope.org_id}, {"type": 1, "subscription": 1})
    if not plan_ok(o):
        raise NOT_FOUND
    await db[ORGANIZATIONS].update_one({"_id": scope.org_id}, {"$set": {"auto_apply_default_off": not body.on}})
    await log(db, scope, request, "org_auto_apply_default", target=scope.org_id, on=body.on)
    return {"on": body.on}
