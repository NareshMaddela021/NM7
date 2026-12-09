# ruff: noqa: E501
"""Code Playground step B: Nm7's own runner. Signing (nm7-api signs, the proxy checks: tampered, expired, replayed,
wrong secret), the proxy (limits set by its own config, languages, size, busy, allowed addresses), a real proxy end to
end, the API (switch OFF by default, "not set up yet", mocked runner answers, run records without code, per-person
rate limits, the queue full → busy), Admin numbers and cost, the T14 provider, and the sandbox config files (no
network, 10 s, 256 MB, process / file / output limits; Piston unreachable from the internet)."""

import asyncio
import importlib.util
import json
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from app.core.config import get_settings
from app.core.db import AUDIT_LOG, RUNNER_RUNS
from app.runner import client as RC
from app.runner import service as S
from app.runner import signing as BS
from app.runner.queue import QueueFull, RunQueue
from app.trust.code import providers as P
from tests.conftest import signup

RUNNER = Path(__file__).resolve().parents[2] / "runner"
SECRET = "s" * 40
URL = "https://runner.test"


def _load(name: str):
    sys.path.insert(0, str(RUNNER / "proxy"))
    try:
        spec = importlib.util.spec_from_file_location(f"nm7_runner_{name}", RUNNER / "proxy" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(str(RUNNER / "proxy"))


PS = _load("signing")
PX = _load("proxy")


def cfg(**kw):
    base = {"secret": SECRET, "piston": "http://piston:2000", "languages": list(PX.LANGUAGES), "allowed_ips": [],
            "max_concurrent": 2, "wall_ms": 10_000, "compile_ms": 10_000, "memory_mb": 256, "compile_memory_mb": 256}  # fmt: skip
    return {**base, **kw}


def signed(method="POST", path="/run", body=b"{}", secret=SECRET, **kw):
    return BS.sign(secret, method, path, body, **kw)


@pytest.fixture
def runner_env(monkeypatch):
    """The runner is set up (env vars) and switched on; a fresh queue."""
    monkeypatch.setattr(get_settings(), "runner_url", URL)
    monkeypatch.setattr(get_settings(), "runner_secret", SECRET)
    monkeypatch.setattr(S, "QUEUE", RunQueue(2, 4, wait_s=2))
    return monkeypatch


def mock_runner(monkeypatch, answer, seen=None):
    """The runner server, mocked: checks the signature with the PROXY's own code, then answers `answer`."""
    nonces = PS.Nonces()

    def handler(req: httpx.Request):
        body = req.read()
        why = PS.verify(SECRET, req.method, req.url.path, dict(req.headers), body, nonces)
        if seen is not None:
            seen.append({"path": req.url.path, "why": why, "body": json.loads(body) if body else None})
        if why:
            return httpx.Response(401, json={"error": why})
        a = answer(json.loads(body) if body else {}) if callable(answer) else answer
        return a if isinstance(a, httpx.Response) else httpx.Response(200, json=a)

    monkeypatch.setattr(RC, "HTTP_CLIENT", httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def ok_answer(stdout="hi\n", **run):
    return {"language": "c", "version": "10.2.0", "compile": {"stdout": "", "stderr": "", "code": 0, "signal": None},
            "run": {"stdout": stdout, "stderr": "", "code": 0, "signal": None, "wall_time": 12, "memory": 2_000_000, **run}}  # fmt: skip


async def switch_on(db, on=True, **kw):
    await db["settings"].update_one({"_id": "site"}, {"$set": {"runner": {"on": on, **kw}}}, upsert=True)


# --- signing ---------------------------------------------------------------------------------------------------------


def test_backend_signature_is_accepted_by_the_proxy_and_tampering_is_refused():
    body = b'{"language":"c","source":"int main(){}"}'
    n = PS.Nonces()
    h = signed(body=body)
    assert PS.verify(SECRET, "POST", "/run", h, body, n) == ""
    assert BS.message("POST", "/run", "1", "n", b"x") == PS.message("POST", "/run", "1", "n", b"x")  # same scheme
    # a changed body, path, method, signature or a different secret
    assert PS.verify(SECRET, "POST", "/run", signed(body=body), body + b" ", n) == "bad_signature"
    assert PS.verify(SECRET, "POST", "/health", signed(body=body), body, n) == "bad_signature"
    assert PS.verify(SECRET, "GET", "/run", signed(body=body), body, n) == "bad_signature"
    assert PS.verify(SECRET, "POST", "/run", signed(body=body, secret="t" * 40), body, n) == "bad_signature"
    bad = {**signed(body=body)}
    bad["X-Nm7-Sig"] = "0" * 64
    assert PS.verify(SECRET, "POST", "/run", bad, body, n) == "bad_signature"
    # missing headers, malformed nonce, no secret on the runner
    assert PS.verify(SECRET, "POST", "/run", {}, body, n) == "unsigned"
    assert PS.verify(SECRET, "POST", "/run", signed(body=body, nonce="short"), body, n) == "bad_headers"
    assert PS.verify("", "POST", "/run", signed(body=body), body, n) == "not_configured"


def test_expired_and_future_requests_are_refused():
    n = PS.Nonces()
    old = signed(ts=int(time.time()) - PS.MAX_SKEW - 5)
    assert PS.verify(SECRET, "POST", "/run", old, b"{}", n) == "expired"
    future = signed(ts=int(time.time()) + PS.MAX_SKEW + 5)
    assert PS.verify(SECRET, "POST", "/run", future, b"{}", n) == "expired"
    fresh = signed(ts=int(time.time()) - 30)
    assert PS.verify(SECRET, "POST", "/run", fresh, b"{}", n) == ""


def test_a_replayed_request_is_refused_and_a_forgery_does_not_burn_the_nonce():
    n = PS.Nonces()
    h = signed()
    forged = {**h, "X-Nm7-Sig": "f" * 64}
    assert PS.verify(SECRET, "POST", "/run", forged, b"{}", n) == "bad_signature"
    assert PS.verify(SECRET, "POST", "/run", h, b"{}", n) == ""  # the real one still works once
    assert PS.verify(SECRET, "POST", "/run", h, b"{}", n) == "replayed"
    small = PS.Nonces(limit=3)  # bounded memory: the oldest nonces are dropped
    for i in range(10):
        assert small.use(f"{i:032x}", time.time())
    assert len(small._seen) <= 3


# --- the proxy ---------------------------------------------------------------------------------------------------------


def test_proxy_sets_the_limits_itself_and_refuses_what_it_should(monkeypatch):
    r = PX.Runner(cfg())
    sent = []
    monkeypatch.setattr(r, "piston", lambda m, p, b=None, timeout=30: sent.append(b) or ok_answer())

    def call(payload, path="/run", method="POST", ip="203.0.113.9", **kw):
        body = json.dumps(payload).encode()
        return r.handle(method, path, signed(method, path, body, **kw), body, ip)

    code, out = call({"language": "cpp", "source": "int main(){}", "wallMs": 999_999, "memoryMb": 4096})
    assert code == 200 and out["run"]["stdout"] == "hi\n"
    req = sent[-1]
    assert req["language"] == "c++" and req["files"][0]["name"] == "main.cpp"
    assert req["run_timeout"] == 10_000 and req["compile_timeout"] == 10_000  # never more than 10 s
    assert req["run_memory_limit"] == 256 * 1024 * 1024 and req["compile_memory_limit"] == 256 * 1024 * 1024
    call({"language": "java", "source": "class Main{}", "wallMs": 2000, "memoryMb": 64})
    assert sent[-1]["run_timeout"] == 2000 and sent[-1]["run_memory_limit"] == 64 * 1024 * 1024  # less is fine
    assert call({"language": "rust", "source": "fn main(){}"}) == (400, {"error": "bad_language"})
    assert call({"language": "c", "source": "  "})[0] == 400
    assert call({"language": "c", "source": "x"}, path="/admin")[0] == 404
    body = b'{"language":"c","source":"x"}'
    assert r.handle("POST", "/run", {}, body, "1.2.3.4") == (401, {"error": "unsigned"})
    assert r.handle("POST", "/run", {}, b"x" * (PX.MAX_BODY + 1), "1.2.3.4")[0] == 413
    # only the listed addresses, when a list is set
    r2 = PX.Runner(cfg(allowed_ips=["198.51.100.7"]))
    monkeypatch.setattr(r2, "piston", lambda *a, **k: ok_answer())
    assert r2.handle("POST", "/run", signed(body=body), body, "203.0.113.9") == (403, {"error": "forbidden"})
    assert r2.handle("POST", "/run", signed(body=body), body, "198.51.100.7")[0] == 200
    # all slots taken → 429 busy (nm7-api says "busy, press Run again")
    r3 = PX.Runner(cfg(max_concurrent=1))
    monkeypatch.setattr(r3, "piston", lambda *a, **k: ok_answer())
    r3.slots.acquire()
    assert r3.handle("POST", "/run", signed(body=body), body, "1.2.3.4") == (429, {"error": "busy"})
    r3.slots.release()
    assert r3.handle("POST", "/run", signed(body=body), body, "1.2.3.4")[0] == 200


def test_proxy_answers_only_the_fields_nm7_needs():
    a = ok_answer()
    a["run"]["output"] = "x"
    a["extra"] = "secret-ish"
    out = PX.trim(a)
    assert "extra" not in out and "output" not in out["run"] and out["run"]["stdout"] == "hi\n"


async def test_a_real_proxy_end_to_end(runner_env, monkeypatch):
    """nm7-api's client → the proxy over HTTP on localhost (fake Piston) → a result."""
    r = PX.Runner(cfg())
    got = []
    monkeypatch.setattr(r, "piston", lambda m, p, b=None, timeout=30: got.append((m, p, b)) or (
        [{"language": "go", "version": "1.16.2"}] if p.endswith("runtimes") else ok_answer("42\n")))  # fmt: skip
    srv = ThreadingHTTPServer(("127.0.0.1", 0), PX.make_handler(r))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        monkeypatch.setattr(get_settings(), "runner_url", f"http://127.0.0.1:{srv.server_address[1]}")
        monkeypatch.setattr(RC, "HTTP_CLIENT", None)
        res = await RC.execute("go", "package main", "1 2\n")
        assert res.status == "ok" and res.stdout == "42\n"
        assert got[-1][1] == "/api/v2/execute" and got[-1][2]["stdin"] == "1 2\n"
        h = await RC.health()
        assert h["ok"] and h["runtimes"] == ["go 1.16.2"]
        monkeypatch.setattr(get_settings(), "runner_secret", "w" * 40)  # a different secret: refused
        with pytest.raises(RC.RunnerDown) as e:
            await RC.execute("go", "package main")
        assert e.value.kind == "auth"
    finally:
        srv.shutdown()
        srv.server_close()


# --- answers → results ----------------------------------------------------------------------------------------------


def test_runner_answers_map_to_plain_statuses():
    assert RC.result_of(ok_answer()).status == "ok"
    ce = RC.result_of({"compile": {"code": 1, "stderr": "main.c:1: error: expected ';'"}, "run": {}})
    assert ce.status == "compile_error" and "expected" in ce.compile_output
    assert (
        RC.result_of({"compile": {"code": None, "status": "TO", "signal": "SIGKILL"}, "run": {}}).status == "time_limit"
    )
    assert RC.result_of(ok_answer(status="TO", signal="SIGKILL", code=None)).status == "time_limit"
    assert (
        RC.result_of(ok_answer(status="SG", signal="SIGKILL", code=None, memory=260 * 1024 * 1024)).status
        == "memory_limit"
    )
    assert RC.result_of(ok_answer(status="OL", code=None)).status == "output_limit"
    assert RC.result_of(ok_answer(status="RE", code=1, stderr="Exception in thread main")).status == "runtime_error"
    assert RC.result_of(ok_answer(code=3)).status == "runtime_error"
    big = RC.result_of(ok_answer(stdout="x" * (RC.OUTPUT_KB * 1024 + 50)))
    assert big.truncated and len(big.stdout) == RC.OUTPUT_KB * 1024
    with pytest.raises(RC.RunnerDown):
        RC.result_of(ok_answer(status="XX"))


# --- the API ---------------------------------------------------------------------------------------------------------


async def test_not_set_up_yet_is_calm(client, outbox, monkeypatch, db):
    monkeypatch.setattr(get_settings(), "runner_url", "")
    monkeypatch.setattr(get_settings(), "runner_secret", "")
    await switch_on(db)
    st = (await client.get("/api/runner/status")).json()
    assert st["state"] == "not_set_up" and not st["ready"] and "isn’t set up yet" in st["message"]
    assert [x["key"] for x in st["languages"]] == ["c", "cpp", "java", "go", "javascript"]
    await signup(client, outbox)
    r = await client.post("/api/runner/run", json={"language": "c", "source": "int main(){}"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "runner_not_set_up"
    monkeypatch.setattr(get_settings(), "runner_url", URL)
    monkeypatch.setattr(get_settings(), "runner_secret", "short")  # a weak secret counts as not set up
    assert (await client.get("/api/runner/status")).json()["state"] == "not_set_up"


async def test_switch_is_off_by_default(client, outbox, runner_env, db):
    seen = []
    mock_runner(runner_env, ok_answer(), seen)
    assert S.settings_of({})["on"] is False
    assert (await client.get("/api/runner/status")).json()["state"] == "off"
    await signup(client, outbox)
    r = await client.post("/api/runner/run", json={"language": "c", "source": "int main(){}"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "runner_off"
    assert not seen and await db[RUNNER_RUNS].count_documents({}) == 0  # nothing reached the runner


async def test_run_with_mocked_runner_and_records_without_code(client, outbox, runner_env, db):
    seen = []
    answers = iter([ok_answer("3\n"), {"compile": {"code": 1, "stderr": "error: ;"}, "run": {}},
                    ok_answer(status="TO", signal="SIGKILL", code=None, wall_time=10000), httpx.Response(502), ok_answer(status="XX")])  # fmt: skip
    mock_runner(runner_env, lambda b: next(answers), seen)
    await switch_on(db)
    me = await signup(client, outbox)
    secret_code = "int main(){ /* SECRET-CODE */ }"
    r = await client.post("/api/runner/run", json={"language": "c", "source": secret_code, "stdin": "1 2"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "ok" and r.json()["stdout"] == "3\n" and r.json()["timeMs"] == 12
    assert seen[0]["why"] == "" and seen[0]["body"]["language"] == "c" and seen[0]["body"]["wallMs"] == 10_000
    assert (await client.post("/api/runner/run", json={"language": "c", "source": "x"})).json()[
        "status"
    ] == "compile_error"
    assert (await client.post("/api/runner/run", json={"language": "go", "source": "x"})).json()[
        "status"
    ] == "time_limit"
    for _ in range(2):  # the runner failing on its side: a calm 503, recorded as a runner error
        r = await client.post("/api/runner/run", json={"language": "java", "source": "x"})
        assert r.status_code == 503 and r.json()["error"]["code"] == "runner_down"
    assert (await client.post("/api/runner/run", json={"language": "python", "source": "x"})).status_code == 400
    rows = await db[RUNNER_RUNS].find({}, {"_id": 0}).sort("at", 1).to_list(10)
    assert [(x["language"], x["status"], x["error_kind"]) for x in rows] == [
        ("c", "done", None), ("c", "done", "compile_error"), ("go", "done", "time_limit"),
        ("java", "failed", "status_502"), ("java", "failed", "sandbox")]  # fmt: skip
    assert all(x["user_id"] == me["id"] and isinstance(x["duration_ms"], int) for x in rows)
    # isoformat ("…-01T21:…"), not str ("…-01 21:…"): a timestamp alone must not look like the stdin "1 2"
    text = json.dumps(rows, default=lambda v: v.isoformat())
    assert "SECRET-CODE" not in text and "source" not in text and "stdout" not in text and "1 2" not in text


def test_cases_answer_shape():
    ok = RC.result_of(ok_answer("6\n"))
    bad = RC.result_of(ok_answer(status="RE", code=1, stderr="boom"))
    out = S.cases_out([ok, bad], 40)
    assert out["status"] == "ok" and [r["status"] for r in out["results"]] == ["ok", "runtime_error"]
    assert out["results"][0]["stdout"] == "6\n" and out["results"][1]["stderr"] == "boom" and out["totalMs"] == 40
    ce = RC.result_of({"compile": {"code": 1, "stderr": "main.c:2: error"}, "run": {}})
    assert S.cases_out([ce], 5) == {
        "status": "compile_error",
        "compileOutput": "main.c:2: error",
        "results": [],
        "totalMs": 5,
    }


async def test_run_with_cases_is_one_run_per_test_and_one_for_the_limits(client, outbox, runner_env, db):
    seen = []
    answers = iter([ok_answer("2\n"), ok_answer("4\n"), ok_answer("", status="RE", code=1, stderr="crash"),
                    {"compile": {"code": 1, "stderr": "error: ;"}, "run": {}}])  # fmt: skip
    mock_runner(runner_env, lambda b: next(answers), seen)
    await switch_on(db, runs_per_minute=1)
    await signup(client, outbox)
    body = {"language": "c", "source": "int main(){}", "cases": [{"stdin": "1"}, {"stdin": "2"}, {"stdin": "x"}]}
    r = await client.post("/api/runner/run", json=body)
    assert r.status_code == 200, r.text
    assert [x["status"] for x in r.json()["results"]] == ["ok", "ok", "runtime_error"]
    assert [x["stdout"] for x in r.json()["results"]] == ["2\n", "4\n", ""]
    assert [x["body"]["stdin"] for x in seen] == ["1", "2", "x"]
    r = await client.post("/api/runner/run", json=body)  # the second run in a minute: over the limit of 1
    assert r.status_code == 429
    await switch_on(db, runs_per_minute=60)
    r = await client.post("/api/runner/run", json={**body, "cases": [{"stdin": "1"}, {"stdin": "2"}]})
    assert r.json()["status"] == "compile_error" and r.json()["compileOutput"] == "error: ;" and len(seen) == 4
    assert (await client.post("/api/runner/run", json={**body, "cases": [{"stdin": ""}] * 9})).status_code in (400, 422)
    assert (await client.post("/api/runner/run", json={**body, "cases": []})).status_code in (400, 422)
    rows = await db[RUNNER_RUNS].find({}, {"_id": 0}).sort("at", 1).to_list(10)
    assert [(x["status"], x["error_kind"]) for x in rows] == [("done", "runtime_error"), ("done", "compile_error")]


async def test_run_needs_sign_in_and_size_caps(client, runner_env, db, outbox):
    mock_runner(runner_env, ok_answer())
    await switch_on(db)
    assert (await client.post("/api/runner/run", json={"language": "c", "source": "x"})).status_code == 401
    await signup(client, outbox)
    big = await client.post("/api/runner/run", json={"language": "c", "source": "x" * (S.MAX_SOURCE + 1)})
    assert big.status_code in (400, 422)


async def test_per_person_rate_limits(client, outbox, runner_env, db, make_client):
    mock_runner(runner_env, ok_answer())
    await switch_on(db, runs_per_minute=3)
    await signup(client, outbox)
    for _ in range(3):
        assert (await client.post("/api/runner/run", json={"language": "c", "source": "x"})).status_code == 200
    r = await client.post("/api/runner/run", json={"language": "c", "source": "x"})
    assert r.status_code == 429 and r.headers.get("retry-after")
    other = make_client()  # someone else still can
    await signup(other, outbox, email="lakshmi@example.com", name="Lakshmi")
    assert (await other.post("/api/runner/run", json={"language": "c", "source": "x"})).status_code == 200


async def test_queue_full_answers_busy(client, outbox, runner_env, db):
    mock_runner(runner_env, ok_answer())
    q = RunQueue(1, 0, wait_s=1)
    runner_env.setattr(S, "QUEUE", q)
    await switch_on(db)
    await signup(client, outbox)
    gate = asyncio.Event()

    async def hold():
        async with q.slot():
            await gate.wait()

    t = asyncio.create_task(hold())
    await asyncio.sleep(0)
    r = await client.post("/api/runner/run", json={"language": "c", "source": "x"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "runner_busy" and r.headers.get("retry-after")
    assert q.stats()["rejected"] == 1
    assert await db[RUNNER_RUNS].find_one({"status": "busy", "error_kind": "queue_full"})
    gate.set()
    await t
    assert (await client.post("/api/runner/run", json={"language": "c", "source": "x"})).status_code == 200


async def test_queue_waits_then_gives_up():
    q = RunQueue(1, 1, wait_s=0.05)
    order = []

    async def job(i, hold):
        async with q.slot():
            order.append(i)
            await asyncio.sleep(hold)

    a = asyncio.create_task(job(1, 0.02))
    await asyncio.sleep(0)
    await job(2, 0)  # waits its turn, then runs
    await a
    assert order == [1, 2]
    a = asyncio.create_task(job(3, 0.2))
    await asyncio.sleep(0)
    with pytest.raises(QueueFull):  # waited longer than wait_s
        await job(4, 0)
    await a
    assert q.stats()["running"] == 0 and q.stats()["waiting"] == 0


# --- admin -----------------------------------------------------------------------------------------------------------


async def test_admin_page_numbers_cost_settings_and_test_run(admin_client, runner_env, db):
    runner_env.setattr(get_settings(), "runner_monthly_cost", 4.5)
    mock_runner(
        runner_env,
        lambda b: ok_answer("hello from Nm7\n") if "hello" in b.get("source", "") else ok_answer(status="RE", code=1),
    )
    owner = await admin_client()
    from app.core.time import now

    t = now()
    await db[RUNNER_RUNS].insert_many(
        [
            {"user_id": "u1", "language": "c", "at": t, "status": "done", "error_kind": None, "duration_ms": 100},
            {
                "user_id": "u1",
                "language": "c",
                "at": t,
                "status": "done",
                "error_kind": "runtime_error",
                "duration_ms": 300,
            },
            {
                "user_id": "u2",
                "language": "java",
                "at": t,
                "status": "failed",
                "error_kind": "timeout",
                "duration_ms": 9000,
            },
        ]  # fmt: skip
    )
    d = (await owner.get("/api/admin/runner")).json()
    assert d["settings"]["on"] is False and d["state"] == "off"
    assert d["keys"] == {"RUNNER_URL": True, "RUNNER_SECRET": True, "RUNNER_MONTHLY_COST": True}
    assert SECRET not in json.dumps(d)
    n = d["numbers"]
    langs = {x["key"]: x for x in n["languages"]}
    assert n["total"] == 3 and langs["c"]["runs"] == 2 and langs["c"]["avgMs"] == 200 and langs["java"]["runs"] == 1
    assert n["avgMs"] == 200 and n["programErrors"] == 1 and n["runnerErrors"] == 1
    assert n["cost"]["monthly"] == 4.5 and n["cost"]["perRun"] == 1.5 and n["queue"]["concurrent"] == 2
    # the test run works while the switch is off
    tr = (await owner.post("/api/admin/runner/test", json={"language": "go"})).json()
    assert tr["passed"] and tr["status"] == "ok"
    # settings: bounds, audit, permission
    assert (
        await owner.put("/api/admin/runner", json={"on": True, "runsPerMinute": 0, "runsPerDay": 100})
    ).status_code == 400
    r = await owner.put("/api/admin/runner", json={"on": True, "runsPerMinute": 5, "runsPerDay": 100})
    assert r.status_code == 200 and r.json()["state"] == "ready" and r.json()["settings"]["runsPerMinute"] == 5
    assert await db[AUDIT_LOG].find_one({"action": "runner.settings"})
    sup = await admin_client("support", "sup@nm7.si")
    assert (
        await sup.put("/api/admin/runner", json={"on": False, "runsPerMinute": 5, "runsPerDay": 100})
    ).status_code == 403
    h = (await owner.post("/api/admin/runner/health")).json()
    assert "ok" in h and "at" in h


# --- T14 coding tasks on the runner -----------------------------------------------------------------------------------


async def test_t14_can_use_nm7s_runner(runner_env):
    seen = []
    mock_runner(
        runner_env,
        lambda b: ok_answer("6\n") if b["stdin"] == "1\n" else ok_answer(status="TO", code=None, signal="SIGKILL"),
        seen,
    )
    p = P.get("nm7runner")
    assert p and p.ready() and not p.test
    lim = P.Limits(cpu_s=2, wall_s=3, memory_mb=128, output_kb=8)
    res = await p.run("print(6)", "python", [P.Case("1\n", "6\n"), P.Case("2\n", "x")], lim)
    assert [r.status for r in res] == ["ran", "time_limit"] and res[0].stdout == "6\n"
    assert (
        seen[0]["body"]["wallMs"] == 3000
        and seen[0]["body"]["memoryMb"] == 128
        and seen[0]["body"]["language"] == "python"
    )
    assert (await p.run("select 1", "sql", [P.Case("", "1")], lim))[0].status == "runtime_error"
    runner_env.setattr(get_settings(), "runner_url", "")
    assert not p.ready()
    with pytest.raises(P.ProviderDown):
        await p.run("x", "python", [P.Case("", "")], lim)


# --- the sandbox config files ----------------------------------------------------------------------------------------


def _env_file(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip()
    return out


def test_piston_config_disables_network_and_sets_every_limit():
    env = _env_file(RUNNER / "piston.env")
    assert env["PISTON_DISABLE_NETWORKING"] == "true"
    assert int(env["PISTON_RUN_TIMEOUT"]) <= 10_000 and int(env["PISTON_COMPILE_TIMEOUT"]) <= 10_000
    assert int(env["PISTON_RUN_CPU_TIME"]) <= 10_000
    assert 0 < int(env["PISTON_RUN_MEMORY_LIMIT"]) <= 256 * 1024 * 1024
    assert 0 < int(env["PISTON_COMPILE_MEMORY_LIMIT"]) <= 256 * 1024 * 1024
    assert 0 < int(env["PISTON_MAX_PROCESS_COUNT"]) <= 64
    assert 0 < int(env["PISTON_MAX_OPEN_FILES"]) <= 256
    assert 0 < int(env["PISTON_MAX_FILE_SIZE"]) <= 10 * 1024 * 1024
    assert 0 < int(env["PISTON_OUTPUT_MAX_SIZE"]) <= 64 * 1024
    ex = _env_file(RUNNER / "runner.env.example")
    assert (
        ex["RUNNER_SECRET"] == "" and int(ex["RUNNER_MAX_WALL_MS"]) <= 10_000 and int(ex["RUNNER_MAX_MEMORY_MB"]) <= 256
    )
    assert set(ex["RUNNER_LANGUAGES"].split(",")) >= {"c", "cpp", "java", "go", "javascript"}
    langs = {
        line.split()[0]
        for line in (RUNNER / "packages.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    }
    assert {"gcc", "java", "go", "node"} <= langs  # C and C++ come from gcc
    assert PX.config()["wall_ms"] == 10_000 and PX.config()["memory_mb"] == 256  # the proxy's defaults


def test_compose_keeps_piston_off_the_internet():
    yaml = pytest.importorskip("yaml")
    c = yaml.safe_load((RUNNER / "docker-compose.yml").read_text())
    sv = c["services"]
    assert c["networks"]["sandbox"]["internal"] is True
    assert "ports" not in sv["piston"] and sv["piston"]["networks"] == ["sandbox"]
    assert sv["piston"]["env_file"] == "piston.env"
    assert "ports" not in sv["proxy"] and sv["proxy"]["read_only"] is True and sv["proxy"]["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in sv["proxy"]["security_opt"]
    published = {name: s.get("ports") for name, s in sv.items() if s.get("ports")}
    assert published == {"caddy": ["443:443"]}  # the only open port
    assert "reverse_proxy proxy:8080" in (RUNNER / "caddy" / "Caddyfile").read_text()
    assert "runner.env" in (RUNNER / ".gitignore").read_text()
    df = (RUNNER / "proxy" / "Dockerfile").read_text()
    assert "USER 10001" in df and "pip install" not in df
