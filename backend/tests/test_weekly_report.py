"""P2e: the weekly report email for every job seeker (app/autoapply/weekly.py): opt-in with its own consent purpose,
the numbers (applied, replies, interviews, time saved), nothing to report = no email, one email a week (also with the
Auto Apply week), English / Telugu / Hindi, the stop link, and Admin's preview and sent counts."""

from datetime import timedelta

import pytest
from bson import ObjectId

from app.autoapply import weekly
from app.core.db import APPLICATIONS, AUTO_REPLIES, TRUST_CONSENTS, USERS, WEEKLY_REPORTS
from app.core.time import IST, now
from app.site import save_site
from app.trust import consent as C
from tests.conftest import signup

EMAIL = "sai@example.com"
ME = "/api/me/weekly-report"


@pytest.fixture
def monday(monkeypatch):
    """Today counts as the weekly day; the pass runs at 11:00 IST today."""
    monkeypatch.setattr(weekly, "WEEKDAY", now().astimezone(IST).weekday())
    return now().astimezone(IST).replace(hour=11, minute=0)


async def seeker(client, outbox, db, opt_in=True, email=EMAIL):
    await signup(client, outbox, email=email)
    uid = (await db[USERS].find_one({"email_lc": email}))["_id"]
    if opt_in:
        r = await client.put(ME, json={"on": True, "consent": True})
        assert r.status_code == 200, r.text
        assert r.json()["on"] is True
    return uid


async def apply(db, uid, n=1, status="applied"):
    t = now()
    for _ in range(n):
        tl = [{"status": "applied", "at": t}] + ([{"status": status, "at": t}] if status != "applied" else [])
        j = str(ObjectId())
        doc = {"_id": str(ObjectId()), "user_id": uid, "job_id": j, "key": f"job:{j}", "status": status,
               "timeline": tl, "created_at": t, "updated_at": t}  # fmt: skip
        await db[APPLICATIONS].insert_one(doc)


def reports(outbox, to=EMAIL):
    return [m for m in outbox.sent if m.to == to and m.subject in {x["subject"] for x in weekly.TEXT.values()}]


async def test_opt_in_needs_the_consent_and_off_takes_it_back(client, outbox, db):
    await seeker(client, outbox, db, opt_in=False)
    d = (await client.get(ME)).json()
    assert d["on"] is False and d["purpose"] == "weekly_report" and "Once a week" in d["text"]
    assert d["minutesPerApplication"] == weekly.MINUTES_PER_APPLICATION == 6
    r = await client.put(ME, json={"on": True})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    assert (await client.put(ME, json={"on": True, "consent": True})).json()["on"] is True
    row = await db[TRUST_CONSENTS].find_one({"purpose": "weekly_report"})
    assert row["channel"] == "settings" and row["withdrawn_at"] is None
    assert (await client.put(ME, json={"on": False})).json()["on"] is False
    assert (await db[TRUST_CONSENTS].find_one({"purpose": "weekly_report"}))["withdrawn_at"] is not None


async def test_numbers_and_the_email(client, outbox, db, monday):
    uid = await seeker(client, outbox, db)
    await apply(db, uid, 3)
    await apply(db, uid, 1, "interview")
    await apply(db, uid, 1, "rejected")
    await db[AUTO_REPLIES].insert_one({"_id": str(ObjectId()), "user_id": uid, "received_at": now()})
    old = now() - timedelta(days=10)  # last week's: not counted
    await db[APPLICATIONS].insert_one(
        {
            "_id": "old",
            "user_id": uid,
            "key": "job:old",
            "status": "interview",
            "created_at": old,
            "timeline": [{"status": "interview", "at": old}],
        }
    )
    n = await weekly.report_numbers(db, uid)
    assert n == {"applied": 5, "replies": 3, "interviews": 1, "minutesSaved": 30}
    assert await weekly.send_reports(db, outbox, t=monday) == 1
    [m] = reports(outbox)
    assert m.subject == "Your job search this week"
    for line in ("Applied: 5", "Replies from companies: 3", "Interviews: 1", "Time saved: about 30 minutes"):
        assert line in m.text and line in m.html
    assert "/me/jobs" in m.text and "k=weekly" in m.text and "max-width:480px" in m.html
    assert "List-Unsubscribe" in m.headers
    # once a week: the next pass sends nothing
    assert await weekly.send_reports(db, outbox, t=monday) == 0
    assert len(reports(outbox)) == 1
    assert (await db[WEEKLY_REPORTS].find_one({"_id": weekly.week_key(monday)}))["report"] == 1


async def test_hours_and_telugu(client, outbox, db, monday):
    uid = await seeker(client, outbox, db)
    await apply(db, uid, 12)  # 72 minutes
    await db[USERS].update_one({"_id": uid}, {"$set": {"simple.lang": "te"}})
    await save_site(db, {"languages": {"te_hi": True}})
    assert await weekly.send_reports(db, outbox, t=monday) == 1
    m = outbox.sent[-1]
    assert m.subject == weekly.TEXT["te"]["subject"] and "1 గం 12 ని" in m.text


async def test_hidden_languages_fall_back_to_english(client, outbox, db, monday):
    uid = await seeker(client, outbox, db)
    await apply(db, uid, 1)
    await db[USERS].update_one({"_id": uid}, {"$set": {"simple.lang": "hi"}})
    assert await weekly.send_reports(db, outbox, t=monday) == 1
    assert outbox.sent[-1].subject == "Your job search this week"


async def test_who_gets_it(client, outbox, db, monday, monkeypatch):
    # not opted in: nothing
    uid = await seeker(client, outbox, db, opt_in=False)
    await apply(db, uid, 2)
    assert await weekly.send_reports(db, outbox, t=monday) == 0
    # nothing to report: nothing, counted as empty
    await client.put(ME, json={"on": True, "consent": True})
    await db[APPLICATIONS].delete_many({})
    assert await weekly.send_reports(db, outbox, t=monday) == 0
    assert (await db[WEEKLY_REPORTS].find_one({"_id": weekly.week_key(monday)}))["empty"] == 1
    # every email off, demo people, bounced addresses: nothing
    await apply(db, uid, 2)
    for sets in ({"notify.email": False}, {"demo": True}, {"email_bounced": True}):
        await db[USERS].update_one({"_id": uid}, {"$set": {**sets, "weekly_report.week": None}})
        assert await weekly.send_reports(db, outbox, t=monday) == 0
        await db[USERS].update_one({"_id": uid}, {"$unset": {k: "" for k in sets}})
    # not the weekly day, or before 10:00 IST: nothing
    await db[USERS].update_one({"_id": uid}, {"$set": {"weekly_report.week": None}})
    assert await weekly.send_reports(db, outbox, t=monday.replace(hour=8)) == 0
    monkeypatch.setattr(weekly, "WEEKDAY", -1)
    assert await weekly.send_reports(db, outbox, t=monday) == 0
    assert reports(outbox) == []


async def test_auto_apply_week_counts_as_this_weeks_email(client, outbox, db, monday):
    uid = await seeker(client, outbox, db)
    await apply(db, uid, 2)
    await db[USERS].update_one({"_id": uid}, {"$set": {"auto_week": weekly.week_key(monday)}})
    assert await weekly.send_reports(db, outbox, t=monday) == 0
    # an Auto Apply person whose run hasn't happened yet this morning waits for it (until 14:00 IST)
    await db[USERS].update_one({"_id": uid}, {"$set": {"auto_week": None, "auto_apply.on": True}})
    await save_site(db, {"auto_apply": {"on": True}})
    assert await weekly.send_reports(db, outbox, t=monday) == 0
    assert await weekly.send_reports(db, outbox, t=monday.replace(hour=15)) == 1
    # and once this report went, the Auto Apply week does not go too
    u = await db[USERS].find_one({"_id": uid})
    assert u["weekly_report"]["week"] == weekly.week_key(monday)


async def test_stop_link_takes_the_consent_back(client, outbox, db, monday):
    uid = await seeker(client, outbox, db)
    await apply(db, uid, 1)
    await weekly.send_reports(db, outbox, t=monday)
    tok = weekly.report_unsub_token(uid)
    assert tok in outbox.sent[-1].text
    bad = await client.post("/api/public/weekly-report/stop", json={"token": "x" * 20})
    assert bad.status_code == 404
    assert (await client.post("/api/public/weekly-report/stop", json={"token": tok})).json() == {"ok": True}
    assert not await C.has(db, uid, "weekly_report")
    assert (await client.get(ME)).json()["on"] is False


async def test_admin_preview_and_counts(client, outbox, db, monday, admin_client):
    uid = await seeker(client, outbox, db)
    await apply(db, uid, 4)
    a = await admin_client()
    d = (await a.get("/api/admin/weekly-report")).json()
    assert d["weeks"] == [] and d["optedIn"] == 1 and d["minutesPerApplication"] == 6 and d["preview"] is None
    p = (await a.get("/api/admin/weekly-report", params={"user": EMAIL})).json()["preview"]
    assert p["userId"] == uid and p["wouldSend"] is True and p["numbers"]["minutesSaved"] == 24
    assert "Applied: 4" in p["text"] and weekly.report_unsub_token(uid) not in p["text"] + p["html"]
    await weekly.send_reports(db, outbox, t=monday)
    d = (await a.get("/api/admin/weekly-report", params={"user": uid})).json()
    assert d["weeks"][0]["sent"] == 1 and d["weeks"][0]["week"] == weekly.week_key(monday)
    assert d["preview"]["wouldSend"] is False and "already had this week's email" in d["preview"]["why"]
    assert (await a.get("/api/admin/weekly-report", params={"user": "nobody@example.com"})).status_code == 404
    assert (await client.get("/api/admin/weekly-report")).status_code in (401, 403)


async def test_auto_apply_v1_week_skips_after_the_report(client, outbox, db, monkeypatch):
    from app.autoapply import summary
    from app.core.time import ist_day

    uid = await seeker(client, outbox, db)
    await apply(db, uid, 1)
    await db[APPLICATIONS].update_many({"user_id": uid}, {"$set": {"origin": "auto"}})
    monday = now().astimezone(IST) - timedelta(days=now().astimezone(IST).weekday())
    monkeypatch.setattr(summary, "now", lambda: monday)
    wk = weekly.week_key(monday)
    await db[USERS].update_one({"_id": uid}, {"$set": {"weekly_report.week": wk, "auto_summary_day": ist_day()}})
    got = await summary.after_run(db, outbox, await db[USERS].find_one({"_id": uid}), ist_day())
    assert got["weekly"] is False
    # without this week's report it goes, marks the week, and is counted as an Auto Apply week
    await db[USERS].update_one({"_id": uid}, {"$set": {"weekly_report.week": None}})
    got = await summary.after_run(db, outbox, await db[USERS].find_one({"_id": uid}), ist_day())
    assert got["weekly"] is True
    assert (await db[USERS].find_one({"_id": uid}))["weekly_report"]["week"] == wk
    assert (await db[WEEKLY_REPORTS].find_one({"_id": wk}))["auto_apply"] == 1
    assert await weekly.send_reports(db, outbox, t=monday.replace(hour=11)) == 0  # (not the weekly day here anyway)


async def test_minutes_per_application_comes_from_admin_settings(client, outbox, db, monday, admin_client):
    """Admin → Auto Apply's "Minutes one application takes by hand" (default 6, 1-60, in the activity log) is the
    number the weekly email, the person's settings text and Admin's weekly panel use."""
    from app.core.db import AUDIT_LOG
    from tests.test_auto_apply_admin import DEFAULTS

    uid = await seeker(client, outbox, db)
    await apply(db, uid, 4)
    owner = await admin_client("owner")
    assert (await owner.get("/api/admin/weekly-report")).json()["minutesPerApplication"] == 6
    for bad in (0, 61, "x"):
        r = await owner.put("/api/admin/auto-apply/settings", json={**DEFAULTS, "minutesPerApp": bad})
        assert r.status_code in (400, 422)
    r = await owner.put("/api/admin/auto-apply/settings", json={**DEFAULTS, "minutesPerApp": 10})
    assert r.status_code == 200 and r.json()["minutesPerApp"] == 10
    log = await db[AUDIT_LOG].find_one({"action": "auto_apply.admin_settings"})
    assert log["data"]["minutes_per_app"] == [6, 10]
    assert (await client.get(ME)).json()["minutesPerApplication"] == 10
    assert (await owner.get("/api/admin/weekly-report")).json()["minutesPerApplication"] == 10
    assert (await weekly.report_numbers(db, uid))["minutesSaved"] == 40
    assert await weekly.send_reports(db, outbox, t=monday) == 1
    assert "Time saved: about 40 minutes" in reports(outbox)[-1].text


def test_per_app_keeps_within_bounds():
    assert weekly.per_app({"auto_apply": {}}) == 6
    assert weekly.per_app({"auto_apply": {"minutes_per_app": 12}}) == 12
    assert weekly.per_app({"auto_apply": {"minutes_per_app": 999}}) == 60
    assert weekly.per_app({"auto_apply": {"minutes_per_app": -3}}) == 1
    assert weekly.per_app({"auto_apply": {"minutes_per_app": "bad"}}) == 6
    assert weekly.minutes_saved(3, 10) == 30


def test_auto_apply_week_line_uses_the_setting():
    w = {"sent": 3, "byChannel": [], "viewed": 0, "replies": 0, "interviews": 0, "waiting": 0, "ready": 0,
         "mode": "approve", "approvals": 0, "digest": []}  # fmt: skip
    assert "Time saved: about 18 minutes." in weekly._lines(w)  # the default, 6
    assert "Time saved: about 30 minutes." in weekly._lines({**w, "perApp": 10})
