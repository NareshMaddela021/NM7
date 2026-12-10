"""Nm7 Practice: Prompt practice (part of nm7 Courses I2, next to AI basics for everyone). 60 pre-written tasks in 3
kinds: choose the better prompt, pick the missing instruction, fix the weak prompt. The questions and options are
frontend data (frontend/src/content/prompts/tasks.json, no answers); the right option, a hint and the explanation are
here only (prompt_keys.json), so each answer is marked on the server, like the chapter quizzes. No AI is ever called:
every task and every check is pre-written.

  GET  /api/me/prompts                   my answers by task id ({solved, tries, at}) and the solved count
  POST /api/me/prompts/{task} {choice}   one answer, marked here: right -> solved (once), the explanation and the right
                                          option; wrong -> the hint only (try again). The first right answer gives 2
                                          practice points once (app/seek/points.py award: source "mcq", item
                                          "prompt:<task>", like any multiple-choice practice question).

Owner only: every read and write is the signed-in person's own. The option picked is marked and not kept.
DPDP: prompt_answers is in the retention schedule (3 years after the last change, the owner can choose 90 days to 5
years), erased with the account (app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py).
"""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import DB, PROMPT_ANSWERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.seek import points
from app.seek import points_rules as P
from app.trust import retention as R

me = APIRouter(prefix="/api/me/prompts", tags=["job seekers"])

TASK = re.compile(r"^prompt-(better|missing|fix)-([1-9]|1\d|20)$")
TOTAL = 60

R.register(R.DataType("prompt_answers", "Prompt practice (the prompt tasks you tried and solved, and how many tries)",
                      1095, 90, 1825, PROMPT_ANSWERS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip


@lru_cache(maxsize=1)
def _keys() -> dict[str, dict[str, Any]]:
    return json.loads(Path(__file__).with_name("prompt_keys.json").read_text(encoding="utf-8"))["tasks"]


def task_key(task: str) -> dict[str, Any] | None:
    """{answer, hint, why} for a task (None for an unknown id)."""
    return _keys().get(task) if TASK.match(task or "") else None


def answer_view(d: dict[str, Any] | None) -> dict[str, Any]:
    d = d or {}
    return {"solved": bool(d.get("solved")), "tries": d.get("tries", 0), "at": ms(d.get("updated_at"))}


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    answers = {d["task"]: answer_view(d) async for d in db[PROMPT_ANSWERS].find({"user_id": auth.user.id})}
    return {"answers": answers, "solved": sum(1 for a in answers.values() if a["solved"]), "total": TOTAL}


class AnswerIn(CamelModel):
    choice: int = Field(ge=0, le=3)


@me.post("/{task}")
async def answer(task: str, body: AnswerIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    key = task_key(task)
    if not key:
        raise ApiError(404, "not_found", "This task isn't here.")
    uid, t = auth.user.id, now()
    right = body.choice == key["answer"]
    _id = f"{uid}:{task}"
    before = await db[PROMPT_ANSWERS].find_one({"_id": _id}) or {}
    first = right and not before.get("solved")
    update: dict[str, Any] = {
        "$set": {"updated_at": t, "right": right},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "task": task, "kind": TASK.match(task).group(1), "created_at": t},
    }
    if first:
        update["$set"].update({"solved": True, "solved_at": t})
    await db[PROMPT_ANSWERS].update_one({"_id": _id}, update, upsert=True)
    got = await points.award(db, uid, "mcq", f"prompt:{task}", P.MCQ, t) if first else 0  # once ever, never raises
    solved = right or bool(before.get("solved"))
    out: dict[str, Any] = {"right": right, "first": bool(first), "points": got, "solved": solved,
                           "tries": int(before.get("tries", 0)) + 1}  # fmt: skip
    if right:
        out.update({"answer": key["answer"], "why": key["why"]})
    else:
        out["hint"] = key["hint"]
    return out
