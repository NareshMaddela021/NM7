"""Nm7 API — app factory."""

import asyncio
import gc
import logging
import os
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import about, automation, home_events, ready_searches, stories
from app.admin import daily as admin_daily
from app.admin import daily_report as admin_daily_report
from app.admin import demo_college as admin_demo_college
from app.admin import loadtest as loadtest_links
from app.admin import pagespeed as admin_pagespeed
from app.admin import team as admin_team
from app.admin import test_users
from app.admin import users as admin_users
from app.admin import views as admin_views
from app.admin.console import router as admin_console_router
from app.admin.router import router as admin_router
from app.admin.setup import router as admin_setup_router
from app.auth import nm7id
from app.auth.admin_invite import router as admin_invite_router
from app.auth.admin_router import router as admin_auth_router
from app.auth.google_router import router as google_auth_router
from app.auth.roles import router as roles_router
from app.auth.router import router as auth_router
from app.autoapply import admin as auto_admin
from app.autoapply import approvelink as auto_approvelink
from app.autoapply import demo as auto_demo
from app.autoapply import firstpick as auto_firstpick
from app.autoapply import (
    helper as auto_helper,  # noqa: F401  (Apply helper 1.1.0: its routes join /api/helper and Admin)
)
from app.autoapply import inbound as auto_inbound
from app.autoapply import items as auto_items
from app.autoapply import jobkit as auto_jobkit
from app.autoapply import onetap as auto_onetap
from app.autoapply import prep as auto_prep
from app.autoapply import replies as auto_replies
from app.autoapply import (
    review as auto_review,  # noqa: F401  (the review drawer: its routes join /api/me/auto-apply/v2)
)
from app.autoapply import reviewer as cws_reviewer
from app.autoapply import (
    sendcheck as auto_sendcheck,  # noqa: F401  (Auto Apply v2 B: Ready to send, the review, receipts; joins onetap)
)
from app.autoapply import settings as auto_settings
from app.autoapply import summary as auto_summary
from app.autoapply import v2 as auto_v2
from app.autoapply import wa_router as auto_wa
from app.autoapply import weekly as auto_weekly
from app.autoapply.ats import router as ats_router
from app.billing import invoice_router as billing_docs
from app.billing import migrate as billing_migrate
from app.billing import router as billing
from app.blog import legacy as blog_legacy
from app.certs.router import router as certs_router
from app.college import alumni as college_alumni
from app.college import atrisk as college_atrisk
from app.college import autoapply as college_autoapply
from app.college import bulk_invite as college_bulk_invite
from app.college import campuses as college_campuses
from app.college import contests as college_contests
from app.college import course_assign as college_courses
from app.college import dashboard as college_dashboard
from app.college import drives as college_drives
from app.college import eligibility as college_eligibility
from app.college import hiring_drives as college_hiring_drives
from app.college import joining as college_joining
from app.college import offers as college_offers
from app.college import plans as college_plans
from app.college import practice as college_practice
from app.college import readiness as college_readiness
from app.college import reminders as college_reminders
from app.college import report as college_report
from app.college import reports as college_reports
from app.college import reviews as college_reviews
from app.college import sprints as college_sprints
from app.college import testhall as college_test_hall
from app.companies import admin as company_admin
from app.companies import applicants as company_applicants
from app.companies import dashboard as company_dashboard
from app.companies import demo as company_demo
from app.companies import posting as company_posting
from app.companies import security as company_security
from app.companies import signup as company_signup
from app.contests import beginner_api as contests_beginner
from app.contests import c2_router as contests_c2
from app.contests import record as contest_record
from app.contests import router as contests
from app.core import errors
from app.core.body_limit import BodyLimit
from app.core.config import get_settings
from app.core.db import DB, close_client, ensure_indexes, get_database
from app.core.email import email_health, get_mailer, log_email_status
from app.core.observability import RequestContext, init_sentry
from app.core.readonly import ReadOnlyGuard
from app.coupons import router as coupons
from app.courses import router as courses
from app.courses import videos as course_videos
from app.discuss import router as discuss
from app.downloads.router import router as downloads_router
from app.experts.router import router as expert_router
from app.health import service as resume_health
from app.hire import available as hire_available
from app.hire import bulk as hire_bulk
from app.hire import demo as hire_demo
from app.hire import offers as hire_offers
from app.hire import reliability as hire_reliability
from app.hire import shortlist as hire_shortlist
from app.hire import skillcheck as hire_skillcheck
from app.hire import slots as hire_slots
from app.hire import speed as hire_speed
from app.hire import templates as hire_templates
from app.hire.vetting import admin as vetting_admin
from app.hire.vetting import interview as vetting_interview
from app.hire.vetting import jobs as vetting_jobs
from app.hire.vetting import ladder as vetting_ladder
from app.hire.vetting import quick as vetting_quick
from app.hire.vetting import router as vetting_router
from app.hire.vetting import trust as vetting_trust
from app.hire.vetting import verify as vetting_verify
from app.integrations import admin as integrations_admin
from app.integrations import control as integrations_e1
from app.integrations import platforms as integration_platforms
from app.integrations import router as integrations
from app.integrations import site_password_api as integrations_sp
from app.jobs import admin as jobs_admin
from app.jobs import alerts as jobs_alerts
from app.jobs import apply as jobs_apply
from app.jobs import foryou as jobs_foryou
from app.jobs import hiring_lane as jobs_hiring_lane
from app.jobs import ingest as jobs_ingest
from app.jobs import landing as jobs_landing
from app.jobs import public as jobs_public
from app.jobs import reports as jobs_reports
from app.jobs import saved_searches as jobs_saved_searches
from app.jobs import share as job_share
from app.jobsearch.cover_router import router as jobs_cover_router
from app.jobsearch.interview_router import router as jobs_interview_router
from app.jobsearch.router import router as jobs_router
from app.jobsearch.tailor_router import router as jobs_tailor_router
from app.lessons import admin as lessons_admin
from app.lessons import agcourse as lessons_agcourse
from app.lessons import aptitudecourse as lessons_aptitudecourse
from app.lessons import dacourse as lessons_dacourse
from app.lessons import dlcourse as lessons_dlcourse
from app.lessons import dsacourse as lessons_dsacourse
from app.lessons import exams as lessons_exams
from app.lessons import excel as lessons_excel
from app.lessons import excelcourse as lessons_excelcourse
from app.lessons import gecourse as lessons_gecourse
from app.lessons import gittasks as lessons_git
from app.lessons import jscourse as lessons_jscourse
from app.lessons import mlcourse as lessons_mlcourse
from app.lessons import mlopscourse as lessons_mlopscourse
from app.lessons import nlcourse as lessons_nlcourse
from app.lessons import pbcourse as lessons_pbcourse
from app.lessons import pecourse as lessons_pecourse
from app.lessons import pmcourse as lessons_pmcourse
from app.lessons import pycourse as lessons_pycourse
from app.lessons import router as lessons_router
from app.lessons import sqlcourse as lessons_sqlcourse
from app.lessons import stcourse as lessons_stcourse
from app.lessons import steps as lessons_steps
from app.linkedin.pack_router import router as linkedin_pack_router
from app.linkedin.router import router as linkedin_router
from app.maintenance.router import router as maintenance_router
from app.me import delete as account_delete
from app.me import rewards as referral_rewards
from app.me import squad, student_pass
from app.me.photo import router as profile_photo_router
from app.me.router import public as public_router
from app.me.router import router as me_router
from app.orders.router import router as orders_router
from app.orgs import branding as org_branding
from app.orgs import demo_login as org_demo_login
from app.orgs import feedback as org_feedback
from app.orgs import interviews as org_interviews
from app.orgs import kiosk as org_kiosk
from app.orgs import recruiter as org_recruiter
from app.orgs import recruiter_account as org_recruiter_account
from app.orgs import recruiter_portal as org_recruiter_portal
from app.orgs import router as orgs
from app.orgs import staff as org_staff
from app.orgs import transfer as org_transfer
from app.partners import router as partners
from app.payments.admin import admin as payments_admin
from app.payments.router import router as payments_router
from app.photos.router import router as photos_router
from app.playground import challenges as playground_challenges
from app.playground import college_tests as playground_college
from app.playground import company_tests as playground_company
from app.playground import overview as playground_overview
from app.playground import rounds as playground_rounds
from app.playground import snippets as playground_snippets
from app.playground import stepc as playground_stepc
from app.practice_api import router as practice_api_router
from app.prep import service as prep_packs
from app.profile.always_ask import router as always_ask_router
from app.profile.router import router as profile_router
from app.projects.router import router as projects_router
from app.prompt_challenges import router as prompt_challenges_router
from app.reports import api as public_reports
from app.roleprograms import router as role_programs
from app.runner import router as runner
from app.seek import aptitude as seek_aptitude
from app.seek import basics as seek_basics
from app.seek import coding as seek_coding
from app.seek import daily as seek_daily
from app.seek import demo as seek_demo
from app.seek import feedback as seek_feedback
from app.seek import first90 as seek_first90
from app.seek import guidance as seek_guidance
from app.seek import offers as seek_offers
from app.seek import paths as seek_paths
from app.seek import points as seek_points
from app.seek import practice as seek_practice
from app.seek import programs as seek_programs
from app.seek import prompts as seek_prompts
from app.seek import roadmap_proofs as seek_roadmap_proofs
from app.seek import roadmaps as seek_roadmaps
from app.seek import roles as seek_roles
from app.seek import salary as seek_salary
from app.seek import support as seek_support
from app.seek.essay import router as seek_essay
from app.seek.mock import router as seek_mock
from app.seo import router as seo_router
from app.setup.checklist import public as setup_public_router
from app.setup.checklist import router as checklist_router
from app.setup.router import router as setup_router
from app.setup.teams import college as setup_college_router
from app.setup.teams import company as setup_company_router
from app.simple import demo as simple_demo
from app.simple import guided as simple_guided
from app.simple import jobs as simple_jobs
from app.simple import menu_admin as simple_menu_admin
from app.simple import practice as simple_practice
from app.simple import readiness as simple_readiness
from app.simple import router as simple
from app.social import friends as social_friends
from app.social import leaderboards as social_leaderboards
from app.social import shares as social_shares
from app.summary.router import router as summary_router
from app.trust import admin as trust_admin
from app.trust import age as trust_age
from app.trust import breach as trust_breach
from app.trust import consent as trust_consent
from app.trust import screening as trust_screening
from app.trust import workprefs as trust_workprefs
from app.trust.agent import router as trust_agent
from app.trust.booking import router as trust_booking
from app.trust.code import router as trust_code
from app.trust.criteria import router as trust_criteria
from app.trust.digilocker import router as trust_digilocker
from app.trust.employer import router as trust_employer
from app.trust.face import router as trust_face
from app.trust.fairness import router as trust_fairness
from app.trust.honesty import router as trust_honesty
from app.trust.integrity import router as trust_integrity
from app.trust.spoken import router as trust_spoken
from app.trust.tth import router as trust_tth
from app.trust.worktests import router as trust_worktests
from app.wapay.router import router as wapay_router
from app.work.router import router as work_router

# Our own loggers ("nm7.*") speak at INFO - one line per AI call, deploy notes - while libraries stay at WARNING.
# Uvicorn configures only its own loggers, so without this nothing below WARNING would reach the Render logs.
logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("nm7").setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """The port opens at once (Render's health check gives up after a few minutes: 18 Nov, Auto Apply A1's deploy
    timed out while the first automation pass ran before the server listened). Collections, indexes and the one-time
    migrations run in the background right after start (idempotent: an existing index is a no-op); the first
    automation pass waits automation.START_DELAY. Tests keep the old order (indexes before the first request)."""
    log_email_status()
    if get_settings().app_env == "test":
        await startup_work(get_database())
        task = None
    else:
        task = asyncio.create_task(after_start(get_database))
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    await close_client()


async def startup_work(db) -> None:
    await ensure_indexes(db)  # collections + indexes; safe to run on every start
    await billing_migrate.run(db)  # Phase 4: existing organizations keep working (runs once)
    await nm7id.run_migration(db)  # PR U1: the permanent nm7 ID for accounts made before it (runs once, idempotent)
    await lessons_exams.mark_live(db)  # PR L3: when each course's exam went live (stored once, never overwritten)
    await lessons_router.mark_added(db)  # PR L6-SQL: when lesson 8.3 went live (stored once, never overwritten)


async def after_start(get_db) -> None:
    try:
        await startup_work(get_db())
    except Exception:  # noqa: BLE001  (the server keeps serving; the next start tries again)
        logging.getLogger("nm7").exception("start-up work failed")
    try:
        from app.jobs import search as job_search

        await job_search.reindex(get_db(), limit=30000)  # PR C: jobs without (current) search tokens
        await job_search.warm(get_db())  # and their ranking fields in memory, so the first searches are fast
        from app.jobs.public import board_cities

        await job_search.warm_board(get_db(), get_settings().jobs_search_engine)  # hotfix 2: /jobs from memory
        await board_cities(get_db())
    except Exception:  # noqa: BLE001  (GET /api/jobs finds unindexed jobs the old way; the automation pass retries)
        logging.getLogger("nm7").exception("job search indexing failed")
    # PR C: everything loaded so far (modules, settings, the search's caches) lives as long as the process; frozen, the
    # garbage collector stops walking it on every full collection (those took 200-400 ms with the job search's
    # per-request objects on 10,000 jobs: see scripts/bench_job_search.py)
    gc.freeze()
    from app.hire.vetting.store import banks_ready

    await banks_ready(get_db(), wait=600)  # the skill check banks before the first visitor (Batch A; never raises)
    await automation.loop(get_db, first_delay=automation.START_DELAY)


PRIVATE_PREFIXES = ("/api/me", "/api/auth", "/api/orders", "/api/org", "/api/admin", "/api/expert", "/api/helper")


def create_app() -> FastAPI:
    settings = get_settings()
    if init_sentry(settings.sentry_dsn, settings.app_env):
        logging.getLogger("nm7").info("Sentry error reporting is on")
    app = FastAPI(
        title="Nm7 API",
        version="0.1.0",
        lifespan=lifespan,
        # No public API docs in production.
        docs_url=None if settings.is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_prod else "/openapi.json",
    )
    errors.install(app)
    app.add_middleware(RequestContext)  # innermost: request ids and a JSON 500 for anything unexpected
    app.add_middleware(BodyLimit)
    app.add_middleware(ReadOnlyGuard)  # an admin's read-only "View as this user": no changes, masked answers

    @app.middleware("http")
    async def origin_check(request: Request, call_next):
        # Cookie-authenticated changes must come from our own site (CSRF protection on top of SameSite). Every
        # Nm7 cookie counts: the session, the admin two-step challenge, a trusted device, the owner-setup ticket.
        if request.method not in ("GET", "HEAD", "OPTIONS") and any(c.startswith("nm7_") for c in request.cookies):
            if not settings.origin_allowed(request.headers.get("origin") or ""):
                return JSONResponse(
                    {"error": {"code": "bad_origin", "message": "Request blocked: unknown origin."}}, 403
                )
        response = await call_next(request)
        # A person's own data (their resumes, account, sign-in answers) is never kept by a shared cache or CDN.
        if request.url.path.startswith(PRIVATE_PREFIXES) and "cache-control" not in response.headers:
            response.headers["Cache-Control"] = "private, no-store"
        return response

    # Added last so it is outermost: every answer, the 403s and 413s above included, carries the CORS headers
    # and the browser shows the message instead of a CORS error.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=settings.cors_origin_regex or None,
        allow_credentials=True,  # session cookies
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        # recruiter link code, portal session, recruiter account session
        allow_headers=["Content-Type", "X-Access-Code", "X-Recruiter-Session", "X-Recruiter-Account"],
        expose_headers=["Content-Disposition"],  # file downloads keep their name (e.g. the tailored resume PDF)
    )

    @app.api_route("/health", methods=["GET", "HEAD"], tags=["ops"])
    async def health(db: DB) -> JSONResponse:
        """For uptime monitors (GET or HEAD; a ping every 5 minutes also keeps a free Render server awake)."""
        try:
            await db.command("ping")
        except Exception:
            return JSONResponse({"status": "error", "db": "down"}, status_code=503)
        return JSONResponse({"status": "ok", "db": "ok"})

    @app.get("/api/public/status", tags=["ops"])
    async def public_status(db: DB) -> JSONResponse:
        """The public /status page: is the API up, can it reach its database, can it send email. States only."""
        try:
            await db.command("ping")
            api = "ok"
        except Exception:
            api = "down"
        body = {"api": api, "email": email_health(get_mailer()), "checkedAt": int(time.time() * 1000)}
        return JSONResponse(body, headers={"Cache-Control": "no-store"}, status_code=200 if api == "ok" else 503)

    @app.get("/version", tags=["ops"])
    async def version() -> dict[str, str]:
        """The git commit this server was built from (Render sets RENDER_GIT_COMMIT), to confirm a deploy."""
        from app.jobs import ai_health

        commit = os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("GIT_COMMIT") or "unknown"
        return {"commit": commit, "collectorAi": ai_health.coarse()}

    app.include_router(auth_router)
    app.include_router(roles_router)
    app.include_router(checklist_router)  # profile setup P2: before /api/me/setup/{role}
    app.include_router(setup_public_router)
    app.include_router(setup_router)
    app.include_router(setup_company_router)  # profile setup P3: /api/company/{cid}/checklist
    app.include_router(setup_college_router)  # profile setup P3: /api/org/{org_id}/checklist
    app.include_router(google_auth_router)
    app.include_router(admin_auth_router)
    app.include_router(admin_invite_router)  # /api/auth/admin/invite: the Team and access invite page (PR U2)
    app.include_router(admin_setup_router)  # before admin_router: /api/admin/setup is public
    app.include_router(admin_views.router)  # /api/admin/views (Switch to …, View as this user, Back to Admin)
    app.include_router(admin_demo_college.router)  # /api/admin/demo-college (D3: Demo college page and demo script)
    app.include_router(test_users.router)  # /api/admin/test-users (100 test users for checking the live site)
    app.include_router(loadtest_links.router)  # /api/public/loadtest (test users only, off without LOADTEST_KEY)
    app.include_router(admin_users.router)  # /api/admin/users: Admin → Users and the user page (PR U1)
    app.include_router(admin_team.router)  # /api/admin/team: Team and access (PR U2), before admin_console_router
    app.include_router(admin_router)
    app.include_router(org_demo_login.admin)  # /api/admin/demo-org/coordinator (before orgs.admin)
    app.include_router(org_demo_login.public)  # /api/public/demo-coordinator
    app.include_router(orgs.admin)
    app.include_router(org_staff.admin_staff)
    app.include_router(orgs.public)
    app.include_router(orgs.public_stop)
    app.include_router(org_staff.invites)
    app.include_router(org_transfer.portal)  # /api/org/{org_id}/transfer (before the portal's catch-alls)
    app.include_router(org_transfer.admin)  # /api/admin/orgs/{org_id}/transfer
    app.include_router(org_staff.portal)
    app.include_router(org_kiosk.staff)
    app.include_router(org_branding.router)
    app.include_router(org_recruiter.staff)
    app.include_router(org_recruiter.public)
    app.include_router(org_recruiter_portal.staff)
    app.include_router(org_recruiter_portal.public)
    app.include_router(org_recruiter_account.router)  # /api/recruiter-account (sign-in, My drives)
    app.include_router(org_interviews.portal)  # /api/recruiter/{token}/interviews (R3)
    app.include_router(org_interviews.me)  # /api/me/interviews
    app.include_router(org_interviews.public)  # /api/public/interviews/stop-reminders
    app.include_router(org_interviews.staff)  # /api/org/{org_id}/interviews
    app.include_router(student_pass.router)  # /api/me/pass (P1)
    from app.jobs import removals as job_removals

    app.include_router(job_removals.public)  # /api/public/job-removal (round J)
    app.include_router(job_removals.admin)  # /api/admin/jobs/removals (before /api/admin/jobs/{id})
    from app.jobs import companies as job_companies
    from app.jobs import company_about, company_logos  # noqa: F401  (their routes join the two routers below)

    app.include_router(job_companies.public)  # /api/job-companies/{slug}
    app.include_router(job_companies.admin)  # /api/admin/job-companies
    from app.jobs import collector_admin

    app.include_router(collector_admin.router)  # /api/admin/jobs/collector/* (round M; before /api/admin/jobs/{id})
    from app.jobs import review_bulk

    app.include_router(review_bulk.router)  # /api/admin/jobs/review/* (round W; before /api/admin/jobs/{id})
    app.include_router(jobs_admin.router)  # /api/admin/jobs (job board J1)
    from app.jobs import quality as jobs_quality

    app.include_router(jobs_quality.router)  # /api/admin/jobs-quality (round Q: the one-time data tidy)
    app.include_router(jobs_ingest.router)  # /api/jobs/ingest (the job collector, J2)
    from app.jobs import collector as jobs_collector

    app.include_router(admin_daily_report.collector_router)  # /api/jobs/collector/run-report (Admin → Daily report)
    app.include_router(jobs_collector.router)  # /api/jobs/collector (round J: the morning job-collector)
    app.include_router(job_share.preview_router)  # /api/jobs/{slug}/preview (link preview for share robots)
    app.include_router(jobs_public.router)  # /api/jobs, /api/jobs/{slug}, the jobs sitemap (J3)
    app.include_router(jobs_public.me_router)  # /api/me/saved-jobs
    app.include_router(jobs_landing.router)  # /api/public/landing: search landing pages and their sitemap (P5)
    app.include_router(blog_legacy.router)  # /api/blog/legacy: the older articles (Hygraph Team Nm7) for the build
    app.include_router(blog_legacy.admin)  # /api/admin/blog/flags: asuraa.ai mentions to check
    app.include_router(jobs_apply.router)  # /api/jobs/{id}/apply (J5)
    app.include_router(jobs_apply.me_router)  # /api/me/job-followups
    app.include_router(jobs_apply.public)  # /api/public/jobs/stop-followups
    app.include_router(jobs_foryou.router)  # /api/me/jobs-for-you (J6)
    app.include_router(jobs_hiring_lane.router)  # /api/me/hiring-on-nm7 (Companies hiring on Nm7 lane)
    app.include_router(company_signup.router)  # /api/company/... sign-up and the company's own pages (Phase 2)
    app.include_router(company_security.router)  # /api/company-account/... 2-step, devices
    app.include_router(company_admin.router)  # /api/admin/companies (trust queue)
    app.include_router(company_dashboard.router)  # /api/company/{id}/overview, page, activity
    app.include_router(company_dashboard.public)  # /api/companies/{slug} (public company page)
    app.include_router(company_posting.router)  # /api/company/{id}/jobs (safe posting, C3)
    app.include_router(ats_router.router)  # /api/company/{id}/ats: Auto Apply 2.0 hiring-system connections (A4)
    app.include_router(jobs_reports.router)  # /api/jobs/{id}/report (C4)
    app.include_router(company_applicants.router)  # /api/company/{id}/applicants, /pool (C5)
    app.include_router(company_applicants.me)  # /api/me/applications/{key}/withdraw
    app.include_router(company_demo.router)  # /api/admin/demo-company (Phase 2 demo)
    app.include_router(jobs_reports.admin)  # /api/admin/job-reports
    app.include_router(jobs_alerts.me)  # /api/me/job-alerts (C6)
    app.include_router(jobs_saved_searches.me)  # /api/me/saved-searches (PR C)
    app.include_router(jobs_saved_searches.default)  # /api/me/job-search-default: the Exclude filter saved as default
    app.include_router(playground_snippets.me)  # /api/me/playground: saved code on /playground
    app.include_router(playground_rounds.me)  # /api/me/playground/rounds: timed coding rounds, mock interview (STEP D)
    app.include_router(playground_rounds.admin)  # /api/admin/playground/rounds: rounds with integrity flags
    app.include_router(playground_company.company)  # /api/company/{cid}/playground/tests: company coding tests
    app.include_router(playground_company.me)  # /api/me/playground/tests: my company tests and college sets
    app.include_router(playground_college.staff)  # /api/org/{org_id}/playground/sets: college sets, drive round
    app.include_router(playground_college.me)  # /api/me/playground/sets/{sid}/start
    app.include_router(playground_challenges.company)  # /api/company/{cid}/playground/challenges: own challenges
    app.include_router(playground_challenges.admin)  # /api/admin/playground/challenges: review (approve / send back)
    app.include_router(playground_overview.admin)  # /api/admin/playground/tests: every coding test round, read only
    app.include_router(auto_settings.router)  # /api/me/auto-apply (Phase 3, A1)
    app.include_router(auto_items.router)  # /api/me/auto-apply/items (A2, A3)
    app.include_router(auto_v2.router)  # /api/me/auto-apply/v2 (Auto Apply 2.0, behind its launch switch)
    app.include_router(auto_v2.admin)  # /api/admin/auto-apply/v2
    app.include_router(auto_replies.router)  # /api/me/auto-apply/v2/inbox (A7 replies inbox, behind the switch)
    app.include_router(auto_prep.router)  # /api/me/auto-apply/v2/prep/{id} (interview prep for an interview reply)
    app.include_router(auto_weekly.router)  # /api/me/auto-apply/v2/week (A7 weekly summary, behind the switch)
    app.include_router(auto_weekly.me)  # /api/me/weekly-report (P2e: the weekly report email, opt-in)
    app.include_router(auto_weekly.public)  # /api/public/weekly-report/stop (its "Stop these emails" link)
    app.include_router(auto_weekly.admin)  # /api/admin/weekly-report (sent counts, a preview for one person)
    app.include_router(integrations_admin.router)  # /api/admin/integrations (I6: Admin → Integrations)
    app.include_router(integrations_sp.router)  # /api/me/integrations/site-password (step B: the saved password)
    app.include_router(integrations_sp.helper)  # /api/helper/site-password (the Apply helper 1.2 fills it on a tap)
    app.include_router(integrations.router)  # /api/me/integrations (Integrations: the Nm7 application address, ...)
    app.include_router(integration_platforms.router)  # /api/me/integrations/platforms (Job platforms card)
    app.include_router(integrations_e1.router)  # /api/me/integrations/... (step E1: Gmail / Outlook, calendars)
    app.include_router(integrations_e1.public)  # /api/public/integrations/oauth/{provider}/callback
    app.include_router(auto_wa.me)  # /api/me/whatsapp-updates (job seeker WhatsApp updates, behind its own switch)
    app.include_router(auto_wa.admin)  # /api/admin/whatsapp-updates (the switch, counts, templates)
    app.include_router(auto_onetap.router)  # /api/me/auto-apply/v2/onetap and /helper (A6 one tap, behind the switch)
    app.include_router(cws_reviewer.router)  # /api/admin/auto-apply/cws-reviewer (the Chrome Web Store reviewer)
    app.include_router(auto_jobkit.router)  # /api/apply-kit: "Make an apply kit for this job" (behind the 2.0 switch)
    app.include_router(auto_firstpick.router)  # /api/first-pick: the best job and its kit after the quick start
    app.include_router(auto_onetap.helper)  # /api/helper: the Nm7 Apply helper (Chrome extension), its own token
    app.include_router(auto_inbound.router)  # /api/webhooks/resend (A3: replies, bounces, complaints)
    app.include_router(auto_inbound.public)  # /api/public/auto-apply/opt-out (A3: the employer's opt-out)
    app.include_router(auto_summary.router)  # /api/me/auto-apply/summary, /emails (A6)
    app.include_router(auto_summary.public)  # /api/public/auto-apply/stop-emails
    app.include_router(auto_approvelink.public)  # /api/public/auto-apply/link (one-tap Approve / Skip links)
    app.include_router(auto_admin.router)  # /api/admin/auto-apply (A7)
    app.include_router(auto_admin.company)  # /api/company/{id}/applicants/{app}/irrelevant
    app.include_router(auto_demo.admin)  # /api/admin/auto-apply/demo
    app.include_router(auto_demo.public)  # /api/public/demo-student
    app.include_router(hire_available.router)  # /api/me/hire (Ready to join, Phase 5 H1)
    app.include_router(hire_available.public)  # /api/public/hire/still-ready (the email's one tap)
    app.include_router(hire_shortlist.company)  # /api/company/{id}/hire/… (instant shortlist + invites, H2)
    app.include_router(hire_shortlist.me)  # /api/me/hire/invites (the candidate answers, H2)
    app.include_router(hire_reliability.router)  # /api/me/hire/reliability (H4)
    app.include_router(hire_slots.company)  # /api/company/{id}/hire/slots (interview times, H5)
    app.include_router(hire_slots.me)  # /api/me/hire/slots (book, move, cancel, H5)
    app.include_router(hire_offers.company)  # /api/company/{id}/hire/offers (H6)
    app.include_router(hire_offers.me)  # /api/me/hire/offers (accept, decline, joining, H6)
    app.include_router(hire_bulk.company)  # /api/company/{id}/hire/bulk/… (bulk hiring, H7)
    app.include_router(hire_bulk.walkin_public)  # /api/hire/walkin/{token} (walk-in QR check-in, H7)
    app.include_router(hire_templates.router)  # /api/hire/templates (job templates, H8)
    app.include_router(hire_speed.company)  # /api/company/{id}/hire/speed (hiring speed, H9)
    app.include_router(hire_speed.admin)  # /api/admin/hire/supply (supply map, H9)
    app.include_router(hire_demo.router)  # /api/admin/demo-company/hire/open (the Phase 5 demo)
    app.include_router(seek_roles.router)  # /api/me/roles (role finder, Phase 6 S1)
    app.include_router(seek_paths.me)  # /api/me/learn (learning paths with proof, Phase 6 S2)
    app.include_router(seek_paths.admin)  # /api/admin/learn-paths
    app.include_router(seek_paths.public)  # /api/public/learn/stop-nudges
    app.include_router(seek_roadmaps.me)  # /api/me/roadmaps (Learning paths 2.0)
    app.include_router(seek_roadmap_proofs.me)  # /api/me/roadmaps/{slug}/tasks/..., /api/me/roadmap-proofs (task proof)
    app.include_router(seek_roadmaps.admin)  # /api/admin/roadmaps
    app.include_router(seek_practice.me)  # /api/me/practice (practice tests, Phase 6 S3)
    app.include_router(seek_coding.me)  # /api/me/coding (Nm7 Practice: coding problems, code and solves)
    app.include_router(seek_aptitude.me)  # /api/me/aptitude (Nm7 Practice: aptitude answers and tests)
    app.include_router(seek_prompts.me)  # /api/me/prompts (Nm7 Practice: Prompt practice, marked on the server)
    app.include_router(seek_daily.me)  # /api/me/daily (Nm7 Practice: daily set, streak)
    app.include_router(seek_basics.me)  # /api/me/basics (Nm7 Practice: Programming basics checkpoints, certificate)
    app.include_router(contests_beginner.router)  # /api/contests/beginner (the Beginner Contest, new to coding only)
    app.include_router(lessons_router.me)  # /api/me/lessons (nm7 Courses: lessons done, 5 points once per lesson)
    app.include_router(lessons_steps.me)  # /api/me/lessons/{lesson}/steps, notes (nm7 Courses: the 6-step lesson)
    app.include_router(lessons_sqlcourse.me)  # /api/me/sqlcourse (SQL course mode: course coding questions)
    app.include_router(discuss.me)  # /api/me/discuss/{qid}: the Discuss tab on coding questions
    app.include_router(lessons_dsacourse.me)  # /api/me/dsacourse (DSA course mode: problems, grand, quick check)
    app.include_router(lessons_pycourse.me)  # /api/me/pycourse (PLAN PY: the Python course, the same API)
    app.include_router(lessons_jscourse.me)  # /api/me/jscourse (the JavaScript course, the same API)
    app.include_router(lessons_pecourse.me)  # /api/me/pecourse (the Prompt engineering course, the same API)
    app.include_router(lessons_gecourse.me)  # /api/me/gecourse (the GenAI engineering course, the same API)
    app.include_router(lessons_agcourse.me)  # /api/me/agcourse (the Agentic AI course, the same API)
    app.include_router(lessons_pmcourse.me)  # /api/me/pmcourse (the AI product management course, the same API)
    app.include_router(lessons_dacourse.me)  # /api/me/dacourse (the Data analysis course, the same API)
    app.include_router(lessons_stcourse.me)  # /api/me/stcourse (the Statistics course, the same API)
    app.include_router(lessons_pbcourse.me)  # /api/me/pbcourse (the Power BI course, the same API)
    app.include_router(lessons_excelcourse.me)  # /api/me/excelcourse (the Excel course in course mode, the same API)
    app.include_router(lessons_aptitudecourse.me)  # /api/me/aptitudecourse (the Aptitude course, PR APT-L)
    app.include_router(lessons_mlcourse.me)  # /api/me/mlcourse (the Machine learning course, the same API)
    app.include_router(lessons_dlcourse.me)  # /api/me/dlcourse (the Deep learning course, the same API)
    app.include_router(lessons_nlcourse.me)  # /api/me/nlcourse (the NLP course, the same API)
    app.include_router(lessons_mlopscourse.me)  # /api/me/mlopscourse (the MLOps course, the same API)
    app.include_router(lessons_exams.me)  # /api/me/course-exams (nm7 Courses L3: the timed course exam, certificate)
    app.include_router(lessons_exams.grand)  # /api/me/grand-assignments (nm7 Courses L3: one per chapter)
    app.include_router(practice_api_router.me)  # /api/practice-api (Courses, web: the request tester's sandbox)
    app.include_router(lessons_excel.me)  # /api/me/excel (nm7 Practice, Excel: my solved tasks)
    app.include_router(lessons_git.me)  # /api/me/git (nm7 Practice, Git: my solved tasks in the practice terminal)
    app.include_router(prompt_challenges_router.me)  # /api/me/prompt-challenges (nm7 Practice: Prompt challenges)
    app.include_router(lessons_admin.admin)  # /api/admin/lessons (Admin -> Practice -> Courses: hide, edit words)
    app.include_router(role_programs.me)  # /api/me/role-programs (Learning > Programs: role programs, my path)
    app.include_router(role_programs.admin)  # /api/admin/role-programs (Admin -> Practice -> Programs: prices)
    app.include_router(course_videos.admin)  # /api/admin/course-videos (Admin -> Courses -> SQL -> Lesson videos, R2)
    app.include_router(course_videos.public)  # /api/public/course-videos/{course} ({lesson: url} for course mode)
    app.include_router(seek_points.me)  # /api/me/points (Nm7 Practice: points, activity grid, activity streak)
    app.include_router(social_shares.me)  # /api/me/shares (share cards: make, list, delete, the milestone prompt)
    app.include_router(social_shares.public)  # /api/public/s/{code} (the public card page, its image and link preview)
    app.include_router(social_friends.me)  # /api/me/friends (friends in Messages: requests, notes, block, report)
    app.include_router(social_friends.challenges)  # /api/me/challenges (a friend challenge and "You vs friend")
    app.include_router(social_friends.public)  # /api/public/friends/stop-nudges
    app.include_router(social_friends.admin)  # /api/admin/friend-reports
    app.include_router(social_leaderboards.me)  # /api/me/leaderboard (college board, all colleges, Hide me setting)
    app.include_router(contest_record.me)  # /api/me/contest-record (Contests C3: rating, badges, past contests)
    app.include_router(contests.me)  # /api/me/contests (the Weekly Coding Contest: register, problems, board)
    app.include_router(contests.admin)  # /api/admin/contests (Admin -> Practice -> Contests)
    app.include_router(seek_mock.me)  # /api/me/mock (Nm7 Practice: mock company tests)
    app.include_router(contests_c2.me)  # /api/me/contests/{id}/sprint | sql (Aptitude Sprint, SQL Challenge: C2)
    app.include_router(seek_essay.me)  # /api/me/essays (Nm7 Practice: Written English essays with AI feedback)
    app.include_router(seek_salary.public)  # /api/public/salaries (salary guide, Phase 6 S4)
    app.include_router(seek_salary.me)  # /api/me/salary-hint
    app.include_router(public_reports.public)  # /api/public/reports (G3: the monthly Fresher Hiring Report)
    app.include_router(public_reports.admin)  # /api/admin/public-reports (preview, Publish)
    app.include_router(seek_offers.me)  # /api/me/offer-check (offer checker, Phase 6 S5)
    app.include_router(seek_feedback.company)  # /api/company/{cid}/applicants/{id}/feedback (Phase 6 S6)
    app.include_router(seek_feedback.me)  # /api/me/feedback
    for r in (seek_programs.company, seek_programs.public, seek_programs.me, seek_programs.certs, seek_programs.admin):
        app.include_router(r)  # internships and live projects (Phase 6 S8)
    app.include_router(seek_guidance.public)  # /api/public/guidance/exams (Phase 6 S9)
    app.include_router(seek_guidance.me)  # /api/me/guidance/wording, /check
    app.include_router(seek_support.admin)  # /api/admin/companies/{cid}/policies/{key}/remove (Phase 6 S9)
    for r in (seek_first90.me, seek_first90.public, seek_first90.admin):
        app.include_router(r)  # /api/me/progress: first 90 days, weekly progress (Phase 6 S10)
    app.include_router(seek_demo.admin)  # /api/admin/seek/demo (Phase 6 demo students)
    app.include_router(vetting_router.me)  # /api/me/skill-checks (Vetting V2: 50 roles, bands, tasks, integrity)
    app.include_router(vetting_admin.admin)  # /api/admin/vetting (rubrics, review / integrity queues, stats)
    app.include_router(vetting_jobs.public)  # /api/public/vetting/stop-invites
    app.include_router(vetting_quick.public)  # /api/public/vetting/verified/{token} (the 10-minute check's tag link)
    app.include_router(vetting_interview.me)  # /api/me/interviews (Vetting V3: AI screening interview)
    app.include_router(vetting_interview.company)  # /api/company/{cid}/hire/interview/{uid}
    app.include_router(vetting_interview.admin)  # /api/admin/vetting/interviews
    app.include_router(vetting_trust.me)  # /api/me/appeals, /api/me/data-export (Vetting V5)
    app.include_router(vetting_trust.admin)  # /api/admin/vetting/appeals, /fraud, /fairness (V5)
    app.include_router(trust_consent.me)  # /api/me/trust: access, privacy, consents (Vetting Trust T1)
    app.include_router(trust_age.me)  # /api/me/trust/age, /parent (T1: age gate, parental consent)
    app.include_router(trust_consent.public)  # /api/public/trust/withdraw (the signed withdraw link)
    app.include_router(trust_age.public)  # /api/public/trust/parent (the parent's one-time link)
    app.include_router(trust_breach.admin)  # /api/admin/trust/breaches (T1: 72-hour breach log)
    app.include_router(trust_admin.admin)  # /api/admin/trust (T1: switch, retention, inactivity)
    app.include_router(trust_digilocker.me)  # /api/me/trust/documents (T2: DigiLocker documents)
    app.include_router(trust_digilocker.public)  # /api/public/trust/digilocker/callback (T2: the vendor's callback)
    app.include_router(trust_digilocker.admin)  # /api/admin/trust/documents (T2: provider, counts, review)
    app.include_router(trust_face.me)  # /api/me/trust/face (T3: ID + live selfie, the joining-day check)
    app.include_router(trust_face.admin)  # /api/admin/trust/face (T3: provider, thresholds, switches, review)
    app.include_router(trust_integrity.me)  # /api/me/trust/integrity (T8: my rating, explain, webcam snapshots)
    app.include_router(trust_integrity.admin)  # /api/admin/trust/integrity (T8: review queue, evidence, settings)
    app.include_router(trust_honesty.me)  # /api/me/trust/honesty (T9: the honesty pledge, my retake limits)
    app.include_router(trust_honesty.admin)  # /api/admin/trust/honesty (T9: retake limits, Explain your answer)
    app.include_router(trust_spoken.me)  # /api/me/trust/spoken (T10: my spoken-English score, voice clips)
    app.include_router(trust_spoken.admin)  # /api/admin/trust/spoken (T10: provider, role categories, counts)
    app.include_router(trust_employer.company)  # /api/company/{cid}/trust/employer (T4: verify your business)
    app.include_router(trust_employer.me)  # /api/me/trust/employer, /api/me/trust/fraud (T4: promise, report fraud)
    app.include_router(trust_employer.admin)  # /api/admin/trust/employer, /api/admin/trust/fraud (T4)
    app.include_router(trust_agent.company)  # /api/company/{cid}/trust/agent (T5: call / message matching candidates)
    app.include_router(trust_agent.me)  # /api/me/trust/agent (T5: channels, language, quiet days, What we said)
    app.include_router(trust_workprefs.me)  # /api/me/trust/work (T6: Work preferences, location pin, saved answers)
    app.include_router(trust_screening.company)  # /api/company/{cid}/trust/knockouts (T6: templates, the refusal list)
    app.include_router(trust_criteria.company)  # /api/company/{cid}/trust/criteria/{jid} (T7: requirements, evidence)
    app.include_router(trust_criteria.me)  # /api/me/trust/criteria (T7: what I was checked on, add evidence)
    app.include_router(trust_criteria.admin)  # /api/admin/trust/criteria (T7: evidence to check)
    app.include_router(trust_agent.public)  # /api/public/trust/agent/whatsapp, /voice/{provider} (T5: signed webhooks)
    app.include_router(trust_agent.admin)  # /api/admin/trust/agent (T5: providers, caps, templates, counts, log)
    app.include_router(trust_booking.public)  # /api/public/trust/book|join|cjoin (T11: one-tap links, no sign-in)
    app.include_router(trust_booking.company)  # /api/company/{cid}/trust/booking (T11: live bookings, joining days)
    app.include_router(trust_booking.admin)  # /api/admin/trust/booking (T11: times, caps, template approvals, run)
    app.include_router(trust_fairness.company)  # /api/company/{cid}/trust/fairness/check|ack (T12: unfair filters)
    app.include_router(
        trust_fairness.admin
    )  # /api/admin/trust/fairness (T12: blind grading, re-grades, pass-rate gaps)
    app.include_router(trust_tth.company)  # /api/company/{cid}/trust/tth (T13: its own time to hire vs the Nm7 median)
    app.include_router(trust_code.me)  # /api/me/trust/code/{aid} (T14: coding task: draft, run, submit)
    app.include_router(trust_code.company)  # /api/company/{cid}/trust/code/{uid} (T14: coding result + editor replay)
    app.include_router(trust_code.admin)  # /api/admin/trust/code (T14: sandbox, limits, problems, results, replays)
    app.include_router(runner.me)  # /api/runner/status, /run (Playground B: C, C++, Java, Go, Node on Nm7's runner)
    app.include_router(runner.admin)  # /api/admin/runner (switch, rate limits, queue, runs, errors, cost)
    app.include_router(trust_tth.admin)  # /api/admin/trust/tth (T13: "Needs attention" thresholds)
    app.include_router(trust_worktests.me)  # /api/me/trust/worktests, /reliability (T15)
    app.include_router(trust_worktests.public)  # /api/public/trust/rel/att|stay|me (T15: one-tap reliability links)
    app.include_router(trust_worktests.admin)  # /api/admin/trust/worktests (T15: banks, results, disputes, run)
    app.include_router(vetting_verify.reviewer_access)  # /api/reviewer/access (the header link, V4)
    app.include_router(vetting_verify.reviewer)  # /api/reviewer (Vetting V4: reviewers, expert accounts)
    app.include_router(vetting_verify.company)  # /api/company/{cid}/hire/l4/{uid}
    app.include_router(vetting_verify.me)  # /api/me/verification
    app.include_router(vetting_verify.public)  # /api/public/reference/{token}
    app.include_router(vetting_verify.admin)  # /api/admin/vetting/l4
    app.include_router(vetting_ladder.me)  # /api/me/level (Vetting V1: my level, ⚡, what to do next)
    app.include_router(vetting_ladder.admin)  # /api/admin/vetting/overview (V1)
    app.include_router(hire_skillcheck.admin)  # /api/admin/skill-tests (the question bank, H3)
    app.include_router(simple_guided.router)  # /api/me/simple/resume (resume by talking, E4)
    app.include_router(simple_demo.admin)  # /api/admin/simple/demo (Ravi, the Easy dashboard demo)
    app.include_router(simple_jobs.router)  # /api/me/simple/jobs (jobs made simple, E6)
    app.include_router(simple_practice.router)  # /api/me/simple/practice (feedback on practice answers, N1)
    app.include_router(simple_readiness.router)  # /api/me/simple/readiness (job readiness score, E5)
    app.include_router(simple.router)  # /api/me/simple (Easy dashboard, Phase 4)
    app.include_router(simple.org)  # /api/org/{org_id}/simple (a college's Simple by default)
    app.include_router(simple_menu_admin.admin)  # /api/admin/me-menu (Admin → Setup → Dashboard menu)
    app.include_router(jobs_alerts.public)  # /api/public/jobs/stop-alerts
    app.include_router(jobs_saved_searches.public)  # /api/public/jobs/stop-search-alerts (PR C)
    for r in playground_stepc.ROUTERS:  # /playground STEP C: projects, hidden tests, notebooks, tutor, challenges
        app.include_router(r)  # (before the snippet links: /api/public/playground/{token} would catch /problems)
    app.include_router(playground_snippets.public)  # /api/public/playground/{token}: a shared snippet, read only
    app.include_router(org_feedback.portal)  # /api/recruiter/{token}/feedback (R4)
    app.include_router(org_feedback.account)  # /api/recruiter-account/drives/{id}/feedback
    app.include_router(org_feedback.staff)  # /api/org/{org_id}/recruiter-feedback
    app.include_router(org_kiosk.kiosk)
    app.include_router(org_kiosk.cont)
    app.include_router(admin_console_router)
    app.include_router(maintenance_router)
    app.include_router(billing.public)
    app.include_router(billing.me)
    app.include_router(billing.portal)
    app.include_router(billing.admin)
    app.include_router(billing_docs.portal)
    app.include_router(billing_docs.admin)
    app.include_router(partners.public)
    app.include_router(partners.me)
    app.include_router(partners.admin)
    app.include_router(home_events.public)
    app.include_router(home_events.admin)
    app.include_router(ready_searches.public)
    app.include_router(ready_searches.admin)
    app.include_router(seo_router.public)  # /api/public/ai-visit (AI referral counters, off by default)
    app.include_router(seo_router.admin)  # /api/admin/seo (Admin → SEO: AI visibility log, AI referrals)
    app.include_router(job_share.public)  # /api/public/shares (Share button taps per channel, no personal data)
    app.include_router(coupons.me)  # /api/me/codes (Admin → Codes)
    app.include_router(coupons.admin)
    app.include_router(wapay_router)  # old WhatsApp payments, read-only (before /api/orders/{id})
    app.include_router(orders_router)
    app.include_router(payments_router)
    app.include_router(payments_admin)  # Admin → Payments: Razorpay refunds, payment links, the daily check
    app.include_router(always_ask_router)  # Auto Apply v2 A: /api/me/job-profile/always-ask
    app.include_router(profile_router)  # before me_router: /api/me/job-profile
    app.include_router(photos_router)  # /api/me/photo-import
    app.include_router(profile_photo_router)  # /api/me/profile-photo
    app.include_router(summary_router)  # /api/me/summary/generate
    app.include_router(projects_router)  # /api/me/projects/strengthen
    app.include_router(certs_router)  # /api/me/certificates (certificate wallet)
    app.include_router(college_drives.staff)  # /api/org/{org_id}/drives (drive days, QR check-in)
    app.include_router(college_drives.me)  # /api/me/drives, /api/me/checkin
    app.include_router(college_eligibility.staff)  # …/drives/{id}/companies/{id}/eligibility, rules, share
    app.include_router(college_eligibility.me)  # /api/me/academic/{membership_id}
    app.include_router(college_offers.staff)  # /api/org/{org_id}/offers (offers, stats, CSV, report PDF)
    app.include_router(college_offers.me)  # /api/me/offers
    app.include_router(college_hiring_drives.staff)  # /api/org/{org_id}/hiring-drives (PR H: college hiring drives)
    app.include_router(college_hiring_drives.company)  # /api/hiring-drive/{token} (the invited company contact)
    app.include_router(college_hiring_drives.me)  # /api/me/hiring-drives (opt in per drive, withdraw)
    app.include_router(college_report.staff)  # /api/org/{org_id}/report/year.pdf, …/drives/{id}/report.pdf
    app.include_router(college_alumni.me)  # /api/me/alumni (opt in, browse, requests, inbox)
    app.include_router(college_alumni.staff)  # /api/org/{org_id}/alumni (invites, counts)
    app.include_router(college_bulk_invite.staff)  # /api/org/{org_id}/bulk-invite (upload, check, invite, track)
    app.include_router(college_bulk_invite.public)  # /api/public/college-invites/{token} (the emailed join link)
    app.include_router(college_bulk_invite.me)  # /api/me/college-invites/{token}/join (the usual consent join)
    app.include_router(college_practice.staff)  # /api/org/{org_id}/practice-insights (PR E, Campus)
    app.include_router(college_dashboard.staff)  # /api/org/{org_id}/readiness/dashboard (Plan C: Dashboard readiness)
    app.include_router(college_readiness.me)  # /api/me/readiness (Plan C: my placement readiness card)
    app.include_router(college_atrisk.staff)  # /api/org/{org_id}/readiness/at-risk, remind, plans (Plan C, C3)
    app.include_router(college_plans.me)  # /api/me/readiness/plans (Plan C, C3: plans from my college)
    app.include_router(college_sprints.staff)  # /api/org/{org_id}/sprints (Plan C: drive prep sprints)
    app.include_router(college_sprints.me)  # /api/me/sprints (Plan C: my drive prep sprints, today's task)
    app.include_router(college_courses.staff)  # /api/org/{org_id}/courses (PR L4: course numbers, assign a course)
    app.include_router(college_courses.me)  # /api/me/course-assignments (PR L4: my assigned courses, locked chapters)
    app.include_router(prep_packs.me)  # /api/me/prep (Company prep packs: pattern, plan, mocks, interview, checklist)
    app.include_router(prep_packs.admin)  # /api/admin/prep-packs (Admin > Practice > Company prep: patterns, hide, add)
    app.include_router(college_reports.staff)  # /api/org/{org_id}/readiness/report.pdf, export.csv, stats (Plan C, C5)
    app.include_router(college_test_hall.staff)  # /api/org/{org_id}/test-hall (PR T: the college test hall)
    app.include_router(college_test_hall.me)  # /api/me/college-tests (PR T: my college tests, take one)
    app.include_router(college_contests.staff)  # /api/org/{org_id}/college-contests (C4, Campus)
    app.include_router(college_contests.me)  # /api/me/college-contests (C4: the student side)
    app.include_router(college_autoapply.me)  # /api/me/college-auto-apply (the college default's card)
    app.include_router(college_autoapply.staff)  # /api/org/{org_id}/auto-apply (progress, default on / off)
    app.include_router(college_campuses.admin)  # /api/admin/college-groups
    app.include_router(college_joining.admin)  # /api/admin/orgs/{id}/college, /api/admin/college-requests (PR C)
    app.include_router(stories.admin)  # /api/admin/stories
    app.include_router(stories.public)  # /api/public/stories
    app.include_router(about.router)  # /api/public/about: live numbers and open features for /about (round G1)
    app.include_router(admin_daily.router)  # /api/admin/today (Dashboard → Today, Share to WhatsApp)
    app.include_router(admin_daily_report.router)  # /api/admin/daily-report (Admin → Daily report)
    app.include_router(admin_pagespeed.router)  # /api/admin/daily-report/pagespeed (weekly PageSpeed + SEO checks)
    app.include_router(account_delete.admin)  # /api/admin/deletion-requests
    app.include_router(referral_rewards.admin)  # /api/admin/referral-rewards (see, revoke)
    app.include_router(squad.admin)  # /api/admin/squad (switch, counts, credits)
    app.include_router(squad.router)  # /api/me/squad (WhatsApp invites, invite status, Auto Apply bonus)
    app.include_router(college_campuses.owner)  # /api/college-group/{id} (roll-up, shared format, drives, invites)
    app.include_router(college_campuses.me)  # /api/me/college-groups
    app.include_router(college_joining.me)  # /api/me/college: find, check and join my college (PR C)
    app.include_router(college_reviews.staff)  # /api/org/{org_id}/reviewers (invite, assign)
    app.include_router(college_reviews.reviewer)  # /api/review/{org_id} (assigned students, comments, status)
    app.include_router(college_reviews.me)  # /api/me/review-comments
    app.include_router(college_reminders.staff)  # /api/org/{org_id}/wa-reminders (wa.me / sms: links, no gateway)
    app.include_router(courses.me)  # /api/me/courses (free courses for missing skills)
    app.include_router(courses.admin)  # /api/admin/courses
    app.include_router(linkedin_router)  # /api/me/linkedin
    app.include_router(linkedin_pack_router)  # /api/me/linkedin/pack
    app.include_router(jobs_router)  # /api/me/jobs (job match, Phases 1-3)
    app.include_router(jobs_tailor_router)  # /api/me/jobs/matches/{id}/tailor
    app.include_router(jobs_cover_router)  # /api/me/jobs/matches/{id}/cover
    app.include_router(jobs_interview_router)  # /api/me/jobs/matches/{id}/interview
    app.include_router(downloads_router)  # /api/me/entitlements, /api/me/exports
    app.include_router(resume_health.router)  # /api/me/health (resume health alerts)
    app.include_router(resume_health.public)  # /api/public/health/unsubscribe
    app.include_router(orgs.me)  # before me_router: /api/me/groups
    app.include_router(stories.me)  # /api/me/stories (before me_router)
    app.include_router(account_delete.me)  # /api/me/account/deletion (before me_router)
    app.include_router(org_staff.my_orgs)  # /api/me/orgs
    app.include_router(org_transfer.me)  # /api/me/org-transfers (accept ownership with the emailed code)
    app.include_router(me_router)
    app.include_router(public_router)
    app.include_router(work_router)
    app.include_router(expert_router)
    return app


app = create_app()
