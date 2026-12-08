"""Admin → Users and the user page (PR U1), against MongoDB: tabs per role (403 otherwise), the view log, the phone
Show with a reason, actions with a reason, expert messages gated, search (email, phone, user ID, nm7 ID, roll number),
no secrets in any answer, the nm7 ID given at sign-up for each account type, and Download my data. Made-up people."""

import re

import pytest

from app.admin.roles import USER_TABS_ALL
from app.core.db import (
    ADMIN_USER_NOTES,
    ADMIN_USER_VIEWS,
    AUDIT_LOG,
    MEMBERSHIPS,
    ORDER_WORK,
    ORDERS,
    ORG_GROUPS,
    ORGANIZATIONS,
    RECRUITERS,
    SESSIONS,
    USERS,
)
from app.core.time import now
from tests.conftest import PASSWORD, signup
from tests.test_companies_signup import no_network, sign_up  # noqa: F401 — no_network: no MX / domain-age lookups

NM7 = re.compile(r"^NM7-\d{2}-\d{6,7}$")


def err(r):
    return r.json()["error"]["code"]


async def audits(db, action):
    return [a async for a in db[AUDIT_LOG].find({"action": action})]


@pytest.fixture
async def person(client, outbox):
    return await signup(client, outbox, email="asha.test@example.com", name="Asha Test", phone="+91 98765 43421")


# ---------- the nm7 ID ----------


async def test_nm7_id_at_sign_up_for_each_account_type(client, outbox, make_client, admin_client, db):
    customer = await signup(client, outbox, email="cust@example.com")
    expert = await signup(make_client(), outbox, email="exp@example.com", role="expert", name="Ravi Test")
    await admin_client("support", email="support.test@nm7.si")  # an admin's own account
    admin = await db[USERS].find_one({"email_lc": "support.test@nm7.si"})
    await sign_up(make_client(), outbox, email="founder.test@gmail.com")  # a company account (recruiters)
    rec = await db[RECRUITERS].find_one({"email_lc": "founder.test@gmail.com"})
    ids = [customer["nm7Id"], expert["nm7Id"], admin["nm7_id"], rec["nm7_id"]]
    assert all(NM7.match(i) for i in ids) and len(set(ids)) == 4
    assert (await client.get("/api/auth/me")).json()["nm7Id"] == customer["nm7Id"]
    # it never changes, whatever else changes
    await db[USERS].update_one({"_id": customer["id"]}, {"$set": {"name": "Other Name", "email": "x@example.com"}})
    assert (await client.get("/api/auth/me")).json()["nm7Id"] == customer["nm7Id"]


async def test_nm7_id_for_kiosk_students(admin_client, make_client, outbox, db):
    from tests.test_orgs import setup_group
    from tests.test_orgs_kiosk import features, kiosk_login, make_kiosk

    owner = await admin_client("owner")
    org, g = await setup_group(owner)
    await features(owner, org["id"], kiosk=True)
    _, token = await make_kiosk(owner, org["id"], g["id"])
    await kiosk_login(make_client(), outbox, token, email="kiosk.test@example.com")
    u = await db[USERS].find_one({"email_lc": "kiosk.test@example.com"})
    assert NM7.match(u["nm7_id"])


async def test_nm7_id_is_never_a_login(client, outbox, person, make_client):
    c = make_client()
    r = await c.post("/api/auth/login", json={"email": person["nm7Id"], "password": PASSWORD})
    assert r.status_code in (400, 401, 422)
    assert (await c.get("/api/auth/me")).status_code == 401


async def test_signed_out_and_customers_cannot_look_up_by_nm7_id(client, person, make_client):
    for c in (make_client(), client):
        assert (await c.get(f"/api/admin/users/{person['nm7Id']}")).status_code in (401, 403)
        assert (await c.get(f"/api/admin/users?q={person['nm7Id']}")).status_code in (401, 403)


async def test_export_includes_the_nm7_id_and_staff_notes(client, person, admin_client, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    owner = await admin_client("owner")
    r = await owner.post(f"/api/admin/users/{person['id']}/notes", json={"text": "Called about a late order"})
    assert r.status_code == 201 and r.json()[0]["text"] == "Called about a late order"
    exp = (await client.get("/api/me/data-export")).json()
    assert exp["nm7Id"] == person["nm7Id"] and exp["account"]["nm7_id"] == person["nm7Id"]
    assert [n["text"] for n in exp["staffNotes"]] == ["Called about a late order"]
    assert "by" not in exp["staffNotes"][0]  # what was written, not who wrote it
    assert await db[ADMIN_USER_NOTES].count_documents({"user_id": person["id"]}) == 1  # stored apart from the account


# ---------- tabs per role, the view log ----------


async def test_tabs_per_role_on_the_server(person, admin_client):
    owner, support, finance = await admin_client("owner"), await admin_client("support"), await admin_client("finance")
    for tab in USER_TABS_ALL:
        r = await owner.get(f"/api/admin/users/{person['id']}?tab={tab}")
        assert r.status_code == 200, (tab, r.text)
        assert r.json()["tabs"] == list(USER_TABS_ALL) and r.json()["nm7Id"] == person["nm7Id"]
        want = 200 if tab in ("overview", "money", "support") else 403
        assert (await support.get(f"/api/admin/users/{person['id']}?tab={tab}")).status_code == want, tab
        assert (await finance.get(f"/api/admin/users/{person['id']}?tab={tab}")).status_code == 403
    r = await support.get(f"/api/admin/users/{person['id']}")
    assert r.json()["tabs"] == ["overview", "money", "support"] and "delete" not in r.json()["actions"]
    assert (await finance.get("/api/admin/users")).status_code == 403
    assert (await owner.get(f"/api/admin/users/{person['id']}?tab=nope")).status_code == 422


async def test_every_view_is_logged(person, admin_client, db):
    owner = await admin_client("owner")
    await owner.get(f"/api/admin/users/{person['id']}?tab=overview")
    await owner.get(f"/api/admin/users/{person['id']}?tab=practice")
    rows = [r async for r in db[ADMIN_USER_VIEWS].find({"user_id": person["id"]}).sort("at", 1)]
    admin = await db[USERS].find_one({"role": "admin"})
    assert [r["tab"] for r in rows] == ["overview", "practice"]
    assert all(r["admin_id"] == admin["_id"] and r["at"] for r in rows)


# ---------- phone, actions, expert messages ----------


async def test_phone_show_needs_a_reason_and_is_logged(person, admin_client, db):
    owner = await admin_client("owner")
    ov = (await owner.get(f"/api/admin/users/{person['id']}")).json()["data"]
    assert ov["phone"] == "+91 ••••• ••421" and ov["hasPhone"] and "98765" not in str(ov)
    assert (await owner.post(f"/api/admin/users/{person['id']}/phone", json={})).status_code == 422
    assert (await owner.post(f"/api/admin/users/{person['id']}/phone", json={"reason": "x"})).status_code == 422
    r = await owner.post(f"/api/admin/users/{person['id']}/phone", json={"reason": "Ticket T-1001, callback"})
    assert r.status_code == 200 and r.json()["phone"].endswith("9876543421")
    [a] = await audits(db, "user.phone_shown")
    assert a["target"] == person["id"] and a["data"]["reason"] == "Ticket T-1001, callback"


async def test_actions_need_a_reason_and_are_logged(client, person, admin_client, db, outbox):
    owner, support = await admin_client("owner"), await admin_client("support")
    base = f"/api/admin/users/{person['id']}/actions"
    assert (await owner.post(f"{base}/pause", json={})).status_code == 422
    r = await owner.post(f"{base}/pause", json={"reason": "Reported for spam"})
    assert r.status_code == 200
    assert (await db[USERS].find_one({"_id": person["id"]}))["disabled_at"]
    assert await db[SESSIONS].count_documents({"user_id": person["id"], "revoked_at": None}) == 0
    assert (await client.get("/api/auth/me")).status_code == 401
    await owner.post(f"{base}/unpause", json={"reason": "Checked, not spam"})
    assert (await db[USERS].find_one({"_id": person["id"]}))["disabled_at"] is None
    await support.post(f"{base}/sign_out", json={"reason": "Lost phone"})
    r = await support.post(
        f"{base}/open_ticket", json={"reason": "Phone call", "topic": "Account", "text": "Asked about"}
    )
    assert r.status_code == 200 and r.json()["ticket"].startswith("T-")
    before = len(outbox.sent)
    assert (await support.post(f"{base}/export", json={"reason": "Asked for a copy"})).status_code == 200
    assert len(outbox.sent) == before + 1 and "Download my data" in outbox.sent[-1].text
    assert err(await support.post(f"{base}/resend_verification", json={"reason": "Asked again"})) == "not_needed"
    assert (await support.post(f"{base}/delete", json={"reason": "Asked to delete"})).status_code == 403
    r = await owner.post(f"{base}/delete", json={"reason": "Asked by email to delete"})
    assert r.status_code == 200 and r.json()["eraseAt"]
    assert (await db[USERS].find_one({"_id": person["id"]}))["deletion"]["erase_at"]
    for action in ("pause", "unpause", "sign_out", "open_ticket", "export", "delete"):
        [a] = await audits(db, f"user.{action}")
        assert a["target"] == person["id"] and len(a["data"]["reason"]) >= 5


async def test_resend_verification_for_an_unconfirmed_email(make_client, outbox, admin_client):
    me = await signup(make_client(), outbox, email="unconfirmed@example.com", verify=False)
    owner = await admin_client("owner")
    found = (await owner.get("/api/admin/users?q=unconfirmed@example.com")).json()["items"]
    assert found[0]["status"] == "unverified"
    before = len(outbox.sent)
    r = await owner.post(f"/api/admin/users/{found[0]['id']}/actions/resend_verification", json={"reason": "Ask"})
    assert r.status_code == 422  # a reason is at least 5 letters
    r = await owner.post(
        f"/api/admin/users/{found[0]['id']}/actions/resend_verification", json={"reason": "Asked again"}
    )
    assert r.status_code == 200 and len(outbox.sent) == before + 1
    assert me["email"] == "unconfirmed@example.com"


async def test_expert_messages_open_only_with_an_open_issue(client, person, admin_client, db):
    owner = await admin_client("owner")
    t = now()
    order = {"_id": "RS-9001", "customer_id": person["id"], "plan": "expert", "status": "in_progress", "amount": 99900}
    await db[ORDERS].insert_one({**order, "created_at": t, "updated_at": t, "paid_at": t})
    await db[ORDER_WORK].insert_one(
        {"_id": "RS-9001", "data": {"messages": [{"from": "expert", "text": "Hi", "at": 1}]}}
    )
    url = f"/api/admin/users/{person['id']}/expert-messages"
    support = (await owner.get(f"/api/admin/users/{person['id']}?tab=support")).json()["data"]
    assert support["expertMessages"]["open"] is False
    assert err(await owner.post(url, json={"reason": "Checking a complaint"})) == "no_open_issue"
    assert not await audits(db, "user.expert_messages_opened")
    r = await client.post("/api/me/tickets", json={"topic": "Expert", "text": "My expert is not replying"})
    assert r.status_code == 201
    assert (await owner.post(url, json={})).status_code == 422
    r = await owner.post(url, json={"reason": "Ticket about the expert"})
    assert r.status_code == 200 and r.json()["orders"][0]["messages"][0]["text"] == "Hi"
    [a] = await audits(db, "user.expert_messages_opened")
    assert a["data"]["reason"] == "Ticket about the expert" and a["data"]["ticket"]


# ---------- search ----------


async def test_search_by_email_phone_user_id_nm7_id_and_roll(person, admin_client, db, make_client, outbox):
    await signup(make_client(), outbox, email="other.test@example.com", name="Other Test")
    owner = await admin_client("owner")

    async def ids(q):
        r = await owner.get("/api/admin/users", params={"q": q})
        assert r.status_code == 200, r.text
        return [x["id"] for x in r.json()["items"]]

    assert await ids("asha.test@example.com") == [person["id"]]
    assert await ids("98765 43421") == [person["id"]]
    assert await ids(person["id"]) == [person["id"]]
    nid = person["nm7Id"]
    for typed in (nid, nid.lower(), nid.replace("-", ""), nid.lower().replace("-", " ")):
        assert await ids(typed) == [person["id"]], typed
    assert len(await audits(db, "users.lookup_nm7")) == 4
    # a college roll number, with the college it belongs to
    t = now()
    await db[ORGANIZATIONS].insert_one({"_id": "org-test", "name": "Test College of Engineering", "created_at": t})
    fields = [{"key": "roll_number", "label": "Roll number", "type": "text"}]
    group = {"_id": "grp-test", "org_id": "org-test", "name": "CSE 2026", "code": "TESTCODE1", "custom_fields": fields}
    await db[ORG_GROUPS].insert_one(group)
    await db[MEMBERSHIPS].insert_one({"_id": "mem-test", "user_id": person["id"], "group_id": "grp-test",
                                      "org_id": "org-test", "field_values": {"roll_number": "26CSE014"},
                                      "left_at": None, "joined_at": t})  # fmt: skip
    r = (await owner.get("/api/admin/users", params={"q": "26cse014"})).json()
    assert [x["id"] for x in r["items"]] == [person["id"]]
    assert r["items"][0]["match"] == {"roll": "26CSE014", "college": "Test College of Engineering"}
    assert r["items"][0]["college"] == "Test College of Engineering"
    # the college filter
    r = (await owner.get("/api/admin/users", params={"college": "org-test"})).json()
    assert [x["id"] for x in r["items"]] == [person["id"]]
    # the user page opens by nm7 ID too (logged)
    assert (await owner.get(f"/api/admin/users/{nid.lower()}")).json()["id"] == person["id"]


async def test_list_columns_and_filters(person, admin_client):
    owner = await admin_client("owner")
    d = (await owner.get("/api/admin/users")).json()
    row = next(x for x in d["items"] if x["id"] == person["id"])
    assert set(row) >= {
        "name",
        "email",
        "joined",
        "lastActive",
        "college",
        "plan",
        "points",
        "orders",
        "status",
        "nm7Id",
    }
    assert row["plan"] == "free" and row["status"] == "active"
    for params in (
        {"plan": "paid"},
        {"plan": "pass"},
        {"joined": "7"},
        {"activity": "inactive30"},
        {"activity": "active7"},
    ):
        assert (await owner.get("/api/admin/users", params=params)).status_code == 200
    assert person["id"] in [
        x["id"] for x in (await owner.get("/api/admin/users", params={"plan": "free"})).json()["items"]
    ]
    assert person["id"] not in [
        x["id"] for x in (await owner.get("/api/admin/users", params={"plan": "paid"})).json()["items"]
    ]
    assert all(x["email"] != "owner@nm7.si" for x in d["items"])  # admin accounts aren't users here


# ---------- privacy ----------


async def test_no_secrets_in_any_answer(person, admin_client, db):
    owner = await admin_client("owner")
    raw = await db[USERS].find_one({"_id": person["id"]})
    for tab in USER_TABS_ALL:
        text = (await owner.get(f"/api/admin/users/{person['id']}?tab={tab}")).text
        for bad in ("password_hash", "passwordHash", "totp", "token_hash", "tokenHash", raw["password_hash"]):
            assert bad not in text, (tab, bad)
        assert "9876543421" not in text


async def test_notes_are_team_only(client, person, admin_client):
    assert (await client.get(f"/api/admin/users/{person['id']}/notes")).status_code == 403
    owner = await admin_client("owner")
    await owner.post(f"/api/admin/users/{person['id']}/notes", json={"text": "Prefers email"})
    notes = (await owner.get(f"/api/admin/users/{person['id']}/notes")).json()
    assert notes[0]["text"] == "Prefers email" and notes[0]["by"]
    state = (await client.get("/api/me/state")).text
    assert "Prefers email" not in state
