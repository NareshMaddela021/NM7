# ruff: noqa: E501  (plain texts)
"""Code playground STEP C: projects on /playground/project. A project is a small file tree (folders, files), the
person's own test cases (visible, or hidden from people who open the published project) and an optional
publication on the person's Nm7 profile.

  GET    /api/me/playground/projects                       my projects (newest change first) and the consents
  POST   /api/me/playground/projects {title, language, files, folders, tests, consent?}
  GET    /api/me/playground/projects/{id}
  PUT    /api/me/playground/projects/{id} {title?, files, folders, tests}     autosave and Save
  DELETE /api/me/playground/projects/{id}
  POST   /api/me/playground/projects/{id}/publish {on, consent?}   public, read only; a new address each time
  POST   /api/me/playground/projects/fork {pub, consent?}           my own copy of a published project
  GET    /api/public/playground/projects/{pub}                       a published project (no owner details, no hidden tests)
  GET    /api/public/playground/profile/{slug}                       the published projects on a public resume link

Files are paths ("src/utils.py"): up to DEPTH folders deep, each part like a snippet's file name. Limits: MAX projects
per person, FILES files, FOLDERS folders, CHARS characters in all files, TESTS test cases. The code still runs only in
the browser; hidden tests of a published project run on the T14 sandbox for people who open it (checks.py).

Consent (DPDP):
  keeping the code: the playground's own purpose "playground_code" (snippets.py; the same text: saved code), so
  taking it back deletes projects too, as it does snippets.
  publishing: its own purpose "playground_publish", agreed to when publishing the first time. Taking it back
  unpublishes every project now (the projects stay saved). Unpublishing one project is a tap.
Retention: like snippets (the "playground_projects" type, a year after the last change, Admin 30-730 days), and
removed with the account (retention.erase_user).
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
from app.core.db import DB, PLAYGROUND_PROJECTS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.playground import snippets as S
from app.trust import consent as C
from app.trust import retention as R

me = APIRouter(prefix="/api/me/playground/projects", tags=["playground"])
public = APIRouter(prefix="/api/public/playground", tags=["playground"])

PUBLISH = "playground_publish"
LANGUAGES = ("web", "javascript", "python")  # project mode: a page, or code with an entry file (main.js / main.py)
KINDS = (
    "project",
    "notebook",
)  # a notebook: python, one file notebook.json (its cells), opened on /playground/notebook
MAX = 20
FILES = 60
FOLDERS = 30
DEPTH = 4
CHARS = 300_000
TESTS = 20
TEST_CHARS = 5000
PROFILE_MAX = 12
PUBLIC_RULES = [(300, timedelta(hours=1))]
FORK_RULES = [(30, timedelta(hours=1))]

C.add_purpose(C.Purpose(PUBLISH, "Show my playground projects on my profile",
    "When you publish a playground project, anyone can open it read only at its own link, and it is listed on your public "
    "resume link (if that is on). They see the title, the files and the visible tests, never your email or phone number, and "
    "they can make their own copy. Hidden tests stay hidden. You can unpublish a project any time; if you take this back, "
    "every project is unpublished now (it stays saved for you).", 1))  # fmt: skip
R.register(R.DataType("playground_projects", "Playground projects (files, folders, tests)", 365, 30, 730,
                      PLAYGROUND_PROJECTS, field="updated_at", purpose=S.PURPOSE,
                      note="Deleted by the daily job a year after the last change, when the consent is taken back, "
                           "or with the account"))  # fmt: skip


@R.on_withdraw(PUBLISH)
async def unpublish_all(db, uid: str) -> int:
    r = await db[PLAYGROUND_PROJECTS].update_many({"user_id": uid, "pub": {"$type": "string"}},
                                                  {"$set": {"pub": None, "published_at": None}})  # fmt: skip
    return r.modified_count


class FileIn(CamelModel):
    path: str = Field(min_length=1, max_length=200)
    text: str = Field("", max_length=CHARS)


class TestIn(CamelModel):
    name: str = Field("", max_length=60)
    stdin: str = Field("", max_length=TEST_CHARS)
    expected: str = Field("", max_length=TEST_CHARS)
    hidden: bool = False


class ProjectIn(CamelModel):
    title: str = Field("", max_length=80)
    language: str = Field(max_length=20)
    kind: str = Field("project", max_length=20)
    files: list[FileIn] = Field(min_length=1, max_length=FILES)
    folders: list[str] = Field([], max_length=FOLDERS)
    tests: list[TestIn] = Field([], max_length=TESTS)
    consent: bool = False


class ProjectPut(CamelModel):
    title: str | None = Field(None, max_length=80)
    files: list[FileIn] = Field(min_length=1, max_length=FILES)
    folders: list[str] = Field([], max_length=FOLDERS)
    tests: list[TestIn] = Field([], max_length=TESTS)


class PublishIn(CamelModel):
    on: bool
    consent: bool = False


class ForkIn(CamelModel):
    pub: str = Field(max_length=40)
    consent: bool = False


def clean_path(p: str) -> str:
    """'src/utils.py': parts like a snippet's file name, at most DEPTH folders, no '..', no leading slash."""
    parts = p.strip().split("/")
    if len(parts) > DEPTH + 1 or not all(S.NAME.match(x) and x not in (".", "..") for x in parts):
        raise ApiError(400, "file_name", "File and folder names use letters, numbers, dots, dashes and underscores.")
    return "/".join(parts)


def clean_tree(files: list[FileIn], folders: list[str]) -> tuple[list[dict[str, str]], list[str]]:
    seen: set[str] = set()
    out = []
    for f in files:
        path = clean_path(f.path)
        if path.lower() in seen:
            raise ApiError(400, "file_name", "Each file name can be used once in a folder.")
        seen.add(path.lower())
        out.append({"path": path, "text": f.text})
    if sum(len(f["text"]) for f in out) > CHARS:
        raise ApiError(413, "too_big", f"A project can have up to {CHARS:,} characters in all its files together.")
    dirs = sorted({clean_path(d.rstrip("/")) for d in folders if d.strip("/")})
    # a folder can't have the same name as a file
    if any(d.lower() in seen for d in dirs):
        raise ApiError(400, "file_name", "A folder and a file can't have the same name.")
    return out, dirs


def clean_tests(tests: list[TestIn]) -> list[dict[str, Any]]:
    return [{"name": " ".join(t.name.split())[:60] or f"Test {i + 1}", "stdin": t.stdin, "expected": t.expected,
             "hidden": t.hidden} for i, t in enumerate(tests)]  # fmt: skip


def summary(p: dict[str, Any]) -> dict[str, Any]:
    return {"id": p["_id"], "title": p["title"], "language": p["language"], "kind": p.get("kind") or "project",
            "pub": p.get("pub"), "updatedAt": ms(p.get("updated_at")), "createdAt": ms(p.get("created_at"))}  # fmt: skip


def full(p: dict[str, Any]) -> dict[str, Any]:
    return {**summary(p), "files": p["files"], "folders": p.get("folders") or [], "tests": p.get("tests") or [],
            "source": p.get("source_pub")}  # fmt: skip


def published(p: dict[str, Any]) -> dict[str, Any]:
    """What anyone with the address sees: no owner details and the hidden tests only as a number."""
    tests = p.get("tests") or []
    return {"pub": p["pub"], "title": p["title"], "language": p["language"], "kind": p.get("kind") or "project",
            "files": p["files"], "folders": p.get("folders") or [],
            "tests": [{k: t[k] for k in ("name", "stdin", "expected")} for t in tests if not t.get("hidden")],
            "hiddenCount": sum(1 for t in tests if t.get("hidden")),
            "updatedAt": ms(p.get("updated_at")), "publishedAt": ms(p.get("published_at"))}  # fmt: skip


async def _consents(db, uid: str) -> dict[str, Any]:
    from app.site import get_site

    site = await get_site(db)
    out = {}
    for key, name in ((S.PURPOSE, "keep"), (PUBLISH, "publish")):
        p = C.PURPOSES[key]
        out[name] = {"purpose": key, "title": p.title, "text": C.text_of(p, site), "granted": await C.has(db, uid, key)}
    return out


async def _consent(db, uid: str, purpose: str, given: bool) -> None:
    if await C.has(db, uid, purpose):
        return
    if not given:
        raise ApiError(400, "consent_needed", "Please agree first (tick the box).")
    await C.grant(db, uid, purpose, "flow", age_gate=False)


async def _own(db, uid: str, pid: str) -> dict[str, Any]:
    p = await db[PLAYGROUND_PROJECTS].find_one({"_id": pid[:64], "user_id": uid})
    if not p:
        raise ApiError(404, "not_found", "That project isn't there any more.")
    return p


async def _insert(db, uid: str, title: str, language: str, kind: str, files, folders, tests, source: str | None = None):
    if language not in LANGUAGES:
        raise ApiError(400, "language", "Pick a language from the list.")
    if kind not in KINDS:
        raise ApiError(400, "kind", "That kind of project isn't known.")
    if await db[PLAYGROUND_PROJECTS].count_documents({"user_id": uid}) >= MAX:
        raise ApiError(409, "too_many", f"You can keep up to {MAX} projects. Delete one first.")
    t = now()
    doc = {"_id": new_id(), "user_id": uid, "title": " ".join(title.split())[:80] or f"Untitled {kind}", "language": language,
           "kind": kind, "files": files, "folders": folders, "tests": tests, "pub": None, "published_at": None,
           "source_pub": source, "created_at": t, "updated_at": t}  # fmt: skip
    await db[PLAYGROUND_PROJECTS].insert_one(doc)
    return doc


@me.get("")
async def mine(auth: CurrentAuth, db: DB) -> dict[str, Any]:
    rows = (
        await db[PLAYGROUND_PROJECTS]
        .find({"user_id": auth.user.id}, {"files": 0, "tests": 0})
        .sort("updated_at", -1)
        .to_list(MAX)
    )
    return {"items": [summary(p) for p in rows], "max": MAX, "consent": await _consents(db, auth.user.id)}


@me.post("")
async def create(body: ProjectIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    files, folders = clean_tree(body.files, body.folders)
    await _consent(db, auth.user.id, S.PURPOSE, body.consent)
    doc = await _insert(db, auth.user.id, body.title, body.language, body.kind, files, folders, clean_tests(body.tests))
    return {"item": full(doc)}


@me.post("/fork")
async def fork(body: ForkIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await rate_limit.check(db, f"playground-pfork:{uid}", FORK_RULES)
    src = await db[PLAYGROUND_PROJECTS].find_one({"pub": body.pub}) if len(body.pub) >= 12 else None
    if not src:
        raise ApiError(404, "not_found", "That project isn't published any more.")
    await _consent(db, uid, S.PURPOSE, body.consent)
    await rate_limit.record(db, f"playground-pfork:{uid}")
    visible = [t for t in src.get("tests") or [] if not t.get("hidden")]  # hidden tests stay with the original
    doc = await _insert(db, uid, f"Copy of {src['title']}"[:80], src["language"], src.get("kind") or "project",
                        src["files"], src.get("folders") or [], visible, source=src["pub"])  # fmt: skip
    return {"item": full(doc)}


@me.get("/{pid}")
async def one(pid: str, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    return {"item": full(await _own(db, auth.user.id, pid))}


@me.put("/{pid}")
async def change(pid: str, body: ProjectPut, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    p = await _own(db, auth.user.id, pid)
    files, folders = clean_tree(body.files, body.folders)
    sets: dict[str, Any] = {"files": files, "folders": folders, "tests": clean_tests(body.tests), "updated_at": now()}
    if body.title is not None:
        sets["title"] = " ".join(body.title.split())[:80] or p["title"]
    await db[PLAYGROUND_PROJECTS].update_one({"_id": p["_id"]}, {"$set": sets})
    return {"item": full({**p, **sets})}


@me.delete("/{pid}")
async def remove(pid: str, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    await db[PLAYGROUND_PROJECTS].delete_one({"_id": pid[:64], "user_id": auth.user.id})
    return {"deleted": True}


@me.post("/{pid}/publish")
async def publish(pid: str, body: PublishIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    p = await _own(db, auth.user.id, pid)
    if body.on:
        await _consent(db, auth.user.id, PUBLISH, body.consent)
        sets = {"pub": secrets.token_urlsafe(12), "published_at": now()}
    else:
        sets = {"pub": None, "published_at": None}
    await db[PLAYGROUND_PROJECTS].update_one({"_id": p["_id"]}, {"$set": sets})
    return {"item": full({**p, **sets})}


async def _limit(db, request: Request) -> None:
    key = f"playground-public:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, PUBLIC_RULES)
    await rate_limit.record(db, key)


@public.get("/projects/{pub}")
async def open_published(pub: str, request: Request, db: DB) -> dict[str, Any]:
    await _limit(db, request)
    p = await db[PLAYGROUND_PROJECTS].find_one({"pub": pub[:40]}) if len(pub) >= 12 else None
    if not p or not await db[USERS].find_one({"_id": p["user_id"], "disabled_at": None}, {"_id": 1}):
        raise ApiError(404, "not_found", "This project isn't published any more.")
    return {"item": published(p)}


@public.get("/profile/{slug}")
async def on_profile(slug: str, request: Request, db: DB) -> dict[str, Any]:
    """The published projects listed on a public resume link (only while the link is on)."""
    from app.me.service import find_share

    await _limit(db, request)
    s = await find_share(db, slug[:60]) if re.fullmatch(r"[A-Za-z0-9-]{3,60}", slug) else None
    if not s or not await db[USERS].find_one({"_id": s["_id"], "disabled_at": None}, {"_id": 1}):
        return {"items": []}
    rows = (
        await db[PLAYGROUND_PROJECTS]
        .find(
            {"user_id": s["_id"], "pub": {"$type": "string"}}, {"title": 1, "language": 1, "pub": 1, "published_at": 1}
        )
        .sort("published_at", -1)
        .to_list(PROFILE_MAX)
    )
    return {"items": [{"pub": p["pub"], "title": p["title"], "language": p["language"],
                       "publishedAt": ms(p.get("published_at"))} for p in rows]}  # fmt: skip
