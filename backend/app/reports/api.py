"""G3: the monthly Fresher Hiring Report: frozen snapshots, Admin preview and Publish, the public pages' data.

A snapshot per month in `public_reports` (_id "fresher-hiring:YYYY-MM"), made from the jobs collection by
app/reports/hiring.py. Its life:
  draft      made by the automation pass on the 1st of each month (from 07:00 IST, for the month that just ended), or
             by Admin ("Make the draft again" refreshes it while it is a draft). Nobody outside Admin can see it.
  published  Admin pressed Publish (only with at least MIN_PUBLISH fresher jobs). From then on the snapshot is frozen:
             nothing changes its numbers again (no update ever matches a published snapshot; making it again is
             refused). Only then is it on nm7.si/reports, in the sitemap and in the CSV download.
  withdrawn  Admin took a published report down (a mistake found later). Its numbers stay frozen; Publish puts it back.
Nothing is ever published without Admin. Retention: drafts are deleted DRAFT_DAYS after they were made; every snapshot
(published too) is deleted RETAIN_MONTHS months after its month. Snapshots hold counts only, never personal data.

Public (anyone):
  GET /api/public/reports                                   the published reports, newest first (the /reports index)
  GET /api/public/reports/fresher-hiring/{month}            one published report, with the previous / next ones
  GET /api/public/reports/fresher-hiring/{month}.csv        its tables as CSV (nm7.si/reports/fresher-hiring/<m>.csv)
  GET /api/public/reports/sitemap.xml                       /reports and each published report (sitemap-reports.xml)
Admin ("jobs"; every change is in the audit log):
  GET  /api/admin/public-reports                            every snapshot (draft, published, withdrawn)
  GET  /api/admin/public-reports/fresher-hiring/{month}     the preview of any snapshot (with its CSV text)
  POST /api/admin/public-reports/fresher-hiring/{month}/generate   make (or make again) the month's draft
  POST /api/admin/public-reports/fresher-hiring/{month}/publish    publish it (frozen from now on)
  POST /api/admin/public-reports/fresher-hiring/{month}/withdraw   take a published report off the site
"""

from __future__ import annotations

import logging
from datetime import datetime, time, timedelta
from typing import Any
from xml.sax.saxutils import escape

from fastapi import APIRouter, Request, Response
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core.config import get_settings
from app.core.db import DB, JOBS, PUBLIC_REPORTS, SETTINGS
from app.core.errors import ApiError
from app.core.time import IST, now
from app.reports import hiring

log = logging.getLogger("nm7.reports")
public = APIRouter(prefix="/api/public/reports", tags=["reports"])
admin = APIRouter(prefix="/api/admin/public-reports", tags=["reports"])

KIND = hiring.KIND
RUN_AT = time(7, 0)  # the monthly draft, IST, on the 1st (or the first pass after it)
MARK = "fresher_report"  # settings: the last month the automation made (or tried to make) a draft for
DRAFT_DAYS = 120
RETAIN_MONTHS = 36
CSV_CACHE = "public, max-age=3600"


def _id(month: str) -> str:
    return f"{KIND}:{month}"


def _month(month: str) -> str:
    if not hiring.month_ok(month):
        raise ApiError(404, "not_found", "There is no report for that month.")
    return month


async def _jobs_of(db: AsyncDatabase, month: str) -> list[dict[str, Any]]:
    start, end = hiring.month_bounds(month)
    q = {"status": {"$in": ["active", "paused", "closed", "review"]}, "posted_at": {"$gte": start, "$lt": end}}
    return [j async for j in db[JOBS].find(q, hiring.FIELDS)]


async def _compare_for(db: AsyncDatabase, month: str) -> tuple[dict[str, Any] | None, str]:
    """The previous month's counts: from its snapshot (frozen numbers) when there is one, else worked out now."""
    prev = hiring.shift(month, -1)
    snap = await db[PUBLIC_REPORTS].find_one({"_id": _id(prev)}, {"data.compare": 1})
    if snap and (snap.get("data") or {}).get("compare"):
        return snap["data"]["compare"], "snapshot"
    jobs = await _jobs_of(db, prev)
    if not jobs:
        return None, ""
    c = hiring.count(jobs)
    return {k: c[k] for k in ("fresher", "kept", "city", "family", "title", "band")}, "worked out"


async def make(db: AsyncDatabase, month: str, by: str | None = None, t: datetime | None = None) -> dict[str, Any]:
    """Make (or make again) the month's draft. A published or withdrawn snapshot is never touched: 409."""
    t = t or now()
    _, end = hiring.month_bounds(month)
    if end > t:
        raise ApiError(409, "month_not_over", "A month's report can be made once the month is over.")
    old = await db[PUBLIC_REPORTS].find_one({"_id": _id(month)}, {"status": 1})
    if old and old.get("status") != "draft":
        raise ApiError(409, "frozen", "This report is published, so its numbers are frozen and can’t be made again.")
    prev, source = await _compare_for(db, month)
    data = hiring.build(month, await _jobs_of(db, month), prev, source)
    doc = {"_id": _id(month), "kind": KIND, "month": month, "status": "draft", "data": data, "generated_at": t,
           "generated_by": by, "published_at": None, "published_by": None}  # fmt: skip
    try:
        # only a draft (or nothing) is replaced: with a published snapshot the filter misses and the insert collides
        await db[PUBLIC_REPORTS].replace_one({"_id": _id(month), "status": "draft"}, doc, upsert=True)
    except DuplicateKeyError as e:
        raise ApiError(
            409, "frozen", "This report is published, so its numbers are frozen and can’t be made again."
        ) from e
    return doc


async def prune(db: AsyncDatabase, t: datetime | None = None) -> int:
    """Retention: drafts after DRAFT_DAYS; every snapshot RETAIN_MONTHS months after its month."""
    t = t or now()
    oldest = hiring.shift(t.astimezone(IST).strftime("%Y-%m"), -RETAIN_MONTHS)
    r1 = await db[PUBLIC_REPORTS].delete_many(
        {"status": "draft", "generated_at": {"$lt": t - timedelta(days=DRAFT_DAYS)}}
    )
    r2 = await db[PUBLIC_REPORTS].delete_many({"kind": KIND, "month": {"$lt": oldest}})
    return r1.deleted_count + r2.deleted_count


async def monthly_if_due(db: AsyncDatabase, t: datetime | None = None) -> int:
    """Automation: on the 1st from 07:00 IST (or the first pass after), the draft for the month that just ended.
    Tried once a month (marker in settings); never replaces a snapshot that exists. 1 when a draft was made."""
    from app.core.heavy import heavy_or_skip

    t = t or now()
    local = t.astimezone(IST)
    if local.day == 1 and local.time() < RUN_AT:
        return 0
    month = hiring.shift(local.strftime("%Y-%m"), -1)
    mark = await db[SETTINGS].find_one({"_id": MARK}) or {}
    if mark.get("month") == month:
        return 0
    if await db[PUBLIC_REPORTS].find_one({"_id": _id(month)}, {"_id": 1}):
        await db[SETTINGS].update_one({"_id": MARK}, {"$set": {"month": month, "at": t}}, upsert=True)
        return 0
    async with heavy_or_skip(db) as ok:  # another heavy job running: the next pass tries again
        if not ok:
            return 0
        await db[SETTINGS].update_one({"_id": MARK}, {"$set": {"month": month, "at": t}}, upsert=True)
        try:
            await make(db, month, None, t)
            await prune(db, t)
            return 1
        except Exception:  # noqa: BLE001  (Admin can make it by hand; next month tries again)
            log.exception("fresher report draft failed")
            return 0


# --- what the pages read ----------------------------------------------------------------------------------------------


def _iso(v: Any) -> str | None:
    return v.isoformat() if isinstance(v, datetime) else None


def _site() -> str:
    return get_settings().site_url.rstrip("/")


def view(doc: dict[str, Any], prev: str | None = None, nxt: str | None = None) -> dict[str, Any]:
    d = dict(doc["data"])
    d.pop("compare", None)  # the counts a later month compares against: not for the page
    month = doc["month"]
    site = _site()
    return {
        **d,
        "status": doc["status"],
        "generatedAt": _iso(doc.get("generated_at")),
        "publishedAt": _iso(doc.get("published_at")),
        "path": f"/reports/{KIND}/{month}",
        "url": f"{site}/reports/{KIND}/{month}",
        "csvUrl": f"{site}/reports/{KIND}/{month}.csv",
        "prev": prev,
        "next": nxt,
    }


async def _published(db: AsyncDatabase) -> list[dict[str, Any]]:
    return [d async for d in db[PUBLIC_REPORTS].find({"kind": KIND, "status": "published"}).sort("month", -1)]


@public.get("")
async def index(db: DB, response: Response) -> dict[str, Any]:
    response.headers["Cache-Control"] = "public, max-age=600"
    items = []
    for d in await _published(db):
        v = view(d)
        items.append({"month": d["month"], "label": v["label"], "title": v["title"], "path": v["path"],
                      "publishedAt": v["publishedAt"], "fresherJobs": v["totals"]["fresher"],
                      "summary": (v.get("summary") or [""])[0]})  # fmt: skip
    return {"items": items, "author": hiring.AUTHOR}


async def _one_published(db: AsyncDatabase, month: str) -> tuple[dict[str, Any], str | None, str | None]:
    doc = await db[PUBLIC_REPORTS].find_one({"_id": _id(_month(month)), "status": "published"})
    if not doc:
        raise ApiError(404, "not_found", "There is no published report for that month.")
    q = {"kind": KIND, "status": "published"}
    before = await db[PUBLIC_REPORTS].find_one({**q, "month": {"$lt": month}}, {"month": 1}, sort=[("month", -1)])
    after = await db[PUBLIC_REPORTS].find_one({**q, "month": {"$gt": month}}, {"month": 1}, sort=[("month", 1)])
    return doc, (before or {}).get("month"), (after or {}).get("month")


@public.get("/sitemap.xml")
async def sitemap(db: DB) -> Response:
    """nm7.si/sitemap-reports.xml: /reports and each published month (empty until the first one is published)."""
    site = _site()
    docs = await _published(db)
    urls = []
    if docs:
        first = _iso(docs[0].get("published_at")) or ""
        urls.append(f"<url><loc>{site}/reports</loc><lastmod>{first[:10]}</lastmod></url>")
    for d in docs:
        loc = escape(f"{site}/reports/{KIND}/{d['month']}")
        urls.append(f"<url><loc>{loc}</loc><lastmod>{(_iso(d.get('published_at')) or '')[:10]}</lastmod></url>")
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    return Response(xml + "".join(urls) + "</urlset>\n", media_type="application/xml",
                    headers={"Cache-Control": "public, max-age=3600"})  # fmt: skip


@public.get(f"/{KIND}/{{month}}.csv")
async def csv_download(month: str, db: DB) -> Response:
    doc, _, _ = await _one_published(db, month)
    headers = {"Content-Disposition": f'attachment; filename="nm7-fresher-hiring-{doc["month"]}.csv"',
               "Cache-Control": CSV_CACHE}  # fmt: skip
    return Response(hiring.csv_text(doc["data"]), media_type="text/csv; charset=utf-8", headers=headers)


@public.get(f"/{KIND}/{{month}}")
async def one(month: str, db: DB, response: Response) -> dict[str, Any]:
    if month.endswith(".csv"):  # the CSV route above answers these; never read as a month
        raise ApiError(404, "not_found", "There is no report for that month.")
    doc, before, after = await _one_published(db, month)
    response.headers["Cache-Control"] = "public, max-age=600"
    return view(doc, before, after)


# --- Admin ------------------------------------------------------------------------------------------------------------


@admin.get("")
async def admin_list(db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    items = []
    async for d in db[PUBLIC_REPORTS].find({"kind": KIND}).sort("month", -1):
        t = d["data"]["totals"]
        items.append({"month": d["month"], "label": d["data"]["label"], "status": d["status"],
                      "fresherJobs": t["fresher"], "generatedAt": _iso(d.get("generated_at")),
                      "publishedAt": _iso(d.get("published_at")),
                      "canPublish": d["status"] != "published" and t["fresher"] >= hiring.MIN_PUBLISH})  # fmt: skip
    local = now().astimezone(IST)
    return {"items": items, "lastMonth": hiring.shift(local.strftime("%Y-%m"), -1), "minPublish": hiring.MIN_PUBLISH,
            "draftDays": DRAFT_DAYS, "retainMonths": RETAIN_MONTHS}  # fmt: skip


async def _any(db: AsyncDatabase, month: str) -> dict[str, Any]:
    doc = await db[PUBLIC_REPORTS].find_one({"_id": _id(_month(month))})
    if not doc:
        raise ApiError(404, "not_found", "No draft for that month yet. Make it first.")
    return doc


@admin.get(f"/{KIND}/{{month}}")
async def admin_preview(month: str, db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    doc = await _any(db, month)
    return {**view(doc), "csv": hiring.csv_text(doc["data"]), "minPublish": hiring.MIN_PUBLISH}


@admin.post(f"/{KIND}/{{month}}/generate")
async def admin_generate(month: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    from app.core.heavy import heavy_or_busy

    _month(month)
    async with heavy_or_busy(db):
        doc = await make(db, month, auth.user.id)
    await audit(db, auth.user.id, "public_report_generate", target=_id(month),
                data={"fresher": doc["data"]["totals"]["fresher"]}, ip=client_ip(request))  # fmt: skip
    return {**view(doc), "csv": hiring.csv_text(doc["data"]), "minPublish": hiring.MIN_PUBLISH}


@admin.post(f"/{KIND}/{{month}}/publish")
async def admin_publish(month: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    doc = await _any(db, month)
    if doc["status"] == "published":
        raise ApiError(409, "already_published", "This report is already published.")
    if doc["data"]["totals"]["fresher"] < hiring.MIN_PUBLISH:
        raise ApiError(409, "too_few", f"A report needs at least {hiring.MIN_PUBLISH} fresher jobs to be published.")
    t = now()
    r = await db[PUBLIC_REPORTS].update_one(
        {"_id": doc["_id"], "status": doc["status"]},
        {"$set": {"status": "published", "published_at": doc.get("published_at") or t, "published_by": auth.user.id}},
    )
    if not r.modified_count:
        raise ApiError(409, "changed", "This report changed just now. Open it again.")
    await audit(db, auth.user.id, "public_report_publish", target=doc["_id"], ip=client_ip(request))
    return view(await _any(db, month))


@admin.post(f"/{KIND}/{{month}}/withdraw")
async def admin_withdraw(month: str, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    doc = await _any(db, month)
    r = await db[PUBLIC_REPORTS].update_one({"_id": doc["_id"], "status": "published"},
                                            {"$set": {"status": "withdrawn"}})  # fmt: skip
    if not r.modified_count:
        raise ApiError(409, "not_published", "Only a published report can be taken down.")
    await audit(db, auth.user.id, "public_report_withdraw", target=doc["_id"], ip=client_ip(request))
    return view(await _any(db, month))
