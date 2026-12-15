# ruff: noqa: E501
"""Admin → Integrations (admin "jobs" permission: Owner and Operations).

  GET  /api/admin/integrations                          the numbers and the company list (one request)
  POST /api/admin/integrations/companies/{id}           {"action": "approve" | "off"}  (audited)
  POST /api/admin/integrations/companies/{id}/verify    one request to that company's public list  (audited)
  POST /api/admin/integrations/boards/run               read the approved companies that are due now (audited;
                                                        nothing while Admin → Settings → Integrations has it off)

Numbers: addresses turned on, mails received and labelled (step A), mails refused as spam / too many and own emails
that bounced, Chrome helper use (fills; helper 1.2 events once a later step logs them), new jobs per source per day,
and the public company boards (companies approved, jobs live from them).

Company career sites (PR CJ): every company on the verified list with its state (Approved, Off, or Blocked when the
site itself said no: robots.txt, 403 / 429, a sign-in or a CAPTCHA page), live job count, last read and last error.
The owner approved the whole list at once, so every company starts Approved (boards.seed); any can be turned off.
"""

from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter, Request

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.autoapply.replies import LABELS
from app.core import rate_limit
from app.core.db import AUTO_ALIASES, AUTO_REPLIES, DB, HELPER_STATS, JOBS, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import IST, ist_day, now
from app.integrations import address as A
from app.integrations import boards as B
from app.integrations import stats as S
from app.site import get_site

router = APIRouter(prefix="/api/admin/integrations", tags=["admin"])
Perm = AdminAuth("jobs")
DAYS = 14
VERIFY_RULES = [(60, timedelta(hours=1))]  # Verify presses, all admins together
RUN_RULES = [(6, timedelta(hours=1))]


async def mail_numbers(db) -> dict[str, Any]:
    since = now() - timedelta(days=7)
    on = await db[AUTO_ALIASES].count_documents({"integration.on": True})
    q = {"source": A.SOURCE, "received_at": {"$gte": since}}
    received = await db[AUTO_REPLIES].count_documents(q)
    by_label: dict[str, int] = {}
    pipe = [{"$match": q}, {"$group": {"_id": "$label", "n": {"$sum": 1}}}]
    async for r in await db[AUTO_REPLIES].aggregate(pipe):
        by_label[str(r["_id"] or "none")] = int(r["n"])
    labelled = sum(n for k, n in by_label.items() if k in LABELS)
    refused: dict[str, int] = {}
    for d in await S.days(db, "mail", 7):
        for k, n in (d.get("refused") or {}).items():
            refused[k] = refused.get(k, 0) + int(n or 0)
    aliases = [a["user_id"] async for a in db[AUTO_ALIASES].find({"integration.on": True}, {"user_id": 1})]
    bounced = await db[USERS].count_documents({"_id": {"$in": aliases}, "email_bounced": {"$nin": [None, False]}})
    return {
        "addressesOn": on,
        "received7d": received,
        "labelled7d": labelled,
        "byLabel": by_label,
        "refused7d": sum(refused.values()),
        "refusedBy": refused,
        "spam7d": sum(n for k, n in refused.items() if k.startswith(("spam", "virus", "dmarc", "auth", "too_many"))),
        "bounced": bounced,
    }


async def helper_numbers(db) -> dict[str, Any]:
    """Chrome helper use in the last 7 days (counts the helper already keeps). Helper 1.2 events: shown only when a
    daily document carries them (keys starting "v12_"); until then None ("not yet")."""
    days = [ist_day(now() - timedelta(days=i)) for i in range(7)]
    st = [d async for d in db[HELPER_STATS].find({"_id": {"$in": days}})]
    v12 = [
        sum(int(v or 0) for k, v in d.items() if k.startswith("v12_"))
        for d in st
        if any(k.startswith("v12_") for k in d)
    ]
    return {"fills7d": sum(int(d.get("fills") or 0) for d in st), "v12Events7d": sum(v12) if v12 else None}


async def jobs_per_day(db) -> list[dict[str, Any]]:
    """New jobs per source per IST day (the last DAYS days); public company boards by system."""
    since = now() - timedelta(days=DAYS)
    pipe = [
        {"$match": {"created_at": {"$gte": since}, "demo": {"$ne": True}}},
        {"$group": {"_id": {
            "day": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at", "timezone": "+05:30"}},
            "source": "$source", "board": "$public_board.system"}, "n": {"$sum": 1}}},
        {"$sort": {"_id.day": -1}},
    ]  # fmt: skip
    out: dict[str, dict[str, int]] = {}
    async for r in await db[JOBS].aggregate(pipe):
        k = r["_id"]
        src = f"board_{k['board']}" if k.get("board") else str(k.get("source") or "other")
        out.setdefault(k["day"], {})
        out[k["day"]][src] = out[k["day"]].get(src, 0) + int(r["n"])
    return [{"day": d, "sources": out[d], "total": sum(out[d].values())} for d in sorted(out, reverse=True)]


async def board_days(db) -> list[dict[str, Any]]:
    rows = await S.days(db, "boards", DAYS)
    keep = (
        "companies",
        "found",
        "india",
        "created",
        "updated",
        "review",
        "rejected",
        "skipped",
        "duplicate",
        "failed",
        "blocked",
    )
    return [{"day": r["day"], "system": r.get("system"), **{k: int(r.get(k) or 0) for k in keep}} for r in rows]


async def view(db) -> dict[str, Any]:
    site = await get_site(db)
    sw = site.get("integrations") or {}
    return {
        "switches": {"addressOn": bool(sw.get("address_on")), "boardsOn": B.switch_on(site)},
        "mail": await mail_numbers(db),
        "helper": await helper_numbers(db),
        "jobsPerDay": await jobs_per_day(db),
        "boards": {**await B.live_counts(db), "days": await board_days(db), "systems": B.SYSTEM_NAMES},
        "companies": await B.company_rows(db),
        "careerSites": await B.report_section(db),
        "today": ist_day(),
        "tz": str(IST),
    }


@router.get("")
async def get_view(auth: Perm, db: DB) -> dict[str, Any]:
    return await view(db)


class CompanyIn(CamelModel):
    action: Literal["approve", "off"]


def _company(cid: str) -> dict[str, Any]:
    c = B.catalog().get(cid)
    if not c:
        raise ApiError(404, "not_found", "This company is not on the list.")
    return c


async def _row(db, cid: str) -> dict[str, Any]:
    return next(r for r in await B.company_rows(db) if r["id"] == cid)


@router.post("/companies/{cid}")
async def set_company(cid: str, body: CompanyIn, request: Request, auth: Perm, db: DB) -> dict[str, Any]:
    c = _company(cid)
    status = {"approve": "approved", "off": "off"}[body.action]
    before = await db[B.BOARD_COMPANIES].find_one({"_id": cid}) or {}
    await db[B.BOARD_COMPANIES].update_one(
        {"_id": cid}, {"$set": {"status": status, "updated_at": now(), "updated_by": auth.user.id}}, upsert=True
    )
    await audit(db, auth.user.id, f"integrations.board_{body.action}", target=cid,
                data={"name": c["name"], "system": c["system"], "from": B.state_of(before, c), "to": status},
                ip=client_ip(request))  # fmt: skip
    return {"company": await _row(db, cid)}


@router.post("/companies/{cid}/verify")
async def verify_company(cid: str, request: Request, auth: Perm, db: DB) -> dict[str, Any]:
    c = _company(cid)
    await rate_limit.check(db, "boards-verify", VERIFY_RULES, "Too many checks. Wait a little and try again.")
    await rate_limit.record(db, "boards-verify")
    got = await B.verify(db, c)
    await audit(db, auth.user.id, "integrations.board_verify", target=cid,
                data={"name": c["name"], "ok": got["ok"], "status": got["status"], "error": got["error"], "jobs": got["jobs"]},
                ip=client_ip(request))  # fmt: skip
    return {"company": await _row(db, cid)}


@router.post("/boards/run")
async def run_now(request: Request, auth: Perm, db: DB) -> dict[str, Any]:
    if not B.switch_on(await get_site(db)):
        raise ApiError(409, "switch_off", "Turn on public company job boards in Admin → Settings → Integrations first.")
    await rate_limit.check(db, "boards-run", RUN_RULES, "Too many runs. Wait a little and try again.")
    await rate_limit.record(db, "boards-run")
    got = await B.run(db)
    await audit(db, auth.user.id, "integrations.boards_run", target=None, data=got, ip=client_ip(request))
    return {"result": got, **await view(db)}
