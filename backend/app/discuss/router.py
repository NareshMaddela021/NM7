"""Discuss tab on coding questions: a simple thread per question (Practice problems and course coding questions).

  GET  /api/me/discuss/{qid}                      {posts}: top-level posts newest first, each with replies oldest first
  POST /api/me/discuss/{qid} {text, parent?}      {post}: a new question or a reply (replies are one level deep)
  POST /api/me/discuss/posts/{post_id}/report {reason?}   {ok}: one report per person per post

Signed-in customers only. qid is "<kind>:<id>", kind one of practice, dsa, py, js, pe, ge, ag, pm, da, st, pb,
ml, dl, nl, mlops, excel, aptitude, sql, basics. A post shows the author's first name, never their email. A post
reported by REPORTS_TO_HIDE different people is hidden from everyone but its author (and its replies go with it). At
most RATE_RULES posts per person. Posts are erased with the account (app/me/erase.py).
"""

import re
import time
from datetime import timedelta
from typing import Any

from fastapi import APIRouter
from pydantic import ConfigDict, Field

from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.core import rate_limit
from app.core.db import DB, DISCUSS_POSTS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now

me = APIRouter(prefix="/api/me/discuss", tags=["practice"])

QID = re.compile(
    r"^(practice|dsa|py|js|pe|ge|ag|pm|da|st|pb|ml|dl|nl|mlops|excel|aptitude|sql|basics):[A-Za-z0-9_.-]{1,80}$"
)
TEXT_MAX = 2000
REASON_MAX = 300
MAX_POSTS = 100
REPORTS_TO_HIDE = 3
RATE_RULES = [(10, timedelta(minutes=10))]
RATE_MESSAGE = "You can post up to 10 times in 10 minutes. Please wait a few minutes and try again."


class PostIn(CamelModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=TEXT_MAX)
    parent: str | None = None


class ReportIn(CamelModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str | None = Field(None, max_length=REASON_MAX)


def _qid(qid: str) -> str:
    if not QID.match(qid):
        raise ApiError(400, "bad_question", "This question can't have a discussion.")
    return qid


def _visible(uid: str) -> dict[str, Any]:
    """Shown to this person: their own posts, and posts with fewer than REPORTS_TO_HIDE reports."""
    return {"$or": [{"user_id": uid}, {f"reports.{REPORTS_TO_HIDE - 1}": {"$exists": False}}]}


def _ms(at) -> int:
    return int(at.timestamp() * 1000)


def _first_name(user: dict[str, Any] | None) -> str:
    name = ((user or {}).get("name") or "").strip()
    return name.split()[0] if name else "Student"


async def _names(db, uids: set[str]) -> dict[str, str]:
    users = db[USERS].find({"_id": {"$in": list(uids)}}, {"name": 1})
    return {u["_id"]: _first_name(u) async for u in users}


def _view(doc: dict[str, Any], uid: str, names: dict[str, str]) -> dict[str, Any]:
    return {
        "id": doc["_id"],
        "parent": doc.get("parent"),
        "name": names.get(doc["user_id"], "Student"),
        "text": doc["text"],
        "at": _ms(doc["at"]),
        "mine": doc["user_id"] == uid,
        "reported": uid in (doc.get("reports") or []),
    }


@me.get("/{qid}")
async def thread(qid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    _qid(qid)
    uid = auth.user.id
    visible = _visible(uid)
    tops = [
        d
        async for d in db[DISCUSS_POSTS]
        .find({"qid": qid, "parent": None, **visible})
        .sort([("at", -1), ("n", -1)])
        .limit(MAX_POSTS)
    ]
    ids = [d["_id"] for d in tops]
    found = db[DISCUSS_POSTS].find({"qid": qid, "parent": {"$in": ids}, **visible}).sort([("at", 1), ("n", 1)])
    replies = [d async for d in found]
    names = await _names(db, {d["user_id"] for d in (*tops, *replies)})
    by_parent: dict[str, list[dict[str, Any]]] = {i: [] for i in ids}
    for r in replies:
        by_parent[r["parent"]].append(_view(r, uid, names))
    return {"posts": [{**_view(d, uid, names), "replies": by_parent[d["_id"]]} for d in tops]}


@me.post("/{qid}")
async def post(qid: str, body: PostIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    _qid(qid)
    uid = auth.user.id
    parent = None
    if body.parent:
        found = await db[DISCUSS_POSTS].find_one({"_id": body.parent, "qid": qid}, {"parent": 1})
        if not found:
            raise ApiError(400, "bad_parent", "The post you are replying to isn't here any more.")
        parent = found.get("parent") or found["_id"]  # a reply to a reply goes under its top-level post
    key = f"discuss:{uid}"
    await rate_limit.check(db, key, RATE_RULES, RATE_MESSAGE)
    await rate_limit.record(db, key)
    doc = {"_id": new_id(), "qid": qid, "parent": parent, "user_id": uid, "text": body.text, "at": now(), "reports": []}
    # n orders posts made in the same millisecond (MongoDB keeps dates to the millisecond)
    await db[DISCUSS_POSTS].insert_one({**doc, "n": time.time_ns(), "report_reasons": []})
    return {"post": _view(doc, uid, {uid: _first_name({"name": auth.user.name})})}


@me.post("/posts/{post_id}/report")
async def report(post_id: str, auth: CustomerAuth, db: DB, body: ReportIn | None = None) -> dict[str, Any]:
    uid = auth.user.id
    found = await db[DISCUSS_POSTS].find_one({"_id": post_id}, {"user_id": 1})
    if not found:
        raise ApiError(404, "not_found", "This post isn't here any more.")
    if found["user_id"] == uid:
        raise ApiError(400, "own_post", "You can't report your own post.")
    reason = (body.reason if body else None) or ""
    await db[DISCUSS_POSTS].update_one(
        {"_id": post_id, "reports": {"$ne": uid}},
        {"$push": {"reports": uid, "report_reasons": {"user_id": uid, "reason": reason, "at": now()}}},
    )
    return {"ok": True}
