"""Nm7 Practice: coding problems. The problems and their tests are frontend data (frontend/src/content/coding/) and
the tests run in the browser (Python in WebAssembly), so the server only keeps each person's code per problem, which
problems they solved (every test passed), and the IST days with a solve (for the streak and "this week").

  GET /api/me/coding              my solved problems, days with a solve (last 60), solved this week (IST), the goal
  GET /api/me/coding/{pid}        my saved code for one problem and whether I solved it
  PUT /api/me/coding/{pid} {code?, passed?}   autosave the code; passed=true marks it solved and counts today

A solve is the browser's word: practice never counts as a verified score (only official skill checks do).
"""

import re
from datetime import timedelta
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import CODING_DAYS, CODING_PROGRESS, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import IST, ist_day, now
from app.me.service import ms
from app.trust import retention as R

me = APIRouter(prefix="/api/me", tags=["job seekers"])

PID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
KEEP_DAYS = 60
WEEK_GOAL = 10

R.register(R.DataType("coding_progress", "Coding practice (your code per problem, problems solved)", 1095, 90, 1825,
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
    return {
        "id": pid,
        "code": d.get("code") or "",
        "solved": bool(d.get("solved")),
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


class CodeIn(CamelModel):
    code: str | None = Field(None, max_length=20000)
    passed: bool = False


@me.put("/coding/{pid}")
async def save(pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    pid = pid_of(pid)
    uid = auth.user.id
    t = now()
    patch: dict[str, Any] = {"updated_at": t}
    if body.code is not None:
        patch["code"] = body.code
    if body.passed:
        patch["solved"] = True
    doc = await db[CODING_PROGRESS].find_one_and_update(
        {"_id": f"{uid}:{pid}"},
        {"$set": patch, "$setOnInsert": {"user_id": uid, "pid": pid, "started_at": t}},
        upsert=True,
        return_document=True,
    )
    if body.passed:
        if not doc.get("solved_at"):
            await db[CODING_PROGRESS].update_one({"_id": doc["_id"]}, {"$set": {"solved_at": t}})
        today = ist_day(t)
        oldest = ist_day(t - timedelta(days=KEEP_DAYS))
        await db[CODING_DAYS].update_one(
            {"_id": uid}, {"$addToSet": {"days": today}, "$set": {"updated_at": t}}, upsert=True
        )
        await db[CODING_DAYS].update_one({"_id": uid}, {"$pull": {"days": {"$lt": oldest}}})
    return view(doc, pid)
