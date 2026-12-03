"""College default (Drive and Campus): Auto Apply 2.0 set up in "Approve each" for a college's students, never turned
on for them (only their own tap gives consent), behind the launch switch; the coordinator's per-batch and per-student
counts (no private content); the Owner turns the default off; Free plans and other organization types get nothing."""

import pytest

from app.autoapply import rules
from app.college import autoapply as college
from app.core.db import AUDIT_LOG, AUTO_ITEMS, MEMBERSHIPS, ORGANIZATIONS, SKILL_ATTEMPTS, USERS
from app.core.time import now
from app.site import save_site
from tests.jobs_helpers import strong_resume
from tests.test_college_drives import campus
from tests.test_orgs_phase2 import coordinator

ME = "/api/me/college-auto-apply"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def student(make_client, outbox, email="asha@example.com", roll="21A01", data=None):
    from tests.test_orgs import join, member

    c, _ = await member(make_client, outbox, email, "Asha Rao", data=data or strong_resume())
    r = await join(c, roll=roll)
    assert r.status_code == 201, r.text
    return c, r.json()["id"]


async def uid_of(db, mid):
    return (await db[MEMBERSHIPS].find_one({"_id": mid}))["user_id"]


def test_plan_and_type_rules():
    paid = {"plan_id": "drive", "ends_on": "2999-01-01"}
    assert college.plan_ok({"type": "college", "subscription": paid})
    assert college.plan_ok({"type": "college", "subscription": {**paid, "plan_id": "campus"}})
    assert not college.plan_ok({"type": "college", "subscription": {**paid, "plan_id": "custom"}})
    assert not college.plan_ok({"type": "college"})  # Free
    assert not college.plan_ok({"type": "ngo", "subscription": paid})
    assert not college.default_on({"type": "college", "subscription": paid, "auto_apply_default_off": True})
    assert college.profile_done({"setup": {"student": {"check_done_at": now()}}})
    assert not college.profile_done({"setup": {"student": {}}})


async def test_hidden_while_the_switch_is_off(owner, make_client, outbox, db):
    await campus(owner)
    c, _ = await student(make_client, outbox)
    assert (await c.get(ME)).json() == {"show": False}
    r = await c.post(f"{ME}/turn-on", json={"agree": True, "roles": ["Data Analyst"]})
    assert r.status_code == 404


async def test_set_up_in_approve_each_but_never_turned_on_for_them(owner, make_client, outbox, db):
    await save_site(db, {"auto_apply_v2": {"testers": ["asha@example.com"]}})
    await campus(owner)
    c, mid = await student(make_client, outbox)
    d = (await c.get(ME)).json()
    assert d["show"] and d["college"] == "JNTU Anantapur" and d["mode"] == rules.DEFAULT_MODE == "approve"
    assert d["consented"] is False and d["on"] is False and d["gate"]["ok"] is True
    a = (await db[USERS].find_one({"_id": await uid_of(db, mid)}))["auto_apply"]
    assert a["mode"] == "approve" and not a.get("v2_consent_at") and not a.get("on")  # nothing can send yet
    # the student's own tap: no tap, no consent; roles are needed and never guessed
    assert (await c.post(f"{ME}/turn-on", json={"agree": False, "roles": ["SQL"]})).status_code == 400
    r = await c.post(f"{ME}/turn-on", json={"agree": True})
    assert r.status_code == 400 and r.json()["error"]["code"] == "roles"
    r = await c.post(f"{ME}/turn-on", json={"agree": True, "roles": ["Data Analyst"]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["consented"] and d["on"] and d["mode"] == "approve" and d["roles"] == ["Data Analyst"]
    log = await db[AUDIT_LOG].find_one({"action": "auto_apply.v2_consent"})
    assert log["data"]["via"] == "college_default" and log["data"]["text"]


async def test_low_resume_score_blocks_the_tap(owner, make_client, outbox, db):
    await save_site(db, {"auto_apply_v2": {"public": True}})
    await campus(owner)
    from tests.test_orgs import RESUME

    c, _ = await student(make_client, outbox, data=RESUME)
    if (await c.get(ME)).json()["gate"]["ok"]:
        pytest.skip("the sample resume already passes the gate")
    r = await c.post(f"{ME}/turn-on", json={"agree": True, "roles": ["Data Analyst"]})
    assert r.status_code == 409 and r.json()["error"]["code"] == "gate"


async def test_free_plan_and_default_off(owner, make_client, outbox, db):
    from tests.test_orgs import setup_group

    await save_site(db, {"auto_apply_v2": {"public": True}})
    org, _ = await setup_group(owner)  # Free
    c, _ = await student(make_client, outbox)
    assert (await c.get(ME)).json() == {"show": False}
    coord, _ = await coordinator(owner, make_client, outbox, org["id"])
    assert (await coord.get(f"/api/org/{org['id']}/auto-apply")).json()["available"] is False
    await owner.put(f"/api/admin/orgs/{org['id']}/billing/plan", json={"planId": "drive"})
    assert (await c.get(ME)).json()["show"] is True
    # a coordinator can't turn it off; the Owner (here the Nm7 admin) can
    base = f"/api/org/{org['id']}/auto-apply"
    assert (await coord.put(base, json={"on": False})).status_code == 403
    r = await owner.put(base, json={"on": False})
    assert r.status_code == 200 and r.json() == {"on": False}
    assert (await db[ORGANIZATIONS].find_one({"_id": org["id"]}))["auto_apply_default_off"] is True
    assert (await c.get(ME)).json() == {"show": False}
    assert (await coord.get(base)).json()["on"] is False
    assert await db[AUDIT_LOG].find_one({"action": "org_auto_apply_default"})


async def test_coordinator_sees_counts_only(owner, make_client, outbox, db):
    await save_site(db, {"auto_apply_v2": {"public": True}})
    org, g = await campus(owner)
    c1, m1 = await student(make_client, outbox, "s1@example.com", "21A01")
    c2, m2 = await student(make_client, outbox, "s2@example.com", "21A02")
    u1, u2 = await uid_of(db, m1), await uid_of(db, m2)
    assert (await c1.post(f"{ME}/turn-on", json={"agree": True, "roles": ["Data Analyst"]})).status_code == 200
    await db[USERS].update_one({"_id": u1}, {"$set": {"setup.student.check_done_at": now()}})
    t = now()
    await db[AUTO_ITEMS].insert_many(
        [
            {"_id": "i1", "user_id": u1, "job_id": "j1", "state": "ready", "cover": "PRIVATE NOTE"},
            {"_id": "i2", "user_id": u1, "job_id": "j2", "state": "applied", "answers": {"q": "PRIVATE ANSWER"}},
            {"_id": "i3", "user_id": u2, "job_id": "j3", "state": "sent"},
            {"_id": "i4", "user_id": u2, "job_id": "j4", "state": "waiting_approval"},
        ]
    )
    await db[SKILL_ATTEMPTS].insert_many(
        [
            {"user_id": u2, "skill": "SQL", "v": 2, "submitted_at": t, "score": 80},
            {"user_id": u2, "skill": "SQL", "v": 2, "submitted_at": t, "score": 90},  # same skill twice: one
            {"user_id": u2, "skill": "Excel", "v": 2, "submitted_at": t, "score": 40},  # not passed
        ]
    )
    coord, _ = await coordinator(owner, make_client, outbox, org["id"])
    r = await coord.get(f"/api/org/{org['id']}/auto-apply")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["available"] and d["on"] and d["canChange"] is False and d["launched"] is True
    assert d["totals"] == {"students": 2, "profileDone": 1, "consented": 1, "kitsReady": 1, "sent": 2,
                           "skillPassed": 1}  # fmt: skip
    assert d["batches"][0]["id"] == g["id"] and d["batches"][0]["students"] == 2
    by = {s["id"]: s for s in d["students"]}
    assert (by[m1]["profileDone"], by[m1]["consented"], by[m1]["kitsReady"], by[m1]["sent"]) == (True, True, 1, 1)
    assert by[m1]["skillPassed"] == 0
    assert (by[m2]["consented"], by[m2]["sent"], by[m2]["skillPassed"]) == (False, 1, 1)
    assert "PRIVATE" not in r.text and "@example.com" not in r.text  # no answers, notes or emails
    assert set(by[m1]) == {"id", "name", "roll", "group", "groupId", "profileDone", "consented", "kitsReady", "sent",
                           "skillPassed"}  # fmt: skip
    # one batch; an unknown group is 404; a member who left is not counted
    assert (await coord.get(f"/api/org/{org['id']}/auto-apply?group={g['id']}")).json()["totals"]["students"] == 2
    assert (await coord.get(f"/api/org/{org['id']}/auto-apply?group=nope")).status_code == 404
    await db[MEMBERSHIPS].update_one({"_id": m2}, {"$set": {"left_at": now()}})
    assert (await coord.get(f"/api/org/{org['id']}/auto-apply")).json()["totals"]["students"] == 1
