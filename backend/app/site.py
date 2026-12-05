"""Site settings the owner changes in the admin console: plan and add-on prices, which plans are on sale, the
delivery promise and the automation rules. One document (`settings`, _id "site"); missing values use the
defaults in orders/pricing.py, so a fresh database works without any setup."""

from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from app.core.db import SETTINGS, Session
from app.orders.pricing import ADDONS, DELIVERY_HOURS, PLANS

SITE = "site"

# Automation rules the server actually runs (app/automation.py). value = hours or minutes, see `unit`.
RULES: dict[str, dict[str, Any]] = {
    "expire_unpaid": {"on": True, "value": 24, "unit": "hours", "label": "Unpaid checkouts expire after"},
    "offer_timeout": {
        "on": True,
        "value": 30,
        "unit": "minutes",
        "label": "An expert who hasn’t accepted an offered order loses it after",
    },
    "deadline_alert": {
        "on": True,
        "value": 6,
        "unit": "hours",
        "label": "Email the support inbox when an order has no draft this close to its deadline",
    },
    "org_plan_reminders": {
        "on": True,
        "value": 1,
        "unit": "pass",
        "label": "Email organization Owners before their plan ends (days set in Billing settings), then at the "
        "grace period and when Free limits apply",
    },
}


from app.companies.jobcheck import BLOCKED, SCAM  # noqa: E402  (plain lists, no import cycle)

AUTO_APPLY = {
    "on": True,  # the global off switch: off = nothing is applied or sent
    "min_score": 70,  # a new user's minimum match score
    "daily_limit": 5,  # a new user's daily limit
    "max_daily_limit": 10,  # the most a user may choose
    "preview_days": 3,  # days each auto application waits for the user's Approve
    "company_cap": 2,  # applications to one company per 30 days
    "trust_min": 40,  # company trust score below this: skipped
    "borderline": 5,  # points below the user's minimum that go to "Needs your answer"
    "ats_min": 60,  # the resume's ATS score needed to turn Auto Apply on
    "email_daily_cap": 80,  # Auto Apply emails a day across the site (the Resend free plan sends 100)
    "irrelevant_stop": 2,  # a company's "Not relevant" marks before one student's auto applications there stop
    "minutes_per_app": 6,  # minutes one application takes by hand: the dashboard pill's "N min saved" (sent x this)
}

# Auto Apply 2.0 (A1 "Engine"): hidden behind its own launch switch, like the vetting engine. OFF: only admins, demo
# accounts and the testers below get it; everyone else keeps Auto Apply exactly as it was.
AUTO_APPLY_V2 = {
    "public": False,
    "testers": [],  # emails (lowercase)
    "auto_min": 70,  # match score at or above this: may be applied to automatically
    "suggest_min": 55,  # from here up to auto_min: "Suggested for you"; below: skipped
    "daily_limit": 10,  # a new user's daily limit in 2.0
    "max_daily_limit": 25,  # the most a user may choose in 2.0
    # pricing (free for now): free applications a week (0 = no weekly limit), the paid plan's weekly limit, payments.
    # A7: the limits are enforced by the engine only while "pricing_on" is on (OFF by default). Payments are "coming
    # soon": payments_on stays False (Admin can't turn it on) and nothing is ever charged.
    "pricing_on": False,
    "free_per_week": 0,
    "paid_limit": 0,
    "payments_on": False,
    # A3: while the switch is OFF, Auto Apply 2.0 emails go here (or to the tester's own inbox), never to a company
    "test_inbox": "",
    # the Nm7 Apply helper 1.1.0 (Admin > Auto Apply > Apply helper): smart answers' daily spending limit for the whole
    # site (rupees) and per person (answers drafted by AI), and the launch switch "Promote the helper" (OFF until the
    # Chrome Web Store listing is approved) with the store link (a placeholder until then)
    "helper_rupees_day": 200,
    "helper_per_user": 20,
    "helper_promote": False,
    "helper_store_url": "https://chromewebstore.google.com/search/Nm7%20Apply%20helper",
}


SIMPLE = {
    "on": True,  # the Easy dashboard (Phase 4) for everyone; off = everyone gets the full dashboard
    "default_te_hi": "simple",  # the dashboard for people who picked Telugu or Hindi and haven't chosen one
    "default_other": "full",  # … and for everyone else
    # job readiness score (E5): points per part, adding up to 100 (app/simple/readiness.py)
    "weights": {"resume": 20, "score": 25, "linkedin": 10, "interview": 15, "skills": 20, "certs": 10},
}


SEEK = {  # Phase 6: job seekers
    "salary_min_jobs": 20,  # a role's salary shows only with this many real jobs with pay (live or last 90 days)
    "salaries_min_roles": 15,  # /salaries comes back (menu, indexing, sitemap) once this many roles have enough jobs
    "salaries_mode": "auto",  # auto (the rule above) · show (always) · hide (always)
    "pass_score": 60,  # S2: the skill check score (%) that, with the project sent, gives "Skill verified"
    "collector_ai_daily": 3000,  # J2: AI summaries a day for the morning job collector (over it: jobs wait for review)
    # 1 Dec: the non-IT source pack (app/jobs/sources). Off until Admin turns it on; any one source can be switched off
    "nonit_sources_on": False,
    "collector_sources_off": [],
}

HIRE = {
    "on": True,  # off: nobody can turn "Ready to join" on, and companies see no instant shortlist
    "confirm_days": 7,  # a "Ready to join" older than this without a tap on "Still ready" is not available
    # H2: instant shortlist. Free roles a month per company (instant shortlists beyond it are a paid company
    # feature), how often a company may run it, and how many invites a day.
    "free_shortlists": 20,
    "shortlists_per_hour": 20,
    "invites_per_day": 60,
    "reply_hours": 24,  # H4: an invite answered within this counts as a quick reply
    # paid company features (Admin → Plans → Company hiring): True = open to every Verified company (the default);
    # False = only companies Admin turned it on for (Admin → Companies)
    "open": {"instant": True, "tests": True, "bulk": True},
}


VETTING = {  # the vetting engine (V1–V5): hidden while it is tested on the live site
    "public": False,  # off: only admins, demo accounts and the testers below see it; everyone else sees the old site
    "testers": [],  # emails (lowercase) of real accounts that see it while it is off (e.g. the owner's own)
}


TRUST = {  # Vetting Trust (T1–T15, app/trust/): hidden while it is tested on the live site
    "public": False,  # off: only admins, demo accounts and the testers below see it; no emails to anyone else
    "testers": [],  # emails (lowercase) of real accounts that see it while it is off
    "retention": {},  # data type → days, Admin-edited within each type's bounds (app/trust/retention.py)
    # erase Trust data after inactivity: OFF by itself until the owner turns it on (app/trust/inactivity.py)
    "inactivity": {"on": False, "months": 24, "notice_days": 30, "mode": "trust", "enabled_at": None},
}


INTEGRATIONS = {  # Integrations (/me/integrations, app/integrations/): each live card has its own launch switch
    # the Nm7 application address (name.x7k2@apply.nm7.si for company job sites). OFF: the card says "Coming soon"
    # for everyone except the testers below, and no mail is accepted for anyone else's address
    "address_on": False,
    # the saved password for company job sites, the Apply helper 1.2 filling it on a tap, and the Chrome helper
    # card's status. OFF: "Coming soon" for everyone except the testers below (it also needs the server's
    # SITE_PASSWORD_MASTER_KEY)
    "site_password_on": False,
    "testers": [],  # emails (lowercase) of real accounts that get it while it is off
    # I6: read approved companies' PUBLIC job-board lists (Greenhouse, Lever, Ashby, SmartRecruiters, Workday) in the
    # automation pass, into the collector's intake (app/integrations/boards.py). OFF: nothing is read
    "boards_on": False,
    # Job platforms (Naukri, Foundit, Hirist, IIMjobs, Instahyre: pasted jobs → apply kits, the tracker). OFF: "Coming
    # soon" except the testers above
    "platforms_on": False,
    # step E1: connect Gmail + Google Calendar / Outlook mail + Outlook calendar (read-only mail, job mail only). OFF:
    # "Coming soon" except the testers above; nothing is read or synced for anyone else
    "google_on": False,
    "microsoft_on": False,
    # step E2: "Draft a reply" in the Replies inbox (the person edits and taps Send) and Profile import (LinkedIn PDF,
    # Naukri file, GitHub). OFF: only the testers above
    "smart_reply_on": False,
    "smart_reply_per_day": 10,  # replies one person may send in a day
    "profile_import_on": False,
}


def defaults() -> dict[str, Any]:
    return {
        "plans": {k: {"name": n, "amount": a, "active": True} for k, (n, a) in PLANS.items()},
        "addons": {k: {"name": n, "amount": a, "active": True} for k, (n, a) in ADDONS.items()},
        "delivery_hours": DELIVERY_HOURS,
        "rules": {k: {"on": v["on"], "value": v["value"]} for k, v in RULES.items()},
        "referral": {"on": True, "needed": 3},  # referral rewards (app/me/rewards.py)
        "daily_summary": {"on": True},  # 8:00 IST email to the Owner admins (app/admin/daily.py)
        # company accounts (Phase 2): what each trust level may post, how long Verified lasts, sign-up flags
        "companies": {
            "basic_jobs_per_week": 1,
            "verified_live_jobs": 3,
            "verified_months": 12,
            "ip_burst": 3,
            "no_reply_days": 14,
            "applicant_months": 12,
        },
        # safe job posting (C3): phrases that block a company job / send it to Admin review (one per line in Settings)
        "job_checks": {"blocked": list(BLOCKED), "scam": list(SCAM)},
        # Auto Apply (Phase 3): the off switch and every default (Admin → Auto Apply)
        "auto_apply": dict(AUTO_APPLY),
        "auto_apply_v2": {**AUTO_APPLY_V2, "testers": []},
        # WhatsApp updates for job seekers (app/autoapply/wa.py): OFF until Meta approves its templates
        "wa_updates": {"on": False, "per_day": 3},
        # the Easy dashboard (Phase 4): on / off and which dashboard people get before they choose (Admin → Settings)
        "simple": {**SIMPLE, "weights": dict(SIMPLE["weights"])},
        # Telugu and Hindi (switches, voice, emails): hidden until a native speaker has checked them (Admin → Settings)
        "languages": {"te_hi": False},
        # Hire in 60 minutes (Phase 5): every limit editable in Admin → Settings
        "hire": dict(HIRE),
        "seek": dict(SEEK),
        "vetting": {**VETTING, "testers": []},
        "trust": {**TRUST, "testers": [], "retention": {}, "inactivity": dict(TRUST["inactivity"])},
        # robots.txt (round P4/G5): "Allow AI training crawlers" (GPTBot, ClaudeBot, Google-Extended, CCBot,
        # Applebot-Extended). ON by default; off = those bots get "Disallow: /". AI search bots are always allowed on
        # public pages. Read by the website's /robots.txt function through GET /api/public/crawlers.
        "crawlers": {"ai_training": True},
        "integrations": {**INTEGRATIONS, "testers": []},
        # Free for now (app/pricing_switch.py): OFF = no prices anywhere, nothing for sale, the paid student features
        # free for everyone, Expert rewrite and Career Launch hidden. ON = prices and paywalls back as they were.
        "pricing": {"visible": _pricing_default()},
        # the /me dashboard menu's site default per role (Admin > Setup > Dashboard menu, app/simple/menu_admin.py):
        # None = Nm7's built-in order. Menu order only (no personal data). People with their own saved menu keep it.
        "me_menu": {"seeker": None, "student": None},
    }


def _pricing_default() -> bool:
    from app import pricing_switch

    return pricing_switch.DEFAULT_VISIBLE


async def get_site(db: AsyncDatabase, session: Session = None) -> dict[str, Any]:
    stored = await db[SETTINGS].find_one({"_id": SITE}, session=session) or {}
    out = defaults()
    for group in ("plans", "addons", "rules"):
        for k, v in (stored.get(group) or {}).items():
            if k in out[group]:
                out[group][k] = {**out[group][k], **v}
    if stored.get("delivery_hours"):
        out["delivery_hours"] = stored["delivery_hours"]
    out["referral"] = {**out["referral"], **(stored.get("referral") or {})}
    out["daily_summary"] = {**out["daily_summary"], **(stored.get("daily_summary") or {})}
    out["companies"] = {**out["companies"], **(stored.get("companies") or {})}
    out["job_checks"] = {**out["job_checks"], **(stored.get("job_checks") or {})}
    out["auto_apply"] = {**out["auto_apply"], **(stored.get("auto_apply") or {})}
    out["auto_apply_v2"] = {**out["auto_apply_v2"], **(stored.get("auto_apply_v2") or {})}
    out["wa_updates"] = {**out["wa_updates"], **(stored.get("wa_updates") or {})}
    out["simple"] = {**out["simple"], **(stored.get("simple") or {})}
    out["languages"] = {**out["languages"], **(stored.get("languages") or {})}
    out["hire"] = {**out["hire"], **(stored.get("hire") or {})}
    out["hire"]["open"] = {**HIRE["open"], **(out["hire"].get("open") or {})}
    out["seek"] = {**SEEK, **(stored.get("seek") or {})}
    out["vetting"] = {**out["vetting"], **(stored.get("vetting") or {})}
    st = stored.get("trust") or {}
    out["trust"] = {**out["trust"], **st}
    out["trust"]["inactivity"] = {**TRUST["inactivity"], **(st.get("inactivity") or {})}
    out["trust"]["retention"] = dict(st.get("retention") or {})
    out["crawlers"] = {**out["crawlers"], **(stored.get("crawlers") or {})}
    out["integrations"] = {**out["integrations"], **(stored.get("integrations") or {})}
    out["pricing"] = {**out["pricing"], **(stored.get("pricing") or {})}
    mm = stored.get("me_menu") or {}
    out["me_menu"] = {r: mm.get(r) if isinstance(mm.get(r), dict) else None for r in ("seeker", "student")}
    out["runner"] = dict(stored.get("runner") or {})  # Playground B: the code runner switch (app/runner)
    out["daily_summary_sent"] = stored.get("daily_summary_sent")
    out["rule_runs"] = stored.get("rule_runs", {})
    return out


async def save_site(db: AsyncDatabase, changes: dict[str, Any]) -> None:
    await db[SETTINGS].update_one({"_id": SITE}, {"$set": changes}, upsert=True)


def langs_on(site: dict[str, Any]) -> bool:
    """Telugu and Hindi shown (Admin → Settings → "Show Telugu and Hindi"); off: everything is in English."""
    return bool(site.get("languages", {}).get("te_hi"))


def lang_for(site: dict[str, Any], lang: str | None) -> str:
    """A saved language, or English when Telugu and Hindi are hidden (or nothing is saved)."""
    return lang if lang in ("te", "hi") and langs_on(site) else "en"
