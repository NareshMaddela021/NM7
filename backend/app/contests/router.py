# ruff: noqa: E501  (dense docstring)
"""Contest endpoints (the rules: app/contests/*.py; the database work: service.py).

Students (signed in):
  GET    /api/me/contests                          {rules, schedule, next, thisWeek, past, alert}
  GET    /api/me/contests/{cid}                    {contest, problems, rules, result, honesty, pasteBlocked, practice}
  POST   /api/me/contests/{cid}/register {anonymous?}   free; open until the start (409 registration_closed)
  DELETE /api/me/contests/{cid}/register           before the start only
  PUT    /api/me/contests/{cid}/settings {anonymous}    Show as Anonymous on the leaderboard
  POST   /api/me/contests/{cid}/honesty {kind: tab | fullscreen}   a warning count only
  GET    /api/me/contests/{cid}/problems/{pid}     409 not_started before the start; never the hidden tests
  POST   /api/me/contests/{cid}/problems/{pid}/run {language, code}       visible samples only
  POST   /api/me/contests/{cid}/problems/{pid}/submit {language, code, mode: contest | practice}
                                                   contest: only while live (409 contest_over at or after the end);
                                                   practice: only after the end, no rank, no points
  GET    /api/me/contests/{cid}/board              {rows, me, total, phase, final, refreshSeconds}
  GET    /api/me/contests/{cid}/share              {rank, total, text}: "Rank N of M" once final

Admin -> Practice -> Contests ("jobs" to read and to change; every change is audited):
  GET    /api/admin/contests                       contests with live participant counts and open flags
  POST   /api/admin/contests {kind, title, startAt, minutes}
  GET    /api/admin/contests/{cid}                 the contest, its problems in full (tests, solutions), flags
  PUT    /api/admin/contests/{cid} {title?, startAt?, minutes?}    before the start only
  POST   /api/admin/contests/{cid}/problems {problem | fromProblem}   write a problem, or pick one from a past contest
  PUT    /api/admin/contests/{cid}/problems/{pid} {problem}           an edit clears its validation
  DELETE /api/admin/contests/{cid}/problems/{pid}
  POST   /api/admin/contests/{cid}/import {data, replace?}   a draft only: the parsed contents of a problems file
                                                   the admin keeps outside the repo (importer.py's format and
                                                   checks); stored not validated
  POST   /api/admin/contests/{cid}/validate        every reference solution through the code sandbox
  POST   /api/admin/contests/{cid}/publish         the gate: every problem checked and validated
  POST   /api/admin/contests/{cid}/unpublish       before the start only
  GET    /api/admin/contests/{cid}/preview         the problems as students will see them at the start
  POST   /api/admin/contests/flags/{fid} {decision: keep | disqualify:<who> | both, reason}
"""

from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.contests import importer as IM
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import service as SV
from app.contests import sources as SR
from app.contests.schedule import utc
from app.core.db import CONTEST_FLAGS, CONTEST_PROBLEMS, CONTESTS, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms

me = APIRouter(prefix="/api/me/contests", tags=["contests"])
admin = APIRouter(prefix="/api/admin/contests", tags=["contests"])

Lang = Literal["python", "javascript", "java", "cpp"]
MAX_PROBLEMS = 10


class RegisterIn(CamelModel):
    anonymous: bool = False


class AnonIn(CamelModel):
    anonymous: bool


class HonestyIn(CamelModel):
    kind: Literal["tab", "fullscreen"]


class CodeIn(CamelModel):
    language: Lang
    code: str = Field(max_length=SR.MAX_CODE)
    mode: Literal["contest", "practice"] = "contest"


@me.get("")
async def overview(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.overview(db, auth.user.id)


@me.get("/{cid}")
async def detail(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.detail(db, cid, auth.user.id)


@me.post("/{cid}/register")
async def register(cid: str, body: RegisterIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.register(db, cid, auth.user.id, body.anonymous)


@me.delete("/{cid}/register")
async def unregister(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.unregister(db, cid, auth.user.id)


@me.put("/{cid}/settings")
async def settings(cid: str, body: AnonIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.set_anonymous(db, cid, auth.user.id, body.anonymous)


@me.post("/{cid}/honesty")
async def honesty(cid: str, body: HonestyIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.honesty(db, cid, auth.user.id, body.kind)


@me.get("/{cid}/problems/{pid}")
async def problem(cid: str, pid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.problem(db, cid, pid, auth.user.id)


@me.post("/{cid}/problems/{pid}/run")
async def run(cid: str, pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.run(db, cid, pid, auth.user.id, body.language, body.code)


@me.post("/{cid}/problems/{pid}/submit")
async def submit(cid: str, pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    at = now()  # the moment the request reached the server: the only clock that counts
    return await SV.submit(db, cid, pid, auth.user.id, body.language, body.code, body.mode, at)


@me.get("/{cid}/board")
async def board(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.board(db, cid, auth.user.id)


@me.get("/{cid}/share")
async def share(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await SV.share_line(db, cid, auth.user.id)


# ---------- Admin ----------


class ContestIn(CamelModel):
    kind: str = Field("coding", max_length=20)
    title: str = Field(min_length=3, max_length=120)
    start_at: int  # ms since 1970 (UTC)
    minutes: int = Field(90, ge=15, le=600)


class ContestEdit(CamelModel):
    title: str | None = Field(None, min_length=3, max_length=120)
    start_at: int | None = None
    minutes: int | None = Field(None, ge=15, le=600)


class TestIn(CamelModel):
    stdin: str = Field("", max_length=SR.MAX_IO)
    expected: str = Field(max_length=SR.MAX_IO)
    note: str = Field("", max_length=300)


class ProblemIn(CamelModel):
    title: str = Field(max_length=120)
    level: Literal["easy", "medium", "hard"]
    points: int = Field(ge=1, le=20)
    statement: str = Field(max_length=8000)
    input_format: str = Field("", max_length=2000)
    output_format: str = Field("", max_length=2000)
    constraints: str = Field("", max_length=1000)
    samples: list[TestIn] = Field(max_length=SR.MAX_SAMPLES)
    hidden: list[TestIn] = Field(max_length=SR.MAX_HIDDEN)
    reference: dict[str, str] = Field(default_factory=dict)
    explanation: str = Field("", max_length=8000)


class AddProblemIn(CamelModel):
    problem: ProblemIn | None = None
    from_problem: str | None = Field(None, max_length=120)  # pick: copy a problem from another contest


class ImportIn(CamelModel):
    data: Any  # the uploaded file's JSON: {"problems": [...]}
    replace: bool = False


class DecisionIn(CamelModel):
    decision: str = Field(max_length=80)  # keep | disqualify:<user id> | both
    reason: str = Field(max_length=500)


def _dt(v: int):
    from datetime import UTC, datetime

    return datetime.fromtimestamp(v / 1000, UTC)


def _problem_doc(p: ProblemIn) -> dict[str, Any]:
    d = p.model_dump()
    d["reference"] = {k: v for k, v in d["reference"].items() if k in SR.LANGS and v.strip()}
    return d


def max_problems(c: dict[str, Any] | None) -> int:
    """How many problems a contest may hold: MAX_PROBLEMS, or more when its kind needs more (the Aptitude Sprint's 30)."""
    kind = K.KINDS.get((c or {}).get("kind") or "")
    return max(MAX_PROBLEMS, kind.problems if kind else 0)


def read_upload(data: Any, most: int = MAX_PROBLEMS) -> list[dict[str, Any]]:
    """An uploaded problems file, checked in memory like importer.read_file. Raises ImportRefused with every issue."""
    problems = data.get("problems") if isinstance(data, dict) else None
    if not isinstance(problems, list) or not problems:
        raise IM.ImportRefused('The file needs {"problems": [...]} with at least one problem.')
    if len(problems) > most:
        raise IM.ImportRefused(f"A contest has at most {most} problems.")
    issues: list[str] = []
    keys: set[str] = set()
    for i, q in enumerate(problems):
        if not isinstance(q, dict):
            issues.append(f"Problem {i + 1}: not an object")
            continue
        key = str(q.get("key") or "").strip()
        if not key or key in keys:
            issues.append(f"Problem {i + 1}: needs a unique key")
        keys.add(key)
        src = q.get("source") or "coding"
        try:
            source = SR.get(src)
        except KeyError:
            issues.append(f"Problem {i + 1}: unknown source {src!r}")
            continue
        issues += [f"Problem {i + 1} ({key}): {m}" for m in source.check(q)]
    if issues:
        raise IM.ImportRefused("; ".join(issues))
    return problems


async def _editable(db, cid: str) -> dict[str, Any]:
    c = await SV.contest_or_404(db, cid, admin=True)
    if c.get("status") != "draft" and utc(c["start_at"]) <= now():
        raise ApiError(409, "started", "This contest has started; its problems can't change now.")
    return c


@admin.get("")
async def list_(db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    t = now()
    rows = [await SV.admin_card(db, c, t) async for c in db[CONTESTS].find({}).sort("start_at", -1).limit(60)]
    return {"contests": rows, "kinds": [{"key": k.key, "label": k.label} for k in K.KINDS.values()]}


@admin.post("")
async def create(body: ContestIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    kind = K.KINDS.get(body.kind)
    if not kind:
        raise ApiError(400, "kind", "Pick a contest kind.")
    start = _dt(body.start_at)
    if start <= now():
        raise ApiError(400, "start", "Pick a start time in the future.")
    from app.contests.schedule import ist_day

    cid = f"{kind.key}-{ist_day(start)}"
    if await db[CONTESTS].find_one({"_id": cid}, {"_id": 1}):
        cid = f"{cid}-{int(start.timestamp()) % 100000}"
    doc = {"_id": cid, "kind": kind.key, "title": body.title.strip(), "start_at": start, "end_at": start + timedelta(minutes=body.minutes),
           "status": "draft", "scoring": kind.scoring, "auto": False, "created_at": now(), "created_by": auth.user.id}  # fmt: skip
    await db[CONTESTS].insert_one(doc)
    await audit(
        db,
        auth.user.id,
        "contest.created",
        target=cid,
        data={"kind": kind.key, "start": ms(start)},
        ip=client_ip(request),
    )
    return await one(cid, db, auth)


@admin.get("/{cid}")
async def one(cid: str, db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    c = await SV.contest_or_404(db, cid, admin=True)
    t = now()
    probs = await SV.problems_of(db, cid)
    flags = [{"id": f["_id"], "problem": f["pid"], "language": f.get("language"), "users": f["users"], "similarity": f.get("similarity"),
              "tabs": f.get("tabs") or {}, "state": f.get("state"), "reason": f.get("reason"), "decision": f.get("decision")}
             async for f in db[CONTEST_FLAGS].find({"contest_id": cid}).sort([("state", -1), ("similarity", -1)])]  # fmt: skip
    from app.core.db import USERS

    ids = sorted({u for f in flags for u in f["users"]})
    names = (
        {u["_id"]: u.get("name") or "" async for u in db[USERS].find({"_id": {"$in": ids}}, {"name": 1})} if ids else {}
    )
    for f in flags:
        f["people"] = [
            {"id": u, "name": names.get(u) or "Deleted account", "tabs": f["tabs"].get(u, 0)} for u in f["users"]
        ]
    return {"contest": await SV.admin_card(db, c, t), "problems": [SV.admin_problem(p) for p in probs], "flags": flags,
            "issues": SV.publish_issues(c, probs, t) if c.get("status") == "draft" else []}  # fmt: skip


@admin.put("/{cid}")
async def edit(cid: str, body: ContestEdit, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    c = await _editable(db, cid)
    patch: dict[str, Any] = {}
    if body.title:
        patch["title"] = body.title.strip()
    start = _dt(body.start_at) if body.start_at else utc(c["start_at"])
    if body.start_at:
        if start <= now():
            raise ApiError(400, "start", "Pick a start time in the future.")
        patch["start_at"] = start
    if body.start_at or body.minutes:
        mins = body.minutes or int((utc(c["end_at"]) - utc(c["start_at"])).total_seconds() // 60)
        patch["end_at"] = start + timedelta(minutes=mins)
    if patch:
        await db[CONTESTS].update_one({"_id": cid}, {"$set": patch})
        await audit(
            db,
            auth.user.id,
            "contest.edited",
            target=cid,
            data={k: (ms(v) if hasattr(v, "timestamp") else v) for k, v in patch.items()},
            ip=client_ip(request),
        )
    return await one(cid, db, auth)


@admin.post("/{cid}/problems")
async def add_problem(
    cid: str, body: AddProblemIn, request: Request, db: DB, auth: AdminAuth("jobs")
) -> dict[str, Any]:
    c = await _editable(db, cid)
    order = await db[CONTEST_PROBLEMS].count_documents({"contest_id": cid})
    if order >= max_problems(c):
        raise ApiError(400, "too_many", f"A contest has at most {max_problems(c)} problems.")
    if body.from_problem:
        src = await db[CONTEST_PROBLEMS].find_one({"_id": body.from_problem})
        if not src or src["contest_id"] == cid:
            raise ApiError(404, "not_found", "That problem isn't here.")
        doc = {k: v for k, v in src.items() if k not in ("_id", "contest_id", "order", "created_at", "updated_at")}
        doc["picked_from"] = src["_id"]
    elif body.problem:
        kind = K.KINDS.get(c.get("kind") or "")
        doc = {**_problem_doc(body.problem), "source": kind.source if kind else "coding", "validated": {"ok": False}}
        if RU.own_page(c):  # the form writes coding problems; other sources come in through Import from file
            raise ApiError(400, "source", "Add this contest's problems with Import from file.")
        doc = {**_problem_doc(body.problem), "source": "coding", "validated": {"ok": False}}
    else:
        raise ApiError(400, "problem", "Write a problem or pick one.")
    pid = f"{cid}:p{order + 1}"
    while await db[CONTEST_PROBLEMS].find_one({"_id": pid}, {"_id": 1}):
        pid += "x"
    t = now()
    await db[CONTEST_PROBLEMS].insert_one(
        {**doc, "_id": pid, "contest_id": cid, "order": order, "created_at": t, "updated_at": t}
    )
    await audit(
        db,
        auth.user.id,
        "contest.problem_added",
        target=cid,
        data={"problem": pid, "from": body.from_problem},
        ip=client_ip(request),
    )
    return await one(cid, db, auth)


@admin.put("/{cid}/problems/{pid}")
async def edit_problem(
    cid: str, pid: str, body: AddProblemIn, request: Request, db: DB, auth: AdminAuth("jobs")
) -> dict[str, Any]:
    await _editable(db, cid)
    if not body.problem:
        raise ApiError(400, "problem", "Send the problem.")
    old = await db[CONTEST_PROBLEMS].find_one({"_id": pid, "contest_id": cid}, {"source": 1})
    if old and (old.get("source") or "coding") != "coding":  # the form is for coding problems only
        raise ApiError(400, "source", "Change this problem by importing it again from a file.")
    r = await db[CONTEST_PROBLEMS].update_one({"_id": pid, "contest_id": cid},
                                              {"$set": {**_problem_doc(body.problem), "validated": {"ok": False}, "updated_at": now()}})  # fmt: skip
    if not r.matched_count:
        raise ApiError(404, "not_found", "This problem isn't here.")
    await audit(db, auth.user.id, "contest.problem_edited", target=cid, data={"problem": pid}, ip=client_ip(request))
    return await one(cid, db, auth)


@admin.delete("/{cid}/problems/{pid}")
async def delete_problem(cid: str, pid: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    await _editable(db, cid)
    await db[CONTEST_PROBLEMS].delete_one({"_id": pid, "contest_id": cid})
    for i, p in enumerate(await SV.problems_of(db, cid)):
        await db[CONTEST_PROBLEMS].update_one({"_id": p["_id"]}, {"$set": {"order": i}})
    await audit(db, auth.user.id, "contest.problem_deleted", target=cid, data={"problem": pid}, ip=client_ip(request))
    return await one(cid, db, auth)


@admin.post("/{cid}/import")
async def import_file(cid: str, body: ImportIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    c = await SV.contest_or_404(db, cid, admin=True)
    most = max_problems(c)
    try:
        problems = read_upload(body.data, most)
        kind = K.KINDS.get(c.get("kind") or "")
        if kind and RU.own_page(c) and any((q.get("source") or "coding") != kind.source for q in problems):
            raise IM.ImportRefused(f'The {kind.label} takes only problems with "source": "{kind.source}".')
        have = {p["_id"] for p in await SV.problems_of(db, cid)}
        if len(have | {f"{cid}:{str(q['key']).strip()}" for q in problems}) > most:
            raise IM.ImportRefused(f"A contest has at most {most} problems; remove some first.")
        out = await IM.import_problems(db, cid, problems, replace=body.replace)
    except IM.ImportRefused as e:
        raise ApiError(400, "import", str(e)[:2000]) from e
    await audit(db, auth.user.id, "contest.imported", target=cid, data=out, ip=client_ip(request))
    return {"imported": out, **(await one(cid, db, auth))}


@admin.post("/{cid}/validate")
async def validate(cid: str, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    c = await _editable(db, cid)
    return {"results": await SV.validate(db, c, auth.user.id), **(await one(cid, db, auth))}


@admin.post("/{cid}/publish")
async def publish(cid: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    c = await SV.contest_or_404(db, cid, admin=True)
    if c.get("status") != "draft":
        raise ApiError(409, "not_draft", "This contest is already published.")
    issues = SV.publish_issues(c, await SV.problems_of(db, cid), now())
    if issues:
        raise ApiError(409, "not_ready", "This contest can't be published yet.", extra={"issues": issues})
    await db[CONTESTS].update_one(
        {"_id": cid, "status": "draft"},
        {"$set": {"status": "published", "published_at": now(), "published_by": auth.user.id}},
    )
    await audit(db, auth.user.id, "contest.published", target=cid, ip=client_ip(request))
    return await one(cid, db, auth)


@admin.post("/{cid}/unpublish")
async def unpublish(cid: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    c = await SV.contest_or_404(db, cid, admin=True)
    if c.get("status") != "published" or utc(c["start_at"]) <= now():
        raise ApiError(409, "started", "Only a published contest that hasn't started can go back to draft.")
    await db[CONTESTS].update_one({"_id": cid}, {"$set": {"status": "draft"}})
    await audit(db, auth.user.id, "contest.unpublished", target=cid, ip=client_ip(request))
    return await one(cid, db, auth)


@admin.get("/{cid}/preview")
async def preview(cid: str, db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    """What students will see when it starts (never the hidden tests or solutions)."""
    c = await SV.contest_or_404(db, cid, admin=True)
    at = utc(c["start_at"])
    live = {**c, "status": "published"}
    return {"problems": [RU.problem_view(p, live, at, i) for i, p in enumerate(await SV.problems_of(db, cid))]}


@admin.post("/flags/{fid}")
async def decide(fid: str, body: DecisionIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    if not (body.decision in ("keep", "both") or body.decision.startswith("disqualify:")):
        raise ApiError(400, "decision", "Pick Keep or Disqualify.")
    return await SV.decide_flag(db, fid, body.decision, body.reason, auth.user.id, client_ip(request))
