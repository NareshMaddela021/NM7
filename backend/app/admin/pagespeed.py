# ruff: noqa: E501  (dense response shapes)
"""Admin → Daily report → PageSpeed and Search Console checks (docs/admin/daily-report.md).

Once a week the automation pass starts a background run that:
- asks Google PageSpeed Insights (API v5, mobile) about 6 key pages: home, /jobs, one live job (picked from the same
  live-jobs query the public /api/jobs uses, so it never 404s), /blog, one blog post (the first post in the blog
  sitemap) and /for-companies. PAGESPEED_API_KEY is optional (it only raises Google's daily quota). One page at a time.
- keeps performance, LCP, CLS, TBT (lab), INP (real users, when Google has field data), SEO and accessibility.
- does simple "Search Console-ready" fetch checks: each sitemap in robots.txt answers and is valid XML with at least
  one <loc>; the sitemap index (sitemap.xml as an index, or /sitemap-index.xml) lists every sitemap in robots.txt;
  robots.txt lets Googlebot fetch every key page; and each key page's raw HTML (before any JavaScript) has a <title>
  and a canonical link.
- flags performance below 85 or CLS above 0.1, and every failed check, in "Needs attention" on the Daily report, and
  emails the Owner admins once per run when something is flagged.

Runs are kept for half a year (the last KEEP_RUNS). Why here and not a GitHub Action: the scheduler, the admin alert
path (Needs attention + owner email) and the storage already live in the API, so no new secret or ingest endpoint.

  GET  /api/admin/daily-report/pagespeed       the latest run, the trend per page, the limits
  POST /api/admin/daily-report/pagespeed/run   measure now (in the background; one run at a time)
"""

import asyncio
import logging
import re
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.admin.deps import AdminAuth
from app.audit import audit
from app.core.config import get_settings
from app.core.db import DB, JOBS, LOCKS, PAGESPEED_RUNS
from app.core.email import Email, Mailer, get_mailer, send_safely
from app.core.errors import ApiError
from app.core.time import now
from app.jobs.public import live_filter

log = logging.getLogger("nm7.pagespeed")
router = APIRouter(prefix="/api/admin/daily-report/pagespeed", tags=["admin"])

PSI_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
PERF_MIN = 85  # performance score below this: flagged
CLS_MAX = 0.1  # layout shift above this: flagged
EVERY = timedelta(days=7)
RETRY = timedelta(days=1)  # a run where every page failed (quota, Google down) is tried again a day later
KEEP_RUNS = 26  # about half a year of weekly runs
TREND = 12  # runs shown in the trend
LEASE = "pagespeed"
LEASE_FOR = timedelta(minutes=30)
PSI_TIMEOUT = 120  # seconds: a PageSpeed run takes 20-60 s
FETCH_TIMEOUT = 20
UA = "Mozilla/5.0 (compatible; Nm7-monitor/1.0)"
HTTP_CLIENT: httpx.AsyncClient | None = None  # tests put a mock transport here
TASKS: set[asyncio.Task] = set()  # background runs (kept so they aren't garbage-collected mid-run)

# key, label, path (None: picked at run time)
PAGES: tuple[tuple[str, str, str | None], ...] = (
    ("home", "Home", "/"),
    ("jobs", "Jobs", "/jobs"),
    ("job", "A live job", None),
    ("blog", "Blog", "/blog"),
    ("post", "A blog post", None),
    ("companies", "For companies", "/for-companies"),
)
LABELS = {k: label for k, label, _ in PAGES}
METRICS = ("perf", "lcpMs", "cls", "tbtMs", "inpMs", "seo", "a11y")


def site() -> str:
    return get_settings().site_url.rstrip("/")


# --- parsing --------------------------------------------------------------------------------------------------------


def _score(cats: dict[str, Any], key: str) -> int | None:
    s = (cats.get(key) or {}).get("score")
    return round(float(s) * 100) if isinstance(s, int | float) else None


def _num(audits: dict[str, Any], key: str) -> float | None:
    v = (audits.get(key) or {}).get("numericValue")
    return float(v) if isinstance(v, int | float) else None


def parse_psi(data: dict[str, Any]) -> dict[str, Any]:
    """A PageSpeed Insights v5 answer → the numbers we keep. Lab numbers from Lighthouse; INP only exists for real
    users (Chrome UX Report field data), so it is None when Google has no field data for the page."""
    lh = data.get("lighthouseResult") or {}
    cats, audits = lh.get("categories") or {}, lh.get("audits") or {}
    field = ((data.get("loadingExperience") or {}).get("metrics") or {}).get("INTERACTION_TO_NEXT_PAINT") or {}
    lcp, tbt, cls = (
        _num(audits, "largest-contentful-paint"),
        _num(audits, "total-blocking-time"),
        _num(audits, "cumulative-layout-shift"),
    )
    inp = field.get("percentile")
    return {
        "perf": _score(cats, "performance"), "seo": _score(cats, "seo"), "a11y": _score(cats, "accessibility"),
        "lcpMs": round(lcp) if lcp is not None else None, "tbtMs": round(tbt) if tbt is not None else None,
        "cls": round(cls, 3) if cls is not None else None, "inpMs": int(inp) if isinstance(inp, int | float) else None,
    }  # fmt: skip


def page_flags(p: dict[str, Any]) -> list[str]:
    """What is wrong with one page's numbers (empty: fine)."""
    out = []
    if p.get("error"):
        out.append(f"PageSpeed could not measure {p['label']}: {p['error']}.")
        return out
    if p.get("perf") is not None and p["perf"] < PERF_MIN:
        out.append(f"PageSpeed: {p['label']} scored {p['perf']} on mobile (below {PERF_MIN}).")
    if p.get("cls") is not None and p["cls"] > CLS_MAX:
        out.append(f"PageSpeed: {p['label']} layout shift (CLS) is {p['cls']:g} (above {CLS_MAX:g}).")
    return out


def alerts(run: dict[str, Any] | None) -> list[dict[str, Any]]:
    """The run's "Needs attention" items: low performance, high CLS, failed Search Console checks."""
    if not run or not run.get("done_at"):
        return []
    out: list[dict[str, Any]] = []
    for p in run.get("pages") or []:
        for i, text in enumerate(page_flags(p)):
            out.append(
                {"key": f"psi_{p['key']}_{i}", "level": "warn", "text": text, "link": "/admin/daily-report#dr-psi-h"}
            )
    for c in run.get("checks") or []:
        if not c.get("ok"):
            out.append({"key": f"seo_{c['key']}", "level": "warn", "text": f"Search Console check failed: {c['label']}{' — ' + c['detail'] if c.get('detail') else ''}.",
                        "link": "/admin/daily-report#dr-psi-h"})  # fmt: skip
    return out


# --- fetching -------------------------------------------------------------------------------------------------------


async def measure(client: httpx.AsyncClient, url: str) -> dict[str, Any]:
    """One PageSpeed Insights call (mobile). Never raises: a failure comes back as {"error": ...}. The API key is
    sent only to Google and never logged."""
    params: list[tuple[str, str]] = [("url", url), ("strategy", "mobile")]
    params += [("category", c) for c in ("performance", "accessibility", "seo")]
    key = get_settings().pagespeed_api_key
    if key:
        params.append(("key", key))
    try:
        r = await client.get(PSI_URL, params=params, timeout=PSI_TIMEOUT)
    except httpx.HTTPError as e:
        log.warning("pagespeed: request failed for %s: %s", url, type(e).__name__)
        return {"error": f"request failed ({type(e).__name__})"}
    if r.status_code != 200:
        msg = (
            "daily quota used up (set PAGESPEED_API_KEY)"
            if r.status_code == 429
            else f"Google answered {r.status_code}"
        )
        log.warning("pagespeed: %s for %s", r.status_code, url)
        return {"error": msg}
    try:
        return parse_psi(r.json())
    except ValueError:
        return {"error": "Google sent an answer that is not JSON"}


async def _get(client: httpx.AsyncClient, url: str) -> httpx.Response | None:
    try:
        return await client.get(url, headers={"User-Agent": UA}, timeout=FETCH_TIMEOUT, follow_redirects=True)
    except httpx.HTTPError as e:
        log.warning("pagespeed: fetch failed for %s: %s", url, type(e).__name__)
        return None


LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def blog_post_from_sitemap(xml: str, base: str) -> str | None:
    """The first blog article URL in a sitemap (not /blog itself, a page or a category)."""
    for u in LOC.findall(xml or ""):
        m = re.fullmatch(re.escape(base) + r"/blog/([a-z0-9-]+)/?", u)
        if m and m.group(1) not in ("page", "category"):
            return u
    return None


async def pick_job(db: AsyncDatabase) -> str | None:
    """A live job's path, from the same "anyone may see it" query as the public jobs API (never a 404)."""
    j = await db[JOBS].find_one(live_filter(), {"slug": 1}, sort=[("created_at", DESCENDING)])
    return f"/jobs/{j['slug']}" if j and j.get("slug") else None


async def pages_to_measure(db: AsyncDatabase, client: httpx.AsyncClient) -> list[dict[str, Any]]:
    base = site()
    post = None
    r = await _get(client, f"{base}/sitemap.xml")
    if r is not None and r.status_code == 200:
        post = blog_post_from_sitemap(r.text, base)
    job = await pick_job(db)
    out = []
    for key, label, path in PAGES:
        if key == "job":
            url = f"{base}{job}" if job else None
        elif key == "post":
            url = post
        else:
            url = f"{base}{path}"
        out.append({"key": key, "label": label, "url": url, **({} if url else {"error": "no page found to measure"})})
    return out


TITLE = re.compile(r"<title[^>]*>\s*([^<]*?)\s*</title>", re.I | re.S)
CANON = re.compile(r"<link\b[^>]*\brel=[\"']?canonical[\"']?[^>]*>", re.I)


def html_checks(html: str) -> tuple[bool, str | None]:
    """(has a non-empty <title>, the canonical link's href or None) in the raw HTML, before any JavaScript runs."""
    t = TITLE.search(html or "")
    c = CANON.search(html or "")
    href = re.search(r"\bhref=[\"']?([^\"'\s>]+)", c.group(0)) if c else None
    return bool(t and t.group(1).strip()), (href.group(1) if href else None)


def parse_robots(text: str) -> tuple[list[tuple[bool, str]], list[str]]:
    """robots.txt → (the rules Googlebot follows: (allow, pattern)), the Sitemap URLs). Googlebot uses its own group
    when there is one, else the "*" group."""
    groups: dict[str, list[tuple[bool, str]]] = {}
    maps: list[str] = []
    agents: list[str] = []
    in_rules = False
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        field, value = (x.strip() for x in line.split(":", 1))
        field = field.lower()
        if field == "sitemap":
            maps.append(value)
        elif field == "user-agent":
            if in_rules:
                agents, in_rules = [], False
            agents.append(value.lower())
            for a in agents:
                groups.setdefault(a, [])
        elif field in ("allow", "disallow"):
            in_rules = True
            for a in agents:
                if value:
                    groups.setdefault(a, []).append((field == "allow", value))
    rules = next((v for k, v in groups.items() if k != "*" and "googlebot" in k), None)
    return (rules if rules is not None else groups.get("*", [])), maps


def _matches(pattern: str, path: str) -> bool:
    rx = "".join(".*" if ch == "*" else re.escape(ch) for ch in pattern.rstrip("$"))
    return re.match(rx + ("$" if pattern.endswith("$") else ""), path) is not None


def googlebot_allowed(rules: list[tuple[bool, str]], url: str) -> bool:
    """Google's rule: the longest matching pattern wins; Allow wins a tie; no match means allowed."""
    u = urlsplit(url)
    path = (u.path or "/") + (f"?{u.query}" if u.query else "")
    best: tuple[int, bool] | None = None
    for allow, pat in rules:
        if _matches(pat, path):
            cand = (len(pat), allow)
            if best is None or cand > best:
                best = cand
    return best is None or best[1]


def sitemap_info(text: str) -> tuple[bool, str, str, list[str]]:
    """A sitemap's XML → (valid with at least one <loc>, a short note, its root tag, the <loc> URLs)."""
    try:
        root = ET.fromstring(text.encode() if isinstance(text, str) else text)
    except ET.ParseError:
        return False, "not valid XML", "", []
    tag = root.tag.rsplit("}", 1)[-1]
    if tag not in ("urlset", "sitemapindex"):
        return False, f"unexpected root <{tag}>", tag, []
    locs = [(e.text or "").strip() for e in root.iter() if e.tag.rsplit("}", 1)[-1] == "loc" and (e.text or "").strip()]
    n = len(locs)
    return (n > 0, f"{n:,} URL{'' if n == 1 else 's'}" if n else "no URLs listed", tag, locs)


def sitemap_ok(text: str) -> tuple[bool, str]:
    ok, detail, _, _ = sitemap_info(text)
    return ok, detail


def index_check(maps: list[str], indexes: dict[str, list[str]]) -> dict[str, Any]:
    """The sitemap index (sitemap.xml as an index, or /sitemap-index.xml) lists every other sitemap in robots.txt."""
    label = "The sitemap index lists every sitemap in robots.txt"
    if not indexes:
        return {"key": "sitemap_index", "label": label, "ok": False, "detail": "no sitemap index found"}
    url, locs = next(iter(indexes.items()))
    have = {u.rstrip("/") for u in locs}
    missing = [m.rsplit("/", 1)[-1] for m in maps if m.rstrip("/") != url.rstrip("/") and m.rstrip("/") not in have]
    name = url.rsplit("/", 1)[-1]
    return {"key": "sitemap_index", "label": label, "ok": not missing, "url": url,
            "detail": f"{name} is missing {', '.join(missing)}" if missing else f"{name} lists them all"}  # fmt: skip


async def seo_checks(client: httpx.AsyncClient, pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Simple fetch checks that Search Console cares about."""
    base = site()
    checks: list[dict[str, Any]] = []
    r = await _get(client, f"{base}/robots.txt")
    robots_ok = r is not None and r.status_code == 200
    rules, maps = parse_robots(r.text if robots_ok else "")
    blocked = [p["label"] for p in pages if p.get("url") and robots_ok and not googlebot_allowed(rules, p["url"])]
    checks.append({"key": "robots", "label": "robots.txt lets Googlebot fetch the key pages", "ok": robots_ok and not blocked,
                   "detail": "robots.txt did not answer" if not robots_ok else (f"blocked: {', '.join(blocked)}" if blocked else "")})  # fmt: skip
    indexes: dict[str, list[str]] = {}  # sitemap index URL → the sitemaps it lists
    for u in maps or [f"{base}/sitemap.xml"]:
        name = u.rsplit("/", 1)[-1] or u
        s = await _get(client, u)
        if s is None or s.status_code != 200:
            ok, detail = False, "did not answer" if s is None else f"answered {s.status_code}"
        else:
            ok, detail, tag, locs = sitemap_info(s.text)
            if ok and tag == "sitemapindex":
                indexes[u] = locs
        checks.append(
            {
                "key": f"sitemap_{name}",
                "label": f"Sitemap {name} is reachable and valid",
                "ok": ok,
                "detail": detail,
                "url": u,
            }
        )
    if not indexes:  # robots.txt may list only the children: look for the index at its usual address
        u = f"{base}/sitemap-index.xml"
        s = await _get(client, u)
        if s is not None and s.status_code == 200:
            ok, _, tag, locs = sitemap_info(s.text)
            if ok and tag == "sitemapindex":
                indexes[u] = locs
    checks.append(index_check(maps or [f"{base}/sitemap.xml"], indexes))
    for p in pages:
        if not p.get("url"):
            continue
        h = await _get(client, p["url"])
        if h is None or h.status_code != 200:
            why = "did not answer" if h is None else f"answered {h.status_code}"
            checks.append(
                {
                    "key": f"title_{p['key']}",
                    "label": f"{p['label']} has a title in the raw HTML",
                    "ok": False,
                    "detail": why,
                }
            )
            checks.append(
                {
                    "key": f"canonical_{p['key']}",
                    "label": f"{p['label']} has a canonical link",
                    "ok": False,
                    "detail": why,
                }
            )
            continue
        has_title, canon = html_checks(h.text)
        other = canon and canon.rstrip("/") != p["url"].rstrip("/")  # shown, not failed: the app may fix it with JS
        checks.append(
            {
                "key": f"title_{p['key']}",
                "label": f"{p['label']} has a title in the raw HTML",
                "ok": has_title,
                "detail": "",
            }
        )
        checks.append(
            {
                "key": f"canonical_{p['key']}",
                "label": f"{p['label']} has a canonical link",
                "ok": bool(canon),
                "detail": f"points to {canon}" if other else "",
            }
        )
    return checks


# --- the run --------------------------------------------------------------------------------------------------------


async def _owners_email(db: AsyncDatabase, items: list[dict[str, Any]], mailer: Mailer) -> int:
    from app.admin.daily import _owners

    lines = [i["text"] for i in items]
    text = "\n".join(["Nm7 weekly PageSpeed and Search Console check found:", *[f"- {x}" for x in lines], "",
                      f"Details: {site()}/admin/daily-report"])  # fmt: skip
    html = (
        "<p>Nm7 weekly PageSpeed and Search Console check found:</p><ul>"
        + "".join(f"<li>{x.replace('<', '&lt;')}</li>" for x in lines)
        + f'</ul><p><a href="{site()}/admin/daily-report">Open the Daily report</a></p>'
    )
    sent = 0
    for email, name in await _owners(db):
        sent += await send_safely(mailer, Email(email, name, f"Nm7 PageSpeed: {len(items)} to check", text, html))
    return sent


async def run(
    db: AsyncDatabase, by: str = "weekly", mailer: Mailer | None = None, t: datetime | None = None
) -> str | None:
    """One whole run (6 pages + the checks). → the run id, or None when another run holds the lease."""
    from app.automation import release_lease, take_lease

    if not await take_lease(db, LEASE, LEASE_FOR):
        return None
    rid = uuid.uuid4().hex[:12]
    client = HTTP_CLIENT or httpx.AsyncClient()
    try:
        t = t or now()
        await db[PAGESPEED_RUNS].insert_one(
            {"_id": rid, "started_at": t, "by": by, "pages": [], "checks": [], "done_at": None}
        )
        pages = await pages_to_measure(db, client)
        await db[PAGESPEED_RUNS].update_one({"_id": rid}, {"$set": {"pages": pages}})
        for i, p in enumerate(pages):
            if p.get("url"):
                p.update(await measure(client, p["url"]))
                await db[PAGESPEED_RUNS].update_one({"_id": rid}, {"$set": {f"pages.{i}": p}})
        checks = await seo_checks(client, pages)
        doc = {"pages": pages, "checks": checks, "done_at": now()}
        items = alerts({**doc, "_id": rid})
        doc["flags"] = len(items)
        await db[PAGESPEED_RUNS].update_one({"_id": rid}, {"$set": doc})
        if items:
            doc["emailed"] = await _owners_email(db, items, mailer or get_mailer())
            await db[PAGESPEED_RUNS].update_one({"_id": rid}, {"$set": {"emailed": doc["emailed"]}})
        await prune(db)
        return rid
    except Exception:  # noqa: BLE001  (the next weekly run tries again)
        log.exception("pagespeed run failed")
        await db[PAGESPEED_RUNS].update_one({"_id": rid}, {"$set": {"done_at": now(), "failed": True}})
        return rid
    finally:
        if HTTP_CLIENT is None:
            await client.aclose()
        await release_lease(db, LEASE)


async def prune(db: AsyncDatabase) -> int:
    """Keep the last KEEP_RUNS runs (about half a year)."""
    old = [
        d["_id"] async for d in db[PAGESPEED_RUNS].find({}, {"_id": 1}).sort("started_at", DESCENDING).skip(KEEP_RUNS)
    ]
    if not old:
        return 0
    return (await db[PAGESPEED_RUNS].delete_many({"_id": {"$in": old}})).deleted_count


async def running(db: AsyncDatabase) -> bool:
    lock = await db[LOCKS].find_one({"_id": LEASE}) or {}
    return bool(lock.get("until") and lock["until"] > now())


def start(db: AsyncDatabase, by: str) -> asyncio.Task:
    task = asyncio.create_task(run(db, by))
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)
    return task


def _all_failed(r: dict[str, Any]) -> bool:
    ps = r.get("pages") or []
    return bool(r.get("failed")) or (bool(ps) and all(p.get("error") for p in ps))


async def due(db: AsyncDatabase, t: datetime | None = None) -> bool:
    t = t or now()
    last = await db[PAGESPEED_RUNS].find_one({}, sort=[("started_at", DESCENDING)])
    if not last:
        return True
    gap = RETRY if last.get("done_at") and _all_failed(last) else EVERY
    return last["started_at"] <= t - gap


async def weekly_if_due(db: AsyncDatabase, t: datetime | None = None) -> int:
    """Automation: start the weekly run in the background when it is due. → 1 when started. Only on the live server
    (dev and test never call Google unless a test hands in a mock client)."""
    s = get_settings()
    if not s.pagespeed_weekly or (s.app_env != "prod" and HTTP_CLIENT is None):
        return 0
    if await running(db) or not await due(db, t):
        return 0
    start(db, "weekly")
    return 1


# --- the view -------------------------------------------------------------------------------------------------------


def _ms(dt: datetime | None) -> int | None:
    return int(dt.timestamp() * 1000) if dt else None


def _run_out(r: dict[str, Any] | None) -> dict[str, Any] | None:
    if not r:
        return None
    pages = [{**{k: p.get(k) for k in ("key", "label", "url", "error", *METRICS)}, "flags": page_flags(p) if r.get("done_at") else []}
             for p in r.get("pages") or []]  # fmt: skip
    return {"id": r["_id"], "by": r.get("by"), "startedAt": _ms(r.get("started_at")), "doneAt": _ms(r.get("done_at")),
            "failed": bool(r.get("failed")), "pages": pages, "checks": r.get("checks") or []}  # fmt: skip


async def view(db: AsyncDatabase) -> dict[str, Any]:
    """The latest finished run (or the one in progress), the trend per page (oldest first) and the limits."""
    runs = [r async for r in db[PAGESPEED_RUNS].find({}).sort("started_at", DESCENDING).limit(TREND)]
    done = [r for r in runs if r.get("done_at")]
    latest = done[0] if done else None
    trend: dict[str, list[dict[str, Any]]] = {k: [] for k, _, _ in PAGES}
    for r in reversed(done):
        for p in r.get("pages") or []:
            if p.get("key") in trend:
                trend[p["key"]].append({"at": _ms(r["started_at"]), **{k: p.get(k) for k in ("perf", "cls", "lcpMs")}})
    s = get_settings()
    in_progress = runs[0] if runs and not runs[0].get("done_at") else None
    nxt = (latest["started_at"] + EVERY) if latest else None
    return {
        "latest": _run_out(latest), "inProgress": _run_out(in_progress), "running": await running(db),
        "trend": trend, "labels": LABELS, "limits": {"perfMin": PERF_MIN, "clsMax": CLS_MAX},
        "keySet": bool(s.pagespeed_api_key), "weekly": s.pagespeed_weekly, "nextAt": _ms(nxt), "keep": KEEP_RUNS,
    }  # fmt: skip


async def latest_alerts(db: AsyncDatabase) -> list[dict[str, Any]]:
    r = await db[PAGESPEED_RUNS].find_one({"done_at": {"$ne": None}}, sort=[("started_at", DESCENDING)])
    return alerts(r)


@router.get("")
async def get_view(db: DB, _: AdminAuth("dashboard")) -> dict[str, Any]:
    return await view(db)


@router.post("/run")
async def run_now(db: DB, auth: AdminAuth("dashboard")) -> dict[str, Any]:
    if await running(db):
        raise ApiError(409, "busy", "A PageSpeed run is already going. Results appear in a few minutes.")
    start(db, "admin")
    await audit(db, auth.user.id, "pagespeed.run", data={})
    return {"started": True}
