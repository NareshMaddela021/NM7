"""College sign-in and new college account (PR CL, needs Mongo): the emailed code on /college/signup (send, wrong
code, resend limit, expiry, deleted after use), the college made by the existing "Start free" API with the page's
extra details (Owner staff row, role title, contact mobile, final-year students band, Terms acceptance with version
and time, the academic domain recorded for .ac.in / .edu.in), an email that already has an account (no second
account: sign in and add the college), the my-organizations list used after college sign-in, the server's checks,
the rate limits, Download my data, account erase and retention. Made-up people only (@example.com, test domains)."""

from datetime import timedelta

from app.auth.service import CODE_TTL
from app.college import signup as CS
from app.core.db import EMAIL_CODES, ORG_GROUPS, ORG_STAFF, ORGANIZATIONS, RATE_EVENTS, USERS
from app.core.time import now
from app.me.erase import erase_user_data
from app.trust.retention import TYPES, clean_type
from tests.conftest import PASSWORD, signup

COLLEGE = {"roleTitle": "tpo", "mobile": "98765 43210", "finalYearBand": "500_3000", "termsAccepted": True}
NEW_ORG = {"name": "Sri Venkateswara Engineering College", "type": "college", "city": "Tirupati"}


async def clear_limits(db):
    await db[RATE_EVENTS].delete_many({})


def account(email, name="Priya Rao"):
    return {
        "role": "customer",
        "name": name,
        "email": email,
        "password": PASSWORD,
        "passwordConfirm": PASSWORD,
        "termsAccepted": True,
        "forCollege": True,
    }


async def start_college(c, **college):
    return await c.post("/api/me/orgs", json={**NEW_ORG, "college": {**COLLEGE, **college}})


# ---------- step 2: the emailed code ----------
async def test_code_send_wrong_code_resend_limit_expiry_and_use(client, outbox, db):
    r = await client.post("/api/auth/signup", json=account("tpo@example.com"))
    assert r.status_code == 201 and r.json() == {"email": "tpo@example.com", "codeSent": True}
    first = outbox.last_code("tpo@example.com")
    uid = (await db[USERS].find_one({"email_lc": "tpo@example.com"}))["_id"]
    stored = await db[EMAIL_CODES].find_one({"user_id": uid})
    assert "code" not in stored and stored["code_hash"] != first and CODE_TTL <= timedelta(minutes=10)  # hashed, short
    wrong = "000000" if first != "000000" else "111111"
    r = await client.post("/api/auth/verify-email", json={"email": "tpo@example.com", "code": wrong})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_code"
    r = await client.post("/api/auth/verify-email/resend", json={"email": "tpo@example.com"})
    assert r.status_code == 429  # one code a minute per address
    await clear_limits(db)
    r = await client.post("/api/auth/verify-email/resend", json={"email": "tpo@example.com"})
    assert r.status_code == 200
    second = outbox.last_code("tpo@example.com")
    assert await db[EMAIL_CODES].count_documents({"user_id": uid}) == 1  # the first code was deleted
    if second != first:
        r = await client.post("/api/auth/verify-email", json={"email": "tpo@example.com", "code": first})
        assert r.status_code == 400
    await db[EMAIL_CODES].update_many({}, {"$set": {"expires_at": now() - timedelta(seconds=1)}})
    r = await client.post("/api/auth/verify-email", json={"email": "tpo@example.com", "code": second})
    assert r.status_code == 400  # expired
    await clear_limits(db)
    assert (await client.post("/api/auth/verify-email/resend", json={"email": "tpo@example.com"})).status_code == 200
    third = outbox.last_code("tpo@example.com")
    r = await client.post("/api/auth/verify-email", json={"email": "tpo@example.com", "code": third})
    assert r.status_code == 200 and r.json()["verified"] is True
    assert await db[EMAIL_CODES].count_documents({"user_id": uid}) == 0  # deleted once used
    r = await client.post("/api/auth/verify-email", json={"email": "tpo@example.com", "code": third})
    assert r.status_code == 400


async def test_code_sends_are_limited_per_caller_address(client, outbox, db, monkeypatch):
    from app.auth import service

    monkeypatch.setattr(service, "CODE_SEND_IP_RULES", [(2, timedelta(minutes=10))])
    for i in range(2):
        assert (await client.post("/api/auth/signup", json=account(f"tpo{i}@example.com"))).status_code == 201
    r = await client.post("/api/auth/signup", json=account("tpo9@example.com"))
    assert r.status_code == 429


# ---------- steps 3-4: the college, made by the existing "Start free" API ----------
async def test_signup_creates_the_college_with_its_owner_and_details(client, outbox, db):
    me = await signup(client, outbox, "tpo@college.example", name="Priya Rao")
    r = await start_college(client)
    assert r.status_code == 201, r.text
    org_id = r.json()["orgId"]
    assert r.json()["academicDomain"] is None  # not an academic address
    o = await db[ORGANIZATIONS].find_one({"_id": org_id})
    assert o["name"] == NEW_ORG["name"] and o["type"] == "college" and o["self_serve"] is True
    assert o["final_year_band"] == "500_3000" and o["signup_source"] == "college_signup"
    assert o["terms_accepted"]["version"] == CS.COMPANY_TERMS_VERSION and o["terms_accepted"]["user_id"] == me["id"]
    assert o["terms_accepted"]["at"] is not None and "academic_domain" not in o
    s = await db[ORG_STAFF].find_one({"org_id": org_id})
    assert s["role"] == "owner" and s["status"] == "active" and s["user_id"] == me["id"]
    assert s["role_title"] == "tpo" and s["contact_mobile"] == "+919876543210"
    # step 4: the first group through the existing portal API; its join code is shown on the done screen
    r = await client.post(f"/api/org/{org_id}/groups", json={"name": "Final year 2027"})
    assert r.status_code == 201, r.text
    assert r.json()["code"] and await db[ORG_GROUPS].count_documents({"org_id": org_id}) == 1
    # after college sign-in: the my-organizations list has it (and only this person's)
    mine = (await client.get("/api/me/orgs")).json()
    assert mine == [{"orgId": org_id, "orgName": NEW_ORG["name"], "role": "owner", "allGroups": True}]


async def test_for_orgs_start_free_is_unchanged(client, outbox, db):
    await signup(client, outbox, "owner@college.example")
    r = await client.post("/api/me/orgs", json=NEW_ORG)
    assert r.status_code == 201 and set(r.json()) == {"orgId"}
    o = await db[ORGANIZATIONS].find_one({"_id": r.json()["orgId"]})
    assert "final_year_band" not in o and "terms_accepted" not in o
    s = await db[ORG_STAFF].find_one({"org_id": o["_id"]})
    assert "role_title" not in s and "contact_mobile" not in s


async def test_academic_address_is_recorded_for_the_verified_college_badge(client, outbox, db):
    await signup(client, outbox, "tpo@cse.svec.ac.in", name="Priya Rao")
    r = await start_college(client)
    assert r.status_code == 201 and r.json()["academicDomain"] == "svec.ac.in"
    o = await db[ORGANIZATIONS].find_one({"_id": r.json()["orgId"]})
    assert o["academic_domain"]["domain"] == "svec.ac.in"
    # never added to the student email domains on its own (an address is not proof of running the college)
    assert not (o.get("college") or {}).get("email_domains")


async def test_server_checks_terms_mobile_role_and_band(client, outbox, db):
    await signup(client, outbox, "tpo@college.example")
    r = await start_college(client, termsAccepted=False)
    assert r.status_code == 400 and r.json()["error"]["code"] == "terms_required"
    for bad in ("12345 67890", "98765", "+44 7700 900123", "5876543210"):
        r = await start_college(client, mobile=bad)
        assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_phone", bad
    assert (await start_college(client, roleTitle="dean")).status_code == 422
    assert (await start_college(client, finalYearBand="lots")).status_code == 422
    assert await db[ORGANIZATIONS].count_documents({}) == 0


async def test_college_must_have_a_confirmed_email_and_sign_ups_are_limited(client, make_client, outbox, db):
    r = await client.post("/api/auth/signup", json=account("tpo@college.example"))
    assert r.status_code == 201
    assert (await start_college(client)).status_code == 401  # not signed in until the code is confirmed
    await signup(client, outbox, "busy@college.example")
    for _ in range(3):
        assert (await start_college(client)).status_code == 201
    r = await start_college(client)
    assert r.status_code == 429  # three colleges a day per account


async def test_college_signups_are_limited_per_caller_address(make_client, outbox, db, monkeypatch):
    monkeypatch.setattr(CS, "SIGNUP_IP_RULES", [(1, timedelta(days=1))])
    a, b = make_client(), make_client()
    await signup(a, outbox, "a@college.example", name="Person A")
    await signup(b, outbox, "b@college.example", name="Person B")
    assert (await start_college(a)).status_code == 201
    assert (await start_college(b)).status_code == 429  # same caller address (the test client)
    assert (await b.post("/api/me/orgs", json=NEW_ORG)).status_code == 201  # /for-orgs keeps its own rule


# ---------- an email that already has an account ----------
async def test_existing_account_gets_a_reminder_then_signs_in_and_adds_the_college(client, make_client, outbox, db):
    me = await signup(client, outbox, "head@college.example", name="Ravi Kumar")
    await clear_limits(db)
    before = await db[USERS].find_one({"email_lc": "head@college.example"})
    page = make_client()
    r = await page.post("/api/auth/signup", json=account("head@college.example", name="Someone Else"))
    assert r.status_code == 201 and r.json() == {"email": "head@college.example", "codeSent": True}  # looks the same
    reminder = outbox.sent[-1]
    assert reminder.subject == "You already have an Nm7 account" and "/college/signup" in reminder.text
    assert await db[USERS].count_documents({"email_lc": "head@college.example"}) == 1  # no second account
    assert await db[USERS].find_one({"email_lc": "head@college.example"}) == before
    # they sign in with their password on the page, then add the college to that same account
    r = await page.post("/api/auth/login", json={"email": "head@college.example", "password": PASSWORD})
    assert r.status_code == 200
    r = await start_college(page)
    assert r.status_code == 201
    s = await db[ORG_STAFF].find_one({"org_id": r.json()["orgId"]})
    assert s["user_id"] == me["id"] and s["role"] == "owner"


# ---------- after college sign-in: my organizations ----------
async def test_my_orgs_lists_only_my_active_colleges(make_client, outbox, db):
    a, b = make_client(), make_client()
    await signup(a, outbox, "a@college.example", name="Person A")
    await signup(b, outbox, "b@college.example", name="Person B")
    one = (await start_college(a)).json()["orgId"]
    two = (await a.post("/api/me/orgs", json={**NEW_ORG, "name": "Second Campus"})).json()["orgId"]
    await start_college(b)
    mine = (await a.get("/api/me/orgs")).json()
    assert sorted(x["orgId"] for x in mine) == sorted([one, two])
    assert {x["role"] for x in mine} == {"owner"}
    await db[ORGANIZATIONS].update_one({"_id": two}, {"$set": {"status": "archived"}})
    assert [x["orgId"] for x in (await a.get("/api/me/orgs")).json()] == [one]
    assert (await make_client().get("/api/me/orgs")).status_code == 401  # signed in only


# ---------- DPDP: Download my data, erase, retention ----------
async def test_download_my_data_erase_and_retention(client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    me = await signup(client, outbox, "tpo@cse.svec.ac.in", name="Priya Rao")
    org_id = (await start_college(client)).json()["orgId"]
    data = (await client.get("/api/me/data-export")).json()["collegeSignup"]
    assert data["staff"] == [
        {"college": NEW_ORG["name"], "role": "owner", "roleTitle": "Training and placement officer",
         "contactMobile": "+919876543210"}
    ]  # fmt: skip
    col = data["colleges"][0]
    assert col["finalYearStudents"] == "500-3,000" and col["termsAccepted"]["version"] == CS.COMPANY_TERMS_VERSION
    assert col["academicDomain"]["domain"] == "svec.ac.in"
    out = await erase_user_data(db, me["id"])
    assert out["trust_college_signup"] == 1
    s = await db[ORG_STAFF].find_one({"org_id": org_id})
    assert "role_title" not in s and "contact_mobile" not in s
    o = await db[ORGANIZATIONS].find_one({"_id": org_id})
    assert o["terms_accepted"]["user_id"] is None and o["terms_accepted"]["version"] == CS.COMPANY_TERMS_VERSION
    assert o["academic_domain"]["user_id"] is None


async def test_retention_clears_details_a_year_after_leaving_the_team(client, outbox, db):
    await signup(client, outbox, "tpo@college.example")
    org_id = (await start_college(client)).json()["orgId"]
    t = now()
    dt = TYPES["college_signup"]
    assert await clean_type(db, dt, 365, t) == 0  # still on the team
    await db[ORG_STAFF].update_one(
        {"org_id": org_id}, {"$set": {"status": "removed", "removed_at": t - timedelta(days=100)}}
    )
    assert await clean_type(db, dt, 365, t) == 0  # removed, but not a year ago yet
    await db[ORG_STAFF].update_one({"org_id": org_id}, {"$set": {"removed_at": t - timedelta(days=400)}})
    assert await clean_type(db, dt, 365, t) == 1
    s = await db[ORG_STAFF].find_one({"org_id": org_id})
    assert "role_title" not in s and "contact_mobile" not in s


def test_rules_without_a_database():
    assert CS.academic_domain("tpo@cse.jntua.ac.in") == "jntua.ac.in"
    assert CS.academic_domain("dean@iitb.edu.in") == "iitb.edu.in"
    assert CS.academic_domain("someone@gmail.com") is None
    assert CS.academic_domain("x@ac.in") is None and CS.academic_domain("x@college.edu") is None
    assert CS.clean_mobile("+91 98765-43210") == "+919876543210"
    assert CS.clean_mobile("6000000000") == "+916000000000"
