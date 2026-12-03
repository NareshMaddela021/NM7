"""Integrations step E1: the API for the Google / Microsoft cards and the control centre on /me/integrations.

  POST   /api/me/integrations/oauth/{provider}/{kind}/start {consent}   → {url}: Google's / Microsoft's consent page
  GET    /api/public/integrations/oauth/{provider}/callback?code&state  back from the provider → /me/integrations
  DELETE /api/me/integrations/connections/{provider}/{kind}             disconnect: revoke, delete tokens and data
  POST   /api/me/integrations/connections/{provider}/mail/sync          "Sync now" (6 an hour)
  PUT    /api/me/integrations/settings {trackerSync?, calendarAuto?}
  GET    /api/me/integrations/interviews                                interview mails, for "Add to calendar"
  POST   /api/me/integrations/interviews/{id}/calendar {provider, start?, minutes?}   the person's tap
  POST   /api/me/integrations/tracker/{key}/not-selected | /dismiss    a mail said "not selected": the person decides
  GET    /api/me/integrations/activity?format=csv|json                  the activity log, as a file
  POST   /api/me/integrations/delete-all {confirm: "DELETE"}           revoke everything, erase all integration data

provider: google | microsoft; kind: mail | calendar. Everything answers 404 "coming soon" while Admin's switch for
that provider is off for the person (or the OAuth client isn't set up), except disconnecting, the activity download
and "Delete all", which always work.
"""

import csv
import io
import json
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import RedirectResponse, Response
from pydantic import Field

from app.audit import audit
from app.auth.deps import Auth, CustomerAuth, optional_auth
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import DB, INT_MAIL, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.integrations import appsync, calendar, mailbox, oauth
from app.integrations import connect as K
from app.me.service import ms
from app.trust import consent as C

router = APIRouter(prefix="/api/me/integrations", tags=["integrations"])
public = APIRouter(prefix="/api/public/integrations", tags=["integrations"])

Provider = Literal["google", "microsoft"]
Kind = Literal["mail", "calendar"]
CARD_KEYS = ("google", "microsoft", "control")
MAIN_SCOPE = {("google", "mail"): "gmail.readonly", ("google", "calendar"): "calendar.events",
              ("microsoft", "mail"): "mail.read", ("microsoft", "calendar"): "calendars.readwrite"}  # fmt: skip


# ---------- the cards (GET /api/me/integrations lists them; app/integrations/router.py) ----------


def _consent(purpose: str, site: dict[str, Any]) -> dict[str, str]:
    p = C.PURPOSES[purpose]
    return {"purpose": purpose, "title": p.title, "text": C.text_of(p, site)}


def _conn_out(conn: dict[str, Any] | None) -> dict[str, Any]:
    if not conn:
        return {"connected": False}
    return {
        "connected": True, "account": conn.get("account") or "", "status": conn.get("status") or "ok",
        "error": conn.get("error") or "", "connectedAt": ms(conn.get("connected_at")),
        "lastSyncAt": ms(conn.get("last_sync_at")), "lastSync": conn.get("last_sync") or None,
    }  # fmt: skip


async def provider_card(db, u: dict[str, Any], site: dict[str, Any], provider: str) -> dict[str, Any]:
    uid = u["_id"]
    conns = {k: await K.connection(db, uid, provider, k) for k in oauth.KINDS}
    usable = K.usable(site, u, provider)
    has_any = any(conns.values())
    status = "on" if has_any else "off" if usable else "soon"
    out: dict[str, Any] = {"key": provider, "status": status, "paused": has_any and not usable}
    if out["status"] == "soon":
        return out
    out |= {
        "connections": {k: _conn_out(conns[k]) for k in oauth.KINDS},
        "names": {k: K.NAMES[(provider, k)] for k in oauth.KINDS},
        "consents": {k: _consent(K.PURPOSE[(provider, k)], site) for k in oauth.KINDS},
        "keepDays": K.MAIL_DAYS,
        "removeAccessLink": oauth.MS_REMOVE_ACCESS if provider == "microsoft" else "",
    }
    return out


async def control_card(db, u: dict[str, Any], site: dict[str, Any]) -> dict[str, Any]:
    from app.integrations import address as A

    uid = u["_id"]
    conns = await K.connections(db, uid)
    usable = [p for p in oauth.PROVIDERS if K.usable(site, u, p)]
    if not usable and not conns:
        return {"key": "control", "status": "soon"}
    address_on = await A.is_on(db, uid)
    alias = await A.alias_of(db, uid) if address_on else None
    return {
        "key": "control",
        "status": "on",
        "connected": [
            {"provider": c["provider"], "kind": c["kind"], "name": K.NAMES[(c["provider"], c["kind"])], **_conn_out(c)}
            for c in sorted(conns, key=lambda c: (c["provider"], c["kind"]))
        ],  # fmt: skip
        "address": {"on": address_on, "address": A.full_address(alias["_id"]) if alias else ""},
        "settings": {
            "trackerSync": (s := await K.settings_of(db, uid))["tracker_sync"],
            "calendarAuto": s["calendar_auto"],
        },  # fmt: skip
        "calendars": [c["provider"] for c in conns if c["kind"] == "calendar"],
        "mails": await db[INT_MAIL].count_documents({"user_id": uid}),
        "suggestions": await appsync.suggestions(db, uid),
        "interviews": await calendar.interviews(db, uid) if conns else [],
    }


async def card(db, u: dict[str, Any], site: dict[str, Any], key: str) -> dict[str, Any]:
    return await control_card(db, u, site) if key == "control" else await provider_card(db, u, site, key)


async def _page(db, uid: str) -> dict[str, Any]:
    from app.integrations.router import page

    return await page(db, uid)


async def _need(db, uid: str, provider: str) -> None:
    if not await K.gate(db, uid, provider):
        raise ApiError(404, "not_available", "This is coming soon.")


# ---------- connecting ----------


class StartIn(CamelModel):
    consent: bool = False  # the person ticked the consent text shown for this connection


@router.post("/oauth/{provider}/{kind}/start")
async def start(provider: Provider, kind: Kind, body: StartIn, auth: CustomerAuth, db: DB) -> dict[str, str]:
    uid = auth.user.id
    await _need(db, uid, provider)
    if not body.consent and not await C.has(db, uid, K.PURPOSE[(provider, kind)]):
        raise ApiError(400, "consent_needed", "Please tick the box to agree first.")
    await rate_limit.check(db, f"intoauth:{uid}", [(10, timedelta(hours=1))])
    await rate_limit.record(db, f"intoauth:{uid}")
    state, verifier = await oauth.new_state(db, uid, provider, kind)
    await K.log_event(db, uid, "connect_started", provider, kind)
    return {"url": oauth.auth_url(provider, kind, state, verifier)}


def _back(**q: str) -> RedirectResponse:
    from urllib.parse import urlencode

    return RedirectResponse(f"{get_settings().site_url.rstrip('/')}/me/integrations?{urlencode(q)}", status_code=303)


def _granted(tokens: dict[str, Any], provider: str, kind: str) -> bool:
    """The person may untick a permission on the provider's page: the main one must be in what was granted."""
    got = str(tokens.get("scope") or "").lower().split()
    if not got:
        return True  # the provider did not say: the first read tells
    need = MAIN_SCOPE[(provider, kind)]
    return any(s == need or s.endswith("/" + need) for s in got)


@public.get("/oauth/{provider}/callback")
async def callback(
    provider: str,
    db: DB,
    auth: Annotated[Auth | None, Depends(optional_auth)],
    code: str = Query("", max_length=2000),
    state: str = Query("", max_length=300),
    error: str = Query("", max_length=200),
) -> RedirectResponse:
    if provider not in oauth.PROVIDERS:
        return _back(error="bad_provider")
    try:
        st = await oauth.take_state(db, state, provider, auth.user.id if auth else None)
    except oauth.OAuthError as e:
        return _back(error=e.code)
    uid, kind = st["user_id"], st["kind"]
    if error or not code:
        await K.log_event(db, uid, "connect_cancelled", provider, kind)
        return _back(error="cancelled")
    if not await K.gate(db, uid, provider):
        return _back(error="not_available")
    try:
        tokens = await oauth.exchange(provider, kind, code, st["verifier"])
    except oauth.OAuthError as e:
        await K.log_event(db, uid, "connect_failed", provider, kind, reason=e.code[:60])
        return _back(error="token")
    if not _granted(tokens, provider, kind):
        await oauth.revoke(provider, str(tokens.get("refresh_token") or tokens.get("access_token") or ""))
        await K.log_event(db, uid, "connect_failed", provider, kind, reason="permission_unticked")
        return _back(error="permission")
    await C.grant(db, uid, K.PURPOSE[(provider, kind)], "flow", age_gate=False)
    await K.save_connection(db, uid, provider, kind, tokens)
    if kind == "mail":
        u = await db[USERS].find_one({"_id": uid}, {"integrations.tracker_sync": 1}) or {}
        if "tracker_sync" not in (u.get("integrations") or {}):
            await K.set_settings(db, uid, tracker_sync=True)  # on by default with a mailbox; one tap turns it off
    await K.log_event(db, uid, "connected", provider, kind)
    await audit(db, uid, "integrations.connected", target=uid, data={"provider": provider, "kind": kind})
    return _back(connected=f"{provider}-{kind}")


@router.delete("/connections/{provider}/{kind}")
async def disconnect(provider: Provider, kind: Kind, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    got = await K.disconnect(db, uid, provider, kind)
    await audit(db, uid, "integrations.disconnected", target=uid, data={"provider": provider, "kind": kind, **got})
    return {**await _page(db, uid), "revoked": got["revoked"]}


@router.post("/connections/{provider}/mail/sync")
async def sync_now(provider: Provider, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await _need(db, uid, provider)
    conn = await K.connection(db, uid, provider, "mail")
    if not conn or not await C.has(db, uid, K.PURPOSE[(provider, "mail")]):
        raise ApiError(400, "not_connected", f"Connect {K.NAMES[(provider, 'mail')]} first.")
    await rate_limit.check(db, f"intsync:{uid}", [(6, timedelta(hours=1))], "You synced a lot just now. Try later.")
    await rate_limit.record(db, f"intsync:{uid}")
    got = await mailbox.sync(db, conn)
    return {**await _page(db, uid), "sync": got}


class SettingsIn(CamelModel):
    tracker_sync: bool | None = None
    calendar_auto: bool | None = None


@router.put("/settings")
async def put_settings(body: SettingsIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    if not any([await K.gate(db, uid, p) for p in oauth.PROVIDERS]):
        raise ApiError(404, "not_available", "This is coming soon.")
    await K.set_settings(db, uid, tracker_sync=body.tracker_sync, calendar_auto=body.calendar_auto)
    await K.log_event(db, uid, "settings", tracker_sync=body.tracker_sync, calendar_auto=body.calendar_auto)
    return await _page(db, uid)


# ---------- interviews → calendar ----------


@router.get("/interviews")
async def get_interviews(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return {"interviews": await calendar.interviews(db, auth.user.id)}


class CalendarIn(CamelModel):
    provider: Provider
    start: int | None = Field(None, ge=0)  # ms; empty: the time read from the mail
    minutes: int = Field(calendar.MINUTES, ge=15, le=480)


@router.post("/interviews/{sid}/calendar")
async def add_to_calendar(sid: str, body: CalendarIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    start = datetime.fromtimestamp(body.start / 1000, UTC) if body.start else None
    got = await calendar.add(db, uid, body.provider, sid[:80], start, body.minutes, by="tap")
    return {**got, "interviews": await calendar.interviews(db, uid)}


# ---------- "this mail says you were not selected": only the person's tap marks it ----------


@router.post("/tracker/{key}/not-selected")
async def not_selected(key: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    if not await appsync.confirm_not_selected(db, auth.user.id, key[:40]):
        raise ApiError(404, "not_found", "Not found.")
    return await _page(db, auth.user.id)


@router.post("/tracker/{key}/dismiss")
async def dismiss(key: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    if not await appsync.dismiss(db, auth.user.id, key[:40]):
        raise ApiError(404, "not_found", "Not found.")
    return await _page(db, auth.user.id)


# ---------- the activity log and "Delete all" ----------


def _iso(v: Any) -> Any:
    return v.astimezone(UTC).isoformat() if isinstance(v, datetime) else v


@router.get("/activity")
async def activity(auth: CustomerAuth, db: DB, format: Literal["json", "csv"] = "json") -> Response:
    rows = [{"at": _iso(e.get("at")), "event": e.get("kind") or "", "provider": e.get("provider") or "",
             "what": e.get("what") or "", "details": {k: _iso(v) for k, v in (e.get("data") or {}).items()}}
            for e in await K.events(db, auth.user.id)]  # fmt: skip
    if format == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["at", "event", "provider", "what", "details"])
        for r in rows:
            w.writerow([r["at"], r["event"], r["provider"], r["what"], json.dumps(r["details"], sort_keys=True)])
        body, media, ext = buf.getvalue(), "text/csv; charset=utf-8", "csv"
    else:
        body, media, ext = json.dumps({"events": rows}, indent=1), "application/json", "json"
    return Response(body, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="nm7-integrations-activity.{ext}"',
                             "Cache-Control": "no-store"})  # fmt: skip


class DeleteAllIn(CamelModel):
    confirm: str = Field("", max_length=20)


@router.post("/delete-all")
async def delete_all(body: DeleteAllIn, request: Request, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.auth.sessions import client_ip

    if body.confirm.strip().upper() != "DELETE":
        raise ApiError(400, "confirm_needed", "Type DELETE to confirm.")
    uid = auth.user.id
    got = await K.delete_all(db, uid)
    await audit(db, uid, "integrations.delete_all", target=uid, data=got, ip=client_ip(request))
    return {**await _page(db, uid), "deleted": got}
