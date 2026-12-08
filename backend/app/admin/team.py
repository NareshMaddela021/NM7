"""Admin → Team and access (PR U2). Only Owners add people, change roles, switch people off or remove them.

  GET    /api/admin/team                    the team: role, two-step status, access until, last sign-in, added by
  POST   /api/admin/team/invite             "Make team member" from a user page: role (+ Custom ticks), optional
                                            "access until" date and the Owner's own authenticator code -> an emailed,
                                            single-use invite valid for 48 hours
  PATCH  /api/admin/team/{id}               change role / access until (the Owner's code; signs that admin out)
  POST   /api/admin/team/{id}/switch        switch off / back on (switching off signs them out)
  DELETE /api/admin/team/{id}               remove from the team (the sign-in is kept for the audit log, never usable)

The admin sign-in made from an invite is its own account, linked to the person's customer account by id
(User.linked_user_id). Its password and authenticator are set by the person on the invite page
(app/auth/admin_invite.py); nobody hands a password over. Rules, all on the server: at least one active Owner at all
times; access ends on the "access until" date (checked on every request in app/auth/sessions.py, and the automation
pass switches off whoever is past it); every change goes to the audit log; the owner address in the settings
(OWNER_NOTIFY_EMAIL, else SUPPORT_INBOX) is emailed whenever someone is added or a role changes.
"""

import html
import logging
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.admin.deps import AdminAuth
from app.admin.roles import ROLE_LABELS, clean_sections
from app.admin.team_rules import (
    INVITE_TTL,
    OWNER_CODE_RULES,
    access_until_from_date,
    invite_hash,
    last_owner_blocks,
    member_status,
    role_issue,
    until_date,
)
from app.audit import audit
from app.auth.admin_service import claim_totp
from app.auth.deps import Auth
from app.auth.models import User, new_id
from app.auth.sessions import client_ip, revoke_all
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import ADMIN_INVITES, DB, LOCKS, RECOVERY_CODES, SESSIONS, TRUSTED_DEVICES, USERS, transaction
from app.core.email import Email, Mailer, MailerDep, require_email, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import new_token
from app.core.time import IST, now
from app.me.service import ms

log = logging.getLogger("nm7.team")
router = APIRouter(prefix="/api/admin/team", tags=["admin"])

# the same keys as roles.py ROLES (tests/test_admin_team_rules.py checks it)
RoleKey = Literal[
    "owner", "ops", "finance", "support", "quality", "jobs_companies", "colleges", "content", "practice", "custom"
]

OWNERS_ONLY = ApiError(403, "owners_only", "Only an Owner can do this.")
BAD_OWNER_CODE = ApiError(
    400, "owner_code", "That code is wrong. Enter the 6-digit code from your own authenticator app."
)
NOT_MEMBER = ApiError(404, "not_found", "No such team member.")
LAST_OWNER = ApiError(400, "last_owner", "Keep at least one active Owner.")
NOT_YOURSELF = ApiError(400, "not_yourself", "You can’t switch yourself off or remove yourself.")

# An admin who can sign in now. Owners never have an end date (team_rules.role_issue), so it isn't checked here.
ACTIVE = {"role": "admin", "disabled_at": None, "admin_removed_at": None, "password_hash": {"$nin": ["", None]}}
MEMBERS = {"role": "admin", "admin_removed_at": None}


def _ip(request: Request) -> str | None:
    return client_ip(request)


def _owner_only(auth: Auth) -> None:
    """Belt and braces: the "team" section is the Owner's alone (Custom can't tick it), and this checks the role."""
    if auth.user.admin_role != "owner":
        raise OWNERS_ONLY


async def _owner_code(db: AsyncDatabase, auth: Auth, code: str, ip: str | None) -> None:
    """The Owner's own authenticator code (each code works once; 5 wrong tries per 15 minutes)."""
    key = f"team-owner-code:{auth.user.id}"
    await rate_limit.check(db, key, OWNER_CODE_RULES)
    if not await claim_totp(db, auth.user, code.strip().replace(" ", "")):
        await rate_limit.record(db, key)
        await audit(db, auth.user.id, "team.owner_code_failed", ip=ip)
        raise BAD_OWNER_CODE


async def active_owner_ids(db: AsyncDatabase, session=None) -> set[str]:
    cur = db[USERS].find({**ACTIVE, "admin_role": "owner"}, {"_id": 1}, session=session)
    return {u["_id"] async for u in cur}


def _validated(role: str, sections: list[str], access_until: str | None) -> tuple[list[str], Any]:
    try:
        until = access_until_from_date(access_until, now().astimezone(IST).date())
    except ValueError as e:
        msg = str(e) if str(e).startswith("Pick") else "Enter the date as YYYY-MM-DD."
        raise ApiError(400, "access_until", msg) from None
    if issue := role_issue(role, sections, until):
        raise ApiError(400, "invalid_role", issue)
    return (clean_sections(sections) if role == "custom" else []), until


def _role_text(role: str, sections: list[str]) -> str:
    label = ROLE_LABELS.get(role, role)
    return f"{label} ({', '.join(sections)})" if role == "custom" and sections else label


# ---------- emails ----------


def notify_address() -> str:
    s = get_settings()
    return s.owner_notify_email or s.support_inbox


async def _notify_owner(mailer: Mailer, subject: str, lines: list[str]) -> None:
    text = "\n".join(lines) + "\n\nAdmin > Team and access shows the team. Every change is in the audit log."
    body = "".join(f"<p>{html.escape(x)}</p>" for x in lines)
    await send_safely(mailer, Email(notify_address(), "Nm7 owner", subject, text, body))


async def _send_invite(mailer: Mailer, member: User, token: str, by: User, role_text: str) -> bool:
    link = f"{get_settings().site_url}/admin/invite#t={token}"  # after #: never sent to a server or kept in its logs
    hours = int(INVITE_TTL.total_seconds() // 3600)
    text = (
        f"Hi {member.name},\n\n{by.name} added you to the Nm7 team as {role_text}.\n\n"
        f"Open this link within {hours} hours, signed in to your own Nm7 account, to set your admin password and "
        f"authenticator app:\n{link}\n\nThe link works once. If you weren’t expecting this, ignore this email."
    )
    body = (
        f"<p>Hi {html.escape(member.name)},</p><p>{html.escape(by.name)} added you to the Nm7 team as "
        f"<b>{html.escape(role_text)}</b>.</p><p>Open this link within {hours} hours, signed in to your own Nm7 "
        f'account, to set your admin password and authenticator app:</p><p><a href="{html.escape(link)}">Set up my '
        "admin sign-in</a></p><p>The link works once. If you weren’t expecting this, ignore this email.</p>"
    )
    return await send_safely(mailer, Email(member.email, member.name, "You’ve been added to the Nm7 team", text, body))


# ---------- the list ----------


async def _names(db: AsyncDatabase, ids: set[str]) -> dict[str, str]:
    ids.discard(None)  # type: ignore[arg-type]
    if not ids:
        return {}
    return {u["_id"]: u.get("name", "") async for u in db[USERS].find({"_id": {"$in": list(ids)}}, {"name": 1})}


async def _rows(db: AsyncDatabase, query: dict[str, Any]) -> list[dict[str, Any]]:
    t = now()
    docs = [d async for d in db[USERS].find(query).sort("created_at", 1)]
    adders = await _names(db, {d.get("admin_added_by") for d in docs})
    linked = {
        u["_id"]: u.get("nm7_id")
        async for u in db[USERS].find(
            {"_id": {"$in": [d["linked_user_id"] for d in docs if d.get("linked_user_id")]}}, {"nm7_id": 1}
        )
    }
    invites: dict[str, Any] = {}
    pending = [d["_id"] for d in docs if member_status(d, t) == "invited"]
    if pending:
        cur = db[ADMIN_INVITES].find({"admin_id": {"$in": pending}, "used_at": None}).sort("created_at", 1)
        invites = {i["admin_id"]: i["expires_at"] async for i in cur}  # the newest one wins
    out = []
    for d in docs:
        last = await db[SESSIONS].find_one({"user_id": d["_id"], "two_step": True}, sort=[("created_at", -1)])
        status = member_status(d, t)
        expires = invites.get(d["_id"])
        out.append(
            {
                "id": d["_id"],
                "name": d.get("name", ""),
                "email": d.get("email", ""),
                "role": d["admin_role"],
                "roleLabel": _role_text(d["admin_role"], d.get("admin_sections") or []),
                "sections": d.get("admin_sections") or [],
                "status": status,
                "twoStep": bool(d.get("totp_secret_enc")) and bool(d.get("password_hash")),
                "disabled": d.get("disabled_at") is not None,
                "accessUntil": until_date(d.get("admin_access_until")),
                "lastLogin": ms(last["created_at"]) if last else None,
                "addedBy": adders.get(d.get("admin_added_by")),
                "addedAt": ms(d.get("admin_added_at")),
                "inviteExpiresAt": ms(expires) if expires and expires > t else None,
                "linkedUserId": d.get("linked_user_id"),
                "nm7Id": linked.get(d.get("linked_user_id")),
            }
        )
    return out


@router.get("")
async def team(db: DB, _: AdminAuth("team")) -> list[dict[str, Any]]:
    return await _rows(db, MEMBERS)


async def team_badge(db: AsyncDatabase, user_id: str) -> dict[str, Any] | None:
    """The user page's "Team member" badge: role, added by, date (None when they aren't on the team)."""
    d = await db[USERS].find_one({**MEMBERS, "linked_user_id": user_id})
    if not d:
        return None
    adder = await _names(db, {d.get("admin_added_by")})
    return {
        "role": d["admin_role"],
        "roleLabel": _role_text(d["admin_role"], d.get("admin_sections") or []),
        "addedBy": adder.get(d.get("admin_added_by")),
        "addedAt": ms(d.get("admin_added_at")),
        "status": member_status(d, now()),
        "accessUntil": until_date(d.get("admin_access_until")),
    }


# ---------- Make team member ----------


class InviteIn(CamelModel):
    user_id: str = Field(min_length=1, max_length=64)
    role: RoleKey
    sections: list[str] = Field(default_factory=list, max_length=30)
    access_until: str | None = Field(None, max_length=10)  # YYYY-MM-DD; access ends at 00:00 IST that day
    code: str = Field(max_length=12)


@router.post("/invite", status_code=201)
async def invite(body: InviteIn, request: Request, db: DB, mailer: MailerDep, auth: AdminAuth("team")) -> dict:
    _owner_only(auth)
    require_email(mailer)  # no email, no invite (the link only ever travels by email)
    sections, until = _validated(body.role, body.sections, body.access_until)
    person = await db[USERS].find_one(
        {"_id": body.user_id, "role": {"$ne": "admin"}, "demo": {"$ne": True}, "deleted_at": None}
    )
    if not person:
        raise ApiError(404, "not_found", "No such user.")
    if person.get("disabled_at") or person.get("deletion"):
        raise ApiError(400, "not_active", "This account is paused or being deleted. Unpause it first.")
    existing = User.load(await db[USERS].find_one({**MEMBERS, "linked_user_id": person["_id"]}))
    if existing and existing.password_hash:
        raise ApiError(409, "already_member", "They are already on the team. Change their role on Team and access.")
    ip = _ip(request)
    await _owner_code(db, auth, body.code, ip)

    t = now()
    fields = {
        "admin_role": body.role,
        "admin_sections": sections,
        "admin_access_until": until,
        "admin_added_by": auth.user.id,
        "admin_added_at": t,
        "disabled_at": None,
        "name": person.get("name") or person["email"],
        "updated_at": t,
    }
    if existing:  # invited before and never finished: this is a fresh invite with the new choice
        await db[USERS].update_one({"_id": existing.id}, {"$set": fields})
        member = User.load(await db[USERS].find_one({"_id": existing.id})) or existing
    else:
        member = User(
            email=person["email"],
            role="admin",
            password_hash="",  # set by the person on the invite page; until then nothing can sign in
            email_verified_at=t,
            linked_user_id=person["_id"],
            **fields,
        )
        try:
            await db[USERS].insert_one(member.to_mongo())
        except DuplicateKeyError:
            raise ApiError(409, "already_member", "They already have an admin sign-in.") from None
    # one live invite at a time: earlier links stop working
    await db[ADMIN_INVITES].update_many(
        {"admin_id": member.id, "used_at": None}, {"$set": {"used_at": t, "replaced": True}}
    )
    token = new_token()
    expires = t + INVITE_TTL
    await db[ADMIN_INVITES].insert_one(
        {
            "_id": new_id(),
            "admin_id": member.id,
            "user_id": person["_id"],
            "token_hash": invite_hash(token),
            "expires_at": expires,
            "used_at": None,
            "attempts": 0,
            "created_by": auth.user.id,
            "created_at": t,
        }
    )
    role_text = _role_text(body.role, sections)
    await audit(
        db,
        auth.user.id,
        "team.invited",
        target=member.id,
        data={"userId": person["_id"], "role": body.role, "sections": sections, "accessUntil": until_date(until)},
        ip=ip,
    )
    sent = await _send_invite(mailer, member, token, auth.user, role_text)
    await _notify_owner(
        mailer,
        f"Nm7 team: {member.name} added as {role_text}",
        [
            f"{auth.user.name} made {member.name} ({member.email}) a team member: {role_text}.",
            f"Access until: {until_date(until) or 'no end date'}.",
            f"The invite link works once, until {expires.astimezone(IST):%d %b %Y, %I:%M %p} IST.",
        ],
    )
    return {"member": (await _rows(db, {"_id": member.id}))[0], "inviteExpiresAt": ms(expires), "emailed": sent}


# ---------- change role, switch off, remove ----------


class RoleIn(CamelModel):
    role: RoleKey
    sections: list[str] = Field(default_factory=list, max_length=30)
    access_until: str | None = Field(None, max_length=10)
    code: str = Field(max_length=12)


async def _member(db: AsyncDatabase, member_id: str, auth: Auth, self_ok: bool = False) -> dict[str, Any]:
    """The team member (404 otherwise). Nobody switches themselves off or removes themselves; an Owner may change
    their own role (to hand over), and the last-Owner rule still applies to that."""
    d = await db[USERS].find_one({**MEMBERS, "_id": member_id})
    if not d:
        raise NOT_MEMBER
    if member_id == auth.user.id and not self_ok:
        raise NOT_YOURSELF
    return d


async def _guarded(db: AsyncDatabase, member: dict[str, Any], sets: dict[str, Any], **change: Any) -> bool:
    """Applies `sets` to the member in a transaction that first re-counts the active Owners, so two Owners acting at
    the same moment can never remove the last one. False when nothing matched (changed meanwhile)."""

    async def apply(session) -> bool:
        await db[LOCKS].update_one({"_id": "team_owners"}, {"$inc": {"n": 1}}, upsert=True, session=session)
        if last_owner_blocks(member["_id"], member["admin_role"], await active_owner_ids(db, session), **change):
            raise LAST_OWNER
        r = await db[USERS].update_one({**MEMBERS, "_id": member["_id"]}, {"$set": sets}, session=session)
        return r.matched_count == 1

    return await transaction(apply)


async def _sign_out(db: AsyncDatabase, member_id: str, devices: bool = False) -> None:
    await revoke_all(db, member_id)
    if devices:
        await db[TRUSTED_DEVICES].update_many(
            {"user_id": member_id, "revoked_at": None}, {"$set": {"revoked_at": now()}}
        )


@router.patch("/{member_id}")
async def change_role(
    member_id: str, body: RoleIn, request: Request, db: DB, mailer: MailerDep, auth: AdminAuth("team")
) -> list[dict[str, Any]]:
    _owner_only(auth)
    d = await _member(db, member_id, auth, self_ok=True)
    sections, until = _validated(body.role, body.sections, body.access_until)
    ip = _ip(request)
    await _owner_code(db, auth, body.code, ip)
    before = {
        "role": d["admin_role"],
        "sections": d.get("admin_sections") or [],
        "accessUntil": until_date(d.get("admin_access_until")),
    }
    after = {"role": body.role, "sections": sections, "accessUntil": until_date(until)}
    if before == after:
        return await team(db, auth)
    sets = {"admin_role": body.role, "admin_sections": sections, "admin_access_until": until, "updated_at": now()}
    if not await _guarded(db, d, sets, new_role=body.role):
        raise NOT_MEMBER
    await _sign_out(db, member_id)  # a role change signs that admin out: their next sign-in has the new role
    await audit(db, auth.user.id, "team.role_changed", target=member_id, data={"from": before, "to": after}, ip=ip)
    await _notify_owner(
        mailer,
        f"Nm7 team: {d.get('name', '')} is now {_role_text(body.role, sections)}",
        [
            f"{auth.user.name} changed the role of {d.get('name', '')} ({d.get('email', '')}).",
            f"Before: {_role_text(before['role'], before['sections'])}, access until "
            f"{before['accessUntil'] or 'no end date'}.",
            f"Now: {_role_text(body.role, sections)}, access until {after['accessUntil'] or 'no end date'}.",
            "They were signed out and sign in again with the new role.",
        ],
    )
    return await team(db, auth)


class SwitchIn(CamelModel):
    off: bool


@router.post("/{member_id}/switch")
async def switch(member_id: str, body: SwitchIn, request: Request, db: DB, auth: AdminAuth("team")) -> list[dict]:
    _owner_only(auth)
    d = await _member(db, member_id, auth)
    if body.off == (d.get("disabled_at") is not None):
        return await team(db, auth)
    if not body.off and member_status({**d, "disabled_at": None}, now()) == "ended":
        raise ApiError(400, "access_ended", "Their access date has passed. Use Change role to give a new date first.")
    if not await _guarded(
        db, d, {"disabled_at": now() if body.off else None, "updated_at": now()}, switching_off=body.off
    ):
        raise NOT_MEMBER
    if body.off:
        await _sign_out(db, member_id)
    await audit(
        db, auth.user.id, "team.switched_off" if body.off else "team.switched_on", target=member_id, ip=_ip(request)
    )
    return await team(db, auth)


@router.delete("/{member_id}")
async def remove(member_id: str, request: Request, db: DB, auth: AdminAuth("team")) -> list[dict[str, Any]]:
    """Removed for good: the sign-in can never be used again (password, authenticator and recovery codes gone; the
    email is freed for a later invite), but the record stays so the audit log keeps naming who did what."""
    _owner_only(auth)
    d = await _member(db, member_id, auth)
    t = now()
    sets = {
        "admin_removed_at": t,
        "disabled_at": d.get("disabled_at") or t,
        "password_hash": "",
        "totp_secret_enc": None,
        "email_lc": f"{d['email'].strip().lower()}#removed:{member_id}",  # the same as models.admin_email_lc
        "updated_at": t,
    }
    if not await _guarded(db, d, sets, removing=True):
        raise NOT_MEMBER
    await _sign_out(db, member_id, devices=True)
    await db[ADMIN_INVITES].update_many({"admin_id": member_id, "used_at": None}, {"$set": {"used_at": t}})
    await db[RECOVERY_CODES].update_many({"user_id": member_id, "used_at": None}, {"$set": {"used_at": t}})
    await audit(
        db,
        auth.user.id,
        "team.removed",
        target=member_id,
        data={"role": d["admin_role"], "linkedUserId": d.get("linked_user_id")},
        ip=_ip(request),
    )
    return await team(db, auth)


# ---------- access until ----------


async def end_access(db: AsyncDatabase, member_id: str) -> bool:
    """Switches off one admin whose "access until" moment has passed: signed out everywhere, logged once. Safe to
    call again (and from two places at once): only the call that switches them off writes the log."""
    t = now()
    r = await db[USERS].update_one(
        {"_id": member_id, "role": "admin", "disabled_at": None, "admin_access_until": {"$ne": None, "$lte": t}},
        {"$set": {"disabled_at": t, "updated_at": t}},
    )
    await revoke_all(db, member_id)
    if r.modified_count != 1:
        return False
    await audit(db, None, "team.access_ended", target=member_id, data={"reason": "access_until"})
    return True


async def end_expired(db: AsyncDatabase) -> int:
    """The automation pass: switch off everyone past their "access until" moment (even if they never come back)."""
    q = {"role": "admin", "disabled_at": None, "admin_access_until": {"$ne": None, "$lte": now()}}
    ids = [u["_id"] async for u in db[USERS].find(q, {"_id": 1})]
    return sum([await end_access(db, i) for i in ids])


async def erase_linked_admin(db: AsyncDatabase, user_id: str, tag: str) -> int:
    """The person's account is being erased: their linked admin sign-in is removed from the team for good and loses
    their name and email (the record stays, as "Deleted user", so the audit log still adds up)."""
    t = now()
    n = 0
    async for d in db[USERS].find({"role": "admin", "linked_user_id": user_id}, {"_id": 1}):
        await db[USERS].update_one(
            {"_id": d["_id"]},
            {
                "$set": {
                    "admin_removed_at": t,
                    "disabled_at": t,
                    "password_hash": "",
                    "totp_secret_enc": None,
                    "name": "Deleted user",
                    "email": f"{tag}@deleted.invalid",
                    "email_lc": f"{tag}@deleted.invalid#removed:{d['_id']}",
                    "updated_at": t,
                }
            },
        )
        await _sign_out(db, d["_id"], devices=True)
        await db[ADMIN_INVITES].delete_many({"admin_id": d["_id"]})
        await audit(db, None, "team.removed", target=d["_id"], data={"reason": "account_erased"})
        n += 1
    return n
