"""Auto Apply 2.0, phase A7: the candidate's week (in-app and one email) and the rule that keeps routine Auto Apply
emails to one a day.

  GET  /api/me/auto-apply/v2/week     the last 7 days: applications sent by channel, viewed, replies, interviews,
                                      questions waiting, jobs ready, this week's list (Weekly digest mode)
  GET  /api/me/weekly-report          P2e: the weekly report for every job seeker, on / off and its consent text
  PUT  /api/me/weekly-report {on, consent}
  POST /api/public/weekly-report/stop {token}    the email's "Stop these emails" link (takes the consent back)
  GET  /api/admin/weekly-report?user=  sent counts per week, and one person's email as it would go now

The one-email-a-day rule for a person in Auto Apply 2.0 (their part of the morning run, app/autoapply/engine.py):
  - On the weekly day (Monday, IST) the weekly summary is the only routine email. It also carries today's "N jobs
    ready" count and, in Weekly digest mode, this week's list to approve (the weekly digest email). The morning list
    is still made in-app that day, but not emailed.
  - On other days at most one: the A6 morning email ("N jobs ready to apply", which now also says what Auto Apply did
    today), or, when no job is ready, today's summary ("Auto Apply today: …") when something happened.
  - Today's Auto Apply summary emails (the old daily summary and the old weekly report) are never sent to a 2.0 person
    on top of these.
  Event emails are not routine and are not merged: a company's reply forwarded from the apply address, the interview
  alert, and the status updates (A2). Every 2.0 email goes only through access.may_mail (while the switch is OFF:
  listed testers only, never admins or demo accounts), to a confirmed, unbounced address, and never after "Stop these
  emails".
"""

from datetime import datetime, timedelta
from html import escape
from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.auth.deps import CustomerAuth
from app.autoapply import access, rules, stats
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import AUTO_ITEMS, AUTO_MORNINGS, AUTO_REPLIES, DB, USERS
from app.core.email import Email, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import keyed_hash, same
from app.core.time import IST, now
from app.trust import consent as C

router = APIRouter(prefix="/api/me/auto-apply/v2", tags=["auto apply 2.0"])

WEEKDAY = 0  # Monday (IST): the weekly summary
DIGEST_SHOWN = 10


def week_key(t: datetime) -> str:
    c = t.astimezone(IST).isocalendar()
    return f"{c.year}-W{c.week:02d}"


def weekly_day(t: datetime) -> bool:
    return t.astimezone(IST).weekday() == WEEKDAY


async def week(db, uid: str, t: datetime | None = None) -> dict[str, Any]:
    """The candidate's last 7 days, counted from their own records (nothing estimated)."""
    from app.autoapply.onetap import listing
    from app.me.service import ms

    t = t or now()
    since = t - timedelta(days=7)
    got = await stats.by_channel(db, since, t, user_id=uid)
    by = [{"key": k, "label": label, "sent": int((got.get(k) or {}).get("sent", 0))} for k, label in stats.CHANNELS]
    from app.core.db import APPLICATIONS

    q = {"user_id": uid, "v2": True, "created_at": {"$gte": since}}
    viewed = await db[APPLICATIONS].count_documents(
        {**q, "$or": [{"status": {"$in": ["viewed", "shortlisted", "interview", "offer"]}},
                      {"timeline.status": "viewed"}]}
    )  # fmt: skip
    emails = await db[AUTO_REPLIES].count_documents({"user_id": uid, "received_at": {"$gte": since}})
    moves = 0
    interviews = 0
    async for r in await db[AUTO_ITEMS].aggregate([
        {"$match": {"user_id": uid, "v2": True, "notices.at": {"$gte": since}}},
        {"$project": {"notices": 1, "interview_at": 1}},
        {"$unwind": "$notices"},
        {"$match": {"notices.at": {"$gte": since}, "notices.status": {"$in": ["shortlisted", "interview", "offer",
                                                                               "rejected"]}}},
        {"$group": {"_id": None, "n": {"$sum": 1},
                    "iv": {"$sum": {"$cond": [{"$eq": ["$notices.status", "interview"]}, 1, 0]}}}},
    ]):  # fmt: skip
        moves, interviews = int(r["n"]), int(r["iv"])
    interviews += await db[AUTO_ITEMS].count_documents(
        {"user_id": uid, "v2": True, "interview_at": {"$gte": since}, "notices.status": {"$ne": "interview"}}
    )
    u = await db[USERS].find_one({"_id": uid}, {"auto_apply": 1}) or {}
    a = u.get("auto_apply") or {}
    mode = rules.mode_of(a)
    approvals = await db[AUTO_ITEMS].count_documents({"user_id": uid, "state": "waiting_approval"})
    digest = []
    if mode == "digest":
        async for it in (
            db[AUTO_ITEMS]
            .find({"user_id": uid, "state": "waiting_approval"}, {"title": 1, "company": 1, "score": 1})
            .sort("score", -1)
            .limit(DIGEST_SHOWN)
        ):
            digest.append({"id": it["_id"], "title": it.get("title") or "", "company": it.get("company") or "",
                           "score": it.get("score")})  # fmt: skip
    return {
        "since": ms(since),
        "until": ms(t),
        "sent": sum(x["sent"] for x in by),
        "byChannel": by,
        "viewed": viewed,
        "replies": emails + moves,
        "interviews": interviews,
        "waiting": await db[AUTO_ITEMS].count_documents({"user_id": uid, "state": "needs_answer"}),
        "ready": (await listing(db, uid))["open"],
        "approvals": approvals,
        "mode": mode,
        "digest": digest,
        "lastEmailWeek": a.get("v2_week") or None,
        "perApp": await site_per_app(db),  # minutes per application (Admin → Auto Apply)
    }


def _lines(w: dict[str, Any], links: bool = False) -> list[str]:
    """links: the email lists this week's jobs with their own Approve / Skip links instead of plain lines."""
    parts = [f"{x['label']} {x['sent']}" for x in w["byChannel"] if x["sent"]]
    lines = [
        f"Last 7 days: {w['sent']} application{'s' if w['sent'] != 1 else ''} sent"
        + (f" ({', '.join(parts)})" if parts else "")
        + f" · viewed {w['viewed']} · replies {w['replies']} · interviews {w['interviews']}.",
    ]
    if w["sent"]:
        lines.append(
            f"Time saved: about {minutes_saved(w['sent'], w.get('perApp') or MINUTES_PER_APPLICATION)} minutes."
        )
    if w["waiting"]:
        lines.append(f"{w['waiting']} question{'s are' if w['waiting'] != 1 else ' is'} waiting for your answer.")
    if w["ready"]:
        lines.append(f"{w['ready']} job{'s are' if w['ready'] != 1 else ' is'} ready for you to apply to yourself.")
    if w["mode"] == "digest" and w["approvals"]:
        lines.append(f"This week's list: {w['approvals']} job{'s' if w['approvals'] != 1 else ''} waiting for your "
                     "approval. Nothing is sent until you approve.")  # fmt: skip
        if not links:
            for d in w["digest"]:
                lines.append(
                    f"· {d['title']} at {d['company']}"
                    + (f" (match {d['score']})" if d.get("score") is not None else "")
                )
    return lines


def worth_sending(w: dict[str, Any]) -> bool:
    return bool(w["sent"] or w["replies"] or w["waiting"] or w["ready"] or (w["mode"] == "digest" and w["approvals"]))


async def send_weekly(db, mailer, u: dict[str, Any], w: dict[str, Any]) -> bool:
    from app.autoapply.summary import _mail

    buttons = [("See my week", "/me/auto-apply/v2?tab=week")]
    if w["mode"] == "digest" and w["approvals"]:
        buttons.insert(0, ("Approve this week's list", "/me/auto-apply/v2?tab=approve"))
    if w["ready"]:
        buttons.append(("Jobs ready", "/me/auto-apply/v2?tab=ready"))
    subject = "Your Auto Apply week" + (" · this week's list" if w["mode"] == "digest" and w["approvals"] else "")
    rows = []
    if w["mode"] == "digest" and w["approvals"]:
        from app.autoapply.approvelink import email_rows
        from app.autoapply.summary import APPROVE_LINE

        rows = await email_rows(db, u["_id"], DIGEST_SHOWN)
    lines = _lines(w, links=bool(rows)) + ([APPROVE_LINE] if rows else [])
    return await send_safely(mailer, _mail(u, subject, lines, buttons, rows))


async def routine(db, u: dict[str, Any], site: dict[str, Any], day: str, mailer=None) -> dict[str, Any]:
    """After a 2.0 person's part of the morning run: the in-app morning list, and at most ONE routine email."""
    from app.autoapply import onetap
    from app.autoapply.summary import _can_email, after_run

    t = now()
    v2 = site["auto_apply_v2"]
    fresh = await db[USERS].find_one({"_id": u["_id"]}) or u
    mail_ok = mailer is not None and access.may_mail(fresh, v2) and _can_email(fresh)
    out = {"listed": 0, "weekly": False, "morning": False, "daily": False}
    wk = week_key(t)
    if (
        mail_ok
        and weekly_day(t)
        and (fresh.get("auto_apply") or {}).get("v2_week") != wk
        and (fresh.get("weekly_report") or {}).get("week") != wk  # the weekly report went first: one a week
    ):
        out["listed"] = await onetap.morning(db, fresh, site, day, None)  # in-app only today
        w = await week(db, fresh["_id"], t)
        if worth_sending(w) and await send_weekly(db, mailer, fresh, w):
            await db[USERS].update_one(
                {"_id": fresh["_id"]},
                {
                    "$set": {
                        "auto_apply.v2_week": wk,
                        "auto_week": wk,
                        "auto_summary_day": day,
                        "weekly_report.week": wk,
                    }
                },
            )
            await count_sent(db, wk, "auto_apply")
            await db[AUTO_MORNINGS].update_one({"_id": f"{fresh['_id']}:{day}"}, {"$set": {"mailed_in": "weekly"}})
            out["weekly"] = True
            return out
    else:
        out["listed"] = await onetap.morning(db, fresh, site, day, mailer if mail_ok else None)
    m = await db[AUTO_MORNINGS].find_one({"_id": f"{fresh['_id']}:{day}"}, {"mailed_at": 1}) or {}
    out["morning"] = bool(m.get("mailed_at"))
    if mail_ok and not out["morning"]:
        got = await after_run(db, mailer, fresh, day, weekly=False)  # today's summary, when something happened
        out["daily"] = got["daily"]
    return out


@router.get("/week")
async def get_week(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.autoapply.v2 import _allowed

    await _allowed(db, auth.user.id)
    w = await week(db, auth.user.id)
    return {**w, "lines": _lines(w), "rule": "One routine Auto Apply email a day at most: the weekly summary on "
            "Mondays, otherwise the morning “jobs ready” email or today’s summary. Replies and interview alerts come "
            "as they happen."}  # fmt: skip


# ---------- the weekly report for every job seeker (P2e) ----------
#
# The same weekly email, for everyone who is looking for a job, not only Auto Apply people: applied this week,
# replies, interviews and the time Nm7 saved them. It goes on the weekly day (Monday, IST) from REPORT_HOUR, through
# the automation pass, only to a job seeker who opted in (their own consent purpose, "weekly_report", from Profile &
# settings → Notifications), to a confirmed, unbounced address, never to demo people, and never with nothing to
# report. One email a person a week (users.weekly_report.week, claimed before sending): a person whose Auto Apply
# week went that week gets only that one, and the Auto Apply week never goes after this one. "Stop these emails"
# takes the consent back. English, Telugu or Hindi (their Easy dashboard language; English while Telugu and Hindi are
# hidden). Admin → Auto Apply previews it for a person and shows how many went each week.

MINUTES_PER_APPLICATION = 6  # the default; Admin → Auto Apply sets it (site auto_apply.minutes_per_app, 1-60)
REPORT_PURPOSE = "weekly_report"
REPORT_HOUR = 10  # IST: after the Auto Apply morning run (from 07:00) has sent its own weeks
AUTO_WAIT_UNTIL = 14  # IST: until then an Auto Apply person whose run hasn't happened today waits for it
REPORT_BATCH = 300  # people looked at per pass
REPORT_WEEKS = 8  # weeks of sent counts on the admin page
REPLY_STATES = ("shortlisted", "interview", "offer", "rejected")
REPORT_STYLE = "font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.5;color:#111;max-width:480px"

C.add_purpose(C.Purpose(REPORT_PURPOSE, "Weekly email about my job search",
    "Once a week we email you what happened in your job search on Nm7: how many jobs you applied to, replies from "
    "companies, interviews, and about how much time Nm7 saved you. We count it from your own applications; nothing "
    "new is collected. No email in a week with nothing to report. If you take this back, the emails stop now.",
    1))  # fmt: skip

admin = APIRouter(prefix="/api/admin/weekly-report", tags=["weekly report"])
me = APIRouter(prefix="/api/me/weekly-report", tags=["weekly report"])
public = APIRouter(prefix="/api/public/weekly-report", tags=["weekly report"])

TEXT: dict[str, dict[str, str]] = {
    "en": {
        "subject": "Your job search this week",
        "hi": "Hi {name},",
        "intro": "Here is your week on Nm7:",
        "applied": "Applied: {n}",
        "replies": "Replies from companies: {n}",
        "interviews": "Interviews: {n}",
        "saved": "Time saved: about {t}",
        "minutes": "{n} minutes",
        "hours": "{h} h {m} min",
        "button": "See my applications",
        "why": "You get this once a week, only when there is something to report.",
        "stop": "Stop these emails",
    },
    "te": {
        "subject": "ఈ వారం మీ ఉద్యోగ వెతుకులాట",
        "hi": "హాయ్ {name},",
        "intro": "Nm7లో మీ ఈ వారం:",
        "applied": "అప్లై చేసినవి: {n}",
        "replies": "కంపెనీల నుండి జవాబులు: {n}",
        "interviews": "ఇంటర్వ్యూలు: {n}",
        "saved": "ఆదా అయిన సమయం: సుమారు {t}",
        "minutes": "{n} నిమిషాలు",
        "hours": "{h} గం {m} ని",
        "button": "నా అప్లికేషన్లు చూడండి",
        "why": "చెప్పడానికి ఏదైనా ఉన్నప్పుడు మాత్రమే, వారానికి ఒకసారి వస్తుంది.",
        "stop": "ఈ ఈమెయిల్స్ ఆపండి",
    },
    "hi": {
        "subject": "इस हफ़्ते आपकी नौकरी की तलाश",
        "hi": "नमस्ते {name},",
        "intro": "Nm7 पर आपका यह हफ़्ता:",
        "applied": "अप्लाई किए: {n}",
        "replies": "कंपनियों के जवाब: {n}",
        "interviews": "इंटरव्यू: {n}",
        "saved": "बचा हुआ समय: लगभग {t}",
        "minutes": "{n} मिनट",
        "hours": "{h} घंटे {m} मिनट",
        "button": "मेरे आवेदन देखें",
        "why": "यह हफ़्ते में एक बार आता है, सिर्फ़ तब जब बताने को कुछ हो।",
        "stop": "ये ईमेल बंद करें",
    },
}  # Telugu and Hindi are AI drafts until a native speaker checks them (like the job alert emails)


def per_app(site: dict[str, Any]) -> int:
    """Minutes one application takes by hand: Admin → Auto Apply's setting (the same number as the dashboard pill's
    "min saved"), kept within 1-60; the default when unset."""
    try:
        n = int((site.get("auto_apply") or {}).get("minutes_per_app") or MINUTES_PER_APPLICATION)
    except (TypeError, ValueError):
        n = MINUTES_PER_APPLICATION
    return min(60, max(1, n))


async def site_per_app(db) -> int:
    from app.site import get_site

    return per_app(await get_site(db))


def minutes_saved(applied: int, per: int = MINUTES_PER_APPLICATION) -> int:
    return int(applied) * per


async def report_numbers(db, uid: str, t: datetime | None = None, per: int | None = None) -> dict[str, Any]:
    """The job seeker's last 7 days from their own records: applications (every way they applied), replies
    (a company's email reply, or an application moved to shortlisted / interview / offer / rejected) and interviews.
    `per`: minutes per application (Admin → Auto Apply); read from the site settings when not given."""
    from app.core.db import APPLICATIONS, HIRE_SLOTS

    t = t or now()
    if per is None:
        per = await site_per_app(db)
    since = t - timedelta(days=7)
    applied = await db[APPLICATIONS].count_documents({"user_id": uid, "created_at": {"$gte": since}})
    moved = await db[APPLICATIONS].count_documents(
        {"user_id": uid, "timeline": {"$elemMatch": {"status": {"$in": list(REPLY_STATES)}, "at": {"$gte": since}}}}
    )
    replies = moved + await db[AUTO_REPLIES].count_documents({"user_id": uid, "received_at": {"$gte": since}})
    interviews = await db[APPLICATIONS].count_documents(
        {"user_id": uid, "$or": [{"timeline": {"$elemMatch": {"status": "interview", "at": {"$gte": since}}}},
                                 {"interview.at": {"$gte": since}}]}
    )  # fmt: skip
    interviews += await db[HIRE_SLOTS].count_documents({"user_id": uid, "booked_at": {"$gte": since}})
    return {
        "applied": applied,
        "replies": replies,
        "interviews": interviews,
        "minutesSaved": minutes_saved(applied, per),
    }


def report_worth(n: dict[str, Any]) -> bool:
    return bool(n["applied"] or n["replies"] or n["interviews"])


def _took(tx: dict[str, str], minutes: int) -> str:
    if minutes < 60:
        return tx["minutes"].format(n=minutes)
    return tx["hours"].format(h=minutes // 60, m=minutes % 60)


def report_unsub_token(uid: str) -> str:
    return f"{uid}.{keyed_hash('weekly-report-unsub', uid)[:32]}"


def report_unsub_user(token: str) -> str | None:
    uid, _, sig = (token or "").rpartition(".")
    return uid if uid and sig and same(sig, keyed_hash("weekly-report-unsub", uid)[:32]) else None


def report_email(u: dict[str, Any], n: dict[str, Any], lang: str = "en") -> Email:
    """Short, plain and phone-sized: four lines, one button, the stop link."""
    tx = TEXT.get(lang, TEXT["en"])
    site = get_settings().site_url.rstrip("/")
    first = (u.get("name") or "").split(" ")[0] or "there"
    link = f"{site}/me/jobs"
    stop = f"{site}/stop-alerts#t={report_unsub_token(u['_id'])}&k=weekly"
    lines = [tx["applied"].format(n=n["applied"]), tx["replies"].format(n=n["replies"]),
             tx["interviews"].format(n=n["interviews"])]  # fmt: skip
    if n["minutesSaved"]:
        lines.append(tx["saved"].format(t=_took(tx, n["minutesSaved"])))
    hi = tx["hi"].format(name=first)
    text = "\n".join([hi, "", tx["intro"], *lines, "", f"{tx['button']}: {link}", "", tx["why"],
                      f"{tx['stop']}: {stop}", "", "Nm7 · nm7.si"])  # fmt: skip
    rows = "".join(f'<p style="margin:4px 0">{escape(x)}</p>' for x in lines)
    html = (
        f'<div style="{REPORT_STYLE}"><p>{escape(hi)}</p><p>{escape(tx["intro"])}</p>{rows}'
        f'<p style="margin:20px 0"><a href="{escape(link)}" style="display:inline-block;padding:12px 18px;'
        f'background:#111827;color:#fff;border-radius:8px;text-decoration:none">{escape(tx["button"])}</a></p>'
        f'<p style="color:#666;font-size:13px">{escape(tx["why"])} '
        f'<a href="{escape(stop)}" style="color:#666">{escape(tx["stop"])}</a></p></div>'
    )
    return Email(to=u["email"], to_name=u.get("name", ""), subject=tx["subject"], text=text, html=html,
                 headers={"List-Unsubscribe": f"<{stop}>"})  # fmt: skip


def _email_off(u: dict[str, Any]) -> bool:
    """Every email turned off in Notifications, or this one."""
    e = (u.get("notify") or {}).get("email")
    return e is False or (isinstance(e, dict) and e.get("weekly") is False)


def report_lang(u: dict[str, Any], site: dict[str, Any]) -> str:
    from app.site import lang_for

    return lang_for(site, (u.get("simple") or {}).get("lang"))


async def count_sent(db, wk: str, kind: str, n: int = 1) -> None:
    """kind: "report" (this email), "auto_apply" (the Auto Apply week), "empty" (nothing to report), "failed"."""
    from app.core.db import WEEKLY_REPORTS

    await db[WEEKLY_REPORTS].update_one({"_id": wk}, {"$inc": {kind: n}, "$set": {"at": now()}}, upsert=True)


async def claim_week(db, uid: str, wk: str) -> bool:
    """The once-a-week marker, taken before sending, so two passes (or two servers) never send twice."""
    got = await db[USERS].update_one(
        {"_id": uid, "weekly_report.week": {"$ne": wk}}, {"$set": {"weekly_report.week": wk}}
    )
    return bool(got.modified_count)


def _query(wk: str) -> dict[str, Any]:
    return {"role": "customer", "email_verified_at": {"$ne": None}, "email_bounced": {"$ne": True},
            "deleted_at": None, "disabled_at": None, "demo": {"$ne": True}, "weekly_report.week": {"$ne": wk},
            "auto_week": {"$ne": wk}}  # fmt: skip


async def send_reports(db, mailer, limit: int = REPORT_BATCH, t: datetime | None = None) -> int:
    """One pass on the weekly day: up to `limit` opted-in job seekers who haven't had this week's email yet."""
    from app.core.db import TRUST_CONSENTS
    from app.core.time import ist_day
    from app.site import get_site

    t = t or now()
    if not weekly_day(t) or t.astimezone(IST).hour < REPORT_HOUR or mailer is None:
        return 0
    wk = week_key(t)
    p = C.PURPOSES[REPORT_PURPOSE]
    opted = await db[TRUST_CONSENTS].distinct(
        "user_id", {"purpose": REPORT_PURPOSE, "withdrawn_at": None, "version": {"$gte": p.version}}
    )
    if not opted:
        return 0
    site = await get_site(db)
    aa_on = bool(site["auto_apply"].get("on"))
    day, late = ist_day(), t.astimezone(IST).hour >= AUTO_WAIT_UNTIL
    sent = 0
    async for u in db[USERS].find({**_query(wk), "_id": {"$in": opted}}).limit(limit):
        if _email_off(u):
            continue
        a = u.get("auto_apply") or {}
        if aa_on and a.get("on") and not a.get("admin_paused") and a.get("run_day") != day and not late:
            continue  # their Auto Apply run (and its week) comes first this morning
        if not await C.has(db, u["_id"], REPORT_PURPOSE) or not await claim_week(db, u["_id"], wk):
            continue
        n = await report_numbers(db, u["_id"], t, per_app(site))
        if not report_worth(n):
            await count_sent(db, wk, "empty")
            continue
        if await send_safely(mailer, report_email(u, n, report_lang(u, site))):
            sent += 1
            await db[USERS].update_one({"_id": u["_id"]}, {"$set": {"weekly_report.sent_at": t}})
            await count_sent(db, wk, "report")
        else:
            await count_sent(db, wk, "failed")
    return sent


# --- the job seeker's switch (Profile & settings → Notifications) and the email's stop link ---


class ReportIn(CamelModel):
    on: bool
    consent: bool = False  # the person ticked the text shown next to the switch


async def _report_out(db, uid: str) -> dict[str, Any]:
    p = C.PURPOSES[REPORT_PURPOSE]
    u = await db[USERS].find_one({"_id": uid}, {"notify": 1}) or {}
    return {"on": await C.has(db, uid, REPORT_PURPOSE) and not _email_off(u), "purpose": REPORT_PURPOSE,
            "title": p.title, "text": p.text, "minutesPerApplication": await site_per_app(db)}  # fmt: skip


@me.get("")
async def my_report(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await _report_out(db, auth.user.id)


@me.put("")
async def set_report(body: ReportIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    if body.on:
        if not await C.has(db, uid, REPORT_PURPOSE):
            if not body.consent:
                raise ApiError(400, "consent_needed", "Please agree to the weekly email first (tick the box).")
            await C.grant(db, uid, REPORT_PURPOSE, "settings", age_gate=False)
        await db[USERS].update_one({"_id": uid}, {"$unset": {"notify.email.weekly": ""}})
    else:
        await C.withdraw(db, uid, REPORT_PURPOSE, "settings")
    return await _report_out(db, uid)


class StopIn(CamelModel):
    token: str = Field(min_length=10, max_length=200)


@public.post("/stop")
async def stop_report(body: StopIn, request: Request, db: DB) -> dict[str, Any]:
    from app.auth.sessions import client_ip
    from app.autoapply.summary import UNSUB_RULES

    key = f"weekly-report-unsub:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, UNSUB_RULES)
    await rate_limit.record(db, key)
    uid = report_unsub_user(body.token)
    if not uid or not await db[USERS].find_one({"_id": uid}, {"_id": 1}):
        raise ApiError(
            404, "invalid_link", "This link doesn’t work. You can turn this email off in Profile & settings."
        )
    await C.withdraw(db, uid, REPORT_PURPOSE, "link")
    return {"ok": True}


# --- Admin → Auto Apply: sent counts and a preview for one person ---


@admin.get("")
async def report_admin(db: DB, _: AdminAuth("jobs"), user: str = Query("", max_length=200)) -> dict[str, Any]:
    """The last weeks' counts, and with ?user= (an email or a user id) that person's email as it would go now."""
    from app.core.db import TRUST_CONSENTS, WEEKLY_REPORTS
    from app.site import get_site

    weeks = []
    async for r in db[WEEKLY_REPORTS].find().sort("_id", -1).limit(REPORT_WEEKS):
        weeks.append({"week": r["_id"], "sent": int(r.get("report", 0)), "autoApply": int(r.get("auto_apply", 0)),
                      "empty": int(r.get("empty", 0)), "failed": int(r.get("failed", 0))})  # fmt: skip
    p = C.PURPOSES[REPORT_PURPOSE]
    out: dict[str, Any] = {
        "weeks": weeks,
        "optedIn": len(await db[TRUST_CONSENTS].distinct(
            "user_id", {"purpose": REPORT_PURPOSE, "withdrawn_at": None, "version": {"$gte": p.version}})),
        "minutesPerApplication": await site_per_app(db),
        "thisWeek": week_key(now()),
        "preview": None,
    }  # fmt: skip
    q = user.strip()
    if q:
        u = await db[USERS].find_one({"$or": [{"_id": q}, {"email_lc": q.lower()}]})
        if not u or u.get("role") != "customer":
            raise ApiError(404, "not_found", "No job seeker with that email or id.")
        n = await report_numbers(db, u["_id"])
        lang = report_lang(u, await get_site(db))
        mail = report_email(u, n, lang)
        why = []
        if not await C.has(db, u["_id"], REPORT_PURPOSE):
            why.append("has not opted in")
        if _email_off(u):
            why.append("turned the email off")
        if not u.get("email_verified_at") or u.get("email_bounced"):
            why.append("email not confirmed or bounced")
        if u.get("demo"):
            why.append("demo account")
        if not report_worth(n):
            why.append("nothing to report this week")
        wk = week_key(now())
        if (u.get("weekly_report") or {}).get("week") == wk or u.get("auto_week") == wk:
            why.append("already had this week's email")
        tok = report_unsub_token(u["_id"])  # the preview never shows the person's working stop link
        out["preview"] = {"userId": u["_id"], "email": u.get("email"), "lang": lang, "numbers": n,
                          "wouldSend": not why, "why": why, "subject": mail.subject,
                          "text": mail.text.replace(tok, "preview"),
                          "html": mail.html.replace(tok, "preview")}  # fmt: skip
    return out
