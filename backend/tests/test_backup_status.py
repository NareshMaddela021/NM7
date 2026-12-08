"""Daily report → the nightly backup line: the last backup run (date, status, size) read from the GitHub API, with
"No backup yet" when no run has ever succeeded with an artifact. The GitHub API is mocked; no database needed."""

import httpx
import pytest

from app.admin import daily_report as dr
from app.core.config import get_settings

REPO = "NareshMaddela021/NM7"


def run(rid, conclusion, at="2026-12-08T20:40:00Z"):
    return {"id": rid, "conclusion": conclusion, "status": "completed", "updated_at": at,
            "html_url": f"https://github.com/{REPO}/actions/runs/{rid}"}  # fmt: skip


def transport(backup_runs, artifacts=None, calls=None, fail_backup=False):
    """GitHub stand-in: the e2e / smoke-live runs, the backup runs and each run's artifacts."""
    artifacts = artifacts or {}

    def handle(req: httpx.Request) -> httpx.Response:
        path = req.url.path
        if calls is not None:
            calls.append(path)
        assert req.headers["authorization"] == "Bearer test-token-not-real"
        if path.endswith("/workflows/backup.yml/runs"):
            if fail_backup:
                return httpx.Response(502)
            return httpx.Response(200, json={"workflow_runs": backup_runs})
        if "/workflows/" in path:
            return httpx.Response(200, json={"workflow_runs": [run(1, "success")]})
        if path.endswith("/artifacts"):
            rid = int(path.split("/")[-2])
            return httpx.Response(200, json={"artifacts": artifacts.get(rid, [])})
        return httpx.Response(404)

    return httpx.MockTransport(handle)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setattr(get_settings(), "github_status_token", "test-token-not-real")
    monkeypatch.setattr(get_settings(), "github_status_repo", REPO)


async def status(monkeypatch, t):
    monkeypatch.setattr(dr, "HTTP_CLIENT", httpx.AsyncClient(transport=t))
    return await dr.github_status()


async def test_success_with_an_artifact_gives_date_status_and_size(monkeypatch, token):
    calls = []
    t = transport(
        [run(9, "success")], {9: [{"name": "nm7-2026-12-09", "size_in_bytes": 5_242_880, "expired": False}]}, calls
    )
    g = await status(monkeypatch, t)
    assert g["connected"] is True
    assert [r["name"] for r in g["runs"]] == ["nightly", "smoke-live"]  # the other lines are unchanged
    b = g["backup"]
    assert b["error"] is False
    assert b["last"] == {"at": "2026-12-08T20:40:00Z", "conclusion": "success", "url": f"https://github.com/{REPO}/actions/runs/9",
                         "bytes": 5_242_880, "backedUp": True}  # fmt: skip
    assert b["lastGood"] == b["last"]
    assert f"/repos/{REPO}/actions/runs/9/artifacts" in calls


async def test_failed_run_is_not_a_backup_but_an_older_good_one_is_shown(monkeypatch, token):
    t = transport(
        [run(12, "failure", "2026-12-08T20:40:00Z"), run(11, "success", "2026-12-07T20:40:00Z")],
        {11: [{"size_in_bytes": 300_000, "expired": False}]},
    )
    b = (await status(monkeypatch, t))["backup"]
    assert b["last"]["conclusion"] == "failure"
    assert b["last"]["backedUp"] is False and b["last"]["bytes"] is None
    assert b["lastGood"]["at"] == "2026-12-07T20:40:00Z" and b["lastGood"]["bytes"] == 300_000


async def test_failed_and_skipped_runs_only_give_no_backup_yet(monkeypatch, token):
    # the old workflow's green runs that skipped the dump (no artifact), plus a failed run and an expired artifact
    t = transport(
        [run(5, "failure"), run(4, "success"), run(3, "success"), run(2, "cancelled")],
        {3: [{"size_in_bytes": 200_000, "expired": True}]},
    )
    b = (await status(monkeypatch, t))["backup"]
    assert b["last"]["conclusion"] == "failure"
    assert b["lastGood"] is None  # "No backup yet"
    assert b["error"] is False


async def test_no_runs_gives_no_backup_yet(monkeypatch, token):
    b = (await status(monkeypatch, transport([])))["backup"]
    assert b == {"last": None, "lastGood": None, "error": False}


async def test_artifact_lookups_are_capped(monkeypatch, token):
    calls = []
    t = transport([run(i, "success") for i in range(10, 0, -1)], {}, calls)
    b = (await status(monkeypatch, t))["backup"]
    assert b["lastGood"] is None
    assert sum(c.endswith("/artifacts") for c in calls) == dr.BACKUP_LOOKUPS


async def test_github_error_is_reported_and_never_breaks_the_report(monkeypatch, token):
    g = await status(monkeypatch, transport([], fail_backup=True))
    assert g["connected"] is True and len(g["runs"]) == 2
    assert g["backup"] == {"last": None, "lastGood": None, "error": True}


async def test_token_not_set_is_not_connected_and_calls_nothing(monkeypatch):
    monkeypatch.setattr(get_settings(), "github_status_token", "")
    calls = []
    g = await status(monkeypatch, transport([run(1, "success")], calls=calls))
    assert g == {"connected": False, "runs": []}
    assert calls == []
