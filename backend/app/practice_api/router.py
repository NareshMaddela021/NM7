"""nm7 practice API, for the course "How the web works and APIs": the request tester's server side.

  POST /api/practice-api/send {method, url, headers: [{name, value}], body, task?}
        Answers one request against MY sandbox (sandbox.py; fake jobs, students and applications only, never a real
        nm7 collection) and saves the sandbox when the request changed it. With `task` (an API practice task id), the
        request is also checked against that task (judge.py, checks in tasks/<level>.json) and a pass is saved as solved
        (a lesson is done only once one of its 3 tasks is solved: app/lessons/router.py).
        -> {ok, error?, request, response, verdict?, solved?}. ok false (error "unknown_host") when the address is not
        the practice API (https://practice.nm7.si/api/..., the address the lessons show, is answered here: no such
        domain is needed).
  POST /api/practice-api/reset           my sandbox back to the starting fake data
  GET  /api/practice-api/progress        {solved: [task ids]}

Owner only: every sandbox is keyed by the signed-in user's id. Limits: 30 requests a minute and 1,000 a day per person
(app/core/rate_limit), a body of at most 4 KB (and the whole request at most 16 KB, app/core/body_limit.py), at most
50 items of a kind per sandbox.
DPDP: practice_api_sandbox (my sandbox: only the fake data I typed) is deleted 7 days after its last change (a TTL
index at 30 days backs that up) and api_practice (which tasks I solved, when, how many tries) 3 years after the last
change; both are erased with the account (app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py).
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core import rate_limit as rl
from app.core.db import API_PRACTICE, DB, PRACTICE_API_SANDBOX
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.practice_api import judge as J
from app.practice_api import sandbox as S
from app.practice_api import tasks as T
from app.trust import retention as R

me = APIRouter(prefix="/api/practice-api", tags=["job seekers"])

SANDBOX_DAYS = 7
SANDBOX_TTL_DAYS = 30  # the TTL index (app/core/db.py): the most the owner can set
RATE = [(30, timedelta(minutes=1)), (1000, timedelta(days=1))]

R.register(
    R.DataType(
        "practice_api_sandbox",
        "Courses: your practice API sandbox (the made-up jobs, students and applications you changed)",
        SANDBOX_DAYS,
        1,
        SANDBOX_TTL_DAYS,
        PRACTICE_API_SANDBOX,
        field="updated_at",
        note="Deleted by the daily job 7 days after the last change (TTL index at 30 days), or with the account",
    )
)
R.register(R.DataType("api_practice", "Courses: the API practice tasks you solved (when, and how many tries)",
                      1095, 90, 1825, API_PRACTICE, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip


class HeaderIn(CamelModel):
    name: str = Field("", max_length=60)
    value: str = Field("", max_length=300)


class SendIn(CamelModel):
    method: str = Field(max_length=10)
    url: str = Field(max_length=S.URL_LIMIT)
    headers: list[HeaderIn] = Field(default_factory=list, max_length=S.HEADER_LIMIT)
    body: str = Field("", max_length=S.BODY_LIMIT * 2)  # the sandbox answers 413 above BODY_LIMIT
    task: str | None = Field(None, max_length=40)


def _data(doc: dict[str, Any] | None) -> dict[str, Any]:
    if not doc or not all(k in doc for k in ("jobs", "students", "applications", "next")):
        return S.seed()
    return {k: doc[k] for k in ("jobs", "students", "applications", "next")}


async def _save(db, uid: str, state: dict[str, Any]) -> None:
    t = now()
    await db[PRACTICE_API_SANDBOX].update_one(
        {"_id": uid},
        {"$set": {**state, "updated_at": t}, "$setOnInsert": {"user_id": uid, "created_at": t}},
        upsert=True,
    )


async def run(db, uid: str, body: SendIn) -> dict[str, Any]:
    """The send endpoint's work without the rate limit (tests call this with the in-memory database)."""
    check = None
    if body.task:
        spec = T.task(body.task)
        if not spec:
            raise ApiError(404, "not_found", "This practice task isn't here.")
        check = spec["check"]
    state = _data(await db[PRACTICE_API_SANDBOX].find_one({"_id": uid}))
    headers = {h.name.strip(): h.value for h in body.headers if h.name.strip()}
    out = S.handle(state, body.method, body.url, headers, body.body)
    if out["changed"]:
        await _save(db, uid, out["state"])
    reply: dict[str, Any] = {k: out[k] for k in ("ok", "request", "response", "error") if k in out}
    if check is not None and body.task:
        if not out["ok"]:
            verdict = {"passed": False, "failed": "path"}
        else:
            after = out["state"]
            verdict = J.judge(check, out["request"], out["response"],
                              lambda m, p: S.handle(after, m, p)["response"])  # fmt: skip
        t = now()
        update: dict[str, Any] = {
            "$set": {"updated_at": t},
            "$inc": {"tries": 1},
            "$setOnInsert": {"user_id": uid, "task": body.task, "level": T.task(body.task)["level"], "created_at": t},
        }
        if verdict["passed"]:
            update["$set"].update({"solved": True})
            before = await db[API_PRACTICE].find_one({"_id": f"{uid}:{body.task}"}, {"solved_at": 1})
            if not (before or {}).get("solved_at"):
                update["$set"]["solved_at"] = t
        await db[API_PRACTICE].update_one({"_id": f"{uid}:{body.task}"}, update, upsert=True)
        reply["verdict"] = verdict
        reply["solved"] = verdict["passed"]
    return reply


@me.post("/send")
async def send(body: SendIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    key = f"practice-api:{uid}"
    await rl.check(db, key, RATE, "You sent a lot of requests. Wait a minute and try again.")
    await rl.record(db, key)
    return await run(db, uid, body)


@me.post("/reset")
async def reset(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await _save(db, auth.user.id, S.seed())
    return {"ok": True}


async def solved_ids(db, uid: str) -> list[str]:
    return [d["task"] async for d in db[API_PRACTICE].find({"user_id": uid, "solved": True}, {"task": 1})]


@me.get("/progress")
async def progress(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return {"solved": await solved_ids(db, auth.user.id)}
