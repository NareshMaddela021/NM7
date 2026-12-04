"""Salary ranges from Nm7's own job data (Phase 6: S1 uses it for a role's typical starting salary; S4 adds the guide).

A range is shown only when at least `salary_min_jobs` jobs (Admin → Settings, 20) with a salary match: live jobs, or
jobs from the last 90 days; never demo jobs. Each job counts once, at the middle of its own range, in rupees a month;
the range shown is the middle half of those (25th to 75th percentile), rounded to ₹500. Fewer jobs: None, and the page
says "Not enough data yet". Nothing is ever estimated or filled in.
"""

import math
import re
from datetime import timedelta
from typing import Any

from app.core.db import JOBS
from app.core.time import now
from app.site import get_site

DAYS = 90
START = ("internship", "fresher", "0_1")  # "starting" salaries


def monthly_mid(s: dict[str, Any] | None) -> float | None:
    if not s or not (s.get("min") or s.get("max")):
        return None
    lo, hi = s.get("min") or s.get("max"), s.get("max") or s.get("min")
    mid = (lo + hi) / 2
    return mid / 12 if s.get("period", "yearly") == "yearly" else mid


def percentile(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def summarise(mids: list[float], need: int) -> dict[str, Any] | None:
    if len(mids) < need:
        return None
    r = lambda x: int(math.floor(x / 500.0 + 0.5) * 500)  # noqa: E731  (half up, the same way at both ends)
    return {"min": r(percentile(mids, 0.25)), "max": r(percentile(mids, 0.75)), "jobs": len(mids), "days": DAYS}


async def min_jobs(db) -> int:
    return int((await get_site(db)).get("seek", {}).get("salary_min_jobs", 10))


def _paid_jobs(words: list[str]) -> dict[str, Any]:
    """Jobs with pay behind a role's range: live (any age) or recent (posted in the last 90 days, also closed or paused
    since), title matching one of the role's words."""
    since = now() - timedelta(days=DAYS)
    return {"salary": {"$ne": None}, "demo": {"$ne": True},
            "$or": [{"status": "active"}, {"status": {"$in": ["closed", "paused"]}, "created_at": {"$gte": since}}],
            "title": {"$regex": "|".join(re.escape(w) for w in words), "$options": "i"}}  # fmt: skip


async def mids_for(db, words: list[str], city: str = "", levels: tuple[str, ...] | None = START) -> list[float]:
    q = _paid_jobs(words)
    if levels:
        q["experience"] = {"$in": list(levels)}
    if city:
        from app.jobsearch.parse import canonical_city

        q["locations"] = {"$regex": f"^{re.escape(canonical_city(city))}$", "$options": "i"}
    out = []
    async for j in db[JOBS].find(q, {"salary": 1}).limit(5000):
        m = monthly_mid(j.get("salary"))
        if m:
            out.append(m)
    return out


async def starting_range(db, role: dict[str, Any], city: str = "") -> dict[str, Any] | None:
    """The role's typical starting salary: in the city when it has enough jobs, else across India, else None."""
    need = await min_jobs(db)
    if city:
        got = summarise(await mids_for(db, role["words"], city), need)
        if got:
            return {**got, "city": city.title()}
    got = summarise(await mids_for(db, role["words"]), need)
    return {**got, "city": ""} if got else None


# --- S4: the salary guide ---------------------------------------------------------------------------------------------
#   GET /api/public/salaries?city=                  per role: starting, 1–3, 3–5, 5–8, 8+ years (each only with N jobs)
#   GET /api/public/salaries/lookup?title=&city=&experience=   the range for one job title (job pages)
#   GET /api/me/salary-hint?city=                   for Ready to join: the person's role (target role / role finder)

from fastapi import APIRouter, Query, Response  # noqa: E402

from app.auth.deps import CustomerAuth  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.db import DB, USERS  # noqa: E402
from app.jobs.model import EXPERIENCE  # noqa: E402
from app.seek.catalogue import ROLES  # noqa: E402

public = APIRouter(prefix="/api/public/salaries", tags=["job seekers"])
me = APIRouter(prefix="/api/me/salary-hint", tags=["job seekers"])

# the guide's columns (round J2): starting, 1–3, 3–5, 5–8 and 8+ years; older "3+ years" jobs count as 3–5
LEVELS = {
    "start": START, "1_3": ("1_3",), "3_5": ("3_5", "3_plus"), "5_8": ("5_8",), "8_plus": ("8_12", "12_15", "15_plus"),
}  # fmt: skip
LEVEL_OF = {x: lv for lv, xs in LEVELS.items() for x in xs}  # a job's level → its column (none: not stated)
_cache: dict[str, tuple[float, dict]] = {}
CACHE_S = 600


def role_for_title(title: str) -> dict[str, Any] | None:
    """The catalogue role whose words fit the title best (the longest matching word), else None."""
    t = (title or "").lower()
    best, size = None, 0
    for r in ROLES:
        for w in r["words"]:
            if re.search(rf"\b{re.escape(w)}\b", t) and len(w) > size:
                best, size = r, len(w)
    return best


async def range_for(db, role: dict[str, Any], city: str, level: str) -> dict[str, Any] | None:
    need = await min_jobs(db)
    got = summarise(await mids_for(db, role["words"], city, LEVELS[level]), need)
    return {**got, "city": city.title()} if got else None


# --- D1: hidden until there is enough data -------------------------------------------------------------------------
#   A role is "ready" with at least `salary_min_jobs` jobs with pay (any experience level, across India). /salaries is
#   shown (menu link, indexing, sitemap) once `salaries_min_roles` roles are ready; Admin can force it either way
#   (`salaries_mode`: auto · show · hide). While hidden the page still works for anyone who opens it, but says noindex.

GET_STATUS = "__status"


async def visibility(db, fresh: bool = False) -> dict[str, Any]:
    import time

    hit = _cache.get(GET_STATUS)
    if hit and not fresh and time.monotonic() - hit[0] < CACHE_S:
        return hit[1]
    seek = (await get_site(db)).get("seek", {})
    need = int(seek.get("salary_min_jobs", 20))
    roles_need = int(seek.get("salaries_min_roles", 15))
    mode = seek.get("salaries_mode", "auto")
    ready = [r["id"] for r in ROLES if len(await mids_for(db, r["words"], levels=None)) >= need]
    auto = len(ready) >= roles_need
    out = {"mode": mode, "visible": auto if mode == "auto" else mode == "show", "auto": auto, "readyRoles": ready,
           "ready": len(ready), "needRoles": roles_need, "minJobs": need, "totalRoles": len(ROLES)}  # fmt: skip
    _cache[GET_STATUS] = (time.monotonic(), out)
    return out


@public.get("/status")
async def status(db: DB) -> dict[str, Any]:
    """For the menu link and the page's indexing: is /salaries shown, and which roles have enough data."""
    v = await visibility(db)
    return {"visible": v["visible"], "readyRoles": v["readyRoles"]}


async def newest_for(db, words: list[str]) -> str:
    """The day the newest job behind a role's salary range was added or changed (the role page's lastmod)."""
    j = await db[JOBS].find_one(
        _paid_jobs(words), {"updated_at": 1, "created_at": 1}, sort=[("updated_at", -1), ("created_at", -1)]
    )
    t = j and (j.get("updated_at") or j.get("created_at"))
    return t.date().isoformat() if t else ""


def roles_open(v: dict[str, Any]) -> bool:
    """A ready role's own page is indexed (and in the sitemap) even while the guide as a whole is hidden: it has
    enough real jobs with pay. Only Admin's "hide" keeps them out too."""
    return v["mode"] != "hide"


async def sitemap_entries(db) -> list[tuple[str, str]]:
    """(URL, lastmod) for each ready role's page (unless Admin hides the guide), and /salaries itself while the guide
    is shown. Pages that say noindex are never listed."""
    v = await visibility(db)
    if not v["visible"] and not roles_open(v):
        return []
    site = get_settings().site_url.rstrip("/")
    roles = {r["id"]: r for r in ROLES}
    out = [
        (f"{site}/salaries/{rid}", await newest_for(db, roles[rid]["words"])) for rid in v["readyRoles"] if rid in roles
    ]
    hub = [(f"{site}/salaries", max((d for _, d in out if d), default=""))] if v["visible"] else []
    return hub + out


@public.get("/sitemap.xml")
async def sitemap(db: DB) -> Response:
    """nm7.si/sitemap-salaries.xml: /salaries and each ready role's page (with lastmod) while the guide is shown.
    While it is hidden there is nothing to list: 404, never an empty <urlset> (Search Console calls that an error)."""
    from app.jobs.public import urlset

    return urlset(await sitemap_entries(db))


@public.get("")
async def guide(db: DB, city: str = Query("", max_length=60)) -> dict[str, Any]:
    import time

    key = city.strip().lower()
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_S:
        return hit[1]
    rows = []
    for r in ROLES:
        levels = {lv: await range_for(db, r, key, lv) for lv in LEVELS}
        rows.append({"id": r["id"], "title": r["title"], "domain": r["domain"], "levels": levels})
    v = await visibility(db)
    ready = set(v["readyRoles"])
    for row in rows:
        row["ready"] = row["id"] in ready
    out = {"minJobs": await min_jobs(db), "days": DAYS, "city": key.title(), "roles": rows, "visible": v["visible"],
           "rolesOpen": roles_open(v)}  # fmt: skip
    _cache[key] = (time.monotonic(), out)
    return out


@public.get("/lookup")
async def lookup(
    db: DB,
    title: str = Query(..., min_length=2, max_length=160),
    city: str = Query("", max_length=60),
    experience: str = Query("fresher", max_length=20),
) -> dict[str, Any]:
    role = role_for_title(title)
    level = LEVEL_OF.get(experience, "start" if experience not in EXPERIENCE else None)
    if not role or not level:  # experience not stated: no range rather than a guess
        return {"role": None, "level": level, "range": None}
    got = await range_for(db, role, city.strip(), level) if city.strip() else None
    got = got or await range_for(db, role, "", level)
    return {"role": {"id": role["id"], "title": role["title"]}, "level": level, "range": got}


@me.get("")
async def hint(auth: CustomerAuth, db: DB, city: str = Query("", max_length=60)) -> dict[str, Any]:
    u = await db[USERS].find_one({"_id": auth.user.id}, {"target_role": 1, "role_finder.picks": 1}) or {}
    by = {r["id"]: r for r in ROLES}
    picks = (u.get("role_finder") or {}).get("picks") or []
    role = role_for_title(u.get("target_role") or "") or (by.get(picks[0]) if picks else None)
    if not role:
        return {"role": None, "range": None}
    got = await range_for(db, role, city.strip(), "start") if city.strip() else None
    got = got or await range_for(db, role, "", "start")
    return {"role": {"id": role["id"], "title": role["title"]}, "range": got}
