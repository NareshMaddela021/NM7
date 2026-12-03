"""Companies behind the jobs from careers pages (collection job_companies): one record per company name.

The jobs the collector brings in carry only the company's name and the apply link. This keeps one record per company,
so every job of that company can show the same logo and "About the company" (added by later steps), and links every
job to it (jobs.company_key).

How records are matched (Naresh, 2 Dec):
- By the company's name, cleaned of letter case, punctuation and legal endings (Pvt Ltd, Limited, Inc, LLP...).
  "Zensar Technologies" and "Zensar RPG" stay two companies; "TCS" and "Tata Consultancy Services" too.
- Never by website: one careers site or hiring system often serves several companies (peoplestrong.com hosts L&T,
  HDFC ERGO and Equitas; marsh.com serves Mercer and Oliver Wyman). Companies whose checked website is the same are
  listed in Admin as "possible duplicates"; a person merges true duplicates (GSK / GSK Pharmaceuticals India) with
  one click, and a merged name's jobs, now and later, go to the company it was merged into. A merge can be undone.

The website: taken from the jobs' apply links when they point at the company's own site (not a hiring system or a
job board) and the address looks like the company's name ("checked"). Otherwise it is kept as a suggestion for Admin
to check ("to check"), and nothing that needs the official site (the logo, the About text) uses it until a person
confirms it. A website set by Admin is never changed by the daily sync.

  sync(db)          once a day (automation) and from Admin: records, job counts, websites, jobs.company_key
  link_job(db, j)   the collector, for each new job: the job's company_key (the record is made if it is new)

Admin ("jobs"):
  GET  /api/admin/job-companies?q=&page=&filter=all|website_check|no_website    most jobs first
  GET  /api/admin/job-companies/duplicates
  PUT  /api/admin/job-companies/{key} {name?, website?}
  POST /api/admin/job-companies/merge {from, into}
  POST /api/admin/job-companies/{key}/unmerge
  POST /api/admin/job-companies/sync
Public:
  GET  /api/job-companies/{slug}?page=      the company and its open jobs (the company page, a later step)
"""

import re
import time
from collections import Counter, defaultdict
from typing import Any
from urllib.parse import urlsplit

from fastapi import APIRouter, Query, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core.db import DB, JOB_COMPANIES, JOBS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.me.service import ms

public = APIRouter(prefix="/api/job-companies", tags=["job board"])
admin = APIRouter(prefix="/api/admin/job-companies", tags=["job board"])

PAGE = 50
SIZES = ("1-50", "51-200", "201-1,000", "1,001-5,000", "5,001-10,000", "10,000+")  # employees (About the company)
PUBLIC_PAGE = 20
LEGAL = re.compile(r"\b(private|pvt|limited|ltd|llp|inc|incorporated|corp|corporation|plc|gmbh|co|company)\b\.?", re.I)
# hiring systems and careers-site hosts that serve many companies: never a company's own website
SHARED_HOSTS = (
    "myworkdayjobs.", "workday.", "greenhouse.io", "lever.co", "smartrecruiters.", "zohorecruit.", "zoho.",
    "darwinbox.", "icims.", "taleo.", "successfactors.", "oraclecloud.", "oracle.com", "freshteam.", "keka.",
    "ashbyhq.", "bamboohr.", "recruitee.", "workable.", "jobvite.", "breezy.hr", "teamtailor.", "personio.",
    "superset.", "peoplestrong.", "phenompeople.", "eightfold.", "avature.", "brassring.", "turbohire.", "ripplehire.",
    "hirepro.", "skillate.", "springrecruit.", "mynexthire.", "ultipro.", "paycom.", "adp.com", "jibeapply.",
    "careers-page.", "applytojob.", "pinpointhq.", "rippling.", "kenexa.", "csod.com", "cornerstoneondemand.",
    "naukri.", "linkedin.", "indeed.", "glassdoor.", "foundit.", "monster.", "instahyre.", "cutshort.", "wellfound.",
    "hirist.", "iimjobs.", "shine.com", "apna.co", "workindia.", "internshala.", "google.com", "forms.gle",
)  # fmt: skip
# second-level names under a country code (example.co.in, idfcfirst.bank.in): the address is one label longer
SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu", "res", "gen", "firm", "ind", "bank", "biz", "ltd", "plc"}
STOP = {"india", "the", "and", "of", "group", "global", "services", "solutions", "technologies", "technology", "labs"}


def clean_name(name: str) -> str:
    return re.sub(r"\s+", " ", str(name or "")).strip()[:100]


def company_key(name: str) -> str:
    """ "Infosys Ltd." and "INFOSYS LIMITED" → "infosys"; "Larsen & Toubro" → "larsen-toubro". Also the slug."""
    s = LEGAL.sub(" ", clean_name(name).lower().replace("&", " "))
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:80] or "company"


def host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def site_domain(host: str) -> str:
    """careers.example.co.in → example.co.in; jobs.example.com → example.com."""
    parts = [p for p in host.split(".") if p]
    if len(parts) < 2:
        return ""
    n = 3 if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL else 2
    return ".".join(parts[-n:])


def own_site(url: str) -> str:
    """The company's own website from an apply link, or "" when the link is a hiring system or a job board."""
    host = host_of(url)
    if not host or re.fullmatch(r"[\d.]+|\[.*\]", host):
        return ""
    if any(s in host + "/" for s in SHARED_HOSTS):
        return ""
    return site_domain(host)


def looks_like(name: str, domain: str) -> bool:
    """Does the address look like the company's name? ey.com for EY, ihcltata.com for Taj (IHCL), mahindracareers.com
    for Mahindra & Mahindra; not dhl.com for Blue Dart, not cisco.com for Splunk India."""
    label = re.sub(r"[^a-z0-9]", "", domain.split(".")[0])
    every = re.findall(r"[a-z0-9]+", LEGAL.sub(" ", name.lower().replace("&", " ")))
    words = [w for w in every if w not in STOP]
    if not label or not words:
        return False
    if label in ("".join(words), "".join(every), "".join(w[0] for w in every), "".join(w[0] for w in words)):
        return True  # the whole name, or its initials (tcs.com for Tata Consultancy Services)
    return any((len(w) >= 4 and w in label) or (len(w) >= 2 and w == label) for w in words)


def logo_url(c: dict[str, Any]) -> str:
    """The logo's address on our own site (app/jobs/company_logos.py), or "" (pages show the letter tile)."""
    lg = c.get("logo") or {}
    return f"/co-logo/{c['_id']}.webp?v={lg['v']}" if lg.get("v") and not c.get("logo_off") else ""


def out(c: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": c["_id"], "slug": c["_id"], "name": c["name"], "aliases": c.get("aliases") or [],
        "mergedInto": c.get("merged_into"), "jobs": c.get("jobs", 0), "website": c.get("website") or "",
        "websiteFrom": c.get("website_from") or "", "websiteSuggested": c.get("website_suggested") or "",
        "logo": logo_url(c), "logoFrom": (c.get("logo") or {}).get("from") or "", "logoOff": bool(c.get("logo_off")),
        "logoError": (c.get("logo_try") or {}).get("error") or "",
        "about": c.get("about") or "", "facts": c.get("facts") or {}, "aboutFrom": c.get("about_from") or "",
        "aboutOff": bool(c.get("about_off")), "aboutError": (c.get("about_try") or {}).get("error") or "",
        "aboutSources": c.get("about_sources") or [],
        "updatedAt": ms(c.get("updated_at")),
    }  # fmt: skip


# --- what pages show (step 4) ---------------------------------------------------------------------------------------
# /jobs shows 20 cards a page: each card's logo comes from this small map (one entry per company with a logo, at most a
# few hundred), loaded at most every LOGO_TTL seconds per server, so the list costs no extra database reads.
LOGO_TTL = 300
_logos: dict[str, Any] = {"at": -1e9, "map": {}}


async def refresh_logos(db) -> None:
    from app.core.config import get_settings

    ttl = 0 if get_settings().app_env == "test" else LOGO_TTL  # tests: never a map left over from another test
    if time.monotonic() - _logos["at"] < ttl:
        return
    _logos["at"] = time.monotonic()  # one load at a time; a failed load keeps the old map
    m: dict[str, str] = {}
    async for c in db[JOB_COMPANIES].find({"logo.v": {"$exists": True}}, {"logo": 1, "logo_off": 1, "merged_into": 1}):
        if (u := logo_url(c)) and not c.get("merged_into"):
            m[c["_id"]] = u
    _logos["map"] = m


def logo_for(key: str | None) -> str:
    return _logos["map"].get(key or "", "")


def forget_logos() -> None:
    """After an Admin change: the next page load reads the map again (this server; others within LOGO_TTL)."""
    _logos["at"] = -1e9


async def card(db, key: str | None) -> dict[str, Any] | None:
    """The job page's "About the company": logo, name, website, the 2-3 lines and facts, and how many open jobs."""
    if not key:
        return None
    c = await db[JOB_COMPANIES].find_one({"_id": key})
    if c and c.get("merged_into"):
        c = await db[JOB_COMPANIES].find_one({"_id": c["merged_into"]})
    if not c:
        return None
    off = bool(c.get("about_off"))
    return {
        "slug": c["_id"], "name": c["name"], "logo": logo_url(c), "website": c.get("website") or "",
        "about": "" if off else c.get("about") or "", "facts": {} if off else c.get("facts") or {},
        "jobs": c.get("jobs", 0),
    }  # fmt: skip


async def company_page_for(db, slug: str) -> dict[str, Any] | None:
    """/companies/<slug> for a careers-page company (no Nm7 account): the same shape the account page uses
    (app/companies/dashboard.py company_page), trust "careers"; None when there is no such company."""
    from app.jobs.public import public_out

    c = await card(db, slug[:80])
    if not c:
        return None
    f = {"company_key": c["slug"], "status": "active", "demo": {"$ne": True}}
    jobs = [public_out(j) async for j in db[JOBS].find(f).sort("posted_at", -1).limit(60)]
    return {
        "slug": c["slug"], "name": c["name"], "about": c["about"], "website": c["website"], "logo": c["logo"],
        "industry": c["facts"].get("industry") or "", "size": "", "facts": c["facts"], "kind": "company",
        "trust": "careers", "score": None, "parts": [], "replyDays": None, "jobs": jobs, "jobsTotal": c["jobs"],
        "hiredIn30": False, "fromCareersPage": True,
    }  # fmt: skip


async def target_of(db, key: str) -> str:
    """Where a name's jobs go: the record itself, or the company it was merged into (one step; merges don't chain)."""
    c = await db[JOB_COMPANIES].find_one({"_id": key}, {"merged_into": 1})
    return (c or {}).get("merged_into") or key


async def link_job(db, name: str) -> str:
    """The collector, for a new job: makes the record if it is new and returns the job's company_key."""
    name = clean_name(name)
    key = company_key(name)
    t = now()
    await db[JOB_COMPANIES].update_one(
        {"_id": key},
        {"$setOnInsert": {"name": name, "aliases": [name], "merged_into": None, "jobs": 0, "website": "",
                          "website_from": "", "website_suggested": "", "created_at": t, "updated_at": t}},
        upsert=True,
    )  # fmt: skip
    return await target_of(db, key)


async def sync(db) -> dict[str, int]:
    """Records for every company with jobs from careers pages, their open-job counts and websites, and each job's
    company_key. Safe to run any time; changes only what differs."""
    names: dict[str, Counter] = defaultdict(Counter)  # key -> name as written -> jobs
    sites: dict[str, Counter] = defaultdict(Counter)  # key -> own-site domain -> jobs
    open_jobs: Counter = Counter()
    async for j in db[JOBS].find({"source": "collector"}, {"company.name": 1, "apply.url": 1, "status": 1}):
        name = clean_name((j.get("company") or {}).get("name"))
        if not name:
            continue
        k = company_key(name)
        names[k][name] += 1
        if j.get("status") == "active":
            open_jobs[k] += 1
            if d := own_site((j.get("apply") or {}).get("url") or ""):
                sites[k][d] += 1
    t = now()
    made = changed = linked = 0
    existing = {c["_id"]: c async for c in db[JOB_COMPANIES].find({})}
    for k, written in names.items():
        name = written.most_common(1)[0][0]
        sets: dict[str, Any] = {"aliases": sorted(set(written) | set((existing.get(k) or {}).get("aliases") or []))}
        c = existing.get(k)
        if (c or {}).get("website_from") != "admin":
            top = sites[k].most_common(1)
            dom = top[0][0] if top and top[0][1] * 2 > sum(sites[k].values()) else ""
            if dom and looks_like(name, dom):
                sets.update(website=f"https://{dom}", website_from="apply", website_suggested="")
            else:
                sets.update(website="", website_from="", website_suggested=f"https://{dom}" if dom else "")
        if not c:
            await db[JOB_COMPANIES].insert_one({"_id": k, "name": name, "merged_into": None, "jobs": 0,
                                                "created_at": t, "updated_at": t, **sets})  # fmt: skip
            made += 1
        elif any(c.get(f) != v for f, v in sets.items()):
            await db[JOB_COMPANIES].update_one({"_id": k}, {"$set": {**sets, "updated_at": t}})
            changed += 1
    merged = {k: c["merged_into"] for k, c in existing.items() if c.get("merged_into")}
    counts: Counter = Counter()
    for k, n in open_jobs.items():
        counts[merged.get(k, k)] += n
    for k in set(names) | set(existing):
        target = merged.get(k, k)
        for name in names.get(k, ()):
            r = await db[JOBS].update_many(
                {"source": "collector", "company.name": name, "company_key": {"$ne": target}},
                {"$set": {"company_key": target}},
            )
            linked += r.modified_count
    async for c in db[JOB_COMPANIES].find({}, {"jobs": 1, "merged_into": 1}):
        n = 0 if c.get("merged_into") else counts.get(c["_id"], 0)
        if c.get("jobs") != n:
            await db[JOB_COMPANIES].update_one({"_id": c["_id"]}, {"$set": {"jobs": n}})
    return {"companies": len(names), "made": made, "changed": changed, "jobs_linked": linked}


async def sync_if_due(db) -> int:
    """The automation pass: once an IST day. Returns the number of jobs newly linked."""
    from app.core.db import SETTINGS

    day = now().astimezone(IST).date().isoformat()
    if ((await db[SETTINGS].find_one({"_id": "job_companies_sync"})) or {}).get("day") == day:
        return 0
    await db[SETTINGS].update_one({"_id": "job_companies_sync"}, {"$set": {"day": day}}, upsert=True)
    return (await sync(db))["jobs_linked"]


async def duplicates(db) -> list[dict[str, Any]]:
    """Companies whose checked website is the same: maybe one company written two ways, maybe sister brands."""
    by: dict[str, list[dict[str, Any]]] = defaultdict(list)
    async for c in db[JOB_COMPANIES].find({"merged_into": None, "website": {"$ne": ""}}):
        by[site_domain(host_of(c["website"]))].append(c)
    groups = [
        {"website": f"https://{d}", "companies": [out(c) for c in sorted(cs, key=lambda c: -c.get("jobs", 0))]}
        for d, cs in by.items()
        if d and len(cs) > 1
    ]
    return sorted(groups, key=lambda g: -sum(c["jobs"] for c in g["companies"]))


# --- Admin ----------------------------------------------------------------------------------------------------------


@admin.get("")
async def list_companies(
    db: DB,
    _: AdminAuth("jobs"),
    q: str = Query("", max_length=80),
    page: int = Query(1, ge=1, le=200),
    filter: str = Query("all", max_length=20),
) -> dict[str, Any]:
    f: dict[str, Any] = {"merged_into": None}
    if q.strip():
        words = re.escape(q.strip())
        f["$or"] = [{"name": {"$regex": words, "$options": "i"}}, {"_id": {"$regex": re.escape(company_key(q))}}]
    if filter == "website_check":
        f["website"], f["website_suggested"] = "", {"$ne": ""}
    elif filter == "no_website":
        f["website"], f["website_suggested"] = "", ""
    total = await db[JOB_COMPANIES].count_documents(f)
    cur = db[JOB_COMPANIES].find(f).sort([("jobs", -1), ("_id", 1)]).skip((page - 1) * PAGE).limit(PAGE)
    return {"items": [out(c) async for c in cur], "total": total, "page": page, "pages": max(1, -(-total // PAGE))}


@admin.get("/duplicates")
async def list_duplicates(db: DB, _: AdminAuth("jobs")) -> list[dict[str, Any]]:
    return await duplicates(db)


class CompanyIn(CamelModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    website: str | None = Field(None, max_length=200)  # "" clears it
    # About the company (Admin's text is never replaced by the AI; "" clears it)
    about: str | None = Field(None, max_length=600)
    industry: str | None = Field(None, max_length=40)
    size: str | None = Field(None, max_length=20)
    hq: str | None = Field(None, max_length=60)
    founded: int | None = Field(None, ge=1600, le=2100)


def web(v: str) -> str:
    v = v.strip()
    if not v:
        return ""
    if not re.match(r"^https?://", v, re.I):
        v = "https://" + v
    host = host_of(v)
    if not host or "." not in host or any(s in host + "/" for s in SHARED_HOSTS):
        raise ApiError(400, "bad_website", "Give the company's own website, like example.com (not a hiring system).")
    return f"https://{host.removeprefix('www.')}"


@admin.put("/{key}")
async def edit(key: str, body: CompanyIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    c = await db[JOB_COMPANIES].find_one({"_id": key[:80]})
    if not c:
        raise ApiError(404, "not_found", "No such company.")
    sets: dict[str, Any] = {"updated_at": now()}
    if body.name is not None:
        sets["name"] = clean_name(body.name)
    if body.website is not None:
        w = web(body.website)
        sets.update(website=w, website_from="admin" if w else "", website_suggested="")
    if body.about is not None:
        about = " ".join(body.about.split())
        sets.update(about=about, about_from="admin" if about else "", about_off=False)
    fact_fields = {"industry", "size", "hq", "founded"} & body.model_fields_set
    if fact_fields:
        if body.size and body.size not in SIZES:
            raise ApiError(400, "bad_size", f"Size is one of: {', '.join(SIZES)}.")
        facts = dict(c.get("facts") or {})
        for f in fact_fields:
            v = getattr(body, f)
            v = " ".join(v.split()) if isinstance(v, str) else v
            if v in (None, ""):
                facts.pop(f, None)
            else:
                facts[f] = v
        sets.update(facts=facts, about_from="admin")
    await db[JOB_COMPANIES].update_one({"_id": c["_id"]}, {"$set": sets})
    await audit(db, auth.user.id, "job_company.edited", target=c["_id"],
                data={k: v for k, v in sets.items() if k != "updated_at"}, ip=client_ip(request))  # fmt: skip
    return out(await db[JOB_COMPANIES].find_one({"_id": c["_id"]}))


class MergeIn(CamelModel):
    from_key: str = Field(alias="from", min_length=1, max_length=80)
    into: str = Field(min_length=1, max_length=80)


@admin.post("/merge")
async def merge(body: MergeIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    src = await db[JOB_COMPANIES].find_one({"_id": body.from_key})
    dst = await db[JOB_COMPANIES].find_one({"_id": body.into})
    if not src or not dst:
        raise ApiError(404, "not_found", "No such company.")
    if src["_id"] == dst["_id"] or dst.get("merged_into"):
        raise ApiError(400, "bad_merge", "Merge into a company that isn't itself merged into another.")
    if await db[JOB_COMPANIES].count_documents({"merged_into": src["_id"]}):
        raise ApiError(400, "bad_merge", "Other names are merged into this one: undo those first.")
    t = now()
    sets = {"merged_into": dst["_id"], "jobs": 0, "updated_at": t}
    await db[JOB_COMPANIES].update_one({"_id": src["_id"]}, {"$set": sets})
    moved = await db[JOBS].update_many({"company_key": src["_id"]}, {"$set": {"company_key": dst["_id"]}})
    await db[JOB_COMPANIES].update_one(
        {"_id": dst["_id"]},
        {"$inc": {"jobs": src.get("jobs", 0)}, "$addToSet": {"aliases": {"$each": src.get("aliases") or [src["name"]]}},
         "$set": {"updated_at": t}},
    )  # fmt: skip
    await audit(db, auth.user.id, "job_company.merged", target=dst["_id"],
                data={"from": src["_id"], "jobs": moved.modified_count}, ip=client_ip(request))  # fmt: skip
    return {"into": out(await db[JOB_COMPANIES].find_one({"_id": dst["_id"]})), "jobsMoved": moved.modified_count}


@admin.post("/{key}/unmerge")
async def unmerge(key: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    c = await db[JOB_COMPANIES].find_one({"_id": key[:80]})
    if not c or not c.get("merged_into"):
        raise ApiError(404, "not_merged", "This company isn't merged into another.")
    await db[JOB_COMPANIES].update_one({"_id": c["_id"]}, {"$set": {"merged_into": None, "updated_at": now()}})
    names = c.get("aliases") or []
    await db[JOB_COMPANIES].update_one({"_id": c["merged_into"]}, {"$pull": {"aliases": {"$in": names}}})
    r = await sync(db)  # its jobs come back, and both counts are right again
    data = {"from": c["merged_into"]}
    await audit(db, auth.user.id, "job_company.unmerged", target=c["_id"], data=data, ip=client_ip(request))
    return {"company": out(await db[JOB_COMPANIES].find_one({"_id": c["_id"]})), "jobsLinked": r["jobs_linked"]}


@admin.post("/sync")
async def sync_now(request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, int]:
    r = await sync(db)
    await audit(db, auth.user.id, "job_company.synced", target=None, data=r, ip=client_ip(request))
    return r


# --- Public ---------------------------------------------------------------------------------------------------------


@public.get("/{slug}")
async def company_page(slug: str, db: DB, page: int = Query(1, ge=1, le=100)) -> dict[str, Any]:
    from app.jobs.public import public_out

    c = await db[JOB_COMPANIES].find_one({"_id": slug[:80]})
    if c and c.get("merged_into"):
        c = await db[JOB_COMPANIES].find_one({"_id": c["merged_into"]})
    if not c:
        raise ApiError(404, "not_found", "No such company.")
    f = {"company_key": c["_id"], "status": "active", "demo": {"$ne": True}}
    total = await db[JOBS].count_documents(f)
    cur = db[JOBS].find(f).sort("posted_at", -1).skip((page - 1) * PUBLIC_PAGE).limit(PUBLIC_PAGE)
    return {
        "slug": c["_id"], "name": c["name"], "website": c.get("website") or "", "logo": logo_url(c),
        "about": "" if c.get("about_off") else c.get("about") or "",
        "facts": {} if c.get("about_off") else c.get("facts") or {},
        "jobs": total, "page": page, "pages": max(1, -(-total // PUBLIC_PAGE)),
        "items": [public_out(j) async for j in cur],
    }  # fmt: skip
