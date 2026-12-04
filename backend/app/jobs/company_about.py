"""About the company: 2 to 3 lines and a few facts for each careers-page company, written by AI in our own words.

Sources (nothing else): the company's own website from step 1 (job_companies.website, checked) — its About page if
one of the usual addresses answers (/about, /about-us, /company, /who-we-are...), else its home page — and, for the
facts the site doesn't state, the company's English Wikipedia summary (only when the article is clearly about this
company). robots.txt is respected; the same polite fetcher as the logos (app/jobs/company_logos.py).

The AI (the site's configured model, Claude Haiku 5.5; the fallback model when an answer is unusable) writes:
  about      2 to 3 short sentences on what the company does, in plain words, never copied
  industry   a short label ("Banking", "IT services")
  size       an employee band, only when a source states a number of employees
  hq         the headquarters city, only when a source states it
  founded    the year, only when a source states it
Every answer is checked here, not trusted: no run of 8 words copied from a source (the company's name doesn't count),
no email or phone number, the right length; a fact a source doesn't contain (the year, the city's words, an employee
number) is dropped. Missing facts are left out; there are no ratings or reviews.

Naresh, 2 Dec: the text goes live without a review; Admin can edit it (Admin's text is never replaced by the AI) or
remove it (it stays off: a company asked, or it was wrong).

  write_one(db, key)          one company now (Admin)
  write_missing(db, limit)    companies with a checked website and no About, not tried in 30 days; most jobs first
  clean_saved(db)             once (app/jobs/repair.py): saved texts that talk about their sources lose that sentence
  fill_if_due(db)             step 5, the automation pass, once an hour: FILL_EACH_HOUR missing logos and About texts
                              (most jobs first), so every company, new ones included, gets them without anyone asking;
                              at most 8 AI calls an hour (about $0.15 a day at most)

Admin ("jobs"):
  POST   /api/admin/job-companies/{key}/about/write
  DELETE /api/admin/job-companies/{key}/about        remove; stays off
  POST   /api/admin/job-companies/about/write        20 at a time
  (editing: PUT /api/admin/job-companies/{key} {about, industry, size, hq, founded}, app/jobs/companies.py)
"""

import asyncio
import re
from datetime import timedelta
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote, urljoin

import httpx
from fastapi import Request

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core import ai_quota, claude
from app.core.config import get_settings
from app.core.db import DB, JOB_COMPANIES, SETTINGS
from app.core.errors import ApiError
from app.core.time import IST, now
from app.jobs import company_logos as fetcher
from app.jobs.companies import SIZES, admin

ABOUT_PATHS = (
    "/about",
    "/about-us",
    "/about-us/",
    "/company",
    "/who-we-are",
    "/aboutus",
    "/en/about-us",
    "/in/en/about",
)
TEXT_MAX = 9_000  # characters of each source given to the AI
ABOUT_MIN, ABOUT_MAX = 80, 420  # characters
COPY_RUN = 8  # words in a row shared with a source = copied
RETRY = timedelta(days=30)
BATCH = 20
FILL_EACH_HOUR = 8
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(?:\+?\d[\s-]?){10,}(?!\d)")
WIKI = "https://en.wikipedia.org"
COMPANY_WORDS = re.compile(r"\b(company|companies|corporation|conglomerate|bank|firm|manufacturer|provider|group|"
                           r"multinational|enterprise|business|brand|retailer|insurer|insurance)\b", re.I)  # fmt: skip

SCHEMA = {
    "type": "object",
    "properties": {
        "about": {"type": "string"},
        "industry": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "size": {"anyOf": [{"type": "string", "enum": list(SIZES)}, {"type": "null"}]},
        "hq": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "founded": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
    },
    "required": ["about", "industry", "size", "hq", "founded"],
    "additionalProperties": False,
}  # fmt: skip
ASK = {"max_tokens": 600, "effort": "low", "timeout_s": 40, "retries": 1, "thinking": {"type": "disabled"}}


class _Text(HTMLParser):
    """The readable text of a page (no scripts, styles, menus or footers)."""

    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "template"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self.SKIP:
            self.skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP and self.skip:
            self.skip -= 1

    def handle_data(self, data: str) -> None:
        if not self.skip and data.strip():
            self.parts.append(data.strip())


def page_text(html: str) -> str:
    t = _Text()
    t.feed(html)
    return re.sub(r"\s+", " ", " ".join(t.parts)).strip()[:TEXT_MAX]


async def site_text(site: str) -> tuple[str, str]:
    """(url, text) of the company's About page, else its home page."""
    async with fetcher._client() as http:
        for path in (*ABOUT_PATHS, "/"):
            url = urljoin(site + "/", path.lstrip("/"))
            try:
                if not await fetcher._allowed(http, site, url):
                    continue
                final, body, kind = await fetcher._get(http, url, fetcher.PAGE_MAX)
            except (fetcher.NoLogo, httpx.HTTPError):
                continue
            if "html" not in kind and not body.lstrip()[:20].lower().startswith((b"<!doctype", b"<html")):
                continue
            text = await asyncio.to_thread(page_text, body.decode("utf-8", "replace"))  # off the main loop
            if len(text) >= 120:  # a page with real words, not a cookie notice or an empty shell
                return final, text
    raise fetcher.NoLogo("no readable About or home page")


async def wiki_text(name: str) -> tuple[str, str]:
    """(url, summary) of the company's English Wikipedia article, or ("", "") when none is clearly about it."""
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) > 2][:3]
    if not words:
        return "", ""
    try:
        async with fetcher._client() as http:
            q = f"{WIKI}/w/api.php?action=query&list=search&srlimit=1&format=json&srsearch={quote(name + ' company')}"
            _, raw, _ = await fetcher._get(http, q, 200_000)
            import json

            hits = json.loads(raw).get("query", {}).get("search", [])
            if not hits:
                return "", ""
            title = hits[0]["title"]
            if not all(w in title.lower() for w in words[:1]):
                return "", ""
            url = f"{WIKI}/api/rest_v1/page/summary/{quote(title.replace(' ', '_'))}"
            _, raw, _ = await fetcher._get(http, url, 200_000)
            extract = str(json.loads(raw).get("extract") or "")
    except (fetcher.NoLogo, httpx.HTTPError, ValueError, KeyError):
        return "", ""
    if not COMPANY_WORDS.search(extract):
        return "", ""  # a person, a place or a film with the same name
    return f"{WIKI}/wiki/{quote(title.replace(' ', '_'))}", extract[:TEXT_MAX]


def _words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


def copied(about: str, sources: str, name: str) -> bool:
    """A run of COPY_RUN words that is also in a source (the company's name removed first)."""
    drop = set(_words(name))
    aw = [w for w in _words(about) if w not in drop]
    sw = [w for w in _words(sources) if w not in drop]
    grams = {tuple(sw[i : i + COPY_RUN]) for i in range(len(sw) - COPY_RUN + 1)}
    return any(tuple(aw[i : i + COPY_RUN]) in grams for i in range(len(aw) - COPY_RUN + 1))


# the AI talking about its sources, missing facts or itself ("The sources provided do not describe its activities in
# India"): never shown to job seekers, so any such sentence is dropped before the text is checked and saved
SELF_TALK = re.compile(
    r"\b(?<!open-)(?<!open )sources?\b|\bprovided\b|\bnot (?:describe|described|mention|mentioned|state|stated|specify|"
    r"specified|say|said|include|included|clear)\b|\bno (?:information|details|data|mention)\b|\binformation (?:is|was|"
    r"about|on) (?:not|limited|unavailable)|\b(?:not|isn't|is not) (?:available|known)\b|\bunavailable\b|\bwikipedia\b|"
    r"\bas an ai\b|\bi (?:cannot|can't|could not|do not|don't)\b",
    re.I,
)


def drop_self_talk(about: str) -> str:
    """The text without any sentence about the sources, missing information or the AI itself."""
    keep = [s for s in re.split(r"(?<=[.!?])\s+", about.strip()) if s and not SELF_TALK.search(s)]
    return " ".join(keep)


def check(sources: str, name: str):
    low = sources.lower()

    def ok(raw: Any) -> dict[str, Any]:
        if not isinstance(raw, dict):
            raise claude.Unusable("not_object")
        about = drop_self_talk(" ".join(str(raw.get("about") or "").split()))
        if not ABOUT_MIN <= len(about) <= ABOUT_MAX:
            raise claude.Unusable("length")
        if EMAIL.search(about) or PHONE.search(about):
            raise claude.Unusable("contact_details")
        if copied(about, sources, name):
            raise claude.Unusable("copied")
        facts: dict[str, Any] = {}
        ind = " ".join(str(raw.get("industry") or "").split())[:40]
        if ind:
            facts["industry"] = ind
        year = raw.get("founded")
        if isinstance(year, int) and 1600 <= year <= now().year and str(year) in sources:
            facts["founded"] = year
        hq = " ".join(str(raw.get("hq") or "").split())[:60]
        if hq and all(w in low for w in _words(hq) if len(w) > 2):
            facts["hq"] = hq
        if (band := size_band(sources)) and raw.get("size"):
            facts["size"] = band  # from the number a source states, never the AI's own guess
        return {"about": about, "facts": facts}

    return ok


EMPLOYEES = re.compile(
    r"(\d[\d,.]*)\s*(\+|k|lakh|lakhs|million)?\+?\s*(?:\w+\s+){0,2}?(?:employees|people|staff|professionals|workforce)",
    re.I,
)


def size_band(text: str) -> str:
    """The employee band from the largest number of employees a source states ("over 4,000 people" → 1,001-5,000)."""
    best = 0
    for num, unit, *_ in EMPLOYEES.findall(text):
        try:
            n = float(num.replace(",", ""))
        except ValueError:
            continue
        n *= {"k": 1_000, "lakh": 100_000, "lakhs": 100_000, "million": 1_000_000}.get((unit or "").lower(), 1)
        if 1 <= n <= 5_000_000 and not (1900 <= n <= 2100 and not unit):  # a year is not a head count
            best = max(best, int(n))
    if not best:
        return ""
    for top, band in (
        (50, "1-50"),
        (200, "51-200"),
        (1000, "201-1,000"),
        (5000, "1,001-5,000"),
        (10000, "5,001-10,000"),
    ):
        if best <= top:
            return band
    return "10,000+"


def prompt(name: str, site: tuple[str, str], wiki: tuple[str, str]) -> list[dict[str, str]]:
    src = f"SOURCE 1, the company's own website ({site[0]}):\n{site[1]}"
    if wiki[1]:
        src += f"\n\nSOURCE 2, Wikipedia ({wiki[0]}):\n{wiki[1]}"
    return [{"type": "text", "text": (
        f"Write the 'About the company' part of job pages for {name}, for job seekers in India.\n"
        "about: 2 or 3 short sentences (40 to 60 words) on what the company does and, if the sources say, what it does "
        "in India. Plain, neutral English in your own words: do not copy phrases from the sources, no marketing words "
        "(leading, world-class, best), no opinions, no ratings, no numbers you are not sure of.\n"
        "industry: a short label of 1 to 3 words (for example Banking, IT services, Hotels, Automotive), or null.\n"
        f"size: one of {', '.join(SIZES)} employees, only if a source states the number of employees; else null.\n"
        "hq: the headquarters city (and country if outside India), only if a source states it; else null.\n"
        "founded: the year the company was founded, only if a source states it; else null.\n"
        "Use only the sources below. If a fact is not in them, use null.\n"
        "Write only about the company. Never mention the sources, the website, Wikipedia, information that is missing "
        "or not described, or yourself: if you don't know something, leave it out without saying so.\n\n" + src
    )}]  # fmt: skip


async def write_one(db, key: str) -> dict[str, Any]:
    """{"ok": True} or {"ok": False, "error": reason}. Admin's own text is never replaced."""
    c = await db[JOB_COMPANIES].find_one({"_id": key})
    if not c or not c.get("website") or c.get("website_from") not in ("apply", "admin"):
        return {"ok": False, "error": "no checked website"}
    if c.get("about_from") == "admin":
        return {"ok": False, "error": "written by Admin"}
    if not get_settings().anthropic_api_key:
        return {"ok": False, "error": "the AI is not set up"}

    async def fail(err: str) -> dict[str, Any]:
        await db[JOB_COMPANIES].update_one({"_id": key}, {"$set": {"about_try": {"at": now(), "error": err[:200]}}})
        return {"ok": False, "error": err}

    try:
        site = await site_text(c["website"].rstrip("/"))
    except fetcher.NoLogo as e:
        return await fail(str(e))
    wiki = await wiki_text(c["name"])
    sources = site[1] + "\n" + wiki[1]
    try:
        got = await claude.ask_models(
            "company_about", prompt(c["name"], site, wiki), SCHEMA, check(sources, c["name"]), **ASK
        )
    except claude.Unusable as e:
        await ai_quota.note(db, "company_about", f"{ai_quota.UNUSABLE}{e.reason}")
        return await fail(f"the AI's text was not usable ({e.reason})")
    except Exception as e:  # noqa: BLE001  (API errors: tried again in 30 days)
        await ai_quota.note(db, "company_about", "failed")
        return await fail(f"the AI didn't answer ({type(e).__name__})")
    await db[JOB_COMPANIES].update_one(
        {"_id": key},
        {"$set": {"about": got["about"], "facts": got["facts"], "about_from": "ai",
                  "about_sources": [u for u in (site[0], wiki[0]) if u], "about_at": now(),
                  "about_try": {"at": now(), "error": ""}}, "$unset": {"about_off": ""}},
    )  # fmt: skip
    return {"ok": True, "about": got["about"], "facts": got["facts"]}


async def clean_saved(db) -> dict[str, int]:
    """Saved AI texts with such a sentence (EY, 3 Dec): the sentence is removed; when too little is left, the text goes
    and the next hourly fill writes it again. Admin's own texts are never touched."""
    cleaned = rewrite = 0
    async for c in db[JOB_COMPANIES].find({"about_from": "ai", "about": {"$nin": [None, ""]}}, {"about": 1}):
        if not SELF_TALK.search(c["about"]):
            continue
        about = drop_self_talk(c["about"])
        if len(about) >= ABOUT_MIN:
            await db[JOB_COMPANIES].update_one({"_id": c["_id"]}, {"$set": {"about": about}})
            cleaned += 1
        else:
            await db[JOB_COMPANIES].update_one({"_id": c["_id"]}, {"$set": {"about": ""}, "$unset": {"about_try": ""}})
            rewrite += 1
    return {"cleaned": cleaned, "to_rewrite": rewrite}


async def write_missing(db, limit: int = BATCH) -> dict[str, int]:
    since = now() - RETRY
    q = {"merged_into": None, "website_from": {"$in": ["apply", "admin"]}, "about": {"$in": [None, ""]},
         "about_off": {"$ne": True}, "about_from": {"$ne": "admin"},
         "$or": [{"about_try": None}, {"about_try.at": {"$lt": since}}]}  # fmt: skip
    done = failed = 0
    async for c in db[JOB_COMPANIES].find(q, {"_id": 1}).sort("jobs", -1).limit(limit):
        if (await write_one(db, c["_id"]))["ok"]:
            done += 1
        else:
            failed += 1
    return {"written": done, "failed": failed}


async def fill_if_due(db) -> dict[str, int]:
    """Once an IST hour: logos, then About texts, for the companies still missing them (most jobs first)."""
    if get_settings().app_env == "test" and fetcher.TRANSPORT is None:
        return {}  # never real websites from the tests (a test that wants it installs a fake site)
    hour = now().astimezone(IST).strftime("%Y-%m-%dT%H")
    if ((await db[SETTINGS].find_one({"_id": "job_companies_fill"})) or {}).get("hour") == hour:
        return {}
    await db[SETTINGS].update_one({"_id": "job_companies_fill"}, {"$set": {"hour": hour}}, upsert=True)
    logos = await fetcher.fetch_missing(db, FILL_EACH_HOUR)
    about = await write_missing(db, FILL_EACH_HOUR) if get_settings().anthropic_api_key else {"written": 0, "failed": 0}
    return {"logos": logos["fetched"], "about": about["written"]}


# --- Admin ---------------------------------------------------------------------------------------------------------


@admin.post("/about/write")
async def write_missing_now(request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, int]:
    r = await write_missing(db)
    await audit(db, auth.user.id, "job_company.about_written", target=None, data=r, ip=client_ip(request))
    return r


@admin.post("/{key}/about/write")
async def write_now(key: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    r = await write_one(db, key[:80])
    await audit(
        db, auth.user.id, "job_company.about_written", target=key[:80], data={"ok": r["ok"]}, ip=client_ip(request)
    )
    if not r["ok"]:
        raise ApiError(422, "no_about", f"No About text: {r['error']}.")
    return r


@admin.delete("/{key}/about")
async def remove(key: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, str]:
    r = await db[JOB_COMPANIES].update_one(
        {"_id": key[:80]},
        {"$set": {"about": "", "facts": {}, "about_from": "", "about_off": True}, "$unset": {"about_sources": ""}},
    )
    if not r.matched_count:
        raise ApiError(404, "not_found", "No such company.")
    await audit(db, auth.user.id, "job_company.about_removed", target=key[:80], data={}, ip=client_ip(request))
    return {"status": "removed"}
