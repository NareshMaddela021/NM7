"""Public facts for nm7.si/about and the feature pages (round G1/G2): live numbers and which features are open.

  GET /api/public/about     {openJobs, companies, experience: {from, to, fromLabel, toLabel, bands}, live: {...},
                            helperStoreUrl, updatedAt}

Everything here is read from the database at the time of the request (kept in memory for CACHE_SECONDS so a burst of
visitors or robots costs one count), never typed in by hand:
- openJobs / companies: the job board's own "anyone may see this job" rule (app/jobs/public.live_filter), so the
  number is the one the /jobs page shows.
- experience: the lowest and highest experience level that at least one open job asks for, in the job board's order
  (Internship, Fresher, 0-1 years ... 15+ years), with the count per level.
- live: each feature's launch switch from the site settings (Admin), so a page only says a feature is open when it is:
    autoApplyV2    Auto Apply 2.0 (auto_apply_v2.public, and the Auto Apply off switch auto_apply.on)
    applyKits      apply kits (part of 2.0: same switch)
    chromeHelper   the Nm7 Apply helper (2.0 open + "Promote the helper" on + a real store link)
    skillChecks    skill checks (always on: the 10-minute checks; no switch)
    verifiedBadge  the Verified badge from the vetting engine (vetting.public)
    interviewPrep  interview practice with feedback (the Easy dashboard switch simple.on)
    playground     the code playground in the browser (always on)
    codeRunner     C, C++, Java and Go on Nm7's runner (runner.on and the runner set up)
    hireNow        Hire in 60 minutes for companies (hire.on)
    collegeDrives  resume and placement drives for colleges (always on)
No personal data: counts and switches only. Not behind sign-in; robots may read it (the build reads it too, for
the pre-rendered pages, /llms-full.txt and /pricing.md).
"""

import time
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Response

from app.core.db import DB, JOBS
from app.jobs.model import BANDS, EXPERIENCE
from app.jobs.public import live_filter

router = APIRouter(prefix="/api/public/about", tags=["public"])

CACHE_SECONDS = 600
_CACHE: dict[str, Any] = {"at": 0.0, "db": None, "data": None}


def reset() -> None:
    _CACHE.update(at=0.0, db=None, data=None)


def live_flags(site: dict[str, Any]) -> dict[str, bool]:
    """Which features are open to everyone right now, from the site settings (see the module docstring)."""
    from app.runner import client as runner_client
    from app.runner.service import settings_of as runner_settings

    v2 = site.get("auto_apply_v2") or {}
    v2_open = bool(v2.get("public")) and bool((site.get("auto_apply") or {}).get("on", True))
    store = str(v2.get("helper_store_url") or "")
    return {
        "autoApplyV2": v2_open,
        "applyKits": v2_open,
        "chromeHelper": v2_open and bool(v2.get("helper_promote")) and store.startswith("https://"),
        "skillChecks": True,
        "verifiedBadge": bool((site.get("vetting") or {}).get("public")),
        "interviewPrep": bool((site.get("simple") or {}).get("on", True)),
        "playground": True,
        "codeRunner": runner_client.configured() and runner_settings(site)["on"],
        "hireNow": bool((site.get("hire") or {}).get("on", True)),
        "collegeDrives": True,
    }


async def facts(db) -> dict[str, Any]:
    from app.site import get_site

    site = await get_site(db)
    live = live_flags(site)
    rows = await db[JOBS].aggregate(
        [{"$match": live_filter()}, {"$group": {"_id": "$experience", "n": {"$sum": 1}}}]  # fmt: skip
    )
    per = {r["_id"]: r["n"] async for r in rows}
    total = sum(per.values())
    names = await db[JOBS].distinct("company.name", live_filter())
    bands = {b: per.get(b, 0) for b in BANDS}
    present = [b for b in BANDS if bands[b]]
    exp = {
        "from": present[0] if present else None,
        "to": present[-1] if present else None,
        "fromLabel": EXPERIENCE[present[0]] if present else "",
        "toLabel": EXPERIENCE[present[-1]] if present else "",
        "bands": bands,
    }
    v2 = site.get("auto_apply_v2") or {}
    return {
        "openJobs": total,
        "companies": len([n for n in names if str(n or "").strip()]),
        "experience": exp,
        "live": live,
        "helperStoreUrl": str(v2.get("helper_store_url") or "") if live["chromeHelper"] else "",
        "updatedAt": datetime.now(UTC).isoformat(),
    }


@router.get("")
async def about(db: DB, response: Response) -> dict[str, Any]:
    if _CACHE["data"] is None or _CACHE["db"] != db.name or time.monotonic() - _CACHE["at"] >= CACHE_SECONDS:
        _CACHE.update(data=await facts(db), at=time.monotonic(), db=db.name)
    response.headers["Cache-Control"] = "public, max-age=300"
    return _CACHE["data"]
