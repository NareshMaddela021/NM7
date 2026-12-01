"""The test users (100, then "Add 100 more" up to 200) for checking the live site (Admin → Settings → "Test users"):
made-up, marked demo, opened only by a one-time link, never emailed, never shown to a real company,
and removed with everything they made."""

import asyncio

from app.admin import test_users
from app.core.db import APPLICATIONS, AUDIT_LOG, RESUMES, SESSIONS, USERS
from app.core.email import Email, send_safely
from app.core.resume_blank import is_blank_resume
from app.core.testusers import BATCH, COUNT, IDS, is_test_user, uid_of
from tests.test_companies_apply import company_job
from tests.test_companies_posting import no_ai, verified  # noqa: F401
from tests.test_companies_signup import H, no_network  # noqa: F401
from tests.test_hire_shortlist import READY, post_job, ready
from tests.test_jobs_public import add

ADMIN = "/api/admin/test-users"
MINE = {"_id": {"$in": list(IDS)}}


def test_people_are_all_different_and_mixed():
    people = [test_users.person(i) for i in range(BATCH)]
    assert len({p["name"] for p in people}) == len({p["email"] for p in people}) == 100
    assert all(p["name"].endswith("(test)") and p["email"].endswith("@test.nm7.invalid") for p in people)
    assert {k: sum(p["kind"] == k for p in people) for k in test_users.KINDS} == dict.fromkeys(test_users.KINDS, 25)
    assert [sum(p["stage"] == s for p in people) for s in ("none", "started", "full")] == [20, 20, 60]
    assert max(p["years"] for p in people) >= 15 and all(p["years"] == 0 for p in people if p["kind"] == "student")
    phones = {test_users.resume_data(p)["personal"]["phone"] for p in people}
    assert len(phones) == 100  # a shared phone number is a fraud signal


async def test_create_open_and_remove(client, outbox, db, admin_client, make_client):
    assert (await (await admin_client("support")).post(ADMIN)).status_code == 403  # owner only
    owner = await admin_client("owner")
    assert (await owner.get(ADMIN)).json()["count"] == 0
    assert (await owner.post(f"{ADMIN}/1/open")).status_code == 404  # none yet
    assert (await owner.post(ADMIN)).json() == {"created": 100, "resumes": 80}
    listed = (await owner.get(ADMIN)).json()
    assert listed["count"] == 100 and listed["users"][0]["n"] == 1 and not listed["users"][0]["opened"]
    # not real: left out of the admin numbers and the customers list
    assert (await owner.get("/api/admin/stats")).json()["customers"] == 0
    assert (await owner.get("/api/admin/customers")).json()["total"] == 0
    # no password: the sign-in page never lets them in
    bad = await client.post(
        "/api/auth/login", json={"email": "user003@test.nm7.invalid", "password": "anything-at-all"}
    )
    assert bad.status_code in (400, 401, 422)
    # the one-time link signs a browser in as test user 3 (experienced, full resume)
    r = (await owner.post(f"{ADMIN}/3/open")).json()
    token = r["path"].split("#t=")[1]
    assert r["path"].startswith("/demo-student#t=") and r["user"] == uid_of(3)
    phone = make_client()
    assert (await phone.post("/api/public/demo-student", json={"token": token})).json() == {"path": "/me"}
    assert (await phone.post("/api/public/demo-student", json={"token": token})).status_code == 400  # one time
    me = (await phone.get("/api/auth/me")).json()
    assert me["name"].endswith("(test)") and me["role"] == "customer"
    assert len((await phone.get("/api/me/resumes")).json()) == 1
    assert (await owner.post(f"{ADMIN}/0/open")).status_code == 404
    assert (await owner.post(f"{ADMIN}/101/open")).status_code == 404
    # a job that applies on another website: only a row in the test user's own tracker
    web = await add(db, title="Data Analyst", applyUrl="https://a.example/apply")
    assert (await phone.post(f"/api/jobs/{web['_id']}/apply", json={})).status_code == 201
    # a real company's job on Nm7: refused, so the company never sees a made-up applicant
    _, cid, job = await company_job(make_client(), outbox, db)
    no = await phone.post(f"/api/jobs/{job['id']}/apply", json={"consent": True, "resumeId": "r1"})
    assert no.status_code == 409 and no.json()["error"]["code"] == "test_user"
    assert await db[APPLICATIONS].count_documents({"company_id": cid}) == 0
    # creating again starts fresh: what test user 3 made is gone, and that browser is signed out
    assert (await owner.post(ADMIN)).json()["created"] == 100
    assert await db[APPLICATIONS].count_documents({"user_id": uid_of(3)}) == 0
    assert (await phone.get("/api/auth/me")).status_code == 401
    # remove: nothing of theirs is left
    assert (await owner.request("DELETE", ADMIN)).json() == {"removed": 100}
    assert await db[USERS].count_documents(MINE) == 0
    assert await db[RESUMES].count_documents({"user_id": MINE["_id"]}) == 0
    assert await db[SESSIONS].count_documents({"user_id": MINE["_id"]}) == 0
    assert (await owner.get(ADMIN)).json() == {"count": 0, "total": 200, "batch": 100, "more": False, "users": []}


async def test_never_emailed(outbox):
    msg = Email(to="user007@test.nm7.invalid", to_name="A (test)", subject="Hi", text="Hi", html="<p>Hi</p>")
    assert await send_safely(outbox, msg) is True
    assert outbox.sent == []


# ---------- "Add 100 more": users 101-200 ----------

NEW = {"_id": {"$in": [uid_of(n) for n in range(101, 201)]}}


def test_the_next_100_have_the_same_mix_and_never_clash():
    assert (COUNT, BATCH, len(IDS)) == (200, 100, 200) and all(is_test_user(uid_of(n)) for n in (101, 150, 200))
    assert not is_test_user(uid_of(201))
    first = [test_users.person(i) for i in range(BATCH)]
    new = [test_users.person(i) for i in range(BATCH, COUNT)]
    every = first + new
    for key in ("id", "name", "email"):
        assert len({p[key] for p in every}) == 200  # no two of the 200 share an id, a name or an address
    assert len({test_users.resume_data(p)["personal"]["phone"] for p in every if p["stage"] != "none"}) == 160
    assert all(p["name"].endswith("(test)") and p["email"].endswith("@test.nm7.invalid") for p in new)
    assert [p["email"] for p in new][:2] == ["user101@test.nm7.invalid", "user102@test.nm7.invalid"]
    # the same proportions as the first 100: kind, resume, IT and non-IT
    assert {k: sum(p["kind"] == k for p in new) for k in test_users.KINDS} == dict.fromkeys(test_users.KINDS, 25)
    assert [sum(p["stage"] == s for p in new) for s in ("none", "started", "full")] == [20, 20, 60]
    it = lambda ps: sum(p["tpl"]["domain"] == "IT" for p in ps)  # noqa: E731
    assert it(new) == it(first) and 0 < it(new) < 100
    assert all(p["years"] == 0 for p in new if p["kind"] == "student") and max(p["years"] for p in new) >= 15


async def test_add_more_only_after_the_first_100_and_never_past_200(db, admin_client):
    assert (await (await admin_client("support")).post(f"{ADMIN}/more")).status_code == 403  # owner only
    owner = await admin_client("owner")
    r = await owner.post(f"{ADMIN}/more")
    assert r.status_code == 409 and r.json()["error"]["code"] == "first_batch_missing"
    assert await db[USERS].count_documents({}) == 2  # the two admins: nothing was added
    assert (await owner.post(ADMIN)).json()["created"] == 100
    d = (await owner.get(ADMIN)).json()
    assert (d["count"], d["total"], d["more"]) == (100, 200, True)
    assert (await owner.post(f"{ADMIN}/more")).json() == {"created": 100, "resumes": 80, "count": 200}
    d = (await owner.get(ADMIN)).json()
    assert (d["count"], d["more"], len(d["users"])) == (200, False, 200)
    assert [u["n"] for u in d["users"]] == list(range(1, 201))
    # pressing again adds nothing
    assert (await owner.post(f"{ADMIN}/more")).json() == {"created": 0, "resumes": 0, "count": 200}
    assert await db[USERS].count_documents({"test_user": True}) == 200
    assert await db[RESUMES].count_documents({"user_id": {"$in": list(IDS)}}) == 160
    # written to the audit log, like the first create
    logged = [a async for a in db[AUDIT_LOG].find({"action": "test_users_add_more"})]
    assert [a["data"]["created"] for a in logged] == [100, 0]
    # one missing (say removed by hand): only that one comes back
    await db[USERS].delete_one({"_id": uid_of(150)})
    assert (await owner.post(f"{ADMIN}/more")).json()["created"] == 1
    # one missing from the first 100: start fresh first
    await db[USERS].delete_one({"_id": uid_of(7)})
    assert (await owner.post(f"{ADMIN}/more")).json()["error"]["code"] == "first_batch_missing"
    assert not (await owner.get(ADMIN)).json()["more"]
    # "Start fresh" removes all 200 and makes users 1-100 again
    assert (await owner.post(ADMIN)).json()["created"] == 100
    assert await db[USERS].count_documents(NEW) == 0 and await db[USERS].count_documents({"test_user": True}) == 100
    # remove: all 200 go
    assert (await owner.post(f"{ADMIN}/more")).json()["created"] == 100
    assert (await owner.request("DELETE", ADMIN)).json() == {"removed": 200}
    assert await db[USERS].count_documents({"test_user": True}) == 0


async def test_double_click_never_goes_over_200(db, admin_client):
    owner = await admin_client("owner")
    await owner.post(ADMIN)
    a, b = await asyncio.gather(owner.post(f"{ADMIN}/more"), owner.post(f"{ADMIN}/more"))
    made = [r.json().get("created", 0) for r in (a, b) if r.status_code == 200]
    assert sum(made) == 100 and {r.status_code for r in (a, b)} <= {200, 429}  # 429: the other one was running
    assert await db[USERS].count_documents({"test_user": True}) == 200
    assert (await owner.post(f"{ADMIN}/more")).json()["created"] == 0


async def test_hard_cap_counts_every_test_account(db, admin_client):
    owner = await admin_client("owner")
    await owner.post(ADMIN)
    # some other account marked test_user (not one of the 200 ids): the cap still holds at 200
    await db[USERS].insert_one({"_id": "stray", "email_lc": "stray@test.nm7.invalid", "test_user": True, "demo": True})
    assert (await owner.post(f"{ADMIN}/more")).json() == {"created": 99, "resumes": 79, "count": 199}
    assert await db[USERS].count_documents({"test_user": True}) == 200
    assert (await owner.post(f"{ADMIN}/more")).json()["created"] == 0
    assert (await owner.get(ADMIN)).json()["more"] is True  # room for user 200 only if the stray account goes


async def test_add_more_never_takes_a_used_address_or_name(db, admin_client, make_client, outbox):
    owner = await admin_client("owner")
    await owner.post(ADMIN)
    await db[USERS].insert_one({"_id": "real", "email_lc": "user150@test.nm7.invalid", "name": "Someone"})
    r = await owner.post(f"{ADMIN}/more")
    assert r.status_code == 409 and r.json()["error"]["code"] == "taken"
    assert await db[USERS].count_documents(NEW) == 0
    await db[USERS].delete_one({"_id": "real"})
    taken = test_users.person(160)["name"]
    await db[USERS].insert_one({"_id": "real2", "email_lc": "x@example.com", "name": taken})
    assert (await owner.post(f"{ADMIN}/more")).json()["error"]["code"] == "taken"
    assert await db[USERS].count_documents(NEW) == 0


async def test_new_users_keep_every_safety_rule(client, outbox, db, admin_client, make_client):
    owner = await admin_client("owner")
    await owner.post(ADMIN)
    await owner.post(f"{ADMIN}/more")
    # demo flag, test flag, made-up address, no password
    new = [u async for u in db[USERS].find(NEW)]
    assert len(new) == 100
    assert all(u["demo"] is True and u["test_user"] is True and u["password_hash"] == "" for u in new)
    assert all(u["email"].endswith("@test.nm7.invalid") and u["name"].endswith("(test)") for u in new)
    # never emailed
    msg = Email(to="user150@test.nm7.invalid", to_name="A (test)", subject="Hi", text="Hi", html="<p>Hi</p>")
    assert await send_safely(outbox, msg) is True and outbox.sent == []
    login = {"email": "user150@test.nm7.invalid", "password": "anything-at-all"}
    bad = await client.post("/api/auth/login", json=login)
    assert bad.status_code in (400, 401, 422)
    # left out of every number: admin stats, the customers list, the Daily report
    assert (await owner.get("/api/admin/stats")).json()["customers"] == 0
    assert (await owner.get("/api/admin/customers")).json()["total"] == 0
    m = (await owner.post("/api/admin/daily-report/refresh")).json()["metrics"]
    assert m["signupSeekers"]["value"] == 0 and m["signups"]["value"] == 0
    # open test user 133 (student, Junior Data Analyst, complete resume) with the one-time link
    assert (await owner.post(f"{ADMIN}/201/open")).status_code == 404
    r = (await owner.post(f"{ADMIN}/133/open")).json()
    assert r["user"] == uid_of(133)
    phone = make_client()
    assert (await phone.post("/api/public/demo-student", json={"token": r["path"].split("#t=")[1]})).status_code == 200
    assert (await phone.get("/api/auth/me")).json()["name"].endswith("(test)")
    # can't apply to a real company's job on Nm7
    _, cid, job = await company_job(make_client(), outbox, db)
    no = await phone.post(f"/api/jobs/{job['id']}/apply", json={"consent": True, "resumeId": "r1"})
    assert no.status_code == 409 and no.json()["error"]["code"] == "test_user"
    assert await db[APPLICATIONS].count_documents({"company_id": cid}) == 0
    # never in a company's candidate search (Hire now), even when they say they are available
    assert (await phone.put("/api/me/hire", json=READY)).status_code == 200
    session, hid = await verified(client, outbox, db, email="hr@gmail.com", site="hire.com")
    j = await post_job(client, session, hid)
    await ready(make_client, outbox, "asha@example.com", "Asha Rao")
    url = f"/api/company/{hid}/hire/shortlist"
    out = (await client.get(url, params={"job": j}, headers=H(session))).json()
    assert [x["name"] for x in out["items"]] == ["Asha R."]
    # (only the demo flag keeps them out: without it the same person would be shown)
    await db[USERS].update_one({"_id": uid_of(133)}, {"$set": {"demo": False}})
    out = (await client.get(url, params={"job": j}, headers=H(session))).json()
    assert len(out["items"]) == 2


# ---------- "No resume" test users have no resume at all ----------


def blank(name="", email="", phone=""):
    """What the builder saves on a first visit to the dashboard (frontend builder/schema.js EMPTY + the account)."""
    return {
        "personal": {"name": name, "headline": "", "email": email, "phone": phone, "location": "", "level": ""},
        "hobbies": "", "strengths": "",
        "pinfo": {"father": "", "mother": "", "dob": "", "gender": "", "marital": "", "nationality": "",
                  "languages": "", "address": ""},
        "decl": {"text": "I hereby declare that the information given above is true.", "place": "", "date": "",
                 "name": ""},
        "summary": "", "exp": [], "edu": [],
        "skillGroups": [{"id": "core", "label": "Core Technologies / Languages", "value": ""}],
        "proj": [], "certs": [], "ach": [], "langs": [],
        "links": {"linkedin": "", "github": ""}, "linkStyle": "icon", "linkExtras": [], "custom": [],
        "hidden": {"hobbies": True}, "showPhoto": False, "titles": {}, "design": None,
        "cover": {"company": "", "role": "", "subject": True},
    }  # fmt: skip


def test_blank_resume_rule():
    assert is_blank_resume(None) and is_blank_resume({}) and is_blank_resume(blank())
    assert is_blank_resume(blank("Asha Rao (test)", "user001@test.nm7.invalid", "+91 90000 00000"))  # the account's
    assert not is_blank_resume({**blank(), "summary": "Fresher looking for data work."})
    assert not is_blank_resume({**blank(), "edu": [{"institution": "JNTU", "degree": ""}]})
    assert not is_blank_resume({**blank(), "skillGroups": [{"id": "core", "label": "Core", "value": "SQL"}]})
    assert not is_blank_resume({**blank(), "personal": {**blank()["personal"], "headline": "Data Analyst"}})
    assert not is_blank_resume({**blank(), "links": {"linkedin": "https://linkedin.com/in/asha"}})
    started = test_users.resume_data(test_users.person(1))  # a "Started" test user: name and studies typed
    assert test_users.person(1)["stage"] == "started" and not is_blank_resume(started)


async def test_no_resume_test_users_have_none_and_the_quick_start_asks(db, admin_client, make_client):
    owner = await admin_client("owner")
    await owner.post(ADMIN)
    await owner.post(f"{ADMIN}/more")
    none = [test_users.person(i) for i in range(test_users.COUNT) if test_users.person(i)["stage"] == "none"]
    assert len(none) == 40 and {p["n"] for p in none} >= {1, 101}  # 20 in the first 100, 20 in the next 100
    assert await db[RESUMES].count_documents({"user_id": {"$in": [p["id"] for p in none]}}) == 0
    # open "No resume" test user 101: the quick start asks for a resume, also after the dashboard saved a blank one
    r = (await owner.post(f"{ADMIN}/101/open")).json()
    phone = make_client()
    await phone.post("/api/public/demo-student", json={"token": r["path"].split("#t=")[1]})
    s = (await phone.get("/api/me/setup")).json()["setup"]["jobseeker"]
    assert "resume" not in s["answers"] and "resume" not in s["prefilled"]
    me = (await phone.get("/api/auth/me")).json()
    made = await phone.post("/api/me/resumes", json={"id": "r1blank", "name": "My resume", "active": True,
                                                     "data": blank(me["name"], me["email"])})  # fmt: skip
    assert made.status_code == 201, made.text
    s = (await phone.get("/api/me/setup")).json()["setup"]["jobseeker"]
    assert "resume" not in s["answers"] and "resume" not in s["prefilled"]
    finish = await phone.put("/api/me/setup/jobseeker", json={"answers": {}, "done": True})
    assert finish.status_code == 400 and finish.json()["error"]["code"] == "resume_needed"
    # a test user with a complete resume (test user 103): the quick start knows it
    r = (await owner.post(f"{ADMIN}/103/open")).json()
    other = make_client()
    await other.post("/api/public/demo-student", json={"token": r["path"].split("#t=")[1]})
    s = (await other.get("/api/me/setup")).json()["setup"]["jobseeker"]
    assert s["answers"].get("resume") == "uploaded" and "resume" in s["prefilled"]


async def test_repair_removes_blank_resumes_of_no_resume_test_users_only(db, admin_client):
    assert (await (await admin_client("support")).post(f"{ADMIN}/repair-resumes")).status_code == 403
    owner = await admin_client("owner")
    await owner.post(ADMIN)
    t = test_users.now()
    doc = lambda uid, key, data: {"key": key, "user_id": uid, "name": "My resume", "data": data, "active": True,  # noqa: E731
                                  "versions": [], "created_at": t, "updated_at": t}  # fmt: skip
    typed = {**blank(), "summary": "I typed this myself."}
    await db[USERS].insert_one({"_id": "real", "email_lc": "real@example.com", "name": "Real", "role": "customer"})
    await db[RESUMES].insert_many([
        doc(uid_of(1), "rb", blank("Asha (test)")),  # "No resume" test user, blank: goes
        doc(uid_of(6), "rb", blank()),  # "No resume" test user, blank: goes
        doc(uid_of(11), "rt", typed),  # "No resume" test user who typed something: stays
        doc(uid_of(2), "rb", blank()),  # a "Started" test user: never touched
        doc("real", "rb", blank()),  # a real person's blank resume: never touched
    ])  # fmt: skip
    assert (await owner.post(f"{ADMIN}/repair-resumes")).json() == {"removed": 2}
    left = {(r["user_id"], r["key"]) async for r in db[RESUMES].find({"key": {"$in": ["rb", "rt"]}})}
    assert left == {(uid_of(11), "rt"), (uid_of(2), "rb"), ("real", "rb")}
    assert await db[RESUMES].count_documents({"user_id": "real"}) == 1
    assert (await owner.post(f"{ADMIN}/repair-resumes")).json() == {"removed": 0}  # safe to press again
    logged = [a["data"] async for a in db[AUDIT_LOG].find({"action": "test_users_repair_resumes"})]
    assert logged == [{"removed": 2}, {"removed": 0}]
