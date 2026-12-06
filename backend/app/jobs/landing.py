"""Search landing pages (P5): "fresher jobs in Hyderabad", "data analyst jobs in Bengaluru", "customer support jobs".

Four kinds of page, each a fixed set of live jobs (the same jobs anyone sees on nm7.si/jobs):
  /jobs/in/<city>              every job in the city                       "Jobs in Hyderabad"
  /jobs/<role>-in-<city>       a role family in the city                   "Data analyst jobs in Bengaluru"
  /jobs/<role>                 a role family anywhere                      "Customer support jobs"
  /jobs/<level>-in-<city>      fresher (fresher, 0-1 years) or internship  "Fresher jobs in Hyderabad"
A job slug always ends in "-" and 6 hex characters (app/jobs/model.slug_for), a landing slug never does (no role,
level or city slug is 6 hex characters), so the two never clash.

A role is a role family of search_terms.json (the same families search uses), matched on the job's TITLE only (as
posted and as shown): a description that mentions "warehouse" does not put a job on the warehouse page. A word that
means two jobs ("data warehouse" is IT, "warehouse" is logistics) takes its sense from the words around it once
searchsense (#340) is in: tokens() then marks it, so a Data Warehouse Engineer is not a logistics job.

Rules (no thin or duplicate pages):
  - a page exists only with at least THRESHOLD live jobs, after removing demo and test jobs and counting copies of
    one posting (same company, title and cities) once; below that it answers 404 and is not in the sitemap;
  - a city has one spelling (app/jobsearch/parse.canonical_city: Bangalore -> Bengaluru); an old spelling or capitals
    answer a redirect to the one URL;
  - two pages with exactly the same jobs are one page: the broader one stays ("electrician jobs" when every
    electrician job is in Hyderabad, not also "electrician jobs in Hyderabad").

Everything is worked out from one read of the live jobs, kept for CACHE_S (one cached index for all pages). No AI.

  GET /api/public/landing?slug=in/hyderabad   one page's data (or {"redirect": path}); 404 below the threshold
  GET /api/public/landing/pages               every page that exists: path, title, count, lastmod
  GET /api/public/landing/sitemap.xml         nm7.si/sitemap-landing.xml: those pages but the city ones, with lastmod;
                                              404 while none
  GET /api/public/landing/sitemap-cities.xml  nm7.si/sitemap-cities.xml: the /jobs/in/<city> pages, with lastmod;
                                              404 while none
"""

from __future__ import annotations

import asyncio
import re
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from functools import cache
from typing import Any
from xml.sax.saxutils import escape

from fastapi import APIRouter, Query, Response

from app.core.config import get_settings
from app.core.db import DB, JOBS
from app.core.errors import ApiError
from app.core.testusers import is_test_address
from app.jobs import searchtext as T
from app.jobs.model import EXPERIENCE

router = APIRouter(prefix="/api/public/landing", tags=["job board"])

THRESHOLD = 5  # live, deduplicated, real jobs a page needs
LIST = 30  # jobs listed on a page (newest first); the page links to the full search for the rest
CACHE_S = 600
MAX_JOBS = 20_000  # live jobs read for the index (far above today's board)
RELATED = 12
# levels with a page per city: slug -> (words for the title, the experience values it covers)
LEVELS: dict[str, tuple[str, tuple[str, ...]]] = {
    "fresher": ("Fresher", ("fresher", "0_1")),
    "internship": ("Internship", ("internship",)),
}
NOT_PLACES = {"remote", "work from home", "wfh", "hybrid", "pan india", "anywhere in india"}
# cities close to each other, linked first under "nearby" (the rest by how many jobs they have)
NEAR: dict[str, tuple[str, ...]] = {
    "hyderabad": ("secunderabad", "warangal", "vijayawada"), "secunderabad": ("hyderabad",),
    "bengaluru": ("mysuru", "chennai", "hyderabad"), "mysuru": ("bengaluru", "mangaluru"),
    "chennai": ("bengaluru", "puducherry", "coimbatore"), "coimbatore": ("chennai", "kochi", "madurai"),
    "delhi": ("noida", "gurugram", "ghaziabad", "faridabad"), "noida": ("delhi", "greater-noida", "ghaziabad"),
    "greater-noida": ("noida", "delhi"), "gurugram": ("delhi", "faridabad", "noida"), "ghaziabad": ("delhi", "noida"),
    "faridabad": ("delhi", "gurugram"), "mumbai": ("navi-mumbai", "thane", "pune"),
    "navi-mumbai": ("mumbai", "thane"), "thane": ("mumbai", "navi-mumbai"), "pune": ("mumbai", "nashik"),
    "kochi": ("thrissur", "thiruvananthapuram"), "thiruvananthapuram": ("kochi",),
    "ahmedabad": ("gandhinagar", "vadodara"),
    "gandhinagar": ("ahmedabad",), "vadodara": ("ahmedabad", "surat"), "surat": ("vadodara", "ahmedabad"),
    "chandigarh": ("mohali",), "mohali": ("chandigarh",), "kolkata": ("durgapur",), "visakhapatnam": ("vijayawada",),
    "vijayawada": ("guntur", "visakhapatnam"), "guntur": ("vijayawada",),
}  # fmt: skip
# test posts: "[TEST]", "test job", "dummy", "do not apply"; companies called just "Test" / "Demo company"
TEST_TITLE = re.compile(r"\[test\]|\btest (job|post|posting|listing)\b|\bdummy\b|\bdo not apply\b|^\s*test\s*$", re.I)
TEST_COMPANY = re.compile(r"^\s*(test|testing|dummy|sample|demo)(\s+(company|employer|org|account|corp))?\s*$", re.I)


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", T.fold(s)).strip("-")


@cache
def roles() -> dict[str, dict[str, Any]]:
    """role slug -> {id, label, related: [role slugs]}, in search_terms.json order."""
    fams = T.terms()["families"]
    slug = {f["id"]: f["id"].replace("_", "-") for f in fams}
    rel = lambda f: [slug[r] for r in f.get("related") or [] if r in slug]  # noqa: E731
    return {slug[f["id"]]: {"id": f["id"], "label": f["label"], "related": rel(f)}
            for f in fams}  # fmt: skip


@cache
def cities() -> tuple[dict[str, str], dict[str, str]]:
    """(city slug -> its one spelling, other spelling's slug -> the city slug): bangalore -> bengaluru."""
    from app.jobsearch.parse import CITIES, CITY_ALIASES, canonical_city

    names: dict[str, str] = {}
    alias: dict[str, str] = {}
    for n in [*CITIES.split("|"), *CITY_ALIASES]:
        if n.lower() in NOT_PLACES:
            continue
        c = canonical_city(n)
        names[slugify(c)] = c
    for n in [*CITIES.split("|"), *CITY_ALIASES]:
        if n.lower() in NOT_PLACES:
            continue
        s, c = slugify(n), slugify(canonical_city(n))
        if s != c and s not in names:
            alias[s] = c
    return names, alias


# --- one page's key and URL ------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Key:
    kind: str  # city | role_city | role | level_city
    role: str = ""
    level: str = ""
    city: str = ""

    @property
    def path(self) -> str:
        if self.kind == "city":
            return f"/jobs/in/{self.city}"
        if self.kind == "role":
            return f"/jobs/{self.role}"
        return f"/jobs/{self.role or self.level}-in-{self.city}"

    @property
    def title(self) -> str:
        city = cities()[0].get(self.city, "")
        if self.kind == "city":
            return f"Jobs in {city}"
        what = roles()[self.role]["label"] if self.role else LEVELS[self.level][0]
        return f"{what} jobs" + (f" in {city}" if city else "")

    @property
    def rank(self) -> tuple[int, int]:
        """Broader pages first (kept when two pages have the same jobs)."""
        return (
            {"role": 0, "city": 0, "role_city": 1, "level_city": 1}[self.kind],
            {"city": 0, "role": 1, "level_city": 2, "role_city": 3}[self.kind],
        )


def parse(slug: str) -> Key | None:
    """The page a URL slug (the part after /jobs/) names, whatever spelling of the city: None if it names none."""
    s = str(slug or "").strip().strip("/").lower()
    names, alias = cities()

    def city(c: str) -> str:
        return c if c in names else alias.get(c, "")

    if s.startswith("in/"):
        c = city(s[3:])
        return Key("city", city=c) if c else None
    head, sep, tail = s.partition("-in-")
    if sep:
        c = city(tail)
        if not c:
            return None
        if head in roles():
            return Key("role_city", role=head, city=c)
        if head in LEVELS:
            return Key("level_city", level=head, city=c)
        return None
    return Key("role", role=s) if s in roles() else None


# --- the jobs --------------------------------------------------------------------------------------------------------


def is_test(j: dict[str, Any]) -> bool:
    """A demo job, a job posted from a made-up (test) address, or a post that says it is a test."""
    company = (j.get("company") or {}).get("name") or ""
    return (
        bool(j.get("demo"))
        or is_test_address(j.get("created_by"))
        or bool(
            TEST_TITLE.search(j.get("title") or "")
            or TEST_TITLE.search(T.shown_title(j))
            or TEST_COMPANY.search(company)
        )
    )


def facts(j: dict[str, Any]) -> tuple[set[str], set[str], set[str]]:
    """(its role slugs, its city slugs, its level slugs)."""
    from app.jobsearch.parse import canonical_city

    names = cities()[0]
    fams = T.family_hits(T.tokens(T.shown_title(j))) | T.family_hits(T.tokens(j.get("title") or ""))
    by_id = {r["id"]: s for s, r in roles().items()}
    rs = {by_id[f] for f in fams if f in by_id}
    cs = {s for loc in j.get("locations") or [] if (s := slugify(canonical_city(loc))) in names}
    lv = {k for k, (_, bands) in LEVELS.items() if j.get("experience") in bands}
    if j.get("job_type") == "internship":
        lv.add("internship")
    return rs, cs, lv


def _t(j: dict[str, Any]) -> datetime | None:
    return j.get("posted_at") or j.get("created_at")


def _newest(jobs: list[dict[str, Any]]) -> datetime | None:
    return max((t for j in jobs if (t := j.get("updated_at") or _t(j))), default=None)


def _ms(t: datetime | None) -> int | None:
    return int(t.timestamp() * 1000) if t else None


def dedupe(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Real jobs only (no demo or test job), each posting once (same company, title and cities), newest first."""
    seen: set[tuple[str, str, tuple[str, ...]]] = set()
    out = []
    for j in sorted((j for j in jobs if not is_test(j)), key=lambda j: _t(j) or datetime.min, reverse=True):
        key = (slugify((j.get("company") or {}).get("name") or ""), slugify(T.shown_title(j)),
               tuple(sorted(slugify(x) for x in j.get("locations") or [])))  # fmt: skip
        if key in seen:
            continue
        seen.add(key)
        out.append(j)
    return out


@dataclass
class Index:
    jobs: dict[str, dict[str, Any]] = field(default_factory=dict)  # id -> job (no description)
    pages: dict[Key, list[str]] = field(default_factory=dict)  # page -> its job ids, newest first
    same: dict[Key, Key] = field(default_factory=dict)  # a page left out -> the broader page with the same jobs
    built: float = 0.0

    def by_path(self) -> dict[str, Key]:
        return {k.path: k for k in self.pages}


def build(rows: list[dict[str, Any]], threshold: int = THRESHOLD) -> Index:
    """Every page with at least `threshold` jobs; of pages with the same jobs only the broadest."""
    jobs = dedupe(rows)
    sets: dict[Key, list[str]] = {}
    for j in jobs:
        rs, cs, lv = facts(j)
        keys = [Key("city", city=c) for c in cs] + [Key("role", role=r) for r in rs]
        keys += [Key("role_city", role=r, city=c) for r in rs for c in cs]
        keys += [Key("level_city", level=lvl, city=c) for lvl in lv for c in cs]
        for k in keys:
            sets.setdefault(k, []).append(j["_id"])
    out = Index(jobs={j["_id"]: j for j in jobs}, built=time.time())
    seen: dict[frozenset[str], Key] = {}
    for k in sorted((k for k, ids in sets.items() if len(ids) >= threshold), key=lambda k: (k.rank, k.path)):
        ids = frozenset(sets[k])
        if ids in seen:
            out.same[k] = seen[ids]  # the same jobs as a broader page: one URL for one set of jobs
            continue
        seen[ids] = k
        out.pages[k] = sets[k]
    return out


# --- one page's data -------------------------------------------------------------------------------------------------


def _monthly(v: float, period: str) -> float:
    return v / 12 if period != "monthly" else v


def salary_range(jobs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The lowest and highest pay the jobs that state one give, in rupees a month; None when fewer than 2 state it."""
    lows, highs = [], []
    for j in jobs:
        s = j.get("salary") or {}
        lo, hi = s.get("min") or s.get("max"), s.get("max") or s.get("min")
        if not lo or lo <= 0:
            continue
        per = s.get("period") or "yearly"
        lows.append(_monthly(lo, per))
        highs.append(_monthly(hi, per))
    if len(lows) < 2:
        return None
    return {"min": round(min(lows)), "max": round(max(highs)), "jobs": len(lows), "period": "monthly"}


def stats(jobs: list[dict[str, Any]]) -> dict[str, Any]:
    names: Counter[str] = Counter()
    shown: dict[str, str] = {}
    for j in jobs:
        n = (j.get("company") or {}).get("name") or ""
        if n:
            names[slugify(n)] += 1
            shown.setdefault(slugify(n), n)
    exp = Counter(j.get("experience") or "not_stated" for j in jobs)
    newest = _newest(jobs)
    return {
        "count": len(jobs),
        "companyCount": len(names),
        "companies": [{"name": shown[k], "count": n} for k, n in names.most_common(3)],
        "salary": salary_range(jobs),
        "experience": [{"band": b, "label": EXPERIENCE.get(b, b), "count": n} for b, n in exp.most_common()],
        "remote": sum(1 for j in jobs if j.get("remote")),
        "updatedAt": _ms(newest),
    }


def _link(idx: Index, k: Key) -> dict[str, Any] | None:
    k = idx.same.get(k, k)
    ids = idx.pages.get(k)
    return {"path": k.path, "title": k.title, "count": len(ids)} if ids else None


def related(idx: Index, k: Key) -> list[dict[str, Any]]:
    """Pages next to this one that exist: the same role in nearby cities, related roles here, the broader pages."""
    by_count = sorted(idx.pages, key=lambda x: -len(idx.pages[x]))
    city_order = list(dict.fromkeys([*NEAR.get(k.city, ()), *(x.city for x in by_count if x.kind == "city")]))
    rel_roles = roles()[k.role]["related"] if k.role else []
    want: list[Key] = []
    # the roles in this city, busiest first; one whose jobs are the same as a broader page links to that page
    here = [idx.same.get(x, x) for x in (Key("role_city", role=r, city=k.city) for r in roles()) if k.city]
    here = sorted((x for x in here if x in idx.pages), key=lambda x: -len(idx.pages[x]))
    if k.kind == "role_city":
        want += [Key("role", role=k.role), Key("city", city=k.city)]
        want += [Key("role_city", role=r, city=k.city) for r in rel_roles]
        want += [Key("role_city", role=k.role, city=c) for c in city_order]
        want += [Key("level_city", level=lv, city=k.city) for lv in LEVELS]
    elif k.kind == "role":
        want += [Key("role_city", role=k.role, city=c) for c in city_order]
        want += [Key("role", role=r) for r in rel_roles]
    elif k.kind == "city":
        want += [Key("level_city", level=lv, city=k.city) for lv in LEVELS]
        want += here
        want += [Key("city", city=c) for c in NEAR.get(k.city, ())]
    else:
        want += [Key("city", city=k.city)] + [Key("level_city", level=lv, city=k.city) for lv in LEVELS]
        want += [Key("level_city", level=k.level, city=c) for c in city_order]
        want += here
    out, seen = [], {k}
    for w in want:
        w = idx.same.get(w, w)
        if w in seen:
            continue
        seen.add(w)
        if link := _link(idx, w):
            out.append(link)
        if len(out) >= RELATED:
            break
    return out


def crumbs(k: Key) -> list[dict[str, str]]:
    out = [{"name": "Jobs", "path": "/jobs"}]
    if k.kind in ("role_city", "level_city"):
        out.append({"name": f"Jobs in {cities()[0][k.city]}", "path": f"/jobs/in/{k.city}"})
    out.append({"name": k.title, "path": k.path})
    return out


def search_link(k: Key) -> str:
    """The full search on nm7.si/jobs for the same jobs (every page of them)."""
    from urllib.parse import urlencode

    q: dict[str, str] = {}
    if k.role:
        q["q"] = roles()[k.role]["label"].split(" / ")[0]
    if k.city:
        q["city"] = cities()[0][k.city]
    if k.level:
        q["experience"] = k.level
    return "/jobs" + (f"?{urlencode(q)}" if q else "")


def page_data(idx: Index, k: Key) -> dict[str, Any]:
    from app.jobs.public import public_out

    jobs = [idx.jobs[i] for i in idx.pages[k]]
    return {
        "path": k.path, "kind": k.kind, "title": k.title, "threshold": THRESHOLD,
        "role": {"slug": k.role, "label": roles()[k.role]["label"]} if k.role else None,
        "city": {"slug": k.city, "name": cities()[0][k.city]} if k.city else None,
        "level": {"slug": k.level, "label": LEVELS[k.level][0]} if k.level else None,
        **stats(jobs),
        "jobs": [public_out(j) for j in jobs[:LIST]],
        "related": related(idx, k), "breadcrumbs": crumbs(k), "searchUrl": search_link(k),
    }  # fmt: skip


def pages(idx: Index) -> list[dict[str, Any]]:
    out = []
    for k, ids in sorted(idx.pages.items(), key=lambda kv: (kv[0].rank, kv[0].path)):
        newest = _newest([idx.jobs[i] for i in ids])
        out.append(
            {
                "path": k.path,
                "title": k.title,
                "count": len(ids),
                "lastmod": newest.date().isoformat() if newest else "",
            }
        )
    return out


# --- the cached index ------------------------------------------------------------------------------------------------

_cache: dict[str, Any] = {"index": None, "at": 0.0}
_lock = asyncio.Lock()
PROJECTION = {"description": 0, "search": 0, "review": 0, "link_check": 0, "questions": 0, "auto_controls": 0}


def reset() -> None:
    _cache.update(index=None, at=0.0)


async def index(db) -> Index:
    from app.jobs.public import live_filter

    if _cache["index"] is not None and time.monotonic() - _cache["at"] < CACHE_S:
        return _cache["index"]
    async with _lock:
        if _cache["index"] is not None and time.monotonic() - _cache["at"] < CACHE_S:
            return _cache["index"]
        rows = [j async for j in db[JOBS].find(live_filter(), PROJECTION).limit(MAX_JOBS)]
        idx = await asyncio.to_thread(build, rows)
        _cache.update(index=idx, at=time.monotonic())
        return idx


CACHE_HEADER = {"Cache-Control": "public, max-age=300"}


@router.get("")
async def landing(db: DB, response: Response, slug: str = Query(..., min_length=1, max_length=120)) -> dict[str, Any]:
    """One landing page's data. An old spelling or capitals: {"redirect": the one path}. 404 with too few jobs."""
    k = parse(slug)
    if not k:
        raise ApiError(404, "not_found", "There is no such page.")
    idx = await index(db)
    if k not in idx.pages:
        raise ApiError(404, "not_found", "Not enough jobs for this page right now.")
    response.headers.update(CACHE_HEADER)
    if f"/jobs/{slug.strip().strip('/')}" != k.path:
        return {"redirect": k.path}
    return page_data(idx, k)


@router.get("/pages")
async def all_pages(db: DB, response: Response) -> dict[str, Any]:
    """Every landing page that exists now (for the sitemap and for checking): path, title, count, lastmod."""
    response.headers.update(CACHE_HEADER)
    ps = pages(await index(db))
    return {"threshold": THRESHOLD, "count": len(ps), "pages": ps}


def _urlset(ps: list[dict[str, Any]]) -> Response:
    """A <urlset> of pages with their lastmod; 404 while there are none (an empty sitemap is an error in Search
    Console)."""
    if not ps:
        return Response("No pages in this sitemap yet.\n", status_code=404, media_type="text/plain")
    site = get_settings().site_url.rstrip("/")
    lastmod = lambda p: f"<lastmod>{p['lastmod']}</lastmod>" if p["lastmod"] else ""  # noqa: E731
    body = "".join(f"<url><loc>{escape(site + p['path'])}</loc>{lastmod(p)}</url>"
                   for p in ps)  # fmt: skip
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'
    return Response(xml, media_type="application/xml", headers={"Cache-Control": "public, max-age=3600"})


CITY_PREFIX = "/jobs/in/"


def _is_city(p: dict[str, Any]) -> bool:
    return p["path"].startswith(CITY_PREFIX)


@router.get("/sitemap.xml")
async def sitemap(db: DB) -> Response:
    """nm7.si/sitemap-landing.xml: the role, role-in-city and level-in-city pages that exist, each with its lastmod
    (the city pages are in sitemap-cities.xml). 404 while there are none."""
    return _urlset([p for p in pages(await index(db)) if not _is_city(p)])


@router.get("/sitemap-cities.xml")
async def sitemap_cities(db: DB) -> Response:
    """nm7.si/sitemap-cities.xml: one /jobs/in/<city> per city page that exists now (the same index the page itself
    answers from, so a city below the threshold is never listed), each with its lastmod. 404 while there are none."""
    return _urlset([p for p in pages(await index(db)) if _is_city(p)])
