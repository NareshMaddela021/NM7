"""G3: the monthly Fresher Hiring Report. Aggregation on fixture jobs (exclusions, dedupe, small groups, salary only
when stated, month over month), the CSV matching the tables, the frozen snapshot, Admin-only publish, the scheduled
draft, retention and the public pages' data."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.db import AUDIT_LOG, JOBS, PUBLIC_REPORTS, SETTINGS
from app.core.testusers import uid_of
from app.reports import api, hiring
from tests.conftest import signup

NOV = datetime(2026, 11, 10, 6, 0, tzinfo=UTC)
OCT = datetime(2026, 10, 10, 6, 0, tzinfo=UTC)
_n = iter(range(1, 1_000_000))


def job(title="Data Analyst", company="Northwind", city="Hyderabad", exp="fresher", at=NOV, **kw):
    i = next(_n)
    d = {
        "_id": f"j{i}",
        "slug": f"j-{i}",
        "dedupe_key": f"k{i}",  # the board's own key is unique per stored job (the report's dedupe is its own)
        "title": title,
        "company": {"name": company},
        "locations": [city] if city else [],
        "remote": not city,
        "work_type": "onsite" if city else "remote",
        "job_type": "full_time",
        "experience": exp,
        "salary": None,
        "status": "active",
        "closed_reason": "",
        "demo": False,
        "created_by": None,
        "apply": {"method": "link", "url": f"https://careers.{company.lower().replace(' ', '')}.in/{i}", "email": ""},
        "posted_at": at,
        "created_at": at,
        "source": "collector",
    }
    d.update(kw)
    return d


def many(n, title, city, prefix="Co", **kw):
    """n different jobs (n companies) with the same title and city."""
    return [job(title, company=f"{prefix} {k}", city=city, **kw) for k in range(n)]


def rows(report, table_id):
    return next(t for t in report["tables"] if t["id"] == table_id)["rows"]


def row(report, table_id, name):
    return next((r for r in rows(report, table_id) if r[0] == name), None)


# --- the rules ------------------------------------------------------------------------------------------------------


def test_fresher_rule():
    assert hiring.is_fresher(job(exp="fresher"))
    assert hiring.is_fresher(job(exp="internship"))
    assert hiring.is_fresher(job(exp="0_1"))
    assert hiring.is_fresher(job(exp="1_3"))  # asks from 1 year: open to 0-2 years
    assert hiring.is_fresher(job(exp="not_stated", experience_min=2, experience_max=4))
    assert not hiring.is_fresher(job(exp="3_5"))
    assert not hiring.is_fresher(job(exp="not_stated", experience_min=3))
    assert not hiring.is_fresher(job(exp="not_stated"))  # says nothing about experience: not counted
    assert hiring.is_fresher(job("Graduate Trainee", exp="not_stated"))  # a trainee title is an internship-type job
    assert not hiring.is_fresher(job("Senior Data Analyst", exp="fresher"))
    assert not hiring.is_fresher(job("Engineering Manager", exp="1_3"))
    assert hiring.band_of(job(exp="internship")) == "internship"
    assert hiring.band_of(job(exp="fresher")) == "fresher"
    assert hiring.band_of(job(exp="0_1")) == "0_1"
    assert hiring.band_of(job(exp="not_stated", experience_min=0, experience_max=2)) == "0_2"
    assert hiring.band_of(job(exp="1_3")) == "1_2"
    assert hiring.band_of(job(exp="not_stated", experience_min=2, experience_max=3)) == "2_3"


def test_exclusions():
    assert hiring.is_test(job(demo=True))
    assert hiring.is_test(job(company="Acme Analytics (demo)"))
    assert hiring.is_test(job(company="Test Company"))
    assert hiring.is_test(job(company="test"))
    assert hiring.is_test(job(created_by=uid_of(7)))
    assert hiring.is_test(job(apply={"method": "link", "url": "https://example.com/apply", "email": ""}))
    assert hiring.is_test(job(apply={"method": "email", "url": "", "email": "hr@co.test.nm7.invalid"}))
    assert hiring.is_test(job("Test job"))
    assert hiring.is_test(job("Dummy posting - do not apply"))
    # real jobs that only look like tests
    assert not hiring.is_test(job("Test Engineer"))
    assert not hiring.is_test(job("QA Tester", company="Test Yantra Software Solutions"))
    assert not hiring.is_test(job("Software Tester"))
    assert hiring.is_removed(job(status="review"))
    assert hiring.is_removed(job(status="closed", closed_reason="not approved: spam"))
    assert hiring.is_removed(job(status="closed", closed_reason="closed after reports: fake"))
    assert not hiring.is_removed(job(status="closed", closed_reason="the closing date has passed"))


# --- the aggregation ------------------------------------------------------------------------------------------------


def nov_jobs():
    js = many(8, "Data Analyst", "Hyderabad")
    js += many(6, "Java Developer", "Bengaluru", exp="1_3", prefix="Jv")
    js += many(4, "Content Writer", "Pune", prefix="Cw")  # 4 < MIN_ROW: Pune and Content writer are not shown
    # 12 with a stated salary (internships, monthly), so a range shows for the Internship band
    pay = [{"min": 10_000 + k * 1000, "max": 15_000 + k * 1000, "period": "monthly"} for k in range(12)]
    js += [job("Marketing Intern", company=f"In {k}", city="Chennai", exp="internship", job_type="internship",
               salary=pay[k]) for k in range(12)]  # fmt: skip
    # left out
    js.append(
        job(
            "Data Analyst",
            company="Co 0",
            city="Hyderabad",
            apply={"method": "link", "url": "https://jobs.lever.co/co0/1", "email": ""},
        )
    )  # a copy of "Co 0"
    js.append(job("Data Analyst", company="Acme (demo)", demo=True))
    js.append(job("Test job", company="QA"))
    js.append(job("Data Analyst", company="Spammy", status="closed", closed_reason="not approved: spam"))
    js.append(job("Senior Data Analyst", company="Big Co"))  # kept, but not a fresher job
    js.append(job("Data Analyst", company="Old Co", exp="5_8"))  # kept, not a fresher job
    return js


def test_build_counts_exclusions_dedupe_and_small_groups():
    r = hiring.build("2026-11", nov_jobs(), None)
    t = r["totals"]
    assert t["fresher"] == 8 + 6 + 4 + 12
    assert t["duplicate"] == 1 and t["test"] == 2 and t["removed"] == 1
    assert t["kept"] == t["fresher"] + 2
    assert row(r, "cities", "Hyderabad")[1] == 8
    assert row(r, "cities", "Chennai")[1] == 12
    assert row(r, "cities", "Pune") is None  # 4 jobs: under MIN_ROW
    assert row(r, "titles", "Content Writer") is None
    assert row(r, "roles", "Content writer") is None
    assert rows(r, "cities")[0][0] == "Chennai"  # the biggest first
    assert row(r, "experience", "Internship")[1] == 12
    assert row(r, "experience", "1–2 years")[1] == 6
    assert r["rules"]["minRow"] == hiring.MIN_ROW
    assert len(r["summary"]) in (2, 3)
    assert r["summary"][0].startswith("Nm7 listed 30 fresher jobs")
    assert "Chennai had the most: 12 jobs (40% of fresher jobs)" in r["summary"][1]


def test_salary_only_when_stated():
    r = hiring.build("2026-11", nov_jobs(), None)
    intern = row(r, "salary", "Internship")
    assert intern[1:4] == [12, 12, 100.0]
    assert intern[4] and intern[5] and intern[6]  # 12 >= MIN_SALARY: a range
    assert intern[4] <= intern[5] <= intern[6]
    assert 10_000 <= intern[4] and intern[6] <= 27_000  # inside what the jobs said
    fresh = row(r, "salary", "Fresher (0 years)")
    assert fresh[2] == 0 and fresh[4:] == [None, None, None]  # nobody stated one: nothing shown, nothing guessed
    total = row(r, "salary", "All fresher jobs")
    assert total[1] == 30 and total[2] == 12 and total[3] == 40.0
    assert r["totals"]["salaryStated"] == 12
    assert "12 of 30 fresher jobs (40%) stated a salary" in r["summary"][2]
    # fewer than MIN_SALARY with a salary: the count, no range
    few = many(9, "Data Analyst", "Hyderabad", salary={"min": 300_000, "max": 400_000, "period": "yearly"})
    few += many(30, "Data Analyst", "Pune", prefix="X")
    r = hiring.build("2026-11", few, None)
    assert row(r, "salary", "All fresher jobs")[2:] == [9, 23.1, None, None, None]
    assert "Only 9 of 39 fresher jobs stated a salary" in r["summary"][2]


def test_month_over_month():
    oct_c = hiring.count(many(20, "Data Analyst", "Hyderabad", at=OCT) + many(5, "Java Developer", "Pune", at=OCT))
    prev = {k: oct_c[k] for k in ("fresher", "kept", "city", "family", "title", "band")}
    r = hiring.build("2026-11", many(30, "Data Analyst", "Hyderabad") + many(3, "Java Developer", "Pune"), prev, "x")
    assert r["prevSource"] == "x"
    assert row(r, "cities", "Hyderabad")[3:] == [20, 50.0]
    assert row(r, "overview", "Fresher jobs last month")[1] == 25
    assert row(r, "overview", "Change from last month (%)")[1] == 32.0
    assert "up 32% from 25 in October 2026" in r["summary"][0]
    # a row that had too few last month gets no percentage
    r = hiring.build("2026-11", many(6, "Data Analyst", "Goa"), {**prev, "city": {"Goa": 2}}, "x")
    assert row(r, "cities", "Goa")[3:] == [2, None]


def test_csv_matches_the_tables():
    r = hiring.build("2026-11", nov_jobs(), None)
    back = hiring.read_csv(hiring.csv_text(r))
    assert [t["title"] for t in back] == [t["title"] for t in r["tables"]]
    for got, want in zip(back, r["tables"], strict=True):
        assert got["columns"] == want["columns"]
        assert got["rows"] == [[hiring._cell(v) for v in rw] for rw in want["rows"]]


def test_csv_never_writes_a_formula():
    assert hiring._safe("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert hiring._safe("-12.5") == "-12.5"
    assert hiring._safe("Hyderabad") == "Hyderabad"


# --- the stored snapshot ----------------------------------------------------------------------------------------------


async def seed(db, js):
    await db[JOBS].insert_many(js)


async def test_draft_preview_publish_and_public_pages(db, client, outbox, admin_client):
    await seed(db, nov_jobs() + many(20, "Data Analyst", "Hyderabad", at=OCT))
    owner = await admin_client()
    assert (await client.get("/api/public/reports/fresher-hiring/2026-11")).status_code == 404
    r = await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "draft" and d["totals"]["fresher"] == 30 and d["prevSource"] == "worked out"
    assert hiring.read_csv(d["csv"])[1]["rows"][0][0] == "Chennai"
    # a draft is never public
    assert (await client.get("/api/public/reports/fresher-hiring/2026-11")).status_code == 404
    assert (await client.get("/api/public/reports/fresher-hiring/2026-11.csv")).status_code == 404
    assert (await client.get("/api/public/reports")).json()["items"] == []
    assert "fresher-hiring" not in (await client.get("/api/public/reports/sitemap.xml")).text
    r = await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")
    assert r.status_code == 200 and r.json()["status"] == "published"
    r = await client.get("/api/public/reports/fresher-hiring/2026-11")
    assert r.status_code == 200
    p = r.json()
    assert p["title"] == "Nm7 Fresher Hiring Report: November 2026" and p["author"] == "Nm7 Research"
    assert p["period"] == {"start": "2026-11-01", "end": "2026-11-30"}
    assert p["csvUrl"].endswith("/reports/fresher-hiring/2026-11.csv") and p["prev"] is None and p["next"] is None
    assert "compare" not in p and "csv" not in p
    r = await client.get("/api/public/reports/fresher-hiring/2026-11.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert 'filename="nm7-fresher-hiring-2026-11.csv"' in r.headers["content-disposition"]
    back = hiring.read_csv(r.text)
    assert [t["title"] for t in back] == [t["title"] for t in p["tables"]]
    for got, want in zip(back, p["tables"], strict=True):
        assert got["rows"] == [[hiring._cell(v) for v in rw] for rw in want["rows"]]
    idx = (await client.get("/api/public/reports")).json()["items"]
    assert [i["month"] for i in idx] == ["2026-11"] and idx[0]["path"] == "/reports/fresher-hiring/2026-11"
    sm = (await client.get("/api/public/reports/sitemap.xml")).text
    assert "/reports</loc>" in sm and "/reports/fresher-hiring/2026-11</loc>" in sm
    acts = [a["action"] async for a in db[AUDIT_LOG].find({"action": {"$regex": "^public_report"}}).sort("_id", 1)]
    assert acts == ["public_report_generate", "public_report_publish"]


async def test_published_snapshot_is_frozen(db, admin_client):
    await seed(db, nov_jobs())
    owner = await admin_client()
    await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")
    assert (await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")).status_code == 200
    before = await db[PUBLIC_REPORTS].find_one({"_id": "fresher-hiring:2026-11"})
    await seed(db, many(40, "Data Analyst", "Mumbai", prefix="Late"))  # jobs that arrive later change nothing
    r = await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")
    assert r.status_code == 409 and r.json()["error"]["code"] == "frozen"
    with pytest.raises(Exception, match="frozen"):
        await api.make(db, "2026-11")
    await db[SETTINGS].delete_many({"_id": api.MARK})
    assert await api.monthly_if_due(db, datetime(2026, 12, 2, 6, 0, tzinfo=UTC)) == 0
    assert (await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")).status_code == 409
    # taken down and put back: the numbers never change
    assert (await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/withdraw")).status_code == 200
    assert (await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")).status_code == 409
    assert (await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")).status_code == 200
    after = await db[PUBLIC_REPORTS].find_one({"_id": "fresher-hiring:2026-11"})
    assert after["data"] == before["data"] and after["published_at"] == before["published_at"]


async def test_withdrawn_report_leaves_the_site(db, client, admin_client):
    await seed(db, nov_jobs())
    owner = await admin_client()
    await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")
    await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")
    await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/withdraw")
    assert (await client.get("/api/public/reports/fresher-hiring/2026-11")).status_code == 404
    assert (await client.get("/api/public/reports")).json()["items"] == []


async def test_only_admins_with_jobs_access_publish(db, client, outbox, admin_client):
    await seed(db, nov_jobs())
    owner = await admin_client()
    await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")
    finance = await admin_client("finance")
    await signup(client, outbox)
    for c, code in ((client, 403), (finance, 403)):
        assert (await c.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")).status_code == code
        assert (await c.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")).status_code == code
        assert (await c.get("/api/admin/public-reports/fresher-hiring/2026-11")).status_code == code
        assert (await c.get("/api/admin/public-reports")).status_code == code
    doc = await db[PUBLIC_REPORTS].find_one({"_id": "fresher-hiring:2026-11"})
    assert doc["status"] == "draft"
    ops = await admin_client("ops")
    assert (await ops.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")).status_code == 200


async def test_too_few_jobs_cannot_be_published(db, admin_client):
    await seed(db, many(10, "Data Analyst", "Hyderabad"))
    owner = await admin_client()
    r = await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/generate")
    assert r.json()["totals"]["fresher"] == 10
    lst = (await owner.get("/api/admin/public-reports")).json()
    assert lst["items"][0]["canPublish"] is False and lst["minPublish"] == hiring.MIN_PUBLISH
    r = await owner.post("/api/admin/public-reports/fresher-hiring/2026-11/publish")
    assert r.status_code == 409 and r.json()["error"]["code"] == "too_few"


async def test_month_must_be_over_and_valid(admin_client):
    owner = await admin_client()
    nxt = (datetime.now(UTC) + timedelta(days=40)).strftime("%Y-%m")
    r = await owner.post(f"/api/admin/public-reports/fresher-hiring/{nxt}/generate")
    assert r.status_code == 409 and r.json()["error"]["code"] == "month_not_over"
    assert (await owner.post("/api/admin/public-reports/fresher-hiring/2026-13/generate")).status_code == 404
    assert (await owner.get("/api/admin/public-reports/fresher-hiring/nope")).status_code == 404


async def test_prev_next_links_and_frozen_month_over_month(db, client, admin_client):
    await seed(db, many(30, "Data Analyst", "Hyderabad", at=OCT) + many(36, "Data Analyst", "Hyderabad", prefix="N"))
    owner = await admin_client()
    for m in ("2026-10", "2026-11"):
        await owner.post(f"/api/admin/public-reports/fresher-hiring/{m}/generate")
        await owner.post(f"/api/admin/public-reports/fresher-hiring/{m}/publish")
    nov = (await client.get("/api/public/reports/fresher-hiring/2026-11")).json()
    oct_ = (await client.get("/api/public/reports/fresher-hiring/2026-10")).json()
    assert nov["prev"] == "2026-10" and nov["next"] is None and oct_["next"] == "2026-11" and oct_["prev"] is None
    assert nov["prevSource"] == "snapshot"
    assert row(nov, "overview", "Change from last month (%)")[1] == 20.0


async def test_monthly_draft_from_the_scheduler(db):
    await seed(db, nov_jobs())
    early = datetime(2026, 12, 1, 0, 30, tzinfo=UTC)  # 06:00 IST on the 1st: not yet
    assert await api.monthly_if_due(db, early) == 0
    at = datetime(2026, 12, 1, 2, 0, tzinfo=UTC)  # 07:30 IST
    assert await api.monthly_if_due(db, at) == 1
    doc = await db[PUBLIC_REPORTS].find_one({"_id": "fresher-hiring:2026-11"})
    assert doc["status"] == "draft" and doc["generated_by"] is None  # a draft: never published by itself
    assert await api.monthly_if_due(db, at + timedelta(hours=1)) == 0  # once a month
    assert await api.monthly_if_due(db, datetime(2026, 12, 9, tzinfo=UTC)) == 0


async def test_retention(db):
    t = datetime(2026, 12, 2, tzinfo=UTC)
    base = {"kind": hiring.KIND, "data": {}, "published_at": None}
    old, recent = t - timedelta(days=130), t - timedelta(days=30)
    await db[PUBLIC_REPORTS].insert_many([
        {**base, "_id": "fresher-hiring:2026-07", "month": "2026-07", "status": "draft", "generated_at": old},
        {**base, "_id": "fresher-hiring:2026-10", "month": "2026-10", "status": "draft", "generated_at": recent},
        {**base, "_id": "fresher-hiring:2023-10", "month": "2023-10", "status": "published", "generated_at": t},
        {**base, "_id": "fresher-hiring:2024-01", "month": "2024-01", "status": "published", "generated_at": t},
    ])  # fmt: skip
    assert await api.prune(db, t) == 2
    left = sorted([d["_id"] async for d in db[PUBLIC_REPORTS].find({})])
    assert left == ["fresher-hiring:2024-01", "fresher-hiring:2026-10"]
