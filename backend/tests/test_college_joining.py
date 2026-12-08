"""College joining check (PR C): join by college email domain (proved with a code), by college code and from the
list; consent still required; the admin's email domains and code rotation; "My college isn't listed" requests
(approve by creating or linking, reject with a reason); rate limits; owner-only access; Activity log; data export
and erase. Needs MongoDB (CI). Every person, college and address here is made up."""

import pytest

from app.core.db import AUDIT_LOG, COLLEGE_REQUESTS, MEMBERSHIPS, ORG_GROUPS, ORGANIZATIONS, USERS
from app.me.erase import erase_user_data
from app.trust import retention as R
from tests.conftest import signup

RESUME = {"personal": {"name": "Asha Rao", "email": "asha@example.com"}, "edu": [{"institution": "JNTU"}]}


def err(r):
    return r.json()["error"]["code"]


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def college(owner, name="JNTU Anantapur", domains=("jntua.ac.in",)):
    r = await owner.post("/api/admin/orgs", json={"name": name, "type": "college", "city": "Anantapur"})
    assert r.status_code == 201, r.text
    o = r.json()
    if domains:
        r = await owner.put(f"/api/admin/orgs/{o['id']}/college", json={"emailDomains": list(domains)})
        assert r.status_code == 200, r.text
    return o


async def student(make_client, outbox, email="asha@example.com", name="Asha Rao"):
    c = make_client()
    me = await signup(c, outbox, email, name=name)
    r = await c.post("/api/me/resumes", json={"id": "r1", "name": "Main", "data": RESUME})
    assert r.status_code == 201, r.text
    return c, me


def body(method, org_id=None, **kw):
    return {"method": method, "orgId": org_id, "consent": True, "resumeId": "r1", **kw}


# ---------- joining ----------
async def test_join_from_the_list_is_unverified_and_keeps_the_consent_step(owner, make_client, outbox, db):
    o = await college(owner)
    c, me = await student(make_client, outbox)
    found = (await c.get("/api/me/college/search", params={"q": "jntu"})).json()
    assert [x["name"] for x in found] == ["JNTU Anantapur"] and found[0]["hasDomains"]
    info = (await c.get(f"/api/me/college/orgs/{o['id']}")).json()
    assert info["consentText"].startswith("My resume will be shared with JNTU Anantapur")

    r = await c.post("/api/me/college/join", json={**body("list", o["id"]), "consent": False})
    assert r.status_code == 400 and err(r) == "consent_required"
    assert await db[MEMBERSHIPS].count_documents({}) == 0

    r = await c.post("/api/me/college/join", json=body("list", o["id"], branch="Mechanical", year=2027))
    assert r.status_code == 201, r.text
    mine = r.json()["college"]
    assert mine["orgName"] == "JNTU Anantapur" and mine["status"] == "unverified" and mine["method"] == "list"
    assert mine["branch"] == "Mechanical" and mine["year"] == 2027 and mine["groupName"] == "Students"
    m = await db[MEMBERSHIPS].find_one({"user_id": me["id"]})
    assert m["consent"]["given"] and m["consent"]["text"].startswith("My resume will be shared with JNTU")
    assert m["college"]["status"] == "unverified"
    # the "Students" join group was made once and is now the college's join group
    org = await db[ORGANIZATIONS].find_one({"_id": o["id"]})
    assert org["college"]["join_group_id"] == m["group_id"]
    # the existing My groups list shows it too
    groups = (await c.get("/api/me/groups")).json()
    assert groups[0]["college"] == {"method": "list", "status": "unverified", "branch": "Mechanical", "year": 2027}


async def test_join_by_college_email_needs_the_emailed_code(owner, make_client, outbox, db):
    o = await college(owner)
    c, me = await student(make_client, outbox)
    r = await c.post("/api/me/college/join", json=body("domain", o["id"]))
    assert err(r) == "email_not_proved"
    r = await c.post("/api/me/college/email/code", json={"email": "asha@gmail.com"})
    assert err(r) == "not_college_email"
    r = await c.post("/api/me/college/email/code", json={"email": "asha@nowhere-college.ac.in"})
    assert err(r) == "no_college_for_domain"

    addr = "asha.21a01@student.jntua.ac.in"  # a subdomain of the listed jntua.ac.in
    r = await c.post("/api/me/college/email/code", json={"email": addr})
    assert r.status_code == 200, r.text
    assert r.json()["org"]["id"] == o["id"]
    code = outbox.last_code(addr)
    wrong = "000000" if code != "000000" else "111111"
    bad = await c.post("/api/me/college/email/verify", json={"email": addr, "code": wrong})
    assert bad.status_code == 400
    r = await c.post("/api/me/college/email/verify", json={"email": addr, "code": code})
    assert r.status_code == 200, r.text
    assert r.json()["domain"] == "jntua.ac.in"
    u = await db[USERS].find_one({"_id": me["id"]})
    assert u["college_email_proof"]["domain"] == "jntua.ac.in" and "@" not in str(u["college_email_proof"])

    r = await c.post("/api/me/college/join", json=body("domain", o["id"]))
    assert r.status_code == 201, r.text
    mine = r.json()["college"]
    assert mine["status"] == "verified" and mine["method"] == "domain" and mine["domain"] == "jntua.ac.in"
    assert "college_email_proof" not in await db[USERS].find_one({"_id": me["id"]})  # used up
    m = await db[MEMBERSHIPS].find_one({"user_id": me["id"]})
    assert addr not in str(m)  # only the domain is kept
    entry = await db[AUDIT_LOG].find_one({"action": "member_join"})
    assert entry["data"]["college"] == "domain" and entry["data"]["verified"] is True


async def test_a_confirmed_account_email_on_the_domain_is_suggested_and_verifies(owner, make_client, outbox):
    o = await college(owner)
    c, _ = await student(make_client, outbox, email="ravi@jntua.ac.in", name="Ravi Kumar")
    st = (await c.get("/api/me/college")).json()
    assert st["college"] is None and st["suggested"]["id"] == o["id"] and st["suggested"]["domain"] == "jntua.ac.in"
    r = await c.post("/api/me/college/join", json=body("domain", o["id"]))
    assert r.status_code == 201, r.text
    assert r.json()["college"]["status"] == "verified"


async def test_join_by_college_code_and_rotation_stops_the_old_code(owner, make_client, outbox, db):
    o = await college(owner)
    first = (await owner.post(f"/api/admin/orgs/{o['id']}/college/code")).json()
    old = first["code"]
    assert len(old) == 8 and first["codeRotatedAt"]
    second = (await owner.post(f"/api/admin/orgs/{o['id']}/college/code")).json()
    new = second["code"]
    assert new != old

    c, _ = await student(make_client, outbox)
    r = await c.post("/api/me/college/code/check", json={"code": old})
    assert r.status_code == 400 and err(r) == "wrong_college_code"
    r = await c.post("/api/me/college/code/check", json={"code": new.lower()})
    assert r.status_code == 200 and r.json()["org"]["id"] == o["id"]
    r = await c.post("/api/me/college/join", json=body("code", code=old))
    assert err(r) == "wrong_college_code"
    r = await c.post("/api/me/college/join", json=body("code", code=new))
    assert r.status_code == 201, r.text
    assert r.json()["college"]["status"] == "verified" and r.json()["college"]["method"] == "code"
    # the code itself never goes into the Activity log
    rot = [e async for e in db[AUDIT_LOG].find({"action": "college_code_rotate"})]
    assert len(rot) == 2 and old not in str(rot) and new not in str(rot)


async def test_wrong_codes_are_rate_limited(owner, make_client, outbox):
    o = await college(owner)
    code = (await owner.post(f"/api/admin/orgs/{o['id']}/college/code")).json()["code"]
    c, _ = await student(make_client, outbox)
    for _ in range(10):
        assert err(await c.post("/api/me/college/code/check", json={"code": "WRONG234"})) == "wrong_college_code"
    r = await c.post("/api/me/college/code/check", json={"code": code})
    assert r.status_code == 429


async def test_an_unverified_member_verifies_later_and_one_college_at_a_time(owner, make_client, outbox, db):
    o = await college(owner)
    o2 = await college(owner, "SV University", ("svu.edu.in",))
    code = (await owner.post(f"/api/admin/orgs/{o['id']}/college/code")).json()["code"]
    c, me = await student(make_client, outbox)
    assert (await c.post("/api/me/college/join", json=body("list", o["id"]))).status_code == 201
    r = await c.post("/api/me/college/join", json=body("list", o2["id"]))
    assert r.status_code == 409 and err(r) == "other_college"
    r = await c.post("/api/me/college/verify", json={"method": "code", "code": code})
    assert r.status_code == 200, r.text
    assert r.json()["college"]["status"] == "verified" and r.json()["college"]["method"] == "code"
    # picking from the list again never takes the check away
    r = await c.post("/api/me/college/join", json=body("list", o["id"]))
    assert r.json()["college"]["status"] == "verified"
    assert await db[MEMBERSHIPS].count_documents({"user_id": me["id"]}) == 1
    # branch "Other" with own words, and the year list
    r = await c.patch("/api/me/college", json={"branch": "Other", "branchOther": "Marine Engineering", "year": 2028})
    assert r.json()["college"]["branch"] == "Marine Engineering" and r.json()["college"]["year"] == 2028
    assert err(await c.patch("/api/me/college", json={"year": 1990})) == "bad_year"
    assert err(await c.patch("/api/me/college", json={"branch": "Basket weaving"})) == "bad_branch"
    # coordinators see the check in the Activity log
    log = (await owner.get("/api/admin/org-audit")).json()
    assert {"college_verify", "college_code_rotate", "college_domains", "member_join"} <= {e["action"] for e in log}


async def test_a_group_code_member_is_unverified_until_checked(owner, make_client, outbox):
    o = await college(owner)
    g = (await owner.post(f"/api/admin/orgs/{o['id']}/groups", json={"name": "Batch 2027", "code": "JNTUA27"})).json()
    c, _ = await student(make_client, outbox)
    r = await c.post("/api/me/groups/join", json={"code": g["code"], "consent": True, "resumeId": "r1"})
    assert r.status_code == 201, r.text
    mine = (await c.get("/api/me/college")).json()["college"]
    assert mine["method"] == "group_code" and mine["status"] == "unverified" and mine["groupName"] == "Batch 2027"


# ---------- admin ----------
async def test_admin_sets_domains_with_checks(owner, db):
    o = await college(owner, domains=())
    url = f"/api/admin/orgs/{o['id']}/college"
    for bad in (["gmail.com"], ["yahoo.co.in"], ["outlook.com"], ["ac.in"], ["not a domain"]):
        r = await owner.put(url, json={"emailDomains": bad})
        assert r.status_code == 400 and err(r) == "bad_domain", bad
    r = await owner.put(url, json={"emailDomains": ["JNTUA.ac.in", "@student.jntua.ac.in"]})
    assert r.json()["emailDomains"] == ["jntua.ac.in", "student.jntua.ac.in"]
    other = await college(owner, "Another College", domains=())
    r = await owner.put(f"/api/admin/orgs/{other['id']}/college", json={"emailDomains": ["jntua.ac.in"]})
    assert r.status_code == 409 and err(r) == "domain_taken"
    # a picked join group must be the college's own
    g = (await owner.post(f"/api/admin/orgs/{o['id']}/groups", json={"name": "Batch 2027", "code": "JNTUA27"})).json()
    r = await owner.put(url, json={"emailDomains": ["jntua.ac.in"], "joinGroupId": g["id"]})
    assert r.json()["joinGroupId"] == g["id"]
    r = await owner.put(url, json={"emailDomains": [], "joinGroupId": "nope"})
    assert r.status_code == 404
    # only colleges
    inst = (await owner.post("/api/admin/orgs", json={"name": "Skill Hub", "type": "skill_centre"})).json()
    assert err(await owner.get(f"/api/admin/orgs/{inst['id']}/college")) == "not_college"


async def test_college_settings_are_admin_only(owner, make_client, outbox, admin_client):
    o = await college(owner)
    c, _ = await student(make_client, outbox)
    support = await admin_client("support", "support@nm7.si")
    for who in (c, support):
        assert (await who.get(f"/api/admin/orgs/{o['id']}/college")).status_code == 403
        assert (await who.post(f"/api/admin/orgs/{o['id']}/college/code")).status_code == 403
        assert (await who.get("/api/admin/college-requests")).status_code == 403


# ---------- missing college ----------
REQ = {"name": "Govt Polytechnic Hindupur", "city": "Hindupur", "state": "Andhra Pradesh",
       "website": "gpthindupur.ac.in", "domain": "gpthindupur.ac.in", "consent": True, "resumeId": "r1"}  # fmt: skip


async def test_request_then_approve_by_creating_the_college(owner, make_client, outbox, db):
    c, me = await student(make_client, outbox)
    r = await c.post("/api/me/college/requests", json={**REQ, "consent": False})
    assert err(r) == "consent_required"
    r = await c.post("/api/me/college/requests", json={**REQ, "domain": "gmail.com"})
    assert err(r) == "bad_domain"
    r = await c.post("/api/me/college/requests", json=REQ)
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert err(await c.post("/api/me/college/requests", json=REQ)) == "already_requested"
    queue = (await owner.get("/api/admin/college-requests")).json()
    assert [x["id"] for x in queue] == [rid] and queue[0]["student"]["name"] == "Asha Rao"

    r = await owner.post(f"/api/admin/college-requests/{rid}/approve", json={})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved" and r.json()["joined"] is True
    org = await db[ORGANIZATIONS].find_one({"name": "Govt Polytechnic Hindupur"})
    assert org["type"] == "college" and org["state"] == "Andhra Pradesh"
    assert org["college"]["email_domains"] == ["gpthindupur.ac.in"]
    mine = (await c.get("/api/me/college")).json()
    assert mine["college"]["orgId"] == org["_id"] and mine["college"]["status"] == "unverified"
    assert mine["college"]["method"] == "request" and mine["requests"][0]["status"] == "approved"
    m = await db[MEMBERSHIPS].find_one({"user_id": me["id"]})
    assert m["consent"]["text"].startswith("When Nm7 adds my college")  # the words the student agreed to
    assert any("Govt Polytechnic Hindupur is on Nm7" in x.subject for x in outbox.sent)
    assert err(await owner.post(f"/api/admin/college-requests/{rid}/approve", json={})) == "already_decided"
    assert await db[AUDIT_LOG].find_one({"action": "college_request_approve", "data.orgs": org["_id"]})


async def test_approve_by_linking_verifies_a_matching_confirmed_email(owner, make_client, outbox, db):
    o = await college(owner)
    c, _ = await student(make_client, outbox, email="ravi@jntua.ac.in", name="Ravi Kumar")
    rid = (await c.post("/api/me/college/requests", json={**REQ, "name": "JNTU Anantpur", "domain": ""})).json()["id"]
    queue = (await owner.get("/api/admin/college-requests")).json()
    assert o["id"] in [x["id"] for x in queue[0]["similar"]]
    r = await owner.post(f"/api/admin/college-requests/{rid}/approve", json={"orgId": o["id"]})
    assert r.status_code == 200 and r.json()["orgName"] == "JNTU Anantapur"
    mine = (await c.get("/api/me/college")).json()["college"]
    assert mine["orgId"] == o["id"] and mine["status"] == "verified" and mine["method"] == "domain"
    assert await db[ORGANIZATIONS].count_documents({"type": "college"}) == 1  # nothing new made


async def test_reject_tells_the_student_why(owner, make_client, outbox, db):
    c, _ = await student(make_client, outbox)
    rid = (await c.post("/api/me/college/requests", json=REQ)).json()["id"]
    assert (await owner.post(f"/api/admin/college-requests/{rid}/reject", json={"reason": "x"})).status_code == 422
    r = await owner.post(f"/api/admin/college-requests/{rid}/reject", json={"reason": "We couldn’t find this college."})
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    mine = (await c.get("/api/me/college")).json()["requests"][0]
    assert mine["status"] == "rejected" and mine["reason"] == "We couldn’t find this college."
    msg = next(x for x in outbox.sent if x.subject == "About the college you asked us to add")
    assert "We couldn’t find this college." in msg.text
    assert await db[ORGANIZATIONS].count_documents({}) == 0


async def test_requests_are_rate_limited(make_client, outbox, db):
    c, _ = await student(make_client, outbox)
    for i in range(3):
        r = await c.post("/api/me/college/requests", json={**REQ, "name": f"Test College {i}", "domain": ""})
        assert r.status_code == 201, r.text
    r = await c.post("/api/me/college/requests", json={**REQ, "name": "Test College 4", "domain": ""})
    assert r.status_code == 429
    assert await db[COLLEGE_REQUESTS].count_documents({}) == 3


async def test_owner_only_a_student_sees_only_their_own(owner, make_client, outbox):
    o = await college(owner)
    a, _ = await student(make_client, outbox)
    b, _ = await student(make_client, outbox, email="ravi@example.com", name="Ravi Kumar")
    await a.post("/api/me/college/join", json=body("list", o["id"], branch="Civil"))
    await a.post("/api/me/college/requests", json=REQ)
    seen = (await b.get("/api/me/college")).json()
    assert seen["college"] is None and seen["requests"] == []
    assert err(await b.patch("/api/me/college", json={"year": 2027})) == "no_college"
    anon = make_client()
    assert (await anon.get("/api/me/college")).status_code == 401
    # archived or demo colleges are not offered
    await owner.patch(f"/api/admin/orgs/{o['id']}", json={"status": "archived"})
    assert (await b.get("/api/me/college/search", params={"q": "JNTU"})).json() == []
    assert (await b.get(f"/api/me/college/orgs/{o['id']}")).status_code == 404


async def test_export_erase_and_retention(owner, make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    o = await college(owner)
    c, me = await student(make_client, outbox)
    await c.post("/api/me/college/join", json=body("list", o["id"], branch="Civil", year=2027))
    await c.post("/api/me/college/requests", json=REQ)
    exp = (await c.get("/api/me/data-export")).json()
    assert exp["memberships"][0]["college"]["branch"] == "Civil" and exp["memberships"][0]["college"]["year"] == 2027
    assert exp["collegeRequests"][0]["name"] == "Govt Polytechnic Hindupur"
    assert "college_requests" in {x["key"] for x in await R.schedule(db)}

    await db[USERS].update_one({"_id": me["id"]}, {"$set": {"college_email_proof": {"domain": "jntua.ac.in"}}})
    out = await erase_user_data(db, me["id"])
    assert out["college_requests"] == 1 and out["memberships"] == 1
    assert await db[COLLEGE_REQUESTS].count_documents({}) == 0 and await db[MEMBERSHIPS].count_documents({}) == 0
    assert "college_email_proof" not in await db[USERS].find_one({"_id": me["id"]})
    assert await db[ORG_GROUPS].count_documents({}) == 1  # the college keeps its group
