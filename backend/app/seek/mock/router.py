"""Nm7 Practice: mock company tests. A full timed test in sections (aptitude, verbal, coding and SQL), run and marked
by the server (the rules are in engine.py, the tests in catalog.json: the General campus test and six company
pattern-style tests, none affiliated with the company).

  GET  /api/me/mock                               the tests, my attempts (newest first) and my running attempt
  POST /api/me/mock/attempts {testId, avoidLast?} start a test (also a company prep pack's mock: "pack:<id>" or one
                                                  section "pack:<id>~<section>", app/prep; avoidLast leaves out the
                                                  questions of my last finished attempt of it)
                                                  start a test (the first section starts now); while one of mine is
                                                  running, the same test resumes it and another test is refused (409)
  GET  /api/me/mock/attempts/{id}                 running: the current section (questions without answers, my saved
                                                  answers, the time left by the server's clock); finished: the report
  PUT  /api/me/mock/attempts/{id}/answers {section, qid, choice?, flagged?, visited?, seconds?}
                                                  autosave one question (refused after the deadline plus the grace)
  PUT  /api/me/mock/attempts/{id}/code {section, pid, lang?, code?, result?}
                                                  autosave one coding or SQL problem; result = the last Submit's tests
                                                  (SQL: one case per dataset); an SQL problem takes lang sqlite only
  POST /api/me/mock/attempts/{id}/sections/{n}/submit
                                                  end section n now (the next one starts); the last one ends the test;
                                                  in a shared-timer block, the whole block ends
  POST /api/me/mock/attempts/{id}/submit          submit the whole test now: the current section (or block) and every
                                                  later one close (later ones unanswered, 0 time); repeating it sends
                                                  the same report
  POST /api/me/mock/attempts/{id}/sections/{n}/open
                                                  move to section n of the current shared-timer block (the timer runs
                                                  on); any other section is refused (409)
  POST /api/me/mock/attempts/{id}/honesty {kind: tab | fullscreen}
                                                  count a tab switch or a full-screen exit (a warning only)
  PUT  /api/me/mock/attempts/{id}/essay {section, text}
                                                  autosave the essay of an essay section (Infosys- and Wipro-style)

Essay sections: once the test is over, opening (or submitting) the report runs the AI check of the essay
(app/seek/essay/service.py) when one of today's 3 checks is left: the score is the AI's overall score out of 10 scaled
to the section's marks. Over the limit, or with the AI unavailable, the essay is scored by the basic checks and its AI
feedback is queued: it is added the next time the report is opened on a day with a check left (the score stays). Only
one request checks an essay at a time (the essay is taken atomically, and the attempt's rev goes up so no other write
can undo it).

Practice points (app/seek/points.py): the request that finishes an attempt (a submit, or the time running out) awards
its score %, once per test per IST day, halved with 3 or more tab-switch warnings.

Every request first closes the sections whose time is over. Coding answers are checked in the browser by the coding
practice judge with the problem's hidden tests (the same as coding practice), and SQL answers by the SQL practice judge
(SQLite) on the problem's sample and hidden datasets; the result is sent here, where the problem must belong to the
attempt and the result is clipped. Like every practice score, a mock test never counts as a verified score.

DPDP: attempts (answers, code, test results, time per section and the honesty counts) are in the retention schedule
(3 years after the test, owner can set 90 days to 5 years, like the aptitude tests), the last 100 per person are
kept, and they are deleted with the account (app/me/erase.py) and are in "Download my data". The company tests add
only fields inside the same mock_attempts documents (a section's block, an SQL problem's query and per-dataset results),
so the same retention, export and erase cover them.
"""

import random
import secrets
from datetime import timedelta
from typing import Any, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core import rate_limit
from app.core.db import DB, MOCK_ATTEMPTS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.prep import rules as PR
from app.prep import service as prep
from app.seek import points
from app.seek.essay import content as essay_content
from app.seek.essay import service as essay_service
from app.seek.mock import engine as E
from app.trust import retention as R

me = APIRouter(prefix="/api/me/mock", tags=["job seekers"])

KEEP_ATTEMPTS = 100
HISTORY = 30
STARTS_PER_HOUR = [(10, timedelta(hours=1))]  # a test takes about two hours; this only stops runaway scripts
MAX_CODE = 64 * 1024
LANGS = ("python", "javascript", "java", "cpp", E.SQL_LANG)  # sqlite: SQL questions only (the engine checks)
TRIES = 4  # optimistic writes: retry when another request changed the attempt in between
ESSAY_STALE = timedelta(minutes=10)  # an essay check that never finished (a restart) can be taken again after this

R.register(R.DataType("mock_tests",
                      "Mock company tests (your answers, code and test results, scores, time per section, and the "
                      "tab-switch and full-screen counts)",
                      1095, 90, 1825, MOCK_ATTEMPTS, field="created_at",
                      note="Last 100 kept; deleted 3 years after the test, or with the account"))  # fmt: skip


def _err(e: E.MockError) -> ApiError:
    return ApiError(e.status, e.code, e.message)


def _oid(aid: str) -> ObjectId:
    try:
        return ObjectId(aid)
    except (InvalidId, TypeError):
        raise ApiError(404, "not_found", "This test attempt isn't here.") from None


async def _load(db: Any, uid: str, aid: str) -> dict[str, Any]:
    a = await db[MOCK_ATTEMPTS].find_one({"_id": _oid(aid), "user_id": uid})
    if not a:
        raise ApiError(404, "not_found", "This test attempt isn't here.")
    return a


async def _write(db: Any, a: dict[str, Any], rev: int) -> bool:
    fields = {k: a[k] for k in ("status", "current", "sections", "summary", "finished_at", "updated_at")}
    r = await db[MOCK_ATTEMPTS].update_one({"_id": a["_id"], "rev": rev}, {"$set": {**fields, "rev": rev + 1}})
    if r.matched_count:
        a["rev"] = rev + 1
    return bool(r.matched_count)


async def _mutate(db: Any, uid: str, aid: str, fn=None) -> tuple[dict[str, Any], Any]:
    """Loads the attempt, closes the sections whose time is over, applies fn(a, at) and saves it if anything changed
    (only if nobody changed it in between; else tries again). A refused fn still saves the closed sections."""
    for _ in range(TRIES):
        a = await _load(db, uid, aid)
        rev = a.get("rev", 0)
        was = a["status"]
        before = E.snapshot(a)
        at = now()
        E.advance(a, at)
        out, err = None, None
        if fn:
            try:
                out = fn(a, at)
            except E.MockError as e:
                err = e
                a.update(before)  # keep only what advance did
                E.advance(a, at)
        if E.snapshot(a) != before and not await _write(db, a, rev):
            continue
        if was == "running" and a["status"] == "finished":
            await points.on_mock(db, uid, a)  # practice points: score %, once per test per IST day (never raises)
        if err:
            raise _err(err)
        return a, out
    raise ApiError(409, "busy", "Your test changed in another tab. Please try again.")


def _view(a: dict[str, Any]) -> dict[str, Any]:
    return E.running_view(a, now()) if a["status"] == "running" else E.report_view(a)


def essays_due(a: dict[str, Any], at) -> list[int]:
    """The essay sections of a finished attempt that need a check now: not checked yet, queued (AI feedback waiting),
    or a check that never finished."""
    if a["status"] != "finished":
        return []
    out = []
    for i, sec in enumerate(a["sections"]):
        es = sec.get("essay") if sec["kind"] == E.ESSAY else None
        if not es:
            continue
        started = es.get("checking_at")
        stale = es.get("state") == "checking" and (started is None or started < at - ESSAY_STALE)
        if es.get("state") in ("pending", "queued") or stale:
            out.append(i)
    return out


async def essay_followup(db: Any, uid: str, kiosk_id: str | None, a: dict[str, Any]) -> dict[str, Any]:
    """Checks the essay sections that are due (essays_due) and stores the result (E.set_essay_check); returns the
    attempt as it is now. A queued essay only uses a check when one is left today (peek)."""
    for i in essays_due(a, now()):
        es = a["sections"][i]["essay"]
        was = es.get("state")
        at = now()
        path = f"sections.{i}.essay"
        claimed = await db[MOCK_ATTEMPTS].update_one(
            {"_id": a["_id"], "user_id": uid, "$or": [
                {f"{path}.state": {"$in": ["pending", "queued"]}},
                {f"{path}.state": "checking", f"{path}.checking_at": {"$lt": at - ESSAY_STALE}}]},
            {"$set": {f"{path}.state": "checking", f"{path}.checking_at": at}, "$inc": {"rev": 1}},
        )  # fmt: skip
        if not claimed.modified_count:
            continue  # another request is checking it
        topic = essay_content.topic_by_id(es["topic"]) or {"id": es["topic"], "title": "Essay", "prompt": ""}
        try:
            r = await essay_service.check(db, uid, kiosk_id, topic, es.get("text", ""), peek=was == "queued")
        except BaseException:
            await db[MOCK_ATTEMPTS].update_one(
                {"_id": a["_id"], f"{path}.state": "checking"}, {"$set": {f"{path}.state": was}, "$inc": {"rev": 1}}
            )
            raise
        if was == "queued" and r["outcome"] != "ai":
            # still waiting: put it back as it was (the score is already the basic one)
            await db[MOCK_ATTEMPTS].update_one(
                {"_id": a["_id"], f"{path}.state": "checking"},
                {"$set": {f"{path}.state": "queued", f"{path}.note": r["note"], f"{path}.checking_at": None},
                 "$inc": {"rev": 1}},
            )  # fmt: skip
            continue
        for _ in range(TRIES):
            cur = await _load(db, uid, str(a["_id"]))
            rev = cur.get("rev", 0)
            E.set_essay_check(cur, i, r["outcome"], r.get("feedback"), r["note"], now())
            done = await db[MOCK_ATTEMPTS].update_one(
                {"_id": cur["_id"], "rev": rev},
                {"$set": {path: cur["sections"][i]["essay"], "summary": cur["summary"], "updated_at": cur["updated_at"],
                          "rev": rev + 1}},
            )  # fmt: skip
            if done.matched_count:
                break
    return await _load(db, uid, str(a["_id"]))


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    running = await db[MOCK_ATTEMPTS].find_one({"user_id": uid, "status": "running"})
    if running:
        running, _ = await _mutate(db, uid, str(running["_id"]))
    cur = db[MOCK_ATTEMPTS].find({"user_id": uid}, {"sections": 0}).sort("created_at", -1).limit(HISTORY)
    attempts = [E.history_view(a) async for a in cur]
    return {
        "tests": [E.test_view(t) for t in E.catalog().values()],
        "attempts": attempts,
        "running": E.history_view(running) if running and running["status"] == "running" else None,
    }


class StartIn(CamelModel):
    test_id: str = Field(max_length=100)
    avoid_last: bool = False  # leave out the questions of my last finished attempt of this test (a pack's mock 2)


async def _test(db: Any, test_id: str) -> dict[str, Any]:
    """The catalog test, or a company prep pack's mock ("pack:<id>", "pack:<id>~<section>", app/prep)."""
    if test_id.startswith(PR.MOCK_PREFIX):
        t = await prep.mock_test(db, test_id)
        if not t:
            raise ApiError(404, "not_found", "This test isn't here.")
        return t
    try:
        return E.test_of(test_id)
    except E.MockError as e:
        raise _err(e) from None


async def _last_ids(db: Any, uid: str, test_id: str) -> frozenset[str]:
    """The question and problem ids of my last finished attempt of a test."""
    last = await db[MOCK_ATTEMPTS].find_one({"user_id": uid, "test_id": test_id, "status": "finished"},
                                            sort=[("created_at", -1)])  # fmt: skip
    if not last:
        return frozenset()
    ids = {x["qid"] for sec in last.get("sections") or [] for x in sec.get("items") or []}
    ids |= {x["pid"] for sec in last.get("sections") or [] for x in sec.get("problems") or []}
    return frozenset(ids)


@me.post("/attempts")
async def start(body: StartIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    test = await _test(db, body.test_id)
    running = await db[MOCK_ATTEMPTS].find_one({"user_id": uid, "status": "running"})
    if running:
        running, _ = await _mutate(db, uid, str(running["_id"]))
        if running["status"] == "running":
            if running["test_id"] != body.test_id:
                raise ApiError(409, "attempt_running", f"Finish your {running['name']} first.")
            return {**_view(running), "resumed": True}
    key = f"mock-start:{uid}"
    await rate_limit.check(db, key, STARTS_PER_HOUR)
    await rate_limit.record(db, key)
    avoid = await _last_ids(db, uid, body.test_id) if body.avoid_last else frozenset()
    pack = test if body.test_id.startswith(PR.MOCK_PREFIX) else None
    a = E.new_attempt(test["id"], uid, now(), random.Random(secrets.randbits(64)), test=pack, avoid=avoid)
    a["_id"] = ObjectId()
    await db[MOCK_ATTEMPTS].insert_one(a)
    old = [
        x["_id"]
        async for x in db[MOCK_ATTEMPTS].find({"user_id": uid}, {"_id": 1}).sort("created_at", -1).skip(KEEP_ATTEMPTS)
    ]
    if old:
        await db[MOCK_ATTEMPTS].delete_many({"_id": {"$in": old}})
    return {**_view(a), "resumed": False}


async def _finished_view(db: Any, auth: Any, a: dict[str, Any]) -> dict[str, Any]:
    """The view; a finished attempt with an essay due is checked first (essay_followup)."""
    if essays_due(a, now()):
        a = await essay_followup(db, auth.user.id, auth.session.kiosk_id, a)
    return _view(a)


@me.get("/attempts/{aid}")
async def one(aid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    a, _ = await _mutate(db, auth.user.id, aid)
    return await _finished_view(db, auth, a)


class AnswerIn(CamelModel):
    section: int = Field(ge=0, le=20)
    qid: str = Field(max_length=60)
    choice: int | None = Field(None, ge=0, le=3)
    clear: bool = False  # true: take the answer back (choice None)
    flagged: bool | None = None
    visited: bool | None = None
    seconds: int | None = Field(None, ge=0, le=4 * 3600)


@me.put("/attempts/{aid}/answers")
async def answer(aid: str, body: AnswerIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    patch: dict[str, Any] = {}
    if body.choice is not None or body.clear:
        patch["choice"] = None if body.clear else body.choice
    if body.flagged is not None:
        patch["flagged"] = body.flagged
    if body.visited:
        patch["visited"] = True
    if body.seconds is not None:
        patch["seconds"] = body.seconds
    a, item = await _mutate(db, auth.user.id, aid, lambda a, at: E.save_answer(a, body.section, body.qid, patch, at))
    return {
        "saved": True,
        "item": {k: item[k] for k in ("qid", "choice", "flagged", "visited", "seconds")},
        "status": a["status"],
        "current": a["current"],
    }


class CaseIn(CamelModel):
    ok: bool | None = None
    input: str = Field("", max_length=2000)
    expected: str = Field("", max_length=2000)
    got: str = Field("", max_length=2000)
    error: str = Field("", max_length=2000)


class ResultIn(CamelModel):
    passed: int = Field(ge=0, le=500)
    total: int = Field(ge=0, le=500)
    verdict: Literal["accepted", "wrong", "error"]
    cases: list[CaseIn] = Field(default_factory=list, max_length=60)


class CodeIn(CamelModel):
    section: int = Field(ge=0, le=20)
    pid: str = Field(max_length=60)
    lang: Literal[LANGS] | None = None  # type: ignore[valid-type]
    code: str | None = Field(None, max_length=MAX_CODE)
    result: ResultIn | None = None


@me.put("/attempts/{aid}/code")
async def code(aid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    data = body.model_dump()
    a, p = await _mutate(db, auth.user.id, aid, lambda a, at: E.save_code(a, body.section, body.pid, data, at))
    return {"saved": True, "result": p.get("result"), "status": a["status"], "current": a["current"]}


@me.post("/attempts/{aid}/sections/{n}/submit")
async def submit(aid: str, n: int, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    a, _ = await _mutate(db, auth.user.id, aid, lambda a, at: E.submit_section(a, n, at))
    return await _finished_view(db, auth, a)


@me.post("/attempts/{aid}/submit")
async def submit_test(aid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """Submit the whole test: the current section (or block) and every later one close now; the later ones count as
    unanswered with 0 time. Safe to repeat: a finished attempt sends its report again."""
    a, _ = await _mutate(db, auth.user.id, aid, lambda a, at: E.submit_test(a, at))
    return await _finished_view(db, auth, a)


@me.post("/attempts/{aid}/sections/{n}/open")
async def open_section(aid: str, n: int, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    a, _ = await _mutate(db, auth.user.id, aid, lambda a, at: E.open_section(a, n, at))
    return _view(a)


class EssayIn(CamelModel):
    section: int = Field(ge=0, le=20)
    text: str = Field(max_length=E.essay_checks.MAX_CHARS + 2000)  # clipped to MAX_CHARS by the engine


@me.put("/attempts/{aid}/essay")
async def essay(aid: str, body: EssayIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    a, es = await _mutate(db, auth.user.id, aid, lambda a, at: E.save_essay(a, body.section, body.text, at))
    return {"saved": True, "words": es["words"], "status": a["status"], "current": a["current"]}


class HonestyIn(CamelModel):
    kind: Literal["tab", "fullscreen"]


@me.post("/attempts/{aid}/honesty")
async def honesty(aid: str, body: HonestyIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """A warning only: the count goes on the report; nothing is submitted or refused because of it."""
    uid = auth.user.id
    a, _ = await _mutate(db, uid, aid)
    if a["status"] == "running":
        await db[MOCK_ATTEMPTS].update_one(
            {"_id": a["_id"], "status": "running", f"honesty.{body.kind}": {"$lt": 1000}},
            {"$inc": {f"honesty.{body.kind}": 1}},
        )
    doc = await db[MOCK_ATTEMPTS].find_one({"_id": a["_id"]}, {"honesty": 1})
    return {"honesty": dict((doc or {}).get("honesty") or {}), "status": a["status"]}
