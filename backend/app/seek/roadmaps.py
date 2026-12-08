"""Learning paths 2.0: step-by-step role roadmaps (the roadmaps themselves are frontend data,
frontend/src/content/roadmaps/*.json). The server keeps each person's progress per roadmap, the "Notify me" taps on
roadmaps that are coming soon, and "Don't see your role?" requests (the words only, no person).

  GET  /api/me/roadmaps                       my progress on every roadmap + the roadmaps I asked to be told about
  GET  /api/me/roadmaps/{slug}                my progress on one
  PUT  /api/me/roadmaps/{slug} {level?, done?, known?, unknown?, cloud?, projects?}   autosave (fields given
                                              replace). Hands-on tasks (proof, done, show on the Job Profile) have
                                              their own routes with the done-lock: app/seek/roadmap_proofs.py; a
                                              `tasks` field sent here (an old page) is ignored.
  POST /api/me/roadmaps/{slug}/quiz {step, score, total}   a step quiz attempt: keeps the best score per step
  POST /api/me/roadmaps/{slug}/notify {on}    "Notify me" for a roadmap that is coming soon
  POST /api/me/roadmaps-request {q}           "Don't see your role?" (counted per IST day and word; no user id kept)
Admin ("dashboard"):
  GET  /api/admin/roadmaps                    Notify me counts per roadmap, and the role requests (last 90 days)

The old learning paths (/api/me/learn, app/seek/paths.py) and their progress are left as they are.
"""

import re
from datetime import timedelta
from typing import Any, Literal
from urllib.parse import urlparse

from fastapi import APIRouter, Query, Request
from pydantic import Field, field_validator

from app.admin.deps import AdminAuth
from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.db import DB, ROADMAP_INTEREST, ROADMAP_PROGRESS, ROADMAP_PROOFS, ROADMAP_REQUESTS
from app.core.errors import ApiError
from app.core.pii import has_id_number
from app.core.schemas import CamelModel
from app.core.time import ist_day, now
from app.me.service import ms
from app.trust import retention as R

me = APIRouter(prefix="/api/me", tags=["job seekers"])
admin = APIRouter(prefix="/api/admin", tags=["job seekers"])

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,59}$")
TOPIC = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
CONTACT = re.compile(r"@|\d{6,}")
REQUEST_RULES = [(20, timedelta(hours=1))]
FIELDS = ("level", "done", "known", "unknown", "cloud", "projects")
STEP = re.compile(r"^s[0-9]{1,2}$")
PASS_PCT = 70


async def _clean_progress(db, cutoff, cap: int) -> int:
    """Progress not changed for the retention time, with the task proof files that belong to it."""
    n = 0
    async for d in db[ROADMAP_PROGRESS].find({"updated_at": {"$lt": cutoff}}, {"user_id": 1, "slug": 1}).limit(cap):
        await db[ROADMAP_PROOFS].delete_many({"user_id": d.get("user_id"), "slug": d.get("slug")})
        n += (await db[ROADMAP_PROGRESS].delete_one({"_id": d["_id"], "updated_at": {"$lt": cutoff}})).deleted_count
    return n


R.register(R.DataType("roadmap_progress", "Learning path progress (topics ticked, level, project links, task proof)",
                      1095, 90, 1825, ROADMAP_PROGRESS, field="updated_at", clean=_clean_progress,
                      note="Deleted by the daily job 3 years after the last change (with its proof files), "
                           "or with the account"))  # fmt: skip
R.register(R.DataType("roadmap_interest", "Learning paths you asked to be told about (Notify me)", 730, 30, 1095,
                      ROADMAP_INTEREST, field="at", note="Deleted by the daily job, or with the account"))  # fmt: skip


async def _clean_requests(db, cutoff, cap: int) -> int:
    r = await db[ROADMAP_REQUESTS].delete_many({"day": {"$lt": ist_day(cutoff)}})
    return r.deleted_count


async def _no_person(db, uid: str) -> int:
    return 0  # role requests are not tied to a person


R.register(R.DataType("roadmap_requests", "Learning path role requests (words and a daily count; no person)",
                      365, 30, 730, clean=_clean_requests, erase=_no_person,
                      note="Deleted by the daily job after a year"))  # fmt: skip


def slug_of(slug: str) -> str:
    if not SLUG.match(slug or ""):
        raise ApiError(404, "not_found", "This learning path isn't here.")
    return slug


def _url(v: str) -> str:
    v = (v or "").strip()[:500]
    if not v:
        return ""
    if not v.startswith(("http://", "https://")):
        v = f"https://{v}"
    u = urlparse(v)
    if u.scheme not in ("http", "https") or "." not in (u.hostname or ""):
        raise ValueError("Add a full link, for example https://github.com/you/project")
    return v


class ProjectLinks(CamelModel):
    github: str = ""
    demo: str = ""

    @field_validator("github", "demo")
    @classmethod
    def _links(cls, v: str) -> str:
        return _url(v)


class ProgressIn(CamelModel):
    level: Literal["fresher", "mid", "senior"] | None = None
    done: list[str] | None = Field(None, max_length=400)
    known: list[str] | None = Field(None, max_length=40)
    unknown: list[str] | None = Field(None, max_length=40)
    cloud: Literal["aws", "azure", "gcp", ""] | None = None
    projects: dict[str, ProjectLinks] | None = Field(None, max_length=20)

    @field_validator("done", "known", "unknown")
    @classmethod
    def _ids(cls, v):
        if v is None:
            return v
        if any(not TOPIC.match(x or "") for x in v):
            raise ValueError("Unknown topic.")
        return sorted(set(v))

    @field_validator("projects")
    @classmethod
    def _pids(cls, v):
        if v is not None and any(not TOPIC.match(k) for k in v):
            raise ValueError("Unknown project.")
        return v


def view(doc: dict | None, slug: str) -> dict[str, Any]:
    from app.seek.roadmap_proofs import tasks_view

    d = doc or {}
    return {
        "slug": slug,
        "started": bool(doc),
        "level": d.get("level") or "",
        "done": d.get("done") or [],
        "known": d.get("known") or [],
        "unknown": d.get("unknown") or [],
        "cloud": d.get("cloud") or "",
        "projects": d.get("projects") or {},
        "tasks": tasks_view(d.get("tasks")),
        "quiz": d.get("quiz") or {},
        "updatedAt": ms(d.get("updated_at")),
    }


@me.get("/roadmaps")
async def mine(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    progress = [view(d, d["slug"]) async for d in db[ROADMAP_PROGRESS].find({"user_id": uid}).sort("updated_at", -1)]
    notify = [d["slug"] async for d in db[ROADMAP_INTEREST].find({"user_id": uid})]
    return {"progress": progress, "notify": notify}


@me.get("/roadmaps/{slug}")
async def one(slug: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    slug = slug_of(slug)
    return view(await db[ROADMAP_PROGRESS].find_one({"_id": f"{auth.user.id}:{slug}"}), slug)


@me.put("/roadmaps/{slug}")
async def save(slug: str, body: ProgressIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    slug = slug_of(slug)
    uid = auth.user.id
    t = now()
    patch: dict[str, Any] = {"updated_at": t}
    for k in FIELDS:
        v = getattr(body, k)
        if v is not None:
            patch[k] = {p: x.model_dump() for p, x in v.items()} if k == "projects" else v
    doc = await db[ROADMAP_PROGRESS].find_one_and_update(
        {"_id": f"{uid}:{slug}"},
        {"$set": patch, "$setOnInsert": {"user_id": uid, "slug": slug, "started_at": t}},
        upsert=True,
        return_document=True,
    )
    return view(doc, slug)


class QuizIn(CamelModel):
    step: str
    score: int = Field(ge=0, le=50)
    total: int = Field(ge=1, le=50)

    @field_validator("step")
    @classmethod
    def _step(cls, v: str) -> str:
        if not STEP.match(v or ""):
            raise ValueError("Unknown step.")
        return v


@me.post("/roadmaps/{slug}/quiz")
async def quiz(slug: str, body: QuizIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """A step quiz attempt (the questions and answers are frontend data; this keeps only the best score per step)."""
    slug = slug_of(slug)
    if body.score > body.total:
        raise ApiError(400, "bad_request", "The score can't be more than the questions.")
    uid = auth.user.id
    t = now()
    pct = round(100 * body.score / body.total)
    key = {"_id": f"{uid}:{slug}"}
    await db[ROADMAP_PROGRESS].update_one(
        key, {"$set": {"updated_at": t}, "$setOnInsert": {"user_id": uid, "slug": slug, "started_at": t}}, upsert=True
    )
    doc = await db[ROADMAP_PROGRESS].find_one(key) or {}
    best = (doc.get("quiz") or {}).get(body.step) or {}
    if pct >= best.get("pct", -1):
        best = {"pct": pct, "score": body.score, "total": body.total, "passed": pct >= PASS_PCT, "at": ms(t)}
        await db[ROADMAP_PROGRESS].update_one(key, {"$set": {f"quiz.{body.step}": best}})
    doc = await db[ROADMAP_PROGRESS].find_one(key)
    return view(doc, slug)


class NotifyIn(CamelModel):
    on: bool = True


@me.post("/roadmaps/{slug}/notify")
async def notify(slug: str, body: NotifyIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    slug = slug_of(slug)
    key = {"_id": f"{auth.user.id}:{slug}"}
    if body.on:
        await db[ROADMAP_INTEREST].update_one(
            key, {"$setOnInsert": {"user_id": auth.user.id, "slug": slug, "at": now()}}, upsert=True
        )
    else:
        await db[ROADMAP_INTEREST].delete_one(key)
    return {"slug": slug, "on": body.on}


def clean_word(q: str) -> str | None:
    w = re.sub(r"\s+", " ", (q or "").strip().lower())[:60].strip()
    if len(w) < 2 or CONTACT.search(w.replace(" ", "")) or has_id_number(w):
        return None
    return w


class RequestIn(CamelModel):
    q: str = Field(max_length=200)


@me.post("/roadmaps-request", status_code=204)
async def request_role(body: RequestIn, request: Request, auth: CustomerAuth, db: DB) -> None:
    w = clean_word(body.q)
    if not w:
        raise ApiError(400, "bad_request", "Type the job role, for example Pharmacist.")
    key = f"roadmap-request:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, REQUEST_RULES)
    await rate_limit.record(db, key)
    day = ist_day()
    await db[ROADMAP_REQUESTS].update_one(
        {"_id": f"{day}:{w}"}, {"$inc": {"n": 1}, "$setOnInsert": {"day": day, "q": w}}, upsert=True
    )


@admin.get("/roadmaps")
async def interest(db: DB, _: AdminAuth("dashboard"), days: int = Query(90, ge=1, le=365)) -> dict[str, Any]:
    counts = [
        {"slug": r["_id"], "n": r["n"]}
        async for r in await db[ROADMAP_INTEREST].aggregate(
            [{"$group": {"_id": "$slug", "n": {"$sum": 1}}}, {"$sort": {"n": -1, "_id": 1}}]
        )
    ]
    since = ist_day(now() - timedelta(days=days - 1))
    total: dict[str, int] = {}
    last: dict[str, str] = {}
    async for r in db[ROADMAP_REQUESTS].find({"day": {"$gte": since}}):
        total[r["q"]] = total.get(r["q"], 0) + r["n"]
        last[r["q"]] = max(last.get(r["q"], ""), r["day"])
    rows = sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))[:100]
    started = await db[ROADMAP_PROGRESS].count_documents({})
    return {
        "notify": counts,
        "requests": [{"q": q, "n": n, "last": last[q]} for q, n in rows],
        "started": started,
        "days": days,
    }
