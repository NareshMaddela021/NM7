"""Nm7 Practice: placement aptitude. The questions, answers and solutions are frontend data
(frontend/src/content/aptitude/) and the browser marks each answer, so the server only keeps, per person, the last
answer to each question (right or not, solved once right, tries) and the timed tests they finished.

  GET  /api/me/aptitude                    solved and tried per topic, my last 20 tests (newest first)
  GET  /api/me/aptitude/topics/{topic}     my answers in one topic, by question id
  PUT  /api/me/aptitude/answers/{qid} {choice, right, seconds?, hints?}
                                           one practice answer: the last try, solved once right, tries + 1,
                                           the last 10 tries kept
  POST /api/me/aptitude/tests {kind, topic?, limitSeconds, usedSeconds, items: [{qid, choice, right, seconds, flagged}]}
                                           a finished test (mixed or one topic); the last 200 are kept; an item's
                                           optional seen=false marks a question never shown ("not reached")
  GET  /api/me/aptitude/tests              my last 50 tests (summaries)
  GET  /api/me/aptitude/tests/{id}         one test with every item

A practice answer marked right earns 2 practice points the first time (app/seek/points.py); the timed tests earn none.
A right answer's reply also carries `share` (app/social/practice.py): the once-a-day "Today's set done" panel or
first-practice note, and firstSolve (the first right answer to that question; never true on a repeat).
Like coding practice, a right answer is the browser's word: practice never counts as a verified score (only official
skill checks do). DPDP: both collections are in the retention schedule (3 years after the last change, owner can set
90 days to 5 years), are deleted with the account (app/me/erase.py) and are in "Download my data".
"""

import re
from datetime import timedelta
from typing import Any, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter
from pydantic import Field, model_validator

from app.auth.deps import CustomerAuth
from app.core import rate_limit
from app.core.db import APTITUDE_ANSWERS, APTITUDE_TESTS, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.seek import daily, points
from app.social import practice as social_practice
from app.trust import retention as R

me = APIRouter(prefix="/api/me/aptitude", tags=["job seekers"])

# the 26 topics of frontend/src/content/aptitude/topics.json (pseudocode has 300 questions: ids up to e120 / m120 / h60)
TOPICS = (
    "percentages",
    "profit-loss",
    "ratio-proportion",
    "averages-ages",
    "time-work",
    "time-speed-distance",
    "interest",
    "pnc-probability",
    "series",
    "coding-decoding",
    "blood-relations",
    "directions",
    "seating",
    "syllogisms",
    "puzzles",
    "reading-comprehension",
    "sentence-correction",
    "vocabulary",
    "di-tables",
    "di-charts",
    "pseudocode",
    "ms-office",
    "networking-security",
    "cloud",
    "cs-fundamentals",
    "ai-literacy",
)
# Aptitude, visually's course-only sets (frontend content/aptitude/extra/topics.json): same question format, answers
# saved here like any other, but left out of the per-topic summary (Practice home counts the 26 topics' 2,700 only).
COURSE_TOPICS = ("number-basics", "number-system", "test-strategy")  # test-strategy: A3 (chapter 10)
QID = re.compile(r"^apt-([a-z0-9-]+)-[emh]([1-9]\d{0,2})$")
KEEP_TRIES = 10
KEEP_TESTS = 200
RECENT = 20
HISTORY = 50
MAX_ITEMS = 50
TESTS_PER_HOUR = [(60, timedelta(hours=1))]  # far more than a person can take; only stops runaway scripts

R.register(R.DataType("aptitude_answers",
                      "Placement aptitude practice (your answers per question and the questions you solved)",
                      1095, 90, 1825, APTITUDE_ANSWERS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip
R.register(R.DataType("aptitude_tests", "Placement aptitude tests (your timed test results, question by question)",
                      1095, 90, 1825, APTITUDE_TESTS, field="created_at",
                      note="Last 200 kept; deleted 3 years after the test, or with the account"))  # fmt: skip


def qid_topic(qid: str) -> str | None:
    m = QID.match(qid or "")
    return m.group(1) if m and (m.group(1) in TOPICS or m.group(1) in COURSE_TOPICS) else None


def topic_of(qid: str) -> str:
    topic = qid_topic(qid)
    if not topic:
        raise ApiError(404, "not_found", "This question isn't here.")
    return topic


def _topic(topic: str) -> str:
    if topic not in TOPICS and topic not in COURSE_TOPICS:
        raise ApiError(404, "not_found", "This topic isn't here.")
    return topic


def answer_view(d: dict | None) -> dict[str, Any]:
    d = d or {}
    return {
        "choice": d.get("choice"),
        "right": bool(d.get("right")),
        "solved": bool(d.get("solved")),
        "tries": d.get("tries", 0),
        "seconds": d.get("seconds", 0),
        "hints": d.get("hints", 0),
        "at": ms(d.get("updated_at")),
    }


def test_summary(t: dict) -> dict[str, Any]:
    return {
        "id": str(t["_id"]),
        "kind": t["kind"],
        "topic": t.get("topic"),
        "total": t["total"],
        "right": t["right"],
        "wrong": t["wrong"],
        "skipped": t["skipped"],
        "usedSeconds": t.get("used_seconds", 0),
        "limitSeconds": t.get("limit_seconds", 0),
        "at": ms(t.get("created_at")),
    }


def test_view(t: dict) -> dict[str, Any]:
    return {
        **test_summary(t),
        "items": [
            {
                "qid": x["qid"],
                "choice": x.get("choice"),
                "right": bool(x.get("right")),
                "seconds": x.get("seconds", 0),
                "flagged": bool(x.get("flagged")),
                **({"seen": x["seen"]} if isinstance(x.get("seen"), bool) else {}),
            }
            for x in t.get("items") or []
        ],
    }


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    rows = db[APTITUDE_ANSWERS].aggregate(
        [
            {"$match": {"user_id": uid, "topic": {"$in": list(TOPICS)}}},
            {"$group": {"_id": "$topic", "tried": {"$sum": 1}, "solved": {"$sum": {"$cond": ["$solved", 1, 0]}}}},
        ]
    )
    topics = {r["_id"]: {"solved": r["solved"], "tried": r["tried"]} async for r in await rows}
    tests = [
        test_summary(t)
        async for t in db[APTITUDE_TESTS].find({"user_id": uid}, {"items": 0}).sort("created_at", -1).limit(RECENT)
    ]
    return {"topics": topics, "tests": tests}


@me.get("/topics/{topic}")
async def topic_answers(topic: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    topic = _topic(topic)
    answers = {
        d["qid"]: answer_view(d) async for d in db[APTITUDE_ANSWERS].find({"user_id": auth.user.id, "topic": topic})
    }
    return {"topic": topic, "answers": answers}


class AnswerIn(CamelModel):
    choice: int = Field(ge=0, le=3)
    right: bool
    seconds: int = Field(0, ge=0, le=86400)
    hints: int = Field(0, ge=0, le=3)


@me.put("/answers/{qid}")
async def answer(qid: str, body: AnswerIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    topic = topic_of(qid)
    uid = auth.user.id
    t = now()
    try_ = {"choice": body.choice, "right": body.right, "seconds": body.seconds, "hints": body.hints, "at": t}
    patch: dict[str, Any] = {
        "choice": body.choice,
        "right": body.right,
        "seconds": body.seconds,
        "hints": body.hints,
        "updated_at": t,
    }
    if body.right:
        patch["solved"] = True
    doc = await db[APTITUDE_ANSWERS].find_one_and_update(
        {"_id": f"{uid}:{qid}"},
        {
            "$set": patch,
            "$inc": {"tries": 1},
            "$push": {"log": {"$each": [try_], "$slice": -KEEP_TRIES}},
            "$setOnInsert": {"user_id": uid, "qid": qid, "topic": topic, "started_at": t},
        },
        upsert=True,
        return_document=True,
    )
    if not body.right:
        return answer_view(doc)
    first = False
    if not doc.get("solved_at"):  # the first right answer: only one request can set solved_at
        r = await db[APTITUDE_ANSWERS].update_one({"_id": doc["_id"], "solved_at": None}, {"$set": {"solved_at": t}})
        first = bool(r.modified_count)
    in_set = await daily.mark_solved(db, uid, qid, t)  # counts for today's daily set when it is one of its items
    got = await points.on_answer(db, uid, qid, t)  # practice points: 2, once per question (never raises)
    # share after practice: the "Today's set done" panel, the first-practice note, the first-solve Share button
    share = await social_practice.after_practice(db, uid, in_set=in_set, got=got, first_solve=first, at=t)
    return {**answer_view(doc), "share": share}


class ItemIn(CamelModel):
    qid: str = Field(max_length=60)
    choice: int | None = Field(None, ge=0, le=3)
    right: bool = False
    seconds: int = Field(0, ge=0, le=86400)
    flagged: bool = False
    seen: bool | None = None  # False: never shown before the test ended ("not reached"); None: not known (older apps)


class TestIn(CamelModel):
    kind: Literal["mixed", "topic"]
    topic: str | None = Field(None, max_length=40)
    limit_seconds: int = Field(ge=60, le=4 * 3600)
    used_seconds: int = Field(ge=0, le=4 * 3600)
    items: list[ItemIn] = Field(min_length=1, max_length=MAX_ITEMS)

    @model_validator(mode="after")
    def _check(self) -> "TestIn":
        if self.kind == "topic" and self.topic not in TOPICS:
            raise ValueError("a topic test needs its topic")
        if self.kind == "mixed":
            self.topic = None
        for x in self.items:
            if not qid_topic(x.qid):
                raise ValueError(f"{x.qid} is not an aptitude question")
            if x.choice is None:
                x.right = False
        if len({x.qid for x in self.items}) != len(self.items):
            raise ValueError("a question is in the test twice")
        if self.kind == "topic" and any(qid_topic(x.qid) != self.topic for x in self.items):
            raise ValueError("every question of a topic test is from that topic")
        return self


@me.post("/tests")
async def save_test(body: TestIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    key = f"aptitude-test:{uid}"
    await rate_limit.check(db, key, TESTS_PER_HOUR)
    await rate_limit.record(db, key)
    items = [x.model_dump() for x in body.items]
    right = sum(1 for x in items if x["right"])
    skipped = sum(1 for x in items if x["choice"] is None)
    doc = {
        "_id": ObjectId(),
        "user_id": uid,
        "kind": body.kind,
        "topic": body.topic,
        "limit_seconds": body.limit_seconds,
        "used_seconds": min(body.used_seconds, body.limit_seconds),
        "total": len(items),
        "right": right,
        "wrong": len(items) - right - skipped,
        "skipped": skipped,
        "items": items,
        "created_at": now(),
    }
    await db[APTITUDE_TESTS].insert_one(doc)
    old = [
        t["_id"]
        async for t in db[APTITUDE_TESTS].find({"user_id": uid}, {"_id": 1}).sort("created_at", -1).skip(KEEP_TESTS)
    ]
    if old:
        await db[APTITUDE_TESTS].delete_many({"_id": {"$in": old}})
    return test_view(doc)


@me.get("/tests")
async def tests(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    cur = db[APTITUDE_TESTS].find({"user_id": auth.user.id}, {"items": 0}).sort("created_at", -1).limit(HISTORY)
    return {"tests": [test_summary(t) async for t in cur]}


@me.get("/tests/{tid}")
async def one_test(tid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    try:
        oid = ObjectId(tid)
    except (InvalidId, TypeError):
        raise ApiError(404, "not_found", "This test isn't here.") from None
    t = await db[APTITUDE_TESTS].find_one({"_id": oid, "user_id": auth.user.id})
    if not t:
        raise ApiError(404, "not_found", "This test isn't here.")
    return test_view(t)
