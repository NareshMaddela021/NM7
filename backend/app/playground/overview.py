# ruff: noqa: E501  (dense response lines)
"""Code playground (pg-hij, item h): Admin > Coding tests: every coding test round, read only.

One list over `playground_test_sets`: company coding tests (Hire now), college practice sets and drive-day rounds.
Each row: kind, title, owner (the company or the college), status and counts (invited, started, finished, average
score). Filters by kind and status, 20 a page. Read only: no code, no names of candidates, no integrity flags.

Status, from what the code models (a test set has no stored status):
  company   draft   (not sent to anyone yet)     live   (sent to at least one person)
  college   live    (a practice set is open to its groups while it exists)
  drive     scheduled (before opensAt)  live (inside the window)  closed (after closesAt)

Invited: company = the people it was sent to; college / drive = active members of its groups who gave the group
consent (the same people the college sees). Started / finished / average: from `playground_tests` (finished = graded).

  GET /api/admin/playground/tests?kind=&status=&page=     (admin "jobs" role, two-step login)
"""

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Query

from app.admin.deps import AdminAuth
from app.core.db import COMPANIES, DB, MEMBERSHIPS, ORGANIZATIONS, PLAYGROUND_TEST_SETS, PLAYGROUND_TESTS
from app.core.time import now
from app.me.service import ms

admin = APIRouter(prefix="/api/admin/playground/tests", tags=["playground"])

SIZE = 20
KINDS = ("company", "college", "drive")
STATUSES = ("draft", "scheduled", "live", "closed")


def status_of(s: dict[str, Any], t: datetime) -> str:
    if s["kind"] == "company":
        return "live" if s.get("sent") else "draft"
    if s["kind"] == "drive":
        if s.get("opens_at") and t < s["opens_at"]:
            return "scheduled"
        return "closed" if s.get("closes_at") and t >= s["closes_at"] else "live"
    return "live"


def _query(kind: str, status: str, t: datetime) -> dict[str, Any]:
    """The Mongo filter for a kind and a status (the same rules as status_of)."""
    by_kind: dict[str, dict[str, dict[str, Any] | None]] = {
        "company": {"draft": {"sent.0": {"$exists": False}}, "live": {"sent.0": {"$exists": True}}},
        "college": {"live": {}},
        "drive": {"scheduled": {"opens_at": {"$gt": t}}, "live": {"opens_at": {"$lte": t}, "closes_at": {"$gt": t}},
                  "closed": {"closes_at": {"$lte": t}}},
    }  # fmt: skip
    ors = []
    for k in KINDS if kind == "all" else (kind,):
        if status == "all":
            ors.append({"kind": k})
        elif status in by_kind[k]:
            ors.append({"kind": k, **(by_kind[k][status] or {})})
    if not ors:
        return {"_id": {"$exists": False}}  # nothing has this kind + status (e.g. a closed practice set)
    return ors[0] if len(ors) == 1 else {"$or": ors}


async def _counts(db, ids: list[str]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    pipe = [
        {"$match": {"ref": {"$in": ids}, "kind": {"$in": list(KINDS)}}},
        {"$group": {"_id": "$ref", "started": {"$sum": 1},
                    "finished": {"$sum": {"$cond": [{"$eq": ["$submission.status", "done"]}, 1, 0]}},
                    "avg": {"$avg": {"$cond": [{"$eq": ["$submission.status", "done"]}, "$submission.score", None]}}}},
    ]  # fmt: skip
    async for r in await db[PLAYGROUND_TESTS].aggregate(pipe):
        out[r["_id"]] = {
            "started": r["started"],
            "finished": r["finished"],
            "average": None if r["avg"] is None else round(r["avg"]),
        }
    return out


async def _invited(db, s: dict[str, Any]) -> int:
    if s["kind"] == "company":
        return len(s.get("sent") or [])
    gids = s.get("group_ids") or []
    if not gids:
        return 0
    return await db[MEMBERSHIPS].count_documents({"group_id": {"$in": gids}, "left_at": None, "consent.given": True})


@admin.get("")
async def list_tests(
    db: DB,
    _: AdminAuth("jobs"),
    kind: Literal["all", "company", "college", "drive"] = "all",
    status: Literal["all", "draft", "scheduled", "live", "closed"] = "all",
    page: int = Query(1, ge=1, le=1000),
) -> dict[str, Any]:
    t = now()
    q = _query(kind, status, t)
    total = await db[PLAYGROUND_TEST_SETS].count_documents(q)
    fields = {
        "kind": 1,
        "title": 1,
        "owner": 1,
        "company_id": 1,
        "org_id": 1,
        "problem_title": 1,
        "minutes": 1,
        "sent.user_id": 1,
        "group_ids": 1,
        "opens_at": 1,
        "closes_at": 1,
        "created_at": 1,
        "challenge._id": 1,
    }  # never the tests or the snapshot
    rows = (
        await db[PLAYGROUND_TEST_SETS]
        .find(q, fields)
        .sort("created_at", -1)
        .skip((page - 1) * SIZE)
        .limit(SIZE)
        .to_list(None)
    )
    cids = list({r["company_id"] for r in rows if r.get("company_id")})
    oids = list({r["org_id"] for r in rows if r.get("org_id")})
    cos = {
        c["_id"]: (c.get("details") or {}).get("legal_name") or "A company"
        async for c in db[COMPANIES].find({"_id": {"$in": cids}}, {"details.legal_name": 1})
    }
    orgs = {
        o["_id"]: o.get("name") or "A college"
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": oids}}, {"name": 1})
    }
    counts = await _counts(db, [r["_id"] for r in rows])
    items = []
    for r in rows:
        c = counts.get(r["_id"], {"started": 0, "finished": 0, "average": None})
        company = r["kind"] == "company"
        items.append({"id": r["_id"], "kind": r["kind"], "title": r["title"], "problem": r.get("problem_title", ""), "minutes": r.get("minutes"),
                      "ownerType": "company" if company else "college",
                      "owner": cos.get(r.get("company_id"), "A company") if company else orgs.get(r.get("org_id"), "A college"),
                      "status": status_of(r, t), "ownChallenge": bool(r.get("challenge")), "opensAt": ms(r.get("opens_at")), "closesAt": ms(r.get("closes_at")),
                      "createdAt": ms(r["created_at"]), "invited": await _invited(db, r), **c})  # fmt: skip
    return {
        "items": items,
        "total": total,
        "page": page,
        "size": SIZE,
        "kinds": list(KINDS),
        "statuses": list(STATUSES),
    }
