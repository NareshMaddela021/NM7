"""Auto Apply 2.0: "Make an apply kit for this job" (app/autoapply/jobkit.py). The kit is the one the morning run
makes for a Ready job (same item in Jobs ready, same tailoring and truth check) and the Nm7 Apply helper finds it; it
works with Auto Apply off and never turns it on; a job that has a kit gets it back without spending again; at most 10
new kits a day; the AI allowance runs out → the rules version, said in plain words; only job seekers, only company-site
jobs, behind the 2.0 switch; erased with the account."""

from datetime import timedelta

from app.autoapply import jobkit, tailoring
from app.core import ai_quota
from app.core.config import get_settings
from app.core.db import AUDIT_LOG, AUTO_COPIES, AUTO_ITEMS, JOBS, USERS
from app.core.time import ist_day, now
from app.me.erase import erase_user_data
from app.site import save_site
from tests.conftest import approved_expert, signup
from tests.jobs_helpers import add_resume, strong_resume
from tests.test_auto_apply_a6 import HELPER, OT, ok, paired, ready, site_job
from tests.test_auto_apply_engine import company_job, no_ai, roomy  # noqa: F401
from tests.test_auto_apply_v2 import EMAIL, SITE, fake_ai, good_answer
from tests.test_companies_posting import verified
from tests.test_companies_signup import no_network  # noqa: F401

KIT = "/api/apply-kit"


async def seeker(client, outbox, db, testers=True):
    """A job seeker with a resume who never set up Auto Apply (no rules, no consent: it is off)."""
    if testers:
        await save_site(db, SITE)
    await signup(client, outbox, email=EMAIL, name="Sai Varsha")
    await add_resume(client, data=strong_resume())
    return (await db[USERS].find_one({"email": EMAIL}))["_id"]


async def test_works_with_auto_apply_off_and_the_helper_finds_it(client, outbox, db, make_client):
    uid = await seeker(client, outbox, db)
    j = await site_job(db)
    s = ok(await client.get(KIT))
    assert s["on"] and s["signedIn"] and s["left"] == 10 and s["limit"] == 10 and s["paired"] is False
    d = ok(await client.post(f"{KIT}/{j['_id']}"))
    assert d["reused"] is False and d["left"] == 9 and d["aiNote"] == ""
    assert d["kit"]["applyUrl"] == j["apply"]["url"] and d["kit"]["applyHost"] == "zeta.in"
    assert d["readyPath"] == "/me/auto-apply/v2?tab=ready"
    it = await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": j["_id"]})
    assert it["_id"] == d["kit"]["id"] and it["state"] == "ready" and it["v2"] and it["channel_v2"] == "one_tap"
    assert it["kit_day"] == ist_day() and it["copy_id"] and "counted_day" not in it and "ready_day" not in it
    copy = await db[AUTO_COPIES].find_one({"_id": it["copy_id"]})
    assert copy["v2"] and copy["truth"]["ok"] and copy["cover_note"]  # the same tailoring as the morning run
    u = await db[USERS].find_one({"_id": uid})
    assert not (u.get("auto_apply") or {}).get("on")  # Auto Apply was not turned on
    # in Jobs ready, with its kit, like the morning run's
    card = next(c for c in ok(await client.get(OT))["items"] if c["id"] == it["_id"])
    assert card["readyText"].startswith("You made this kit") and card["applyUrl"] == j["apply"]["url"]
    k = ok(await client.get(f"{OT}/{it['_id']}/kit"))
    assert k["coverNote"] and k["answers"] and k["resume"]["ready"]
    # the extension's lookup finds it with no change
    ext, _ = await paired(client, make_client)
    assert [x["id"] for x in ok(await ext.get(f"{HELPER}/kits"))["items"]] == [it["_id"]]
    assert ok(await ext.get(f"{HELPER}/kits/{it['_id']}"))["applyUrl"] == j["apply"]["url"]
    assert ok(await client.get(KIT))["paired"] is True
    # asked again: the same kit, nothing made or counted again
    again = ok(await client.post(f"{KIT}/{j['_id']}"))
    assert again["reused"] is True and again["kit"]["id"] == it["_id"] and again["left"] == 9
    assert await db[AUTO_COPIES].count_documents({"user_id": uid}) == 1
    assert await db[AUDIT_LOG].count_documents({"action": "auto_apply.v2_job_kit"}) == 1


async def test_a_job_with_a_kit_gets_it_back_without_tailoring(client, outbox, db, monkeypatch):
    uid, jobs, items = await ready(client, outbox, db, n=1)  # the morning run made it

    async def never(*a, **k):
        raise AssertionError("tailored again")

    monkeypatch.setattr(tailoring, "build", never)
    d = ok(await client.post(f"{KIT}/{jobs[0]['_id']}"))
    assert d["reused"] is True and d["kit"]["id"] == items[0]["_id"] and d["left"] == 10


async def test_ten_kits_a_day(client, outbox, db):
    uid = await seeker(client, outbox, db)
    jobs = [await site_job(db, title=f"Data Analyst {i}", url=f"https://zeta.in/careers/{i}") for i in range(11)]
    for n, j in enumerate(jobs[:10]):
        assert ok(await client.post(f"{KIT}/{j['_id']}"))["left"] == 9 - n
    r = await client.post(f"{KIT}/{jobs[10]['_id']}")
    assert r.status_code == 429 and r.json()["error"]["code"] == "kit_limit"
    assert "10 apply kits today" in r.json()["error"]["message"] and "tomorrow" in r.json()["error"]["message"]
    assert not await db[AUTO_ITEMS].find_one({"user_id": uid, "job_id": jobs[10]["_id"]})
    assert ok(await client.get(KIT))["left"] == 0
    assert ok(await client.post(f"{KIT}/{jobs[0]['_id']}"))["reused"] is True  # a kit already made still opens
    # the next India day: more kits
    yesterday = ist_day(now() - timedelta(days=1))
    await db[AUTO_ITEMS].update_many({"user_id": uid}, {"$set": {"kit_day": yesterday}})
    assert ok(await client.post(f"{KIT}/{jobs[10]['_id']}"))["left"] == 9


async def test_ai_allowance_used_up_gives_the_rules_kit_in_plain_words(client, outbox, db, monkeypatch):
    uid = await seeker(client, outbox, db)
    calls: list = []
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")
    monkeypatch.setattr(tailoring, "call_model", fake_ai(good_answer, calls))
    a, b = await site_job(db), await site_job(db, title="Data Analyst Fresher", url="https://zeta.in/careers/b")
    d = ok(await client.post(f"{KIT}/{a['_id']}"))  # with allowance: the AI version, counted in the allowance
    assert d["aiNote"] == "" and calls == ["Junior Data Analyst"]
    copy = await db[AUTO_COPIES].find_one({"user_id": uid, "job_id": a["_id"]})
    assert copy["source"] == "ai"
    monkeypatch.setitem(ai_quota.PER_PERSON, "autoapply_tailor", 1)  # today's allowance is used up
    d = ok(await client.post(f"{KIT}/{b['_id']}"))
    assert d["aiNote"] == jobkit.AI_TEXT and "used up" in d["aiNote"] and len(calls) == 1
    copy = await db[AUTO_COPIES].find_one({"user_id": uid, "job_id": b["_id"]})
    assert copy["source"] == "rules" and copy["stats"]["ai"] == "limited" and copy["cover_note"]
    # the site's daily cap: the same
    monkeypatch.setitem(ai_quota.PER_PERSON, "autoapply_tailor", 25)
    monkeypatch.setattr(ai_quota, "DAILY_CAP", 0)
    c = await site_job(db, title="SQL Data Analyst", url="https://zeta.in/careers/c")
    assert ok(await client.post(f"{KIT}/{c['_id']}"))["aiNote"] == jobkit.AI_TEXT and len(calls) == 1


async def test_only_job_seekers_signed_in_and_behind_the_switch(client, outbox, db, make_client):
    j = await site_job(db)
    out = make_client()
    assert ok(await out.get(KIT)) == {"on": False, "signedIn": False}  # switch OFF: no button for visitors
    assert (await out.post(f"{KIT}/{j['_id']}")).status_code == 401
    await save_site(db, {"auto_apply_v2": {"public": True}})
    assert ok(await out.get(KIT)) == {"on": True, "signedIn": False}  # the button invites sign-in
    await save_site(db, {"auto_apply_v2": {"public": False}})
    expert, _ = await approved_expert(make_client, outbox, db)
    assert ok(await expert.get(KIT))["on"] is False
    r = await expert.post(f"{KIT}/{j['_id']}")
    assert r.status_code == 403 and "job seekers" in r.json()["error"]["message"]
    # a real job seeker while the switch is OFF and they aren't a tester: nothing
    await seeker(client, outbox, db, testers=False)
    assert ok(await client.get(KIT))["on"] is False
    assert (await client.post(f"{KIT}/{j['_id']}")).status_code == 404
    assert not await db[AUTO_ITEMS].count_documents({})


async def test_only_open_company_site_jobs(client, outbox, db):
    session, cid = await verified(client, outbox, db)
    on_nm7 = await company_job(client, session, cid, "Junior Data Analyst")
    uid = await seeker(client, outbox, db)
    r = await client.post(f"{KIT}/{on_nm7['id']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_company_site"
    shut = await site_job(db, url="https://zeta.in/careers/shut")
    await db[JOBS].update_one({"_id": shut["_id"]}, {"$set": {"status": "closed"}})
    assert (await client.post(f"{KIT}/{shut['_id']}")).json()["error"]["code"] == "closed"
    assert (await client.post(f"{KIT}/nope")).status_code == 404
    # a job Auto Apply skipped (or a suggestion) becomes the kit; one already applied to is refused
    j = await site_job(db)
    await db[AUTO_ITEMS].insert_one({"_id": "old", "user_id": uid, "job_id": j["_id"], "state": "skipped",
                                     "reason": "not_applying", "title": j["title"], "slug": j["slug"],
                                     "channel": "link", "counted_day": ist_day()})  # fmt: skip
    d = ok(await client.post(f"{KIT}/{j['_id']}"))
    it = await db[AUTO_ITEMS].find_one({"_id": "old"})
    assert d["kit"]["id"] == "old" and it["state"] == "ready" and it["copy_id"] and "counted_day" not in it
    assert ok(await client.post(f"{OT}/old/applied"))["state"] == "applied"
    assert (await client.post(f"{KIT}/{j['_id']}")).json()["error"]["code"] == "already_applied"


async def test_no_resume_and_erased_with_the_account(client, outbox, db):
    await save_site(db, SITE)
    await signup(client, outbox, email=EMAIL, name="Sai Varsha")
    j = await site_job(db)
    r = await client.post(f"{KIT}/{j['_id']}")
    assert r.status_code == 409 and "resume" in r.json()["error"]["message"]
    await add_resume(client, data=strong_resume())
    ok(await client.post(f"{KIT}/{j['_id']}"))
    uid = (await db[USERS].find_one({"email": EMAIL}))["_id"]
    out = await erase_user_data(db, uid)
    assert out["auto_apply_items"] == 1 and out["auto_apply_versions"] == 1
    assert not await db[AUTO_COPIES].count_documents({"user_id": uid})
