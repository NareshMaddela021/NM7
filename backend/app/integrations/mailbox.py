"""Integrations step E1, I7: reading job mail from a connected Gmail or Outlook mailbox (read-only).

For each new mail Nm7 first reads only the sender, subject and date (Gmail: format=metadata; Graph: $select). The mail
is read further and kept only when the sender passes the job-sender rules:

- a known job site or hiring system (ATS) domain (JOB_DOMAINS, sub-domains included; LinkedIn only from its job
  addresses), or
- a company the person applied to: the domain of a tracker card's link, an Auto Apply email's domain, or a company
  name on the person's tracker / Auto Apply jobs that matches the sender's domain.

Free mail providers (gmail.com, outlook.com, …) never match a company, and Nm7's own domains are skipped. Everything
else is skipped and nothing of it is stored (not even its id): only the number skipped goes in the activity log.

A kept mail: sender, subject, date, the plain text (first 20,000 characters, never attachments), its label from the
existing reply labelling (app/autoapply/replies.classify: rules first, the AI only when the rules can't tell, counted
in the daily AI allowance), then the tracker sync (app/integrations/appsync.py) and, for an interview with the
person's "add interviews for me" setting on, the calendar (app/integrations/calendar.py). Kept 180 days.

Syncs: "Sync now" on the page (rate limited) and the automation pass every few hours (SYNC_EVERY), a few connections
per pass. Never sends, deletes, moves, labels or marks a mail read: oauth.call allows only GETs on messages.
"""

import base64
import logging
import re
from datetime import UTC, datetime, timedelta
from email.utils import parseaddr
from html import unescape
from typing import Any
from urllib.parse import urlparse

import httpx
from bson import ObjectId

from app.core.config import get_settings
from app.core.db import APPLICATIONS, AUTO_ITEMS, AUTO_MAIL, INT_CONNECTIONS, INT_MAIL, USERS
from app.core.time import now
from app.integrations import connect as K
from app.integrations import oauth

log = logging.getLogger("nm7.integrations")

FIRST_DAYS = 30  # the first sync looks back this far
PAGE = 50  # mails looked at per sync
MAX_TEXT = 20_000
SYNC_EVERY = timedelta(hours=3)
PER_PASS = 20  # connections synced per automation pass

# Hiring systems (ATS) companies send from: the sender's name is the company ("Acme Recruiting"). Sub-domains count
# (careers.smartrecruiters.com, us.greenhouse-mail.io, ...).
ATS_DOMAINS = frozenset({
    "greenhouse.io", "greenhouse-mail.io", "lever.co", "workday.com", "myworkday.com",
    "myworkdayjobs.com", "smartrecruiters.com", "smartrecruiters-mail.com", "icims.com", "taleo.net",
    "successfactors.com", "successfactors.eu", "sapsf.com", "jobvite.com", "ashbyhq.com", "bamboohr.com",
    "recruitee.com", "workable.com", "workablemail.com", "breezy.hr", "breezyhr.com", "freshteam.com",
    "zohorecruit.com", "zohorecruit.in", "keka.com", "darwinbox.in", "darwinbox.com", "jazzhr.com", "applytojob.com",
    "teamtailor.com", "teamtailor-mail.com", "personio.de", "personio.com", "oracle-cloud-hcm.com",
    "eightfold.ai", "phenom.com", "avature.net", "hirebee.ai", "springrecruit.com", "turbohire.co",
    # assessments companies send
    "hackerrank.com", "hackerearth.com", "codility.com", "testgorilla.com", "mettl.com", "hirepro.in",
    "aspiringminds.com", "shl.com", "imocha.io", "codesignal.com",
})  # fmt: skip
# Job sites: the sender's name is the site ("Naukri"), the company is in the subject.
BOARD_DOMAINS = frozenset({
    "naukri.com", "naukrigulf.com", "foundit.in", "monsterindia.com", "indeed.com", "indeedemail.com",
    "instahyre.com", "cutshort.io", "wellfound.com", "angel.co", "internshala.com", "apna.co", "shine.com",
    "timesjobs.com", "hirist.com", "hirist.tech", "iimjobs.com", "glassdoor.com", "glassdoor.co.in", "unstop.com",
    "joinsuperset.com", "workindia.in", "freshersworld.com", "linkedin.com",
})  # fmt: skip
JOB_DOMAINS = ATS_DOMAINS | BOARD_DOMAINS
LINKEDIN_JOB_SENDER = re.compile(r"^(jobs|jobalerts|jobs-listings|inmail-hit-reply|hit-reply)[a-z-]*$", re.I)
FREE_MAIL = frozenset({
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "ymail.com", "outlook.com", "hotmail.com", "live.com",
    "msn.com", "icloud.com", "me.com", "rediffmail.com", "aol.com", "proton.me", "protonmail.com", "zoho.com",
    "zohomail.in", "gmx.com", "yandex.com", "mail.com", "outlook.in", "hotmail.co.in",
})  # fmt: skip
_SECOND = {"co", "com", "org", "net", "ac", "gov", "edu", "gen", "firm", "ind"}
_SUFFIX = re.compile(
    r"\b(private|pvt|limited|ltd|llp|inc|incorporated|corp|corporation|company|co|the|technologies|technology|tech|"
    r"solutions|software|services|systems|consulting|consultancy|labs|india|global|group|careers|recruiting|"
    r"recruitment|talent|acquisition|hiring|hr|team|jobs)\b",
    re.I,
)


# ---------- the job-sender rules ----------


def domain_of(addr: str) -> str:
    return (addr or "").rsplit("@", 1)[-1].strip().lower().rstrip(".") if "@" in (addr or "") else ""


def base_label(domain: str) -> str:
    """The name part of a domain: infosys.com → infosys, mail.tcs.co.in → tcs."""
    parts = [p for p in domain.lower().split(".") if p]
    if len(parts) < 2:
        return parts[0] if parts else ""
    if len(parts) >= 3 and parts[-2] in _SECOND and len(parts[-1]) == 2:
        return parts[-3]
    return parts[-2]


def _under(domain: str, roots: frozenset[str] | set[str]) -> str:
    """The root in `roots` this domain is (or is a sub-domain of), else ''."""
    for r in roots:
        if domain == r or domain.endswith("." + r):
            return r
    return ""


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _SUFFIX.sub(" ", (name or "").lower()))


def host_of(url: str) -> str:
    try:
        h = (urlparse(url if "//" in (url or "") else f"https://{url}").hostname or "").lower()
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def own_domains() -> set[str]:
    s = get_settings()
    out = {"nm7.si", s.autoapply_email_domain.strip().lower()}
    return {d for d in out if d}


async def allowlist(db, uid: str) -> dict[str, set[str]]:
    """The companies this person applied to: {"domains": company domains, "slugs": company names as slugs}."""
    domains: set[str] = set()
    slugs: set[str] = set()
    async for a in db[APPLICATIONS].find({"user_id": uid}, {"company": 1, "url": 1}).limit(500):
        if s := slug(a.get("company") or ""):
            slugs.add(s)
        h = host_of(a.get("url") or "")
        if h and not _under(h, JOB_DOMAINS) and h not in FREE_MAIL:
            domains.add(h)
    async for it in db[AUTO_ITEMS].find({"user_id": uid}, {"company": 1}).limit(500):
        if s := slug(it.get("company") or ""):
            slugs.add(s)
    async for m in db[AUTO_MAIL].find({"user_id": uid}, {"domain": 1}).limit(500):
        d = str(m.get("domain") or "").lower()
        if d and d not in FREE_MAIL:
            domains.add(d)
    return {"domains": domains, "slugs": {s for s in slugs if len(s) >= 3}}


def job_sender(sender: str, allow: dict[str, set[str]], me: str = "") -> str:
    """Why this sender's mail may be kept ("job_site" / "company"), or '' to skip it."""
    sender = (sender or "").strip().lower()
    dom = domain_of(sender)
    if not dom or sender == (me or "").lower() or _under(dom, own_domains()):
        return ""
    root = _under(dom, JOB_DOMAINS)
    if root:
        if root == "linkedin.com" and not LINKEDIN_JOB_SENDER.match(sender.split("@", 1)[0]):
            return ""  # LinkedIn's social mail (messages, notifications) is not job mail
        return "job_site"
    if dom in FREE_MAIL or _under(dom, FREE_MAIL):
        return ""
    if _under(dom, allow.get("domains") or set()):
        return "company"
    label = base_label(dom)
    for s in allow.get("slugs") or set():
        if label == s or (len(s) >= 5 and label.startswith(s)) or (len(label) >= 5 and s.startswith(label)):
            return "company"
    return ""


# ---------- reading: Gmail ----------


def _plain(html: str) -> str:
    t = re.sub(r"(?is)<(script|style).*?</\1>", "", html or "")
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\n{3,}", "\n\n", unescape(t)).strip()


def _b64(data: str) -> str:
    try:
        return base64.urlsafe_b64decode((data or "") + "=" * (-len(data or "") % 4)).decode("utf-8", "replace")
    except ValueError:
        return ""


def _gmail_text(payload: dict[str, Any]) -> str:
    """The text/plain part (else text/html as text). Attachments are never read."""
    plain, html = [], []

    def walk(p: dict[str, Any]) -> None:
        mime = str(p.get("mimeType") or "")
        if (p.get("filename") or "") and not mime.startswith("multipart/"):
            return  # an attachment
        data = (p.get("body") or {}).get("data")
        if data and mime == "text/plain":
            plain.append(_b64(data))
        elif data and mime == "text/html":
            html.append(_b64(data))
        for c in p.get("parts") or []:
            walk(c)

    walk(payload or {})
    return "\n".join(plain).strip() or _plain("\n".join(html))


def _hdr(headers: list[dict[str, Any]], name: str) -> str:
    for h in headers or []:
        if str(h.get("name") or "").lower() == name:
            return str(h.get("value") or "")
    return ""


async def _gmail_list(token: str, since: datetime, limit: int) -> list[dict[str, Any]]:
    auth = {"Authorization": f"Bearer {token}"}
    q = f"after:{int(since.timestamp())} -in:sent -in:drafts -in:chats"
    r = await oauth.call("mail", "GET", f"{oauth.GMAIL}/messages", params={"q": q, "maxResults": limit}, headers=auth)
    r.raise_for_status()
    out = []
    for m in (r.json() or {}).get("messages") or []:
        mid = str(m.get("id") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", mid):
            continue
        params = [("format", "metadata"), ("metadataHeaders", "From"), ("metadataHeaders", "Subject")]
        h = await oauth.call("mail", "GET", f"{oauth.GMAIL}/messages/{mid}", params=params, headers=auth)
        h.raise_for_status()
        d = h.json() or {}
        name, addr = parseaddr(_hdr((d.get("payload") or {}).get("headers") or [], "from"))
        at = datetime.fromtimestamp(int(d.get("internalDate") or 0) / 1000, UTC)
        subject = _hdr((d.get("payload") or {}).get("headers") or [], "subject")
        out.append({"id": mid, "from": addr.lower(), "from_name": name, "subject": subject, "at": at})
    return out


async def _gmail_text_of(token: str, mid: str) -> str:
    r = await oauth.call("mail", "GET", f"{oauth.GMAIL}/messages/{mid}", params={"format": "full"},
                         headers={"Authorization": f"Bearer {token}"})  # fmt: skip
    r.raise_for_status()
    return _gmail_text((r.json() or {}).get("payload") or {})


# ---------- reading: Outlook (Microsoft Graph) ----------


def _iso(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(v: str) -> datetime:
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).astimezone(UTC)
    except ValueError:
        return now()


async def _graph_list(token: str, since: datetime, limit: int) -> list[dict[str, Any]]:
    params = {"$filter": f"receivedDateTime ge {_iso(since)}", "$select": "id,from,subject,receivedDateTime",
              "$top": str(limit), "$orderby": "receivedDateTime desc"}  # fmt: skip
    r = await oauth.call("mail", "GET", f"{oauth.GRAPH}/messages", params=params,
                         headers={"Authorization": f"Bearer {token}"})  # fmt: skip
    r.raise_for_status()
    out = []
    for m in (r.json() or {}).get("value") or []:
        mid = str(m.get("id") or "")
        if not re.fullmatch(r"[A-Za-z0-9_=-]{1,300}", mid):
            continue
        ea = ((m.get("from") or {}).get("emailAddress")) or {}
        at = _parse_iso(m.get("receivedDateTime") or "")
        out.append({"id": mid, "from": str(ea.get("address") or "").lower(), "from_name": str(ea.get("name") or ""),
                    "subject": str(m.get("subject") or ""), "at": at})  # fmt: skip
    return out


async def _graph_text_of(token: str, mid: str) -> str:
    headers = {"Authorization": f"Bearer {token}", "Prefer": 'outlook.body-content-type="text"'}
    r = await oauth.call("mail", "GET", f"{oauth.GRAPH}/messages/{mid}", params={"$select": "body"}, headers=headers)
    r.raise_for_status()
    body = (r.json() or {}).get("body") or {}
    text = str(body.get("content") or "")
    return _plain(text) if str(body.get("contentType") or "").lower() == "html" else text.strip()


LISTERS = {"google": _gmail_list, "microsoft": _graph_list}
READERS = {"google": _gmail_text_of, "microsoft": _graph_text_of}


# ---------- one sync ----------


async def sync(db, conn: dict[str, Any], limit: int = PAGE) -> dict[str, Any]:
    """Reads the new mails of one mail connection. → {stored, skipped, moved, error?}."""
    from app.autoapply import replies
    from app.integrations import appsync
    from app.integrations import calendar as cal

    uid, provider = conn["user_id"], conn["provider"]
    out: dict[str, Any] = {"stored": 0, "skipped": 0, "moved": 0}
    token = await K.access_token(db, conn)
    if not token:
        out["error"] = "reconnect"
        return out
    since = conn.get("cursor_at") or (now() - timedelta(days=FIRST_DAYS))
    u = await db[USERS].find_one({"_id": uid}, {"email": 1, "email_lc": 1}) or {}
    allow = await allowlist(db, uid)
    newest = since
    try:
        heads = await LISTERS[provider](token, since, limit)
        for h in sorted(heads, key=lambda x: x["at"]):
            newest = max(newest, h["at"])
            if await db[INT_MAIL].find_one({"user_id": uid, "provider": provider, "msg_id": h["id"]}, {"_id": 1}):
                continue
            why = job_sender(h["from"], allow, conn.get("account") or u.get("email_lc") or "")
            if not why:
                out["skipped"] += 1  # not job mail: nothing of it is stored
                continue
            text = (await READERS[provider](token, h["id"]))[:MAX_TEXT]
            subject = h["subject"][:300]
            label, by = await replies.classify(db, uid, subject, text)
            doc = {"_id": str(ObjectId()), "user_id": uid, "provider": provider, "msg_id": h["id"],
                   "from": h["from"][:254], "from_name": h["from_name"][:120], "subject": subject, "text": text,
                   "received_at": h["at"], "stored_at": now(), "why": why, "label": label, "label_by": by,
                   "kind": replies.kind_of(label, subject, text)}  # fmt: skip
            try:
                await db[INT_MAIL].insert_one(doc)
            except Exception:  # noqa: BLE001 — the same mail stored by a sync running at the same time
                continue
            out["stored"] += 1
            moved = await appsync.from_mail(db, uid, doc, provider)
            out["moved"] += 1 if moved.get("changed") else 0
            if label == "interview":
                await cal.auto_add(db, uid, f"m:{doc['_id']}")
    except oauth.Blocked:
        raise
    except (httpx.HTTPError, ValueError, KeyError) as e:
        status = getattr(getattr(e, "response", None), "status_code", None)
        out["error"] = "reconnect" if status in (401, 403) else "provider"
        log.warning("integrations: a %s mail sync failed (%s)", provider, status or type(e).__name__)
    t = now()
    sets: dict[str, Any] = {"last_sync_at": t, "last_sync": {k: out[k] for k in ("stored", "skipped", "moved")}}
    if "error" not in out:
        sets |= {"cursor_at": newest, "status": "ok", "error": ""}
    else:
        sets |= {"status": "expired" if out["error"] == "reconnect" else "error", "error": out["error"]}
    await db[INT_CONNECTIONS].update_one({"_id": conn["_id"]}, {"$set": sets})
    await K.log_event(db, uid, "sync", provider, "mail", **out)
    return out


async def run(db) -> int:
    """The automation pass: mail connections not synced for SYNC_EVERY, a few per pass, only while the person's
    provider is still switched on for them and their consent stands."""
    from app.site import get_site
    from app.trust import consent as C

    site = await get_site(db)
    sw = K.switch(site)
    if not (sw.get("google_on") or sw.get("microsoft_on") or sw.get("testers")):
        return 0
    due = {"kind": "mail", "status": {"$ne": "expired"},
           "$or": [{"last_sync_at": None}, {"last_sync_at": {"$lt": now() - SYNC_EVERY}}]}  # fmt: skip
    n = 0
    for conn in await db[INT_CONNECTIONS].find(due).sort("last_sync_at", 1).limit(PER_PASS).to_list(PER_PASS):
        u = await db[USERS].find_one({"_id": conn["user_id"]}, {"email": 1, "email_lc": 1, "demo": 1, "role": 1,
                                                                "disabled_at": 1})  # fmt: skip
        if not u or u.get("disabled_at") or not K.usable(site, u, conn["provider"]):
            continue
        if not await C.has(db, conn["user_id"], K.PURPOSE[(conn["provider"], "mail")]):
            continue
        try:
            await sync(db, conn)
            n += 1
        except Exception:  # noqa: BLE001 — one mailbox never stops the others
            log.exception("integrations: mail sync failed")
    return n
