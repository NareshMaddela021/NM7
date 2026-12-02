"""The "Companies hiring on Nm7" lane, first on a signed-in job seeker's My dashboard and the jobs page.

  GET /api/me/hiring-on-nm7 → {items}

Open jobs that companies posted on Nm7 themselves (source "company", apply on Nm7), best match first (the job board's
match score, rules only; newest first on a tie or without a resume), at most LANE jobs, at most PER_COMPANY from one
company, jobs already applied to left out. Each card carries the company's "Usually replies in N days" (replyDays)
from its cached score (app/companies/trust.py: the median days to a first action over 90 days, None with fewer than
5), never a made-up number. No such jobs: no items, and the lane is not shown.
"""

from typing import Any

from fastapi import APIRouter

from app.auth.deps import CustomerAuth
from app.core.db import APPLICATIONS, DB, JOBS, USERS
from app.jobs import fit as fitmod
from app.jobs.public import badges, live_filter, public_out

router = APIRouter(prefix="/api/me", tags=["job board"])

LANE = 8
PER_COMPANY = 2
POOL = 100


def lane_order(rows: list[dict[str, Any]], per: int = PER_COMPANY, size: int = LANE) -> list[dict[str, Any]]:
    """rows of {job, match (or None)}: best match first, then newest; at most `per` of one company, `size` in all."""
    rows = sorted(rows, key=lambda r: -(r["job"].get("posted_at") or r["job"]["created_at"]).timestamp())
    rows.sort(key=lambda r: -((r["match"] or {}).get("score") or 0))  # stable: newest first among equal scores
    count: dict[str, int] = {}
    out: list[dict[str, Any]] = []
    for r in rows:
        cid = r["job"]["company_id"]
        if count.get(cid, 0) < per:
            count[cid] = count.get(cid, 0) + 1
            out.append(r)
        if len(out) == size:
            break
    return out


@router.get("/hiring-on-nm7")
async def hiring_on_nm7(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    u = await db[USERS].find_one({"_id": uid}, {"demo": 1}) or {}
    base = {"status": "active", "demo": True} if u.get("demo") else live_filter()  # as the Jobs for you card
    applied = [a["job_id"] async for a in db[APPLICATIONS].find({"user_id": uid, "job_id": {"$exists": True}})]
    q = {"source": "company", "apply.method": "nm7", "company_id": {"$type": "string"}, "_id": {"$nin": applied}}
    pool = await db[JOBS].find({"$and": [base, q]}).sort([("posted_at", -1), ("_id", 1)]).limit(POOL).to_list(None)
    if not pool:
        return {"items": []}
    person = await fitmod.person_for(db, uid)
    scored = await fitmod.fits(db, uid, person, pool, save=False) if person else {}
    rows = lane_order([{"job": j, "match": scored.get(j["_id"])} for j in pool])
    marks = await badges(db, [r["job"] for r in rows])
    items = []
    for r in rows:
        j = r["job"]
        trust = marks.get(j["company_id"])
        items.append(
            {
                **public_out(j),
                "match": r["match"],
                "replyDays": (trust or {}).get("replyDays"),
                **({"companyTrust": trust} if trust else {}),
                "demo": bool(j.get("demo")),
            }
        )
    return {"items": items}
