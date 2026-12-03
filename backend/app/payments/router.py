"""Confirming payments: the checkout handler (/verify) and Razorpay's server-to-server webhook."""

import hashlib
import json
import logging
from typing import Any

from fastapi import APIRouter, Request
from pydantic import Field
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.models import User
from app.billing.checkout import send_org_receipt
from app.core.config import get_settings
from app.core.db import DB, PAYMENTS, USERS, WEBHOOK_EVENTS
from app.core.email import Mailer, MailerDep, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.squad import on_paid as squad_paid
from app.me.squad import on_refund as squad_refund
from app.orders import emails
from app.orders.models import Order
from app.orders.schemas import OrderOut
from app.orders.service import PAYABLE, get_order, mark_paid, order_view
from app.payments.models import Payment, WebhookEvent
from app.payments.razorpay import RazorpayError, get_razorpay, payment_signature_ok, webhook_signature_ok
from app.refunds.service import on_refund_webhook

router = APIRouter(prefix="/api/payments", tags=["payments"])
log = logging.getLogger("nm7.payments")


class VerifyIn(CamelModel):
    # Razorpay's checkout handler gives snake_case keys; camelCase works too.
    razorpay_order_id: str = Field(max_length=40)
    razorpay_payment_id: str = Field(max_length=40)
    razorpay_signature: str = Field(max_length=128)


def _secret(name: str) -> str:
    value = getattr(get_settings(), name)
    if not value:
        raise ApiError(503, "payments_unavailable", "Payments aren’t switched on yet.")
    return value


async def _payment_for_razorpay_order(db: AsyncDatabase, razorpay_order_id: str) -> tuple[Payment, Order] | None:
    payment = Payment.load(await db[PAYMENTS].find_one({"razorpay_order_id": razorpay_order_id}))
    if payment is None or payment.order_id is None:
        return None
    order = await get_order(db, payment.order_id)
    return (payment, order) if order else None


async def _send_receipt(db: AsyncDatabase, mailer: Mailer, order: Order) -> None:
    if order.kind == "org":
        await send_org_receipt(db, mailer, order)
        return
    user = User.load(await db[USERS].find_one({"_id": order.customer_id}))
    if user:
        await send_safely(mailer, await receipt_with_invoice(db, user, order))


async def receipt_with_invoice(db: AsyncDatabase, user: User, order: Order):
    """The receipt email with the order's GST invoice attached (PDF), when it has one."""
    from app.billing.invoices import file_name, pdf_of
    from app.payments.customer_invoice import invoice_for

    msg = emails.payment_receipt(user.email, user.name, order)
    doc = await invoice_for(db, order.id)
    if doc:
        try:
            msg.attachments.append((file_name(doc), "application/pdf", await pdf_of(db, doc)))
        except Exception:  # the email still goes; the invoice stays downloadable from My orders
            log.exception("invoice PDF for %s", order.id)
    return msg


PAYMENT_OK = ("authorized", "captured")


async def _check_with_razorpay(db: AsyncDatabase, order: Order, razorpay_order_id: str, payment_id: str) -> dict:
    """The checkout signature only proves the ids came from Razorpay; the payment itself is checked there: it must
    be authorized or captured, for this order, for the order's amount in rupees. 409 on a mismatch (the order stays
    unpaid), 503 when Razorpay can't be reached (the webhook completes the order on its own)."""
    try:
        p = await get_razorpay().fetch_payment(payment_id)
    except RazorpayError as e:
        log.warning("Could not fetch payment %s (order %s): %s", payment_id, order.id, e)
        raise ApiError(
            503,
            "payments_unavailable",
            "We couldn’t confirm the payment just now. It will be confirmed automatically in a few minutes.",
        ) from None
    problems = {
        "status": p.get("status") not in PAYMENT_OK,
        "amount": int(p.get("amount") or 0) != order.amount,
        "currency": (p.get("currency") or "") != "INR",
        "order": p.get("order_id") != razorpay_order_id,
    }
    if any(problems.values()):
        what = ", ".join(k for k, bad in problems.items() if bad)
        log.warning("Payment %s doesn't match order %s (%s)", payment_id, order.id, what)
        data = {"payment_id": payment_id, "mismatch": what, "status": p.get("status"), "amount": p.get("amount")}
        await audit(db, None, "payment.mismatch", target=order.id, data=data)
        raise ApiError(
            409,
            "payment_mismatch",
            "This payment doesn’t match the order. If money left your account, "
            "it will be confirmed automatically or refunded.",
        )
    return p


@router.post("/verify")
async def verify_payment(body: VerifyIn, auth: CustomerAuth, db: DB, mailer: MailerDep) -> OrderOut:
    found = await _payment_for_razorpay_order(db, body.razorpay_order_id)
    if found is None or found[1].customer_id != auth.user.id:
        raise ApiError(404, "not_found", "We couldn’t find that payment.")
    payment, order = found
    if order.kind == "org":
        # An organization's plan turns on only from Razorpay's verified webhook (never from the browser): the
        # checkout page just waits for it (GET /api/org/{org_id}/billing shows the order once it is paid).
        return await order_view(db, order)
    secret = _secret("razorpay_key_secret")
    if not payment_signature_ok(body.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature, secret):
        log.warning("Bad payment signature for %s (order %s)", body.razorpay_payment_id, order.id)
        raise ApiError(
            400,
            "invalid_signature",
            "We couldn’t confirm this payment. If money left your account, "
            "it will be confirmed automatically or refunded.",
        )
    first, p = False, None
    if not (payment.status == "captured" and payment.razorpay_payment_id == body.razorpay_payment_id):
        # (else the webhook got here first and already checked the payment)
        p = await _check_with_razorpay(db, order, body.razorpay_order_id, body.razorpay_payment_id)
        order, first = await mark_paid(db, payment.id, body.razorpay_payment_id, p.get("method"), raw=p)
    if first:
        await _send_receipt(db, mailer, order)
        await squad_paid(db, order, p)  # an invited friend's first paid plan: the Auto Apply bonus for both
    return await order_view(db, await get_order(db, order.id))


# ---------- webhook ----------


def _entity(event: dict[str, Any], name: str) -> dict[str, Any]:
    return ((event.get("payload") or {}).get(name) or {}).get("entity") or {}


async def _on_payment_captured(db: AsyncDatabase, event: dict[str, Any]) -> Order | None:
    p = _entity(event, "payment")
    if not p.get("id"):
        return None
    found = await _payment_for_razorpay_order(db, p.get("order_id") or "")
    if found is None:
        link = await _link_payment(db, (p.get("notes") or {}).get("order_id"))
        if link is not None:  # a proforma's payment link (Razorpay copies the link's notes to the payment)
            return await _pay_by_link(db, link, p)
        # Money with no order of ours (e.g. paid through a link) — keep it so admins can match or refund it.
        orphan = Payment(
            order_id=None,
            razorpay_order_id=p.get("order_id"),
            razorpay_payment_id=p["id"],
            amount=int(p.get("amount") or 0),
            currency=p.get("currency") or "INR",
            status="captured",
            method=p.get("method"),
            captured_at=now(),
            raw={"payment": p},
            error="Paid, but no matching order",
        )
        try:
            await db[PAYMENTS].insert_one(orphan.to_mongo())
        except DuplicateKeyError:
            pass  # already recorded
        return None
    payment, order = found
    if int(p.get("amount") or 0) != payment.amount:
        await db[PAYMENTS].update_one(
            {"_id": payment.id},
            {"$set": {"error": f"Amount mismatch: Razorpay {p.get('amount')} vs order {payment.amount}"}},
        )
        await audit(db, None, "payment.amount_mismatch", target=order.id, data={"payment_id": p["id"]})
        return None
    order, first = await mark_paid(db, payment.id, p["id"], p.get("method"), raw=p)
    return order if first else None


async def _link_payment(db: AsyncDatabase, order_id: str | None, link_id: str | None = None) -> Payment | None:
    if link_id:
        q: dict[str, Any] = {"razorpay_link_id": link_id}
    elif order_id:
        q = {"order_id": order_id, "razorpay_link_id": {"$type": "string"}}
    else:
        return None
    return Payment.load(await db[PAYMENTS].find_one(q))


async def _pay_by_link(db: AsyncDatabase, payment: Payment, p: dict[str, Any]) -> Order | None:
    """A payment link (sent with a proforma) was paid: the same checks and mark_paid() as a checkout payment."""
    order = await get_order(db, payment.order_id)
    if order is None:
        return None
    # payment.captured may have arrived first and kept it as money without an order: it is this order's
    await db[PAYMENTS].update_one(
        {"razorpay_payment_id": p["id"], "order_id": None},
        {"$set": {"order_id_matched": order.id, "error": f"Matched to payment link of {order.id}"},
         "$unset": {"razorpay_payment_id": "", "razorpay_order_id": ""}},
    )  # fmt: skip
    if int(p.get("amount") or 0) != payment.amount:
        await db[PAYMENTS].update_one(
            {"_id": payment.id},
            {"$set": {"error": f"Amount mismatch: Razorpay {p.get('amount')} vs order {payment.amount}"}},
        )
        await audit(db, None, "payment.amount_mismatch", target=order.id, data={"payment_id": p["id"]})
        return None
    if order.status not in PAYABLE and payment.status != "captured":  # already paid another way (offline)
        await db[PAYMENTS].update_one(
            {"_id": payment.id},
            {"$set": {"error": "Paid after the order was already paid — refund this payment", "raw.payment": p}},
        )
        await audit(db, None, "payment.duplicate", target=order.id, data={"payment_id": p["id"]})
        return None
    if p.get("order_id"):
        await db[PAYMENTS].update_one(
            {"_id": payment.id, "razorpay_order_id": None}, {"$set": {"razorpay_order_id": p["order_id"]}}
        )
    order, first = await mark_paid(db, payment.id, p["id"], p.get("method"), raw=p)
    return order if first else None


async def _on_link_paid(db: AsyncDatabase, event: dict[str, Any]) -> Order | None:
    link, p = _entity(event, "payment_link"), _entity(event, "payment")
    if not link.get("id") or not p.get("id"):
        return None
    payment = await _link_payment(db, None, link["id"])
    if payment is None or payment.order_id is None:
        return None
    return await _pay_by_link(db, payment, p)


async def _on_payment_failed(db: AsyncDatabase, event: dict[str, Any]) -> None:
    p = _entity(event, "payment")
    # Only while unpaid: the customer can try again on the same Razorpay order.
    await db[PAYMENTS].update_one(
        {"razorpay_order_id": p.get("order_id") or "-", "order_id": {"$ne": None}, "status": "created"},
        [
            {
                "$set": {
                    "status": "failed",
                    "method": {"$ifNull": [p.get("method"), "$method"]},
                    "error": (p.get("error_description") or "Payment failed")[:300],
                    "raw.failed": {"$literal": p},
                    "updated_at": now(),
                }
            }
        ],
    )


async def handle_event(db: AsyncDatabase, event: dict[str, Any]) -> Order | None:
    """Returns an order that just became paid (to email the receipt), if any."""
    kind = event.get("event")
    if kind in ("payment.captured", "order.paid", "payment_link.paid"):
        paid = await (_on_link_paid if kind == "payment_link.paid" else _on_payment_captured)(db, event)
        if paid:  # an invited friend's first paid plan: the Auto Apply bonus for both (app/me/squad.py)
            await squad_paid(db, paid, _entity(event, "payment"))
        return paid
    if kind == "payment.failed":
        await _on_payment_failed(db, event)
    elif kind in ("refund.processed", "refund.failed"):
        await on_refund_webhook(db, event)
        refund = _entity(event, "refund")
        if kind == "refund.processed" and refund.get("payment_id"):  # squad rewards from that payment go back
            await squad_refund(db, razorpay_payment_id=refund["payment_id"])
    return None


@router.post("/webhook")
async def razorpay_webhook(request: Request, db: DB, mailer: MailerDep) -> dict[str, bool]:
    secret = _secret("razorpay_webhook_secret")
    body = await request.body()
    if not webhook_signature_ok(body, request.headers.get("x-razorpay-signature", ""), secret):
        raise ApiError(400, "invalid_signature", "Bad signature.")
    try:
        event = json.loads(body)
    except ValueError:
        event = None
    if not isinstance(event, dict):
        raise ApiError(400, "bad_payload", "The body isn’t a JSON object.")
    event_id = request.headers.get("x-razorpay-event-id") or "sha256:" + hashlib.sha256(body).hexdigest()

    try:
        await db[WEBHOOK_EVENTS].insert_one(
            WebhookEvent(_id=event_id, type=str(event.get("event"))[:60], payload=event).to_mongo()
        )
    except DuplicateKeyError:
        seen = await db[WEBHOOK_EVENTS].find_one({"_id": event_id}, projection={"processed_at": 1})
        if seen and seen.get("processed_at"):
            return {"ok": True, "duplicate": True}
        # Seen but not finished (an earlier try failed): handle it again; every step is safe to repeat.

    paid = await handle_event(db, event)
    await db[WEBHOOK_EVENTS].update_one({"_id": event_id}, {"$set": {"processed_at": now()}})
    if paid:
        await _send_receipt(db, mailer, paid)
    return {"ok": True}
