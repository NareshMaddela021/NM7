# ruff: noqa: E501
"""1 Dec: the non-IT source pack (app/jobs/sources). robots.txt handling and polite pacing (fake network), each
reader on saved, trimmed samples of the real public lists (tests/fixtures/nonit_sources), role families and cities
of what they read, and the Admin switch: off by default, one source at a time, refused by nm7.si when off."""

import io
import json
import pathlib
import urllib.error

import pytest

from app.core.config import get_settings
from app.jobs import collector as col
from app.jobs import sources as pack
from app.jobs.sources import adapters as A
from app.jobs.sources.polite import UA, Polite
from app.jobs.sources.report import IT, city_of, family_of, summarise

FIX = pathlib.Path(__file__).parent / "fixtures" / "nonit_sources"
KEY = "s" * 48


def sample(name: str):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


class Net:
    """A fake network: url -> (status, body) or an exception; records every request (url, method, headers)."""

    def __init__(self, pages: dict):
        self.pages = pages
        self.seen: list[tuple[str, str, dict]] = []

    def __call__(self, req, timeout):
        url = req.full_url
        self.seen.append((url, req.get_method(), dict(req.header_items())))
        got = self.pages.get(url)
        if got is None:
            raise urllib.error.HTTPError(url, 404, "not found", {}, io.BytesIO(b""))
        if isinstance(got, Exception):
            raise got
        status, body = got
        if status >= 400:
            raise urllib.error.HTTPError(url, status, "no", {}, io.BytesIO(b""))
        return status, body if isinstance(body, bytes) else json.dumps(body).encode()


def polite(pages: dict) -> tuple[Polite, Net, list[float]]:
    net = Net(pages)
    waits: list[float] = []
    clock = [0.0]

    def sleep(s):
        waits.append(s)
        clock[0] += s

    return Polite(opener=net, sleep=sleep, clock=lambda: clock[0]), net, waits


# --- robots.txt and pacing -------------------------------------------------------------------------------------------


def test_robots_rules_are_obeyed_and_recorded():
    rules = b"User-agent: *\nDisallow: /private/\n"
    http, net, _ = polite({"https://ex.example/robots.txt": (200, rules), "https://ex.example/jobs": (200, {"ok": 1})})
    assert http.get("https://ex.example/private/list") is None  # disallowed: never requested
    assert http.get("https://ex.example/jobs") == {"ok": 1}
    assert [u for u, *_ in net.seen] == ["https://ex.example/robots.txt", "https://ex.example/jobs"]  # robots read once
    check = http.robots_check("https://ex.example/jobs").as_dict()
    assert check["ok"] and check["status"] == 200 and check["note"] == "rules read" and check["checkedAt"].endswith("Z")
    assert all(h.get("User-agent") == UA for _, _, h in net.seen)


def test_robots_that_name_only_other_bots_block_us():
    """api.smartrecruiters.com today: only LinkedInBot may read /v1/companies/, everyone else is disallowed."""
    rules = b"User-agent: LinkedInBot\nAllow: /v1/companies/\nUser-agent: *\nDisallow: /\n"
    url = "https://api.smartrecruiters.com/v1/companies/BoschGroup/postings?country=in"
    http, net, _ = polite({"https://api.smartrecruiters.com/robots.txt": (200, rules)})
    assert http.get(url) is None and len(net.seen) == 1


@pytest.mark.parametrize(
    ("answer", "ok"),
    [((404, b""), True), ((410, b""), True), ((403, b""), False), ((401, b""), False), ((500, b""), False),
     ((422, b""), False), (TimeoutError("slow"), False), (OSError("down"), False)],
)  # fmt: skip
def test_robots_missing_forbidden_or_unreadable(answer, ok):
    http, net, _ = polite({"https://ex.example/robots.txt": answer, "https://ex.example/jobs": (200, [1])})
    assert (http.get("https://ex.example/jobs") == [1]) is ok
    assert len(net.seen) == (2 if ok else 1)  # no robots answer we can trust: the list is never asked for
    assert http.robots_check("https://ex.example/jobs").ok is ok


def test_job_boards_are_never_opened():
    http, net, _ = polite({})
    for url in ("https://www.naukri.com/jobs-in-india", "https://in.indeed.com/jobs", "https://www.linkedin.com/jobs"):
        assert http.get(url) is None
    assert net.seen == []  # not even robots.txt


def test_pause_between_requests_and_403_leaves_the_host_alone():
    http, net, waits = polite({
        "https://ex.example/robots.txt": (404, b""), "https://ex.example/a": (200, {}), "https://ex.example/b": (429, b""),
        "https://ex.example/c": (200, {}), "https://other.example/robots.txt": (404, b""), "https://other.example/x": (200, {})})  # fmt: skip
    assert http.get("https://ex.example/a") == {}
    assert http.get("https://ex.example/b") is None  # 429: slow down
    assert http.get("https://ex.example/c") is None  # left alone for the rest of the run
    assert http.get("https://other.example/x") == {}  # other hosts carry on
    assert waits and all(abs(w - 3.0) < 1e-6 for w in waits)  # 3 s between two requests to one host
    assert "https://ex.example/c" not in [u for u, *_ in net.seen]


def test_post_sends_json():
    http, net, _ = polite({"https://t.wd3.myworkdayjobs.com/robots.txt": (404, b""),
                           "https://t.wd3.myworkdayjobs.com/wday/cxs/t/s/jobs": (200, {"total": 0})})  # fmt: skip
    assert http.get("https://t.wd3.myworkdayjobs.com/wday/cxs/t/s/jobs", data={"limit": 20}) == {"total": 0}
    assert net.seen[-1][1] == "POST" and net.seen[-1][2]["Content-type"] == "application/json"
