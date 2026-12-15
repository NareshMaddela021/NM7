# ruff: noqa: E501
"""Integrations step D (I6): public company job boards.

Each reader (Greenhouse, Lever, Ashby, SmartRecruiters, Workday) turns a sample public payload into collector jobs;
only India jobs reach the collector's intake (collector.handle: dedupe, review reasons, summaries); robots.txt is
obeyed; only approved companies are read; the site switch off = nothing read at all; the per-host gap, request
budget, retries and 403/429 back-off; the starter list; the "Job sources" card; and Admin → Integrations (roles,
approve / turn off / verify, audit log, numbers)."""

import json
import re
from pathlib import Path

import httpx
import pytest

from app.core import claude
from app.core.config import get_settings
from app.core.db import AUDIT_LOG, AUTO_ALIASES, AUTO_REPLIES, BOARD_COMPANIES, BOARD_ROBOTS, JOBS
from app.integrations import boards as B
from app.integrations import stats as S
from app.site import save_site
from tests.conftest import signup

FIX = Path(__file__).parent / "fixtures" / "boards"
SUMMARY = (
    "This role sits in the data team of a payments business. The person hired designs and looks after data flows, "
    "writes Python and SQL every day, takes part in code reviews and keeps the systems dependable. It fits someone "
    "with a computer science background and a few years with cloud data tools who writes clearly in English. Perks "
    "include medical cover, money for courses and a mix of office and home working."
)
GH = {
    "id": "greenhouse-acme",
    "name": "Acme",
    "system": "greenhouse",
    "token": "acme",
    "careersUrl": "https://job-boards.greenhouse.io/acme",
    "status": "approved",
    "verified": True,
}
LV = {
    "id": "lever-acme",
    "name": "Acme Lever",
    "system": "lever",
    "token": "acme",
    "careersUrl": "https://jobs.lever.co/acme",
    "status": "approved",
    "verified": True,
}
AS = {
    "id": "ashby-acme",
    "name": "Acme Ashby",
    "system": "ashby",
    "token": "acme",
    "careersUrl": "https://jobs.ashbyhq.com/acme",
    "status": "approved",
    "verified": True,
}
SR = {
    "id": "smartrecruiters-acme",
    "name": "Acme SR",
    "system": "smartrecruiters",
    "token": "Acme",
    "careersUrl": "https://jobs.smartrecruiters.com/Acme",
    "status": "approved",
    "verified": True,
}
WD = {
    "id": "workday-acme",
    "name": "Acme WD",
    "system": "workday",
    "token": "acme",
    "host": "acme.wd3.myworkdayjobs.com",
    "site": "External",
    "careersUrl": "https://acme.wd3.myworkdayjobs.com/External",
    "status": "approved",
    "verified": True,
}
ALL = [GH, LV, AS, SR, WD]


def fx(name):
    return json.loads((FIX / name).read_text())


ROUTES = {
    "https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true": "greenhouse.json",
    "https://api.lever.co/v0/postings/acme?mode=json": "lever.json",
    "https://api.ashbyhq.com/posting-api/job-board/acme": "ashby.json",
    "https://api.smartrecruiters.com/v1/companies/Acme/postings?country=in&limit=100&offset=0": "smartrecruiters_list.json",
    "https://api.smartrecruiters.com/v1/companies/Acme/postings/744000001": "smartrecruiters_detail.json",
    "https://acme.wd3.myworkdayjobs.com/wday/cxs/acme/External/jobs": "workday_list.json",
    "https://acme.wd3.myworkdayjobs.com/wday/cxs/acme/External/job/Bangalore/Software-Engineer_JR1001": "workday_detail_1001.json",
    "https://acme.wd3.myworkdayjobs.com/wday/cxs/acme/External/job/Hyderabad/Analyst_JR1002": "workday_detail_1002.json",
}


class Net:
    """A fake internet: the routes above, robots.txt per host (404 = none), and every request recorded."""

    def __init__(self):
        self.calls: list[httpx.Request] = []
        self.robots: dict[str, tuple[int, str]] = {}
        self.override: dict[str, list[httpx.Response]] = {}

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.calls.append(req)
        url = str(req.url)
        assert req.headers["user-agent"] == B.UA
        if req.url.path == "/robots.txt":
            code, text = self.robots.get(req.url.host, (404, ""))
            return httpx.Response(code, text=text)
        if self.override.get(url):
            return self.override[url].pop(0)
        if url in ROUTES:
            return httpx.Response(200, json=fx(ROUTES[url]))
        return httpx.Response(404, json={})

    def urls(self, robots=False):
        return [str(r.url) for r in self.calls if robots or r.url.path != "/robots.txt"]


@pytest.fixture
def net(monkeypatch):
    n = Net()
    sleeps: list[float] = []

    async def sleep(s):
        sleeps.append(s)

    monkeypatch.setattr(B, "TRANSPORT", httpx.MockTransport(n))
    monkeypatch.setattr(B, "SLEEP", sleep)
    monkeypatch.setattr(B, "catalog", lambda: {c["id"]: c for c in ALL})
    n.sleeps = sleeps
    return n


@pytest.fixture
def ai(monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test")
    calls = []

    async def fake(feature, content, schema, check, **kw):
        calls.append(feature)
        return check({"summary": SUMMARY, "skills": ["Python", "SQL"], "work_type": "hybrid", "salary": None})

    monkeypatch.setattr(claude, "ask_models", fake)
    return calls


async def switch(db, on=True):
    await save_site(db, {"integrations": {"address_on": False, "testers": [], "boards_on": on}})


async def approve(db, *companies):
    """Only these are approved (the list seeds every company approved: the rest are turned off here)."""
    ids = {c["id"] for c in companies}
    for c in ALL:
        status = "approved" if c["id"] in ids else "off"
        await db[BOARD_COMPANIES].update_one({"_id": c["id"]}, {"$set": {"status": status}}, upsert=True)


# ---------- the readers ----------


def test_each_reader_parses_its_sample_into_collector_jobs():
    gh = B.parse_greenhouse(GH, fx("greenhouse.json"))
    assert [j["title"] for j in gh] == ["Data Engineer", "Account Executive", "Support Engineer"]
    first = gh[0]
    assert first["apply_url"] == "https://job-boards.greenhouse.io/acme/jobs/101" and first["company"] == "Acme"
    assert first["location"] == "Bengaluru, Karnataka, India" and first["system"] == "greenhouse"
    assert (
        "data pipelines" in first["page_text"] and "<p>" not in first["page_text"] and "&lt;" not in first["page_text"]
    )
    assert gh[2]["location"] == "Pune, India"  # "Remote" with a Pune office: the office says where
    assert [B.in_india(j["location"]) for j in gh] == [True, False, True]

    lv = B.parse_lever(LV, fx("lever.json"))
    assert lv[0]["location"].startswith("Hyderabad") and lv[0]["apply_url"] == "https://jobs.lever.co/acme/a1"
    assert "Go or Java" in lv[0]["page_text"] and lv[0]["posted"].startswith("2025-10-09")
    assert [B.in_india(j["location"]) for j in lv] == [True, False]

    ash = B.parse_ashby(AS, fx("ashby.json"))
    assert [j["title"] for j in ash] == ["Product Designer", "Marketing Manager"]  # the unlisted job is left out
    assert ash[0]["location"] == "Mumbai" and ash[0]["apply_url"] == "https://jobs.ashbyhq.com/acme/x1"
    assert [B.in_india(j["location"]) for j in ash] == [True, False]

    sr = B.parse_smartrecruiters(SR, fx("smartrecruiters_list.json"))
    assert (
        sr[0]["location"] == "Chennai, Tamil Nadu, India"
        and sr[0]["apply_url"] == "https://jobs.smartrecruiters.com/Acme/744000001"
    )
    assert sr[0]["exp_text"] == "Entry Level" and sr[0]["page_text"] == ""
    B.detail_smartrecruiters(sr[0], fx("smartrecruiters_detail.json"))
    assert "data pipelines" in sr[0]["page_text"] and "Any graduate" in sr[0]["page_text"]
    assert not B.in_india(sr[1]["location"])

    wd = B.parse_workday(WD, fx("workday_list.json"))
    assert wd[0]["apply_url"] == "https://acme.wd3.myworkdayjobs.com/External/job/Bangalore/Software-Engineer_JR1001"
    assert wd[1]["_maybe"] and not wd[0]["_maybe"]  # "2 Locations": the detail page says which
    B.detail_workday(wd[1], fx("workday_detail_1002.json"))
    assert wd[1]["location"] == "Hyderabad" and "data pipelines" in wd[1]["page_text"] and not wd[1]["_maybe"]


def test_india_filter_and_bad_payloads():
    assert B.in_india("Remote - India") and B.in_india("Bengaluru or London")
    assert not B.in_india("Remote") and not B.in_india("Remote, United States") and not B.in_india("")
    for parse in B.PARSERS.values():
        assert parse(WD, None) == [] and parse(WD, {"jobs": "x"}) == [] and parse(WD, ["x"]) == []
    # a Workday path that tries to leave the site is ignored
    assert B.parse_workday(WD, {"jobPostings": [{"title": "x", "externalPath": "/job/../../etc"}]}) == []


def test_company_list_is_verified_approved_or_off_and_never_a_job_board():
    B._catalog.cache_clear()
    data = json.loads(B.DATA_FILE.read_text())
    raw = data["companies"]
    assert 150 <= len(raw) <= 300 and len({c["id"] for c in raw}) == len(raw)
    assert len({c["name"] for c in raw}) == len(raw)  # one board per company
    assert all(B.valid(c) for c in raw) and len(B.catalog()) == len(raw)
    approved = [c for c in raw if c["status"] == "approved"]
    off = [c for c in raw if c["status"] == "off"]
    assert len(approved) + len(off) == len(raw) and len(approved) >= len(off)
    for c in off:  # Workday tenants that answered 429 while being verified: kept, but Off until re-checked
        assert c["system"] == "workday" and c["verified"] is False
        assert c["offReason"] == "rate limited during verify, 2026-12-15; re-check later"
        assert c["robots"].startswith("2026-12-15") and " allowed for Nm7JobSources" in c["robots"]
    for c in raw:
        assert c["sector"] in (
            "it",
            "finance",
            "consulting",
            "product",
            "manufacturing",
            "retail",
            "healthcare",
            "logistics",
        )
        method, url, _ = B.list_request(c)
        assert B.allowed_host(B.host_of(url)), url  # only the public API hosts, never a job board
        assert B.allowed_host(B.host_of(c["careersUrl"])) or B.host_of(c["careersUrl"]).startswith(
            ("job-boards.", "jobs.")
        )
    for c in approved:  # the owner approved the verified list at once
        assert c["verified"] is True and "offReason" not in c
        assert re.match(r"^\d{4}-\d{2}-\d{2}$", c["verifiedAt"]) and c["robots"].startswith(c["verifiedAt"])
        assert " allowed for Nm7JobSources" in c["robots"]  # robots.txt allowed the list on the day it was checked
        assert c["indiaJobsAtVerify"] >= 1
    assert not B.allowed_host("www.naukri.com") and not B.allowed_host("evil.example.com")
    assert not B.allowed_host("www.linkedin.com") and not B.allowed_host("in.indeed.com")


# ---------- reading into the intake ----------


async def test_approved_company_read_into_the_collector_intake(db, net, ai):
    await switch(db)
    await approve(db, GH)
    got = await B.run(db)
    assert got["companies"] == 1 and got["found"] == 3 and got["india"] == 2
    jobs = await db[JOBS].find({}).to_list(10)
    assert sorted(j["title"] for j in jobs) == ["Data Engineer", "Support Engineer"]  # London dropped before the intake
    for j in jobs:
        assert j["source"] == "collector" and j["public_board"]["company"] == "greenhouse-acme"
        assert j["public_board"]["system"] == "greenhouse" and j["collector"]["system"] == "greenhouse"
        assert j["dedupe_key"].startswith("collector:")
    de = next(j for j in jobs if j["title"] == "Data Engineer")
    assert de["status"] == "active" and de["description"] == SUMMARY and de["locations"] == ["Bengaluru"]
    se = next(j for j in jobs if j["title"] == "Support Engineer")
    assert se["status"] == "review" and "no_page_text" in se["review"]["reasons"]  # the collector's review reason
    row = await db[BOARD_COMPANIES].find_one({"_id": "greenhouse-acme"})
    assert row["last_read"]["ok"] and row["last_read"]["created"] == 1 and row["last_read"]["review"] == 1
    assert await db[AUDIT_LOG].find_one({"action": "integrations.boards_read"})
    # read again later: the same jobs are updated, never copied
    await db[BOARD_COMPANIES].update_one({"_id": "greenhouse-acme"}, {"$set": {"last_read.at": None}})
    await B.run(db)
    assert await db[JOBS].count_documents({}) == 2
    assert (await B.live_counts(db)) == {"jobs": 1, "companies": 1}
    st = await S.days(db, "boards")
    assert st[0]["system"] == "greenhouse" and st[0]["found"] == 6 and st[0]["created"] == 1


async def test_every_system_reads_only_india_jobs(db, net, ai):
    await switch(db)
    await approve(db, *ALL)
    got = await B.run(db)
    assert got["companies"] == 5
    titles = sorted(j["title"] for j in await db[JOBS].find({}).to_list(50))
    assert titles == sorted(
        [
            "Data Engineer",
            "Support Engineer",
            "Backend Engineer",
            "Product Designer",
            "Quality Analyst",
            "Software Engineer",
            "Analyst",
        ]
    )
    # details are asked only for India jobs (never Munich, never London)
    assert not any("744000002" in u or "Finance-Manager" in u for u in net.urls())
    wd = await db[JOBS].find_one({"title": "Analyst"})
    assert wd["locations"] == ["Hyderabad"] and wd["public_board"]["system"] == "workday"


async def test_robots_disallow_is_respected_and_cached(db, net, ai):
    await switch(db)
    await approve(db, GH)
    net.robots["boards-api.greenhouse.io"] = (200, "User-agent: *\nDisallow: /v1/boards/\n")
    await B.run(db)
    assert net.urls() == [] and await db[JOBS].count_documents({}) == 0
    row = await db[BOARD_COMPANIES].find_one({"_id": "greenhouse-acme"})
    assert row["last_read"]["error"] == "robots" and not row["last_read"]["ok"]
    assert (await db[BOARD_ROBOTS].find_one({"_id": "boards-api.greenhouse.io"}))["state"] == "ok"
    # cached for a day: the next read doesn't ask for robots.txt again
    await db[BOARD_COMPANIES].update_one({"_id": "greenhouse-acme"}, {"$set": {"last_read.at": None}})
    before = len(net.calls)
    await B.run(db)
    assert len(net.calls) == before


async def test_robots_rules_for_our_agent_and_forbidden_robots(db, net, ai):
    await switch(db)
    await approve(db, LV, AS)
    net.robots["api.lever.co"] = (200, "User-agent: Nm7JobSources\nDisallow: /\n\nUser-agent: *\nAllow: /\n")
    net.robots["api.ashbyhq.com"] = (403, "")  # robots.txt itself refused: off limits
    await B.run(db)
    assert net.urls() == [] and await db[JOBS].count_documents({}) == 0


async def test_only_approved_companies_are_read(db, net, ai):
    await switch(db)
    await approve(db, LV)
    await db[BOARD_COMPANIES].update_one({"_id": GH["id"]}, {"$set": {"status": "off"}}, upsert=True)
    await B.run(db)  # Ashby, SmartRecruiters and Workday are only "proposed"
    assert net.urls() == ["https://api.lever.co/v0/postings/acme?mode=json"]
    # read once a day: a second pass now reads nothing
    net.calls.clear()
    assert (await B.run(db))["companies"] == 0 and net.calls == []


async def test_switch_off_reads_nothing(db, net, ai):
    await switch(db, on=False)
    await approve(db, *ALL)
    assert (await B.run(db)) == {"companies": 0}
    assert net.calls == [] and await db[JOBS].count_documents({}) == 0
    from app.automation import run_rules

    await run_rules(db)  # the scheduled pass with the switch off
    assert net.calls == []


# ---------- politeness ----------


async def test_gap_between_requests_to_one_host(db, net, monkeypatch):
    monkeypatch.setattr(B, "CLOCK", lambda: 100.0)  # no time passes between requests
    async with B.Polite(db) as http:
        code, data, err = await http.fetch("GET", "https://api.lever.co/v0/postings/acme?mode=json")
        assert code == 200 and not err and isinstance(data, list)
        await http.fetch("GET", "https://api.lever.co/v0/postings/acme?mode=json")
        await http.fetch("GET", "https://api.ashbyhq.com/posting-api/job-board/acme")
    # robots.txt, then the list after GAP, then the list again after GAP; another host's robots.txt waits for nothing
    assert net.sleeps == [B.GAP, B.GAP, B.GAP]
    assert http.used == 5


async def test_budget_429_and_retries(db, net, monkeypatch):
    async with B.Polite(db, budget=1) as http:
        with pytest.raises(B.Stop):
            await http.fetch("GET", "https://api.lever.co/v0/postings/acme?mode=json")  # robots.txt used the budget
    url = "https://api.ashbyhq.com/posting-api/job-board/acme"
    net.override[url] = [httpx.Response(429)]
    async with B.Polite(db) as http:
        assert (await http.fetch("GET", url))[2] == "refused"
        n = len(net.calls)
        assert (await http.fetch("GET", url))[2] == "host_blocked" and len(net.calls) == n  # left alone for the day
    # the 429 left the host alone for the rest of the day (PR CJ); the retries are seen on the next day
    await db[BOARD_ROBOTS].update_one({"_id": "api.ashbyhq.com"}, {"$unset": {"blocked_day": ""}})
    net.override[url] = [httpx.Response(503), httpx.Response(200, json={"jobs": []})]
    net.sleeps.clear()
    async with B.Polite(db) as http:
        code, data, err = await http.fetch("GET", url)
    assert code == 200 and data == {"jobs": []} and B.BACKOFF[0] in net.sleeps
    async with B.Polite(db) as http:  # never a host outside the list, never plain http
        assert (await http.fetch("GET", "https://www.naukri.com/jobs"))[2] == "not_allowed"
        assert (await http.fetch("GET", "http://api.lever.co/v0/postings/acme"))[2] == "not_allowed"


async def test_request_budget_stops_a_pass(db, net, ai, monkeypatch):
    await switch(db)
    await approve(db, *ALL)
    monkeypatch.setattr(B, "MAX_REQUESTS", 3)
    got = await B.run(db)
    assert got["companies"] <= 1 and len(net.calls) <= 3


# ---------- the card and the admin page ----------


async def test_job_sources_card(client, outbox, db, net, ai):
    await signup(client, outbox)
    card = lambda p: next(c for c in p["cards"] if c["key"] == "sources")  # noqa: E731
    assert card((await client.get("/api/me/integrations")).json())["status"] == "soon"
    await switch(db)
    await approve(db, GH)
    await B.run(db)
    c = card((await client.get("/api/me/integrations")).json())
    assert c["status"] == "on" and c["jobs"] == 1 and c["companies"] == 1


async def test_admin_page_approve_off_verify_audited(admin_client, db, net, monkeypatch):
    ops = await admin_client("ops")
    r = await ops.get("/api/admin/integrations")
    assert r.status_code == 200, r.text
    d = r.json()
    assert {c["id"] for c in d["companies"]} == {c["id"] for c in ALL}
    assert all(c["status"] == "approved" and c["verified"] for c in d["companies"])  # seeded approved
    assert d["switches"] == {"addressOn": False, "boardsOn": False} and d["helper"]["v12Events7d"] is None
    assert d["careerSites"]["on"] is False and d["careerSites"]["companies"] == 5
    r = await ops.post("/api/admin/integrations/companies/greenhouse-acme", json={"action": "approve"})
    assert r.status_code == 200 and r.json()["company"]["status"] == "approved"
    a = await db[AUDIT_LOG].find_one({"action": "integrations.board_approve"})
    assert a["target"] == "greenhouse-acme" and a["data"]["to"] == "approved"
    r = await ops.post("/api/admin/integrations/companies/greenhouse-acme", json={"action": "off"})
    assert r.json()["company"]["status"] == "off" and await db[AUDIT_LOG].find_one({"action": "integrations.board_off"})
    a = await db[AUDIT_LOG].find_one({"action": "integrations.board_off"})
    assert a["data"]["from"] == "approved" and a["data"]["to"] == "off" and a["actor_id"]
    assert (
        await ops.post("/api/admin/integrations/companies/greenhouse-acme", json={"action": "proposed"})
    ).status_code == 422
    assert (await ops.post("/api/admin/integrations/companies/nope", json={"action": "approve"})).status_code == 404
    assert (
        await ops.post("/api/admin/integrations/companies/greenhouse-acme", json={"action": "delete"})
    ).status_code == 422
    # Verify: one request to the list (after robots.txt), nothing sent to the job board
    r = await ops.post("/api/admin/integrations/companies/workday-acme/verify")
    v = r.json()["company"]["verify"]
    assert v["ok"] and v["jobs"] == 3 and v["india"] == 2 and r.json()["company"]["verified"]
    assert await db[JOBS].count_documents({}) == 0 and await db[AUDIT_LOG].find_one(
        {"action": "integrations.board_verify"}
    )
    net.override["https://api.lever.co/v0/postings/acme?mode=json"] = [httpx.Response(404, json={})]
    v = (await ops.post("/api/admin/integrations/companies/lever-acme/verify")).json()["company"]["verify"]
    assert not v["ok"] and v["error"] == "http_404"
    # "Read now" only with the switch on
    assert (await ops.post("/api/admin/integrations/boards/run")).status_code == 409


async def test_admin_page_roles_and_numbers(admin_client, db, net):
    support = await admin_client("support")
    assert (await support.get("/api/admin/integrations")).status_code == 403
    assert (
        await support.post("/api/admin/integrations/companies/greenhouse-acme", json={"action": "approve"})
    ).status_code == 403
    await db[AUTO_ALIASES].insert_one({"_id": "sai.x7k2", "user_id": "u1", "integration": {"on": True}})
    from app.core.time import now

    await db[AUTO_REPLIES].insert_many([
        {"_id": "r1", "user_id": "u1", "source": "address", "received_at": now(), "label": "interview"},
        {"_id": "r2", "user_id": "u1", "source": "address", "received_at": now()},
    ])  # fmt: skip
    await S.note_mail(db, "spam_words")
    await S.note_mail(db, "rate_address")
    owner = await admin_client("owner")
    d = (await owner.get("/api/admin/integrations")).json()
    m = d["mail"]
    assert m["addressesOn"] == 1 and m["received7d"] == 2 and m["labelled7d"] == 1
    assert m["refused7d"] == 2 and m["spam7d"] == 1 and m["refusedBy"] == {"spam_words": 1, "rate_address": 1}


async def test_settings_switch_round_trip(admin_client, db):
    owner = await admin_client("owner")
    body = {"integrations": {"addressOn": False, "testers": [], "boardsOn": True}}
    r = await owner.put("/api/admin/settings", json=body)
    assert r.status_code == 200 and r.json()["integrations"]["boardsOn"] is True
    from app.site import get_site

    assert B.switch_on(await get_site(db))
