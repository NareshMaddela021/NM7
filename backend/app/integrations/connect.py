"""Integrations step E1: connecting Gmail / Outlook (read-only, job mail only) and Google / Outlook calendar.

Four connections, each with its own consent purpose (DPDP), its own OAuth grant (app/integrations/oauth.py) and its
own off switch per provider (Admin → Settings → Integrations: google_on, microsoft_on; OFF by default, only the
listed testers see them, everyone else "Coming soon"):

  gmail_read        Gmail, read-only               job mails kept 180 days ("gmail_mail")
  outlook_read      Outlook mail, read-only        job mails kept 180 days ("outlook_mail")
  google_calendar   Google Calendar                the record of interviews added ("google_calendar_events")
  outlook_calendar  Outlook calendar               the record of interviews added ("outlook_calendar_events")

Disconnecting is withdrawing that consent: the tokens are revoked (Google) and deleted, and that connection's data is
deleted now (retention.erase_purpose and the hooks below). The same hooks run when the account is erased
(app/me/erase.py → retention.erase_user). "Delete all integration data" does all of it at once, plus the activity log
and the Nm7 application address (step A).

The activity log (int_events) records what happened (connected, synced: how many kept / skipped, card moved, event
added, disconnected) with no mail text, kept 365 days ("integration_log") and downloadable as CSV or JSON.
"""

import logging
from datetime import timedelta
from typing import Any

from app.core.db import APPLICATIONS, INT_CALENDAR, INT_CONNECTIONS, INT_EVENTS, INT_MAIL, INT_OAUTH, USERS
from app.core.reviewer import is_reviewer
from app.core.security import decrypt
from app.core.time import now
from app.integrations import oauth
from app.trust import consent as C
from app.trust import retention as R

log = logging.getLogger("nm7.integrations")

MAIL_DAYS = 180
CAL_DAYS = 365
LOG_DAYS = 365
REFRESH_EARLY = timedelta(seconds=90)

NAMES = {("google", "mail"): "Gmail", ("google", "calendar"): "Google Calendar",
         ("microsoft", "mail"): "Outlook mail", ("microsoft", "calendar"): "Outlook calendar"}  # fmt: skip
PURPOSE = {("google", "mail"): "gmail_read", ("microsoft", "mail"): "outlook_read",
           ("google", "calendar"): "google_calendar", ("microsoft", "calendar"): "outlook_calendar"}  # fmt: skip
MAIL_TYPE = {"google": "gmail_mail", "microsoft": "outlook_mail"}
CAL_TYPE = {"google": "google_calendar_events", "microsoft": "outlook_calendar_events"}

_MAIL_TEXT = (
    "Nm7 connects to your {box} with read-only access. For each new mail we look only at who it is from. Mails from "
    "company job sites, hiring systems and the companies you applied to are kept, sorted (interview, task, offer and "
    "so on, with our rules and with AI only when the rules can't tell) and used to update your application tracker. "
    "Every other mail is skipped and nothing of it is stored. Nm7 never sends, deletes, labels or changes your mail "
    "and never opens links in it. We keep job mails for {days} days, then delete them. If you take this back, we "
    "disconnect {box}, cancel our access and delete the job mails now."
)
_CAL_TEXT = (
    "When you tap Add to calendar on an interview (or turn on adding them for you), Nm7 adds one event to your {cal} "
    "with the time, the company, a link to prepare and reminders. Nm7 does not read, change or delete your other "
    "events. If you take this back, we disconnect {cal} and cancel our access. Events already added stay in your "
    "calendar for you to keep or delete."
)

C.add_purpose(C.Purpose("gmail_read", "Gmail (read-only, job mail only)",
                        _MAIL_TEXT.replace("{box}", "Gmail"), 1, "gmail_mail"))  # fmt: skip
C.add_purpose(C.Purpose("outlook_read", "Outlook mail (read-only, job mail only)",
                        _MAIL_TEXT.replace("{box}", "Outlook mail"), 1, "outlook_mail"))  # fmt: skip
C.add_purpose(C.Purpose("google_calendar", "Google Calendar (interviews you add)",
                        _CAL_TEXT.replace("{cal}", "Google Calendar"), 1))  # fmt: skip
C.add_purpose(C.Purpose("outlook_calendar", "Outlook calendar (interviews you add)",
                        _CAL_TEXT.replace("{cal}", "Outlook calendar"), 1))  # fmt: skip


# ---------- retention: job mails 180 days, the record of calendar events, the activity log ----------


def _cleaner(coll: str, provider: str | None, field: str):
    async def clean(db, cutoff, cap: int) -> int:
        q: dict[str, Any] = {field: {"$lt": cutoff}}
        if provider:
            q["provider"] = provider
        ids = [d["_id"] async for d in db[coll].find(q, {"_id": 1}).limit(cap)]
        n = 0
        for i in range(0, len(ids), R.BATCH):
            n += (await db[coll].delete_many({"_id": {"$in": ids[i : i + R.BATCH]}, **q})).deleted_count
        return n

    return clean


def _eraser(coll: str, provider: str):
    async def erase(db, uid: str) -> int:
        return (await db[coll].delete_many({"user_id": uid, "provider": provider})).deleted_count

    return erase


for _p, _box in (("google", "Gmail"), ("microsoft", "Outlook mail")):
    R.register(R.DataType(MAIL_TYPE[_p], f"Job mails read from your {_box}", MAIL_DAYS, 30, MAIL_DAYS,
                          clean=_cleaner(INT_MAIL, _p, "received_at"), erase=_eraser(INT_MAIL, _p),
                          purpose=PURPOSE[(_p, "mail")],
                          note="Deleted by the daily job, or at once when the mailbox is disconnected"))  # fmt: skip
for _p, _cal in (("google", "Google Calendar"), ("microsoft", "Outlook calendar")):
    R.register(R.DataType(CAL_TYPE[_p], f"Interviews added to your {_cal} (our record)", CAL_DAYS, 30, 730,
                          clean=_cleaner(INT_CALENDAR, _p, "created_at"), erase=_eraser(INT_CALENDAR, _p),
                          purpose=PURPOSE[(_p, "calendar")],
                          note="Our record only; the events stay in the person's calendar"))  # fmt: skip
R.register(R.DataType("integration_log", "Integrations activity log", LOG_DAYS, 30, 730, collection=INT_EVENTS,
                      field="at", note="No mail text, only what happened and counts"))  # fmt: skip


def _hook(provider: str, kind: str):
    async def disconnect_hook(db, uid: str) -> int:
        """The consent taken back (or the account erased): revoke and delete this connection's tokens."""
        return (await drop_connection(db, uid, provider, kind))[0]

    disconnect_hook.__name__ = f"disconnect_{provider}_{kind}"
    return disconnect_hook


for (_p, _k), _purpose in PURPOSE.items():
    R.on_withdraw(_purpose)(_hook(_p, _k))


# ---------- the switches ----------


def switch(site: dict[str, Any]) -> dict[str, Any]:
    return site.get("integrations") or {}


def allowed(site: dict[str, Any], user: dict[str, Any] | None, provider: str) -> bool:
    """Admin's switch for this provider is on, or the person is a listed tester. Demo and reviewer accounts never."""
    if not user or user.get("demo") or is_reviewer(user) or provider not in oauth.PROVIDERS:
        return False
    sw = switch(site)
    if sw.get(f"{provider}_on"):
        return True
    email = str(user.get("email_lc") or user.get("email") or "").lower()
    return bool(email) and email in {str(e).lower() for e in sw.get("testers") or []}


def usable(site: dict[str, Any], user: dict[str, Any] | None, provider: str) -> bool:
    """Allowed and the OAuth client is set up on this server (else "Coming soon")."""
    return allowed(site, user, provider) and oauth.configured(provider)


# ---------- the activity log ----------


async def log_event(db, uid: str, kind: str, provider: str = "", what: str = "", **data: Any) -> None:
    await db[INT_EVENTS].insert_one({"user_id": uid, "at": now(), "kind": kind, "provider": provider, "what": what,
                                     "data": {k: v for k, v in data.items() if v is not None}})  # fmt: skip


async def events(db, uid: str, limit: int = 5000) -> list[dict[str, Any]]:
    return await db[INT_EVENTS].find({"user_id": uid}, {"_id": 0, "user_id": 0}).sort("at", -1).to_list(limit)


# ---------- connections ----------


async def connection(db, uid: str, provider: str, kind: str) -> dict[str, Any] | None:
    return await db[INT_CONNECTIONS].find_one({"user_id": uid, "provider": provider, "kind": kind})


async def connections(db, uid: str) -> list[dict[str, Any]]:
    return await db[INT_CONNECTIONS].find({"user_id": uid}).to_list(10)


async def save_connection(db, uid: str, provider: str, kind: str, tokens: dict[str, Any]) -> dict[str, Any]:
    t = now()
    old = await connection(db, uid, provider, kind)
    sets = {
        **oauth.sealed(tokens, (old or {}).get("refresh_enc")),
        "account": oauth.account_of(tokens) or (old or {}).get("account") or "",
        "scopes": oauth.SCOPES[(provider, kind)],
        "status": "ok",
        "error": "",
        "connected_at": t,
    }
    await db[INT_CONNECTIONS].update_one(
        {"user_id": uid, "provider": provider, "kind": kind},
        {"$set": sets, "$setOnInsert": {"user_id": uid, "provider": provider, "kind": kind}},
        upsert=True,
    )
    return await connection(db, uid, provider, kind) or {}


async def access_token(db, conn: dict[str, Any]) -> str | None:
    """A working access token, refreshed when it is about to expire. None when the provider no longer accepts the
    refresh token (the person removed access, or it expired): the connection says "Reconnect"."""
    exp = conn.get("expires_at")
    if conn.get("access_enc") and exp and exp > now() + REFRESH_EARLY:
        return decrypt(conn["access_enc"])
    if not conn.get("refresh_enc"):
        await _mark(db, conn, "expired", "no_refresh_token")
        return None
    try:
        tokens = await oauth.refresh(conn["provider"], conn["kind"], decrypt(conn["refresh_enc"]))
    except oauth.OAuthError as e:
        if e.code in ("network", "not_configured"):
            await _mark(db, conn, "error", e.code)
        else:
            await _mark(db, conn, "expired", e.code)
        return None
    sets = oauth.sealed(tokens, conn.get("refresh_enc"))
    await db[INT_CONNECTIONS].update_one({"_id": conn["_id"]}, {"$set": {**sets, "status": "ok", "error": ""}})
    conn.update(sets)
    await log_event(db, conn["user_id"], "token_refreshed", conn["provider"], conn["kind"])
    return tokens["access_token"]


async def _mark(db, conn: dict[str, Any], status: str, error: str) -> None:
    await db[INT_CONNECTIONS].update_one({"_id": conn["_id"]}, {"$set": {"status": status, "error": error[:60]}})
    if conn.get("status") != status:
        await log_event(db, conn["user_id"], f"connection_{status}", conn["provider"], conn["kind"], reason=error[:60])
    conn["status"] = status


async def drop_connection(db, uid: str, provider: str, kind: str) -> tuple[int, bool]:
    """Revoke (Google) and delete one connection's tokens. → (1 when there was one, revoked at the provider). Writes
    nothing to the activity log (it also runs while an account is erased)."""
    conn = await connection(db, uid, provider, kind)
    await db[INT_OAUTH].delete_many({"user_id": uid, "provider": provider, "kind": kind})
    if not conn:
        return 0, False
    revoked = False
    for field in ("refresh_enc", "access_enc"):  # revoking the refresh token also ends its access tokens
        if conn.get(field):
            try:
                revoked = await oauth.revoke(provider, decrypt(conn[field])) or revoked
            except Exception:  # noqa: BLE001 — a token that can't be read or a provider error never keeps it stored
                log.warning("integrations: revoking a %s token failed", provider)
            if revoked:
                break
    await db[INT_CONNECTIONS].delete_one({"_id": conn["_id"]})
    return 1, revoked


async def disconnect(db, uid: str, provider: str, kind: str, channel: str = "settings") -> dict[str, Any]:
    """Disconnect = take the consent back: tokens revoked and deleted, this connection's data deleted now."""
    had, revoked = await drop_connection(db, uid, provider, kind)
    got = await C.withdraw(db, uid, PURPOSE[(provider, kind)], channel)  # deletes the data (the hook finds no tokens)
    deleted = int(got.get("deleted") or 0)
    await log_event(db, uid, "disconnected", provider, kind, revoked=revoked, had=bool(had), deleted=deleted)
    return {"deleted": deleted, "revoked": revoked}


async def delete_all(db, uid: str) -> dict[str, int]:
    """ "Delete all integration data": every connection revoked and deleted, every integration consent taken back,
    the job mails, calendar records and the activity log deleted, the Nm7 application address turned off (its mails
    deleted), and the mail notes on tracker cards removed (the cards themselves are the person's tracker and stay)."""
    from app.integrations import address as A

    out: dict[str, int] = {}
    for (p, k), purpose in PURPOSE.items():
        if await C.has(db, uid, purpose) or await connection(db, uid, p, k):
            out[purpose] = int((await C.withdraw(db, uid, purpose, "settings")).get("deleted") or 0)
        await drop_connection(db, uid, p, k)
    if await C.has(db, uid, A.PURPOSE) or await A.is_on(db, uid):
        out["address"] = await A.turn_off(db, uid)
    out["mail"] = (await db[INT_MAIL].delete_many({"user_id": uid})).deleted_count
    out["calendar"] = (await db[INT_CALENDAR].delete_many({"user_id": uid})).deleted_count
    out["oauth"] = (await db[INT_OAUTH].delete_many({"user_id": uid})).deleted_count
    out["connections"] = (await db[INT_CONNECTIONS].delete_many({"user_id": uid})).deleted_count
    marked = {"user_id": uid, "mail_sync": {"$exists": True}}
    out["cards"] = (await db[APPLICATIONS].update_many(marked, {"$unset": {"mail_sync": ""}})).modified_count
    await db[USERS].update_one({"_id": uid}, {"$unset": {"integrations": ""}})
    out["log"] = (await db[INT_EVENTS].delete_many({"user_id": uid})).deleted_count
    return out


# ---------- per-person settings ----------


async def settings_of(db, uid: str) -> dict[str, bool]:
    u = await db[USERS].find_one({"_id": uid}, {"integrations": 1}) or {}
    s = u.get("integrations") or {}
    return {"tracker_sync": bool(s.get("tracker_sync")), "calendar_auto": bool(s.get("calendar_auto"))}


async def set_settings(db, uid: str, **values: bool) -> None:
    sets = {f"integrations.{k}": bool(v) for k, v in values.items() if v is not None}
    if sets:
        await db[USERS].update_one({"_id": uid}, {"$set": sets})


async def gate(db, uid: str, provider: str) -> bool:
    """May this person use this provider right now (Admin's switch or a tester, and the OAuth client is set up)?"""
    from app.site import get_site

    u = await db[USERS].find_one({"_id": uid}, {"email": 1, "email_lc": 1, "demo": 1, "role": 1, "disabled_at": 1})
    return bool(u) and not u.get("disabled_at") and usable(await get_site(db), u, provider)
