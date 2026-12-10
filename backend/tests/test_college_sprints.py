"""Drive prep sprints (Plan C, C4; needs MongoDB, runs in CI): making, changing and deleting a sprint (Activity log);
the numbers per sprint (assigned, average % progress from existing activity, next milestone, behind); consent
(students who stopped sharing, left or were rejected are never assigned or shown); coordinator group limits and
viewers; other organizations and kinds get 404; the link to a drive day for the same company; the student's own
sprints (GET /api/me/sprints and the plans area of GET /api/me/readiness); Download my data, erase with the account
and the retention schedule. Made-up people and data only."""

from datetime import timedelta

import pytest

from app.college import sprint_rules as R
from app.core.db import AUDIT_LOG, DRIVES, MEMBERSHIPS, ORGANIZATIONS, POINTS_DAYS, RESUMES, SPRINT_STUDENTS, SPRINTS
from app.core.time import now
from app.me.erase import erase_user_data
from app.seek import points_rules as P
from app.trust import retention as RT
from tests.test_college_dashboard import seeded
from tests.test_college_readiness import college
from tests.test_orgs_phase2 import coordinator, second_org


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


def base(org_id):
    return f"/api/org/{org_id}/sprints"


def drive_in(days=30):
    return P.shift(P.ist_day(now()), days)


async def quiet(db):
    """The seeded students made their resumes today (a resume edit is resume activity): move that out of the way."""
    await db[RESUMES].update_many({}, {"$set": {"updated_at": now() - timedelta(days=90)}})


async def active(db, uid, day, **n):
    """A points_days row: activities per source on one IST day."""
    await db[POINTS_DAYS].update_one(
        {"_id": f"{uid}:{day}"},
        {"$set": {"user_id": uid, "day": day, "count": sum(n.values()), "points": 10, "n": n, "updated_at": now()}},
        upsert=True,
    )


async def test_create_list_detail_numbers_and_audit(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await quiet(db)
    oid = org["id"]
    r = await owner.post(base(oid), json={"company": "tcs", "driveDate": drive_in(20)})
    assert r.status_code == 201, r.text
    s = r.json()
    assert s["company"] == "TCS" and s["kind"] == "sprint" and s["days"] == 20 and s["status"] == "running"
    assert s["mock"]["id"] == "tcs-nqt" and s["assigned"] == 3  # u0, u1, u5: only students who share
    assert s["end"] == P.shift(s["driveDate"], -1) and s["nextMilestone"]["title"] == "Aptitude basics"
    stored = {a["user_id"] async for a in db[SPRINT_STUDENTS].find({"plan_id": s["id"]})}
    assert stored == {uids[0], uids[1], u5}  # stopped sharing, left and rejected are never assigned
    # today's task is a course lesson: u0 finished one today -> 1 of 20 done (5%)
    today = P.ist_day(now())
    await active(db, uids[0], today, lesson=1)
    lst = (await owner.get(base(oid))).json()
    one = lst["sprints"][0]
    assert one["assigned"] == 3 and one["avgProgress"] == round((5 + 0 + 0) / 3) and one["behind"] == 0
    assert lst["canManage"] is True and lst["rules"]["minDays"] == R.MIN_DAYS
    d = (await owner.get(f"{base(oid)}/{s['id']}")).json()
    assert len(d["plan"]["days"]) == 20 and len(d["plan"]["milestones"]) == 4
    assert all(x["link"] in R.TASK_LINKS for x in d["plan"]["days"])
    by_name = {x["name"]: x for x in d["students"]}
    assert len(d["students"]) == 3 and sorted(x["pct"] for x in d["students"]) == [0, 0, 5]
    assert all("user_id" not in x for x in d["students"])
    acts = {e["action"] async for e in db[AUDIT_LOG].find({"target": s["id"]})}
    assert acts == {"sprint_create"}
    assert set(by_name) <= {"Student s0", "Student s1", "Student t0"}  # names come from consenting_students
    # edit (drive date and group) and delete write the Activity log too
    r = await owner.put(f"{base(oid)}/{s['id']}", json={"company": "Infosys", "driveDate": drive_in(40),
                                                       "group": g2["id"]})  # fmt: skip
    assert r.status_code == 200, r.text
    e = r.json()
    assert e["company"] == "Infosys" and e["days"] == 30 and e["start"] == s["start"]  # begun: first day kept
    assert e["assigned"] == 1 and e["mock"]["id"] == "infosys"
    assert {a["user_id"] async for a in db[SPRINT_STUDENTS].find({"plan_id": s["id"]})} == {u5}
    assert (await owner.delete(f"{base(oid)}/{s['id']}")).status_code == 204
    assert await db[SPRINTS].count_documents({}) == 0 and await db[SPRINT_STUDENTS].count_documents({}) == 0
    acts = {e["action"] async for e in db[AUDIT_LOG].find({"target": s["id"]})}
    assert acts == {"sprint_create", "sprint_update", "sprint_delete"}
    # plan errors
    for days, code in ((3, "too_soon"), (0, "past"), (400, "too_far")):
        r = await owner.post(base(oid), json={"company": "Wipro", "driveDate": drive_in(days)})
        assert r.status_code == 422 and r.json()["error"]["code"] == code
    r = await owner.post(base(oid), json={"company": "Wipro", "driveDate": drive_in(20), "batch": 2031})
    assert r.status_code == 422 and r.json()["error"]["code"] == "no_students"
    pv = (await owner.get(f"{base(oid)}/plan?company=Zoho&driveDate={drive_in(10)}")).json()
    assert pv["days"] == 10 and pv["mock"]["id"] == "general-campus" and await db[SPRINTS].count_documents({}) == 0


async def test_behind_and_filters(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await quiet(db)
    oid = org["id"]
    s = (await owner.post(base(oid), json={"company": "Wipro", "driveDate": drive_in(25), "batch": 2026,
                                           "dept": "cse"})).json()  # fmt: skip
    assert s["assigned"] == 2 and s["batch"] == 2026 and s["dept"] == "cse"  # u0 and u5 (2026, CSE)
    # move the sprint 5 days into the past: 5 tasks due; u0 did the first 4 (course, apt, apt, course), u5 nothing
    doc = await db[SPRINTS].find_one({"_id": s["id"]})
    start = P.shift(P.ist_day(now()), -5)
    plan = R.plan(start, doc["length"], doc["mock"])
    await db[SPRINTS].update_one({"_id": s["id"]}, {"$set": {"start": start, "plan": plan}})
    await active(db, uids[0], start, lesson=1)
    await active(db, uids[0], P.shift(start, 1), mcq=3)
    await active(db, uids[0], P.shift(start, 2), mcq=1)
    await active(db, uids[0], P.shift(start, 3), lesson=2)
    await active(db, u5, P.shift(start, -3), mcq=5)  # before the sprint: doesn't count
    one = (await owner.get(base(oid))).json()["sprints"][0]
    assert one["behind"] == 1 and one["avgProgress"] == round((round(400 / 25) + 0) / 2)
    d = (await owner.get(f"{base(oid)}/{s['id']}")).json()
    first = d["students"][0]  # behind first
    assert first["behind"] is True and first["overdue"] == 5 and first["due"] == 5
    assert d["students"][1]["overdue"] == 1 and d["students"][1]["behind"] is False


async def test_consent_changes_drop_students_everywhere(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await quiet(db)
    oid = org["id"]
    s = (await owner.post(base(oid), json={"company": "Accenture", "driveDate": drive_in(30)})).json()
    assert s["assigned"] == 3
    await db[MEMBERSHIPS].update_many({"user_id": uids[1]}, {"$set": {"consent.given": False}})
    assert (await owner.get(base(oid))).json()["sprints"][0]["assigned"] == 2
    d = (await owner.get(f"{base(oid)}/{s['id']}")).json()
    assert len(d["students"]) == 2


async def test_coordinator_limits_viewers_and_other_orgs(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await quiet(db)
    oid = org["id"]
    whole = (await owner.post(base(oid), json={"company": "Capgemini", "driveDate": drive_in(30)})).json()
    c, _ = await coordinator(owner, make_client, outbox, oid, group_ids=[g2["id"]])
    lst = (await c.get(base(oid))).json()["sprints"]
    assert len(lst) == 1 and lst[0]["assigned"] == 1  # only their group's student
    d = (await c.get(f"{base(oid)}/{whole['id']}")).json()
    assert len(d["students"]) == 1
    # a sprint with groups they don't manage: they may look, not change
    r = await c.put(f"{base(oid)}/{whole['id']}", json={"company": "Capgemini", "driveDate": drive_in(30)})
    assert r.status_code == 403
    assert (await c.delete(f"{base(oid)}/{whole['id']}")).status_code == 403
    # their own group: fine; another group: 404
    mine = await c.post(base(oid), json={"company": "Cognizant", "driveDate": drive_in(30), "group": g2["id"]})
    assert mine.status_code == 201 and mine.json()["assigned"] == 1
    r = await c.post(base(oid), json={"company": "Cognizant", "driveDate": drive_in(30), "group": g["id"]})
    assert r.status_code == 404
    only_g = (await owner.post(base(oid), json={"company": "TCS", "driveDate": drive_in(30),
                                                "group": g["id"]})).json()  # fmt: skip
    assert (await c.get(f"{base(oid)}/{only_g['id']}")).status_code == 404
    assert {x["id"] for x in (await c.get(base(oid))).json()["sprints"]} == {whole["id"], mine.json()["id"]}
    # a viewer looks only
    v, _ = await coordinator(owner, make_client, outbox, oid, email="viewer@example.com", role="viewer")
    assert (await v.get(base(oid))).json()["canManage"] is False
    assert (await v.post(base(oid), json={"company": "TCS", "driveDate": drive_in(30)})).status_code == 403
    # another organization's staff and other kinds of organization: 404
    other, _ = await second_org(owner)
    oc, _ = await coordinator(owner, make_client, outbox, other["id"], email="other@example.com")
    assert (await oc.get(base(oid))).status_code == 404
    assert (await oc.get(f"{base(oid)}/{whole['id']}")).status_code == 404
    assert (await oc.get(base(other["id"]))).status_code == 404
    assert (await make_client().get(base(oid))).status_code in (401, 404)


async def test_drive_day_link(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await quiet(db)
    oid = org["id"]
    s = (await owner.post(base(oid), json={"company": "TCS", "driveDate": drive_in(30)})).json()
    assert s["drive"] is None
    await db[ORGANIZATIONS].update_one({"_id": oid}, {"$set": {"features.drives": True}})
    await db[DRIVES].insert_one({"_id": "dr1", "org_id": oid, "name": "December drive", "date": drive_in(30),
                                 "group_ids": [g["id"]], "companies": [{"id": "c1", "name": "tcs"}], "slots": [],
                                 "created_at": now()})  # fmt: skip
    got = (await owner.get(base(oid))).json()["sprints"][0]
    assert got["drivesOn"] is True and got["drive"] == {"id": "dr1", "name": "December drive", "date": drive_in(30)}


async def test_student_home_daily_export_erase(owner, make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    org, g, people, uids = await college(owner, make_client, outbox, db)  # u0, u1 share; u2-u4 don't
    await quiet(db)
    oid = org["id"]
    s = (await owner.post(base(oid), json={"company": "TCS", "driveDate": drive_in(30)})).json()
    assert s["assigned"] == 2
    c0 = people[0][0]
    today = P.ist_day(now())
    await active(db, uids[0], today, lesson=1)
    mine = (await c0.get("/api/me/sprints")).json()["sprints"]
    assert len(mine) == 1 and mine[0]["id"] == s["id"] and mine[0]["company"] == "TCS"
    assert mine[0]["college"] == org["name"] and mine[0]["status"] == "running" and mine[0]["dayOf"] == 1
    assert mine[0]["today"]["day"] == 1 and mine[0]["today"]["done"] is True
    assert mine[0]["progress"]["done"] == 1 and len(mine[0]["plan"]) == 30 and mine[0]["plan"][0]["done"] is True
    home = (await c0.get("/api/me/readiness")).json()
    assert [p["id"] for p in home["plans"]] == [s["id"]] and home["plans"][0]["kind"] == "sprint"
    # students who don't share never get one
    for c, _ in people[2:]:
        assert (await c.get("/api/me/sprints")).json()["sprints"] == []
    # stops sharing: gone from Home and Daily practice at once
    await db[MEMBERSHIPS].update_many({"user_id": uids[0]}, {"$set": {"consent.given": False}})
    assert (await c0.get("/api/me/sprints")).json()["sprints"] == []
    assert (await c0.get("/api/me/readiness")).json()["plans"] == []
    await db[MEMBERSHIPS].update_many({"user_id": uids[0]}, {"$set": {"consent.given": True}})
    exp = (await c0.get("/api/me/data-export")).json()["driveSprints"]
    assert len(exp) == 1 and exp[0]["company"] == "TCS" and exp[0]["progress"]["done"] == 1
    dt = RT.TYPES["college_sprint_students"]
    assert dt.collection == SPRINT_STUDENTS and dt.field == "ends_at" and dt.days == 180 and dt.note
    assert "college_sprint_students" in {x["key"] for x in await RT.schedule(db)}
    out = await erase_user_data(db, uids[0])
    assert out["college_sprint_students"] == 1
    assert await db[SPRINT_STUDENTS].count_documents({"user_id": uids[0]}) == 0
    assert await db[SPRINT_STUDENTS].count_documents({"user_id": uids[1]}) == 1  # others' rows stay
    assert (await make_client().get("/api/me/sprints")).status_code == 401
