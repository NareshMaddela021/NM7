"""Plans a college assigns to its students (Plan C, C3: 14-day catch-up plans; C4 adds drive prep sprints to the same
collection with kind "sprint"). The rules (weakest skills, the 14 days, what counts as done) are in
app/college/atrisk_rules.py; staff endpoints are in app/college/atrisk.py.

  GET /api/me/readiness/plans   the signed-in student's own plans (active, and finished in the last 7 days), each with
                                its progress worked out now, and today's tasks for Daily practice

The student also sees them on Home, in "My readiness" (GET /api/me/readiness `plans`, app/college/readiness.py).

Collection readiness_plans, one per assignment:
  {_id, kind: "catchup" | "sprint", org_id, user_id, membership_id, group_id, title, skills: [skill], start, end (IST
   days, 14 days), days: [{n, day, daily: true, tasks: [{id, skill, type, ref?, course?, kind?, n?, title, path}]}],
   baseline: {overall, scores}, status: "active" | "stopped", created_by, created_at, updated_at, stopped_at?,
   version, demo?}
Progress is never stored: it is worked out from activity the student already does (lessons, practice, tests, Daily
practice), read only for the student's own records.

DPDP: purpose (help the student catch up, as their college asked; the college sees progress only while the student
shares with it), in the retention schedule (1 year after it was assigned, the owner can choose 90 days to 3 years),
erased with the account (app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py). The readiness reminder
log (readiness_reminders, app/college/atrisk.py) is kept, erased and exported here too.
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter

from app.auth.deps import CustomerAuth
from app.college import atrisk_rules as A
from app.core.db import (
    APTITUDE_ANSWERS,
    APTITUDE_TESTS,
    CODING_PROGRESS,
    DAILY_PROGRESS,
    DB,
    INTERVIEW_REVIEWS,
    JOB_PROFILES,
    LINKEDIN,
    MOCK_ATTEMPTS,
    ORGANIZATIONS,
    READINESS_PLANS,
    READINESS_REMINDERS,
    RESUMES,
    SKILL_ATTEMPTS,
)
from app.core.time import now
from app.seek import daily_rules as DR
from app.seek import points_rules as P
from app.trust import retention as RT

me = APIRouter(prefix="/api/me/readiness", tags=["job seekers"])

CHUNK = 100
RECENT_FINISHED_DAYS = 7  # a finished plan stays on the student's Home this long

RT.register(
    RT.DataType(
        "readiness_plans",
        "Plans from your college (14-day catch-up plans and drive prep sprints: tasks, dates, who assigned them)",
        365,
        90,
        1095,
        READINESS_PLANS,
        field="created_at",
        note="Deleted by the daily job 1 year after the plan was assigned, or with the account",
    )
)
RT.register(
    RT.DataType(
        "readiness_reminders",
        "Practice reminder emails from your college (which college, when, sent or not)",
        365,
        90,
        1095,
        READINESS_REMINDERS,
        field="created_at",
        note="Deleted by the daily job 1 year after the reminder, or with the account",
    )
)


def _chunks(ids: list[str]) -> list[list[str]]:
    return [ids[i : i + CHUNK] for i in range(0, len(ids), CHUNK)]


def _bank() -> dict[str, Any]:
    from app.seek.mock.engine import bank

    return bank()


def content() -> dict[str, Any]:
    """The nm7 content plans pick from: course lessons in order, practice pools, live aptitude topics."""
    from app.lessons import catalog as C

    b = _bank()
    pools = DR.pools(b)
    topics = [
        t["id"]
        for t in b.get("topics") or []
        if t.get("live") and t.get("group") in DR.APTITUDE_GROUPS and t["id"] != DR.PSEUDOCODE_TOPIC
    ]
    return {
        "lessons": {c: tuple(C.LESSONS.get(c, ())) for c in A.COURSE_NAME},
        "pools": {k: pools.get(k) or [] for k in ("coding", "sql", "basics")},
        "aptitude_topics": topics,
        "topic_order": {
            "coding": list(b.get("codingTopics") or []),
            "sql": list(b.get("sqlTopics") or []),
            "basics": list(b.get("basicsTopics") or []),
        },
    }


async def context(db, uid: str) -> dict[str, Any]:
    """What a plan for this student is built from: nm7 content minus what they already did."""
    from app.lessons import overrides as O

    ctx = content()
    from app.lessons import finished as F  # SCF-3: the SQL course's strict rule, the others their records

    ctx["lessons_done"] = set(await F.finished_map(db, uid))
    ctx["lessons_hidden"] = await O.hidden_ids(db)
    q = {"user_id": uid, "$or": [{"solved": True}, {"solved_at": {"$ne": None}}]}
    ctx["solved"] = {d["pid"] async for d in db[CODING_PROGRESS].find(q, {"pid": 1}) if d.get("pid")}
    coding_ids = {p["id"] for p in ctx["pools"]["coding"]} | {p["id"] for p in _bank().get("codingProblems") or []}
    ctx["new_coder"] = not (ctx["solved"] & coding_ids)
    cur = await db[APTITUDE_ANSWERS].aggregate(
        [
            {"$match": {"user_id": uid, "solved": True}},
            {"$group": {"_id": "$topic", "n": {"$sum": 1}}},
        ]
    )
    ctx["aptitude_solved"] = {r["_id"]: r["n"] async for r in cur if r.get("_id")}
    return ctx


def _day(v: Any) -> str | None:
    return P.ist_day(v) if isinstance(v, datetime) else None


async def activity(db, plans: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """{uid: facts} for these plans' students: lessons finished and problems solved (of the plans' tasks), right
    aptitude answers per topic per IST day, test / mock / skill check / self-review / resume / Job Profile / LinkedIn
    days, and the days their Daily practice set was all done. Read in a few queries per chunk of students."""
    if not plans:
        return {}
    since_day = min(p["start"] for p in plans)
    since, _ = DR.day_range(since_day)
    refs: dict[str, set[str]] = {}
    for p in plans:
        for d in p.get("days") or []:
            for t in d.get("tasks") or []:
                if t.get("type") in ("lesson", "problem") and t.get("ref"):
                    refs.setdefault(p["user_id"], set()).add(t["ref"])
    uids = list(dict.fromkeys(p["user_id"] for p in plans))
    out: dict[str, dict[str, Any]] = {
        u: {"lessons": set(), "solved": set(), "aptitude": {}, "events": {}, "daily": set()} for u in uids
    }

    def ev(uid: str, kind: str, when: Any) -> None:
        d = _day(when)
        if d and uid in out:
            out[uid]["events"].setdefault(kind, []).append(d)

    for part in _chunks(uids):
        inn = {"$in": part}
        wanted = list({r for u in part for r in refs.get(u, set())})
        if wanted:
            from app.lessons import finished as F  # SCF-3: the SQL course's strict rule, the others their records

            for u, ls in (await F.finished_sets(db, [u for u in part if refs.get(u)])).items():
                out[u]["lessons"] |= ls & refs[u]
            q = {"user_id": inn, "pid": {"$in": wanted}, "$or": [{"solved": True}, {"solved_at": {"$ne": None}}]}
            async for d in db[CODING_PROGRESS].find(q, {"user_id": 1, "pid": 1}):
                out[d["user_id"]]["solved"].add(d["pid"])
        cur = await db[APTITUDE_ANSWERS].aggregate(
            [
                {"$match": {"user_id": inn, "solved": True, "solved_at": {"$gte": since}}},
                {
                    "$group": {
                        "_id": {
                            "u": "$user_id",
                            "t": "$topic",
                            "d": {"$dateToString": {"format": "%Y-%m-%d", "date": "$solved_at", "timezone": "+05:30"}},
                        },
                        "n": {"$sum": 1},
                    }
                },
            ]
        )
        async for r in cur:
            k = r["_id"]
            topics = out[k["u"]]["aptitude"].setdefault(k.get("t") or "", {})
            topics[k["d"]] = topics.get(k["d"], 0) + r["n"]
        async for d in db[APTITUDE_TESTS].find(
            {"user_id": inn, "created_at": {"$gte": since}}, {"user_id": 1, "created_at": 1}
        ):
            ev(d["user_id"], "aptitude_test", d.get("created_at"))
        q = {"user_id": inn, "status": "finished", "finished_at": {"$gte": since}}
        async for d in db[MOCK_ATTEMPTS].find(q, {"user_id": 1, "finished_at": 1}):
            ev(d["user_id"], "mock_test", d.get("finished_at"))
        async for d in db[SKILL_ATTEMPTS].find(
            {"user_id": inn, "submitted_at": {"$gte": since}}, {"user_id": 1, "submitted_at": 1}
        ):
            ev(d["user_id"], "skill_check", d.get("submitted_at"))
        async for d in db[INTERVIEW_REVIEWS].find({"user_id": inn, "at": {"$gte": since}}, {"user_id": 1, "at": 1}):
            ev(d["user_id"], "self_review", d.get("at"))
        q = {"user_id": inn, "tailored_from": None, "updated_at": {"$gte": since}}
        async for d in db[RESUMES].find(q, {"user_id": 1, "updated_at": 1}):
            ev(d["user_id"], "resume", d.get("updated_at"))
        async for d in db[JOB_PROFILES].find({"_id": inn, "updated_at": {"$gte": since}}, {"updated_at": 1}):
            ev(d["_id"], "profile", d.get("updated_at"))
        async for d in db[LINKEDIN].find({"_id": inn, "updated_at": {"$gte": since}}, {"updated_at": 1}):
            ev(d["_id"], "linkedin", d.get("updated_at"))
        q = {"user_id": inn, "day": {"$gte": since_day}, "complete": True}
        async for d in db[DAILY_PROGRESS].find(q, {"user_id": 1, "day": 1}):
            out[d["user_id"]]["daily"].add(d["day"])
    return out


async def with_progress(
    db, plans: list[dict[str, Any]], today: str | None = None
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """[(plan, progress)] for these plans (progress from the students' own activity, worked out now)."""
    day = today or P.ist_day(now())
    facts = await activity(db, plans)
    return [(p, A.progress(p, facts.get(p["user_id"], {}), day)) for p in plans]


def active_q(today: str, kind: str | None = None) -> dict[str, Any]:
    q: dict[str, Any] = {"status": "active", "end": {"$gte": today}}
    if kind:
        q["kind"] = kind
    return q


async def latest_plans(db, org_id: str, uids: list[str], today: str) -> dict[str, dict[str, Any]]:
    """{uid: the newest plan this college assigned that is active or finished in the last 7 days} (only uids that
    came from consenting_students)."""
    out: dict[str, dict[str, Any]] = {}
    for part in _chunks(uids):
        q = {
            "org_id": org_id,
            "user_id": {"$in": part},
            "status": "active",
            "end": {"$gte": P.shift(today, -RECENT_FINISHED_DAYS)},
        }
        async for p in db[READINESS_PLANS].find(q).sort("created_at", 1):
            out[p["user_id"]] = p
    return out


async def student_plans(db, uid: str, today: str | None = None) -> list[dict[str, Any]]:
    """The student's own plans (active, or finished in the last 7 days), newest first, with progress and the
    college's name."""
    day = today or P.ist_day(now())
    q = {"user_id": uid, "status": "active", "end": {"$gte": P.shift(day, -RECENT_FINISHED_DAYS)}}
    plans = await db[READINESS_PLANS].find(q).sort("created_at", -1).to_list(20)
    if not plans:
        return []
    names = {
        o["_id"]: o.get("name") or ""
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": list({p["org_id"] for p in plans})}}, {"name": 1})
    }
    return [A.plan_view(p, prog, names.get(p["org_id"], "")) for p, prog in await with_progress(db, plans, day)]


@me.get("/plans")
async def my_plans(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    day = P.ist_day(now())
    plans = await student_plans(db, auth.user.id, day)
    today = []
    for v in plans:
        d = A.today_tasks(v, day) if v["status"] == "active" else None
        if d:
            today.append({"planId": v["id"], "title": v["title"], "from": v.get("from", ""), **d})
    return {"today": day, "plans": plans, "todayTasks": today}


# ---------- DPDP ----------


def _plain(d: dict[str, Any], drop: tuple[str, ...]) -> dict[str, Any]:
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in d.items() if k not in drop}


async def export(db, uid: str) -> dict[str, list[dict[str, Any]]]:
    """For "Download my data": every plan assigned to me and every readiness reminder sent to me, oldest first."""
    plans = [
        _plain(p, ("user_id", "created_by"))
        async for p in db[READINESS_PLANS].find({"user_id": uid}).sort("created_at", 1)
    ]
    rems = [
        _plain(r, ("user_id", "by", "claim"))
        async for r in db[READINESS_REMINDERS].find({"user_id": uid}).sort("created_at", 1)
    ]
    return {"plans": plans, "reminders": rems}


async def erase(db, uid: str) -> dict[str, int]:
    return {
        "readiness_plans": (await db[READINESS_PLANS].delete_many({"user_id": uid})).deleted_count,
        "readiness_reminders": (await db[READINESS_REMINDERS].delete_many({"user_id": uid})).deleted_count,
    }
