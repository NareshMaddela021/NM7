"""Erasing a person's data when their account is deleted (Profile & settings > Delete account, after the 7-day undo
window; see app/me/delete.py). Every feature that stores personal data adds it here.

`erase_user_data` removes what the person made or what is about them: resumes (with their versions), cover letters,
applications, ATS checks, the job profile, job posts and interview practice, LinkedIn data, certificates, health
alerts, the public resume link, stories, offers, alumni profile and requests, reviewer comments, referral rewards,
support tickets, Auto Apply jobs (Jobs ready kits included) with their tailored versions, organization memberships
(and their drive check-ins, reminder rows and recruiter shortlists), sessions and email codes. Code uses stay counted
but no longer point to the person (coupons.service.forget_user).

`erase_account` also keeps what the law needs for paid orders (GST): the order, its amounts and invoice stay, but the
order no longer points to the person and the invoice's email (and name, unless it is a business with a GSTIN) are
removed. Unpaid orders and expert work files go. The account itself is replaced by a tombstone with no name, email
or phone, so the email address can sign up again.
"""

import secrets
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from app.core.db import (
    ALUMNI,
    ALUMNI_REQUESTS,
    API_PRACTICE,
    APPLICATIONS,
    APTITUDE_ANSWERS,
    APTITUDE_TESTS,
    ATS_CHECKS,
    ATS_DELIVERIES,
    AUTO_ALIASES,
    AUTO_COPIES,
    AUTO_ITEMS,
    AUTO_LINK_USES,
    AUTO_MAIL,
    AUTO_MORNINGS,
    AUTO_REPLIES,
    BASICS_CHECKPOINTS,
    CERTIFICATES,
    CODING_DAYS,
    CODING_PROGRESS,
    COLLEGE_REQUESTS,
    COURSE_CERTIFICATES,
    COURSE_EXAM_ATTEMPTS,
    COURSE_QUIZZES,
    COVER_LETTERS,
    DAILY_PROGRESS,
    DISCUSS_POSTS,
    DRIVE_CHECKINS,
    DRIVES,
    EMAIL_CODES,
    ESSAYS,
    EXCEL_TASKS,
    FEATURE_GRANTS,
    GIT_TASKS,
    GRAND_ASSIGNMENTS,
    HEALTH,
    HELPER_CODES,
    HELPER_TOKENS,
    HIRE_EVENTS,
    HIRE_INVITES,
    HIRE_OFFERS,
    HIRE_PROFILES,
    HIRE_SLOTS,
    INTERVIEW_REVIEWS,
    INTERVIEWS,
    INVOICES,
    JOB_FIT,
    JOB_MATCHES,
    JOB_PROFILES,
    JOB_REPORTS,
    JOINING_REPORTS,
    JOININGS,
    LEARN_PROGRESS,
    LESSON_NOTES,
    LESSON_PROGRESS,
    LESSON_STEPS,
    LINKEDIN,
    LINKEDIN_PACKS,
    MEMBERSHIPS,
    MOCK_ATTEMPTS,
    OFFER_CHECKS,
    OFFERS,
    ORDER_WORK,
    ORDERS,
    ORG_STAFF,
    POINTS_DAYS,
    POINTS_LEDGER,
    PRACTICE_API_SANDBOX,
    PRACTICE_ATTEMPTS,
    PROFILE_PHOTOS,
    PROGRAM_APPS,
    PROMPT_ANSWERS,
    PROMPT_CHALLENGES,
    RECRUITER_INVITES,
    RECRUITER_LINKS,
    REFERRAL_REWARDS,
    REMINDER_BATCHES,
    RESUMES,
    REVIEW_COMMENTS,
    ROADMAP_INTEREST,
    ROADMAP_PROGRESS,
    ROADMAP_PROOFS,
    SAVED_JOBS,
    SAVED_SEARCHES,
    SESSIONS,
    SHARES,
    SITE_SECRETS,
    SKILL_ATTEMPTS,
    SQLCOURSE_CODE,
    STORIES,
    TALENT_POOL,
    TICKETS,
    TRUST_CONSENTS,
    TRUST_PARENTS,
    TRUST_PROFILES,
    USERS,
    VETTING_INTERVIEWS,
    VETTING_L4,
    VETTING_LEVEL_LOG,
    VETTING_PHOTOS,
    VETTING_QUEUE,
    VETTING_QUICK,
    VETTING_VERIFIED,
    WEBHOOK_EVENTS,
)
from app.core.time import now


async def _memberships(db: AsyncDatabase, user_id: str) -> int:
    """The person's organization memberships and what hangs off them (by membership id)."""
    mids = [m["_id"] async for m in db[MEMBERSHIPS].find({"user_id": user_id}, {"_id": 1})]
    if not mids:
        return 0
    await db[DRIVE_CHECKINS].delete_many({"membership_id": {"$in": mids}})
    await db[DRIVES].update_many({"slots.members": {"$in": mids}}, {"$pull": {"slots.$[].members": {"$in": mids}}})
    await db[REMINDER_BATCHES].update_many({}, {"$pull": {"items": {"membership_id": {"$in": mids}}}})
    await db[INTERVIEWS].update_many(
        {"students.membership_id": {"$in": mids}}, {"$pull": {"students": {"membership_id": {"$in": mids}}}}
    )
    unset = {f"board.{m}": "" for m in mids}
    q = {"$or": [{f"board.{m}": {"$exists": True}} for m in mids]}
    await db[RECRUITER_INVITES].update_many(q, {"$unset": unset})
    unset = {f"shortlist.{m}": "" for m in mids}
    q = {"$or": [{f"shortlist.{m}": {"$exists": True}} for m in mids]}
    await db[RECRUITER_LINKS].update_many(q, {"$unset": unset})
    return (await db[MEMBERSHIPS].delete_many({"_id": {"$in": mids}})).deleted_count


async def erase_user_data(db: AsyncDatabase, user_id: str) -> dict[str, int]:
    from app.coupons.service import forget_user

    async def gone(coll: str, q: dict[str, Any]) -> int:
        return (await db[coll].delete_many(q)).deleted_count

    mine = {"user_id": user_id}
    out = {"resume_health": await gone(HEALTH, {"_id": user_id})}
    out["hire_profile"] = await gone(HIRE_PROFILES, {"_id": user_id})  # "Ready to join" (Phase 5)
    out["hire_invites"] = await gone(HIRE_INVITES, {"user_id": user_id})  # invites from companies (Phase 5)
    freed = await db[HIRE_SLOTS].update_many({"user_id": user_id}, {"$set": {"status": "open", "user_id": None}})
    out["hire_slots_freed"] = freed.modified_count  # the company keeps its times; the booking goes
    out["hire_offers"] = await gone(HIRE_OFFERS, mine)  # offers made to them (Phase 5)
    out["hire_events"] = await gone(HIRE_EVENTS, mine)  # reliability events (Phase 5)
    out["skill_checks"] = await gone(SKILL_ATTEMPTS, mine)  # skill check results and spoken text (Phase 5)
    out["skill_verified"] = await gone(VETTING_VERIFIED, mine)  # Vetting V2: "Skill verified" badges
    out["skill_quick"] = await gone(VETTING_QUICK, mine)  # the 10-minute check's "Verified" tags
    out["vetting_queue"] = await gone(VETTING_QUEUE, mine)  # Vetting V2: review / integrity items about them
    out["vetting_photos"] = await gone(VETTING_PHOTOS, mine)  # Vetting V2: photos of past work
    out["vetting_levels"] = await gone(VETTING_LEVEL_LOG, mine)  # Vetting V1: level history
    out["interviews"] = await gone(VETTING_INTERVIEWS, mine)  # Vetting V3: screening interview transcripts
    out["human_checks"] = await gone(VETTING_L4, mine)  # Vetting V4: human check and references
    out["learning_paths"] = await gone(LEARN_PROGRESS, mine)  # Phase 6 S2: courses ticked, projects sent
    out["roadmaps"] = await gone(ROADMAP_PROGRESS, mine)  # Learning paths 2.0: topics ticked, project links, proofs
    out["roadmap_proofs"] = await gone(ROADMAP_PROOFS, mine)  # Learning paths 2.0: task proof files (the stored bytes)
    out["roadmap_notify"] = await gone(ROADMAP_INTEREST, mine)  # Learning paths 2.0: Notify me
    out["practice_tests"] = await gone(PRACTICE_ATTEMPTS, mine)  # Phase 6 S3
    out["coding_code"] = await gone(CODING_PROGRESS, mine)  # Nm7 Practice: code and solves
    out["coding_days"] = await gone(CODING_DAYS, {"_id": user_id})  # Nm7 Practice: days with a solve
    out["essays"] = await gone(ESSAYS, mine)  # Nm7 Practice, Written English: essays and their AI feedback
    out["aptitude_answers"] = await gone(APTITUDE_ANSWERS, mine)  # Nm7 Practice: aptitude answers and solves
    out["aptitude_tests"] = await gone(APTITUDE_TESTS, mine)  # Nm7 Practice: timed aptitude tests
    out["mock_tests"] = await gone(MOCK_ATTEMPTS, mine)  # Nm7 Practice: mock company tests (answers, code, honesty)
    out["daily_practice"] = await gone(DAILY_PROGRESS, mine)  # Nm7 Practice: daily set items done per day (streak)
    out["basics_checkpoints"] = await gone(BASICS_CHECKPOINTS, mine)  # Nm7 Practice: Programming basics checkpoints
    out["course_lessons"] = await gone(LESSON_PROGRESS, mine)  # nm7 Courses: lessons finished
    out["course_quizzes"] = await gone(COURSE_QUIZZES, mine)  # nm7 Courses: chapter quiz results
    out["course_steps"] = await gone(
        LESSON_STEPS, mine
    )  # nm7 Courses: lesson steps done (quiz scores, assignment checks)
    out["course_notes"] = await gone(LESSON_NOTES, mine)  # nm7 Courses: My notes on each lesson
    out["discuss_posts"] = await gone(DISCUSS_POSTS, mine)  # Discuss tab on coding questions: my posts and replies
    await db[DISCUSS_POSTS].update_many(  # and my reports on other people's posts
        {"reports": user_id}, {"$pull": {"reports": user_id, "report_reasons": {"user_id": user_id}}}
    )
    out["course_code"] = await gone(SQLCOURSE_CODE, mine)  # SQL course: the SQL I am writing (questions, playground)
    out["course_exams"] = await gone(COURSE_EXAM_ATTEMPTS, mine)  # nm7 Courses: course exam tries (paper, answers)
    out["course_grand"] = await gone(GRAND_ASSIGNMENTS, mine)  # nm7 Courses: grand assignments
    out["course_certificates"] = await gone(COURSE_CERTIFICATES, mine)  # nm7 Courses: certificates (verify stops)
    out["practice_api_sandbox"] = await gone(PRACTICE_API_SANDBOX, mine)  # nm7 Courses (web): my practice API sandbox
    out["api_practice"] = await gone(API_PRACTICE, mine)  # nm7 Courses (web): API practice tasks solved
    out["excel_tasks"] = await gone(EXCEL_TASKS, mine)  # nm7 Practice, Excel: formulas and solved tasks
    out["git_tasks"] = await gone(GIT_TASKS, mine)  # nm7 Practice, Git: commands typed and solved tasks
    out["prompt_answers"] = await gone(PROMPT_ANSWERS, mine)  # Nm7 Practice: Prompt practice tasks tried and solved
    out["prompt_challenges"] = await gone(PROMPT_CHALLENGES, mine)  # nm7 Practice: Prompt challenge results
    out["practice_points"] = await gone(POINTS_LEDGER, mine)  # Nm7 Practice: one row per points award
    out["practice_activity"] = await gone(POINTS_DAYS, mine)  # Nm7 Practice: points and activities per day (grid)
    from app.college import readiness

    out.update(await readiness.erase(db, user_id))  # Plan C: my daily placement readiness snapshots
    from app.college import plans as readiness_plans

    out.update(await readiness_plans.erase(db, user_id))  # Plan C (C3): plans from my college, reminder emails log
    from app.college import sprints as college_sprints

    out.update(await college_sprints.erase(db, user_id))  # Plan C: drive prep sprints my college gave me
    from app.college import course_assign as college_courses

    out.update(await college_courses.erase(db, user_id))  # PR L4: courses my college gave me (deadline, notice)
    from app.college import hiring_drives as college_hiring_drives

    out.update(await college_hiring_drives.erase(db, user_id))  # PR H: hiring drives I opted in to
    from app.college import testhall as college_test_hall

    out.update(await college_test_hall.erase(db, user_id))  # PR T: my test hall attempts and events
    from app.prep import service as prep_packs

    out.update(await prep_packs.erase(db, user_id))  # Company prep packs: my checklist ticks
    from app.social import friends as social_friends
    from app.social import leaderboards as social_leaderboards
    from app.social import shares as social_shares

    out.update(await social_shares.erase(db, user_id))  # share cards (their photos and images) and milestones offered
    out.update(await social_friends.erase(db, user_id))  # friends, messages, blocks, reports, challenges: both sides
    out.update(await social_leaderboards.erase(db, user_id))  # my rows in the weekly leaderboard snapshots
    from app.contests import record as contest_record

    out.update(await contest_record.erase(db, user_id))  # Contests C3: my contest rating, its history and badges
    from app.contests import service as contests

    out.update(await contests.erase(db, user_id))  # contest registrations, submissions, results and flags about me
    out["offer_checks"] = await gone(OFFER_CHECKS, mine)  # Phase 6 S5
    out["interview_reviews"] = await gone(INTERVIEW_REVIEWS, mine)  # Phase 6 S6
    out["joinings"] = await gone(
        JOININGS, mine
    )  # Phase 6 S10 (reports to Nm7 keep the company side, without the person)
    await db[JOINING_REPORTS].update_many(mine, {"$set": {"user_id": None, "note": ""}})
    out["auto_apply_replies"] = await gone(AUTO_REPLIES, mine)  # A3: companies' replies to the apply address
    out["auto_apply_emails"] = await gone(AUTO_MAIL, mine)  # A3: the log of Auto Apply 2.0 emails
    out["auto_apply_partner"] = await gone(ATS_DELIVERIES, mine)  # A4: deliveries to companies' hiring systems
    out["auto_apply_mornings"] = await gone(AUTO_MORNINGS, mine)  # A6: the morning "jobs ready" lists
    out["auto_apply_items"] = await gone(AUTO_ITEMS, mine)  # every Auto Apply job, Jobs ready kits included
    out["auto_apply_versions"] = await gone(AUTO_COPIES, mine)  # the tailored resumes, cover notes and answers
    out["apply_helper"] = await gone(HELPER_TOKENS, mine) + await gone(HELPER_CODES, mine)  # A6: paired browsers
    out["site_password"] = await gone(SITE_SECRETS, mine)  # Integrations: the saved password for company job sites
    out["auto_apply_links"] = await gone(AUTO_LINK_USES, mine)  # one-tap approve links already used
    out["auto_apply_address"] = await gone(AUTO_ALIASES, mine)  # A3: the apply address (never reused: replies stop)
    out["program_apps"] = await gone(PROGRAM_APPS, mine)  # Phase 6 S8: certificates stop verifying
    out["certificates"] = await gone(CERTIFICATES, mine)
    out["offers"] = await gone(OFFERS, mine)
    out["alumni"] = await gone(ALUMNI, mine)
    out["alumni_requests"] = await gone(ALUMNI_REQUESTS, {"$or": [{"from_user": user_id}, {"to_user": user_id}]})
    out["review_comments"] = await gone(REVIEW_COMMENTS, mine)
    out["referral_rewards"] = await gone(REFERRAL_REWARDS, {"_id": user_id})
    from app.me.squad import forget_user as forget_squad

    out["squad"] = await forget_squad(db, user_id)  # invite counts, the person's own reward record and bonus days
    out["public_links"] = await gone(SHARES, {"_id": user_id})
    out["resumes"] = await gone(RESUMES, mine)  # versions and the mock interview note (prep) are inside
    out["cover_letters"] = await gone(COVER_LETTERS, mine)
    out["applications"] = await gone(APPLICATIONS, mine)
    out["ats_checks"] = await gone(ATS_CHECKS, mine)
    out["job_profile"] = await gone(JOB_PROFILES, {"_id": user_id})
    out["profile_photo"] = await gone(PROFILE_PHOTOS, {"_id": user_id})
    out["job_posts"] = await gone(JOB_MATCHES, mine)  # the pasted posts, matches, tailoring and interview practice
    out["saved_jobs"] = await gone(SAVED_JOBS, mine)
    out["saved_searches"] = await gone(SAVED_SEARCHES, mine)  # PR C
    out["job_fit"] = await gone(JOB_FIT, mine)  # cached match scores
    out["job_reports"] = await gone(JOB_REPORTS, mine)
    out["talent_pool"] = await gone(TALENT_POOL, mine)  # companies' saved-applicant marks
    out["linkedin"] = await gone(LINKEDIN, {"_id": user_id})
    out["tickets"] = await gone(TICKETS, mine)
    out["stories"] = await gone(STORIES, mine)
    out["memberships"] = await _memberships(db, user_id)  # with the college check, branch and year (PR C)
    out["college_requests"] = await gone(COLLEGE_REQUESTS, mine)  # "My college isn't listed" requests (PR C)
    await db[USERS].update_one({"_id": user_id}, {"$unset": {"college_email_proof": ""}})  # a proved college domain
    from app.trust.retention import erase_user as erase_trust

    out.update({f"trust_{k}": v for k, v in (await erase_trust(db, user_id)).items()})  # Vetting Trust data types
    out["trust_consents"] = await gone(TRUST_CONSENTS, mine)  # the consent history goes with the account
    out["trust_age"] = await gone(TRUST_PROFILES, {"_id": user_id}) + await gone(TRUST_PARENTS, mine)
    out["coupon_uses_anonymised"] = await forget_user(db, user_id)
    from app.core.db import ADMIN_USER_NOTES

    out["staff_notes"] = await gone(ADMIN_USER_NOTES, mine)  # PR U1: the team's internal notes about them
    return out


async def erase_account(db: AsyncDatabase, user_id: str) -> dict[str, int]:
    """Everything in erase_user_data, then orders anonymised (kept for GST), sign-ins and the account itself."""
    u = await db[USERS].find_one({"_id": user_id}) or {}
    out = await erase_user_data(db, user_id)
    tag = f"deleted-{secrets.token_hex(6)}"  # the kept orders point here, not to the person
    paid = {"customer_id": user_id, "paid_at": {"$ne": None}}
    order_ids = [o["_id"] async for o in db[ORDERS].find({"customer_id": user_id}, {"_id": 1})]
    out["orders_unpaid_removed"] = (
        await db[ORDERS].delete_many({"customer_id": user_id, "paid_at": None, "kind": {"$ne": "org"}})
    ).deleted_count
    out["orders_kept_anonymised"] = (
        await db[ORDERS].update_many(paid, {"$set": {"customer_id": tag, "target_role": None, "anonymised_at": now()}})
    ).modified_count
    await db[ORDER_WORK].delete_many({"_id": {"$in": order_ids}})  # the expert's drafts of the person's resume
    for inv in await db[INVOICES].find({"order_id": {"$in": order_ids}}, {"recipient": 1}).to_list(None):
        rec = inv.get("recipient") or {}
        keep_name = rec.get("name", "") if rec.get("gstin") else ""  # a business invoice keeps its legal name
        sets = {"recipient.email": "", "recipient.name": keep_name, "anonymised_at": now()}
        if not rec.get("gstin"):
            sets["recipient.address"] = ""
        await db[INVOICES].update_one({"_id": inv["_id"]}, {"$set": sets})
    if u.get("email"):  # Razorpay's copy of the payment can hold the email and phone
        for field in ("email", "contact"):
            key = f"payload.payload.payment.entity.{field}"
            val = u["email"] if field == "email" else u.get("phone")
            if val:
                await db[WEBHOOK_EVENTS].update_many({key: val}, {"$set": {key: ""}})
    await db[LINKEDIN_PACKS].delete_many({"_id": user_id})
    await db[FEATURE_GRANTS].delete_many({"_id": {"$regex": f":{user_id}$"}})
    from app.admin.team import erase_linked_admin

    out["admin_sign_ins_removed"] = await erase_linked_admin(db, user_id, tag)  # PR U2: their admin sign-in, if any
    await db[SESSIONS].delete_many({"user_id": user_id})
    await db[EMAIL_CODES].delete_many({"user_id": user_id})
    await db[ORG_STAFF].update_many(
        {"user_id": user_id},
        {
            "$set": {"status": "removed", "email": "", "email_lc": f"{tag}@deleted.invalid", "user_id": None},
            # Plan C (C5): my weekly readiness email choice; PR D: my departments, name and permission switches
            "$unset": {"readiness_weekly_off": "", "departments": "", "perms": "", "name": ""},
        },
    )
    await db[USERS].update_one(
        {"_id": user_id},
        {
            "$set": {
                "email": f"{tag}@deleted.invalid",
                "email_lc": f"{tag}@deleted.invalid",
                "name": "Deleted user",
                "phone": None,
                "password_hash": "",  # no password matches: nobody can sign in to it
                "referral_code": None,
                "target_role": "",
                "cities": "",
                "level": "",
                "notify": {},
                "ui": {},
                "signup_token_hash": None,
                "disabled_at": now(),
                "deleted_at": now(),
            },
            "$unset": {
                "google": "",  # the Google sign-in link (sub, email, name, picture)
                "admin_notes": "",  # the old Customers panel's team note (PR U1 keeps notes apart)
                "deletion": "",
                "auto_apply": "",
                "simple": "",
                "job_alert": "",
                "job_alert_ran_at": "",
                "job_alert_sent_day": "",
                "role_finder": "",
                "active_days": "",  # the last 7 days the person used the site (app/auth/sessions.mark_active)
                "setup": "",  # the quick-start answers and checklist skips (app/setup/store.py, checklist.py)
                "setup_reminders_off": "",
                "setup_reminded_at": "",
                "setup_checked_at": "",
                "verified_skills": "",
                "learn_nudges_off": "",
                "learn_nudged_at": "",
                "leaderboard_show": "",  # Leaderboards: "Hide me from leaderboards" and the consent words
                "leaderboard_consent": "",
                "progress_snap": "",
                "progress_emails_off": "",
                "progress_mailed_at": "",
                "job_search_default": "",  # the job search's saved Exclude default (app/jobs/saved_searches.py)
            },
        },
    )
    return out
