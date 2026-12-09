"""The pages of the Aptitude Sprint and the SQL Challenge (contest PR C2). Registration, the contest list, the live
board, admin and the automation are the contest core's (C1); these routes serve what only these two kinds need. The
server's clock decides everything (rules.require_live: nothing counts outside [start, end), no grace).

Aptitude Sprint (the mock-test page):
  GET  /api/me/contests/{cid}/sprint                before the start: the outline only (how many questions, the
                                                    rules); live and registered: every question without its answer,
                                                    my latest answers and the time left; after the end: the answers,
                                                    explanations and my score
  PUT  /api/me/contests/{cid}/sprint/answers {pid, choice | null}
                                                    save one answer (null clears it); the reply never says whether it
                                                    is right
  POST /api/me/contests/{cid}/sprint/finish         submit early: my sheet locks (and my time stops)
  POST /api/me/contests/{cid}/sprint/honesty {kind} a tab switch or a full-screen exit (a warning only)

SQL Challenge (the coding-practice Problem page in SQL mode):
  GET  /api/me/contests/{cid}/sql                   before the start: the outline (letter, level, points); live and
                                                    registered, or after the end: the problems (statement, tables with
                                                    the sample rows), my verdicts; after the end also the reference
                                                    queries and explanations
  POST /api/me/contests/{cid}/sql/{pid}/run {code}  the sample datasets: my rows next to the expected ones (not stored)
  POST /api/me/contests/{cid}/sql/{pid}/submit {code}
                                                    every dataset, judged here on the server (sqljudge.py); counted
                                                    while live, stored as practice after the end (never ranked)
  POST /api/me/contests/{cid}/sql/honesty {kind}    as the Sprint's

Who may see and answer: every route looks the contest up through the core (service.contest_or_404: a draft, a contest
that isn't public, or one of another kind is 404), applies the kind's entry rule (service.entry_check) before any
question is shown or answer taken, needs the core's registration (contest_registrations _id "{contest}:{user}") to see
or answer anything while live, and follows the core's phases and timer lock (rules.require_live). The core's generic
problem, Run and Submit routes refuse these kinds (rules.own_page), and nothing says whether a Sprint answer is right
until the end, there or on the board (rules.hides_verdicts).

Privacy: these routes add no collection. Answers and queries are contest_submissions rows (a Sprint row carries the
choice instead of code) and the honesty counts sit on the contest_registrations row, so the core's retention, "Download
my data" and erase lines cover them.
"""

from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CustomerAuth
from app.contests import rules as RU
from app.contests import service as SV
from app.contests import sources as SR
from app.contests import sprint as SP
from app.contests import sqlchallenge as SQ
from app.contests.schedule import utc
from app.core import rate_limit
from app.core.db import CONTEST_PROBLEMS, CONTEST_REGISTRATIONS, CONTEST_SUBMISSIONS, DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.trust.code import providers as PV

me = APIRouter(prefix="/api/me/contests", tags=["job seekers"])

MAX_CHANGES = 40  # answer changes per Sprint question (stops scripts; a person needs a handful)
MAX_SUBMITS = 60  # submits per SQL problem per person
RUNS = [(30, timedelta(minutes=1))]
MAX_CODE = 10_000
BUSY = "The SQL judge is busy. Nothing was counted; try again in a moment."


def _ms(seconds: int) -> int:
    return seconds * 1000


async def _contest(db: Any, cid: str, kind: str) -> dict[str, Any]:
    """The core's lookup (service.contest_or_404: drafts and contests that aren't public are not found), and only a
    contest of this page's kind."""
    c = await SV.contest_or_404(db, cid)
    if c.get("kind") != kind:
        raise ApiError(404, "not_found", "This contest isn't here.")
    return c


async def _entered(db: Any, cid: str, kind: str, uid: str) -> dict[str, Any]:
    """_contest, then the kind's own entry rule (kind.extra["entry_check"], service.entry_check: 403 not_eligible)."""
    c = await _contest(db, cid, kind)
    await SV.entry_check(db, c, uid)
    return c


async def _problems(db: Any, c: dict[str, Any]) -> list[dict[str, Any]]:
    cur = db[CONTEST_PROBLEMS].find({"contest_id": c["_id"]}).sort("order", 1)
    return [p async for p in cur]


async def _registration(db: Any, c: dict[str, Any], uid: str) -> dict[str, Any] | None:
    return await db[CONTEST_REGISTRATIONS].find_one({"_id": f"{c['_id']}:{uid}"})


async def _mine(db: Any, c: dict[str, Any], uid: str) -> list[dict[str, Any]]:
    cur = db[CONTEST_SUBMISSIONS].find({"contest_id": c["_id"], "user_id": uid}).sort("at", 1)
    return [s async for s in cur]


def _head(c: dict[str, Any], at: Any, reg: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "id": c["_id"],
        "kind": c["kind"],
        "title": c.get("title") or "",
        "phase": RU.phase(c, at),
        "startAt": utc(c["start_at"]).isoformat(),
        "endAt": utc(c["end_at"]).isoformat(),
        "remainingMs": _ms(RU.seconds_left(c, at)) if RU.phase(c, at) == "live" else 0,
        "startsInMs": _ms(RU.seconds_to_start(c, at)),
        "registered": bool(reg),
        "honesty": {"tab": 0, "fullscreen": 0, **((reg or {}).get("honesty") or {})},
    }


# --- Aptitude Sprint ----------------------------------------------------------------------------------------------


def sprint_question(p: dict[str, Any], c: dict[str, Any], at: Any, i: int) -> dict[str, Any] | None:
    v = RU.problem_view(p, c, at, i)
    if v is None:
        return None
    q = {"qid": v["id"], "letter": v["letter"], "level": v["level"], "points": v["points"], "topic": v.get("topic"),
         "text": v["statement"], "options": v["options"]}  # fmt: skip
    for k in ("code", "data"):
        if v.get(k):
            q[k] = v[k]
    if "solution" in v:
        q["answer"] = v["solution"]["answer"]
        q["explanation"] = v.get("explanation") or ""
    return q


def latest_choices(subs: list[dict[str, Any]]) -> dict[str, int | None]:
    out: dict[str, int | None] = {}
    for s in sorted(subs, key=lambda x: utc(x["at"])):
        if not s.get("practice"):
            out[s["pid"]] = SP.choice_of({"choice": s.get("choice")})
    return out


def sprint_sheet(c: dict[str, Any], problems: list[dict[str, Any]], subs: list[dict[str, Any]],
                 reg: dict[str, Any] | None, at: Any) -> dict[str, Any]:  # fmt: skip
    """What the Sprint page shows now. Before the start, or live without registering: the outline only."""
    ph = RU.phase(c, at)
    out = {
        **_head(c, at, reg),
        "count": len(problems),
        "rules": {"right": SP.RIGHT, "wrong": -SP.WRONG, "skipped": 0},
        "finished": bool((reg or {}).get("finished_at")),
        "questions": [],
        "items": [],
        "outline": RU.outline(problems),
    }
    show = ph in ("ended", "final") or (ph == "live" and reg)
    if not show:
        return out
    out["questions"] = [q for i, p in enumerate(problems) if (q := sprint_question(p, c, at, i))]
    mine = latest_choices(subs)
    out["items"] = [{"qid": p["_id"], "choice": mine.get(p["_id"])} for p in problems]
    if RU.over(c, at):
        counted = [s for s in subs if not s.get("practice")]
        r = SP.sprint_score(counted, c["start_at"], {p["_id"]: int(p.get("points") or 0) for p in problems})
        out["result"] = SP.summary(r, len(problems)) if counted else None
        for it, q in zip(out["items"], out["questions"], strict=False):
            it["right"] = it["choice"] is not None and it["choice"] == q.get("answer")
    return out


class AnswerIn(CamelModel):
    pid: str = Field(min_length=1, max_length=80)
    choice: int | None = Field(default=None, ge=0, le=SP.OPTIONS - 1)


class HonestyIn(CamelModel):
    kind: Literal["tab", "fullscreen"]


@me.get("/{cid}/sprint")
async def sprint_get(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    c = await _contest(db, cid, "aptitude")
    uid, at = auth.user.id, now()
    if RU.started(c, at):
        await SV.entry_check(db, c, uid)
    reg = await _registration(db, c, uid)
    return sprint_sheet(c, await _problems(db, c), await _mine(db, c, uid), reg, at)


@me.put("/{cid}/sprint/answers")
async def sprint_answer(cid: str, body: AnswerIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c = await _entered(db, cid, "aptitude", uid)
    RU.require_live(c, at)
    reg = await _registration(db, c, uid)
    if not reg:
        raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    if reg.get("finished_at"):
        raise ApiError(409, "finished", "You submitted this Sprint. Your answers are locked.")
    p = await db[CONTEST_PROBLEMS].find_one({"_id": body.pid, "contest_id": cid})
    if not p or p.get("source") != SP.SOURCE.key:
        raise ApiError(404, "not_found", "This question isn't in this contest.")
    q = {"contest_id": cid, "user_id": uid, "pid": body.pid, "practice": {"$ne": True}}
    last = await db[CONTEST_SUBMISSIONS].find_one(q, sort=[("at", -1)])
    if last is not None and SP.choice_of({"choice": last.get("choice")}) == body.choice:
        return {"saved": True, "qid": body.pid, "choice": body.choice}
    if await db[CONTEST_SUBMISSIONS].count_documents(q) >= MAX_CHANGES:
        raise ApiError(429, "too_many", "That question's answer has changed too many times.")
    v = await SP.SOURCE.judge(p, {"choice": body.choice})
    await db[CONTEST_SUBMISSIONS].insert_one({
        "contest_id": cid, "user_id": uid, "pid": body.pid, "kind": "aptitude", "choice": body.choice,
        "verdict": v.verdict, "passed": v.passed, "total": v.total, "at": at, "practice": False,
    })  # fmt: skip
    return {"saved": True, "qid": body.pid, "choice": body.choice}


@me.post("/{cid}/sprint/finish")
async def sprint_finish(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c = await _entered(db, cid, "aptitude", uid)
    RU.require_live(c, at)
    reg = await _registration(db, c, uid)
    if not reg:
        raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    await db[CONTEST_REGISTRATIONS].update_one(
        {"_id": reg["_id"], "finished_at": {"$exists": False}}, {"$set": {"finished_at": at}}
    )
    reg = await _registration(db, c, uid)
    return sprint_sheet(c, await _problems(db, c), await _mine(db, c, uid), reg, at)


async def _honesty(db: Any, c: dict[str, Any], uid: str, kind: str) -> dict[str, Any]:
    """A warning only: counted on my registration while the contest is live; nothing is refused because of it."""
    at = now()
    if RU.phase(c, at) == "live":
        await db[CONTEST_REGISTRATIONS].update_one(
            {"_id": f"{c['_id']}:{uid}", f"honesty.{kind}": {"$not": {"$gte": 1000}}}, {"$inc": {f"honesty.{kind}": 1}}
        )
    reg = await _registration(db, c, uid)
    return {"honesty": {"tab": 0, "fullscreen": 0, **((reg or {}).get("honesty") or {})}}


@me.post("/{cid}/sprint/honesty")
async def sprint_honesty(cid: str, body: HonestyIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await _honesty(db, await _contest(db, cid, "aptitude"), auth.user.id, body.kind)


# --- SQL Challenge --------------------------------------------------------------------------------------------------


def sql_status(subs: list[dict[str, Any]], problems: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per problem: solved, wrong submits before the accept, and my last verdict (counted submits only)."""
    out: dict[str, dict[str, Any]] = {}
    for s in sorted(subs, key=lambda x: utc(x["at"])):
        if s.get("practice"):
            continue
        st = out.setdefault(s["pid"], {"solved": False, "wrong": 0, "last": None, "passed": 0, "total": 0})
        st.update(last=s.get("verdict"), passed=s.get("passed", 0), total=s.get("total", 0))
        if st["solved"]:
            continue
        if s.get("verdict") == "accepted":
            st["solved"] = True
        elif s.get("verdict") not in SR.NOT_PENALISED:
            st["wrong"] += 1
    return {p["_id"]: out[p["_id"]] for p in problems if p["_id"] in out}


def sql_page(c: dict[str, Any], problems: list[dict[str, Any]], subs: list[dict[str, Any]],
             reg: dict[str, Any] | None, at: Any) -> dict[str, Any]:  # fmt: skip
    ph = RU.phase(c, at)
    out = {**_head(c, at, reg), "outline": RU.outline(problems), "problems": [], "status": {}}
    if ph in ("ended", "final") or (ph == "live" and reg):
        out["problems"] = [v for i, p in enumerate(problems) if (v := RU.problem_view(p, c, at, i))]
        out["status"] = sql_status(subs, problems)
    return out


class CodeIn(CamelModel):
    code: str = Field(max_length=MAX_CODE)


async def _sql_problem(db: Any, c: dict[str, Any], pid: str) -> dict[str, Any]:
    p = await db[CONTEST_PROBLEMS].find_one({"_id": pid, "contest_id": c["_id"]})
    if not p or p.get("source") != SQ.SOURCE.key:
        raise ApiError(404, "not_found", "This problem isn't in this contest.")
    return p


async def _may_work(db: Any, c: dict[str, Any], uid: str, at: Any) -> bool:
    """True when a submit counts (live and registered); False for practise-after; raises otherwise."""
    if RU.over(c, at):
        return False
    RU.require_live(c, at)
    if not await _registration(db, c, uid):
        raise ApiError(403, "not_registered", RU.TEXT["not_registered"])
    return True


@me.get("/{cid}/sql")
async def sql_get(cid: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    c = await _contest(db, cid, "sql")
    uid, at = auth.user.id, now()
    if RU.started(c, at):
        await SV.entry_check(db, c, uid)
    return sql_page(c, await _problems(db, c), await _mine(db, c, uid), await _registration(db, c, uid), at)


@me.post("/{cid}/sql/{pid}/run")
async def sql_run(cid: str, pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c = await _entered(db, cid, "sql", uid)
    await _may_work(db, c, uid, at)
    p = await _sql_problem(db, c, pid)
    key = f"contest-sql-run:{uid}"
    await rate_limit.check(db, key, RUNS)
    await rate_limit.record(db, key)
    try:
        v = await SQ.SOURCE.judge(p, {"language": "sql", "code": body.code}, None, samples_only=True)
    except PV.ProviderDown:
        raise ApiError(503, "judge_busy", BUSY) from None
    return v.out()


@me.post("/{cid}/sql/{pid}/submit")
async def sql_submit(cid: str, pid: str, body: CodeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid, at = auth.user.id, now()
    c = await _entered(db, cid, "sql", uid)
    counted = await _may_work(db, c, uid, at)
    p = await _sql_problem(db, c, pid)
    q = {"contest_id": cid, "user_id": uid, "pid": pid}
    if await db[CONTEST_SUBMISSIONS].count_documents(q) >= MAX_SUBMITS:
        raise ApiError(429, "too_many", "That's the most submits for this problem.")
    try:
        v = await SQ.SOURCE.judge(p, {"language": "sql", "code": body.code}, None)
    except PV.ProviderDown:
        raise ApiError(503, "judge_busy", BUSY) from None
    await db[CONTEST_SUBMISSIONS].insert_one({
        "contest_id": cid, "user_id": uid, "pid": pid, "kind": "sql", "language": "sql", "code": body.code,
        "verdict": v.verdict, "passed": v.passed, "total": v.total, "at": at, "practice": not counted,
    })  # fmt: skip
    return {**v.out(), "practice": not counted}


@me.post("/{cid}/sql/honesty")
async def sql_honesty(cid: str, body: HonestyIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    return await _honesty(db, await _contest(db, cid, "sql"), auth.user.id, body.kind)
