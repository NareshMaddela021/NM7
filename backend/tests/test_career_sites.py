# ruff: noqa: E501, F811  (the shared fixtures net and ai are imported)
"""PR CJ: company career-site jobs at scale. The India filter (cities, states, remote India, never abroad), the de-dup
against the main collector (same company + title + city, normalised), politeness (3 s a host, 403 / 429 leaves the
host alone for the rest of the day, Workday page limit, sign-in and CAPTCHA pages are never worked around), the
Admin states (Approved / Off / Blocked, seeded Approved, audited), each job's source line, the morning report's
counts, and the verify tool that checked the list (fake network only)."""

import json
import urllib.error

import httpx

from app.admin import daily_report as dr
from app.core.db import BOARD_COMPANIES, BOARD_ROBOTS, JOBS
from app.core.time import ist_day, now
from app.integrations import boards as B
from app.integrations import boards_verify as V
from app.jobs import collector as col
from app.jobs.public import public_out
from tests.test_integrations_boards import AS, GH, LV, WD, ai, approve, net, switch  # noqa: F401  (fixtures)

GH_LIST = "https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true"
LV_LIST = "https://api.lever.co/v0/postings/acme?mode=json"


# ---------- India only ----------


def test_india_filter_cities_states_remote_india_and_never_abroad():
    india = ["Bengaluru, Karnataka, India", "Bangalore", "Gurgaon, Haryana", "Karnataka, IN", "Remote - India",
             "India (Remote)", "IND-Pune", "IN-Hyderabad", "Navi Mumbai", "Remote, United States; Chennai, India",
             "Bengaluru or London", "Noida, Uttar Pradesh", "INDIA", "Kochi"]  # fmt: skip
    abroad = ["", "Remote", "Remote, US", "London, United Kingdom", "Hyderabad, Pakistan", "Indianapolis, IN",
              "Indiana", "Singapore", "APAC", "Dubai, UAE", "Remote - EMEA", "Austin, TX, US", "Colombo, Sri Lanka"]  # fmt: skip
    assert [x for x in india if not B.in_india(x)] == []
    assert [x for x in abroad if B.in_india(x)] == []


def test_workday_links_go_to_the_company_page():
    c = {**WD, "host": "wd1.myworkdaysite.com", "token": "wf", "site": "WellsFargoJobs"}
    assert B.workday_page(c) == "https://wd1.myworkdaysite.com/recruiting/wf/WellsFargoJobs"
    assert B.workday_page(WD) == "https://acme.wd3.myworkdayjobs.com/External"
    got = B.parse_workday(
        c,
        {
            "jobPostings": [
                {"title": "Analyst", "externalPath": "/job/Hyderabad/Analyst_R1", "locationsText": "Hyderabad, India"}
            ]
        },
    )
    assert got[0]["apply_url"] == "https://wd1.myworkdaysite.com/recruiting/wf/WellsFargoJobs/job/Hyderabad/Analyst_R1"


# ---------- de-dup against the main collector ----------


def _main(title, cities, url="careers.acme.com/jobs/1", jid="m1"):
    return {"_id": jid, "title": title, "display_title": title, "locations": cities, "collector": {"url_key": url}}


def test_duplicate_is_same_company_title_and_city_normalised():
    job = {"title": "Data  Engineer ", "location": "Bangalore, Karnataka, India", "apply_url": "https://x.example/1"}
    assert B.duplicate_of(job, [_main("DATA ENGINEER", ["Bengaluru"])]) == "m1"  # case, spaces, city spelling
    assert B.duplicate_of(job, [_main("Data Engineer", ["Pune"])]) is None  # another city: another job
    assert B.duplicate_of(job, [_main("Senior Data Engineer", ["Bengaluru"])]) is None
    assert B.duplicate_of(job, [_main("Analyst", ["Pune"], url="x.example/1")]) == "m1"  # the same apply link
    remote = {"title": "Data Engineer", "location": "Remote - India", "apply_url": "https://x.example/2"}
    assert B.duplicate_of(remote, [_main("Data Engineer", [])]) == "m1"
    assert B.duplicate_of(remote, [_main("Data Engineer", ["Pune"])]) is None


async def _insert_main(db, title, cities, jid, company="Acme Pvt Ltd"):
    from app.jobs.companies import company_key

    await db[JOBS].insert_one({
        "_id": jid, "slug": f"main-{jid}", "title": title, "display_title": title, "company": {"name": company},
        "company_key": company_key(company), "locations": cities, "status": "active", "source": "collector", "demo": False,
        "description": "Main collector job.", "dedupe_key": f"collector:{jid}", "created_at": now(), "updated_at": now(),
        "collector": {"url_key": f"careers.acme.com/{jid}", "ct_key": col.ct_key(company, title)},
    })  # fmt: skip


async def test_board_jobs_already_on_nm7_from_the_main_collector_are_left_out(db, net, ai):
    await switch(db)
    await approve(db, GH)
    await _insert_main(db, "Data Engineer", ["Bengaluru"], "m1")  # the same job (company named another way)
    await _insert_main(db, "Support Engineer", ["Mumbai"], "m2")  # same title, another city: another job
    got = await B.run(db)
    assert got["companies"] == 1 and got["duplicate"] == 1
    board = await db[JOBS].find({"public_board": {"$exists": True}}).to_list(10)
    assert [j["title"] for j in board] == ["Support Engineer"] and board[0]["locations"] == ["Pune"]
    for jid in ("m1", "m2"):  # the main collector's jobs are never touched
        m = await db[JOBS].find_one({"_id": jid})
        assert "public_board" not in m and m["description"] == "Main collector job." and m["slug"] == f"main-{jid}"
    row = await db[BOARD_COMPANIES].find_one({"_id": GH["id"]})
    assert row["last_read"]["duplicate"] == 1 and row["last_read"]["ok"]


# ---------- politeness ----------


async def test_403_or_429_leaves_the_host_alone_for_the_rest_of_the_day(db, net):
    for code in (403, 429):
        await db[BOARD_ROBOTS].delete_many({})
        net.calls.clear()
        net.override[LV_LIST] = [httpx.Response(code)]
        async with B.Polite(db) as http:
            assert (await http.fetch("GET", LV_LIST))[2] == "refused"
        mark = await db[BOARD_ROBOTS].find_one({"_id": "api.lever.co"})
        assert mark["blocked_day"] == ist_day() and mark["blocked_status"] == code
        n = len(net.calls)
        async with B.Polite(db) as http:  # a later pass the same day: no request at all
            assert (await http.fetch("GET", LV_LIST))[2] == "host_blocked"
            assert (await http.fetch("GET", "https://api.lever.co/v0/postings/other?mode=json"))[2] == "host_blocked"
        assert len(net.calls) == n
    await db[BOARD_ROBOTS].update_one({"_id": "api.lever.co"}, {"$set": {"blocked_day": "2000-01-01"}})
    async with B.Polite(db) as http:  # the next day it is asked again
        code, data, err = await http.fetch("GET", LV_LIST)
    assert code == 200 and not err


async def test_three_seconds_between_requests_to_one_host(db, net, monkeypatch):
    assert B.GAP == 3.0
    monkeypatch.setattr(B, "CLOCK", lambda: 50.0)
    async with B.Polite(db) as http:
        await http.fetch("GET", GH_LIST)
        await http.fetch("GET", GH_LIST)
    assert net.sleeps == [3.0, 3.0]  # robots.txt, then each list 3 s later


async def test_sign_in_and_captcha_pages_are_never_worked_around(db, net):
    net.override[LV_LIST] = [httpx.Response(401)]
    net.override[GH_LIST] = [httpx.Response(200, text="<!doctype html><html>Please solve this CAPTCHA</html>")]
    async with B.Polite(db) as http:
        assert (await http.fetch("GET", LV_LIST))[2] == "sign_in"
        assert (await http.fetch("GET", GH_LIST))[2] == "captcha"
    assert all("captcha" not in u.lower() for u in net.urls())  # nothing else was asked


async def test_workday_reads_at_most_the_page_limit(db, net):
    page = {
        "total": 900,
        "jobPostings": [
            {"title": f"Analyst {i}", "externalPath": f"/job/Pune/Analyst_{i}", "locationsText": "Pune, India"}
            for i in range(20)
        ],
    }
    url = "https://acme.wd3.myworkdayjobs.com/wday/cxs/acme/External/jobs"
    net.override[url] = [httpx.Response(200, json=page) for _ in range(20)]
    async with B.Polite(db) as http:
        jobs, code, err = await B.read_list(http, WD)
    assert not err and len([u for u in net.urls() if u == url]) == B.WORKDAY_PAGES and len(jobs) == 20 * B.WORKDAY_PAGES


# ---------- Admin: Approved / Off / Blocked ----------


async def test_seeded_approved_off_stays_off_blocked_is_shown_and_cleared(db, net, ai):
    await switch(db)
    await db[BOARD_COMPANIES].insert_one({"_id": LV["id"], "status": "off"})  # an admin turned it off
    await db[BOARD_COMPANIES].insert_one({"_id": AS["id"], "verify": {"ok": True}})  # Verify alone made a row
    await db[BOARD_COMPANIES].insert_one({"_id": WD["id"], "status": "proposed"})  # the old starter status
    assert await B.seed(db) == 4
    st = {d["_id"]: d["status"] async for d in db[BOARD_COMPANIES].find({})}
    assert (
        st[LV["id"]] == "off"
        and st[AS["id"]] == "approved"
        and st[WD["id"]] == "approved"
        and st[GH["id"]] == "approved"
    )
    assert await B.seed(db) == 0  # once only
    net.robots["boards-api.greenhouse.io"] = (200, "User-agent: *\nDisallow: /v1/boards/\n")
    await B.run(db, limit=10)
    rows = {r["id"]: r for r in await B.company_rows(db)}
    assert rows[GH["id"]]["status"] == "blocked" and rows[GH["id"]]["blockedWhy"] == B.BLOCKS["robots"]
    assert rows[GH["id"]]["lastError"] == "robots" and rows[LV["id"]]["status"] == "off"
    live = await db[JOBS].count_documents({"public_board.company": AS["id"], "status": "active"})
    assert (
        rows[AS["id"]]["status"] == "approved" and rows[AS["id"]]["jobs"] == live and rows[AS["id"]]["lastRead"]["ok"]
    )
    assert LV_LIST not in net.urls()  # off: never read
    # the next day robots.txt allows it again: read, and no longer blocked
    net.robots.clear()
    await db[BOARD_ROBOTS].delete_many({})
    await db[BOARD_COMPANIES].update_one({"_id": GH["id"]}, {"$set": {"last_read.at": None}})
    await B.run(db)
    row = await db[BOARD_COMPANIES].find_one({"_id": GH["id"]})
    assert row["last_read"]["ok"] and "blocked" not in row
    assert next(r for r in await B.company_rows(db) if r["id"] == GH["id"])["status"] == "approved"


async def test_admin_turns_a_company_off_and_on_audited(admin_client, db, net):
    from app.core.db import AUDIT_LOG

    ops = await admin_client("ops")
    r = await ops.post(f"/api/admin/integrations/companies/{WD['id']}", json={"action": "off"})
    assert r.status_code == 200 and r.json()["company"]["status"] == "off"
    r = await ops.post(f"/api/admin/integrations/companies/{WD['id']}", json={"action": "approve"})
    assert r.json()["company"]["status"] == "approved"
    acts = [a["action"] async for a in db[AUDIT_LOG].find({"target": WD["id"]}).sort("_id", 1)]
    assert acts == ["integrations.board_off", "integrations.board_approve"]
    support = await admin_client("support")
    assert (
        await support.post(f"/api/admin/integrations/companies/{WD['id']}", json={"action": "off"})
    ).status_code == 403


# ---------- the job's source line ----------


async def test_each_job_shows_its_company_careers_source(client, db, net, ai):
    await switch(db)
    await approve(db, WD)
    await B.run(db)
    await db[JOBS].update_many({}, {"$set": {"status": "active"}})  # live (the summary is the collector's own test)
    j = await db[JOBS].find_one({"title": "Software Engineer"})
    assert j["apply"]["url"].startswith("https://acme.wd3.myworkdayjobs.com/External/job/")  # the company's own page
    out = (await client.get(f"/api/jobs/{j['slug']}")).json()
    assert out["careersSource"] == {"company": "Acme WD", "system": "Workday"} and out["fromCareersPage"]
    assert out["apply"] == {"method": "link", "url": j["apply"]["url"]}
    plain = {**j}
    plain.pop("public_board")
    assert "careersSource" not in public_out(plain)
    from app.autoapply.sendcheck import system_of

    assert system_of(B.host_of(j["apply"]["url"])) == ("workday", "Workday")  # the helper / answer check knows it


# ---------- the morning report ----------


async def test_morning_report_counts_new_failed_and_blocked(db, net, ai, admin_client):
    await switch(db)
    await approve(db, GH, LV, AS)
    net.override[LV_LIST] = [httpx.Response(500)] * 3  # fails (after its retries)
    net.robots["api.ashbyhq.com"] = (200, "User-agent: *\nDisallow: /\n")  # blocked
    got = await B.run(db, limit=10)
    assert got["companies"] == 3 and got["failed"] == 1 and got["blocked"] == 1
    cs = await B.report_section(db)
    assert cs["on"] and cs["read"] == 3 and cs["companies"] == 5
    assert cs["newJobs"] == await db[JOBS].count_documents({"public_board": {"$exists": True}}) == 2
    assert (
        cs["failed"] == 1 and cs["failedList"][0]["name"] == LV["name"] and cs["failedList"][0]["error"] == "http_500"
    )
    assert cs["blocked"] == 1 and cs["blockedList"] == [{"id": AS["id"], "name": AS["name"], "why": B.BLOCKS["robots"]}]
    keys = [a["key"] for a in dr.career_attention(cs)]
    assert keys == ["career_failed", "career_blocked"]
    assert dr.career_attention({**cs, "on": False}) == []
    owner = await admin_client("owner")
    rep = (await owner.get("/api/admin/daily-report")).json()
    assert rep["careerSites"]["newJobs"] == 2 and {"career_failed", "career_blocked"} <= {
        a["key"] for a in rep["attention"]
    }


# ---------- the verify tool (fake network) ----------


def test_verify_tool_records_robots_and_keeps_only_verified_india_boards():
    cands = V.read_candidates(
        "greenhouse | acme | Acme | product\n"
        "greenhouse | acme-old | Acme | product   # another address of the same company\n"
        "lever | beta | Beta | finance\n"
        "ashby | gone | Gone | product\n"
        "smartrecruiters | Gamma | Gamma | retail\n"
        "lever | naukri | Naukri | job-board   # not a sector: never read\n"
        "workday | acme | Acme Works | manufacturing | acme.wd3.myworkdayjobs.com | External\n"
    )
    assert len(cands) == 6
    seen: list[str] = []
    sleeps: list[float] = []

    def opener(req, timeout):
        u = req.full_url
        seen.append(u)
        assert req.headers["User-agent"] == B.UA
        if u.endswith("/robots.txt"):
            if "smartrecruiters" in u:
                return 200, b"User-agent: LinkedInBot\nAllow: /\n\nUser-agent: *\nDisallow: /\n", "text/plain"
            raise urllib.error.HTTPError(u, 404, "", {}, None)
        if "/boards/acme/" in u:
            return (
                200,
                json.dumps(
                    {
                        "jobs": [
                            {
                                "title": "X",
                                "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/1",
                                "location": {"name": "Pune, India"},
                            }
                        ]
                    }
                ).encode(),
                "application/json",
            )
        if "/postings/beta" in u:
            return (
                200,
                json.dumps(
                    [{"text": "Y", "hostedUrl": "https://jobs.lever.co/beta/1", "categories": {"location": "London"}}]
                ).encode(),
                "application/json",
            )
        if "myworkdayjobs" in u:
            return (
                200,
                json.dumps(
                    {
                        "total": 1,
                        "jobPostings": [
                            {"title": "Z", "externalPath": "/job/Chennai/Z_1", "locationsText": "Chennai, India"}
                        ],
                    }
                ).encode(),
                "application/json",
            )
        raise urllib.error.HTTPError(u, 404, "", {}, None)

    got = V.check_all(cands, opener=opener, sleep=sleeps.append, workers=2)
    res = {r["id"]: r for r in got["results"]}
    assert res["greenhouse-acme"]["result"] == "verified" and res["greenhouse-acme-old"]["result"] == "skipped"
    assert res["lever-beta"]["result"] == "no_india" and res["ashby-gone"]["result"] == "not_found"
    assert res["smartrecruiters-gamma"]["result"] == "robots"
    assert not any("api.smartrecruiters.com/v1" in u for u in seen)  # robots.txt said no: the list is never asked
    assert "disallowed for Nm7JobSources" in res["smartrecruiters-gamma"]["robots"]
    assert (
        all(s <= V.WD_DELAY for s in sleeps) and sum(1 for u in seen if u.endswith("/robots.txt")) == 5
    )  # once a host
    out = V.build(cands, got)
    assert [c["id"] for c in out["companies"]] == ["greenhouse-acme", "workday-acme-external"]
    first = out["companies"][0]
    assert first["status"] == "approved" and first["verified"] and first["sector"] == "product"
    assert (
        first["careersUrl"] == "https://job-boards.greenhouse.io/acme"
        and " allowed for Nm7JobSources" in first["robots"]
    )
    assert out["companies"][1]["careersUrl"] == "https://acme.wd3.myworkdayjobs.com/External"
    assert out["skippedCompanies"] == {"no_india": 1, "not_found": 1, "robots": 1}
    assert out["bySystem"] == {"greenhouse": 1, "workday": 1}


def test_verify_tool_stops_at_a_403_host():
    cands = V.read_candidates("lever | a | A | it\nlever | b | B | it\n")
    asked: list[str] = []

    def opener(req, timeout):
        asked.append(req.full_url)
        if req.full_url.endswith("/robots.txt"):
            raise urllib.error.HTTPError(req.full_url, 404, "", {}, None)
        raise urllib.error.HTTPError(req.full_url, 403, "", {}, None)

    got = V.check_all(cands, opener=opener, sleep=lambda s: None, workers=1)
    assert [r["result"] for r in got["results"]] == ["sign_in", "sign_in"]
    assert len([u for u in asked if "postings" in u]) == 1  # the second company on that host is never asked


def _wd_facets(count=7):
    return [
        {
            "facetParameter": "locationMainGroup",
            "values": [
                {
                    "facetParameter": "Location_Country",
                    "descriptor": "Country",
                    "values": [
                        {"descriptor": "United States", "id": "us1", "count": 40},
                        {"descriptor": "India", "id": "in1", "count": count},
                    ],
                }
            ],
        }
    ]


async def test_workday_reads_the_lists_own_india_filter_without_search_words(db, net):
    url = "https://acme.wd3.myworkdayjobs.com/wday/cxs/acme/External/jobs"
    first = {"total": 47, "facets": _wd_facets(), "jobPostings": []}
    india = {
        "total": 2,
        "jobPostings": [
            {"title": "Fitter", "externalPath": "/job/Ranjangaon/Fitter_1", "locationsText": "Ranjangaon"},
            {"title": "Analyst", "externalPath": "/job/Pune/Analyst_2", "locationsText": "Pune, India"},
        ],
    }
    net.override[url] = [httpx.Response(200, json=first), httpx.Response(200, json=india)]
    async with B.Polite(db) as http:
        jobs, code, err = await B.read_list(http, WD)
    bodies = [json.loads(r.content) for r in net.calls if str(r.url) == url]
    assert [b["appliedFacets"] for b in bodies] == [{}, {"Location_Country": ["in1"]}]
    assert all(b["searchText"] == "" for b in bodies)  # never a search (Workday answers those with 429)
    assert [j["location"] for j in jobs] == ["Ranjangaon, India", "Pune, India"] and all(
        B.in_india(j["location"]) for j in jobs
    )
    assert V.india_by_filter(first) == 7 and V.india_by_filter({"jobPostings": []}) is None


def test_verify_counts_workday_india_by_its_filter_and_pauses_after_429():
    cands = V.read_candidates(
        "workday | a | A | it | a.wd1.myworkdayjobs.com | External\nworkday | b | B | it | b.wd5.myworkdayjobs.com | Careers\n"
    )
    sleeps: list[float] = []

    def opener(req, timeout):
        u = req.full_url
        if u.endswith("/robots.txt"):
            raise urllib.error.HTTPError(u, 404, "", {}, None)
        if "a.wd1" in u:
            raise urllib.error.HTTPError(u, 429, "", {}, None)
        return 200, json.dumps({"total": 47, "facets": _wd_facets(5), "jobPostings": []}).encode(), "application/json"

    got = V.check_all(cands, opener=opener, sleep=sleeps.append, workers=1)
    res = {r["id"]: r for r in got["results"]}
    assert res["workday-a-external"]["result"] == "error" and res["workday-b-careers"]["result"] == "verified"
    assert res["workday-b-careers"]["india"] == 5 and V.WD_PAUSE in sleeps


def test_verify_build_keeps_workday_429_tenants_off_with_the_reason():
    cands = V.read_candidates(
        "greenhouse | acme | Acme | product\n"
        "workday | slow | Slow Works | manufacturing | slow.wd3.myworkdayjobs.com | External\n"
        "workday | acme | Acme | product | acme.wd1.myworkdayjobs.com | Careers   # Acme is verified elsewhere\n"
        "workday | gone | Gone Co | retail | gone.wd1.myworkdayjobs.com | Jobs\n"
    )
    ok = "2026-12-15: robots.txt 200, rules read; /x allowed for Nm7JobSources"
    result = {
        "checkedAt": "2026-12-15",
        "results": [
            {"id": "greenhouse-acme", "result": "verified", "checkedAt": "2026-12-15", "robots": ok, "india": 4},
            {"id": "workday-slow-external", "result": "error", "status": 429, "checkedAt": "2026-12-15", "robots": ok},
            {"id": "workday-acme-careers", "result": "error", "status": 429, "checkedAt": "2026-12-15", "robots": ok},
            {"id": "workday-gone-jobs", "result": "not_found", "status": 404, "checkedAt": "2026-12-15", "robots": ok},
        ],
    }
    out = V.build(cands, result)
    rows = {c["id"]: c for c in out["companies"]}
    assert sorted(rows) == ["greenhouse-acme", "workday-slow-external"]  # Acme once, Gone skipped
    slow = rows["workday-slow-external"]
    assert slow["status"] == "off" and slow["verified"] is False
    assert slow["offReason"] == "rate limited during verify, 2026-12-15; re-check later"
    assert rows["greenhouse-acme"]["status"] == "approved"
    assert out["approved"] == 1 and out["offRateLimited"] == 1 and out["skippedCompanies"] == {"not_found": 1}
    assert all(B.valid(c) for c in out["companies"])


async def test_a_list_entry_off_with_a_reason_seeds_off_and_shows_why(db, net, monkeypatch):
    why = "rate limited during verify, 2026-12-15; re-check later"
    slow = {**WD, "status": "off", "offReason": why, "verified": False}
    monkeypatch.setattr(B, "catalog", lambda: {GH["id"]: GH, slow["id"]: slow})
    await switch(db)
    assert await B.seed(db) == 2
    rows = {r["id"]: r for r in await B.company_rows(db)}
    assert rows[WD["id"]]["status"] == "off" and rows[WD["id"]]["offWhy"] == why
    assert rows[GH["id"]]["status"] == "approved" and rows[GH["id"]]["offWhy"] == ""
    await B.run(db, limit=10)
    assert not any("myworkdayjobs" in u for u in net.urls())  # off: never read
