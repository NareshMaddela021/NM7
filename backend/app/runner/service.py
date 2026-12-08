# ruff: noqa: E501  (plain texts)
"""The code runner's rules on nm7-api: the switch, "not set up yet", rate limits, the queue, run records, Admin numbers.

switch        Admin → Code runner → "Let people run C, C++, Java, Go and Node" (site.runner.on), OFF by default.
              Admins can still press "Test run" while it is off, to check the server.
not set up    RUNNER_URL / RUNNER_SECRET missing: every run answers 503 "runner_not_set_up" with a calm line and
              GET /api/runner/status says so (the playground shows "coming soon" for these languages).
rate limits   per person: runs a minute and runs a day (Admin, within bounds), kept in MongoDB (rate_limit).
queue         queue.RunQueue: RUNNER_CONCURRENT at once, RUNNER_QUEUE_MAX waiting, then 503 "runner_busy".
records       one row per run in runner_runs: who, language, when, how long, status and error kind. NEVER the code,
              its input or its output (step A saves code when the person saves it). Kept 90 days (retention).
"""

import time
from datetime import timedelta
from typing import Any

from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import RUNNER_RUNS
from app.core.errors import ApiError
from app.core.time import now
from app.runner import client as RC
from app.runner.queue import QueueFull, RunQueue
from app.trust import retention as R

DEFAULTS: dict[str, Any] = {"on": False, "runs_per_minute": 10, "runs_per_day": 200}
BOUNDS: dict[str, tuple[int, int]] = {"runs_per_minute": (1, 60), "runs_per_day": (10, 5000)}
MAX_SOURCE = 64 * 1024
MAX_STDIN = 64 * 1024
MAX_CASES = 8  # a Programming basics problem has at most 8 tests (scripts/basics/build.py)

TEXT = {
    "runner_off": "Running C, C++, Java, Go and Node isn’t open yet. It is coming soon.",
    "runner_not_set_up": "Nm7’s code runner isn’t set up yet, so C, C++, Java, Go and Node can’t run here for now.",
    "runner_busy": "The code runner is busy right now. Please press Run again in a few seconds.",
    "runner_down": "The code runner didn’t answer. Please press Run again in a moment; your code is still here.",
    "rate_limited": "You have run code many times in a short while. Please wait a little and try again.",
}

R.register(R.DataType("runner_runs", "Code runner run records (language, time taken, result; never the code)", 90, 7, 365, RUNNER_RUNS,
                      field="at", note="Deleted by the daily job"))  # fmt: skip


QUEUE: RunQueue | None = None  # made on first use (from RUNNER_CONCURRENT / RUNNER_QUEUE_MAX); tests put their own


def queue() -> RunQueue:
    global QUEUE
    if QUEUE is None:
        s = get_settings()
        QUEUE = RunQueue(s.runner_concurrent, s.runner_queue_max)
    return QUEUE


def settings_of(site: dict[str, Any]) -> dict[str, Any]:
    st = site.get("runner") or {}
    out = {**DEFAULTS, **{k: v for k, v in st.items() if k in DEFAULTS}}
    out["on"] = bool(out["on"])
    for k, (lo, hi) in BOUNDS.items():
        try:
            out[k] = max(lo, min(hi, int(out[k])))
        except (TypeError, ValueError):
            out[k] = DEFAULTS[k]
    return out


def state(site: dict[str, Any]) -> str:
    """ "ready", "off" (the switch) or "not_set_up" (env vars missing)."""
    if not RC.configured():
        return "not_set_up"
    return "ready" if settings_of(site)["on"] else "off"


def public_status(site: dict[str, Any]) -> dict[str, Any]:
    """What the playground (step A) needs to decide whether to show Run for these languages."""
    s = state(site)
    return {
        "state": s, "ready": s == "ready", "message": "" if s == "ready" else TEXT[f"runner_{s}"],
        "languages": [{"key": k, "label": v} for k, v in RC.LANGUAGES.items()],
        "limits": {"wallMs": RC.WALL_MS, "memoryMb": RC.MEMORY_MB, "sourceKb": MAX_SOURCE // 1024, "stdinKb": MAX_STDIN // 1024, "outputKb": RC.OUTPUT_KB},
    }  # fmt: skip


async def _record(
    db, uid: str, language: str, status: str, kind: str | None, ms: int, run_ms: int | None = None
) -> None:
    await db[RUNNER_RUNS].insert_one({"user_id": uid, "language": language, "at": now(), "status": status,
                                      "error_kind": kind, "duration_ms": ms, "run_ms": run_ms})  # fmt: skip


def result_out(res: RC.Result, ms: int) -> dict[str, Any]:
    return {
        "status": res.status, "stdout": res.stdout, "stderr": res.stderr, "compileOutput": res.compile_output,
        "exitCode": res.exit_code, "timeMs": res.time_ms, "memoryKb": res.memory_kb, "truncated": res.truncated,
        "totalMs": ms, "version": res.version,
    }  # fmt: skip


async def run(db, uid: str, language: str, source: str, stdin: str = "", admin_test: bool = False) -> dict[str, Any]:
    from app.site import get_site

    s = state(await get_site(db))
    if s == "not_set_up" or (s == "off" and not admin_test):
        raise ApiError(503, f"runner_{s}", TEXT[f"runner_{s}"])
    if language not in RC.LANGUAGES:
        raise ApiError(400, "language", "This language can’t run on Nm7’s runner.")
    if not source.strip():
        raise ApiError(400, "empty", "Write some code first.")
    if not admin_test:
        st = settings_of(await get_site(db))
        key = f"runner:{uid}"
        await rate_limit.check(db, key, [(st["runs_per_minute"], timedelta(minutes=1)), (st["runs_per_day"], timedelta(days=1))], TEXT["rate_limited"])  # fmt: skip
        await rate_limit.record(db, key)
    t0 = time.monotonic()
    try:
        async with queue().slot():
            res = await RC.execute(language, source, stdin)
    except QueueFull:
        await _record(db, uid, language, "busy", "queue_full", int((time.monotonic() - t0) * 1000))
        raise ApiError(503, "runner_busy", TEXT["runner_busy"], headers={"Retry-After": "5"}) from None
    except RC.RunnerDown as e:
        await _record(db, uid, language, "failed", e.kind.split(":")[0], int((time.monotonic() - t0) * 1000))
        raise ApiError(503, "runner_down", TEXT["runner_down"], headers={"Retry-After": "10"}) from None
    ms = int((time.monotonic() - t0) * 1000)
    await _record(db, uid, language, "done", None if res.status == "ok" else res.status, ms, res.time_ms)
    return result_out(res, ms)


async def run_cases(db, uid: str, language: str, source: str, stdins: list[str]) -> dict[str, Any]:
    """A whole program on each test's input (Programming basics): one run for the switch and the rate limits, one
    queue slot, then the program once per case in a fresh sandbox. Stops at a compile error (it is the same for all)."""
    from app.site import get_site

    s = state(await get_site(db))
    if s != "ready":
        raise ApiError(503, f"runner_{s}", TEXT[f"runner_{s}"])
    if language not in RC.LANGUAGES:
        raise ApiError(400, "language", "This language can’t run on Nm7’s runner.")
    if not source.strip():
        raise ApiError(400, "empty", "Write some code first.")
    if not 1 <= len(stdins) <= MAX_CASES:
        raise ApiError(400, "cases", f"Send 1 to {MAX_CASES} cases.")
    st = settings_of(await get_site(db))
    key = f"runner:{uid}"
    await rate_limit.check(db, key, [(st["runs_per_minute"], timedelta(minutes=1)), (st["runs_per_day"], timedelta(days=1))], TEXT["rate_limited"])  # fmt: skip
    await rate_limit.record(db, key)
    t0 = time.monotonic()
    results: list[RC.Result] = []
    try:
        async with queue().slot():
            for stdin in stdins:
                res = await RC.execute(language, source, stdin)
                results.append(res)
                if res.status == "compile_error":
                    break
    except QueueFull:
        await _record(db, uid, language, "busy", "queue_full", int((time.monotonic() - t0) * 1000))
        raise ApiError(503, "runner_busy", TEXT["runner_busy"], headers={"Retry-After": "5"}) from None
    except RC.RunnerDown as e:
        await _record(db, uid, language, "failed", e.kind.split(":")[0], int((time.monotonic() - t0) * 1000))
        raise ApiError(503, "runner_down", TEXT["runner_down"], headers={"Retry-After": "10"}) from None
    ms = int((time.monotonic() - t0) * 1000)
    out = cases_out(results, ms)
    worst = next((r.status for r in results if r.status != "ok"), None)
    await _record(db, uid, language, "done", worst, ms, sum(r.time_ms or 0 for r in results))
    return out


def cases_out(results: list[RC.Result], ms: int) -> dict[str, Any]:
    """{status: ok | compile_error, compileOutput, results}: the answer to a run with cases."""
    if results and results[-1].status == "compile_error":
        return {"status": "compile_error", "compileOutput": results[-1].compile_output, "results": [], "totalMs": ms}
    return {
        "status": "ok",
        "compileOutput": "",
        "results": [result_out(r, r.time_ms or 0) for r in results],
        "totalMs": ms,
    }


async def admin_numbers(db, days: int = 30) -> dict[str, Any]:
    """Queue now, and for the last `days` days: runs per language, errors per kind, average time, estimated cost."""
    since = now() - timedelta(days=days)
    per_lang = {r["_id"]: r for r in await (await db[RUNNER_RUNS].aggregate([
        {"$match": {"at": {"$gte": since}}},
        {"$group": {"_id": "$language", "runs": {"$sum": 1}, "done": {"$sum": {"$cond": [{"$eq": ["$status", "done"]}, 1, 0]}},
                    "avgMs": {"$avg": {"$cond": [{"$eq": ["$status", "done"]}, "$duration_ms", None]}}}},
    ])).to_list(50)}  # fmt: skip
    errors = await (await db[RUNNER_RUNS].aggregate([
        {"$match": {"at": {"$gte": since}, "error_kind": {"$ne": None}}},
        {"$group": {"_id": {"status": "$status", "kind": "$error_kind"}, "n": {"$sum": 1}}}, {"$sort": {"n": -1}},
    ])).to_list(50)  # fmt: skip
    total = sum(r["runs"] for r in per_lang.values())
    done = [r for r in per_lang.values() if r.get("avgMs") is not None]
    avg = round(sum(r["avgMs"] * r["done"] for r in done) / max(1, sum(r["done"] for r in done))) if done else None
    s = get_settings()
    cost = float(s.runner_monthly_cost or 0)
    return {
        "queue": queue().stats(),
        "days": days,
        "total": total,
        "last24h": await db[RUNNER_RUNS].count_documents({"at": {"$gte": now() - timedelta(days=1)}}),
        "languages": [{"key": k, "label": v, "runs": per_lang.get(k, {}).get("runs", 0),
                       "avgMs": round(per_lang[k]["avgMs"]) if per_lang.get(k, {}).get("avgMs") is not None else None} for k, v in RC.LANGUAGES.items()],
        "errors": [{"status": e["_id"]["status"], "kind": e["_id"]["kind"], "count": e["n"]} for e in errors],
        "programErrors": sum(e["n"] for e in errors if e["_id"]["status"] == "done"),
        "runnerErrors": sum(e["n"] for e in errors if e["_id"]["status"] != "done"),
        "avgMs": avg,
        "cost": {"monthly": cost, "currency": s.runner_cost_currency, "set": cost > 0,
                 "perRun": round(cost / (total * 30 / days), 4) if cost and total else None},
    }  # fmt: skip
