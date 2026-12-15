"""The public job board (J3): nm7.si/jobs and nm7.si/jobs/<slug>.

  GET /api/jobs                 search + filters + counts per filter value, 20 a page (active jobs only, never demo
                                jobs): by relevance with words, newest (or best match) without (app/jobs/search.py)
  GET /api/jobs/suggest?q=      the search box's suggestions: roles, skills, companies, cities (app/jobs/suggest.py)
  GET /api/jobs/sitemap.xml     every active job, for search engines (nm7.si/sitemap-jobs.xml points here); 404 if none
  GET /api/jobs/sitemap-info    URL counts and newest lastmod of the jobs and salaries sitemaps (the build's index)
  GET /api/jobs/{slug}          one job (closed jobs too, with similar active jobs and more active jobs from the same
                                company); demo jobs are not found
  GET/PUT/DELETE /api/me/saved-jobs[/{id}]   a signed-in person's saved jobs

An email-apply job's address is not in the public answer: it is given to a signed-in person when they apply.
"""

import re
from typing import Any
from xml.sax.saxutils import escape

from fastapi import APIRouter, Query, Response

from app.auth.deps import CustomerAuth, MaybeAuth
from app.companies import company_type
from app.core.config import get_settings
from app.core.db import APPLICATIONS, COMPANIES, DB, JOBS, SAVED_JOBS, USERS
from app.core.errors import ApiError
from app.core.shortcache import ShortCache, key_of, seconds
from app.core.time import now
from app.jobs import fit as fitmod
from app.jobs import levelfit
from app.jobs import search as S
from app.jobs import searchtext as T
from app.jobs.companies import card as company_card
from app.jobs.companies import logo_for, refresh_logos
from app.jobs.titles import display_title
from app.me.service import ms

router = APIRouter(prefix="/api/jobs", tags=["job board"])
me_router = APIRouter(prefix="/api/me/saved-jobs", tags=["job board"])

PAGE = 20
SIMILAR = 4
FROM_COMPANY = 4
MAX_SAVED = 200


def live_filter() -> dict[str, Any]:
    """Jobs anyone may see: active, not a demo job, closing date (if any) not passed."""
    return {"status": "active", "demo": {"$ne": True}, "$or": [{"closes_at": None}, {"closes_at": {"$gt": now()}}]}


async def badges(db, jobs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """company id → its trust badge, for the company jobs among these (C4)."""
    from app.companies.trust import badge
    from app.core.db import COMPANIES

    ids = list({j["company_id"] for j in jobs if j.get("company_id")})
    if not ids:
        return {}
    return {c["_id"]: b async for c in db[COMPANIES].find({"_id": {"$in": ids}}) if (b := badge(c))}


def with_badge(out: dict[str, Any], j: dict[str, Any], marks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if j.get("company_id") in marks:
        out["companyTrust"] = marks[j["company_id"]]
    return out


def with_employer(out: dict[str, Any], j: dict[str, Any], marks: dict[str, dict[str, Any]] | None) -> dict[str, Any]:
    """Vetting Trust T4: the "Verified employer" badge on a card (marks: None while Trust is hidden from the viewer)."""
    if marks and j.get("company_id") in marks:
        out["employer"] = marks[j["company_id"]]
    return out


BOARD_SYSTEMS = {"greenhouse": "Greenhouse", "lever": "Lever", "ashby": "Ashby", "smartrecruiters": "SmartRecruiters",
                 "workday": "Workday"}  # fmt: skip


def board_source(pb: dict[str, Any]) -> dict[str, str]:
    """The company and its hiring system for a job read from a company's career-site board."""
    system = str(pb.get("system") or "")
    return {"company": str(pb.get("name") or ""), "system": BOARD_SYSTEMS.get(system, system.title())}


def public_out(j: dict[str, Any], full: bool = False) -> dict[str, Any]:
    apply = j["apply"]
    out = {
        "id": j["_id"],
        "slug": j["slug"],
        # round Q contract: `title` is the title as posted (search uses all of it); `displayTitle` (and the same in
        # `display_title`) is the clean one pages show: display_title || title (frontend/src/lib/jobTitle.js)
        "title": j["title"],
        "displayTitle": (shown := display_title(j)),
        "display_title": shown,
        # round J: a collector job never shows a company logo (and is never called a partner)
        # a careers-page job: the logo is the company's own, from its record (app/jobs/companies.py; "" = the letter)
        "company": {**j["company"], "logo": logo_for(j.get("company_key"))}
        if j.get("source") == "collector"
        else j["company"],
        "fromCareersPage": j.get("source") == "collector",  # "Source: company careers page" + Request removal
        "companyKey": j.get("company_key") or "",  # a careers-page company's record (/api/job-companies/{key})
        # PR CJ: read from the company's own career-site board: "From <Company> careers · Workday"
        **(
            {"careersSource": board_source(j["public_board"])}
            if j.get("source") == "collector" and j.get("public_board")
            else {}
        ),
        "locations": j.get("locations") or [],
        "remote": bool(j.get("remote")),
        "workType": j["work_type"],
        "jobType": j["job_type"],
        "experience": j["experience"],
        "experienceMin": j.get("experience_min"),
        "experienceMax": j.get("experience_max"),
        "salary": j.get("salary"),
        "education": j.get("education") or "",
        "skills": j.get("skills") or [],
        "status": j["status"],
        "postedAt": ms(j.get("posted_at")),
        "closesAt": ms(j.get("closes_at")),
        "updatedAt": ms(j.get("updated_at") or j.get("created_at")),
        # the link is public (it is on the company's site); an email address is given only when someone applies
        "apply": {"method": apply["method"], "url": (apply.get("url") or "") if apply["method"] == "link" else ""},
    }
    if full:
        from app.companies.questions import public as questions

        out["description"] = j["description"]
        if j.get("company_id") and apply["method"] == "nm7":  # applying shares the resume with the company (C5)
            out["questions"] = questions(j.get("questions"))
            out["consent"] = True
    return out


MAX_PLACES = 30  # the other places listed on one card
PER_COMPANY = 2  # Batch B: at most this many jobs of one company on a page while other companies have jobs left


def spread(rows: list[dict[str, Any]], per: int = PER_COMPANY, size: int = PAGE) -> list[dict[str, Any]]:
    """The same jobs in nearly the same order, but a page holds at most `per` jobs of one company while other
    companies have jobs left; the rest move to the next pages (nothing is hidden). One company alone fills pages."""
    left = list(rows)
    out: list[dict[str, Any]] = []
    while left:
        count: dict[str, int] = {}
        page_rows: list[dict[str, Any]] = []
        later: list[dict[str, Any]] = []
        for j in left:
            key = str((j.get("company") or {}).get("name") or "").strip().lower()
            if len(page_rows) < size and count.get(key, 0) < per:
                page_rows.append(j)
                count[key] = count.get(key, 0) + 1
            else:
                later.append(j)
        if len(page_rows) < size:  # too few other companies: fill the page in order
            fill = later[: size - len(page_rows)]
            page_rows += fill
            later = later[len(fill) :]
        out += page_rows
        left = later
    return out


async def _person(db, auth) -> tuple[str, fitmod.Person | None]:
    """(signed_out / no_resume / on, the person's resume)."""
    if not auth or auth.user.role != "customer":
        return "signed_out", None
    p = await fitmod.person_for(db, auth.user.id)
    return ("on", p) if p else ("no_resume", None)


async def _my_level(db, auth) -> str:
    if not auth:
        return ""
    u = await db[USERS].find_one({"_id": auth.user.id})
    return await levelfit.level_for(db, u) if u else ""


def _prefer(auth, person: fitmod.Person | None) -> set[str]:
    """searchsense: the signed-in person's own role families (target role, else the resume's headline or latest
    role), the sense of a word that means two jobs when it is searched on its own."""
    if not auth:
        return set()
    r = person.r if person else None
    return T.profile_families(getattr(auth.user, "target_role", "") or "", r.headline if r else "",
                              r.roles[0] if r and r.roles else "")  # fmt: skip


def _home(auth, person: fitmod.Person | None) -> set[str]:
    """The signed-in person's own cities (their profile's cities, else the resume's location), lower case: their
    city's jobs rank first in a search, then remote ones (a boost, not a filter)."""
    from app.jobsearch.parse import canonical_city

    if not auth:
        return set()
    raw = str(getattr(auth.user, "cities", "") or "") or (person.place if person else "")
    out = {canonical_city(x).lower() for x in re.split(r"[,;/|]", raw)}
    return {c for c in out if c and c not in ("india", "remote")}


@router.get("")
async def search(
    db: DB,
    auth: MaybeAuth,
    sort: str = Query("", max_length=10),  # relevance (with words) / new / match (signed in with a resume)
    q: str = Query("", max_length=80),
    experience: str = Query("", max_length=80),
    city: str = Query("", max_length=300),  # one or more, comma-separated; "remote" = remote jobs
    remote: bool = False,
    job_type: str = Query("", alias="jobType", max_length=80),
    work_type: str = Query("", alias="workType", max_length=60),
    salary: int = Query(0, ge=0, le=100_000_000),  # at least this a year (the top of the job's range)
    salary_max: int = Query(0, alias="salaryMax", ge=0, le=100_000_000),  # at most this a year (the bottom)
    posted: str = Query("", max_length=4),
    company: str = Query("", max_length=300),  # comma-separated company names
    skills: str = Query("", max_length=300),  # comma-separated; a job with any of them
    education: str = Query("", max_length=20),  # the person's level: jobs open to it
    page: int = Query(1, ge=1, le=500),
    support: str = Query("", max_length=60),  # Phase 6 S9: returners,immediate,inclusive,accessible
    # Batch B: the person's own level (quick start): hides jobs far from it (app/jobs/levelfit.py); "me": the
    # signed-in person's level, worked out from their profile (1 Dec)
    level: str = Query("", max_length=10),
    exclude_staffing: bool = Query(False, alias="excludeStaffing"),  # p2d: no staffing agencies' jobs
    exclude_company: str = Query("", alias="excludeCompany", max_length=300),  # p2d: comma-separated company names
) -> dict[str, Any]:
    """PR C: ranked search with role families and typo fixes, filters that combine, counts per filter value, and
    nearby jobs when nothing (or almost nothing) matches exactly (app/jobs/search.py)."""
    if level == "me":
        level = await _my_level(db, auth)
    params = S.clean_params(
        {"q": q, "experience": experience, "city": city, "remote": "true" if remote else "", "jobType": job_type,
         "workType": work_type, "salary": salary or "", "salaryMax": salary_max or "", "posted": posted,
         "company": company, "skills": skills, "education": education, "support": support, "level": level,
         "excludeStaffing": "true" if exclude_staffing else "", "excludeCompany": exclude_company}
    )  # fmt: skip
    f = S.filters_from(params)
    state, person = await _person(db, auth)
    asked = sort if sort in ("relevance", "new", "match") else ""
    base = await S.base_query(db, params)
    prefer = _prefer(auth, person) if q.strip() else set()
    home = _home(auth, person)
    res = await S.run(db, q, f, base, "" if asked == "match" else asked, get_settings().jobs_search_engine,
                      prefer=prefer, home=home)  # fmt: skip
    eff = res.sort
    rows = res.rows
    if person and (asked == "match" or (not asked and eff == "new")):  # Batch B: best match first when signed in
        eff = "match"
        pool = rows[: fitmod.MAX_RANKED]
        scored = await fitmod.fits(db, auth.user.id, person, pool, save=False)
        pool = sorted(pool, key=lambda j: -scored[j["_id"]]["score"])  # stable: the search's order within a score
        rows = spread(pool) + rows[fitmod.MAX_RANKED :]
    elif eff == "new":  # the first pages: newest first, companies spread out
        rows = spread(rows[: fitmod.MAX_RANKED]) + rows[fitmod.MAX_RANKED :]
    # the newest-first order picked for them: their city, remote, the rest (best match already weighs the place)
    if home and not asked and eff == "new":
        pool = sorted(rows[: fitmod.MAX_RANKED], key=lambda j: -S.place_boost(j, home))  # stable within each
        rows = pool + rows[fitmod.MAX_RANKED :]
    # one card per job: identical postings once, the same job in other places on its best card ("Also in 3 cities")
    cards = S.collapse(rows)
    rows = cards.rows
    if eff == "relevance":  # and at most PER_COMPANY cards of one company on a page while others have jobs
        rows = spread(rows[: fitmod.MAX_RANKED]) + rows[fitmod.MAX_RANKED :]
    total = len(rows)
    ids = [j["_id"] for j in rows[(page - 1) * PAGE : page * PAGE]]
    if res.nearby:
        res.nearby["rows"] = [j for j in S.collapse(res.nearby["rows"]).rows if j["_id"] not in set(ids)]
    places = {
        j["_id"]: j["_places"] for j in rows[(page - 1) * PAGE : page * PAGE] + (res.nearby or {}).get("rows", [])
    }
    near_ids = [j["_id"] for j in (res.nearby or {}).get("rows", [])]
    full = {j["_id"]: j async for j in db[JOBS].find({"_id": {"$in": ids + near_ids}}, {"description": 0})}
    page_rows = [full[i] for i in ids if i in full]
    near_rows = [full[i] for i in near_ids if i in full]
    fits = await fitmod.fits(db, auth.user.id, person, page_rows) if person else {}
    excluding = "excludeStaffing" in params or "excludeCompany" in params
    if not q.strip() and not f.keys_set() and not support and not level and not excluding:  # the whole board
        cities = [c["value"] for c in res.facets["city"]]
    else:  # the city list stays the whole board's (shared for a minute: hotfix 1 Dec)
        cities = await board_cities(db)
    marks = await badges(db, page_rows + near_rows)
    from app.trust.employer.router import card_badges  # Vetting Trust T4: only where the switch allows

    employers = await card_badges(db, auth, page_rows + near_rows)
    # p2d: the company's known type (MNC, startup, staffing agency, listed) for signed-in job seekers only
    kinds = await company_type.for_jobs(db, page_rows + near_rows) if state != "signed_out" else {}

    await refresh_logos(db)

    def card(j: dict[str, Any]) -> dict[str, Any]:
        out = {**public_out(j), **({"match": fits[j["_id"]]} if j["_id"] in fits else {})}
        if j["_id"] in kinds:
            out["companyType"] = kinds[j["_id"]]
        if level:  # 0: at the person's own level (the quick start shows these first), 1: not stated, 2: nearby
            out["levelRank"] = levelfit.rank(level, j)
        if more := places.get(j["_id"]):  # the same job in other places: each one's own page
            out["places"] = [{"slug": x["slug"], "city": ", ".join(x.get("locations") or []) or "Remote"}
                             for x in more[:MAX_PLACES]]  # fmt: skip
            out["placesTotal"] = len(more)
        return with_employer(with_badge(out, j, marks), j, employers)

    out = {
        "items": [card(j) for j in page_rows],
        "match": state,
        "total": total,  # cards: one per job (identical postings once, the same job in more places on one card)
        "postings": cards.postings,  # the postings those cards stand for (identical copies not counted)
        "page": page,
        "pages": max(1, -(-total // PAGE)),
        "cities": cities,
        "sort": eff,
        "engine": res.engine,
        "facets": res.facets,
        "understood": res.understood,
        "nearby": None,
    }
    if res.nearby and near_rows:
        out["nearby"] = {"relaxed": res.nearby["relaxed"], "total": res.nearby["total"],
                         "items": [card(j) for j in near_rows]}  # fmt: skip
    return out


@router.get("/suggest")
async def suggest_words(db: DB, response: Response, q: str = Query("", max_length=60)) -> dict[str, Any]:
    """PR C: the search box's suggestions (roles, skills, companies, cities) for what has been typed."""
    from app.jobs import suggest

    response.headers["Cache-Control"] = "public, max-age=300"
    return {"items": await suggest.suggest(db, q)}


# GSC fix: a sitemap with no <url> is an error in Search Console ("Missing XML tag"), so an empty one answers 404 and
# the sitemap index (nm7.si/sitemap.xml, written at build time from /sitemap-info) leaves it out.
SITEMAP_MAX = 45_000  # under the 50,000 URLs (and 50 MB) a sitemap file may hold


def _day(t) -> str:
    return t.date().isoformat() if t else ""


def urlset(entries: list[tuple[str, str]]) -> Response:
    """A sitemap (<loc>, <lastmod>) or 404 when there is nothing to list."""
    if not entries:
        return Response("No pages in this sitemap yet.\n", status_code=404, media_type="text/plain")
    body = "".join(f"<url><loc>{escape(loc)}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>"
                   for loc, d in entries)  # fmt: skip
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'
    return Response(xml, media_type="application/xml", headers={"Cache-Control": "public, max-age=3600"})


async def job_entries(db) -> list[tuple[str, str]]:
    site = get_settings().site_url.rstrip("/")
    rows = db[JOBS].find(live_filter(), {"slug": 1, "updated_at": 1, "created_at": 1}).limit(SITEMAP_MAX)
    return [(f"{site}/jobs/{j['slug']}", _day(j.get("updated_at") or j.get("created_at"))) async for j in rows]


@router.get("/sitemap.xml")
async def sitemap(db: DB) -> Response:
    """Every open, public job (never a closed, expired, demo or not-yet-reviewed one), each with its lastmod."""
    return urlset(await job_entries(db))


@router.get("/sitemap-info")
async def sitemap_info(db: DB) -> dict[str, Any]:
    """For the build-time sitemap index: how many URLs the jobs and salaries sitemaps hold and their newest lastmod.
    A sitemap with 0 URLs is left out of the index."""
    from app.seek.salary import sitemap_entries

    jobs = await job_entries(db)
    sal = await sitemap_entries(db)
    newest = lambda es: max((d for _, d in es if d), default="")  # noqa: E731
    return {"jobs": {"count": len(jobs), "lastmod": newest(jobs)},
            "salaries": {"count": len(sal), "lastmod": newest(sal)}}  # fmt: skip


# Hotfix 1 Dec: shared reads for the board's city list and each job page's side lists (crawlers open thousands of
# job pages; each one read up to 100 other jobs). Kept 60 s for the board, 10 min per job page; production only.
BOARD = ShortCache(ttl=60, max_entries=4, stale=1800)
SIDE = ShortCache(ttl=600, max_entries=2000, limit=4, stale=3600)
SLIM = {"description": 0, "search": 0}  # never needed for a card; the search tokens are the biggest field


async def board_cities(db) -> list[str]:
    async def load() -> list[str]:
        found = await db[JOBS].aggregate(
            [
                {"$match": live_filter()},
                {"$unwind": "$locations"},
                {"$group": {"_id": "$locations", "n": {"$sum": 1}}},
                {"$sort": {"n": -1, "_id": 1}},
                {"$limit": 30},
            ]  # fmt: skip
        )
        return [c["_id"] async for c in found]

    BOARD.ttl = seconds()
    return list(await BOARD.get("cities", load))


async def similar(db, j: dict[str, Any], n: int = SIMILAR) -> list[dict[str, Any]]:
    """Active jobs most like this one, shared for 10 minutes per job (production)."""
    SIDE.ttl = seconds(600)
    return list(await SIDE.get(key_of("similar", j["_id"], n), lambda: _similar(db, j, n)))


async def _similar(db, j: dict[str, Any], n: int = SIMILAR) -> list[dict[str, Any]]:
    """Active jobs most like this one: shared skills first, then the same experience level; newest wins ties."""
    base = {"$and": [live_filter(), {"_id": {"$ne": j["_id"]}}]}
    skills = j.get("skills") or []
    pool = await (
        db[JOBS]
        .find({"$and": [base, {"$or": [{"skills": {"$in": skills}}, {"experience": j["experience"]}]}]}, SLIM)
        .sort("posted_at", -1)
        .limit(100)
    ).to_list(None)  # fmt: skip
    have = {s.lower() for s in skills}

    def rank(x):
        shared = len(have & {s.lower() for s in x.get("skills") or []})
        return (-shared, x["experience"] != j["experience"])

    pool.sort(key=rank)  # stable: newest first within a rank
    marks = await badges(db, pool[:n])
    return [with_badge(public_out(x), x, marks) for x in pool[:n]]


async def from_company(db, j: dict[str, Any], n: int = FROM_COMPANY) -> list[dict[str, Any]]:
    """More from this company, shared for 10 minutes per job (production)."""
    SIDE.ttl = seconds(600)
    return list(await SIDE.get(key_of("company", j["_id"], n), lambda: _from_company(db, j, n)))


async def _from_company(db, j: dict[str, Any], n: int = FROM_COMPANY) -> list[dict[str, Any]]:
    """Other active jobs of the same company, newest first: by its company account when it has one, else by the exact
    company name (collected and admin-posted jobs)."""
    name = (j.get("company") or {}).get("name")
    same = {"company_id": j["company_id"]} if j.get("company_id") else {"company.name": name} if name else None
    if not same:
        return []
    found = await (
        db[JOBS].find({"$and": [live_filter(), {"_id": {"$ne": j["_id"]}}, same]}, SLIM)
        .sort("posted_at", -1)
        .limit(n)
    ).to_list(None)  # fmt: skip
    marks = await badges(db, found)
    return [with_badge(public_out(x), x, marks) for x in found]


@router.get("/{slug}")
async def one(slug: str, db: DB, auth: MaybeAuth) -> dict[str, Any]:
    j = await db[JOBS].find_one({"slug": slug[:120], "demo": {"$ne": True}})
    if j and j.get("source") == "collector" and (j["status"] == "review" or j.get("closed_reason") == "outside India"):
        # no summary yet (round J) or found to be abroad (round M): never public
        raise ApiError(404, "not_found", "This job isn’t on Nm7 any more.")
    if not j:
        raise ApiError(404, "not_found", "This job isn’t on Nm7 any more.")
    if j["status"] == "active" and j.get("closes_at") and j["closes_at"] <= now():
        j["status"] = "closed"  # the daily pass hasn't run yet
    await refresh_logos(db)
    out = public_out(j, full=True)
    if j.get("source") == "collector":  # step 4: About the company (logo, 2-3 lines, facts, all its jobs)
        out["aboutCompany"] = await SIDE.get(
            key_of("about_company", j.get("company_key") or "", 0), lambda: company_card(db, j.get("company_key"))
        )
    out["similar"] = await similar(db, j)
    out["moreFromCompany"] = await from_company(db, j)  # the job page's "More from this company"
    if j.get("company_id"):  # Phase 6 S9: what the company declares, in its own words
        from app.seek.support import policies_out

        out["policies"] = policies_out(await db[COMPANIES].find_one({"_id": j["company_id"]}, {"policies": 1}))
    with_badge(out, j, await badges(db, [j]))
    from app.trust.employer.router import public_items

    if (items := await public_items(db, auth, j.get("company_id"))) is not None:  # Vetting Trust T4 (else unchanged)
        out["employerTrust"] = items
    state, person = await _person(db, auth)
    out["matchState"] = state
    if auth and auth.user.role == "customer":  # already applied? (J5)
        mine = await db[APPLICATIONS].find_one(
            {"user_id": auth.user.id, "job_id": j["_id"]}, {"status": 1, "created_at": 1}
        )
        out["application"] = {"status": mine["status"], "at": ms(mine["created_at"])} if mine else None
        from app.hire.vetting import access as vetting_access

        if await vetting_access.for_user(db, auth.user.id):  # the 10-minute check prompt (data, support, sales jobs)
            from app.hire.vetting.quick import for_job

            out["quickCheck"] = await for_job(db, auth.user.id, j)
        if out.get("questions") and not mine:  # Vetting Trust T6: answers given before are shown, never asked again
            from app.trust import access as trust_access

            if await trust_access.for_user(db, auth.user.id):
                from app.trust import workprefs

                out["known"] = await workprefs.known_answers(db, auth.user.id, j)
    if person:
        out["match"] = (await fitmod.fits(db, auth.user.id, person, [j]))[j["_id"]]
    if state != "signed_out" and (kinds := await company_type.for_jobs(db, [j])):
        out["companyType"] = kinds[j["_id"]]
    return out


# ---------- saved jobs ----------


@me_router.get("")
async def saved(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    rows = await db[SAVED_JOBS].find({"user_id": auth.user.id}).sort("created_at", -1).to_list(MAX_SAVED)
    ids = [r["job_id"] for r in rows]
    jobs = {j["_id"]: j async for j in db[JOBS].find({"_id": {"$in": ids}, "demo": {"$ne": True}}, {"description": 0})}
    return {
        "items": [{**public_out(jobs[i]), "savedAt": ms(r["created_at"])} for r in rows if (i := r["job_id"]) in jobs]
    }


@me_router.put("/{job_id}")
async def save_job(job_id: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    if not await db[JOBS].find_one({"_id": job_id, "demo": {"$ne": True}}, {"_id": 1}):
        raise ApiError(404, "not_found", "This job isn’t on Nm7 any more.")
    if await db[SAVED_JOBS].count_documents({"user_id": auth.user.id}) >= MAX_SAVED:
        raise ApiError(409, "too_many", f"You can save up to {MAX_SAVED} jobs. Remove some first.")
    await db[SAVED_JOBS].update_one(
        {"_id": f"{auth.user.id}:{job_id}"},
        {"$setOnInsert": {"user_id": auth.user.id, "job_id": job_id, "created_at": now()}},
        upsert=True,
    )
    return {"saved": True}


@me_router.delete("/{job_id}")
async def unsave_job(job_id: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await db[SAVED_JOBS].delete_one({"_id": f"{auth.user.id}:{job_id}"})
    return {"saved": False}
