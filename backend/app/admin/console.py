"""Admin console API, part 2: dashboard, customers + support tickets, experts + applications, order assignment,
invoices, quality audits, reports (CSV), settings (prices), automation and team. Every change is audit-logged."""

import csv
import io
import re
from datetime import datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import EmailStr, Field, field_validator, model_validator
from pymongo import DESCENDING

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.admin_service import create_admin, provisioning_uri
from app.auth.models import User
from app.auth.service import find_user
from app.auth.sessions import client_ip
from app.automation import run_rules
from app.core import ai_quota
from app.core.db import (
    DB,
    EXPERT_PROFILES,
    ORDER_WORK,
    ORDERS,
    PAYMENTS,
    QUALITY_AUDITS,
    REFUNDS,
    SESSIONS,
    TICKETS,
    USERS,
)
from app.core.email import Email, MailerDep, send_safely
from app.core.errors import ApiError
from app.core.exports import CSV_BOM, csv_safe
from app.core.phone import national
from app.core.schemas import CamelModel
from app.core.time import IST, now
from app.experts.service import active_order_counts, load_profile, load_profiles, profile_out, set_status
from app.jobsearch import access as job_access
from app.linkedin.pack import grant as pack_grant
from app.linkedin.pack import pack_status
from app.linkedin.pack import revoke as pack_revoke
from app.me import emails as me_emails
from app.me import student_pass
from app.me.router import ticket_out
from app.me.service import ms
from app.orders.models import Order
from app.orders.service import get_order, order_views
from app.site import RULES, get_site, save_site
from app.work.service import assign, load_work, view

# One account for individuals (app/auth/roles.py): a person can be a job seeker or student and an expert. The account
# type follows the role they use right now, so Admin also matches the stored roles: an expert application never
# disappears while its owner job-hunts, and a job seeker stays a customer while working as an expert.
EXPERT: dict[str, Any] = {"$or": [{"role": "expert"}, {"roles": "expert"}]}
CUSTOMER: dict[str, Any] = {"$or": [{"role": "customer"}, {"roles": {"$in": ["jobseeker", "student"]}}]}

router = APIRouter(prefix="/api/admin", tags=["admin"])
OPEN_ORDER = ("offer", "in_progress", "waiting", "revision")


def _ip(request: Request) -> str | None:
    return client_ip(request)


def _like(q: str) -> dict[str, str]:
    return {"$regex": re.escape(q.strip()), "$options": "i"}


def _phone_like(q: str) -> dict[str, str] | None:
    """A search with 5+ digits also finds the phone however it was saved ("+919876543210" or "+91 98765 43210"):
    the digits in order, with anything but a digit allowed between them."""
    d = national(q) or re.sub(r"\D", "", q)
    return {"$regex": r"\D*".join(d[:10])} if len(d) >= 5 else None


async def _revenue(db, since: datetime | None = None) -> tuple[int, int]:
    """(money in, money refunded) in paise."""
    match: dict[str, Any] = {"status": {"$in": ["captured", "refunded"]}}
    if since:
        match["captured_at"] = {"$gte": since}
    rows = await (
        await db[PAYMENTS].aggregate([{"$match": match}, {"$group": {"_id": None, "n": {"$sum": "$amount"}}}])
    ).to_list()
    rmatch: dict[str, Any] = {"status": "processed"}
    if since:
        rmatch["processed_at"] = {"$gte": since}
    refunded = await (
        await db[REFUNDS].aggregate([{"$match": rmatch}, {"$group": {"_id": None, "n": {"$sum": "$amount"}}}])
    ).to_list()
    return (rows[0]["n"] if rows else 0), (refunded[0]["n"] if refunded else 0)


# ---------- dashboard ----------


@router.get("/stats")
async def stats(db: DB, _: AdminAuth("dashboard"), days: int = Query(30, ge=1, le=366)) -> dict[str, Any]:
    since = now() - timedelta(days=days)
    money_in, refunded = await _revenue(db, since)
    paid = {"paid_at": {"$gte": since}}
    by_plan = {
        r["_id"]: r["n"]
        async for r in await db[ORDERS].aggregate([{"$match": paid}, {"$group": {"_id": "$plan", "n": {"$sum": 1}}}])
    }
    return {
        "days": days,
        "revenue": money_in - refunded,  # paise
        "moneyIn": money_in,
        "refunded": refunded,
        "ordersPaid": sum(by_plan.values()),
        "ordersByPlan": by_plan,
        "customers": await db[USERS].count_documents(
            {"role": "customer", "email_verified_at": {"$ne": None}, "demo": {"$ne": True}}
        ),
        "newCustomers": await db[USERS].count_documents(
            {"role": "customer", "created_at": {"$gte": since}, "demo": {"$ne": True}}
        ),
        "openOrders": await db[ORDERS].count_documents({"status": {"$in": OPEN_ORDER}}),
        "lateOrders": await db[ORDERS].count_documents(
            {"status": {"$in": OPEN_ORDER}, "delivered_at": None, "deadline_at": {"$lt": now()}}
        ),
        "unassigned": await _unassigned_count(db),
        "refundsInReview": await db[REFUNDS].count_documents({"status": "review"}),
        "ticketsOpen": await db[TICKETS].count_documents({"status": "open"}),
        "applicationsWaiting": await db[EXPERT_PROFILES].count_documents({"status": {"$in": ["review", "testReview"]}}),
        "experts": await db[USERS].count_documents({**EXPERT, "expert_status": "approved", "demo": {"$ne": True}}),
    }


@router.get("/ai-usage")
async def ai_usage(db: DB, _: AdminAuth("dashboard"), days: int = Query(7, ge=1, le=30)) -> dict[str, Any]:
    """AI calls per day (Snap photos, summary writer): calls, fallbacks (with why the first model's answer was
    unusable), failures, refused by a limit, summary options dropped by the server's checks."""
    return await ai_quota.usage(db, days)


async def _unassigned_count(db) -> int:
    assigned = [w["_id"] async for w in db[ORDER_WORK].find({"expert_id": {"$ne": None}}, {"_id": 1})]
    return await db[ORDERS].count_documents({"status": "offer", "_id": {"$nin": assigned}})


# ---------- customers ----------


class CustomerRow(CamelModel):
    id: str
    name: str
    email: str
    phone: str | None
    verified: bool
    blocked: bool
    joined: int
    orders: int
    spent: int  # paise
    notes: str


@router.get("/customers")
async def customers(
    db: DB,
    _: AdminAuth("customers"),
    q: str | None = Query(None, max_length=100),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    match: dict[str, Any] = {**CUSTOMER, "demo": {"$ne": True}}  # the demo organization's students: not real
    if q:
        ors: list[dict[str, Any]] = [{"name": _like(q)}, {"email": _like(q)}, {"phone": _like(q)}]
        if digits := _phone_like(q):
            ors.append({"phone": digits})
        match["$and"] = [{"$or": ors}]
    total = await db[USERS].count_documents(match)
    users = await db[USERS].find(match).sort("created_at", DESCENDING).skip(offset).limit(limit).to_list()
    ids = [u["_id"] for u in users]
    agg = {
        r["_id"]: r
        async for r in await db[ORDERS].aggregate(
            [
                {"$match": {"customer_id": {"$in": ids}, "paid_at": {"$ne": None}}},
                {"$group": {"_id": "$customer_id", "n": {"$sum": 1}, "spent": {"$sum": "$amount"}}},
            ]
        )
    }
    items = [
        CustomerRow(
            id=u["_id"],
            name=u["name"],
            email=u["email"],
            phone=u.get("phone"),
            verified=u.get("email_verified_at") is not None,
            blocked=u.get("disabled_at") is not None,
            joined=ms(u["created_at"]),
            orders=agg.get(u["_id"], {}).get("n", 0),
            spent=agg.get(u["_id"], {}).get("spent", 0),
            notes=u.get("admin_notes", ""),
        )
        for u in users
    ]
    return {"items": [i.model_dump(by_alias=True) for i in items], "total": total}


async def _customer(db, user_id: str) -> User:
    u = User.load(await db[USERS].find_one({"_id": user_id, **CUSTOMER}))
    if not u:
        raise ApiError(404, "not_found", "No such customer.")
    return u


@router.get("/customers/{user_id}")
async def customer_detail(user_id: str, db: DB, _: AdminAuth("customers")) -> dict[str, Any]:
    u = await _customer(db, user_id)
    orders = [Order.load(o) async for o in db[ORDERS].find({"customer_id": u.id}).sort("created_at", DESCENDING)]
    raw = await db[USERS].find_one({"_id": u.id}, {"admin_notes": 1})
    return {
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "phone": u.phone,
        "verified": u.verified,
        "blocked": u.disabled_at is not None,
        "joined": ms(u.created_at),
        "targetRole": u.target_role,
        "notes": (raw or {}).get("admin_notes", ""),
        "orders": [o.model_dump(by_alias=True, mode="json") for o in await order_views(db, orders)],
        "linkedinPack": await _pack_out(db, u.id),
        "jobPacks": await _job_packs_out(db, u.id),
        "annualPass": await _pass_out(db, u.id),
        "tickets": [
            ticket_out(t).model_dump(by_alias=True)
            async for t in db[TICKETS].find({"user_id": u.id}).sort("created_at", DESCENDING)
        ],
    }


class BlockIn(CamelModel):
    blocked: bool
    reason: str = Field("", max_length=500)


@router.post("/customers/{user_id}/block")
async def block_customer(user_id: str, body: BlockIn, request: Request, db: DB, auth: AdminAuth("customers")) -> dict:
    u = await _customer(db, user_id)
    t = now()
    await db[USERS].update_one({"_id": u.id}, {"$set": {"disabled_at": t if body.blocked else None, "updated_at": t}})
    if body.blocked:
        await db[SESSIONS].update_many({"user_id": u.id, "revoked_at": None}, {"$set": {"revoked_at": t}})
    action = "customer.blocked" if body.blocked else "customer.unblocked"
    await audit(db, auth.user.id, action, target=u.id, data={"email": u.email, "reason": body.reason}, ip=_ip(request))
    return {"ok": True, "blocked": body.blocked}


class NotesIn(CamelModel):
    notes: str = Field(max_length=5000)


@router.put("/customers/{user_id}/notes")
async def customer_notes(user_id: str, body: NotesIn, request: Request, db: DB, auth: AdminAuth("customers")) -> dict:
    u = await _customer(db, user_id)
    await db[USERS].update_one({"_id": u.id}, {"$set": {"admin_notes": body.notes}})
    await audit(db, auth.user.id, "customer.notes", target=u.id, data={"email": u.email}, ip=_ip(request))
    return {"ok": True}


class PackGrantIn(CamelModel):
    granted: bool
    note: str = Field("", max_length=500)


async def _pack_out(db, user_id: str) -> dict[str, Any] | None:
    st = await pack_status(db, user_id)
    return {"source": st["source"], "orderId": st["order_id"], "purchasedAt": ms(st["purchased_at"])} if st else None


@router.post("/customers/{user_id}/linkedin-pack")
async def grant_linkedin_pack(
    user_id: str, body: PackGrantIn, request: Request, db: DB, auth: AdminAuth("customers")
) -> dict[str, Any]:
    """Grant (or take back) the LinkedIn pack by hand, e.g. to test it before payments are on. A paid pack is
    never taken back here: refund its order instead."""
    u = await _customer(db, user_id)
    if body.granted:
        if not await pack_grant(db, u.id, auth.user.id, body.note.strip()):
            raise ApiError(409, "already_paid", "This customer already bought the LinkedIn pack.")
        action = "linkedin_pack.granted"
    else:
        await pack_revoke(db, u.id)
        action = "linkedin_pack.revoked"
    await audit(db, auth.user.id, action, target=u.id, data={"email": u.email, "note": body.note}, ip=_ip(request))
    return {"linkedinPack": await _pack_out(db, u.id)}


async def _job_packs_out(db, user_id: str) -> dict[str, Any]:
    out = {}
    for f in ("tailor", "interview"):
        st = await job_access.status(db, user_id, f)
        out[f] = {"source": st["source"], "orderId": st["order_id"]} if st else None
    return out


class JobPackGrantIn(CamelModel):
    feature: Literal["tailor", "interview"]
    granted: bool
    note: str = Field("", max_length=500)


@router.post("/customers/{user_id}/job-pack")
async def grant_job_pack(
    user_id: str, body: JobPackGrantIn, request: Request, db: DB, auth: AdminAuth("customers")
) -> dict[str, Any]:
    """Grant (or take back) the Tailor pack or the Interview pack by hand, e.g. to test them before payments are on.
    A paid pack is never taken back here: refund its order instead."""
    u = await _customer(db, user_id)
    if body.granted:
        await job_access.grant(db, u.id, body.feature, auth.user.id, body.note.strip())
        action = f"{body.feature}_pack.granted"
    else:
        await job_access.revoke(db, u.id, body.feature)
        action = f"{body.feature}_pack.revoked"
    await audit(db, auth.user.id, action, target=u.id, data={"email": u.email, "note": body.note}, ip=_ip(request))
    return {"jobPacks": await _job_packs_out(db, u.id)}


async def _pass_out(db, user_id: str) -> dict[str, Any] | None:
    p = await student_pass.active(db, user_id)
    return {"source": p["source"], "orderId": p["order_id"], "until": ms(p["until"])} if p else None


@router.post("/customers/{user_id}/annual-pass")
async def grant_annual_pass(
    user_id: str, body: PackGrantIn, request: Request, db: DB, auth: AdminAuth("customers")
) -> dict[str, Any]:
    """Grant (or take back) a 12-month annual pass by hand. A paid pass is never taken back here: refund its order."""
    u = await _customer(db, user_id)
    if body.granted:
        await student_pass.grant(db, u.id, auth.user.id, body.note.strip())
        action = "annual_pass.granted"
    else:
        await student_pass.revoke(db, u.id)
        action = "annual_pass.revoked"
    await audit(db, auth.user.id, action, target=u.id, data={"email": u.email, "note": body.note}, ip=_ip(request))
    return {"annualPass": await _pass_out(db, u.id)}


# ---------- support tickets ----------


@router.get("/tickets")
async def tickets(
    db: DB,
    _: AdminAuth("customers"),
    status: Literal["open", "resolved"] | None = None,
    limit: int = Query(100, ge=1, le=200),
) -> list[dict[str, Any]]:
    stages: list[dict] = [
        {"$match": {"status": status} if status else {}},
        {"$sort": {"created_at": -1}},
        {"$limit": limit},
        {"$lookup": {"from": USERS, "localField": "user_id", "foreignField": "_id", "as": "u"}},
        {"$set": {"u": {"$first": "$u"}}},
    ]
    out = []
    async for t in await db[TICKETS].aggregate(stages):
        row = ticket_out(t).model_dump(by_alias=True)
        row["customer"] = {
            "id": t["user_id"],
            "name": (t.get("u") or {}).get("name"),
            "email": (t.get("u") or {}).get("email"),
            "nm7Id": (t.get("u") or {}).get("nm7_id"),  # the permanent nm7 ID (PR U1), shown with a copy button
        }
        out.append(row)
    return out


class ReplyIn(CamelModel):
    reply: str = Field(min_length=2, max_length=5000)
    resolve: bool = True


@router.post("/tickets/{ticket_id}/reply")
async def reply_ticket(
    ticket_id: str, body: ReplyIn, request: Request, db: DB, mailer: MailerDep, auth: AdminAuth("customers")
) -> dict[str, Any]:
    t = await db[TICKETS].find_one({"_id": ticket_id})
    if not t:
        raise ApiError(404, "not_found", "No such ticket.")
    at = now()
    status = "resolved" if body.resolve else t["status"]
    await db[TICKETS].update_one(
        {"_id": ticket_id},
        {"$set": {"reply": body.reply.strip(), "replied_at": at, "status": status, "replied_by": auth.user.id}},
    )
    user = User.load(await db[USERS].find_one({"_id": t["user_id"]}))
    emailed = await send_safely(mailer, me_emails.ticket_reply(user, t, body.reply.strip())) if user else False
    await audit(db, auth.user.id, "ticket.replied", target=ticket_id, data={"resolved": body.resolve}, ip=_ip(request))
    out = ticket_out(await db[TICKETS].find_one({"_id": ticket_id})).model_dump(by_alias=True)
    return {**out, "emailed": emailed}


# ---------- experts and applications ----------


@router.get("/experts")
async def experts(
    db: DB, _: AdminAuth("experts"), status: str | None = Query(None, max_length=20)
) -> list[dict[str, Any]]:
    match: dict[str, Any] = {**EXPERT, "demo": {"$ne": True}}  # admins' expert personas are not experts
    if status:
        match["expert_status"] = status
    users = await db[USERS].find(match).sort("created_at", DESCENDING).to_list(None)
    ids = [u["_id"] for u in users]
    profiles = {p["_id"]: p for p in await load_profiles(db, ids)}
    active_orders = await active_order_counts(db, ids)
    out = []
    for u in users:
        prof = profiles.get(u["_id"])
        p = (prof or {}).get("profile") or {}
        active = active_orders.get(u["_id"], 0)
        out.append(
            {
                "id": u["_id"],
                "name": u["name"],
                "email": u["email"],
                "status": u.get("expert_status") or "draft",
                "paused": bool(u.get("expert_paused")),
                "joined": ms(u["created_at"]),
                "submitted": ms((prof or {}).get("submitted_at")),
                "headline": (p.get("about") or {}).get("headline", ""),
                "domains": (p.get("expertise") or {}).get("domains", []),
                "perWeek": (p.get("services") or {}).get("perWeek"),
                "orders": active,
            }
        )
    return out


@router.get("/experts/{user_id}")
async def expert_detail(user_id: str, db: DB, _: AdminAuth("experts")) -> dict[str, Any]:
    u = await db[USERS].find_one({"_id": user_id, **EXPERT})
    if not u:
        raise ApiError(404, "not_found", "No such expert.")
    return {
        "id": u["_id"],
        "name": u["name"],
        "email": u["email"],
        "status": u.get("expert_status") or "draft",
        "paused": bool(u.get("expert_paused")),
        "profile": profile_out(await load_profile(db, user_id), for_admin=True),
    }


class DecisionIn(CamelModel):
    action: Literal["approve", "changes", "reject", "test", "pass", "fail"]
    note: str = Field("", max_length=2000)
    scores: dict[str, int] | None = None


def _test_task(domains: set[str]) -> str:
    """Which sample resume the expert rewrites (frontend/src/lib/expertTest.js TASKS)."""
    if domains & {"Data & analytics", "Finance", "Product"}:
        return "T-DATA"
    if domains & {"Software engineering", "Core engineering"}:
        return "T-SDE"
    return "T-GEN"


NEXT = {
    # action: (allowed from, new status)
    "changes": (("review",), "changes"),
    "reject": (("review", "testReview", "test"), "rejected"),
    "test": (("review",), "test"),
    "approve": (("review",), "approved"),
    "pass": (("testReview",), "approved"),
    "fail": (("testReview",), "rejected"),
}
STATUS_TEXT = {
    "changes": "Please update your profile and submit it again.",
    "test": "Your profile looks good. Last step: a short test task — open your expert profile to start it.",
    "approved": "You’re approved as an Nm7 expert. You can now receive orders.",
    "rejected": "We can’t approve your expert profile right now.",
}


@router.post("/experts/{user_id}/decision")
async def expert_decision(
    user_id: str, body: DecisionIn, request: Request, db: DB, mailer: MailerDep, auth: AdminAuth("experts")
) -> dict[str, Any]:
    u = User.load(await db[USERS].find_one({"_id": user_id, **EXPERT}))
    prof = await load_profile(db, user_id)
    if not u or not prof:
        raise ApiError(404, "not_found", "No such application.")
    allowed, to = NEXT[body.action]
    if prof["status"] not in allowed:
        raise ApiError(409, "bad_status", f"This application is “{prof['status']}”; it can’t be changed that way.")
    extra: dict[str, Any] = {"note": body.note.strip(), "decided_by": auth.user.id, "decided_at": now()}
    if body.action == "test":
        domains = set(((prof.get("profile") or {}).get("expertise") or {}).get("domains") or [])
        extra["test"] = {
            "taskId": _test_task(domains),
            "sentAt": ms(now()),
            "due": ms(now() + timedelta(hours=48)),
            "submitted": None,
        }
    if body.action in ("pass", "fail") and prof.get("test"):
        extra["test"] = {**prof["test"], "scores": body.scores or {}, "result": body.action}
    await set_status(db, user_id, to, extra)
    await audit(
        db,
        auth.user.id,
        f"expert.{body.action}",
        target=user_id,
        data={"from": prof["status"], "to": to, "note": body.note.strip()},
        ip=_ip(request),
    )
    text = f"Hi {u.name},\n\n{STATUS_TEXT.get(to, '')}\n\n{body.note.strip()}\n\nNm7 · nm7.si"
    await send_safely(mailer, Email(u.email, u.name, "Your Nm7 expert application", text, text.replace("\n", "<br>")))
    return await expert_detail(user_id, db, auth)


class PauseIn(CamelModel):
    paused: bool


@router.post("/experts/{user_id}/pause")
async def pause_expert(user_id: str, body: PauseIn, request: Request, db: DB, auth: AdminAuth("experts")) -> dict:
    r = await db[USERS].update_one({"_id": user_id, **EXPERT}, {"$set": {"expert_paused": body.paused}})
    if not r.matched_count:
        raise ApiError(404, "not_found", "No such expert.")
    await audit(db, auth.user.id, "expert.paused" if body.paused else "expert.resumed", target=user_id, ip=_ip(request))
    return {"ok": True, "paused": body.paused}


# ---------- order detail and assignment ----------


@router.get("/orders/{order_id}")
async def admin_order(order_id: str, db: DB, _: AdminAuth("orders")) -> dict[str, Any]:
    order = await get_order(db, order_id)
    if not order:
        raise ApiError(404, "not_found", "No such order.")
    out = (await order_views(db, [order]))[0].model_dump(by_alias=True, mode="json")
    customer = await db[USERS].find_one({"_id": order.customer_id}, {"name": 1, "email": 1, "phone": 1})
    out["customer"] = {"id": order.customer_id, **{k: (customer or {}).get(k) for k in ("name", "email", "phone")}}
    out["work"] = await view(db, order, await load_work(db, order.id), "admin") if order.plan != "diy" else None
    return out


class AssignIn(CamelModel):
    expert_id: str | None = None


@router.post("/orders/{order_id}/assign")
async def assign_order(order_id: str, body: AssignIn, request: Request, db: DB, auth: AdminAuth("orders")) -> dict:
    order = await get_order(db, order_id)
    if not order or order.plan == "diy":
        raise ApiError(404, "not_found", "No such expert order.")
    if order.status not in ("offer", "in_progress"):
        raise ApiError(409, "bad_status", "Only orders that haven’t started can be (re)assigned.")
    before = (await load_work(db, order.id)).get("expert_id")
    if body.expert_id:
        ex = await db[USERS].find_one(
            {"_id": body.expert_id, **EXPERT, "expert_status": "approved", "demo": {"$ne": True}}
        )
        if not ex or ex.get("expert_paused"):
            raise ApiError(400, "bad_expert", "Pick an approved expert who isn’t paused.")
        if ex["_id"] == order.customer_id:  # one account can be a job seeker and an expert: never their own order
            raise ApiError(400, "own_order", "An expert can’t work on their own order.")
    expires = await assign(db, order, body.expert_id)
    await audit(
        db,
        auth.user.id,
        "order.assigned",
        target=order.id,
        data={"from": before, "to": body.expert_id},
        ip=_ip(request),
    )
    return {"ok": True, "expertId": body.expert_id, "offerExpires": ms(expires)}


# ---------- invoices ----------


@router.get("/invoices")
async def invoices(
    db: DB,
    _: AdminAuth("payments"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    q = {"invoice_no": {"$type": "string"}}
    total = await db[ORDERS].count_documents(q)
    orders = [
        Order.load(o) for o in await db[ORDERS].find(q).sort("paid_at", DESCENDING).skip(offset).limit(limit).to_list()
    ]
    names = {u["_id"]: u for u in await db[USERS].find({"_id": {"$in": [o.customer_id for o in orders]}}).to_list()}
    items = [
        {
            "invoiceNo": o.invoice_no,
            "orderId": o.id,
            "customer": names.get(o.customer_id, {}).get("name"),
            "email": names.get(o.customer_id, {}).get("email"),
            "amount": o.amount,
            "paidAt": ms(o.paid_at),
            "status": o.status,
        }
        for o in orders
    ]
    return {"items": items, "total": total}


# ---------- quality ----------

QA_CHECKS = [
    "ATS-safe layout",
    "Numbers / results in bullets",
    "No spelling or grammar errors",
    "Matches target role",
    "Clean formatting & length",
]


@router.get("/quality")
async def quality(db: DB, _: AdminAuth("quality")) -> dict[str, Any]:
    audited = {a["_id"]: a async for a in db[QUALITY_AUDITS].find().sort("at", DESCENDING).limit(200)}
    rows = []
    q = {"status": {"$in": ["delivered", "approved"]}, "plan": {"$ne": "diy"}}
    async for o in db[ORDERS].find(q).sort("delivered_at", DESCENDING).limit(100):
        work = await db[ORDER_WORK].find_one({"_id": o["_id"]}, {"expert_id": 1, "data.rating": 1}) or {}
        a = audited.get(o["_id"])
        rows.append(
            {
                "orderId": o["_id"],
                "plan": o["plan"],
                "deliveredAt": ms(o.get("delivered_at")),
                "expertId": work.get("expert_id"),
                "rating": (work.get("data") or {}).get("rating"),
                "scores": a["scores"] if a else None,
                "note": a.get("note", "") if a else "",
            }
        )
    return {"checks": QA_CHECKS, "orders": rows}


class AuditIn(CamelModel):
    scores: list[Literal[0, 1]] = Field(min_length=len(QA_CHECKS), max_length=len(QA_CHECKS))
    note: str = Field("", max_length=2000)


@router.put("/quality/{order_id}")
async def save_audit(order_id: str, body: AuditIn, request: Request, db: DB, auth: AdminAuth("quality")) -> dict:
    order = await get_order(db, order_id)
    if not order or order.status not in ("delivered", "approved"):
        raise ApiError(404, "not_found", "Only delivered orders can be audited.")
    work = await load_work(db, order.id)
    await db[QUALITY_AUDITS].update_one(
        {"_id": order.id},
        {
            "$set": {
                "scores": body.scores,
                "note": body.note,
                "by": auth.user.id,
                "at": now(),
                "expert_id": work.get("expert_id"),
            }
        },
        upsert=True,
    )
    await audit(db, auth.user.id, "quality.audited", target=order.id, data={"score": sum(body.scores)}, ip=_ip(request))
    return {"ok": True}


# ---------- reports ----------


async def _orders_between(db, days: int) -> list[Order]:
    since = now() - timedelta(days=days)
    return [Order.load(o) async for o in db[ORDERS].find({"paid_at": {"$gte": since}}).sort("paid_at", 1)]


@router.get("/reports")
async def reports(db: DB, _: AdminAuth("reports"), days: int = Query(30, ge=1, le=366)) -> dict[str, Any]:
    orders = await _orders_between(db, days)
    daily: dict[str, dict[str, int]] = {}
    for o in orders:
        d = o.paid_at.astimezone(IST).strftime("%Y-%m-%d")
        row = daily.setdefault(d, {"orders": 0, "revenue": 0})
        row["orders"] += 1
        row["revenue"] += o.amount
    money_in, refunded = await _revenue(db, now() - timedelta(days=days))
    by_plan: dict[str, int] = {}
    for o in orders:
        by_plan[o.plan] = by_plan.get(o.plan, 0) + 1
    return {
        "days": days,
        "daily": [{"date": k, **v} for k, v in sorted(daily.items())],
        "byPlan": by_plan,
        "moneyIn": money_in,
        "refunded": refunded,
        "newCustomers": await db[USERS].count_documents(
            {"role": "customer", "created_at": {"$gte": now() - timedelta(days=days)}, "demo": {"$ne": True}}
        ),
    }


def _csv_safe(v: Any) -> str:
    return csv_safe("" if v is None else str(v))  # no formulas when opened in Excel


@router.get("/reports/orders.csv")
async def orders_csv(
    request: Request, db: DB, auth: AdminAuth("reports"), days: int = Query(30, ge=1, le=366)
) -> Response:
    orders = await _orders_between(db, days)
    users = {u["_id"]: u for u in await db[USERS].find({"_id": {"$in": [o.customer_id for o in orders]}}).to_list()}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["order", "invoice", "paid_at_ist", "plan", "amount_inr", "status", "customer", "email"])
    for o in orders:
        u = users.get(o.customer_id, {})
        w.writerow(
            [
                _csv_safe(x)
                for x in (
                    o.id,
                    o.invoice_no,
                    o.paid_at.astimezone(IST).strftime("%Y-%m-%d %H:%M"),
                    o.plan,
                    f"{o.amount / 100:.2f}",
                    o.status,
                    u.get("name"),
                    u.get("email"),
                )
            ]
        )
    await audit(db, auth.user.id, "report.exported", target="orders.csv", data={"days": days}, ip=_ip(request))
    return Response(
        CSV_BOM + buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="nm7-orders-{days}d.csv"'},
    )


# ---------- settings (prices, delivery promise) ----------


class PriceIn(CamelModel):
    amount: int = Field(ge=100, le=10_000_000)  # paise
    active: bool = True


class SettingsIn(CamelModel):
    plans: (
        dict[
            Literal["diy", "expert", "launch", "linkedin_pack", "tailor_pack", "interview_pack", "annual_pass"], PriceIn
        ]
        | None
    ) = None
    addons: dict[Literal["revision", "express", "linkedin"], PriceIn] | None = None
    delivery_hours: int | None = Field(None, ge=24, le=168)
    referral: "ReferralSettingsIn | None" = None
    daily_summary: "DailySummaryIn | None" = None
    companies: "CompanyLimitsIn | None" = None
    job_checks: "JobChecksIn | None" = None
    simple: "SimpleSettingsIn | None" = None
    languages: "LanguagesIn | None" = None
    vetting: "VettingIn | None" = None  # the vetting engine: public, or admins + demo + testers only
    hire: "HireSettingsIn | None" = None
    seek: "SeekSettingsIn | None" = None
    crawlers: "CrawlersIn | None" = None  # robots.txt: allow AI training crawlers (round P4/G5)
    integrations: "IntegrationsIn | None" = None  # Integrations: the Nm7 application address's launch switch
    pricing: "PricingSwitchIn | None" = None  # free for now: "Pricing visible" (app/pricing_switch.py)


class CrawlersIn(CamelModel):
    """robots.txt (round P4/G5): "Allow AI training crawlers" (GPTBot, ClaudeBot, Google-Extended, CCBot,
    Applebot-Extended). Off: they are told to keep out of the whole site. AI search bots are not affected."""

    ai_training: bool


class IntegrationsIn(CamelModel):
    """Integrations (/me/integrations): the Nm7 application address for everyone, or only for these testers."""

    address_on: bool
    site_password_on: bool = False  # step B: the saved password card, the helper's fill and the helper card
    testers: list[str] = Field(default_factory=list, max_length=50)
    boards_on: bool = False  # I6: read approved companies' public job boards (Admin → Integrations)
    platforms_on: bool = False  # the Job platforms card (pasted jobs → apply kits, the tracker) for everyone
    google_on: bool = False  # step E1: Gmail + Google Calendar
    microsoft_on: bool = False  # step E1: Outlook mail + Outlook calendar
    # step E2: "Draft a reply" in the Replies inbox and Profile import (None: left as it is)
    smart_reply_on: bool | None = None
    smart_reply_per_day: int | None = Field(None, ge=0, le=50)
    profile_import_on: bool | None = None

    @field_validator("testers")
    @classmethod
    def _emails(cls, v: list[str]) -> list[str]:
        out = []
        for e in v:
            e = str(e).strip().lower()
            if e and "@" in e and len(e) <= 254 and e not in out:
                out.append(e)
        return out


def _collector_sources() -> list[dict[str, str]]:
    from app.jobs.sources import SOURCES

    return [{"key": s.key, "employer": s.employer, "sector": s.sector} for s in SOURCES]


class SeekSettingsIn(CamelModel):
    """Job seekers (Phase 6): the salary guide's minimum jobs (S4) and the skill check pass mark for the badge (S2)."""

    salary_min_jobs: int | None = Field(None, ge=3, le=1000)
    salaries_min_roles: int | None = Field(None, ge=1, le=100)
    salaries_mode: Literal["auto", "show", "hide"] | None = None
    pass_score: int | None = Field(None, ge=30, le=100)
    collector_ai_daily: int | None = Field(None, ge=0, le=20000)
    nonit_sources_on: bool | None = None  # the non-IT source pack (app/jobs/sources)
    collector_sources_off: list[str] | None = Field(None, max_length=200)  # its sources switched off, by key

    @field_validator("collector_sources_off")
    @classmethod
    def _known_sources(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        from app.jobs.sources import SOURCES

        known = {s.key for s in SOURCES}
        bad = [k for k in v if k not in known]
        if bad:
            raise ValueError(f"unknown source: {', '.join(bad[:3])}")
        return sorted(set(v))


class HireSettingsIn(CamelModel):
    """Hire in 60 minutes (Phase 5): on / off and how long a "Ready to join" lasts without "Still ready"."""

    on: bool
    confirm_days: int | None = Field(None, ge=1, le=30)
    # H2 (left out: kept as they are)
    free_shortlists: int | None = Field(None, ge=0, le=10000)  # roles a month per company
    shortlists_per_hour: int | None = Field(None, ge=1, le=1000)
    invites_per_day: int | None = Field(None, ge=0, le=5000)
    reply_hours: int | None = Field(None, ge=1, le=168)  # H4: a quick reply to an invite
    open: "HireOpenIn | None" = None  # Admin → Plans → Company hiring


class HireOpenIn(CamelModel):
    """Paid company features: True = open to every Verified company; False = only those Admin turned it on for."""

    instant: bool = True  # instant shortlists beyond the free roles a month
    tests: bool = True  # skill checks (H3)
    bulk: bool = True  # bulk hiring mode (H7)


class VettingIn(CamelModel):
    """The vetting engine's launch switch: public for everyone, or only admins, demo accounts and these testers."""

    public: bool
    testers: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("testers")
    @classmethod
    def _emails(cls, v: list[str]) -> list[str]:
        out = []
        for e in v:
            e = str(e).strip().lower()
            if e and "@" in e and len(e) <= 254 and e not in out:
                out.append(e)
        return out


class PricingSwitchIn(CamelModel):
    visible: bool  # on: prices, paywalls and checkout as before; off: no prices, the paid student features free


class LanguagesIn(CamelModel):
    te_hi: bool  # show Telugu and Hindi (language switches, voice, emails); off: English everywhere


class SimpleSettingsIn(CamelModel):
    """The Easy dashboard (Phase 4): on for everyone or off, and the dashboard people get before they choose."""

    on: bool
    default_te_hi: Literal["simple", "full"] = "simple"
    default_other: Literal["simple", "full"] = "full"
    weights: "ReadinessWeightsIn | None" = None  # the job readiness score's points per part (E5)


class ReadinessWeightsIn(CamelModel):
    resume: int = Field(ge=0, le=100)
    score: int = Field(ge=0, le=100)
    linkedin: int = Field(ge=0, le=100)
    interview: int = Field(ge=0, le=100)
    skills: int = Field(ge=0, le=100)
    certs: int = Field(ge=0, le=100)

    @model_validator(mode="after")
    def _total(self) -> "ReadinessWeightsIn":
        if sum(self.model_dump().values()) != 100:
            raise ValueError("The readiness points must add up to 100.")
        return self


class JobChecksIn(CamelModel):
    """Safe job posting (C3): phrases that block a company job, and scam signs that send it to review."""

    blocked: list[str] = Field(max_length=300)
    scam: list[str] = Field(max_length=300)

    @field_validator("blocked", "scam")
    @classmethod
    def _clean(cls, v: list[str]) -> list[str]:
        out = []
        for p in v:
            p = " ".join(str(p).split()).lower()[:80]
            if len(p) >= 3 and p not in out:
                out.append(p)
        return out


class CompanyLimitsIn(CamelModel):
    """What each company trust level may post (Phase 2) and how long Verified lasts."""

    basic_jobs_per_week: int = Field(ge=0, le=50)
    verified_live_jobs: int = Field(ge=0, le=500)
    verified_months: int = Field(ge=1, le=36)
    ip_burst: int = Field(ge=2, le=50)
    no_reply_days: int = Field(14, ge=7, le=60)  # an Nm7 application nobody moved for this long: Closed (no reply)
    applicant_months: int = Field(12, ge=1, le=12)  # a company sees an applicant this long after they applied


class DailySummaryIn(CamelModel):
    on: bool  # the 8:00 IST email to the Owner admins


class ReferralSettingsIn(CamelModel):
    on: bool
    needed: int = Field(ge=1, le=20)  # friends who must sign up, confirm their email and build a named resume


def _settings_out(site: dict[str, Any]) -> dict[str, Any]:
    return {
        "plans": site["plans"],
        "addons": site["addons"],
        "deliveryHours": site["delivery_hours"],
        "referral": site["referral"],
        "dailySummary": site["daily_summary"],
        "jobChecks": site["job_checks"],
        "simple": {
            "on": site["simple"]["on"],
            "defaultTeHi": site["simple"]["default_te_hi"],
            "defaultOther": site["simple"]["default_other"],
            "weights": site["simple"]["weights"],
        },
        "languages": {"teHi": bool(site["languages"]["te_hi"])},
        "crawlers": {"aiTraining": bool(site["crawlers"]["ai_training"])},
        "pricing": {"visible": bool(site["pricing"]["visible"])},
        "vetting": {"public": bool(site["vetting"]["public"]), "testers": list(site["vetting"].get("testers") or [])},
        "integrations": {
            "addressOn": bool(site["integrations"].get("address_on")),
            "sitePasswordOn": bool(site["integrations"].get("site_password_on")),
            "googleOn": bool(site["integrations"].get("google_on")),
            "microsoftOn": bool(site["integrations"].get("microsoft_on")),
            "testers": list(site["integrations"].get("testers") or []),
            "boardsOn": bool(site["integrations"].get("boards_on")),
            "platformsOn": bool(site["integrations"].get("platforms_on")),
            "smartReplyOn": bool(site["integrations"].get("smart_reply_on")),
            "smartReplyPerDay": int(site["integrations"].get("smart_reply_per_day", 10)),
            "profileImportOn": bool(site["integrations"].get("profile_import_on")),
        },
        "seek": {
            "salaryMinJobs": int(site["seek"]["salary_min_jobs"]),
            "salariesMinRoles": int(site["seek"]["salaries_min_roles"]),
            "salariesMode": site["seek"]["salaries_mode"],
            "passScore": int(site["seek"]["pass_score"]),
            "collectorAiDaily": int(site["seek"]["collector_ai_daily"]),
            "nonitSourcesOn": bool(site["seek"].get("nonit_sources_on")),
            "collectorSourcesOff": list(site["seek"].get("collector_sources_off") or []),
            "collectorSources": _collector_sources(),
        },
        "hire": {
            "on": bool(site["hire"]["on"]),
            "confirmDays": int(site["hire"]["confirm_days"]),
            "freeShortlists": int(site["hire"]["free_shortlists"]),
            "shortlistsPerHour": int(site["hire"]["shortlists_per_hour"]),
            "invitesPerDay": int(site["hire"]["invites_per_day"]),
            "replyHours": int(site["hire"]["reply_hours"]),
            "open": {k: bool(site["hire"]["open"].get(k, True)) for k in ("instant", "tests", "bulk")},
        },
        "companies": {
            "basicJobsPerWeek": site["companies"]["basic_jobs_per_week"],
            "verifiedLiveJobs": site["companies"]["verified_live_jobs"],
            "verifiedMonths": site["companies"]["verified_months"],
            "ipBurst": site["companies"]["ip_burst"],
            "noReplyDays": site["companies"].get("no_reply_days", 14),
            "applicantMonths": site["companies"].get("applicant_months", 12),
        },
    }


@router.get("/settings")
async def get_settings_(db: DB, _: AdminAuth("settings")) -> dict[str, Any]:
    from app.jobs.collector import used_today
    from app.seek.salary import visibility

    out = _settings_out(await get_site(db))
    out["salariesStatus"] = await visibility(db, fresh=True)  # "Salaries page: hidden, 0 of 15 roles ready"
    out["collectorAiToday"] = await used_today(db)  # "Used today: 412 of 3,000"
    return out


@router.put("/settings")
async def put_settings(body: SettingsIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    before = await get_site(db)
    changes: dict[str, Any] = {}
    diff: dict[str, Any] = {}
    for group in ("plans", "addons"):
        for k, v in (getattr(body, group) or {}).items():
            old = before[group][k]
            if (old["amount"], old["active"]) != (v.amount, v.active):
                changes[f"{group}.{k}"] = {"amount": v.amount, "active": v.active}
                diff[f"{group}.{k}"] = {
                    "from": {"amount": old["amount"], "active": old["active"]},
                    "to": v.model_dump(),
                }
    if body.delivery_hours and body.delivery_hours != before["delivery_hours"]:
        changes["delivery_hours"] = body.delivery_hours
        diff["delivery_hours"] = {"from": before["delivery_hours"], "to": body.delivery_hours}
    if body.referral and body.referral.model_dump() != before["referral"]:
        changes["referral"] = body.referral.model_dump()
        diff["referral"] = {"from": before["referral"], "to": changes["referral"]}
    if body.job_checks and body.job_checks.model_dump() != before["job_checks"]:
        changes["job_checks"] = body.job_checks.model_dump()
        diff["job_checks"] = {"from": before["job_checks"], "to": changes["job_checks"]}
    if body.companies and body.companies.model_dump() != before["companies"]:
        changes["companies"] = body.companies.model_dump()
        diff["companies"] = {"from": before["companies"], "to": changes["companies"]}
    if body.hire:
        new = {**before["hire"], **body.hire.model_dump(exclude_none=True)}
        if new != before["hire"]:
            changes["hire"] = new
            diff["hire"] = {"from": before["hire"], "to": new}
    if body.seek:
        new = {**before["seek"], **body.seek.model_dump(exclude_none=True)}
        if new != before["seek"]:
            from app.seek import salary

            salary._cache.clear()  # the salary guide and its visibility follow the new numbers at once
            changes["seek"] = new
            diff["seek"] = {"from": before["seek"], "to": new}
    if body.vetting and body.vetting.model_dump() != before["vetting"]:
        changes["vetting"] = body.vetting.model_dump()
        diff["vetting"] = {"from": before["vetting"], "to": changes["vetting"]}
    if (
        body.integrations
        and (new := {**before["integrations"], **body.integrations.model_dump(exclude_none=True)})
        != before["integrations"]
    ):
        changes["integrations"] = new
        diff["integrations"] = {"from": before["integrations"], "to": new}
    if body.languages and body.languages.model_dump() != before["languages"]:
        changes["languages"] = body.languages.model_dump()
        diff["languages"] = {"from": before["languages"], "to": changes["languages"]}
    if body.pricing and body.pricing.model_dump() != before["pricing"]:
        changes["pricing"] = body.pricing.model_dump()
        diff["pricing"] = {"from": before["pricing"], "to": changes["pricing"]}
    if body.crawlers and body.crawlers.model_dump() != before["crawlers"]:
        changes["crawlers"] = body.crawlers.model_dump()
        diff["crawlers"] = {"from": before["crawlers"], "to": changes["crawlers"]}
    if body.simple:
        new = {**before["simple"], **body.simple.model_dump(exclude_none=True)}
        if new != before["simple"]:
            changes["simple"] = new
            diff["simple"] = {"from": before["simple"], "to": new}
    if body.daily_summary and body.daily_summary.model_dump() != before["daily_summary"]:
        changes["daily_summary"] = body.daily_summary.model_dump()
        diff["daily_summary"] = {"from": before["daily_summary"], "to": changes["daily_summary"]}
    if changes:
        await save_site(db, changes)
        await audit(db, auth.user.id, "settings.changed", target="site", data=diff, ip=_ip(request))
    from app.jobs.collector import used_today
    from app.seek.salary import visibility

    out = _settings_out(await get_site(db))
    out["salariesStatus"] = await visibility(db, fresh=True)
    out["collectorAiToday"] = await used_today(db)
    return out


# ---------- automation ----------


def _rules_out(site: dict[str, Any]) -> list[dict[str, Any]]:
    runs = site["rule_runs"]
    return [
        {
            "id": k,
            "label": RULES[k]["label"],
            "unit": RULES[k]["unit"],
            **site["rules"][k],
            "lastRun": ms(runs.get(k, {}).get("last_run")),
            "acted": runs.get(k, {}).get("acted", 0),
        }
        for k in RULES
    ]


@router.get("/automation")
async def get_rules(db: DB, _: AdminAuth("automation")) -> list[dict[str, Any]]:
    return _rules_out(await get_site(db))


class RuleIn(CamelModel):
    on: bool
    value: int = Field(ge=1, le=1000)


@router.put("/automation/{rule_id}")
async def put_rule(rule_id: str, body: RuleIn, request: Request, db: DB, auth: AdminAuth("automation")) -> list[dict]:
    if rule_id not in RULES:
        raise ApiError(404, "not_found", "No such rule.")
    before = (await get_site(db))["rules"][rule_id]
    await save_site(db, {f"rules.{rule_id}": body.model_dump()})
    await audit(
        db,
        auth.user.id,
        "automation.changed",
        target=rule_id,
        data={"from": before, "to": body.model_dump()},
        ip=_ip(request),
    )
    return _rules_out(await get_site(db))


@router.post("/automation/run")
async def run_now(request: Request, db: DB, mailer: MailerDep, auth: AdminAuth("automation")) -> dict[str, Any]:
    done = await run_rules(db, mailer)
    await audit(db, auth.user.id, "automation.run", data=done, ip=_ip(request))
    return {"acted": done, "rules": _rules_out(await get_site(db))}


# ---------- team ----------


@router.get("/team")
async def team(db: DB, _: AdminAuth("team")) -> list[dict[str, Any]]:
    out = []
    async for u in db[USERS].find({"role": "admin"}).sort("created_at", 1):
        last = await db[SESSIONS].find_one({"user_id": u["_id"], "two_step": True}, sort=[("created_at", -1)])
        out.append(
            {
                "id": u["_id"],
                "name": u["name"],
                "email": u["email"],
                "role": u["admin_role"],
                "twoStep": bool(u.get("totp_secret_enc")),
                "disabled": u.get("disabled_at") is not None,
                "lastLogin": ms(last["created_at"]) if last else None,
            }
        )
    return out


class NewAdminIn(CamelModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=80)
    role: Literal["owner", "ops", "finance", "support", "quality"]
    password: str = Field(max_length=200)  # strength checked like every other password


@router.post("/team", status_code=201)
async def add_admin(body: NewAdminIn, request: Request, db: DB, auth: AdminAuth("team")) -> dict[str, Any]:
    """Creates the account and returns its authenticator setup and recovery codes ONCE — hand them over in person."""
    if await find_user(db, body.email):
        raise ApiError(409, "email_taken", "An account with this email already exists.")
    try:
        user, secret, codes = await create_admin(db, body.email, body.name, body.role, body.password)
    except ValueError as e:
        raise ApiError(400, "invalid", str(e).capitalize() + ".") from None
    await audit(
        db, auth.user.id, "team.added", target=user.id, data={"email": user.email, "role": body.role}, ip=_ip(request)
    )
    return {"id": user.id, "otpauthUri": provisioning_uri(user, secret), "secret": secret, "recoveryCodes": codes}


class TeamPatch(CamelModel):
    role: Literal["owner", "ops", "finance", "support", "quality"] | None = None
    disabled: bool | None = None


@router.patch("/team/{user_id}")
async def change_admin(user_id: str, body: TeamPatch, request: Request, db: DB, auth: AdminAuth("team")) -> list[dict]:
    u = await db[USERS].find_one({"_id": user_id, "role": "admin"})
    if not u:
        raise ApiError(404, "not_found", "No such team member.")
    if user_id == auth.user.id:
        raise ApiError(400, "not_yourself", "You can’t change your own role or switch yourself off.")
    sets: dict[str, Any] = {}
    if body.role and body.role != u["admin_role"]:
        sets["admin_role"] = body.role
    if body.disabled is not None and body.disabled != (u.get("disabled_at") is not None):
        sets["disabled_at"] = now() if body.disabled else None
    losing_owner = u["admin_role"] == "owner" and (sets.get("admin_role") or sets.get("disabled_at"))
    if losing_owner:
        owners = await db[USERS].count_documents({"role": "admin", "admin_role": "owner", "disabled_at": None})
        if owners <= 1:
            raise ApiError(400, "last_owner", "Keep at least one active owner.")
    if sets:
        await db[USERS].update_one({"_id": user_id}, {"$set": {**sets, "updated_at": now()}})
        if sets.get("disabled_at") or "admin_role" in sets:
            await db[SESSIONS].update_many({"user_id": user_id, "revoked_at": None}, {"$set": {"revoked_at": now()}})
        await audit(
            db,
            auth.user.id,
            "team.changed",
            target=user_id,
            data={
                "from": {"role": u["admin_role"], "disabled": u.get("disabled_at") is not None},
                "to": body.model_dump(exclude_none=True),
            },
            ip=_ip(request),
        )
    return await team(db, auth)
