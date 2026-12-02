"""One card per job on /jobs (PM live test: "customer support" showed "Customer Support Executive / Teleperformance"
nine times in a row, Mohali three times; "staff nurse" repeated Apollo). Identical postings (same company, title,
places and description) are shown once; the same job (title and company) in other places is one card that lists
them; a page holds at most two cards of one company while others have jobs. The dedupe key of a saved job ignores
tracking parameters in its apply link."""

from datetime import timedelta

from app.core.db import JOBS
from app.core.time import now
from app.jobs import search as S
from app.jobs import searchtext as T
from app.jobs import service
from app.jobs.model import JobIn, apply_key, dedupe_key, dedupe_keys, to_doc

DESC = "Answer customer calls for a telecom client. Voice process, rotational shifts. Freshers welcome."


def _row(i, title="Customer Support Executive", company="Teleperformance", city="Mohali", desc=DESC):
    return {"_id": i, "slug": i, "title": title, "company": {"name": company}, "locations": [city],
            "search": {"d": T.text_key(desc)}}  # fmt: skip


def test_identical_postings_once_and_the_same_job_on_one_card():
    rows = [_row("a"), _row("b"), _row("c", desc="Night shift for a US bank."), _row("d", city="Noida"),
            _row("e", title="Helpdesk Executive", company="Apex"), _row("f", city="Pune")]  # fmt: skip
    out = S.collapse(rows)
    assert [j["_id"] for j in out.rows] == ["a", "e"]  # the order of the first of each job is kept
    assert [x["_id"] for x in out.rows[0]["_places"]] == ["c", "d", "f"]  # b is a copy of a: left out
    assert out.postings == 5 and out.copies == 1
    # the fingerprint ignores case, spacing and punctuation; a job with no fingerprint yet is never a copy
    assert T.text_key("Answer customer calls!  ") == T.text_key("answer customer calls")
    legacy = [{**_row("x"), "search": {}}, {**_row("y"), "search": {}}]
    assert S.collapse(legacy, group=False).copies == 0
    # without grouping, only the copies go
    assert [j["_id"] for j in S.collapse(rows, group=False).rows] == ["a", "c", "d", "e", "f"]


def test_the_apply_link_ignores_tracking_but_keeps_the_posting_id():
    assert (
        apply_key("https://Jobs.Example/apply/123/?utm_source=naukri&utm_medium=x#top")
        == "https://jobs.example/apply/123"
    )
    assert apply_key("https://jobs.example/apply?jobId=7&ref=linkedin") == "https://jobs.example/apply?jobid=7"
    assert apply_key("https://jobs.example/apply?jobId=7") != apply_key("https://jobs.example/apply?jobId=8")
    assert apply_key("HR@Example.com") == "hr@example.com"
    a = dedupe_key("Acme", "Driver", ["Pune"], False, "https://x.example/j/1?utm_source=a")
    b = dedupe_key("Acme", "Driver", ["Pune"], False, "https://x.example/j/1?gclid=zz")
    assert a == b


def _body(i, **over):
    t = now()
    return {"title": "Customer Support Executive", "company": {"name": "Teleperformance"}, "locations": ["Mohali"],
            "workType": "onsite", "jobType": "full_time", "experience": "fresher", "skills": ["Communication"],
            "description": DESC, "applyMethod": "link", "applyUrl": f"https://careers.example/job/{i}",
            "postedAt": (t - timedelta(hours=i)).isoformat(), **over}  # fmt: skip


async def test_a_job_saved_under_the_old_key_is_found_again_not_copied(db):
    url = "https://careers.example/job/9?utm_source=naukri"
    job = JobIn.model_validate(_body(9, applyUrl=url))
    new, old = dedupe_keys(job)
    assert new != old and to_doc(job)["dedupe_key"] == new
    outcome, doc = await service.save(db, job, "admin")
    await db[JOBS].update_one({"_id": doc["_id"]}, {"$set": {"dedupe_key": old}})  # as stored before this change
    again = JobIn.model_validate(_body(9, applyUrl=url))  # the same posting sent again
    outcome, doc2 = await service.save(db, again, "admin")
    assert outcome in ("skipped", "updated") and doc2["_id"] == doc["_id"]
    assert await db[JOBS].count_documents({}) == 1
    assert (await db[JOBS].find_one({"_id": doc["_id"]}))["dedupe_key"] == new
    # and from now on any tracking on the link finds it too
    other = JobIn.model_validate(_body(9, applyUrl="https://careers.example/job/9?utm_source=linkedin"))
    assert (await service.save(db, other, "admin"))[1]["_id"] == doc["_id"]


async def test_customer_support_shows_each_job_once_with_its_cities(client, db):
    # Teleperformance: the same job in Mohali (three postings, two of them identical), Noida and Pune
    for i, (city, desc) in enumerate([("Mohali", DESC), ("Mohali", DESC), ("Mohali", "Night shift support for a US "
                                      "bank. Voice process, freshers."), ("Noida", DESC), ("Pune", DESC)]):  # fmt: skip
        await service.save(db, JobIn.model_validate(_body(i, locations=[city], description=desc)), "admin")
    # and other companies' customer support jobs, older
    for i, co in enumerate(["Zenith Care", "Callcare", "Helpline India", "Pinewood"]):
        await service.save(db, JobIn.model_validate(_body(20 + i, company={"name": co})), "admin")
    r = (await client.get("/api/jobs", params={"q": "customer support"})).json()
    cos = [j["company"]["name"] for j in r["items"]]
    assert cos.count("Teleperformance") == 1 and len(cos) == 5
    tp = next(j for j in r["items"] if j["company"]["name"] == "Teleperformance")
    assert sorted(p["city"] for p in tp["places"]) == ["Mohali", "Noida", "Pune"] and tp["placesTotal"] == 3
    assert tp["locations"] == ["Mohali"]  # the card's own posting
    slugs = {p["slug"] for p in tp["places"]}
    assert len(slugs) == 3 and tp["slug"] not in slugs
    # the count is honest: 5 cards, standing for 8 postings (the identical copy is not counted)
    assert r["total"] == 5 and r["postings"] == 8
    for slug in slugs:  # every other city's posting still has its own page
        assert (await client.get(f"/api/jobs/{slug}")).status_code == 200


async def test_staff_nurse_does_not_repeat_apollo(client, db):
    nurse = "Staff nurse for our wards. GNM or B.Sc Nursing with a valid registration. Rotational shifts."
    for i, city in enumerate(["Chennai", "Chennai", "Hyderabad", "Bengaluru", "Pune"]):
        await service.save(db, JobIn.model_validate(_body(i, title="Staff Nurse", company={"name": "Apollo Hospitals"},
                                                          locations=[city], description=nurse)), "admin")  # fmt: skip
    for i, co in enumerate(["Sunrise Hospitals", "Care Hospitals"]):
        await service.save(db, JobIn.model_validate(_body(10 + i, title="Staff Nurse", company={"name": co},
                                                          description=nurse)), "admin")  # fmt: skip
    r = (await client.get("/api/jobs", params={"q": "staff nurse"})).json()
    assert [j["company"]["name"] for j in r["items"]].count("Apollo Hospitals") == 1
    assert r["total"] == 3 and r["postings"] == 6
