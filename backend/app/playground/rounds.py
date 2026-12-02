# ruff: noqa: E501  (dense response lines)
"""Code playground STEP D: the person's timed coding rounds (app/playground/coding.py) and the mock interview.

Signed in (any round of mine: mock interview, company test, college practice, drive-day round):
  GET  /api/me/playground/rounds/problems         the problems a mock interview can use (titles, languages, minutes)
  POST /api/me/playground/rounds/mock {problem, minutes}   a mock interview: one problem, the timer starts now
  GET  /api/me/playground/rounds                  my rounds (newest first)
  GET  /api/me/playground/rounds/{id}             the round (never the hidden tests); one past its time is sent for me
  PUT  /api/me/playground/rounds/{id}/draft       {language, source}  saved as I type (refused after the time)
  POST /api/me/playground/rounds/{id}/run         {language, source}  the visible samples in the sandbox
  POST /api/me/playground/rounds/{id}/submit      {language, source, stats, replay?, blurs, blurMs, clientScore?}
  PUT  /api/me/playground/rounds/{id}/review      {wentWell, improve, rating}: my own notes on a finished mock
Admin ("jobs"; audited):
  GET  /api/admin/playground/rounds               the latest rounds with their integrity flags, for a person to look at
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter
from pydantic import Field, field_validator

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.core import rate_limit
from app.core.db import DB, PLAYGROUND_TESTS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.playground import coding as K
from app.trust.code import problems as PB

me = APIRouter(prefix="/api/me/playground/rounds", tags=["playground"])
admin = APIRouter(prefix="/api/admin/playground/rounds", tags=["playground"])

MOCK_RULES = [(10, timedelta(days=1))]


class CodeIn(CamelModel):
    language: str = Field(max_length=20)
    source: str = Field(max_length=PB.MAX_SOURCE)


class SubmitIn(CodeIn):
    stats: dict[str, int] = Field(default_factory=dict, max_length=10)
    replay: dict[str, Any] | None = None  # checked (size cap, format) in replay.clean
    blurs: int = Field(0, ge=0, le=10000)
    blur_ms: int = Field(0, ge=0, le=86_400_000)
    client_score: int | None = Field(None, ge=0, le=100)  # what the browser says it got: stored, never used

    @field_validator("stats")
    @classmethod
    def _bounded(cls, v: dict[str, int]) -> dict[str, int]:
        return {k: max(0, min(1_000_000, int(n))) for k, n in v.items() if k in ("typed", "pasted", "largestPaste")}


class MockIn(CamelModel):
    problem: str = Field(min_length=1, max_length=60)
    minutes: int = Field(30, ge=K.MIN_MINUTES, le=K.MAX_MINUTES)


class ReviewIn(CamelModel):
    went_well: str = Field("", max_length=1000)
    improve: str = Field("", max_length=1000)
    rating: int = Field(3, ge=1, le=5)


@me.get("/problems")
async def problems(db: DB, auth: CustomerAuth) -> dict[str, Any]:
    return {"problems": await K.problems(db), "minutes": [K.MIN_MINUTES, K.MAX_MINUTES]}


@me.post("/mock", status_code=201)
async def mock(body: MockIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    uid = auth.user.id
    st, _ = await K.sandbox(db, uid)
    await rate_limit.check(
        db, f"pg-mock:{uid}", MOCK_RULES, "You started many mock interviews today. Please try again tomorrow."
    )
    p = await K.problem(db, body.problem)
    d = await K.open_round(db, uid, "mock", K.snapshot(p), K.minutes_ok(body.minutes))
    await rate_limit.record(db, f"pg-mock:{uid}")
    return await K.view(db, d, st)


@me.get("")
async def my_rounds(db: DB, auth: CustomerAuth) -> dict[str, Any]:
    out = []
    async for d in db[PLAYGROUND_TESTS].find({"user_id": auth.user.id}).sort("created_at", -1).limit(100):
        out.append(
            {
                **K.result_row(d),
                "kind": d["kind"],
                "title": d["problem"]["title"],
                "label": d.get("label") or "",
                "endsAt": ms(d["ends_at"]),
            }
        )
    return {"rounds": out}


@me.get("/{sid}")
async def one(sid: str, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    return await K.status(db, auth.user.id, sid)


@me.put("/{sid}/draft")
async def draft(sid: str, body: CodeIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    return await K.save_draft(db, auth.user.id, sid, body.language, body.source)


@me.post("/{sid}/run")
async def run(sid: str, body: CodeIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    return await K.run_samples(db, auth.user.id, sid, body.language, body.source)


@me.post("/{sid}/submit")
async def submit(sid: str, body: SubmitIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    return await K.submit(
        db,
        auth.user.id,
        sid,
        body.language,
        body.source,
        body.stats,
        body.replay,
        body.blurs,
        body.blur_ms,
        body.client_score,
    )


@me.put("/{sid}/review")
async def review(sid: str, body: ReviewIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    d = await K.mine(db, auth.user.id, sid)
    if d["kind"] != "mock" or (d.get("submission") or {}).get("status") != "done":
        raise ApiError(409, "not_done", "You can add your notes once the mock interview is checked.")
    sr = {"wentWell": body.went_well.strip(), "improve": body.improve.strip(), "rating": body.rating, "at": ms(now())}
    await db[PLAYGROUND_TESTS].update_one({"_id": d["_id"]}, {"$set": {"self_review": sr}})
    return await K.view(db, {**d, "self_review": sr})


@admin.get("")
async def admin_rounds(db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    out = []
    async for d in (
        db[PLAYGROUND_TESTS].find({"submission": {"$exists": True}}).sort("submission.queued_at", -1).limit(200)
    ):
        sub = d["submission"]
        out.append({**K.result_row(d), "kind": d["kind"], "ref": d.get("ref"), "userId": d["user_id"], "title": d["problem"]["title"],
                    "flags": sub.get("flags") or [], "clientScore": sub.get("client_score"), "counters": sub.get("counters") or {},
                    "tries": int(sub.get("tries") or 0)})  # fmt: skip
    await audit(db, auth.user.id, "playground.rounds_viewed", data={"n": len(out)})
    return {"rounds": out}
