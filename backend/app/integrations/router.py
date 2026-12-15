"""Integrations page API (/me/integrations).

  GET    /api/me/integrations                  every card's state (the address card is live; the others "soon")
  POST   /api/me/integrations/address {consent}   turn the Nm7 application address on (the consent ticked)
  DELETE /api/me/integrations/address          turn it off: no more mail at once, its mails deleted
  GET    /api/me/integrations/address/mails    the newest mails the address got
  /api/me/integrations/platforms/...          the Job platforms card (app/integrations/platforms.py)

Cards are a small registry (CARDS): later steps add a card here and its own module, and the page draws whatever the
API lists, in this order.
"""

from typing import Any

from fastapi import APIRouter

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.core.db import DB, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.integrations import address as A
from app.integrations import boards as B
from app.integrations import control as E1
from app.integrations import platforms as P
from app.integrations import profile_import, smart_reply
from app.site import get_site
from app.trust import consent as C

router = APIRouter(prefix="/api/me/integrations", tags=["integrations"])
router.include_router(smart_reply.router)  # step E2 (I9): "Draft a reply" in the Replies inbox
router.include_router(profile_import.router)  # step E2 (I10): Profile import

# key → (title, one line). "soon" cards show "Coming soon" and no buttons until a later step makes them live.
# ruff: noqa: E501
CARDS: list[tuple[str, str, str]] = [
    ("address", "Nm7 application address", "Your own address for company job sites. Their mails come to Nm7 and to your email."),
    ("site_password", "Your login for company job sites", "One email and one password you choose for company job sites, kept locked and only for you to use."),
    ("chrome_helper", "Chrome helper", "The Nm7 Apply helper fills forms on your screen. You check and press Submit."),
    ("platforms", "Job platforms", "Naukri, Foundit, Hirist, IIMjobs, Instahyre: paste a job, get an apply kit, track it."),
    ("sources", "Job sources", "Choose where Nm7 looks for jobs for you."),
    ("google", "Gmail and Google Calendar", "Read-only, job mail only: updates your tracker. Add interviews to your calendar with one tap."),
    ("microsoft", "Outlook mail and calendar", "Read-only, job mail only: updates your tracker. Add interviews to your calendar with one tap."),
    ("control", "Control centre", "What is connected, the last sync, your activity log, and delete it all in one tap."),
    ("profile_import", "Profile import", "Fill your resume from your LinkedIn PDF, a Naukri file or your public GitHub. You check every change first."),
    ("smart_reply", "Draft replies", "Get a short draft answer to a company's mail in your Replies. You edit it and tap Send."),
]  # fmt: skip

USER_FIELDS = {"name": 1, "email": 1, "email_lc": 1, "email_verified_at": 1, "demo": 1, "role": 1, "disabled_at": 1,
               "email_bounced": 1}  # fmt: skip


async def _user(db, uid: str) -> dict[str, Any]:
    u = await db[USERS].find_one({"_id": uid}, USER_FIELDS)
    if not u:
        raise ApiError(404, "not_found", "Not found.")
    return u


async def address_card(db, u: dict[str, Any], site: dict[str, Any]) -> dict[str, Any]:
    p = C.PURPOSES[A.PURPOSE]
    uid = u["_id"]
    on = await A.is_on(db, uid)
    alias = await A.alias_of(db, uid)
    if not A.allowed(site, u):
        status = "soon"  # Admin's switch is off (or a demo account): "Coming soon", no buttons
    elif A.server_off() and not on:
        status = "soon"  # the mail server settings aren't there yet (Admin → Auto Apply → Email channel)
    else:
        status = "on" if on else "off"
    return {
        "key": "address",
        "status": status,
        "on": on,
        "address": A.full_address(alias["_id"]) if on and alias else "",
        "emailConfirmed": bool(u.get("email_verified_at")),
        "forwardTo": u.get("email") or "",
        "consent": {"purpose": A.PURPOSE, "title": p.title, "text": C.text_of(p, site)},
        "keepDays": A.keep_days(site),
        "mails": await A.recent(db, uid) if status != "soon" or on else [],
    }


async def page(db, uid: str) -> dict[str, Any]:
    site = await get_site(db)
    u = await _user(db, uid)
    out = []
    for key, title, line in CARDS:
        card: dict[str, Any] = {"key": key, "status": "soon"}
        if key == "address":
            card = await address_card(db, u, site)
        elif key == "sources":
            card = await B.card(db, site)  # I6: public company job boards (live counts)
        elif key == "platforms":
            card = await P.card(db, u, site)
        elif key in ("site_password", "chrome_helper"):  # step B (app/integrations/site_password_api.py)
            from app.integrations import site_password_api as SPA

            card = await (SPA.password_card if key == "site_password" else SPA.helper_card)(db, u, site)
        elif key in E1.CARD_KEYS:  # step E1: Google, Microsoft and the control centre (app/integrations/control.py)
            card = await E1.card(db, u, site, key)
        elif key == "smart_reply":
            card = {"key": key, **await smart_reply.state(db, u["_id"], site)}
        elif key == "profile_import":
            card = {"key": key, **await profile_import.state(db, u["_id"], site)}
        out.append({**card, "title": title, "line": line})
    return {"cards": out}


@router.get("")
async def get_page(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await page(db, auth.user.id)


class AddressIn(CamelModel):
    consent: bool = False  # the person ticked the text shown on the card


@router.post("/address")
async def address_on(body: AddressIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    u = await _user(db, uid)
    site = await get_site(db)
    if not A.allowed(site, u) or A.server_off():
        raise ApiError(404, "not_available", "This is coming soon.")
    if not u.get("email_verified_at"):
        raise ApiError(400, "email_not_confirmed", "Please confirm your email first, so mails can be forwarded to it.")
    if not await C.has(db, uid, A.PURPOSE) and not body.consent:
        raise ApiError(400, "consent_needed", "Please tick the box to agree first.")
    await A.turn_on(db, u)
    await audit(db, uid, "integrations.address_on", target=uid)
    return await page(db, uid)


@router.delete("/address")
async def address_off(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    deleted = await A.turn_off(db, uid)
    await audit(db, uid, "integrations.address_off", target=uid, data={"deleted": deleted})
    return await page(db, uid)


@router.get("/address/mails")
async def address_mails(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return {"mails": await A.recent(db, auth.user.id)}
