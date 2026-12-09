"""nm7 Practice, Excel: my Excel practice tasks (Courses E1). The tasks are frontend data
(frontend/src/content/excel/tasks/<level>.json) and are judged in the browser on nm7's own spreadsheet engine, like
every practice answer; the server keeps, per task, my last formula, how many times I checked and when I first solved it.

  GET /api/me/excel                    {tasks: {task: {solved, tries, formula, solvedAt}}}
  PUT /api/me/excel/{task} {formula, passed}
                                       one check of a task: the formula is kept (500 characters at most), tries goes up,
                                       and passed=true marks it solved (the first time sets solved_at; it stays solved).
                                       -> {solved, first}

An Excel lesson (course "excel") is done only once one of its 3 linked tasks is solved here (router.solved_practice
reads this collection for Excel lessons, coding_progress for the others). No practice points for a task in E1: the
lesson gives its 5 points once, like every course lesson.

Owner only: every read and write is the signed-in person's own. Free for every student.
DPDP: excel_tasks is in the retention schedule (3 years after the last change, the owner can choose 90 days to 5 years),
erased with the account (app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py). Nothing here is shown
to anyone else.
"""

import re
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import DB, EXCEL_TASKS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.trust import retention as R

me = APIRouter(prefix="/api/me/excel", tags=["job seekers"])

TASK = re.compile(r"^excel-[emh][0-9]{1,3}$")
MAX_FORMULA = 500

R.register(R.DataType("excel_tasks", "Excel practice (your last formula per task, how many checks, when you solved it)",
                      1095, 90, 1825, EXCEL_TASKS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip


def task_of(task: str) -> str:
    if not TASK.match(task or ""):
        raise ApiError(404, "not_found", "This task isn't here.")
    return task


def view(d: dict[str, Any]) -> dict[str, Any]:
    return {"solved": bool(d.get("solved")), "tries": int(d.get("tries") or 0), "formula": d.get("formula") or "",
            "solvedAt": ms(d.get("solved_at")) if d.get("solved_at") else None}  # fmt: skip


async def solved_ids(db, uid: str, ids: list[str] | tuple[str, ...]) -> set[str]:
    """Which of these tasks I solved."""
    keys = [f"{uid}:{t}" for t in ids]
    if not keys:
        return set()
    return {d["task"] async for d in db[EXCEL_TASKS].find({"_id": {"$in": keys}, "solved": True}, {"task": 1})}


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return {"tasks": {d["task"]: view(d) async for d in db[EXCEL_TASKS].find({"user_id": auth.user.id})}}


class TryIn(CamelModel):
    formula: str = Field("", max_length=MAX_FORMULA)
    passed: bool = False


@me.put("/{task}")
async def check(task: str, body: TryIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    task = task_of(task)
    uid, t = auth.user.id, now()
    _id = f"{uid}:{task}"
    before = await db[EXCEL_TASKS].find_one({"_id": _id}, {"solved": 1}) or {}
    update: dict[str, Any] = {
        "$set": {"updated_at": t, "formula": body.formula},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "task": task, "created_at": t},
    }
    first = body.passed and not before.get("solved")
    if first:
        update["$set"].update({"solved": True, "solved_at": t})
    await db[EXCEL_TASKS].update_one({"_id": _id}, update, upsert=True)
    return {"solved": bool(before.get("solved")) or body.passed, "first": bool(first)}
