# ruff: noqa: E501
"""Company logos (app/jobs/company_logos.py): only from the company's checked website (robots.txt respected, hiring
systems never), shrunk to a small WebP kept in MongoDB and served from our own address; Admin upload / fetch /
remove (a removed logo stays off); fetch_missing takes the companies with most jobs first and doesn't retry for 30
days."""

import base64
import io

import httpx
import pytest
from PIL import Image

from app.core.db import JOB_COMPANIES, JOB_COMPANY_LOGOS
from app.jobs import company_logos as cl


def png(w=192, h=192, fmt="PNG"):
    b = io.BytesIO()
    Image.new("RGB", (w, h), (10, 120, 200)).save(b, fmt)
    return b.getvalue()


def site(req: httpx.Request) -> httpx.Response:
    host, path = req.url.host, req.url.path
    if host == "acme.com":
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private/\n")
        if path == "/":
            return httpx.Response(
                200,
                text='<link rel="apple-touch-icon" href="/private/t.png"><link rel="icon" sizes="192x192" href="/i192.png"><meta property="og:image" content="/banner.jpg">',
            )
        if path == "/i192.png":
            return httpx.Response(200, content=png(), headers={"content-type": "image/png"})
    if host == "banner.com":
        if path == "/":
            return httpx.Response(200, text='<meta property="og:image" content="/og.jpg">')
        if path == "/og.jpg":
            return httpx.Response(200, content=png(1200, 630, "JPEG"))
    if host == "closed.com" and path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
    return httpx.Response(404)


@pytest.fixture(autouse=True)
def web(monkeypatch):
    monkeypatch.setattr(cl, "TRANSPORT", httpx.MockTransport(site))


async def company(db, key, website="", frm="apply", jobs=1, **extra):
    await db[JOB_COMPANIES].insert_one({"_id": key, "name": key.title(), "merged_into": None, "jobs": jobs,
                                        "website": website, "website_from": frm, **extra})  # fmt: skip


async def test_fetch_from_own_site_and_serve(db, client):
    await company(db, "acme", "https://acme.com", jobs=9)
    r = await cl.fetch_one(db, "acme")
    assert r["ok"] and r["source"] == "https://acme.com/i192.png"  # the robots.txt-blocked icon was skipped
    lg = await db[JOB_COMPANY_LOGOS].find_one({"_id": "acme"})
    assert lg["mime"] == "image/webp" and len(lg["data"]) < 12_000 and (lg["w"], lg["h"]) == (96, 96)
    c = await db[JOB_COMPANIES].find_one({"_id": "acme"})
    assert c["logo"]["from"] == "site" and c["logo_try"]["error"] == ""
    got = await client.get("/api/job-companies/acme/logo.webp")
    assert got.status_code == 200 and got.headers["content-type"] == "image/webp" and got.content[:4] == b"RIFF"
    assert "immutable" in got.headers["cache-control"]
    assert (await client.get("/api/job-companies/nobody/logo.webp")).status_code == 404


async def test_what_is_never_fetched_or_used(db):
    await company(db, "banner", "https://banner.com")  # only a wide og:image banner: not a logo
    await company(db, "closed", "https://closed.com")  # robots.txt says no
    await company(db, "unchecked", "", frm="", website_suggested="https://dhl.com")  # no checked website
    assert (await cl.fetch_one(db, "banner")) == {"ok": False, "error": "og:image: not a logo shape"}
    assert (await cl.fetch_one(db, "closed"))["error"] == "the site's robots.txt says no"
    assert (await cl.fetch_one(db, "unchecked"))["error"] == "no checked website"
    assert await db[JOB_COMPANY_LOGOS].count_documents({}) == 0
    assert (await db[JOB_COMPANIES].find_one({"_id": "closed"}))["logo_try"]["error"] == "the site's robots.txt says no"
    with pytest.raises(cl.NoLogo):
        await cl.find_logo("https://acme.peoplestrong.com")  # a hiring system is never a company's site


async def test_fetch_missing_order_and_retry(db):
    await company(db, "acme", "https://acme.com", jobs=50)
    await company(db, "closed", "https://closed.com", jobs=80)
    await company(db, "small", "https://acme.com", jobs=1)
    assert await cl.fetch_missing(db, limit=2) == {"fetched": 1, "failed": 1}  # closed (80) and acme (50) first
    assert await cl.fetch_missing(db) == {"fetched": 1, "failed": 0}  # only "small" is left; closed waits 30 days


async def test_admin_upload_fetch_remove(db, client, admin_client):
    await company(db, "acme", "https://acme.com")
    image = "data:image/png;base64," + base64.b64encode(png(400, 200)).decode()
    assert (await client.post("/api/admin/job-companies/acme/logo", json={"image": image})).status_code in (401, 403)
    a = await admin_client("owner")
    up = await a.post("/api/admin/job-companies/acme/logo", json={"image": image})
    assert up.status_code == 200 and up.json()["logo"].startswith("/co-logo/acme.webp?v=")
    lg = await db[JOB_COMPANY_LOGOS].find_one({"_id": "acme"})
    assert (lg["w"], lg["h"]) == (96, 48) and lg["from"] == "admin"  # the shape is kept
    assert (
        await a.post("/api/admin/job-companies/acme/logo", json={"image": "data:image/svg+xml;base64,PHN2Zz4="})
    ).status_code == 400
    bad = await a.post(
        "/api/admin/job-companies/acme/logo",
        json={"image": "data:image/png;base64," + base64.b64encode(b"not an image at all").decode()},
    )
    assert bad.status_code == 400
    lst = (await a.get("/api/admin/job-companies")).json()["items"][0]
    assert lst["logo"].startswith("/co-logo/acme.webp?v=") and lst["logoFrom"] == "admin"
    # removed: gone from the page and never fetched back on its own
    assert (await a.delete("/api/admin/job-companies/acme/logo")).status_code == 200
    assert (await client.get("/api/job-companies/acme/logo.webp")).status_code == 404
    assert (await cl.fetch_missing(db)) == {"fetched": 0, "failed": 0}
    assert (await a.get("/api/admin/job-companies")).json()["items"][0]["logoOff"] is True
    # Admin can fetch it again by hand
    f = await a.post("/api/admin/job-companies/acme/logo/fetch")
    assert f.status_code == 200 and f.json()["source"] == "https://acme.com/i192.png"
    assert (await client.get("/api/job-companies/acme/logo.webp")).status_code == 200
    batch = await a.post("/api/admin/job-companies/logos/fetch")
    assert batch.status_code == 200 and batch.json() == {"fetched": 0, "failed": 0}


async def test_slow_logo_work_does_not_block_the_site(monkeypatch):
    """The image work runs in a thread: while a slow logo is converted, other requests (here a ticker) keep running."""
    import asyncio
    import time

    monkeypatch.setattr(cl, "TRANSPORT", httpx.MockTransport(site))
    real = cl.small_webp

    def slow(raw, square_only=False):
        time.sleep(0.5)  # a big image at WebP's slowest setting
        return real(raw, square_only)

    monkeypatch.setattr(cl, "small_webp", slow)
    t0 = time.monotonic()
    done_at = {}

    async def ticker():
        for _ in range(4):
            await asyncio.sleep(0.05)
        done_at["ticker"] = time.monotonic() - t0

    await asyncio.gather(cl.find_logo("https://acme.com"), ticker())
    assert time.monotonic() - t0 >= 0.5  # the slow work did run
    assert done_at["ticker"] < 0.4  # and the ticker was not kept waiting behind it (on the main loop: >= 0.5 s)
