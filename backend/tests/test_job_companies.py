# ruff: noqa: E501, F401, F811
"""Companies behind the careers-page jobs (app/jobs/companies.py): one record per company name, never merged by
website; websites only from the company's own site and only when the address looks like the name; possible
duplicates listed for Admin, who merges (and can undo); the collector links every new job; the public company
endpoint lists the open jobs."""

from app.core.db import JOB_COMPANIES, JOBS
from app.jobs import companies as co
from tests.test_jobs_collector import JOB, ai, key, post


def test_keys_and_sites():
    assert co.company_key("Infosys Ltd.") == co.company_key("INFOSYS LIMITED") == "infosys"
    assert co.company_key("Larsen & Toubro") == "larsen-toubro"
    assert co.company_key("Zensar Technologies") != co.company_key("Zensar RPG")  # never one company by accident
    assert (
        co.company_key("Acme Pvt. Ltd") == "acme"
        and co.company_key("Tata Consultancy Services Private Limited") == "tata-consultancy-services"
    )
    # the company's own site only: hiring systems, shared careers hosts and job boards are never a website
    assert co.own_site("https://careers.acme-industries.com/jobs/1") == "acme-industries.com"
    assert co.own_site("https://jobs.idfcfirst.bank.in/x") == "idfcfirst.bank.in"
    assert co.own_site("https://www.tata.co.in/careers") == "tata.co.in"
    for shared in (
        "https://hdfcergo.peoplestrong.com/job/1",
        "https://ejgk.fa.oraclecloud.com/hcm",
        "https://jll.wd1.myworkdayjobs.com/x",
        "https://boards.greenhouse.io/acme/1",
        "https://www.naukri.com/job/1",
        "https://www.linkedin.com/jobs/1",
        "http://10.0.0.1/x",
    ):
        assert co.own_site(shared) == "", shared
    # does the address look like the company? only then is it used without a person checking it
    assert co.looks_like("EY", "ey.com") and co.looks_like("Taj (IHCL)", "ihcltata.com")
    assert co.looks_like("Mahindra & Mahindra", "mahindracareers.com") and co.looks_like(
        "Mercedes-Benz R&D India", "mercedes-benz.com"
    )
    assert co.looks_like("Tata Consultancy Services", "tcs.com")
    assert not co.looks_like("Blue Dart", "dhl.com") and not co.looks_like("Splunk India", "cisco.com")
    assert not co.looks_like("Oliver Wyman", "marsh.com")


def job(i, name, url, status="active"):
    return {"_id": f"j{i}", "slug": f"s{i}", "source": "collector", "company": {"name": name}, "apply": {"method": "link", "url": url},
            "status": status, "dedupe_key": f"d{i}"}  # fmt: skip


async def test_sync_records_counts_websites_and_links(db):
    await db[JOBS].insert_many([
        job(1, "GSK", "https://careers.gsk.com/1"), job(2, "GSK", "https://careers.gsk.com/2"),
        job(3, "GSK Pharmaceuticals India", "https://careers.gsk.com/3"),
        job(4, "Blue Dart", "https://careers.dhl.com/4"),  # not its own address: a suggestion only
        job(5, "Larsen & Toubro", "https://lt.peoplestrong.com/5"), job(6, "HDFC ERGO", "https://hdfcergo.peoplestrong.com/6"),
        job(7, "Infosys Ltd", "https://career.infosys.com/7"), job(8, "INFOSYS LIMITED", "https://career.infosys.com/8", status="closed"),
    ])  # fmt: skip
    r = await co.sync(db)
    assert r["companies"] == 6 and r["made"] == 6 and r["jobs_linked"] == 8
    c = {x["_id"]: x async for x in db[JOB_COMPANIES].find({})}
    assert c["gsk"]["jobs"] == 2 and c["gsk"]["website"] == "https://gsk.com" and c["gsk"]["website_from"] == "apply"
    assert (
        c["gsk-pharmaceuticals-india"]["website"] == "https://gsk.com"
    )  # "gsk" is in the name: checked, still its own record
    assert c["blue-dart"]["website"] == "" and c["blue-dart"]["website_suggested"] == "https://dhl.com"
    # one careers host for two companies: two records, no website for either
    assert (
        c["larsen-toubro"]["website"] == c["hdfc-ergo"]["website"] == "" and c["hdfc-ergo"]["website_suggested"] == ""
    )
    assert c["infosys"]["jobs"] == 1 and sorted(c["infosys"]["aliases"]) == ["INFOSYS LIMITED", "Infosys Ltd"]
    assert (await db[JOBS].find_one({"_id": "j8"}))["company_key"] == "infosys"  # closed jobs are linked too
    # a second run changes nothing
    assert await co.sync(db) == {"companies": 6, "made": 0, "changed": 0, "jobs_linked": 0}
    # possible duplicates: the same checked website; L&T and HDFC ERGO (shared host) are not listed
    dup = await co.duplicates(db)
    assert [[x["key"] for x in g["companies"]] for g in dup] == [["gsk", "gsk-pharmaceuticals-india"]]


async def test_admin_merge_unmerge_edit(db, client, admin_client):
    await db[JOBS].insert_many([job(1, "GSK", "https://careers.gsk.com/1"), job(2, "GSK Pharmaceuticals India", "https://careers.gsk.com/2"),
                                job(3, "Blue Dart", "https://careers.dhl.com/3")])  # fmt: skip
    await co.sync(db)
    assert (await client.get("/api/admin/job-companies")).status_code in (401, 403)  # admins only
    a = await admin_client("owner")
    lst = (await a.get("/api/admin/job-companies")).json()
    assert lst["total"] == 3 and [x["key"] for x in lst["items"]][0] in (
        "gsk",
        "blue-dart",
        "gsk-pharmaceuticals-india",
    )
    assert [x["key"] for x in (await a.get("/api/admin/job-companies?filter=website_check")).json()["items"]] == [
        "blue-dart"
    ]
    m = await a.post("/api/admin/job-companies/merge", json={"from": "gsk-pharmaceuticals-india", "into": "gsk"})
    assert m.status_code == 200 and m.json()["jobsMoved"] == 1 and m.json()["into"]["jobs"] == 2
    assert (await db[JOBS].find_one({"_id": "j2"}))["company_key"] == "gsk"
    assert "GSK Pharmaceuticals India" in m.json()["into"]["aliases"]
    # later jobs with the merged name go to GSK too, and the daily sync keeps it that way
    assert await co.link_job(db, "GSK Pharmaceuticals India") == "gsk"
    await co.sync(db)
    assert (await db[JOB_COMPANIES].find_one({"_id": "gsk"}))["jobs"] == 2
    assert [x["key"] for x in (await a.get("/api/admin/job-companies")).json()["items"]] == [
        "gsk",
        "blue-dart",
    ]  # merged names hidden
    assert (await a.post("/api/admin/job-companies/merge", json={"from": "gsk", "into": "gsk"})).status_code == 400
    u = await a.post("/api/admin/job-companies/gsk-pharmaceuticals-india/unmerge")
    assert u.status_code == 200 and u.json()["company"]["jobs"] == 1
    assert (await db[JOBS].find_one({"_id": "j2"}))["company_key"] == "gsk-pharmaceuticals-india"
    assert (await db[JOB_COMPANIES].find_one({"_id": "gsk"}))["jobs"] == 1
    # a person confirms Blue Dart's real website; the daily sync never changes it
    e = await a.put("/api/admin/job-companies/blue-dart", json={"website": "www.bluedart.com"})
    assert e.status_code == 200 and e.json()["website"] == "https://bluedart.com" and e.json()["websiteFrom"] == "admin"
    await co.sync(db)
    assert (await db[JOB_COMPANIES].find_one({"_id": "blue-dart"}))["website"] == "https://bluedart.com"
    bad = await a.put("/api/admin/job-companies/blue-dart", json={"website": "https://bluedart.peoplestrong.com"})
    assert bad.status_code == 400
    s = await a.post("/api/admin/job-companies/sync")
    assert s.status_code == 200 and s.json()["companies"] == 3


async def test_collector_links_new_jobs_and_public_page(client, db, key, ai):
    r = await post(
        client,
        key,
        [JOB, {**JOB, "title": "Plant Engineer", "apply_url": "https://careers.acme-industries.com/jobs/PE-1"}],
    )
    assert [x["result"] for x in r["results"]] == ["created", "created"]
    jobs = [j async for j in db[JOBS].find({})]
    assert {j["company_key"] for j in jobs} == {"acme-industries"}
    assert (await db[JOB_COMPANIES].find_one({"_id": "acme-industries"}))["name"] == "Acme Industries"
    await co.sync(db)
    p = await client.get("/api/job-companies/acme-industries")
    assert p.status_code == 200
    body = p.json()
    assert body["name"] == "Acme Industries" and body["website"] == "https://acme-industries.com" and body["jobs"] == 2
    assert len(body["items"]) == 2 and body["items"][0]["companyKey"] == "acme-industries"
    assert (await client.get("/api/job-companies/nobody")).status_code == 404
