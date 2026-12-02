# ruff: noqa: E501  (plain texts)
"""Code playground STEP C: checking code against HIDDEN tests, on the server, with a score.

  POST /api/me/playground/check {problem | project, language, source}
       problem: a practice problem / daily challenge (problems.py)
       project: the public address of someone's published project that has hidden tests (projects.py)
       -> {score 0-100, passed, total (hidden tests), samples: [{name, passed, status, stdout, expected}], best}

The hidden tests' input and expected output never leave the server; the answer only says how many passed. The code
runs on the T14 sandbox (app/trust/code: the provider Admin chose, with Admin's limits: CPU, memory, output, no
network), never on this API server and never in the browser. Only a sandbox Nm7 runs itself is used (the self-hosted
Judge0 / the runner server, or the test sandbox where T14 allows it); a third-party hosted API (RapidAPI) is refused,
so playground code is never sent to another company to run. Rate limited per person (a minute and a day).

The best and the last score per problem are kept (PLAYGROUND_RESULTS, no code, 1 year, removed with the account) for
"best score" and the daily-challenge streak.
"""

import asyncio
import logging
from datetime import timedelta
from typing import Any

from fastapi import APIRouter
from pydantic import Field

from app.auth.deps import CurrentAuth
from app.core import rate_limit
from app.core.db import DB, PLAYGROUND_PROJECTS, PLAYGROUND_RESULTS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.playground import problems as PB
from app.trust import retention as R

log = logging.getLogger("nm7.playground.checks")
me = APIRouter(prefix="/api/me/playground", tags=["playground"])

RULES = [(6, timedelta(minutes=1)), (80, timedelta(days=1))]
SOURCE_MAX = 50_000
SHOW = 2000
SANDBOX_DOWN = "Checking hidden tests is paused for a moment. Your code is fine: try again in a minute."
# Node has no readLine() / prompt(): the same helpers as the playground's JavaScript engine, reading stdin
JS_PRELUDE = (
    "const __nm7In = require('fs').readFileSync(0, 'utf8').split('\\n'); let __nm7At = 0;\n"
    "const readLine = () => (__nm7At < __nm7In.length ? __nm7In[__nm7At++] : null); const prompt = readLine;\n"
)

R.register(R.DataType("playground_results", "Playground scores (best score per practice problem, no code)", 365, 30, 730,
                      PLAYGROUND_RESULTS, field="at", note="Deleted by the daily job, or with the account"))  # fmt: skip


class CheckIn(CamelModel):
    problem: str | None = Field(None, max_length=40)
    project: str | None = Field(None, max_length=40)
    language: str = Field(max_length=20)
    source: str = Field(max_length=SOURCE_MAX)


async def sandbox(db, uid: str):
    """The T14 sandbox for this person, with its limits; None when none can be used."""
    from app.site import get_site
    from app.trust.code import service as TS

    site = await get_site(db)
    st = TS.settings_of(site)
    p = await TS.provider_for(db, uid, site)
    if p is None or getattr(p, "_rapid", lambda: False)():
        return None, None
    return p, TS.limits_of(st)


async def run_cases(db, uid: str, language: str, source: str, cases: list[dict[str, str]]) -> list[Any]:
    """Runs `source` against the cases on the sandbox (rate limited). Raises 503 when the sandbox is down."""
    from app.trust.code import providers as P
    from app.trust.code import service as TS

    if language not in PB.LANGS:
        raise ApiError(400, "language", "Hidden tests run Python or JavaScript code.")
    key = f"playground-check:{uid}"
    await rate_limit.check(db, key, RULES, "You are checking very often. Please wait a minute and try again.")
    p, limits = await sandbox(db, uid)
    if not p:
        raise ApiError(503, "sandbox_down", SANDBOX_DOWN)
    code = (JS_PRELUDE + source) if language == "javascript" else source
    try:
        async with asyncio.timeout(60):
            async with TS._slots:
                res = await p.run(code, language, [P.Case(c["stdin"], c["expected"]) for c in cases], limits)
    except (P.ProviderDown, TimeoutError) as e:
        log.info("playground check: sandbox down (%s)", e)
        raise ApiError(503, "sandbox_down", SANDBOX_DOWN) from None
    await rate_limit.record(db, key)
    return res


def score_of(samples: list[dict[str, Any]], hidden: list[dict[str, Any]], res: list[Any]) -> dict[str, Any]:
    from app.trust.code import providers as P

    ok = [
        r.status == "ran" and P.same_output(r.stdout, c["expected"])
        for c, r in zip([*samples, *hidden], res, strict=False)
    ]
    ns = len(samples)
    shown = [{"name": s.get("name") or f"Sample {i + 1}", "passed": ok[i] if i < len(ok) else False,
              "status": res[i].status if i < len(res) else "runtime_error",
              "stdout": (res[i].stdout if i < len(res) else "")[:SHOW], "stderr": (res[i].stderr if i < len(res) else "")[:SHOW],
              "expected": s["expected"]} for i, s in enumerate(samples)]  # fmt: skip
    passed = sum(1 for x in ok[ns:] if x)
    total = len(hidden)
    return {"score": round(100 * passed / total) if total else 0, "passed": passed, "total": total, "samples": shown}


async def record(db, uid: str, key: str, score: int) -> int:
    """Keeps the last and best score (no code). Returns the best."""
    t = now()
    doc = await db[PLAYGROUND_RESULTS].find_one_and_update(
        {"_id": f"{uid}:{key}"},
        {"$set": {"user_id": uid, "key": key, "last": score, "at": t}, "$max": {"best": score}, "$inc": {"tries": 1}},
        upsert=True,
        return_document=True,
    )
    return int((doc or {}).get("best") or score)


@me.post("/check")
async def check(body: CheckIn, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    if body.problem:
        prob = PB.BY_ID.get(body.problem)
        if not prob:
            raise ApiError(404, "not_found", "That problem isn't there any more.")
        samples, hidden, key = prob["samples"], prob["hidden"], f"problem:{prob['id']}"
    elif body.project:
        pr = await db[PLAYGROUND_PROJECTS].find_one({"pub": body.project}, {"tests": 1})
        hidden = [t for t in (pr or {}).get("tests") or [] if t.get("hidden")]
        if not pr or not hidden:
            raise ApiError(404, "not_found", "That project isn't published any more, or has no hidden tests.")
        samples = [t for t in pr["tests"] if not t.get("hidden")]
        key = f"project:{body.project}"
    else:
        raise ApiError(400, "target", "Pick a problem or a project to check.")
    res = await run_cases(db, uid, body.language, body.source, [*samples, *hidden])
    out = score_of(samples, hidden, res)
    out["best"] = await record(db, uid, key, out["score"])
    return out


public = APIRouter(prefix="/api/public/playground", tags=["playground"])


@public.get("/problems")
async def problem_list(lang: str = "en") -> dict[str, Any]:
    return {"items": [{k: v for k, v in PB.public(p, lang).items() if k in ("id", "level", "roles", "title", "hiddenCount")}
                      for p in PB.PROBLEMS]}  # fmt: skip


@public.get("/problems/{pid}")
async def problem_one(pid: str, lang: str = "en") -> dict[str, Any]:
    p = PB.BY_ID.get(pid)
    if not p:
        raise ApiError(404, "not_found", "That problem isn't there any more.")
    return {"item": PB.public(p, lang)}
