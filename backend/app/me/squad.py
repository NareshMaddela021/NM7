"""Squad invites: a job seeker invites friends on WhatsApp with a ready message (college batch, old team, general).

Behind its own switch, Admin → Settings → Squad invites (OFF by default; one document in `settings`, _id "squad").

  - The invite is a wa.me share link with the message already typed (https://wa.me/?text=…): the person picks the
    friend in WhatsApp themselves. No WhatsApp API, no contact upload, and we never see or store the friend's number.
    The message carries the person's referral link (nm7.si/?ref=CODE), the same code as Help & referral, so a friend
    who signs up from it is `referred_by` the inviter as before.
  - Each tap on "Send on WhatsApp" is counted (per person per IST day, counts only; kept KEEP_DAYS) for Admin and the
    Daily report's "invites per active user" (invites_between and funnel below: invited / joined / purchased - reward
    given / taken back on a refund).
  - Nothing is given for a sign-up alone. When an invited friend's FIRST paid plan payment succeeds through Razorpay
    (the checkout /verify or the payment.captured / order.paid / payment_link.paid webhook, whichever comes first),
    both get BONUS_DAYS days of EXTRA_A_DAY extra Auto Apply applications a day on top of their own daily limit (the
    Auto Apply sending limit: app/autoapply engine, items and v2engine call extra_today). Once per friend, ever (the
    credit's _id is the friend). An inviter gets at most `monthly_cap` rewards a month; the friend still gets theirs.
    Organization orders, add-on orders and WhatsApp (manual) payments never count.
  - Bonus days line up back to back: never more than +EXTRA_A_DAY on a day; a new reward while one is running starts
    when the running one ends. Each reward is its own record (start, end) in squad_bonuses.
  - A refund of that payment (refund.processed webhook, or a refund Razorpay processes at once) takes both rewards
    back: the records end now (revoked_at), the credit becomes "refunded" and it is written to the audit log. Bonus
    days queued after it keep their own dates.
  - Fraud guards, reusing the referral checks (app/me/rewards.py): a sign-up from the inviter's device or network or
    with a throwaway email, a friend who signed in from the inviter's network, the inviter's phone (account phone or
    the phone typed at checkout), a phone that already earned a reward, or the inviter's own UPI ID, saved card token
    or card (last 4 digits + network + issuer) on the payment: nothing is given and the credit waits as "flagged" for
    Admin, who can give it anyway. Nothing is banned or blocked automatically.
  - While Razorpay keys are not set there are no payments, so no rewards; nothing else changes.

  GET  /api/me/squad                       on / off, the referral link, invites sent, each friend's status, the bonus
  POST /api/me/squad/invites {template}    one invite sent (counted)
  GET  /api/admin/squad                    the switch, counts and the latest credits
  PUT  /api/admin/squad {on, monthlyCap}
  POST /api/admin/squad/{friend_id}/grant  give a flagged credit anyway
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.core.db import (
    DB,
    ORDERS,
    PAYMENTS,
    SESSIONS,
    SETTINGS,
    SQUAD_BONUSES,
    SQUAD_CREDITS,
    SQUAD_INVITES,
    USERS,
)
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.testusers import is_test_user
from app.core.time import IST, now
from app.me.rewards import disposable
from app.me.service import ms, referral_code

log = logging.getLogger("nm7.squad")

router = APIRouter(prefix="/api/me/squad", tags=["squad"])
admin = APIRouter(prefix="/api/admin/squad", tags=["admin"])

DOC = "squad"
DEFAULTS = {"on": False, "monthly_cap": 10}
TEMPLATES = ("college", "team", "general")
EXTRA_A_DAY = 5  # extra Auto Apply applications a day while a bonus runs
BONUS_DAYS = 7  # one reward = this many days of the bonus
BONUS_KEEP_DAYS = 90  # a bonus record is deleted this long after it ends (TTL index on expires_at)
KEEP_DAYS = 400  # invite counts are deleted after this (TTL index on expires_at)
MAX_COUNTED_A_DAY = 50  # taps beyond this in a day are not counted (the link still opens)


async def settings(db: AsyncDatabase) -> dict[str, Any]:
    stored = await db[SETTINGS].find_one({"_id": DOC}) or {}
    return {k: stored.get(k, v) for k, v in DEFAULTS.items()}


def day_of(t: datetime) -> str:
    return t.astimezone(IST).date().isoformat()


def month_of(t: datetime) -> str:
    return t.astimezone(IST).strftime("%Y-%m")


# ---------- counting invites ----------


async def record_invite(db: AsyncDatabase, user_id: str, template: str) -> int:
    """One invite sent today; returns today's count for this person."""
    t = now()
    day = day_of(t)
    try:
        doc = await db[SQUAD_INVITES].find_one_and_update(
            {"_id": f"{user_id}:{day}", "n": {"$lt": MAX_COUNTED_A_DAY}},
            {
                "$inc": {"n": 1, f"by.{template}": 1},
                "$set": {"last_at": t},
                "$setOnInsert": {"user_id": user_id, "day": day, "expires_at": t + timedelta(days=KEEP_DAYS)},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:  # today's limit is reached: this one isn't counted
        return MAX_COUNTED_A_DAY
    return int(doc["n"])


async def invites_by(db: AsyncDatabase, user_id: str) -> int:
    """Every invite this person has sent (within KEEP_DAYS)."""
    pipeline = [{"$match": {"user_id": user_id}}, {"$group": {"_id": None, "n": {"$sum": "$n"}}}]
    got = await (await db[SQUAD_INVITES].aggregate(pipeline)).to_list(1)
    return int(got[0]["n"]) if got else 0


async def invites_between(db: AsyncDatabase, day_from: str, day_to: str) -> dict[str, int]:
    """Invites sent on IST days day_from..day_to (inclusive, "YYYY-MM-DD") and how many people sent them. For the
    Daily report's "invites per active user": invites / active users of the same days."""
    pipeline = [
        {"$match": {"day": {"$gte": day_from, "$lte": day_to}}},
        {"$group": {"_id": "$user_id", "n": {"$sum": "$n"}}},
        {"$group": {"_id": None, "invites": {"$sum": "$n"}, "senders": {"$sum": 1}}},
    ]
    got = await (await db[SQUAD_INVITES].aggregate(pipeline)).to_list(1)
    return (
        {"invites": int(got[0]["invites"]), "senders": int(got[0]["senders"])} if got else {"invites": 0, "senders": 0}
    )


REWARD_GIVEN = ("granted", "capped")  # capped: the friend got theirs, the inviter was at the monthly cap
CHECKING = ("flagged", "pending")


async def credit_counts(db: AsyncDatabase, match: dict[str, Any] | None = None) -> dict[str, int]:
    """{status: n} of the reward records matching `match` (all of them by default)."""
    pipeline = [{"$match": match or {}}, {"$group": {"_id": "$status", "n": {"$sum": 1}}}]
    return {r["_id"]: int(r["n"]) async for r in await db[SQUAD_CREDITS].aggregate(pipeline)}


async def funnel(
    db: AsyncDatabase, since: datetime, until: datetime | None = None, people: dict[str, Any] | None = None
) -> dict[str, int]:
    """The squad invite funnel for a window (for the Daily report):
    invited: invites sent on WhatsApp on the IST days since..until, and senders: how many people sent them;
    joined: friends who signed up with someone's invite link in the window (`people`: an extra filter on the friend,
            e.g. the setup funnel's PEOPLE rule that leaves demo and test accounts out);
    purchased: invited friends whose first paid plan payment came in the window (each is a reward record);
    rewardGiven: of those, the ones whose reward was given and still stands; checking: waiting for an Admin look
            (flagged); takenBack: rewards taken back because of a refund processed in the window."""
    until = until or now()
    sent = await invites_between(db, day_of(since), day_of(until))
    joined = await db[USERS].count_documents(
        {**(people or {}), "created_at": {"$gte": since, "$lte": until}, "referred_by": {"$type": "string"}}
    )
    window = {"$gte": since, "$lte": until}
    by_status = await credit_counts(db, {"at": window})
    taken_back = await db[SQUAD_CREDITS].count_documents({"status": "refunded", "refunded_at": window})
    return {
        "invited": sent["invites"],
        "senders": sent["senders"],
        "joined": joined,
        "purchased": sum(by_status.values()),
        "rewardGiven": sum(by_status.get(k, 0) for k in REWARD_GIVEN),
        "checking": sum(by_status.get(k, 0) for k in CHECKING),
        "takenBack": taken_back,
    }


# ---------- the Auto Apply bonus ----------


async def _bonus_rows(db: AsyncDatabase, user_id: str, t: datetime) -> list[dict[str, Any]]:
    q = {"user_id": user_id, "revoked_at": None, "ends_at": {"$gt": t}}
    return await db[SQUAD_BONUSES].find(q).sort("starts_at", 1).to_list(200)


async def active_bonus(db: AsyncDatabase, user_id: str, t: datetime | None = None) -> dict[str, Any] | None:
    """{extra, until} while a bonus runs now (until = the end of the back-to-back run), else None."""
    t = t or now()
    rows = await _bonus_rows(db, user_id, t)
    if not rows or rows[0]["starts_at"] > t:
        return None
    until = rows[0]["ends_at"]
    for r in rows[1:]:
        if r["starts_at"] > until:
            break
        until = max(until, r["ends_at"])
    return {"extra": EXTRA_A_DAY, "until": until}


async def extra_today(db: AsyncDatabase, user_id: str, t: datetime | None = None) -> int:
    """Extra Auto Apply applications allowed today on top of the person's daily limit (0 or EXTRA_A_DAY)."""
    return EXTRA_A_DAY if await active_bonus(db, user_id, t) else 0


async def _add_bonus(db: AsyncDatabase, user_id: str, credit_id: str, why: str, by: str) -> str:
    """BONUS_DAYS more days of the bonus, starting now or when the bonus already lined up ends."""
    t = now()
    rows = await _bonus_rows(db, user_id, t)
    start = max([t, *(r["ends_at"] for r in rows)])
    end = start + timedelta(days=BONUS_DAYS)
    doc = {
        "_id": f"{credit_id}:{why}",
        "user_id": user_id,
        "credit_id": credit_id,
        "why": why,  # "joined" (the friend) or "friend" (the inviter)
        "extra": EXTRA_A_DAY,
        "starts_at": start,
        "ends_at": end,
        "revoked_at": None,
        "created_at": t,
        "created_by": by,
        "expires_at": end + timedelta(days=BONUS_KEEP_DAYS),
    }
    try:
        await db[SQUAD_BONUSES].insert_one(doc)
    except DuplicateKeyError:
        pass  # already given (a retried webhook)
    return doc["_id"]


# ---------- the reward on a friend's first paid plan payment ----------


def _digits(phone: str | None) -> str:
    d = "".join(ch for ch in str(phone or "") if ch.isdigit())
    return d[-10:] if len(d) >= 10 else ""


def _instruments(p: dict[str, Any] | None) -> dict[str, set[str]]:
    """What a Razorpay payment entity tells us about how it was paid (whatever is there)."""
    p = p or {}
    card = p.get("card") if isinstance(p.get("card"), dict) else {}
    out: dict[str, set[str]] = {"phone": set(), "upi": set(), "card": set()}
    if ph := _digits(p.get("contact")):
        out["phone"].add(ph)
    if vpa := str(p.get("vpa") or (p.get("upi") or {}).get("vpa") or "").strip().lower():
        out["upi"].add(vpa)
    for tok in (p.get("token_id"), card.get("token_iin")):
        if tok:
            out["card"].add(f"token:{tok}")
    if card.get("last4"):
        out["card"].add(f"card:{card.get('last4')}:{card.get('network') or ''}:{card.get('issuer') or ''}")
    return out


async def _payment_flags(db: AsyncDatabase, inviter: dict[str, Any], p: dict[str, Any] | None) -> list[str]:
    """The friend's payment against the inviter's phone and the inviter's own Razorpay payments."""
    mine = _instruments(p)
    theirs: dict[str, set[str]] = {"phone": set(), "upi": set(), "card": set()}
    if ph := _digits(inviter.get("phone")):
        theirs["phone"].add(ph)
    order_ids = [o["_id"] async for o in db[ORDERS].find({"customer_id": inviter["_id"]}, {"_id": 1}).limit(200)]
    if order_ids:
        q = {"order_id": {"$in": order_ids}, "status": {"$in": ["captured", "refunded"]}}
        async for pay in db[PAYMENTS].find(q, {"raw.payment": 1}).limit(200):
            for k, v in _instruments((pay.get("raw") or {}).get("payment")).items():
                theirs[k] |= v
    flags = []
    if mine["phone"] & theirs["phone"]:
        flags.append("same_phone")
    if mine["upi"] & theirs["upi"]:
        flags.append("same_upi")
    if mine["card"] & theirs["card"]:
        flags.append("same_card")
    return flags


async def _flags(db: AsyncDatabase, friend: dict[str, Any], inviter: dict[str, Any]) -> list[str]:
    """Why this friend's credit needs an admin look ([] = give it). The sign-up checks come from rewards.py."""
    flags = list(friend.get("ref_flags") or [])
    if disposable(friend.get("email") or "") and "disposable_email" not in flags:
        flags.append("disposable_email")
    ips = [s["ip"] async for s in db[SESSIONS].find({"user_id": inviter["_id"], "ip": {"$ne": None}}, {"ip": 1})]
    if ips and not {"same_device", "same_network"} & set(flags):
        if await db[SESSIONS].find_one({"user_id": friend["_id"], "ip": {"$in": ips}}, {"_id": 1}):
            flags.append("same_network")
    phone = friend.get("phone")
    if phone:
        if _digits(phone) and _digits(phone) == _digits(inviter.get("phone")):
            flags.append("same_phone")
        else:
            others = [
                u["_id"] async for u in db[USERS].find({"phone": phone, "_id": {"$ne": friend["_id"]}}, {"_id": 1})
            ]
            used = others and await db[SQUAD_CREDITS].find_one(
                {"$or": [{"_id": {"$in": others}}, {"inviter_id": {"$in": others}}]}, {"_id": 1}
            )
            if used:
                flags.append("phone_used")
    return flags


async def _give(db: AsyncDatabase, row: dict[str, Any], by: str = "system") -> dict[str, Any]:
    """Give the two bonuses for a credit (the inviter's only while under the monthly cap)."""
    s = await settings(db)
    friend_bonus = await _add_bonus(db, row["_id"], row["_id"], "joined", by)
    given = await db[SQUAD_CREDITS].count_documents(
        {"inviter_id": row["inviter_id"], "month": row["month"], "inviter_bonus": {"$ne": None}}
    )
    inviter_bonus = None
    if row.get("inviter_id") and given < int(s["monthly_cap"]):
        inviter_bonus = await _add_bonus(db, row["inviter_id"], row["_id"], "friend", by)
    change = {
        "status": "granted" if inviter_bonus else "capped",
        "friend_bonus": friend_bonus,
        "inviter_bonus": inviter_bonus,
        "granted_at": now(),
        "granted_by": by,
    }
    await db[SQUAD_CREDITS].update_one({"_id": row["_id"]}, {"$set": change})
    data = {"inviter": row["inviter_id"], "inviterBonus": bool(inviter_bonus), "order": row.get("order_id")}
    await audit(db, by if by != "system" else row["_id"], "squad.reward_given", target=row["_id"], data=data)
    return {**row, **change}


async def on_paid(db: AsyncDatabase, order: Any, payment: dict[str, Any] | None) -> None:
    """An order was just paid through Razorpay (`payment` is Razorpay's payment entity). If it is an invited
    friend's first paid plan, give both the Auto Apply bonus. Never raises: a payment never fails because of this."""
    try:
        await _on_paid(db, order, payment or {})
    except Exception:  # noqa: BLE001
        log.exception("squad reward failed for order %s", getattr(order, "id", None))


async def _on_paid(db: AsyncDatabase, order: Any, payment: dict[str, Any]) -> None:
    if getattr(order, "kind", None) != "customer" or not getattr(order, "customer_id", None):
        return  # organization plans and add-ons never count
    uid = order.customer_id
    fields = {"referred_by": 1, "ref_flags": 1, "email": 1, "phone": 1, "demo": 1, "disabled_at": 1,
              "email_verified_at": 1}  # fmt: skip
    friend = await db[USERS].find_one({"_id": uid, "referred_by": {"$ne": None}}, fields)
    if not friend or friend.get("demo") or is_test_user(uid) or not friend.get("email_verified_at"):
        return
    if friend["referred_by"] == uid:
        return  # no self-invites
    if await db[SQUAD_CREDITS].find_one({"_id": uid}, {"_id": 1}):
        return  # once per friend, ever
    if not (await settings(db))["on"]:
        return
    earlier = {"customer_id": uid, "kind": "customer", "paid_at": {"$ne": None}, "_id": {"$ne": order.id}}
    if await db[ORDERS].find_one(earlier, {"_id": 1}):
        return  # only the friend's FIRST paid plan counts
    inviter = await db[USERS].find_one({"_id": friend["referred_by"]}, {"phone": 1, "demo": 1, "disabled_at": 1})
    if not inviter or inviter.get("demo") or inviter.get("disabled_at"):
        return
    t = now()
    flags = await _flags(db, friend, inviter)
    flags += [f for f in await _payment_flags(db, inviter, payment) if f not in flags]
    row = {
        "_id": uid,
        "inviter_id": inviter["_id"],
        "at": t,
        "month": month_of(t),
        "status": "flagged" if flags else "pending",
        "flags": flags,
        "order_id": order.id,
        "razorpay_payment_id": payment.get("id"),
        "friend_bonus": None,
        "inviter_bonus": None,
    }
    try:
        await db[SQUAD_CREDITS].insert_one(row)
    except DuplicateKeyError:
        return  # another request a moment ago
    if flags:
        await audit(db, uid, "squad.reward_flagged", target=uid, data={"inviter": inviter["_id"], "flags": flags})
        return
    await _give(db, row)


async def on_refund(db: AsyncDatabase, *, razorpay_payment_id: str | None = None, order_id: str | None = None) -> None:
    """A refund of a payment was processed: if that payment gave squad rewards, take both back. Never raises."""
    try:
        await _on_refund(db, razorpay_payment_id, order_id)
    except Exception:  # noqa: BLE001
        log.exception("squad take-back failed for %s / %s", razorpay_payment_id, order_id)


async def _on_refund(db: AsyncDatabase, razorpay_payment_id: str | None, order_id: str | None) -> None:
    ors = [{"razorpay_payment_id": razorpay_payment_id}] if razorpay_payment_id else []
    ors += [{"order_id": order_id}] if order_id else []
    if not ors:
        return
    t = now()
    row = await db[SQUAD_CREDITS].find_one_and_update(
        {"$or": ors, "status": {"$ne": "refunded"}},
        {"$set": {"status": "refunded", "refunded_at": t}},
        return_document=ReturnDocument.BEFORE,
    )
    if not row:
        return
    ended = await db[SQUAD_BONUSES].update_many(
        {"credit_id": row["_id"], "revoked_at": None}, {"$set": {"revoked_at": t}}
    )
    await audit(db, None, "squad.reward_taken_back", target=row["_id"],
                data={"inviter": row.get("inviter_id"), "was": row.get("status"), "bonuses": ended.modified_count,
                      "order": row.get("order_id")})  # fmt: skip


# ---------- the person ----------


def _status(row: dict[str, Any] | None, me_inviter: bool) -> str:
    """joined · purchased (reward given) · purchased_capped (the friend got theirs, the inviter is at the cap) ·
    checking (flagged: our team looks first) · refunded (reward taken back)."""
    if not row:
        return "joined"
    st = row.get("status")
    if st == "refunded":
        return "refunded"
    if st in ("flagged", "pending"):
        return "checking"
    if st == "capped" and me_inviter:
        return "purchased_capped"
    return "purchased"


@router.get("")
async def my_squad(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    s = await settings(db)
    if not s["on"]:
        return {"on": False}
    uid = auth.user.id
    friends = []
    async for u in db[USERS].find({"referred_by": uid}, {"name": 1, "created_at": 1}).sort("created_at", -1).limit(100):
        row = await db[SQUAD_CREDITS].find_one({"_id": u["_id"]}, {"status": 1})
        first = (u.get("name") or "").split(" ")[0] or "Friend"
        friends.append({"name": first, "joinedAt": ms(u.get("created_at")), "status": _status(row, True)})
    mine = await db[SQUAD_CREDITS].find_one({"_id": uid}, {"status": 1})
    bonus = await active_bonus(db, uid)
    return {
        "on": True,
        "code": await referral_code(db, auth.user),
        "sent": await invites_by(db, uid),
        "friendsJoined": len(friends),
        "friends": friends,
        "mine": _status(mine, False) if mine else None,  # when I joined with a friend's invite
        "bonus": {"extra": bonus["extra"], "until": ms(bonus["until"])} if bonus else None,
        "extraADay": EXTRA_A_DAY,
        "bonusDays": BONUS_DAYS,
        "monthlyCap": int(s["monthly_cap"]),
    }


@router.get("/bonus")
async def my_bonus(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """The Auto Apply page's "+5 a day until 7 Dec" (shown whenever a bonus runs, even if the switch is off now)."""
    bonus = await active_bonus(db, auth.user.id)
    return {"bonus": {"extra": bonus["extra"], "until": ms(bonus["until"])} if bonus else None}


class InviteIn(CamelModel):
    template: Literal["college", "team", "general"]


@router.post("/invites", status_code=201)
async def invite_sent(body: InviteIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    if not (await settings(db))["on"]:
        raise ApiError(404, "off", "Squad invites are not on.")
    today = await record_invite(db, auth.user.id, body.template)
    return {"today": today, "sent": await invites_by(db, auth.user.id)}


# ---------- admin ----------


class SquadSettingsIn(CamelModel):
    on: bool
    monthly_cap: int = Field(10, ge=0, le=100)


async def _who(db: AsyncDatabase, uid: str | None) -> dict[str, str]:
    u = await db[USERS].find_one({"_id": uid}, {"name": 1, "email": 1}) if uid else None
    return {"name": (u or {}).get("name", "(deleted)"), "email": (u or {}).get("email", "")}


@admin.get("")
async def overview(db: DB, _: AdminAuth("customers")) -> dict[str, Any]:
    s = await settings(db)
    t = now()
    today = day_of(t)
    month_start = t.astimezone(IST).replace(day=1).date().isoformat()
    by_status = await credit_counts(db)
    bonuses = await db[SQUAD_BONUSES].count_documents({})
    rows = []
    async for r in db[SQUAD_CREDITS].find({}).sort("at", -1).limit(200):
        rows.append(
            {
                "friendId": r["_id"],
                "friend": await _who(db, r["_id"]),
                "inviter": await _who(db, r.get("inviter_id")),
                "at": ms(r["at"]),
                "status": r["status"],
                "flags": r.get("flags") or [],
                "orderId": r.get("order_id"),
                "friendBonus": bool(r.get("friend_bonus")),
                "inviterBonus": bool(r.get("inviter_bonus")),
                "refundedAt": ms(r.get("refunded_at")),
            }
        )
    return {
        "on": s["on"],
        "monthlyCap": s["monthly_cap"],
        "invites": {
            "today": await invites_between(db, today, today),
            "month": await invites_between(db, month_start, today),
            "all": await invites_between(db, "0000-00-00", today),
        },
        "credits": {
            "granted": by_status.get("granted", 0),
            "capped": by_status.get("capped", 0),
            "flagged": by_status.get("flagged", 0),
            "refunded": by_status.get("refunded", 0),
            "bonuses": bonuses,
        },
        "rows": rows,
    }


@admin.put("")
async def save(body: SquadSettingsIn, request: Request, db: DB, auth: AdminAuth("settings")) -> dict[str, Any]:
    before = await settings(db)
    after = {"on": body.on, "monthly_cap": body.monthly_cap}
    await db[SETTINGS].update_one({"_id": DOC}, {"$set": after}, upsert=True)
    await audit(db, auth.user.id, "squad.settings", data={"from": before, "to": after}, ip=client_ip(request))
    return {"on": body.on, "monthlyCap": body.monthly_cap}


@admin.post("/{friend_id}/grant")
async def grant_anyway(friend_id: str, request: Request, db: DB, auth: AdminAuth("customers")) -> dict[str, Any]:
    """An admin looked at a flagged credit and gives it (the bonus days start now)."""
    row = await db[SQUAD_CREDITS].find_one_and_update(
        {"_id": friend_id, "status": "flagged"}, {"$set": {"status": "pending", "reviewed_by": auth.user.id}}
    )
    if not row:
        raise ApiError(404, "not_found", "No flagged credit for this account.")
    done = await _give(db, row, by=auth.user.id)
    await audit(db, auth.user.id, "squad.credit_approved", target=friend_id, ip=client_ip(request))
    return {"status": done["status"]}


# ---------- deleting an account ----------


async def forget_user(db: AsyncDatabase, user_id: str) -> int:
    """Account deletion: the person's invite counts, their own reward record and their bonus days go; credits they
    earned as an inviter stay (the friend's side) without pointing to them."""
    n = (await db[SQUAD_INVITES].delete_many({"user_id": user_id})).deleted_count
    n += (await db[SQUAD_BONUSES].delete_many({"user_id": user_id})).deleted_count
    n += (await db[SQUAD_CREDITS].delete_many({"_id": user_id})).deleted_count
    await db[SQUAD_CREDITS].update_many({"inviter_id": user_id}, {"$set": {"inviter_id": None}})
    return n
