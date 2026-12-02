"""30 Nov (PM, live): "Your first pick" chose a job titled "Vilnius, Lithuania" (Western Union, Remote). A title that is
only a place, or a job abroad, is never picked or scored by Auto Apply; the collector holds new ones for review; Admin
can move the live ones to review; the pick prefers the person's cities and remote jobs in India."""

import pytest

from app.autoapply import engine, firstpick
from app.core.db import JOBS
from app.jobs.placecheck import abroad, bad_job, title_is_place
from app.site import get_site
from tests.test_apply_kit import seeker
from tests.test_auto_apply_a6 import DESC, ok, site_job
from tests.test_jobs_public import add
from tests.test_jobs_quality import _job

FP = "/api/first-pick"


@pytest.mark.parametrize("title", ["Vilnius, Lithuania", "Hyderabad", "Remote, India", "Bengaluru, Karnataka", "--",
                                   "Pune / Mumbai", "London", "Chennai (Remote)", ""])  # fmt: skip
def test_titles_that_are_only_a_place(title):
    assert title_is_place(title)


@pytest.mark.parametrize("title", ["Data Analyst", "Accountant, London", "Area Service Engineer Hyderabad", "Nurse",
                                   "Teller - Vilnius", "Relationship Manager", "Telecaller", "Graduate Trainee",
                                   "Specialist Senior Specialist Kyc Legal Compliance 7446", "Barista",
                                   "SDE II"])  # fmt: skip
def test_real_job_titles_are_kept(title):
    assert not title_is_place(title)


def test_jobs_abroad():
    assert abroad({"title": "Vilnius, Lithuania", "locations": [], "collector": {"location": "Remote"}})
    assert abroad({"title": "Software Engineer", "locations": [], "collector": {"location": "Remote, United States"}})
    assert not abroad({"title": "Data Analyst", "locations": ["Hyderabad"], "collector": {"location": "Hyderabad"}})
    india = {"title": "Support Engineer", "locations": ["India"], "collector": {"location": "Remote (India)"}}
    assert not abroad(india)
    assert bad_job({"title": "Vilnius, Lithuania", "locations": []}) == "bad_title"
    assert bad_job({"title": "Teller", "locations": ["Vilnius, Lithuania"]}) == "outside_india"
    assert bad_job({"title": "Teller", "locations": ["Pune"]}) is None


async def test_auto_apply_never_scores_such_a_job(db):
    site = await get_site(db)
    j = {"status": "active", "title": "Vilnius, Lithuania", "locations": [], "company": {"name": "Western Union"}}
    assert engine.skip_reason(j, {}, {}, site) == "bad_title"
    assert engine.skip_reason({**j, "title": "Teller - Vilnius, Lithuania"}, {}, {}, site) == "outside_india"
    assert engine.skip_reason({**j, "title": "Teller", "locations": ["Pune"]}, {}, {}, site) is None


async def test_first_pick_skips_a_place_title(client, outbox, db):
    await seeker(client, outbox, db)
    await add(db, title="Vilnius, Lithuania", company={"name": "Western Union", "website": "westernunion.com"},
              applyMethod="link", applyUrl="https://westernunion.com/careers/v-1", locations=[], workType="remote",
              skills=["SQL", "Power BI"], description=DESC)  # fmt: skip
    assert ok(await client.post(FP))["pick"] is None  # the only open job: no pick rather than a bad one
    j = await site_job(db)
    assert ok(await client.post(FP))["pick"]["job"]["id"] == j["_id"]


def test_the_pick_prefers_their_cities_and_remote():
    a = {"cities": ["Hyderabad"]}
    assert firstpick._near({"locations": ["Hyderabad"]}, a) and firstpick._near({"remote": True, "locations": []}, a)
    assert not firstpick._near({"locations": ["Mumbai"]}, a)
    assert firstpick._near({"locations": ["Mumbai"]}, {"cities": []})  # no city named: every job is near


async def test_admin_moves_live_place_titles_to_review(admin_client, client, db):
    await db[JOBS].insert_many([_job(41, title="Vilnius, Lithuania"), _job(42, title="Data Analyst"),
                                _job(43, title="Hyderabad", status="review")])  # fmt: skip
    owner = await admin_client("owner")
    assert (await client.post("/api/admin/jobs/review/place-titles", json={})).status_code in (401, 403)
    r = (await owner.post("/api/admin/jobs/review/place-titles", json={})).json()
    assert r["found"] == 1 and r["moved"] == 0 and r["examples"][0]["title"] == "Vilnius, Lithuania"
    assert (await db[JOBS].find_one({"_id": "q0041"}))["status"] == "active"  # counting writes nothing
    r = (await owner.post("/api/admin/jobs/review/place-titles", json={"apply": True})).json()
    assert r["moved"] == 1
    j = await db[JOBS].find_one({"_id": "q0041"})
    assert j["status"] == "review" and j["review"]["reasons"] == ["title_is_place"]
    assert (await db[JOBS].find_one({"_id": "q0042"}))["status"] == "active"
    assert await db["audit_log"].count_documents({"action": "job.review_place_titles"}) == 1
