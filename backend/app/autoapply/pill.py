"""The status pill on every page of the full dashboard (/me): "N ready · N need you · N sent · N min saved".

  GET  /api/me/auto-apply/pill?fresh=   {ready, needYou, needsAnswer, sent, minutes, perApp, v2}; fresh=1 right after
                                        the person acted on an Auto Apply list (skips the kept answer)

  ready     Auto Apply jobs ready for the person to send or apply to (state "ready": the one-tap kits of 2.0 and the
            "Ready to apply" list of Auto Apply)
  needYou   jobs waiting on the person: questions to answer (needs_answer) or an Approve (waiting_approval)
  sent      the tracker's "Applied" number, all time: every application except Saved and Opened (the same number as
            the Applications page, /me/jobs)
  minutes   sent × the minutes one application takes by hand (Admin → Auto Apply → "Minutes saved per application",
            6 by default)
  v2        the person uses Auto Apply 2.0 (consented and let in), so the links go to its tabs

Cheap on a 512 MB server: four count_documents on indexed fields, one small user read and the site settings; never
a list. The answer is kept in memory for TTL seconds per person (a small dict, oldest dropped past MAX).
"""

import time
from typing import Any

from fastapi import APIRouter, Query

from app.auth.deps import CustomerAuth
from app.autoapply import access
from app.core.db import APPLICATIONS, AUTO_ITEMS, DB, USERS
from app.site import get_site

router = APIRouter(prefix="/api/me/auto-apply", tags=["auto apply"])

TTL = 30  # seconds
MAX = 2000  # people kept in memory at once
NOT_SENT = ("saved", "opened")  # the tracker's statuses that are not an application (MeJobs.jsx NOT_SENT)
_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def per_app(site: dict[str, Any]) -> int:
    return int(site["auto_apply"].get("minutes_per_app") or 6)


async def counts(db, uid: str) -> dict[str, Any]:
    site = await get_site(db)
    u = await db[USERS].find_one({"_id": uid}, {**access.PROJECTION, "auto_apply.v2_consent_at": 1}) or {}
    mine = {"user_id": uid}
    sent = await db[APPLICATIONS].count_documents({**mine, "status": {"$nin": list(NOT_SENT)}})
    needs = await db[AUTO_ITEMS].count_documents({**mine, "state": "needs_answer"})
    approve = await db[AUTO_ITEMS].count_documents({**mine, "state": "waiting_approval"})
    n = per_app(site)
    return {
        "ready": await db[AUTO_ITEMS].count_documents({**mine, "state": "ready"}),
        "needYou": needs + approve,
        "needsAnswer": needs,  # which tab "need you" opens: answers first, else approvals
        "sent": sent,
        "minutes": sent * n,
        "perApp": n,
        "v2": bool((u.get("auto_apply") or {}).get("v2_consent_at")) and access.allowed(u, site["auto_apply_v2"]),
    }


def forget(uid: str | None = None) -> None:
    """Drop one person's kept answer (or everyone's)."""
    if uid is None:
        _cache.clear()
    else:
        _cache.pop(uid, None)


@router.get("/pill")
async def pill(auth: CustomerAuth, db: DB, fresh: bool = Query(False)) -> dict[str, Any]:
    uid = auth.user.id
    t = time.monotonic()
    hit = _cache.get(uid)
    if hit and not fresh and t - hit[0] < TTL:
        return hit[1]
    out = await counts(db, uid)
    if len(_cache) >= MAX:
        _cache.pop(next(iter(_cache)))  # the oldest (dicts keep insertion order)
    _cache.pop(uid, None)
    _cache[uid] = (t, out)
    return out
