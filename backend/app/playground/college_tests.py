# ruff: noqa: E501  (dense response lines)
"""Code playground STEP D (part 2): college practice sets and the drive-day coding round, on the timed-round engine.

A coordinator (inside their Scope: their organization and, when limited, their groups; anything else is 404) makes a
set: one problem (T14's active, validated ones), the languages, a time limit and the groups it is for.

  college   a practice set: students of those groups practise it whenever they like (one timed round each)
  drive     a drive-day coding round: a fixed window (opensAt to closesAt); a round can start only inside it, and
            every round ends by closesAt at the latest, whatever the time limit (needs the "drives" feature)

Results go to the coordinator under the existing college sharing rules: only active members of the set's groups who
gave the group consent (app/college/common.members_of), only groups the coordinator may see. The coordinator sees
each student's state and score, never their code or replay (code stays the student's). Integrity flags are not
shown to colleges either; Nm7 reviews them and nothing is rejected on a flag. Every staff action is in the
organization's Activity log.

Staff (/api/org/{org_id}/playground/sets; coordinators manage, viewers only look):
  GET  ""                      the sets
  POST ""                      {title, kind, problem, languages, minutes, groupIds, opensAt?, closesAt?}  (Drives plan)
  GET  /{sid}/results          per student: name, roll, group, state, score
  GET  /ready                  Nm7's ready practice sets (every plan)
  POST /ready                  {problem, groupIds}: share a ready set with these groups (every plan)
  GET  /simple                 the practice sets with simple counts (students, started, done, average)

pg-hij (item j): a college WITHOUT the Drives feature gets the simple screen only (Org > Coding practice): it picks
from Nm7's ready practice sets (the active, validated problems with their own time limit and every language), shares
them with its groups and sees simple counts. It can't make its own sets or a drive-day round (both need Drives:
404 without). With Drives everything is as before (and the ready sets work there too).
Students: listed in GET /api/me/playground/tests (company_tests.py); POST /api/me/playground/sets/{sid}/start
"""

from datetime import datetime, timedelta
from typing import Any, Literal

from bson import ObjectId
from fastapi import APIRouter, Request
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.college.common import log, members_of, org_with, public, scoped_groups
from app.core import rate_limit
from app.core.db import DB, MEMBERSHIPS, ORGANIZATIONS, PLAYGROUND_TEST_SETS, PLAYGROUND_TESTS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.orgs.scope import NOT_FOUND, OrgScope, features_of
from app.playground import coding as K

staff = APIRouter(prefix="/api/org/{org_id}/playground/sets", tags=["playground"])
me = APIRouter(prefix="/api/me/playground/sets", tags=["playground"])

MAX_WINDOW_H = 12


class SetIn(CamelModel):
    title: str = Field(min_length=1, max_length=80)
    kind: Literal["college", "drive"] = "college"
    problem: str = Field(min_length=1, max_length=60)
    languages: list[str] = Field(default_factory=list, max_length=10)
    minutes: int = Field(45, ge=K.MIN_MINUTES, le=K.MAX_MINUTES)
    group_ids: list[str] = Field(min_length=1, max_length=50)
    opens_at: datetime | None = None
    closes_at: datetime | None = None


def set_out(s: dict[str, Any], names: dict[str, str] | None = None) -> dict[str, Any]:
    return {"id": s["_id"], "kind": s["kind"], "title": s["title"], "problem": s["problem_title"], "languages": list(s["languages"]),
            "minutes": s["minutes"], "groupIds": list(s["group_ids"]), "groups": [(names or {}).get(g, "") for g in s["group_ids"]],
            "opensAt": ms(s.get("opens_at")), "closesAt": ms(s.get("closes_at")), "createdAt": ms(s["created_at"])}  # fmt: skip


async def _feature(db, scope, kind: str) -> dict[str, Any]:
    if kind == "drive":
        return await org_with(db, scope, "drives")
    o = await db[ORGANIZATIONS].find_one({"_id": scope.org_id})
    if not o:
        raise NOT_FOUND
    return o


@staff.get("")
async def list_sets(db: DB, scope: OrgScope) -> list[dict[str, Any]]:
    await _feature(db, scope, "college")
    q: dict[str, Any] = {"owner": "org", "org_id": scope.org_id}
    if scope.group_ids is not None:
        q["group_ids"] = {"$in": scope.group_ids}
    groups = {g["_id"]: g["name"] for g in await scoped_groups(db, scope)}
    return [set_out(s, groups) async for s in db[PLAYGROUND_TEST_SETS].find(q).sort("created_at", -1).limit(200)]


@staff.post("", status_code=201)
async def create_set(body: SetIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    await _feature(db, scope, "drive")  # own sets and drive-day rounds: the Drives plan (without: the ready sets)
    scope.require("manage")
    groups = await scoped_groups(db, scope, body.group_ids)  # ids outside the scope: 404
    p = await K.problem(db, body.problem)
    snap = K.snapshot(p, body.languages or None)
    s: dict[str, Any] = {"_id": str(ObjectId()), "owner": "org", "org_id": scope.org_id, "kind": body.kind, "title": body.title.strip(),
                         "problem_id": p["_id"], "problem_title": p["title"], "languages": list(snap["languages"]),
                         "minutes": K.minutes_ok(body.minutes), "group_ids": [g["_id"] for g in groups], "created_by": scope.actor_id, "created_at": now()}  # fmt: skip
    if body.kind == "drive":
        o, c = body.opens_at, body.closes_at
        if not o or not c or c <= o or (c - o).total_seconds() > MAX_WINDOW_H * 3600:
            raise ApiError(
                400, "window", f"A drive-day round needs a window: it opens, then closes within {MAX_WINDOW_H} hours."
            )
        if o.tzinfo is None or c.tzinfo is None:
            raise ApiError(400, "window", "Send the window with its time zone.")
        s.update(opens_at=o, closes_at=c)
    await db[PLAYGROUND_TEST_SETS].insert_one(s)
    await log(db, scope, request, "playground_set_create", s["_id"], kind=s["kind"], title=s["title"])
    return set_out(s, {g["_id"]: g["name"] for g in groups})


class ReadyIn(CamelModel):
    problem: str = Field(min_length=1, max_length=60)
    group_ids: list[str] = Field(min_length=1, max_length=50)


READY_RULES = [(30, timedelta(days=1))]


@staff.get("/ready")
async def ready_sets(db: DB, scope: OrgScope) -> dict[str, Any]:
    o = await _feature(db, scope, "college")
    return {"sets": [{"id": p["id"], "title": p["title"], "minutes": p["minutes"], "languages": p["languages"], "skills": p["skills"]}
                     for p in await K.problems(db)], "drives": features_of(o)["drives"]}  # fmt: skip


@staff.post("/ready", status_code=201)
async def share_ready(body: ReadyIn, request: Request, db: DB, scope: OrgScope) -> dict[str, Any]:
    await _feature(db, scope, "college")
    scope.require("manage")
    groups = await scoped_groups(db, scope, body.group_ids)  # ids outside the scope: 404
    p = await K.problem(db, body.problem)  # only Nm7's active, validated problems
    gids = [g["_id"] for g in groups]
    if await db[PLAYGROUND_TEST_SETS].find_one(
        {"owner": "org", "org_id": scope.org_id, "ready": p["_id"], "group_ids": {"$all": gids, "$size": len(gids)}},
        {"_id": 1},
    ):
        raise ApiError(409, "shared", "This practice set is already shared with these groups.")
    await rate_limit.check(
        db, f"pg-ready:{scope.org_id}", READY_RULES, "You shared many practice sets today. Please try again tomorrow."
    )
    snap = K.snapshot(p)
    s: dict[str, Any] = {"_id": str(ObjectId()), "owner": "org", "org_id": scope.org_id, "kind": "college", "ready": p["_id"], "title": p["title"],
                         "problem_id": p["_id"], "problem_title": p["title"], "languages": list(snap["languages"]),
                         "minutes": K.minutes_ok(int(p.get("minutes") or 30)), "group_ids": gids, "created_by": scope.actor_id, "created_at": now()}  # fmt: skip
    await db[PLAYGROUND_TEST_SETS].insert_one(s)
    await rate_limit.record(db, f"pg-ready:{scope.org_id}")
    await log(db, scope, request, "playground_set_create", s["_id"], kind="college", title=s["title"], ready=True)
    return set_out(s, {g["_id"]: g["name"] for g in groups})


@staff.get("/simple")
async def simple(db: DB, scope: OrgScope) -> dict[str, Any]:
    """The practice sets with simple counts only (no per-student rows): the screen for colleges without Drives."""
    await _feature(db, scope, "college")
    q: dict[str, Any] = {"owner": "org", "org_id": scope.org_id, "kind": "college"}
    if scope.group_ids is not None:
        q["group_ids"] = {"$in": scope.group_ids}
    visible = await scoped_groups(db, scope)
    names = {g["_id"]: g["name"] for g in visible}
    out = []
    for s in await db[PLAYGROUND_TEST_SETS].find(q).sort("created_at", -1).limit(100).to_list(None):
        groups = [g for g in visible if g["_id"] in s["group_ids"]]
        members = {m["user_id"] for m in await members_of(db, groups)} if groups else set()  # consenting, active
        started = done = 0
        scores: list[int] = []
        async for d in db[PLAYGROUND_TESTS].find(
            {"kind": "college", "ref": s["_id"], "user_id": {"$in": list(members)}}, {"submission": 1}
        ):
            started += 1
            sub = d.get("submission") or {}
            if sub.get("status") == "done":
                done += 1
                scores.append(int(sub.get("score") or 0))
        out.append({**set_out(s, names), "ready": bool(s.get("ready")),
                    "counts": {"students": len(members), "started": started, "done": done, "average": round(sum(scores) / len(scores)) if scores else None}})  # fmt: skip
    return {"sets": out}


@staff.get("/{sid}/results")
async def set_results(sid: str, db: DB, scope: OrgScope) -> dict[str, Any]:
    s = await db[PLAYGROUND_TEST_SETS].find_one({"_id": sid, "owner": "org", "org_id": scope.org_id})
    if not s:
        raise NOT_FOUND
    await _feature(db, scope, s["kind"])
    groups = [g for g in await scoped_groups(db, scope) if g["_id"] in s["group_ids"]]
    if not groups:
        raise NOT_FOUND
    rows = []
    for m in await members_of(db, groups):  # active members with the group consent only
        d = await db[PLAYGROUND_TESTS].find_one({"user_id": m["user_id"], "kind": s["kind"], "ref": sid})
        if d:
            d = await K.expire(db, d)
        r = K.result_row(d) if d else {"status": "not_started"}
        rows.append({**public(m), "status": r["status"], "score": r.get("score"), "passed": r.get("passed"), "total": r.get("total"),
                     "timedOut": r.get("timedOut", False), "doneAt": r.get("doneAt")})  # fmt: skip
    done = [r["score"] for r in rows if r["score"] is not None]
    return {
        "set": set_out(s),
        "rows": rows,
        "counts": {"students": len(rows), "done": len(done), "average": round(sum(done) / len(done)) if done else None},
    }


# --- students -------------------------------------------------------------------------------------------------


async def _groups_of(db, uid: str) -> list[str]:
    return [
        m["group_id"]
        async for m in db[MEMBERSHIPS].find({"user_id": uid, "left_at": None, "consent.given": True}, {"group_id": 1})
    ]


async def my_sets(db, uid: str) -> list[dict[str, Any]]:
    gids = await _groups_of(db, uid)
    if not gids:
        return []
    out = []
    async for s in (
        db[PLAYGROUND_TEST_SETS].find({"owner": "org", "group_ids": {"$in": gids}}).sort("created_at", -1).limit(100)
    ):
        o = await db[ORGANIZATIONS].find_one({"_id": s["org_id"]}, {"name": 1}) or {}
        d = await db[PLAYGROUND_TESTS].find_one({"user_id": uid, "kind": s["kind"], "ref": s["_id"]})
        out.append({**set_out(s), "groupIds": None, "groups": None, "by": o.get("name", ""), "roundId": str(d["_id"]) if d else None,
                    "state": K.result_row(d)["status"] if d else "not_started"})  # fmt: skip
    return out


@me.post("/{sid}/start")
async def start(sid: str, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid = auth.user.id
    s = await db[PLAYGROUND_TEST_SETS].find_one(
        {"_id": sid, "owner": "org", "group_ids": {"$in": await _groups_of(db, uid)}}
    )
    if not s:
        raise ApiError(404, "not_found", "That coding set isn’t here.")
    old = await db[PLAYGROUND_TESTS].find_one({"user_id": uid, "kind": s["kind"], "ref": sid})
    st, _ = await K.sandbox(db, uid)
    if not old and s["kind"] == "drive":
        t = now()
        if t < s["opens_at"]:
            raise ApiError(409, "not_open", "This drive-day round hasn’t opened yet.")
        if t >= s["closes_at"]:
            raise ApiError(409, "closed", "This drive-day round has closed.")
    o = await db[ORGANIZATIONS].find_one({"_id": s["org_id"]}, {"name": 1}) or {}
    p = await K.problem(db, s["problem_id"])
    d = old or await K.open_round(db, uid, s["kind"], K.snapshot(p, s["languages"]), s["minutes"], ref=sid,
                                  ends_at=s.get("closes_at"), extra={"label": f"{o.get('name', '')} · {s['title']}", "org_id": s["org_id"]})  # fmt: skip
    return await K.view(db, d, st)
