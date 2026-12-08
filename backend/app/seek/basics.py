"""Nm7 Practice: Programming basics, the topic checkpoints, badges and certificate. The 471 problems are frontend data
(frontend/src/content/basics/) and are saved like any practice problem (app/seek/coding.py: 5 points for a first
solve, 0 when the solution was opened first). This module keeps each person's checkpoint per topic:

  GET  /api/me/basics                         my checkpoints {topic: {passed, best, tries}}, and the certificate
                                              {earned, at, topics, showOnJobProfile}
  POST /api/me/basics/checkpoints/{topic} {lang, answers: [5 option indices]}
                                              marks the answers against the server's copy of the answers
                                              (app/seek/mock/bank.json): 4 of 5 right passes. The first pass gives
                                              the topic badge and 10 practice points (app/seek/points.py)

Badges: a topic's badge is its checkpoint passed. All 25 badges give the "Programming basics" certificate, which is
worked out from the checkpoints (nothing else is stored) and appears on the Job Profile only when the person turns on
"Show my Programming basics certificate" (privacy.basicsCert, off by default; app/work/router.py).

Like the rest of practice this is never a verified score. DPDP: basics_checkpoints is in the retention schedule (3
years after the last try, the owner can choose 90 days to 5 years), erased with the account (app/me/erase.py) and in
"Download my data" (app/hire/vetting/trust.py). Owner only: every read and write is the signed-in person's own.
"""

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import BASICS_CHECKPOINTS, DB, JOB_PROFILES
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.seek import points
from app.trust import retention as R

me = APIRouter(prefix="/api/me/basics", tags=["job seekers"])

QUESTIONS = 5
PASS_MARK = 4  # right answers of 5 that pass (frontend/src/lib/basics.js PASS_MARK)

R.register(R.DataType("basics_checkpoints",
                      "Programming basics checkpoints (best score, tries and when you passed each topic: your badges)",
                      1095, 90, 1825, BASICS_CHECKPOINTS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last try, or with the account"))  # fmt: skip


def _bank() -> dict[str, Any]:
    from app.seek.mock.engine import bank

    return bank()


def topics() -> list[str]:
    return list(_bank()["basicsTopics"])


def answer_key(topic: str, lang: str) -> list[int] | None:
    """The right option per question of a topic's checkpoint in a language (None when there is none)."""
    return (_bank()["basicsCheckpoints"].get(topic) or {}).get(lang)


# ---------- the rules (no database) ----------


def mark(answers: list[int], key: list[int]) -> dict[str, Any]:
    """{results: [bool], right, total, passed}: 4 of 5 right passes."""
    results = [k < len(answers) and answers[k] == a for k, a in enumerate(key)]
    right = sum(results)
    return {"results": results, "right": right, "total": len(key), "passed": bool(key) and right >= PASS_MARK}


def certificate(docs: list[dict[str, Any]], all_topics: list[str]) -> dict[str, Any]:
    """{earned, at, topics}: every topic's checkpoint passed; `at` is when the last one was passed."""
    passed = {d["topic"]: d.get("passed_at") for d in docs if d.get("passed")}
    earned = bool(all_topics) and all(t in passed for t in all_topics)
    times = [v for v in passed.values() if isinstance(v, datetime)]
    return {"earned": earned, "at": ms(max(times)) if earned and times else None, "topics": len(all_topics)}


def view(doc: dict[str, Any]) -> dict[str, Any]:
    return {"passed": bool(doc.get("passed")), "best": int(doc.get("best") or 0), "tries": int(doc.get("tries") or 0)}


# ---------- reading ----------


async def _docs(db, uid: str) -> list[dict[str, Any]]:
    return [d async for d in db[BASICS_CHECKPOINTS].find({"user_id": uid})]


async def shows_certificate(db, uid: str) -> bool:
    doc = await db[JOB_PROFILES].find_one({"_id": uid}, {"privacy": 1})
    return bool(((doc or {}).get("privacy") or {}).get("basics_cert"))


async def certificate_of(db, uid: str) -> dict[str, Any]:
    """The certificate for the Job Profile (the caller checks the switch): {earned, at, topics}."""
    return certificate(await _docs(db, uid), topics())


async def all_badges(db, uid: str, before: datetime | None = None) -> bool:
    """Every topic's checkpoint passed (Daily practice: such a person is no longer "new to coding"); with `before`,
    only checkpoints passed before that time count."""
    docs = await _docs(db, uid)
    if before is not None:
        docs = [d for d in docs if isinstance(d.get("passed_at"), datetime) and d["passed_at"] < before]
    return certificate(docs, topics())["earned"]


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    docs = await _docs(db, uid)
    cert = certificate(docs, topics())
    return {
        "checkpoints": {d["topic"]: view(d) for d in docs},
        "certificate": {**cert, "showOnJobProfile": await shows_certificate(db, uid)},
    }


class CheckpointIn(CamelModel):
    lang: Literal["python", "c", "cpp", "java", "javascript"] = "python"
    answers: list[int] = Field(min_length=QUESTIONS, max_length=QUESTIONS)


@me.post("/checkpoints/{topic}")
async def check(topic: str, body: CheckpointIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    if topic not in topics():
        raise ApiError(404, "not_found", "This topic isn't here.")
    key = answer_key(topic, body.lang)
    if not key:
        raise ApiError(404, "not_found", "This checkpoint isn't ready in that language yet.")
    uid = auth.user.id
    t = now()
    m = mark(body.answers, key)
    _id = f"{uid}:{topic}"
    before = await db[BASICS_CHECKPOINTS].find_one({"_id": _id}) or {}
    update: dict[str, Any] = {
        "$set": {"updated_at": t, "lang": body.lang, "last_right": m["right"]},
        "$max": {"best": m["right"]},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "topic": topic, "created_at": t},
    }
    first = False
    if m["passed"]:
        update["$set"]["passed"] = True
        update["$min"] = {"passed_at": t}
        first = not before.get("passed")
    await db[BASICS_CHECKPOINTS].update_one({"_id": _id}, update, upsert=True)
    got = await points.on_checkpoint(db, uid, topic, t) if m["passed"] else 0  # once per topic, never raises
    cert = certificate(await _docs(db, uid), topics())
    return {**m, "firstPass": first, "points": got, "certificate": bool(first and cert["earned"])}
