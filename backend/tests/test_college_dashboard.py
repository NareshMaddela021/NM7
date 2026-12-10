"""College Dashboard readiness parts (Plan C, C2; needs MongoDB, runs in CI): GET /api/org/{id}/readiness/dashboard on
made-up students and snapshots. Numbers on seeded data; consent (students who stopped sharing, left or were rejected
never count); coordinator group limits; the filters (group, batch, department and a department picked from the grid);
every plan (no plan switch) and every staff role; other organizations and other kinds of organization get 404; the
demo college's numbers. Made-up people and data only."""

import pytest

from app.billing.subscription import limits_of
from app.core.db import MEMBERSHIPS, ORGANIZATIONS, READINESS_DAYS
from app.core.time import now
from app.seek import points_rules as P
from tests.test_college_drives import students
from tests.test_college_readiness import college
from tests.test_orgs import FIELDS
from tests.test_orgs_phase2 import coordinator, second_org


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


def url(org_id, **q):
    qs = "&".join(f"{k}={v}" for k, v in q.items())
    return f"/api/org/{org_id}/readiness/dashboard{'?' + qs if qs else ''}"


async def snaps(db, uid, overall, scores, streak=1, week=20, total=200):
    """Today's snapshot and one from 7 days ago (Overall 10 lower)."""
    today = P.ist_day(now())
    for back, o in ((0, overall), (7, overall - 10)):
        day = P.shift(today, -back)
        await db[READINESS_DAYS].insert_one({"_id": f"{uid}:{day}", "user_id": uid, "day": day, "scores": scores,
                                             "overall": o, "points": {"total": total, "week": week},
                                             "streak": streak, "sources": {}, "version": 1,
                                             "created_at": now()})  # fmt: skip


async def seeded(owner, make_client, outbox, db):
    """g1: u0 (2026, CSE, 80), u1 (2027, ECE, 35), u2 stopped sharing, u3 left, u4 rejected (all 90);
    g2: u5 (2026, CSE, 60)."""
    org, g, people, uids = await college(owner, make_client, outbox, db)
    body = {"name": "B.Tech 2027 placements", "code": "JNTUA27", "customFields": FIELDS}
    g2 = (await owner.post(f"/api/admin/orgs/{org['id']}/groups", json=body)).json()
    more = await students(make_client, outbox, 1, code="JNTUA27", prefix="t")
    u5 = (await db[MEMBERSHIPS].find_one({"_id": more[0][1]}))["user_id"]
    await db[MEMBERSHIPS].update_one({"_id": people[0][1]}, {"$set": {"academic.year": 2026}})
    await db[MEMBERSHIPS].update_one({"_id": people[1][1]},
                                     {"$set": {"academic.year": 2027, "field_values.branch": "ECE"}})  # fmt: skip
    await db[MEMBERSHIPS].update_one({"_id": more[0][1]}, {"$set": {"academic.year": 2026}})
    full = {"aptitude": 80, "coding": 85, "sql": 75, "resume": 80, "interview": None}
    await snaps(db, uids[0], 80, full, week=40)
    await snaps(db, uids[1], 35, {"aptitude": 30, "coding": 40, "sql": 35, "resume": None, "interview": None}, week=10)
    for u in uids[2:]:  # not sharing any more, left, rejected: high scores that must never show
        await snaps(db, u, 90, {k: 90 for k in full}, week=500, total=9000)
    await snaps(db, u5, 60, {"aptitude": 60, "coding": 60, "sql": 60, "resume": None, "interview": None}, week=5)
    return org, g, g2, uids, u5


async def test_numbers_on_seeded_data_only_sharing_students(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    r = await owner.get(url(org["id"]))
    assert r.status_code == 200, r.text
    d = r.json()
    n = d["numbers"]
    o = await db[ORGANIZATIONS].find_one({"_id": org["id"]})
    assert n["joined"] == 3 and n["seats"] == limits_of(o)["members"]
    assert n["active"] == 3
    assert n["avg"] == 58 and n["avgOf"] == 3  # (80 + 35 + 60) / 3
    assert n["avgChange"] == 10
    assert n["ready"] == 1 and n["atRisk"] == 1  # u1 is under 40
    assert n["weekPoints"] == 40 + 10 + 5  # nothing from the 3 who don't share
    assert {b["key"]: b["n"] for b in d["bar"]} == {"ready": 1, "almost": 1, "needs_work": 0, "at_risk": 1,
                                                   "no_data": 0}  # fmt: skip
    rows = {r["dept"]: r for r in d["grid"]["rows"]}
    assert sorted(rows) == ["CSE", "ECE"]
    assert rows["CSE"]["n"] == 2 and rows["CSE"]["cells"]["aptitude"]["score"] == 70
    assert rows["CSE"]["cells"]["resume"] == {"score": 80, "band": "ready", "label": "Placement ready", "n": 1}
    assert rows["CSE"]["cells"]["interview"]["band"] == "no_data"
    assert rows["ECE"]["cells"]["overall"]["score"] == 35
    assert d["trend"][-1]["n"] == 3 and d["trend"][-1]["avg"] == 58.3
    assert d["trend"][-2]["avg"] == 48.3
    assert d["options"]["batches"] == [2026, 2027] and d["options"]["departments"] == ["CSE", "ECE"]
    assert sorted(x["id"] for x in d["options"]["groups"]) == sorted([g["id"], g2["id"]])
    assert d["rules"]["smallGroup"] == 3 and d["small"] is False
    # stopping sharing drops a student at once
    await db[MEMBERSHIPS].update_one({"user_id": uids[0]}, {"$set": {"consent.given": False}})
    assert (await owner.get(url(org["id"]))).json()["numbers"]["joined"] == 2


async def test_filters_group_batch_department(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    by_group = (await owner.get(url(oid, group=g2["id"]))).json()
    assert by_group["numbers"]["joined"] == 1 and by_group["numbers"]["avg"] == 60
    assert by_group["filters"]["group"] == g2["id"]
    assert len(by_group["options"]["groups"]) == 2  # the picker keeps every group
    assert by_group["small"] is True  # fewer than 3 students: still the numbers, and the flag
    batch = (await owner.get(url(oid, batch=2026))).json()
    assert batch["numbers"]["joined"] == 2 and batch["numbers"]["atRisk"] == 0
    assert batch["options"]["batches"] == [2026, 2027]  # options come from before the batch filter
    ece = (await owner.get(url(oid, dept="ece"))).json()
    assert ece["numbers"]["joined"] == 1 and ece["numbers"]["avg"] == 35 and ece["filters"]["dept"] == "ece"
    # a department picked from the grid: its row's `filter` value, sent back as dept
    whole = (await owner.get(url(oid))).json()
    cse = next(r for r in whole["grid"]["rows"] if r["dept"] == "CSE")
    picked = (await owner.get(url(oid, dept=cse["filter"]))).json()
    assert [r["dept"] for r in picked["grid"]["rows"]] == ["CSE"] and picked["numbers"]["joined"] == 2
    both = (await owner.get(url(oid, group=g["id"], batch=2026, dept="CSE"))).json()
    assert both["numbers"]["joined"] == 1 and both["numbers"]["avg"] == 80
    assert (await owner.get(url(oid, batch=2027, dept="CSE"))).json()["numbers"]["joined"] == 0
    assert (await owner.get(url(oid, batch="abc"))).status_code == 422
    assert (await owner.get(url(oid, group="no-such-group"))).status_code == 404


async def test_coordinator_group_limits_roles_and_other_orgs(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    c, _ = await coordinator(owner, make_client, outbox, oid, group_ids=[g2["id"]])
    d = (await c.get(url(oid))).json()
    assert d["numbers"]["joined"] == 1 and [x["id"] for x in d["options"]["groups"]] == [g2["id"]]
    assert d["options"]["departments"] == ["CSE"]
    assert (await c.get(url(oid, group=g["id"]))).status_code == 404  # a group outside their limit
    # a viewer (view and print) sees the numbers too: no plan switch, every staff role
    v, _ = await coordinator(owner, make_client, outbox, oid, email="viewer@example.com", role="viewer")
    assert (await v.get(url(oid))).json()["numbers"]["joined"] == 3
    # another organization's coordinator: 404; another kind of organization: 404
    other, _ = await second_org(owner)
    oc, _ = await coordinator(owner, make_client, outbox, other["id"], email="other@example.com")
    assert (await oc.get(url(oid))).status_code == 404
    assert (await oc.get(url(other["id"]))).status_code == 404
    assert (await make_client().get(url(oid))).status_code in (401, 404)


async def test_demo_college_numbers(owner, db):
    from app.orgs import demo

    await demo.create_demo(db)
    d = (await owner.get(url(demo.ORG_ID))).json()
    assert d["numbers"]["joined"] == 48
    assert d["options"]["batches"] == list(demo.DEMO_BATCHES) and d["options"]["departments"] == ["CSE", "ECE"]
    assert [r["dept"] for r in d["grid"]["rows"]] == ["CSE", "ECE"]
    assert len(d["trend"]) == 8 and all(p["n"] > 0 for p in d["trend"])
    assert d["trend"][-1]["avg"] > d["trend"][0]["avg"]  # the seeded scores grow week by week
    assert sum(b["n"] for b in d["bar"]) == 48 and d["numbers"]["active"] > 0
    assert (await owner.get(url(demo.ORG_ID, batch=2027))).json()["numbers"]["joined"] == 16
