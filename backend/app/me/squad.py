"""Squad invites: a job seeker invites friends on WhatsApp with a ready message (college batch, old team, general).

Behind its own switch, Admin → Settings → Squad invites (OFF by default; one document in `settings`, _id "squad").

  - The invite is a wa.me share link with the message already typed (https://wa.me/?text=…): the person picks the
    friend in WhatsApp themselves. No WhatsApp API, no contact upload, and we never see or store the friend's number.
    The message carries the person's referral link (nm7.si/?ref=CODE), the same code as Help & referral, so a friend
    who signs up from it is `referred_by` the inviter as before.
  - Each tap on "Send on WhatsApp" is counted (per person per IST day, counts only; kept KEEP_DAYS) for Admin and the
    Daily report's "invites per active user" (invites_between below).
  - When an invited friend sends their FIRST application (on Nm7, by email, or a one-tap kit / company site marked
    Applied in the tracker), both get one free expert resume review: a personal free code for the Expert rewrite
    (app/coupons, kind "user": only that account can use it, once, within CODE_DAYS). Once per friend, ever (the
    credit's _id is the friend). An inviter gets at most `monthly_cap` a month; the friend still gets theirs.
  - Fraud guards, reusing the referral checks (app/me/rewards.py): a sign-up from the inviter's device or network or
    with a throwaway email, a friend who signed in from the inviter's network, or a phone number that is the inviter's
    or already earned a credit: no codes are given and the credit waits as "flagged" for Admin, who can give it
    anyway. Nothing is banned or blocked automatically.

  GET  /api/me/squad                       on / off, the referral link, invites sent, the codes earned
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
from app.core.db import COUPONS, DB, SESSIONS, SETTINGS, SQUAD_CREDITS, SQUAD_INVITES, USERS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.testusers import is_test_user
from app.core.time import IST, now
from app.coupons.service import personal_free_code
from app.me.rewards import disposable
from app.me.service import ms, referral_code

log = logging.getLogger("nm7.squad")

router = APIRouter(prefix="/api/me/squad", tags=["squad"])
admin = APIRouter(prefix="/api/admin/squad", tags=["admin"])

DOC = "squad"
DEFAULTS = {"on": False, "monthly_cap": 10}
TEMPLATES = ("college", "team", "general")
ITEM = "expert"  # the expert resume review (Expert rewrite, app/orders/pricing.py)
CODE_DAYS = 90  # a free review code works this long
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


# ---------- the credit on a friend's first application ----------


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
        if phone == inviter.get("phone"):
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
    """Make the two codes for a credit (the inviter's only while under the monthly cap)."""
    s = await settings(db)
    note = "Squad invite: free expert resume review"
    friend_code = await personal_free_code(db, row["_id"], ITEM, prefix="SQUAD", days=CODE_DAYS, note=note, by=by)
    given = await db[SQUAD_CREDITS].count_documents(
        {"inviter_id": row["inviter_id"], "month": row["month"], "inviter_code": {"$ne": None}}
    )
    inviter_code = None
    if given < int(s["monthly_cap"]):
        inviter_code = await personal_free_code(
            db, row["inviter_id"], ITEM, prefix="SQUAD", days=CODE_DAYS, note=note, by=by
        )
    change = {
        "status": "granted" if inviter_code else "capped",
        "friend_code": friend_code,
        "inviter_code": inviter_code,
        "granted_at": now(),
        "granted_by": by,
    }
    await db[SQUAD_CREDITS].update_one({"_id": row["_id"]}, {"$set": change})
    await audit(db, by if by != "system" else row["_id"], "squad.credit_given", target=row["_id"],
                data={"inviter": row["inviter_id"], "inviterCode": bool(inviter_code)})  # fmt: skip
    return {**row, **change}


async def on_application(db: AsyncDatabase, user_id: str) -> None:
    """The person just sent an application. If it is an invited friend's first one, give the free reviews. Never
    raises: an application never fails because of this."""
    try:
        await _on_application(db, user_id)
    except Exception:  # noqa: BLE001
        log.exception("squad credit failed for %s", user_id)


async def _on_application(db: AsyncDatabase, user_id: str) -> None:
    fields = {"referred_by": 1, "ref_flags": 1, "email": 1, "phone": 1, "demo": 1, "disabled_at": 1}
    friend = await db[USERS].find_one({"_id": user_id, "referred_by": {"$ne": None}}, fields)
    if not friend or friend.get("demo") or is_test_user(user_id):
        return
    if await db[SQUAD_CREDITS].find_one({"_id": user_id}, {"_id": 1}):
        return  # once per friend, ever
    if not (await settings(db))["on"]:
        return
    inviter = await db[USERS].find_one({"_id": friend["referred_by"]}, {"phone": 1, "demo": 1, "disabled_at": 1})
    if not inviter or inviter.get("demo") or inviter.get("disabled_at"):
        return
    t = now()
    flags = await _flags(db, friend, inviter)
    row = {
        "_id": user_id,
        "inviter_id": inviter["_id"],
        "at": t,
        "month": month_of(t),
        "status": "flagged" if flags else "pending",
        "flags": flags,
        "friend_code": None,
        "inviter_code": None,
    }
    try:
        await db[SQUAD_CREDITS].insert_one(row)
    except DuplicateKeyError:
        return  # another request a moment ago
    if flags:
        await audit(
            db, user_id, "squad.credit_flagged", target=user_id, data={"inviter": inviter["_id"], "flags": flags}
        )
        return
    await _give(db, row)


# ---------- the person ----------


async def _code_view(db: AsyncDatabase, code: str | None) -> dict[str, Any] | None:
    if not code:
        return None
    c = await db[COUPONS].find_one({"_id": code}, {"uses": 1, "valid_until": 1}) or {}
    return {"code": code, "used": int(c.get("uses") or 0) > 0, "until": ms(c.get("valid_until"))}


@router.get("")
async def my_squad(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    s = await settings(db)
    if not s["on"]:
        return {"on": False}
    uid = auth.user.id
    codes = []
    mine = await db[SQUAD_CREDITS].find_one({"_id": uid})
    if mine and (v := await _code_view(db, mine.get("friend_code"))):
        codes.append({**v, "why": "joined"})
    async for r in db[SQUAD_CREDITS].find({"inviter_id": uid, "inviter_code": {"$ne": None}}).sort("at", -1).limit(50):
        if v := await _code_view(db, r["inviter_code"]):
            codes.append({**v, "why": "friend"})
    friends = await db[USERS].count_documents({"referred_by": uid})
    return {
        "on": True,
        "code": await referral_code(db, auth.user),
        "sent": await invites_by(db, uid),
        "friendsJoined": friends,
        "codes": codes,
        "monthlyCap": int(s["monthly_cap"]),
    }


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
    by_status = {r["_id"]: r["n"] async for r in await db[SQUAD_CREDITS].aggregate(
        [{"$group": {"_id": "$status", "n": {"$sum": 1}}}])}  # fmt: skip
    codes = await db[SQUAD_CREDITS].count_documents({"friend_code": {"$ne": None}}) + await db[
        SQUAD_CREDITS
    ].count_documents({"inviter_code": {"$ne": None}})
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
                "friendCode": r.get("friend_code"),
                "inviterCode": r.get("inviter_code"),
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
            "codes": codes,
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
    """An admin looked at a flagged credit and gives it (the codes are made now)."""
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
    """Account deletion: the person's invite counts and their own credit go; credits they earned as an inviter stay
    (the friend's side) without pointing to them."""
    n = (await db[SQUAD_INVITES].delete_many({"user_id": user_id})).deleted_count
    n += (await db[SQUAD_CREDITS].delete_many({"_id": user_id})).deleted_count
    await db[SQUAD_CREDITS].update_many({"inviter_id": user_id}, {"$set": {"inviter_id": None}})
    return n
