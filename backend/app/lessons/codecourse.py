"""Code courses in course mode (PLAN DSA-BEGINNER, PLAN PY): the shared server side of the DSA course
(app/lessons/dsacourse.py, /api/me/dsacourse), the Python course (app/lessons/pycourse.py, /api/me/pycourse), the
JavaScript course (app/lessons/jscourse.py, /api/me/jscourse), the Prompt engineering course
(app/lessons/pecourse.py, /api/me/pecourse) and the AI product management course (app/lessons/pmcourse.py,
/api/me/pmcourse):
coding problems, grand assignments and the Start here quick check. See dsacourse.py for the API and the records.

One CodeCourse per course holds its settings (the course id, the languages that run in the browser, the quick check
record and the chapter a passed check skips) and makes the course's router. A course with no quick check (Prompt
engineering, AI product management) has skip_chapter None: no quick check record, nothing skipped, /start answers no
check. A course may also mark a result itself instead of trusting the browser's `passed` (`mark`: the Prompt
engineering and AI product management courses score a prompt or a written answer again on the server).
"""

from collections.abc import Callable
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

RESULT_RULES = [(40, timedelta(minutes=1)), (1000, timedelta(days=1))]
CHECK_RULES = [(10, timedelta(minutes=10)), (40, timedelta(days=1))]
ATTEMPTS_KEPT = 20


def check_passed(doc: dict[str, Any] | None) -> bool:
    return bool(((doc or {}).get("check") or {}).get("passed"))


def _solved(doc: dict[str, Any] | None, ids: list[str]) -> bool:
    qs = (doc or {}).get("course_questions") or {}
    return bool(ids) and all((qs.get(i) or {}).get("solved") for i in ids)


def _question_view(d: dict[str, Any] | None) -> dict[str, Any]:
    x = d or {}
    return {"solved": bool(x.get("solved")), "tries": int(x.get("tries") or 0), "solvedAt": ms(x.get("solved_at")),
            "lang": x.get("lang")}  # fmt: skip


class ResultIn(CamelModel):
    lang: str = Field(min_length=1, max_length=20)
    passed: bool
    passed_tests: int = Field(0, ge=0, le=500)
    total_tests: int = Field(0, ge=0, le=500)
    # a prompt challenge (the Prompt engineering course): the prompt text and the browser's token count, scored again on
    # the server; the other courses never send them
    prompt: str | None = Field(None, max_length=4000)
    tokens: int | None = Field(None, ge=0, le=20000)
    # an Aptitude course question (PR APT-L): the option picked ("2") or the number typed ("3.5", "-4", "7/2"), marked
    # again on the server; the other courses never send it
    answer: str | None = Field(None, max_length=40)


# a course's own marking of a result: (question keys, body) -> (passed, extra fields for the answer)
Mark = Callable[[dict[str, Any], ResultIn], tuple[bool, dict[str, Any]]]


class CheckIn(CamelModel):
    answers: list[int] = Field(max_length=20)


class CodeCourse:
    def __init__(self, course: str, run_langs: tuple[str, ...], skip_chapter: str | None, runs_later: str,
                 mark: Mark | None = None) -> None:  # fmt: skip
        self.course = course
        self.run_langs = run_langs
        # the quick check's record id, None in a course with no quick check (skip_chapter None)
        self.quick_check = f"{course}-start-check" if skip_chapter else None
        self.skip_chapter = skip_chapter  # the chapter a passed quick check counts as done
        self.runs_later = runs_later  # the message for a language that does not run yet
        self.mark = mark  # the course's own marking of a result (None: the browser's `passed`)
        self.rate = "dsacourse" if course == "dsa" else f"{course}course"
        self.me = APIRouter(prefix=f"/api/me/{self.rate}", tags=["job seekers"])
        self._routes()

    def keys(self) -> dict[str, Any]:
        return C.code_keys(self.course)

    def question(self, qid: str) -> dict[str, Any] | None:
        return self.keys()["questions"].get(qid)

    def lesson_keys(self, lesson: str) -> dict[str, Any] | None:
        """{practice: [ids], assignment: id | None} for a finished lesson, else None."""
        return self.keys()["lessons"].get(lesson)

    def grand_of(self, chapter: str) -> str | None:
        return self.keys()["grand"].get(chapter)

    def skipped_lessons(self) -> tuple[str, ...]:
        """The lessons a passed quick check counts as finished (none without a quick check)."""
        if not self.skip_chapter:
            return ()
        return C.CODE_CHAPTERS[self.course].get(self.skip_chapter, ())

    def lesson_view(self, doc: dict[str, Any] | None, lesson: str) -> dict[str, Any]:
        k = self.lesson_keys(lesson) or {"practice": [], "assignment": None}
        ids = [*k["practice"], *([k["assignment"]] if k["assignment"] else [])]
        qs = (doc or {}).get("course_questions") or {}
        return {"lesson": lesson, "questions": {i: _question_view(qs.get(i)) for i in ids},
                "practiceDone": _solved(doc, k["practice"]),
                "assignmentDone": _solved(doc, [k["assignment"]] if k["assignment"] else []),
                "steps": S.view(doc)["steps"]}  # fmt: skip

    async def practice_done(self, db, uid: str, lesson: str) -> bool:
        k = self.lesson_keys(lesson)
        if not k:
            return False
        doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{lesson}"})
        return _solved(doc, k["practice"])

    async def _live_lesson(self, db, lesson: str) -> None:
        await S._live(db, lesson)
        if C.course_of(lesson) != self.course or not self.lesson_keys(lesson):
            raise ApiError(404, "not_found", "This lesson has no course problems yet.")

    def _runs_here(self, lang: str) -> None:
        if lang not in self.run_langs:
            raise ApiError(409, "runs_later", self.runs_later)

    async def _limit(self, db, uid: str) -> None:
        key = f"{self.rate}-result:{uid}"
        await rate_limit.check(db, key, RESULT_RULES, "Too many submissions. Please wait a minute.")
        await rate_limit.record(db, key)

    def check_view(self, doc: dict[str, Any] | None) -> dict[str, Any] | None:
        c = (doc or {}).get("check")
        k = self.keys().get("quickCheck")
        if not c or not k:
            return None
        return {"passed": bool(c.get("passed")), "best": int(c.get("best") or 0), "tries": int(c.get("tries") or 0),
                "total": len(k["key"]), "pass": int(k["pass"]), "passedAt": ms(c.get("passed_at"))}  # fmt: skip

    def mark_check(self, answers: list[int]) -> dict[str, Any]:
        k = self.keys().get("quickCheck")
        if not self.quick_check or not k:
            raise ApiError(404, "not_found", "This course has no quick check.")
        key = list(k["key"])
        if len(answers) != len(key):
            raise ApiError(422, "bad_answers", f"Send an answer for each of the {len(key)} questions.")
        results = [a == b for a, b in zip(answers, key, strict=True)]
        right = sum(results)
        return {"right": right, "total": len(key), "passed": right >= int(k["pass"]), "results": results, "key": key,
                "why": list(k.get("why") or [])}  # fmt: skip

    def _routes(self) -> None:  # noqa: C901 - the course's endpoints, one closure each
        me, cc = self.me, self

        @me.get("/lessons/{lesson}")
        async def my_lesson(lesson: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
            await cc._live_lesson(db, lesson)
            doc = await db[LESSON_STEPS].find_one({"_id": f"{auth.user.id}:{lesson}"})
            return cc.lesson_view(doc, lesson)

        @me.post("/questions/{qid}/result")
        async def result(qid: str, body: ResultIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
            q = cc.question(qid)
            if not q:
                raise ApiError(404, "not_found", "This problem isn't here.")
            lesson = q["lesson"]
            await cc._live_lesson(db, lesson)
            cc._runs_here(body.lang)
            passed, extra = cc.mark(q, body) if cc.mark else (body.passed, {})
            uid, t = auth.user.id, now()
            await cc._limit(db, uid)
            _id = f"{uid}:{lesson}"
            p = f"course_questions.{qid}"
            upd: dict[str, Any] = {
                "$set": {"updated_at": t, f"{p}.last_at": t, f"{p}.lang": body.lang},
                "$setOnInsert": {"user_id": uid, "course": cc.course, "lesson": lesson, "created_at": t},
                "$inc": {f"{p}.tries": 1},
            }
            before = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
            first = passed and not ((before.get("course_questions") or {}).get(qid) or {}).get("solved")
            if first:
                upd["$set"].update({f"{p}.solved": True, f"{p}.solved_at": t})
            await db[LESSON_STEPS].update_one({"_id": _id}, upd, upsert=True)
            doc = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
            k = cc.lesson_keys(lesson) or {"practice": [], "assignment": None}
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
            return {"questionId": qid, "solved": solved, "first": bool(first), "progress": cc.lesson_view(doc, lesson),
                    **extra}  # fmt: skip

        @me.post("/grand/{chapter}/result")
        async def grand_result(chapter: str, body: ResultIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
            if not cc.grand_of(chapter):
                raise ApiError(404, "not_found", "This chapter has no grand assignment yet.")
            cc._runs_here(body.lang)
            uid, t = auth.user.id, now()
            await cc._limit(db, uid)
            _id = f"{uid}:{chapter}"
            before = await db[GRAND_ASSIGNMENTS].find_one({"_id": _id}) or {}
            upd: dict[str, Any] = {
                "$set": {"updated_at": t, "lang": body.lang},
                "$inc": {"tries": 1},
                "$setOnInsert": {"user_id": uid, "course": cc.course, "chapter": chapter, "created_at": t},
            }
            first = body.passed and not before.get("passed")
            if first:
                upd["$set"].update({"passed": True, "passed_at": t})
            await db[GRAND_ASSIGNMENTS].update_one({"_id": _id}, upd, upsert=True)
            got = await points.on_grand(db, uid, chapter, t) if body.passed else 0  # once per chapter ever
            after = await db[GRAND_ASSIGNMENTS].find_one({"_id": _id}) or {}
            return {"chapter": chapter, "passed": bool(after.get("passed")), "first": bool(first), "points": got,
                    "tries": int(after.get("tries") or 0)}  # fmt: skip

        @me.get("/start")
        async def my_start(auth: CustomerAuth, db: DB) -> dict[str, Any]:
            if not cc.quick_check:
                return {"check": None, "skips": []}  # a course with no quick check
            doc = await db[LESSON_STEPS].find_one({"_id": f"{auth.user.id}:{cc.quick_check}"})
            return {"check": cc.check_view(doc), "skips": list(cc.skipped_lessons())}

        @me.post("/start/check")
        async def take_check(body: CheckIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
            if not cc.quick_check:
                raise ApiError(404, "not_found", "This course has no quick check.")
            uid, t = auth.user.id, now()
            key = f"{cc.rate}-check:{uid}"
            await rate_limit.check(db, key, CHECK_RULES, "Too many tries. Please wait a few minutes.")
            await rate_limit.record(db, key)
            m = cc.mark_check(body.answers)
            _id = f"{uid}:{cc.quick_check}"
            before = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
            attempt = {"at": t, "right": m["right"], "total": m["total"]}
            upd: dict[str, Any] = {
                "$set": {"updated_at": t},
                "$setOnInsert": {"user_id": uid, "course": cc.course, "lesson": cc.quick_check, "created_at": t},
                "$max": {"check.best": m["right"]},
                "$inc": {"check.tries": 1},
                "$push": {"check.attempts": {"$each": [attempt], "$slice": -ATTEMPTS_KEPT}},
            }
            if m["passed"] and not check_passed(before):
                upd["$set"].update({"check.passed": True, "check.passed_at": t})
            await db[LESSON_STEPS].update_one({"_id": _id}, upd, upsert=True)
            after = await db[LESSON_STEPS].find_one({"_id": _id})
            # the right answers and why, only once passed: a student cannot read the key off a failed try and skip
            # the chapter with it (each question still shows right or wrong)
            if not check_passed(after):
                m = {**m, "key": None, "why": None}
            return {**m, "check": cc.check_view(after)}

        self.my_lesson, self.result, self.grand_result = my_lesson, result, grand_result
        self.my_start, self.take_check = my_start, take_check


def course_module(course: str):
    """The module of a code course (dsa, py, js, pe, ge, ag, pm, da, st, pb, excel, aptitude, ml, dl, nl or mlops:
    app/lessons/<id>course.py), or None."""
    if course == "dsa":
        from app.lessons import dsacourse

        return dsacourse
    if course == "py":
        from app.lessons import pycourse

        return pycourse
    if course == "js":
        from app.lessons import jscourse

        return jscourse
    if course == "pe":
        from app.lessons import pecourse

        return pecourse
    if course == "ge":
        from app.lessons import gecourse

        return gecourse
    if course == "ag":
        from app.lessons import agcourse

        return agcourse
    if course == "pm":
        from app.lessons import pmcourse

        return pmcourse
    if course == "da":
        from app.lessons import dacourse

        return dacourse
    if course == "st":
        from app.lessons import stcourse

        return stcourse
    if course == "pb":
        from app.lessons import pbcourse

        return pbcourse
    if course == "excel":
        from app.lessons import excelcourse

        return excelcourse
    if course == "aptitude":
        from app.lessons import aptitudecourse

        return aptitudecourse
    if course == "ml":
        from app.lessons import mlcourse

        return mlcourse
    if course == "dl":
        from app.lessons import dlcourse

        return dlcourse
    if course == "nl":
        from app.lessons import nlcourse

        return nlcourse
    if course == "mlops":
        from app.lessons import mlopscourse

        return mlopscourse
    return None
