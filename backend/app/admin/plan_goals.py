# ruff: noqa: E501  (dense definitions)
"""Admin → Daily report → "Plan goals": the ten numbers the plan is judged by, each with a plain definition.

Worked out inside the daily snapshot (daily_reports.planGoals, the report's own caching: once a day from 06:30 IST or
"Refresh now"), never per page view. Counted in MongoDB: count_documents and small aggregations on indexed fields;
the only list read is the ids of the last 7 days' sign-ups (capped at SIGNUPS_CAP). Demo, test and persona accounts,
admins, deleted and disabled accounts are never counted (the setup funnel's PEOPLE rule).

A goal whose denominator is under MIN_BASE says "not enough data" (value None, enough False) instead of a number
that would mislead. A goal whose records only started recently says "collecting since <day>" (collectingSince).

  firstReadyMinutes  median minutes from sign-up to the first application Nm7 got ready for them (an Auto Apply
                     application ready to send, waiting for approval, queued, sent or applied, or an application
                     they made on Nm7), for sign-ups of the last 7 days that have one
  onboardingDone     % of the last 7 days' sign-ups who finished their quick start (users.setup.<role>.done_at)
  active3Days        people active on 3 or more different days of the last 7 (users.active_days, recorded from
                     the day this shipped: "collecting since" until a full week is recorded)
  appsPerActive      applications made in the last 7 days ÷ people active in the last 7 days (users.last_active_at)
  replyRate          % of the last 30 days' Auto Apply applications sent through Nm7 or by email that got a reply
                     (app/autoapply/stats.by_channel: shortlisted, interview, offer or an email reply)
  interviewsWeek     interviews booked with companies on Nm7 in the last 7 days (hire_slots booked)
  whatsappOn         % of active people who turned on WhatsApp job messages (0 while the WhatsApp gateway isn't
                     connected)
  helperFillRate     the Apply helper's fill rate over the last 7 days (app/autoapply/helper.fill_rate)
  aiPerApplication   AI calls of the last 7 days × the estimated ₹ per call ÷ applications of the last 7 days
  invitesPerActive   squad invites sent on WhatsApp in the last 7 days ÷ active people, with the squad funnel beside
                     it (app/me/squad.funnel): invited / joined / purchased - reward given / taken back on a refund
"""

import logging
import statistics
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.db import AI_USAGE, APPLICATIONS, AUTO_ITEMS, HIRE_SLOTS, USERS
from app.core.time import ist_day, now

log = logging.getLogger("nm7.daily_report")

DAYS = 7
REPLY_DAYS = 30
MIN_BASE = 5  # fewer than this in the denominator: "not enough data"
SIGNUPS_CAP = 5000
NE = {"$ne": True}
# an Auto Apply application that was ready: ready to send (one tap / email kit), waiting for approval, queued, sent,
# applied, or a one-tap kit that expired after being ready
READY_STATES = ("ready", "waiting_approval", "queued", "sent", "applied", "expired")
SETUP_ROLES = ("jobseeker", "student", "expert")

DEFINITIONS = {
    "firstReadyMinutes": ("Minutes from sign-up to first ready application",
                          "Median minutes from signing up to the first application Nm7 got ready for the person (an Auto Apply application ready to send, waiting for approval, queued, sent or applied, or one they applied with on Nm7). People who signed up in the last 7 days and have one."),
    "onboardingDone": ("Onboarding finished",
                       "Of the people who signed up in the last 7 days, the share who finished their quick start (profile setup)."),
    "active3Days": ("Active 3+ days a week",
                    "People who used the site on 3 or more different days in the last 7 days."),
    "appsPerActive": ("Applications per active user per week",
                      "Applications made in the last 7 days, divided by the people who used the site in the last 7 days."),
    "replyRate": ("Reply rate",
                  "Of the applications sent through Nm7 or by email in the last 30 days, the share where the company replied (an email reply, or the application moved to shortlisted, interview or offer)."),
    "interviewsWeek": ("Interviews from companies on Nm7 per week",
                       "Interview times booked with companies hiring on Nm7 in the last 7 days."),
    "whatsappOn": ("WhatsApp on",
                   "Of the people who used the site in the last 7 days, the share who turned on WhatsApp job messages. 0 until the WhatsApp channel is connected."),
    "helperFillRate": ("Apply helper fill rate",
                       "Of the form fields on company application pages where the Apply helper ran in the last 7 days, the share it filled."),
    "aiPerApplication": ("AI cost per application",
                         "Estimated AI spend of the last 7 days (AI calls × the estimated cost of one call), divided by the applications made in the last 7 days."),
    "invitesPerActive": ("Invites per active user",
                         "Squad invites sent on WhatsApp in the last 7 days, divided by the people who used the site in the last 7 days. Beside it: invites sent, friends who joined with an invite link, friends who bought a plan (reward given, or waiting for a check) and rewards taken back after a refund. 0 until Squad invites are on."),
}  # fmt: skip


def people() -> dict[str, Any]:
    from app.setup.funnel import PEOPLE

    return dict(PEOPLE)


def goal(key: str, value: float | None, unit: str, base: int | None = None, note: str = "",
         collecting_since: str | None = None, parts: dict[str, int] | None = None) -> dict[str, Any]:  # fmt: skip
    """One goal. With a `base` (the denominator) under MIN_BASE the value is withheld: "not enough data". `parts`: the
    counts behind it, when the tile shows them (the squad invite funnel)."""
    label, definition = DEFINITIONS[key]
    enough = base is None or base >= MIN_BASE
    out = {"key": key, "label": label, "definition": definition, "unit": unit, "value": value if enough else None,
           "enough": enough, "base": base, "note": note, "collectingSince": collecting_since}  # fmt: skip
    if parts is not None:
        out["parts"] = parts
    return out


def _ratio(a: float, b: int, digits: int = 1) -> float | None:
    return round(a / b, digits) if b else None


def _pct(a: int, b: int) -> float | None:
    return round(100 * a / b, 1) if b else None


async def _signups(db, since: datetime) -> list[dict[str, Any]]:
    q = {**people(), "role": {"$in": ["customer", "expert"]}, "created_at": {"$gte": since}}
    fields = {"created_at": 1, **{f"setup.{r}.done_at": 1 for r in SETUP_ROLES}}
    return await db[USERS].find(q, fields).sort("created_at", -1).limit(SIGNUPS_CAP).to_list(SIGNUPS_CAP)


async def _first_ready(db, ids: list[str]) -> dict[str, datetime]:
    """{user id: when their first application was ready}: one small aggregation per collection, grouped by person."""
    first: dict[str, datetime] = {}
    if not ids:
        return first
    for coll, match in ((AUTO_ITEMS, {"user_id": {"$in": ids}, "state": {"$in": list(READY_STATES)}}),
                        (APPLICATIONS, {"user_id": {"$in": ids}, "job_id": {"$exists": True}})):  # fmt: skip
        pipe = [{"$match": match}, {"$group": {"_id": "$user_id", "at": {"$min": "$created_at"}}}]
        async for r in await db[coll].aggregate(pipe):
            at = r.get("at")
            if isinstance(at, datetime) and (r["_id"] not in first or at < first[r["_id"]]):
                first[r["_id"]] = at
    return first


def _aware(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=UTC)


async def _active3(db, t: datetime) -> tuple[int, str | None]:
    """(people active on 3+ of the last 7 days, the day recording started while that's under a week ago)."""
    days = [ist_day(t - timedelta(days=i)) for i in range(DAYS)]
    pipe = [
        {"$match": {"active_days": {"$in": days}, **people()}},
        {"$project": {"n": {"$size": {"$setIntersection": ["$active_days", days]}}}},
        {"$match": {"n": {"$gte": 3}}},
        {"$count": "n"},
    ]
    n = 0
    async for r in await db[USERS].aggregate(pipe):
        n = int(r["n"])
    oldest = await db[USERS].find_one({"active_days": {"$exists": True}}, {"active_days": 1}, sort=[("active_days", 1)])
    since = min((oldest or {}).get("active_days") or [days[0]])
    return n, (since if since > days[-1] else None)  # under 7 days of records: "collecting since"


async def section(db, t: datetime | None = None) -> dict[str, Any]:
    from app.autoapply import stats as aa_stats
    from app.autoapply.helper import RUPEES_PER_CALL, fill_rate, fill_totals
    from app.college import reminders
    from app.me import squad

    t = t or now()
    since = t - timedelta(days=DAYS)
    who = people()

    signups = await _signups(db, since)
    first = await _first_ready(db, [u["_id"] for u in signups])
    waits = [max(0.0, (_aware(first[u["_id"]]) - _aware(u["created_at"])).total_seconds() / 60)
             for u in signups if u["_id"] in first and isinstance(u.get("created_at"), datetime)]  # fmt: skip
    median = round(statistics.median(waits)) if waits else None
    done = sum(1 for u in signups if any(((u.get("setup") or {}).get(r) or {}).get("done_at") for r in SETUP_ROLES))

    active = await db[USERS].count_documents({**who, "last_active_at": {"$gte": since}})
    active3, collecting = await _active3(db, t)
    apps = await db[APPLICATIONS].count_documents(
        {"created_at": {"$gte": since}, "job_id": {"$exists": True}, "demo": NE}
    )

    sent = await aa_stats.by_channel(db, t - timedelta(days=REPLY_DAYS), t)
    ch = [sent.get(k) or {} for k in ("internal", "email")]
    sent_n, replied = sum(int(x.get("sent", 0)) for x in ch), sum(int(x.get("replied", 0)) for x in ch)

    interviews = await db[HIRE_SLOTS].count_documents({"booked_at": {"$gte": since}, "status": "booked", "demo": NE})

    wa_live = bool(getattr(reminders.GATEWAY, "available", False))
    wa = (
        await db[USERS].count_documents({**who, "last_active_at": {"$gte": since}, "notify.whatsapp.jobs": True})
        if wa_live
        else 0
    )

    _, ff, ft = await fill_totals(db, DAYS, t)

    days = [ist_day(t - timedelta(days=i)) for i in range(DAYS)]
    calls = sum(
        [int(d.get("n") or 0) async for d in db[AI_USAGE].find({"_id": {"$in": [f"{d}|all" for d in days]}}, {"n": 1})]
    )
    spend = calls * RUPEES_PER_CALL

    squad_funnel = await squad.funnel(db, since, t, people=who)
    invites = squad_funnel["invited"]

    goals = [
        goal("firstReadyMinutes", median, "minutes", len(waits), f"{len(waits)} of {len(signups)} sign-ups have one"),
        goal("onboardingDone", _pct(done, len(signups)), "%", len(signups), f"{done} of {len(signups)} sign-ups"),
        goal("active3Days", active3, "people", None, f"of {active} active people", collecting),
        goal("appsPerActive", _ratio(apps, active), "per person", active, f"{apps} applications, {active} active people"),
        goal("replyRate", _pct(replied, sent_n), "%", sent_n, f"{replied} of {sent_n} applications"),
        goal("interviewsWeek", interviews, "interviews"),
        goal("whatsappOn", _pct(wa, active) if wa_live else 0, "%", active if wa_live else None,
             f"{wa} of {active} active people" if wa_live else "The WhatsApp channel isn't connected yet."),
        goal("helperFillRate", fill_rate(ff, ft), "%", ft, f"{ff} of {ft} fields"),
        goal("aiPerApplication", _ratio(spend, apps, 2), "₹", apps,
             f"{calls} AI calls (about ₹{spend:,.2f}), {apps} applications"),
        goal("invitesPerActive", _ratio(invites, active, 2), "per person", active,
             f"{invites} invites sent, {active} active people", parts=squad_funnel),
    ]  # fmt: skip
    return {"windowDays": DAYS, "replyDays": REPLY_DAYS, "minBase": MIN_BASE, "at": int(t.timestamp() * 1000),
            "goals": goals}  # fmt: skip


async def safe_section(db) -> dict[str, Any] | None:
    """A problem here never stops the rest of the snapshot."""
    try:
        return await section(db)
    except Exception:  # noqa: BLE001
        log.exception("daily report: the plan goals failed")
        return None
