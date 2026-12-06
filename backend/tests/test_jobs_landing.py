"""Search landing pages (P5): the 5-job threshold, one URL per city spelling and per set of jobs, intro numbers from
the real jobs, the sitemap of pages that exist, test and duplicate jobs left out."""

import re
from datetime import timedelta

import pytest

from app.core.db import JOBS
from app.core.time import now
from app.jobs import landing as L
from app.jobs import searchtext, service
from app.jobs.model import JobIn
from tests.test_jobs_admin import JOB


@pytest.fixture(autouse=True)
def fresh_index():
    L.reset()
    yield
    L.reset()


async def add(db, n: int, **over):
    over.setdefault("company", {"name": f"Company {n}"})
    job = JobIn.model_validate(
        {**JOB, "applyUrl": f"https://acme.example/careers/{n}-{abs(hash(over.get('title', 'x')))}", **over}
    )
    outcome, doc = await service.save(db, job, "admin")
    assert outcome == "created", outcome
    return doc


async def analysts(db, count: int, city: str = "Bengaluru", start: int = 0, **over):
    return [await add(db, start + i, title="Data Analyst", locations=[city], **over) for i in range(count)]


async def page(client, slug):
    return await client.get("/api/public/landing", params={"slug": slug})


# --- pure rules ----------------------------------------------------------------------------------------------------


def test_slugs_and_city_aliases():
    assert L.parse("in/hyderabad").path == "/jobs/in/hyderabad"
    assert L.parse("in/bangalore").path == "/jobs/in/bengaluru"  # one spelling
    assert L.parse("data-analyst-in-bangalore").path == "/jobs/data-analyst-in-bengaluru"
    assert L.parse("fresher-in-gurgaon").path == "/jobs/fresher-in-gurugram"
    assert L.parse("Customer-Support").path == "/jobs/customer-support"
    assert L.parse("in/new-delhi").path == "/jobs/in/delhi"
    for bad in ("fresher", "in/atlantis", "nonsense-in-hyderabad", "data-analyst-in-mars", "", "in/remote"):
        assert L.parse(bad) is None, bad


def test_landing_slugs_never_look_like_job_slugs():
    job_slug = re.compile(r"-[0-9a-f]{6}$")
    names, alias = L.cities()
    keys = [L.Key("role", role=r) for r in L.roles()] + [L.Key("city", city=c) for c in names]
    keys += [L.Key("role_city", role=r, city=c) for r in L.roles() for c in names]
    keys += [L.Key("level_city", level=lv, city=c) for lv in L.LEVELS for c in names]
    paths = [k.path for k in keys]
    assert len(paths) == len(set(paths))  # no two pages share a URL
    assert not [p for p in paths if job_slug.search(p)]
    assert not set(alias) & set(names)  # an alias is never also a city's own slug


def _job(i, title="Data Analyst", locations=("Bengaluru",), company=None, **kw):
    return {"_id": f"j{i}", "slug": f"x-{i}-abcdef", "title": title, "company": {"name": company or f"C{i}"},
            "locations": list(locations), "experience": "fresher", "job_type": "full_time",
            "posted_at": now() - timedelta(hours=i), **kw}  # fmt: skip


def test_threshold_four_is_no_page_five_is_a_page():
    assert L.build([_job(i) for i in range(4)]).pages == {}
    idx = L.build([_job(i) for i in range(5)])
    assert [k.path for k in idx.pages] == ["/jobs/in/bengaluru"]  # the role page has the same jobs: one URL


def test_same_jobs_one_url_broadest_kept():
    rows = [_job(i) for i in range(5)] + [_job(10 + i, title="Accountant") for i in range(5)]
    paths = sorted(k.path for k in L.build(rows).pages)
    # Bengaluru (10 jobs) differs from each role (5): city, both roles; role-in-city and fresher-in-city repeat sets
    assert paths == ["/jobs/accountant", "/jobs/data-analyst", "/jobs/in/bengaluru"]
    sets = [frozenset(ids) for ids in L.build(rows).pages.values()]
    assert len(sets) == len(set(sets))


def test_duplicates_and_test_jobs_do_not_count():
    rows = [_job(i) for i in range(4)]
    rows += [_job(9, company="C0")]  # the same posting again (company, title, city)
    rows += [_job(20, title="[TEST] Data Analyst"), _job(21, company="Test"), _job(22, demo=True)]
    rows += [_job(23, created_by="person@test.nm7.invalid"), _job(24, title="Data Analyst - do not apply")]
    assert L.build(rows).pages == {}
    # a real "Software Tester" or "Test Engineer" job is not a test job
    assert not L.is_test({"title": "Test Engineer", "company": {"name": "Test Yantra"}})


def test_role_is_from_the_title_not_the_description():
    rows = [_job(i, title="Warehouse Associate", locations=("Pune",)) for i in range(5)]
    rows += [_job(10 + i, title="Accountant", locations=("Pune",), description="Our warehouse team") for i in range(3)]
    idx = L.build(rows)
    assert len(idx.pages[L.Key("role", role="warehouse")]) == 5


@pytest.mark.skipif(not hasattr(searchtext, "pick_senses"), reason="word senses come with searchsense (#340)")
def test_data_warehouse_is_not_a_logistics_job():
    rows = [_job(i, title="Warehouse Associate", locations=("Pune",)) for i in range(5)]
    rows += [_job(10 + i, title="Data Warehouse Engineer", locations=("Pune",)) for i in range(5)]
    assert len(L.build(rows).pages[L.Key("role", role="warehouse")]) == 5


def test_salary_only_where_stated():
    js = [
        {"salary": {"min": 240000, "max": 360000, "period": "yearly"}},
        {"salary": {"min": 25000, "max": 40000, "period": "monthly"}},
        {"salary": None},
    ]
    assert L.salary_range(js) == {"min": 20000, "max": 40000, "jobs": 2, "period": "monthly"}
    assert L.salary_range(js[:1] + [{"salary": None}] * 5) is None  # one job is not a range


# --- the API -------------------------------------------------------------------------------------------------------


async def test_api_threshold_4_vs_5(client, db):
    await analysts(db, 4)
    assert (await page(client, "in/bengaluru")).status_code == 404
    assert (await client.get("/api/public/landing/sitemap.xml")).status_code == 404  # never an empty sitemap
    await add(db, 99, title="Data Analyst", locations=["Bangalore"])  # the old spelling is the same city
    L.reset()
    r = await page(client, "in/bengaluru")
    assert r.status_code == 200, r.text
    assert r.json()["count"] == 5 and len(r.json()["jobs"]) == 5


async def test_api_alias_redirects_and_unknown_404(client, db):
    await analysts(db, 6)
    r = await page(client, "in/bangalore")
    assert r.status_code == 200 and r.json() == {"redirect": "/jobs/in/bengaluru"}
    assert (await page(client, "IN/Bengaluru")).json() == {"redirect": "/jobs/in/bengaluru"}
    assert (await page(client, "in/atlantis")).status_code == 404
    assert (await page(client, "data-analyst-xyz-abcdef")).status_code == 404


async def test_api_page_numbers_are_real(client, db):
    # different titles: the same title by the same company in the same city would be one posting
    for i, title in enumerate(["Data Analyst", "Junior Data Analyst", "Senior Data Analyst"]):
        await add(db, i, title=title, locations=["Bengaluru"], company={"name": "Acme Analytics"},
                  salary={"min": 300000, "max": 480000, "period": "yearly"})  # fmt: skip
    for i, title in enumerate(["Data Analyst", "Business Analyst"]):
        await add(db, 10 + i, title=title, locations=["Bengaluru"], company={"name": "Bluepeak"}, salary=None,
                  experience="1_3")  # fmt: skip
    await add(db, 20, title="Accountant", locations=["Bengaluru"], company={"name": "Ledger Co"})
    closed = await add(db, 21, title="Data Analyst", locations=["Bengaluru"], company={"name": "Gone"})
    await db[JOBS].update_one({"_id": closed["_id"]}, {"$set": {"status": "closed"}})
    r = await page(client, "data-analyst")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["title"] == "Data analyst jobs" and d["count"] == 5 and d["companyCount"] == 2
    assert d["companies"] == [{"name": "Acme Analytics", "count": 3}, {"name": "Bluepeak", "count": 2}]
    assert d["salary"] == {"min": 25000, "max": 40000, "jobs": 3, "period": "monthly"}
    assert {e["band"]: e["count"] for e in d["experience"]} == {"fresher": 3, "1_3": 2}
    assert d["updatedAt"] and all("Analyst" in j["title"] for j in d["jobs"])
    assert (
        d["breadcrumbs"][0] == {"name": "Jobs", "path": "/jobs"}
        and d["breadcrumbs"][-1]["path"] == "/jobs/data-analyst"
    )
    assert d["searchUrl"] == "/jobs?q=Data+analyst"
    assert "description" not in d["jobs"][0]
    city = (await page(client, "in/bengaluru")).json()
    assert city["count"] == 6  # the accountant too; never the closed job
    # "data analyst jobs in Bengaluru" has the same 5 jobs as "data analyst jobs": linked by its one URL
    assert {"path": "/jobs/data-analyst", "title": "Data analyst jobs", "count": 5} in city["related"]
    assert not [x for x in city["related"] if x["path"] == "/jobs/data-analyst-in-bengaluru"]


async def test_api_pages_and_sitemap(client, db):
    await analysts(db, 5, city="Hyderabad")
    await analysts(db, 5, city="Pune", start=10, experience="1_3")
    r = await client.get("/api/public/landing/pages")
    d = r.json()
    paths = [p["path"] for p in d["pages"]]
    assert d["threshold"] == 5 and d["count"] == len(paths) == len(set(paths))
    assert "/jobs/in/hyderabad" in paths and "/jobs/in/pune" in paths and "/jobs/data-analyst" in paths
    assert "/jobs/fresher-in-hyderabad" not in paths  # the same 5 jobs as /jobs/in/hyderabad
    assert "/jobs/fresher-in-pune" not in paths  # nobody there is a fresher
    sm = await client.get("/api/public/landing/sitemap.xml")
    assert sm.status_code == 200 and sm.headers["content-type"].startswith("application/xml")
    locs = re.findall(r"<loc>([^<]+)</loc>", sm.text)
    others = [p for p in paths if not p.startswith("/jobs/in/")]
    assert sorted(re.sub(r"^https?://[^/]+", "", x) for x in locs) == sorted(others)
    assert sm.text.count("<lastmod>") == len(others)
    # the city pages: their own sitemap, one URL per city page that exists, each with its lastmod
    cs = await client.get("/api/public/landing/sitemap-cities.xml")
    assert cs.status_code == 200 and cs.headers["content-type"].startswith("application/xml")
    city_locs = sorted(re.sub(r"^https?://[^/]+", "", x) for x in re.findall(r"<loc>([^<]+)</loc>", cs.text))
    assert city_locs == ["/jobs/in/hyderabad", "/jobs/in/pune"]
    assert cs.text.count("<lastmod>") == 2


async def test_api_city_sitemap_404_while_no_city_page(client, db):
    await analysts(db, 4, city="Hyderabad")  # below the threshold: no page, so not listed
    assert (await client.get("/api/public/landing/sitemap-cities.xml")).status_code == 404
