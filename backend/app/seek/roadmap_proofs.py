"""Hands-on task proof for Learning paths 2.0: every roadmap task asks for one kind of proof (a GitHub repo link, any
https link, a file, or a short written answer; frontend/src/content/quizzes/<role>.json), and a task can only be
marked done once it has proof. A done task with proof can be shown on the Job Profile ("Projects from learning paths").

Stored in the person's roadmap progress (`roadmap_progress.tasks.<task id>`):
  {done, done_at, show, proof: {type: github | link | text | file, url | text | file: {id, name, type, size}, at}}
Files live in `roadmap_proofs` (one Mongo document per file, the bytes as BSON binary, like the profile photo and the
photos of past work), never at a public URL:
  - the owner always reads their own files;
  - others only while the task is done, has that file as its proof and "Show on my Job Profile" is on, and only where
    the Job Profile is shown to them (today: the person's expert, when the person shares their Job Profile; there is
    no public Job Profile page and companies see resumes, not the Job Profile).
Upload checks are on the server: the type comes from the first bytes (JPEG, PNG or PDF; the file name and the
browser's Content-Type are never trusted), at most 5 MB, counted while the body arrives. JPEG and PNG are re-encoded
so camera and location details (EXIF) never stay. Replacing or removing a proof deletes the old file.

The proof kind is the one the person chose on the task (the task's suggested kind is chosen at first; any other kind
can be used), stored as proof.type and checked by that kind. Replacing a proof with another kind is fine: the task
stays done, and an old file is deleted when the new proof is not that file.

Old progress keeps working: a task saved before proofs ({done, github}) shows its link as the proof when it is a
valid https link; a proof saved without a kind gets the kind its content shows; a tick without proof stays done,
shows "Add proof", and can't be shown on the Job Profile.

Practice points (app/seek/points.py): marking a task done with proof awards 25, once per task (undo and redo give
nothing more). That reply also carries share.firstSolve (true only that first time) for the page's Share button.

DPDP: purpose (show your own work, and on your Job Profile only when you tick it), retention (with the roadmap
progress: 3 years after the last change, or until removed or the account is deleted; schedule entry
"roadmap_proofs"), data export (app/hire/vetting/trust.py) and erase with the account (app/me/erase.py).

  PUT    /api/me/roadmaps/{slug}/tasks/{task}/proof {type, value}    a link, GitHub link or written answer
  PUT    /api/me/roadmap-proofs/{slug}/{task}?name=   raw file body   a JPG, PNG or PDF up to 5 MB
  DELETE /api/me/roadmaps/{slug}/tasks/{task}/proof                  removes it (and its file); the task is not done
  POST   /api/me/roadmaps/{slug}/tasks/{task}/done {done}            done needs proof
  POST   /api/me/roadmaps/{slug}/tasks/{task}/show {show}            needs done with proof
  GET    /api/me/roadmap-proofs/file/{id}                            the owner's file
  GET    /api/me/roadmaps-shown                                      what the Job Profile shows
"""

import io
import re
import secrets
from datetime import datetime, timedelta
from typing import Any, Literal
from urllib.parse import urlparse

from bson import Binary
from fastapi import APIRouter, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.core import rate_limit
from app.core.db import DB, POINTS_LEDGER, ROADMAP_PROGRESS, ROADMAP_PROOFS
from app.core.errors import ApiError
from app.core.filenames import slug as name_slug
from app.core.pii import has_id_number
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.seek import points
from app.seek import points_rules as P
from app.seek.roadmaps import slug_of, view
from app.trust import retention as R

me = APIRouter(prefix="/api/me", tags=["job seekers"])

TASK = re.compile(r"^s[0-9]{1,2}-task-[0-9]{1,2}$")
FILE_ID = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
GITHUB = re.compile(r"^https://github\.com/[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}(?:[/?#]\S*)?$")
MAX_BYTES = 5 * 1024 * 1024
MAX_URL = 500
MIN_WORDS = 40
MAX_TEXT = 3000
MAX_FILES = 40  # per person, across every roadmap
MAX_TOTAL = 60 * 1024 * 1024  # stored bytes per person
UPLOAD_RULES = [(30, timedelta(hours=1))]
TYPES = {"jpeg": "image/jpeg", "png": "image/png", "pdf": "application/pdf"}
EXT = {"jpeg": "jpg", "png": "png", "pdf": "pdf"}
BAD_FILE = ApiError(400, "bad_file", "Add a JPG, PNG or PDF file up to 5 MB.")
TOO_BIG = ApiError(413, "too_large", "Add a JPG, PNG or PDF file up to 5 MB.")


async def _clean_old(db, cutoff: datetime, cap: int) -> int:
    """A file whose roadmap progress is gone or has not changed for the retention time (the progress job removes
    both together; this catches anything left behind)."""
    n = 0
    async for f in db[ROADMAP_PROOFS].find({"created_at": {"$lt": cutoff}}, {"user_id": 1, "slug": 1}).limit(cap):
        p = await db[ROADMAP_PROGRESS].find_one({"_id": f"{f['user_id']}:{f['slug']}"}, {"updated_at": 1})
        if not p or (p.get("updated_at") and p["updated_at"] < cutoff):
            n += (await db[ROADMAP_PROOFS].delete_one({"_id": f["_id"]})).deleted_count
    return n


R.register(R.DataType("roadmap_proofs", "Proof for learning path tasks (links, written answers and files you add)",
                      1095, 90, 1825, ROADMAP_PROOFS, clean=_clean_old,
                      note="Kept to show your own work, and on your Job Profile only when you tick it. Deleted when "
                           "you replace or remove it, with the learning path progress (3 years after the last "
                           "change), or with the account"))  # fmt: skip


# --- validation (the same rules as frontend/src/lib/taskProof.js) ------------------------------------------------


def words(text: str) -> int:
    return len((text or "").split())


def check_link(v: str, github: bool = False) -> str:
    v = (v or "").strip()
    if not v or len(v) > MAX_URL or re.search(r"\s", v):
        raise ApiError(400, "bad_proof", "Add a full link, for example https://example.com/your-work")
    if github:
        if not GITHUB.match(v):
            raise ApiError(400, "bad_proof", "Add a GitHub repo link, for example https://github.com/you/project")
        return v
    u = urlparse(v)
    if u.scheme != "https" or not u.hostname or "." not in u.hostname or u.username or u.password:
        raise ApiError(400, "bad_proof", "Add a full https link, for example https://example.com/your-work")
    return v


def check_text(v: str) -> str:
    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", (v or "")).strip()
    if len(v) > MAX_TEXT:
        raise ApiError(400, "bad_proof", f"Keep your answer under {MAX_TEXT} characters.")
    if words(v) < MIN_WORDS:
        raise ApiError(400, "bad_proof", f"Write at least {MIN_WORDS} words.")
    if has_id_number(v):
        raise ApiError(400, "bad_proof", "Please take out ID numbers before you save.")
    return v


def clean_proof(kind: str, value: str) -> dict[str, Any]:
    if kind == "text":
        return {"type": "text", "text": check_text(value)}
    return {"type": kind, "url": check_link(value, github=kind == "github")}


def sniff(head: bytes) -> str | None:
    """The file type from its first bytes only."""
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"%PDF-"):
        return "pdf"
    return None


def clean_file(raw: bytes) -> tuple[str, bytes]:
    """(kind, bytes to store): the type sniffed, images opened and re-encoded without EXIF, anything else refused."""
    if not raw or len(raw) > MAX_BYTES:
        raise TOO_BIG if raw else BAD_FILE
    kind = sniff(raw[:8])
    if kind is None:
        raise BAD_FILE
    if kind == "pdf":
        if b"%%EOF" not in raw[-2048:]:
            raise BAD_FILE  # not a whole PDF
        return kind, raw
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format != kind.upper():
            raise BAD_FILE
        if img.width * img.height > 50_000_000:
            raise BAD_FILE  # a decompression bomb, not a photo
        img = ImageOps.exif_transpose(img)
        out = io.BytesIO()
        if kind == "jpeg":
            img.convert("RGB").save(out, "JPEG", quality=88)
        else:
            img.save(out, "PNG", optimize=True)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        raise BAD_FILE from None
    return kind, out.getvalue()


# --- reading old and new task records -----------------------------------------------------------------------------


def _valid_link(v: str) -> dict[str, Any] | None:
    try:
        url = check_link(v)
    except ApiError:
        return None
    return {"type": "github" if GITHUB.match(url) else "link", "url": url}


def proof_of(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    """The task's proof: a saved one (with the kind the person chose), or an old GitHub link that passes today's link
    check. A proof saved without a kind gets the kind its content shows; the page then uses the task's suggested
    kind where the content fits it (frontend/src/lib/taskProof.js, proofKind)."""
    v = raw or {}
    p = v.get("proof")
    if isinstance(p, dict) and p.get("type") in ("github", "link", "text", "file"):
        return p
    if isinstance(p, dict) and not p.get("type"):
        if isinstance(p.get("file"), dict) and p["file"].get("id"):
            return {**p, "type": "file"}
        if isinstance(p.get("text"), str) and p["text"].strip():
            return {**p, "type": "text"}
        if p.get("url"):
            link = _valid_link(str(p["url"]))
            if link:
                return {**p, **link}
    if v.get("github"):
        return _valid_link(v["github"])
    return None


def proof_out(p: dict[str, Any] | None) -> dict[str, Any] | None:
    if not p:
        return None
    out: dict[str, Any] = {"type": p["type"]}
    if p["type"] == "text":
        out["text"] = p.get("text") or ""
    elif p["type"] == "file":
        f = p.get("file") or {}
        out["file"] = {"id": f.get("id"), "name": f.get("name") or "", "type": f.get("type"), "size": f.get("size")}
    else:
        out["url"] = p.get("url") or ""
    if p.get("at"):
        out["at"] = ms(p["at"])
    return out


def task_view(raw: dict[str, Any] | None) -> dict[str, Any]:
    v = raw or {}
    p = proof_of(v)
    done = bool(v.get("done"))
    show = bool(v.get("show")) and done and bool(p)
    out = {"done": done, "proof": proof_out(p), "show": show, "needsProof": done and not p}
    if v.get("github") and not v.get("proof") and not p:
        out["github"] = v["github"]  # an old link that no longer passes: shown in the box to fix
    return out


def tasks_view(tasks: dict[str, Any] | None) -> dict[str, Any]:
    return {k: task_view(v) for k, v in (tasks or {}).items()}


# --- routes -------------------------------------------------------------------------------------------------------


def task_of(tid: str) -> str:
    if not TASK.match(tid or ""):
        raise ApiError(404, "not_found", "This task isn't here.")
    return tid


async def _task(db, uid: str, slug: str, tid: str) -> dict[str, Any]:
    doc = await db[ROADMAP_PROGRESS].find_one({"_id": f"{uid}:{slug}"}, {f"tasks.{tid}": 1})
    return ((doc or {}).get("tasks") or {}).get(tid) or {}


async def _write(db, uid: str, slug: str, sets: dict[str, Any], unset: dict[str, Any] | None = None) -> dict:
    t = now()
    upd: dict[str, Any] = {
        "$set": {**sets, "updated_at": t},
        "$setOnInsert": {"user_id": uid, "slug": slug, "started_at": t},
    }
    if unset:
        upd["$unset"] = unset
    key = {"_id": f"{uid}:{slug}"}
    return await db[ROADMAP_PROGRESS].find_one_and_update(key, upd, upsert=True, return_document=True)


async def _drop_file(db, uid: str, old: dict[str, Any] | None, keep: str | None = None) -> None:
    f = ((old or {}).get("proof") or {}).get("file") or {}
    if f.get("id") and f["id"] != keep:
        await db[ROADMAP_PROOFS].delete_one({"_id": f["id"], "user_id": uid})


async def _set_proof(db, uid: str, slug: str, tid: str, proof: dict[str, Any]) -> dict[str, Any]:
    old = await _task(db, uid, slug, tid)
    doc = await _write(db, uid, slug, {f"tasks.{tid}.proof": {**proof, "at": now()}}, {f"tasks.{tid}.github": ""})
    await _drop_file(db, uid, old, keep=(proof.get("file") or {}).get("id"))
    return view(doc, slug)


class ProofIn(CamelModel):
    type: Literal["github", "link", "text"]
    value: str = Field(max_length=MAX_TEXT + 1000)


@me.put("/roadmaps/{slug}/tasks/{tid}/proof")
async def put_proof(slug: str, tid: str, body: ProofIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    slug, tid = slug_of(slug), task_of(tid)
    return await _set_proof(db, auth.user.id, slug, tid, clean_proof(body.type, body.value))


async def read_limited(request: Request, limit: int = MAX_BYTES) -> bytes:
    """The raw body, stopped as soon as it is over the limit (BodyLimit also refuses a larger Content-Length)."""
    buf = bytearray()
    async for chunk in request.stream():
        buf.extend(chunk)
        if len(buf) > limit:
            raise TOO_BIG
    return bytes(buf)


@me.put("/roadmap-proofs/{slug}/{tid}")
async def put_file(slug: str, tid: str, request: Request, auth: CustomerAuth, db: DB, name: str = "") -> dict[str, Any]:
    slug, tid = slug_of(slug), task_of(tid)
    uid = auth.user.id
    key = f"roadmap-proof:{uid}"
    await rate_limit.check(db, key, UPLOAD_RULES)
    kind, data = clean_file(await read_limited(request))
    old = await _task(db, uid, slug, tid)
    old_id = ((old.get("proof") or {}).get("file") or {}).get("id")
    have = [f async for f in db[ROADMAP_PROOFS].find({"user_id": uid, "_id": {"$ne": old_id}}, {"size": 1})]
    if len(have) >= MAX_FILES or sum(f.get("size", 0) for f in have) + len(data) > MAX_TOTAL:
        raise ApiError(409, "too_many_files", "You have added a lot of files. Remove some old proof files first.")
    await rate_limit.record(db, key)
    fid = secrets.token_urlsafe(18)
    shown = (name_slug(re.sub(r"\.[A-Za-z0-9]{1,5}$", "", name or ""), 60) or "proof") + "." + EXT[kind]
    meta = {"id": fid, "name": shown, "type": TYPES[kind], "size": len(data)}
    row = {"_id": fid, "user_id": uid, "slug": slug, "task": tid, "name": shown, "type": TYPES[kind],
           "size": len(data), "data": Binary(data), "created_at": now()}  # fmt: skip
    await db[ROADMAP_PROOFS].insert_one(row)
    return await _set_proof(db, uid, slug, tid, {"type": "file", "file": meta})


@me.delete("/roadmaps/{slug}/tasks/{tid}/proof")
async def delete_proof(slug: str, tid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """No proof means not done (and not shown); the file goes too."""
    slug, tid = slug_of(slug), task_of(tid)
    uid = auth.user.id
    old = await _task(db, uid, slug, tid)
    sets = {f"tasks.{tid}.done": False, f"tasks.{tid}.show": False}
    doc = await _write(db, uid, slug, sets, {f"tasks.{tid}.proof": "", f"tasks.{tid}.github": ""})
    await _drop_file(db, uid, old)
    return view(doc, slug)


class DoneIn(CamelModel):
    done: bool


@me.post("/roadmaps/{slug}/tasks/{tid}/done")
async def set_done(slug: str, tid: str, body: DoneIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    slug, tid = slug_of(slug), task_of(tid)
    uid = auth.user.id
    if body.done:
        if not proof_of(await _task(db, uid, slug, tid)):
            raise ApiError(409, "proof_needed", "Add your proof first, then mark the task as done.")
        award = P.award_key(uid, "proof", f"{slug}:{tid}")
        first = not await db[POINTS_LEDGER].find_one({"_id": award}, {"_id": 1})  # never done with proof before
        doc = await _write(db, uid, slug, {f"tasks.{tid}.done": True, f"tasks.{tid}.done_at": now()})
        await points.on_proof(db, uid, slug, tid)  # practice points: 25, once per task even after an undo
        # share after practice: a Share button only the first time this task is done with proof (never after a redo)
        return {**view(doc, slug), "share": {"firstSolve": first}}
    else:  # undo done: hidden from the Job Profile again
        doc = await _write(db, uid, slug, {f"tasks.{tid}.done": False, f"tasks.{tid}.show": False})
    return view(doc, slug)


class ShowIn(CamelModel):
    show: bool


@me.post("/roadmaps/{slug}/tasks/{tid}/show")
async def set_show(slug: str, tid: str, body: ShowIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    slug, tid = slug_of(slug), task_of(tid)
    uid = auth.user.id
    if body.show:
        raw = await _task(db, uid, slug, tid)
        if not raw.get("done") or not proof_of(raw):
            raise ApiError(409, "not_done", "Mark the task as done with proof before you show it on your Job Profile.")
    return view(await _write(db, uid, slug, {f"tasks.{tid}.show": body.show}), slug)


def file_response(f: dict[str, Any]) -> Response:
    """A stored proof file, sent so the browser can't treat it as anything else."""
    kind = f.get("type") if f.get("type") in TYPES.values() else "application/octet-stream"
    ext = {v: EXT[k] for k, v in TYPES.items()}.get(kind, "bin")
    how = "inline" if kind.startswith("image/") else "attachment"
    return Response(
        bytes(f["data"]),
        media_type=kind,
        headers={
            "Content-Disposition": f'{how}; filename="Nm7_task_proof.{ext}"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; sandbox",
            "Cache-Control": "private, no-store",
            "Cross-Origin-Resource-Policy": "same-site",
        },
    )


@me.get("/roadmap-proofs/file/{fid}")
async def get_file(fid: str, auth: CustomerAuth, db: DB) -> Response:
    """Owner only: anyone else gets "not found", even with the id."""
    f = await db[ROADMAP_PROOFS].find_one({"_id": fid, "user_id": auth.user.id}) if FILE_ID.match(fid or "") else None
    if not f:
        raise ApiError(404, "not_found", "This file isn't here.")
    return file_response(f)


# --- the Job Profile: "Projects from learning paths" ----------------------------------------------------------------


async def shown_items(db, uid: str) -> list[dict[str, Any]]:
    """Done tasks with proof that the person chose to show, nothing else (never written into the Job Profile)."""
    out = []
    async for d in db[ROADMAP_PROGRESS].find({"user_id": uid, "tasks": {"$exists": True}}, {"slug": 1, "tasks": 1}):
        for tid, raw in (d.get("tasks") or {}).items():
            v = task_view(raw)
            if v["show"] and TASK.match(tid):
                done_at = ms((raw or {}).get("done_at"))
                out.append({"slug": d["slug"], "taskId": tid, "proof": v["proof"], "doneAt": done_at})
    out.sort(key=lambda x: (x["slug"], [int(n) for n in re.findall(r"\d+", x["taskId"])]))
    return out


async def shown_file(db, uid: str, fid: str) -> dict[str, Any] | None:
    """The file, only while its task is done, has this file as its proof and is shown on the Job Profile."""
    if not FILE_ID.match(fid or ""):
        return None
    f = await db[ROADMAP_PROOFS].find_one({"_id": fid, "user_id": uid})
    if not f:
        return None
    raw = await _task(db, uid, f["slug"], f["task"])
    v = task_view(raw)
    if not v["show"] or ((v["proof"] or {}).get("file") or {}).get("id") != fid:
        return None
    return f


@me.get("/roadmaps-shown")
async def mine_shown(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return {"items": await shown_items(db, auth.user.id)}


async def export(db, uid: str) -> dict[str, Any]:
    """For the data export: the progress (with proofs) and the proof files (details; the files themselves can be
    downloaded from each task)."""
    return {
        "progress": [view(d, d["slug"]) async for d in db[ROADMAP_PROGRESS].find({"user_id": uid})],
        "proofFiles": [
            {"id": f["_id"], "roadmap": f["slug"], "task": f["task"], "name": f.get("name"), "type": f.get("type"),
             "size": f.get("size"), "createdAt": f["created_at"].isoformat() if f.get("created_at") else None}
            async for f in db[ROADMAP_PROOFS].find({"user_id": uid}, {"data": 0})
        ],
    }  # fmt: skip
