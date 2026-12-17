"""Phase 2 demo: "Demo Tech Solutions (demo)" with 2 admins, 5 jobs and applicants from the demo college; 3 sample
sign-ups in Admin → Companies (clean, duplicate GSTIN, same-address burst); never public; "Reset and open as
company" signs the browser in as the demo main admin; Remove takes it all away."""

from bson import ObjectId

from app.companies import demo
from app.core.db import APPLICATIONS, COMPANIES, JOBS, PROGRAM_APPS, PROGRAMS
from app.orgs import demo as college_demo
from tests.test_companies_signup import H, no_network  # noqa: F401


async def test_demo_company(client, db, admin_client):
    assert (await (await admin_client("support")).post("/api/admin/demo-company/open")).status_code == 403
    owner = await admin_client("owner")
    r = (await owner.post("/api/admin/demo-company/open")).json()
    assert r["jobs"] == 5 and r["live"] == 2 and r["applicants"] > 5 and r["samples"] == 3
    session = r["session"]
    # the dashboard as the demo main admin
    mine = (await client.get("/api/company/mine", headers=H(session))).json()
    cid = demo.COMPANY_ID
    assert any(c["id"] == cid for c in (mine["companies"] if isinstance(mine, dict) else mine))
    ov = (await client.get(f"/api/company/{cid}/overview", headers=H(session))).json()
    # fix round item 11: within the posting limit (3), with room to post one more
    assert ov["liveJobs"] == 2 and ov["trust"] == "verified" and ov["myRole"] == "main"
    assert ov["room"]["allowed"] is True and ov["room"]["used"] == 2 and ov["room"]["limit"] == 3
    c = await db[COMPANIES].find_one({"_id": cid})
    assert [m["role"] for m in c["members"]] == ["main", "full"]
    out = (await client.get(f"/api/company/{cid}/applicants", headers=H(session))).json()
    assert len(out["items"]) == r["applicants"]
    assert any(not x["fit"]["ok"] for x in out["items"])  # "Not a fit" labels show, never hidden
    assert out["items"][-1]["fit"]["ok"] is False or all(x["fit"]["ok"] for x in out["items"])
    # never public
    assert (await client.get("/api/jobs", params={"q": "Demo Tech"})).json()["total"] == 0
    job = await db[JOBS].find_one({"company_id": cid})
    assert (await client.get(f"/api/jobs/{job['slug']}")).status_code == 404
    assert (await client.get(f"/api/companies/{c['slug']}")).status_code == 404
    # the 3 sample sign-ups in the trust queue, with their flags
    q = (await owner.get("/api/admin/companies", params={"state": "pending", "q": "(demo)"})).json()["items"]
    flags = {x["id"]: [f["code"] for f in x["flags"]] for x in q}
    assert flags[demo.SAMPLES[0]] == []
    assert flags[demo.SAMPLES[1]] == ["duplicate_registration"]
    assert "ip_burst" in flags[demo.SAMPLES[2]]
    # item 35: an internship posted while trying the demo ("TEST ...") is gone after a reset; a real one stays
    prog = {"kind": "internship", "title": "TEST internship", "weeks": 4, "stipend": 8000, "remote": True, "seats": 2,
            "brief": "Help the team test the new billing screens and write short notes."}  # fmt: skip
    made = await client.post(f"/api/company/{cid}/programs", headers=H(session), json=prog)
    assert made.status_code == 201, made.text
    await db[PROGRAMS].insert_one({"_id": "real-prog", "company_id": "real-co", "title": "TEST real", "demo": False})
    await db[PROGRAM_APPS].insert_one({"program_id": ObjectId(made.json()["id"]), "company_id": cid, "user_id": "u1"})
    # reset is repeatable; remove takes it all away
    again = (await owner.post("/api/admin/demo-company/open")).json()
    assert (
        again["jobs"] == 5
        and await db[COMPANIES].count_documents({"demo": True, "_id": {"$in": [cid, *demo.SAMPLES]}}) == 4
    )
    assert await db[PROGRAMS].count_documents({"company_id": cid}) == 0
    assert await db[PROGRAM_APPS].count_documents({"company_id": cid}) == 0
    assert await db[PROGRAMS].count_documents({"_id": "real-prog"}) == 1
    assert (await owner.delete("/api/admin/demo-company")).json() == {"removed": 4}
    assert await db[JOBS].count_documents({"company_id": cid}) == 0
    assert await db[APPLICATIONS].count_documents({"company_id": cid}) == 0


async def test_demo_samples_approve_and_domain_warning(client, db, admin_client):
    """Fix round items 10 and 22: the clean sample has both emails confirmed and can be approved; the panel shows each
    email's real state; a sample whose emails aren't on its website's domain shows the warning."""
    owner = await admin_client("owner")
    await owner.post("/api/admin/demo-company/open")
    got = await owner.get("/api/admin/companies", params={"state": "pending", "q": "(demo)"})
    q = {x["id"]: x for x in got.json()["items"]}
    clean, dupe, burst = (q[s] for s in demo.SAMPLES)
    assert clean["emailsConfirmed"] == {"admin": True, "company": True} and clean["trust"] == "basic"
    assert dupe["emailsConfirmed"] == {"admin": True, "company": False} and dupe["trust"] == "unverified"
    assert "email_domain" not in [f["code"] for f in clean["flags"]]
    gap = next(f for f in burst["flags"] if f["code"] == "email_domain")
    assert "burst.demo.nm7.invalid" in gap["text"] and "burst-careers.invalid" in gap["text"]
    r = await owner.post(f"/api/admin/companies/{clean['id']}/approve")
    assert r.status_code == 200 and r.json()["trust"] == "verified"
    r = await owner.post(f"/api/admin/companies/{dupe['id']}/approve")
    assert r.status_code == 400 and r.json()["error"]["code"] == "emails"


async def test_demo_company_first_open_has_applicants(db, admin_client):
    """Fresh database: the very first "Reset and open as company" has applicants, the same people and count as the
    second open, even when other demos' people (no resume) were made first. Demo data stays marked demo."""
    from app.core.db import USERS
    from app.hire import demo as hire_demo

    # the demo college isn't made yet
    assert await db[USERS].count_documents({"_id": {"$in": college_demo.student_ids()}}) == 0
    await hire_demo.seed_people(db)  # demo people without a resume, made before the demo college
    real = {"_id": "real-user-1", "email": "real@example.com", "role": "customer", "name": "Real Person"}
    await db[USERS].insert_one(real)
    owner = await admin_client("owner")

    async def opened():
        r = (await owner.post("/api/admin/demo-company/open")).json()
        uids = sorted(await db[APPLICATIONS].distinct("user_id", {"company_id": demo.COMPANY_ID}))
        return r, uids

    first, first_uids = await opened()
    second, second_uids = await opened()
    assert first["applicants"] > 0
    assert first["applicants"] == second["applicants"] == len(demo.PLAN) + first["auto"]
    assert first["auto"] == second["auto"] > 0
    assert first_uids == second_uids and len(first_uids) == first["applicants"]
    assert set(first_uids) <= set(college_demo.student_ids())  # the demo college's students only
    assert await db[APPLICATIONS].count_documents({"company_id": demo.COMPANY_ID, "demo": {"$ne": True}}) == 0
    assert await db[USERS].find_one({"_id": "real-user-1"}) == real
    assert await db[APPLICATIONS].count_documents({"user_id": "real-user-1"}) == 0
