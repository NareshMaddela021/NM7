"""Integrations step E1, I8: interviews from job mail become calendar events, only after the person's tap.

The interviews are the job mails labelled "interview" by the existing reply labelling: mailbox mails (int_mail) and
mails to the Nm7 application address or the Auto Apply address (auto_replies), from the last 60 days. Each shows the
date and time read from the mail by plain rules (when there is one) for the person to check or change.

"Add to calendar" (the person's tap, for one interview and one connected calendar) adds one event: "Interview:
<company>", the time (IST), 45 minutes, the mail's subject, a link to prepare on nm7.si (the job match's interview
prep page when the tracker card came from a match, else the interview practice page) and reminders (Google: a day
and an hour before; Outlook: an hour before, its only reminder). Each interview is added once per calendar.

Only when the person turns on "Add interviews to my calendar for me" are interviews with a clear date and time added
without a tap, as their mails arrive. Off by default.
"""

import re
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.db import APPLICATIONS, AUTO_REPLIES, INT_CALENDAR, INT_MAIL
from app.core.errors import ApiError
from app.core.time import IST, now
from app.integrations import connect as K
from app.integrations import oauth
from app.me.service import ms
from app.trust import consent as C

DAYS_BACK = 60
MINUTES = 45
MAX_ROWS = 30

_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}  # fmt: skip
_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE_DM = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MON},?\s*(\d{{4}})?", re.I)
_DATE_MD = re.compile(rf"\b{_MON}\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s*(\d{{4}})?", re.I)
_DATE_NUM = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b")  # India: day / month / year
_TIME_12 = re.compile(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)", re.I)
_TIME_24 = re.compile(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\s*(?:hrs|hours|ist|h)?\b", re.I)


def _date(s: str) -> tuple[int, int, int | None] | None:
    """(day, month, year or None) of the first date in the text."""
    found = []
    for rx, order in ((_DATE_DM, "dm"), (_DATE_MD, "md"), (_DATE_NUM, "num")):
        m = rx.search(s)
        if not m:
            continue
        try:
            if order == "dm":
                d, mon, y = int(m.group(1)), _MONTHS[m.group(2).lower()[:3]], m.group(3)
            elif order == "md":
                mon, d, y = _MONTHS[m.group(1).lower()[:3]], int(m.group(2)), m.group(3)
            else:
                d, mon, y = int(m.group(1)), int(m.group(2)), m.group(3)
        except (KeyError, ValueError):
            continue
        if 1 <= d <= 31 and 1 <= mon <= 12:
            found.append((m.start(), (d, mon, int(y) if y else None)))
    return min(found)[1] if found else None


def _time(s: str) -> tuple[int, int] | None:
    m = _TIME_12.search(s)
    if m:
        h, mi = int(m.group(1)), int(m.group(2) or 0)
        pm = m.group(3).lower().startswith("p")
        if 1 <= h <= 12 and mi < 60:
            return (h % 12) + (12 if pm else 0), mi
    m = _TIME_24.search(s)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None


def parse_when(subject: str, text: str, received: datetime | None = None) -> datetime | None:
    """The interview's start (IST) from the mail, by plain rules, or None when there is no clear date and time."""
    s = f"{subject}\n{(text or '')[:4000]}"
    d, t = _date(s), _time(s)
    if not d or not t:
        return None
    base = (received or now()).astimezone(IST)
    day, mon, year = d
    try:
        at = datetime(year or base.year, mon, day, t[0], t[1], tzinfo=IST)
    except ValueError:
        return None
    if not year and at < base - timedelta(days=1):
        try:
            at = at.replace(year=at.year + 1)  # "3 Jan" in a December mail is next year
        except ValueError:
            return None
    return at


def prep_link(card: dict[str, Any] | None) -> str:
    site = get_settings().site_url.rstrip("/")
    if card and card.get("match_id"):
        return f"{site}/me/interview/{card['match_id']}"
    return f"{site}/me/practice"


async def _source(db, uid: str, sid: str) -> dict[str, Any] | None:
    """An interview mail by its id ("m:<int_mail id>" or "r:<auto_replies id>")."""
    kind, _, rid = (sid or "").partition(":")
    coll = {"m": INT_MAIL, "r": AUTO_REPLIES}.get(kind)
    if not coll or not rid or len(rid) > 64:
        return None
    r = await db[coll].find_one({"_id": rid, "user_id": uid})
    if not r or (r.get("label") or ("interview" if r.get("kind") == "interview" else "")) != "interview":
        return None
    return r


def _company(r: dict[str, Any]) -> str:
    from app.integrations.appsync import company_of

    return (r.get("company") or company_of(r) or r.get("from_name") or r.get("from") or "the company")[:120]


async def _row(db, uid: str, sid: str, r: dict[str, Any], added: dict[str, dict[str, Any]]) -> dict[str, Any]:
    card = await db[APPLICATIONS].find_one({"user_id": uid, "key": r["app_key"]}) if r.get("app_key") else None
    when = parse_when(r.get("subject") or "", r.get("text") or "", r.get("received_at"))
    return {
        "id": sid, "company": _company(r), "subject": r.get("subject") or "", "from": r.get("from") or "",
        "at": ms(r.get("received_at")), "when": ms(when), "prepLink": prep_link(card),
        "added": {p: {"link": x.get("link") or "", "at": ms(x.get("created_at")), "start": ms(x.get("start"))}
                  for p, x in added.items()},
    }  # fmt: skip


async def interviews(db, uid: str) -> list[dict[str, Any]]:
    since = now() - timedelta(days=DAYS_BACK)
    rows: list[tuple[str, dict[str, Any]]] = []
    async for r in (
        db[INT_MAIL]
        .find({"user_id": uid, "label": "interview", "received_at": {"$gte": since}})
        .sort("received_at", -1)
        .limit(MAX_ROWS)
    ):
        rows.append((f"m:{r['_id']}", r))
    q = {"user_id": uid, "received_at": {"$gte": since},
         "$or": [{"label": "interview"}, {"label": {"$exists": False}, "kind": "interview"}]}  # fmt: skip
    async for r in db[AUTO_REPLIES].find(q).sort("received_at", -1).limit(MAX_ROWS):
        rows.append((f"r:{r['_id']}", r))
    rows.sort(key=lambda x: x[1].get("received_at") or now(), reverse=True)
    rows = rows[:MAX_ROWS]
    added: dict[str, dict[str, dict[str, Any]]] = {}
    async for e in db[INT_CALENDAR].find({"user_id": uid, "source": {"$in": [s for s, _ in rows]}}):
        added.setdefault(e["source"], {})[e["provider"]] = e
    return [await _row(db, uid, sid, r, added.get(sid, {})) for sid, r in rows]


def _event_body(provider: str, company: str, subject: str, start: datetime, minutes: int, prep: str) -> dict:
    end = start + timedelta(minutes=minutes)
    desc = (f"{subject}\n\nPrepare for this interview on Nm7: {prep}\n\n"
            "Added by Nm7 when you asked. Check the time in the company's mail.")  # fmt: skip
    title = f"Interview: {company}"[:200]
    if provider == "google":
        return {
            "summary": title, "description": desc,
            "start": {"dateTime": start.isoformat(), "timeZone": "Asia/Kolkata"},
            "end": {"dateTime": end.isoformat(), "timeZone": "Asia/Kolkata"},
            "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 24 * 60},
                                                             {"method": "popup", "minutes": 60}]},
            "source": {"title": "Nm7 interview prep", "url": prep},
        }  # fmt: skip
    local = "%Y-%m-%dT%H:%M:%S"
    return {
        "subject": title, "body": {"contentType": "text", "content": desc},
        "start": {"dateTime": start.astimezone(IST).strftime(local), "timeZone": "India Standard Time"},
        "end": {"dateTime": end.astimezone(IST).strftime(local), "timeZone": "India Standard Time"},
        "isReminderOn": True, "reminderMinutesBeforeStart": 60,
    }  # fmt: skip


async def add(db, uid: str, provider: str, sid: str, start: datetime | None = None, minutes: int = MINUTES,
              by: str = "tap") -> dict[str, Any]:  # fmt: skip
    """Adds one interview to one connected calendar. by "tap" (the person's tap) or "auto" (their setting)."""
    if provider not in oauth.PROVIDERS or not await K.gate(db, uid, provider):
        raise ApiError(404, "not_available", "This is coming soon.")
    conn = await K.connection(db, uid, provider, "calendar")
    if not conn or not await C.has(db, uid, K.PURPOSE[(provider, "calendar")]):
        raise ApiError(400, "not_connected", f"Connect {K.NAMES[(provider, 'calendar')]} first.")
    r = await _source(db, uid, sid)
    if not r:
        raise ApiError(404, "not_found", "Not found.")
    done = await db[INT_CALENDAR].find_one({"user_id": uid, "provider": provider, "source": sid})
    if done:
        return {"added": False, "already": True, "link": done.get("link") or ""}
    start = start or parse_when(r.get("subject") or "", r.get("text") or "", r.get("received_at"))
    if not start:
        raise ApiError(400, "no_time", "Pick the date and time first.")
    token = await K.access_token(db, conn)
    if not token:
        raise ApiError(409, "reconnect", f"Please reconnect {K.NAMES[(provider, 'calendar')]}.")
    card = await db[APPLICATIONS].find_one({"user_id": uid, "key": r["app_key"]}) if r.get("app_key") else None
    body = _event_body(provider, _company(r), r.get("subject") or "", start, minutes, prep_link(card))
    url = oauth.GCAL if provider == "google" else f"{oauth.GRAPH}/events"
    try:
        resp = await oauth.call("calendar", "POST", url, json=body, headers={"Authorization": f"Bearer {token}"})
        resp.raise_for_status()
        got = resp.json() or {}
    except (httpx.HTTPError, ValueError) as e:
        raise ApiError(502, "calendar_failed", "The calendar did not take the event. Please try again.") from e
    link = str(got.get("htmlLink") or got.get("webLink") or "")
    if not link.startswith("https://"):
        link = ""
    doc = {"user_id": uid, "provider": provider, "source": sid, "event_id": str(got.get("id") or "")[:300],
           "link": link[:1000], "start": start, "created_at": now(), "by": by}  # fmt: skip
    try:
        await db[INT_CALENDAR].insert_one(doc)
    except Exception:  # noqa: BLE001 — a double tap: the first one is kept
        pass
    await K.log_event(db, uid, "calendar_event", provider, sid, by=by)
    return {"added": True, "link": link}


async def auto_add(db, uid: str, sid: str) -> int:
    """A new interview mail: added to each connected calendar only when the person turned on "Add interviews to my
    calendar for me" and the mail has a clear date and time. Never raises."""
    if not (await K.settings_of(db, uid))["calendar_auto"]:
        return 0
    n = 0
    for p in oauth.PROVIDERS:
        if not await K.connection(db, uid, p, "calendar"):
            continue
        try:
            got = await add(db, uid, p, sid, by="auto")
            n += 1 if got.get("added") else 0
        except ApiError:
            continue  # no clear time, reconnect needed, ...: the person can still tap
    return n
