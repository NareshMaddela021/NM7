"""The college Dashboard's at-risk list, email reminders, catch-up plans and the student readiness card (Plan C, C3;
needs MongoDB, runs in CI). At-risk rows and reason chips on seeded data; consent (students who stopped sharing, left
or were rejected are never listed, never emailed, their card is 404); coordinator group limits; reminders are email
only (no WhatsApp / SMS path is touched), one per student per 3 days, opt-outs respected, quiet hours queue them;
plans pick the weakest skills from nm7 content, track progress from activity and show on the student's Home and in
Daily practice; the TPO card; Download my data, erase with the account and retention; the demo college. Made-up people
and data only."""

from datetime import datetime, time, timedelta

import pytest

from app.college import atrisk as AR
from app.college import reminders as WA
from app.core.db import (
    AUDIT_LOG,
    CODING_PROGRESS,
    DAILY_PROGRESS,
    MEMBERSHIPS,
    READINESS_DAYS,
    READINESS_PLANS,
    READINESS_REMINDERS,
    REMINDER_BATCHES,
    RESUMES,
)
from app.core.time import IST, now
from app.me.erase import erase_user_data
from app.seek import points_rules as P
from app.trust import retention as RT
from tests.test_college_dashboard import seeded
from tests.test_orgs_phase2 import coordinator, second_org

SUBJECT = "a little practice today?"


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


@pytest.fixture
def daytime(monkeypatch):
    """Reminders go out now: noon IST today (quiet hours are 21:00 to 09:00)."""
    t = datetime.combine(now().astimezone(IST).date(), time(12, 0), tzinfo=IST)
    monkeypatch.setattr(AR, "now", lambda: t)
    return t


@pytest.fixture
def no_whatsapp(monkeypatch):
    """Any use of the WhatsApp / SMS reminders path fails the test."""

    def boom(*a, **k):
        raise AssertionError("the WhatsApp / SMS path was used")

    class Gateway:
        available = True

        async def send(self, to, text):
            boom()

    monkeypatch.setattr(WA, "GATEWAY", Gateway())
    monkeypatch.setattr(WA, "wa_link", boom)
    monkeypatch.setattr(WA, "sms_link", boom)


def base(org_id):
    return f"/api/org/{org_id}/readiness"


async def mid_of(db, uid):
    return (await db[MEMBERSHIPS].find_one({"user_id": uid}))["_id"]


async def risky(owner, make_client, outbox, db):
    """seeded() (u0 80 active, u1 35 active and at risk, u2-u4 not sharing, u5 60 in g2), then u5 never active (at
    risk, no activity) and u2-u4 at risk too (Overall 10, never active): only u1 and u5 may ever show."""
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    await db[READINESS_DAYS].update_many({"user_id": u5}, {"$set": {"streak": 0}})
    await db[READINESS_DAYS].update_many({"user_id": {"$in": uids[2:]}}, {"$set": {"overall": 10, "streak": 0}})
    await db[RESUMES].delete_many({"user_id": u5})
    outbox.sent.clear()
    return org, g, g2, uids, u5


def reminders(outbox):
    return [m for m in outbox.sent if m.subject.endswith(SUBJECT)]


async def test_at_risk_list_rows_reasons_and_order(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await risky(owner, make_client, outbox, db)
    r = await owner.get(f"{base(org['id'])}/at-risk")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["total"] == 2 and d["can"] == {"remind": True, "assign": True}
    first, second = d["rows"]
    assert first["id"] == await mid_of(db, u5)  # never active: most urgent
    assert [c["label"] for c in first["reasons"]] == ["No activity yet", "No resume", "Mock test missed"]
    assert second["id"] == await mid_of(db, uids[1])
    labels = [c["label"] for c in second["reasons"]]
    assert labels == ["Aptitude 30", "SQL 35", "Mock test missed"]  # active, so no inactive chip; resume present
    assert second["overall"] == 35 and second["band"] == "starting" and second["dept"] == "ECE"
    assert second["points"] == 200 and second["weekPoints"] == 10 and second["inactiveDays"] == 1
    assert second["plan"] is None and second["canRemind"] is True and "nm7Id" in second
    assert d["rules"]["atRiskBelow"] == 40 and d["rules"]["inactiveDays"] == 7 and d["rules"]["remindGapDays"] == 3
    # filters follow the Dashboard's; limit caps the rows but not the total
    assert (await owner.get(f"{base(org['id'])}/at-risk?group={g2['id']}")).json()["total"] == 1
    assert (await owner.get(f"{base(org['id'])}/at-risk?dept=ECE")).json()["total"] == 1
    capped = (await owner.get(f"{base(org['id'])}/at-risk?limit=1")).json()
    assert capped["total"] == 2 and len(capped["rows"]) == 1
    # a mock test in the last 30 days takes its chip away
    from app.core.db import MOCK_ATTEMPTS

    await db[MOCK_ATTEMPTS].insert_one({"user_id": uids[1], "status": "finished", "finished_at": now(),
                                        "created_at": now(), "summary": {"pct": 50}})  # fmt: skip
    row = next(x for x in (await owner.get(f"{base(org['id'])}/at-risk")).json()["rows"] if x["overall"] == 35)
    assert "Mock test missed" not in [c["label"] for c in row["reasons"]]


async def test_consent_never_listed_never_emailed_card_404(owner, make_client, outbox, db, daytime, no_whatsapp):
    org, g, g2, uids, u5 = await risky(owner, make_client, outbox, db)
    oid = org["id"]
    listed = {x["id"] for x in (await owner.get(f"{base(oid)}/at-risk?limit=100")).json()["rows"]}
    hidden = [await mid_of(db, u) for u in uids[2:]]
    assert not listed & set(hidden)
    for m in hidden:
        assert (await owner.get(f"{base(oid)}/students/{m}")).status_code == 404
    out = (await owner.post(f"{base(oid)}/remind", json={"ids": hidden})).json()
    assert out["sent"] == 0 and out["reasons"]["notFound"] == 3
    out = (await owner.post(f"{base(oid)}/remind-all", json={})).json()
    assert out["count"] == 2 and out["sent"] == 2
    got = sorted(m.to for m in reminders(outbox))
    assert got == ["s1@example.com", "t0@example.com"]  # never s2 / s3 / s4
    plans = (await owner.post(f"{base(oid)}/plans", json={"ids": hidden})).json()
    assert plans["assigned"] == 0 and plans["reasons"]["notFound"] == 3
    # stopping sharing drops a student at once: off the list, card 404
    m1 = await mid_of(db, uids[1])
    await db[MEMBERSHIPS].update_one({"_id": m1}, {"$set": {"consent.given": False}})
    assert m1 not in {x["id"] for x in (await owner.get(f"{base(oid)}/at-risk")).json()["rows"]}
    assert (await owner.get(f"{base(oid)}/students/{m1}")).status_code == 404
    assert await db[REMINDER_BATCHES].count_documents({}) == 0  # nothing went to the WhatsApp / SMS batches


async def test_remind_email_only_rate_limit_opt_out_and_audit(owner, make_client, outbox, db, daytime, no_whatsapp):
    org, g, g2, uids, u5 = await risky(owner, make_client, outbox, db)
    oid = org["id"]
    m1 = await mid_of(db, uids[1])
    out = (await owner.post(f"{base(oid)}/remind", json={"ids": [m1]})).json()
    assert out == {"sent": 1, "queued": 0, "skipped": 0, "quiet": False,
                   "reasons": {"optedOut": 0, "recent": 0, "noEmail": 0, "demo": 0, "failed": 0, "overLimit": 0,
                               "notFound": 0}}  # fmt: skip
    (mail,) = reminders(outbox)
    assert mail.to == "s1@example.com" and "/me/practice/daily" in mail.text and "/groups/stop?t=" in mail.text
    words = " ".join(w for w in mail.text.lower().split() if "://" not in w)  # links carry random tokens
    for word in ("risk", "score", "35", "behind", "fail"):  # supportive: no scores, no labels
        assert word not in words
    log = await db[READINESS_REMINDERS].find_one({"user_id": uids[1]})
    assert log["status"] == "sent" and log["org_id"] == oid and log["kind"] == "readiness"
    entry = await db[AUDIT_LOG].find_one({"action": "readiness_remind"})
    assert entry and entry["data"]["channel"] == "email" and entry["data"]["sent"] == 1
    # one per student per 3 days, single or "send to all"
    again = (await owner.post(f"{base(oid)}/remind", json={"ids": [m1]})).json()
    assert again["sent"] == 0 and again["reasons"]["recent"] == 1
    row = next(x for x in (await owner.get(f"{base(oid)}/at-risk")).json()["rows"] if x["id"] == m1)
    assert row["canRemind"] is False and row["remindedAt"]
    everyone = (await owner.post(f"{base(oid)}/remind-all", json={})).json()
    assert everyone["sent"] == 1 and everyone["reasons"]["recent"] == 1  # only u5 this time
    assert len(reminders(outbox)) == 2
    # 4 days later it may go again
    old = daytime - timedelta(days=4)
    await db[READINESS_REMINDERS].update_many({"user_id": uids[1]}, {"$set": {"created_at": old}})
    await db[MEMBERSHIPS].update_one({"_id": m1}, {"$set": {"readiness_reminded_at": old}})
    assert (await owner.post(f"{base(oid)}/remind", json={"ids": [m1]})).json()["sent"] == 1
    # opted out with the group's "Stop reminders" link: never emailed
    await db[MEMBERSHIPS].update_one({"_id": m1}, {"$set": {"reminders_opt_out": True}})
    await db[READINESS_REMINDERS].delete_many({})
    await db[MEMBERSHIPS].update_one({"_id": m1}, {"$set": {"readiness_reminded_at": None}})
    n = len(reminders(outbox))
    stopped = (await owner.post(f"{base(oid)}/remind", json={"ids": [m1]})).json()
    assert stopped["sent"] == 0 and stopped["reasons"]["optedOut"] == 1 and len(reminders(outbox)) == n
    # a viewer can look but not remind
    v, _ = await coordinator(owner, make_client, outbox, oid, email="viewer@example.com", role="viewer")
    assert (await v.get(f"{base(oid)}/at-risk")).json()["can"] == {"remind": False, "assign": False}
    assert (await v.post(f"{base(oid)}/remind", json={"ids": [m1]})).status_code == 403
    assert (await v.post(f"{base(oid)}/plans", json={"ids": [m1]})).status_code == 403
    assert await db[REMINDER_BATCHES].count_documents({}) == 0


async def test_quiet_hours_queue_then_send_and_recheck_consent(
    owner, make_client, outbox, db, monkeypatch, no_whatsapp
):
    org, g, g2, uids, u5 = await risky(owner, make_client, outbox, db)
    oid = org["id"]
    night = datetime.combine(now().astimezone(IST).date(), time(22, 0), tzinfo=IST)
    monkeypatch.setattr(AR, "now", lambda: night)
    out = (await owner.post(f"{base(oid)}/remind-all", json={})).json()
    assert out["quiet"] is True and out["queued"] == 2 and out["sent"] == 0 and reminders(outbox) == []
    assert await db[READINESS_REMINDERS].count_documents({"status": "queued"}) == 2
    assert await AR.send_queued(db, outbox, at=night) == 0  # still quiet
    # u5 stops sharing before morning: skipped, never emailed
    await db[MEMBERSHIPS].update_one({"user_id": u5}, {"$set": {"consent.given": False}})
    morning = night + timedelta(hours=11, minutes=30)  # 09:30 IST
    assert await AR.send_queued(db, outbox, at=morning) == 1
    assert [m.to for m in reminders(outbox)] == ["s1@example.com"]
    assert await db[READINESS_REMINDERS].count_documents({"status": "skipped", "user_id": u5}) == 1
    assert await AR.send_queued(db, outbox, at=morning) == 0  # nothing left


async def test_coordinator_limits(owner, make_client, outbox, db, daytime):
    org, g, g2, uids, u5 = await risky(owner, make_client, outbox, db)
    oid = org["id"]
    c, _ = await coordinator(owner, make_client, outbox, oid, group_ids=[g2["id"]])
    outbox.sent.clear()
    d = (await c.get(f"{base(oid)}/at-risk")).json()
    assert [x["id"] for x in d["rows"]] == [await mid_of(db, u5)]
    m1 = await mid_of(db, uids[1])
    assert (await c.get(f"{base(oid)}/students/{m1}")).status_code == 404
    assert (await c.get(f"{base(oid)}/at-risk?group={g['id']}")).status_code == 404
    assert (await c.post(f"{base(oid)}/remind-all", json={"group": g["id"]})).status_code == 404
    out = (await c.post(f"{base(oid)}/remind", json={"ids": [m1]})).json()
    assert out["sent"] == 0 and out["reasons"]["notFound"] == 1 and reminders(outbox) == []
    assert (await c.post(f"{base(oid)}/plans", json={"ids": [m1]})).json()["reasons"]["notFound"] == 1
    all_ = (await c.post(f"{base(oid)}/plans/all", json={})).json()
    assert all_["assigned"] == 1 and all_["count"] == 1
    # the owner's plan for u1 can't be stopped by this coordinator
    p = (await owner.post(f"{base(oid)}/plans", json={"ids": [m1]})).json()["ids"][0]
    assert (await c.delete(f"{base(oid)}/plans/{p}")).status_code == 404
    # other organizations and other kinds of organization: 404
    other, _ = await second_org(owner)
    oc, _ = await coordinator(owner, make_client, outbox, other["id"], email="other@example.com")
    assert (await oc.get(f"{base(oid)}/at-risk")).status_code == 404
    assert (await oc.get(f"{base(other['id'])}/at-risk")).status_code == 404
    assert (await make_client().get(f"{base(oid)}/at-risk")).status_code in (401, 404)


async def test_plans_weakest_skills_progress_home_daily_and_card(owner, make_client, outbox, db, daytime):
    org, g, g2, uids, u5 = await risky(owner, make_client, outbox, db)
    oid = org["id"]
    m1 = await mid_of(db, uids[1])
    out = (await owner.post(f"{base(oid)}/plans", json={"ids": [m1]})).json()
    assert out["assigned"] == 1
    p = await db[READINESS_PLANS].find_one({"user_id": uids[1]})
    assert p["kind"] == "catchup" and p["skills"] == ["aptitude", "sql"]  # u1: aptitude 30, sql 35
    assert p["org_id"] == oid and len(p["days"]) == 14 and p["start"] == P.ist_day(daytime)
    for d in p["days"]:
        for t in d["tasks"]:
            assert t["path"].startswith("/") and "http" not in t["path"]
    assert await db[AUDIT_LOG].find_one({"action": "readiness_plan"})
    # one active plan per student from this college
    assert (await owner.post(f"{base(oid)}/plans", json={"ids": [m1]})).json()["reasons"]["hasPlan"] == 1
    # progress from existing activity: today's Daily practice set and a task's practice
    problem = next((t for d in p["days"] for t in d["tasks"] if t["type"] == "problem"), None)
    if problem:
        await db[CODING_PROGRESS].insert_one({"_id": f"{uids[1]}:{problem['ref']}", "user_id": uids[1],
                                              "pid": problem["ref"], "solved": True, "solved_at": now(),
                                              "started_at": now(), "updated_at": now()})  # fmt: skip
    today = P.ist_day(now())
    await db[DAILY_PROGRESS].insert_one({"_id": f"{uids[1]}:{today}", "user_id": uids[1], "day": today,
                                         "done": [], "complete": True, "updated_at": now()})  # fmt: skip
    card = (await owner.get(f"{base(oid)}/students/{m1}")).json()
    assert card["plan"]["daily"]["done"] >= (1 if today == p["start"] else 0)
    assert card["plan"]["tasks"]["total"] == 14 and card["plan"]["pct"] >= 0
    if problem:
        assert card["plan"]["tasks"]["done"] == 1
    # the TPO card: 5 scores, Overall, points, streak, sources, plan, last active
    assert [s["key"] for s in card["readiness"]["skills"]] == ["aptitude", "coding", "sql", "resume", "interview"]
    assert card["readiness"]["overall"]["score"] == 35 and card["points"] == {"total": 200, "week": 10}
    assert card["streak"] == 1 and card["lastActive"] and card["atRisk"] is True and card["name"]
    assert isinstance(card["readiness"]["sources"], list)
    row = next(x for x in (await owner.get(f"{base(oid)}/at-risk")).json()["rows"] if x["id"] == m1)
    assert row["plan"]["id"] == p["_id"] and row["plan"]["status"] == "active"
    # the student's Home and Daily practice: test_student_sees_assigned_plan_on_home
    # stop the plan
    assert (await owner.delete(f"{base(oid)}/plans/{p['_id']}")).json()["status"] == "stopped"
    assert (await db[READINESS_PLANS].find_one({"_id": p["_id"]}))["status"] == "stopped"
    assert await db[AUDIT_LOG].find_one({"action": "readiness_plan_stop"})


async def test_plans_all_at_risk_in_filter(owner, make_client, outbox, db, daytime):
    org, g, g2, uids, u5 = await risky(owner, make_client, outbox, db)
    oid = org["id"]
    out = (await owner.post(f"{base(oid)}/plans/all", json={"dept": "ECE"})).json()
    assert out["count"] == 1 and out["assigned"] == 1
    assert await db[READINESS_PLANS].distinct("user_id") == [uids[1]]
    out = (await owner.post(f"{base(oid)}/plans/all", json={})).json()
    assert out["assigned"] == 1 and out["reasons"]["hasPlan"] == 1
    assert sorted(await db[READINESS_PLANS].distinct("user_id")) == sorted([uids[1], u5])


async def test_student_sees_assigned_plan_on_home(owner, make_client, outbox, db, daytime):
    from tests.test_college_drives import students
    from tests.test_orgs import setup_group

    org, g = await setup_group(owner)
    ((c, mid),) = await students(make_client, outbox, 1)
    out = (await owner.post(f"{base(org['id'])}/plans", json={"ids": [mid]})).json()
    assert out["assigned"] == 1  # no snapshot yet: scores worked out now
    home = (await c.get("/api/me/readiness")).json()
    assert len(home["plans"]) == 1
    v = home["plans"][0]
    assert v["kind"] == "catchup" and v["from"] == org["name"] and v["status"] == "active"
    assert len(v["days"]) == 14 and v["dailyPath"] == "/me/practice/daily" and v["pct"] == 0
    mine = (await c.get("/api/me/readiness/plans")).json()
    assert mine["plans"][0]["id"] == v["id"] and mine["todayTasks"][0]["n"] == 1
    assert mine["todayTasks"][0]["tasks"][0]["path"].startswith("/")
    assert (await make_client().get("/api/me/readiness/plans")).status_code == 401


async def test_download_my_data_erase_and_retention(owner, make_client, outbox, db, daytime, monkeypatch):
    from app.hire.vetting import access
    from tests.test_college_drives import students
    from tests.test_orgs import setup_group

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    org, g = await setup_group(owner)
    (c, mid), (c2, mid2) = await students(make_client, outbox, 2)
    await owner.post(f"{base(org['id'])}/plans", json={"ids": [mid, mid2]})
    await owner.post(f"{base(org['id'])}/remind", json={"ids": [mid, mid2]})
    exp = (await c.get("/api/me/data-export")).json()["collegePlans"]
    assert len(exp["plans"]) == 1 and exp["plans"][0]["kind"] == "catchup" and "user_id" not in exp["plans"][0]
    assert len(exp["reminders"]) == 1 and exp["reminders"][0]["status"] == "sent"
    keys = {x["key"] for x in await RT.schedule(db)}
    assert {"readiness_plans", "readiness_reminders"} <= keys
    assert RT.TYPES["readiness_plans"].collection == READINESS_PLANS and RT.TYPES["readiness_plans"].days == 365
    assert RT.TYPES["readiness_reminders"].collection == READINESS_REMINDERS
    uid = (await db[MEMBERSHIPS].find_one({"_id": mid}))["user_id"]
    out = await erase_user_data(db, uid)
    assert out["readiness_plans"] == 1 and out["readiness_reminders"] == 1
    assert await db[READINESS_PLANS].count_documents({"user_id": uid}) == 0
    assert await db[READINESS_PLANS].count_documents({}) == 1  # the other student's plan stays
    assert await db[READINESS_REMINDERS].count_documents({}) == 1


async def test_demo_college_list_and_no_emails(owner, db, outbox, daytime, no_whatsapp):
    from app.orgs import demo

    await demo.create_demo(db)
    d = (await owner.get(f"{base(demo.ORG_ID)}/at-risk?limit=5000")).json()
    assert d["total"] > 0 and len(d["rows"]) == d["total"]
    assert all(r["reasons"] for r in d["rows"])
    outbox.sent.clear()
    out = (await owner.post(f"{base(demo.ORG_ID)}/remind-all", json={})).json()
    assert out["sent"] == 0 and out["reasons"]["demo"] == d["total"] and reminders(outbox) == []
    card = (await owner.get(f"{base(demo.ORG_ID)}/students/{d['rows'][0]['id']}")).json()
    assert len(card["readiness"]["skills"]) == 5
    assert (await owner.post(f"{base(demo.ORG_ID)}/plans/all", json={})).json()["assigned"] == d["total"]
    await demo.remove_demo(db)
    assert await db[READINESS_PLANS].count_documents({}) == 0
