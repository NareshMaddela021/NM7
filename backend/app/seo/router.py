"""Admin → SEO: the AI visibility log (hand-written, monthly) and AI referral visits (first-party counters).

  GET  /api/admin/seo/questions                 the key questions
  PUT  /api/admin/seo/questions                 replace the list (audit: seo.questions)
  GET  /api/admin/seo/ai-log?month=YYYY-MM      the month's grid, share cited per engine, 6-month trend
  PUT  /api/admin/seo/ai-log/{month}            save changed cells (audit: seo.ai_log)
  DELETE /api/admin/seo/ai-log/{month}/{q}/{engine}/{try}   clear one cell (audit: seo.ai_log.clear)
  GET  /api/admin/seo/referrals?weeks=          AI referral visits per week, with landing pages
  PUT  /api/admin/seo/referrals {on}            the capture switch, default off (audit: seo.referrals)
  POST /api/public/ai-visit {ref, utm, path}    one visit from an AI assistant (counted only while the switch is on)

Every admin route needs the "seo" permission (owner) and two-step login. Nothing here talks to ChatGPT, Perplexity
or Google: the log is typed in by a person.
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.db import AI_VISIBILITY, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.seo import referrals as R
from app.seo import visibility as V

public = APIRouter(prefix="/api/public", tags=["seo"])
admin = APIRouter(prefix="/api/admin/seo", tags=["seo"])

VISIT_RULES = [(30, timedelta(hours=1))]


# ---------- questions ----------


class QuestionIn(CamelModel):
    id: str | None = Field(default=None, max_length=20)
    text: str = Field(max_length=300)


class QuestionsIn(CamelModel):
    questions: list[QuestionIn] = Field(max_length=V.MAX_QUESTIONS)


@admin.get("/questions")
async def get_questions(db: DB, _: AdminAuth("seo")) -> dict[str, Any]:
    return {"questions": (await V.get_doc(db))["questions"], "max": V.MAX_QUESTIONS}


@admin.put("/questions")
async def put_questions(body: QuestionsIn, request: Request, db: DB, auth: AdminAuth("seo")) -> dict[str, Any]:
    before = (await V.get_doc(db))["questions"]
    after = V.merge_questions(before, [q.model_dump() for q in body.questions])
    if not after:
        raise ApiError(400, "empty", "Keep at least one question.")
    if after != before:
        await V.save(db, {"questions": after})
        old, new = {q["id"]: q["text"] for q in before}, {q["id"]: q["text"] for q in after}
        await audit(
            db,
            auth.user.id,
            "seo.questions",
            target="seo",
            data={
                "added": [new[k] for k in new if k not in old],
                "removed": [old[k] for k in old if k not in new],
                "changed": [{"from": old[k], "to": new[k]} for k in new if k in old and old[k] != new[k]],
                "count": len(after),
            },
            ip=client_ip(request),
        )
    return {"questions": after, "max": V.MAX_QUESTIONS}


# ---------- the monthly log ----------


def _month(month: str) -> str:
    if not V.month_ok(month):
        raise ApiError(400, "month", "Pick a month (YYYY-MM), not in the future.")
    return month


@admin.get("/ai-log")
async def get_log(db: DB, _: AdminAuth("seo"), month: str | None = Query(None, max_length=7)) -> dict[str, Any]:
    return await V.month_view(db, _month(month or V.this_month()))


class CellIn(CamelModel):
    q: str = Field(max_length=20)
    engine: str = Field(max_length=20)
    try_: int = Field(alias="try", ge=1, le=V.TRIES)
    cited: bool | None = None
    who: str = Field(default="", max_length=200)
    note: str = Field(default="", max_length=500)


class CellsIn(CamelModel):
    cells: list[CellIn] = Field(max_length=V.MAX_QUESTIONS * len(V.ENGINES) * V.TRIES)


@admin.put("/ai-log/{month}")
async def put_log(month: str, body: CellsIn, request: Request, db: DB, auth: AdminAuth("seo")) -> dict[str, Any]:
    _month(month)
    qids = {q["id"] for q in (await V.get_doc(db))["questions"]}
    saved, cleared = [], []
    for c in body.cells:
        if c.engine not in V.ENGINES:
            raise ApiError(400, "engine", "Unknown engine.")
        if c.q not in qids:
            raise ApiError(400, "question", "That question isn't on the list any more. Reload the page.")
        _id = V.cell_id(month, c.q, c.engine, c.try_)
        who, note = " ".join(c.who.split()), c.note.strip()
        if c.cited is None and not who and not note:
            if (await db[AI_VISIBILITY].delete_one({"_id": _id})).deleted_count:
                cleared.append(_id)
            continue
        doc = {"month": month, "q": c.q, "engine": c.engine, "try": c.try_, "cited": c.cited, "who": who,
               "note": note, "by": auth.user.id, "at": now()}  # fmt: skip
        await db[AI_VISIBILITY].update_one({"_id": _id}, {"$set": doc}, upsert=True)
        saved.append({"cell": _id, "cited": c.cited, "who": who})
    if saved or cleared:
        await audit(
            db, auth.user.id, "seo.ai_log", target=month, data={"saved": saved, "cleared": cleared},
            ip=client_ip(request),
        )  # fmt: skip
    return await V.month_view(db, month)


@admin.delete("/ai-log/{month}/{q}/{engine}/{try_}")
async def clear_cell(
    month: str, q: str, engine: str, try_: int, request: Request, db: DB, auth: AdminAuth("seo")
) -> dict[str, Any]:
    _month(month)
    _id = V.cell_id(month, q, engine, try_)
    if (await db[AI_VISIBILITY].delete_one({"_id": _id})).deleted_count:
        await audit(db, auth.user.id, "seo.ai_log.clear", target=_id, ip=client_ip(request))
    return await V.month_view(db, month)


# ---------- AI referral visits ----------


@admin.get("/referrals")
async def get_referrals(db: DB, _: AdminAuth("seo"), weeks: int = Query(12, ge=1, le=56)) -> dict[str, Any]:
    return {
        "on": (await V.get_doc(db))["referrals_on"],
        "retentionDays": R.RETENTION_DAYS,
        "sources": [{"key": k, "label": v[0]} for k, v in R.SOURCES.items()],
        "weeks": await R.report(db, weeks),
    }


class SwitchIn(CamelModel):
    on: bool


@admin.put("/referrals")
async def put_referrals(body: SwitchIn, request: Request, db: DB, auth: AdminAuth("seo")) -> dict[str, Any]:
    before = (await V.get_doc(db))["referrals_on"]
    if body.on != before:
        await V.save(db, {"referrals_on": body.on})
        await audit(
            db, auth.user.id, "seo.referrals", target="seo", data={"from": before, "to": body.on},
            ip=client_ip(request),
        )  # fmt: skip
    return await get_referrals(db, auth, weeks=12)


class VisitIn(CamelModel):
    ref: str = Field(default="", max_length=255)  # the referrer's host only
    utm: str = Field(default="", max_length=60)  # utm_source
    path: str = Field(default="/", max_length=300)  # the landing page


@public.post("/ai-visit", status_code=204)
async def ai_visit(body: VisitIn, request: Request, db: DB) -> None:
    """Counts one visit from an AI assistant. Never errors (a counter must not bother anyone); unknown sources,
    the switch being off or too many visits from one address are silently not counted."""
    got = R.source_of(body.ref, body.utm)
    if not got or not (await V.get_doc(db))["referrals_on"]:
        return None
    key = f"ai-visit:{client_ip(request) or '-'}"
    try:
        await rate_limit.check(db, key, VISIT_RULES)
    except ApiError:
        return None
    await rate_limit.record(db, key)
    await R.count(db, got[0], got[1], R.clean_path(body.path))
    return None
