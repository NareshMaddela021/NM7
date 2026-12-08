"""Team and access (PR U2): the invite page. The person an Owner made a team member opens the emailed link
(/admin/invite#t=…), signed in to their own Nm7 account, and sets their own admin password and authenticator app.
Nobody else ever sees or hands over the password.

  POST /api/auth/admin/invite/check   {token}                            who it's for, role, until when
  POST /api/auth/admin/invite/start   {token, password, passwordConfirm} -> authenticator key + recovery codes (once)
  POST /api/auth/admin/invite/finish  {token, code}                      the app's code proves it; the sign-in is ready

Rules: the link works once and for 48 hours; only a keyed hash of its token is stored; it only works for the person
it was made for (signed in as that account, never through an admin's "View as" or a kiosk); the admin password must
differ from their account's password; 5 wrong codes and the link stops working. Afterwards they sign in at
/admin/login with email + password + authenticator code like every admin.
"""

from datetime import timedelta
from typing import Any

import pyotp
from fastapi import APIRouter, Request
from pydantic import Field

from app.admin.roles import ROLE_LABELS
from app.admin.team_rules import INVITE_MAX_ATTEMPTS, access_ended, invite_hash, invite_issue, until_date
from app.audit import audit
from app.auth.admin_service import ISSUER, new_recovery_code, recovery_hash, totp_step
from app.auth.deps import Auth, MaybeAuth
from app.auth.models import RecoveryCode, User
from app.auth.service import check_new_password
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.db import ADMIN_INVITES, DB, RECOVERY_CODES, USERS, transaction
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import encrypt, hash_password, verify_password
from app.core.time import now
from app.me.service import ms

router = APIRouter(prefix="/api/auth/admin/invite", tags=["admin auth"])

RULES = [(20, timedelta(minutes=15))]  # failed invite requests per IP
GONE = {
    "missing": ApiError(400, "invite_invalid", "This invite link isn’t valid. Ask the Owner for a new one."),
    "used": ApiError(400, "invite_used", "This invite link has already been used. Sign in at Admin sign in."),
    "expired": ApiError(400, "invite_expired", "This invite link has expired. Ask the Owner for a new one."),
    "locked": ApiError(400, "invite_locked", "Too many wrong codes. Ask the Owner for a new invite."),
}
NOT_YOU = ApiError(
    403, "sign_in_as_invitee", "Sign in to your own Nm7 account (the one this invite is for), then open the link again."
)
BAD_CODE = ApiError(400, "invalid_code", "That code is wrong. Use the 6-digit code from your authenticator app.")


class InviteTokenIn(CamelModel):
    token: str = Field(min_length=20, max_length=200)


class StartIn(InviteTokenIn):
    password: str = Field(max_length=200)
    password_confirm: str = Field(max_length=200)


class FinishIn(InviteTokenIn):
    code: str = Field(max_length=10)


async def _live(db, request: Request, token: str) -> tuple[dict[str, Any], User]:
    """The invite and its admin sign-in, while the link still works (else a clear 400; failures are rate-limited)."""
    key = f"admin-invite:{client_ip(request)}"
    await rate_limit.check(db, key, RULES)
    inv = await db[ADMIN_INVITES].find_one({"token_hash": invite_hash(token.strip())})
    issue = invite_issue(inv, now())
    member = None
    if issue is None and inv is not None:
        member = User.load(
            await db[USERS].find_one({"_id": inv["admin_id"], "role": "admin", "admin_removed_at": None})
        )
        if member is None or member.password_hash:
            issue = "used"
        elif member.disabled_at or access_ended(member.admin_access_until, now()):
            issue = "missing"
    if issue or inv is None or member is None:
        await rate_limit.record(db, key)
        raise GONE[issue or "missing"]
    return inv, member


def _is_invitee(auth: Auth | None, inv: dict[str, Any]) -> bool:
    if auth is None or auth.user.id != inv["user_id"] or auth.user.role == "admin":
        return False
    s = auth.session
    return not (s.view_id or s.acting_admin_id or s.kiosk_id or s.demo_org_id)


@router.post("/check")
async def check(body: InviteTokenIn, request: Request, db: DB, auth: MaybeAuth) -> dict[str, Any]:
    inv, member = await _live(db, request, body.token)
    you = _is_invitee(auth, inv)
    return {
        "name": member.name if you else None,
        "email": member.email if you else None,
        "roleLabel": ROLE_LABELS.get(member.admin_role or "", ""),
        "accessUntil": until_date(member.admin_access_until),
        "expiresAt": ms(inv["expires_at"]),
        "signedInAsInvitee": you,
    }


@router.post("/start")
async def start(body: StartIn, request: Request, db: DB, auth: MaybeAuth) -> dict[str, Any]:
    inv, member = await _live(db, request, body.token)
    if auth is None or not _is_invitee(auth, inv):
        raise NOT_YOU
    check_new_password(body.password, body.password_confirm)
    if await verify_password(auth.user.password_hash or None, body.password):
        raise ApiError(400, "same_password", "Use a different password from the one for your Nm7 account.")
    secret = pyotp.random_base32()
    codes = [new_recovery_code() for _ in range(10)]
    pending = {
        "ph": await hash_password(body.password),
        "ts": encrypt(secret),
        "rc": [recovery_hash(member, c) for c in codes],
    }
    await db[ADMIN_INVITES].update_one({"_id": inv["_id"], "used_at": None}, {"$set": {"pending": pending}})
    uri = pyotp.TOTP(secret).provisioning_uri(name=member.email, issuer_name=ISSUER)
    return {"otpauthUri": uri, "secret": secret, "recoveryCodes": codes}


@router.post("/finish")
async def finish(body: FinishIn, request: Request, db: DB, auth: MaybeAuth) -> dict[str, Any]:
    inv, member = await _live(db, request, body.token)
    if not _is_invitee(auth, inv):
        raise NOT_YOU
    pending = inv.get("pending")
    if not pending:
        raise ApiError(400, "not_started", "Set your password first.")
    member.totp_secret_enc = pending["ts"]
    step = totp_step(member, body.code.strip().replace(" ", ""))
    ip = client_ip(request)
    if step is None:
        await db[ADMIN_INVITES].update_one({"_id": inv["_id"]}, {"$inc": {"attempts": 1}})
        await audit(db, member.id, "team.invite_bad_code", target=member.id, ip=ip)
        raise BAD_CODE

    async def use(session) -> bool:
        live = {
            "_id": inv["_id"],
            "used_at": None,
            "expires_at": {"$gt": now()},
            "attempts": {"$lt": INVITE_MAX_ATTEMPTS},
        }
        if (
            await db[ADMIN_INVITES].find_one_and_update(
                live, {"$set": {"used_at": now()}, "$unset": {"pending": ""}}, session=session
            )
            is None
        ):
            return False
        t = now()
        r = await db[USERS].update_one(
            {"_id": member.id, "password_hash": "", "admin_removed_at": None},
            {
                "$set": {
                    "password_hash": pending["ph"],
                    "totp_secret_enc": pending["ts"],
                    "totp_last_step": step,
                    "password_changed_at": t,
                    "updated_at": t,
                }
            },
            session=session,
        )
        if r.modified_count != 1:
            raise GONE["used"]  # aborts the transaction: the invite stays as it was
        await db[RECOVERY_CODES].insert_many(
            [RecoveryCode(user_id=member.id, code_hash=h).to_mongo() for h in pending["rc"]], session=session
        )
        await audit(
            db, member.id, "team.joined", target=member.id, data={"role": member.admin_role}, ip=ip, session=session
        )
        return True

    if not await transaction(use):
        raise GONE["used"]
    return {"ok": True, "email": member.email}
