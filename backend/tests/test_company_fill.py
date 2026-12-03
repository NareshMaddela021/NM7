# ruff: noqa: E501, F401, F811
"""Company logos + About the company, step 5: the hourly fill (missing logos and About texts, most jobs first, once
an hour, never real websites from tests), and "Request removal" covering the company's logo and About text (they
stay off; a request for both is done when both are)."""

import httpx
import pytest

from app.core import claude
from app.core.config import get_settings
from app.core.db import JOB_COMPANIES, JOB_COMPANY_LOGOS, JOB_REMOVALS, JOBS
from app.jobs import companies as co
from app.jobs import company_about as ca
from app.jobs import company_logos as cl
from tests.test_company_about import GOOD
from tests.test_company_about import site as about_site
from tests.test_company_logos import site as logo_site
from tests.test_jobs_collector import JOB, ai, key, post


def both(req: httpx.Request) -> httpx.Response:
    r = logo_site(req)
    return r if r.status_code != 404 else about_site(req)


async def company(db, key, jobs, website="https://acme.com"):
    await db[JOB_COMPANIES].insert_one({"_id": key, "name": "Acme Industries", "merged_into": None, "jobs": jobs,
                                        "website": website, "website_from": "apply"})  # fmt: skip


async def test_hourly_fill(db, monkeypatch):
    assert await ca.fill_if_due(db) == {}  # tests never reach real websites
    monkeypatch.setattr(cl, "TRANSPORT", httpx.MockTransport(both))
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")

    async def fake(feature, content, schema, check, **kw):
        return check(GOOD)

    monkeypatch.setattr(claude, "ask_models", fake)
    monkeypatch.setattr(ca, "FILL_EACH_HOUR", 1)
    await company(db, "big", 90)
    await company(db, "small", 2)
    assert await ca.fill_if_due(db) == {"logos": 1, "about": 1}
    big = await db[JOB_COMPANIES].find_one({"_id": "big"})
    assert big["logo"]["from"] == "site" and big["about"] == GOOD["about"]  # most jobs first
    assert await ca.fill_if_due(db) == {}  # once an hour
    assert not (await db[JOB_COMPANIES].find_one({"_id": "small"})).get("logo")


async def test_removal_request_covers_logo_and_about(client, db, key, ai, admin_client):
    await post(client, key, [JOB])
    j = await db[JOBS].find_one({})
    await co.sync(db)
    await db[JOB_COMPANIES].update_one(
        {"_id": j["company_key"]},
        {"$set": {"logo": {"v": 1, "from": "site"}, "about": "Acme makes pipes.", "facts": {"hq": "Pune"}}},
    )
    await db[JOB_COMPANY_LOGOS].insert_one({"_id": j["company_key"], "data": b"x"})
    link = f"https://nm7.si/jobs/{j['slug']}"
    r = await client.post(
        "/api/public/job-removal",
        json={"company": "Acme Industries", "jobLink": link, "email": "hr@acme-industries.com", "what": "both"},
    )
    assert r.status_code == 201
    a = await admin_client("owner")
    req = (await a.get("/api/admin/jobs/removals")).json()[0]
    assert req["what"] == "both" and not req["jobClosed"] and not req["companyInfoRemoved"]
    done = await a.post(f"/api/admin/jobs/removals/{req['id']}/remove-company-info")
    assert done.status_code == 200 and done.json()["status"] == "open"  # the job is still to close
    c = await db[JOB_COMPANIES].find_one({"_id": j["company_key"]})
    assert c["logo_off"] and c["about_off"] and c["about"] == "" and c["logo"] is None
    assert await db[JOB_COMPANY_LOGOS].count_documents({}) == 0
    assert (await client.get(f"/api/companies/{j['company_key']}")).json()["about"] == ""
    closed = await a.post(f"/api/admin/jobs/removals/{req['id']}/close-job")
    assert closed.json()["status"] == "done"
    # the fill never brings them back
    assert await cl.fetch_missing(db) == {"fetched": 0, "failed": 0}
    assert await ca.write_missing(db) == {"written": 0, "failed": 0}
    # an older request without "what" means the job, as before
    r2 = await client.post(
        "/api/public/job-removal", json={"company": "Acme", "jobLink": link, "email": "hr@acme-industries.com"}
    )
    assert r2.status_code == 201 and (await db[JOB_REMOVALS].find_one({"status": "open"}))["what"] == "job"
    bad = await client.post(
        "/api/public/job-removal",
        json={"company": "Acme", "jobLink": link, "email": "hr@acme-industries.com", "what": "everything"},
    )
    assert bad.status_code == 422
