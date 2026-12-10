"""nm7 Practice, Git: my Git practice tasks (Courses G1). The tasks are frontend data
(frontend/src/content/git/tasks/<level>.json) and are judged in the browser on nm7's own simulated Git (a pretend Git
in JavaScript: no real Git, no network), like every practice answer; the server keeps, per task, the last commands I
typed, how many times I finished a try and when I first solved it.

  GET /api/me/git                      {tasks: {task: {solved, tries, commands, solvedAt}}}
  PUT /api/me/git/{task} {commands, passed}
                                       one try of a task: the commands are kept (2000 characters at most), tries goes
                                       up, and passed=true marks it solved (the first time sets solved_at; it stays
                                       solved). -> {solved, first}

A Git lesson (course "git") is done only once one of its 3 linked tasks is solved here (router.solved_practice reads
this collection for Git lessons). No practice points for a task in G1: the lesson gives its 5 points once, like every
course lesson.

Owner only: every read and write is the signed-in person's own. Free for every student.
DPDP: git_tasks is in the retention schedule (3 years after the last change, the owner can choose 90 days to 5 years),
erased with the account (app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py). Nothing here is shown
to anyone else.
"""

import re
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import DB, GIT_TASKS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.trust import retention as R

me = APIRouter(prefix="/api/me/git", tags=["job seekers"])

TASK = re.compile(r"^git-[emh][0-9]{1,3}$")
MAX_COMMANDS = 2000

R.register(R.DataType("git_tasks", "Git practice (your last commands per task, how many tries, when you solved it)",
                      1095, 90, 1825, GIT_TASKS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip


def task_of(task: str) -> str:
    if not TASK.match(task or ""):
        raise ApiError(404, "not_found", "This task isn't here.")
    return task


def view(d: dict[str, Any]) -> dict[str, Any]:
    return {"solved": bool(d.get("solved")), "tries": int(d.get("tries") or 0), "commands": d.get("commands") or "",
            "solvedAt": ms(d.get("solved_at")) if d.get("solved_at") else None}  # fmt: skip


async def solved_ids(db, uid: str, ids: list[str] | tuple[str, ...]) -> set[str]:
    """Which of these tasks I solved."""
    keys = [f"{uid}:{t}" for t in ids]
    if not keys:
        return set()
    return {d["task"] async for d in db[GIT_TASKS].find({"_id": {"$in": keys}, "solved": True}, {"task": 1})}


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return {"tasks": {d["task"]: view(d) async for d in db[GIT_TASKS].find({"user_id": auth.user.id})}}


class TryIn(CamelModel):
    commands: str = Field("", max_length=MAX_COMMANDS)
    passed: bool = False


@me.put("/{task}")
async def check(task: str, body: TryIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    task = task_of(task)
    uid, t = auth.user.id, now()
    _id = f"{uid}:{task}"
    before = await db[GIT_TASKS].find_one({"_id": _id}, {"solved": 1}) or {}
    update: dict[str, Any] = {
        "$set": {"updated_at": t, "commands": body.commands},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "task": task, "created_at": t},
    }
    first = body.passed and not before.get("solved")
    if first:
        update["$set"].update({"solved": True, "solved_at": t})
    await db[GIT_TASKS].update_one({"_id": _id}, update, upsert=True)
    return {"solved": bool(before.get("solved")) or body.passed, "first": bool(first)}
