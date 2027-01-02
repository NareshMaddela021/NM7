# ruff: noqa: E501  (dense response lines)
"""nm7 Courses (PR L3): the course exam, the grand assignment at the end of each chapter, and the course certificate
earned by passing the exam (the rules, with no database, are in exam_rules.py).

Course exam (a course with an exam bank: content/courses/<course>/exam.json, copied to course_tests.json):
  GET  /api/me/course-exams                    {exams: {course: summary}} for every course with an exam
  GET  /api/me/course-exams/{course}           my summary (tries used and left, when the next try opens, my best, the
                                               last result with the chapters to revise, the certificate) and, while a
                                               try is open, its paper: {paper: {n, startedAt, deadline, serverNow,
                                               questions, answers}}. The questions never carry the right option, the
                                               solution or the checks' data (exam_rules.question_view).
  POST /api/me/course-exams/{course}/start     a new try: 3 in all, 24 hours after the last one ended, none after a
                                               pass (409 passed | no_tries | wait {nextAt} | open). The paper is made
                                               now from the attempt's own seed and the server's clock starts.
  PUT  /api/me/course-exams/{course}/answers   {id, choice | sql}: saved while the try is open; after the deadline
                                               (plus 3 seconds for the network) refused with 409 time_up, and the try is
                                               submitted with the answers it has.
  POST /api/me/course-exams/{course}/submit    marks the paper on the server (practical questions run in
                                               app/contests/sqljudge.py) -> the summary with the result.
A try past its deadline is submitted by the server on the next request (any of the above), dated at its deadline.
The lock: a course's exam opens only after every chapter is complete (chapter_progress: every lesson complete by the
lesson rule, the chapter's grand assignment passed and its chapter quiz passed). Until then Start is refused with 403
exam_locked {chapters_done, chapters_total, next}, and every summary carries locked, chapters_done, chapters_total and
next ({kind: lesson | grand | quiz, id, chapter, path, title}: the first unfinished item in course order) for the pages
(why "locked"). A student who passed is never locked (the result and the certificate stay), nor one with a try open
(started while allowed); tries already used stay counted. Answers and Submit need an open try, which only Start makes.
The right answers are never sent, not even after a try: the bank stays useful for the next try. A failed try lists the
chapters to revise.

Grand assignment (one per chapter: content/courses/<course>/grand/<chapter>.json):
  GET  /api/me/grand-assignments?course=sql    {chapters: {chapter: {title, passed, tries}}}
  GET  /api/me/grand-assignments/{chapter}     the task (prompt, tables, starter, the checks' labels) and my record
  POST /api/me/grand-assignments/{chapter}/check {sql}   every check run on the server -> {results: [{label, pass}],
                                               passed, got (my rows), first, points}

Certificate: for a course with an exam bank, passing the exam is what earns it (courses without one keep the old rule:
every lesson and chapter quiz). A certificate earned the old way before the exam went live stays valid: the moment
it went live is stored once per course (settings "course_exam_live_at.<course>", set by mark_live at the first server
start with the course's exam bank, never overwritten); with no stored moment the exam counts as live. A pass stores the certificate with a verify code (course_certificates); anyone with the code or the link
(/verify/<code>, app/seek/programs.py cert_check) sees the name, the course, the date and the score. It shows on the
Job Profile only with "Show my course certificates" on (as before).

Points (the existing ledger, source "lesson", once per item ever, so nothing is counted twice): a grand assignment
passed 10 (item "grand:<chapter>"), the course exam passed 25 (item "exam:<course>"). Exam answers give no other
points (they are not practice answers).

Owner only. DPDP: course_exam_attempts (3 years after the last change), grand_assignments (3 years) and
course_certificates (5 years after issue) are in the retention schedule, erased with the account (app/me/erase.py)
and in Download my data (app/hire/vetting/trust.py).
"""

import asyncio
import json
import secrets
from collections import Counter
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import Field
from pymongo.errors import DuplicateKeyError

from app.auth.deps import CustomerAuth
from app.contests import sqljudge as J
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import (
    COURSE_CERTIFICATES,
    COURSE_EXAM_ATTEMPTS,
    COURSE_QUIZZES,
    DB,
    GRAND_ASSIGNMENTS,
    LESSON_STEPS,
    SETTINGS,
    USERS,
)
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.lessons import catalog as C
from app.lessons import exam_rules as X
from app.lessons import overrides as O
from app.me.service import ms
from app.seek import points
from app.seek import points_rules as P
from app.trust import retention as R

me = APIRouter(prefix="/api/me/course-exams", tags=["job seekers"])
grand = APIRouter(prefix="/api/me/grand-assignments", tags=["job seekers"])

R.register(R.DataType("course_exams", "Courses: your course exam tries (the questions you got, your answers, score and time)",
                      1095, 90, 1825, COURSE_EXAM_ATTEMPTS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip
R.register(R.DataType("course_grand", "Courses: your grand assignments (your last query, the checks, when you passed)",
                      1095, 90, 1825, GRAND_ASSIGNMENTS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip
R.register(R.DataType("course_certificates", "Courses: your course certificates (verify code, course, date, score)",
                      1825, 365, 3650, COURSE_CERTIFICATES, field="issued_at",
                      note="Deleted by the daily job 5 years after it was issued, or with the account; the verify link stops working"))  # fmt: skip

CHECK_RULES = [(30, timedelta(minutes=1)), (400, timedelta(days=1))]  # grand assignment checks per person
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I


@lru_cache(maxsize=1)
def _tests() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("course_tests.json").read_text(encoding="utf-8"))


def bank(course: str) -> dict[str, Any] | None:
    return (_tests().get("exams") or {}).get(course)


def exam_courses() -> list[str]:
    return sorted((_tests().get("exams") or {}).keys())


def grand_task(chapter: str) -> dict[str, Any] | None:
    return (_tests().get("grand") or {}).get(chapter)


LIVE_AT = "course_exam_live_at"  # settings doc "course_exam_live_at.<course>": {at} when the course's exam went live


async def mark_live(db) -> None:
    """At server start (app/main.py startup_work): the first start with a course's exam bank stores that moment (UTC)
    as the exam's go-live; later starts leave it as it is ($setOnInsert)."""
    for course in exam_courses():
        t = now()
        await db[SETTINGS].update_one({"_id": f"{LIVE_AT}.{course}"},
                                      {"$setOnInsert": {"course": course, "at": t, "created_at": t}}, upsert=True)  # fmt: skip


async def live_times(db) -> dict[str, datetime]:
    """{course: when its exam went live} for every course with an exam bank and a stored moment."""
    out = {}
    for course in exam_courses():
        d = await db[SETTINGS].find_one({"_id": f"{LIVE_AT}.{course}"})
        at = (d or {}).get("at")
        if isinstance(at, datetime):
            out[course] = at if at.tzinfo else at.replace(tzinfo=UTC)
    return out


def verify_url(code: str) -> str:
    return f"{get_settings().site_url.rstrip('/')}/verify/{code}"


def new_code() -> str:
    pick = lambda n: "".join(secrets.choice(CODE_ALPHABET) for _ in range(n))  # noqa: E731
    return f"NMC-{pick(4)}-{pick(4)}"


# ---------- certificates (used by app/lessons/router.py) ----------


async def exam_certs(db, uid: str) -> dict[str, dict[str, Any]]:
    return {d["course"]: d async for d in db[COURSE_CERTIFICATES].find({"user_id": uid})}


def merge_certificate(course: str, old: dict[str, Any], cert: dict[str, Any] | None,
                      live_at: datetime | None = None) -> dict[str, Any]:  # fmt: skip
    """The course's certificate as the pages see it. old: the old rule's {earned, at (datetime), lessons, quizzes}.
    With an exam bank: earned by the exam pass, or the old way before the exam went live (live_at, from live_times;
    None: no stored moment, so the exam counts as live and no old-way certificate is kept)."""
    if not bank(course):
        return {**old, "rule": "lessons"}
    out = {**old, "rule": "exam", "passMark": X.PASS_MARK}
    kept = (
        bool(old.get("earned")) and isinstance(old.get("at"), datetime) and live_at is not None and old["at"] < live_at
    )
    if cert:
        out.update({"earned": True, "at": cert["issued_at"], "code": cert["_id"], "verifyUrl": verify_url(cert["_id"]),
                    "percent": cert.get("percent")})  # fmt: skip
    elif kept:
        out["earned"] = True  # earned the old way before the exam: stays valid
    else:
        out.update({"earned": False, "at": None})
    return out


# ---------- the exam ----------


async def _attempts(db, uid: str, course: str) -> list[dict[str, Any]]:
    rows = [d async for d in db[COURSE_EXAM_ATTEMPTS].find({"user_id": uid, "course": course})]
    return sorted(rows, key=lambda d: d.get("n") or 0)


def _bank_or_404(course: str) -> dict[str, Any]:
    b = bank(course)
    if not b:
        raise ApiError(404, "not_found", "This course has no exam yet.")
    return b


# ---------- the lock: the exam opens only after every chapter is complete ----------


def _chapter_of(course: str, lesson: str) -> str:
    """sql-3-2 -> sql-ch3 (the chapter ids of course.json and catalog.QUIZZES). PR CM3: the chapter a lesson sits in
    comes from the catalog (sql-1-7, CASE basics, is in sql-ch2), never from the digits of its id."""
    return C.chapter_id(lesson)


# PLAN PY: chapters with no grand assignment (Python chapter 0, Before you code, has no Python)
# (and JavaScript chapter 0, the same; the Prompt engineering course has no grand assignments at all)
# (nor has the GenAI engineering course, chapters 1 to 11, nor the Agentic AI course, chapters 1 to 9,
# nor the AI product management course, chapters 1 to 9, nor the Data analysis course, chapters 1 to 7,
# nor the Statistics course, chapters 1 to 8, nor the Power BI course, chapters 1 to 6)
NO_GRAND = frozenset({"py-ch0", "js-ch0", *(f"pe-ch{n}" for n in range(1, 11)), *(f"ge-ch{n}" for n in range(1, 12))})
NO_GRAND = NO_GRAND | {f"ag-ch{n}" for n in range(1, 10)} | {f"pm-ch{n}" for n in range(1, 10)}
NO_GRAND = NO_GRAND | {f"da-ch{n}" for n in range(1, 8)} | {f"st-ch{n}" for n in range(1, 9)}
NO_GRAND = NO_GRAND | {f"pb-ch{n}" for n in range(1, 7)}
NO_GRAND = NO_GRAND | {f"excel-ch{n}" for n in range(1, 19)}  # nor the Excel course, chapters 1 to 18
NO_GRAND = NO_GRAND | {f"aptitude-ch{n}" for n in range(1, 23)}  # nor the Aptitude course, chapters 1 to 22 (PR APT-L)
NO_GRAND = NO_GRAND | {f"ml-ch{n}" for n in range(1, 21)}  # nor the Machine learning course, chapters 1 to 20
NO_GRAND = NO_GRAND | {f"dl-ch{n}" for n in range(1, 18)}  # nor the Deep learning course, chapters 1 to 17
NO_GRAND = NO_GRAND | {f"nl-ch{n}" for n in range(1, 10)}  # nor the NLP course, chapters 1 to 9
NO_GRAND = NO_GRAND | {f"mlops-ch{n}" for n in range(1, 11)}  # nor the MLOps course, chapters 1 to 10


def chapter_items(
    course: str, hidden: set[str] | frozenset[str] = frozenset()
) -> list[tuple[str, list[dict[str, Any]]]]:
    """The course's chapters in order, each with what completes it, in course order: its lessons (a hidden lesson is
    not asked), then its grand assignment (where it has one), then its chapter quiz (where it has an answer key).
    -> [(chapter, [{kind, id, chapter, path, title}])]."""
    base = f"/me/courses/{course}"
    chapters: dict[str, list[dict[str, Any]]] = {}
    # PLAN DSA-BEGINNER: the DSA course asks every planned lesson (one not written yet keeps its chapter open), so the
    # exam opens only once the whole course is in and done; the other courses ask their live lessons
    # (PLAN PY: the Python course the same way)
    code = C.CODE_CHAPTERS.get(course)
    lessons = [x for ids in code.values() for x in ids] if code else C.LESSONS.get(course, ())
    for lesson in lessons:
        ch = _chapter_of(course, lesson)
        items = chapters.setdefault(ch, [])
        if lesson not in hidden:
            items.append({"kind": "lesson", "id": lesson, "chapter": ch, "path": f"{base}/{lesson}", "title": None})
    quizzes = C.QUIZZES.get(course, {})
    for ch, items in chapters.items():
        g = grand_task(ch)
        if g and g.get("course") == course:
            items.append({"kind": "grand", "id": ch, "chapter": ch, "path": f"{base}/grand/{ch}", "title": g["title"]})
        elif code and ch not in NO_GRAND:
            # a code course chapter's grand assignment (codecourse.py), asked even before it is written
            items.append({"kind": "grand", "id": ch, "chapter": ch, "path": f"{base}/grand/{ch}", "title": None})
        q = quizzes.get(ch)
        if q and C.quiz_key(q):
            items.append({"kind": "quiz", "id": q, "chapter": ch, "path": base, "title": None})
    return sorted(chapters.items(), key=lambda kv: int(kv[0].rsplit("ch", 1)[-1]))


async def chapter_progress(db, uid: str, course: str) -> dict[str, Any]:
    """{chapters_done, chapters_total, complete, next}: a chapter is complete when every lesson is finished (SCF-3,
    app/lessons/finished.py: the SQL course's strict rule, every part really done), its grand assignment passed and its chapter quiz
    passed. next: the first unfinished item in course order ({kind: lesson | grand | quiz, id, chapter, path, title};
    title is null for a lesson or quiz: the page names it from course.json), or None."""
    hidden = await O.hidden_ids(db)
    from app.lessons import finished as F  # SCF-3: the SQL course's strict rule, the others their records

    lessons = set(await F.finished_map(db, uid))
    quizzes = {d["quiz"] async for d in db[COURSE_QUIZZES].find({"user_id": uid}) if d.get("passed")}
    grands = {d["chapter"] async for d in db[GRAND_ASSIGNMENTS].find({"user_id": uid}) if d.get("passed")}
    if course in C.CODE_CHAPTERS:
        # PLAN DSA-BEGINNER, PLAN PY: a passed quick check skips its chapter (DSA 1, Python 0), its grand and quiz too
        from app.lessons.codecourse import check_passed, course_module

        D = course_module(course).COURSE_MODE
        # (a course with no quick check, Prompt engineering, skips nothing)
        if D.quick_check and check_passed(await db[LESSON_STEPS].find_one({"_id": f"{uid}:{D.quick_check}"})):
            grands.add(D.skip_chapter)
            if q := C.QUIZZES.get(course, {}).get(D.skip_chapter):
                quizzes.add(q)
    have = {"lesson": lessons, "quiz": quizzes, "grand": grands}
    done, nxt = 0, None
    chapters = chapter_items(course, hidden)
    for _ch, items in chapters:
        left = [x for x in items if x["id"] not in have[x["kind"]]]
        done += not left
        nxt = nxt or (left[0] if left else None)
    return {"chapters_done": done, "chapters_total": len(chapters), "complete": done == len(chapters), "next": nxt}


async def _issue(db, uid: str, course: str, a: dict[str, Any], t: datetime) -> dict[str, Any]:
    have = await db[COURSE_CERTIFICATES].find_one({"user_id": uid, "course": course})
    if have:
        return have
    for _ in range(5):
        doc = {"_id": new_code(), "user_id": uid, "course": course, "issued_at": t, "percent": a["score"]["percent"],
               "attempt": a["n"], "created_at": t}  # fmt: skip
        try:
            await db[COURSE_CERTIFICATES].insert_one(doc)
            return doc
        except DuplicateKeyError:
            have = await db[COURSE_CERTIFICATES].find_one({"user_id": uid, "course": course})
            if have:
                return have
    raise ApiError(503, "try_again", "Please try again.")


async def _finish(db, uid: str, b: dict[str, Any], a: dict[str, Any], *, auto: bool) -> dict[str, Any]:
    """Marks an open try and closes it (once: a second caller gets the first result)."""
    t = now()
    by_id = {q["id"]: q for q in b["questions"]}
    answers = a.get("answers") or {}
    practical: dict[str, bool] = {}
    for qid in a["paper"]:
        q = by_id.get(qid)
        sql = answers.get(qid)
        if q and q["type"] == "practical" and isinstance(sql, str) and sql.strip():
            try:
                practical[qid] = (await asyncio.to_thread(X.run_task, q, sql))["passed"]
            except J.SqlBusy as e:
                raise ApiError(
                    503, "judge_busy", "The exam checker is busy. Your answers are saved: submit again in a moment."
                ) from e
    m = X.mark(b, a["paper"], answers, practical)
    end = min(t, a["deadline"]) if auto else t
    score = {k: m[k] for k in ("earned", "total", "percent", "passed")}
    r = await db[COURSE_EXAM_ATTEMPTS].update_one(
        {"_id": a["_id"], "submitted_at": None},
        {"$set": {"submitted_at": end, "auto": auto, "score": score, "passed": m["passed"], "right": m["right"],
                  "chapters": m["chapters"], "revise": m["revise"], "updated_at": t}},
    )  # fmt: skip
    done = await db[COURSE_EXAM_ATTEMPTS].find_one({"_id": a["_id"]}) or a
    if r.matched_count and m["passed"]:
        await _issue(db, uid, a["course"], done, t)
        await points.on_exam(db, uid, a["course"], t)  # once per course ever, never raises
    return done


async def _settle(db, uid: str, course: str) -> list[dict[str, Any]]:
    """My tries, after submitting one that ran past its deadline."""
    rows = await _attempts(db, uid, course)
    t = now()
    out = []
    for a in rows:
        if not a.get("submitted_at") and X.too_late(t, a["deadline"]):
            b = bank(course)
            a = await _finish(db, uid, b, a, auto=True) if b else a
        out.append(a)
    return out


def _result(a: dict[str, Any]) -> dict[str, Any]:
    s = a.get("score") or {}
    return {"n": a["n"], "percent": s.get("percent", 0), "passed": bool(s.get("passed")), "earned": s.get("earned", 0),
            "total": s.get("total", 0), "auto": bool(a.get("auto")), "startedAt": ms(a.get("started_at")),
            "submittedAt": ms(a.get("submitted_at")), "chapters": a.get("chapters") or {}, "revise": a.get("revise") or []}  # fmt: skip


async def _summary(db, uid: str, course: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    b = bank(course) or {}
    s = b.get("settings") or {}
    nt = X.next_try(rows, now())
    done = [a for a in rows if a.get("submitted_at")]
    cert = await db[COURSE_CERTIFICATES].find_one({"user_id": uid, "course": course})
    lock = await _lock(db, uid, course, rows)
    can, why = nt["can"], nt["why"]
    if lock["locked"] and why in ("", "wait"):
        can, why = False, "locked"
    return {**lock, "course": course, "title": b.get("title", course), "minutes": s.get("minutes"), "count": s.get("count"),
            "practicalMarks": s.get("practicalMarks", 1), "passMark": X.PASS_MARK, "tries": X.TRIES, "used": nt["used"],
            "left": nt["left"], "canStart": can, "why": why, "nextAt": ms(nt["nextAt"]),
            "waitHours": int(X.WAIT.total_seconds() // 3600), "passed": any(a.get("passed") for a in rows),
            "best": max((a["score"]["percent"] for a in done if a.get("score")), default=None),
            "last": _result(done[-1]) if done else None, "results": [_result(a) for a in done],
            "certificate": {"code": cert["_id"], "verifyUrl": verify_url(cert["_id"]), "at": ms(cert["issued_at"]),
                            "percent": cert.get("percent")} if cert else None}  # fmt: skip


async def _lock(db, uid: str, course: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """{locked, chapters_done, chapters_total, next}: locked until every chapter is complete (chapter_progress). Never
    locked once passed (the result and the certificate stay) or while a try is open (it was started when allowed)."""
    p = await chapter_progress(db, uid, course)
    settled = any(a.get("passed") for a in rows) or any(not a.get("submitted_at") for a in rows)
    return {"locked": not p["complete"] and not settled, "chapters_done": p["chapters_done"],
            "chapters_total": p["chapters_total"], "next": p["next"]}  # fmt: skip


def _paper(b: dict[str, Any], a: dict[str, Any]) -> dict[str, Any]:
    by_id = {q["id"]: q for q in b["questions"]}
    return {"n": a["n"], "startedAt": ms(a["started_at"]), "deadline": ms(a["deadline"]), "serverNow": ms(now()),
            "questions": [X.question_view(by_id[i]) for i in a["paper"] if i in by_id], "answers": a.get("answers") or {}}  # fmt: skip


async def _view(db, uid: str, course: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    out = await _summary(db, uid, course, rows)
    live = next((a for a in rows if not a.get("submitted_at")), None)
    out["paper"] = _paper(bank(course), live) if live else None
    return out


@me.get("")
async def my_exams(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    return {"exams": {c: await _summary(db, uid, c, await _settle(db, uid, c)) for c in exam_courses()}}


@me.get("/{course}")
async def my_exam(course: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    _bank_or_404(course)
    uid = auth.user.id
    return await _view(db, uid, course, await _settle(db, uid, course))


@me.post("/{course}/start")
async def start(course: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    b = _bank_or_404(course)
    uid, t = auth.user.id, now()
    rows = await _settle(db, uid, course)
    nt = X.next_try(rows, t)
    if nt["why"] == "open":
        return await _view(db, uid, course, rows)  # a second Start (two tabs): the same try
    if nt["why"] in ("passed", "no_tries"):
        msg = {"passed": "You passed this exam already.", "no_tries": f"You have used all {X.TRIES} tries."}[nt["why"]]
        raise ApiError(409, nt["why"], msg, extra={"nextAt": None})
    lock = await _lock(db, uid, course, rows)
    if lock["locked"]:  # the server's check, not only the page's: every chapter complete first
        raise ApiError(403, "exam_locked", "Locked: finish all chapters to open the exam.",
                       extra={k: lock[k] for k in ("chapters_done", "chapters_total", "next")})  # fmt: skip
    if not nt["can"]:
        raise ApiError(
            409, "wait", "Your next try opens 24 hours after the last one.", extra={"nextAt": ms(nt["nextAt"])}
        )
    n = len(rows) + 1
    used = Counter(q for a in rows for q in a.get("paper") or [])
    seed = secrets.token_hex(8)
    doc = {"_id": f"{uid}:{course}:{n}", "user_id": uid, "course": course, "n": n, "seed": seed,
           "paper": X.pick_paper(b, seed, used), "answers": {}, "started_at": t,
           "deadline": X.deadline(t, int(b["settings"]["minutes"])), "submitted_at": None, "created_at": t, "updated_at": t}  # fmt: skip
    try:
        await db[COURSE_EXAM_ATTEMPTS].insert_one(doc)
    except DuplicateKeyError:
        pass  # a second Start at the same moment: the first one's try
    return await _view(db, uid, course, await _attempts(db, uid, course))


class AnswerIn(CamelModel):
    id: str = Field(min_length=1, max_length=80)
    choice: int | None = Field(None, ge=0, le=9)
    sql: str | None = Field(None, max_length=X.MAX_ANSWER)


async def _open(db, uid: str, course: str) -> dict[str, Any]:
    a = await db[COURSE_EXAM_ATTEMPTS].find_one({"user_id": uid, "course": course, "submitted_at": None})
    if not a:
        raise ApiError(409, "not_open", "Start a try first.")
    return a


@me.put("/{course}/answers")
async def answer(course: str, body: AnswerIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    b = _bank_or_404(course)
    uid, t = auth.user.id, now()
    a = await _open(db, uid, course)
    if X.too_late(t, a["deadline"]):
        await _finish(db, uid, b, a, auto=True)
        raise ApiError(409, "time_up", "Time is up. Your try was submitted with the answers saved before the end.")
    if body.id not in a["paper"]:
        raise ApiError(422, "not_in_paper", "This question is not in your paper.")
    q = next(x for x in b["questions"] if x["id"] == body.id)
    if q["type"] == "mcq":
        if body.choice is None or body.choice >= len(q["options"]):
            raise ApiError(422, "bad_choice", "Pick one of the options.")
        value: Any = body.choice
    else:
        if body.sql is None:
            raise ApiError(422, "bad_sql", "Send your query.")
        value = body.sql
    await db[COURSE_EXAM_ATTEMPTS].update_one({"_id": a["_id"], "submitted_at": None},
                                              {"$set": {f"answers.{body.id}": value, "updated_at": t}})  # fmt: skip
    return {"saved": True, "id": body.id, "serverNow": ms(t), "deadline": ms(a["deadline"])}


@me.post("/{course}/submit")
async def submit(course: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    b = _bank_or_404(course)
    uid = auth.user.id
    a = await _open(db, uid, course)
    await _finish(db, uid, b, a, auto=X.too_late(now(), a["deadline"]))
    return await _view(db, uid, course, await _attempts(db, uid, course))


# ---------- grand assignments ----------


def _task_or_404(chapter: str) -> dict[str, Any]:
    g = grand_task(chapter)
    if not g:
        raise ApiError(404, "not_found", "This chapter has no grand assignment yet.")
    return g


def _mine(doc: dict[str, Any] | None) -> dict[str, Any]:
    d = doc or {}
    return {"passed": bool(d.get("passed")), "tries": int(d.get("tries") or 0), "results": list(d.get("results") or []),
            "sql": d.get("sql"), "passedAt": ms(d.get("passed_at"))}  # fmt: skip


@grand.get("")
async def my_grand(auth: CustomerAuth, db: DB, course: str = "") -> dict[str, Any]:
    uid = auth.user.id
    mine = {d["chapter"]: d async for d in db[GRAND_ASSIGNMENTS].find({"user_id": uid})}
    out = {}
    for ch, g in (_tests().get("grand") or {}).items():
        if course and g["course"] != course:
            continue
        m = _mine(mine.get(ch))
        out[ch] = {"title": g["title"], "course": g["course"], "passed": m["passed"], "tries": m["tries"]}
    for cc in C.CODE_CHAPTERS:  # PLAN DSA-BEGINNER, PLAN PY: the code courses' grand assignments (codecourse.py)
        if course not in ("", cc):
            continue
        for ch in C.code_keys(cc).get("grand") or {}:
            m = _mine(mine.get(ch))
            out[ch] = {"title": None, "course": cc, "passed": m["passed"], "tries": m["tries"]}
    return {"chapters": out, "pointsPerTask": P.GRAND}


@grand.get("/{chapter}")
async def grand_one(chapter: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    g = _task_or_404(chapter)
    doc = await db[GRAND_ASSIGNMENTS].find_one({"_id": f"{auth.user.id}:{chapter}"})
    return {"chapter": chapter, "course": g["course"], "title": g["title"], "prompt": g["prompt"], "engine": g["engine"],
            "tables": g["tables"], "starter": g.get("starter") or "", "checks": [c["label"] for c in g["checks"]],
            "points": P.GRAND, "mine": _mine(doc)}  # fmt: skip


class GrandIn(CamelModel):
    sql: str = Field(min_length=1, max_length=X.MAX_ANSWER)


@grand.post("/{chapter}/check")
async def grand_check(chapter: str, body: GrandIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    g = _task_or_404(chapter)
    uid, t = auth.user.id, now()
    key = f"grand-check:{uid}"
    await rate_limit.check(db, key, CHECK_RULES, "Too many checks. Please wait a minute.")
    await rate_limit.record(db, key)
    try:
        r = await asyncio.to_thread(X.run_task, g, body.sql)
    except J.SqlBusy as e:
        raise ApiError(503, "judge_busy", "The checker is busy. Please try again in a moment.") from e
    _id = f"{uid}:{chapter}"
    before = await db[GRAND_ASSIGNMENTS].find_one({"_id": _id}) or {}
    upd: dict[str, Any] = {
        "$set": {"updated_at": t, "sql": body.sql, "results": [x["pass"] for x in r["results"]]},
        "$inc": {"tries": 1},
        "$setOnInsert": {"user_id": uid, "course": g["course"], "chapter": chapter, "created_at": t},
    }
    first = r["passed"] and not before.get("passed")
    if first:
        upd["$set"].update({"passed": True, "passed_at": t})
    await db[GRAND_ASSIGNMENTS].update_one({"_id": _id}, upd, upsert=True)
    got = await points.on_grand(db, uid, chapter, t) if r["passed"] else 0  # once per chapter ever, never raises
    return {**r, "first": bool(first), "points": got}


# ---------- the public check (app/seek/programs.py /api/public/certificates/{code}) ----------


async def verify(db, code: str) -> dict[str, Any] | None:
    """A course certificate by its verify code, for the public page; None when there is none (or the account is gone)."""
    c = await db[COURSE_CERTIFICATES].find_one({"_id": (code or "").upper()})
    if not c:
        return None
    u = await db[USERS].find_one({"_id": c["user_id"]}, {"name": 1, "deleted_at": 1}) or {}
    if not u or u.get("deleted_at"):
        return None
    from app.roleprograms import rules as RP

    if RP.is_program_plan(c["course"]):  # a role certificate (app/roleprograms): every course and the capstone done
        p = RP.program(c["course"][len(RP.PLAN_PREFIX) :]) or {"name": c["course"]}
        return {"kind": "program", "number": c["_id"], "name": u.get("name", ""), "title": f"{p['name']} program",
                "date": c["issued_at"].astimezone(IST).strftime("%-d %b %Y"), "verifyUrl": verify_url(c["_id"])}  # fmt: skip
    b = bank(c["course"]) or {}
    return {"kind": "course", "number": c["_id"], "name": u.get("name", ""), "title": b.get("title", c["course"]),
            "course": c["course"], "percent": c.get("percent"), "passMark": X.PASS_MARK,
            "date": c["issued_at"].astimezone(IST).strftime("%-d %b %Y"), "verifyUrl": verify_url(c["_id"])}  # fmt: skip
