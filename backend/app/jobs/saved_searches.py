"""PR C: saved searches on /jobs and their daily alert email.

  GET    /api/me/saved-searches                 my saved searches (at most MAX), and the alert consent's text
  POST   /api/me/saved-searches {query, name?, alert?, consent?}
  PATCH  /api/me/saved-searches/{id} {name?, alert?, consent?}
  DELETE /api/me/saved-searches/{id}
  POST   /api/public/jobs/stop-search-alerts {token}   the email's "Stop these emails" link (no sign-in)

A saved search keeps only the search's URL values (the words and filters, as on the address bar), so opening it is
the same link. Its alert emails new exact matches (posted since the last run, never the same job twice) once a day at
most for all of a person's searches together; no new jobs, no email.

Consent (DPDP): the alert emails are their own purpose, "job_search_alerts", agreed to with the alert's first switch
(the text is shown next to it). Taking it back (Privacy & consent, or the email's link) turns every alert off. The
saved searches themselves are kept RETENTION days after they were last saved or changed (Admin can change it,
30–730) and removed with the account.

Channels: email now. WhatsApp later: notify_whatsapp is the hook (it sends nothing yet), and a saved search asking for
it is refused until it is ready.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from html import escape
from typing import Any
from urllib.parse import parse_qs, urlencode

from fastapi import APIRouter, Request
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import DB, SAVED_SEARCHES, USERS
from app.core.email import Email, Mailer, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import keyed_hash, same
from app.core.time import IST, now
from app.jobs import search as S
from app.jobs.titles import display_title
from app.me.service import ms
from app.trust import consent as C
from app.trust import retention as R

log = logging.getLogger("nm7.jobs")

me = APIRouter(prefix="/api/me/saved-searches", tags=["job search"])
public = APIRouter(prefix="/api/public/jobs", tags=["job search"])

MAX = 10
PER_SEARCH = 5  # jobs per search in one email
BATCH = 300  # people per pass
SEEN = 300  # job ids remembered per search (never sent twice)
LOOKBACK = timedelta(days=2)  # a first run (or a long pause) looks this far back at most
PURPOSE = "job_search_alerts"
CHANNELS = ("email",)  # "whatsapp" later (notify_whatsapp)
UNSUB_RULES = [(30, timedelta(hours=1))]
STYLE = "font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5;color:#111"

C.add_purpose(C.Purpose(PURPOSE, "Emails with new jobs for my saved searches",
    "When you turn on an alert for a saved search, we use the search (its words and filters) and your email address to "
    "send you new jobs that match it, at most once a day and only when there are new ones. We keep your saved searches "
    "for {days} days after you last change them, then delete them. If you take this back, every alert stops now; "
    "your saved searches stay until you delete them.", 1, "saved_searches"))  # fmt: skip
R.register(R.DataType("saved_searches", "Saved job searches (words, filters and alert)", 365, 30, 730, SAVED_SEARCHES,
                      field="updated_at",
                      note="Deleted by the daily job a year after the last change, or with the account"))  # fmt: skip


@R.on_withdraw(PURPOSE)
async def _alerts_off(db, uid: str) -> int:
    r = await db[SAVED_SEARCHES].update_many({"user_id": uid, "alert": True}, {"$set": {"alert": False}})
    return r.modified_count


# --- the searches ---------------------------------------------------------------------------------------------------


def params_of(query: str) -> dict[str, str]:
    """A search's URL query ("q=data+analyst&city=Pune") as its kept values (unknown keys dropped)."""
    raw = parse_qs(str(query or "").lstrip("?")[:1500], keep_blank_values=False)
    return S.clean_params({k: v for k, v in raw.items()})


def query_of(p: dict[str, str]) -> str:
    return urlencode([(k, p[k]) for k in S.PARAMS if p.get(k)])


def name_for(p: dict[str, str]) -> str:
    """ "Data analyst · Hyderabad, Pune · Fresher" from the values (the person can rename it)."""
    parts = [p["q"][:1].upper() + p["q"][1:]] if p.get("q") else []
    if p.get("city"):
        parts.append(p["city"].replace(",", ", ").replace("remote", "Remote"))
    if p.get("experience"):
        from app.jobs.model import EXPERIENCE

        parts.append(", ".join(EXPERIENCE.get(x, x) for x in p["experience"].split(",")))
    return " · ".join(parts)[:80] or "All jobs"


def out(s: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": s["_id"],
        "name": s["name"],
        "query": query_of(s["params"]),
        "alert": bool(s.get("alert")),
        "channels": s.get("channels") or ["email"],
        "createdAt": ms(s.get("created_at")),
        "lastSentAt": ms(s.get("alert_sent_at")),
    }


class SearchIn(CamelModel):
    query: str = Field("", max_length=1500)
    name: str = Field("", max_length=80)
    alert: bool = False
    consent: bool = False  # the person ticked the consent text shown next to the alert switch
    channels: list[str] = Field(default_factory=lambda: ["email"], max_length=2)


class SearchPatch(CamelModel):
    name: str | None = Field(None, max_length=80)
    alert: bool | None = None
    consent: bool = False
    channels: list[str] | None = Field(None, max_length=2)


def _channels(v: list[str] | None) -> list[str]:
    v = list(dict.fromkeys(v or ["email"]))
    if "whatsapp" in v:
        raise ApiError(400, "whatsapp_soon", "WhatsApp alerts are coming soon. For now alerts come by email.")
    if not v or any(c not in CHANNELS for c in v):
        raise ApiError(400, "channels", "Alerts come by email.")
    return v


async def _consent_for_alert(db, uid: str, given: bool) -> None:
    """Turning an alert on needs the purpose's consent: given now (ticked) or before."""
    if await C.has(db, uid, PURPOSE):
        return
    if not given:
        raise ApiError(400, "consent_needed", "Please agree to the alert emails first (tick the box).")
    await C.grant(db, uid, PURPOSE, "flow", age_gate=False)


async def _consent_out(db, uid: str) -> dict[str, Any]:
    from app.site import get_site

    p = C.PURPOSES[PURPOSE]
    return {"purpose": PURPOSE, "title": p.title, "text": C.text_of(p, await get_site(db)),
            "granted": await C.has(db, uid, PURPOSE)}  # fmt: skip


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    rows = await db[SAVED_SEARCHES].find({"user_id": auth.user.id}).sort("created_at", -1).to_list(MAX)
    return {"items": [out(s) for s in rows], "max": MAX, "consent": await _consent_out(db, auth.user.id)}


@me.post("")
async def save(body: SearchIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    p = params_of(body.query)
    p.pop("sort", None)
    q = query_of(p)
    if old := await db[SAVED_SEARCHES].find_one({"user_id": uid, "key": q}):
        raise ApiError(409, "already_saved", f"You already saved this search as “{old['name']}”.")
    if await db[SAVED_SEARCHES].count_documents({"user_id": uid}) >= MAX:
        raise ApiError(409, "too_many", f"You can save up to {MAX} searches. Delete one first.")
    channels = _channels(body.channels)
    if body.alert:
        await _consent_for_alert(db, uid, body.consent)
    t = now()
    doc = {"_id": new_id(), "user_id": uid, "name": " ".join(body.name.split()) or name_for(p), "params": p, "key": q,
           "alert": body.alert, "channels": channels, "created_at": t, "updated_at": t, "alert_ran_at": t,
           "seen": []}  # fmt: skip
    await db[SAVED_SEARCHES].insert_one(doc)
    return {"item": out(doc), "consent": await _consent_out(db, uid)}


async def _own(db, uid: str, sid: str) -> dict[str, Any]:
    s = await db[SAVED_SEARCHES].find_one({"_id": sid[:64], "user_id": uid})
    if not s:
        raise ApiError(404, "not_found", "That saved search isn’t there any more.")
    return s


@me.patch("/{sid}")
async def change(sid: str, body: SearchPatch, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    s = await _own(db, uid, sid)
    sets: dict[str, Any] = {"updated_at": now()}
    if body.name is not None:
        sets["name"] = " ".join(body.name.split()) or name_for(s["params"])
    if body.channels is not None:
        sets["channels"] = _channels(body.channels)
    if body.alert is not None:
        if body.alert and not s.get("alert"):
            await _consent_for_alert(db, uid, body.consent)
            sets["alert_ran_at"] = now()  # from now on: never a backlog of old jobs
        sets["alert"] = body.alert
    await db[SAVED_SEARCHES].update_one({"_id": s["_id"]}, {"$set": sets})
    return {"item": out({**s, **sets}), "consent": await _consent_out(db, uid)}


@me.delete("/{sid}")
async def remove(sid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await db[SAVED_SEARCHES].delete_one({"_id": sid[:64], "user_id": auth.user.id})
    return {"deleted": True}


# --- the "Stop these emails" link -------------------------------------------------------------------------------------


def unsub_token(user_id: str) -> str:
    return f"{user_id}.{keyed_hash('search-alerts-unsub', user_id)[:32]}"


def unsub_user(token: str) -> str | None:
    uid, _, sig = (token or "").rpartition(".")
    return uid if uid and sig and same(sig, keyed_hash("search-alerts-unsub", uid)[:32]) else None


class TokenIn(CamelModel):
    token: str = Field(min_length=10, max_length=200)


@public.post("/stop-search-alerts")
async def stop(body: TokenIn, request: Request, db: DB) -> dict[str, Any]:
    key = f"search-alerts-unsub:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, UNSUB_RULES)
    await rate_limit.record(db, key)
    uid = unsub_user(body.token)
    if not uid or not await db[USERS].find_one({"_id": uid}, {"_id": 1}):
        raise ApiError(404, "invalid_link", "This link doesn’t work. You can turn the alerts off on the Jobs page.")
    await C.withdraw(db, uid, PURPOSE, "link")  # turns every alert off (the withdraw hook)
    await _alerts_off(db, uid)
    return {"ok": True}


# --- the daily pass ---------------------------------------------------------------------------------------------------


async def new_matches(db, s: dict[str, Any], since: datetime, t: datetime) -> list[dict[str, Any]]:
    """The saved search's exact matches posted after `since`, best first, not sent before."""
    p = s["params"]
    base = await S.base_query(db, p)
    base = {"$and": [base, {"posted_at": {"$gt": since}}]}
    res = await S.run(db, p.get("q", ""), S.filters_from(p), base, "relevance" if p.get("q") else "new", "builtin", t)
    seen = set(s.get("seen") or ())
    return [j for j in res.rows if j["_id"] not in seen][:PER_SEARCH]


def alert_email(u: dict[str, Any], found: list[tuple[dict[str, Any], list[dict[str, Any]]]]) -> Email:
    site = get_settings().site_url.rstrip("/")
    first = (u.get("name") or "").split(" ")[0] or "there"
    stop_link = f"{site}/stop-alerts#t={unsub_token(u['_id'])}&k=searches"
    n = sum(len(js) for _, js in found)
    lines = [f"Hi {first},", "", "New jobs for your saved searches on Nm7:", ""]
    html = [f'<div style="{STYLE}"><p>Hi {escape(first)},</p><p>New jobs for your saved searches on Nm7:</p>']
    for s, jobs in found:
        link = f"{site}/jobs?{query_of(s['params'])}"
        lines += [f"{s['name']}", *(f"- {display_title(j)} – {j['company']['name']}  {site}/jobs/{j['slug']}"
                                    for j in jobs), f"  All jobs for this search: {link}", ""]  # fmt: skip
        html.append(f'<p style="margin-bottom:4px"><b>{escape(s["name"])}</b></p><ul style="padding-left:18px">')
        for j in jobs:
            where = ", ".join(j.get("locations") or []) or ("Remote" if j.get("remote") else "")
            html.append(f'<li style="margin-bottom:6px"><a href="{escape(site)}/jobs/{escape(j["slug"])}">'
                        f"{escape(display_title(j))}</a> – {escape(j['company']['name'])}"
                        f"{escape(f' ({where})' if where else '')}</li>")  # fmt: skip
        html.append(f'</ul><p><a href="{escape(link)}">All jobs for this search</a></p>')
    why = "You get this at most once a day, only when your saved searches have new jobs."
    lines += [why, f"Change your alerts: {site}/jobs?searches=1", f"Stop these emails: {stop_link}", "", "Nm7 · nm7.si"]
    html.append(f'<p style="color:#666;font-size:13px">{escape(why)} <a href="{escape(site)}/jobs?searches=1" '
                f'style="color:#666">Change your alerts</a> · <a href="{escape(stop_link)}" style="color:#666">'
                f"Stop these emails</a></p></div>")  # fmt: skip
    subject = "1 new job for your saved search" if n == 1 else f"{n} new jobs for your saved searches"
    return Email(to=u["email"], to_name=u.get("name", ""), subject=subject, text="\n".join(lines), html="".join(html))


async def notify_whatsapp(db, u: dict[str, Any], found: list[tuple[dict[str, Any], list[dict[str, Any]]]]) -> bool:
    """The WhatsApp hook (later): one approved template message with the new jobs, through the WhatsApp Business
    API, only with WhatsApp consent (app/trust/agent's calls_whatsapp purpose) and the person's number. Nothing is
    sent yet: saved searches only accept the email channel."""
    return False


async def send_alerts(db, mailer: Mailer, limit: int = BATCH, t: datetime | None = None) -> int:
    """Everyone with an alert on: their searches' new jobs in one email, at most once a day (IST)."""
    t = t or now()
    day = t.astimezone(IST).date().isoformat()
    uids = await db[SAVED_SEARCHES].distinct("user_id", {"alert": True})
    sent = 0
    for uid in uids[:limit]:
        u = await db[USERS].find_one(
            {"_id": uid, "email_verified_at": {"$ne": None}, "email_bounced": {"$ne": True}},
            {"email": 1, "name": 1, "search_alert_day": 1},
        )
        if not u or u.get("search_alert_day") == day or not await C.has(db, uid, PURPOSE):
            continue
        found = []
        searches = await db[SAVED_SEARCHES].find({"user_id": uid, "alert": True}).to_list(MAX)
        for s in searches:
            since = max(s.get("alert_ran_at") or t - LOOKBACK, t - LOOKBACK)
            if jobs := await new_matches(db, s, since, t):
                found.append((s, jobs))
        for s in searches:
            await db[SAVED_SEARCHES].update_one({"_id": s["_id"]}, {"$set": {"alert_ran_at": t}})
        if not found:
            continue
        from app.core.db import JOBS

        ids = [j["_id"] for _, js in found for j in js]
        full = {j["_id"]: j async for j in db[JOBS].find({"_id": {"$in": ids}}, {"description": 0})}
        found = [(s, [full[j["_id"]] for j in js if j["_id"] in full]) for s, js in found]
        ok = "email" in (searches[0].get("channels") or ["email"]) and await send_safely(mailer, alert_email(u, found))
        await notify_whatsapp(db, u, found)
        if ok:
            sent += 1
            await db[USERS].update_one({"_id": uid}, {"$set": {"search_alert_day": day}})
            for s, js in found:
                await db[SAVED_SEARCHES].update_one(
                    {"_id": s["_id"]},
                    {"$set": {"alert_sent_at": t},
                     "$push": {"seen": {"$each": [j["_id"] for j in js], "$slice": -SEEN}}},
                )  # fmt: skip
    if sent:
        log.info("saved search alerts: %d email(s) sent", sent)
    return sent


# --- p2d follow-up: "Save as my default" for the job search's Exclude filter ------------------------------------------
#   GET    /api/me/job-search-default            {excludeStaffing, excludeCompany, at} (nothing saved: false, [], None)
#   PUT    /api/me/job-search-default {excludeStaffing, excludeCompany}   saves the person's current exclusions
#   DELETE /api/me/job-search-default            clears it
# Kept on the person's own user record (users.job_search_default), a preference like the Notifications switches, and
# removed with the account (app/me/erase.py). /jobs puts it on the search when the address has no Exclude of its own.

default = APIRouter(prefix="/api/me/job-search-default", tags=["job search"])
DEFAULT_FIELD = "job_search_default"
DEFAULT_MAX = 10  # companies, like the Exclude filter itself
DEFAULT_RULES = [(30, timedelta(minutes=10))]  # saves a person may make


def _co_name(v: str) -> str:
    return " ".join(str(v or "").replace(",", " ").split())[:60]  # a comma would split it in the search's address


class DefaultIn(CamelModel):
    exclude_staffing: bool = False
    exclude_company: list[str] = Field(default_factory=list, max_length=DEFAULT_MAX)


def _default_out(u: dict[str, Any] | None) -> dict[str, Any]:
    d = (u or {}).get(DEFAULT_FIELD) or {}
    return {"excludeStaffing": bool(d.get("exclude_staffing")), "excludeCompany": list(d.get("exclude_company") or []),
            "at": ms(d.get("at"))}  # fmt: skip


@default.get("")
async def get_default(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return _default_out(await db[USERS].find_one({"_id": auth.user.id}, {DEFAULT_FIELD: 1}))


@default.put("")
async def put_default(body: DefaultIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    key = f"job-search-default:{uid}"
    await rate_limit.check(db, key, DEFAULT_RULES)
    await rate_limit.record(db, key)
    names: list[str] = []
    for x in body.exclude_company:
        n = _co_name(x)
        if n and n.lower() not in {y.lower() for y in names}:
            names.append(n)
    if not body.exclude_staffing and not names:  # nothing excluded: no default
        await db[USERS].update_one({"_id": uid}, {"$unset": {DEFAULT_FIELD: ""}})
        return _default_out(None)
    d = {"exclude_staffing": body.exclude_staffing, "exclude_company": names, "at": now()}
    await db[USERS].update_one({"_id": uid}, {"$set": {DEFAULT_FIELD: d}})
    return _default_out({DEFAULT_FIELD: d})


@default.delete("")
async def clear_default(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await db[USERS].update_one({"_id": auth.user.id}, {"$unset": {DEFAULT_FIELD: ""}})
    return _default_out(None)
