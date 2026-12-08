"""Session cookies: create, read (with sliding expiry) and revoke."""

from datetime import timedelta

from fastapi import Request, Response
from pymongo.asynchronous.database import AsyncDatabase

from app.admin.team_rules import access_ended
from app.auth.models import User, UserSession
from app.core.config import get_settings
from app.core.db import KIOSKS, SESSIONS, USERS, Session
from app.core.security import hash_token, new_token
from app.core.time import ist_day, now

SESSION_COOKIE = "nm7_session"
USER_TTL = timedelta(days=30)  # customers and experts, extended while they use the site
ADMIN_TTL = timedelta(hours=12)  # admins, fixed
SLIDE_AFTER = timedelta(hours=1)  # refresh the expiry at most once an hour
DEMO_TTL = timedelta(hours=3)  # the demo coordinator: a sales demo, then sign in again
ACTIVE_EVERY = timedelta(days=1)  # users.last_active_at is refreshed at most this often
ACTIVE_DAYS_KEPT = 7  # users.active_days keeps this many of the latest days a person was active
KIOSK_TTL = timedelta(minutes=45)  # signed in at an event kiosk: fixed, never extended


def client_ip(request: Request) -> str | None:
    """The caller's address as seen by our own proxy, never one the caller wrote into X-Forwarded-For itself."""
    hops = get_settings().trusted_proxy_hops
    forwarded = request.headers.get("x-forwarded-for") if hops > 0 else None
    if forwarded:
        chain = [h.strip() for h in forwarded.split(",") if h.strip()]
        if chain:
            return chain[max(0, len(chain) - hops)]
    return request.client.host if request.client else None


def set_cookie(response: Response, name: str, value: str, max_age: timedelta, path: str = "/") -> None:
    s = get_settings()
    response.set_cookie(
        name,
        value,
        max_age=int(max_age.total_seconds()),
        path=path,
        domain=s.cookie_domain,
        secure=s.is_prod or s.cookie_samesite == "none",
        httponly=True,
        samesite=s.cookie_samesite,
    )


def clear_cookie(response: Response, name: str, path: str = "/") -> None:
    s = get_settings()
    secure = s.is_prod or s.cookie_samesite == "none"
    response.delete_cookie(
        name, path=path, domain=s.cookie_domain, secure=secure, httponly=True, samesite=s.cookie_samesite
    )


async def start_session(
    db: AsyncDatabase,
    request: Request,
    response: Response,
    user: User,
    two_step: bool = False,
    kiosk_id: str | None = None,
    demo_org_id: str | None = None,
) -> UserSession:
    ttl = KIOSK_TTL if kiosk_id else DEMO_TTL if demo_org_id else ADMIN_TTL if user.role == "admin" else USER_TTL
    token = new_token()
    session = UserSession(
        user_id=user.id,
        token_hash=hash_token(token),
        two_step=two_step,
        expires_at=now() + ttl,
        ip=client_ip(request),
        user_agent=(request.headers.get("user-agent") or "")[:300] or None,
        kiosk_id=kiosk_id,
        demo_org_id=demo_org_id,
    )
    await db[SESSIONS].insert_one(session.to_mongo())
    set_cookie(response, SESSION_COOKIE, token, ttl)
    await mark_active(db, user.id)
    return session


async def mark_active(db: AsyncDatabase, user_id: str) -> None:
    """users.last_active_at, at most once a day (Vetting Trust: erase after inactivity counts from it), and
    users.active_days: the IST days this person used the site, the last ACTIVE_DAYS_KEPT only (dates, nothing else;
    Admin → Daily report's "Active 3+ days a week"). Each is written once a day at most (the filters skip the rest)."""
    t = now()
    await db[USERS].update_one(
        {"_id": user_id, "$or": [{"last_active_at": {"$lt": t - ACTIVE_EVERY}}, {"last_active_at": None}]},
        {"$set": {"last_active_at": t}},
    )
    day = ist_day(t)
    await db[USERS].update_one(
        {"_id": user_id, "active_days": {"$ne": day}},
        {"$push": {"active_days": {"$each": [day], "$slice": -ACTIVE_DAYS_KEPT}}},
    )


async def load_session(
    db: AsyncDatabase, request: Request, response: Response, overlay: bool = True
) -> tuple[UserSession, User] | None:
    """The signed-in browser. With overlay (the default), an admin who opened a view (app/auth/views.py) is answered as
    that view's person; overlay=False always gives the admin's own session (the view endpoints)."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    session = UserSession.load(
        await db[SESSIONS].find_one({"token_hash": hash_token(token), "revoked_at": None, "expires_at": {"$gt": now()}})
    )
    if session is None:
        return None
    user = User.load(await db[USERS].find_one({"_id": session.user_id, "disabled_at": None}))
    if user is None:
        return None
    if user.role == "admin" and (user.admin_removed_at or access_ended(user.admin_access_until, now())):
        # Team and access (PR U2): checked on every request. Past the "access until" moment the admin is switched
        # off, signed out everywhere and logged (once); the automation pass does the same for those who are away.
        from app.admin.team import end_access

        await end_access(db, user.id)
        return None
    if session.kiosk_id:  # a kiosk sign-in ends with the kiosk (revoked or expired) and is never extended
        k = await db[KIOSKS].find_one({"_id": session.kiosk_id}, {"revoked_at": 1, "expires_at": 1})
        if not k or k.get("revoked_at") or k["expires_at"] <= now():
            return None
        return session, user
    if overlay and user.role == "admin" and session.two_step and request.cookies.get("nm7_view"):
        from app.auth.views import overlay as view_overlay

        acting = await view_overlay(db, request, session, user)
        if acting:
            return acting
    if user.role != "admin" and now() - session.last_seen_at > SLIDE_AFTER:
        session.last_seen_at = now()
        session.expires_at = now() + USER_TTL
        await db[SESSIONS].update_one(
            {"_id": session.id}, {"$set": {"last_seen_at": session.last_seen_at, "expires_at": session.expires_at}}
        )
        set_cookie(response, SESSION_COOKIE, token, USER_TTL)
        await mark_active(db, user.id)
    return session, user


async def revoke_all(db: AsyncDatabase, user_id: str, session: Session = None) -> None:
    await db[SESSIONS].update_many(
        {"user_id": user_id, "revoked_at": None}, {"$set": {"revoked_at": now()}}, session=session
    )
