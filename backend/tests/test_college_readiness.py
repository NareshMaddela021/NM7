"""College placement readiness (Plan C, C1; needs MongoDB, runs in CI): the consent filter the college endpoints use
(students who stopped sharing, left or were rejected never appear), the daily snapshot job (one per student per day,
only students who share with a college, demo colleges left alone), the student's own card (GET /api/me/readiness),
Download my data, erase with the account, the retention schedule and the demo college's seeded snapshots.
Made-up people and data only."""

from datetime import timedelta

import pytest

from app.college import readiness as RD
from app.college import readiness_rules as R
from app.core.db import (
    APTITUDE_ANSWERS,
    CODING_PROGRESS,
    COURSE_QUIZZES,
    LOCKS,
    MEMBERSHIPS,
    MOCK_ATTEMPTS,
    POINTS_DAYS,
    READINESS_DAYS,
    SKILL_ATTEMPTS,
    USERS,
)
from app.core.time import now
from app.me.erase import erase_user_data
from app.orgs import demo as college_demo
from app.orgs.scope import Scope
from app.seek import points_rules as P
from app.seek.mock.engine import bank
from app.trust import retention as RT
from tests.test_college_drives import students
from tests.test_orgs import setup_group


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def uid_of(db, mid):
    return (await db[MEMBERSHIPS].find_one({"_id": mid}))["user_id"]


async def practise(db, uid, *, answers=12, coding=6, sql=0, mock=None, quiz=None, check=None):
    """Made-up practice records for one student, all from today."""
    t = now()
    b = bank()
    for i in range(answers):
        await db[APTITUDE_ANSWERS].insert_one(
            {
                "_id": f"{uid}:q{i}",
                "user_id": uid,
                "qid": f"q{i}",
                "topic": "time-work",
                "solved": True,
                "started_at": t,
                "solved_at": t,
                "updated_at": t,
            }
        )
    for kind, n in (("codingProblems", coding), ("sqlProblems", sql)):
        for p in b[kind][:n]:
            await db[CODING_PROGRESS].insert_one({"_id": f"{uid}:{p['id']}", "user_id": uid, "pid": p["id"],
                                                  "started_at": t, "solved_at": t, "updated_at": t})  # fmt: skip
    if mock is not None:
        await db[MOCK_ATTEMPTS].insert_one({"user_id": uid, "test_id": "tcs-nqt", "status": "finished",
                                            "summary": {"pct": mock}, "finished_at": t, "created_at": t})  # fmt: skip
    if quiz is not None:
        await db[COURSE_QUIZZES].insert_one({"_id": f"{uid}:sql-q1", "user_id": uid, "course": "sql", "quiz": "sql-q1",
                                             "best": quiz, "updated_at": t, "created_at": t})  # fmt: skip
    if check is not None:
        await db[SKILL_ATTEMPTS].insert_one({"user_id": uid, "skill": "SQL", "score": check, "submitted_at": t,
                                             "started_at": t})  # fmt: skip
    day = P.ist_day(t)
    await db[POINTS_DAYS].insert_one(
        {
            "_id": f"{uid}:{day}",
            "user_id": uid,
            "day": day,
            "points": 50,
            "count": 4,
            "n": {"coding": 2, "mcq": 2},
            "p": {"coding": 40, "mcq": 10},
            "updated_at": t,
        }
    )


async def college(owner, make_client, outbox, db):
    """A college with 5 members: u0 and u1 share, u2 stopped sharing, u3 left, u4 was rejected."""
    org, g = await setup_group(owner)
    people = await students(make_client, outbox, 5)
    uids = [await uid_of(db, mid) for _, mid in people]
    await db[MEMBERSHIPS].update_one({"_id": people[2][1]}, {"$set": {"consent.given": False}})
    r = await people[3][0].post(f"/api/me/groups/{people[3][1]}/leave")
    assert r.status_code == 204, r.text
    await db[MEMBERSHIPS].update_one({"_id": people[4][1]}, {"$set": {"approval": "rejected"}})
    return org, g, people, uids


async def test_college_service_shows_only_students_who_share(owner, make_client, outbox, db):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    day = P.ist_day(now())
    for u in uids:  # everyone has a snapshot: the filter, not missing data, keeps the others out
        await db[READINESS_DAYS].insert_one({"_id": f"{u}:{day}", "user_id": u, "day": day,
                                             "scores": {k: 70 for k in R.SKILLS}, "overall": 70,
                                             "points": {"total": 10, "week": 5}, "streak": 1, "sources": {},
                                             "version": 1, "created_at": now()})  # fmt: skip
    scope = Scope(actor_id="staff-1", role="owner", org_id=org["id"])
    rows = await RD.consenting_students(db, scope)
    assert sorted(r["user_id"] for r in rows) == sorted(uids[:2])
    got = await RD.college_readiness(db, scope)
    assert sorted(r["user_id"] for r in got) == sorted(uids[:2])
    assert all(r["readiness"]["overall"]["score"] == 70 for r in got)
    hist = await RD.readiness_history(db, scope, P.shift(day, -56), day)
    assert sorted(hist) == sorted(uids[:2])
    # a disabled account drops out too, as on the college Dashboard
    await db[USERS].update_one({"_id": uids[1]}, {"$set": {"disabled_at": now()}})
    assert [r["user_id"] for r in await RD.college_readiness(db, scope)] == [uids[0]]
    # a coordinator limited to other groups sees nobody here
    assert await RD.consenting_students(db, Scope(actor_id="c", role="coordinator", org_id=org["id"],
                                                  group_ids=[])) == []  # fmt: skip
    # another organization's scope never sees these students
    assert await RD.college_readiness(db, Scope(actor_id="x", role="owner", org_id="some-other-org")) == []


async def test_daily_job_one_snapshot_per_sharing_student_per_day(owner, make_client, outbox, db):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    for u in uids:
        await practise(db, u, answers=12, coding=6, sql=6, mock=70, quiz=4, check=80)
    t = now()
    n = await RD.daily_if_due(db, t)
    assert n == 2
    day = P.ist_day(t)
    snaps = {d["user_id"]: d async for d in db[READINESS_DAYS].find({})}
    assert sorted(snaps) == sorted(uids[:2])  # not the ones who stopped sharing, left or were rejected
    s = snaps[uids[0]]
    assert s["_id"] == f"{uids[0]}:{day}" and s["day"] == day and s["version"] == R.VERSION
    assert set(s["scores"]) == set(R.SKILLS)
    assert s["scores"]["aptitude"] is not None and s["scores"]["coding"] is not None and s["scores"]["sql"] is not None
    assert s["scores"]["interview"] is not None  # a skill check is 3 units: enough
    assert s["overall"] is not None
    assert s["points"] == {"total": 50, "week": 50} and s["streak"] == 1 and s["sources"] == {"coding": 40, "mcq": 10}
    assert "org_id" not in s
    # the same day again: nothing new; the day is marked done
    assert await RD.daily_if_due(db, t) == 0
    assert (await db[LOCKS].find_one({"_id": RD.MARK}))["day"] == day
    # the next day: a second snapshot each, the first one kept (history for the trend)
    assert await RD.daily_if_due(db, t + timedelta(days=1)) == 2
    assert await db[READINESS_DAYS].count_documents({"user_id": uids[0]}) == 2


async def test_daily_job_continues_a_capped_pass_and_skips_demo_colleges(owner, make_client, outbox, db):
    from app.core.db import ORGANIZATIONS

    org, g, people, uids = await college(owner, make_client, outbox, db)
    t = now()
    assert await RD.daily_if_due(db, t, cap=1) == 1  # one person, the day not marked done yet
    assert not await db[LOCKS].find_one({"_id": RD.MARK, "day": P.ist_day(t)})
    assert await RD.daily_if_due(db, t, cap=1) == 1  # the next pass does the other one
    assert await RD.daily_if_due(db, t, cap=1) == 0
    assert await db[READINESS_DAYS].count_documents({}) == 2
    await db[ORGANIZATIONS].update_one({"_id": org["id"]}, {"$set": {"demo": True}})
    assert await RD.population(db) == []


async def test_my_readiness_card_says_whether_the_college_can_see_it(owner, make_client, outbox, db):
    org, g, people, uids = await college(owner, make_client, outbox, db)
    c, mid = people[0]
    await practise(db, uids[0], answers=12, coding=6, mock=70)
    r = await c.get("/api/me/readiness")
    assert r.status_code == 200, r.text
    d = r.json()
    assert [s["key"] for s in d["skills"]] == list(R.SKILLS)
    by = {s["key"]: s for s in d["skills"]}
    assert by["aptitude"]["score"] is not None and by["sql"]["score"] is None
    assert by["sql"]["label"] == "Not enough data yet"
    assert d["points"] == {"total": 50, "week": 50} and d["streak"]["current"] == 1
    assert d["sources"] == [{"source": "coding", "points": 40}, {"source": "mcq", "points": 10}]
    assert d["sharing"] == {"shared": True, "colleges": ["JNTU Anantapur"]}
    assert d["plans"] == [] and d["rules"]["recentDays"] == 60
    # the card shows what the college sees: the same numbers as a snapshot taken now
    await RD.snapshot(db, [uids[0]])
    scope = Scope(actor_id="staff-1", role="owner", org_id=org["id"])
    seen = next(x for x in await RD.college_readiness(db, scope) if x["user_id"] == uids[0])["readiness"]
    assert seen["skills"] == d["skills"] and seen["overall"] == d["overall"] and seen["points"] == d["points"]
    # stopped sharing: the card says the college cannot see it
    d2 = (await people[2][0].get("/api/me/readiness")).json()
    assert d2["sharing"] == {"shared": False, "colleges": []}
    assert (await make_client().get("/api/me/readiness")).status_code == 401


async def test_download_my_data_erase_and_retention(owner, make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    org, g, people, uids = await college(owner, make_client, outbox, db)
    c, _ = people[0]
    await practise(db, uids[0])
    await RD.snapshot(db, [uids[0], uids[1]])
    exp = (await c.get("/api/me/data-export")).json()["placementReadiness"]
    assert len(exp) == 1 and exp[0]["day"] == P.ist_day(now()) and set(exp[0]["scores"]) == set(R.SKILLS)
    assert "user_id" not in exp[0]
    keys = {x["key"] for x in await RT.schedule(db)}
    assert "readiness_days" in keys
    dt = RT.TYPES["readiness_days"]
    assert dt.collection == READINESS_DAYS and dt.days == 365 and dt.note
    out = await erase_user_data(db, uids[0])
    assert out["readiness_days"] == 1
    assert await db[READINESS_DAYS].count_documents({"user_id": uids[0]}) == 0
    assert await db[READINESS_DAYS].count_documents({"user_id": uids[1]}) == 1  # others' rows stay


async def test_demo_college_has_readiness_in_every_band(db):
    from app.orgs import demo

    await demo.create_demo(db)
    latest = {}
    async for d in db[READINESS_DAYS].find({"user_id": {"$in": college_demo.student_ids()}}).sort("day", 1):
        latest[d["user_id"]] = d
    assert len(latest) == demo.STUDENTS == 30
    bands = {R.band(d["overall"])[0] for d in latest.values()}
    skill_bands = {R.band(v)[0] for d in latest.values() for v in d["scores"].values()}
    assert {"ready", "on_track", "building", "starting", "no_data"} <= bands | skill_bands
    assert None in {d["overall"] for d in latest.values()}  # Overall "Not enough data yet" appears
    per = await db[READINESS_DAYS].count_documents({"user_id": next(iter(latest))})
    assert per == len(demo.READINESS_DAYS_BACK)  # 8 weeks of history for the trend
    years = {m["academic"]["year"] async for m in db[MEMBERSHIPS].find({"org_id": demo.ORG_ID})}
    assert years == set(demo.DEMO_BATCHES) == {2027}  # D3: CSE 2027 and ECE 2027
    assert await db[MEMBERSHIPS].count_documents({"org_id": demo.ORG_ID}) == 30
    await demo.remove_demo(db)
    assert await db[READINESS_DAYS].count_documents({"user_id": {"$in": college_demo.student_ids()}}) == 0
