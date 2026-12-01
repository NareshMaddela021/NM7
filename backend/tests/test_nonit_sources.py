# ruff: noqa: E501
"""1 Dec: the non-IT source pack (app/jobs/sources). robots.txt handling and polite pacing (fake network), each
reader on saved, trimmed samples of the real public lists (tests/fixtures/nonit_sources), role families and cities
of what they read, and the Admin switch: off by default, one source at a time, refused by nm7.si when off."""

import io
import json
import pathlib
import urllib.error

import pytest

from app.core.config import get_settings
from app.jobs import collector as col
from app.jobs import sources as pack
from app.jobs.sources import adapters as A
from app.jobs.sources.polite import UA, Polite
from app.jobs.sources.report import IT, city_of, family_of, is_it, summarise

FIX = pathlib.Path(__file__).parent / "fixtures" / "nonit_sources"
KEY = "s" * 48


def sample(name: str):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


class Net:
    """A fake network: url -> (status, body) or an exception; records every request (url, method, headers)."""

    def __init__(self, pages: dict):
        self.pages = pages
        self.seen: list[tuple[str, str, dict]] = []

    def __call__(self, req, timeout):
        url = req.full_url
        self.seen.append((url, req.get_method(), dict(req.header_items())))
        got = self.pages.get(url)
        if got is None:
            raise urllib.error.HTTPError(url, 404, "not found", {}, io.BytesIO(b""))
        if isinstance(got, Exception):
            raise got
        status, body = got
        if status >= 400:
            raise urllib.error.HTTPError(url, status, "no", {}, io.BytesIO(b""))
        return status, body if isinstance(body, bytes) else json.dumps(body).encode()


def polite(pages: dict) -> tuple[Polite, Net, list[float]]:
    net = Net(pages)
    waits: list[float] = []
    clock = [0.0]

    def sleep(s):
        waits.append(s)
        clock[0] += s

    return Polite(opener=net, sleep=sleep, clock=lambda: clock[0]), net, waits


# --- robots.txt and pacing -------------------------------------------------------------------------------------------


def test_robots_rules_are_obeyed_and_recorded():
    rules = b"User-agent: *\nDisallow: /private/\n"
    http, net, _ = polite({"https://ex.example/robots.txt": (200, rules), "https://ex.example/jobs": (200, {"ok": 1})})
    assert http.get("https://ex.example/private/list") is None  # disallowed: never requested
    assert http.get("https://ex.example/jobs") == {"ok": 1}
    assert [u for u, *_ in net.seen] == ["https://ex.example/robots.txt", "https://ex.example/jobs"]  # robots read once
    check = http.robots_check("https://ex.example/jobs").as_dict()
    assert check["ok"] and check["status"] == 200 and check["note"] == "rules read" and check["checkedAt"].endswith("Z")
    assert all(h.get("User-agent") == UA for _, _, h in net.seen)


def test_robots_that_name_only_other_bots_block_us():
    """api.smartrecruiters.com today: only LinkedInBot may read /v1/companies/, everyone else is disallowed."""
    rules = b"User-agent: LinkedInBot\nAllow: /v1/companies/\nUser-agent: *\nDisallow: /\n"
    url = "https://api.smartrecruiters.com/v1/companies/BoschGroup/postings?country=in"
    http, net, _ = polite({"https://api.smartrecruiters.com/robots.txt": (200, rules)})
    assert http.get(url) is None and len(net.seen) == 1


@pytest.mark.parametrize(
    ("answer", "ok"),
    [((404, b""), True), ((410, b""), True), ((403, b""), False), ((401, b""), False), ((500, b""), False),
     ((422, b""), False), (TimeoutError("slow"), False), (OSError("down"), False)],
)  # fmt: skip
def test_robots_missing_forbidden_or_unreadable(answer, ok):
    http, net, _ = polite({"https://ex.example/robots.txt": answer, "https://ex.example/jobs": (200, [1])})
    assert (http.get("https://ex.example/jobs") == [1]) is ok
    assert len(net.seen) == (2 if ok else 1)  # no robots answer we can trust: the list is never asked for
    assert http.robots_check("https://ex.example/jobs").ok is ok


def test_job_boards_are_never_opened():
    http, net, _ = polite({})
    for url in ("https://www.naukri.com/jobs-in-india", "https://in.indeed.com/jobs", "https://www.linkedin.com/jobs"):
        assert http.get(url) is None
    assert net.seen == []  # not even robots.txt


def test_pause_between_requests_and_403_leaves_the_host_alone():
    http, net, waits = polite({
        "https://ex.example/robots.txt": (404, b""), "https://ex.example/a": (200, {}), "https://ex.example/b": (429, b""),
        "https://ex.example/c": (200, {}), "https://other.example/robots.txt": (404, b""), "https://other.example/x": (200, {})})  # fmt: skip
    assert http.get("https://ex.example/a") == {}
    assert http.get("https://ex.example/b") is None  # 429: slow down
    assert http.get("https://ex.example/c") is None  # left alone for the rest of the run
    assert http.get("https://other.example/x") == {}  # other hosts carry on
    assert waits and all(abs(w - 3.0) < 1e-6 for w in waits)  # 3 s between two requests to one host
    assert "https://ex.example/c" not in [u for u, *_ in net.seen]


def test_post_sends_json():
    http, net, _ = polite({"https://t.wd3.myworkdayjobs.com/robots.txt": (404, b""),
                           "https://t.wd3.myworkdayjobs.com/wday/cxs/t/s/jobs": (200, {"total": 0})})  # fmt: skip
    assert http.get("https://t.wd3.myworkdayjobs.com/wday/cxs/t/s/jobs", data={"limit": 20}) == {"total": 0}
    assert net.seen[-1][1] == "POST" and net.seen[-1][2]["Content-type"] == "application/json"


# --- the readers, on saved samples of the real lists (1 Dec 2026, trimmed) -------------------------------------------


def test_amazon_sample_reads_india_jobs_with_city_and_page_text():
    rows, total = A.parse_amazon(sample("amazon_search.json"), "Amazon")
    assert total > 1000 and rows
    for r in rows:
        assert r["url"].startswith("https://www.amazon.jobs/en/jobs/") and r["company"] == "Amazon"
        assert r["location"].endswith(", India") and city_of(r["location"]) not in ("not stated", "Remote")
        assert len(r["page_text"]) >= 300 and "<br" not in r["page_text"]
        assert len(r["posted"]) == 10 and r["posted"][4] == "-"
        assert not col.refusal(col.CollectorJob.model_validate({**r, "apply_url": r["url"]}))  # nm7.si takes it


def test_amazon_skips_jobs_outside_india():
    data = sample("amazon_search.json")
    data["jobs"] = [{**data["jobs"][0], "country_code": "USA"}]
    assert A.parse_amazon(data, "Amazon")[0] == []


def test_workday_finds_the_india_filter_country_or_locations():
    country = A.workday_india_facet(sample("workday_first.json"))  # Jabil: a country filter
    assert country == {"Location_Country": ["c4f78be1a8f14da0ab49ce1162348a5e"]}
    places = A.workday_india_facet(sample("workday_first_locations.json"))  # Maersk: locations only
    assert list(places) == ["locations"] and len(places["locations"]) == 3  # the three Indian ones, not Algiers
    assert A.workday_india_facet({"facets": []}) is None


@pytest.mark.parametrize(
    ("fixture", "board"),
    [("workday_india.json", "maersk.wd3.myworkdayjobs.com/maersk/Maersk_Careers"),
     ("workday_india_jci.json", "jci.wd5.myworkdayjobs.com/jci/JCI")],
)  # fmt: skip
def test_workday_samples_read_indian_cities(fixture, board):
    host, _, site = A.workday_parts(board)
    rows, total = A.parse_workday(sample(fixture), "X", board, all_india=True)
    assert total > 100 and len(rows) == 3
    for r in rows:
        assert r["url"].startswith(f"https://{host}/en-US/{site}/job/") and r["system"] == "Workday"
        assert r["location"].endswith(", India") and city_of(r["location"]) not in ("not stated", "Remote")
        assert not col.refusal(col.CollectorJob.model_validate({**r, "apply_url": r["url"]}))


def test_plant_names_go_under_the_nearest_city():
    assert A.workday_place("Ranjangaon") == "Ranjangaon, Pune, India"
    assert city_of(A.workday_place("India, Haryana, Farukh Nagar, 122506")) == "Gurugram"
    assert A.workday_place("Pune-Maharashtra-India") == "Pune, Maharashtra, India"
    assert A.workday_place("India, Mumbai, 400083") == "Mumbai, India"


def test_workday_leaves_out_jobs_abroad_and_unknown_places():
    page = {"total": 4, "jobPostings": [
        {"title": "People Advisor", "externalPath": "/job/x/1", "locationsText": "United States of America, Indiana, Whitestown, 46052"},
        {"title": "Warehouse Associate", "externalPath": "/job/x/2", "locationsText": "India, Haryana, Farukh Nagar, 122506"},
        {"title": "Inventory Controller", "externalPath": "/job/x/3", "locationsText": "2 Locations"},
        {"title": "Box Truck Driver", "externalPath": "/job/x/4", "locationsText": "Somewhere"}]}  # fmt: skip
    rows, _ = A.parse_workday(page, "Maersk", "m.wd3.myworkdayjobs.com/m/S", all_india=True)
    assert [(r["title"], r["location"]) for r in rows] == [
        ("Warehouse Associate", "Haryana, Farukh Nagar, Gurugram, India"), ("Inventory Controller", "India"),
        ("Box Truck Driver", "Somewhere, India")]  # fmt: skip
    rows, _ = A.parse_workday(page, "Maersk", "m.wd3.myworkdayjobs.com/m/S", all_india=False)
    assert [r["title"] for r in rows] == ["Warehouse Associate"]  # without the India filter the others are unknown


def test_workday_job_page_fills_text_and_city_or_drops_the_job():
    detail = sample("workday_detail.json")
    row = {"location": "India", "page_text": "", "posted": ""}
    assert A.workday_detail(row, detail) is True
    assert len(row["page_text"]) >= 300 and "<p>" not in row["page_text"]
    assert row["location"] == "Pune, Maharashtra, India" and row["posted"] == "2026-12-01"
    plant = {"location": "India", "page_text": "", "posted": ""}
    assert A.workday_detail(plant, sample("workday_detail_plant.json")) and city_of(plant["location"]) == "Pune"
    abroad = {**detail, "jobPostingInfo": {**detail["jobPostingInfo"], "country": {"descriptor": "Singapore"}}}
    assert A.workday_detail({"location": "India", "page_text": ""}, abroad) is False


def test_fetch_walks_workday_pages_with_the_india_filter():
    board = "jabil.wd5.myworkdayjobs.com/jabil/Jabil_Careers"
    api = "https://jabil.wd5.myworkdayjobs.com/wday/cxs/jabil/Jabil_Careers"
    first, india, detail = sample("workday_first.json"), sample("workday_india.json"), sample("workday_detail.json")
    bodies = []

    def opener(req, timeout):
        if req.full_url.endswith("/robots.txt"):
            return 200, b"User-agent: *\nAllow: /Jabil_Careers/\nDisallow: /refreshFacet/\n"
        if req.full_url == f"{api}/jobs":
            body = json.loads(req.data)
            bodies.append(body)
            if not body["appliedFacets"]:
                return 200, json.dumps(first).encode()
            return 200, json.dumps({**india, "total": len(india["jobPostings"]) if body["offset"] == 0 else 0}).encode()
        return 200, json.dumps(detail).encode()

    http = Polite(opener=opener, sleep=lambda s: None)
    rows, info = A.fetch("workday", board, "Jabil", http, details=1)
    assert rows and info["pages"] == 1 and not info.get("error")
    assert bodies[0]["appliedFacets"] == {} and bodies[1]["appliedFacets"] == A.workday_india_facet(first)
    assert len(rows[0]["page_text"]) >= 300  # the first job's page was opened


def test_fetch_stops_when_robots_says_no():
    http = Polite(opener=Net({"https://www.amazon.jobs/robots.txt": (200, b"User-agent: *\nDisallow: /\n")}),
                  sleep=lambda s: None)  # fmt: skip
    rows, info = A.fetch("amazon", "india", "Amazon", http)
    assert rows == [] and info["error"] == "no answer"


# --- role families and cities ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("title", "family"),
    [("Warehouse Associate", "warehouse"), ("Inventory Controller", "warehouse"), ("Staff Nurse - ICU", "nurse"),
     ("ITI Fitter", "technician"), ("Field Service Engineer-Chennai", "technician"), ("Electrician", "electrician"),
     ("Delivery Executive", "delivery"), ("Data Entry Operator", "back_office"),
     ("Customer Experience Agent/Associate", "customer_support"), ("Territory Business Manager", "sales_executive"),
     ("Software Development Engineer II, AB ESI", "software_developer"), ("Legal Counsel", "other")],
)  # fmt: skip
def test_role_families(title, family):
    assert family_of(title) == family


@pytest.mark.parametrize(
    ("title", "it"),
    [("Applied Science Manager, Advertising Trust", True), ("Solutions Architect, AWS", True), ("IT Intern", True),
     ("Software Development Engineer II", True), ("Area Manager, Sort center", False), ("Compressor Service Engineer", False),
     ("Customer Experience Agent/Associate", False), ("Electrical Technican", False), ("Claims Manager", False)],
)  # fmt: skip
def test_it_jobs_are_left_out(title, it):
    assert is_it(title) is it


def test_summary_counts_by_family_and_city():
    rows = [{"title": "Warehouse Associate", "location": "Pune, India"},
            {"title": "Software Engineer", "location": "Bengaluru, Karnataka, India"},
            {"title": "Legal Counsel", "location": "India"}]  # fmt: skip
    s = summarise(rows)
    assert (s["india"], s["nonIt"], s["it"], s["other"]) == (3, 1, 1, 1)
    assert s["cities"] == {"Pune": 1, "not stated": 1}  # the non-IT jobs only
    assert "warehouse" not in IT and "software_developer" in IT


def test_registry_is_sane():
    keys = [s.key for s in pack.SOURCES]
    assert keys and len(keys) == len(set(keys))
    for s in pack.SOURCES:
        assert s.sector in pack.SECTORS and s.kind in ("workday", "amazon") and s.robots.startswith("1 Dec 2026")
        assert s.list_url.startswith("https://") and not any(b in s.list_url for b in col.BOARDS)


# --- the Admin switch -------------------------------------------------------------------------------------------------


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setattr(get_settings(), "job_ingest_key", KEY)
    return {"Authorization": f"Bearer {KEY}"}


def pack_job(src: str, n: int = 1) -> dict:
    return {"company": "Maersk", "title": f"Warehouse Associate {n}", "apply_url": f"https://maersk.wd3.myworkdayjobs.com/en-US/Maersk_Careers/job/India-Pune/W_{n}",
            "location": "Pune, India", "system": "Workday", "source_key": src}  # fmt: skip


async def test_pack_is_off_by_default_and_its_jobs_are_refused(client, key, db):
    src = pack.SOURCES[0].key
    r = await client.get("/api/jobs/collector/sources", headers=key)
    assert r.status_code == 200 and r.json()["on"] is False and src in r.json()["off"]
    assert all(not s["on"] for s in r.json()["sources"])
    out = (await client.post("/api/jobs/collector", json={"jobs": [pack_job(src)]}, headers=key)).json()
    assert out["rejectedBy"] == {"source_off": 1}
    # jobs of the main collector (no pack key) are not affected
    plain = {k: v for k, v in pack_job(src, 2).items() if k != "source_key"}
    out = (await client.post("/api/jobs/collector", json={"jobs": [plain], "dryRun": True}, headers=key)).json()
    assert out["rejected"] == 0
    assert (await client.get("/api/jobs/collector/sources")).status_code == 401  # the key is needed


async def test_admin_turns_the_pack_on_and_one_source_off(client, key, db, admin_client):
    a, b = pack.SOURCES[0].key, pack.SOURCES[1].key
    owner = await admin_client("owner")
    s = (await owner.get("/api/admin/settings")).json()["seek"]
    assert s["nonitSourcesOn"] is False and s["collectorSourcesOff"] == []
    assert [x["key"] for x in s["collectorSources"]] == [x.key for x in pack.SOURCES]
    r = await owner.put("/api/admin/settings", json={"seek": {"nonitSourcesOn": True, "collectorSourcesOff": [b]}})
    assert r.status_code == 200 and r.json()["seek"]["collectorSourcesOff"] == [b]
    got = (await client.get("/api/jobs/collector/sources", headers=key)).json()
    assert got["on"] is True and got["off"] == [b]
    out = (
        await client.post(
            "/api/jobs/collector", json={"jobs": [pack_job(a, 1), pack_job(b, 2)], "dryRun": True}, headers=key
        )
    ).json()
    assert [x["result"] for x in out["results"]] == ["review", "rejected"] and out["rejectedBy"] == {"source_off": 1}
    # unknown keys are refused; the change is in the audit log
    assert (
        await owner.put("/api/admin/settings", json={"seek": {"collectorSourcesOff": ["naukri"]}})
    ).status_code == 422
    from app.core.db import AUDIT_LOG

    assert await db[AUDIT_LOG].find_one({"action": "settings.changed", "data.seek.to.nonit_sources_on": True})


async def test_live_counts_per_source_for_admin(client, key, db, admin_client):
    a = pack.SOURCES[0].key
    owner = await admin_client("owner")
    await owner.put("/api/admin/settings", json={"seek": {"nonitSourcesOn": True}})
    out = (await client.post("/api/jobs/collector", json={"jobs": [pack_job(a)]}, headers=key)).json()
    assert out["review"] == 1  # no page text: waits for review
    from app.core.db import JOBS

    assert (await db[JOBS].find_one({"source": "collector"}))["collector"]["source_key"] == a
    by = {x["key"]: x for x in (await owner.get("/api/admin/jobs/collector/review")).json()["bySource"]}
    assert by[a]["review"] == 1 and by[a]["live"] == 0 and by[pack.SOURCES[1].key]["review"] == 0
