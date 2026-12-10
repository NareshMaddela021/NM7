"""Department coordinators (PR D; needs MongoDB, runs in CI). The college Owner adds coordinators on the Team page by
name, email and department(s) with permission switches (invite by email, change, remove, Activity log); a department
coordinator sees and acts on only their departments' students on every endpoint (Dashboard numbers / grid / trend,
the placement dashboard, at-risk list and student card, reminders, catch-up plans, drive prep sprints and prep-pack
assigns, the test hall, reports / CSV / PDF / stats, the Monday email); a switch that is off answers 403; parts of the
portal that are not department-aware answer 404; the Owner still sees everyone; Download my data, erase and retention
of the new data. Made-up people and data only.

Seeded (tests.test_college_dashboard.seeded): g1: Student s0 (CSE, 80), Student s1 (ECE, 35, at risk), s2-s4 not
sharing; g2: Student t0 (CSE, 60)."""

import csv
import inspect
import io
from datetime import datetime, time, timedelta

import pytest

from app.college import atrisk as AR
from app.college import reports as REP
from app.core.db import AUDIT_LOG, MEMBERSHIPS, ORG_STAFF, ORGANIZATIONS
from app.core.time import IST, now
from app.hire.vetting.trust import data_export
from app.me.erase import erase_account
from app.orgs import coord as C
from app.seek import points_rules as P
from app.trust import retention as RT
from tests.conftest import signup
from tests.test_college_dashboard import seeded
from tests.test_college_testhall import body as hall_body
from tests.test_orgs_phase2 import coordinator

WEEKLY = "placement readiness this week"
OFF = dict.fromkeys(C.PERMS, False)


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


@pytest.fixture
def daytime(monkeypatch):
    t = datetime.combine(now().astimezone(IST).date(), time(12, 0), tzinfo=IST)
    monkeypatch.setattr(AR, "now", lambda: t)
    return t


def err(r):
    return r.json()["error"]["code"]


def drive_in(days=30):
    return P.shift(P.ist_day(now()), days)


async def college(owner, make_client, outbox, db):
    """The seeded college, no coordinator limit, and its Owner (an org_staff Owner, signed in)."""
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await db[ORGANIZATIONS].update_one({"_id": org["id"]}, {"$set": {"limit_overrides": {"coordinators": None}}})
    boss, _ = await coordinator(owner, make_client, outbox, org["id"], email="tpo@example.com", role="owner")
    mids = {u: (await db[MEMBERSHIPS].find_one({"user_id": u}))["_id"] for u in [*uids, u5]}
    return org["id"], g, g2, uids, u5, boss, mids


async def add(boss, make_client, outbox, oid, email="ece@example.com", departments=("ECE",), perms=None, **kw):
    """The Owner adds a coordinator on the Team page; they accept the emailed link. Returns (client, staff row)."""
    b = {"email": email, "name": "Ravi Kumar", "departments": list(departments) if departments else None, **kw}
    if perms is not None:
        b["perms"] = perms
    r = await boss.post(f"/api/org/{oid}/team", json=b)
    assert r.status_code == 201, r.text
    s = r.json()
    c = make_client()
    await signup(c, outbox, email, name="Ravi Kumar")
    r = await c.post(f"/api/org-invites/{s['inviteUrl'].rsplit('/', 1)[1]}/accept")
    assert r.status_code == 200, r.text
    return c, s


def csv_names(r):
    assert r.status_code == 200, r.text
    return [row[0] for row in list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))[1:]]


async def test_team_add_change_remove_email_only_and_audit(owner, make_client, outbox, db):
    oid, g, g2, uids, u5, boss, mids = await college(owner, make_client, outbox, db)
    assert (await boss.get(f"/api/org/{oid}/team/departments")).json() == {"departments": ["CSE", "ECE"]}
    outbox.sent.clear()
    r = await boss.post(f"/api/org/{oid}/team", json={"email": "ece@example.com", "name": " Ravi  Kumar ",
                                                       "departments": ["ECE", "ece"]})  # fmt: skip
    assert r.status_code == 201, r.text
    s = r.json()
    assert s["name"] == "Ravi Kumar" and s["departments"] == ["ECE"] and s["role"] == "coordinator"
    assert s["perms"] == C.DEFAULTS and s["status"] == "invited"
    assert [m.to for m in outbox.sent] == ["ece@example.com"]  # the invite goes by email (existing mailer) only
    row = await db[ORG_STAFF].find_one({"_id": s["id"]})
    assert row["departments"] == ["ECE"] and row["perms"]["drives"] is False and row["perms"]["billing"] is False
    log = await db[AUDIT_LOG].find_one({"action": "staff_invite", "target": s["id"]})
    assert log["data"]["departments"] == ["ECE"] and log["data"]["perms"] == ["readiness", "plans", "tests"]
    # change: departments and switches
    r = await boss.patch(f"/api/org/{oid}/team/{s['id']}", json={"departments": ["ECE", "CSE"],
                                                                 "perms": {"drives": True}})  # fmt: skip
    assert r.status_code == 200, r.text
    assert r.json()["departments"] == ["ECE", "CSE"] and r.json()["perms"] == {**C.DEFAULTS, "drives": True}
    log = await db[AUDIT_LOG].find_one({"action": "staff_update", "target": s["id"]})
    assert log["data"]["departments"] == ["ECE", "CSE"] and "drives" in log["data"]["perms"]
    assert (await boss.patch(f"/api/org/{oid}/team/{s['id']}", json={"departments": []})).status_code == 400
    r = await boss.patch(f"/api/org/{oid}/team/{s['id']}", json={"departments": None})
    assert r.json()["departments"] is None  # every department again
    # the list shows them; the Owner's own row can't be changed here
    team = (await boss.get(f"/api/org/{oid}/team")).json()
    assert {x["email"] for x in team} == {"tpo@example.com", "ece@example.com"}
    own = next(x for x in team if x["role"] == "owner")
    assert (await boss.patch(f"/api/org/{oid}/team/{own['id']}", json={"departments": ["CSE"]})).status_code == 403
    # coordinators can't run the Team page
    c, s2 = await add(boss, make_client, outbox, oid, email="cse@example.com", departments=["CSE"])
    assert (await c.get(f"/api/org/{oid}/team")).status_code in (403, 404)
    assert (await c.post(f"/api/org/{oid}/team", json={"email": "x@example.com"})).status_code in (403, 404)
    # remove: access ends at once, Activity log
    assert (await boss.delete(f"/api/org/{oid}/team/{s2['id']}")).status_code == 204
    assert (await c.get(f"/api/org/{oid}")).status_code == 404
    log = await db[AUDIT_LOG].find_one({"action": "staff_remove", "target": s2["id"]})
    assert log["data"]["departments"] == ["CSE"]
    # the plan's coordinator limit still applies
    await db[ORGANIZATIONS].update_one({"_id": oid}, {"$set": {"limit_overrides": {"coordinators": 1}}})
    r = await boss.post(f"/api/org/{oid}/team", json={"email": "more@example.com", "departments": ["ECE"]})
    assert r.status_code in (402, 403, 409), r.text


async def test_department_coordinator_sees_only_their_department_everywhere(owner, make_client, outbox, db):
    oid, g, g2, uids, u5, boss, mids = await college(owner, make_client, outbox, db)
    c, _ = await add(boss, make_client, outbox, oid)  # ECE only: Student s1
    home = (await c.get(f"/api/org/{oid}")).json()
    assert home["departments"] == ["ECE"] and home["perms"] == C.DEFAULTS
    d = (await c.get(f"/api/org/{oid}/readiness/dashboard")).json()
    assert d["numbers"]["joined"] == 1 and d["numbers"]["avg"] == 35 and d["numbers"]["atRisk"] == 1
    assert [r["dept"] for r in d["grid"]["rows"]] == ["ECE"] and d["options"]["departments"] == ["ECE"]
    assert d["trend"][-1]["n"] == 1 and sum(b["n"] for b in d["bar"]) == 1
    cse = (await c.get(f"/api/org/{oid}/readiness/dashboard?dept=CSE")).json()
    assert cse["numbers"]["joined"] == 0  # asking for another department shows nobody
    risk = (await c.get(f"/api/org/{oid}/readiness/at-risk?limit=100")).json()
    assert [x["id"] for x in risk["rows"]] == [mids[uids[1]]]
    assert (await c.get(f"/api/org/{oid}/readiness/students/{mids[uids[1]]}")).status_code == 200
    for u in (uids[0], u5):
        assert (await c.get(f"/api/org/{oid}/readiness/students/{mids[u]}")).status_code == 404
    assert csv_names(await c.get(f"/api/org/{oid}/readiness/export.csv")) == ["Student s1"]
    rep = (await c.get(f"/api/org/{oid}/readiness/reports")).json()
    assert rep["stats"]["students"] == 1 and [x["dept"] for x in rep["stats"]["departments"]] == ["ECE"]
    assert (await c.get(f"/api/org/{oid}/readiness/report.pdf")).status_code == 200
    stats = (await c.get(f"/api/org/{oid}/readiness/stats.csv")).content.decode("utf-8-sig")
    assert "CSE" not in stats
    pl = (await c.get(f"/api/org/{oid}/placement")).json()
    assert pl["tiles"]["joined"] == 1  # the placement dashboard too
    # parts of the portal that are not department-aware: 404
    for p in ("shared-resumes", f"groups/{g['id']}/dashboard", f"groups/{g['id']}/roll-list", "audit"):
        assert (await c.get(f"/api/org/{oid}/{p}")).status_code == 404, p
    # the Owner still sees everyone
    whole = (await boss.get(f"/api/org/{oid}/readiness/dashboard")).json()
    assert whole["numbers"]["joined"] == 3 and (await boss.get(f"/api/org/{oid}")).json()["departments"] is None
    assert sorted(csv_names(await boss.get(f"/api/org/{oid}/readiness/export.csv"))) == [
        "Student s0", "Student s1", "Student t0"]  # fmt: skip
    # a coordinator for two departments (any case) sees both
    c2, _ = await add(boss, make_client, outbox, oid, email="both@example.com", departments=["cse", "ECE"])
    assert (await c2.get(f"/api/org/{oid}/readiness/dashboard")).json()["numbers"]["joined"] == 3


async def test_actions_never_reach_other_departments(owner, make_client, outbox, db, daytime):
    oid, g, g2, uids, u5, boss, mids = await college(owner, make_client, outbox, db)
    c, _ = await add(boss, make_client, outbox, oid)  # ECE
    others = [mids[uids[0]], mids[u5]]
    out = (await c.post(f"/api/org/{oid}/readiness/remind", json={"ids": others})).json()
    assert out["sent"] == 0 and out["reasons"]["notFound"] == 2
    out = (await c.post(f"/api/org/{oid}/readiness/remind-all", json={})).json()
    assert out["count"] == 1
    out = (await c.post(f"/api/org/{oid}/readiness/plans", json={"ids": others})).json()
    assert out["assigned"] == 0 and out["reasons"]["notFound"] == 2
    assert (await c.post(f"/api/org/{oid}/readiness/plans/all", json={})).json()["assigned"] <= 1
    # drive prep sprints and prep-pack assigns: only for their department
    sp = f"/api/org/{oid}/sprints"
    r = await c.post(sp, json={"company": "TCS", "driveDate": drive_in()})
    assert r.status_code == 422 and err(r) == "dept_required"
    r = await c.post(sp, json={"company": "TCS", "driveDate": drive_in(), "dept": "CSE"})
    assert r.status_code == 403 and err(r) == "dept_outside"
    r = await c.post(sp, json={"company": "TCS", "driveDate": drive_in(), "dept": "ECE", "pack": "tcs-nqt"})
    assert r.status_code == 201 and r.json()["assigned"] == 1 and r.json()["pack"]["id"] == "tcs-nqt"
    whole = (await boss.post(sp, json={"company": "Wipro", "driveDate": drive_in()})).json()
    cse = (await boss.post(sp, json={"company": "Infosys", "driveDate": drive_in(), "dept": "CSE"})).json()
    lst = {x["id"]: x for x in (await c.get(sp)).json()["sprints"]}
    assert whole["id"] in lst and cse["id"] not in lst and lst[whole["id"]]["assigned"] == 1  # only their student
    assert len((await c.get(f"{sp}/{whole['id']}")).json()["students"]) == 1
    assert (await c.get(f"{sp}/{cse['id']}")).status_code == 404
    r = await c.put(f"{sp}/{whole['id']}", json={"company": "Wipro", "driveDate": drive_in(), "dept": "ECE"})
    assert r.status_code == 403  # a whole-college sprint: look, not change
    assert (await c.delete(f"{sp}/{whole['id']}")).status_code == 403
    # the test hall: create / publish / live / results / export for their department only
    th = f"/api/org/{oid}/test-hall"
    assert err(await c.post(th, json=hall_body())) == "dept_required"
    assert (await c.post(th, json=hall_body(dept="CSE"))).status_code == 403
    r = await c.post(th, json=hall_body(dept="ECE"))
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    pub = await c.post(f"{th}/{tid}/publish")
    assert pub.status_code == 200 and pub.json()["invited"] == 1
    for p in ("live", "results", "export"):
        assert (await c.get(f"{th}/{tid}/{p}")).status_code == 200, p
    o_all = (await boss.post(th, json=hall_body())).json()["id"]
    o_cse = (await boss.post(th, json=hall_body(dept="CSE"))).json()["id"]
    assert {t["id"] for t in (await c.get(th)).json()["tests"]} == {tid}
    for t in (o_all, o_cse):
        for p in ("", "/live", "/results", "/export"):
            assert (await c.get(f"{th}/{t}{p}")).status_code == 404, p
        assert (await c.post(f"{th}/{t}/publish")).status_code == 404
    assert {t["id"] for t in (await boss.get(th)).json()["tests"]} == {tid, o_all, o_cse}  # the Owner: all


async def test_switches_off_answer_403(owner, make_client, outbox, db):
    oid, g, g2, uids, u5, boss, mids = await college(owner, make_client, outbox, db)
    c, s = await add(boss, make_client, outbox, oid, perms=OFF)
    r = await c.get(f"/api/org/{oid}/readiness/dashboard")
    assert r.status_code == 403 and err(r) == "no_permission"
    for p in ("at-risk", f"students/{mids[uids[1]]}", "reports", "export.csv", "report.pdf", "stats.csv"):
        assert (await c.get(f"/api/org/{oid}/readiness/{p}")).status_code == 403, p
    for p in ("remind", "plans"):
        assert (await c.post(f"/api/org/{oid}/readiness/{p}", json={"ids": [mids[uids[1]]]})).status_code == 403
    r = await c.post(f"/api/org/{oid}/sprints", json={"company": "TCS", "driveDate": drive_in(), "dept": "ECE"})
    assert r.status_code == 403
    assert (await c.post(f"/api/org/{oid}/test-hall", json=hall_body(dept="ECE"))).status_code == 403
    assert (await c.get(f"/api/org/{oid}/drives")).status_code == 403
    assert (await c.get(f"/api/org/{oid}/coordinators/billing")).status_code == 403
    assert (await c.get(f"/api/org/{oid}/sprints")).json()["canManage"] is False
    assert (await c.get(f"/api/org/{oid}/test-hall")).json()["canManage"] is False
    # plans on, tests off: sprints yes, a prep-pack assign no
    await boss.patch(f"/api/org/{oid}/team/{s['id']}", json={"perms": {"plans": True, "readiness": True}})
    ok = await c.post(f"/api/org/{oid}/sprints", json={"company": "TCS", "driveDate": drive_in(), "dept": "ECE"})
    assert ok.status_code == 201, ok.text
    r = await c.post(f"/api/org/{oid}/sprints", json={"company": "TCS", "driveDate": drive_in(), "dept": "ECE",
                                                      "pack": "tcs-nqt"})  # fmt: skip
    assert r.status_code == 403 and err(r) == "no_permission"
    assert (await c.get(f"/api/org/{oid}/readiness/at-risk")).json()["can"] == {"remind": True, "assign": True}
    # billing on: the plan and seats, read only (never the Owner's billing page)
    await boss.patch(f"/api/org/{oid}/team/{s['id']}", json={"perms": {"billing": True}})
    b = await c.get(f"/api/org/{oid}/coordinators/billing")
    assert b.status_code == 200 and "usage" in b.json()["summary"] and "limits" in b.json()["summary"]
    assert (await c.get(f"/api/org/{oid}/billing")).status_code in (403, 404)
    assert (await boss.get(f"/api/org/{oid}/coordinators/billing")).status_code == 200
    # a coordinator invited before department coordinators keeps what they had (billing still off)
    old, _ = await coordinator(owner, make_client, outbox, oid, email="old@example.com")
    assert (await old.get(f"/api/org/{oid}/readiness/dashboard")).json()["numbers"]["joined"] == 3
    assert (await old.get(f"/api/org/{oid}/coordinators/billing")).status_code == 403


async def test_monday_email_per_coordinator_for_their_departments(owner, make_client, outbox, db):
    oid, g, g2, uids, u5, boss, mids = await college(owner, make_client, outbox, db)
    await add(boss, make_client, outbox, oid)  # ECE
    await add(boss, make_client, outbox, oid, email="nosee@example.com", departments=["CSE"],
              perms={**C.DEFAULTS, "readiness": False})  # fmt: skip
    await add(boss, make_client, outbox, oid, email="mech@example.com", departments=["Mech"])  # nobody sharing
    outbox.sent.clear()
    d = now().astimezone(IST).date()
    monday = datetime.combine(d - timedelta(days=d.weekday()), time(9, 0), tzinfo=IST)
    assert await REP.weekly_if_due(db, outbox, monday) == 2
    mails = {m.to: m.text for m in outbox.sent if WEEKLY in m.subject}
    assert sorted(mails) == ["ece@example.com", "tpo@example.com"]  # readiness off / no students: none
    assert "Students sharing with the college: 3" in mails["tpo@example.com"]
    ece = mails["ece@example.com"]
    assert "Students sharing with the college: 1" in ece and "Student s0" not in ece and "Student t0" not in ece
    assert await REP.weekly_if_due(db, outbox, monday + timedelta(hours=1)) == 0  # once a week


async def test_download_my_data_erase_and_retention(owner, make_client, outbox, db):
    oid, g, g2, uids, u5, boss, mids = await college(owner, make_client, outbox, db)
    c, s = await add(boss, make_client, outbox, oid, departments=["ECE", "CSE"])
    uid = (await db[ORG_STAFF].find_one({"_id": s["id"]}))["user_id"]
    exp = await C.export(db, uid)
    assert exp[0]["departments"] == ["ECE", "CSE"] and exp[0]["permissions"] == C.DEFAULTS
    assert exp[0]["name"] == "Ravi Kumar" and exp[0]["role"] == "coordinator"
    assert '"collegeCoordinator": await org_coord.export(db, uid)' in inspect.getsource(data_export)
    # retention: removed coordinators' access is cleared after the period
    assert "coordinator_access" in RT.TYPES
    _, s2 = await add(boss, make_client, outbox, oid, email="gone@example.com", departments=["CSE"])
    await boss.delete(f"/api/org/{oid}/team/{s2['id']}")
    await db[ORG_STAFF].update_one({"_id": s2["id"]}, {"$set": {"removed_at": now() - timedelta(days=400)}})
    n = await RT.TYPES["coordinator_access"].clean(db, now() - timedelta(days=365), 100)
    assert n == 1
    gone = await db[ORG_STAFF].find_one({"_id": s2["id"]})
    assert "departments" not in gone and "perms" not in gone and "name" not in gone
    assert "departments" in await db[ORG_STAFF].find_one({"_id": s["id"]})  # still active: kept
    # erase with the account
    await erase_account(db, uid)
    row = await db[ORG_STAFF].find_one({"_id": s["id"]})
    assert "departments" not in row and "perms" not in row and "name" not in row and row["status"] == "removed"
