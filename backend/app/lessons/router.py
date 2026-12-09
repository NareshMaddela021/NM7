"""nm7 Courses: my lesson progress (the lessons are frontend data; app/lessons/catalog.py knows the live ids).

  GET  /api/me/lessons                    {done: {lesson: ms}, courses: {course: {done, live, total, finished}},
                                          pointsPerLesson}
  GET  /api/me/lessons/overrides          what Admin -> Practice -> Courses lays over the lesson files
                                          (app/lessons/overrides.py): {hidden: [lesson], text: {lesson: {path: words}}}
                                          (no personal data; the same for everyone)
  POST /api/me/lessons/{lesson}/done {tries}   a lesson finished: Step through to the end and Try it right (the
                                          page decides, like any practice answer judged in the browser), then at
                                          least 1 of the lesson's 3 Practise problems solved: that is checked here
                                          (coding_progress solved for one of catalog.PRACTICE[lesson]; 409
                                          practice_first otherwise, the first time only). The first time
                                          gives 5 practice points (app/seek/points.py on_lesson: source "lesson",
                                          one award per lesson ever) and counts as an activity for the streak and the
                                          activity grid. Repeats save nothing new and give 0.
                                          -> {first, points, courses}. A hidden lesson is refused (404) like an
                                          unknown one; progress on it is kept.

Owner only: every read and write is the signed-in person's own. Free for every student.
DPDP: lesson_progress is in the retention schedule (3 years after the last change, the owner can choose 90 days to
5 years), erased with the account (app/me/erase.py) and in "Download my data" (app/hire/vetting/trust.py). Nothing
here is shown to anyone else (K3's coordinator view will read it only for a college's own students, with its rules).
"""

from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core.db import CODING_PROGRESS, DB, LESSON_PROGRESS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.lessons import catalog as C
from app.lessons import overrides as O
from app.me.service import ms
from app.seek import points
from app.seek import points_rules as P
from app.trust import retention as R

me = APIRouter(prefix="/api/me/lessons", tags=["job seekers"])

R.register(R.DataType("course_lessons", "Courses: the lessons you finished (when, and how many Try it runs it took)",
                      1095, 90, 1825, LESSON_PROGRESS, field="updated_at",
                      note="Deleted by the daily job 3 years after the last change, or with the account"))  # fmt: skip


async def done_map(db, uid: str) -> dict[str, Any]:
    return {d["lesson"]: d.get("done_at") async for d in db[LESSON_PROGRESS].find({"user_id": uid})}


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    done = await done_map(db, auth.user.id)
    return {"done": {k: ms(v) for k, v in done.items()}, "courses": C.progress(set(done)), "pointsPerLesson": P.LESSON}


@me.get("/overrides")
async def overrides(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return O.public(await O.all_overrides(db))


async def solved_practice(db, uid: str, lesson: str) -> bool:
    """At least one of the lesson's Practise problems is solved (the SQL problem page's accepted submit sets
    coding_progress.solved, app/seek/coding.py)."""
    ids = [f"{uid}:{pid}" for pid in C.PRACTICE.get(lesson, ())]
    if not ids:
        return False
    return await db[CODING_PROGRESS].find_one({"_id": {"$in": ids}, "solved": True}, {"_id": 1}) is not None


class DoneIn(CamelModel):
    tries: int = Field(0, ge=0, le=1000)  # Try it runs before the right one


@me.post("/{lesson}/done")
async def finish(lesson: str, body: DoneIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    course = C.course_of(lesson)
    if not course or lesson in await O.hidden_ids(db):
        raise ApiError(404, "not_found", "This lesson isn't here.")
    uid, t = auth.user.id, now()
    _id = f"{uid}:{lesson}"
    before = await db[LESSON_PROGRESS].find_one({"_id": _id}, {"_id": 1})
    if before is None and not await solved_practice(db, uid, lesson):
        raise ApiError(409, "practice_first", "Solve one of this lesson's 3 practice problems first.")
    await db[LESSON_PROGRESS].update_one(
        {"_id": _id},
        {
            "$set": {"updated_at": t},
            "$setOnInsert": {
                "user_id": uid,
                "course": course,
                "lesson": lesson,
                "done_at": t,
                "tries": body.tries,
                "created_at": t,
            },  # fmt: skip
        },
        upsert=True,
    )
    got = await points.on_lesson(db, uid, lesson, t)  # once per lesson ever, never raises
    done = await done_map(db, uid)
    return {"first": before is None, "points": got, "courses": C.progress(set(done))}
