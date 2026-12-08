"""Nm7 Practice: coding problems. The problems and their tests are frontend data (frontend/src/content/coding/) and
the tests run in the browser (Python in WebAssembly), so the server only keeps each person's code per problem, which
problems they solved (every test passed), and the IST days with a solve (for the streak and "this week").

  GET /api/me/coding              my solved problems, days with a solve (last 60), solved this week (IST), the goal
  GET /api/me/coding/{pid}        my saved code (per language), notes, submissions, and whether I solved it
  PUT /api/me/coding/{pid} {code?, lang?, notes?, passed?, submission?, sawSolution?}
                                  autosave the code of one language (python by default) or the notes;
                                  passed=true marks it solved (whichever language) and counts today;
                                  submission={lang, verdict, passed, total, ms} adds one to My submissions (last 50);
                                  sawSolution=true (Programming basics) notes that the solution was opened before the
                                  first solve: that problem then gives 0 points (app/seek/points.py)

A solve is the browser's word: practice never counts as a verified score (only official skill checks do). The first
solve of a problem in the question bank earns practice points by its level (app/seek/points.py); a re-solve earns none.
A passed save also carries `share` (app/social/practice.py): the once-a-day "Today's set done" panel or first-practice
note, and firstSolve (the first accepted solve of that problem; never true on a repeat).
"""

import re
from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import CODING_DAYS, CODING_PROGRESS, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import IST, ist_day, now
from app.me.service import ms
from app.seek import daily, points
from app.social import practice as social_practice
from app.trust import retention as R

me = APIRouter(prefix="/api/me", tags=["job seekers"])

PID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
KEEP_DAYS = 60
WEEK_GOAL = 10
LANGS = ("python", "javascript", "java", "cpp", "sql", "postgres", "pandas", "c")  # c: Programming basics only
KEEP_SUBMISSIONS = 50

R.register(R.DataType("coding_progress",
                      "Coding practice (your code per problem and language, notes, submissions, problems solved)",
                      1095, 90, 1825,
                      CODING_PROGRESS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip
R.register(R.DataType("coding_days", "Coding practice streak (the days you solved a problem)", 1095, 90, 1825,
                      CODING_DAYS, field="updated_at",
                      note="Last 60 days only; deleted 3 years after the last solve, or with the account"))  # fmt: skip


def pid_of(pid: str) -> str:
    if not PID.match(pid or ""):
        raise ApiError(404, "not_found", "This problem isn't here.")
    return pid


def view(doc: dict | None, pid: str) -> dict[str, Any]:
    d = doc or {}
    other = d.get("codes") or {}
    return {
        "id": pid,
        "code": d.get("code") or "",
        "codes": {"python": d.get("code") or "", **{k: other.get(k) or "" for k in LANGS[1:]}},
        "notes": d.get("notes") or "",
        "submissions": [
            {
                "lang": s.get("lang"),
                "verdict": s.get("verdict"),
                "passed": s.get("passed", 0),
                "total": s.get("total", 0),
                "ms": s.get("ms", 0),
                "at": ms(s.get("at")),
            }
            for s in reversed(d.get("submissions") or [])
        ],
        "solved": bool(d.get("solved")),
        "sawSolution": bool(d.get("saw_solution_at")),
        "updatedAt": ms(d.get("updated_at")),
    }


@me.get("/coding")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    solved = [d["pid"] async for d in db[CODING_PROGRESS].find({"user_id": uid, "solved": True}, {"pid": 1})]
    days = (await db[CODING_DAYS].find_one({"_id": uid})) or {}
    t = now().astimezone(IST)
    monday = (t - timedelta(days=t.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    week = await db[CODING_PROGRESS].count_documents({"user_id": uid, "solved_at": {"$gte": monday}})
    return {
        "solved": sorted(solved),
        "days": days.get("days") or [],
        "week": week,
        "goal": WEEK_GOAL,
        "today": ist_day(),
    }


@me.get("/coding/{pid}")
async def one(pid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    pid = pid_of(pid)
    return view(await db[CODING_PROGRESS].find_one({"_id": f"{auth.user.id}:{pid}"}), pid)


class SubmissionIn(CamelModel):
    lang: Literal["python", "javascript", "java", "cpp", "sql", "postgres", "pandas", "c"]
    verdict: Literal["accepted", "wrong", "error"]
    passed: int = Field(ge=0, le=1000)
    total: int = Field(ge=0, le=1000)
    ms: int = Field(0, ge=0, le=600000)


class CodeIn(CamelModel):
    code: str | None = Field(None, max_length=20000)
    lang: Literal["python", "javascript", "java", "cpp", "sql", "postgres", "pandas", "c"] = "python"
    notes: str | None = Field(None, max_length=5000)
    passed: bool = False
    submission: SubmissionIn | None = None
    saw_solution: bool = False


@me.put("/coding/{pid}")
async def save(pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    pid = pid_of(pid)
    uid = auth.user.id
    t = now()
    patch: dict[str, Any] = {"updated_at": t}
    if body.code is not None:
        patch["code" if body.lang == "python" else f"codes.{body.lang}"] = body.code
    if body.notes is not None:
        patch["notes"] = body.notes
    if body.passed:
        patch["solved"] = True
    update: dict[str, Any] = {"$set": patch, "$setOnInsert": {"user_id": uid, "pid": pid, "started_at": t}}
    if body.saw_solution:
        # only before the first solve (a solved problem's points are already given); $min keeps the first time
        before = await db[CODING_PROGRESS].find_one({"_id": f"{uid}:{pid}"}, {"solved_at": 1})
        if not (before or {}).get("solved_at"):
            update["$min"] = {"saw_solution_at": t}
    if body.submission:
        update["$push"] = {
            "submissions": {"$each": [{**body.submission.model_dump(), "at": t}], "$slice": -KEEP_SUBMISSIONS}
        }
    doc = await db[CODING_PROGRESS].find_one_and_update(
        {"_id": f"{uid}:{pid}"}, update, upsert=True, return_document=True
    )
    share = None
    if body.passed:
        first = False
        if not doc.get("solved_at"):  # the first accepted solve: only one request can set solved_at
            r = await db[CODING_PROGRESS].update_one({"_id": doc["_id"], "solved_at": None}, {"$set": {"solved_at": t}})
            first = bool(r.modified_count)
        today = ist_day(t)
        oldest = ist_day(t - timedelta(days=KEEP_DAYS))
        await db[CODING_DAYS].update_one(
            {"_id": uid}, {"$addToSet": {"days": today}, "$set": {"updated_at": t}}, upsert=True
        )
        await db[CODING_DAYS].update_one({"_id": uid}, {"$pull": {"days": {"$lt": oldest}}})
        in_set = await daily.mark_solved(db, uid, pid, t)  # counts for today's daily set when it is one of its items
        saw = bool(doc.get("saw_solution_at"))  # basics: the solution was opened before this first solve -> 0 points
        got = await points.on_solve(db, uid, pid, t, saw_solution=saw)  # points: once per problem
        # share after practice: the "Today's set done" panel, the first-practice note, firstSolve
        share = await social_practice.after_practice(db, uid, in_set=in_set, got=got, first_solve=first, at=t)
    out = view(doc, pid)
    return {**out, "share": share} if share is not None else out
