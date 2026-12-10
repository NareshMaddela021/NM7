"""College Dashboard reports (Plan C, C5; needs MongoDB, runs in CI): the readiness report PDF, the student CSV, the
NAAC / NIRF-friendly stats and the Monday email to the college's Owner. Consent (students who stopped sharing, left or
were rejected never appear in the PDF, the CSV, the stats or the email), the Dashboard filters, coordinator group
limits and roles, formula-safe CSV cells, the Activity log, the weekly email's once-a-week claim, its quiet rules
(time of day, opt-out, no sharing students, demo colleges) and that it never uses WhatsApp / SMS; Download my data and
erase for the staff switch. Made-up people and data only."""

import csv
import inspect
import io
import re
from datetime import datetime, time, timedelta

import pytest
from pypdf import PdfReader

from app.college import reminders as WA
from app.college import reports as REP
from app.core.db import AUDIT_LOG, MEMBERSHIPS, ORG_STAFF, ORGANIZATIONS, READINESS_PLANS, READINESS_WEEKLY, USERS
from app.core.time import IST, now
from app.hire.vetting.trust import data_export
from app.me.erase import erase_account
from tests.test_college_dashboard import seeded
from tests.test_orgs_phase2 import coordinator, second_org

SUBJECT = "placement readiness this week"
HIDDEN = ("Student s2", "Student s3", "Student s4")  # stopped sharing, left, rejected (all Overall 90)


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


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


def rows_of(r):
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/csv")
    return list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))


def pdf_text(r):
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf"
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)


def monday(hour, weeks=0):
    d = now().astimezone(IST).date()
    d = d - timedelta(days=d.weekday()) + timedelta(weeks=weeks)
    return datetime.combine(d, time(hour, 0), tzinfo=IST)


async def test_student_csv_consent_columns_escaping_and_log(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    await db[USERS].update_one({"_id": uids[0]}, {"$set": {"name": "=SUM(A1:A9)", "nm7_id": "NM7-26-0001"}})
    rows = rows_of(await owner.get(f"{base(oid)}/export.csv"))
    head, body = rows[0], rows[1:]
    assert head[:5] == ["Name", "Department", "Batch", "Group", "nm7 ID"] and head[-3:] == [
        "At-risk reasons", "Catch-up plan", "Drive prep sprints"]  # fmt: skip
    assert len(body) == 3  # u0, u1, u5: only students who share
    names = [r[0] for r in body]
    assert "'=SUM(A1:A9)" in names and not any(n.startswith("=") for n in names)
    assert not any(h in "\n".join(",".join(r) for r in rows) for h in HIDDEN)
    by = {r[0]: dict(zip(head, r, strict=True)) for r in body}
    me = by["'=SUM(A1:A9)"]
    assert (me["Department"], me["Batch"], me["nm7 ID"], me["Overall"], me["Band"]) == (
        "CSE", "2026", "NM7-26-0001", "80", "Placement ready")  # fmt: skip
    assert (me["Aptitude"], me["Coding"], me["SQL"], me["Resume"], me["Interview"]) == ("80", "85", "75", "80", "")
    assert me["At-risk reasons"] == ""
    low = next(v for k, v in by.items() if v["Overall"] == "35")
    assert "Aptitude 30" in low["At-risk reasons"] and low["Department"] == "ECE"
    entry = await db[AUDIT_LOG].find_one({"action": "readiness_export"})
    assert entry and entry["data"]["rows"] == 3 and entry["data"]["format"] == "csv"
    # the Dashboard filters
    assert len(rows_of(await owner.get(f"{base(oid)}/export.csv?group={g2['id']}"))) == 2
    assert len(rows_of(await owner.get(f"{base(oid)}/export.csv?batch=2026&dept=cse"))) == 3
    assert len(rows_of(await owner.get(f"{base(oid)}/export.csv?dept=ECE"))) == 2
    # a student who stops sharing disappears at once
    await db[MEMBERSHIPS].update_one({"user_id": uids[0]}, {"$set": {"consent.given": False}})
    assert len(rows_of(await owner.get(f"{base(oid)}/export.csv"))) == 1 + 2


async def test_csv_shows_plan_and_sprint_progress(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    r = await owner.post(f"{base(oid)}/plans/all", json={})
    assert r.status_code == 201, r.text
    assert await db[READINESS_PLANS].count_documents({"org_id": oid}) >= 1
    rows = rows_of(await owner.get(f"{base(oid)}/export.csv"))
    plan_col = rows[0].index("Catch-up plan")
    assert any("% done" in r[plan_col] for r in rows[1:])


async def test_pdf_and_stats_consent_filters_and_log(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    t = pdf_text(await owner.get(f"{base(oid)}/report.pdf"))
    for part in ("Placement readiness report", "Departments and skills", "How ready they are", "Readiness over 8 weeks",
                 "Top performers", "not official placement figures"):  # fmt: skip
        assert part in t, part
    assert "Student s0" in t and not any(h in t for h in HIDDEN)
    assert "Student t0" not in pdf_text(await owner.get(f"{base(oid)}/report.pdf?group={g['id']}"))
    assert await db[AUDIT_LOG].count_documents({"action": "readiness_report"}) == 2
    d = (await owner.get(f"{base(oid)}/reports")).json()
    s = d["stats"]
    assert (s["students"], s["ready"], s["readyPct"]) == (3, 1, 33)
    assert {b["key"]: b["n"] for b in s["bands"]}["starting"] == 1
    assert [x["dept"] for x in s["departments"]] == ["CSE", "ECE"]
    assert "not official" in s["note"] and d["can"] == {"pdf": True, "csv": True, "stats": True}
    assert not any(h in repr(d) for h in (*HIDDEN, "Student s0"))  # counts only
    ece = (await owner.get(f"{base(oid)}/reports?dept=ece")).json()["stats"]
    assert ece["students"] == 1 and ece["departments"][0]["dept"] == "ECE"
    rows = rows_of(await owner.get(f"{base(oid)}/stats.csv"))
    assert "not official placement figures" in rows[1][0]
    assert ["Students sharing with the college", "3"] in rows and not any(h in repr(rows) for h in HIDDEN)
    assert await db[AUDIT_LOG].count_documents({"action": "readiness_stats_export"}) == 1


async def test_coordinator_scope_roles_and_other_orgs(owner, make_client, outbox, db):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    c, _ = await coordinator(owner, make_client, outbox, oid, group_ids=[g2["id"]])
    rows = rows_of(await c.get(f"{base(oid)}/export.csv"))
    assert [r[0] for r in rows[1:]] == ["Student t0"]  # only their group
    assert "Student s0" not in pdf_text(await c.get(f"{base(oid)}/report.pdf"))
    assert (await c.get(f"{base(oid)}/reports")).json()["stats"]["students"] == 1
    assert (await c.get(f"{base(oid)}/export.csv?group={g['id']}")).status_code == 404
    st = (await c.get(f"{base(oid)}/reports")).json()["weekly"]
    assert (
        st["eligible"] is True
    )  # PR D: limited to some groups: their own groups' email (tests/test_college_coordinators.py)
    assert (await c.put(f"{base(oid)}/weekly-email", json={"on": True})).status_code == 200
    v, _ = await coordinator(owner, make_client, outbox, oid, email="viewer@example.com", role="viewer")
    assert (await v.get(f"{base(oid)}/export.csv")).status_code == 403  # the student CSV needs "export"
    assert (await v.get(f"{base(oid)}/report.pdf")).status_code == 200
    assert (await v.get(f"{base(oid)}/reports")).json()["can"] == {"pdf": True, "csv": False, "stats": True}
    o2, _ = await second_org(owner)  # not a college
    assert (await owner.get(f"{base(o2['id'])}/export.csv")).status_code == 404
    assert (await c.get(f"{base(o2['id'])}/reports")).status_code == 404


async def tpo(owner, make_client, outbox, oid):
    c, s = await coordinator(owner, make_client, outbox, oid, email="tpo@example.com", role="owner")
    return c, s


async def test_weekly_email_once_a_week_counts_only_never_whatsapp(owner, make_client, outbox, db, no_whatsapp):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    c, _ = await tpo(owner, make_client, outbox, oid)
    outbox.sent.clear()
    assert await REP.weekly_if_due(db, outbox, monday(8)) == 0  # Monday before 9 AM IST: nothing
    assert await REP.weekly_if_due(db, outbox, monday(9)) == 1
    mails = [m for m in outbox.sent if SUBJECT in m.subject]
    assert len(mails) == 1 and mails[0].to == "tpo@example.com"
    body = mails[0].text
    assert "Students sharing with the college: 3" in body and f"/org/{oid}/dashboard" in body
    assert "Top performers: Student s0" in body and "Student s0 (" not in body
    assert not any(h in body for h in HIDDEN)
    top = next(line for line in body.splitlines() if "Top performers" in line)
    assert not re.search(r"\b\d+\b", top)  # no student's own score next to the names (only "Student s0" etc.)
    # once per college per week, whichever pass or instance gets there
    assert await REP.weekly_if_due(db, outbox, monday(10)) == 0
    assert await REP.weekly_if_due(db, outbox, monday(9) + timedelta(days=1)) == 0
    log = await db[READINESS_WEEKLY].find_one({"org_id": oid})
    assert log["status"] == "sent" and log["sent"] == 1 and log["numbers"]["joined"] == 3
    assert "Student" not in repr(log) and "tpo@" not in repr(log)  # counts only, no recipients
    # next week: the change from this week's email
    await db[MEMBERSHIPS].update_one({"user_id": uids[0]}, {"$set": {"consent.given": False}})
    assert await REP.weekly_if_due(db, outbox, monday(9, weeks=1)) == 1
    nxt = [m for m in outbox.sent if SUBJECT in m.subject][-1].text
    assert "Students sharing with the college: 2" in nxt and "down 1 from last week" in nxt
    assert "Student s0" not in nxt  # stopped sharing: never named again
    st = (await c.get(f"{base(oid)}/reports")).json()["weekly"]
    assert st["eligible"] and st["on"] and st["lastSent"]


async def test_weekly_email_quiet_rules_and_opt_out(owner, make_client, outbox, db, no_whatsapp):
    org, g, g2, uids, u5 = await seeded(owner, make_client, outbox, db)
    oid = org["id"]
    c, s = await tpo(owner, make_client, outbox, oid)
    outbox.sent.clear()
    assert await REP.weekly_if_due(db, outbox, monday(22)) == 0  # never at night
    assert await REP.weekly_if_due(db, outbox, monday(12) + timedelta(days=3)) == 0  # Thursday: too late this week
    r = await c.put(f"{base(oid)}/weekly-email", json={"on": False})
    assert r.status_code == 200 and r.json()["on"] is False
    assert await db[AUDIT_LOG].count_documents({"action": "readiness_weekly_email"}) == 1
    assert await REP.weekly_if_due(db, outbox, monday(12)) == 0  # turned off: no email, and no claim
    assert await db[READINESS_WEEKLY].count_documents({"org_id": oid}) == 0
    assert (await c.put(f"{base(oid)}/weekly-email", json={"on": True})).json()["on"] is True
    # no sharing students: quiet (claimed, nothing sent)
    await db[MEMBERSHIPS].update_many({"org_id": oid}, {"$set": {"consent.given": False}})
    assert await REP.weekly_if_due(db, outbox, monday(12)) == 0
    assert (await db[READINESS_WEEKLY].find_one({"org_id": oid}))["status"] == "skipped"
    assert not [m for m in outbox.sent if SUBJECT in m.subject]
    # a demo college never gets it
    await db[MEMBERSHIPS].update_many({"org_id": oid}, {"$set": {"consent.given": True}})
    await db[READINESS_WEEKLY].delete_many({})
    await db[ORGANIZATIONS].update_one({"_id": oid}, {"$set": {"demo": True}})
    assert await REP.weekly_if_due(db, outbox, monday(12)) == 0
    # the staff switch: Download my data and erase
    uid = (await db[ORG_STAFF].find_one({"_id": s["id"]}))["user_id"]
    assert await REP.export(db, uid) == [{"college": org["name"], "weeklyEmail": "on"}]
    assert '"collegeWeeklyEmail": await college_reports.export(db, uid)' in inspect.getsource(data_export)
    await erase_account(db, uid)
    assert "readiness_weekly_off" not in (await db[ORG_STAFF].find_one({"_id": s["id"]}))
