# ruff: noqa: E501  (plain texts and dense response shapes)
"""Code playground STEP D: timed coding rounds outside the skill check, on the T14 engine (no second one).

The skill check's coding task stays T14 (app/trust/code, one per skill-check attempt, it feeds the verified badge).
This module is the same thing for the other places a timed coding round is taken:

  mock      a mock interview: one problem, a timer, hints off, a self-review report at the end (no badge, private)
  company   a company coding test sent from Hire now (app/playground/company_tests.py)
  college   a college practice set (app/playground/college_tests.py)
  drive     a college drive-day coding round with a fixed window (app/playground/college_tests.py)

Everything that matters is reused from T14: the problems with their hidden tests (problems.py: `public` is the only
shape that leaves the server), the sandbox registry and its limits (providers.py, service.settings_of / limits_of /
provider_for: the Admin's sandbox, which the Nm7 runner joins), the replay format and its consent "code_replay"
(replay.py) and the integrity flags (big paste, no typing). Integrity flags only ever go to a person: nothing here
rejects anyone on a flag.

Rules the server keeps (never the browser):
  the clock   the round has `ends_at` (a drive-day round also `opens_at`); after ends_at + GRACE the server refuses
              drafts and runs, and a late Submit grades the last draft saved in time, not the code sent late. A round
              left open is submitted for the person (their last draft) by the next status check or the automation pass.
  the score   only the hidden tests, re-run on the server. The browser may run the VISIBLE samples itself for practice
              (JavaScript, Python), and may say what it got (`clientScore`); that number is never used. When it
              differs from the server's, the round gets the flag "client_score_mismatch" for a person to look at.

One collection, `playground_tests` (one row per person per round). Kept RETENTION days (Admin, 90-730), removed with
the account; the replay rows live with T14's (`trust_code_replays`, deleted when the consent is taken back).
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.audit import audit
from app.core import rate_limit
from app.core.db import PLAYGROUND_TESTS, TRUST_CODE_PROBLEMS, TRUST_CODE_REPLAYS
from app.core.errors import ApiError
from app.core.time import now
from app.me.service import ms
from app.trust import consent as C
from app.trust import retention as R
from app.trust.code import problems as PB
from app.trust.code import providers as P
from app.trust.code import replay as RP
from app.trust.code import service as S

log = logging.getLogger("nm7.playground.coding")

KINDS = ("mock", "company", "college", "drive")
GRACE = timedelta(seconds=60)  # the network's share of the clock: a Submit that left in time still counts
MIN_MINUTES, MAX_MINUTES = 5, 180
MAX_TRIES = S.MAX_TRIES
PER_PASS = 20

R.register(R.DataType("playground_tests", "Timed coding rounds (mock interviews, company and college coding tests)", 365, 90, 730,
                      PLAYGROUND_TESTS, note="Deleted by the daily job, or with the account"))  # fmt: skip

TIME_UP = "The time is up. Your last saved code was sent."
PAUSED = "Coding rounds are paused for a moment (the code sandbox isn’t available). Please try again later."

# What a finished round does next, per kind (company / college rounds tell their owner): async (db, doc) -> None
ON_DONE: dict[str, Callable[[Any, dict[str, Any]], Awaitable[None]]] = {}


def oid(x: str) -> ObjectId:
    try:
        return ObjectId(x)
    except (InvalidId, TypeError):
        raise ApiError(404, "not_found", "This coding round isn’t here.") from None


def over(d: dict[str, Any], t: datetime) -> bool:
    return t > d["ends_at"] + GRACE


async def sandbox(db, uid: str) -> tuple[dict[str, Any], P.Provider]:
    """T14's switch, settings and sandbox (the test sandbox only off production or for admins, demo and testers)."""
    from app.site import get_site

    site = await get_site(db)
    st = S.settings_of(site)
    p = await S.provider_for(db, uid, site) if st["on"] else None
    if not p:
        raise ApiError(503, "sandbox_down", PAUSED)
    return st, p


async def problems(db) -> list[dict[str, Any]]:
    """The problems a round may use: T14's active, validated ones (titles and languages only, never the tests)."""
    await PB.ensure_seeds(db)
    out = []
    async for p in (
        db[TRUST_CODE_PROBLEMS].find({"active": True, "validated.ok": True}).sort([("title", 1), ("_id", 1)]).limit(200)
    ):
        out.append({"id": p["_id"], "title": p["title"], "minutes": int(p.get("minutes") or 30), "skills": p.get("skills") or [],
                    "languages": [{"key": k, "label": P.LANGUAGES[k]["label"]} for k in p["languages"] if k in P.LANGUAGES]})  # fmt: skip
    return out


async def problem(db, pid: str) -> dict[str, Any]:
    await PB.ensure_seeds(db)
    p = await db[TRUST_CODE_PROBLEMS].find_one({"_id": pid, "active": True, "validated.ok": True})
    if not p:
        raise ApiError(404, "no_problem", "That coding problem isn’t available.")
    return p


def snapshot(p: dict[str, Any], languages: list[str] | None = None) -> dict[str, Any]:
    snap = PB.snapshot(p)
    if languages:
        langs = {k: v for k, v in snap["languages"].items() if k in languages}
        if not langs:
            raise ApiError(400, "language", "That language isn’t offered for this problem.")
        snap["languages"] = langs
    return snap


def minutes_ok(m: int) -> int:
    if not MIN_MINUTES <= int(m) <= MAX_MINUTES:
        raise ApiError(400, "minutes", f"Pick a time limit from {MIN_MINUTES} to {MAX_MINUTES} minutes.")
    return int(m)


async def open_round(
    db,
    uid: str,
    kind: str,
    snap: dict[str, Any],
    minutes: int,
    *,
    ref: str | None = None,
    ends_at: datetime | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """A new round (the clock starts now), or the running one for the same (kind, ref): opening twice never restarts
    the clock. `ends_at` caps the end (a drive-day window closes for everyone at the same time)."""
    assert kind in KINDS
    t = now()
    if ref:
        old = await db[PLAYGROUND_TESTS].find_one({"user_id": uid, "kind": kind, "ref": ref})
        if old:
            return old
    end = t + timedelta(minutes=minutes)
    if ends_at and ends_at < end:
        end = ends_at
    doc = {"_id": ObjectId(), "user_id": uid, "kind": kind, "ref": ref, "problem": snap, "minutes": minutes, "started_at": t,
           "ends_at": end, "runs": 0, "draft": None, "hints": False, "created_at": t, **(extra or {})}  # fmt: skip
    try:
        await db[PLAYGROUND_TESTS].insert_one(doc)
    except Exception:  # the same round opened twice at once (unique user + kind + ref): the first one wins
        old = await db[PLAYGROUND_TESTS].find_one({"user_id": uid, "kind": kind, "ref": ref}) if ref else None
        if not old:
            raise
        return old
    await audit(
        db, uid, "playground.round_started", data={"kind": kind, "ref": ref, "problem": snap["id"], "minutes": minutes}
    )
    return doc


def sub_out(sub: dict[str, Any] | None) -> dict[str, Any] | None:
    """The person's view of their submission: X of Y hidden tests, the failing VISIBLE samples only."""
    if not sub:
        return None
    o: dict[str, Any] = {"status": sub["status"], "language": sub.get("language"), "at": ms(sub.get("queued_at")),
                         "timedOut": bool(sub.get("timed_out")), "auto": bool(sub.get("auto"))}  # fmt: skip
    if sub["status"] == "done":
        o.update(
            passed=sub["passed"],
            total=sub["total"],
            score=sub["score"],
            failingSamples=sub.get("failing_samples") or [],
        )
    elif sub["status"] == "review":
        o["note"] = (
            "The code sandbox was down for a long time, so a person at Nm7 will check your code. Nothing is lost."
        )
    elif sub.get("tries"):
        o["note"] = (
            "The code sandbox is busy or down for a moment. Your code is saved and will be checked automatically."
        )
    return o


def report(d: dict[str, Any]) -> dict[str, Any] | None:
    """The self-review report of a finished round (mock interviews; shown to the person only)."""
    sub = d.get("submission") or {}
    if sub.get("status") != "done":
        return None
    used = (sub.get("queued_at") or d["ends_at"]) - d["started_at"]
    return {"score": sub["score"], "passed": sub["passed"], "total": sub["total"], "usedMs": max(0, int(used.total_seconds() * 1000)),
            "limitMs": d["minutes"] * 60_000, "runs": int(d.get("runs") or 0), "failingSamples": sub.get("failing_samples") or [],
            "typed": int((sub.get("counters") or {}).get("typed") or 0), "pasted": int((sub.get("counters") or {}).get("pasted") or 0),
            "timedOut": bool(sub.get("timed_out")), "language": sub.get("language"), "self": d.get("self_review")}  # fmt: skip


async def view(db, d: dict[str, Any], st: dict[str, Any] | None = None) -> dict[str, Any]:
    from app.site import get_site

    st = st or S.settings_of(await get_site(db))
    t = now()
    o = {
        "id": str(d["_id"]), "kind": d["kind"], **PB.public(d["problem"]), "minutes": d["minutes"],
        "startedAt": ms(d["started_at"]), "endsAt": ms(d["ends_at"]), "serverNow": ms(t),
        "leftMs": max(0, int((d["ends_at"] - t).total_seconds() * 1000)), "over": over(d, t), "hints": False,
        "draft": {"language": d["draft"]["language"], "source": d["draft"]["source"], "at": ms(d["draft"]["at"])} if d.get("draft") else None,
        "runsLeft": max(0, st["runs_per_task"] - int(d.get("runs") or 0)), "limits": {"cpuS": st["cpu_s"], "memoryMb": st["memory_mb"]},
        "submission": sub_out(d.get("submission")), "consent": await S.consent_line(db, d["user_id"]),
        "replayMax": {"events": RP.MAX_EVENTS, "bytes": RP.MAX_BYTES}, "label": d.get("label") or "",
    }  # fmt: skip
    if d["kind"] == "mock":
        o["report"] = report(d)
    if d["kind"] == "company":
        o["share"] = {"on": bool((d.get("share") or {}).get("on"))}
    return o


async def mine(db, uid: str, sid: str) -> dict[str, Any]:
    d = await db[PLAYGROUND_TESTS].find_one({"_id": oid(sid), "user_id": uid})
    if not d:
        raise ApiError(404, "not_found", "This coding round isn’t here.")
    return d


def _check(d: dict[str, Any], language: str, source: str) -> None:
    if language not in d["problem"]["languages"]:
        raise ApiError(400, "language", "That language isn’t offered for this problem.")
    if len(source) > PB.MAX_SOURCE:
        raise ApiError(400, "too_long", "The code is too long.")


def _open(d: dict[str, Any], t: datetime) -> None:
    if d.get("submission"):
        raise ApiError(409, "done", "You have sent this round already.")
    if over(d, t):
        raise ApiError(409, "time_up", "The time is up. Your last saved code is sent for you.")


async def save_draft(db, uid: str, sid: str, language: str, source: str) -> dict[str, Any]:
    d = await mine(db, uid, sid)
    _check(d, language, source)
    t = now()
    _open(d, t)
    await db[PLAYGROUND_TESTS].update_one(
        {"_id": d["_id"]}, {"$set": {"draft": {"language": language, "source": source, "at": t}}}
    )
    return {"saved": True, "at": ms(t)}


async def run_samples(db, uid: str, sid: str, language: str, source: str) -> dict[str, Any]:
    """ "Run": the VISIBLE samples only, in the sandbox, rate limited (T14's limits)."""
    d = await mine(db, uid, sid)
    _check(d, language, source)
    t = now()
    _open(d, t)
    await db[PLAYGROUND_TESTS].update_one(
        {"_id": d["_id"]}, {"$set": {"draft": {"language": language, "source": source, "at": t}}}
    )
    st, p = await sandbox(db, uid)
    if int(d.get("runs") or 0) >= st["runs_per_task"]:
        raise ApiError(
            429, "runs_used", f"You have used all {st['runs_per_task']} runs for this round. You can still submit."
        )
    await rate_limit.check(db, f"code-run:{uid}", [(st["runs_per_minute"], timedelta(minutes=1))],
                           "You are running code very often. Please wait a minute and try again.")  # fmt: skip
    samples = d["problem"]["samples"]
    try:
        async with asyncio.timeout(60):
            async with S._slots:
                res = await p.run(
                    source, language, [P.Case(s["stdin"], s["expected"]) for s in samples], S.limits_of(st)
                )
    except (P.ProviderDown, TimeoutError):
        raise ApiError(
            503, "sandbox_down", "Running code is paused for a moment. Your code is saved: try again in a minute."
        ) from None
    await rate_limit.record(db, f"code-run:{uid}")
    await db[PLAYGROUND_TESTS].update_one({"_id": d["_id"]}, {"$inc": {"runs": 1}})
    out = []
    for s, r in zip(samples, res, strict=False):
        ok = r.status == "ran" and P.same_output(r.stdout, s["expected"])
        out.append({"name": s["name"], "passed": ok, "status": r.status, "statusText": P.STATUS_TEXT.get(r.status, r.status),
                    "stdout": r.stdout[: S.SHOW_OUT], "stderr": r.stderr[: S.SHOW_OUT], "expected": s["expected"], "truncated": r.truncated})  # fmt: skip
    return {"results": out, "runsLeft": max(0, st["runs_per_task"] - int(d.get("runs") or 0) - 1)}


async def _keep_replay(
    db, d: dict[str, Any], language: str, source: str, replay: Any, t: datetime
) -> tuple[str, dict[str, Any] | None]:
    if replay is None:
        return "none", None
    if not await C.has(db, d["user_id"], S.PURPOSE):
        return "no_consent", None  # never kept without the consent
    try:
        r = RP.clean(replay)
    except RP.Bad as e:
        return str(e), None  # too big / bad format: not kept, the submission goes on
    rs = RP.stats(r)
    rs["consistent"] = RP.final_text(r) == source
    await db[TRUST_CODE_REPLAYS].update_one(
        {"attempt_id": d["_id"]},
        {"$set": {"user_id": d["user_id"], "attempt_id": d["_id"], "skill": f"playground:{d['kind']}", "language": language,
                  "replay": r, "stats": rs, "size": RP.size_of(r), "created_at": t}},
        upsert=True,
    )  # fmt: skip
    return "kept", rs


async def submit(
    db,
    uid: str,
    sid: str,
    language: str,
    source: str,
    stats: dict[str, int] | None = None,
    replay: Any = None,
    blurs: int = 0,
    blur_ms: int = 0,
    client_score: int | None = None,
    *,
    auto: bool = False,
) -> dict[str, Any]:
    """Stored first (queued: no lost work), then graded on the server. After the time, the last draft saved in time
    is graded instead of the code sent (the clock is the server's)."""
    d = await mine(db, uid, sid)
    if d.get("submission"):
        raise ApiError(409, "done", "You have sent this round already.")
    t = now()
    late = over(d, t)
    if late or auto:
        dr = d.get("draft") or {}
        first = next(iter(d["problem"]["languages"]))
        language, source = (
            dr.get("language") or first,
            dr.get("source") or d["problem"]["languages"].get(dr.get("language") or first, ""),
        )
        replay = replay if not late else None  # a replay sent after the time isn't the code that is graded
    _check(d, language, source)
    if not source.strip() and not (late or auto):
        raise ApiError(400, "empty", "Please write some code before submitting.")
    st = S.settings_of(await _site(db))
    rep_state, rs = await _keep_replay(db, d, language, source, replay, t)
    counters = rs or {k: int((stats or {}).get(k) or 0) for k in ("typed", "pasted", "largestPaste")}
    flags = RP.flags(counters, source, d["problem"]["languages"].get(language, ""), st["big_paste"])
    sub = {"status": "queued", "language": language, "source": source, "queued_at": min(t, d["ends_at"] + GRACE) if late else t,
           "next_at": t, "tries": 0, "flags": flags, "replay": rep_state, "timed_out": late or auto, "auto": auto,
           "counters": {k: int(counters.get(k) or 0) for k in ("typed", "pasted", "largestPaste")},
           "blurs": int(blurs or 0), "blur_ms": int(blur_ms or 0),
           "client_score": None if client_score is None else max(0, min(100, int(client_score)))}  # fmt: skip
    r = await db[PLAYGROUND_TESTS].update_one(
        {"_id": d["_id"], "submission": {"$exists": False}},
        {"$set": {"submission": sub, "draft": {"language": language, "source": source, "at": t}}},
    )
    if not r.modified_count:
        raise ApiError(409, "done", "You have sent this round already.")
    await audit(
        db,
        uid,
        "playground.round_submitted",
        data={"kind": d["kind"], "ref": d.get("ref"), "late": late, "auto": auto, "flags": flags},
    )
    await process(db, d["_id"])
    return await view(db, await db[PLAYGROUND_TESTS].find_one({"_id": d["_id"]}), st)


async def _site(db) -> dict[str, Any]:
    from app.site import get_site

    return await get_site(db)


async def expire(db, d: dict[str, Any], t: datetime | None = None) -> dict[str, Any]:
    """A round past its time with nothing sent: the last draft is sent for the person (never lost, never "0" for an
    outage). Returns the row as it is now."""
    t = t or now()
    if not d.get("submission") and over(d, t):
        try:
            await submit(db, d["user_id"], str(d["_id"]), "", "", auto=True)
        except ApiError as e:
            if e.status_code != 409:
                raise
        d = await db[PLAYGROUND_TESTS].find_one({"_id": d["_id"]}) or d
    return d


async def status(db, uid: str, sid: str) -> dict[str, Any]:
    d = await expire(db, await mine(db, uid, sid))
    sub = d.get("submission") or {}
    if sub.get("status") == "queued" and sub.get("next_at") and sub["next_at"] <= now():
        await process(db, d["_id"])
        d = await db[PLAYGROUND_TESTS].find_one({"_id": d["_id"]})
    return await view(db, d)


async def process(db, sid: ObjectId, t: datetime | None = None) -> str:
    """One queued submission: claimed with a lease, run against samples + hidden tests, finished or put back."""
    t = t or now()
    d = await db[PLAYGROUND_TESTS].find_one_and_update(
        {"_id": sid, "$or": [{"submission.status": "queued", "submission.next_at": {"$lte": t}},
                             {"submission.status": "running", "submission.lease_until": {"$lt": t}}]},
        {"$set": {"submission.status": "running", "submission.lease_until": t + S.LEASE}},
        return_document=True,
    )  # fmt: skip
    if not d:
        return "skipped"
    sub, prob = d["submission"], d["problem"]
    tests = [*prob["samples"], *prob["hidden"]]
    site = await _site(db)
    st = S.settings_of(site)
    p = await S.provider_for(db, d["user_id"], site) if st["on"] else None
    try:
        if not p:
            raise P.ProviderDown("no sandbox")
        async with asyncio.timeout(90):
            async with S._slots:
                res = await p.run(
                    sub["source"], sub["language"], [P.Case(x["stdin"], x["expected"]) for x in tests], S.limits_of(st)
                )
        if len(res) != len(tests):
            raise P.ProviderDown("short answer")
    except (P.ProviderDown, TimeoutError) as e:
        tries = int(sub.get("tries") or 0) + 1
        sets: dict[str, Any] = {"submission.tries": tries, "submission.error": str(e)[:200]}
        if tries >= MAX_TRIES:
            sets["submission.status"] = "review"  # a person grades it: never failed by an outage
        else:
            sets.update(
                {"submission.status": "queued", "submission.next_at": t + timedelta(minutes=S.BACKOFF_MIN[tries - 1])}
            )
        await db[PLAYGROUND_TESTS].update_one({"_id": sid}, {"$set": sets})
        return "review" if tries >= MAX_TRIES else "queued"
    ns = len(prob["samples"])
    cases = [{"name": x["name"], "hidden": i >= ns, "status": r.status, "passed": r.status == "ran" and P.same_output(r.stdout, x["expected"]),
              "time_s": r.time_s, "memory_kb": r.memory_kb} for i, (x, r) in enumerate(zip(tests, res, strict=False))]  # fmt: skip
    hidden = [c for c in cases if c["hidden"]]
    passed = sum(1 for c in hidden if c["passed"])
    score = round(100 * passed / len(hidden)) if hidden else 0
    flags = list(sub.get("flags") or [])
    if sub.get("client_score") is not None and sub["client_score"] != score:
        flags.append("client_score_mismatch")  # the browser's number is never used; a person may look at why
    await db[PLAYGROUND_TESTS].update_one({"_id": sid}, {"$set": {
        "submission.status": "done", "submission.passed": passed, "submission.total": len(hidden), "submission.score": score,
        "submission.cases": cases, "submission.flags": flags, "submission.done_at": t,
        "submission.failing_samples": [c["name"] for c in cases if not c["hidden"] and not c["passed"]]}})  # fmt: skip
    hook = ON_DONE.get(d["kind"])
    if hook:
        try:
            await hook(db, await db[PLAYGROUND_TESTS].find_one({"_id": sid}))
        except Exception:  # a notice that fails never undoes the grade
            log.exception("playground round hook failed")
    return "done"


async def pass_(db, t: datetime | None = None) -> dict[str, int]:
    """The automation pass: rounds past their time with nothing sent, and queued submissions that are due."""
    t = t or now()
    counts: dict[str, int] = {}
    async for d in (
        db[PLAYGROUND_TESTS].find({"submission": {"$exists": False}, "ends_at": {"$lt": t - GRACE}}).limit(PER_PASS)
    ):
        await expire(db, d, t)
        counts["expired"] = counts.get("expired", 0) + 1
    q = {"$or": [{"submission.status": "queued", "submission.next_at": {"$lte": t}},
                 {"submission.status": "running", "submission.lease_until": {"$lt": t}}]}  # fmt: skip
    if not await db[PLAYGROUND_TESTS].find_one(q, {"_id": 1}):
        return counts
    from app.core.heavy import heavy_or_skip

    async with heavy_or_skip(db) as ok:
        if not ok:
            return {**counts, "waiting_heavy": 1}
        ids = [
            x["_id"]
            async for x in db[PLAYGROUND_TESTS].find(q, {"_id": 1}).sort("submission.next_at", 1).limit(PER_PASS)
        ]
        for i in ids:
            k = await process(db, i, t)
            counts[k] = counts.get(k, 0) + 1
    return counts


# --- reviewers (company, college, Admin) ---------------------------------------------------------------------------


async def replay_of(db, d: dict[str, Any]) -> dict[str, Any] | None:
    """The editor replay of a round, only while the person keeps the "code_replay" consent."""
    if not await C.has(db, d["user_id"], S.PURPOSE):
        return None
    return S.replay_out(await db[TRUST_CODE_REPLAYS].find_one({"attempt_id": d["_id"]}))


def result_row(d: dict[str, Any]) -> dict[str, Any]:
    """Score and state only (no code, no replay, no integrity details)."""
    sub = d.get("submission") or {}
    return {"id": str(d["_id"]), "status": sub.get("status") or ("over" if over(d, now()) else "started"), "language": sub.get("language"),
            "passed": sub.get("passed"), "total": sub.get("total"), "score": sub.get("score"), "timedOut": bool(sub.get("timed_out")),
            "startedAt": ms(d["started_at"]), "doneAt": ms(sub.get("done_at"))}  # fmt: skip
