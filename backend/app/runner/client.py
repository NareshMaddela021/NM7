# ruff: noqa: E501  (dense docstring)
"""Talks to Nm7's runner (runner/proxy/proxy.py in front of Piston) and turns its answer into one plain result.

  POST {RUNNER_URL}/run     {"language", "source", "stdin", "wallMs"?, "memoryMb"?}  signed (signing.py)
  GET  {RUNNER_URL}/health  signed

The runner answers Piston's shape: {"language", "version", "compile"?: {stdout, stderr, code, signal, status, message,
wall_time, memory}, "run": {...}}. Piston's status codes: TO timed out, SG killed by a signal, RE runtime error, OL / EL
stdout / stderr too long, XX the sandbox failed on its side. A memory kill shows as SIGKILL (or status SG) with memory
near the limit.

Errors: the runner unreachable, 5xx, "busy" (429) or a refused signature raise RunnerDown (nothing is stored on the
runner; the person just presses Run again). Keys come from app/core/config.py and are never returned or logged.
"""

import json
import logging
from dataclasses import dataclass

import httpx

from app.core.config import get_settings
from app.runner.signing import sign

log = logging.getLogger("nm7.runner")
TIMEOUT = httpx.Timeout(35.0, connect=5.0)  # 10 s compile + 10 s run + the trip
HTTP_CLIENT: httpx.AsyncClient | None = None  # tests put a client with a mock transport here
OUTPUT_KB = 64
WALL_MS = 10_000
MEMORY_MB = 256

# The languages of the playground (step A's picker), in this order. Python, JS in the browser, SQL etc. are step A's.
LANGUAGES: dict[str, str] = {"c": "C", "cpp": "C++", "java": "Java", "go": "Go", "javascript": "Node.js"}
STATUSES = ("ok", "compile_error", "runtime_error", "time_limit", "memory_limit", "output_limit")


class RunnerDown(Exception):
    """The runner can't be reached, is busy or refused us. `kind` is a short reason for the run record."""

    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


@dataclass
class Result:
    status: str  # one of STATUSES
    stdout: str = ""
    stderr: str = ""
    compile_output: str = ""
    exit_code: int | None = None
    time_ms: int | None = None  # the program's own run time, as the sandbox measured it
    memory_kb: int | None = None
    truncated: bool = False
    version: str = ""


def configured() -> bool:
    s = get_settings()
    return bool(s.runner_url and len(s.runner_secret) >= 32)


def _cap(text: str | None, kb: int = OUTPUT_KB) -> tuple[str, bool]:
    b = (text or "").encode("utf-8", "replace")
    if len(b) <= kb * 1024:
        return text or "", False
    return b[: kb * 1024].decode("utf-8", "ignore"), True


def _num(x) -> float | None:
    try:
        return float(x) if x is not None else None
    except (TypeError, ValueError):
        return None


def result_of(answer: dict, wall_ms: int = WALL_MS, memory_mb: int = MEMORY_MB) -> Result:
    """One Result from the runner's answer. Raises RunnerDown("sandbox") when the sandbox itself failed (XX)."""
    comp = answer.get("compile") if isinstance(answer.get("compile"), dict) else None
    run = answer.get("run") if isinstance(answer.get("run"), dict) else {}
    version = str(answer.get("version") or "")
    if (comp and comp.get("status") == "XX") or run.get("status") == "XX":
        raise RunnerDown("sandbox")
    if comp and (comp.get("code") not in (0, None) or comp.get("signal") or comp.get("status")):
        out, cut = _cap((comp.get("stderr") or "") + (comp.get("stdout") or ""), 16)
        status = "time_limit" if comp.get("status") == "TO" else "compile_error"
        return Result(status, compile_output=out, truncated=cut, version=version, exit_code=comp.get("code"))
    stdout, cut1 = _cap(run.get("stdout"))
    stderr, cut2 = _cap(run.get("stderr"), 16)
    wall = _num(run.get("wall_time"))
    mem = _num(run.get("memory"))  # bytes
    time_ms = int(wall) if wall is not None else None
    memory_kb = int(mem / 1024) if mem is not None else None
    st, sig, code = run.get("status"), run.get("signal"), run.get("code")
    near_mem = mem is not None and mem >= memory_mb * 1024 * 1024 * 0.9
    near_time = wall is not None and wall >= wall_ms * 0.95
    if st == "TO" or (sig == "SIGKILL" and near_time and not near_mem):
        status = "time_limit"
    elif st in ("OL", "EL"):
        status = "output_limit"
    elif (st == "SG" or sig == "SIGKILL") and (near_mem or "memory" in str(run.get("message") or "").lower()):
        status = "memory_limit"
    elif st in ("SG", "RE") or sig or code not in (0, None):
        status = "runtime_error"
    else:
        status = "ok"
    if not stderr and run.get("message") and status != "ok":
        stderr = str(run.get("message"))[:500]
    return Result(
        status, stdout, stderr, "", code, time_ms, memory_kb, cut1 or cut2 or status == "output_limit", version
    )


async def _call(method: str, path: str, payload: dict | None = None) -> dict:
    s = get_settings()
    if not configured():
        raise RunnerDown("not_set_up")
    body = json.dumps(payload, separators=(",", ":")).encode() if payload is not None else b""
    headers = {"Content-Type": "application/json", **sign(s.runner_secret, method, path, body)}
    client = HTTP_CLIENT or httpx.AsyncClient(timeout=TIMEOUT, trust_env=False)
    try:
        r = await client.request(method, s.runner_url.rstrip("/") + path, content=body or None, headers=headers)
    except httpx.TimeoutException:
        raise RunnerDown("timeout") from None
    except httpx.HTTPError as e:
        raise RunnerDown(f"unreachable:{type(e).__name__}") from None
    finally:
        if HTTP_CLIENT is None:
            await client.aclose()
    if r.status_code in (401, 403):
        log.warning("runner: our signature was refused (%s)", r.status_code)
        raise RunnerDown("auth")
    if r.status_code == 429:
        raise RunnerDown("busy")
    if r.status_code >= 400:
        raise RunnerDown(f"status_{r.status_code}")
    try:
        out = r.json()
    except ValueError:
        raise RunnerDown("bad_answer") from None
    if not isinstance(out, dict):
        raise RunnerDown("bad_answer")
    return out


async def execute(
    language: str, source: str, stdin: str = "", wall_ms: int = WALL_MS, memory_mb: int = MEMORY_MB
) -> Result:
    """Runs one program in a fresh sandbox on the runner (the runner caps the limits at 10 s and 256 MB anyway)."""
    payload = {
        "language": language,
        "source": source,
        "stdin": stdin or "",
        "wallMs": int(wall_ms),
        "memoryMb": int(memory_mb),
    }
    return result_of(await _call("POST", "/run", payload), wall_ms, memory_mb)


async def health() -> dict:
    """{"ok", "detail", "runtimes"} without raising."""
    try:
        h = await _call("GET", "/health")
    except RunnerDown as e:
        return {"ok": False, "detail": e.kind, "runtimes": []}
    rts = [f"{r.get('language')} {r.get('version')}" for r in h.get("runtimes") or [] if isinstance(r, dict)]
    return {
        "ok": bool(h.get("ok")),
        "detail": f"{len(rts)} languages installed",
        "runtimes": rts,
        "limits": h.get("limits") or {},
    }
