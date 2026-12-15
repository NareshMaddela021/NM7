"""Integrations step B (Auto Apply v2 phase A): the "Your login for company job sites" card, its API, the Chrome
helper's fetch, and the "Chrome helper" card.

Candidate (signed in; app/integrations/site_password.py has the rules):
  POST   /api/me/integrations/site-password {consent, emailChoice, password, passwordConfirm}
                                                          save the password you chose (typed twice) or change it;
                                                          changing it needs the fresh re-check; never answers it
  PUT    /api/me/integrations/site-password/email {emailChoice}   account email or Nm7 application address (re-check)
  DELETE /api/me/integrations/site-password              delete it (the consent taken back, re-check): gone at once
  POST   /api/me/integrations/site-password/code         accounts without a password: a 6-digit code to the email
  POST   /api/me/integrations/site-password/unlock {password, totp, code}   the fresh re-check: a 5-minute window
  POST   /api/me/integrations/site-password/reveal       in the window, in the same browser: {password} (audit-logged)
  POST   /api/me/integrations/site-password/lock         close the window now
  POST   /api/me/integrations/site-password/sites {host} add a site to "sites used"
  DELETE /api/me/integrations/site-password/sites/{host} remove one
Nm7 Apply helper 1.2 (Authorization: Bearer nm7h_…, scope "site_password:fill"):
  POST   /api/helper/site-password {host, version}       in the window only, on the candidate's tap:
                                                          {email, address, password}: `address` repeats the chosen
                                                          email for helpers before 1.3 (audit-logged, host only)

Until SITE_PASSWORD_MASTER_KEY is set, the card has status "unavailable" (a calm "not available yet") and every
call here answers 404 "not_available": nothing is saved, nothing breaks.
  POST   /api/helper/site-password/used {host}           the helper filled it there: the host joins "sites used"
"""

from datetime import timedelta
from html import escape
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from app.audit import audit
from app.auth.admin_service import claim_totp
from app.auth.deps import Auth, CustomerAuth
from app.auth.service import INVALID_CODE, check_code, issue_code, may_send_code
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.db import DB, EMAIL_CODES, HELPER_TOKENS, USERS
from app.core.email import Email, MailerDep, require_email, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import verify_password
from app.core.time import now
from app.integrations import address as A
from app.integrations import site_password as SP
from app.me.service import ms
from app.site import get_site
from app.trust import consent as C

router = APIRouter(prefix="/api/me/integrations/site-password", tags=["integrations"])
helper = APIRouter(prefix="/api/helper/site-password", tags=["nm7 apply helper"])

CODE_PURPOSE = "site_password_unlock"
UNLOCK_FAILS = [(5, timedelta(minutes=15))]  # wrong re-checks per person
HELPER_RULES = [(20, timedelta(hours=1)), (60, timedelta(days=1))]  # helper fetches per person
HELPER_LATEST = "1.2.0"
SCOPE = "site_password:fill"

NOT_AVAILABLE = ApiError(404, "not_available", "This is not available yet.")
NONE_SAVED = ApiError(404, "none", "Set your login on Nm7 first: Integrations, then Your login for company job sites.")
REAUTH = ApiError(403, "reauth_needed", "Confirm it is you first.")
UNAVAILABLE_TEXT = (
    "Not available yet. Nm7 is still setting up the safe storage for this. Nothing is saved until it is ready, and "
    "you can keep applying as usual."
)
UNREADABLE = ApiError(409, "unreadable", "Nm7 can’t open your saved password any more. Please make a new one.")


# ---------- the cards on GET /api/me/integrations ----------


async def _auth_bits(db, uid: str) -> dict[str, Any]:
    u = await db[USERS].find_one({"_id": uid}, {"password_hash": 1, "totp_secret_enc": 1}) or {}
    return {"password": bool(u.get("password_hash")), "totp": bool(u.get("totp_secret_enc"))}


def reauth_kind(bits: dict[str, Any]) -> str:
    if bits["password"]:
        return "password_totp" if bits["totp"] else "password"
    return "email"


async def _address(db, uid: str) -> str:
    """The person's Nm7 application address while it is on, else ""."""
    alias = await A.alias_of(db, uid)
    return A.full_address(alias["_id"]) if alias and await A.is_on(db, uid) else ""


async def login_email(db, uid: str, doc: dict[str, Any] | None, account_email: str) -> str:
    """The email the helper fills: the account email, or the Nm7 application address when chosen and on."""
    if SP.email_choice(doc) == "address":
        return await _address(db, uid) or account_email
    return account_email


async def password_card(db, u: dict[str, Any], site: dict[str, Any]) -> dict[str, Any]:
    if not SP.allowed(site, u):
        return {"key": "site_password", "status": "soon"}  # Admin's switch is off (only the listed testers)
    if SP.server_off():  # no SITE_PASSWORD_MASTER_KEY on the server yet: a calm "not available yet", no buttons
        return {"key": "site_password", "status": "unavailable", "text": UNAVAILABLE_TEXT}
    uid = u["_id"]
    doc = await SP.get(db, uid)
    saved = bool(doc and doc.get("box"))
    p = C.PURPOSES[SP.PURPOSE]
    open_ = SP.is_unlocked(doc)
    return {
        "key": "site_password",
        "status": "on" if saved else "off",
        "saved": saved,
        "emailChoice": SP.email_choice(doc),
        "accountEmail": u.get("email") or "",
        "addressEmail": await _address(db, uid),
        "source": (doc or {}).get("source") or "",
        "createdAt": ms((doc or {}).get("created_at")),
        "updatedAt": ms((doc or {}).get("updated_at")),
        "sites": [
            {"host": s["host"], "at": ms(s.get("at")), "via": s.get("via") or "you"}
            for s in (doc or {}).get("sites") or []
        ],  # fmt: skip
        "unlockedUntil": ms(doc["unlocked_until"]) if open_ else None,
        "unlockMinutes": int(SP.UNLOCK.total_seconds() // 60),
        "reauth": reauth_kind(await _auth_bits(db, uid)),
        "emailConfirmed": bool(u.get("email_verified_at")),
        "email": u.get("email") or "",
        "consent": {"purpose": SP.PURPOSE, "title": p.title, "text": C.text_of(p, site)},
        "consentNeeded": not await C.has(db, uid, SP.PURPOSE),  # first time, or the words changed since
        "keepDays": SP.R.days_for(site, SP.DATA_TYPE),
        "minLength": SP.MIN_LENGTH,
        "maxLength": SP.MAX_LENGTH,
    }


async def helper_card(db, u: dict[str, Any], site: dict[str, Any]) -> dict[str, Any]:
    """The helper's status: the browsers paired with this account and the helper version each one sent when it
    paired (or last fetched the saved password). Nothing is read from the person's browser."""
    if not SP.allowed(site, u):
        return {"key": "chrome_helper", "status": "soon"}
    from app.autoapply import access
    from app.autoapply.helper import install_link

    rows = (
        await db[HELPER_TOKENS]
        .find({"user_id": u["_id"], "revoked_at": None, "expires_at": {"$gt": now()}})
        .sort("last_used_at", -1)
        .to_list(10)
    )
    devices = [{"device": r.get("device") or "Chrome", "version": r.get("version") or "",
                "lastUsed": ms(r.get("last_used_at"))} for r in rows]  # fmt: skip
    return {
        "key": "chrome_helper",
        "status": "on" if devices else "off",
        "devices": devices,
        "latest": HELPER_LATEST,
        "storeUrl": install_link(site),
        "canPair": await access.for_user(db, u["_id"], site),
        "pairPath": "/me/auto-apply/v2?tab=ready",
    }


# ---------- helpers ----------


def _need_window(doc: dict[str, Any] | None, auth: Auth) -> None:
    """Changing or deleting a saved password needs the fresh re-check (the 5-minute window, this browser)."""
    if doc and doc.get("box") and not SP.is_unlocked(doc, auth.session.id):
        raise REAUTH


def _no_view(auth: Auth) -> None:
    """An admin looking at someone's account ("view as") never sees or changes their saved password."""
    if auth.session.view_id:
        raise ApiError(403, "not_in_view", "This can’t be done while viewing someone else’s account.")


async def _ready(db, auth: Auth) -> dict[str, Any]:
    _no_view(auth)
    u = await db[USERS].find_one({"_id": auth.user.id}, {"email": 1, "email_lc": 1, "demo": 1})
    if not SP.allowed(await get_site(db), u) or SP.server_off():
        raise NOT_AVAILABLE
    return u or {}


async def _page(db, uid: str) -> dict[str, Any]:
    from app.integrations.router import page

    return await page(db, uid)


def code_email(to: str, name: str, code: str) -> Email:
    intro = "Here is your code to show your saved password for company job sites on Nm7:"
    tail = "It works for 5 minutes. If you didn’t ask for it, sign in to Nm7 and change your password."
    text = f"Hi {name},\n\n{intro}\n\n{code}\n\n{tail}\n\nNm7 · nm7.si"
    html = (
        '<div style="font-family:Arial,sans-serif;font-size:15px;color:#111;line-height:1.5">'
        f"<p>Hi {escape(name)},</p><p>{intro}</p>"
        f'<p style="font-size:28px;font-weight:bold;letter-spacing:6px">{code}</p>'
        f'<p>{tail}</p><p style="color:#666">Nm7 · nm7.si · info@nm7.si</p></div>'
    )
    return Email(to, name, f"{code} is your Nm7 code", text, html)


# ---------- the candidate ----------


class SaveIn(CamelModel):
    consent: bool = False  # the person ticked the text shown on the card (needed the first time)
    email_choice: Literal["account", "address"] = "account"
    password: str = Field("", max_length=200)
    password_confirm: str = Field("", max_length=200)


async def _check_choice(db, uid: str, choice: str) -> None:
    if choice == "address" and not await _address(db, uid):
        raise ApiError(400, "address_off", "Turn on your Nm7 application address first, or use your account email.")


@router.post("")
async def save(body: SaveIn, auth: CustomerAuth, request: Request, db: DB) -> dict[str, Any]:
    """Saves the password the person chose (typed twice). Changing a saved one needs the fresh re-check."""
    await _ready(db, auth)
    uid = auth.user.id
    doc = await SP.get(db, uid)
    _need_window(doc, auth)
    if not await C.has(db, uid, SP.PURPOSE) and not body.consent:
        raise ApiError(400, "consent_needed", "Please tick the box to agree first.")
    why = SP.issue(body.password)
    if why:
        raise ApiError(400, "weak_password", why)
    if body.password != body.password_confirm:
        raise ApiError(400, "password_mismatch", "The two passwords don’t match.")
    # never the person's Nm7 password (checked against its stored hash; the password itself is never logged)
    if auth.user.has_password and await verify_password(auth.user.password_hash, body.password):
        raise ApiError(400, "same_as_nm7", "Use a different password from your Nm7 password.")
    await _check_choice(db, uid, body.email_choice)
    had = bool(doc and doc.get("box"))
    await C.grant(db, uid, SP.PURPOSE, "settings", age_gate=False)
    await SP.save(db, uid, body.password, "you", body.email_choice)
    await audit(db, uid, "integrations.site_password_saved", target=uid,
                data={"source": "you", "replaced": had, "email": body.email_choice}, ip=client_ip(request))  # fmt: skip
    return await _page(db, uid)


class EmailIn(CamelModel):
    email_choice: Literal["account", "address"]


@router.put("/email")
async def set_email(body: EmailIn, auth: CustomerAuth, request: Request, db: DB) -> dict[str, Any]:
    await _ready(db, auth)
    uid = auth.user.id
    doc = await SP.get(db, uid)
    if not doc:
        raise NONE_SAVED
    _need_window(doc, auth)
    await _check_choice(db, uid, body.email_choice)
    await SP.set_email_choice(db, uid, body.email_choice)
    await audit(db, uid, "integrations.site_password_email_changed", target=uid, data={"email": body.email_choice},
                ip=client_ip(request))  # fmt: skip
    return await _page(db, uid)


@router.delete("")
async def delete(auth: CustomerAuth, request: Request, db: DB) -> dict[str, Any]:
    """Deleting needs the fresh re-check too, except when no re-check is possible (no key on the server, so nothing
    can be opened, or an account with neither a password nor a confirmed email)."""
    _no_view(auth)
    uid = auth.user.id
    can_check = auth.user.has_password or bool(auth.user.email_verified_at)
    if not SP.server_off() and can_check:
        _need_window(await SP.get(db, uid), auth)
    await C.withdraw(db, uid, SP.PURPOSE, "settings", actor=uid)  # erases the row (retention.erase_purpose)
    gone = await SP.erase(db, uid)  # and anything left without a consent row
    await audit(db, uid, "integrations.site_password_deleted", target=uid, data={"extra": gone}, ip=client_ip(request))
    return await _page(db, uid)


@router.post("/code")
async def send_code(auth: CustomerAuth, request: Request, db: DB, mailer: MailerDep) -> dict[str, Any]:
    await _ready(db, auth)
    u = auth.user
    if u.has_password:
        raise ApiError(400, "use_password", "Confirm with your Nm7 password instead.")
    if not u.email_verified_at:
        raise ApiError(400, "email_not_confirmed", "Please confirm your email first.")
    if not await SP.get(db, u.id):
        raise NONE_SAVED
    require_email(mailer)
    ip = client_ip(request)
    await may_send_code(db, u.email, ip)
    code = await issue_code(db, u, CODE_PURPOSE, ip)
    sent = await send_safely(mailer, code_email(u.email, u.name, code))
    return {"sent": sent, "minutes": int(SP.CODE_FRESH.total_seconds() // 60)}


class UnlockIn(CamelModel):
    password: str = Field("", max_length=200)
    totp: str = Field("", max_length=12)
    code: str = Field("", max_length=12)


@router.post("/unlock")
async def unlock(body: UnlockIn, auth: CustomerAuth, request: Request, db: DB) -> dict[str, Any]:
    """The fresh re-check of who you are: a 5-minute window to see it here or let the helper fill it."""
    await _ready(db, auth)
    u = auth.user
    if not await SP.get(db, u.id):
        raise NONE_SAVED
    key = f"sitepw-unlock:{u.id}"
    await rate_limit.check(db, key, UNLOCK_FAILS, "Too many tries. Wait 15 minutes, then try again.")
    if u.has_password:
        how = "password_totp" if u.totp_secret_enc else "password"
        ok = await verify_password(u.password_hash, body.password)
        if ok and u.totp_secret_enc:
            ok = await claim_totp(db, u, body.totp.strip())
        wrong = ApiError(400, "wrong_password", "That didn’t match. Check your Nm7 password"
                         + (" and your authenticator code." if u.totp_secret_enc else "."))  # fmt: skip
    else:
        how = "email"
        fresh = await db[EMAIL_CODES].find_one({"user_id": u.id, "purpose": CODE_PURPOSE, "used_at": None,
                                                "created_at": {"$gt": now() - SP.CODE_FRESH}})  # fmt: skip
        ok = bool(fresh) and await check_code(db, u, CODE_PURPOSE, body.code)
        wrong = INVALID_CODE
    ip = client_ip(request)
    if not ok:
        await rate_limit.record(db, key)
        await audit(db, u.id, "integrations.site_password_unlock_failed", target=u.id, data={"how": how}, ip=ip)
        raise wrong
    await rate_limit.clear(db, key)
    until = await SP.unlock(db, u.id, auth.session.id)
    await audit(db, u.id, "integrations.site_password_unlocked", target=u.id, data={"how": how}, ip=ip)
    return {"unlockedUntil": ms(until)}


@router.post("/reveal")
async def reveal(auth: CustomerAuth, request: Request, db: DB) -> dict[str, Any]:
    await _ready(db, auth)
    uid = auth.user.id
    doc = await SP.get(db, uid)
    if not doc:
        raise NONE_SAVED
    if not SP.is_unlocked(doc, auth.session.id):
        raise ApiError(403, "reauth_needed", "Confirm it is you first.")
    secret = await SP.read(db, uid, doc)
    if secret is None:
        raise UNREADABLE
    await SP.used(db, uid)
    await audit(db, uid, "integrations.site_password_revealed", target=uid, data={"via": "page"},
                ip=client_ip(request))  # fmt: skip
    return {"password": secret, "unlockedUntil": ms(doc["unlocked_until"])}


@router.post("/lock")
async def lock(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    _no_view(auth)
    await SP.lock(db, auth.user.id)
    return await _page(db, auth.user.id)


class SiteIn(CamelModel):
    host: str = Field(max_length=300)


@router.post("/sites")
async def add_site(body: SiteIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await _ready(db, auth)
    host = SP.clean_host(body.host)
    why = SP.host_issue(host)
    if why:
        raise ApiError(400, "not_for_this_site", why)
    if not await SP.add_site(db, auth.user.id, host, "you"):
        raise NONE_SAVED
    return await _page(db, auth.user.id)


@router.delete("/sites/{host}")
async def remove_site(host: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    _no_view(auth)
    await SP.remove_site(db, auth.user.id, SP.clean_host(host))
    return await _page(db, auth.user.id)


# ---------- the Chrome helper ----------


async def helper_flag(db, tok: dict[str, Any]) -> bool:
    """GET /api/helper/me: may this helper offer "Fill email and password"? (switch, server key, saved, scope)"""
    if SCOPE not in (tok.get("scope") or []) or SP.server_off():
        return False
    u = await db[USERS].find_one({"_id": tok["user_id"]}, {"email": 1, "email_lc": 1, "demo": 1})
    return SP.allowed(await get_site(db), u) and bool(await SP.get(db, tok["user_id"]))


class FetchIn(CamelModel):
    host: str = Field(max_length=300)
    version: str = Field("", max_length=20)


async def _helper_ready(request: Request, db) -> tuple[dict[str, Any], str]:
    from app.autoapply.onetap import helper_token

    tok = await helper_token(request, db, SCOPE)
    u = await db[USERS].find_one({"_id": tok["user_id"]}, {"email": 1, "email_lc": 1, "demo": 1})
    if not SP.allowed(await get_site(db), u) or SP.server_off():
        raise NOT_AVAILABLE
    return tok, tok["user_id"]


def _host(raw: str) -> str:
    host = SP.clean_host(raw)
    why = SP.host_issue(host)
    if why:
        raise ApiError(400, "not_for_this_site", why)
    return host


@helper.post("")
async def helper_fetch(body: FetchIn, request: Request, db: DB) -> dict[str, Any]:
    """Only on the candidate's tap in the helper, only in the 5-minute window opened on nm7.si. The helper keeps it in
    memory for that one fill and never stores it."""
    tok, uid = await _helper_ready(request, db)
    key = f"sitepw-helper:{uid}"
    await rate_limit.check(db, key, HELPER_RULES, "Too many fills for now. Try again later.")
    host = _host(body.host)
    doc = await SP.get(db, uid)
    if not doc:
        raise NONE_SAVED
    if not SP.is_unlocked(doc):
        raise ApiError(403, "locked", "Unlock your saved password on nm7.si first (Integrations, then Saved password). "
                       "It stays unlocked for 5 minutes.")  # fmt: skip
    secret = await SP.read(db, uid, doc)
    if secret is None:
        raise UNREADABLE
    await rate_limit.record(db, key)
    v = body.version.strip()[:20]
    if v and v != tok.get("version"):
        await db[HELPER_TOKENS].update_one({"_id": tok["_id"]}, {"$set": {"version": v}})
    u = await db[USERS].find_one({"_id": uid}, {"email": 1}) or {}
    email = await login_email(db, uid, doc, u.get("email") or "")
    await SP.used(db, uid)
    await audit(db, uid, "integrations.site_password_filled", target=uid, data={"host": host, "via": "helper"},
                ip=client_ip(request))  # fmt: skip
    return {"email": email, "address": email, "password": secret}


@helper.post("/used")
async def helper_used(body: SiteIn, request: Request, db: DB) -> dict[str, Any]:
    _, uid = await _helper_ready(request, db)
    host = _host(body.host)
    return {"saved": await SP.add_site(db, uid, host, "helper")}
