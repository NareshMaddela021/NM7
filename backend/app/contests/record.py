"""A student's contest record (C3): the rating, the badges and the past-contests archive with their own rank.

  GET /api/me/contest-record?limit=&before=   {rating {rating, contests, best, rated}, history [...], badges [...],
                                              counts {top10, top100, streak4}, past [...], more, showOnJobProfile}
      past: the final public contests (rules.is_public: never college or org contests, never drafts), newest
            first (`before`: a start time in ms, for the next page), each with
            {id, title, kind, label, startAt, rated, mine}; mine (only when I took part) is
            {rank, total, score, solved, time, disqualified, delta, after, badges [keys]}. The final leaderboard and
            the solutions are on the contest's own page (frontend lib/contestRecord.js builds the links).

The Job Profile (job_profile): the rating, how many rated contests and the badge counts, added to the shared Job
Profile (app/work/router.py) only when the student turned on "Show my contest rating" (privacy.contest_rating, off by
default) and has at least one rated contest. Nothing else (no contest names, no ranks).

DPDP (export / erase, wired in app/hire/vetting/trust.py "Download my data" and app/me/erase.py): contest_ratings,
contest_rating_history and contest_badges, all the person's own; the retention types are registered in rating.py and
badges.py (3 years).
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Query

from app.auth.deps import CustomerAuth
from app.contests import badges as BG
from app.contests import kinds as K
from app.contests import rating as RT
from app.contests import rules as RU
from app.core.db import (
    CONTEST_BADGES,
    CONTEST_ENTRIES,
    CONTEST_RATING_HISTORY,
    CONTEST_RATINGS,
    CONTESTS,
    DB,
    JOB_PROFILES,
)
from app.me.service import from_ms, ms

me = APIRouter(prefix="/api/me/contest-record", tags=["contests"])

PAGE = 20


def _clean(d: dict[str, Any], drop: tuple[str, ...] = ("_id", "user_id")) -> dict[str, Any]:
    return {k: (ms(v) if isinstance(v, datetime) else v) for k, v in d.items() if k not in drop}


async def history_of(db, uid: str) -> list[dict[str, Any]]:
    rows = [h async for h in db[CONTEST_RATING_HISTORY].find({"user_id": uid}).sort("at", -1).limit(200)]
    return [{"contestId": h["contest_id"], "title": h.get("title") or "", "kind": h.get("kind"), "rank": h.get("rank"),
             "total": h.get("total"), "before": h.get("before"), "after": h.get("after"), "delta": h.get("delta"),
             "at": ms(h.get("contest_end") or h.get("at"))} for h in rows]  # fmt: skip


def _in_order(keys: list[str]) -> list[str]:
    return sorted(keys, key=lambda k: BG.ORDER.index(k) if k in BG.ORDER else len(BG.ORDER))


def _label(key: str | None) -> str:
    try:
        return K.get(key).label
    except KeyError:
        return "Contest"


async def past(db, uid: str, limit: int = PAGE, before: datetime | None = None) -> tuple[list[dict[str, Any]], bool]:
    """The final contests, newest first, each with my own row when I took part."""
    q: dict[str, Any] = {"status": "final", **RU.public_query()}  # public contests only: never college / org
    if before:
        q["start_at"] = {"$lt": before}
    fields = {"kind": 1, "title": 1, "start_at": 1, "end_at": 1, "rating": 1, "ranked": 1, "rated": 1, "org_id": 1}
    cs = [c async for c in db[CONTESTS].find(q, fields).sort("start_at", -1).limit(limit + 1)]
    more = len(cs) > limit
    cs = cs[:limit]
    ids = [c["_id"] for c in cs]
    if not ids:
        return [], False
    mine = {e["contest_id"]: e async for e in db[CONTEST_ENTRIES].find({"contest_id": {"$in": ids}, "user_id": uid})}
    hist = {
        h["contest_id"]: h async for h in db[CONTEST_RATING_HISTORY].find({"contest_id": {"$in": ids}, "user_id": uid})
    }
    got: dict[str, list[str]] = {}
    async for b in db[CONTEST_BADGES].find({"contest_id": {"$in": ids}, "user_id": uid}, {"contest_id": 1, "key": 1}):
        got.setdefault(b["contest_id"], []).append(b["key"])
    out = []
    for c in cs:
        row = {"id": c["_id"], "title": c.get("title") or "", "kind": c.get("kind"), "label": _label(c.get("kind")),
               "startAt": ms(c.get("start_at")), "rated": RT.is_rated(RT.kind_of(c), c), "mine": None}  # fmt: skip
        e = mine.get(c["_id"])
        if e:
            h = hist.get(c["_id"]) or {}
            dq = bool(e.get("disqualified"))
            total = h.get("total") or c.get("ranked")  # C1 stores how many were ranked on the final contest
            if total is None and not dq:
                total = await db[CONTEST_ENTRIES].count_documents(
                    {"contest_id": c["_id"], "disqualified": {"$ne": True}}
                )
            row["mine"] = {"rank": None if dq else (h.get("rank") or e.get("rank")), "total": total,
                           "score": int(e.get("score") or 0), "solved": int(e.get("solved") or 0),
                           "time": int(e.get("time") or 0), "disqualified": dq, "delta": h.get("delta"),
                           "after": h.get("after"), "badges": _in_order(got.get(c["_id"], []))}  # fmt: skip
        out.append(row)
    return out, more


async def shown_on_job_profile(db, uid: str) -> bool:
    d = await db[JOB_PROFILES].find_one({"_id": uid}, {"privacy": 1})
    return bool(((d or {}).get("privacy") or {}).get("contest_rating"))


@me.get("")
async def my_record(auth: CustomerAuth, db: DB, limit: int = Query(PAGE, ge=1, le=50),
                    before: int | None = Query(None, ge=0)) -> dict[str, Any]:  # fmt: skip
    uid = auth.user.id
    bs = await BG.badges_of(db, uid)
    rows, more = await past(db, uid, limit, from_ms(before) if before else None)
    return {"rating": await RT.rating_of(db, uid), "history": await history_of(db, uid), "badges": bs,
            "counts": BG.counts(bs), "past": rows, "more": more,
            "showOnJobProfile": await shown_on_job_profile(db, uid)}  # fmt: skip


async def job_profile(db, uid: str) -> dict[str, Any] | None:
    """What a shared Job Profile shows (only with "Show my contest rating" on): None before a first rated contest."""
    r = await RT.rating_of(db, uid)
    if not r["rated"]:
        return None
    return {"rating": r["rating"], "contests": r["contests"], "best": r["best"],
            "badges": BG.counts(await BG.badges_of(db, uid))}  # fmt: skip


# ---------- DPDP ----------


async def export(db, uid: str) -> dict[str, Any]:
    """For "Download my data": my rating, its history, my badges and the Job Profile switch."""
    cur = await db[CONTEST_RATINGS].find_one({"_id": uid})
    return {
        "rating": _clean(cur, ("_id",)) if cur else None,
        "history": [_clean(h) async for h in db[CONTEST_RATING_HISTORY].find({"user_id": uid}).sort("at", 1)],
        "badges": [_clean(b) async for b in db[CONTEST_BADGES].find({"user_id": uid}).sort("at", 1)],
        "showOnJobProfile": await shown_on_job_profile(db, uid),
    }


async def erase(db, uid: str) -> dict[str, int]:
    """With the account: my rating, its history and my badges (the switch goes with the Job Profile)."""
    return {
        "contest_ratings": (await db[CONTEST_RATINGS].delete_many({"_id": uid})).deleted_count,
        "contest_rating_history": (await db[CONTEST_RATING_HISTORY].delete_many({"user_id": uid})).deleted_count,
        "contest_badges": (await db[CONTEST_BADGES].delete_many({"user_id": uid})).deleted_count,
    }
