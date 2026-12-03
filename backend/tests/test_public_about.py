"""GET /api/public/about (round G1): live numbers and open features for nm7.si/about and the feature pages."""

from datetime import timedelta

import pytest

from app import about
from app.core.db import JOBS, SETTINGS
from app.core.time import now


@pytest.fixture(autouse=True)
def fresh_cache():
    about.reset()
    yield
    about.reset()


async def job(db, jid, experience="fresher", company="Orbit Labs", **over):
    doc = {"_id": jid, "title": "Sales Executive", "description": "Sell.", "company": {"name": company},
           "slug": f"sales-{jid}", "dedupe_key": jid, "status": "active", "experience": experience, **over}  # fmt: skip
    await db[JOBS].insert_one(doc)


async def test_counts_only_jobs_anyone_may_see(client, db):
    await job(db, "a", "internship")
    await job(db, "b", "fresher", company="Kite Foods")
    await job(db, "c", "15_plus", company="Kite Foods")
    await job(db, "d", "8_12", status="closed")  # closed: not counted
    await job(db, "e", "12_15", demo=True)  # a demo job: never counted
    await job(db, "f", "3_5", closes_at=now() - timedelta(days=1))  # closing date passed
    r = await client.get("/api/public/about")
    assert r.status_code == 200
    d = r.json()
    assert d["openJobs"] == 3
    assert d["companies"] == 2
    assert d["experience"]["from"] == "internship" and d["experience"]["fromLabel"] == "Internship"
    assert d["experience"]["to"] == "15_plus" and d["experience"]["toLabel"] == "15+ years"
    assert d["experience"]["bands"]["fresher"] == 1 and d["experience"]["bands"]["8_12"] == 0
    assert "public" in r.headers["cache-control"]
    assert d["updatedAt"]


async def test_empty_board_says_nothing_made_up(client):
    d = (await client.get("/api/public/about")).json()
    assert d["openJobs"] == 0 and d["companies"] == 0
    assert d["experience"]["from"] is None and d["experience"]["fromLabel"] == ""


async def test_defaults_keep_switched_off_features_off(client):
    live = (await client.get("/api/public/about")).json()["live"]
    # the launch switches are OFF by default: a fresh site never claims them
    assert live["autoApplyV2"] is False and live["applyKits"] is False and live["chromeHelper"] is False
    assert live["verifiedBadge"] is False and live["codeRunner"] is False
    # always-on parts, and the switches that are ON by default
    assert live["skillChecks"] and live["playground"] and live["collegeDrives"]
    assert live["hireNow"] and live["interviewPrep"]


async def test_switches_follow_admin_settings(client, db):
    await db[SETTINGS].update_one(
        {"_id": "site"},
        {"$set": {"auto_apply_v2.public": True, "auto_apply_v2.helper_promote": True, "vetting.public": True,
                  "auto_apply_v2.helper_store_url": "https://chromewebstore.google.com/detail/x", "hire.on": False}},
        upsert=True,
    )  # fmt: skip
    d = (await client.get("/api/public/about")).json()
    live = d["live"]
    assert live["autoApplyV2"] and live["applyKits"] and live["chromeHelper"] and live["verifiedBadge"]
    assert live["hireNow"] is False
    assert d["helperStoreUrl"] == "https://chromewebstore.google.com/detail/x"


def test_helper_needs_a_real_store_link_and_the_auto_apply_switch():
    site = {"auto_apply_v2": {"public": True, "helper_promote": True, "helper_store_url": "javascript:alert(1)"},
            "auto_apply": {"on": True}}  # fmt: skip
    assert about.live_flags(site)["chromeHelper"] is False
    site["auto_apply_v2"]["helper_store_url"] = "https://chromewebstore.google.com/detail/x"
    assert about.live_flags(site)["chromeHelper"] is True
    site["auto_apply"]["on"] = False  # the global Auto Apply off switch closes 2.0 too
    flags = about.live_flags(site)
    assert flags["autoApplyV2"] is False and flags["chromeHelper"] is False and flags["applyKits"] is False


async def test_cached_between_requests(client, db):
    await job(db, "a")
    assert (await client.get("/api/public/about")).json()["openJobs"] == 1
    await job(db, "b")
    assert (await client.get("/api/public/about")).json()["openJobs"] == 1  # the cached copy
    about.reset()
    assert (await client.get("/api/public/about")).json()["openJobs"] == 2


async def test_no_personal_data(client, db):
    await job(db, "a")
    body = (await client.get("/api/public/about")).text
    for word in ("email", "phone", "user", "name"):
        assert f'"{word}"' not in body
