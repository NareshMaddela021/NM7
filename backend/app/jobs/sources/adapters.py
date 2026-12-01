"""Readers for the public job lists of hiring systems (the official, documented-for-career-sites JSON each one serves
without a sign-in). Each reader turns one page of JSON into rows in the collector's shape:

  {company, title, url, location, posted, exp_min, exp_max, exp_text, system, page_text}

`parse_*` are pure (tested with saved, trimmed samples in tests/fixtures/nonit_sources); `fetch` walks the pages
through Polite (robots.txt, pauses), stopping at MAX_PAGES.

- SmartRecruiters  GET https://api.smartrecruiters.com/v1/companies/{id}/postings?country=in&limit=100&offset=N
- Greenhouse       GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true
- Lever            GET https://api.lever.co/v0/postings/{site}?mode=json
- Workday          POST https://{host}/wday/cxs/{tenant}/{site}/jobs  {limit: 20, offset, searchText, appliedFacets}
- Amazon jobs      GET https://www.amazon.jobs/en/search.json?country=IND&result_limit=100&offset=N
"""

import html
import re
from datetime import UTC, datetime
from typing import Any

from app.jobs.sources.polite import Polite

MAX_PAGES = 30
INDIA = re.compile(r"\b(india|ind)\b", re.I)


def plain(text: str | None) -> str:
    """HTML (sometimes escaped twice, as Greenhouse sends it) to plain text."""
    t = html.unescape(html.unescape(text or ""))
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
    """'City, Region, India' from the parts a system gives (country codes and repeats dropped), always ending in
    India so nm7.si knows the country."""
    seen: list[str] = []
    for p in parts:
        p = " ".join(str(p or "").split()).strip(" ,")
        if not p or p.lower() in ("in", "ind", "india") or p.lower() in (x.lower() for x in seen):
            continue
        seen.append(p)
    return ", ".join([*seen, "India"])


def _ms_date(ms: Any) -> str:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, UTC).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


# --- SmartRecruiters --------------------------------------------------------------------------------------------------

SR = "https://api.smartrecruiters.com/v1/companies"


def parse_smartrecruiters(data: dict, company: str, board: str) -> tuple[list[dict], int]:
    rows = []
    for p in data.get("content") or []:
        loc = p.get("location") or {}
        if (loc.get("country") or "").lower() not in ("in", "ind", "india"):
            continue
        place = india_location(loc.get("city"), loc.get("region"))
        if loc.get("remote"):
            place = f"Remote, {place}"
        url = f"https://jobs.smartrecruiters.com/{board}/{p.get('id')}"
        rows.append(_row(company, p.get("name", ""), url, place, (p.get("releasedDate") or "")[:10],
                         "SmartRecruiters"))  # fmt: skip
    return rows, int(data.get("totalFound") or 0)


def page_smartrecruiters(detail: dict) -> str:
    secs = ((detail.get("jobAd") or {}).get("sections")) or {}
    keys = ("jobDescription", "qualifications", "additionalInformation")
    return "\n".join(plain((secs.get(k) or {}).get("text")) for k in keys).strip()


# --- Greenhouse -------------------------------------------------------------------------------------------------------

GH = "https://boards-api.greenhouse.io/v1/boards"


def parse_greenhouse(data: dict, company: str) -> tuple[list[dict], int]:
    rows = []
    jobs = data.get("jobs") or []
    for j in jobs:
        loc = (j.get("location") or {}).get("name") or ""
        if not INDIA.search(loc) and not _indian_city(loc):
            continue
        place = loc if INDIA.search(loc) else f"{loc}, India"
        rows.append(_row(company, j.get("title", ""), j.get("absolute_url", ""), place,
                         (j.get("updated_at") or "")[:10], "Greenhouse", plain(j.get("content"))))  # fmt: skip
    return rows, len(jobs)


# --- Lever ------------------------------------------------------------------------------------------------------------

LEVER = "https://api.lever.co/v0/postings"


def parse_lever(data: list, company: str) -> tuple[list[dict], int]:
    rows = []
    for p in data or []:
        cats = p.get("categories") or {}
        locs = cats.get("allLocations") or [cats.get("location") or ""]
        loc = " / ".join(x for x in locs if x)
        if (p.get("country") or "").upper() != "IN" and not INDIA.search(loc) and not _indian_city(loc):
            continue
        place = loc if INDIA.search(loc) else f"{loc}, India" if loc else "India"
        if (p.get("workplaceType") or "") == "remote":
            place = f"Remote, {place}"
        lists = "\n".join(f"{x.get('text', '')}\n{plain(x.get('content'))}" for x in p.get("lists") or [])
        page = "\n".join(x for x in (p.get("descriptionPlain"), lists, p.get("additionalPlain")) if x)
        rows.append(_row(company, p.get("text", ""), p.get("hostedUrl", ""), place, _ms_date(p.get("createdAt")),
                         "Lever", page))  # fmt: skip
    return rows, len(data or [])


# --- Workday ----------------------------------------------------------------------------------------------------------


def workday_parts(board: str) -> tuple[str, str, str]:
    """'host/tenant/site' -> (host, tenant, site)."""
    host, tenant, site = board.split("/")[:3]
    return host, tenant, site


def workday_india_facet(data: dict) -> dict | None:
    """The list's own country filter set to India ({"locationCountry": ["<id>"]}), found in the first page's facets
    (nested one level for some sites), or None."""
    stack = list(data.get("facets") or [])
    while stack:
        f = stack.pop(0)
        param = f.get("facetParameter") or ""
        for v in f.get("values") or []:
            if v.get("facetParameter"):
                stack.append(v)
            elif "country" in param.lower() and (v.get("descriptor") or "").strip().lower() == "india":
                return {param: [v.get("id")]}
    return None


def parse_workday(data: dict, company: str, board: str, all_india: bool = False) -> tuple[list[dict], int]:
    """all_india: the list was filtered to India by its own country filter, so "2 Locations" is still India."""
    host, _, site = workday_parts(board)
    rows = []
    for j in data.get("jobPostings") or []:
        loc = j.get("locationsText") or ""
        if INDIA.search(loc):
            place = loc
        elif _indian_city(loc):
            place = f"{loc}, India"
        elif all_india:
            place = "India"  # "2 Locations": the city is filled from the job's page on nm7.si
        else:
            continue  # unknown or abroad: left out rather than guessed
        url = f"https://{host}/en-US/{site}{j.get('externalPath', '')}"
        rows.append(_row(company, j.get("title", ""), url, place, "", "Workday"))
    return rows, int(data.get("total") or 0)


# --- Amazon jobs ------------------------------------------------------------------------------------------------------

AMAZON = "https://www.amazon.jobs/en/search.json"


def parse_amazon(data: dict, company: str) -> tuple[list[dict], int]:
    rows = []
    for j in data.get("jobs") or []:
        if (j.get("country_code") or "").upper() not in ("IND", "IN"):
            continue
        place = india_location(j.get("city"), j.get("state"))
        page = "\n".join(plain(j.get(k)) for k in ("description", "basic_qualifications", "preferred_qualifications"))
        rows.append(_row(company, j.get("title", ""), f"https://www.amazon.jobs{j.get('job_path', '')}", place,
                         j.get("posted_date") or "", "Amazon jobs", page.strip()))  # fmt: skip
    return rows, int(data.get("hits") or 0)


def _indian_city(text: str) -> bool:
    from app.jobs.collector import cities_of

    return bool(cities_of(text)[0])


# --- walking the pages ------------------------------------------------------------------------------------------------


def fetch(kind: str, board: str, company: str, http: Polite, details: int = 0) -> tuple[list[dict], dict]:
    """All India rows of one source, and what happened ({pages, listed, error?}). `details`: how many job pages to
    open for page_text where the list itself has none (SmartRecruiters, Workday), 0 for none."""
    rows: list[dict] = []
    info: dict[str, Any] = {"pages": 0, "listed": 0}
    if kind == "smartrecruiters":
        for n in range(MAX_PAGES):
            data = http.get(f"{SR}/{board}/postings?country=in&limit=100&offset={n * 100}")
            if not isinstance(data, dict):
                info["error"] = "no answer" if n == 0 else info.get("error")
                break
            got, total = parse_smartrecruiters(data, company, board)
            rows += got
            info["pages"], info["listed"] = n + 1, total
            if (n + 1) * 100 >= total or not data.get("content"):
                break
        for r in rows[:details]:
            d = http.get(f"{SR}/{board}/postings/{r['url'].rsplit('/', 1)[-1]}")
            r["page_text"] = page_smartrecruiters(d) if isinstance(d, dict) else ""
    elif kind == "greenhouse":
        data = http.get(f"{GH}/{board}/jobs?content=true")
        if isinstance(data, dict):
            rows, info["listed"] = parse_greenhouse(data, company)
            info["pages"] = 1
        else:
            info["error"] = "no answer"
    elif kind == "lever":
        data = http.get(f"{LEVER}/{board}?mode=json")
        if isinstance(data, list):
            rows, info["listed"] = parse_lever(data, company)
            info["pages"] = 1
        else:
            info["error"] = "no answer"
    elif kind == "workday":
        host, tenant, site = workday_parts(board)
        api = f"https://{host}/wday/cxs/{tenant}/{site}"
        first = http.get(f"{api}/jobs", data={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""})
        facets = workday_india_facet(first) if isinstance(first, dict) else None
        info["facet"] = bool(facets)
        for n in range(MAX_PAGES):
            search = "" if facets else "India"
            body = {"appliedFacets": facets or {}, "limit": 20, "offset": n * 20, "searchText": search}
            data = http.get(f"{api}/jobs", data=body)
            if not isinstance(data, dict):
                info["error"] = "no answer" if n == 0 else info.get("error")
                break
            got, total = parse_workday(data, company, board, all_india=bool(facets))
            rows += got
            info["pages"] = n + 1
            info["listed"] = total or info["listed"]
            if (n + 1) * 20 >= (total or info["listed"]) or not data.get("jobPostings"):
                break
        for r in rows[:details]:
            path = r["url"].split(f"/{site}", 1)[-1]
            d = http.get(f"{api}{path}")
            info_ = (d or {}).get("jobPostingInfo") if isinstance(d, dict) else None
            r["page_text"] = plain((info_ or {}).get("jobDescription"))
    elif kind == "amazon":
        for n in range(MAX_PAGES):
            data = http.get(f"{AMAZON}?country=IND&result_limit=100&offset={n * 100}&sort=recent")
            if not isinstance(data, dict):
                info["error"] = "no answer" if n == 0 else info.get("error")
                break
            got, total = parse_amazon(data, company)
            rows += got
            info["pages"], info["listed"] = n + 1, total
            if (n + 1) * 100 >= total or not data.get("jobs"):
                break
    else:
        raise ValueError(f"unknown source kind {kind}")
    return rows, info
