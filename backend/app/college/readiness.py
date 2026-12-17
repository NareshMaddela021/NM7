"""College placement readiness (Plan C, C1): the score engine, the daily snapshot job, the student's own card and the
consent-filtered service the college Dashboard's readiness endpoints (C2 onwards) call. The rules (sources, recency
weighting, thresholds, bands) are in app/college/readiness_rules.py.

  GET /api/me/readiness   the signed-in student's own readiness, worked out now: five skill scores, Overall, points
                          (total, this week), activity streak, where points came from, whether a college can see it
                          (and which), the plans area (drive prep sprints, C4) and `courses`, the nm7 courses my
                          college gave me with a deadline (PR L4, app/college/course_assign.py)

Service functions for later PRs (every one starts from the server-side Scope, app/orgs/scope.py):
  consenting_students(db, scope, group_ids)        the college's students who may be shown: the SAME rule as the
                                                   college Dashboard (active, consented, not rejected, account not
                                                   disabled), one row per person: {id, user_id, group_id, group, name,
                                                   roll, branch}
  college_readiness(db, scope, group_ids, day)     those students, each with their latest snapshot on or before `day`
                                                   (snapshot_view shape, or None when no snapshot yet)
  readiness_history(db, scope, start, end, group_ids)   {user_id: [snapshot_view, ...]} for the trend (only those
                                                   students; days start..end, IST, both included)
  compute(db, uids, at)                            {uid: result} worked out now (rules.view() gives the JSON)

Daily job (`daily_if_due`, from the automation pass): once per IST day, under the heavy lease, one snapshot per student
per day for every student who is an active, consenting member of a college or institute (demo colleges are left out:
their snapshots are seeded by app/orgs/demo.py). Batches of CHUNK people, at most CAP people per pass; a pass that
stops early is continued by the next one (people with today's snapshot are skipped), then the day is marked done.

Collection readiness_days, _id = user:IST day: {user_id, day, scores: {aptitude, coding, sql, resume, interview}
(0-100 or null), overall (0-100 or null), points: {total, week}, streak, sources: {source: points}, version,
created_at}. No organization is stored on a snapshot: who may see it is decided at read time by the consent rule.

DPDP: purpose (show the student their placement readiness; show their college only while they share with it), in the
retention schedule (1 year after the day, the owner can choose 90 days to 3 years), erased with the account
(app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py).
"""

import logging
from datetime import datetime, timedelta
from functools import cache
from typing import Any

from fastapi import APIRouter

from app.auth.deps import CustomerAuth
from app.college import readiness_rules as R
from app.college.common import scoped_groups
from app.college.course_assign_rules import EXAM_COLLECTION, exam_result
from app.core.db import (
    APTITUDE_ANSWERS,
    APTITUDE_TESTS,
    CODING_PROGRESS,
    CONTEST_ENTRIES,
    CONTESTS,
    COURSE_QUIZZES,
    DB,
    INTERVIEW_REVIEWS,
    JOB_MATCHES,
    JOB_PROFILES,
    LESSON_STEPS,
    LINKEDIN,
    LOCKS,
    MEMBERSHIPS,
    MOCK_ATTEMPTS,
    ORGANIZATIONS,
    READINESS_DAYS,
    RESUMES,
    SKILL_ATTEMPTS,
    TEST_HALL_ATTEMPTS,
    USERS,
)
from app.core.time import now
from app.orgs.scope import Scope
from app.seek import points
from app.seek import points_rules as P
from app.trust import retention as RT

log = logging.getLogger("nm7.readiness")

me = APIRouter(prefix="/api/me/readiness", tags=["job seekers"])

COLLEGE_TYPES = ("college", "institute")
CHUNK = 100
CAP = 3000  # people per pass; the next pass continues
MARK = "readiness_daily"  # the LOCKS row that says which IST day is done
SHARE_Q = {"left_at": None, "consent.given": True, "approval": {"$ne": "rejected"}}  # the college Dashboard's rule
QUIZ_COURSES = {"aptitude": "aptitude_quizzes", "dsa": "dsa_quizzes", "sql": "sql_quizzes"}

RT.register(
    RT.DataType(
        "readiness_days",
        "Placement readiness (one daily record: five skill scores, overall, points, streak)",
        365,
        90,
        1095,
        READINESS_DAYS,
        field="created_at",
        note="Deleted by the daily job 1 year after the day, or with the account",
    )
)


def _chunks(ids: list[str]) -> list[list[str]]:
    return [ids[i : i + CHUNK] for i in range(0, len(ids), CHUNK)]


@cache
def _kinds() -> dict[str, str]:
    """{problem id: "coding" | "sql" | "basics"} from the server's question bank."""
    from app.seek.mock.engine import bank

    b = bank()
    out = {p["id"]: "coding" for p in b["codingProblems"]}
    out.update({p["id"]: "sql" for p in b["sqlProblems"]})
    out.update({p["id"]: "basics" for p in b["basicsProblems"]})
    return out


async def _by_user(db, coll: str, q: dict[str, Any], proj: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    async for d in db[coll].find(q, proj):
        out.setdefault(d["user_id"], []).append(d)
    return out


async def _aptitude_buckets(db, uids: list[str], cutoff: datetime) -> dict[str, list[dict[str, Any]]]:
    """{uid: [{recent, n, sum}]}: aptitude answers added up in Mongo (there can be thousands per person)."""
    value = {"$cond": [{"$ne": ["$solved", True]}, 0,
                       {"$cond": [{"$and": [{"$ne": ["$solved_at", None]}, {"$eq": ["$solved_at", "$started_at"]}]},
                                  100, 50]}]}  # fmt: skip
    recent = {"$gte": [{"$ifNull": ["$updated_at", {"$ifNull": ["$solved_at", "$started_at"]}]}, cutoff]}
    out: dict[str, list[dict[str, Any]]] = {}
    cur = await db[APTITUDE_ANSWERS].aggregate([
        {"$match": {"user_id": {"$in": uids}}},
        {"$group": {"_id": {"u": "$user_id", "r": recent}, "n": {"$sum": 1}, "sum": {"$sum": value}}},
    ])  # fmt: skip
    async for r in cur:
        out.setdefault(r["_id"]["u"], []).append({"recent": bool(r["_id"]["r"]), "n": r["n"], "sum": r["sum"]})
    return out


async def _shared_resume_keys(db, uids: list[str]) -> dict[str, str]:
    """{uid: the resume key shared with a college} (the latest membership that shares one)."""
    out: dict[str, str] = {}
    q = {"user_id": {"$in": uids}, **SHARE_Q, "resume_id": {"$ne": None}}
    async for m in db[MEMBERSHIPS].find(q, {"user_id": 1, "resume_id": 1}).sort("joined_at", 1):
        out[m["user_id"]] = m["resume_id"]
    return out


async def _ats(db, uids: list[str]) -> dict[str, int]:
    """{uid: ATS score} of the resume shared with the college, else the active resume, else the latest one."""
    from app.orgs.ats import ats_score

    shared = await _shared_resume_keys(db, uids)
    best: dict[str, tuple[int, float, dict[str, Any]]] = {}
    proj = {"user_id": 1, "key": 1, "active": 1, "updated_at": 1, "data": 1}
    async for r in db[RESUMES].find({"user_id": {"$in": uids}, "tailored_from": None}, proj):
        uid = r["user_id"]
        rank = 2 if shared.get(uid) == r.get("key") else 1 if r.get("active") else 0
        when = r["updated_at"].timestamp() if isinstance(r.get("updated_at"), datetime) else 0.0
        cur = best.get(uid)
        if not cur or (rank, when) > (cur[0], cur[1]):
            best[uid] = (rank, when, r.get("data") or {})
    out = {}
    for uid, (_, _, data) in best.items():
        try:
            out[uid] = int(ats_score(data)["score"])
        except Exception:  # a malformed resume never stops the others
            log.exception("readiness: ATS score failed for one resume")
    return out


async def inputs(db, uids: list[str], at: datetime) -> dict[str, dict[str, dict[str, list[R.Item]]]]:
    """{uid: {skill: {source: [Item]}}} for these people, read in a few queries per chunk."""
    out: dict[str, dict[str, dict[str, list[R.Item]]]] = {u: {k: {} for k in R.SKILLS} for u in uids}
    kinds = _kinds()
    cutoff = at - timedelta(days=R.RECENT_DAYS)
    for part in _chunks(uids):
        inn = {"$in": part}
        apt = await _aptitude_buckets(db, part, cutoff)
        tests = await _by_user(
            db, APTITUDE_TESTS, {"user_id": inn}, {"user_id": 1, "right": 1, "total": 1, "created_at": 1}
        )
        mocks = await _by_user(
            db,
            MOCK_ATTEMPTS,
            {"user_id": inn, "status": "finished"},
            {"user_id": 1, "status": 1, "summary.pct": 1, "finished_at": 1, "created_at": 1},
        )
        quizzes = await _by_user(db, COURSE_QUIZZES, {"user_id": inn, "course": {"$in": list(QUIZ_COURSES)}},
                                 {"user_id": 1, "course": 1, "best": 1, "updated_at": 1, "created_at": 1})  # fmt: skip
        tried = {"user_id": inn, "$or": [{"submissions.0": {"$exists": True}}, {"solved_at": {"$ne": None}}]}
        probs = await _by_user(db, CODING_PROGRESS, tried, {"user_id": 1, "pid": 1, "solved_at": 1, "started_at": 1,
                                                            "updated_at": 1, "saw_solution_at": 1})  # fmt: skip
        entries = await _by_user(
            db,
            CONTEST_ENTRIES,
            {"user_id": inn, "disqualified": {"$ne": True}},
            {"user_id": 1, "contest_id": 1, "rank": 1, "disqualified": 1, "created_at": 1},
        )
        cids = list({e["contest_id"] for es in entries.values() for e in es if e.get("contest_id")})
        contests = {c["_id"]: c async for c in db[CONTESTS].find({"_id": {"$in": cids}},
                                                                 {"kind": 1, "source": 1, "ranked": 1})}  # fmt: skip
        matches = await _by_user(db, JOB_MATCHES, {"user_id": inn, "interview.practised": {"$exists": True}},
                                 {"user_id": 1, "interview.practised": 1})  # fmt: skip
        users = {u["_id"]: u async for u in db[USERS].find({"_id": inn}, {"simple.practised": 1})}
        checks = await _by_user(db, SKILL_ATTEMPTS, {"user_id": inn, "submitted_at": {"$ne": None}},
                                {"user_id": 1, "score": 1, "submitted_at": 1})  # fmt: skip
        college_tests = await _by_user(db, TEST_HALL_ATTEMPTS, {"user_id": inn, "status": "submitted"},
                                       {"user_id": 1, "result.sections": 1, "finished_at": 1})  # fmt: skip
        reviews = await _by_user(db, INTERVIEW_REVIEWS, {"user_id": inn}, {"user_id": 1, "at": 1, "created_at": 1})
        profiles = {d["_id"]: d async for d in db[JOB_PROFILES].find({"_id": inn}, {"data": 1})}
        linkedin = {d["_id"]: d async for d in db[LINKEDIN].find({"_id": inn}, {"result.score": 1})}  # the score only
        ats = await _ats(db, part)
        # L4: the 6-step lessons' Quiz and Assignment results, and the course exam (L3) through its one adapter
        step_proj = {"user_id": 1, "lesson": 1, "course": 1, "quiz": 1, "assignment": 1, "updated_at": 1,
                     "created_at": 1}  # fmt: skip
        steps = await _by_user(db, LESSON_STEPS, {"user_id": inn}, step_proj)
        exams: dict[str, list[dict[str, Any]]] = {}
        async for d in db[EXAM_COLLECTION].find({"user_id": inn}):
            if r := exam_result(d):
                exams.setdefault(d["user_id"], []).append(r)
        for uid in part:
            s = out[uid]
            q = quizzes.get(uid, [])
            p = probs.get(uid, [])
            e = entries.get(uid, [])
            s["aptitude"] = {
                "aptitude_practice": R.bucket_items(apt.get(uid, []), at),
                "aptitude_tests": R.aptitude_test_items(tests.get(uid, [])),
                "mock_tests": R.mock_items(mocks.get(uid, [])),
                "aptitude_quizzes": R.quiz_items(q, "aptitude"),
                "aptitude_contests": R.contest_items(e, contests, "aptitude"),
                "college_tests": R.college_test_items(college_tests.get(uid, []), "aptitude"),
                "course_lessons": R.lesson_step_items(steps.get(uid, []), "aptitude"),
                "course_exams": R.exam_items(exams.get(uid, []), "aptitude"),
            }
            s["coding"] = {
                "coding_practice": R.problem_items(p, kinds, "coding"),
                "basics_practice": R.problem_items(p, kinds, "basics"),
                "dsa_quizzes": R.quiz_items(q, "dsa"),
                "coding_contests": R.contest_items(e, contests, "coding"),
                "college_tests": R.college_test_items(college_tests.get(uid, []), "coding"),
                "course_lessons": R.lesson_step_items(steps.get(uid, []), "coding"),
                "course_exams": R.exam_items(exams.get(uid, []), "coding"),
            }
            s["sql"] = {
                "sql_practice": R.problem_items(p, kinds, "sql"),
                "sql_quizzes": R.quiz_items(q, "sql"),
                "sql_contests": R.contest_items(e, contests, "sql"),
                "college_tests": R.college_test_items(college_tests.get(uid, []), "sql"),
                "course_lessons": R.lesson_step_items(steps.get(uid, []), "sql"),
                "course_exams": R.exam_items(exams.get(uid, []), "sql"),
            }
            li = (linkedin.get(uid) or {}).get("result")
            li_score = li.get("score") if isinstance(li, dict) and isinstance(li.get("score"), int | float) else None
            s["resume"] = R.resume_items(ats.get(uid), R.profile_pct((profiles.get(uid) or {}).get("data")), li_score)
            s["interview"] = {
                "interview_practice": R.interview_items(matches.get(uid, []), users.get(uid)),
                "skill_checks": R.skill_check_items(checks.get(uid, [])),
                "interview_reviews": R.review_items(reviews.get(uid, [])),
            }
    return out


async def compute(db, uids: list[str], at: datetime | None = None) -> dict[str, dict[str, Any]]:
    """{uid: {skills, overall, points}} worked out now from the stored records."""
    t = at or now()
    today = P.ist_day(t)
    ins = await inputs(db, uids, t)
    out = {}
    for part in _chunks(uids):
        rows = await points.rows_by_user(db, part)
        for uid in part:
            out[uid] = {**R.readiness(ins[uid], t), "points": R.points_summary(rows.get(uid, {}), today)}
    return out


# ---------- who may be shown to a college ----------


async def consenting_students(db, scope: Scope, group_ids: list[str] | None = None) -> list[dict[str, Any]]:
    """The scope's students a college may see: the college Dashboard's consent rule, one row per person. The only
    door later endpoints use to pick people."""
    from app.college.practice import members

    groups = await scoped_groups(db, scope, group_ids)
    rows = await members(db, groups)  # active + consented + not rejected, one per person (practice_rules.consented)
    if not rows:
        return []
    # and the account is there and not disabled (as on the college Dashboard)
    ok = {u["_id"] async for u in db[USERS].find({"_id": {"$in": [r["user_id"] for r in rows]}, "disabled_at": None},
                                                {"_id": 1})}  # fmt: skip
    from app.orgs import coord

    return coord.limit_rows(scope, [r for r in rows if r["user_id"] in ok])  # PR D: a coordinator's departments only


async def latest_snapshots(db, uids: list[str], day: str) -> dict[str, dict[str, Any]]:
    """{uid: the latest stored snapshot on or before `day`} (people without one are left out)."""
    out: dict[str, dict[str, Any]] = {}
    for part in _chunks(uids):
        cur = await db[READINESS_DAYS].aggregate([
            {"$match": {"user_id": {"$in": part}, "day": {"$lte": day}}},
            {"$sort": {"day": -1}},
            {"$group": {"_id": "$user_id", "doc": {"$first": "$$ROOT"}}},
        ])  # fmt: skip
        async for r in cur:
            out[r["_id"]] = r["doc"]
    return out


async def college_readiness(db, scope: Scope, group_ids: list[str] | None = None, day: str | None = None
                            ) -> list[dict[str, Any]]:  # fmt: skip
    """Consenting students only, each with `readiness` (snapshot_view of their latest snapshot, or None)."""
    people = await consenting_students(db, scope, group_ids)
    snaps = await latest_snapshots(db, [p["user_id"] for p in people], day or P.ist_day(now()))
    return [{**p, "readiness": R.snapshot_view(snaps[p["user_id"]]) if p["user_id"] in snaps else None} for p in people]


async def readiness_history(db, scope: Scope, start: str, end: str, group_ids: list[str] | None = None
                            ) -> dict[str, list[dict[str, Any]]]:  # fmt: skip
    """{uid: [snapshot_view, ...] oldest first} for consenting students only, IST days start..end."""
    uids = [p["user_id"] for p in await consenting_students(db, scope, group_ids)]
    docs = await snapshots_between(db, uids, start, end)
    return {u: [R.snapshot_view(d) for d in ds] for u, ds in docs.items()}


async def snapshots_between(db, uids: list[str], start: str, end: str) -> dict[str, list[dict[str, Any]]]:
    """{uid: [stored snapshot, ...] oldest first}, IST days start..end (low level: only pass uids that came from
    consenting_students)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for part in _chunks(uids):
        q = {"user_id": {"$in": part}, "day": {"$gte": start, "$lte": end}}
        async for d in db[READINESS_DAYS].find(q).sort("day", 1):
            out.setdefault(d["user_id"], []).append(d)
    return out


# ---------- the daily job ----------


async def population(db) -> list[str]:
    """Everyone who shares with a (non-demo) college or institute right now, by the college Dashboard's rule."""
    orgs = [
        o["_id"]
        async for o in db[ORGANIZATIONS].find({"type": {"$in": list(COLLEGE_TYPES)}, "demo": {"$ne": True}}, {"_id": 1})
    ]
    if not orgs:
        return []
    uids = sorted(
        {m["user_id"] async for m in db[MEMBERSHIPS].find({"org_id": {"$in": orgs}, **SHARE_Q}, {"user_id": 1})}
    )
    ok: set[str] = set()
    for part in _chunks(uids):
        ok |= {u["_id"] async for u in db[USERS].find({"_id": {"$in": part}, "disabled_at": None}, {"_id": 1})}
    return [u for u in uids if u in ok]


async def snapshot(db, uids: list[str], at: datetime | None = None) -> int:
    """Writes today's snapshot for these people (replacing today's, if any). Returns how many."""
    t = at or now()
    day = P.ist_day(t)
    n = 0
    for part in _chunks(uids):
        res = await compute(db, part, t)
        for uid in part:
            doc = R.snapshot_doc(uid, day, res[uid], t)
            await db[READINESS_DAYS].replace_one({"_id": doc["_id"]}, doc, upsert=True)
            n += 1
    return n


async def daily_if_due(db, at: datetime | None = None, cap: int = CAP) -> int:
    """Once per IST day: today's snapshot for every sharing student (heavy lease, at most `cap` a pass)."""
    from app.core.heavy import heavy_or_skip

    t = at or now()
    day = P.ist_day(t)
    if await db[LOCKS].find_one({"_id": MARK, "day": day}, {"_id": 1}):
        return 0
    async with heavy_or_skip(db) as ok:
        if not ok:
            return 0
        people = await population(db)
        done: set[str] = set()
        for part in _chunks(people):
            ids = [f"{u}:{day}" for u in part]
            done |= {d["user_id"] async for d in db[READINESS_DAYS].find({"_id": {"$in": ids}}, {"user_id": 1})}
        todo = [u for u in people if u not in done]
        n = await snapshot(db, todo[:cap], t)
        if len(todo) <= cap:
            await db[LOCKS].update_one(
                {"_id": MARK}, {"$set": {"day": day, "at": t, "people": len(people)}}, upsert=True
            )
    log.info("readiness: %d snapshots for %s (%d still to do)", n, day, max(0, len(todo) - cap))
    return n


# ---------- the student's own card ----------


async def sharing_colleges(db, uid: str) -> list[str]:
    """Names of the colleges this student shares with now (the same rule a college's view uses)."""
    mids = [m async for m in db[MEMBERSHIPS].find({"user_id": uid, **SHARE_Q}, {"org_id": 1})]
    if not mids:
        return []
    q = {"_id": {"$in": list({m["org_id"] for m in mids})}, "type": {"$in": list(COLLEGE_TYPES)}}
    return sorted({o.get("name") or "" async for o in db[ORGANIZATIONS].find(q, {"name": 1})} - {""})


async def _demo_snapshot(db, user) -> dict[str, Any] | None:
    """The latest seeded snapshot of a demo student (None for everyone else, and for demo people without one)."""
    if not user.demo:
        return None
    d = await db[READINESS_DAYS].find_one({"user_id": user.id, "demo": True}, sort=[("day", -1)])
    if not d:
        return None
    v = R.snapshot_view(d)
    v.pop("day", None)
    v["streak"]["best"] = v["streak"]["current"]
    return v


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    from app.college import course_assign, sprints

    uid = auth.user.id
    colleges = await sharing_colleges(db, uid)
    from app.college import plans

    # D3: a demo college's made-up student shows the seeded snapshot (app/orgs/demo_story.py), so the student's card
    # and what the demo college sees for them agree; everyone real is worked out now from their own records
    snap = await _demo_snapshot(db, auth.user)
    view = snap if snap is not None else R.view((await compute(db, [uid]))[uid])
    return {
        **view,
        "today": P.ist_day(now()),
        "sharing": {"shared": bool(colleges), "colleges": colleges},
        "plans": await plans.student_plans(db, uid)
        + await sprints.my_plans(db, uid),  # plans from my college: C3 catch-up plans, C4 drive prep sprints
        "courses": (await course_assign.my_courses(db, uid))["courses"],  # PR L4: courses my college gave me
        "rules": R.RULES,
    }


# ---------- DPDP ----------


async def export(db, uid: str) -> list[dict[str, Any]]:
    """For "Download my data": every stored daily snapshot, oldest first."""
    out = []
    async for d in db[READINESS_DAYS].find({"user_id": uid}).sort("day", 1):
        out.append(
            {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in d.items() if k not in ("_id", "user_id")}
        )
    return out


async def erase(db, uid: str) -> dict[str, int]:
    return {"readiness_days": (await db[READINESS_DAYS].delete_many({"user_id": uid})).deleted_count}
