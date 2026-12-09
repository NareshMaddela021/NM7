"""Student practice for coordinators (PR E, Campus plan; needs MongoDB, runs in CI): coordinators of this college
only (viewers 403, other colleges and students 404), off on Free and Drive and with the admin's switch (404), only
consenting active members, practice data only (no email, phone or resume), the table's filters and paging, the CSV,
and the Activity log (a view, at most once per half hour; every CSV download). Fake people and data only."""

import csv
import io
from datetime import timedelta

import pytest

from app.core.db import APTITUDE_ANSWERS, AUDIT_LOG, CODING_PROGRESS, MEMBERSHIPS, MOCK_ATTEMPTS, POINTS_DAYS
from app.core.time import now
from app.seek import points_rules as P
from tests.test_college_drives import campus, students
from tests.test_orgs import setup_group
from tests.test_orgs_phase2 import coordinator, second_org


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


def base(org):
    return f"/api/org/{org['id']}/practice-insights"


async def uid_of(db, mid):
    return (await db[MEMBERSHIPS].find_one({"_id": mid}))["user_id"]


async def practice(db, uid, days_ago, points, count, mocks=(), answers=()):
    t = now()
    today = P.ist_day(t)
    for ago in days_ago:
        day = P.shift(today, -ago)
        await db[POINTS_DAYS].insert_one({"_id": f"{uid}:{day}", "user_id": uid, "day": day, "points": points,
                                          "count": count, "n": {"mcq": count}, "p": {"mcq": points},
                                          "updated_at": t})  # fmt: skip
    for i, (test_id, pct) in enumerate(mocks):
        await db[MOCK_ATTEMPTS].insert_one({"user_id": uid, "test_id": test_id, "status": "finished",
                                            "summary": {"pct": pct}, "finished_at": t - timedelta(minutes=10 - i),
                                            "created_at": t})  # fmt: skip
    for qid, topic, first_right in answers:
        started = t - timedelta(minutes=5)
        solved_at = started if first_right else t
        await db[APTITUDE_ANSWERS].insert_one({"_id": f"{uid}:{qid}", "user_id": uid, "qid": qid, "topic": topic,
                                               "solved": True, "started_at": started, "solved_at": solved_at,
                                               "updated_at": t})  # fmt: skip


async def setup(owner, make_client, outbox, db):
    org, g = await campus(owner)
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    people = await students(make_client, outbox, 3)
    u0, u1, u2 = [await uid_of(db, mid) for _, mid in people]
    wrong = [(f"apt-time-work-e{i}", "time-work", False) for i in range(1, 5)]
    right = [(f"apt-percentages-e{i}", "percentages", True) for i in range(1, 5)]
    await practice(db, u0, [0, 1, 2], 40, 3, mocks=[("tcs-nqt", 50), ("tcs-nqt", 80)], answers=wrong + right)
    await practice(db, u1, [20], 10, 1, mocks=[("tcs-nqt", 40)], answers=wrong)
    await practice(db, u2, [0], 99, 9, mocks=[("infosys", 90)], answers=wrong)
    # the third student stops sharing: never counted or shown
    await db[MEMBERSHIPS].update_one({"_id": people[2][1]}, {"$set": {"consent.given": False}})
    await db[CODING_PROGRESS].insert_one({"_id": f"{u0}:x", "user_id": u0, "pid": "not-in-bank", "solved_at": now()})
    return org, g, c, people


async def test_coordinator_sees_consenting_members_practice(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    r = await c.get(base(org))
    assert r.status_code == 200, r.text
    d = r.json()
    o = d["overview"]
    assert (o["joined"], o["activeWeek"], o["totalPoints"], o["placementReady"], o["quiet"]) == (2, 1, 130, 1, 1)
    assert d["rules"] == {"readyPct": 60, "quietDays": 14}
    assert "Practice data only" in d["privacy"]
    assert len(d["grid"]["weeks"]) == 53
    today = next(x for w in d["grid"]["weeks"] for x in w if x and x["date"] == d["today"])
    assert today["students"] == 1 and today["points"] == 40  # the student who stopped sharing isn't in it
    # 2 consenting students both answered time-work: not enough for a batch topic (3 needed)
    assert d["weakTopics"] == []
    mocks = {m["testId"]: m for m in d["mocks"]}
    assert mocks["tcs-nqt"]["average"] == 60.0 and mocks["tcs-nqt"]["students"] == 2  # the latest score: 80 and 40
    assert "infosys" not in mocks
    # nothing that isn't practice data
    raw = r.text
    assert "@example.com" not in raw and "phone" not in raw.lower() and "resumeId" not in raw

    t = (await c.get(f"{base(org)}/students", params={"sort": "points"})).json()
    assert t["total"] == 2 and [x["name"] for x in t["rows"]] == ["Student s0", "Student s1"]
    s0 = t["rows"][0]
    assert (s0["points"], s0["streak"], s0["mockAvg"], s0["ready"]) == (120, 3, 80.0, True)
    assert s0["strongest"]["key"] == "aptitude:percentages" and s0["weakest"]["key"] == "aptitude:time-work"
    assert t["rows"][1]["quiet"] is True
    assert "Student s2" not in str(t) and "@example.com" not in str(t)
    quiet = (await c.get(f"{base(org)}/students", params={"status": "quiet"})).json()
    assert [x["name"] for x in quiet["rows"]] == ["Student s1"]
    paged = (await c.get(f"{base(org)}/students", params={"size": 1, "page": 2, "sort": "name"})).json()
    assert [x["name"] for x in paged["rows"]] == ["Student s1"] and paged["pages"] == 2
    assert (await c.get(f"{base(org)}/students", params={"size": 500})).status_code == 422

    # CSV: practice fields only
    r = await c.get(f"{base(org)}/students.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    lines = list(csv.reader(io.StringIO(r.text.lstrip("﻿"))))
    assert lines[0][0] == "Name" and len(lines) == 3
    assert "@example.com" not in r.text and "Student s2" not in r.text


async def test_activity_log(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    await c.get(base(org))
    await c.get(base(org))  # again within half an hour: one entry
    await c.get(f"{base(org)}/students")  # paging and filters: no entry
    assert await db[AUDIT_LOG].count_documents({"action": "practice_view", "data.orgs": org["id"]}) == 1
    await c.get(f"{base(org)}/students.csv", params={"status": "ready"})
    e = await db[AUDIT_LOG].find_one({"action": "practice_export"})
    assert e["data"]["count"] == 1 and e["data"]["status"] == "ready" and e["data"]["orgs"] == [org["id"]]
    # the organization's Activity page lists both
    acts = {a["action"] for a in (await c.get(f"/api/org/{org['id']}/audit")).json()}
    assert {"practice_view", "practice_export"} <= acts


async def test_only_this_colleges_coordinators(owner, make_client, outbox, db):
    org, g, c, people = await setup(owner, make_client, outbox, db)
    # a viewer (view and print only): 403
    v, _ = await coordinator(owner, make_client, outbox, org["id"], email="viewer@example.com", role="viewer")
    r = await v.get(base(org))
    assert r.status_code == 403 and r.json()["error"]["code"] == "coordinators_only"
    assert (await v.get(f"{base(org)}/students.csv")).status_code == 403
    # a student of the college: 404
    assert (await people[0][0].get(base(org))).status_code == 404
    # another organization's coordinator: 404
    other, _ = await second_org(owner)
    oc, _ = await coordinator(owner, make_client, outbox, other["id"], email="other@example.com")
    assert (await oc.get(base(org))).status_code == 404
    assert (await oc.get(f"{base(org)}/students")).status_code == 404


async def test_off_unless_campus_and_switched_on(owner, make_client, outbox, db):
    org, g = await setup_group(owner)
    c, _ = await coordinator(owner, make_client, outbox, org["id"])
    assert (await c.get(base(org))).status_code == 404  # Free: the feature doesn't exist
    home = (await c.get(f"/api/org/{org['id']}")).json()
    assert home["features"]["practiceInsights"] is False
    await owner.put(f"/api/admin/orgs/{org['id']}/billing/plan", json={"planId": "drive"})
    assert (await c.get(base(org))).status_code == 404  # Drive: not either
    await owner.put(f"/api/admin/orgs/{org['id']}/billing/plan", json={"planId": "campus"})
    assert (await c.get(base(org))).status_code == 200
    assert (await c.get(f"/api/org/{org['id']}")).json()["features"]["practiceInsights"] is True
    # the admin's switch turns it off for this college
    r = await owner.put(f"/api/admin/orgs/{org['id']}/features", json={"practiceInsights": False})
    assert r.status_code == 200
    assert (await c.get(base(org))).status_code == 404
    assert (await c.get(f"{base(org)}/students.csv")).status_code == 404
