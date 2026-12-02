"""Signed in, the /jobs search ranks the person's own city first, then remote jobs, then the rest. A boost, not a
filter: every job is still found, and a much better match elsewhere stays above a weak one in their city."""

from datetime import timedelta

from app.core.db import USERS
from app.core.time import now
from app.jobs import search as S
from app.jobs import service
from app.jobs.model import JobIn
from tests.conftest import signup


def test_place_boost():
    home = {"pune"}
    assert S.place_boost({"locations": ["Pune"]}, home) == S.HOME_BOOST
    assert S.place_boost({"locations": [], "remote": True, "work_type": "remote"}, home) == S.REMOTE_BOOST
    assert S.place_boost({"locations": ["Chennai"]}, home) == 0
    assert S.place_boost({"locations": ["Pune"]}, set()) == 0  # signed out: nothing changes
    assert S.HOME_BOOST > S.REMOTE_BOOST > 0


async def _add(db, title, company, hours, city=None):
    body = {"title": title, "company": {"name": company}, "locations": [city] if city else [],
            "workType": "onsite" if city else "remote", "jobType": "full_time", "experience": "1_3",
            "skills": ["SQL"], "description": f"{title} at {company}. SQL and Excel reports for the team.",
            "applyMethod": "link", "applyUrl": f"https://jobs.example/{company.replace(' ', '')}",
            "postedAt": (now() - timedelta(hours=hours)).isoformat()}  # fmt: skip
    await service.save(db, JobIn.model_validate(body), "admin")


async def test_own_city_then_remote_then_the_rest(make_client, outbox, db):
    await _add(db, "Data Analyst", "Hyd Corp", 1, "Hyderabad")  # newest
    await _add(db, "Data Analyst", "Remote Co", 5)
    await _add(db, "Data Analyst", "Pune Labs", 9, "Pune")  # oldest
    await _add(db, "Reporting Analyst", "Pune Weak", 2, "Pune")  # a weaker match in their city

    anon = make_client()
    r = (await anon.get("/api/jobs", params={"q": "data analyst"})).json()
    assert [j["company"]["name"] for j in r["items"]][:3] == ["Hyd Corp", "Remote Co", "Pune Labs"]

    c = make_client()
    await signup(c, outbox, email="pune@example.com", name="Asha Rao")
    await db[USERS].update_one({"email_lc": "pune@example.com"}, {"$set": {"cities": "Pune"}})
    r = (await c.get("/api/jobs", params={"q": "data analyst"})).json()
    names = [j["company"]["name"] for j in r["items"]]
    assert names[:3] == ["Pune Labs", "Remote Co", "Hyd Corp"]
    assert names.index("Hyd Corp") < names.index("Pune Weak")  # a boost, not a filter: the better match stays above
    assert r["total"] == 4  # nothing hidden

    # without words, the order picked for them puts their city first too; "Newest" chosen by hand stays newest
    r = (await c.get("/api/jobs")).json()
    assert [j["locations"] for j in r["items"]][:2] == [["Pune"], ["Pune"]]
    r = (await c.get("/api/jobs", params={"sort": "new"})).json()
    assert r["items"][0]["company"]["name"] == "Hyd Corp"
