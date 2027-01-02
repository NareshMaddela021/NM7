"""nm7 Courses: my lesson progress (the lessons are frontend data; app/lessons/catalog.py knows the live ids).

  GET  /api/me/lessons                    {done: {lesson: ms}, courses: {course: {done, live, total, finished}},
                                          pointsPerLesson, steps: {lesson: [the 6-step lesson's steps done]}}
  GET  /api/me/lessons/overrides          what Admin -> Practice -> Courses lays over the lesson files
                                          (app/lessons/overrides.py): {hidden: [lesson], text: {lesson: {path: words}}}
                                          (no personal data; the same for everyone)
  POST /api/me/lessons/{lesson}/done {tries}   a lesson finished: Step through to the end and Try it right (the
                                          page decides, like any practice answer judged in the browser), then at
                                          least 1 of the lesson's 3 Practise problems solved: that is checked here
                                          (coding_progress solved for one of catalog.PRACTICE[lesson], aptitude_answers
                                          for AI basics; 409
                                          practice_first otherwise, the first time only). The first time
                                          gives 5 practice points (app/seek/points.py on_lesson: source "lesson",
                                          one award per lesson ever) and counts as an activity for the streak and the
                                          activity grid. Repeats save nothing new and give 0. Since PR L1 a
                                          lesson with a Cheat sheet, Quiz or Assignment also needs those steps
                                          done first (app/lessons/steps.py; 409 steps_first {missing}); a lesson
                                          finished before stays finished (grandfathered on read).
                                          -> {first, points, courses}. A hidden lesson is refused (404) like an
                                          unknown one; progress on it is kept.
                                          SCF-3: a SQL course lesson needs every part really done (the strict
                                          rule, app/lessons/finished.py: Video watched when uploaded, Cheat sheet,
                                          MCQ at full marks, every coding practice question, the Assignment), also
                                          when an older record exists (409 steps_first {missing}); no Practice > SQL
                                          solve stands in for it.
GET done and courses use the same rule (app/lessons/finished.py): the SQL course strict, the others their records.
  POST /api/me/lessons/quizzes/{quiz} {answers: [5 option indices]}
                                          a chapter quiz, marked here against the server's answer key
                                          (catalog.quiz_key: the browser has only the questions). 4 of 5 right passes;
                                          the first pass gives 10 points (points.on_quiz: source "lesson", item
                                          "quiz:<id>", once ever). Only after the answers are in does the reply carry
                                          the right options and the explanations.
                                          -> {results, right, total, passed, first, points, key, why, quizzes,
                                              certificates}

GET also returns quizzes {quiz: {passed, best, tries}} and certificates {course: {earned, at, lessons, quizzes,
showOnJobProfile, rule}}. A course certificate is earned with every planned lesson done and every chapter quiz passed;
it is worked out from those records (nothing more is stored). PR L3: a course with an exam bank is earned by passing its
course exam instead (app/lessons/exams.py: rule "exam", with the verify code); one earned the old way before the exam
went live stays valid and appears on the Job Profile only when the student turns on
"Show my course certificates" (privacy.courseCert, off by default; app/work/router.py).

Owner only: every read and write is the signed-in person's own. Free for every student.
DPDP: lesson_progress and course_quizzes are in the retention schedule (3 years after the last change, the owner
can choose 90 days to 5 years), erased with the account (app/me/erase.py) and in "Download my data"
(app/hire/vetting/trust.py). Nothing here is shown to anyone else (K3's coordinator view will read it only for a
college's own students, with its rules).
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import (
    API_PRACTICE,
    APTITUDE_ANSWERS,
    CODING_PROGRESS,
    COURSE_QUIZZES,
    DB,
    JOB_PROFILES,
    LESSON_PROGRESS,
    SETTINGS,
)
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.lessons import catalog as C
from app.lessons import exams as EX
from app.lessons import excel as X
from app.lessons import finished as F
from app.lessons import gittasks as G
from app.lessons import overrides as O
from app.lessons import steps as S
from app.me.service import ms
from app.seek import points
from app.seek import points_rules as P
from app.trust import retention as R

me = APIRouter(prefix="/api/me/lessons", tags=["job seekers"])

R.register(R.DataType("course_lessons", "Courses: the lessons you finished (when, and how many Try it runs it took)",
                      1095, 90, 1825, LESSON_PROGRESS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip
R.register(R.DataType("course_quizzes", "Courses: your chapter quiz results (best score, tries, when you passed)",
                      1095, 90, 1825, COURSE_QUIZZES, field="updated_at",
                      note="Deleted by the daily job 3 years after the last try, or with the account"))  # fmt: skip


async def done_map(db, uid: str) -> dict[str, Any]:
    """{lesson: finished at}: what every page counts (SCF-3: the SQL course by the strict rule, app/lessons/finished.py;
    other courses by their lesson_progress records)."""
    return await F.finished_map(db, uid)


async def recorded_map(db, uid: str) -> dict[str, Any]:
    """{lesson: done_at} of the lesson_progress records as stored. Read only for the old-way certificate (every lesson
    and quiz, earned before a course exam went live): a certificate already earned stays earned (SCF-3)."""
    return {C.public_id(d["lesson"]): d.get("done_at") async for d in db[LESSON_PROGRESS].find({"user_id": uid})}


async def quiz_docs(db, uid: str) -> dict[str, dict[str, Any]]:
    return {d["quiz"]: d async for d in db[COURSE_QUIZZES].find({"user_id": uid})}


def quiz_view(d: dict[str, Any]) -> dict[str, Any]:
    return {"passed": bool(d.get("passed")), "best": int(d.get("best") or 0), "tries": int(d.get("tries") or 0)}


async def shows_certificate(db, uid: str) -> bool:
    doc = await db[JOB_PROFILES].find_one({"_id": uid}, {"privacy": 1})
    return bool(((doc or {}).get("privacy") or {}).get("course_cert"))


async def mark_added(db) -> None:
    """At server start (app/main.py startup_work): the first start with a lesson added to a finished course
    (C.ADDED_LATER) stores that moment (UTC) as the lesson's go-live; later starts leave it as it is ($setOnInsert)."""
    for lesson, key in C.ADDED_LATER.items():
        t = now()
        await db[SETTINGS].update_one({"_id": key}, {"$setOnInsert": {"lesson": lesson, "at": t, "created_at": t}},
                                      upsert=True)  # fmt: skip


async def added_times(db) -> dict[str, datetime]:
    """{lesson: when it went live} for the C.ADDED_LATER lessons with a stored time."""
    out = {}
    for lesson, key in C.ADDED_LATER.items():
        at = ((await db[SETTINGS].find_one({"_id": key})) or {}).get("at")
        if isinstance(at, datetime):
            out[lesson] = at
    return out


def certificates(done: dict[str, Any], quizzes: dict[str, dict[str, Any]],
                 exam: dict[str, dict[str, Any]] | None = None, live: dict[str, Any] | None = None,
                 added: dict[str, datetime] | None = None) -> dict[str, dict[str, Any]]:  # fmt: skip
    """PR L3: a course with an exam bank is earned by passing its exam (EX.merge_certificate: then also code,
    verifyUrl, percent; rule "exam"); the others keep the old rule (rule "lessons"). live: EX.live_times, when each
    course's exam went live (an old-way certificate from before it stays valid). added: added_times (PR L6-SQL: a
    lesson added to a finished course is not asked of old-way certificates done before it went live)."""
    passed = {q: d.get("passed_at") for q, d in quizzes.items() if d.get("passed")}
    out = {}
    for c in C.LESSONS:
        old = C.certificate(c, done, passed, added)
        cert = EX.merge_certificate(c, old, (exam or {}).get(c), (live or {}).get(c))
        out[c] = {**cert, "at": ms(cert["at"]) if cert["at"] else None}
    return out


async def certificates_of(db, uid: str) -> dict[str, dict[str, Any]]:
    """Every course's certificate for the Job Profile (the caller checks the switch), and each role certificate
    earned (app/roleprograms: course key "program:<id>", kind "program", with its title and verify code)."""
    exam = await EX.exam_certs(db, uid)
    out = certificates(await recorded_map(db, uid), await quiz_docs(db, uid), exam, await EX.live_times(db),
                       await added_times(db))  # fmt: skip
    from app.roleprograms import rules as RP

    for key, d in exam.items():
        p = RP.program(key[len(RP.PLAN_PREFIX) :]) if RP.is_program_plan(key) else None
        if p:
            out[key] = {"earned": True, "at": ms(d["issued_at"]), "kind": "program", "title": f"{p['name']} program",
                        "lessons": 0, "quizzes": 0, "rule": "program", "code": d["_id"],
                        "verifyUrl": EX.verify_url(d["_id"])}  # fmt: skip
    return out


async def finished(db, uid: str, course: str) -> bool:
    """The course certificate is earned (the share card on course completion, app/social/practice.py)."""
    return bool((await certificates_of(db, uid)).get(course, {}).get("earned"))


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    done = await done_map(db, uid)
    quizzes = await quiz_docs(db, uid)
    show = await shows_certificate(db, uid)
    exam = await EX.exam_certs(db, uid)
    live = await EX.live_times(db)
    added = await added_times(db)
    recorded = await recorded_map(db, uid)
    certs = {c: {**v, "showOnJobProfile": show} for c, v in certificates(recorded, quizzes, exam, live, added).items()}
    return {"done": {k: ms(v) for k, v in done.items()}, "courses": C.progress(set(done)), "pointsPerLesson": P.LESSON,
            "quizzes": {q: quiz_view(d) for q, d in quizzes.items()}, "pointsPerQuiz": P.COURSE_QUIZ,
            "certificates": certs, "steps": await S.steps_map(db, uid)}  # fmt: skip


class QuizIn(CamelModel):
    # 5 answers, or 15 for a long-format Aptitude chapter quiz (catalog.quiz_size; take_quiz checks the count)
    answers: list[int] = Field(min_length=C.QUIZ_QUESTIONS, max_length=C.MAX_QUIZ_QUESTIONS)


@me.post("/quizzes/{quiz}")
async def take_quiz(quiz: str, body: QuizIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    course = C.quiz_course(quiz)
    key = C.quiz_key(quiz) if course else []
    if not key:
        raise ApiError(404, "not_found", "This quiz isn't here.")
    size, need = C.quiz_size(quiz)
    if len(body.answers) != size:
        raise ApiError(422, "bad_answers", f"Send an answer for each of the {size} questions.")
    uid, t = auth.user.id, now()
    m = C.mark_quiz(body.answers, key, need)
    _id = f"{uid}:{quiz}"
    before = await db[COURSE_QUIZZES].find_one({"_id": _id}) or {}
    update: dict[str, Any] = {
        "$set": {"updated_at": t, "last_right": m["right"]},
        "$max": {"best": m["right"]},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "course": course, "quiz": quiz, "created_at": t},
    }
    first = m["passed"] and not before.get("passed")
    if first:
        update["$set"].update({"passed": True, "passed_at": t})
    await db[COURSE_QUIZZES].update_one({"_id": _id}, update, upsert=True)
    got = await points.on_quiz(db, uid, quiz, t) if m["passed"] else 0  # once per quiz ever, never raises
    quizzes = await quiz_docs(db, uid)
    return {**m, "first": bool(first), "points": got, "key": [q["answer"] for q in key], "why": [q["why"] for q in key],
            "quizzes": {q: quiz_view(d) for q, d in quizzes.items()},
            "certificates": certificates(await recorded_map(db, uid), quizzes, await EX.exam_certs(db, uid),
                                         await EX.live_times(db), await added_times(db))}  # fmt: skip


@me.get("/overrides")
async def overrides(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return O.public(await O.all_overrides(db))


async def solved_practice(db, uid: str, lesson: str) -> bool:
    """At least one of the lesson's Practise problems is solved (the SQL problem page's accepted submit sets
    coding_progress.solved, app/seek/coding.py; an Excel lesson's tasks are in excel_tasks, app/lessons/excel.py; for
    How the web works and APIs, an API practice task checked on the server sets api_practice.solved,
    app/practice_api/router.py; a Git and GitHub basics lesson's tasks are in git_tasks, app/lessons/gittasks.py).
    Aptitude, visually's and AI basics' Practise questions are Placement aptitude
    questions: solved once answered right there (aptitude_answers.solved, app/seek/aptitude.py). SQL course mode (CM4):
    a SQL lesson's Practise is also met when every one of its course coding practice questions is solved
    (app/lessons/sqlcourse.py; a separate set, Practice progress is never written)."""
    course = C.course_of(lesson) or ""
    if course == "sql":
        from app.lessons import sqlcourse as Q  # SQL course mode (CM4): the lesson's own course coding questions

        if await Q.practice_done(db, uid, lesson):
            return True
    if course in ("dsa", "py", "js", "pe", "ge", "ag", "pm", "da", "st",
        "pb", "excel", "aptitude", "ml", "dl", "nl", "mlops"):  # fmt: skip
        from app.lessons.codecourse import course_module  # PLAN DSA-BEGINNER, PLAN PY: a lesson's own course problems

        if await course_module(course).practice_done(db, uid, lesson):
            return True
    if course == "excel":  # PR EXCEL-L: the old Practise tasks still count (course mode's above, for upgraded lessons)
        return bool(await X.solved_ids(db, uid, C.PRACTICE.get(lesson, ())))
    if course == "git":
        return bool(await G.solved_ids(db, uid, C.PRACTICE.get(lesson, ())))
    ids = [f"{uid}:{pid}" for pid in C.PRACTICE.get(lesson, ())]
    if not ids:
        return False
    if C.PRACTICE_STORE.get(course) == "aptitude":
        coll = APTITUDE_ANSWERS
    elif course in C.API_PRACTICE_COURSES:
        coll = API_PRACTICE
    else:
        coll = CODING_PROGRESS
    return await db[coll].find_one({"_id": {"$in": ids}, "solved": True}, {"_id": 1}) is not None


class DoneIn(CamelModel):
    tries: int = Field(0, ge=0, le=1000)  # Try it runs before the right one


@me.post("/{lesson}/done")
async def finish(lesson: str, body: DoneIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    course = C.course_of(lesson)
    if not course or lesson in await O.hidden_ids(db):
        raise ApiError(404, "not_found", "This lesson isn't here.")
    uid, t = auth.user.id, now()
    key = C.stored_id(lesson)  # PR L6-SQL: the id its records are saved under (catalog.STORED)
    _id = f"{uid}:{key}"
    before = await db[LESSON_PROGRESS].find_one({"_id": _id}, {"_id": 1})
    if F.strict(course):
        # SCF-3: a SQL lesson is finished only when every part is really done (app/lessons/finished.py), also when an
        # older rule wrote its record (that record and its points stay; points.on_lesson never gives them twice)
        missing = await F.sql_missing(db, uid, lesson)
    else:
        if before is None and not await solved_practice(db, uid, lesson):
            raise ApiError(409, "practice_first", "Solve one of this lesson's 3 practice problems first.")
        # PR L1: a lesson with a Cheat sheet, Quiz or Assignment completes only once those are done too (steps.py).
        # A lesson already complete (a lesson_progress record) stays complete: nothing new is asked of it.
        missing = await S.missing_steps(db, uid, lesson) if before is None else []
    if missing:
        raise ApiError(409, "steps_first", "Finish every step of this lesson first.", extra={"missing": missing})
    await db[LESSON_PROGRESS].update_one(
        {"_id": _id},
        {
            "$set": {"updated_at": t},
            "$setOnInsert": {
                "user_id": uid,
                "course": course,
                "lesson": key,
                "done_at": t,
                "tries": body.tries,
                "created_at": t,
            },  # fmt: skip
        },
        upsert=True,
    )
    got = await points.on_lesson(db, uid, key, t)  # once per lesson ever, never raises
    done = await done_map(db, uid)
    return {"first": before is None, "points": got, "courses": C.progress(set(done))}
