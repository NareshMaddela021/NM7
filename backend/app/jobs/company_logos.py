"""Company logos for the careers-page companies (job_companies): from the company's own website only, kept small.

Where a logo comes from: only the company's checked website (job_companies.website, from its own apply links or set
by Admin; app/jobs/companies.py). Never LinkedIn, Glassdoor, Naukri or any other site, never a logo service. On that
site we read one page (the home page) and take, in order: the apple-touch-icon, a large icon link, an image whose
name or class says "logo", the og:image only when it is about square. robots.txt is respected, one request at a time
per site, only public addresses, small size caps.

What is kept: one small WebP (fits 96 x 96 px, about 2 to 8 KB) per company in job_company_logos, served from our own
address (/api/job-companies/{key}/logo.webp?v=N, cached a year; the site reaches it as /co-logo/{key}.webp). Naresh,
2 Dec: logos stay in MongoDB (385 companies, about 2 MB).

Admin can replace a logo (upload PNG, JPEG or WebP), fetch it again, or remove it. A removed logo stays off: the
fetch never brings it back (a company asked, or it was wrong) until Admin uploads or fetches one again.

  fetch_missing(db, limit)     companies with a checked website and no logo, not tried in the last 30 days
  fetch_one(db, key)           one company now (Admin)

Admin ("jobs"):
  POST   /api/admin/job-companies/{key}/logo          {image: data URL}    replace (upload)
  POST   /api/admin/job-companies/{key}/logo/fetch                        fetch from its website now
  DELETE /api/admin/job-companies/{key}/logo                              remove; stays off
  POST   /api/admin/job-companies/logos/fetch                             fetch missing logos (20 at a time)
Public:
  GET    /api/job-companies/{key}/logo.webp
"""

import asyncio
import base64
import io
import re
import time
from datetime import timedelta
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx
from bson import Binary
from fastapi import Request, Response
from pydantic import Field

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.autoapply.forms.polite import public_host, robots_parser
from app.core.db import DB, JOB_COMPANIES, JOB_COMPANY_LOGOS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.jobs.companies import SHARED_HOSTS, admin, forget_logos, public

UA = "Nm7LogoFetch/1.0 (+https://nm7.si/contact)"
TIMEOUT = httpx.Timeout(10.0, connect=6.0)
PAGE_MAX = 800_000  # bytes of the home page we read
IMAGE_MAX = 1_000_000  # bytes of a logo image we download
UPLOAD_MAX = 400_000
BOX = 96  # px: the logo fits a 96 x 96 square (cards show it at 40 to 56 px, sharp on phones)
MIN_SIDE = 24  # px: anything smaller is a favicon too small to look right
KEEP_MAX = 12_000  # bytes of WebP we keep at most
RETRY = timedelta(days=30)
BATCH = 20
DELAY = 1.0  # seconds between requests to one site
TRANSPORT: httpx.AsyncBaseTransport | None = None  # tests: an httpx.MockTransport
DATA_URL = re.compile(r"^data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)$")


class NoLogo(Exception):
    """No usable logo; str() is the short reason shown in Admin."""


class _Find(HTMLParser):
    """The logo candidates on a page, best first."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.touch: list[tuple[int, str]] = []
        self.icons: list[tuple[int, str]] = []
        self.logos: list[str] = []
        self.og: str = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "link" and a.get("href"):
            rel = a.get("rel", "").lower()
            size = max([int(x) for x in re.findall(r"(\d+)x\d+", a.get("sizes", ""))] or [0])
            if "apple-touch-icon" in rel:
                self.touch.append((size or 180, a["href"]))
            elif "icon" in rel.split() and not a["href"].lower().endswith(".svg"):
                self.icons.append((size, a["href"]))
        elif tag == "meta" and a.get("property", a.get("name", "")).lower() == "og:image" and a.get("content"):
            self.og = self.og or a["content"]
        elif tag == "img" and (src := a.get("src") or a.get("data-src")):
            words = " ".join((a.get("class", ""), a.get("id", ""), a.get("alt", ""), src)).lower()
            if "logo" in words and not src.lower().endswith(".svg") and not src.startswith("data:"):
                self.logos.append(src)

    def candidates(self, base: str) -> list[tuple[str, str]]:
        out = [("apple-touch-icon", h) for _, h in sorted(self.touch, reverse=True)]
        out += [("icon", h) for s, h in sorted(self.icons, reverse=True) if s >= 64]
        out += [("logo image", h) for h in self.logos[:3]]
        out += [("og:image", self.og)] if self.og else []
        return [(kind, urljoin(base, h)) for kind, h in out]


def small_webp(raw: bytes, square_only: bool = False) -> tuple[bytes, int, int]:
    """Any PNG / JPEG / WebP / GIF / ICO → a WebP that fits BOX x BOX (aspect kept), at most KEEP_MAX bytes.
    Slow (decode + WebP encode): callers run it in a thread (asyncio.to_thread) so the site keeps answering."""
    from PIL import Image, UnidentifiedImageError

    try:
        im = Image.open(io.BytesIO(raw))
        im.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as e:
        raise NoLogo("not an image we can read") from e
    if getattr(im, "n_frames", 1) > 1:
        im.seek(0)
    w, h = im.size
    if min(w, h) < MIN_SIDE:
        raise NoLogo("too small")
    if square_only and not 0.6 <= w / h <= 1.67:
        raise NoLogo("not a logo shape")
    im = im.convert("RGBA")
    im.thumbnail((BOX, BOX), Image.Resampling.LANCZOS)
    for q in (82, 70, 55):
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=q, method=6)
        if buf.tell() <= KEEP_MAX:
            return buf.getvalue(), im.width, im.height
    raise NoLogo("too large after shrinking")


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False, headers={"User-Agent": UA}, transport=TRANSPORT)


async def _get(http: httpx.AsyncClient, url: str, cap: int) -> tuple[str, bytes, str]:
    """GET with redirects followed by hand (each hop a public address, never a shared host); (final url, body, type)."""
    for _ in range(4):
        host = (urlsplit(url).hostname or "").lower()
        if urlsplit(url).scheme not in ("http", "https") or not host:
            raise NoLogo("not a web address")
        if any(s in host + "/" for s in SHARED_HOSTS):
            raise NoLogo("not the company's own site")
        if TRANSPORT is None and not await public_host(host):
            raise NoLogo("not a public address")
        async with http.stream("GET", url) as r:
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                url = urljoin(url, r.headers["location"])
                continue
            if r.status_code != 200:
                raise NoLogo(f"the site answered {r.status_code}")
            body = b""
            async for chunk in r.aiter_bytes():
                body += chunk
                if len(body) > cap:
                    raise NoLogo("too large")
            return str(r.url), body, r.headers.get("content-type", "")
    raise NoLogo("too many redirects")


async def _allowed(http: httpx.AsyncClient, site: str, url: str) -> bool:
    try:
        r = await http.get(urljoin(site, "/robots.txt"))
    except httpx.HTTPError:
        return True  # no robots.txt to read: allowed, like any crawler
    if r.status_code in (401, 403):
        return False
    if r.status_code != 200:
        return True
    return robots_parser(r.text[:100_000]).can_fetch(UA, url)


async def find_logo(site: str) -> dict[str, Any]:
    """The logo of the company whose own website is `site` (https://example.com): {data, w, h, source}."""
    async with _client() as http:
        if not await _allowed(http, site, site + "/"):
            raise NoLogo("the site's robots.txt says no")
        final, page, _ = await _get(http, site + "/", PAGE_MAX)
        f = _Find()
        f.feed(page.decode("utf-8", "replace"))
        tried = []
        for kind, url in f.candidates(final)[:6]:
            await asyncio.sleep(DELAY if TRANSPORT is None else 0)
            try:
                if not await _allowed(http, site, url):
                    continue
                _, raw, _ = await _get(http, url, IMAGE_MAX)
                data, w, h = await asyncio.to_thread(small_webp, raw, kind in ("og:image", "logo image"))
                return {"data": data, "w": w, "h": h, "source": url, "kind": kind}
            except NoLogo as e:
                tried.append(f"{kind}: {e}")
            except httpx.HTTPError:
                tried.append(f"{kind}: no answer")
        raise NoLogo("; ".join(tried[:3]) or "no logo found on the home page")


async def _save(db, key: str, data: bytes, w: int, h: int, source: str, by: str) -> int:
    t = now()
    v = int(time.time())
    await db[JOB_COMPANY_LOGOS].update_one(
        {"_id": key},
        {"$set": {"data": Binary(data), "mime": "image/webp", "w": w, "h": h, "source": source, "from": by, "at": t}},
        upsert=True,
    )
    await db[JOB_COMPANIES].update_one(
        {"_id": key}, {"$set": {"logo": {"v": v, "from": by, "w": w, "h": h}, "logo_try": {"at": t, "error": ""}}}
    )
    forget_logos()
    return v


async def fetch_one(db, key: str) -> dict[str, Any]:
    """Fetch now; {"ok": True, "v": n} or {"ok": False, "error": reason}."""
    c = await db[JOB_COMPANIES].find_one({"_id": key})
    if not c or not c.get("website") or c.get("website_from") not in ("apply", "admin"):
        return {"ok": False, "error": "no checked website"}
    try:
        got = await find_logo(c["website"].rstrip("/"))
    except (NoLogo, httpx.HTTPError) as e:
        err = str(e) if isinstance(e, NoLogo) else "the site didn't answer"
        await db[JOB_COMPANIES].update_one({"_id": key}, {"$set": {"logo_try": {"at": now(), "error": err[:200]}}})
        return {"ok": False, "error": err}
    v = await _save(db, key, got["data"], got["w"], got["h"], got["source"], "site")
    await db[JOB_COMPANIES].update_one({"_id": key}, {"$unset": {"logo_off": ""}})
    return {"ok": True, "v": v, "source": got["source"]}


async def fetch_missing(db, limit: int = BATCH) -> dict[str, int]:
    """Companies with a checked website and no logo, not removed by Admin or tried in 30 days; most jobs first."""
    since = now() - RETRY
    q = {"merged_into": None, "website_from": {"$in": ["apply", "admin"]}, "logo": None, "logo_off": {"$ne": True},
         "$or": [{"logo_try": None}, {"logo_try.at": {"$lt": since}}]}  # fmt: skip
    got = failed = 0
    async for c in db[JOB_COMPANIES].find(q, {"_id": 1}).sort("jobs", -1).limit(limit):
        if (await fetch_one(db, c["_id"]))["ok"]:
            got += 1
        else:
            failed += 1
    return {"fetched": got, "failed": failed}


# --- Admin ---------------------------------------------------------------------------------------------------------


class LogoIn(CamelModel):
    image: str = Field(min_length=20, max_length=UPLOAD_MAX * 4 // 3 + 40)


@admin.post("/logos/fetch")
async def fetch_missing_now(request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, int]:
    r = await fetch_missing(db)
    await audit(db, auth.user.id, "job_company.logos_fetched", target=None, data=r, ip=client_ip(request))
    return r


@admin.post("/{key}/logo")
async def upload(key: str, body: LogoIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    if not await db[JOB_COMPANIES].find_one({"_id": key[:80]}, {"_id": 1}):
        raise ApiError(404, "not_found", "No such company.")
    m = DATA_URL.match(body.image.strip())
    if not m:
        raise ApiError(400, "bad_image", "Upload a PNG, JPEG or WebP image.")
    raw = base64.b64decode(m.group(2))
    if len(raw) > UPLOAD_MAX:
        raise ApiError(413, "too_large", "That image is too large (400 KB at most).")
    try:
        data, w, h = await asyncio.to_thread(small_webp, raw)
    except NoLogo as e:
        raise ApiError(400, "bad_image", f"That image can't be used: {e}.") from e
    v = await _save(db, key[:80], data, w, h, "uploaded in Admin", "admin")
    await db[JOB_COMPANIES].update_one({"_id": key[:80]}, {"$unset": {"logo_off": ""}})
    await audit(
        db, auth.user.id, "job_company.logo_uploaded", target=key[:80], data={"bytes": len(data)}, ip=client_ip(request)
    )
    return {"logo": f"/co-logo/{key[:80]}.webp?v={v}"}


@admin.post("/{key}/logo/fetch")
async def refetch(key: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    r = await fetch_one(db, key[:80])
    await audit(
        db, auth.user.id, "job_company.logo_fetched", target=key[:80], data={"ok": r["ok"]}, ip=client_ip(request)
    )
    if not r["ok"]:
        raise ApiError(422, "no_logo", f"No logo found: {r['error']}.")
    return {"logo": f"/co-logo/{key[:80]}.webp?v={r['v']}", "source": r["source"]}


@admin.delete("/{key}/logo")
async def remove(key: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, str]:
    r = await db[JOB_COMPANIES].update_one({"_id": key[:80]}, {"$set": {"logo": None, "logo_off": True}})
    if not r.matched_count:
        raise ApiError(404, "not_found", "No such company.")
    await db[JOB_COMPANY_LOGOS].delete_one({"_id": key[:80]})
    forget_logos()
    await audit(db, auth.user.id, "job_company.logo_removed", target=key[:80], data={}, ip=client_ip(request))
    return {"status": "removed"}


# --- Public --------------------------------------------------------------------------------------------------------


@public.get("/{key}/logo.webp")
async def logo(key: str, db: DB) -> Response:
    c = await db[JOB_COMPANIES].find_one({"_id": key[:80]}, {"merged_into": 1, "logo_off": 1})
    lg = None if not c or c.get("logo_off") else await db[JOB_COMPANY_LOGOS].find_one({"_id": key[:80]})
    if not lg:
        return Response(status_code=404, headers={"Cache-Control": "public, max-age=3600"})
    # the address carries ?v=<when it changed>, so a new logo is a new address and this one can be kept a year
    return Response(
        bytes(lg["data"]), media_type="image/webp",
        headers={"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"},
    )  # fmt: skip
