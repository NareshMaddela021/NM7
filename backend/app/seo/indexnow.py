"""IndexNow: tell Bing (and the other IndexNow engines: Yandex, Seznam, Naver) the moment nm7.si pages change, instead
of waiting for their next crawl. Bing's index is what ChatGPT search and Microsoft Copilot read, so new jobs and blog
posts reach AI answers sooner (owner, 27 Dec 2026).

Every automation pass (at most every RUN_EVERY) sends the job pages added or changed since the last send, open or
closed (a closed job's page changes too: it says "this job is closed" and leaves the index), and the blog posts
published or updated since then (read from nm7.si/blog/data.json, which the build writes). One POST of up to
MAX_URLS URLs to api.indexnow.org, which passes it on to every IndexNow engine.

The key is public on purpose: IndexNow checks that https://nm7.si/<KEY>.txt holds it (frontend/public), which proves
the site is ours. Production only; tests put a mock transport in HTTP_CLIENT."""

import logging
from datetime import datetime, timedelta
from typing import Any

import httpx
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.db import JOBS, SETTINGS
from app.core.time import now

KEY = "79defba2114ec076872a8b9c5f0e2bf9"  # also in frontend/public/79defba2114ec076872a8b9c5f0e2bf9.txt
ENDPOINT = "https://api.indexnow.org/indexnow"
STATE = "indexnow"  # settings doc: {since, last_sent_at, last_count, last_status}
RUN_EVERY = timedelta(minutes=30)
FIRST_LOOKBACK = timedelta(days=2)  # the very first send: the last two days, not all 15,000 jobs at once
MAX_URLS = 10_000  # IndexNow's limit for one POST
TIMEOUT = 30
HTTP_CLIENT: httpx.AsyncClient | None = None  # tests put a mock transport here
log = logging.getLogger("nm7.indexnow")


def _aware(t: Any) -> datetime | None:
    if isinstance(t, str):
        try:
            t = datetime.fromisoformat(t.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(t, datetime):
        return None
    return t if t.tzinfo else t.replace(tzinfo=now().tzinfo)


async def job_urls(db: AsyncDatabase, since: datetime) -> list[str]:
    """Job pages added or changed since `since` (demo jobs never)."""
    site = get_settings().site_url.rstrip("/")
    q = {"demo": {"$ne": True}, "slug": {"$type": "string"},
         "$or": [{"updated_at": {"$gt": since}}, {"created_at": {"$gt": since}}]}  # fmt: skip
    rows = db[JOBS].find(q, {"slug": 1}).sort("updated_at", -1).limit(MAX_URLS)
    return [f"{site}/jobs/{j['slug']}" async for j in rows]


async def blog_urls(client: httpx.AsyncClient, since: datetime) -> list[str]:
    """Blog posts published or updated since `since`, from the list the build wrote (none if it can't be read)."""
    site = get_settings().site_url.rstrip("/")
    try:
        r = await client.get(f"{site}/blog/data.json", timeout=TIMEOUT)
        posts = (r.json() or {}).get("posts") or [] if r.status_code == 200 else []
    except (httpx.HTTPError, ValueError):
        return []
    out = []
    for p in posts:
        changed = max((t for t in (_aware(p.get("updatedAt")), _aware(p.get("publishedAt"))) if t), default=None)
        if p.get("slug") and changed and changed > since:
            out.append(f"{site}/blog/{p['slug']}")
    return out


async def send(client: httpx.AsyncClient, urls: list[str]) -> int:
    """One IndexNow POST; its HTTP status (200 or 202 = taken)."""
    site = get_settings().site_url.rstrip("/")
    body = {
        "host": site.split("://", 1)[-1],
        "key": KEY,
        "keyLocation": f"{site}/{KEY}.txt",
        "urlList": urls[:MAX_URLS],
    }
    r = await client.post(ENDPOINT, json=body, timeout=TIMEOUT)
    return r.status_code


async def run(db: AsyncDatabase) -> int:
    """Called from every automation pass; sends at most every RUN_EVERY. Returns how many URLs went out."""
    if not get_settings().is_prod and HTTP_CLIENT is None:
        return 0
    state = await db[SETTINGS].find_one({"_id": STATE}) or {}
    t = now()
    last = _aware(state.get("last_run_at"))
    if last and t - last < RUN_EVERY:
        return 0
    since = _aware(state.get("since")) or t - FIRST_LOOKBACK
    client = HTTP_CLIENT or httpx.AsyncClient(headers={"User-Agent": "Nm7-IndexNow/1.0"})
    try:
        urls = list(dict.fromkeys(await job_urls(db, since) + await blog_urls(client, since)))
        status = await send(client, urls) if urls else None
    except httpx.HTTPError as e:
        log.warning("IndexNow send failed: %s", e)
        status = -1
    finally:
        if HTTP_CLIENT is None:
            await client.aclose()
    ok = status in (None, 200, 202)
    upd: dict[str, Any] = {"last_run_at": t, "last_status": status}
    if ok:
        upd["since"] = t  # a failed send is tried again next time with the same pages
        upd["last_count"] = len(urls)
        if urls:
            upd["last_sent_at"] = t
    elif status != -1:
        log.warning("IndexNow answered %s for %d URLs", status, len(urls))
    await db[SETTINGS].update_one({"_id": STATE}, {"$set": upd}, upsert=True)
    return len(urls) if status in (200, 202) else 0
