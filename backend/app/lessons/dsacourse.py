"""DSA course mode (PLAN DSA-BEGINNER, DSA-0): the DSA course's coding problems, grand assignments and the Start here
quick check.

Each finished DSA lesson has 10 practice problems and 1 assignment (frontend content/dsacourse/lessons/<lesson>.json;
their ids are copied here by scripts/dsacourse_keys.py into dsacourse_keys.json). Python and JavaScript run in the
student's browser (Pyodide and a worker, the same engines as Practice > DSA) against the problem's language-neutral
tests; like Practice > DSA (app/seek/coding.py), the browser reports the result. Java and C++ are shown but run later
on the code runner, so a pass is taken only for Python or JavaScript (409 runs_later otherwise): nothing here starts a
runner or any paid service. They are a separate set from Practice > DSA: nothing here reads or writes coding_progress.

  GET  /api/me/dsacourse/lessons/{lesson}              {lesson, questions: {id: {solved, tries, solvedAt, lang}},
                                                       practiceDone, assignmentDone, steps}
  POST /api/me/dsacourse/questions/{id}/result         {lang, passed, passedTests, totalTests}: one Submit. The first
                                                       pass marks the problem solved; every practice problem solved
                                                       completes the lesson's Coding practice, the assignment its
                                                       Assignment (lesson_steps, the first time only). -> {questionId,
                                                       solved, first, progress}
  POST /api/me/dsacourse/grand/{chapter}/result        {lang, passed, ...}: a chapter's grand assignment (stored with
                                                       the other courses' grand assignments, 10 points once)
  GET  /api/me/dsacourse/start                         {check: {passed, best, tries, total, pass, passedAt} | null}
  POST /api/me/dsacourse/start/check {answers}         the quick check, marked here against its key. Passing it
                                                       (pass right answers or more) marks chapter 1 as done by the
                                                       check: its lessons count as finished (app/lessons/finished.py)
                                                       for progress and the exam lock, from the first pass on; the
                                                       student can still open chapter 1. -> {right, total, passed,
                                                       results, key, why, check}

Records: lesson_steps (per lesson, as the SQL course: course_questions.<id> {solved, solved_at, tries, lang,
last_at}; the quick check in the record "<uid>:dsa-start-check": check {best, tries, passed, passed_at, attempts}) and
grand_assignments. Both are in the retention schedule (3 years after the last change), erased with the account
(app/me/erase.py) and in Download my data (app/hire/vetting/trust.py). Owner only. Rate limited per person.
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core import rate_limit
from app.core.db import DB, GRAND_ASSIGNMENTS, LESSON_STEPS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.lessons import catalog as C
from app.lessons import steps as S
from app.me.service import ms
from app.seek import points

me = APIRouter(prefix="/api/me/dsacourse", tags=["job seekers"])

COURSE = "dsa"
RUN_LANGS = ("python", "javascript")  # run in the browser; Java and C++ run later on the code runner
QUICK_CHECK = "dsa-start-check"
PYTHON_CHAPTER = "dsa-ch1"  # the chapter the quick check skips
RESULT_RULES = [(40, timedelta(minutes=1)), (1000, timedelta(days=1))]
CHECK_RULES = [(10, timedelta(minutes=10)), (40, timedelta(days=1))]
ATTEMPTS_KEPT = 20


def keys() -> dict[str, Any]:
    return C.dsa_keys()


def question(qid: str) -> dict[str, Any] | None:
    return keys()["questions"].get(qid)


def lesson_keys(lesson: str) -> dict[str, Any] | None:
    """{practice: [10 ids], assignment: id} for a finished DSA lesson, else None."""
    return keys()["lessons"].get(lesson)


def grand_of(chapter: str) -> str | None:
    return keys()["grand"].get(chapter)


def skipped_lessons() -> tuple[str, ...]:
    """The lessons a passed quick check counts as finished: chapter 1's."""
    return C.DSA_CHAPTERS.get(PYTHON_CHAPTER, ())


def check_passed(doc: dict[str, Any] | None) -> bool:
    return bool(((doc or {}).get("check") or {}).get("passed"))


def _solved(doc: dict[str, Any] | None, ids: list[str]) -> bool:
    qs = (doc or {}).get("course_questions") or {}
    return bool(ids) and all((qs.get(i) or {}).get("solved") for i in ids)


def _question_view(d: dict[str, Any] | None) -> dict[str, Any]:
    x = d or {}
    return {"solved": bool(x.get("solved")), "tries": int(x.get("tries") or 0), "solvedAt": ms(x.get("solved_at")),
            "lang": x.get("lang")}  # fmt: skip


def lesson_view(doc: dict[str, Any] | None, lesson: str) -> dict[str, Any]:
    k = lesson_keys(lesson) or {"practice": [], "assignment": None}
    ids = [*k["practice"], *([k["assignment"]] if k["assignment"] else [])]
    qs = (doc or {}).get("course_questions") or {}
    return {"lesson": lesson, "questions": {i: _question_view(qs.get(i)) for i in ids},
            "practiceDone": _solved(doc, k["practice"]),
            "assignmentDone": _solved(doc, [k["assignment"]] if k["assignment"] else []),
            "steps": S.view(doc)["steps"]}  # fmt: skip


async def practice_done(db, uid: str, lesson: str) -> bool:
    k = lesson_keys(lesson)
    if not k:
        return False
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{lesson}"})
    return _solved(doc, k["practice"])


async def _live_lesson(db, lesson: str) -> None:
    await S._live(db, lesson)
    if C.course_of(lesson) != COURSE or not lesson_keys(lesson):
        raise ApiError(404, "not_found", "This lesson has no course problems yet.")


@me.get("/lessons/{lesson}")
async def my_lesson(lesson: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await _live_lesson(db, lesson)
    doc = await db[LESSON_STEPS].find_one({"_id": f"{auth.user.id}:{lesson}"})
    return lesson_view(doc, lesson)


class ResultIn(CamelModel):
    lang: str = Field(min_length=1, max_length=20)
    passed: bool
    passed_tests: int = Field(0, ge=0, le=500)
    total_tests: int = Field(0, ge=0, le=500)


def _runs_here(lang: str) -> None:
    if lang not in RUN_LANGS:
        raise ApiError(409, "runs_later", "Java and C++ will run on the code runner later. Use Python or JavaScript.")


async def _limit(db, uid: str) -> None:
    key = f"dsacourse-result:{uid}"
    await rate_limit.check(db, key, RESULT_RULES, "Too many submissions. Please wait a minute.")
    await rate_limit.record(db, key)


@me.post("/questions/{qid}/result")
async def result(qid: str, body: ResultIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    q = question(qid)
    if not q:
        raise ApiError(404, "not_found", "This problem isn't here.")
    lesson = q["lesson"]
    await _live_lesson(db, lesson)
    _runs_here(body.lang)
    uid, t = auth.user.id, now()
    await _limit(db, uid)
    _id = f"{uid}:{lesson}"
    p = f"course_questions.{qid}"
    upd: dict[str, Any] = {
        "$set": {"updated_at": t, f"{p}.last_at": t, f"{p}.lang": body.lang},
        "$setOnInsert": {"user_id": uid, "course": COURSE, "lesson": lesson, "created_at": t},
        "$inc": {f"{p}.tries": 1},
    }
    before = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    first = body.passed and not ((before.get("course_questions") or {}).get(qid) or {}).get("solved")
    if first:
        upd["$set"].update({f"{p}.solved": True, f"{p}.solved_at": t})
    await db[LESSON_STEPS].update_one({"_id": _id}, upd, upsert=True)
    doc = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    k = lesson_keys(lesson) or {"practice": [], "assignment": None}
    done = doc.get("steps") or {}
    newly = {}
    if "practise" not in done and _solved(doc, k["practice"]):
        newly["steps.practise"] = t
    if "assignment" not in done and k["assignment"] and _solved(doc, [k["assignment"]]):
        newly["steps.assignment"] = t
    newly = {f: v for f, v in newly.items() if f.split(".")[1] in S.applicable(lesson)}
    if newly:
        await db[LESSON_STEPS].update_one({"_id": _id}, {"$set": newly})
        doc = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    solved = bool(((doc.get("course_questions") or {}).get(qid) or {}).get("solved"))
    return {"questionId": qid, "solved": solved, "first": bool(first), "progress": lesson_view(doc, lesson)}


@me.post("/grand/{chapter}/result")
async def grand_result(chapter: str, body: ResultIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    if not grand_of(chapter):
        raise ApiError(404, "not_found", "This chapter has no grand assignment yet.")
    _runs_here(body.lang)
    uid, t = auth.user.id, now()
    await _limit(db, uid)
    _id = f"{uid}:{chapter}"
    before = await db[GRAND_ASSIGNMENTS].find_one({"_id": _id}) or {}
    upd: dict[str, Any] = {
        "$set": {"updated_at": t, "lang": body.lang},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "course": COURSE, "chapter": chapter, "created_at": t},
    }
    first = body.passed and not before.get("passed")
    if first:
        upd["$set"].update({"passed": True, "passed_at": t})
    await db[GRAND_ASSIGNMENTS].update_one({"_id": _id}, upd, upsert=True)
    got = await points.on_grand(db, uid, chapter, t) if body.passed else 0  # once per chapter ever
    after = await db[GRAND_ASSIGNMENTS].find_one({"_id": _id}) or {}
    return {"chapter": chapter, "passed": bool(after.get("passed")), "first": bool(first), "points": got,
            "tries": int(after.get("tries") or 0)}  # fmt: skip


# ---------- Start here: the quick check ----------


def check_view(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    c = (doc or {}).get("check")
    if not c:
        return None
    k = keys()["quickCheck"]
    return {"passed": bool(c.get("passed")), "best": int(c.get("best") or 0), "tries": int(c.get("tries") or 0),
            "total": len(k["key"]), "pass": int(k["pass"]), "passedAt": ms(c.get("passed_at"))}  # fmt: skip


def mark_check(answers: list[int]) -> dict[str, Any]:
    k = keys()["quickCheck"]
    key = list(k["key"])
    if len(answers) != len(key):
        raise ApiError(422, "bad_answers", f"Send an answer for each of the {len(key)} questions.")
    results = [a == b for a, b in zip(answers, key, strict=True)]
    right = sum(results)
    return {"right": right, "total": len(key), "passed": right >= int(k["pass"]), "results": results, "key": key,
            "why": list(k.get("why") or [])}  # fmt: skip


@me.get("/start")
async def my_start(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    doc = await db[LESSON_STEPS].find_one({"_id": f"{auth.user.id}:{QUICK_CHECK}"})
    return {"check": check_view(doc), "skips": list(skipped_lessons())}


class CheckIn(CamelModel):
    answers: list[int] = Field(max_length=20)


@me.post("/start/check")
async def take_check(body: CheckIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid, t = auth.user.id, now()
    key = f"dsacourse-check:{uid}"
    await rate_limit.check(db, key, CHECK_RULES, "Too many tries. Please wait a few minutes.")
    await rate_limit.record(db, key)
    m = mark_check(body.answers)
    _id = f"{uid}:{QUICK_CHECK}"
    before = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    attempt = {"at": t, "right": m["right"], "total": m["total"]}
    upd: dict[str, Any] = {
        "$set": {"updated_at": t},
        "$setOnInsert": {"user_id": uid, "course": COURSE, "lesson": QUICK_CHECK, "created_at": t},
        "$max": {"check.best": m["right"]},
        "$inc": {"check.tries": 1},
        "$push": {"check.attempts": {"$each": [attempt], "$slice": -ATTEMPTS_KEPT}},
    }
    if m["passed"] and not check_passed(before):
        upd["$set"].update({"check.passed": True, "check.passed_at": t})
    await db[LESSON_STEPS].update_one({"_id": _id}, upd, upsert=True)
    after = await db[LESSON_STEPS].find_one({"_id": _id})
    # the right answers and why, only once passed: a student cannot read the key off a failed try and skip chapter 1
    # with it (each question still shows right or wrong)
    if not check_passed(after):
        m = {**m, "key": None, "why": None}
    return {**m, "check": check_view(after)}
