"""The Beginner Contest's student API (C5). Everything is decided on the server: the phase by the server's clock,
the timer lock (rules.require_live with the time the request arrived, no grace, as the core), who may enter
(service.entry_check, the kind's extra["entry_check"]: new to coding, from records before the contest's IST day) and
what of a problem may leave the server (rules.problem_view: nothing before the start).

These are the ONLY student routes for a beginner contest: its audience is "beginner", so the core's /api/me/contests
routes (rules.is_public) answer 404 for it, and nothing there can skip the beginner check or the basics judge.

  GET  /api/contests/beginner                       the current or next Beginner Contest as I may see it
                                                    (beginner.view), or the last one (practise-after) when none is
                                                    coming; {contest: null} when none is published yet (drafts are
                                                    never shown; their problems come from the admin's importer)
  POST /api/contests/beginner/{id}/register         {anonymous}: free, open until the start, new to coding only (403
                                                    not_eligible with the friendly note for everyone else)
  POST /api/contests/beginner/{id}/problems/{pid}/run     {language, code}: the visible samples only
  POST /api/contests/beginner/{id}/problems/{pid}/submit  {language, code}: samples + hidden tests; counted while live
                                                    for registered, eligible people; after the end anyone may submit
                                                    in practise-after mode (stored with practice: true, never ranked)
  GET  /api/contests/beginner/{id}/board            the contest board (rank, name, college, score, solved, time; own
                                                    row pinned, blocks and Show as Anonymous respected): from the start

Code runs in the T14 sandbox chosen in Admin (app/trust/code/service.py provider_for / limits_of), never on the API
server. When the sandbox is down nothing is counted (503). Run and Submit share the core's rate limits.
"""

from typing import Any

from fastapi import APIRouter
from pydantic import Field
from pymongo.errors import DuplicateKeyError

from app.auth.deps import CustomerAuth
from app.contests import beginner as BG
from app.contests import board as BD
from app.contests import rules as RU
from app.contests import service as SV
from app.contests import sources as SR
from app.core.db import CONTEST_PROBLEMS, CONTEST_REGISTRATIONS, CONTEST_SUBMISSIONS, CONTESTS, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.trust.code import providers as PV

router = APIRouter(prefix="/api/contests/beginner", tags=["contests"])

DOWN = "The code runner is busy right now. Nothing was counted: try again in a minute."


class RegisterIn(CamelModel):
    anonymous: bool = False


class CodeIn(CamelModel):
    language: str = Field(max_length=20)
    code: str = Field(max_length=SR.MAX_CODE)


async def _contest(db, cid: str) -> dict[str, Any]:
    c = await db[CONTESTS].find_one({"_id": str(cid)[:80], "kind": BG.KEY})
    if not c or c.get("status") == "draft" or c.get("org_id"):
        raise ApiError(404, "not_found", "This contest isn't here.")
    return c


async def _problems(db, cid: str) -> list[dict[str, Any]]:
    return await db[CONTEST_PROBLEMS].find({"contest_id": cid}).sort("order", 1).to_list(None)


async def _registration(db, cid: str, uid: str) -> dict[str, Any] | None:
    return await db[CONTEST_REGISTRATIONS].find_one({"_id": f"{cid}:{uid}"})


async def _current(db, at) -> dict[str, Any] | None:
    """The running or next published Beginner Contest, else the most recent one."""
    q = {"kind": BG.KEY, "status": {"$ne": "draft"}, "org_id": None}
    nxt = await db[CONTESTS].find({**q, "end_at": {"$gt": at}}).sort("start_at", 1).limit(1).to_list(1)
    if nxt:
        return nxt[0]
    last = await db[CONTESTS].find(q).sort("start_at", -1).limit(1).to_list(1)
    return last[0] if last else None


@router.get("")
async def current(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    at = now()
    c = await _current(db, at)
    if not c:
        return {"contest": None}
    uid = auth.user.id
    reg = await _registration(db, c["_id"], uid)
    eligible = await BG.refusal(db, uid, c) is None
    out = BG.view(c, await _problems(db, c["_id"]), at, eligible=eligible, registered=bool(reg),
                  anonymous=bool(reg and reg.get("anonymous")))  # fmt: skip
    return {"contest": out}


@router.post("/{cid}/register")
async def register(cid: str, body: RegisterIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    at = now()
    c = await _contest(db, cid)
    if not RU.can_register(c, at):
        raise ApiError(409, "registration_closed", RU.TEXT["registration_closed"])
    uid = auth.user.id
    await SV.entry_check(db, c, uid)  # 403 not_eligible with the friendly note
    doc = {
        "_id": f"{cid}:{uid}",
        "contest_id": cid,
        "user_id": uid,
        "anonymous": body.anonymous,
        "at": at,
        "honesty": {"tab": 0, "fullscreen": 0},
    }  # the core's registration shape
    try:
        await db[CONTEST_REGISTRATIONS].insert_one(doc)
    except DuplicateKeyError:
        await db[CONTEST_REGISTRATIONS].update_one({"_id": doc["_id"]}, {"$set": {"anonymous": body.anonymous}})
    return {"registered": True, "anonymous": body.anonymous}


async def _judge_ctx(db, uid: str) -> SR.Judge:
    from app.site import get_site
    from app.trust.code import service as CS

    site = await get_site(db)
    provider = await CS.provider_for(db, uid, site)
    if not provider:
        raise ApiError(503, "runner_down", DOWN)
    return SR.Judge(provider, CS.limits_of(CS.settings_of(site)))


async def _open(db, cid: str, pid: str, uid: str, at) -> tuple[dict[str, Any], dict[str, Any], bool]:
    """(contest, problem, practice): live needs a registration and the beginner check (re-checked here, on the
    server); after the end anyone may practise (practice True, never ranked); before the start nothing."""
    c = await _contest(db, cid)
    p = await db[CONTEST_PROBLEMS].find_one({"_id": pid, "contest_id": cid})
    if not p:
        raise ApiError(404, "not_found", "This problem isn't here.")
    if RU.over(c, at):
        return c, p, True
    RU.require_live(c, at)  # 409 not_started before the start
    if not await _registration(db, cid, uid):
        raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    await SV.entry_check(db, c, uid)  # checked again on every live Run / Submit
    return c, p, False


async def _limit(db, what: str, uid: str) -> None:
    rules, text = (SV.RUN_RULES, "ran code") if what == "run" else (SV.SUBMIT_RULES, "submitted")
    key = f"contest-{what}:{uid}"  # the same counters as the core's contest routes
    await SV.rate_limit.check(db, key, rules, f"You {text} many times in a short while. Please wait a little.")
    await SV.rate_limit.record(db, key)


@router.post("/{cid}/problems/{pid}/run")
async def run(cid: str, pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    _, p, practice = await _open(db, cid, pid, uid, now())
    await _limit(db, "run", uid)
    try:
        v = await SR.get("basics").judge(p, body.model_dump(), await _judge_ctx(db, uid), samples_only=True)
    except PV.ProviderDown as e:
        raise ApiError(503, "runner_down", DOWN) from e
    return {**v.out(), "practice": practice}


@router.post("/{cid}/problems/{pid}/submit")
async def submit(cid: str, pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    at = now()  # the core's timer lock: the time the request reached the server decides, before judging
    _, p, practice = await _open(db, cid, pid, uid, at)
    if not practice and await db[CONTEST_SUBMISSIONS].find_one(
        {"contest_id": cid, "user_id": uid, "pid": pid, "verdict": "accepted", "practice": {"$ne": True}}, {"_id": 1}
    ):
        raise ApiError(409, "already_solved", "You already solved this problem. Try another one.")
    await _limit(db, "submit", uid)
    try:
        v = await SR.get("basics").judge(p, body.model_dump(), await _judge_ctx(db, uid))
    except PV.ProviderDown as e:
        raise ApiError(503, "runner_down", DOWN) from e
    await db[CONTEST_SUBMISSIONS].insert_one(
        {
            "contest_id": cid,
            "user_id": uid,
            "pid": pid,
            "language": body.language,
            "code": body.code[: SV.KEEP_CODE],
            "verdict": v.verdict,
            "passed": v.passed,
            "total": v.total,
            "at": at,
            "judged_at": now(),
            "practice": practice,
        }  # fmt: skip
    )
    BD.forget(cid)  # the live board shows it at once
    return {**v.out(), "practice": practice}


@router.get("/{cid}/board")
async def board(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    c = await _contest(db, cid)
    if not RU.started(c, now()):
        return {"rows": [], "me": None, "total": 0}
    return await BD.view(db, c, auth.user.id)
