"""Admin -> Practice -> Courses (nm7 Courses; "jobs" to read and to change, like Practice -> Contests; every change
is audit logged):

  GET /api/admin/lessons             every course with its live lessons in order: students who finished each lesson,
                                     the average Try it runs, the drop-off from the lesson before, hidden, edited
                                     fields, and the overrides themselves ({lesson: {hidden, text}})
  PUT /api/admin/lessons/{lesson} {hidden?, text?}
                                     hide or show a lesson, and edit its words: text is {path: words} for the paths in
                                     app/lessons/overrides.py TEXT_PATHS only (never the SQL, tables or expected rows);
                                     an empty value puts the file's words back. -> the lesson's override

The titles, steps and SQL come from the lesson files in the admin's browser (the preview); the server only knows the
live ids (app/lessons/catalog.py) and the counts. The counts are numbers over everyone, never a person's record.
"""

from typing import Any

from fastapi import APIRouter, Request

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core.db import DB, LESSON_OVERRIDES, LESSON_PROGRESS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.lessons import catalog as C
from app.lessons import overrides as O

admin = APIRouter(prefix="/api/admin/lessons", tags=["admin-lessons"])


async def counts(db) -> tuple[dict[str, dict[str, float]], dict[str, int]]:
    """({lesson: {done, tries (average)}}, {course: students with a lesson done})."""
    per: dict[str, dict[str, float]] = {}
    cur = await db[LESSON_PROGRESS].aggregate(
        [{"$group": {"_id": "$lesson", "done": {"$sum": 1}, "tries": {"$avg": {"$ifNull": ["$tries", 0]}}}}]
    )
    async for r in cur:
        per[C.public_id(r["_id"])] = {"done": int(r["done"]), "tries": float(r["tries"] or 0)}
    students: dict[str, int] = {}
    cur = await db[LESSON_PROGRESS].aggregate(
        [{"$group": {"_id": {"c": "$course", "u": "$user_id"}}}, {"$group": {"_id": "$_id.c", "n": {"$sum": 1}}}]
    )
    async for r in cur:
        students[r["_id"]] = int(r["n"])
    return per, students


@admin.get("")
async def overview(db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    per, students = await counts(db)
    ov = await O.all_overrides(db)
    return {
        "courses": [
            {"id": c, "planned": C.PLANNED[c], "students": students.get(c, 0), "lessons": O.lesson_stats(ids, per, ov)}
            for c, ids in C.LESSONS.items()
        ],
        "overrides": ov,
        "textPaths": O.TEXT_PATHS.pattern,
    }


class LessonIn(CamelModel):
    hidden: bool | None = None
    text: dict[str, str] | None = None  # checked by overrides.clean_text (paths, length, no links)


@admin.put("/{lesson}")
async def save(lesson: str, body: LessonIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    if not C.course_of(lesson):
        raise ApiError(404, "not_found", "This lesson isn't live.")
    try:
        patch = O.clean_text(body.text or {})
    except O.TextError as e:
        raise ApiError(400, "text", str(e)) from e
    key = C.stored_id(lesson)  # PR L6-SQL: overrides are saved under the lesson's stored id, like progress
    was = await db[LESSON_OVERRIDES].find_one({"_id": key}) or {}
    text = O.merged(was.get("text"), patch)
    hidden = bool(was.get("hidden")) if body.hidden is None else body.hidden
    t = now()
    await db[LESSON_OVERRIDES].update_one(
        {"_id": key},
        {"$set": {"hidden": hidden, "text": text, "updated_at": t, "updated_by": auth.user.id},
         "$setOnInsert": {"created_at": t}},
        upsert=True,
    )  # fmt: skip
    data: dict[str, Any] = {"course": C.course_of(lesson)}
    if hidden != bool(was.get("hidden")):
        data["hidden"] = hidden
    if patch:
        data["fields"] = sorted(patch)  # the paths changed, not the words
    await audit(db, auth.user.id, "lesson.override", target=lesson, data=data, ip=client_ip(request))
    return {"id": lesson, "hidden": hidden, "text": text}
