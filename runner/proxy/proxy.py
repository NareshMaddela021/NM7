"""The runner's front door: a small authenticating proxy in front of Piston (standard library only).

It is the only thing reachable from the internet (through Caddy on 443). Piston itself sits on a Docker network with no
way out and no published port. For every request the proxy:

  1. refuses anything not signed by nm7-api (signing.py: HMAC with RUNNER_SECRET, timestamp, one-time nonce, 60 s),
     and, when RUNNER_ALLOWED_IPS is set, anything from another address
  2. refuses bodies over MAX_BODY, unknown paths and languages not on the list
  3. builds the Piston request ITSELF, with the limits from this file's environment (the caller may ask for less time
     or memory, never more): 10 s, 256 MB, output and file size caps, no network inside the sandbox
  4. runs at most RUNNER_MAX_CONCURRENT programs at once and answers 429 "busy" above that (nm7-api queues and retries)
  5. sends back only the fields nm7-api needs

  POST /run     {"language": "c|cpp|java|go|javascript|python", "source": "...", "stdin": "...",
                 "wallMs"?: int, "memoryMb"?: int}  ->  {"language", "version", "compile"?: {...}, "run": {...}}
  GET  /health  (signed too)  ->  {"ok": true, "runtimes": [{"language", "version"}], "limits": {...}}

Piston (https://github.com/engineer-man/piston) runs each program in a fresh isolate sandbox: its own user, process
and mount namespaces, a cgroup for memory and processes, no network namespace access, and only its own box directory
writable. The limits below are also set on Piston itself (piston.env), so they hold even if this proxy were bypassed.
"""

import json
import logging
import os
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:  # run as a script inside the image, or imported by the tests
    from signing import Nonces, verify
except ImportError:  # pragma: no cover
    from .signing import Nonces, verify

log = logging.getLogger("nm7.runner.proxy")

# language key (what nm7-api sends) -> (Piston language name, file name)
LANGUAGES = {
    "c": ("c", "main.c"),
    "cpp": ("c++", "main.cpp"),
    "java": ("java", "Main.java"),
    "go": ("go", "main.go"),
    "javascript": ("javascript", "main.js"),
    "python": ("python", "main.py"),  # for the T14 coding tasks
}
MAX_BODY = 160 * 1024  # bytes: 64 KB of code + 64 KB of input + JSON


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def config() -> dict:
    """Read once at start-up (tests call it again after changing the environment)."""
    allowed = [x.strip() for x in os.environ.get("RUNNER_LANGUAGES", ",".join(LANGUAGES)).split(",") if x.strip()]
    return {
        "secret": os.environ.get("RUNNER_SECRET", ""),
        "piston": os.environ.get("PISTON_URL", "http://piston:2000").rstrip("/"),
        "languages": [x for x in allowed if x in LANGUAGES],
        "allowed_ips": [x.strip() for x in os.environ.get("RUNNER_ALLOWED_IPS", "").split(",") if x.strip()],
        "max_concurrent": max(1, _int("RUNNER_MAX_CONCURRENT", 4)),
        "wall_ms": _int("RUNNER_MAX_WALL_MS", 10_000),  # run time per program
        "compile_ms": _int("RUNNER_MAX_COMPILE_MS", 10_000),
        "memory_mb": _int("RUNNER_MAX_MEMORY_MB", 256),
        "compile_memory_mb": _int("RUNNER_MAX_COMPILE_MEMORY_MB", 256),
    }


def piston_request(payload: dict, cfg: dict) -> dict:
    """The Piston /api/v2/execute body. Raises ValueError with a short reason for a bad request."""
    lang = payload.get("language")
    if lang not in cfg["languages"]:
        raise ValueError("language")
    source, stdin = payload.get("source"), payload.get("stdin", "")
    if not isinstance(source, str) or not source.strip() or not isinstance(stdin, str):
        raise ValueError("source")
    name, file = LANGUAGES[lang]

    def ask(key: str, cap: int) -> int:
        v = payload.get(key)
        return max(1, min(cap, int(v))) if isinstance(v, int) and not isinstance(v, bool) else cap

    mb = 1024 * 1024
    return {
        "language": name,
        "version": "*",
        "files": [{"name": file, "content": source}],
        "stdin": stdin,
        "args": [],
        "compile_timeout": cfg["compile_ms"],
        "run_timeout": ask("wallMs", cfg["wall_ms"]),
        "compile_memory_limit": cfg["compile_memory_mb"] * mb,
        "run_memory_limit": ask("memoryMb", cfg["memory_mb"]) * mb,
    }


STAGE_FIELDS = ("stdout", "stderr", "code", "signal", "status", "message", "wall_time", "cpu_time", "memory")


def trim(answer: dict) -> dict:
    out = {"language": answer.get("language"), "version": answer.get("version")}
    for stage in ("compile", "run"):
        s = answer.get(stage)
        if isinstance(s, dict):
            out[stage] = {k: s.get(k) for k in STAGE_FIELDS if k in s}
    return out


class Runner:
    """The proxy's state: config, seen nonces and the slots for programs running now."""

    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or config()
        self.nonces = Nonces()
        self.slots = threading.BoundedSemaphore(self.cfg["max_concurrent"])

    def piston(self, method: str, path: str, body: dict | None = None, timeout: float = 30) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.cfg["piston"] + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})  # fmt: skip
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (internal URL from our own config)
            return json.loads(r.read() or b"{}")

    def handle(self, method: str, path: str, headers: dict, body: bytes, ip: str) -> tuple[int, dict]:
        cfg = self.cfg
        if cfg["allowed_ips"] and ip not in cfg["allowed_ips"]:
            return 403, {"error": "forbidden"}
        if path not in ("/run", "/health") or (path == "/run") != (method == "POST"):
            return 404, {"error": "not_found"}
        if len(body) > MAX_BODY:
            return 413, {"error": "too_large"}
        why = verify(cfg["secret"], method, path, headers, body, self.nonces)
        if why:
            log.warning("refused a request: %s", why)
            return 401, {"error": why}
        if path == "/health":
            try:
                rts = self.piston("GET", "/api/v2/runtimes", timeout=10)
            except (urllib.error.URLError, OSError, ValueError):
                return 502, {"error": "piston_down"}
            return 200, {
                "ok": True,
                "runtimes": [{"language": r.get("language"), "version": r.get("version")} for r in rts],
                "languages": cfg["languages"],
                "limits": {k: cfg[k] for k in ("wall_ms", "compile_ms", "memory_mb", "max_concurrent")},
            }
        try:
            req = piston_request(json.loads(body or b"{}"), cfg)
        except (ValueError, TypeError) as e:
            return 400, {"error": f"bad_{e}" if str(e) else "bad_request"}
        if not self.slots.acquire(blocking=False):
            return 429, {"error": "busy"}
        try:
            return 200, trim(
                self.piston("POST", "/api/v2/execute", req, timeout=(cfg["wall_ms"] + cfg["compile_ms"]) / 1000 + 10)
            )
        except urllib.error.HTTPError as e:
            return (400, {"error": "piston_refused"}) if e.code < 500 else (502, {"error": "piston_error"})
        except (urllib.error.URLError, OSError, ValueError):
            return 502, {"error": "piston_down"}
        finally:
            self.slots.release()


def make_handler(runner: Runner):
    class Handler(BaseHTTPRequestHandler):
        server_version = "nm7-runner"
        sys_version = ""

        def _go(self, method: str) -> None:
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = 0
            body = self.rfile.read(n) if 0 < n <= MAX_BODY else b"" if n == 0 else b"x" * (MAX_BODY + 1)
            # behind Caddy the client's address is in X-Forwarded-For (Caddy sets it; it does not trust a client's)
            ip = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
            code, out = runner.handle(method, self.path.split("?")[0], dict(self.headers), body, ip)
            data = json.dumps(out).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            self._go("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._go("POST")

        def log_message(self, fmt: str, *args) -> None:  # one line per request, never the body
            log.info("%s %s", self.address_string(), fmt % args)

    return Handler


def main() -> None:  # pragma: no cover
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    runner = Runner()
    if not runner.cfg["secret"] or len(runner.cfg["secret"]) < 32:
        raise SystemExit("RUNNER_SECRET must be set (32+ characters)")
    port = _int("PORT", 8080)
    log.info("nm7 runner proxy on :%s, languages %s", port, ",".join(runner.cfg["languages"]))
    ThreadingHTTPServer(("0.0.0.0", port), make_handler(runner)).serve_forever()  # noqa: S104 (inside Docker)


if __name__ == "__main__":  # pragma: no cover
    main()
