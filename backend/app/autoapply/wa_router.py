# ruff: noqa: E501  (dense response lines)
"""WhatsApp updates endpoints (app/autoapply/wa.py). The person's are 404 while the Admin switch is OFF.

Candidate (signed in, Auto Apply 2.0):
  GET    /api/me/whatsapp-updates                   on / off, the consent text, the proved number (masked), language,
                                                    quiet hours, the daily cap, a Stop they sent
  POST   /api/me/whatsapp-updates/code {phone?, lang, consent}   agree (the consent box) and send a 6-digit code to
                                                    the number over WhatsApp (the existing one-time code store)
  POST   /api/me/whatsapp-updates/verify {code}     the code from WhatsApp: the number is proved, updates are on
  PUT    /api/me/whatsapp-updates {on, lang}        turn off / on again (on again after a Stop is opting back in)
  DELETE /api/me/whatsapp-updates/consent           take the consent back: updates stop, the message texts are deleted
Admin (permission "settings"):
  GET    /api/admin/whatsapp-updates                the switch, the cap, provider readiness (keys set / not set),
                                                    counts (people on, stopped, messages and taps today / 30 days),
                                                    the templates to submit
  PUT    /api/admin/whatsapp-updates {on, perDay}
Taps come through the calling agent's signed webhook (/api/public/trust/agent/whatsapp), see wa.on_inbound.
"""

from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.service import CODE_SEND_RULES, check_code, issue_code
from app.auth.sessions import client_ip
from app.autoapply import access
from app.autoapply import wa as W
from app.autoapply import wa_texts as T
from app.core import rate_limit
from app.core.db import DB, USERS, WA_UPDATE_PREFS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.site import get_site, save_site
from app.trust import consent as C
from app.trust.agent import providers as P
from app.trust.agent import service as S
from app.trust.agent.texts import LANGS

me = APIRouter(prefix="/api/me/whatsapp-updates", tags=["auto apply 2.0"])
admin = APIRouter(prefix="/api/admin/whatsapp-updates", tags=["auto apply 2.0 admin"])

NUMBER_RULES = [(3, timedelta(hours=1)), (6, timedelta(days=1))]  # codes to one number, whoever asks
NOT_FOUND = ApiError(404, "not_found", "Not found.")


def _mask(wa_id: str) -> str:
    return f"+91 •••••{wa_id[-5:]}" if wa_id else ""


async def _site_for(db, uid: str) -> dict[str, Any]:
    site = await get_site(db)
    if not W.is_on(site) or not await access.for_user(db, uid, site):
        raise NOT_FOUND
    return site


async def _user(db, uid: str) -> dict[str, Any]:
    return await db[USERS].find_one({"_id": uid}, W.USER_FIELDS) or {"_id": uid}


async def _out(db, u: dict[str, Any], site: dict[str, Any]) -> dict[str, Any]:
    p = await W.prefs(db, u)
    st = S.agent_settings(site)
    purpose = C.PURPOSES[W.PURPOSE]
    row = (await C.current(db, u["_id"])).get(W.PURPOSE)
    return {
        "on": p["on"] and bool(p["verified_at"]), "consent": C.status_of(row, purpose), "consentTitle": purpose.title,
        "consentText": C.text_of(purpose, site), "phone": _mask(p["wa_id"]), "pending": _mask(p["pending_wa_id"]),
        "profilePhone": _mask(S.wa_id(u.get("phone"))), "verifiedAt": ms(p["verified_at"]), "optedOutAt": ms(p["opt_out_at"]),
        "lang": p["lang"], "langs": [{"key": k, "label": v} for k, v in LANGS.items()],
        "quiet": {"from": st["quiet_from"], "to": st["quiet_to"]}, "perDay": int(W.settings(site)["per_day"]),
    }  # fmt: skip


@me.get("")
async def my_updates(db: DB, auth: CustomerAuth) -> dict[str, Any]:
    site = await _site_for(db, auth.user.id)
    return await _out(db, await _user(db, auth.user.id), site)


class CodeIn(CamelModel):
    phone: str = Field("", max_length=30)  # empty: the number in the profile
    lang: Literal["en", "hi", "te"] = "en"
    consent: bool = False  # the person ticked the consent text shown next to the button


@me.post("/code")
async def send_code(body: CodeIn, request: Request, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid = auth.user.id
    site = await _site_for(db, uid)
    u = await _user(db, uid)
    number = S.wa_id(body.phone or u.get("phone"))
    if not number:
        raise ApiError(400, "invalid_phone", "Enter a 10-digit mobile number that has WhatsApp.")
    if not await C.has(db, uid, W.PURPOSE):
        if not body.consent:
            raise ApiError(400, "consent_needed", "Please agree to WhatsApp updates first (tick the box).")
        await C.grant(db, uid, W.PURPOSE, "flow", age_gate=False)
    if S.whatsapp_for(site, u) is None:
        raise ApiError(409, "no_provider", "WhatsApp isn’t connected yet. Please try again later.")
    await rate_limit.check(
        db, f"wa-code:{uid}", CODE_SEND_RULES, "Please wait a minute before asking for another code."
    )
    await rate_limit.check(
        db, f"wa-code-to:{number}", NUMBER_RULES, "Too many codes to this number. Please try again later."
    )
    await rate_limit.record(db, f"wa-code:{uid}", f"wa-code-to:{number}")
    code = await issue_code(db, auth.user, W.OTP_PURPOSE, client_ip(request))
    if not await W.send_code(db, u, site, number, body.lang, code):
        raise ApiError(502, "not_sent", "We couldn’t send the code on WhatsApp. Check the number and try again.")
    return await _out(db, u, site)


class VerifyIn(CamelModel):
    code: str = Field(min_length=4, max_length=10)


@me.post("/verify")
async def verify(body: VerifyIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid = auth.user.id
    site = await _site_for(db, uid)
    u = await _user(db, uid)
    p = await W.prefs(db, u)
    if not p["pending_wa_id"]:
        raise ApiError(400, "no_code", "Ask for a code first.")
    if not await check_code(db, auth.user, W.OTP_PURPOSE, body.code):
        raise ApiError(400, "invalid_code", "That code is wrong or expired.")
    await W.verified(db, u, p)
    return await _out(db, u, site)


class PrefsIn(CamelModel):
    on: bool
    lang: Literal["en", "hi", "te"] = "en"


@me.put("")
async def set_updates(body: PrefsIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid = auth.user.id
    site = await _site_for(db, uid)
    u = await _user(db, uid)
    p = await W.prefs(db, u)
    if body.on and (not p["verified_at"] or not p["wa_id"] or not await C.has(db, uid, W.PURPOSE)):
        raise ApiError(409, "not_verified", "Prove your number with a code first.")
    sets: dict[str, Any] = {"on": body.on, "lang": body.lang}
    if body.on:
        sets["opt_out_at"] = None  # turning it on again is opting back in after a Stop
    await W.set_prefs(db, uid, **sets)
    await audit(db, uid, "wa_updates.prefs", target=uid, data=sets)
    return await _out(db, u, site)


@me.delete("/consent")
async def take_back(db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid = auth.user.id
    site = await _site_for(db, uid)
    got = await C.withdraw(db, uid, W.PURPOSE, "settings")
    return {**(await _out(db, await _user(db, uid), site)), "deleted": got["deleted"]}


# --- Admin ---------------------------------------------------------------------------------------------------------------


async def _admin_out(db) -> dict[str, Any]:
    site = await get_site(db)
    st = W.settings(site)
    t = now()
    key = S.agent_settings(site)["whatsapp_provider"]
    prov = P.whatsapp_providers().get(key) or P.whatsapp_providers()["mock"]
    return {
        "on": bool(st["on"]), "perDay": int(st["per_day"]),
        "provider": {"key": prov.key, "label": prov.label, "test": prov.test, "ready": prov.ready(), "keys": prov.keys()},
        "people": {
            "on": await db[WA_UPDATE_PREFS].count_documents({"on": True, "verified_at": {"$ne": None}}),
            "verified": await db[WA_UPDATE_PREFS].count_documents({"verified_at": {"$ne": None}}),
            "stopped": await db[WA_UPDATE_PREFS].count_documents({"on": False, "opt_out_at": {"$ne": None}}),
        },
        "today": await W.counts(db, t - timedelta(days=1)), "d30": await W.counts(db, t - timedelta(days=30)),
        "templates": [{"name": n, "category": x["category"], "vars": [v for v, _ in x["vars"]], "samples": [s for _, s in x["vars"]],
                       "body": x["body"], "buttons": x["buttons"]} for n, x in T.TEMPLATES.items()],
        "webhook": "/api/public/trust/agent/whatsapp",
    }  # fmt: skip


@admin.get("")
async def admin_overview(db: DB, _: AdminAuth("settings")) -> dict[str, Any]:
    return await _admin_out(db)


class AdminIn(CamelModel):
    on: bool
    per_day: int = Field(3, ge=1, le=5)


@admin.put("")
async def admin_settings(body: AdminIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    old = W.settings(await get_site(db))
    new = {"on": body.on, "per_day": body.per_day}
    if new != {k: old[k] for k in new}:
        await save_site(db, {"wa_updates": new})
        await audit(
            db,
            auth.user.id,
            "wa_updates.settings",
            target="site",
            data={"from": {k: old[k] for k in new}, "to": new},
            ip=client_ip(request),
        )
    return await _admin_out(db)
