# ruff: noqa: E501  (dense response lines)
"""Code runner endpoints (Code Playground step B). The playground page (step A) calls the first two.

  GET  /api/runner/status       {state: ready | off | not_set_up, ready, message, languages [{key, label}], limits}
  POST /api/runner/run          {language: c | cpp | java | go | javascript, source, stdin?}  (signed in)
                                → {status: ok | compile_error | runtime_error | time_limit | memory_limit | output_limit,
                                   stdout, stderr, compileOutput, exitCode, timeMs, memoryKb, truncated, totalMs, version}
                                With cases [{stdin}] (1 to 8; Programming basics: a whole program and its tests) the
                                program runs once per case, as one run for the rate limits, and the answer is
                                {status: ok | compile_error, compileOutput, results: [one answer as above per case]}
                                503 runner_off / runner_not_set_up / runner_busy / runner_down, 429 rate_limited
Admin ("jobs" to read, "settings" to change; audited):
  GET  /api/admin/runner        switch, rate limits, set / not set (never values), queue, runs per language, errors,
                                average time, estimated monthly cost
  PUT  /api/admin/runner        {on, runsPerMinute, runsPerDay}
  POST /api/admin/runner/health ask the runner server if it is up (and which languages it has)
  POST /api/admin/runner/test   {language}: runs a tiny "hello" program, even while the switch is off
"""

from typing import Any

from fastapi import APIRouter, Request
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.core.config import get_settings
from app.core.db import DB
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.runner import client as RC
from app.runner import service as S
from app.site import get_site, save_site
from app.trust import retention as R

me = APIRouter(prefix="/api/runner", tags=["runner"])
admin = APIRouter(prefix="/api/admin/runner", tags=["runner"])

HELLO = {
    "c": '#include <stdio.h>\nint main(void) { printf("hello from Nm7\\n"); return 0; }\n',
    "cpp": '#include <iostream>\nint main() { std::cout << "hello from Nm7" << std::endl; }\n',
    "java": 'public class Main { public static void main(String[] a) { System.out.println("hello from Nm7"); } }\n',
    "go": 'package main\n\nimport "fmt"\n\nfunc main() { fmt.Println("hello from Nm7") }\n',
    "javascript": 'console.log("hello from Nm7");\n',
}


class CaseIn(CamelModel):
    stdin: str = Field("", max_length=S.MAX_STDIN)


class RunIn(CamelModel):
    language: str = Field(max_length=20)
    source: str = Field(max_length=S.MAX_SOURCE)
    stdin: str = Field("", max_length=S.MAX_STDIN)
    cases: list[CaseIn] | None = Field(None, min_length=1, max_length=S.MAX_CASES)


@me.get("/status")
async def status(db: DB) -> dict[str, Any]:
    return S.public_status(await get_site(db))


@me.post("/run")
async def run(body: RunIn, db: DB, auth: CustomerAuth) -> dict[str, Any]:
    if body.cases is not None:
        return await S.run_cases(db, auth.user.id, body.language, body.source, [c.stdin for c in body.cases])
    return await S.run(db, auth.user.id, body.language, body.source, body.stdin)


# --- admin ---------------------------------------------------------------------------------------------------------------


async def admin_out(db) -> dict[str, Any]:
    site = await get_site(db)
    st = S.settings_of(site)
    s = get_settings()
    return {
        "settings": {"on": st["on"], "runsPerMinute": st["runs_per_minute"], "runsPerDay": st["runs_per_day"]},
        "bounds": {"runsPerMinute": list(S.BOUNDS["runs_per_minute"]), "runsPerDay": list(S.BOUNDS["runs_per_day"])},
        "state": S.state(site),
        "keys": {"RUNNER_URL": bool(s.runner_url), "RUNNER_SECRET": len(s.runner_secret) >= 32, "RUNNER_MONTHLY_COST": s.runner_monthly_cost > 0},
        "limits": S.public_status(site)["limits"],
        "recordDays": R.days_for(site, "runner_runs"),
        "numbers": await S.admin_numbers(db),
    }  # fmt: skip


@admin.get("")
async def overview(db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    return await admin_out(db)


class SettingsIn(CamelModel):
    on: bool = False
    runs_per_minute: int
    runs_per_day: int


@admin.put("")
async def put_settings(body: SettingsIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    new = body.model_dump()
    for k, (lo, hi) in S.BOUNDS.items():
        if not lo <= new[k] <= hi:
            raise ApiError(400, "bounds", f"{k} must be between {lo} and {hi}.")
    before = S.settings_of(await get_site(db))
    if new != {k: before[k] for k in new}:
        await save_site(db, {"runner": new})
        await audit(
            db, auth.user.id, "runner.settings", target="site", data={"from": before, "to": new}, ip=client_ip(request)
        )
    return await admin_out(db)


@admin.post("/health")
async def health(_: AdminAuth("jobs")) -> dict[str, Any]:
    return {**await RC.health(), "at": ms(now())}


class TestIn(CamelModel):
    language: str = Field(max_length=20)


@admin.post("/test")
async def test_run(body: TestIn, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    if body.language not in HELLO:
        raise ApiError(400, "language", "Pick C, C++, Java, Go or Node.")
    out = await S.run(db, auth.user.id, body.language, HELLO[body.language], admin_test=True)
    return {**out, "passed": out["status"] == "ok" and out["stdout"].strip() == "hello from Nm7"}
