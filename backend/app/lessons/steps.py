"""nm7 Courses, the 6-step lesson (PR L1): which steps of a lesson I have done, and My notes per lesson.

Every lesson shows 6 steps: Watch (its video, only when it has one), Understand (Step through), Cheat sheet, Quiz (5
questions), Practise (Try it and the lesson's practice problems) and Assignment (1 task, auto-checked). Cheat sheet,
Quiz and Assignment come from the frontend's lesson extras files; the server knows which lessons have them, the Quiz's
right options and the Assignment's number of checks from lesson_extras.json (written by scripts/lesson_extras.py; a
test keeps it in step with the files). A step a lesson does not have ("Coming soon", or Watch without a video) does not
count. A lesson is complete only when every step it has is done: POST /api/me/lessons/{lesson}/done
(app/lessons/router.py) checks Practise (a practice problem solved, the old rule) and the Cheat sheet, Quiz and
Assignment records here. Watch and Understand are recorded but cannot be checked by a server (like a video watched).

Watch of an uploaded video (Plan SQL-COURSE-FIX A2; Admin -> Courses -> SQL -> Lesson videos, app/courses/videos.py):
the lesson has the Watch step once an admin uploaded its video, and the course mode player sends how much of it the
student really watched (seconds of normal play, seeks and jumps not counted), about every 15 s and on pause and end:
  POST .../steps/watch {watchedS, durationS, complete}
watched seconds only grow (the most sent is kept, never more than the video's length) and never faster than the
clock allows since the last save (WATCH_RATE times the seconds passed plus WATCH_GRACE: playing at 2x is fine, a jump
to the end is not; what was held back counts on a later save). The length is the uploaded file's (course_videos
duration_s), else the one the player read. pct = watched / length, in whole per cent. The step is done (steps has
"watch") when the student completes it (complete: true, from Mark as complete or the video ending) with pct of at
least WATCH_DONE; a complete below that is only progress. A Watch recorded done stays done. The state carries
watch: {watchedS, durationS, pct, done} (null before any) so a reload continues the count and the course progress can
read it. A Watch with a video from lesson extras keeps the old rule ({} marks it done).

Existing progress is kept: a lesson with a lesson_progress record stays complete whatever steps were added later (that
is worked out on read; nothing is rewritten), and its 5 points are never given again (points.on_lesson, once per lesson
ever). Steps give no points of their own.

  GET  /api/me/lessons/{lesson}/state            {steps: [done step names], applicable: [the steps it has],
                                                 quiz: {best, tries, last} | null, assignment: {passed, results,
                                                 tries} | null, note: {text, updatedAt} | null, watch:
                                                 {watchedS, durationS, pct, done} | null}
  POST /api/me/lessons/{lesson}/steps/{step}     record a step. watch, understand, cheatsheet: {}. quiz: {answers: [5
                                                 option indices]}, marked here against the key; done only at full
                                                 marks (PR L7; a quiz recorded done before stays done). Every attempt
                                                 is kept (attempts: the last 20, each {at, right, total, results}), with
                                                 best and last. practise:
                                                 {} and a practice problem must be solved (409 practice_first).
                                                 assignment: {results: [bool per check]}, judged in the browser by the
                                                 same engine as Try it and the SQL practice judge; done when every check
                                                 passed. A step the lesson does not have: 409 no_step. Plan SQLP: a SQL
                                                 course lesson's one assignment is a course question, marked and
                                                 recorded by app/lessons/sqlcourse.py: 409 marked_on_server here.
                                                 -> the state, plus {marked: {results, right, total}} for a quiz
  PUT  /api/me/lessons/{lesson}/note {text}      My notes on the lesson (up to 4000 characters; empty deletes them)
  GET  /api/me/lessons/notes                     {notes: [{lesson, course, text, updatedAt}]}, newest first
                                                 (listed on My progress)

Plan SQL-COURSE-FIX (A1, E16): in the SQL course every part is done only from its own real completion, worked out on
read by real_steps (the same rules the one-off scripts/recompute_course_parts.py applies to the stored records):
MCQ practice (quiz) only with a full-marks attempt (best == the number of questions), Coding practice (practise)
only with every course practice question solved and the Assignment only with its course question passed (both
recorded by app/lessons/sqlcourse.py), the Video (watch) only with watch.pct >= WATCH_DONE (the Watch of an uploaded
video above: real play time, not seeking; a lesson without an uploaded video has no Watch step and the course mode
counts its Video item from Understand, the step-through read). Cheat sheet and the readings stay as recorded
(the course mode offers Mark as complete only after the reading is scrolled to the end). SCF-3: a SQL course lesson
counts as finished on every page only when all its parts are done by these rules (app/lessons/finished.py); its
lesson_progress record is never changed (its 5 points, the streak, the old-way certificate stay). The SQL course
MCQ's right options and explanations reach the browser only in quiz.reveal: after a full-marks attempt or after
REVEAL_AFTER attempts (the course mode's build leaves them out of the lesson files).

Owner only. DPDP: lesson_steps (with the quiz attempts) and lesson_notes are in the retention schedule (3 years after
the last change, the owner can choose 90 days to 5 years), erased with the account (app/me/erase.py) and in Download
my data (app/hire/vetting/trust.py). Notes are never shown to anyone else, colleges included.
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import DB, LESSON_NOTES, LESSON_STEPS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.lessons import catalog as C
from app.lessons import overrides as O
from app.me.service import ms
from app.trust import retention as R

me = APIRouter(prefix="/api/me/lessons", tags=["job seekers"])

# PR L6-SQL: topic (the chapter's topic intro, read on its first lesson) and intro (the lesson intro card) come first,
# only for the lessons that have them (lesson_extras.json "topic" and "intro"). Like Watch and Understand they are
# recorded here, not checked by POST /done (reading cannot be checked by a server); the lesson page counts them.
STEPS = ("topic", "intro", "watch", "understand", "cheatsheet", "quiz", "practise", "assignment")
NOTE_MAX = 4000
WATCH_DONE = 90  # per cent of an uploaded video really watched before its Watch step can be done
WATCH_RATE = 2.1  # watched seconds may grow at most this much per second of clock between saves (2x speed and slack)
WATCH_GRACE = 30.0  # plus this many seconds (the first save, timers that fire late)
ATTEMPTS_KEPT = 20  # PR L7: a lesson quiz keeps my last 20 attempts (score and right or wrong per question)
REVEAL_AFTER = 3  # SQL course MCQ: the right options and explanations after a pass or this many attempts (E16)
# the course-mode courses whose parts count only from their own real completion (A1)
STRICT = ("sql", "dsa", "py", "js", "pe", "ge", "ag", "pm", "da", "st", "pb", "ml", "dl", "nl", "mlops")
# PR EXCEL-L and PR APT-L: the Excel and Aptitude courses are in course mode but not STRICT (a lesson finished on the
# old rule, its lesson_progress record and the steps it saved, stays as it was, and an old Aptitude lesson's Practise
# is still one of its 3 Placement aptitude questions answered right); an upgraded lesson's Practise is still recorded
# only by its course questions (app/lessons/excelcourse.py, app/lessons/aptitudecourse.py), like the STRICT courses'
MARKED_PRACTISE = ("excel", "aptitude")

R.register(R.DataType("course_steps", "Courses: the lesson steps you did (quiz attempts and scores, assignment checks, "
                      "SQL course coding question submissions, how much of each SQL course video you watched)",
                      1095, 90, 1825, LESSON_STEPS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip
R.register(R.DataType("course_notes", "Courses: My notes on each lesson",
                      1095, 90, 1825, LESSON_NOTES, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip


@lru_cache(maxsize=1)
def _extras() -> dict[str, dict[str, Any]]:
    return json.loads(Path(__file__).with_name("lesson_extras.json").read_text(encoding="utf-8"))["lessons"]


def extras_of(lesson: str) -> dict[str, Any]:
    return _extras().get(lesson, {})


def applicable(lesson: str) -> list[str]:
    """The steps this lesson has, in order: Topic and Intro when it has them (PR L6-SQL); Understand and Practise
    always; Watch with a video; Cheat sheet, Quiz and Assignment with their extras."""
    x = extras_of(lesson)
    has = {"topic": bool(x.get("topic")), "intro": bool(x.get("intro")),
           "watch": bool(x.get("video")), "understand": True, "cheatsheet": bool(x.get("cheatSheet")),
           "quiz": bool(x.get("quiz")), "practise": True,
           "assignment": bool(x.get("checks")) or bool(x.get("courseAssignment"))}  # fmt: skip
    return [k for k in STEPS if has[k]]


# the steps POST /done checks here before a lesson completes (Practise is checked there, as before)
CHECKED = ("cheatsheet", "quiz", "assignment")


async def missing_steps(db, uid: str, lesson: str) -> list[str]:
    """The checked steps this lesson has that are not done yet (empty: it may complete)."""
    need = [k for k in applicable(lesson) if k in CHECKED]
    if not need:
        return []
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{C.stored_id(lesson)}"}) or {}
    done = doc.get("steps") or {}
    return [k for k in need if k not in done]


async def uploaded_video(db, lesson: str) -> dict[str, Any] | None:
    """The lesson's video an admin uploaded (course_videos), or None."""
    from app.courses.videos import video_of

    course = C.course_of(lesson)
    return await video_of(db, course, lesson) if course else None


async def applicable_live(db, lesson: str) -> list[str]:
    """applicable(), with Watch also for a lesson whose video an admin uploaded."""
    have = applicable(lesson)
    if "watch" not in have and await uploaded_video(db, lesson):
        have = [k for k in STEPS if k in have or k == "watch"]
    return have


def watch_view(w: dict[str, Any] | None, done: bool) -> dict[str, Any] | None:
    if not w:
        return None
    return {"watchedS": round(float(w.get("watched_s") or 0), 1), "durationS": w.get("duration_s"),
            "pct": int(w.get("pct") or 0), "done": done}  # fmt: skip


def quiz_full(quiz: dict[str, Any] | None, total: int) -> bool:
    """A full-marks attempt is on record (best is the highest score ever, kept since the quiz was first marked)."""
    q = quiz or {}
    full = any(int(a.get("right") or 0) >= total for a in q.get("attempts") or [])
    return total > 0 and (int(q.get("best") or 0) >= total or full)


def lesson_of(doc: dict[str, Any] | None) -> str:
    return C.public_id((doc or {}).get("lesson") or "")


def real_steps(doc: dict[str, Any] | None, lesson: str | None = None) -> dict[str, Any]:
    """{step: when} of the steps that really count (Plan SQL-COURSE-FIX A1). Other courses: the record as it is. The
    SQL course: a step written by an older rule without its own completion is left out (see the module notes)."""
    d = doc or {}
    steps = dict(d.get("steps") or {})
    lesson = lesson or lesson_of(d)
    course = C.course_of(lesson)
    if course not in STRICT:
        return steps
    from app.lessons import sqlcourse  # it imports this module
    from app.lessons.codecourse import course_module

    # PLAN DSA-BEGINNER, PLAN PY: the same rules, with the code course problems (dsacourse.py, pycourse.py)
    Q = course_module(course) or sqlcourse

    if "quiz" in steps and not quiz_full(d.get("quiz"), len(extras_of(lesson).get("quiz") or [])):
        del steps["quiz"]
    k = Q.lesson_keys(lesson)
    if k:
        qs = d.get("course_questions") or {}

        def solved(ids: list[str]) -> bool:
            return bool(ids) and all((qs.get(i) or {}).get("solved") for i in ids)

        if "practise" in steps and not solved(k["practice"]):
            del steps["practise"]
        # a browser-checked extras Assignment (none in the SQL course since Plan SQLP) counts when it passed
        own = bool((d.get("assignment") or {}).get("passed")) if extras_of(lesson).get("checks") else False
        if "assignment" in steps and not own and not solved([k["assignment"]] if k["assignment"] else []):
            del steps["assignment"]
    if "watch" in steps and float((d.get("watch") or {}).get("pct") or 0) < WATCH_DONE:
        del steps["watch"]
    return steps


def reveal(doc: dict[str, Any] | None, lesson: str) -> dict[str, Any] | None:
    """The SQL course MCQ's right options and explanations, once they may be shown (a pass, or REVEAL_AFTER
    attempts); None before, and for a lesson whose explanations the server does not have."""
    x = extras_of(lesson)
    why = x.get("quizWhy")
    q = (doc or {}).get("quiz") or {}
    if not why or not q:
        return None
    if not quiz_full(q, len(x["quiz"])) and int(q.get("tries") or 0) < REVEAL_AFTER:
        return None
    return {"key": list(x["quiz"]), "why": list(why)}


def view(doc: dict[str, Any] | None) -> dict[str, Any]:
    d = doc or {}
    q, a = d.get("quiz") or {}, d.get("assignment") or {}
    attempts = [
        {"at": ms(a.get("at")), "right": int(a.get("right") or 0), "total": int(a.get("total") or 0),
         "results": [bool(x) for x in a.get("results") or []]}
        for a in q.get("attempts") or []
    ]  # fmt: skip
    quiz = {"best": int(q.get("best") or 0), "tries": int(q.get("tries") or 0), "last": list(q.get("last") or []),
            "attempts": attempts}  # fmt: skip
    shown = reveal(d, lesson_of(d)) if q else None
    if shown:
        quiz["reveal"] = shown
    work = {"passed": bool(a.get("passed")), "results": list(a.get("results") or []), "tries": int(a.get("tries") or 0)}
    real = real_steps(d)
    return {
        "steps": [k for k in STEPS if k in real],
        "quiz": quiz if q else None,
        "assignment": work if a else None,
        "watch": watch_view(d.get("watch"), "watch" in real),
    }


# what real_steps reads of each record, without the course question submissions (their SQL) and the quiz answers
_SOLVED = {"$map": {"input": {"$objectToArray": {"$ifNull": ["$course_questions", {}]}}, "as": "q",
                    "in": {"k": "$$q.k", "v": {"solved": {"$ifNull": ["$$q.v.solved", False]}}}}}  # fmt: skip
SUMMARY = {"lesson": 1, "steps": 1, "quiz.best": 1, "quiz.tries": 1, "quiz.attempts.right": 1, "watch.pct": 1,
           "assignment.passed": 1, "course_questions": {"$arrayToObject": _SOLVED}}  # fmt: skip


async def steps_map(db, uid: str) -> dict[str, list[str]]:
    """{lesson: [steps done]} for every lesson I have started (the course page's step dots and the course mode's
    Done marks: the real steps, A1)."""
    rows = await db[LESSON_STEPS].aggregate([{"$match": {"user_id": uid}}, {"$project": SUMMARY}])
    return {C.public_id(d["lesson"]): view(d)["steps"] async for d in rows}


async def _live(db, lesson: str) -> str:
    course = C.course_of(lesson)
    if not course or lesson in await O.hidden_ids(db):
        raise ApiError(404, "not_found", "This lesson isn't here.")
    return course


def note_view(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    return {"text": doc.get("text") or "", "updatedAt": ms(doc.get("updated_at"))} if doc else None


@me.get("/notes")
async def my_notes(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    rows = [d async for d in db[LESSON_NOTES].find({"user_id": auth.user.id})]
    rows.sort(key=lambda d: d.get("updated_at") or 0, reverse=True)
    return {
        "notes": [{"lesson": C.public_id(d["lesson"]), "course": d.get("course"), **(note_view(d) or {})} for d in rows]
    }


@me.get("/{lesson}/state")
async def state(lesson: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    await _live(db, lesson)
    uid = auth.user.id
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{C.stored_id(lesson)}"})
    note = await db[LESSON_NOTES].find_one({"_id": f"{uid}:{C.stored_id(lesson)}"})
    return {**view(doc), "applicable": await applicable_live(db, lesson), "note": note_view(note)}


class StepIn(CamelModel):
    answers: list[int] | None = Field(None, max_length=20)  # quiz
    results: list[bool] | None = Field(None, max_length=50)  # assignment
    watched_s: float | None = Field(None, ge=0, le=6 * 3600)  # watch of an uploaded video: seconds really watched
    duration_s: float | None = Field(None, gt=0, le=6 * 3600)  # the length the player read
    complete: bool = False  # watch: Mark as complete, or the video ended


def watch_update(was: dict[str, Any], body: StepIn, video: dict[str, Any], t) -> tuple[dict[str, Any], bool]:
    """The new watch record ({watched_s, duration_s, pct, at}) and whether the Watch step is done now."""
    length = video.get("duration_s") or was.get("duration_s") or body.duration_s
    if not length:
        raise ApiError(422, "no_length", "The video's length is not known yet. Play it once and try again.")
    length = float(length)
    before = float(was.get("watched_s") or 0)
    sent = min(float(body.watched_s or 0), length)
    at = was.get("at")
    if at is not None and getattr(at, "tzinfo", None) is None and getattr(t, "tzinfo", None) is not None:
        at = at.replace(tzinfo=t.tzinfo)  # Mongo gives back naive UTC times
    passed = max(0.0, (t - at).total_seconds()) if at is not None else 0.0
    allowed = before + passed * WATCH_RATE + WATCH_GRACE
    watched = max(before, min(sent, allowed))
    pct = min(100, int(watched * 100 / length))
    return {"watched_s": round(watched, 1), "duration_s": round(length, 1), "pct": pct, "at": t}, (
        body.complete and pct >= WATCH_DONE
    )


@me.post("/{lesson}/steps/{step}")
async def save_step(lesson: str, step: str, body: StepIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    course = await _live(db, lesson)
    have = await applicable_live(db, lesson) if step == "watch" else applicable(lesson)
    if step not in STEPS or step not in have:
        raise ApiError(409, "no_step", "This lesson doesn't have that step yet.")
    uid, t = auth.user.id, now()
    _id = f"{uid}:{C.stored_id(lesson)}"  # PR L6-SQL: saved under the lesson's stored id (catalog.STORED)
    upd: dict[str, Any] = {
        "$set": {"updated_at": t},
        "$setOnInsert": {"user_id": uid, "course": course, "lesson": C.stored_id(lesson), "created_at": t},
    }
    done = True
    marked = None
    before = await db[LESSON_STEPS].find_one({"_id": _id}) or {}
    video = await uploaded_video(db, lesson) if step == "watch" else None
    if video:  # Plan SQL-COURSE-FIX A2: an uploaded video is done only once 90 per cent of it was really watched
        if body.watched_s is None:
            raise ApiError(422, "watched_needed", "Send how many seconds of the video were watched.")
        upd["$set"]["watch"], done = watch_update(before.get("watch") or {}, body, video, t)
    elif step == "quiz":
        key = extras_of(lesson)["quiz"]
        answers = body.answers or []
        if len(answers) != len(key):
            raise ApiError(422, "bad_answers", f"Send an answer for each of the {len(key)} questions.")
        results = [a == k for a, k in zip(answers, key, strict=True)]
        right = sum(results)
        marked = {"results": results, "right": right, "total": len(key)}
        done = right == len(key)  # PR L7: the Quiz part is done only at full marks
        upd["$set"]["quiz.last"] = results
        upd["$max"] = {"quiz.best": right}
        upd["$inc"] = {"quiz.tries": 1}
        attempt = {"at": t, "right": right, "total": len(key), "results": results}
        upd["$push"] = {"quiz.attempts": {"$each": [attempt], "$slice": -ATTEMPTS_KEPT}}
    elif step == "assignment":
        if not extras_of(lesson).get("checks"):  # Plan SQLP: a course question, marked and recorded by sqlcourse.py
            raise ApiError(409, "marked_on_server", "This assignment is marked when you submit it in the course.")
        n = int(extras_of(lesson)["checks"])
        results = body.results or []
        if len(results) != n:
            raise ApiError(422, "bad_results", f"Send a result for each of the {n} checks.")
        done = all(results)
        upd["$set"]["assignment.results"] = results
        upd["$inc"] = {"assignment.tries": 1}
        if done:
            upd["$set"]["assignment.passed"] = True
    elif step == "practise" and course in (*STRICT, *MARKED_PRACTISE) and _course_questions(lesson):
        # A1: a SQL course lesson's Coding practice is its course questions, recorded by sqlcourse.py when solved
        raise ApiError(409, "marked_on_server", "Coding practice is done when you solve its questions in the course.")
    elif step == "practise":
        from app.lessons.router import solved_practice  # the old rule, in one place

        if not await solved_practice(db, uid, lesson):
            raise ApiError(409, "practice_first", "Solve one of this lesson's practice problems first.")
    if done and step not in (before.get("steps") or {}):
        upd["$set"][f"steps.{step}"] = t  # the first time only: when it was done
    await db[LESSON_STEPS].update_one({"_id": _id}, upd, upsert=True)
    out = {**view(await db[LESSON_STEPS].find_one({"_id": _id})), "applicable": have}
    if marked:
        out["marked"] = marked
    return out


def _course_questions(lesson: str) -> bool:
    from app.lessons.codecourse import course_module

    D = course_module(C.course_of(lesson) or "")
    if D:
        return bool(D.lesson_keys(lesson))
    from app.lessons import sqlcourse as Q

    return bool(Q.lesson_keys(lesson))


class NoteIn(CamelModel):
    text: str = Field("", max_length=NOTE_MAX)


@me.put("/{lesson}/note")
async def save_note(lesson: str, body: NoteIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    course = await _live(db, lesson)
    uid, t = auth.user.id, now()
    _id = f"{uid}:{C.stored_id(lesson)}"
    text = body.text.strip()
    if not text:
        await db[LESSON_NOTES].delete_one({"_id": _id})
        return {"note": None}
    await db[LESSON_NOTES].update_one(
        {"_id": _id},
        {"$set": {"text": text, "updated_at": t},
         "$setOnInsert": {"user_id": uid, "course": course, "lesson": C.stored_id(lesson), "created_at": t}},
        upsert=True,
    )  # fmt: skip
    return {"note": note_view(await db[LESSON_NOTES].find_one({"_id": _id}))}
