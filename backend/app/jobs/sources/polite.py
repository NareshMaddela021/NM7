"""Polite fetching for the non-IT source pack: robots.txt first, a clear User-Agent, a pause between two requests to
one host, and a host that answers 403 / 429 is left alone for the rest of the run. Standard library only, so the same
file runs in the morning collector (GitHub Actions) and in tests (where `opener` is a fake).

Stricter than docs/job-collector/polite.py in one place: a robots.txt that can't be read at all (timeout, 5xx) means
"not today" for these sources, not "allowed".
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

UA = "Nm7JobCollector/1.0 (+https://nm7.si/contact)"
DELAY = 3.0  # seconds between two requests to one host, as the existing collector
NEVER = ("linkedin.", "naukri.", "indeed.", "glassdoor.", "monster.", "foundit.", "shine.com", "timesjobs.",
         "internshala.", "apna.co", "workindia.", "hirist.", "instahyre.", "cutshort.", "wellfound.",
         "iimjobs.")  # fmt: skip

# (status, body bytes) for a request; raising urllib.error.HTTPError / OSError like urlopen does
Opener = Callable[[urllib.request.Request, float], tuple[int, bytes]]


def _urlopen(req: urllib.request.Request, timeout: float) -> tuple[int, bytes]:
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310  (https links from the registry only)
        return r.status, r.read(5_000_000)


@dataclass
class RobotsCheck:
    """What robots.txt said for one host: recorded for every source in the report."""

    host: str
    url: str
    status: int | None  # robots.txt's own HTTP status (None: not reachable)
    ok: bool  # may fetch at all (False: robots.txt forbidden or unreadable)
    checked_at: str
    note: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"host": self.host, "url": self.url, "status": self.status, "ok": self.ok,
                "checkedAt": self.checked_at, "note": self.note}  # fmt: skip


@dataclass
class Polite:
    opener: Opener = _urlopen
    delay: float = DELAY
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    robots: dict[str, tuple[urllib.robotparser.RobotFileParser | None, RobotsCheck]] = field(default_factory=dict)
    blocked: set[str] = field(default_factory=set)
    last: dict[str, float] = field(default_factory=dict)
    requests: int = 0
    keep: bool = False  # keep each answer (url, json) for saving samples
    kept: list[tuple[str, Any]] = field(default_factory=list)

    @staticmethod
    def host(url: str) -> str:
        return urllib.parse.urlsplit(url).netloc.lower()

    def _wait(self, host: str) -> None:
        wait = self.delay - (self.clock() - self.last.get(host, -1e9))
        if wait > 0:
            self.sleep(wait)
        self.last[host] = self.clock()

    def robots_check(self, url: str) -> RobotsCheck:
        """Read (once per host) and remember robots.txt. 404 / 410: no rules, everything allowed. 401 / 403: the
        whole site is off limits. Unreachable or 5xx: not today."""
        host = self.host(url)
        if host in self.robots:
            return self.robots[host][1]
        r_url = f"{urllib.parse.urlsplit(url).scheme}://{host}/robots.txt"
        at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        rp: urllib.robotparser.RobotFileParser | None = urllib.robotparser.RobotFileParser(r_url)
        status: int | None = None
        note = ""
        self._wait(host)
        self.requests += 1
        try:
            status, body = self.opener(urllib.request.Request(r_url, headers={"User-Agent": UA}), 20)
            rp.parse(body.decode("utf-8", "replace").splitlines())
            note = "rules read"
        except urllib.error.HTTPError as e:
            status = e.code
            if e.code in (404, 410):
                rp.parse([])
                note = "no robots.txt (everything allowed)"
            elif e.code in (401, 403):
                rp, note = None, "robots.txt forbidden: site off limits"
            else:
                rp, note = None, f"robots.txt answered {e.code}: not today"
        except (OSError, ValueError) as e:
            rp, note = None, f"robots.txt unreachable ({type(e).__name__}): not today"
        check = RobotsCheck(host, r_url, status, rp is not None, at, note)
        self.robots[host] = (rp, check)
        return check

    def allowed(self, url: str) -> bool:
        host = self.host(url)
        if host in self.blocked or any(n in host for n in NEVER):
            return False
        check = self.robots_check(url)
        rp = self.robots[host][0]
        return bool(check.ok and rp is not None and rp.can_fetch(UA, url))

    def get(self, url: str, data: dict | None = None, timeout: float = 30) -> Any | None:
        """The JSON at url (POSTed `data` when given), or None when robots.txt says no, the host said 403 / 429
        today, or anything failed. Never raises for one request."""
        if not self.allowed(url):
            return None
        host = self.host(url)
        self._wait(host)
        self.requests += 1
        headers = {"User-Agent": UA, "Accept": "application/json"}
        body = None
        if data is not None:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
        try:
            _, raw = self.opener(req, timeout)
            out = json.loads(raw.decode("utf-8", "replace"))
            if self.keep:
                self.kept.append((url, out))
            return out
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                self.blocked.add(host)  # the site said no / slow down: leave it alone for today
            return None
        except (OSError, ValueError):
            return None
