"""Nm7 Practice, Written English: essays with AI feedback (under Placement aptitude).

  GET  /api/me/essays                  the topics, my essays (newest first) and "N of 3 left today"
  POST /api/me/essays {topicId, text, seconds?}
                                       save an essay and check it: AI feedback when a check is left today, else the
                                       basic checks (saved to check tomorrow, or queued when the AI is unavailable)
  GET  /api/me/essays/{id}             one of my essays with its feedback; a queued essay is checked now when the AI
                                       is on and a check is left today
  POST /api/me/essays/{id}/check       check a saved essay now (uses one of today's checks)
  POST /api/me/essays/{id}/queue       "Check tomorrow": the essay is checked the next time it is opened on a day
                                       with a check left

States: checked (AI feedback), saved (not checked: Check now or Check tomorrow), queued (checked automatically when
opened with a check left), checking (a check is running; one at a time per essay, taken atomically), basic (too short
for an AI check). Every essay always has the basic checks.

Queued feedback (here and in the mock tests) is processed when its owner next opens the essay or the mock report and a
check is left that day: no background job, so nothing runs for people who never come back, a check is only used for
someone who is looking, and it needs no new scheduler.

Practice points (app/seek/points.py): an essay earns its overall score x 3 (at most 30) once, when real AI feedback
arrives (right away or queued and added later); the basic checks earn nothing. Essays in mock tests count in the mock
test's score instead.

Owner only: every query filters on the signed-in person. Privacy (DPDP): the essay is sent only to Anthropic, only
for feedback, and never logged; essays and feedback are in the retention schedule (3 years, the owner can set 90 days
to 5 years), the last 200 per person are kept, and they are in "Download my data" and deleted with the account
(app/me/erase.py).
"""

from datetime import timedelta
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core import rate_limit
from app.core.db import DB, ESSAYS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.seek import points
from app.seek.essay import checks as C
from app.seek.essay import content, service
from app.trust import retention as R

me = APIRouter(prefix="/api/me/essays", tags=["job seekers"])

KEEP = 200
SAVES_PER_HOUR = [(30, timedelta(hours=1))]
STALE = timedelta(minutes=10)  # a check that never finished (the server restarted) can be taken again after this
QUEUED_NOTE = "Saved. AI feedback is added when you open this essay on a day with a check left."

R.register(R.DataType("essays", "Written English essays and their AI feedback",
                      1095, 90, 1825, ESSAYS, field="created_at",
                      note="Last 200 kept; deleted 3 years after writing, or with the account"))  # fmt: skip


def _ms(dt) -> int | None:
    return round(dt.timestamp() * 1000) if dt else None


def _oid(eid: str) -> ObjectId:
    try:
        return ObjectId(eid)
    except (InvalidId, TypeError):
        raise ApiError(404, "not_found", "This essay isn't here.") from None


def topic_view(t: dict[str, Any] | None, tid: str = "") -> dict[str, Any]:
    t = t or {"id": tid, "title": "Essay", "prompt": "", "theme": ""}
    return {"id": t["id"], "title": t["title"], "prompt": t["prompt"], "theme": t["theme"]}


def state_after(outcome: str, was: str | None) -> str:
    """The essay's state after a check: AI feedback -> checked; limit -> saved (queued stays queued); unavailable ->
    queued; too short -> basic."""
    if outcome == "ai":
        return "checked"
    if outcome == "limit":
        return "queued" if was == "queued" else "saved"
    if outcome == "unavailable":
        return "queued"
    return "basic"


def result_fields(result: dict[str, Any], was: str | None, at) -> dict[str, Any]:
    state = state_after(result["outcome"], was)
    out: dict[str, Any] = {"state": state, "note": result.get("note", ""), "updated_at": at, "checking_at": None}
    if state == "checked":
        out.update(feedback=result["feedback"], checked_at=at, note="")
    elif state == "queued" and result["outcome"] == "limit":
        out["note"] = QUEUED_NOTE
    return out


def list_view(d: dict[str, Any]) -> dict[str, Any]:
    t = content.topic_by_id(d.get("topic_id", ""))
    fb = d.get("feedback") or {}
    return {
        "id": str(d["_id"]),
        "topicId": d.get("topic_id"),
        "title": (t or {}).get("title") or "Essay",
        "words": d.get("words", 0),
        "state": d.get("state"),
        "overall": (fb.get("scores") or {}).get("overall"),
        "basicScore": (d.get("basic") or {}).get("score"),
        "at": _ms(d.get("created_at")),
    }


def view(d: dict[str, Any], left: int) -> dict[str, Any]:
    return {
        **list_view(d),
        "topic": topic_view(content.topic_by_id(d.get("topic_id", "")), d.get("topic_id", "")),
        "text": d.get("text", ""),
        "seconds": d.get("seconds", 0),
        "basic": d.get("basic"),
        "feedback": d.get("feedback"),
        "note": d.get("note", ""),
        "checkedAt": _ms(d.get("checked_at")),
        **quota(left),
    }


def quota(left: int) -> dict[str, Any]:
    return {"left": left, "perDay": service.per_day(), "aiOn": service.ai_on()}


async def _load(db, uid: str, eid: str) -> dict[str, Any]:
    d = await db[ESSAYS].find_one({"_id": _oid(eid), "user_id": uid})
    if not d:
        raise ApiError(404, "not_found", "This essay isn't here.")
    return d


async def _claim(db, d: dict[str, Any], states: tuple[str, ...]) -> bool:
    """Takes the essay for one check (atomic: two requests at once can't both check it)."""
    at = now()
    r = await db[ESSAYS].update_one(
        {"_id": d["_id"], "user_id": d["user_id"],
         "$or": [{"state": {"$in": list(states)}}, {"state": "checking", "checking_at": {"$lt": at - STALE}}]},
        {"$set": {"state": "checking", "checking_at": at}},
    )  # fmt: skip
    return bool(r.modified_count)


async def _run(db, auth, d: dict[str, Any], states: tuple[str, ...], peek: bool) -> dict[str, Any]:
    was = d.get("state")
    if not await _claim(db, d, states):
        return await _load(db, auth.user.id, str(d["_id"]))
    topic = content.topic_by_id(d.get("topic_id", "")) or topic_view(None, d.get("topic_id", ""))
    try:
        result = await service.check(db, auth.user.id, auth.session.kiosk_id, topic, d.get("text", ""), peek=peek)
    except BaseException:
        await db[ESSAYS].update_one({"_id": d["_id"], "state": "checking"}, {"$set": {"state": was}})
        raise
    fields = result_fields(result, was, now())
    await db[ESSAYS].update_one({"_id": d["_id"]}, {"$set": fields})
    if fields["state"] == "checked":  # real AI feedback, also queued feedback landing now
        await points.on_essay(db, auth.user.id, d["_id"], fields.get("feedback"), fields["checked_at"])
    return {**d, **fields}


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    essays = [list_view(d) async for d in db[ESSAYS].find({"user_id": uid}, {"text": 0}).sort("created_at", -1)]
    return {
        "themes": content.themes(),
        "topics": [topic_view(t) for t in content.topics()],
        "essays": essays,
        "minutes": C.MINUTES,
        "target": list(C.TARGET),
        **quota(await service.left(db, uid)),
    }


class EssayIn(CamelModel):
    topic_id: str = Field(max_length=40)
    text: str = Field(max_length=C.MAX_CHARS + 2000)  # a little room for line ends; clipped to MAX_CHARS
    seconds: int = Field(0, ge=0, le=6 * 3600)


@me.post("")
async def write(body: EssayIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    topic = content.topic_by_id(body.topic_id)
    if not topic:
        raise ApiError(404, "not_found", "This topic isn't here.")
    text = C.clip(body.text).strip()
    if not C.words(text):
        raise ApiError(400, "empty", "Write your essay first.")
    key = f"essay-save:{uid}"
    await rate_limit.check(db, key, SAVES_PER_HOUR)
    await rate_limit.record(db, key)
    at = now()
    d = {
        "_id": ObjectId(),
        "user_id": uid,
        "topic_id": topic["id"],
        "text": text,
        "words": C.words(text),
        "seconds": body.seconds,
        "basic": C.basic(text),
        "feedback": None,
        "state": "checking",
        "checking_at": at,
        "note": "",
        "source": "practice",
        "created_at": at,
        "updated_at": at,
        "checked_at": None,
    }
    await db[ESSAYS].insert_one(d)
    old = [x["_id"] async for x in db[ESSAYS].find({"user_id": uid}, {"_id": 1}).sort("created_at", -1).skip(KEEP)]
    if old:
        await db[ESSAYS].delete_many({"_id": {"$in": old}})
    try:
        result = await service.check(db, uid, auth.session.kiosk_id, topic, text)
    except BaseException:
        await db[ESSAYS].update_one({"_id": d["_id"]}, {"$set": {"state": "queued", "note": service.UNAVAILABLE}})
        raise
    fields = result_fields(result, None, now())
    await db[ESSAYS].update_one({"_id": d["_id"]}, {"$set": fields})
    if fields["state"] == "checked":  # practice points: overall x 3, at most 30, once per essay (never raises)
        await points.on_essay(db, uid, d["_id"], fields.get("feedback"), fields["checked_at"])
    return view({**d, **fields}, await service.left(db, uid))


@me.get("/{eid}")
async def one(eid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    d = await _load(db, auth.user.id, eid)
    stale = d.get("state") == "checking" and d.get("checking_at") and d["checking_at"] < now() - STALE
    if d.get("state") == "queued" or stale:
        d = await _run(db, auth, d, ("queued",), peek=True)
    return view(d, await service.left(db, auth.user.id))


@me.post("/{eid}/check")
async def check_now(eid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    d = await _load(db, auth.user.id, eid)
    if d.get("state") in ("saved", "queued"):
        d = await _run(db, auth, d, ("saved", "queued"), peek=False)
    return view(d, await service.left(db, auth.user.id))


@me.post("/{eid}/queue")
async def queue(eid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    d = await _load(db, auth.user.id, eid)
    if d.get("state") == "saved":
        await db[ESSAYS].update_one(
            {"_id": d["_id"], "state": "saved"}, {"$set": {"state": "queued", "note": QUEUED_NOTE, "updated_at": now()}}
        )
        d = await _load(db, auth.user.id, eid)
    return view(d, await service.left(db, auth.user.id))


async def export(db, uid: str) -> list[dict[str, Any]]:
    """For "Download my data": every essay with its feedback (app/hire/vetting/trust.py)."""
    out = []
    async for d in db[ESSAYS].find({"user_id": uid}).sort("created_at", 1):
        out.append(
            {
                "id": str(d["_id"]),
                "topicId": d.get("topic_id"),
                "topic": (content.topic_by_id(d.get("topic_id", "")) or {}).get("title"),
                "text": d.get("text", ""),
                "words": d.get("words", 0),
                "seconds": d.get("seconds", 0),
                "state": d.get("state"),
                "basic": d.get("basic"),
                "feedback": d.get("feedback"),
                "createdAt": d["created_at"].isoformat() if d.get("created_at") else None,
                "checkedAt": d["checked_at"].isoformat() if d.get("checked_at") else None,
            }
        )
    return out
