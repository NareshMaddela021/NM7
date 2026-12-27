"""Automation rules (switched on/off and tuned in the admin console). `run_rules` does one pass; the API runs a
pass every few minutes while it is awake, and admins can run one by hand."""

import asyncio
import logging
from datetime import timedelta

from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.admin import daily_report
from app.admin.daily import send_daily
from app.autoapply.engine import run as auto_apply_run
from app.billing.subscription import run_reminders
from app.companies.admin import recheck_reminders as company_rechecks
from app.companies.applicants import remove_old as company_applicants_removed
from app.companies.trust import close_silent
from app.companies.trust import refresh_all as company_scores
from app.core.config import get_settings
from app.core.db import LOCKS, ORDER_WORK, ORDERS
from app.core.email import Email, Mailer, get_mailer, send_safely
from app.core.time import now
from app.health.service import daily_batch as health_batch
from app.hire.available import send_reminders as hire_reminders
from app.hire.offers import send_checkins as offer_checkins
from app.hire.slots import send_reminders as slot_reminders
from app.hire.vetting import interview as vetting_interview
from app.hire.vetting import jobs as vetting_jobs
from app.hire.vetting import ladder as vetting_ladder
from app.hire.vetting import trust as vetting_trust
from app.hire.vetting import verify as vetting_verify
from app.jobs import linkcheck as job_links
from app.jobs.alerts import send_alerts as job_alerts
from app.jobs.apply import followups as job_followups
from app.me.delete import erase_due
from app.me.student_pass import send_reminders as pass_reminders
from app.orgs.interviews import send_reminders as interview_reminders
from app.payments.admin import daily_if_due as payment_check
from app.payments.reminders import send_reminders as payment_reminders
from app.seek.first90 import send_checkins as joining_checkins
from app.seek.first90 import send_weekly as weekly_progress
from app.seek.paths import send_nudges as learn_nudges
from app.site import get_site, save_site
from app.wapay.service import cancel_stale
from app.wapay.settings import forget_whatsapp_number

log = logging.getLogger("nm7.automation")
EVERY = timedelta(minutes=10)
LEASE = timedelta(minutes=8)  # one pass at a time across instances, admin "Run now" included
OPEN = ("offer", "in_progress", "revision")


async def take_lease(db: AsyncDatabase, name: str = "automation", for_: timedelta = LEASE) -> bool:
    """True when this caller may run a pass now: the lease was free (or expired) and is now held until `for_`
    passes. Two instances (or an instance and an admin click) can never both get it."""
    t = now()
    try:
        await db[LOCKS].update_one(
            {"_id": name, "$or": [{"until": {"$lt": t}}, {"until": None}]},
            {"$set": {"until": t + for_, "taken_at": t}},
            upsert=True,
        )
    except DuplicateKeyError:  # the document exists with a live lease: the filter did not match, the upsert tried
        return False
    return True


async def release_lease(db: AsyncDatabase, name: str = "automation") -> None:
    await db[LOCKS].update_one({"_id": name}, {"$set": {"until": None}})


async def _expire_unpaid(db: AsyncDatabase, hours: int, _mailer: Mailer) -> int:
    """Unpaid checkouts expire (a late payment on an expired order still counts); their codes are released."""
    from app.coupons.service import release

    stale = [o["_id"] async for o in db[ORDERS].find(
        {"status": "pending_payment", "created_at": {"$lt": now() - timedelta(hours=hours)}}, {"_id": 1})]  # fmt: skip
    if not stale:
        return 0
    r = await db[ORDERS].update_many(
        {"_id": {"$in": stale}, "status": "pending_payment"}, {"$set": {"status": "expired", "updated_at": now()}}
    )
    await release(db, stale)
    return r.modified_count


async def _offer_timeout(db: AsyncDatabase, _minutes: int, _mailer: Mailer) -> int:
    """Offers not accepted in time go back to the queue (the expiry is set from this rule when the offer is made)."""
    r = await db[ORDER_WORK].update_many(
        {"expert_id": {"$ne": None}, "accepted_at": None, "offer_expires_at": {"$lt": now()}},
        {"$set": {"expert_id": None, "offer_expires_at": None, "updated_at": now()}},
    )
    return r.modified_count


async def _deadline_alert(db: AsyncDatabase, hours: int, mailer: Mailer) -> int:
    soon = now() + timedelta(hours=hours)
    n = 0
    async for o in db[ORDERS].find({"status": {"$in": OPEN}, "deadline_at": {"$lt": soon}, "delivered_at": None}):
        work = await db[ORDER_WORK].find_one({"_id": o["_id"]}) or {}
        sent = [v for v in (work.get("data") or {}).get("versions", []) if isinstance(v, dict) and v.get("sent")]
        if sent or work.get("alerted_at"):
            continue
        # claim the alert before sending: a second pass running at the same time finds it taken and sends nothing
        try:
            claimed = await db[ORDER_WORK].update_one(
                {"_id": o["_id"], "alerted_at": None},
                {"$set": {"alerted_at": now()}, "$setOnInsert": {"data": {}}},
                upsert=True,
            )
        except DuplicateKeyError:
            continue
        if not claimed.modified_count and not claimed.upserted_id:
            continue
        late = o["deadline_at"] < now()
        text = (
            f"Order {o['_id']} has no draft yet and its deadline is "
            f"{'past' if late else 'in under ' + str(hours) + ' hours'} ({o['deadline_at']:%d %b %H:%M} UTC).\n"
            f"Open it: {get_settings().site_url}/admin/orders?q={o['_id']}"
        )
        inbox = get_settings().support_inbox
        await send_safely(mailer, Email(inbox, "Nm7 ops", f"[Deadline] {o['_id']} has no draft yet", text, text))
        n += 1
    return n


RUNNERS = {
    "expire_unpaid": _expire_unpaid,
    "offer_timeout": _offer_timeout,
    "deadline_alert": _deadline_alert,
    "org_plan_reminders": run_reminders,
}


async def run_rules(db: AsyncDatabase, mailer: Mailer | None = None) -> dict[str, int]:
    """One pass over the rules that are on. Returns how many items each rule acted on ({} when another pass is
    running at the moment: a second instance, or the scheduler and an admin click at once)."""
    if not await take_lease(db):
        log.info("automation: another pass is running, skipping this one")
        return {}
    try:
        site = await get_site(db)
        done: dict[str, int] = {}
        runs = dict(site["rule_runs"])
        for key, rule in site["rules"].items():
            if not rule["on"] or key not in RUNNERS:
                continue
            done[key] = await RUNNERS[key](db, int(rule["value"]), mailer or get_mailer())
            prev = runs.get(key, {})
            runs[key] = {"last_run": now(), "acted": prev.get("acted", 0) + done[key]}
        done["whatsapp_number_removed"] = int(await forget_whatsapp_number(db))  # WhatsApp payments are gone
        done["whatsapp_cancel"] = await cancel_stale(db)  # old WhatsApp orders (not while a payment link is open)
        done["payment_reminders"] = await payment_reminders(db, mailer or get_mailer())  # ≤ 2 per unpaid order
        done["payment_check_flags"] = await payment_check(db)  # once a day: nm7.si vs Razorpay
        done["health_emails"] = await health_batch(db, mailer or get_mailer())  # once a day; each person ≤ 1 / 14 days
        done["accounts_erased"] = await erase_due(db)  # self-serve deletions whose 7-day undo window is over
        from app.admin import team as admin_team

        # Team and access (PR U2): admins past their "access until" date are switched off. Every pass, not only once
        # a day: it is one indexed query, and access then ends within minutes even for someone who never comes back
        # (every admin request checks the date too, app/auth/sessions.py).
        done["team_access_ended"] = await admin_team.end_expired(db)
        done["daily_summary"] = await send_daily(db, mailer or get_mailer())  # 8:00 IST, once a day
        done["daily_report"] = await daily_report.daily_if_due(db)  # Admin → Daily report: 06:30 IST, once a day
        from app.reports import api as public_reports

        done["fresher_report_draft"] = await public_reports.monthly_if_due(
            db
        )  # G3: the 1st, 07:00 IST; Admin publishes
        from app.seo import referrals as ai_referrals

        done["ai_referrals_purged"] = await ai_referrals.purge_old(db)  # Admin → SEO: counters past 13 months
        from app.admin import pagespeed

        done["pagespeed"] = await pagespeed.weekly_if_due(db)  # Daily report → PageSpeed: weekly, in the background
        try:
            from app.seo import indexnow

            done["indexnow_urls"] = await indexnow.run(db)  # new / changed jobs and blog posts to Bing, every 30 min
        except Exception:  # noqa: BLE001  (search engines' pings never stop the other rules)
            logging.getLogger("nm7").exception("IndexNow failed")
        from app.jobs import repair as job_repair

        done.update({f"repair_{k}": 1 for k in await job_repair.run_once(db)})  # one-time repairs (17 Nov outage)
        from app.jobs import ai_health

        done["collector_ai_probe"] = await ai_health.probe_once(db)  # once after each start: is the AI working?
        done["job_links"] = (await job_links.run(db))["checked"]  # apply links ~daily; dead twice: closed
        from app.jobs import search as job_search

        done["jobs_indexed"] = await job_search.reindex(db, limit=2000)  # PR C: new or changed jobs' search tokens
        from app.integrations import boards as public_boards

        done["public_boards"] = (await public_boards.run(db)).get("companies", 0)  # I6: OFF until Admin turns it on
        from app.jobs import companies as job_companies

        done["job_companies_linked"] = await job_companies.sync_if_due(db)  # once a day: careers-page companies
        from app.jobs import company_about

        fill = await company_about.fill_if_due(db)  # once an hour: missing logos and About texts, most jobs first
        done["job_company_logos"], done["job_company_about"] = fill.get("logos", 0), fill.get("about", 0)
        done["company_scores"] = await company_scores(db)  # trust scores, once a day
        done["no_reply_closed"] = await close_silent(db, mailer or get_mailer())  # Nm7 applications silent 14 days
        done["applicants_removed"] = await company_applicants_removed(db)  # 12 months on: out of the company's view
        done["company_rechecks"] = await company_rechecks(db, mailer or get_mailer())  # 30 days before Verified ends
        done["auto_apply"] = (await auto_apply_run(db, mailer or get_mailer())).get("users", 0)  # from 07:00 IST
        from app.autoapply import instant

        got = await instant.run(db, mailer or get_mailer())  # Auto Apply 2.0: jobs just posted on Nm7 (A2)
        done["auto_apply_instant"] = sum(
            got.get(f"instant_{k}", 0) for k in ("applied", "sent", "waiting_approval", "suggested", "waiting")
        )
        from app.autoapply.ats import service as ats

        got = await ats.run(db, mailer or get_mailer())  # Auto Apply 2.0: hiring-system deliveries and statuses (A4)
        done["auto_apply_partner_sent"] = int((got.get("delivered") or {}).get("delivered", 0))
        done["auto_apply_partner_moved"] = int((got.get("sync") or {}).get("moved", 0))
        from app.autoapply.forms import service as forms

        got = await forms.run(db)  # Auto Apply 2.0: simple forms on companies' own sites, politely (A5)
        done["auto_apply_forms_sent"] = int(got.get("applied", 0))
        from app.autoapply import onetap

        got = await onetap.run(db)  # Auto Apply 2.0: one reminder the day after a one-tap kit (A6)
        done["auto_apply_one_tap_reminded"] = int(got.get("reminded", 0))
        from app.integrations import mailbox as int_mailbox

        done["integrations_mail_synced"] = await int_mailbox.run(db)  # step E1: Gmail / Outlook job mail, every 3 h
        done["job_alerts"] = await job_alerts(db, mailer or get_mailer())  # daily / weekly matches; ≤ 1 email a day
        from app.jobs import saved_searches

        done["saved_search_alerts"] = await saved_searches.send_alerts(db, mailer or get_mailer())  # PR C: ≤ 1 a day
        done["job_followups"] = await job_followups(db, mailer or get_mailer())  # a week on; ≤ 1 email a day
        done["pass_reminders"] = await pass_reminders(db, mailer or get_mailer())  # 7 days before a pass ends
        done["interview_reminders"] = await interview_reminders(db, mailer or get_mailer())  # the day before, 9:00 IST
        done["hire_still_ready"] = await hire_reminders(db, mailer or get_mailer())  # a day before Ready to join ends
        done["hire_slot_reminders"] = await slot_reminders(db, mailer or get_mailer())  # 1 day and 1 hour before
        done["hire_joining_checkins"] = await offer_checkins(db, mailer or get_mailer())  # 7 days and 1 day before
        done["learn_nudges"] = await learn_nudges(db, mailer or get_mailer())  # Phase 6 S2: ≤ 1 a week a person
        from app.social import friends as social_friends

        done["friend_nudges"] = await social_friends.send_nudges(db, mailer or get_mailer())  # ≤ 1 a day, 9 AM-9 PM
        from app.social import leaderboards as social_leaderboards

        done["leaderboard_weeks"] = await social_leaderboards.weekly_if_due(db)  # from Monday IST: last week, once
        from app.contests import service as contests

        cont = await contests.pass_(
            db, mailer or get_mailer()
        )  # weekly contest, reminders, results 15 min after the end
        done.update({f"contests_{k}": v for k, v in cont.items()})
        from app.contests import rating as contest_rating

        done["contest_ratings"] = await contest_rating.catch_up(db)  # C3 fallback: final contests not rated yet
        from app.college import readiness as college_readiness

        done["readiness_snapshots"] = await college_readiness.daily_if_due(db)  # Plan C: once a day, heavy, capped
        from app.college import atrisk as college_atrisk

        done["readiness_reminders"] = await college_atrisk.send_queued(db, mailer or get_mailer())  # C3: from 9 AM
        from app.college import course_assign as college_courses

        done["course_notices"] = await college_courses.send_queued(db, mailer or get_mailer())  # L4: from 9 AM
        from app.college import reports as college_reports

        done["readiness_weekly"] = await college_reports.weekly_if_due(db, mailer or get_mailer())  # C5: Mondays 9 AM
        from app.college import testhall as college_test_hall

        done["test_hall_submitted"] = await college_test_hall.pass_(db)  # PR T: auto-submit at the deadline
        from app.setup import checklist as setup_checklist

        done["setup_reminders"] = await setup_checklist.remind(db, mailer or get_mailer())  # P2: ≤ 1 a week, capped
        from app.college import bulk_invite as college_bulk_invite

        bulk = await college_bulk_invite.run(db, mailer or get_mailer())  # queued invites, one reminder, not at night
        done.update({f"bulk_invite_{k}": v for k, v in bulk.items()})
        from app.setup import teams as setup_teams

        done["setup_team_reminders"] = await setup_teams.remind(db, mailer or get_mailer())  # P3: companies, colleges
        done["joining_checkins"] = await joining_checkins(db, mailer or get_mailer())  # Phase 6 S10: day 7 and day 30
        done["weekly_progress"] = await weekly_progress(db, mailer or get_mailer())  # Phase 6 S10: ≤ 1 a week a person
        from app.autoapply import weekly as auto_weekly

        done["weekly_reports"] = await auto_weekly.send_reports(db, mailer or get_mailer())  # P2e: Mondays, opt-in
        done["vetting_expired"] = await vetting_jobs.nightly(db)  # V2: badges past 90 days, device hashes past 30
        done["vetting_invites"] = await vetting_jobs.send_invites(db, mailer or get_mailer())  # V2: ≤ 1 a week a person
        done.update({f"vetting_{k}": v for k, v in (await vetting_ladder.hourly_if_due(db)).items()})  # V1: hourly
        done["interview_bias_alerts"] = await vetting_interview.weekly_if_due(db)  # V3: 5% re-graded weekly
        from app.trust.fairness import regrade as trust_regrade
        from app.trust.fairness import report as trust_fairness

        done.update(
            {f"trust_regrade_{k}": v for k, v in (await trust_regrade.run(db)).items()}
        )  # T12: 5% weekly, capped
        done["trust_fairness_gaps"] = await trust_fairness.weekly_if_due(db)  # T12: pass-rate gap snapshot, weekly
        trust = await vetting_trust.daily_if_due(db, mailer or get_mailer())  # V5: fraud scan, re-verify, retention
        done.update({f"trust_{k}": v for k, v in trust.items()})
        from app.trust import inactivity as trust_inactivity
        from app.trust import retention as trust_retention

        done.update({f"trust_deleted_{k}": v for k, v in (await trust_retention.run(db)).items()})  # T1: daily, heavy
        inactive = await trust_inactivity.run(db, mailer or get_mailer())  # T1: OFF until the owner turns it on
        from app.trust.employer import service as trust_employer

        rechecked = await trust_employer.recheck(db, mailer or get_mailer())  # T4: every 90 days, heavy
        done.update({f"trust_employer_{k}": v for k, v in rechecked.items()})
        done.update({f"trust_inactive_{k}": v for k, v in inactive.items()})
        from app.trust.agent import service as trust_agent

        agent = await trust_agent.run(db, mailer or get_mailer())  # T5: WhatsApp / AI calls for new jobs, heavy, capped
        done.update({f"trust_agent_{k}": v for k, v in agent.items()})
        from app.autoapply import wa as wa_updates

        wa = await wa_updates.run(db)  # WhatsApp updates for job seekers: OFF until Meta approves; ≤ per_day a person
        done.update({f"wa_updates_{k}": v for k, v in wa.items()})
        from app.trust.booking import service as trust_booking

        booking = await trust_booking.run(db, mailer or get_mailer())  # T11: booking links, reminders, joining day
        done.update({f"trust_booking_{k}": v for k, v in booking.items()})
        from app.trust.criteria import evaluate as trust_criteria

        crit = await trust_criteria.pass_(db)  # T7: queued requirement checks with the AI, heavy, capped
        done.update({f"trust_criteria_{k}": v for k, v in crit.items()})
        from app.trust.integrity import service as trust_integrity

        integ = await trust_integrity.pass_(db)  # T8: re-rate people with signals every 6 h, heavy, capped
        done.update({f"trust_integrity_{k}": v for k, v in integ.items()})
        from app.trust.code import service as trust_code

        code = await trust_code.pass_(db)  # T14: queued coding submissions the sandbox couldn't run yet, heavy, capped
        done.update({f"trust_code_{k}": v for k, v in code.items()})
        from app.playground import coding as playground_coding

        rounds = await playground_coding.pass_(db)  # playground STEP D: rounds past their time, queued submissions
        done.update({f"playground_rounds_{k}": v for k, v in rounds.items()})
        from app.trust.reliability import service as trust_reliability

        rel = await trust_reliability.run(db, mailer or get_mailer())  # T15: 48 h windows, day 30 / 90 asks
        done.update({f"trust_reliability_{k}": v for k, v in rel.items()})
        done["l4_overdue"] = await vetting_verify.overdue_report(db, mailer or get_mailer())  # V4: past the 24 h SLA
        await save_site(db, {"rule_runs": runs})
        return done
    finally:
        await release_lease(db)


START_DELAY = 45  # seconds after start before the first pass: the port is open and answering health checks first


async def loop(get_db, first_delay: float = 0) -> None:
    if first_delay:
        await asyncio.sleep(first_delay)
    while True:
        try:
            await run_rules(get_db())
        except Exception:
            log.exception("Automation pass failed")
        await asyncio.sleep(EVERY.total_seconds())
