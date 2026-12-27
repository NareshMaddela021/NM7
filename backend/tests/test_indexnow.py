"""IndexNow: new and changed job pages and blog posts go to api.indexnow.org every 30 minutes, with the public key
file's address; a failed send is retried with the same pages; demo jobs never go."""

import json
from datetime import timedelta
from pathlib import Path

import httpx
import pytest

from app.core.db import JOBS, SETTINGS
from app.core.time import now
from app.seo import indexnow as inx

BASE = "https://nm7.si"


def transport(calls: list, status: int = 200, posts: list | None = None):
    def handle(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/blog/data.json":
            return httpx.Response(200, json={"posts": posts or []})
        calls.append(json.loads(req.content))
        return httpx.Response(status)

    return httpx.MockTransport(handle)


@pytest.fixture
def calls(monkeypatch):
    got: list = []
    monkeypatch.setattr(inx, "HTTP_CLIENT", httpx.AsyncClient(transport=transport(got)))
    return got


async def add_job(db, slug: str, age: timedelta, demo: bool = False) -> None:
    t = now() - age
    doc = {"slug": slug, "dedupe_key": f"test:{slug}", "status": "active", "demo": demo}
    doc |= {"created_at": t, "updated_at": t}
    await db[JOBS].insert_one(doc)


def test_the_key_file_is_public():
    f = Path(__file__).parents[2] / "frontend" / "public" / f"{inx.KEY}.txt"
    assert f.read_text().strip() == inx.KEY


async def test_sends_recent_jobs_with_the_key(db, calls):
    await add_job(db, "data-analyst-bengaluru", timedelta(hours=3))
    await add_job(db, "old-job", timedelta(days=5))  # before the first look-back
    await add_job(db, "demo-job", timedelta(hours=1), demo=True)
    assert await inx.run(db) == 1
    body = calls[0]
    assert body["host"] == "nm7.si" and body["key"] == inx.KEY
    assert body["keyLocation"] == f"{BASE}/{inx.KEY}.txt"
    assert body["urlList"] == [f"{BASE}/jobs/data-analyst-bengaluru"]


async def test_only_every_30_minutes_and_only_what_changed(db, calls):
    await add_job(db, "a", timedelta(hours=1))
    await inx.run(db)
    await add_job(db, "b", timedelta(seconds=0))
    assert await inx.run(db) == 0  # too soon
    await db[SETTINGS].update_one({"_id": inx.STATE}, {"$set": {"last_run_at": now() - timedelta(minutes=31)}})
    await db[JOBS].update_one({"slug": "b"}, {"$set": {"updated_at": now()}})
    assert await inx.run(db) == 1
    assert calls[-1]["urlList"] == [f"{BASE}/jobs/b"]


async def test_blog_posts_published_or_updated_since(db, monkeypatch):
    got: list = []
    t = now()
    hour_ago, two_ago = (t - timedelta(hours=1)).isoformat(), (t - timedelta(hours=2)).isoformat()
    posts = [{"slug": "new-post", "publishedAt": two_ago},
             {"slug": "edited", "publishedAt": "2026-11-01T00:00:00Z", "updatedAt": hour_ago},
             {"slug": "old", "publishedAt": "2026-11-01T00:00:00Z"}]  # fmt: skip
    monkeypatch.setattr(inx, "HTTP_CLIENT", httpx.AsyncClient(transport=transport(got, posts=posts)))
    assert await inx.run(db) == 2
    assert got[0]["urlList"] == [f"{BASE}/blog/new-post", f"{BASE}/blog/edited"]


async def test_a_refused_send_is_retried_with_the_same_pages(db, monkeypatch):
    got: list = []
    monkeypatch.setattr(inx, "HTTP_CLIENT", httpx.AsyncClient(transport=transport(got, status=403)))
    await add_job(db, "a", timedelta(hours=1))
    assert await inx.run(db) == 0
    state = await db[SETTINGS].find_one({"_id": inx.STATE})
    assert state["last_status"] == 403 and "since" not in state
    await db[SETTINGS].update_one({"_id": inx.STATE}, {"$set": {"last_run_at": now() - timedelta(hours=1)}})
    monkeypatch.setattr(inx, "HTTP_CLIENT", httpx.AsyncClient(transport=transport(got)))
    assert await inx.run(db) == 1
    assert got[-1]["urlList"] == [f"{BASE}/jobs/a"]


async def test_nothing_new_sends_nothing(db, calls):
    assert await inx.run(db) == 0
    assert calls == []
