"""Auto Apply 2.0: "Your first pick" (app/autoapply/firstpick.py). After the quick start Nm7 picks the best open job
for the person (the 2.0 match score, their cities / remote and level) and makes its kit: a company-site job through
jobkit.make (Jobs ready, the helper), a job on Nm7 or by email through the engine's item and tailoring, waiting for
approval, sent only after the person's own "Yes, send it" tap. Counted in the 10 kits a day; behind the 2.0 switch;
no match is said plainly."""

from app.core.db import APPLICATIONS, AUDIT_LOG, AUTO_COPIES, AUTO_ITEMS, JOBS, USERS
from app.site import save_site
from tests.test_apply_kit import KIT, seeker
from tests.test_auto_apply_a3 import email_job, email_on, to_company  # noqa: F401
from tests.test_auto_apply_a6 import DESC, OT, ok, site_job
from tests.test_auto_apply_engine import company_job, no_ai, roomy  # noqa: F401
from tests.test_auto_apply_v2 import EMAIL
from tests.test_companies_posting import verified
from tests.test_companies_signup import no_network  # noqa: F401
from tests.test_jobs_public import add

FP = "/api/first-pick"


async def job_in(db, city, title="Junior Data Analyst", url="https://zeta.in/careers/c", **over):
    """A company-site job (like site_job) in another city."""
    return await add(db, title=title, company={"name": "Zeta Retail", "website": "zeta.in"}, applyMethod="link",
                     applyUrl=url, locations=[city], workType="onsite", skills=["SQL", "Power BI"], description=DESC,
                     **over)  # fmt: skip


async def test_company_site_job_gets_the_apply_kit_once(client, outbox, db):
    uid = await seeker(client, outbox, db)
    assert ok(await client.get(FP)) == {"on": True, "hasKit": False, "pick": None}
    far = await job_in(db, "Mumbai", title="Data Analyst Mumbai", url="https://zeta.in/careers/m")
    j = await site_job(db)
    await db[USERS].update_one({"_id": uid}, {"$set": {"cities": "Hyderabad"}})  # the quick start's cities
    d = ok(await client.post(FP))
    p = d["pick"]
    assert p["job"]["id"] == j["_id"] and p["job"]["id"] != far["_id"] and p["channel"] == "one_tap"
    assert p["kit"]["applyUrl"] == j["apply"]["url"] and p["kit"]["applyHost"] == "zeta.in"
    assert isinstance(p["ats"], int) and 0 <= p["ats"] <= 100 and p["version"]["coverNote"]
    assert p["left"] == 9 and p["limit"] == 10 and p["paired"] is False and p["readyPath"].endswith("tab=ready")
    it = await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": j["_id"]})
    assert it["first_pick"] and it["state"] == "ready" and it["kit_day"] and it["copy_id"]
    # in Jobs ready like any kit, and the Make-a-kit button counts it
    assert any(c["id"] == it["_id"] for c in ok(await client.get(OT))["items"])
    assert ok(await client.get(KIT))["left"] == 9
    # asked again (another page load): the same pick, nothing made again
    again = ok(await client.post(FP))["pick"]
    assert again["id"] == p["id"] and again["left"] == 9
    assert ok(await client.get(FP))["pick"]["id"] == p["id"]
    assert await db[AUTO_COPIES].count_documents({"user_id": uid}) == 1


async def test_nm7_job_waits_for_the_tap_then_goes_through_auto_apply(client, outbox, db):
    session, cid = await verified(client, outbox, db)
    job = await company_job(client, session, cid, "Junior Data Analyst")
    uid = await seeker(client, outbox, db)
    await save_site(db, {"auto_apply_v2": {"testers": [EMAIL], "public": True}})
    p = ok(await client.post(FP))["pick"]
    assert p["job"]["id"] == job["id"] and p["channel"] == "internal" and p["state"] == "waiting_approval"
    assert "Send my application for Junior Data Analyst" in p["sendText"] and p["version"]["coverNote"]
    assert not await db[APPLICATIONS].find_one({"user_id": uid})  # nothing goes out before the tap
    r = await client.post(f"{FP}/{p['id']}/send", json={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "agree"
    d = ok(await client.post(f"{FP}/{p['id']}/send", json={"agree": True}))
    assert d["state"] == "applied" and d["pick"]["state"] == "applied"
    app = await db[APPLICATIONS].find_one({"user_id": uid, "job_id": job["id"]})
    assert app["origin"] == "auto" and app["channel"] == "nm7" and app["company_id"] == cid and app["v2"]
    assert await db[AUDIT_LOG].count_documents({"action": "auto_apply.v2_first_pick_send"}) == 1
    r = await client.post(f"{FP}/{p['id']}/send", json={"agree": True})  # never twice
    assert r.status_code == 404
    u = await db[USERS].find_one({"_id": uid})
    assert not (u.get("auto_apply") or {}).get("on")  # Auto Apply itself was not turned on


async def test_email_job_sent_only_after_the_tap(client, outbox, db, email_on, monkeypatch):  # noqa: F811
    from app.core import email as mail

    monkeypatch.setattr(mail, "get_mailer", lambda: outbox)  # the send path's own mailer, here the test outbox
    await save_site(db, {"auto_apply_v2": {"testers": [EMAIL], "public": True}})
    uid = await seeker(client, outbox, db, testers=False)
    j = await email_job(db)
    p = ok(await client.post(FP))["pick"]
    assert p["job"]["id"] == j["_id"] and p["channel"] == "email" and p["state"] == "waiting_approval"
    assert not to_company(outbox)
    d = ok(await client.post(f"{FP}/{p['id']}/send", json={"agree": True}))
    assert d["state"] == "sent" and len(to_company(outbox)) == 1
    assert (await db[APPLICATIONS].find_one({"user_id": uid, "job_id": j["_id"]}))["channel"] == "email"


async def test_no_match_is_said_plainly(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await db[USERS].update_one({"_id": uid}, {"$set": {"job_alert": {"cities": ["Chennai"], "remote": False}}})
    await site_job(db)  # Hyderabad only
    senior = await job_in(db, "Chennai", title="Lead Data Analyst", url="https://zeta.in/careers/l", experience="8_12")
    shut = await job_in(db, "Chennai", title="SQL Analyst", url="https://zeta.in/careers/s")
    await db[JOBS].update_one({"_id": shut["_id"]}, {"$set": {"status": "closed"}})
    d = ok(await client.post(FP))
    assert d["pick"] is None and "No open job matches" in d["none"] and d["jobsPath"] == "/jobs"
    assert not await db[AUTO_ITEMS].count_documents({"user_id": uid})
    assert senior["_id"]


async def test_hidden_behind_the_switch_and_after_a_kit(client, outbox, db, make_client):
    await seeker(client, outbox, db, testers=False)
    await site_job(db)
    assert ok(await client.get(FP)) == {"on": False}
    assert (await client.post(FP)).status_code == 404
    await save_site(db, {"auto_apply_v2": {"testers": [EMAIL]}})
    other = await site_job(db, title="Data Analyst Fresher", url="https://zeta.in/careers/x")
    ok(await client.post(f"{KIT}/{other['_id']}"))  # a kit made from the job page first
    assert ok(await client.get(FP)) == {"on": True, "hasKit": True, "pick": None}
    assert (await make_client().get(FP)).status_code == 401


async def test_pick_fits_the_persons_level(client, outbox, db):
    """1 Dec (the PM's test user Asha): a person starting out (half a year of internship) is never picked a Senior /
    Lead title, even when the job gives no years and its skills match; the junior job is picked instead. With only
    senior jobs open, there is no pick."""
    uid = await seeker(client, outbox, db)
    await db[USERS].update_one({"_id": uid}, {"$set": {"target_role": "Junior Data Analyst", "cities": "Hyderabad"}})
    for n, t in enumerate(["RTR Senior Analyst", "Senior Consultant", "Automation Engineer Lead Analyst"]):
        await site_job(db, title=t, url=f"https://zeta.in/careers/sr-{n}", experience="not_stated")
    d = ok(await client.post(FP))
    assert d["pick"] is None and "No open job matches" in d["none"]
    j = await site_job(db, title="Data Analyst Trainee", url="https://zeta.in/careers/jr", experience="fresher")
    assert ok(await client.post(FP))["pick"]["job"]["id"] == j["_id"]
