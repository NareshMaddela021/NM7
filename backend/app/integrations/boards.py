# ruff: noqa: E501
"""Integrations I6: public company job boards (the "Job sources" card, Admin → Integrations).

Some companies publish their own list of open jobs through their hiring system's PUBLIC job-board API. Nm7 reads
those lists (only for companies an admin approved) and sends the India jobs into the SAME intake as the morning job
collector (app/jobs/collector.handle): the same refusals (job boards, forms, staffing agencies, outside India), the
same duplicate keys (apply link, else company + title), the same original summaries and review reasons. Nothing is
written to the job board directly.

Systems and their public endpoints (each company's own list, never a job board such as Naukri or LinkedIn):
  greenhouse        GET  https://boards-api.greenhouse.io/v1/boards/<token>/jobs?content=true
  lever             GET  https://api.lever.co/v0/postings/<company>?mode=json
  ashby             GET  https://api.ashbyhq.com/posting-api/job-board/<org>
  smartrecruiters   GET  https://api.smartrecruiters.com/v1/companies/<id>/postings?country=in   (+ one GET per job)
  workday           POST https://<tenant>.wdN.myworkdayjobs.com/wday/cxs/<tenant>/<site>/jobs  (+ one GET per job)

Politeness:
- robots.txt of every host is read first and obeyed (cached a day in board_robots); a host whose robots.txt answers
  401 / 403 is off limits, an unreachable one (5xx, no answer) is skipped this time.
- A generic User-Agent (UA) with no personal data.
- At least GAP seconds between two requests to the same host; at most MAX_REQUESTS requests and PER_PASS companies in
  one pass, PASS_SECONDS of wall time; each approved company is read at most once every READ_EVERY.
- Timeouts on every request, at most MAX_BYTES read, no redirects; RETRIES retries with backoff on a timeout or a
  5xx; a host that answers 403 / 429 is left alone for the rest of the pass.
- Only the five API hosts above can ever be requested (ALLOWED), and job-board hosts never.

Behind site["integrations"]["boards_on"] (OFF by default): while it is off nothing is read by the scheduled pass.
Admin's Verify button (one request to one company's list) works while it is off, only when an admin presses it.
"""

import asyncio
import html
import json
import logging
import re
import time
import urllib.robotparser
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

import httpx

from app.core.db import BOARD_COMPANIES, BOARD_ROBOTS, JOBS
from app.core.time import now

log = logging.getLogger("nm7.integrations.boards")

UA = "Nm7JobSources/1.0 (+https://nm7.si/bot)"  # generic: no person's name or email
SYSTEMS = ("greenhouse", "lever", "ashby", "smartrecruiters", "workday")
SYSTEM_NAMES = {
    "greenhouse": "Greenhouse",
    "lever": "Lever",
    "ashby": "Ashby",
    "smartrecruiters": "SmartRecruiters",
    "workday": "Workday",
}
DATA_FILE = Path(__file__).with_name("boards_companies.json")
STATUSES = ("proposed", "approved", "off")

GAP = 2.0  # seconds between two requests to the same host
TIMEOUT = httpx.Timeout(20.0, connect=10.0)
RETRIES = 2
BACKOFF = (2.0, 6.0)  # seconds before retry 1 and retry 2
MAX_BYTES = 8_000_000
ROBOTS_KEEP = timedelta(days=1)
ROBOTS_RETRY = timedelta(hours=1)  # an unreachable robots.txt is asked again after this
READ_EVERY = timedelta(hours=20)  # "once a day", with slack for the pass timing
PER_PASS = 6  # companies read in one automation pass
MAX_REQUESTS = 150  # requests in one pass (robots.txt included)
PASS_SECONDS = 240  # no new company is started after this (the automation lease is 8 minutes)
MAX_JOBS = 80  # India jobs sent to the intake per company per read
DETAILS = 25  # per-job detail requests per company per read (SmartRecruiters, Workday)
WORKDAY_PAGES = 5  # 20 jobs a page
TRANSPORT: httpx.AsyncBaseTransport | None = None  # tests put an httpx.MockTransport here: never the network
SLEEP = asyncio.sleep  # tests replace it to see the waits without waiting
CLOCK = time.monotonic

ALLOWED = ("boards-api.greenhouse.io", "api.lever.co", "api.ashbyhq.com", "api.smartrecruiters.com")
WORKDAY_HOST = re.compile(r"^[a-z0-9-]+(\.wd\d{1,3})?\.myworkday(jobs|site)\.com$")
TOKEN = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")


# ---------- the company list ----------


@lru_cache(maxsize=1)
def _catalog() -> tuple[dict[str, Any], ...]:
    data = json.loads(DATA_FILE.read_text("utf-8"))
    out = []
    for c in data.get("companies") or []:
        if valid(c):
            out.append(c)
        else:
            log.warning("boards: a company in the starter list is not valid: %s", c.get("id"))
    return tuple(out)


def valid(c: dict[str, Any]) -> bool:
    if c.get("system") not in SYSTEMS or not TOKEN.match(str(c.get("token") or "")) or not c.get("id"):
        return False
    if c["system"] == "workday":
        return bool(WORKDAY_HOST.match(str(c.get("host") or "")) and TOKEN.match(str(c.get("site") or "")))
    return True


def catalog() -> dict[str, dict[str, Any]]:
    """The starter list (boards_companies.json) by id. Every entry is "proposed / unverified" until Admin acts."""
    return {c["id"]: c for c in _catalog()}


def switch_on(site: dict[str, Any]) -> bool:
    return bool((site.get("integrations") or {}).get("boards_on"))


# ---------- polite HTTP ----------


class Stop(Exception):
    """The pass's request budget is used up."""


def host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def allowed_host(host: str) -> bool:
    from app.autoapply.forms.polite import is_job_board

    if not host or is_job_board(host):
        return False
    return host in ALLOWED or bool(WORKDAY_HOST.match(host))


class Polite:
    """One pass's HTTP: robots.txt, the per-host gap, the request budget, retries, blocked hosts."""

    def __init__(self, db, budget: int | None = None):
        self.db = db
        self.budget = MAX_REQUESTS if budget is None else budget
        self.used = 0
        self.last: dict[str, float] = {}
        self.blocked: set[str] = set()
        self.robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.http: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "Polite":
        self.http = httpx.AsyncClient(
            timeout=TIMEOUT, transport=TRANSPORT, follow_redirects=False,
            headers={"User-Agent": UA, "Accept": "application/json"},
        )  # fmt: skip
        return self

    async def __aexit__(self, *exc: Any) -> None:
        if self.http:
            await self.http.aclose()

    async def _raw(self, method: str, url: str, body: Any = None) -> tuple[int | None, bytes, str]:
        """One request after the gap, with retries on timeouts and 5xx. (status, body, error)."""
        host = host_of(url)
        err = ""
        for attempt in range(RETRIES + 1):
            if self.used >= self.budget:
                raise Stop("budget")
            wait = GAP - (CLOCK() - self.last.get(host, -1e9))
            if wait > 0:
                await SLEEP(wait)
            self.last[host] = CLOCK()
            self.used += 1
            try:
                assert self.http is not None
                r = await self.http.request(method, url, json=body)
            except httpx.TimeoutException:
                err = "timeout"
            except httpx.HTTPError as e:
                err = type(e).__name__
            else:
                if r.status_code < 500 or attempt == RETRIES:
                    if len(r.content) > MAX_BYTES:
                        return r.status_code, b"", "too_big"
                    return r.status_code, r.content, ""
                err = f"http_{r.status_code}"
            if attempt < RETRIES:
                await SLEEP(BACKOFF[attempt])
        return None, b"", err

    async def robots_ok(self, url: str) -> bool:
        host = host_of(url)
        if host not in self.robots:
            self.robots[host] = await self._robots(host)
        rp = self.robots[host]
        return bool(rp) and rp.can_fetch(UA, url)

    async def _robots(self, host: str) -> urllib.robotparser.RobotFileParser | None:
        t = now()
        doc = await self.db[BOARD_ROBOTS].find_one({"_id": host})
        if doc and doc.get("until") and _aware(doc["until"]) > t:
            lines, state = doc.get("lines"), doc.get("state")
        else:
            code, raw, err = await self._raw("GET", f"https://{host}/robots.txt")
            if code == 200:
                state, lines = "ok", raw.decode("utf-8", "replace").splitlines()[:5000]
            elif code in (401, 403):
                state, lines = "forbidden", None  # robots.txt itself refused: the site is off limits
            elif code is not None and 400 <= code < 500:
                state, lines = "none", []  # no robots.txt: everything allowed
            else:
                state, lines = "unreachable", None  # 5xx or no answer: skip the host for now
            keep = ROBOTS_RETRY if state == "unreachable" else ROBOTS_KEEP
            await self.db[BOARD_ROBOTS].update_one(
                {"_id": host},
                {"$set": {"lines": lines, "state": state, "status": code, "error": err, "at": t, "until": t + keep}},
                upsert=True,
            )
        if lines is None:
            return None
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(lines)
        return rp

    async def fetch(self, method: str, url: str, body: Any = None) -> tuple[int | None, Any, str]:
        """(status, parsed JSON, error). Refused before sending: a host not on the list, robots.txt, a blocked host."""
        host = host_of(url)
        if not url.startswith("https://") or not allowed_host(host):
            return None, None, "not_allowed"
        if host in self.blocked:
            return None, None, "host_blocked"
        if not await self.robots_ok(url):
            return None, None, "robots"
        code, raw, err = await self._raw(method, url, body)
        if code in (403, 429):
            self.blocked.add(host)  # the site said no / slow down: left alone for the rest of the pass
            return code, None, "refused"
        if err:
            return code, None, err
        if code != 200:
            return code, None, f"http_{code}"
        try:
            return code, json.loads(raw or b"null"), ""
        except ValueError:
            return code, None, "bad_json"


def _aware(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=UTC)


# ---------- the readers: one public payload → collector jobs ----------


def text_of(raw: Any) -> str:
    """Plain text from an HTML fragment (Greenhouse sends it HTML-escaped)."""
    t = html.unescape(str(raw or ""))
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()[:60_000]


# Indian states and union territories by name (a place may give only the state: "Karnataka, IN")
STATES = re.compile(
    r"\b(karnataka|maharashtra|telangana|tamil ?nadu|andhra pradesh|kerala|gujarat|west bengal|uttar pradesh|"
    r"haryana|rajasthan|madhya pradesh|odisha|orissa|bihar|assam|jharkhand|chhattisgarh|uttarakhand|goa|"
    r"himachal pradesh|jammu|puducherry|pondicherry|delhi ncr|ncr)\b",
    re.I,
)
INDIA_WORD = re.compile(r"(?i:\b(india|bharat)\b)|(?<![A-Za-z])IND(?![A-Za-z])|^IN\s*-")
# another country named (not a city): "Hyderabad, Pakistan" or "Remote, US" is not India
ABROAD = re.compile(
    r"\b(pakistan|bangladesh|sri lanka|nepal|united states|usa|united kingdom|canada|germany|france|netherlands|"
    r"ireland|poland|spain|portugal|italy|singapore|malaysia|philippines|indonesia|vietnam|thailand|japan|china|"
    r"australia|new zealand|brazil|mexico|uae|united arab emirates|saudi arabia|qatar|egypt|kenya|nigeria|"
    r"south africa|israel|romania|czech|hungary|sweden|denmark|norway|finland|switzerland|austria|belgium|"
    r"argentina|colombia|chile|costa rica|ukraine|turkey|hong kong|taiwan|korea)\b|(?<![A-Za-z])(US|UK|USA)(?![A-Za-z])",
    re.I,
)


def _place_india(part: str) -> bool:
    from app.jobs import collector as col

    if INDIA_WORD.search(part):
        return not ABROAD.search(re.sub(r"(?i)\bindia\b", "", part)) or bool(re.search(r"(?i)\bindia\b", part))
    if ABROAD.search(part) or col.outside_india(part):
        return False
    return bool(col.cities_of(part)[0] or STATES.search(part))


def in_india(location: str) -> bool:
    """An India job (PR CJ): India, an Indian city or state, or remote in India is named, in at least one of the places
    listed ("Bengaluru or London", "Remote - India", "IND-Pune", "Karnataka, IN"), and that place is not abroad
    ("Hyderabad, Pakistan", "Remote, US", "London" are not). The collector's own checks run again at the intake."""
    loc = (location or "").strip()
    if not loc:
        return False
    parts = [p for p in re.split(r"\s*(?:;|\||/|\n|\bor\b|\band\b)\s*", loc) if p.strip()]
    return any(_place_india(p) for p in parts)


def _pick(*locs: str) -> str:
    """The first place that is in India, else all of them joined (so the India check can still see them)."""
    locs = tuple(x.strip() for x in locs if x and str(x).strip())
    for x in locs:
        if in_india(x):
            return x
    return "; ".join(dict.fromkeys(locs))


def _iso_ms(ms: Any) -> str:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, UTC).isoformat()[:25]
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def _job(
    c: dict[str, Any], title: Any, url: Any, location: str, posted: Any = "", page: str = "", exp: str = ""
) -> dict[str, Any]:
    return {
        "company": str(c.get("name") or "")[:100], "title": " ".join(str(title or "").split())[:160],
        "apply_url": str(url or "").strip(), "location": " ".join(location.split())[:300],
        "posted": str(posted or "")[:40], "exp_text": exp[:200], "system": c["system"], "page_text": page[:60_000],
    }  # fmt: skip


def parse_greenhouse(c: dict[str, Any], payload: Any) -> list[dict[str, Any]]:
    out = []
    for j in (payload or {}).get("jobs") or [] if isinstance(payload, dict) else []:
        if not isinstance(j, dict):
            continue
        offices = [o.get("location") or o.get("name") or "" for o in j.get("offices") or [] if isinstance(o, dict)]
        loc = _pick((j.get("location") or {}).get("name") or "", *offices)
        out.append(
            _job(
                c,
                j.get("title"),
                j.get("absolute_url"),
                loc,
                j.get("first_published") or j.get("updated_at"),
                text_of(j.get("content")),
            )
        )
    return out


def parse_lever(c: dict[str, Any], payload: Any) -> list[dict[str, Any]]:
    out = []
    for j in payload if isinstance(payload, list) else []:
        if not isinstance(j, dict):
            continue
        cat = j.get("categories") or {}
        loc = _pick(cat.get("location") or "", *(cat.get("allLocations") or []))
        if str(j.get("country") or "").upper() == "IN" and not in_india(loc):
            loc = f"{loc}, India" if loc else "India"
        if str(j.get("workplaceType") or "").lower() == "remote" and "remote" not in loc.lower():
            loc = f"{loc} (Remote)"
        parts = [j.get("descriptionPlain") or text_of(j.get("description"))]
        for li in j.get("lists") or []:
            if isinstance(li, dict):
                parts.append(f"{li.get('text') or ''}\n{text_of(li.get('content'))}")
        parts.append(j.get("additionalPlain") or text_of(j.get("additional")))
        page = "\n\n".join(p.strip() for p in parts if p and str(p).strip())
        out.append(
            _job(c, j.get("text"), j.get("hostedUrl") or j.get("applyUrl"), loc, _iso_ms(j.get("createdAt")), page)
        )
    return out


def parse_ashby(c: dict[str, Any], payload: Any) -> list[dict[str, Any]]:
    out = []
    for j in (payload or {}).get("jobs") or [] if isinstance(payload, dict) else []:
        if not isinstance(j, dict) or j.get("isListed") is False:
            continue
        more = [s.get("location") or "" for s in j.get("secondaryLocations") or [] if isinstance(s, dict)]
        loc = _pick(j.get("location") or "", *more)
        country = str((((j.get("address") or {}).get("postalAddress")) or {}).get("addressCountry") or "")
        if re.fullmatch(r"(?i)india|in", country.strip()) and not in_india(loc):
            loc = f"{loc}, India" if loc else "India"
        if (j.get("isRemote") or str(j.get("workplaceType") or "").lower() == "remote") and "remote" not in loc.lower():
            loc = f"{loc} (Remote)"
        page = j.get("descriptionPlain") or text_of(j.get("descriptionHtml"))
        out.append(_job(c, j.get("title"), j.get("jobUrl") or j.get("applyUrl"), loc, j.get("publishedAt"), page))
    return out


def parse_smartrecruiters(c: dict[str, Any], payload: Any) -> list[dict[str, Any]]:
    out = []
    for j in (payload or {}).get("content") or [] if isinstance(payload, dict) else []:
        if not isinstance(j, dict) or not j.get("id"):
            continue
        lo = j.get("location") or {}
        country = str(lo.get("country") or "").lower()
        loc = ", ".join(
            x for x in (lo.get("city"), lo.get("region"), "India" if country == "in" else lo.get("country")) if x
        )
        if lo.get("remote"):
            loc = f"{loc} (Remote)"
        pid = quote(str(j["id"]), safe="")
        job = _job(c, j.get("name"), f"https://jobs.smartrecruiters.com/{quote(c['token'], safe='')}/{pid}", loc,
                   j.get("releasedDate"), "", str((j.get("experienceLevel") or {}).get("label") or ""))  # fmt: skip
        job["_detail"] = f"https://api.smartrecruiters.com/v1/companies/{quote(c['token'], safe='')}/postings/{pid}"
        out.append(job)
    return out


def detail_smartrecruiters(job: dict[str, Any], payload: Any) -> None:
    sec = ((payload or {}).get("jobAd") or {}).get("sections") or {} if isinstance(payload, dict) else {}
    parts = [f"{(sec.get(k) or {}).get('title') or ''}\n{text_of((sec.get(k) or {}).get('text'))}" for k in
             ("jobDescription", "qualifications", "additionalInformation", "companyDescription") if isinstance(sec.get(k), dict)]  # fmt: skip
    job["page_text"] = "\n\n".join(p.strip() for p in parts if p.strip())[:60_000]


def workday_base(c: dict[str, Any]) -> str:
    return f"https://{c['host']}/wday/cxs/{quote(c['token'], safe='')}/{quote(c['site'], safe='')}"


def workday_page(c: dict[str, Any]) -> str:
    """The company's own Workday careers page (where a job's Apply goes). wdN.myworkdaysite.com serves many
    companies and carries the tenant in the path."""
    site = quote(c["site"], safe="")
    if str(c["host"]).endswith(".myworkdaysite.com"):
        return f"https://{c['host']}/recruiting/{quote(c['token'], safe='')}/{site}"
    return f"https://{c['host']}/{site}"


def parse_workday(c: dict[str, Any], payload: Any) -> list[dict[str, Any]]:
    out = []
    for j in (payload or {}).get("jobPostings") or [] if isinstance(payload, dict) else []:
        path = str((j or {}).get("externalPath") or "") if isinstance(j, dict) else ""
        if not path.startswith("/job/") or ".." in path:
            continue
        loc = str(j.get("locationsText") or "")
        job = _job(c, j.get("title"), workday_page(c) + path, loc)
        job["_detail"] = workday_base(c) + path
        job["_maybe"] = bool(re.fullmatch(r"\s*\d+\s+locations?\s*", loc, re.I))  # "2 Locations": the detail says which
        out.append(job)
    return out


def detail_workday(job: dict[str, Any], payload: Any) -> None:
    info = (payload or {}).get("jobPostingInfo") or {} if isinstance(payload, dict) else {}
    places = [info.get("location") or "", *[x for x in info.get("additionalLocations") or [] if isinstance(x, str)]]
    country = str((info.get("country") or {}).get("descriptor") or "") if isinstance(info.get("country"), dict) else ""
    loc = _pick(*places)
    if country.lower() == "india" and not in_india(loc):
        loc = f"{loc}, India" if loc else "India"
    if loc:
        job["location"] = " ".join(loc.split())[:300]
    job["page_text"] = text_of(info.get("jobDescription"))
    job["posted"] = str(info.get("startDate") or "")[:40]
    job["_maybe"] = False


PARSERS = {"greenhouse": parse_greenhouse, "lever": parse_lever, "ashby": parse_ashby,
           "smartrecruiters": parse_smartrecruiters, "workday": parse_workday}  # fmt: skip
DETAILS_OF = {"smartrecruiters": detail_smartrecruiters, "workday": detail_workday}


def list_request(c: dict[str, Any], offset: int = 0) -> tuple[str, str, Any]:
    """(method, url, body) of a company's public list."""
    t = quote(c["token"], safe="")
    match c["system"]:
        case "greenhouse":
            return "GET", f"https://boards-api.greenhouse.io/v1/boards/{t}/jobs?content=true", None
        case "lever":
            return "GET", f"https://api.lever.co/v0/postings/{t}?mode=json", None
        case "ashby":
            return "GET", f"https://api.ashbyhq.com/posting-api/job-board/{t}", None
        case "smartrecruiters":
            return (
                "GET",
                f"https://api.smartrecruiters.com/v1/companies/{t}/postings?country=in&limit=100&offset={offset}",
                None,
            )
        case _:
            return (
                "POST",
                workday_base(c) + "/jobs",
                {"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": "India"},
            )


async def read_list(http: Polite, c: dict[str, Any]) -> tuple[list[dict[str, Any]], int | None, str]:
    """Every job of the company's public list (Workday: up to WORKDAY_PAGES pages). (jobs, status, error)."""
    jobs: list[dict[str, Any]] = []
    method, url, body = list_request(c)
    code, data, err = await http.fetch(method, url, body)
    if err:
        return [], code, err
    jobs += PARSERS[c["system"]](c, data)
    if c["system"] == "workday":
        total = int((data or {}).get("total") or 0) if isinstance(data, dict) else 0
        page = 1
        while page < WORKDAY_PAGES and page * 20 < total:
            method, url, body = list_request(c, page * 20)
            code2, more, err2 = await http.fetch(method, url, body)
            if err2:
                break
            got = parse_workday(c, more)
            if not got:
                break
            jobs += got
            page += 1
    return jobs, code, ""


async def india_jobs(http: Polite, c: dict[str, Any], jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The India jobs (detail pages fetched where the system keeps the description there), at most MAX_JOBS."""
    keep = [j for j in jobs if j.get("apply_url") and j.get("title") and (in_india(j["location"]) or j.get("_maybe"))]
    detail = DETAILS_OF.get(c["system"])
    n = 0
    for j in keep:
        if not detail or not j.get("_detail"):
            continue
        if n >= DETAILS:
            break
        n += 1
        try:
            _code, data, err = await http.fetch("GET", j["_detail"])
        except Stop:
            break
        if not err:
            detail(j, data)
    out = [j for j in keep if in_india(j["location"]) and not j.get("_maybe")][:MAX_JOBS]
    return [{k: v for k, v in j.items() if not k.startswith("_")} for j in out]


# ---------- into the collector's intake ----------


async def ingest(db, c: dict[str, Any], jobs: list[dict[str, Any]]) -> dict[str, int]:
    """Each job through app/jobs/collector.handle (its checks, duplicates, summaries, review reasons); the stored job
    is then marked as coming from this company's public board (a field the collector never touches)."""
    from app.jobs import collector as col

    counts = {k: 0 for k in ("created", "updated", "skipped", "review", "closed", "rejected")}
    sem = asyncio.Semaphore(col.PARALLEL)
    mark = {"company": c["id"], "name": c["name"], "system": c["system"]}
    async with col.INTAKE:  # one intake at a time on this server, as for the collector's uploads
        for i in range(0, len(jobs), col.GROUP):
            results = await asyncio.gather(*(col.handle(db, j, False, sem) for j in jobs[i : i + col.GROUP]))
            for r in results:
                counts[r["result"]] = counts.get(r["result"], 0) + 1
                if r.get("id") and r["result"] in ("created", "updated", "review"):
                    await db[JOBS].update_one(
                        {"_id": r["id"]},
                        {"$set": {"public_board": {**mark, "at": now()}}},
                    )
    return counts


async def read_company(db, http: Polite, c: dict[str, Any]) -> dict[str, Any]:
    from app.integrations import stats

    t = now()
    jobs, code, err = await read_list(http, c)
    india = await india_jobs(http, c, jobs) if not err else []
    counts = await ingest(db, c, india) if india else {}
    result = {"at": t, "ok": not err, "status": code, "error": err, "found": len(jobs), "india": len(india), **counts}
    await db[BOARD_COMPANIES].update_one({"_id": c["id"]}, {"$set": {"last_read": result}}, upsert=True)
    await stats.note_boards(db, c["system"], {"companies": 1, "found": len(jobs), "india": len(india),
                                              **{k: v for k, v in counts.items() if k != "closed"}})  # fmt: skip
    return result


async def due(db, limit: int = PER_PASS) -> list[dict[str, Any]]:
    """Approved companies not read for READ_EVERY, oldest first (never read: first)."""
    cut = now() - READ_EVERY
    q = {"status": "approved", "$or": [{"last_read.at": None}, {"last_read.at": {"$lt": cut}}]}
    rows = await db[BOARD_COMPANIES].find(q, {"_id": 1, "last_read.at": 1}).sort("last_read.at", 1).to_list(1000)
    cat = catalog()
    return [cat[r["_id"]] for r in rows if r["_id"] in cat][:limit]


async def run(db, limit: int = PER_PASS) -> dict[str, int]:
    """One pass (the automation pass, or Admin's "Read now"): approved companies that are due. Nothing at all while
    the switch is off."""
    from app.audit import audit
    from app.automation import release_lease, take_lease
    from app.site import get_site

    if not switch_on(await get_site(db)):
        return {"companies": 0}
    todo = await due(db, limit)
    if not todo:
        return {"companies": 0}
    if not await take_lease(db, "public_boards", timedelta(minutes=10)):
        return {"companies": 0}
    total: dict[str, int] = {
        "companies": 0,
        "found": 0,
        "india": 0,
        "created": 0,
        "updated": 0,
        "review": 0,
        "rejected": 0,
    }
    start = CLOCK()
    try:
        async with Polite(db) as http:
            for c in todo:
                if CLOCK() - start > PASS_SECONDS:
                    break
                try:
                    r = await read_company(db, http, c)
                except Stop:
                    break
                except Exception:  # one company's surprise never stops the others
                    log.exception("boards: reading %s failed", c["id"])
                    continue
                total["companies"] += 1
                for k in total:
                    if k != "companies":
                        total[k] += int(r.get(k) or 0)
    finally:
        await release_lease(db, "public_boards")
    if total["companies"]:
        await audit(db, None, "integrations.boards_read", target=None, data=total, ip=None)
    return total


# ---------- Admin: verify one company's token ----------


async def verify(db, c: dict[str, Any]) -> dict[str, Any]:
    """One request to the company's public list (robots.txt first): does the token answer, and how many jobs (and
    India jobs) does it list? Only when an admin presses Verify. Nothing is sent to the job board."""
    async with Polite(db, budget=4) as http:
        try:
            method, url, body = list_request(c)
            code, data, err = await http.fetch(method, url, body)
        except Stop:
            code, data, err = None, None, "budget"
    jobs = [] if err else PARSERS[c["system"]](c, data)
    india = sum(1 for j in jobs if in_india(j["location"]) or j.get("_maybe"))
    out = {"at": now(), "ok": not err, "status": code, "error": err, "jobs": len(jobs), "india": india}
    await db[BOARD_COMPANIES].update_one({"_id": c["id"]}, {"$set": {"verify": out}}, upsert=True)
    return out


# ---------- what the pages show ----------


async def live_counts(db) -> dict[str, int]:
    """Live numbers for the "Job sources" card: jobs on the board from public company boards, companies approved."""
    jobs = await db[JOBS].count_documents({"public_board": {"$exists": True}, "status": "active"})
    approved = await db[BOARD_COMPANIES].count_documents({"status": "approved"})
    return {"jobs": jobs, "companies": approved}


async def card(db, site: dict[str, Any]) -> dict[str, Any]:
    n = await live_counts(db)
    return {"key": "sources", "status": "on" if switch_on(site) else "soon", **n}


async def company_rows(db) -> list[dict[str, Any]]:
    from app.me.service import ms

    state = {d["_id"]: d async for d in db[BOARD_COMPANIES].find({})}
    rows = []
    for cid, c in catalog().items():
        s = state.get(cid) or {}
        v, lr = s.get("verify") or {}, s.get("last_read") or {}
        rows.append({
            "id": cid, "name": c["name"], "system": c["system"], "token": c["token"],
            "host": c.get("host") or "", "site": c.get("site") or "", "careersUrl": c.get("careersUrl") or "",
            "status": s.get("status") or c.get("status") or "proposed", "verified": bool(v.get("ok")),
            "verify": {"at": ms(v.get("at")), "ok": bool(v.get("ok")), "status": v.get("status"), "error": v.get("error") or "",
                       "jobs": int(v.get("jobs") or 0), "india": int(v.get("india") or 0)} if v else None,
            "lastRead": {"at": ms(lr.get("at")), "ok": bool(lr.get("ok")), "error": lr.get("error") or "", "found": int(lr.get("found") or 0),
                         "india": int(lr.get("india") or 0), "created": int(lr.get("created") or 0)} if lr else None,
        })  # fmt: skip
    return rows
