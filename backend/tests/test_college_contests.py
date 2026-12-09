"""College contests (C4, Campus plan; needs MongoDB, runs in CI): coordinators of this college only (viewers 403,
other colleges and students 404), off on Free and Drive and with the admin's switch (404); only that college's
verified, consenting students see, register and take part (everyone else 404); the problem pool never offers an
upcoming or live contest's problems; the publish gate (reference solutions must pass); hidden until the start and
the server's timer; the results on the coordinator's page and the CSV; and the Activity log on create, publish and
export. The test sandbox (mock) judges everything. Fake people and data only."""

import csv
import io
from datetime import timedelta

import pytest

from app.core.db import AUDIT_LOG, CONTEST_PROBLEMS, CONTESTS, MEMBERSHIPS
from app.core.time import IST, now
from tests.test_college_drives import campus, students
from tests.test_orgs import setup_group
from tests.test_orgs_phase2 import coordinator, second_org

REF = "a, b = map(int, input().split())\nprint(a + b)\n"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


def base(org):
    return f"/api/org/{org['id']}/college-contests"


def settings(title="Mid-sem coding contest", days=2, minutes=90):
    d = (now() + timedelta(days=days)).astimezone(IST).date().isoformat()
    return {"title": title, "format": "coding", "day": d, "time": "20:00", "minutes": minutes}


def a_problem(title="Sum of two", ref=REF):
    return {
        "title": title,
        "statement": "Read a and b, print a + b.",
        "level": "easy",
        "points": 3,
        "samples": [{"stdin": "1 2", "expected": "3"}],
        "hidden": [{"stdin": f"{i} 1", "expected": str(i + 1)} for i in range(3)],
        "reference": {"python": ref},
        "explanation": "Add the two numbers.",
    }


async def verify(db, mid):
    await db[MEMBERSHIPS].update_one({"_id": mid}, {"$set": {"college": {"method": "code", "status": "verified"}}})


async def setup(owner, make_client, outbox, db):
    """A Campus college with a coordinator and 4 students: s0 and s1 verified and sharing, s2 verified but stopped
    sharing, s3 joined with the group code only (not verified)."""
    org, g = await campus(owner)
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    people = await students(make_client, outbox, 4)
    for _, mid in people[:3]:
        await verify(db, mid)
    await db[MEMBERSHIPS].update_one({"_id": people[2][1]}, {"$set": {"consent.given": False}})
    return org, g, c, people


async def a_contest(c, org, problems=1):
    r = await c.post(base(org), json=settings())
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    for i in range(problems):
        r = await c.post(f"{base(org)}/{cid}/problems", json=a_problem(f"Problem {i}"))
        assert r.status_code == 201, r.text
    return cid


async def go_live(db, cid, ago=5, minutes=90):
    start = now() - timedelta(minutes=ago)
    await db[CONTESTS].update_one(
        {"_id": cid}, {"$set": {"start_at": start, "end_at": start + timedelta(minutes=minutes)}}
    )


async def test_coordinator_creates_writes_and_publishes(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    d = (await c.get(base(org))).json()
    assert [f["key"] for f in d["formats"]][0] == "coding" and d["points"] is False
    assert d["limits"]["minMinutes"] == 30 and d["limits"]["maxMinutes"] == 180
    # limits on the settings
    assert (await c.post(base(org), json=settings(minutes=20))).json()["error"]["code"] == "minutes"
    assert (await c.post(base(org), json=settings(days=-1))).json()["error"]["code"] == "past"
    assert (await c.post(base(org), json={**settings(), "format": "nope"})).status_code == 422
    cid = await a_contest(c, org, problems=0)
    # nothing to publish yet
    r = await c.post(f"{base(org)}/{cid}/publish")
    assert r.status_code == 422 and r.json()["error"]["code"] == "problems"
    # an incomplete problem can't be saved
    r = await c.post(f"{base(org)}/{cid}/problems", json={**a_problem(), "hidden": []})
    assert r.status_code == 422 and r.json()["error"]["code"] == "problem_check"
    r = await c.post(f"{base(org)}/{cid}/problems", json=a_problem())
    assert r.status_code == 201 and len(r.json()["problemList"]) == 1
    r = await c.post(f"{base(org)}/{cid}/publish")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "published" and r.json()["phase"] == "upcoming"
    # published: locked
    assert (await c.put(f"{base(org)}/{cid}", json=settings(title="Changed"))).json()["error"]["code"] == "not_draft"
    assert (await c.post(f"{base(org)}/{cid}/problems", json=a_problem())).status_code == 422
    assert (await c.delete(f"{base(org)}/{cid}")).status_code == 422


async def test_publish_gate_reference_solutions_must_pass(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    cid = await a_contest(c, org, problems=0)
    await c.post(f"{base(org)}/{cid}/problems", json=a_problem(ref="print('MOCK:FAIL')"))
    r = await c.post(f"{base(org)}/{cid}/publish")
    assert r.status_code == 422 and r.json()["error"]["code"] == "reference_failed"
    assert (await db[CONTESTS].find_one({"_id": cid}))["status"] == "draft"
    p = await db[CONTEST_PROBLEMS].find_one({"contest_id": cid})
    assert p["validated"] is False
    # fixed: publishes
    await c.put(f"{base(org)}/{cid}/problems/{p['_id']}", json=a_problem())
    assert (await c.post(f"{base(org)}/{cid}/publish")).status_code == 200
    assert (await db[CONTEST_PROBLEMS].find_one({"contest_id": cid}))["validated"] is True
    # too soon to publish: at least 30 minutes ahead
    cid2 = await a_contest(c, org)
    await db[CONTESTS].update_one({"_id": cid2}, {"$set": {"start_at": now() + timedelta(minutes=10),
                                                         "end_at": now() + timedelta(minutes=100)}})  # fmt: skip
    assert (await c.post(f"{base(org)}/{cid2}/publish")).json()["error"]["code"] == "lead"


async def test_pool_never_offers_upcoming_hidden_problems(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    t = now()
    weekly = {"kind": "coding", "title": "Weekly Coding Contest", "scoring": "solved_time", "problems": []}

    def at(cid, start, minutes=90, **kw):
        return {"_id": cid, **weekly, "start_at": start, "end_at": start + timedelta(minutes=minutes), **kw}

    await db[CONTESTS].insert_many(
        [
            at("past", t - timedelta(days=7), status="final"),
            at("ended", t - timedelta(hours=2), minutes=100, status="published"),  # ended 20 minutes ago, not final
            at("soon", t + timedelta(days=3), status="published"),
            at("other-college", t - timedelta(days=9), kind="college", org_id="o-other", status="final"),
        ]
    )
    for cid in ("past", "ended", "soon", "other-college"):
        await db[CONTEST_PROBLEMS].insert_one({**a_problem(f"From {cid}"), "_id": f"{cid}-a", "contest_id": cid,
                                               "order": 0, "source": "coding", "level": "easy"})  # fmt: skip
    pool = (await c.get(f"{base(org)}/pool", params={"format": "coding"})).json()["items"]
    assert [p["id"] for p in pool] == ["past-a"]
    assert "hidden" not in pool[0] and "reference" not in pool[0] and "From soon" not in str(pool)
    cid = await a_contest(c, org, problems=0)
    for bad in ("soon-a", "ended-a", "other-college-a", "nope"):
        r = await c.post(f"{base(org)}/{cid}/problems/copy", json={"pid": bad})
        assert r.status_code == 422 and r.json()["error"]["code"] == "pool", bad
    r = await c.post(f"{base(org)}/{cid}/problems/copy", json={"pid": "past-a"})
    assert r.status_code == 201, r.text
    (p,) = r.json()["problemList"]
    assert p["copied"] is True and p["hiddenCount"] == 3 and "hidden" not in p
    assert (await c.post(f"{base(org)}/{cid}/problems/copy", json={"pid": "past-a"})).json()["error"][
        "code"
    ] == "duplicate"
    stored = await db[CONTEST_PROBLEMS].find_one({"contest_id": cid})
    assert stored["copied_from"] == "past-a" and len(stored["hidden"]) == 3  # copied on the server, unseen
    assert (await c.post(f"{base(org)}/{cid}/publish")).status_code == 200


async def test_only_this_colleges_verified_consenting_students(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    cid = await a_contest(c, org)
    me = "/api/me/college-contests"
    # a draft: nobody sees it
    assert (await people[0][0].get(me)).json()["contests"] == []
    assert (await people[0][0].get(f"{me}/{cid}")).status_code == 404
    await c.post(f"{base(org)}/{cid}/publish")
    s0, s1, s2, s3 = (p[0] for p in people)
    assert [x["id"] for x in (await s0.get(me)).json()["contests"]] == [cid]
    d = (await s0.get(f"{me}/{cid}")).json()
    # hidden until the start: the outline only
    assert d["phase"] == "upcoming" and d["problemList"] == [] and d["board"] is None
    assert set(d["outline"][0]) == {"id", "letter", "level", "points"}
    assert "Problem 0" not in str(d) and "Read a and b" not in str(d)
    # stopped sharing, not verified, another college's student: 404 everywhere
    other, og = await second_org(owner)
    for who in (s2, s3):
        assert (await who.get(me)).json()["contests"] == []
        assert (await who.get(f"{me}/{cid}")).status_code == 404
        assert (await who.post(f"{me}/{cid}/register", json={})).status_code == 404
    # registration, then the start
    assert (await s0.post(f"{me}/{cid}/register", json={"anonymous": True})).status_code == 200
    pid = d["outline"][0]["id"]
    body = {"pid": pid, "language": "python", "code": REF}
    r = await s0.post(f"{me}/{cid}/submit", json=body)
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_started"
    await go_live(db, cid)
    assert (await s1.post(f"{me}/{cid}/register", json={})).json()["error"]["code"] == "registration_closed"
    d = (await s0.get(f"{me}/{cid}")).json()
    assert d["phase"] == "live" and d["problemList"][0]["title"] == "Problem 0"
    assert "hidden" not in d["problemList"][0] and "solutions" not in d["problemList"][0]
    assert (await s1.get(f"{me}/{cid}")).json()["problemList"] == []  # not registered: not while live
    assert (await s1.post(f"{me}/{cid}/submit", json=body)).json()["error"]["code"] == "not_registered"
    r = await s0.post(f"{me}/{cid}/submit", json=body)
    assert r.status_code == 200 and r.json()["verdict"] == "accepted" and r.json()["counted"] is True
    await s0.post(f"{me}/{cid}/honesty", json={"event": "tab"})
    await s0.post(f"{me}/{cid}/honesty", json={"event": "tab"})
    # the student board: the student sees their own row
    board = (await s0.get(f"{me}/{cid}")).json()["board"]
    assert board["me"]["rank"] == 1 and board["total"] == 1
    # the timer: after the end nothing counts (practise-after)
    await go_live(db, cid, ago=100)
    r = await s0.post(f"{me}/{cid}/submit", json=body)
    assert r.status_code == 200 and r.json()["counted"] is False
    # leaving the college: gone at once
    await db[MEMBERSHIPS].update_one({"_id": people[0][1]}, {"$set": {"left_at": now()}})
    assert (await s0.get(f"{me}/{cid}")).status_code == 404


async def test_results_on_the_coordinator_page_and_the_activity_log(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    cid = await a_contest(c, org)
    await c.post(f"{base(org)}/{cid}/publish")
    me = "/api/me/college-contests"
    s0, s1 = people[0][0], people[1][0]
    for s in (s0, s1):
        await s.post(f"{me}/{cid}/register", json={"anonymous": s is s0})
    await go_live(db, cid)
    pid = (await s0.get(f"{me}/{cid}")).json()["problemList"][0]["id"]
    await s1.post(f"{me}/{cid}/submit", json={"pid": pid, "language": "python", "code": "print('MOCK:FAIL')"})
    await s0.post(f"{me}/{cid}/submit", json={"pid": pid, "language": "python", "code": REF})
    await s0.post(f"{me}/{cid}/honesty", json={"event": "fullscreen"})
    await go_live(db, cid, ago=100)
    r = (await c.get(f"{base(org)}/{cid}/results")).json()
    assert [(x["rank"], x["name"], x["score"]) for x in r["rows"]] == [(1, "Student s0", 3), (2, "Student s1", 0)]
    assert r["rows"][0]["fullscreenExits"] == 1 and r["rows"][0]["roll"] == "21A00"
    assert "@example.com" not in str(r) and "phone" not in str(r).lower()
    lst = (await c.get(base(org))).json()["contests"]
    assert lst[0]["phase"] == "ended" and lst[0]["registered"] == 2 and lst[0]["took"] == 2
    # a student who stops sharing drops out of the college's table
    await db[MEMBERSHIPS].update_one({"_id": people[1][1]}, {"$set": {"consent.given": False}})
    r = await c.get(f"{base(org)}/{cid}/results.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    lines = list(csv.reader(io.StringIO(r.text.lstrip("﻿"))))
    assert lines[0][:3] == ["Rank", "Name", "Roll number"] and len(lines) == 2 and "Student s1" not in r.text
    # the Activity log: create, publish, export
    for action in ("college_contest_create", "college_contest_publish", "college_contest_export"):
        e = await db[AUDIT_LOG].find_one({"action": action, "target": cid})
        assert e and e["data"]["orgs"] == [org["id"]], action
    acts = {a["action"] for a in (await c.get(f"/api/org/{org['id']}/audit")).json()}
    assert {"college_contest_create", "college_contest_publish", "college_contest_export"} <= acts


async def test_only_this_colleges_coordinators(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    cid = await a_contest(c, org)
    v, _ = await coordinator(owner, make_client, outbox, org["id"], email="viewer@example.com", role="viewer")
    r = await v.get(base(org))
    assert r.status_code == 403 and r.json()["error"]["code"] == "coordinators_only"
    assert (await v.post(base(org), json=settings())).status_code == 403
    assert (await people[0][0].get(base(org))).status_code == 404  # a student
    other, _ = await second_org(owner)
    oc, _ = await coordinator(owner, make_client, outbox, other["id"], email="other@example.com")
    assert (await oc.get(base(org))).status_code == 404
    assert (await oc.get(f"{base(org)}/{cid}")).status_code == 404
    assert (await oc.post(f"{base(org)}/{cid}/publish")).status_code == 404


async def test_off_unless_campus_and_switched_on(owner, make_client, outbox, db):
    org, g = await setup_group(owner)
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    assert (await c.get(base(org))).status_code == 404  # Free
    assert (await c.get(f"/api/org/{org['id']}")).json()["features"]["collegeContests"] is False
    await owner.put(f"/api/admin/orgs/{org['id']}/billing/plan", json={"planId": "drive"})
    assert (await c.get(base(org))).status_code == 404  # Drive
    await owner.put(f"/api/admin/orgs/{org['id']}/billing/plan", json={"planId": "campus"})
    assert (await c.get(base(org))).status_code == 200
    assert (await c.get(f"/api/org/{org['id']}")).json()["features"]["collegeContests"] is True
    cid = await a_contest(c, org)
    await c.post(f"{base(org)}/{cid}/publish")
    people = await students(make_client, outbox, 1)
    await verify(db, people[0][1])
    assert len((await people[0][0].get("/api/me/college-contests")).json()["contests"]) == 1
    r = await owner.put(f"/api/admin/orgs/{org['id']}/features", json={"collegeContests": False})
    assert r.status_code == 200
    assert (await c.get(base(org))).status_code == 404
    # students lose it too while the college doesn't have the feature
    assert (await people[0][0].get("/api/me/college-contests")).json()["contests"] == []
    assert (await people[0][0].get(f"/api/me/college-contests/{cid}")).status_code == 404
