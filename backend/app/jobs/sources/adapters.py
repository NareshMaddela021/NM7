"""Readers for the public job lists of the employers' own hiring sites: the JSON their careers pages load in the
browser, without a sign-in. Each reader turns one page of JSON into rows in the collector's shape:

  {company, title, url, location, posted, exp_min, exp_max, exp_text, system, page_text}

`parse_*` are pure (tested with saved, trimmed samples in tests/fixtures/nonit_sources); `fetch` walks the pages
through Polite (robots.txt, 3 s pauses), at most MAX_PAGES.

- Workday       POST https://{tenant}.wdN.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs
                {limit: 20, offset, searchText: "", appliedFacets: {<country facet>: [<India>]}}; a job's page:
                GET  …/wday/cxs/{tenant}/{site}{externalPath}
- Amazon jobs   GET https://www.amazon.jobs/en/search.json?country=IND&result_limit=100&offset=N&sort=recent

(SmartRecruiters, Greenhouse and Lever were tried on 1 Dec: api.smartrecruiters.com's robots.txt allows only
LinkedInBot, and none of the Indian employers tried has a public Greenhouse or Lever board with India jobs.)
"""

import html
import re
from collections.abc import Callable
from datetime import datetime
from typing import Any

from app.jobs.sources.polite import Polite

MAX_PAGES = 40
INDIA = re.compile(r"\bindia\b", re.I)


def plain(text: str | None) -> str:
    """HTML to plain text."""
    t = html.unescape(text or "")
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</(p|li|div|h\d)>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def _row(company: str, title: str, url: str, location: str, posted: str, system: str, page: str = "") -> dict:
    return {"company": company, "title": " ".join((title or "").split()), "url": url,
            "location": " ".join((location or "").split()), "posted": posted or "", "exp_min": None,
            "exp_max": None, "exp_text": "", "system": system, "page_text": page[:60000]}  # fmt: skip


def india_location(*parts: str | None) -> str:
    """'City, Region, India' from the parts a system gives (country codes, PIN codes and repeats dropped), always
    ending in India so nm7.si knows the country."""
    seen: list[str] = []
    for p in parts:
        p = " ".join(str(p or "").split()).strip(" ,")
        if not p or p.lower() in ("in", "ind", "india") or re.fullmatch(r"\d{6}", p):
            continue
        if p.lower() not in (x.lower() for x in seen):
            seen.append(p)
    return ", ".join([*seen, "India"])


def _indian_city(text: str) -> bool:
    from app.jobs.collector import cities_of

    return bool(cities_of(text)[0])


def _abroad(text: str) -> bool:
    from app.jobs.collector import outside_india

    return outside_india(text)


# --- Workday ----------------------------------------------------------------------------------------------------------


def workday_parts(board: str) -> tuple[str, str, str]:
    """'host/tenant/site' -> (host, tenant, site)."""
    host, tenant, site = board.split("/")[:3]
    return host, tenant, site


def _facets(data: dict) -> list[tuple[str, dict]]:
    """Every (facetParameter, value) of a Workday list's filters, nested groups opened."""
    out, stack = [], list(data.get("facets") or [])
    while stack:
        f = stack.pop(0)
        for v in f.get("values") or []:
            if v.get("facetParameter"):
                stack.append(v)
            else:
                out.append((f.get("facetParameter") or "", v))
    return out


def workday_india_facet(data: dict) -> dict | None:
    """The list's own filter for India: its country filter set to India ({"Location_Country": ["<id>"]}); without a
    country filter, every location value that names India ({"locations": [...]}). None when it has neither."""
    pairs = _facets(data)
    for param, v in pairs:
        if "country" in param.lower() and (v.get("descriptor") or "").strip().lower() == "india":
            return {param: [v.get("id")]}
    places: dict[str, list[str]] = {}
    for param, v in pairs:
        if "location" in param.lower() and INDIA.search(v.get("descriptor") or "") and v.get("id"):
            places.setdefault(param, []).append(v["id"])
    if places:
        param = max(places, key=lambda k: len(places[k]))
        return {param: places[param]}
    return None


# Industrial areas the big employers name instead of a city: the city nm7.si files the job under (jobs near Pune are
# found in Pune). Only places seen on these lists, each next to the city it belongs to.
NEAR = {
    "ranjangaon": "Pune", "chakan": "Pune", "talegaon": "Pune", "farukh nagar": "Gurugram", "farukhnagar": "Gurugram",
    "manesar": "Gurugram", "airoli": "Navi Mumbai", "hoskote": "Bengaluru", "sriperumbudur": "Chennai",
    "oragadam": "Chennai", "bhiwandi": "Thane",
}  # fmt: skip


def workday_place(text: str) -> str:
    """'India, Mumbai, 400083' -> 'Mumbai, India'; 'Pune-Maharashtra-India' -> 'Pune, Maharashtra, India';
    'Ranjangaon' -> 'Ranjangaon, Pune, India' (NEAR)."""
    t = text or ""
    if re.search(r"-\s*India\s*$", t, re.I):
        t = re.sub(r"\s*-\s*", ", ", t)  # JCI writes City-State-Country
    parts = [p for p in (x.strip() for x in t.split(",")) if p]
    if not _indian_city(t):
        near = next((c for k, c in NEAR.items() if k in t.lower()), None)
        if near:
            parts = [*parts, near]
    return india_location(*parts)


def parse_workday(data: dict, company: str, board: str, all_india: bool = False) -> tuple[list[dict], int]:
    """all_india: the list was filtered by its own India filter, so "2 Locations" or a plant's name ("Ranjangaon") is
    still India. A job that names a place abroad is left out either way (a job based abroad can be
    listed under India too)."""
    host, _, site = workday_parts(board)
    rows = []
    for j in data.get("jobPostings") or []:
        loc = j.get("locationsText") or ""
        if _abroad(loc):
            continue
        if INDIA.search(loc) or _indian_city(loc):
            place = workday_place(loc)
        elif all_india and re.fullmatch(r"\d+ Locations", loc.strip(), re.I):
            place = "India"  # the city comes from the job's page
        elif all_india and loc.strip():
            place = workday_place(loc)  # a plant or campus name ("Ranjangaon"): India, by the list's own filter
        else:
            continue  # unknown: left out rather than guessed
        url = f"https://{host}/en-US/{site}{j.get('externalPath', '')}"
        rows.append(_row(company, j.get("title", ""), url, place, "", "Workday"))
    return rows, int(data.get("total") or 0)


def workday_detail(row: dict, detail: dict) -> bool:
    """Fill a Workday row from its job page: page_text, and the city when the list said only "2 Locations". False
    when the page says the job is not in India (the row is then dropped)."""
    info = detail.get("jobPostingInfo") or {}
    country = ((info.get("country") or {}).get("descriptor") or "").strip()
    if country and country.lower() != "india":
        return False
    row["page_text"] = plain(info.get("jobDescription"))[:60000]
    if row["location"] == "India":
        places = [info.get("location") or "", *(info.get("additionalLocations") or [])]
        indian = [p for p in places if p and not _abroad(p)]
        if indian:
            row["location"] = " / ".join(workday_place(p) for p in indian[:3])
    if (info.get("startDate") or "")[:10]:
        row["posted"] = info["startDate"][:10]
    return True


# --- Amazon jobs ------------------------------------------------------------------------------------------------------

AMAZON = "https://www.amazon.jobs/en/search.json"


def amazon_date(text: str) -> str:
    """'December  1, 2026' -> '2026-12-01' ('' when it isn't a date)."""
    try:
        return datetime.strptime(" ".join((text or "").split()), "%B %d, %Y").strftime("%Y-%m-%d")
    except ValueError:
        return ""


def parse_amazon(data: dict, company: str) -> tuple[list[dict], int]:
    rows = []
    for j in data.get("jobs") or []:
        if (j.get("country_code") or "").upper() not in ("IND", "IN"):
            continue
        norm = [x.strip() for x in (j.get("normalized_location") or "").split(",")]
        place = india_location(*norm) if any(norm) else india_location(j.get("city"), j.get("state"))
        page = "\n".join(plain(j.get(k)) for k in ("description", "basic_qualifications", "preferred_qualifications"))
        rows.append(_row(company, j.get("title", ""), f"https://www.amazon.jobs{j.get('job_path', '')}", place,
                         amazon_date(j.get("posted_date") or ""), "Amazon jobs", page.strip()))  # fmt: skip
    return rows, int(data.get("hits") or 0)


# --- walking the pages ------------------------------------------------------------------------------------------------


def fetch(
    kind: str, board: str, company: str, http: Polite, details: int = 0, want: Callable[[dict], bool] | None = None
) -> tuple[list[dict], dict]:
    """All India rows of one source, and what happened ({pages, listed, error?}). `details`: how many Workday job
    pages to open for page_text (the list has none), 0 for none, only for rows `want` keeps. Amazon's list carries
    the text itself."""
    rows: list[dict] = []
    info: dict[str, Any] = {"pages": 0, "listed": 0}
    if kind == "workday":
        host, tenant, site = workday_parts(board)
        api = f"https://{host}/wday/cxs/{tenant}/{site}"
        first = http.get(f"{api}/jobs", data={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""})
        if not isinstance(first, dict):
            return [], {**info, "error": "no answer"}
        facets = workday_india_facet(first)
        if not facets:
            return [], {**info, "error": "no India filter on this list"}
        for n in range(MAX_PAGES):
            body = {"appliedFacets": facets, "limit": 20, "offset": n * 20, "searchText": ""}
            data = http.get(f"{api}/jobs", data=body)
            if not isinstance(data, dict):
                info["error"] = f"stopped at page {n + 1}"
                break
            got, total = parse_workday(data, company, board, all_india=True)
            rows += got
            info["pages"] = n + 1
            info["listed"] = total or info["listed"]  # Workday gives the total on the first page only
            if (n + 1) * 20 >= info["listed"] or not data.get("jobPostings"):
                break
        keep, opened = [], 0
        for r in rows:
            if opened < details and (want is None or want(r)):
                opened += 1
                d = http.get(f"{api}{r['url'].split(f'/{site}', 1)[-1]}")
                if isinstance(d, dict) and not workday_detail(r, d):
                    continue  # its page says it is not in India
            keep.append(r)
        rows = keep
    elif kind == "amazon":
        for n in range(MAX_PAGES):
            data = http.get(f"{AMAZON}?country=IND&result_limit=100&offset={n * 100}&sort=recent")
            if not isinstance(data, dict):
                info["error"] = "no answer" if n == 0 else f"stopped at page {n + 1}"
                break
            got, total = parse_amazon(data, company)
            rows += got
            info["pages"], info["listed"] = n + 1, total
            if (n + 1) * 100 >= total or not data.get("jobs"):
                break
    else:
        raise ValueError(f"unknown source kind {kind}")
    return rows, info
