# ruff: noqa: E501  (dense test records)
"""Admin → Daily report → PageSpeed: parsing a saved PageSpeed Insights answer, the thresholds (perf < 85, CLS > 0.1)
and the alerts (Needs attention + one owner email per run), the Search Console-ready fetch checks (robots.txt for
Googlebot, sitemaps valid, the sitemap index lists them, title and canonical in the raw HTML), retention, the weekly
schedule, and admin-only access."""

import asyncio
import json
from datetime import timedelta
from pathlib import Path

import httpx
import pytest

from app.admin import pagespeed as ps
from app.core.config import get_settings
from app.core.db import AUDIT_LOG, JOBS, PAGESPEED_RUNS
from app.core.time import now
from tests.conftest import signup

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "psi_mobile_small.json").read_text())
BASE = "https://nm7.si"
GOOD = {
    "lighthouseResult": {
        "categories": {"performance": {"score": 0.93}, "accessibility": {"score": 1}, "seo": {"score": 1}},
        "audits": {"largest-contentful-paint": {"numericValue": 2100}, "cumulative-layout-shift": {"numericValue": 0.02},
                   "total-blocking-time": {"numericValue": 90}},
    }
}  # fmt: skip
ROBOTS = f"User-agent: *\nAllow: /\nDisallow: /me\nDisallow: /admin\n\nSitemap: {BASE}/sitemap.xml\nSitemap: {BASE}/sitemap-jobs.xml\n"
NS = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
SITEMAP = f"<?xml version='1.0'?><urlset {NS}><url><loc>{BASE}/</loc></url><url><loc>{BASE}/blog</loc></url><url><loc>{BASE}/blog/page/2</loc></url><url><loc>{BASE}/blog/first-job-tips</loc></url></urlset>"
JOBS_MAP = f"<?xml version='1.0'?><urlset {NS}><url><loc>{BASE}/jobs/python-dev-1</loc></url></urlset>"
INDEX = f"<?xml version='1.0'?><sitemapindex {NS}><sitemap><loc>{BASE}/sitemap.xml</loc></sitemap><sitemap><loc>{BASE}/sitemap-jobs.xml</loc></sitemap></sitemapindex>"
PAGE = '<html><head><title>Nm7 jobs</title><link rel="canonical" href="{url}" /></head><body></body></html>'
SHELL = '<html><head><meta charset="utf-8"></head><body><div id="root"></div></body></html>'


def transport(psi_status=200, index=True, calls=None, all_good=False):
    def handle(req: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(str(req.url))
        if req.url.host == "www.googleapis.com":
            if psi_status != 200:
                return httpx.Response(psi_status, json={"error": {"code": psi_status}})
            target = req.url.params["url"]
            assert req.url.params["strategy"] == "mobile"
            assert set(req.url.params.get_list("category")) == {"performance", "accessibility", "seo"}
            return httpx.Response(200, json=FIXTURE if target == f"{BASE}/blog" and not all_good else GOOD)
        path = req.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS)
        if path == "/sitemap.xml":
            return httpx.Response(200, text=SITEMAP)
        if path == "/sitemap-jobs.xml":
            return httpx.Response(200, text=JOBS_MAP)
        if path == "/sitemap-index.xml":
            return httpx.Response(200, text=INDEX) if index else httpx.Response(404, text="no")
        if path.startswith("/jobs/") and not all_good:
            return httpx.Response(200, text=SHELL)  # the 2 KB app shell: no title, no canonical
        return httpx.Response(200, text=PAGE.format(url=str(req.url)))

    return httpx.MockTransport(handle)


@pytest.fixture
def mock(monkeypatch):
    def use(**kw):
        client = httpx.AsyncClient(transport=transport(**kw))
        monkeypatch.setattr(ps, "HTTP_CLIENT", client)
        return client

    return use


async def live_job(db, slug="python-dev-1"):
    await db[JOBS].insert_one({"_id": "j1", "slug": slug, "title": "Python dev", "status": "active", "demo": False,
                               "closes_at": None, "created_at": now(), "updated_at": now()})  # fmt: skip


# --- parsing and thresholds ------------------------------------------------------------------------------------------


def test_parse_the_saved_psi_answer():
    assert ps.parse_psi(FIXTURE) == {
        "perf": 75,
        "seo": 100,
        "a11y": 100,
        "lcpMs": 3712,
        "tbtMs": 152,
        "cls": 0.446,
        "inpMs": 180,
    }
    assert ps.parse_psi({}) == dict.fromkeys(("perf", "seo", "a11y", "lcpMs", "tbtMs", "cls", "inpMs"))
    no_field = {**FIXTURE, "loadingExperience": {}}
    assert ps.parse_psi(no_field)["inpMs"] is None  # INP only exists for real-user (field) data


def test_thresholds():
    p = {"label": "Blog"}
    assert ps.page_flags({**p, "perf": 85, "cls": 0.1}) == []
    assert ps.page_flags({**p, "perf": 84, "cls": 0.02}) == ["PageSpeed: Blog scored 84 on mobile (below 85)."]
    assert ps.page_flags({**p, "perf": 92, "cls": 0.101}) == [
        "PageSpeed: Blog layout shift (CLS) is 0.101 (above 0.1)."
    ]
    assert len(ps.page_flags({**p, "perf": 75, "cls": 0.446})) == 2
    assert ps.page_flags({**p, "perf": None, "cls": None}) == []
    assert "could not measure" in ps.page_flags({**p, "error": "Google answered 500"})[0]
    run = {"done_at": now(), "pages": [{"key": "blog", **p, "perf": 75, "cls": 0.446}, {"key": "home", "label": "Home", "perf": 95, "cls": 0}],
           "checks": [{"key": "robots", "label": "robots ok", "ok": True}, {"key": "title_job", "label": "A live job has a title in the raw HTML", "ok": False, "detail": ""}]}  # fmt: skip
    keys = [a["key"] for a in ps.alerts(run)]
    assert keys == ["psi_blog_0", "psi_blog_1", "seo_title_job"]
    assert {a["level"] for a in ps.alerts(run)} == {"warn"}
    assert ps.alerts({**run, "done_at": None}) == []  # a run still going flags nothing yet


def test_robots_rules_for_googlebot():
    rules, maps = ps.parse_robots(ROBOTS)
    assert maps == [f"{BASE}/sitemap.xml", f"{BASE}/sitemap-jobs.xml"]
    assert ps.googlebot_allowed(rules, f"{BASE}/jobs/x") and ps.googlebot_allowed(rules, f"{BASE}/")
    assert not ps.googlebot_allowed(rules, f"{BASE}/me/simple")
    # longest match wins, not the first line ("Allow: /" first must not hide "Disallow: /jobs")
    rules, _ = ps.parse_robots("User-agent: *\nAllow: /\nDisallow: /jobs\nDisallow: /company$\n")
    assert not ps.googlebot_allowed(rules, f"{BASE}/jobs/a")
    assert not ps.googlebot_allowed(rules, f"{BASE}/company") and ps.googlebot_allowed(rules, f"{BASE}/companyx")
    # a Googlebot group beats the * group
    rules, _ = ps.parse_robots("User-agent: *\nDisallow: /\n\nUser-agent: Googlebot\nAllow: /\n")
    assert ps.googlebot_allowed(rules, f"{BASE}/blog")


def test_sitemap_title_canonical_helpers():
    assert ps.sitemap_info(SITEMAP)[:3] == (True, "4 URLs", "urlset")
    assert ps.sitemap_info(INDEX)[2] == "sitemapindex"
    assert ps.sitemap_ok("<html>oops")[0] is False and ps.sitemap_ok("<feed/>") == (False, "unexpected root <feed>")
    assert ps.sitemap_ok(f"<urlset {NS}></urlset>") == (False, "no URLs listed")
    assert ps.blog_post_from_sitemap(SITEMAP, BASE) == f"{BASE}/blog/first-job-tips"
    assert ps.html_checks(PAGE.format(url=f"{BASE}/")) == (True, f"{BASE}/")
    assert ps.html_checks(SHELL) == (False, None)
    assert ps.html_checks("<title>  </title>") == (False, None)
    maps = [f"{BASE}/sitemap.xml", f"{BASE}/sitemap-jobs.xml", f"{BASE}/sitemap-salaries.xml"]
    c = ps.index_check(maps, {f"{BASE}/sitemap-index.xml": maps[:2]})
    assert c["ok"] is False and "sitemap-salaries.xml" in c["detail"]
    assert ps.index_check(maps, {f"{BASE}/sitemap.xml": maps[1:]})["ok"] is True  # sitemap.xml is itself the index
    assert ps.index_check(maps, {})["detail"] == "no sitemap index found"


# --- a whole run ---------------------------------------------------------------------------------------------------


async def test_a_run_measures_six_pages_checks_and_alerts(db, mock, outbox, admin_client):
    await admin_client("owner")
    await live_job(db)
    mock()
    rid = await ps.run(db, "admin", mailer=outbox)
    r = await db[PAGESPEED_RUNS].find_one({"_id": rid})
    assert r["done_at"] and [p["key"] for p in r["pages"]] == ["home", "jobs", "job", "blog", "post", "companies"]
    by = {p["key"]: p for p in r["pages"]}
    assert by["job"]["url"] == f"{BASE}/jobs/python-dev-1"  # picked from the live jobs: never a 404
    assert by["post"]["url"] == f"{BASE}/blog/first-job-tips"
    assert by["blog"]["perf"] == 75 and by["blog"]["cls"] == 0.446 and by["home"]["perf"] == 93
    checks = {c["key"]: c for c in r["checks"]}
    assert checks["robots"]["ok"] and checks["sitemap_sitemap.xml"]["ok"] and checks["sitemap_sitemap-jobs.xml"]["ok"]
    assert checks["sitemap_index"]["ok"] and checks["sitemap_index"]["url"].endswith("/sitemap-index.xml")
    assert checks["title_home"]["ok"] and checks["canonical_home"]["ok"]
    assert not checks["title_job"]["ok"] and not checks["canonical_job"]["ok"]  # the app shell has neither
    # flags: blog perf + blog CLS + job title + job canonical; one email to the owner
    assert r["flags"] == 4 and r["emailed"] == 1
    mail = [m for m in outbox.sent if "PageSpeed" in m.subject]
    assert len(mail) == 1 and "Blog scored 75" in mail[0].text and "PAGESPEED" not in mail[0].text
    v = await ps.view(db)
    assert (
        v["latest"]["id"] == rid
        and v["trend"]["blog"][-1]["perf"] == 75
        and v["limits"] == {"perfMin": 85, "clsMax": 0.1}
    )
    assert v["running"] is False and v["keySet"] is False


async def test_flags_show_in_the_daily_report(db, mock, outbox, admin_client):
    owner = await admin_client("owner")
    await live_job(db)
    mock(index=False)
    await ps.run(db, "weekly", mailer=outbox)
    d = (await owner.get("/api/admin/daily-report")).json()
    keys = {a["key"] for a in d["attention"]}
    assert {"psi_blog_0", "psi_blog_1", "seo_sitemap_index", "seo_title_job"} <= keys
    assert d["pagespeed"]["latest"]["pages"][3]["flags"]


async def test_no_flags_no_email(db, mock, outbox, admin_client):
    await admin_client("owner")
    await live_job(db)
    mock(all_good=True)
    rid = await ps.run(db, "weekly", mailer=outbox)
    r = await db[PAGESPEED_RUNS].find_one({"_id": rid})
    assert r["flags"] == 0 and "emailed" not in r and not [m for m in outbox.sent if "PageSpeed" in m.subject]
    assert await ps.latest_alerts(db) == []


async def test_quota_errors_are_kept_and_retried_a_day_later(db, mock, outbox, monkeypatch):
    monkeypatch.setattr(get_settings(), "pagespeed_api_key", "test-key-not-real")
    calls: list[str] = []
    monkeypatch.setattr(ps, "HTTP_CLIENT", httpx.AsyncClient(transport=transport(psi_status=429, calls=calls)))
    rid = await ps.run(db, "weekly", mailer=outbox)
    r = await db[PAGESPEED_RUNS].find_one({"_id": rid})
    psi = [c for c in calls if "googleapis" in c]
    assert psi and all("key=test-key-not-real" in c for c in psi)  # the key goes to Google only
    assert not any("test-key-not-real" in c for c in calls if "googleapis" not in c)
    assert all("quota" in p["error"] for p in r["pages"] if p.get("url"))
    assert "test-key-not-real" not in json.dumps(await ps.view(db))
    assert not await ps.due(db)
    await db[PAGESPEED_RUNS].update_one({"_id": rid}, {"$set": {"started_at": now() - timedelta(hours=25)}})
    assert await ps.due(db)  # every page failed: try again after a day, not a week


async def test_retention_keeps_the_last_26_runs(db):
    t = now()
    await db[PAGESPEED_RUNS].insert_many(
        [{"_id": f"r{i}", "started_at": t - timedelta(days=7 * i), "done_at": t, "pages": []} for i in range(30)]
    )
    assert await ps.prune(db) == 4
    assert await db[PAGESPEED_RUNS].count_documents({}) == ps.KEEP_RUNS == 26
    assert not await db[PAGESPEED_RUNS].find_one({"_id": "r29"}) and await db[PAGESPEED_RUNS].find_one({"_id": "r0"})


async def test_weekly_schedule(db, mock, monkeypatch, outbox):
    monkeypatch.setattr(ps, "get_mailer", lambda: outbox)
    assert await ps.weekly_if_due(db) == 0  # tests and dev never call Google without a mock client
    mock()
    monkeypatch.setattr(get_settings(), "pagespeed_weekly", False)
    assert await ps.weekly_if_due(db) == 0
    monkeypatch.setattr(get_settings(), "pagespeed_weekly", True)
    assert await ps.weekly_if_due(db) == 1
    await asyncio.gather(*ps.TASKS)
    assert await db[PAGESPEED_RUNS].count_documents({"by": "weekly", "done_at": {"$ne": None}}) == 1
    assert await ps.weekly_if_due(db) == 0  # done this week
    await db[PAGESPEED_RUNS].update_many({}, {"$set": {"started_at": now() - timedelta(days=8)}})
    assert await ps.due(db)


async def test_one_run_at_a_time(db, mock, outbox):
    from app.automation import take_lease

    mock()
    assert await take_lease(db, ps.LEASE, ps.LEASE_FOR)
    assert await ps.run(db, "admin", mailer=outbox) is None
    assert await db[PAGESPEED_RUNS].count_documents({}) == 0


# --- admin only ------------------------------------------------------------------------------------------------------


async def test_admin_only(client, make_client, outbox, db, admin_client, mock, monkeypatch):
    assert (await client.get("/api/admin/daily-report/pagespeed")).status_code in (401, 403)
    assert (await client.post("/api/admin/daily-report/pagespeed/run")).status_code in (401, 403)
    user = make_client()
    await signup(user, outbox, email="seeker@example.com")
    assert (await user.get("/api/admin/daily-report/pagespeed")).status_code == 403
    assert (await user.post("/api/admin/daily-report/pagespeed/run")).status_code == 403
    assert (await user.get("/api/admin/daily-report")).status_code == 403
    assert await db[PAGESPEED_RUNS].count_documents({}) == 0

    mock()
    monkeypatch.setattr(ps, "get_mailer", lambda: outbox)
    owner = await admin_client("owner")
    r = await owner.get("/api/admin/daily-report/pagespeed")
    assert r.status_code == 200 and r.json()["latest"] is None
    r = await owner.post("/api/admin/daily-report/pagespeed/run")
    assert r.status_code == 200 and r.json() == {"started": True}
    await asyncio.gather(*ps.TASKS)
    assert await db[AUDIT_LOG].find_one({"action": "pagespeed.run"})
    assert (await owner.get("/api/admin/daily-report/pagespeed")).json()["latest"]["by"] == "admin"
    from app.automation import take_lease

    assert await take_lease(db, ps.LEASE, ps.LEASE_FOR)  # a run going: a second press is refused
    r = await owner.post("/api/admin/daily-report/pagespeed/run")
    assert r.status_code == 409 and r.json()["error"]["code"] == "busy"
