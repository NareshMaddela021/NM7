"""/api/work: order fulfilment for the customer who bought it, the expert it's assigned to, and admins."""

from typing import Annotated, Any

from fastapi import APIRouter, Body, Response
from pymongo import DESCENDING

from app.admin.roles import can
from app.auth.deps import CurrentAuth
from app.core.db import DB, JOB_PROFILES, ORDER_WORK, ORDERS
from app.core.errors import ApiError
from app.orders.models import Order
from app.orders.service import get_order
from app.profile.service import privacy_of, strip_private
from app.seek.roadmap_proofs import file_response, shown_file, shown_items
from app.work.service import NOT_FOUND, apply_patch, load_work, side_of, view, views

router = APIRouter(prefix="/api/work", tags=["work"])

EXPERT_PLANS = ("expert", "launch")


def _is_admin(auth) -> bool:
    return (
        auth.user.role == "admin"
        and auth.session.two_step
        and can(auth.user.admin_role, "orders", auth.user.admin_sections)
    )


@router.get("")
async def my_work(auth: CurrentAuth, db: DB) -> list[dict[str, Any]]:
    """Customer: their paid expert orders. Expert: orders offered to or accepted by them."""
    user = auth.user
    if user.role == "customer":
        q = {"customer_id": user.id, "plan": {"$in": EXPERT_PLANS}, "paid_at": {"$ne": None}}
        orders = [Order.load(o) async for o in db[ORDERS].find(q).sort("paid_at", DESCENDING)]
        side = "customer"
    elif user.role == "expert":
        ids = [w["_id"] async for w in db[ORDER_WORK].find({"expert_id": user.id}, {"_id": 1})]
        orders = [Order.load(o) async for o in db[ORDERS].find({"_id": {"$in": ids}}).sort("paid_at", DESCENDING)]
        side = "expert"
    else:
        raise ApiError(403, "wrong_role", "This is for customers and experts.")
    return await views(db, orders, side)


@router.get("/{order_id}")
async def one(order_id: str, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    order = await get_order(db, order_id)
    if order is None or order.plan not in EXPERT_PLANS:
        raise NOT_FOUND
    work = await load_work(db, order.id)
    side = side_of(auth.user, order, work, _is_admin(auth))
    return await view(db, order, work, side)


async def _shared_profile(order_id: str, auth, db) -> tuple[Order, dict[str, Any], dict[str, bool]]:
    order = await get_order(db, order_id)
    if order is None or order.plan not in EXPERT_PLANS:
        raise NOT_FOUND
    side = side_of(auth.user, order, await load_work(db, order.id), _is_admin(auth))
    if side == "customer":
        raise ApiError(403, "not_allowed", "Open your Job Profile from your dashboard.")
    doc = await db[JOB_PROFILES].find_one({"_id": order.customer_id})
    p = privacy_of(doc)
    if not doc or not p["experts"]:
        raise ApiError(404, "no_consent", "The customer hasn’t shared their Job Profile.")
    return order, doc, p


@router.get("/{order_id}/profile")
async def customer_profile(order_id: str, auth: CurrentAuth, db: DB) -> dict[str, Any]:
    """The assigned expert (or an admin) sees the customer's Job Profile only if the customer allowed it.
    Salary and personal information are left out unless the customer switched those on too. "Projects from learning
    paths" are the done tasks with proof the customer chose to show (app/seek/roadmap_proofs.py). The practice
    activity grid (app/seek/points.py) is added only when the customer turned on "Show my activity", and the
    Programming basics certificate (app/seek/basics.py) only when earned and "Show my ... certificate" is on, and the
    contest rating with badge counts (app/contests/record.py) only when "Show my contest rating" is on, and the nm7
    Courses certificates (app/lessons/router.py) only when earned and "Show my course certificates" is on."""
    order, doc, p = await _shared_profile(order_id, auth, db)
    out = {"data": strip_private(doc["data"], salary=p["salary"], personal=p["personal"]), "privacy": p}
    out["learnProjects"] = await shown_items(db, order.customer_id)
    if p["activity"]:  # "Show my activity": the practice activity grid and stats, only with that switch on
        from app.seek import points

        out["activity"] = await points.summary(db, order.customer_id)
    if p.get("basics_cert"):  # "Show my Programming basics certificate": only with that switch on, and once earned
        from app.seek import basics

        cert = await basics.certificate_of(db, order.customer_id)
        if cert["earned"]:
            out["basicsCertificate"] = cert
    if p.get("course_cert"):  # "Show my course certificates" (nm7 Courses): only with that switch on, once earned
        from app.lessons.router import certificates_of

        certs = {c: v for c, v in (await certificates_of(db, order.customer_id)).items() if v["earned"]}
        if certs:
            out["courseCertificates"] = certs
    if p.get("contest_rating"):  # "Show my contest rating": only with that switch on, after a first rated contest
        from app.contests import record as contest_record

        rating = await contest_record.job_profile(db, order.customer_id)
        if rating:
            out["contestRating"] = rating
    if p["personal"]:  # the photo is personal information: only with that switch on too
        from app.me.photo import photo_of

        out["photo"] = await photo_of(db, order.customer_id)
    return out


@router.get("/{order_id}/profile/proofs/{file_id}")
async def customer_proof_file(order_id: str, file_id: str, auth: CurrentAuth, db: DB) -> Response:
    """A task proof file from the shared Job Profile: only while the customer shows that task on it."""
    order, _, _ = await _shared_profile(order_id, auth, db)
    f = await shown_file(db, order.customer_id, file_id)
    if not f:
        raise ApiError(404, "not_found", "This file isn't shared.")
    return file_response(f)


@router.patch("/{order_id}")
async def patch(order_id: str, body: Annotated[dict[str, Any], Body()], auth: CurrentAuth, db: DB) -> dict[str, Any]:
    order = await get_order(db, order_id)
    if order is None or order.plan not in EXPERT_PLANS or order.paid_at is None:
        raise NOT_FOUND
    work = await load_work(db, order.id)
    side = side_of(auth.user, order, work, _is_admin(auth))
    if side == "expert" and auth.user.expert_status != "approved":
        raise ApiError(403, "not_approved", "Your expert account isn’t approved yet.")
    await apply_patch(db, order, work, side, auth.user, body)
    return await view(db, await get_order(db, order.id), await load_work(db, order.id), side)
