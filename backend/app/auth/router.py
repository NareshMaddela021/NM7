"""Sign-up, email verification, login, logout and password reset for customers and experts."""

import logging
from datetime import timedelta

from fastapi import APIRouter, Request, Response
from pymongo.errors import DuplicateKeyError

from app.auth import emails, nm7id
from app.auth.deps import CurrentAuth, MaybeAuth
from app.auth.models import User
from app.auth.schemas import ChangePasswordIn, EmailCodeIn, EmailIn, LoginIn, Ok, ResetIn, SignupIn, SignupOut, UserOut
from app.auth.service import (
    INVALID_CODE,
    LOGIN_FAIL_EMAIL,
    LOGIN_FAIL_IP,
    UNVERIFIED_TTL,
    check_code,
    check_new_password,
    find_user,
    issue_code,
    login_keys,
    may_send_code,
    normalize_phone,
)
from app.auth.sessions import SESSION_COOKIE, clear_cookie, client_ip, revoke_all, set_cookie, start_session
from app.core import rate_limit, reviewer
from app.core.db import DB, SESSIONS, USERS
from app.core.email import MailerDep, require_email, send_safely
from app.core.errors import ApiError
from app.core.security import hash_password, hash_token, needs_rehash, new_token, verify_password
from app.core.time import now
from app.me.rewards import signup_flags

router = APIRouter(prefix="/api/auth", tags=["auth"])


async def _already_registered(db, mailer, user: User, ip: str | None = None, college: bool = False) -> SignupOut:
    """Sign-up with an email that already has an account answers exactly like a fresh sign-up ("code sent"), so the
    page can't be used to find out who has an account. The account's owner gets a short reminder instead of a code
    (under the same per-email send limit)."""
    await may_send_code(db, user.email, ip)
    sent = await send_safely(mailer, emails.account_exists(user.email, user.name, college))
    return SignupOut(email=user.email, code_sent=sent)


# Only the browser that signed up (or signed in with the password) may confirm the email: a stranger who signed
# up with someone else's address and their own password cannot have the real owner finish it for them (#32).
SIGNUP_COOKIE = "nm7_signup"
SIGNUP_TTL = timedelta(minutes=30)
VERIFY_ELSEWHERE = ApiError(
    400,
    "verify_elsewhere",
    "Please confirm the code in the browser you signed up from, or sign in with your password to get a new code.",
)


def _bind_signup(response: Response) -> str:
    """A new confirmation token for this browser; returns its hash to store on the account."""
    token = new_token()
    set_cookie(response, SIGNUP_COOKIE, token, SIGNUP_TTL, path="/api/auth")
    return hash_token(token)


async def new_account_fields(
    db,
    request: Request,
    *,
    role: str,
    name: str,
    email: str,
    password_hash: str,
    ref: str | None = None,
    existing_id: str | None = None,
    **extra,
) -> dict:
    """A new customer or expert account, the same for email sign-up and "Continue with Google" (google_router.py):
    role, name, terms accepted now, an expert starts as a draft, a friend's referral code for customers."""
    fields = dict(
        role=role,
        name=name,
        password_hash=password_hash,
        terms_accepted_at=now(),
        expert_status="draft" if role == "expert" else None,
        **extra,
    )
    if ref and role == "customer":
        friend = await db[USERS].find_one({"referral_code": ref.strip().upper()}, {"_id": 1})
        if friend and friend["_id"] != existing_id:
            fields["referred_by"] = friend["_id"]
            fields["ref_flags"] = await signup_flags(db, request, friend["_id"], email)
    return fields


@router.post("/signup", status_code=201)
async def signup(body: SignupIn, request: Request, response: Response, db: DB, mailer: MailerDep) -> SignupOut:
    require_email(mailer)  # 503 rather than claim a code was sent
    name = " ".join(body.name.split())
    if not name:
        raise ApiError(400, "name_required", "Enter your name.")
    check_new_password(body.password, body.password_confirm)
    if not body.terms_accepted:
        raise ApiError(400, "terms_required", "Please accept the Terms and Privacy Policy.")
    phone = normalize_phone(body.phone)

    user = await find_user(db, body.email)
    if user and (user.verified or user.role == "admin"):
        return await _already_registered(db, mailer, user, client_ip(request), body.for_college)
    await may_send_code(db, body.email, client_ip(request))

    fields = await new_account_fields(
        db,
        request,
        role=body.role,
        name=name,
        email=body.email,
        password_hash=await hash_password(body.password),
        ref=body.ref,
        existing_id=user.id if user else None,
        phone=phone,
        roles_pending=body.pick_roles,
        unverified_expires_at=now() + UNVERIFIED_TTL,
        signup_token_hash=_bind_signup(response),
    )
    if user:  # never verified (e.g. a typo in the first try) — the email owner still has to confirm the code
        await db[USERS].update_one({"_id": user.id}, {"$set": {**fields, "updated_at": now()}})
        user = user.model_copy(update=fields)
    else:
        user = User(email=body.email.strip(), **fields)
        try:
            await db[USERS].insert_one(user.to_mongo())
        except DuplicateKeyError:  # the same address signed up at the same moment
            existing = await find_user(db, body.email)
            if existing is None:
                raise ApiError(409, "exists", "Please try again.") from None
            return await _already_registered(db, mailer, existing, college=body.for_college)
    await nm7id.assign(db, user.id)  # the permanent nm7 ID (never fails the sign-up; retried at sign-in)
    code = await issue_code(db, user, "verify_email", client_ip(request))
    sent = await send_safely(mailer, emails.verify_email(user.email, user.name, code))
    return SignupOut(email=user.email, code_sent=sent)


@router.post("/verify-email")
async def verify_email(body: EmailCodeIn, request: Request, response: Response, db: DB) -> UserOut:
    user = await find_user(db, body.email)
    if not user or user.verified or user.disabled_at:
        raise INVALID_CODE
    token = request.cookies.get(SIGNUP_COOKIE)
    if not user.signup_token_hash or not token or hash_token(token) != user.signup_token_hash:
        raise VERIFY_ELSEWHERE
    if not await check_code(db, user, "verify_email", body.code):
        raise INVALID_CODE
    user.email_verified_at = now()
    user.unverified_expires_at = user.signup_token_hash = None
    await db[USERS].update_one(
        {"_id": user.id},
        {
            "$set": {"email_verified_at": user.email_verified_at},
            "$unset": {"unverified_expires_at": "", "signup_token_hash": ""},
        },
    )
    clear_cookie(response, SIGNUP_COOKIE, path="/api/auth")
    await start_session(db, request, response, user)
    return UserOut.model_validate(user)


@router.post("/verify-email/resend")
async def resend_verification(body: EmailIn, request: Request, db: DB, mailer: MailerDep) -> Ok:
    require_email(mailer)  # 503 rather than claim a code was sent
    await may_send_code(db, body.email, client_ip(request))
    user = await find_user(db, body.email)
    code = None
    if user and not user.verified and not user.disabled_at:
        code = await issue_code(db, user, "verify_email", client_ip(request))
    if user and code:
        await send_safely(mailer, emails.verify_email(user.email, user.name, code))
    return Ok()


@router.post("/login")
async def login(body: LoginIn, request: Request, response: Response, db: DB, mailer: MailerDep) -> UserOut:
    keys = login_keys(body.email, client_ip(request))
    await rate_limit.check(db, keys[0], [LOGIN_FAIL_EMAIL])
    if len(keys) > 1:
        await rate_limit.check(db, keys[1], [LOGIN_FAIL_IP])

    user = await find_user(db, body.email)
    if not await verify_password(user.password_hash if user else None, body.password):
        await rate_limit.record(db, *keys)
        raise ApiError(401, "invalid_credentials", "Email or password is wrong.")
    assert user is not None
    if user.disabled_at:
        raise ApiError(403, "account_disabled", "This account is turned off. Write to info@nm7.si.")
    if user.role == "admin":
        raise ApiError(403, "use_admin_login", "Admins sign in at /admin/login (with two-step login).")
    if not user.verified:
        # the password proved it is their sign-up: this browser may confirm the code (the cookie rides on the
        # error answer, which is built by the error handler, not from `response`)
        bound = Response()
        await db[USERS].update_one({"_id": user.id}, {"$set": {"signup_token_hash": _bind_signup(bound)}})
        code = None
        if await may_send_code(db, user.email, client_ip(request), raise_if_limited=False):
            code = await issue_code(db, user, "verify_email", client_ip(request))
        if code:
            await send_safely(mailer, emails.verify_email(user.email, user.name, code))
        message = "Please confirm your email first — we’ve sent you a code."
        raise ApiError(403, "email_not_verified", message, headers={"set-cookie": bound.headers["set-cookie"]})

    if needs_rehash(user.password_hash):
        user.password_hash = await hash_password(body.password)
        await db[USERS].update_one({"_id": user.id}, {"$set": {"password_hash": user.password_hash}})
    await rate_limit.clear(db, keys[0])
    if reviewer.is_reviewer(user):  # the Chrome Web Store reviewer: the same 2 jobs ready every time
        from app.autoapply import reviewer as review_account

        try:
            await review_account.reset(db)
        except Exception:  # noqa: BLE001 — a failed reset never stops the sign-in (yesterday's demo data stays)
            logging.getLogger("nm7.auth").exception("review account reset failed")
    await start_session(db, request, response, user)
    return UserOut.model_validate(user)


@router.post("/password/forgot")
async def forgot_password(body: EmailIn, request: Request, db: DB, mailer: MailerDep) -> Ok:
    """Always answers OK, so it can't be used to find out who has an account."""
    require_email(mailer)  # 503 rather than claim a code was sent
    await may_send_code(db, body.email, client_ip(request))
    user = await find_user(db, body.email)
    code = None
    # admins reset from the command line; the Chrome Web Store review account only from Admin (app/core/reviewer.py)
    if user and user.role != "admin" and not user.disabled_at and not reviewer.is_reviewer(user):
        code = await issue_code(db, user, "reset_password", client_ip(request))
    if user and code:
        await send_safely(mailer, emails.reset_password(user.email, user.name, code))
    return Ok()


@router.post("/password/reset")
async def reset_password(body: ResetIn, db: DB) -> Ok:
    check_new_password(body.password, body.password_confirm)
    user = await find_user(db, body.email)
    if user and reviewer.is_reviewer(user):
        raise ApiError(403, "review_account", reviewer.MESSAGE)
    if not user or user.role == "admin" or user.disabled_at:
        raise INVALID_CODE
    if not await check_code(db, user, "reset_password", body.code):
        raise INVALID_CODE
    user.password_hash = await hash_password(body.password)
    user.email_verified_at = user.email_verified_at or now()  # the code proved they own the email
    await db[USERS].update_one(
        {"_id": user.id},
        {
            "$set": {
                "password_hash": user.password_hash,
                "email_verified_at": user.email_verified_at,
                "updated_at": now(),
            },
            "$unset": {"unverified_expires_at": "", "signup_token_hash": ""},
        },
    )
    await revoke_all(db, user.id)  # sign out everywhere
    return Ok()


@router.post("/password/change")
async def change_password(body: ChangePasswordIn, auth: CurrentAuth, request: Request, db: DB) -> Ok:
    """Signed in: current password + new one twice. Signs out every other browser (this one stays signed in)."""
    user = auth.user
    if user.role == "admin" and not auth.session.two_step:
        raise ApiError(403, "two_step_required", "Finish two-step login first.")
    if not user.has_password:
        raise ApiError(400, "no_password", "This account has no password yet. Use “Set a password” to make one.")
    key = f"pwchange:{user.id}"
    await rate_limit.check(db, key, [LOGIN_FAIL_EMAIL])
    if not await verify_password(user.password_hash, body.current_password):
        await rate_limit.record(db, key)
        raise ApiError(400, "wrong_password", "Your current password is wrong.")
    check_new_password(body.password, body.password_confirm)
    if body.password == body.current_password:
        raise ApiError(400, "same_password", "Choose a password different from your current one.")
    await rate_limit.clear(db, key)
    t = now()
    await db[USERS].update_one(
        {"_id": user.id},
        {"$set": {"password_hash": await hash_password(body.password), "password_changed_at": t, "updated_at": t}},
    )
    await db[SESSIONS].update_many(
        {"user_id": user.id, "_id": {"$ne": auth.session.id}, "revoked_at": None}, {"$set": {"revoked_at": t}}
    )
    return Ok()


@router.post("/logout")
async def logout(auth: MaybeAuth, request: Request, response: Response, db: DB) -> Ok:
    if auth and auth.session.view_id:  # "Sign out" inside an admin's view only ends the view (Back to Admin)
        from app.auth.views import end_view

        await end_view(db, request, response)
        return Ok()
    if auth:
        await db[SESSIONS].update_one({"_id": auth.session.id}, {"$set": {"revoked_at": now()}})
    clear_cookie(response, SESSION_COOKIE)
    return Ok()


@router.get("/me")
async def me(auth: CurrentAuth, request: Request, db: DB) -> UserOut:
    out = UserOut.model_validate(auth.user)
    if not out.nm7_id and not auth.session.view_id:  # sign-up couldn't give it one (logged): try again now
        out.nm7_id = await nm7id.assign(db, auth.user.id)
    if auth.session.view_id:  # the banner: "You are viewing as Student (admin preview)"
        from app.auth.views import find_view, public

        out.view = public(await find_view(db, request), {"name": auth.user.name})
    return out
