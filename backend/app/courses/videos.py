"""nm7 Courses: lesson videos an admin uploads from Admin -> Courses -> SQL -> Lesson videos, kept in a Cloudflare R2
bucket (S3-compatible) and played in course mode instead of "Video coming soon".

The browser uploads the file straight to R2 with a short-lived signed PUT address (the API never carries the video):

  GET    /api/admin/course-videos/{course}                       {configured, maxBytes, types, videos: {lesson: video}}
  POST   /api/admin/course-videos/{course}/{lesson}/upload-url   {contentType, sizeBytes} -> {uploadUrl, key, headers,
                                                                 expiresIn}: a PUT address signed for exactly that type
                                                                 and size, under courses/<course>/<lesson>/<ms>.<ext>
  PUT    /api/admin/course-videos/{course}/{lesson}              {key, sizeBytes, durationS} after the upload: the
                                                                 object is checked in R2 (it exists, sits under this
                                                                 lesson's prefix, has that size and a video type) and
                                                                 becomes the lesson's one current video; the one before
                                                                 is deleted from R2 after the new record is saved
  DELETE /api/admin/course-videos/{course}/{lesson}              deletes the object in R2, then the record
  GET    /api/public/course-videos/{course}                      {lesson: url} for course mode (cached 60 s; {} when
                                                                 storage is not set up)
  GET    /api/public/course-videos/{course}?detail=1             {lesson: {url, durationS}}: the same map with each
                                                                 video's length in seconds (null when the browser
                                                                 could not read it at upload), for the real lengths
                                                                 in course mode; without ?detail the old shape stays

Besides the course's lessons, a course can have Start here videos (START): the SQL course's "What is SQL, where it is
used and why" (start-video, the id in frontend content/sqlcourse/order.json), and the DSA course's two (dsa-start-what,
dsa-start-how). They upload, save, remove and appear in the map exactly like a lesson's video.

Admin endpoints need an admin with two-step login and the "jobs" permission (like Admin -> Practice -> Courses); every
change is audit logged. Without all five R2_* settings the write endpoints answer 503 video_storage_not_configured,
the list says configured: false and the public map is {}: nothing else changes. The R2 keys are never logged or
returned. Not personal data: a record holds the uploading admin's user id, never a student's.
"""

import asyncio
import logging
import re
import time
from datetime import timedelta
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import COURSE_VIDEOS, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.shortcache import ShortCache
from app.core.time import now
from app.lessons import catalog as C

log = logging.getLogger(__name__)

admin = APIRouter(prefix="/api/admin/course-videos", tags=["admin-course-videos"])
public = APIRouter(prefix="/api/public/course-videos", tags=["course-videos"])

MAX_BYTES = 500 * 1024 * 1024  # 500 MB
TYPES: dict[str, str] = {"video/mp4": "mp4", "video/webm": "webm"}
EXPIRES = 15 * 60  # the signed upload address works for 15 minutes
MAX_DURATION = 4 * 3600.0
UPLOAD_RULES = [(60, timedelta(hours=1))]  # signed upload addresses per admin per hour
NOT_CONFIGURED = "Video storage not set up. Add the five R2 settings (account id, key id, secret, bucket, public URL)."
MAP = ShortCache(ttl=60, max_entries=32)  # course -> {lesson: {url, durationS}}; cleared on every save and remove
# Start here videos a course has besides its lessons (the ids of frontend content/sqlcourse/order.json startHere)
# PLAN DSA-BEGINNER: the DSA course's two Start here videos (content/dsacourse/order.json startHere, kind video)
# PLAN PY: the Python course's two (content/pycourse/order.json startHere: 0.1 and 0.2)
START: dict[str, tuple[str, ...]] = {
    "sql": ("start-video",),
    "dsa": ("dsa-start-what", "dsa-start-how"),
    "py": ("py-start-what", "py-start-how"),
    "js": ("js-start-what", "js-start-how"),  # the JavaScript course's 0.1 and 0.2
    "pe": ("pe-start-what", "pe-start-how"),  # the Prompt engineering course's 0.1 and 0.2
    "ge": ("ge-start-what", "ge-start-how"),  # the GenAI engineering course's 0.1 and 0.2
    "ag": ("ag-start-what", "ag-start-kinds"),  # the Agentic AI course's 0.1 and 0.2
    "pm": ("pm-start-what", "pm-start-how"),  # the AI product management course's 0.1 and 0.2
    "da": ("da-start-what", "da-start-setup"),  # the Data analysis course's 0.1 and 0.2
    "st": ("st-start-why", "st-start-kinds"),  # the Statistics course's 0.1 and 0.2
    "pb": ("pb-start-what", "pb-start-install"),  # the Power BI course's 0.1 and 0.2
    "excel": ("excel-start-why", "excel-start-screen"),  # the Excel course's 0.1 and 0.2 (PR EXCEL-L)
    # the Machine learning course's 0.1 to 0.4
    "ml": ("ml-start-what", "ml-start-learns", "ml-start-india", "ml-start-tools"),
    # the Deep learning course's 0.1 to 0.4
    "dl": ("dl-start-what", "dl-start-vsml", "dl-start-india", "dl-start-tools"),
    # the NLP course's 0.1 to 0.3
    "nl": ("nl-start-what", "nl-start-india", "nl-start-tools"),
    # the MLOps course's 0.1 to 0.3
    "mlops": ("mlops-start-what", "mlops-start-india", "mlops-start-tools"),
}


def targets(course: str) -> set[str]:
    """Every id of a course that can have a video: its live lessons and its Start here videos. The DSA course: every
    planned lesson, so a video can be uploaded before the lesson's content is in (PLAN DSA-BEGINNER); the Python course
    the same way (PLAN PY)."""
    planned = {x for ids in C.CODE_CHAPTERS.get(course, {}).values() for x in ids}
    return set(C.LESSONS.get(course, ())) | planned | set(START.get(course, ()))


# ---------- settings and the R2 client ----------


def configured() -> bool:
    s = get_settings()
    return all(
        v.strip() for v in (s.r2_account_id, s.r2_access_key_id, s.r2_secret_access_key, s.r2_bucket,
                             s.r2_public_base_url)
    )  # fmt: skip


def need_storage() -> None:
    if not configured():
        raise ApiError(503, "video_storage_not_configured", NOT_CONFIGURED)


def bucket() -> str:
    return get_settings().r2_bucket.strip()


def public_url(key: str) -> str:
    return f"{get_settings().r2_public_base_url.strip().rstrip('/')}/{key}"


@lru_cache(maxsize=2)
def _client(account: str, key_id: str, secret: str) -> Any:
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=f"https://{account}.r2.cloudflarestorage.com",
        region_name="auto",
        aws_access_key_id=key_id,
        aws_secret_access_key=secret,
        config=Config(signature_version="s3v4", retries={"max_attempts": 3, "mode": "standard"}),
    )


def s3_client() -> Any:
    """The S3-compatible R2 client (tests replace this function)."""
    s = get_settings()
    return _client(s.r2_account_id.strip(), s.r2_access_key_id.strip(), s.r2_secret_access_key.strip())


async def delete_object(key: str) -> bool:
    """Deletes an object; False (logged with the object path, never the R2 keys) when R2 refused or was unreachable."""
    try:
        await asyncio.to_thread(s3_client().delete_object, Bucket=bucket(), Key=key)
        return True
    except Exception as e:  # noqa: BLE001 - any client or network error
        log.warning("course video: deleting %s from R2 failed (%s)", key, type(e).__name__)
        return False


# ---------- lessons and records ----------


def check_lesson(course: str, lesson: str) -> None:
    if course not in C.LESSONS:
        raise ApiError(404, "not_found", "There is no such course.")
    if lesson not in targets(course):
        raise ApiError(404, "not_found", "There is no such lesson in this course.")


def doc_id(course: str, lesson: str) -> str:
    return f"{course}:{C.stored_id(lesson)}"  # the lesson's stored id, like progress and overrides


def prefix(course: str, lesson: str) -> str:
    return f"courses/{course}/{lesson}/"


def shown(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "lessonId": C.public_id(doc["lesson_id"]),
        "url": doc["url"],
        "key": doc["key"],
        "sizeBytes": doc["size_bytes"],
        "durationS": doc.get("duration_s"),
        "contentType": doc.get("content_type"),
        "uploadedBy": doc.get("uploaded_by"),
        "uploadedAt": doc.get("uploaded_at"),
    }


async def course_map(db, course: str) -> dict[str, dict[str, Any]]:
    """{lesson: {url, durationS}} for a course's live lessons (and Start here videos) with a video."""
    live = targets(course)
    out: dict[str, dict[str, Any]] = {}
    async for d in db[COURSE_VIDEOS].find({"course": course}, {"lesson_id": 1, "url": 1, "duration_s": 1}):
        lesson = C.public_id(d["lesson_id"])
        if lesson in live:
            out[lesson] = {"url": d["url"], "durationS": d.get("duration_s")}
    return out


async def video_of(db, course: str, lesson: str) -> dict[str, Any] | None:
    """A lesson's current video record, or None (app/lessons/steps.py: the Watch step of an uploaded video)."""
    return await db[COURSE_VIDEOS].find_one({"_id": doc_id(course, lesson)}, {"url": 1, "duration_s": 1})


# ---------- admin ----------


@admin.get("/{course}")
async def overview(course: str, db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    if course not in C.LESSONS:
        raise ApiError(404, "not_found", "There is no such course.")
    videos = {}
    async for d in db[COURSE_VIDEOS].find({"course": course}):
        v = shown(d)
        videos[v["lessonId"]] = v
    return {
        "configured": configured(),
        "message": None if configured() else NOT_CONFIGURED,
        "maxBytes": MAX_BYTES,
        "types": list(TYPES),
        "videos": videos,
    }


class UploadIn(CamelModel):
    content_type: str = Field(max_length=100)
    size_bytes: int


@admin.post("/{course}/{lesson}/upload-url")
async def upload_url(course: str, lesson: str, body: UploadIn, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    need_storage()
    check_lesson(course, lesson)
    kind = body.content_type.split(";", 1)[0].strip().lower()
    if kind not in TYPES:
        raise ApiError(415, "bad_type", "Only MP4 or WebM videos can be uploaded.")
    if body.size_bytes <= 0:
        raise ApiError(400, "empty", "This file is empty.")
    if body.size_bytes > MAX_BYTES:
        raise ApiError(413, "too_large", "This video is bigger than 500 MB.")
    rl = f"course-video-upload:{auth.user.id}"
    await rate_limit.check(db, rl, UPLOAD_RULES)
    await rate_limit.record(db, rl)
    key = f"{prefix(course, lesson)}{int(time.time() * 1000)}.{TYPES[kind]}"
    params = {"Bucket": bucket(), "Key": key, "ContentType": kind, "ContentLength": body.size_bytes}
    url = await asyncio.to_thread(
        s3_client().generate_presigned_url, "put_object", Params=params, ExpiresIn=EXPIRES, HttpMethod="PUT"
    )
    return {"uploadUrl": url, "key": key, "headers": {"Content-Type": kind}, "expiresIn": EXPIRES}


class SaveIn(CamelModel):
    key: str = Field(max_length=300)
    size_bytes: int
    duration_s: float | None = None


KEY = re.compile(r"^courses/([a-z0-9-]+)/([a-z0-9-]+)/(\d{10,16})\.(mp4|webm)$")


@admin.put("/{course}/{lesson}")
async def save(course: str, lesson: str, body: SaveIn, request: Request, db: DB, auth: AdminAuth("jobs")
               ) -> dict[str, Any]:  # fmt: skip
    need_storage()
    check_lesson(course, lesson)
    m = KEY.match(body.key)
    if not m or m.group(1) != course or m.group(2) != lesson:
        raise ApiError(400, "bad_key", "This upload does not belong to this lesson.")
    if body.duration_s is not None and not (0 < body.duration_s <= MAX_DURATION):
        raise ApiError(400, "bad_duration", "The video length looks wrong.")
    try:
        head = await asyncio.to_thread(s3_client().head_object, Bucket=bucket(), Key=body.key)
    except Exception as e:  # noqa: BLE001 - missing object or R2 unreachable
        log.info("course video: head_object failed (%s)", type(e).__name__)
        raise ApiError(400, "not_uploaded", "The video was not found in storage. Please upload it again.") from e
    size = int(head.get("ContentLength") or 0)
    kind = str(head.get("ContentType") or "").split(";", 1)[0].strip().lower()
    if size != body.size_bytes or size <= 0 or size > MAX_BYTES:
        raise ApiError(400, "size_mismatch", "The uploaded file's size does not match. Please upload it again.")
    if kind not in TYPES or TYPES[kind] != m.group(4):
        raise ApiError(400, "bad_type", "The uploaded file is not an MP4 or WebM video.")
    _id = doc_id(course, lesson)
    was = await db[COURSE_VIDEOS].find_one({"_id": _id})
    t = now()
    doc = {
        "_id": _id,
        "course": course,
        "lesson_id": C.stored_id(lesson),
        "url": public_url(body.key),
        "key": body.key,
        "size_bytes": size,
        "duration_s": round(body.duration_s, 1) if body.duration_s is not None else None,
        "content_type": kind,
        "uploaded_by": auth.user.id,
        "uploaded_at": t,
    }
    await db[COURSE_VIDEOS].replace_one({"_id": _id}, doc, upsert=True)
    MAP.clear()
    replaced = bool(was) and was.get("key") != body.key
    old_deleted = await delete_object(was["key"]) if replaced else None
    data: dict[str, Any] = {"course": course, "key": body.key, "size_bytes": size}
    if replaced:
        data["replaced_key"] = was["key"]
        data["old_deleted"] = old_deleted
    action = "course_video.replace" if was else "course_video.save"
    await audit(db, auth.user.id, action, target=lesson, data=data, ip=client_ip(request))
    return shown(doc)


@admin.delete("/{course}/{lesson}")
async def remove(course: str, lesson: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    need_storage()
    check_lesson(course, lesson)
    _id = doc_id(course, lesson)
    was = await db[COURSE_VIDEOS].find_one({"_id": _id})
    if not was:
        raise ApiError(404, "not_found", "This lesson has no video.")
    if not await delete_object(was["key"]):  # nothing changes when R2 could not delete it: try again later
        raise ApiError(502, "storage_error", "The video could not be deleted from storage. Please try again.")
    await db[COURSE_VIDEOS].delete_one({"_id": _id})
    MAP.clear()
    await audit(db, auth.user.id, "course_video.remove", target=lesson,
                data={"course": course, "key": was["key"]}, ip=client_ip(request))  # fmt: skip
    return {"removed": True}


# ---------- public ----------


@public.get("/{course}")
async def videos(course: str, db: DB, detail: bool = False) -> dict[str, Any]:
    if course not in C.LESSONS or not configured():
        return {}
    full = await MAP.get(course, lambda: course_map(db, course))
    if detail:
        return {k: dict(v) for k, v in full.items()}
    return {k: v["url"] for k, v in full.items()}  # the first shape, for any reader of {lesson: url}
