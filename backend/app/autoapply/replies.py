"""Auto Apply 2.0, phase A7: one Replies inbox for the candidate, and the interview alert.

  GET  /api/me/auto-apply/v2/inbox              every reply across channels, newest first, with unread markers:
                                                companies' emails to the apply address (A3), Nm7 companies' moves
                                                (A2: viewed, shortlisted, interview, offer, not selected, closed) and
                                                the statuses of companies' hiring systems (A4, the same moves)
  POST /api/me/auto-apply/v2/inbox/read {ids}   these entries were read (no ids: all of them)
  POST /api/me/auto-apply/v2/inbox/label {id, label}   the candidate corrects an email reply's label (final)

Each email reply has a label: conversation, task (an assignment, a test, a form to fill), interview (an invite, a slot,
a call scheduled), offer or rejected, and who decided it (rules / ai / user; see "the label" below). The companies'
moves get the matching label (interview, offer, rejected). The inbox also says the candidate's response rate (replies
of any label ÷ applications sent on Nm7 or by email; app/autoapply/stats.response_rate).

Each entry links to its tracker row (itemId). An interview invite is either an "interview" status, or an email reply
the rules (first) read as an invitation. Only when the rules can't tell, and there is an AI key and today's allowance,
the configured cheap model reads it with a strict JSON schema (counted in the daily AI allowance as
`autoapply_reply`); with no AI it stays "other". Nothing in a reply is changed or added.

A3's webhook (app/autoapply/inbound.py) reads each reply as it arrives; on an interview invite the forwarded email
says "Interview invitation". The interview alert goes once per tracker row: an email, and a WhatsApp message only
when the candidate opted in to WhatsApp job messages, has a phone number and a WhatsApp sender is configured
(app/college/reminders.GATEWAY; none is connected today, so it is skipped and noted). Both follow access.may_mail:
while the 2.0 switch is OFF only listed testers get them (never admins or demo accounts).
"""

import logging
import re
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.autoapply import access
from app.core import claude
from app.core.config import get_settings
from app.core.db import AUTO_ITEMS, AUTO_REPLIES, DB, USERS
from app.core.email import Email, get_mailer, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.site import get_site

log = logging.getLogger("nm7.autoapply")

router = APIRouter(prefix="/api/me/auto-apply/v2", tags=["auto apply 2.0"])

FEATURE = "autoapply_reply"
TIMEOUT = 8  # seconds: it runs inside Resend's webhook call
RETRIES = 0
HTTP_CLIENT = None  # tests put a mock transport here
MAX_ENTRIES = 100
READ_KEEP = 300
STYLE = "font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5;color:#111"

# the companies' moves that are replies (A2 / A4 notices); "replied" is the email itself (listed from auto_replies),
# "remind" is Nm7's own one-tap reminder (A6), not a reply
STATUSES = ("viewed", "shortlisted", "interview", "offer", "rejected", "closed", "no_reply")
STATUS_LABEL = {"interview": "interview", "offer": "offer", "rejected": "rejected"}  # a company's move, as a label
KINDS = ("interview", "rejection", "offer", "question", "acknowledgement", "other")
KIND_TEXT = {
    "interview": "Interview invite",
    "rejection": "Not selected",
    "offer": "Offer",
    "question": "A question for you",
    "acknowledgement": "Received",
    "other": "Reply",
}

# ---------- reading an email reply: rules first ----------

_REJECT = re.compile(
    r"\b(unfortunately|regret to|we regret|not (be )?moving forward|move forward with other|other candidates|"
    r"not (been )?shortlisted|position has been filled|will not be proceeding|decided not to|not selected)\b",
    re.I,
)
_INVITE = re.compile(
    r"\b(interview|invite you|invitation to|next round|technical round|hr round|schedule (a|an|your) (call|meeting|"
    r"chat|discussion)|(available|free) for a (quick )?(call|chat|discussion)|book a (slot|time)|pick a (slot|time))\b|"
    r"calendly\.com|zoom\.us/|meet\.google\.com|teams\.microsoft\.com",
    re.I,
)
_IF = re.compile(
    r"\b(if (you are |you're )?(shortlisted|selected|suitable)|will (contact|reach out to) you if)\b", re.I
)
_ACK = re.compile(
    r"\b(out of (the )?office|auto(matic)?[- ]?reply|received your application|thank you for (applying|your "
    r"application|your interest)|we will review)\b",
    re.I,
)
_QUESTION = re.compile(
    r"\b(could you (please )?(share|send|confirm|tell)|please (share|send|confirm|let us know)|what is your|"
    r"when can you join|your (current|expected) (ctc|salary)|notice period)\b",
    re.I,
)


def rules_kind(subject: str, text: str) -> str | None:
    """The rules' reading of a reply, or None when they can't tell."""
    s = f"{subject}\n{text}"
    if _REJECT.search(s):
        return "rejection"
    if _INVITE.search(s) and not _IF.search(s):
        return "interview"
    if _QUESTION.search(s):
        return "question"
    if _ACK.search(s):
        return "acknowledgement"
    return None


# ---------- the label: conversation / task / interview / offer / rejected ----------
#
# Every email reply gets one label, kept on the reply with who decided it (label_by): "rules" (the phrases below, in
# English and the common romanised Hindi and Telugu ones), "ai" (only when the rules are unsure: the cheap model, one
# small prompt, counted in the daily AI allowance as `autoapply_reply`) or "user" (the candidate corrected it; a
# correction is final and nothing automatic changes it again). A "rejected" label never changes the application:
# only the candidate's own tap on "Mark as not selected" does (POST /tracker/{id}/status).

LABELS = ("conversation", "task", "interview", "offer", "rejected")
LABEL_BY = ("rules", "ai", "user")

_L_REJECT = re.compile(
    r"\b(unfortunately|regret to|we regret|not (be )?moving forward|move forward with other|other candidates|"
    r"not (been )?shortlisted|position has been filled|will not be proceeding|decided not to|not selected|"
    r"(selection|select) nahi (hua|hui|ho)|aage nahi badh(a|enge)|"
    r"select (avvaledu|kaaledu|kaledu)|ennika kaaledu)\b",
    re.I,
)
_L_OFFER = re.compile(
    r"\b(offer letter|job offer|pleased to offer|happy to offer|extend (an|the|you an) offer|offer of employment|"
    r"you have been selected|you are selected|welcome (aboard|to the team)|joining date|"
    r"(aapka|apka) selection ho gaya|aap(ko)? select (ho gaye|kiya gaya)|"
    r"meeru select ayyaru|mee selection ayyindi|offer ichhamu)\b",
    re.I,
)
_L_TASK = re.compile(
    r"\b(assignment|take[- ]home|coding (test|challenge|round)|online test|aptitude test|written test|"
    r"assessment (link|test)|complete (the|this) (test|assessment|task|form)|fill (in|out|up)? ?(the|this) "
    r"(attached |google )?form|case study|sample task|"
    r"form bhar ?(ein|en|iye|dijiye|de|do|na)|test (dena|de dijiye|dijiye|dein)|"
    r"form (fill|nimpandi) chey(yandi|andi)|test raa?yandi)\b|"
    r"forms\.gle/|docs\.google\.com/forms|hackerrank\.com|hackerearth\.com|codility\.com|testgorilla\.com",
    re.I,
)
_L_INVITE = re.compile(
    _INVITE.pattern + r"|\b(slot|call (is )?scheduled|scheduled (a|an|your) (call|meeting|interview)|"
    r"interview (ke liye|par aaiye|hoga)|call kar(enge|te hain)|baat karna chahte|"
    r"interview (ki|ku) (raa?vandi|randi)|interview untundi|call chesta(mu|am))\b",
    re.I,
)
_L_CONVO = re.compile(
    _QUESTION.pattern + "|" + _ACK.pattern + r"|\b(kripya|batayein|bataiye|dhanyavaad|shukriya|"
    r"dhanyavadalu|cheppandi|teliyajeyandi)\b",
    re.I,
)


def rules_label(subject: str, text: str) -> str | None:
    """The rules' label of a reply, or None when they are unsure (nothing matched, or both an interview and a task)."""
    s = f"{subject}\n{text}"
    if _L_REJECT.search(s):
        return "rejected"  # "after the interview, we regret…": the rejection wins
    if _L_OFFER.search(s) and not _IF.search(s):
        return "offer"
    invite = bool(_L_INVITE.search(s)) and not _IF.search(s)
    task = bool(_L_TASK.search(s))
    if invite and task:
        return None  # "finish the test, then an interview": let the AI (or the candidate) say
    if invite:
        return "interview"
    if task:
        return "task"
    if _L_CONVO.search(s) or _IF.search(s):
        return "conversation"
    return None


def kind_of(label: str, subject: str = "", text: str = "") -> str:
    """The older "kind" (the interview alert, the forwarded email's subject), from the label."""
    k = {"interview": "interview", "rejected": "rejection", "task": "question", "offer": "offer"}.get(label)
    if k:
        return k
    got = rules_kind(subject, text)
    return got if got in ("question", "acknowledgement") else "other"


def label_of(r: dict[str, Any]) -> str:
    """A stored reply's label (an older reply without one: read by the rules now, else from its kind)."""
    if r.get("label") in LABELS:
        return r["label"]
    got = rules_label(r.get("subject") or "", r.get("text") or "")
    if got:
        return got
    old = {"interview": "interview", "rejection": "rejected", "question": "conversation"}
    return old.get(r.get("kind"), "conversation")


SCHEMA = {
    "type": "object",
    "properties": {"label": {"type": "string", "enum": list(LABELS)}},
    "required": ["label"],
    "additionalProperties": False,
}


def check(raw: Any) -> str:
    label = raw.get("label") if isinstance(raw, dict) else None
    if label not in LABELS:
        raise claude.Unusable("bad_label")
    return label


def prompt(subject: str, text: str) -> str:
    return (
        "Label this reply to a job application with one word: interview (an interview, call or slot), task (a test, "
        "assignment or form to fill), offer, rejected, or conversation (anything else). Use only the text.\n\n"
        f"Subject: {subject[:200]}\n\n{text[:1500]}"
    )


async def call_model(subject: str, text: str) -> str:
    return await claude.ask_models(
        FEATURE,
        [{"type": "text", "text": prompt(subject, text)}],
        SCHEMA,
        check,
        max_tokens=30,
        effort="low",
        timeout_s=TIMEOUT,
        retries=RETRIES,
        http_client=HTTP_CLIENT,
        thinking={"type": "disabled"},
    )


async def classify(db, uid: str, subject: str, text: str) -> tuple[str, str]:
    """(label, by): the rules first; only when they are unsure, the AI (if there is a key and today's allowance).
    With no AI, the allowance used up or an AI failure, the label is "conversation" (by "rules": nothing guessed)."""
    from app.core import ai_quota

    got = rules_label(subject, text)
    if got:
        return got, "rules"
    if not get_settings().anthropic_api_key or not (subject or text).strip():
        return "conversation", "rules"
    try:
        await ai_quota.take(db, FEATURE, uid)
    except Exception:  # noqa: BLE001 — the person's or the site's daily AI limit
        return "conversation", "rules"
    try:
        return await call_model(subject, text), "ai"
    except Exception:  # noqa: BLE001 — unusable or an API error: no guess
        log.warning("auto apply 2.0: labelling a reply with AI failed")
        await ai_quota.note(db, FEATURE, "failed")
        return "conversation", "rules"


async def store_label(db, reply_id: str, label: str, by: str, subject: str = "", text: str = "") -> bool:
    """Keep a reply's label. Rules and AI never overwrite the candidate's own correction (label_by "user")."""
    assert label in LABELS and by in LABEL_BY
    q: dict[str, Any] = {"_id": reply_id}
    if by != "user":
        q["label_by"] = {"$ne": "user"}
    t = now()
    st = {"label": label, "label_by": by, "label_at": t, "kind": kind_of(label, subject, text), "kind_by": by}
    res = await db[AUTO_REPLIES].update_one(q, {"$set": st})
    return res.matched_count == 1


async def latest_interviews(db, uid: str, item_ids: list[str] | None = None) -> dict[str, dict[str, Any]]:
    """{item_id: the newest email reply labelled "interview" for that tracker row} (for interview prep). Each value:
    {id, itemId, subject, text, from, fromName, at (datetime), labelBy}."""
    match: dict[str, Any] = {
        "user_id": uid,
        "item_id": {"$in": list(item_ids)} if item_ids is not None else {"$ne": None},
        "$or": [{"label": "interview"}, {"label": {"$exists": False}, "kind": "interview"}],  # older replies
    }
    pipe = [
        {"$match": match},
        {"$sort": {"received_at": -1}},
        {"$group": {"_id": "$item_id", "r": {"$first": "$$ROOT"}}},
    ]
    out: dict[str, dict[str, Any]] = {}
    async for g in await db[AUTO_REPLIES].aggregate(pipe):
        r = g["r"]
        out[g["_id"]] = {
            "id": r["_id"], "itemId": r.get("item_id"), "subject": r.get("subject") or "", "text": r.get("text") or "",
            "from": r.get("from") or "", "fromName": r.get("from_name") or "", "at": r.get("received_at"),
            "labelBy": r.get("label_by") or "rules",
        }  # fmt: skip
    return out


# ---------- the interview alert ----------


def _phone(v: str | None) -> str:
    d = re.sub(r"\D", "", v or "")
    if len(d) == 10:
        d = "91" + d
    return d if 11 <= len(d) <= 15 else ""


def whatsapp_on(u: dict[str, Any]) -> bool:
    """WhatsApp job messages are opt-in (Profile → Notifications → WhatsApp → Jobs), never on by default."""
    return ((u.get("notify") or {}).get("whatsapp") or {}).get("jobs") is True


def _gateway():
    from app.college import reminders

    return reminders.GATEWAY


async def alert_interview(db, item_id: str, text: str, mailer=None, emailed: bool = False) -> dict[str, Any]:
    """Once per tracker row. → {email, whatsapp, why}."""
    from app.jobs.apply import followups_on

    t = now()
    it = await db[AUTO_ITEMS].find_one_and_update(
        {"_id": item_id, "interview_alert_at": None}, {"$set": {"interview_alert_at": t, "updated_at": t}}
    )
    if not it:
        return {"email": False, "whatsapp": False, "why": "already"}
    if not it.get("interview_at"):
        await db[AUTO_ITEMS].update_one({"_id": item_id}, {"$set": {"interview_at": t}})
    v2 = (await get_site(db))["auto_apply_v2"]
    u = await db[USERS].find_one(
        {"_id": it["user_id"]},
        {"email": 1, "email_lc": 1, "name": 1, "demo": 1, "role": 1, "notify": 1, "phone": 1, "email_bounced": 1,
         "disabled_at": 1},
    )  # fmt: skip
    out: dict[str, Any] = {"email": False, "whatsapp": False, "why": "ok"}
    if not u or u.get("disabled_at") or u.get("demo") or not access.may_mail(u, v2):
        out["why"] = "switch_off"  # while hidden: testers only (admins never); demo accounts never at all
    else:
        from app.autoapply import prep

        link = f"{get_settings().site_url.rstrip('/')}/me/auto-apply/v2?tab=replies"
        if not emailed and u.get("email") and not u.get("email_bounced") and followups_on(u):
            mail = _alert_email(u, text, link, prep.link(item_id))
            out["email"] = await send_safely(mailer or get_mailer(), mail)
        gw = _gateway()
        phone = _phone(u.get("phone"))
        if not whatsapp_on(u):
            out["whatsapp_why"] = "not_opted_in"
        elif not phone:
            out["whatsapp_why"] = "no_phone"
        elif not getattr(gw, "available", False):
            out["whatsapp_why"] = "no_sender"
        else:
            try:
                out["whatsapp"] = bool(await gw.send(phone, f"Nm7: {text} See it: {link}"))
            except Exception:  # noqa: BLE001 — a messaging problem never stops the email
                log.warning("auto apply 2.0: the WhatsApp interview alert failed")
                out["whatsapp_why"] = "failed"
    await db[AUTO_ITEMS].update_one({"_id": item_id}, {"$set": {"interview_alert": out}})
    return out


def _alert_email(u: dict[str, Any], text: str, link: str, prep_link: str = "") -> Email:
    from html import escape

    first = (u.get("name") or "").split(" ")[0] or "there"
    prep = [f"Get ready: practice questions for this role and company: {prep_link}", ""] if prep_link else []
    body = "\n".join(
        [f"Hi {first},", "", text, "", *prep, f"See it in your Auto Apply replies: {link}", "", "Nm7 · nm7.si"]
    )
    prep_html = f'<p><a href="{escape(prep_link)}">Interview prep: practice questions</a></p>' if prep_link else ""
    html = (
        f'<div style="{STYLE}"><p>Hi {escape(first)},</p><p>{escape(text)}</p>{prep_html}'
        f'<p><a href="{escape(link)}">See it in your Auto Apply replies</a></p></div>'
    )
    return Email(to=u["email"], to_name=u.get("name", ""), subject="Interview invitation"[:150], text=body, html=html)


# ---------- the inbox ----------


def _source(it: dict[str, Any]) -> tuple[str, str]:
    """(channel, label) of a company's move: the company's hiring system (A4) or Nm7 (A2)."""
    p = it.get("partner") or {}
    if it.get("channel_v2") == "partner" or p:
        return "partner", f"Hiring system{(' · ' + p['name']) if p.get('name') else ''}"
    return "internal", "On Nm7"


async def entries(db, uid: str) -> list[dict[str, Any]]:
    from app.me.service import ms

    out: list[dict[str, Any]] = []
    async for r in db[AUTO_REPLIES].find({"user_id": uid}).sort("received_at", -1).limit(MAX_ENTRIES):
        kind = r.get("kind") or "other"
        label = label_of(r)
        out.append({
            "id": f"r:{r['_id']}", "source": "email", "channel": "email",
            "label": "Mail to your Nm7 address" if r.get("source") == "address" else "Email to your apply address",
            "verifyLink": r.get("verify_link") or "",
            "itemId": r.get("item_id"), "company": r.get("company") or "", "title": r.get("title") or "",
            "from": r.get("from") or "", "fromName": r.get("from_name") or "", "subject": r.get("subject") or "",
            "text": r.get("text") or "", "at": ms(r.get("received_at")), "kind": kind,
            "kindText": KIND_TEXT.get(kind, "Reply"), "replyLabel": label, "replyLabelBy": r.get("label_by") or "rules",
            "interview": label == "interview", "forwarded": bool(r.get("forwarded")), "demo": bool(r.get("demo")),
            "answered": bool(r.get("answered_at")),  # Integrations E2: the person sent a reply from Nm7
            "prep": bool(label == "interview" and r.get("item_id")),  # the Interview prep card (app/autoapply/prep)
        })  # fmt: skip
    q = {"user_id": uid, "v2": True, "notices.status": {"$in": list(STATUSES)}}
    proj = {"notices": 1, "company": 1, "title": 1, "channel_v2": 1, "partner": 1, "demo": 1}
    async for it in db[AUTO_ITEMS].find(q, proj).sort("updated_at", -1).limit(200):
        channel, label = _source(it)
        for n in it.get("notices") or []:
            st = n.get("status")
            if st not in STATUSES or not n.get("at"):
                continue
            at = ms(n["at"])
            out.append({
                "id": f"n:{it['_id']}:{at}:{st}", "source": "status", "channel": channel, "label": label,
                "itemId": it["_id"], "company": it.get("company") or "", "title": it.get("title") or "",
                "from": "", "fromName": "", "subject": "", "text": n.get("text") or "", "at": at, "status": st,
                "kind": "interview" if st == "interview" else "rejection" if st == "rejected" else "status",
                "kindText": "Interview invite" if st == "interview" else "", "interview": st == "interview",
                "replyLabel": STATUS_LABEL.get(st), "replyLabelBy": "company",
                "forwarded": False, "demo": bool(it.get("demo")), "prep": st == "interview",
            })  # fmt: skip
    out.sort(key=lambda e: -(e["at"] or 0))
    return out[:MAX_ENTRIES]


async def inbox(db, uid: str) -> dict[str, Any]:
    from app.me.service import ms

    u = await db[USERS].find_one({"_id": uid}, {"auto_apply.inbox_seen_at": 1, "auto_apply.inbox_read": 1}) or {}
    a = u.get("auto_apply") or {}
    seen = ms(a.get("inbox_seen_at")) or 0
    read = set(a.get("inbox_read") or [])
    from app.autoapply import stats

    rows = await entries(db, uid)
    labels = dict.fromkeys(LABELS, 0)
    for e in rows:
        e["unread"] = (e["at"] or 0) > seen and e["id"] not in read
        if e.get("replyLabel") in labels:
            labels[e["replyLabel"]] += 1
    return {
        "items": rows,
        "unread": sum(1 for e in rows if e["unread"]),
        "interviews": sum(1 for e in rows if e["interview"]),
        "labels": labels,
        "responseRate": await stats.response_rate(db, uid),
    }


async def unread(db, uid: str) -> int:
    return (await inbox(db, uid))["unread"]


class LabelIn(CamelModel):
    id: str = Field(max_length=200)
    label: Literal["conversation", "task", "interview", "offer", "rejected"]


class ReadIn(CamelModel):
    ids: list[str] = Field(default_factory=list, max_length=100)


@router.get("/inbox")
async def get_inbox(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.autoapply.v2 import _allowed

    await _allowed(db, auth.user.id)
    return await inbox(db, auth.user.id)


@router.post("/inbox/read")
async def mark_read(body: ReadIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.autoapply.v2 import _allowed

    uid = auth.user.id
    await _allowed(db, uid)
    if body.ids:
        ids = [str(x)[:200] for x in body.ids]
        await db[USERS].update_one(
            {"_id": uid}, {"$push": {"auto_apply.inbox_read": {"$each": ids, "$slice": -READ_KEEP}}}
        )
    else:
        await db[USERS].update_one(
            {"_id": uid}, {"$set": {"auto_apply.inbox_seen_at": now(), "auto_apply.inbox_read": []}}
        )
    return await inbox(db, uid)


@router.post("/inbox/label")
async def set_label(body: LabelIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """The candidate's own label for an email reply: kept as final (label_by "user"). It changes nothing else: a
    "rejected" label never marks the application; that is the "Mark as not selected" button's job."""
    from app.autoapply.v2 import _allowed

    uid = auth.user.id
    await _allowed(db, uid)
    rid = body.id[2:] if body.id.startswith("r:") else body.id
    r = await db[AUTO_REPLIES].find_one({"_id": rid, "user_id": uid}, {"subject": 1, "text": 1})
    if not r:
        raise ApiError(404, "not_found", "Not found.")
    await store_label(db, rid, body.label, "user", r.get("subject") or "", r.get("text") or "")
    return await inbox(db, uid)
