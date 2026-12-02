"""Code playground (STEP A): a signed-in person's saved code on /playground.

  GET    /api/me/playground/snippets                     my snippets (newest change first) and the consent's text
  POST   /api/me/playground/snippets {title, language, files, consent?}
  GET    /api/me/playground/snippets/{id}                one snippet with its version list
  PUT    /api/me/playground/snippets/{id} {title?, files, snapshot?}   autosave (snapshot false) or Save (a version)
  GET    /api/me/playground/snippets/{id}/versions/{n}   one saved version's files
  POST   /api/me/playground/snippets/{id}/share {on}     a read-only link on / off (a new link each time)
  DELETE /api/me/playground/snippets/{id}
  POST   /api/me/playground/fork {id? | token?}          a copy of my snippet or of a shared one, as mine
  GET    /api/public/playground/{token}                  a shared snippet, read only (no sign-in, no owner details)

The code runs only in the person's browser (the engines on nm7.si); the server never runs it. It only keeps the text.

Limits: MAX snippets per person, FILES files per snippet, CHARS characters in all files together, VERSIONS versions per
snippet (the oldest goes first).

Consent (DPDP): keeping code is its own purpose, "playground_code", agreed to with the first save (the text is shown
next to the Save button). Taking it back (Profile & settings > Privacy & consent) deletes every saved snippet now.
Snippets are kept RETENTION days after their last change (Admin can change it, 30-730) and removed with the account
(app/trust/retention.erase_user, called by app/me/erase.py). A shared link stops working when the snippet goes.
"""

from __future__ import annotations

import re
import secrets
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Request
from pydantic import Field

from app.auth.deps import CurrentAuth
from app.auth.models import new_id
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.db import DB, PLAYGROUND_SNIPPETS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.trust import consent as C
from app.trust import retention as R

me = APIRouter(prefix="/api/me/playground", tags=["playground"])
public = APIRouter(prefix="/api/public/playground", tags=["playground"])

PURPOSE = "playground_code"
LANGUAGES = ("web", "react", "javascript", "typescript", "python", "sqlite", "postgres")
MAX = 50
FILES = 6
CHARS = 100_000
VERSIONS = 20
NAME = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,39}$")
PUBLIC_RULES = [(300, timedelta(hours=1))]
FORK_RULES = [(30, timedelta(hours=1))]

C.add_purpose(C.Purpose(PURPOSE, "Save my code in the playground",
    "When you save code in the playground, we keep the code (its files, title and up to 20 earlier versions) on Nm7 so "
    "you can open it again. Only you see it, unless you turn on a read-only link; anyone with that link can then read "
    "and copy it until you turn the link off. Your code runs only in your browser. We keep a snippet for {days} days "
    "after you last change it, then delete it. If you take this back, all your saved code is deleted now.",
    1, "playground_snippets"))  # fmt: skip
R.register(R.DataType("playground_snippets", "Code saved in the playground (files and versions)", 365, 30, 730,
                      PLAYGROUND_SNIPPETS, field="updated_at", purpose=PURPOSE,
                      note="Deleted by the daily job a year after the last change, when the consent is taken back, "
                           "or with the account"))  # fmt: skip


class FileIn(CamelModel):
    name: str = Field(min_length=1, max_length=40)
    text: str = Field("", max_length=CHARS)


class SnippetIn(CamelModel):
    title: str = Field("", max_length=80)
    language: str = Field(max_length=20)
    files: list[FileIn] = Field(min_length=1, max_length=FILES)
    consent: bool = False  # the person ticked the consent text shown next to Save


class SnippetPut(CamelModel):
    title: str | None = Field(None, max_length=80)
    files: list[FileIn] = Field(min_length=1, max_length=FILES)
    snapshot: bool = False  # Save (keep this as a version), not an autosave


class ShareIn(CamelModel):
    on: bool


class ForkIn(CamelModel):
    id: str | None = Field(None, max_length=64)
    token: str | None = Field(None, max_length=64)
    consent: bool = False


def clean_files(files: list[FileIn]) -> list[dict[str, str]]:
    """The files as stored: names checked and not repeated, all text together at most CHARS characters."""
    seen: set[str] = set()
    out = []
    for f in files:
        if not NAME.match(f.name) or f.name.lower() in seen:
            raise ApiError(400, "file_name", "File names use letters, numbers, dots, dashes and underscores, once.")
        seen.add(f.name.lower())
        out.append({"name": f.name, "text": f.text})
    if sum(len(f["text"]) for f in out) > CHARS:
        raise ApiError(413, "too_big", f"A snippet can have up to {CHARS:,} characters in all its files together.")
    return out


def _title(t: str | None, language: str) -> str:
    return " ".join((t or "").split())[:80] or f"Untitled {language}"


def summary(s: dict[str, Any]) -> dict[str, Any]:
    return {"id": s["_id"], "title": s["title"], "language": s["language"], "shared": bool(s.get("share_token")),
            "updatedAt": ms(s.get("updated_at")), "createdAt": ms(s.get("created_at"))}  # fmt: skip


def full(s: dict[str, Any]) -> dict[str, Any]:
    vs = [{"n": v["n"], "at": ms(v["at"])} for v in reversed(s.get("versions") or [])]
    return {**summary(s), "files": s["files"], "shareToken": s.get("share_token"), "versions": vs}


async def _consent(db, uid: str, given: bool) -> None:
    if await C.has(db, uid, PURPOSE):
        return
    if not given:
        raise ApiError(400, "consent_needed", "Please agree to keeping your code first (tick the box).")
    await C.grant(db, uid, PURPOSE, "flow", age_gate=False)


async def _consent_out(db, uid: str) -> dict[str, Any]:
    from app.site import get_site

    p = C.PURPOSES[PURPOSE]
    return {"purpose": PURPOSE, "title": p.title, "text": C.text_of(p, await get_site(db)),
            "granted": await C.has(db, uid, PURPOSE)}  # fmt: skip


async def _own(db, uid: str, sid: str) -> dict[str, Any]:
    s = await db[PLAYGROUND_SNIPPETS].find_one({"_id": sid[:64], "user_id": uid})
    if not s:
        raise ApiError(404, "not_found", "That snippet isn't there any more.")
    return s


async def _insert(db, uid: str, title: str, language: str, files: list[dict[str, str]]) -> dict[str, Any]:
    if language not in LANGUAGES:
        raise ApiError(400, "language", "Pick a language from the list.")
    if await db[PLAYGROUND_SNIPPETS].count_documents({"user_id": uid}) >= MAX:
        raise ApiError(409, "too_many", f"You can save up to {MAX} snippets. Delete one first.")
    t = now()
    doc = {"_id": new_id(), "user_id": uid, "title": _title(title, language), "language": language, "files": files,
           "versions": [{"n": 1, "at": t, "files": files}], "next_version": 2, "share_token": None,
           "created_at": t, "updated_at": t}  # fmt: skip
    await db[PLAYGROUND_SNIPPETS].insert_one(doc)
    return doc


@me.get("/snippets")
async def mine(auth: CurrentAuth, db: DB) -> dict[str, Any]:
    rows = (
        await db[PLAYGROUND_SNIPPETS]
        .find({"user_id": auth.user.id}, {"files": 0, "versions": 0})
        .sort("updated_at", -1)
        .to_list(MAX)
    )
    return {"items": [summary(s) for s in rows], "max": MAX, "consent": await _consent_out(db, auth.user.id)}


@me.post("/snippets")
async def create(body: SnippetIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    files = clean_files(body.files)
    await _consent(db, auth.user.id, body.consent)
    return {"item": full(await _insert(db, auth.user.id, body.title, body.language, files))}


@me.get("/snippets/{sid}")
async def one(sid: str, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    return {"item": full(await _own(db, auth.user.id, sid))}


@me.put("/snippets/{sid}")
async def change(sid: str, body: SnippetPut, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    s = await _own(db, auth.user.id, sid)
    files = clean_files(body.files)
    t = now()
    sets: dict[str, Any] = {"files": files, "updated_at": t}
    if body.title is not None:
        sets["title"] = _title(body.title, s["language"])
    update: dict[str, Any] = {"$set": sets}
    if body.snapshot:
        n = int(s.get("next_version") or 1)
        update["$push"] = {"versions": {"$each": [{"n": n, "at": t, "files": files}], "$slice": -VERSIONS}}
        update["$inc"] = {"next_version": 1}
    await db[PLAYGROUND_SNIPPETS].update_one({"_id": s["_id"]}, update)
    return {"item": full(await _own(db, auth.user.id, sid))}


@me.get("/snippets/{sid}/versions/{n}")
async def version(sid: str, n: int, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    s = await _own(db, auth.user.id, sid)
    v = next((v for v in s.get("versions") or [] if v["n"] == n), None)
    if not v:
        raise ApiError(404, "not_found", "That version isn't kept any more.")
    return {"n": v["n"], "at": ms(v["at"]), "files": v["files"]}


@me.post("/snippets/{sid}/share")
async def share(sid: str, body: ShareIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    s = await _own(db, auth.user.id, sid)
    token = secrets.token_urlsafe(16) if body.on else None
    await db[PLAYGROUND_SNIPPETS].update_one({"_id": s["_id"]}, {"$set": {"share_token": token}})
    return {"item": full({**s, "share_token": token})}


@me.delete("/snippets/{sid}")
async def remove(sid: str, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    await db[PLAYGROUND_SNIPPETS].delete_one({"_id": sid[:64], "user_id": auth.user.id})
    return {"deleted": True}


@me.post("/fork")
async def fork(body: ForkIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await rate_limit.check(db, f"playground-fork:{uid}", FORK_RULES)
    if body.token:
        src = await db[PLAYGROUND_SNIPPETS].find_one({"share_token": body.token[:64]})
    else:
        src = await db[PLAYGROUND_SNIPPETS].find_one({"_id": (body.id or "")[:64], "user_id": uid})
    if not src:
        raise ApiError(404, "not_found", "That snippet isn't there any more.")
    await _consent(db, uid, body.consent)
    await rate_limit.record(db, f"playground-fork:{uid}")
    doc = await _insert(db, uid, f"Copy of {src['title']}"[:80], src["language"], src["files"])
    return {"item": full(doc)}


@public.get("/{token}")
async def shared(token: str, request: Request, db: DB) -> dict[str, Any]:
    key = f"playground-public:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, PUBLIC_RULES)
    await rate_limit.record(db, key)
    s = await db[PLAYGROUND_SNIPPETS].find_one({"share_token": token[:64]}) if len(token) >= 16 else None
    if not s:
        raise ApiError(404, "not_found", "This link doesn't work any more. The owner may have turned it off.")
    return {"title": s["title"], "language": s["language"], "files": s["files"], "updatedAt": ms(s.get("updated_at"))}
