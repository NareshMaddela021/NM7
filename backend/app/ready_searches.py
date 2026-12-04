"""Ready resumes for freshers: the course or job words people searched for and found no ready resume, so the team
knows which samples to write next. Counts only, per IST day and search word: no user id, no IP address stored.
Words that look like an email, a phone number or an ID number are dropped, not stored.

  POST /api/public/ready-resumes/missed {q}           one search with no result
  GET  /api/admin/ready-resume-searches?days=30       the words, most searched first (Admin dashboard)
"""

import re
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.db import DB, READY_SEARCHES
from app.core.pii import has_id_number
from app.core.schemas import CamelModel
from app.core.time import ist_day, now
from app.trust import retention as R

public = APIRouter(prefix="/api/public/ready-resumes", tags=["ready-resumes"])
admin = APIRouter(prefix="/api/admin", tags=["ready-resumes"])

RULES = [(60, timedelta(hours=1))]


async def _clean(db, cutoff, cap: int) -> int:
    r = await db[READY_SEARCHES].delete_many({"day": {"$lt": ist_day(cutoff)}})
    return r.deleted_count


async def _no_person(db, uid: str) -> int:
    return 0  # nothing here is tied to a person


R.register(R.DataType("ready_searches", "Ready resume searches with no result (word and daily count; no person)",
                      180, 30, 365, clean=_clean, erase=_no_person,
                      note="Deleted by the daily job after 180 days"))  # fmt: skip
CONTACT = re.compile(r"@|\d{6,}")


def clean_word(q: str) -> str | None:
    """Lower case, single spaces, at most 40 characters; None for anything that may be personal or empty."""
    w = re.sub(r"\s+", " ", (q or "").strip().lower())[:40].strip()
    if len(w) < 2 or CONTACT.search(w.replace(" ", "")) or has_id_number(w):
        return None
    return w


class MissIn(CamelModel):
    q: str = Field(max_length=120)


@public.post("/missed", status_code=204)
async def missed(body: MissIn, request: Request, db: DB) -> None:
    w = clean_word(body.q)
    if not w:
        return None
    key = f"ready-miss:{client_ip(request) or '-'}"
    try:
        await rate_limit.check(db, key, RULES)
    except Exception:  # over the limit: just not counted
        return None
    await rate_limit.record(db, key)
    day = ist_day()
    await db[READY_SEARCHES].update_one(
        {"_id": f"{day}:{w}"}, {"$inc": {"n": 1}, "$setOnInsert": {"day": day, "q": w}}, upsert=True
    )
    return None


@admin.get("/ready-resume-searches")
async def searches(db: DB, _: AdminAuth("dashboard"), days: int = Query(30, ge=1, le=90)) -> dict[str, Any]:
    since = ist_day(now() - timedelta(days=days - 1))
    total: dict[str, int] = {}
    last: dict[str, str] = {}
    async for r in db[READY_SEARCHES].find({"day": {"$gte": since}}):
        total[r["q"]] = total.get(r["q"], 0) + r["n"]
        last[r["q"]] = max(last.get(r["q"], ""), r["day"])
    rows = sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))[:100]
    return {"days": days, "words": [{"q": q, "n": n, "last": last[q]} for q, n in rows]}
