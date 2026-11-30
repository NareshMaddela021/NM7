"""Integrations step E1, I11: job mails move the person's own tracker cards (My applications, the applications
collection), using the labels mails already get.

What a mail means (rules on the stored label, then plain phrases):

  "we received your application" / "you applied to"      → Applied   (a new card when none matches)
  "your application was viewed" / "under review"         → Viewed    (only cards the person tracks themselves)
  label task (a test, an assessment, a form)             → Shortlisted, noted "Assessment"
  label interview                                        → Interview
  label offer                                            → Offer
  label rejected                                         → never moves the card: it is shown as "This mail says
                                                           you were not selected" with the "Mark as not selected"
                                                           button. Only the person's own tap marks it (the same
                                                           rule as the Replies inbox, app/autoapply/replies.py).

Cards only move forward (never back), never once they are Offer or Not selected, and never a card a company moves on
Nm7 (channel "nm7"). The card is the one whose company matches the sender (the domain of the card's link, or the
company name against the sender's domain or name); for a job site's mail the company is read from the subject
("Your application was sent to Acme"). Runs for mailbox mail (mailbox.py) and for mail to the Nm7 application
address (step A, app/autoapply/inbound.py), only while the person's "Update my tracker from job mails" is on and
Admin's Google or Microsoft switch lets them have it.
"""

import re
import secrets
from typing import Any

from app.core.db import APPLICATIONS, USERS
from app.core.time import now
from app.integrations import connect as K
from app.integrations import mailbox as M
from app.me.service import ms

RANK = {"saved": 0, "opened": 0, "applied": 1, "no_reply": 1, "viewed": 2, "shortlisted": 3, "interview": 4,
        "offer": 5, "rejected": 5}  # fmt: skip
MAX_APPS = 500
KEEP_SOURCES = 20

_RECEIVED = re.compile(
    r"\b(received your application|application (has been |was )?(received|submitted)|thank you for (applying|your "
    r"application)|thanks for applying|we have received your|successfully applied|you applied (for|to)|your "
    r"application (was|has been) sent|application sent to)\b",
    re.I,
)
_VIEWED = re.compile(
    r"\b(viewed your (application|profile)|application (was |has been )?viewed|recruiter viewed|application is (now )?"
    r"under review|application (is )?being reviewed|in review|under consideration)\b",
    re.I,
)
_SENT_TO = re.compile(r"\b(?:sent to|appl(?:ied|ying) (?:to|at)|application (?:to|at|with))\s+([A-Z][\w&.' -]{1,60})")
_AT = re.compile(r"\b(?:at|with)\s+([A-Z][\w&.' -]{1,60})")
_ROLE = re.compile(
    r"\b(?:application for|applying for|applied for|position of|role of|interview for|invitation for)\s+(?:the\s+)?(?:role of\s+|"
    r"position of\s+)?([\w/&+.#() -]{2,80}?)(?:\s+(?:at|with|role|position)\b|[,|:!-]|$)",
    re.I,
)
_NAME_NOISE = re.compile(r"\b(via|from|careers?|recruiting|recruitment|talent( acquisition)?|hiring|hr|team|"
                         r"jobs|no-?reply|notifications?)\b", re.I)  # fmt: skip


def status_of(label: str, subject: str, text: str) -> str | None:
    """The tracker status a mail stands for (None: nothing to do). "rejected" is only ever a suggestion."""
    if label in ("interview", "offer", "rejected"):
        return label
    if label == "task":
        return "shortlisted"
    s = f"{subject}\n{text[:3000]}"
    if _VIEWED.search(s):
        return "viewed"
    if _RECEIVED.search(s):
        return "applied"
    return None


def _clean(v: str) -> str:
    v = re.split(r"\s+(?:for|on|in|has|have|is|was|-|\|)\s+", v.strip(), maxsplit=1)[0]
    return v.strip(" .,'-")[:120]


def company_of(mail: dict[str, Any]) -> str:
    """The company a mail is about: from the subject (job sites write "sent to Acme"), else the sender's name without
    "Careers" / "via Greenhouse", else the sender's domain."""
    subject = mail.get("subject") or ""
    job_site = bool(M._under(M.domain_of(mail.get("from") or ""), M.BOARD_DOMAINS))
    for rx in (_SENT_TO, _AT):
        m = rx.search(subject)
        if m and (c := _clean(m.group(1))):
            return c
    name = " ".join(_NAME_NOISE.sub(" ", mail.get("from_name") or "").split())
    if name and not job_site and len(name) >= 2:
        return name[:120]
    if job_site or M._under(M.domain_of(mail.get("from") or ""), M.ATS_DOMAINS):
        return ""  # a job site's or hiring system's own name is not the company
    return M.base_label(M.domain_of(mail.get("from") or "")).title()


def role_of(mail: dict[str, Any]) -> str:
    m = _ROLE.search(mail.get("subject") or "") or _ROLE.search((mail.get("text") or "")[:500])
    return m.group(1).strip()[:120] if m else ""


def _matches(app: dict[str, Any], mail: dict[str, Any], company: str) -> bool:
    dom = M.domain_of(mail.get("from") or "")
    h = M.host_of(app.get("url") or "")
    if h and dom and not M._under(h, M.JOB_DOMAINS) and (dom == h or dom.endswith("." + h) or h.endswith("." + dom)):
        return True
    s = M.slug(app.get("company") or "")
    if len(s) < 3:
        return False
    if company and M.slug(company) == s:
        return True
    label = M.base_label(dom) if dom and not M._under(dom, M.JOB_DOMAINS) else ""
    return bool(label) and (label == s or (len(s) >= 5 and label.startswith(s)))


async def find_card(db, uid: str, mail: dict[str, Any], company: str) -> dict[str, Any] | None:
    role = role_of(mail).lower()
    best = None
    async for a in db[APPLICATIONS].find({"user_id": uid}).sort("updated_at", -1).limit(MAX_APPS):
        if not _matches(a, mail, company):
            continue
        if role and role in (a.get("role") or "").lower():
            return a
        best = best or a
    return best


async def on(db, uid: str) -> bool:
    """The person's "Update my tracker from job mails" is on and a Google or Microsoft switch lets them have it."""
    from app.site import get_site

    if not (await K.settings_of(db, uid))["tracker_sync"]:
        return False
    u = await db[USERS].find_one({"_id": uid}, {"email": 1, "email_lc": 1, "demo": 1, "role": 1})
    site = await get_site(db)
    return any(K.allowed(site, u, p) for p in ("google", "microsoft"))


def _source(mail: dict[str, Any], via: str) -> dict[str, Any]:
    return {"id": str(mail.get("_id")), "via": via, "subject": (mail.get("subject") or "")[:200], "at": now()}


async def from_mail(db, uid: str, mail: dict[str, Any], via: str) -> dict[str, Any]:
    """One stored job mail (a mailbox mail or a mail to the Nm7 address). → {changed, key, status, action}."""
    if not await on(db, uid):
        return {"changed": False, "action": "off"}
    status = status_of(mail.get("label") or "", mail.get("subject") or "", mail.get("text") or "")
    if not status:
        return {"changed": False, "action": "none"}
    company = company_of(mail)
    card = await find_card(db, uid, mail, company)
    t = now()
    src = _source(mail, via)
    if not card:
        if status == "rejected" or not company:
            return {"changed": False, "action": "no_card"}
        if await db[APPLICATIONS].count_documents({"user_id": uid}) >= MAX_APPS:
            return {"changed": False, "action": "full"}
        key = "m" + secrets.token_hex(8)
        doc = {"key": key, "user_id": uid, "company": company, "role": role_of(mail), "status": status,
               "date": ms(mail.get("received_at") or t), "url": "", "next": None, "resume_id": None,
               "notes": "Added from a job mail.", "origin": "mail",
               "timeline": [{"status": status, "at": t, "via": "mail"}],
               "mail_sync": {"sources": [src], "created": True}, "created_at": t, "updated_at": t}  # fmt: skip
        if status == "applied":
            doc |= {"applied_at": t, "follow_up": False, "reminded_at": None}
        await db[APPLICATIONS].insert_one(doc)
        await _remember(db, mail, key)
        await K.log_event(db, uid, "card_created", via, status, company=company[:60])
        return {"changed": True, "key": key, "status": status, "action": "created"}
    key = card["key"]
    await _remember(db, mail, key)
    old = card.get("status") or "saved"
    if card.get("channel") == "nm7":
        return {"changed": False, "key": key, "action": "company_moves_it"}  # the company moves it on Nm7
    if status == "rejected":
        if old in ("rejected", "offer"):
            return {"changed": False, "key": key, "action": "none"}
        suggest = {"status": "rejected", "mail": src["id"], "subject": src["subject"], "at": t, "via": via}
        await db[APPLICATIONS].update_one({"_id": card["_id"]}, {"$set": {"mail_sync.suggest": suggest}})
        await K.log_event(db, uid, "suggest_not_selected", via, key)
        return {"changed": False, "key": key, "status": "rejected", "action": "suggested"}
    if old in ("offer", "rejected") or RANK.get(status, 0) <= RANK.get(old, 0):
        return {"changed": False, "key": key, "action": "not_forward"}
    if status == "viewed" and card.get("job_id"):
        return {"changed": False, "key": key, "action": "none"}  # "Viewed" is only for Nm7 applications there
    step: dict[str, Any] = {"status": status, "at": t, "via": "mail"}
    if mail.get("label") == "task":
        step["note"] = "Assessment"
    sets: dict[str, Any] = {"status": status, "updated_at": t}
    if status == "applied" and old in ("saved", "opened"):
        sets |= {"applied_at": t, "reminded_at": None, "follow_up": False}
    await db[APPLICATIONS].update_one(
        {"_id": card["_id"], "status": old},
        {"$set": sets, "$push": {"timeline": step, "mail_sync.sources": {"$each": [src], "$slice": -KEEP_SOURCES}}},
    )
    await K.log_event(db, uid, "card_moved", via, key, status_from=old, status_to=status)
    return {"changed": True, "key": key, "status": status, "action": "moved"}


async def _remember(db, mail: dict[str, Any], key: str) -> None:
    from app.core.db import AUTO_REPLIES, INT_MAIL

    coll = INT_MAIL if mail.get("provider") else AUTO_REPLIES
    await db[coll].update_one({"_id": mail["_id"]}, {"$set": {"app_key": key}})


async def from_address_mail(db, uid: str, reply: dict[str, Any]) -> dict[str, Any]:
    """A mail to the Nm7 application address (step A), after its label was stored."""
    try:
        return await from_mail(db, uid, reply, "address")
    except Exception:  # noqa: BLE001 — the tracker sync never stops a mail from being stored and forwarded
        import logging

        logging.getLogger("nm7.integrations").exception("integrations: tracker sync for an address mail failed")
        return {"changed": False, "action": "error"}


async def suggestions(db, uid: str) -> list[dict[str, Any]]:
    rows = db[APPLICATIONS].find({"user_id": uid, "mail_sync.suggest": {"$exists": True}}).limit(50)
    return [
        {"key": a["key"], "company": a.get("company") or "", "role": a.get("role") or "",
         "status": a.get("status") or "", "subject": a["mail_sync"]["suggest"].get("subject") or "",
         "at": ms(a["mail_sync"]["suggest"].get("at"))}
        async for a in rows
    ]  # fmt: skip


async def confirm_not_selected(db, uid: str, key: str) -> bool:
    """The person's own tap on "Mark as not selected" for a card a mail said they were not selected for."""
    from app.jobs.apply import status_change

    a = await db[APPLICATIONS].find_one({"user_id": uid, "key": key})
    if not a or a.get("channel") == "nm7":
        return False
    upd = status_change(a, "rejected") or {}
    upd.setdefault("$unset", {})["mail_sync.suggest"] = ""
    await db[APPLICATIONS].update_one({"_id": a["_id"]}, upd)
    await K.log_event(db, uid, "marked_not_selected", "", key, by="person")
    return True


async def dismiss(db, uid: str, key: str) -> bool:
    r = await db[APPLICATIONS].update_one({"user_id": uid, "key": key}, {"$unset": {"mail_sync.suggest": ""}})
    return bool(r.matched_count)
