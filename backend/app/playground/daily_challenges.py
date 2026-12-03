"""Code playground STEP C: the daily coding challenge, by role.

  GET  /api/public/playground/challenges/today?role=<slug>&lang=   today's problem for a role (no hidden tests) and
                                                                   the tech roles to pick from
  GET  /api/me/playground/challenges                                my streak and the last 14 days
  POST /api/me/playground/challenges/check {role, language, source}  today's problem on the sandbox (hidden tests)

Roles are the skill-check roles (app/hire/vetting/roles.py) whose practical task is coding ("tech"). Each day (India
date) every role gets one problem from problems.py: one that fits the role first, the same for everyone that day,
picked from the date and the role (so it changes daily and nobody can choose an easy one). Solving = every hidden
test passed (score 100) on that day's challenge; the streak counts the days in a row up to today (or yesterday, until
today is solved). Scores are kept with the other playground scores (checks.py: no code, 1 year).
"""

import hashlib
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CurrentAuth
from app.core.db import DB, PLAYGROUND_RESULTS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.hire.vetting.roles import ROLES
from app.playground import checks as K
from app.playground import problems as PB

me = APIRouter(prefix="/api/me/playground/challenges", tags=["playground"])
public = APIRouter(prefix="/api/public/playground/challenges", tags=["playground"])

TECH = [r for r in ROLES if r["group"] == "tech" and r["task"] == "tech"]
BY_SLUG = {r["slug"]: r for r in TECH}
DEFAULT = "python"
HISTORY = 14


def today() -> date:
    return now().astimezone(IST).date()


def pick(day: date, slug: str) -> dict[str, Any]:
    """The day's problem for a role: mostly from the role's own problems, sometimes one for any role."""
    pool = PB.for_role(slug)
    n = int(hashlib.sha256(f"{day.isoformat()}:{slug}".encode()).hexdigest()[:8], 16)
    return pool[n % len(pool)]


def _role(slug: str | None) -> str:
    return slug if slug in BY_SLUG else DEFAULT


def key_of(day: date) -> str:
    return f"challenge:{day.isoformat()}"


async def streak_of(db, uid: str, day: date | None = None) -> dict[str, Any]:
    day = day or today()
    keys = [key_of(day - timedelta(days=i)) for i in range(HISTORY + 400)]
    rows = (
        await db[PLAYGROUND_RESULTS].find({"user_id": uid, "key": {"$in": keys}, "best": 100}, {"key": 1}).to_list(None)
    )
    solved = {r["key"] for r in rows}
    n = 0
    start = 0 if key_of(day) in solved else 1  # today not solved yet: the streak still stands from yesterday
    while key_of(day - timedelta(days=start + n)) in solved:
        n += 1
    days = [{"date": (day - timedelta(days=i)).isoformat(), "solved": key_of(day - timedelta(days=i)) in solved}
            for i in range(HISTORY)]  # fmt: skip
    return {"streak": n, "solvedToday": key_of(day) in solved, "days": days}


@public.get("/today")
async def today_challenge(role: str | None = None, lang: str = "en") -> dict[str, Any]:
    slug = _role(role)
    day = today()
    return {
        "date": day.isoformat(),
        "role": slug,
        "roles": [{"slug": r["slug"], "role": r["role"]} for r in TECH],
        "problem": PB.public(pick(day, slug), lang),
    }


@me.get("")
async def my_streak(auth: CurrentAuth, db: DB) -> dict[str, Any]:
    return await streak_of(db, auth.user.id)


class ChallengeIn(CamelModel):
    role: str = Field(max_length=40)
    language: str = Field(max_length=20)
    source: str = Field(max_length=K.SOURCE_MAX)


@me.post("/check")
async def check_today(body: ChallengeIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    if body.role not in BY_SLUG:
        raise ApiError(400, "role", "Pick a role from the list.")
    uid = auth.user.id
    day = today()
    prob = pick(day, body.role)
    res = await K.run_cases(db, uid, body.language, body.source, [*prob["samples"], *prob["hidden"]])
    out = K.score_of(prob["samples"], prob["hidden"], res)
    out["best"] = await K.record(db, uid, key_of(day), out["score"])
    await K.record(db, uid, f"problem:{prob['id']}", out["score"])
    out.update(await streak_of(db, uid, day))
    return out
