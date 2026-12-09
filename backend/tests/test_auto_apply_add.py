"""PR J "Add to Auto Apply" on a job card (POST /api/me/auto-apply/v2/add/{job_id}): the job goes into the existing
queue by the candidate's own approval mode (approve: the Approve list, nothing sent; full auto: sent), only with their
consent and while Auto Apply is on, never twice, behind the launch switch, and audit logged. A job on a company's own
website is never filled in from here: it waits in "Jobs ready" for the candidate's own tap."""

from app.core.db import APPLICATIONS, AUDIT_LOG, AUTO_ITEMS, JOBS, USERS
from tests.conftest import signup
from tests.jobs_helpers import add_resume, strong_resume
from tests.test_auto_apply_engine import company_job, no_ai, roomy  # noqa: F401
from tests.test_auto_apply_v2 import EMAIL, V2, tester
from tests.test_companies_posting import verified
from tests.test_companies_signup import no_network  # noqa: F401


async def test_switch_off_and_not_set_up(client, outbox, db):
    session, cid = await verified(client, outbox, db)
    job = await company_job(client, session, cid, "Junior Data Analyst")
    await signup(client, outbox, email=EMAIL)
    await add_resume(client, data=strong_resume())
    assert (await client.post(f"{V2}/add/{job['id']}")).status_code == 404  # hidden while the switch is off
    from app.site import save_site

    await save_site(db, {"auto_apply_v2": {"testers": [EMAIL]}})
    r = await client.post(f"{V2}/add/{job['id']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_set_up"  # no consent: nothing queued
    assert await db[AUTO_ITEMS].count_documents({}) == 0


async def test_approve_mode_waits_for_approval_and_never_twice(client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    session, cid = await verified(client, outbox, db)
    job = await company_job(client, session, cid, "Junior Data Analyst")
    uid = await tester(client, outbox, db)  # approve each: the default
    r = await client.post(f"{V2}/add/{job['id']}")
    assert r.status_code == 200, r.text
    assert r.json() == {"state": "waiting_approval", "mode": "approve"}
    it = await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": job["id"]})
    assert it["state"] == "waiting_approval" and it["source"] == "candidate" and it["v2"]
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0  # nothing sent before Approve
    again = await client.post(f"{V2}/add/{job['id']}")
    assert again.status_code == 409 and again.json()["error"]["code"] == "already"
    assert await db[AUTO_ITEMS].count_documents({"user_id": uid}) == 1
    assert await db[AUDIT_LOG].find_one({"action": "auto_apply.v2_added", "target": job["id"]})
    # it is in the existing Approve list
    lst = (await client.get(f"{V2}/approvals")).json()
    assert [x["job"]["id"] for x in lst["items"]] == [job["id"]]
    # the person's own data export holds it (DPDP), and their saved jobs
    r = await client.get("/api/me/data-export")
    assert r.status_code == 200, r.text
    exp = r.json()
    assert [x["source"] for x in exp["autoApplyItems"]] == ["candidate"] and exp["savedJobs"] == []


async def test_full_auto_sends_and_pause_stops(client, outbox, db):
    session, cid = await verified(client, outbox, db)
    a = await company_job(client, session, cid, "Junior Data Analyst")
    b = await company_job(client, session, cid, "Data Analyst Trainee")
    uid = await tester(client, outbox, db, mode="full_auto")
    r = await client.post(f"{V2}/add/{a['id']}")
    assert r.status_code == 200 and r.json()["state"] == "applied", r.text
    assert await db[APPLICATIONS].count_documents({"user_id": uid, "job_id": a["id"]}) == 1
    assert (await client.post(f"{V2}/pause", json={"paused": True})).status_code == 200
    r = await client.post(f"{V2}/add/{b['id']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "paused"
    assert not await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": b["id"]})


async def test_company_site_job_waits_for_the_candidates_tap(client, outbox, db):
    session, cid = await verified(client, outbox, db)
    job = await company_job(client, session, cid, "Junior Data Analyst")
    await db[JOBS].update_one(
        {"_id": job["id"]}, {"$set": {"apply": {"method": "link", "url": "https://acme.com/jobs/1"}}}
    )
    uid = await tester(client, outbox, db, mode="full_auto")
    r = await client.post(f"{V2}/add/{job['id']}")
    assert r.status_code == 200 and r.json()["state"] == "ready", r.text
    it = await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": job["id"]})
    assert it["state"] == "ready" and it["channel_v2"] == "one_tap"  # never the company's form from here
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0
    assert (await db[USERS].find_one({"_id": uid}))["auto_apply"]["on"] is True
