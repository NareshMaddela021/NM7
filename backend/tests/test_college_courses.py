"""nm7 Courses for colleges (PR L4; needs MongoDB, runs in CI): per-batch course numbers (progress, Quiz average,
Assignments submitted, exam pass rate) with the batch / department / group filters; consent (students who stopped
sharing, left or were rejected never count, are never assigned or emailed); assigning a course with a deadline
(Owners and coordinators only, Activity log, the email notice once, quiet hours, demo colleges never emailed);
department coordinator scoping (server-side), viewers and the permission switch; "Behind on <course>" in the at-risk
list, the student card and the Dashboard numbers; the student's side (Home and the locked chapters, without losing
progress); Placement readiness from the 6-step lessons and the course exam without double counting (L3's
exam shape); Download my data, erase and retention.

Seeded (tests.test_college_dashboard.seeded via tests.test_college_coordinators.college): g1: Student s0 (2026,
CSE, Overall 80), Student s1 (2027, ECE, 35), s2-s4 not sharing (stopped, left, rejected); g2: Student t0 (2026,
CSE, 60). Made-up people and data only."""

from datetime import datetime, time, timedelta

import pytest

from app.college import course_assign as CA
from app.college import course_assign_rules as R
from app.college import readiness as RD
from app.core.db import (
    AUDIT_LOG,
    COURSE_ASSIGN_STUDENTS,
    COURSE_ASSIGNS,
    LESSON_PROGRESS,
    LESSON_STEPS,
    ORGANIZATIONS,
    POINTS_LEDGER,
)
from app.core.time import IST, now
from app.lessons import catalog as C
from app.lessons import finished as F
from app.me.erase import erase_user_data
from app.seek import points_rules as P
from app.trust import retention as RT
from tests.conftest import PASSWORD
from tests.test_college_coordinators import add
from tests.test_college_coordinators import college as seeded_college
from tests.test_orgs_phase2 import coordinator

SUBJECT = "the SQL course"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


@pytest.fixture
def daytime(monkeypatch):
    t = datetime.combine(now().astimezone(IST).date(), time(12, 0), tzinfo=IST)
    monkeypatch.setattr(CA, "now", lambda: t)
    return t


def base(oid):
    return f"/api/org/{oid}/courses"


def day(n=0):
    return P.shift(P.ist_day(now()), n)


async def login(make_client, email):
    c = make_client()
    r = await c.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return c


async def finished(db, uid, lessons, parts=True):
    """Lessons finished: the lesson_progress record and (SCF-3: what makes a SQL lesson finished) every part really
    done in lesson_steps. parts=False: the old record alone, as an older rule wrote it."""
    for x in lessons:
        key = C.stored_id(x)
        await db[LESSON_PROGRESS].update_one(
            {"_id": f"{uid}:{key}"},
            {"$set": {"user_id": uid, "lesson": key, "course": C.course_of(x), "done_at": now(), "tries": 1}},
            upsert=True,
        )
        if parts and C.course_of(x) == "sql":
            doc = F.all_parts_record(uid, x, now())
            await db[LESSON_STEPS].update_one({"_id": doc.pop("_id")}, {"$set": doc}, upsert=True)


async def stepped(db, uid, lesson, best=None, passed=None):
    """A lesson's Quiz and Assignment results, laid over what the lesson_steps record already has."""
    d = {"user_id": uid, "lesson": C.stored_id(lesson), "course": C.course_of(lesson), "updated_at": now()}
    if best is not None:
        d["quiz"] = {"best": best, "tries": 1, "last": [True] * best + [False] * (5 - best)}
    if passed is not None:
        d["assignment"] = {"passed": passed, "tries": 1, "results": [True, passed]}
    await db[LESSON_STEPS].update_one({"_id": f"{uid}:{C.stored_id(lesson)}"}, {"$set": d}, upsert=True)


def sent(outbox):
    return [m for m in outbox.sent if SUBJECT in m.subject]


async def assign(c, oid, **kw):
    body = {"course": "sql", "deadline": day(30), **kw}
    return await c.post(f"{base(oid)}/assignments", json=body)


SQL = C.LESSONS["sql"]


async def test_numbers_per_batch_consent_and_filters(owner, make_client, outbox, db):
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    await finished(db, uids[0], SQL[:6])
    await finished(db, uids[1], SQL[:3])
    await finished(db, uids[2], SQL)  # stopped sharing: never counted
    await stepped(db, uids[0], SQL[0], best=5, passed=True)
    await stepped(db, uids[0], SQL[1], best=3)
    await stepped(db, uids[1], SQL[0], best=2, passed=False)
    await stepped(db, uids[2], SQL[0], best=5, passed=True)
    exams = db[R.EXAM_COLLECTION]
    await exams.insert_many([
        {"user_id": uids[0], "course": "sql", "pct": 70, "passed": False, "finished_at": now()},
        {"user_id": uids[0], "course": "sql", "pct": 90, "passed": True, "finished_at": now()},
        {"user_id": uids[1], "course": "sql", "pct": 60, "passed": False, "finished_at": now()},
        {"user_id": uids[2], "course": "sql", "pct": 100, "passed": True, "finished_at": now()},
    ])  # fmt: skip
    r = await boss.get(base(oid))
    assert r.status_code == 200, r.text
    d = r.json()
    sql = next(c for c in d["courses"] if c["course"] == "sql")
    n = len(SQL)
    assert d["students"] == 3 and sql["students"] == 3 and sql["started"] == 2 and sql["lessons"] == n
    # SCF-3: a lesson whose MCQ is below full marks is not finished (s0's SQL[1] at 3 of 5, s1's SQL[0] at 2 of 5)
    assert sql["avgPct"] == round((100 * 5 / n + 100 * 2 / n) / 3)
    # every finished lesson's MCQ at full marks, the two laid over below it
    assert sql["quizAvg"] == round(((5 * 100 + 60) / 6 + (2 * 100 + 40) / 3) / 2)
    assert sql["assignmentsSubmitted"] == 2 and sql["assignmentsPassed"] == 1
    assert sql["examTook"] == 2 and sql["examPassed"] == 1 and sql["examPassRate"] == 50
    assert d["options"]["batches"] == [2026, 2027] and d["options"]["departments"] == ["CSE", "ECE"]
    assert {x["id"] for x in d["catalog"]} >= {"sql", "dsa", "aptitude"} and d["canManage"] is True
    # the filters: department, batch, group
    ece = next(c for c in (await boss.get(base(oid), params={"dept": "ece"})).json()["courses"] if c["course"] == "sql")
    assert ece["students"] == 1 and ece["started"] == 1 and ece["examPassRate"] == 0
    b26 = (await boss.get(base(oid), params={"batch": 2026})).json()
    assert b26["students"] == 2
    gr2 = (await boss.get(base(oid), params={"group": g2["id"]})).json()
    assert gr2["students"] == 1 and next(c for c in gr2["courses"] if c["course"] == "sql")["started"] == 0
    # stopping sharing drops a student from every number at once
    from app.core.db import MEMBERSHIPS

    await db[MEMBERSHIPS].update_one({"user_id": uids[1]}, {"$set": {"consent.given": False}})
    again = next(c for c in (await boss.get(base(oid))).json()["courses"] if c["course"] == "sql")
    assert again["students"] == 2 and again["examTook"] == 1


async def test_assign_notice_once_audit_edit_delete_and_errors(owner, make_client, outbox, db, daytime):
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    outbox.sent.clear()
    r = await assign(boss, oid, weekly={"opens": day(0), "perWeek": 2})
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["assigned"] == 3 and a["name"] == "SQL" and a["deadline"] == day(30) and a["status"] == "running"
    assert a["notice"]["sent"] == 3 and a["weekly"] == {"opens": day(0), "perWeek": 2}
    assert a["unlock"]["1"] == day(0) and a["unlock"]["2"] == day(0) and a["unlock"]["3"] == day(7)
    mails = sent(outbox)
    assert sorted(m.to for m in mails) == ["s0@example.com", "s1@example.com", "t0@example.com"]
    assert "week by week" in mails[0].text and "Stop reminders" in mails[0].text
    stored = {x["user_id"] async for x in db[COURSE_ASSIGN_STUDENTS].find({"assign_id": a["id"]})}
    assert stored == {uids[0], uids[1], u5}  # stopped sharing, left and rejected are never assigned
    assert all("user_id" not in s for s in a["students"])
    # change: only the 2026 batch; nobody new, so no new email; the start day is kept
    outbox.sent.clear()
    r = await boss.put(f"{base(oid)}/assignments/{a['id']}", json={"course": "sql", "deadline": day(40), "batch": 2026})
    assert r.status_code == 200, r.text
    e = r.json()
    assert e["assigned"] == 2 and e["deadline"] == day(40) and e["start"] == a["start"] and e["weekly"] is None
    assert e["notice"]["sent"] == 0 and sent(outbox) == []
    lst = (await boss.get(base(oid))).json()["assignments"]
    assert [x["id"] for x in lst] == [a["id"]] and lst[0]["assigned"] == 2
    assert (await boss.delete(f"{base(oid)}/assignments/{a['id']}")).status_code == 204
    assert (
        await db[COURSE_ASSIGNS].count_documents({}) == 0 and await db[COURSE_ASSIGN_STUDENTS].count_documents({}) == 0
    )
    acts = {x["action"] async for x in db[AUDIT_LOG].find({"target": a["id"]})}
    assert acts == {"course_assign_create", "course_assign_update", "course_assign_delete"}
    # errors
    bad = [
        ({"deadline": day(3)}, "too_soon"),
        ({"deadline": day(-1)}, "past"),
        ({"deadline": day(400)}, "too_far"),
        ({"course": "nope"}, "course"),
        ({"weekly": {"opens": day(31), "perWeek": 1}}, "opens"),
        ({"batch": 2031}, "no_students"),
    ]
    for kw, code in bad:
        r = await assign(boss, oid, **kw)
        assert r.status_code == 422 and r.json()["error"]["code"] == code, (kw, r.text)


async def test_quiet_hours_queue_and_demo_never_emailed(owner, make_client, outbox, db, monkeypatch):
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    night = datetime.combine(now().astimezone(IST).date(), time(22, 0), tzinfo=IST)
    monkeypatch.setattr(CA, "now", lambda: night)
    outbox.sent.clear()
    a = (await assign(boss, oid)).json()
    assert a["notice"] == {"sent": 0, "queued": 3, "skipped": 0, "failed": 0} and sent(outbox) == []
    morning = night + timedelta(hours=12)
    assert await CA.send_queued(db, outbox, morning) == 3 and len(sent(outbox)) == 3
    assert await CA.send_queued(db, outbox, morning) == 0  # once only
    # a demo college: nobody is emailed
    monkeypatch.setattr(CA, "now", lambda: morning)
    await db[ORGANIZATIONS].update_one({"_id": oid}, {"$set": {"demo": True}})
    outbox.sent.clear()
    b = (await assign(boss, oid, course="dsa")).json()
    assert b["notice"]["sent"] == 0 and b["notice"]["skipped"] == 3 and outbox.sent == []


async def test_behind_is_at_risk_on_the_list_card_and_dashboard(owner, make_client, outbox, db, daytime):
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    before = (await boss.get(f"/api/org/{oid}/readiness/dashboard")).json()["numbers"]["atRisk"]
    assert before == 1  # s1 is under 40
    a = (await assign(boss, oid, group=g["id"], deadline=day(10))).json()
    # 10 days in, 10 to go: half of the course expected; s0 finished 6 lessons
    await db[COURSE_ASSIGNS].update_one({"_id": a["id"]}, {"$set": {"start": day(-10)}})
    await finished(db, uids[0], SQL[:6])
    rows = (await boss.get(f"/api/org/{oid}/readiness/at-risk")).json()["rows"]
    s0 = next(r for r in rows if r["name"] == "Student s0")  # Overall 80 and active: at risk only for this
    assert {"key": "behind", "course": "SQL", "label": "Behind on SQL"} in s0["reasons"]
    assert len(rows) == 2 and all(r["name"] != "Student t0" for r in rows)  # t0 is not in the assignment
    card = (await boss.get(f"/api/org/{oid}/readiness/students/{s0['id']}")).json()
    assert card["atRisk"] is True and "Behind on SQL" in [c["label"] for c in card["reasons"]]
    assert (await boss.get(f"/api/org/{oid}/readiness/dashboard")).json()["numbers"]["atRisk"] == 2
    d = (await boss.get(f"{base(oid)}/assignments/{a['id']}")).json()
    first = d["students"][0]
    expected = len(SQL) * 10 // 20
    assert first["behind"] is True and d["behind"] == 2 and d["students"][1]["expected"] == expected
    # caught up: no longer behind, no longer at risk for it
    await finished(db, uids[0], SQL[:expected])
    rows = (await boss.get(f"/api/org/{oid}/readiness/at-risk")).json()["rows"]
    assert all(r["name"] != "Student s0" for r in rows)


async def test_course_tracking_counts_a_sql_lesson_only_with_every_part_done(owner, make_client, outbox, db, daytime):
    """SCF-3: college course tracking reads the strict rule: an old record alone does not count, nothing is removed."""
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    await finished(db, uids[0], SQL[:4], parts=False)  # finished on an older rule, parts not really done
    await finished(db, uids[0], SQL[4:6])  # every part done
    await assign(boss, oid)
    s0 = await login(make_client, "s0@example.com")
    (c,) = (await s0.get("/api/me/course-assignments")).json()["courses"]
    assert c["progress"]["done"] == 2
    sql = next(x for x in (await boss.get(base(oid))).json()["courses"] if x["course"] == "sql")
    assert sql["started"] == 1 and sql["avgPct"] == round(100 * 2 / len(SQL) / sql["students"])
    assert await db[LESSON_PROGRESS].count_documents({"user_id": uids[0]}) == 6  # nothing was removed


async def test_department_coordinator_viewer_and_switch(owner, make_client, outbox, db, daytime):
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    await finished(db, uids[0], SQL[:2])  # CSE
    await finished(db, uids[1], SQL[:1])  # ECE
    cse = (await assign(boss, oid, dept="CSE")).json()
    ece_c, _ = await add(boss, make_client, outbox, oid)  # an ECE coordinator
    d = (await ece_c.get(base(oid))).json()
    assert d["students"] == 1 and next(c for c in d["courses"] if c["course"] == "sql")["started"] == 1
    assert d["assignments"] == [] and d["options"]["departments"] == ["ECE"]
    assert (await ece_c.get(f"{base(oid)}/assignments/{cse['id']}")).status_code == 404
    assert (await ece_c.delete(f"{base(oid)}/assignments/{cse['id']}")).status_code == 404
    r = await assign(ece_c, oid)
    assert r.status_code == 422 and r.json()["error"]["code"] == "dept_required"
    r = await assign(ece_c, oid, dept="CSE")
    assert r.status_code == 403 and r.json()["error"]["code"] == "dept_outside"
    r = await assign(ece_c, oid, dept="ECE")
    assert r.status_code == 201 and r.json()["assigned"] == 1
    # an every-department assignment is seen, but only with the coordinator's own students in it
    whole = (await assign(boss, oid, course="dsa")).json()
    mine = (await ece_c.get(f"{base(oid)}/assignments/{whole['id']}")).json()
    assert mine["assigned"] == 1 and [s["name"] for s in mine["students"]] == ["Student s1"]
    assert (await ece_c.delete(f"{base(oid)}/assignments/{whole['id']}")).status_code == 403
    # the plans switch off: looks, never assigns
    perms = {"readiness": True, "plans": False, "tests": True, "drives": False, "billing": False}
    off, _ = await add(boss, make_client, outbox, oid, email="off@example.com", perms=perms)
    assert (await off.get(base(oid))).json()["canManage"] is False
    r = await assign(off, oid, dept="ECE")
    assert r.status_code == 403 and r.json()["error"]["code"] == "no_permission"
    # a viewer looks only; another organization's staff get 404
    v, _ = await coordinator(owner, make_client, outbox, oid, email="viewer@example.com", role="viewer")
    assert (await v.get(base(oid))).status_code == 200
    assert (await assign(v, oid)).status_code == 403
    stranger = await login(make_client, "s0@example.com")
    assert (await stranger.get(base(oid))).status_code == 404


async def test_student_home_locks_and_no_progress_loss(owner, make_client, outbox, db, daytime):
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    ch3 = list(C.SQL_CHAPTERS["sql-ch3"])  # PR CM3: a chapter's lessons come from the catalog, not the id digits
    await finished(db, uids[0], ch3[:2])  # done before the college chose weekly unlock
    a = (await assign(boss, oid, weekly={"opens": day(0), "perWeek": 1})).json()
    s0 = await login(make_client, "s0@example.com")
    me = (await s0.get("/api/me/course-assignments")).json()
    (c,) = me["courses"]
    assert c["name"] == "SQL" and c["deadline"] == day(30) and c["college"] and c["id"] == a["id"]
    assert c["progress"]["done"] == 2 and c["progress"]["behind"] is False  # kept and counted
    assert c["nextOpen"] == {"chapter": 2, "date": day(7)}
    assert me["locks"]["sql"]["3"] == day(14) and "1" not in me["locks"]["sql"]
    assert await db[LESSON_PROGRESS].count_documents({"user_id": uids[0]}) == 2  # nothing was removed
    home = (await s0.get("/api/me/readiness")).json()
    assert [x["id"] for x in home["courses"]] == [a["id"]]
    # a student who stops sharing sees neither the course nor its locks
    from app.core.db import MEMBERSHIPS

    await db[MEMBERSHIPS].update_one({"user_id": uids[0]}, {"$set": {"consent.given": False}})
    assert (await s0.get("/api/me/course-assignments")).json() == {"today": day(0), "courses": [], "locks": {}}
    # someone outside the assignment has no locks
    s1 = await login(make_client, "s1@example.com")
    assert (await s1.get("/api/me/course-assignments")).json()["locks"]["sql"]["2"] == day(7)
    t0 = await login(make_client, "t0@example.com")
    await boss.put(f"{base(oid)}/assignments/{a['id']}",
                   json={"course": "sql", "deadline": day(30), "group": g["id"], "weekly": {"opens": day(0),
                                                                                            "perWeek": 1}})  # fmt: skip
    assert (await t0.get("/api/me/course-assignments")).json()["locks"] == {}


async def test_readiness_from_lessons_and_exam_without_double_counting(owner, make_client, outbox, db):
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    u = uids[0]
    for x in SQL[:6]:
        await stepped(db, u, x, best=4, passed=True)

    def exam(pct, passed):  # L3's shape (app/lessons/exams.py)
        return {"user_id": u, "course": "sql", "score": {"earned": pct, "total": 100, "percent": pct, "passed": passed},
                "passed": passed, "submitted_at": now()}  # fmt: skip

    await db[R.EXAM_COLLECTION].insert_one(exam(92, True))
    await db[R.EXAM_COLLECTION].insert_one({"user_id": u, "course": "sql", "submitted_at": None})  # still running
    one = (await RD.compute(db, [u]))[u]["skills"]["sql"]
    assert one["sources"]["course_lessons"] == 90 and one["sources"]["course_exams"] == 92
    assert one["score"] is not None  # 6 lessons x 2 + 1 exam x 5 units: enough for SQL
    # the same exam stored twice, and a failed retry: the score does not move
    await db[R.EXAM_COLLECTION].insert_many([exam(92, True), exam(50, False)])
    assert (await RD.compute(db, [u]))[u]["skills"]["sql"] == one
    # a 6-step quiz or assignment gives no points of its own (the exam's points are L3's, once per course)
    assert await db[POINTS_LEDGER].count_documents({"user_id": u, "item": {"$regex": "^sql-"}}) == 0


async def test_download_erase_and_retention(owner, make_client, outbox, db, daytime, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    oid, g, g2, uids, u5, boss, mids = await seeded_college(owner, make_client, outbox, db)
    await finished(db, uids[0], SQL[:3])
    await assign(boss, oid)
    dt = RT.TYPES["college_course_students"]
    assert dt.collection == COURSE_ASSIGN_STUDENTS and dt.field == "ends_at" and dt.days == 180 and dt.note
    assert "college_course_students" in {x["key"] for x in await RT.schedule(db)}
    s0 = await login(make_client, "s0@example.com")
    (row,) = (await s0.get("/api/me/data-export")).json()["collegeCourses"]
    assert row["course"] == "sql" and row["deadline"] == day(30) and row["progress"]["done"] == 3
    assert row["notice"] == "sent"
    out = await erase_user_data(db, uids[0])
    assert out["college_course_students"] == 1
    assert await db[COURSE_ASSIGN_STUDENTS].count_documents({"user_id": uids[0]}) == 0
    assert await db[COURSE_ASSIGN_STUDENTS].count_documents({"user_id": uids[1]}) == 1  # others' rows stay
