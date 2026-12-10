"""College bulk invite (API, needs Mongo): check, send, the one-click personal join link (single use, expiry, the
same consent rule as a join code), seats, role access, the hourly cap and the queue, the one reminder, bounces and
email fixes, the CSV export, email only (never WhatsApp or SMS), Download my data, erase and retention.
Made-up students only (@example.com)."""

import re
from datetime import timedelta

import pytest

from app.college import bulk_invite as BI
from app.core.db import AUDIT_LOG, MEMBERSHIPS, ORGANIZATIONS, RATE_EVENTS, STUDENT_INVITES, USERS
from app.core.time import now
from app.me.erase import erase_user_data
from app.trust.retention import TYPES, clean_type
from tests.test_college_drives import campus
from tests.test_orgs import member
from tests.test_orgs_phase2 import coordinator, second_org

MSG = "Dear {name}, {college} invites you to join {group} for placements."
TOKEN = re.compile(r"/college-invite/([0-9a-f]{40})")


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


def rows(n, start=0, dept="CSE", batch="2026"):
    return [
        {
            "rollNo": f"21A{i:03d}",
            "name": f"Student {i}",
            "email": f"st{i}@example.com",
            "department": dept,
            "batch": batch,
        }
        for i in range(start, start + n)
    ]


async def college(owner):
    org, _ = await campus(owner)
    return org, f"/api/org/{org['id']}/bulk-invite"


async def send(c, base, body_rows, **kw):
    return await c.post(f"{base}/send", json={"rows": body_rows, "message": MSG, **kw})


def token_for(outbox, email):
    m = next(m for m in reversed(outbox.sent) if m.to == email and "/college-invite/" in m.text)
    return TOKEN.search(m.text).group(1)


def daytime():
    return now().replace(hour=6, minute=0, second=0, microsecond=0)  # 11:30 IST: outside the quiet hours


async def test_check_finds_problems_and_fixes_and_logs_the_upload(owner, db):
    org, base = await college(owner)
    body = [
        *rows(2),
        {"rollNo": "21A001", "name": "Copy", "email": "copy@example.com", "department": "Electrical", "batch": "2026"},
        {"rollNo": "21A009", "name": "No Mail", "email": "", "department": "Comp Sci", "batch": "2026"},
        {"rollNo": "21A010", "name": "Bad", "email": "bad@", "department": "Zoology", "batch": "2026"},
    ]
    r = await owner.post(f"{base}/check", json={"rows": body, "fileName": "students.xlsx"})
    assert r.status_code == 200, r.text
    out = r.json()
    probs = [[p["code"] for p in x["problems"]] for x in out["rows"]]
    assert probs == [
        [],
        ["roll_duplicate"],
        ["roll_duplicate"],
        ["email_missing"],
        ["email_invalid", "department_unknown"],
    ]
    assert out["rows"][2]["fixes"] == [{"field": "department", "from": "Electrical", "to": "EEE"}]
    assert out["rows"][3]["department"] == "CSE"
    assert out["summary"]["problems"] == 4 and out["summary"]["ready"] == 1
    entry = await db[AUDIT_LOG].find_one({"action": "bulk_invite_upload"})
    assert entry and entry["data"]["file"] == "students.xlsx" and entry["data"]["orgs"] == [org["id"]]
    assert "st0@example.com" not in str(entry)  # the log keeps counts, never the rows
    # problems block sending unless the coordinator skips them
    r = await send(owner, base, body)
    assert r.status_code == 400 and r.json()["error"]["code"] == "rows_have_problems"
    r = await send(owner, base, body, skipProblems=True)
    assert r.status_code == 200, r.text
    assert (r.json()["invited"], r.json()["skipped"]) == (1, 4)


async def test_link_is_personal_single_use_and_shares_nothing_until_consent(owner, make_client, outbox, db):
    org, base = await college(owner)
    r = await send(owner, base, rows(3), expiryDays=14)
    assert r.status_code == 200, r.text
    assert (r.json()["invited"], r.json()["sentNow"], r.json()["groupsMade"]) == (3, 3, 1)
    mail = next(m for m in outbox.sent if m.to == "st0@example.com")
    assert "Student 0" in mail.text and "JNTU Anantapur" in mail.subject and "CSE 2026" in mail.text
    assert "You choose what to share" in mail.text and "expires in 14 days" in mail.text
    inv = await db[STUDENT_INVITES].find_one({"email_lc": "st0@example.com"})
    token = token_for(outbox, "st0@example.com")
    assert inv["token_hash"] and token not in str(inv)  # only a keyed hash is stored
    # a student opens the link and signs in: nothing is shared yet
    student, _ = await member(make_client, outbox, "st0@example.com", "Student 0")
    info = (await student.get(f"/api/public/college-invites/{token}")).json()
    assert info["groupName"] == "CSE 2026" and info["prefill"] == {"roll": "21A000"} and "@example.com" in info["email"]
    assert info["email"] != "st0@example.com"  # masked
    assert (await db[STUDENT_INVITES].find_one({"_id": inv["_id"]}))["opened_at"]
    assert await db[MEMBERSHIPS].count_documents({"org_id": org["id"]}) == 0
    r = await student.post(f"/api/me/college-invites/{token}/join", json={"consent": False, "resumeId": "r1"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_required"
    assert await db[MEMBERSHIPS].count_documents({"org_id": org["id"]}) == 0
    # someone else signed in can't use it
    other, _ = await member(make_client, outbox, "other@example.com", "Other")
    r = await other.post(f"/api/me/college-invites/{token}/join", json={"consent": True, "resumeId": "r1"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_mismatch"
    # with consent: the usual join, no join code needed, the roll number filled in
    r = await student.post(f"/api/me/college-invites/{token}/join", json={"consent": True, "resumeId": "r1"})
    assert r.status_code == 201, r.text
    m = await db[MEMBERSHIPS].find_one({"org_id": org["id"]})
    assert m["consent"]["given"] and m["field_values"]["roll"] == "21A000"
    assert (await db[STUDENT_INVITES].find_one({"_id": inv["_id"]}))["status"] == "joined"
    # single use
    r = await student.post(f"/api/me/college-invites/{token}/join", json={"consent": True, "resumeId": "r1"})
    assert r.status_code == 410 and r.json()["error"]["code"] == "invite_used"
    assert (await student.get(f"/api/public/college-invites/{token}")).status_code == 410
    # tracking
    t = (await owner.get(f"{base}/invites")).json()
    assert t["counts"]["joined"] == 1 and t["counts"]["not_opened"] == 2 and t["total"] == 3
    assert {x["state"] for x in t["rows"]} == {"joined", "not_opened"}
    # uploading the same list again: already invited / joined rows are skipped
    chk = (await owner.post(f"{base}/check", json={"rows": rows(3)})).json()
    assert [x.get("notice") for x in chk["rows"]] == ["already_joined", "already_invited", "already_invited"]
    assert (await send(owner, base, rows(3))).json()["error"]["code"] == "nothing_to_send"


async def test_expiry_and_resend_make_a_new_link(owner, make_client, outbox, db):
    _, base = await college(owner)
    await send(owner, base, rows(2), expiryDays=3)
    inv = await db[STUDENT_INVITES].find_one({"email_lc": "st1@example.com"})
    assert timedelta(days=2, hours=23) < inv["expires_at"] - now() <= timedelta(days=3)
    old = token_for(outbox, "st1@example.com")
    await db[STUDENT_INVITES].update_one({"_id": inv["_id"]}, {"$set": {"expires_at": now() - timedelta(minutes=1)}})
    r = await owner.get(f"/api/public/college-invites/{old}")
    assert r.status_code == 410 and r.json()["error"]["code"] == "invite_expired"
    student, _ = await member(make_client, outbox, "st1@example.com", "Student 1")
    r = await student.post(f"/api/me/college-invites/{old}/join", json={"consent": True, "resumeId": "r1"})
    assert r.status_code == 410
    assert (await owner.get(f"{base}/invites?state=expired")).json()["total"] == 1
    r = await owner.post(f"{base}/invites/{inv['_id']}/resend")
    assert r.status_code == 200 and r.json()["ok"]
    new = token_for(outbox, "st1@example.com")
    assert new != old
    assert (await owner.get(f"/api/public/college-invites/{old}")).status_code == 404
    assert (await owner.get(f"/api/public/college-invites/{new}")).status_code == 200
    # the expiry the coordinator picks stays within limits
    assert (await send(owner, base, rows(1, 5), expiryDays=90)).status_code == 422


async def test_seats_are_shown_and_enforced(owner, db):
    org, base = await college(owner)
    await db[ORGANIZATIONS].update_one({"_id": org["id"]}, {"$set": {"limit_overrides": {"members": 3}}})
    s = (await owner.get(base)).json()["seats"]
    assert (s["limit"], s["used"], s["waiting"], s["remaining"]) == (3, 0, 0, 3)
    r = await send(owner, base, rows(5))
    assert r.status_code == 409 and r.json()["error"]["code"] == "seats_exceeded"
    assert "3 seats left" in r.json()["error"]["message"]
    r = await send(owner, base, rows(3))  # up to the remaining seats is fine
    assert r.status_code == 200, r.text
    assert r.json()["seats"]["remaining"] == 0
    r = await send(owner, base, rows(1, 10))
    assert r.status_code == 409


async def test_who_can_use_it(owner, make_client, outbox, db):
    org, base = await college(owner)
    await send(owner, base, [*rows(1), *rows(1, 1, dept="ECE")])
    cse = next(g for g in (await owner.get(f"/api/org/{org['id']}")).json()["groupList"] if g["name"] == "CSE 2026")
    # a coordinator limited to CSE 2026: only that group, and no new groups
    c, _ = await coordinator(owner, make_client, outbox, org["id"], group_ids=[cse["id"]])
    t = (await c.get(f"{base}/invites")).json()
    assert [x["email"] for x in t["rows"]] == ["st0@example.com"]
    chk = (await c.post(f"{base}/check", json={"rows": [*rows(1, 5), *rows(1, 6, dept="MECH")]})).json()
    assert [[p["code"] for p in x["problems"]] for x in chk["rows"]] == [[], ["not_your_group"]]
    ece = await db[STUDENT_INVITES].find_one({"email_lc": "st1@example.com"})
    assert (await c.post(f"{base}/invites/{ece['_id']}/resend")).status_code == 404
    assert (await send(c, base, rows(1, 5))).status_code == 200
    # a viewer: 403; someone outside the college: 404; not a college: 404
    v, _ = await coordinator(owner, make_client, outbox, org["id"], email="view@example.com", role="viewer")
    assert (await v.get(base)).status_code == 403
    assert (await v.post(f"{base}/check", json={"rows": rows(1)})).status_code == 403
    stranger, _ = await member(make_client, outbox, "stranger@example.com", "Stranger")
    assert (await stranger.get(base)).status_code == 404
    o2, _ = await second_org(owner)
    assert (await owner.get(f"/api/org/{o2['id']}/bulk-invite")).status_code == 404


async def test_hourly_cap_queue_and_quiet_hours(owner, outbox, db, monkeypatch):
    monkeypatch.setattr(BI, "HOURLY_CAP", 2)
    _, base = await college(owner)
    r = (await send(owner, base, rows(5))).json()
    assert (r["sentNow"], r["queued"]) == (2, 3)
    assert await db[STUDENT_INVITES].count_documents({"status": "queued"}) == 3
    assert await BI.run(db, outbox, daytime()) == {}  # the hour's cap is used up
    night = daytime().replace(hour=17)  # 22:30 IST
    await db[RATE_EVENTS].delete_many({})  # an hour later
    assert await BI.run(db, outbox, night) == {}  # quiet hours: nothing automatic
    assert (await BI.run(db, outbox, daytime()))["sent"] == 2
    assert await db[STUDENT_INVITES].count_documents({"status": "queued"}) == 1


async def test_one_reminder_after_three_days_respecting_opt_out(owner, make_client, outbox, db):
    _, base = await college(owner)
    await send(owner, base, rows(3))
    t = daytime()
    await db[STUDENT_INVITES].update_many({}, {"$set": {"sent_at": t - timedelta(days=4)}})
    stop = token_for(outbox, "st2@example.com")
    assert (await owner.post(f"/api/public/college-invites/{stop}/stop")).status_code == 200
    await member(make_client, outbox, "st1@example.com", "Student 1")
    await db[USERS].update_one({"email_lc": "st1@example.com"}, {"$set": {"email_bounced": True}})  # an earlier bounce
    first = token_for(outbox, "st0@example.com")
    n = len(outbox.sent)
    assert (await BI.run(db, outbox, t))["reminded"] == 1
    assert [m.to for m in outbox.sent[n:]] == ["st0@example.com"] and outbox.sent[-1].subject.startswith("Reminder")
    assert first in outbox.sent[-1].text  # the same link as the invite
    assert await BI.run(db, outbox, t) == {}  # once only


async def test_email_only_never_whatsapp_or_sms(owner, make_client, outbox, db, monkeypatch):
    from app.college import reminders
    from app.trust.agent import meta, providers

    called = []

    async def boom(*a, **k):
        called.append(a)
        raise AssertionError("WhatsApp / SMS must never be used by bulk invite")

    monkeypatch.setattr(reminders.GATEWAY, "send", boom, raising=False)
    for cls in (meta.MetaCloud, providers.MockWhatsApp):
        monkeypatch.setattr(cls, "send_text", boom)
        monkeypatch.setattr(cls, "send_template", boom)
    _, base = await college(owner)
    body = [{**x, "phone": "98765 4321" + str(i)} for i, x in enumerate(rows(3))]
    assert (await send(owner, base, body)).status_code == 200
    inv = await db[STUDENT_INVITES].find_one({"email_lc": "st0@example.com"})
    assert (await owner.post(f"{base}/invites/{inv['_id']}/resend")).status_code == 200
    assert (await owner.post(f"{base}/resend-not-joined")).status_code == 200
    await db[STUDENT_INVITES].update_many({}, {"$set": {"sent_at": daytime() - timedelta(days=4)}})
    await BI.run(db, outbox, daytime())
    assert called == []
    mails = [m for m in outbox.sent if "/college-invite/" in m.text]
    assert mails and all(m.to.endswith("@example.com") for m in mails)


async def test_bounce_fix_email_and_csv_export(owner, db):
    org, base = await college(owner)
    body = [*rows(1), {"rollNo": "21A777", "name": "=HYPERLINK(1)", "email": "f@example.com", "department": "CSE"}]
    await send(owner, base, body)
    inv = await db[STUDENT_INVITES].find_one({"email_lc": "st0@example.com"})
    await db[STUDENT_INVITES].update_one({"_id": inv["_id"]}, {"$set": {"provider_id": "re_test_1"}})
    assert await BI.on_bounce(db, {"email_id": "re_test_1"}) == 1
    t = (await owner.get(f"{base}/invites?state=bounced")).json()
    assert t["total"] == 1 and t["rows"][0]["state"] == "bounced"
    assert (await owner.post(f"{base}/invites/{inv['_id']}/resend")).json()["error"]["code"] == "bounced"
    r = await owner.patch(f"{base}/invites/{inv['_id']}", json={"email": "st0.new@example.com"})
    assert r.status_code == 200 and r.json()["email"] == "st0.new@example.com" and r.json()["state"] == "not_opened"
    assert (await owner.patch(f"{base}/invites/{inv['_id']}", json={"email": "f@example.com"})).status_code == 409
    r = await owner.get(f"{base}/invites.csv")
    assert r.status_code == 200 and r.text.lstrip("\ufeff").startswith("roll_no,name,email")
    assert "'=HYPERLINK(1)" in r.text and "st0.new@example.com" in r.text
    for action in ("bulk_invite_send", "bulk_invite_fix_email", "bulk_invite_export"):
        assert await db[AUDIT_LOG].find_one({"action": action, "data.orgs": org["id"]}), action
    log = (await owner.get(f"/api/org/{org['id']}/audit")).json()
    assert "bulk_invite_export" in str(log)


async def test_download_my_data_erase_and_retention(owner, make_client, outbox, db):
    _, base = await college(owner)
    await send(owner, base, rows(3))
    await member(make_client, outbox, "st0@example.com", "Student 0")
    uid = (await db[USERS].find_one({"email_lc": "st0@example.com"}))["_id"]
    mine = await BI.export(db, uid)
    assert len(mine) == 1 and mine[0]["roll_no"] == "21A000" and mine[0]["college"] == "JNTU Anantapur"
    assert "token_hash" not in mine[0] and "nonce" not in mine[0]
    out = await erase_user_data(db, uid)
    assert out["trust_student_invites"] == 1
    assert not await db[STUDENT_INVITES].find_one({"email_lc": "st0@example.com"})
    # retention: unused invites go 30 days after the link expired; used ones a year after joining
    t = now()
    await db[STUDENT_INVITES].update_one(
        {"email_lc": "st1@example.com"}, {"$set": {"expires_at": t - timedelta(days=31)}}
    )
    await db[STUDENT_INVITES].update_one(
        {"email_lc": "st2@example.com"}, {"$set": {"expires_at": t - timedelta(days=10)}}
    )
    assert await clean_type(db, TYPES["student_invites"], 30, t) == 1
    assert [x["email_lc"] for x in await db[STUDENT_INVITES].find().to_list(None)] == ["st2@example.com"]
    await db[STUDENT_INVITES].update_one(
        {"email_lc": "st2@example.com"}, {"$set": {"status": "joined", "joined_at": t - timedelta(days=400)}}
    )
    assert await clean_type(db, TYPES["student_invites"], 30, t) == 1
