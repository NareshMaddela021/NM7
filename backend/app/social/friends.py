"""Friends in Messages: requests, cards, challenges, reactions and short notes, block and report.

  GET    /api/me/friends                      my friends (with the friend streak and unread count), requests in and
                                              out, people I may know, blocked people, my settings, cards left today
  GET    /api/me/friends/unread               {unread} for the badge
  POST   /api/me/friends/requests {userId}    a friend request (a request back to someone who asked = both accepted)
  POST   /api/me/friends/requests/{uid}/accept
  DELETE /api/me/friends/{uid}                decline, cancel or unfriend (the pair's messages go too)
  GET    /api/me/friends/{uid}/messages       the conversation (latest 100), marked read
  POST   /api/me/friends/{uid}/messages {kind, text?, reaction?, share?, challenge?}
                                              kind: note (at most 200 characters, never a link: the server refuses
                                              anything URL-like, rules.has_link), reaction (fire, clap, muscle), card
                                              (one of my share cards; at most 20 a day, IST), challenge (one of my
                                              challenges). Nothing else: no files, no photos, no other fields.
  POST   /api/me/friends/cards {to: [uid], card: {kind, item?}, note?}
                                              a private card (share after practice, app/social/practice.py) to up to
                                              20 friends at once: one card message each, with a small payload (kind
                                              streak, score or solved, numbers from my own records, a page on nm7 from
                                              rules.CARD_ROUTES) and the optional note (200 characters, no links). It
                                              makes no share record and no public /s/ link. Only accepted friends with
                                              no block either way get it (a pending request gets nothing, and nothing
                                              is kept for later); each friend counts as one of the 20 cards a day.
  POST   /api/me/friends/{uid}/block          ends the friendship; no requests, messages or suggestions either way
  DELETE /api/me/friends/blocks/{uid}         unblock (they are not friends again until both accept)
  POST   /api/me/friends/{uid}/report {reason, note, block}   Admin -> Settings -> Friend reports
  PUT    /api/me/friends/settings {emailNudges, hidden}
                                              emailNudges: an email when friends sent something I haven't read (on by
                                              default, at most one a day, never between 9 PM and 9 AM IST); hidden: not
                                              shown in "People you may know"
  POST   /api/me/challenges {problemId, title?}   a challenge link to a problem I solved (with my time and tests)
  GET    /api/me/challenges/{code}            the challenge and "You vs friend" (time, tests passed)
  POST   /api/me/challenges/{code}/accept     the friend accepts: both are friends now (the link was the maker's yes)
                                              and the friend goes to the problem; their first solve fills "You vs
                                              friend"
  POST   /api/public/friends/stop-nudges {token}   the nudge email's one-click stop
  GET    /api/admin/friend-reports?state=open|done
  POST   /api/admin/friend-reports/{id}/resolve {action: dismiss | done, note}

"People you may know" = members of the same college organization (joined with consent, approved, not left), minus
friends, open requests, blocks either way and people who turned on "hidden". Only the name is shown.

Nudges: app/automation.py calls `send_nudges` (an email per person at most once a day, only with unread messages older
than an hour, never in the quiet hours 21:00 to 09:00 IST, never to someone who turned it off in Messages or by the
email's stop link). WhatsApp: nothing is sent yet (there is no WhatsApp sending for students; `notify_whatsapp` is the
hook, like saved searches).

DPDP: purpose (talk with friends the person chose), in the retention schedule (friendships 2 years after the last
activity, messages 1 year, blocks 5 years, reports 1 year, challenges 6 months), erased with the account on both sides
(app/me/erase.py: every friendship, message, block, report and challenge that names the person) and in "Download my
data". Owner only: every endpoint reads or changes only rows that name the signed-in person.
"""

import logging
from datetime import datetime, timedelta
from html import escape
from typing import Any, Literal

from fastapi import APIRouter, Query, Request
from pydantic import ConfigDict, Field
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.deps import CustomerAuth
from app.auth.models import new_id
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import (
    CODING_PROGRESS,
    DB,
    FRIEND_BLOCKS,
    FRIEND_CHALLENGES,
    FRIEND_MESSAGES,
    FRIEND_REPORTS,
    FRIENDSHIPS,
    SHARE_CARDS,
    SOCIAL_MARKS,
    USERS,
)
from app.core.email import Email, Mailer, send_safely
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.security import keyed_hash, same
from app.core.time import IST, now
from app.me.service import ms, referral_code
from app.seek import points
from app.seek import points_rules as P
from app.social import rules as S
from app.social.shares import college_members, colleges_of, links, problem_path
from app.trust import retention as R

log = logging.getLogger("nm7.friends")

me = APIRouter(prefix="/api/me/friends", tags=["friends"])
challenges = APIRouter(prefix="/api/me/challenges", tags=["friends"])
public = APIRouter(prefix="/api/public/friends", tags=["friends"])
admin = APIRouter(prefix="/api/admin/friend-reports", tags=["admin"])

REQUEST_RULES = [(30, timedelta(days=1))]
MESSAGE_RULES = [(200, timedelta(days=1)), (30, timedelta(minutes=1))]
REPORT_RULES = [(20, timedelta(days=1))]
CHALLENGE_RULES = [(30, timedelta(days=1))]
SUGGESTIONS = 12
NUDGE_EVERY = timedelta(hours=24)
NUDGE_AFTER = timedelta(hours=1)
QUIET_FROM, QUIET_TO = 21, 9  # IST hours: no nudges from 9 PM to 9 AM
CARD_DAY_KEEP = timedelta(days=3)
REASONS = ("spam", "harassment", "inappropriate", "fake", "other")
NOT_FOUND = ApiError(404, "not_found", "We couldn’t find that person.")


async def _erase_messages(db, uid: str) -> int:
    return (await db[FRIEND_MESSAGES].delete_many({"$or": [{"from": uid}, {"to": uid}]})).deleted_count


async def _erase_blocks(db, uid: str) -> int:
    return (await db[FRIEND_BLOCKS].delete_many({"$or": [{"blocker": uid}, {"blocked": uid}]})).deleted_count


async def _erase_reports(db, uid: str) -> int:
    return (await db[FRIEND_REPORTS].delete_many({"$or": [{"from": uid}, {"about": uid}]})).deleted_count


async def _erase_challenges(db, uid: str) -> int:
    await db[FRIEND_CHALLENGES].update_many({"solvers.user_id": uid}, {"$pull": {"solvers": {"user_id": uid}}})
    return (await db[FRIEND_CHALLENGES].delete_many({"user_id": uid})).deleted_count


R.register(
    R.DataType(
        "friendships",
        "Friends (who you are friends with, and requests)",
        730,
        90,
        1095,
        FRIENDSHIPS,
        field="updated_at",
        user_field="users",
        note="Removed 2 years after the last message, or when either of you removes it, or with the account",
    )
)
R.register(
    R.DataType(
        "friend_messages",
        "Messages with friends (cards, challenges, reactions and short notes)",
        365,
        30,
        730,
        FRIEND_MESSAGES,
        erase=_erase_messages,
        note="Deleted 1 year after sending, when the friendship ends, or with either account",
    )
)
R.register(
    R.DataType(
        "friend_blocks",
        "People you blocked",
        1825,
        365,
        1825,
        FRIEND_BLOCKS,
        erase=_erase_blocks,
        note="Until you unblock them or delete your account",
    )
)
R.register(
    R.DataType(
        "friend_reports",
        "Reports about a friend (for our team to check)",
        365,
        90,
        1095,
        FRIEND_REPORTS,
        erase=_erase_reports,
        note="Deleted 1 year after the report, or with either account",
    )
)
R.register(
    R.DataType(
        "friend_challenges",
        "Friend challenges (the problem, your time and tests passed)",
        180,
        30,
        365,
        FRIEND_CHALLENGES,
        erase=_erase_challenges,
        note="Deleted 6 months after the challenge",
    )
)


# ---------- reading ----------


def _user_out(u: dict[str, Any]) -> dict[str, Any]:
    name = (u.get("name") or "").strip() or "Nm7 learner"
    return {"id": u["_id"], "name": name, "initials": S.initials(name)}


async def _users(db, ids) -> dict[str, dict[str, Any]]:
    ids = list(set(ids))
    if not ids:
        return {}
    q = {"_id": {"$in": ids}, "role": "customer", "deleted_at": None, "disabled_at": None}
    return {u["_id"]: _user_out(u) async for u in db[USERS].find(q, {"name": 1})}


async def blocked_between(db, a: str, b: str) -> bool:
    return bool(await db[FRIEND_BLOCKS].find_one({"_id": {"$in": [f"{a}:{b}", f"{b}:{a}"]}}, {"_id": 1}))


async def _blocks(db, uid: str) -> tuple[set[str], set[str]]:
    mine, theirs = set(), set()
    async for b in db[FRIEND_BLOCKS].find({"$or": [{"blocker": uid}, {"blocked": uid}]}):
        (mine if b["blocker"] == uid else theirs).add(b["blocked"] if b["blocker"] == uid else b["blocker"])
    return mine, theirs


async def _active_days(db, uid: str, start: str, end: str) -> set[str]:
    return {d for d, r in (await points.day_rows(db, uid, start, end)).items() if r["count"] > 0}


async def unread_count(db, uid: str) -> int:
    mine, theirs = await _blocks(db, uid)
    q: dict[str, Any] = {"to": uid, "read_at": None}
    if mine | theirs:
        q["from"] = {"$nin": list(mine | theirs)}
    return await db[FRIEND_MESSAGES].count_documents(q)


async def cards_today(db, uid: str) -> int:
    doc = await db[SOCIAL_MARKS].find_one({"_id": S.cards_key(uid, now())}, {"n": 1})
    return int((doc or {}).get("n") or 0)


async def suggestions(db, uid: str, exclude: set[str]) -> list[dict[str, Any]]:
    cols = await colleges_of(db, uid)
    if not cols:
        return []
    ids = [x for x in await college_members(db, [c["_id"] for c in cols]) if x != uid and x not in exclude]
    if not ids:
        return []
    q = {
        "_id": {"$in": ids},
        "role": "customer",
        "deleted_at": None,
        "disabled_at": None,
        "demo": {"$ne": True},
        "friends_hidden": {"$ne": True},
    }
    rows = [_user_out(u) async for u in db[USERS].find(q, {"name": 1}).limit(SUGGESTIONS)]
    return [{**r, "why": "Same college"} for r in rows]


def _settings(u: dict[str, Any]) -> dict[str, bool]:
    return {
        "emailNudges": ((u.get("notify") or {}).get("email") or {}).get("friends", True) is not False
        and not u.get("friends_nudges_off"),
        "hidden": bool(u.get("friends_hidden")),
    }


@me.get("")
async def overview(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    rows = [f async for f in db[FRIENDSHIPS].find({"users": uid})]
    my_blocks, their_blocks = await _blocks(db, uid)
    others = {S.other(f["_id"], uid) for f in rows}
    people = await _users(db, others | my_blocks)
    today = P.ist_day(now())
    start = P.shift(today, -400)
    mine = await _active_days(db, uid, start, today)
    unread = {
        r["_id"]: r["n"]
        async for r in await db[FRIEND_MESSAGES].aggregate(
            [{"$match": {"to": uid, "read_at": None}}, {"$group": {"_id": "$from", "n": {"$sum": 1}}}]
        )
    }
    friends, incoming, outgoing = [], [], []
    for f in sorted(rows, key=lambda x: x.get("updated_at") or x["created_at"], reverse=True):
        o = S.other(f["_id"], uid)
        if o not in people or o in my_blocks or o in their_blocks:
            continue
        p = people[o]
        if f["status"] == "accepted":
            streak = S.friend_streak(mine, await _active_days(db, o, start, today), today)
            friends.append(
                {
                    **p,
                    "since": ms(f.get("accepted_at")),
                    "streak": streak,
                    "unread": unread.get(o, 0),
                    "lastAt": ms(f.get("updated_at")),
                    "last": f.get("last"),
                }
            )
        elif f.get("requested_by") == uid:
            outgoing.append({**p, "at": ms(f["created_at"])})
        else:
            incoming.append({**p, "at": ms(f["created_at"]), "via": f.get("via")})
    u = await db[USERS].find_one({"_id": uid}, {"notify": 1, "friends_hidden": 1, "friends_nudges_off": 1}) or {}
    exclude = others | my_blocks | their_blocks
    return {
        "friends": friends,
        "incoming": incoming,
        "outgoing": outgoing,
        "suggestions": await suggestions(db, uid, exclude),
        "blocked": [people[b] for b in my_blocks if b in people],
        "unread": sum(unread.get(f["id"], 0) for f in friends),
        "settings": _settings(u),
        "cardsLeftToday": max(0, S.CARDS_A_DAY - await cards_today(db, uid)),
        "noteMax": S.NOTE_MAX,
    }


@me.get("/unread")
async def unread(auth: CustomerAuth, db: DB) -> dict[str, int]:
    return {"unread": await unread_count(db, auth.user.id)}


# ---------- requests ----------


def _raise(e: S.FriendError) -> ApiError:
    return ApiError(e.status, e.code, e.message)


async def _target(db, uid: str, other: str) -> dict[str, Any]:
    if other == uid:
        raise ApiError(400, "self", "That’s you.")
    people = await _users(db, [other])
    if other not in people:
        raise NOT_FOUND
    return people[other]


async def _save_pair(db, pair: str, a: str, b: str, step: dict[str, Any], via: str, t: datetime) -> dict[str, Any]:
    upd: dict[str, Any] = {
        "$set": {"status": step["status"], "updated_at": t},
        "$setOnInsert": {"users": sorted([a, b]), "requested_by": step["requested_by"], "via": via, "created_at": t},
    }
    if step["status"] == "accepted":
        upd["$min"] = {"accepted_at": t}  # the first yes stays the date of the friendship
    return await db[FRIENDSHIPS].find_one_and_update(
        {"_id": pair}, upd, upsert=True, return_document=ReturnDocument.AFTER
    )


class RequestIn(CamelModel):
    user_id: str = Field(min_length=1, max_length=40)


@me.post("/requests", status_code=201)
async def request(body: RequestIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await _target(db, uid, body.user_id)
    key = f"friend-req:{uid}"
    await rate_limit.check(db, key, REQUEST_RULES, "That’s a lot of requests today. Please try again tomorrow.")
    pair = S.pair_id(uid, body.user_id)
    f = await db[FRIENDSHIPS].find_one({"_id": pair})
    try:
        step = S.request_step(f, uid, await blocked_between(db, uid, body.user_id))
    except S.FriendError as e:
        raise _raise(e) from None
    await rate_limit.record(db, key)
    doc = await _save_pair(db, pair, uid, body.user_id, step, "request", now())
    return {"status": doc["status"]}


@me.post("/requests/{other}/accept")
async def accept(other: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await _target(db, uid, other)
    pair = S.pair_id(uid, other)
    f = await db[FRIENDSHIPS].find_one({"_id": pair})
    try:
        step = S.accept_step(f, uid, await blocked_between(db, uid, other))
    except S.FriendError as e:
        raise _raise(e) from None
    await _save_pair(db, pair, uid, other, step, "request", now())
    return {"status": "accepted"}


async def _end(db, uid: str, other: str) -> None:
    pair = S.pair_id(uid, other)
    await db[FRIENDSHIPS].delete_one({"_id": pair})
    await db[FRIEND_MESSAGES].delete_many({"pair": pair})


@me.delete("/{other}", status_code=204)
async def remove(other: str, auth: CustomerAuth, db: DB) -> None:
    if other == auth.user.id:
        raise NOT_FOUND
    await _end(db, auth.user.id, other)
    return None


# ---------- messages ----------


class MessageIn(CamelModel):
    model_config = ConfigDict(extra="forbid")  # no files, photos or anything else

    kind: Literal["note", "reaction", "card", "challenge"]
    text: str | None = Field(None, max_length=1000)
    reaction: Literal["fire", "clap", "muscle"] | None = None
    share: str | None = Field(None, max_length=20)
    challenge: str | None = Field(None, max_length=20)


async def _friend(db, uid: str, other: str) -> dict[str, Any]:
    f = await db[FRIENDSHIPS].find_one({"_id": S.pair_id(uid, other)}) if other != uid else None
    if not S.can_message(f, await blocked_between(db, uid, other)):
        raise ApiError(404, "not_friends", "You can send this only to a friend.")
    return f


def _msg_out(m: dict[str, Any], uid: str) -> dict[str, Any]:
    out = {
        "id": m["_id"],
        "mine": m["from"] == uid,
        "kind": m["kind"],
        "at": ms(m["at"]),
        "read": bool(m.get("read_at")),
    }
    for k in ("text", "reaction"):
        if m.get(k):
            out[k] = m[k]
    if m.get("card"):
        out["card"] = m["card"]
    if m.get("challenge"):
        out["challenge"] = m["challenge"]
    return out


@me.get("/{other}/messages")
async def messages(other: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    f = await _friend(db, uid, other)
    rows = await db[FRIEND_MESSAGES].find({"pair": f["_id"]}).sort("at", -1).limit(100).to_list(100)
    await db[FRIEND_MESSAGES].update_many({"pair": f["_id"], "to": uid, "read_at": None}, {"$set": {"read_at": now()}})
    return {"messages": [_msg_out(m, uid) for m in reversed(rows)]}


async def _take_card(db, uid: str, t: datetime, n: int = 1) -> None:
    """n cards more today (one per friend), refused when they don't all fit in CARDS_A_DAY (the count is an IST day;
    two sends at once can't pass it: the update only matches a count with room for all n)."""
    if not 1 <= n <= S.CARDS_A_DAY:
        raise ApiError(429, "card_limit", f"You can send up to {S.CARDS_A_DAY} cards a day. More tomorrow.")
    key = S.cards_key(uid, t)
    try:
        await db[SOCIAL_MARKS].find_one_and_update(
            {"_id": key, "n": {"$lt": S.CARDS_A_DAY - n + 1}},
            {
                "$inc": {"n": n},
                "$setOnInsert": {
                    "user_id": uid,
                    "kind": "cards",
                    "day": P.ist_day(t),
                    "created_at": t,
                    "expires_at": t + CARD_DAY_KEEP,
                },
            },
            upsert=True,
        )
    except DuplicateKeyError:
        if n > 1:
            left = max(0, S.CARDS_A_DAY - await cards_today(db, uid))
            cards = "1 card" if left == 1 else f"{left} cards"
            msg = f"You have {cards} left today. Pick fewer friends, or send more tomorrow."
            raise ApiError(429, "card_limit", msg) from None
        raise ApiError(429, "card_limit", f"You can send up to {S.CARDS_A_DAY} cards a day. More tomorrow.") from None


@me.post("/{other}/messages", status_code=201)
async def send(other: str, body: MessageIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    f = await _friend(db, uid, other)
    key = f"friend-msg:{uid}"
    await rate_limit.check(db, key, MESSAGE_RULES, "Slow down a little, then try again.")
    t = now()
    m: dict[str, Any] = {
        "_id": new_id(),
        "pair": f["_id"],
        "from": uid,
        "to": other,
        "kind": body.kind,
        "at": t,
        "day": P.ist_day(t),
        "read_at": None,
        "created_at": t,
    }
    if body.kind == "note":
        try:
            m["text"] = S.clean_note(body.text)
        except S.NoteError as e:
            raise ApiError(422, e.code, e.message) from None
        last = m["text"][:60]
    elif body.kind == "reaction":
        if not body.reaction:
            raise ApiError(422, "reaction", "Pick a reaction.")
        m["reaction"] = body.reaction
        last = S.REACTION_NAMES[body.reaction]
    elif body.kind == "card":
        d = await db[SHARE_CARDS].find_one({"_id": body.share or "", "user_id": uid}, {"action": 1, "ref": 1})
        if not d:
            raise ApiError(404, "not_found", "This card isn’t here any more.")
        await _take_card(db, uid, t)
        ln = links(d["_id"], None)
        m["card"] = {"code": d["_id"], "action": d["action"], "image": ln["square"], "url": f"/s/{d['_id']}"}
        last = "Sent a card"
    else:
        c = await db[FRIEND_CHALLENGES].find_one({"_id": body.challenge or "", "user_id": uid})
        if not c:
            raise ApiError(404, "not_found", "This challenge isn’t here any more.")
        m["challenge"] = {"code": c["_id"], "title": c.get("title"), "level": c.get("level")}
        last = "Sent a challenge"
    await rate_limit.record(db, key)
    await db[FRIEND_MESSAGES].insert_one(m)
    await db[FRIENDSHIPS].update_one({"_id": f["_id"]}, {"$set": {"updated_at": t, "last": last}})
    return _msg_out(m, uid)


# ---------- private cards (share after practice) ----------


class CardWhat(CamelModel):
    model_config = ConfigDict(extra="forbid")  # what the card says comes from my records, never from the browser

    kind: Literal["streak", "daily", "solve", "answer", "mock", "essay", "proof", "contest", "course"]
    item: str | None = Field(None, max_length=80)


class CardsIn(CamelModel):
    model_config = ConfigDict(extra="forbid")

    to: list[str] = Field(min_length=1, max_length=S.CARDS_A_DAY)
    card: CardWhat
    note: str | None = Field(None, max_length=1000)


async def friend_ids(db, uid: str) -> set[str]:
    """My accepted friends."""
    rows = db[FRIENDSHIPS].find({"users": uid, "status": "accepted"}, {"_id": 1})
    return {S.other(f["_id"], uid) async for f in rows}


@me.post("/cards", status_code=201)
async def send_cards(body: CardsIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """A private card to one or more friends: one friend message each (kind card, with the card payload and the
    optional note). No share record and no public /s/ link is made. Only accepted friends with no block either way get
    it; each one counts as one of today's cards."""
    from app.social.practice import card_record

    uid = auth.user.id
    note = None
    if body.note is not None and body.note.strip():
        try:
            note = S.clean_note(body.note)
        except S.NoteError as e:
            raise ApiError(422, e.code, e.message) from None
    made = await card_record(db, uid, body.card.kind, body.card.item)
    mine, theirs = await _blocks(db, uid)
    ok, skipped = S.card_recipients(uid, body.to, await friend_ids(db, uid), mine | theirs)
    people = await _users(db, ok)  # deleted or disabled accounts get nothing
    skipped += [x for x in ok if x not in people]
    ok = [x for x in ok if x in people]
    if not ok:
        raise ApiError(404, "not_friends", "You can send cards only to friends.")
    key = f"friend-msg:{uid}"
    await rate_limit.check(db, key, MESSAGE_RULES, "Slow down a little, then try again.")
    t = now()
    await _take_card(db, uid, t, len(ok))
    await rate_limit.record(db, key)
    rows = []
    for other in ok:
        m: dict[str, Any] = {
            "_id": new_id(),
            "pair": S.pair_id(uid, other),
            "from": uid,
            "to": other,
            "kind": "card",
            "card": made["card"],
            "at": t,
            "day": P.ist_day(t),
            "read_at": None,
            "created_at": t,
        }
        if note:
            m["text"] = note
        rows.append(m)
    await db[FRIEND_MESSAGES].insert_many(rows)
    await db[FRIENDSHIPS].update_many(
        {"_id": {"$in": [m["pair"] for m in rows]}}, {"$set": {"updated_at": t, "last": "Sent a card"}}
    )
    return {
        "sent": len(rows),
        "skipped": len(skipped),
        "cardsLeftToday": max(0, S.CARDS_A_DAY - await cards_today(db, uid)),
        "card": made["card"],
    }


# ---------- block and report ----------


@me.post("/{other}/block")
async def block(other: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    await _target(db, uid, other)
    try:
        await db[FRIEND_BLOCKS].insert_one(
            {"_id": f"{uid}:{other}", "blocker": uid, "blocked": other, "created_at": now()}
        )
    except DuplicateKeyError:
        pass
    await _end(db, uid, other)
    return {"blocked": True}


@me.delete("/blocks/{other}", status_code=204)
async def unblock(other: str, auth: CustomerAuth, db: DB) -> None:
    await db[FRIEND_BLOCKS].delete_one({"_id": f"{auth.user.id}:{other}"})
    return None


class ReportIn(CamelModel):
    reason: Literal[REASONS]  # type: ignore[valid-type]
    note: str = Field("", max_length=500)
    block: bool = False


@me.post("/{other}/report", status_code=201)
async def report(other: str, body: ReportIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    p = await _target(db, uid, other)
    known = await db[FRIENDSHIPS].find_one({"_id": S.pair_id(uid, other)}, {"_id": 1}) or await db[
        FRIEND_BLOCKS
    ].find_one({"_id": f"{uid}:{other}"}, {"_id": 1})
    if not known:
        raise NOT_FOUND
    key = f"friend-report:{uid}"
    await rate_limit.check(db, key, REPORT_RULES)
    await rate_limit.record(db, key)
    t = now()
    rid = new_id()
    recent = await db[FRIEND_MESSAGES].find({"pair": S.pair_id(uid, other), "from": other}).sort("at", -1).to_list(10)
    await db[FRIEND_REPORTS].insert_one(
        {
            "_id": rid,
            "from": uid,
            "about": other,
            "about_name": p["name"],
            "reason": body.reason,
            "note": body.note.strip(),
            "state": "open",
            "at": t,
            "created_at": t,
            "messages": [
                {"kind": m["kind"], "text": m.get("text"), "reaction": m.get("reaction"), "at": m["at"]}
                for m in reversed(recent)
            ],
        }
    )
    if body.block:
        await block(other, auth, db)
    return {"reported": True, "blocked": body.block}


class SettingsIn(CamelModel):
    email_nudges: bool
    hidden: bool


@me.put("/settings")
async def save_settings(body: SettingsIn, auth: CustomerAuth, db: DB) -> dict[str, bool]:
    sets: dict[str, Any] = {"notify.email.friends": body.email_nudges, "friends_hidden": body.hidden}
    if body.email_nudges:
        sets["friends_nudges_off"] = False
    await db[USERS].update_one({"_id": auth.user.id}, {"$set": sets})
    return {"emailNudges": body.email_nudges, "hidden": body.hidden}


# ---------- challenges ----------


async def _result(db, uid: str, pid: str) -> dict[str, Any] | None:
    """My time and tests passed on a problem I solved (the first accepted submission)."""
    doc = await db[CODING_PROGRESS].find_one(
        {"_id": f"{uid}:{pid}"}, {"started_at": 1, "solved_at": 1, "submissions": 1}
    )
    if not doc or not doc.get("solved_at"):
        return None
    acc = next((s for s in doc.get("submissions") or [] if s.get("verdict") == "accepted"), None) or {}
    return {
        "minutes": S.minutes(doc.get("started_at"), doc.get("solved_at")),
        "passed": acc.get("passed"),
        "total": acc.get("total"),
        "at": ms(doc["solved_at"]),
    }


class ChallengeIn(CamelModel):
    model_config = ConfigDict(extra="forbid")

    problem_id: str = Field(min_length=1, max_length=40)
    title: str | None = Field(None, max_length=120)


@challenges.post("", status_code=201)
async def make_challenge(body: ChallengeIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    found = points.problem_of(body.problem_id)
    res = await _result(db, uid, body.problem_id) if found else None
    if not found or not res:
        raise ApiError(404, "not_solved", "Solve this problem first, then challenge a friend.")
    key = f"challenge:{uid}"
    await rate_limit.check(db, key, CHALLENGE_RULES)
    await rate_limit.record(db, key)
    t = now()
    doc = {
        "user_id": uid,
        "kind": found[0],
        "level": found[1],
        "problem_id": body.problem_id,
        "title": S.clean_title(body.title),
        "result": res,
        "solvers": [],
        "created_at": t,
    }
    for _ in range(8):
        code = S.new_code()
        try:
            await db[FRIEND_CHALLENGES].insert_one({"_id": code, **doc})
            break
        except DuplicateKeyError:
            continue
    else:
        raise ApiError(503, "busy", "Please try again.")
    ref = await referral_code(db, auth.user)
    return {"code": code, "url": f"{get_settings().site_url.rstrip('/')}/me/challenge/{code}?ref={ref}"}


def _vs(c: dict[str, Any], uid: str, names: dict[str, dict[str, Any]]) -> dict[str, Any]:
    maker = c["user_id"]
    rows = []
    for s in c.get("solvers") or []:
        if uid not in (maker, s["user_id"]):
            continue
        friend = s["user_id"] if uid == maker else maker
        you = c.get("result") if uid == maker else s.get("result")
        them = s.get("result") if uid == maker else c.get("result")
        rows.append(
            {
                "friend": names.get(friend) or {"id": friend, "name": "A friend", "initials": "F"},
                "you": you,
                "them": them,
                "done": bool(s.get("result")),
            }
        )
    return {"rows": rows}


@challenges.get("/{code}")
async def get_challenge(code: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    c = await db[FRIEND_CHALLENGES].find_one({"_id": code}) if S.CODE_RE.match(code) else None
    if not c or (c["user_id"] != uid and await blocked_between(db, uid, c["user_id"])):
        raise ApiError(404, "not_found", "This challenge isn’t here any more.")
    names = await _users(db, [c["user_id"], *[s["user_id"] for s in c.get("solvers") or []]])
    maker = names.get(c["user_id"])
    if not maker:
        raise ApiError(404, "not_found", "This challenge isn’t here any more.")
    accepted = any(s["user_id"] == uid for s in c.get("solvers") or [])
    return {
        "code": code,
        "from": maker,
        "mine": c["user_id"] == uid,
        "accepted": accepted,
        "problem": {
            "kind": c["kind"],
            "id": c["problem_id"],
            "title": c.get("title"),
            "level": c.get("level"),
            "path": problem_path({"kind": c["kind"], "id": c["problem_id"]}),
        },
        "vs": _vs(c, uid, names)["rows"],
    }


@challenges.post("/{code}/accept")
async def accept_challenge(code: str, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    c = await db[FRIEND_CHALLENGES].find_one({"_id": code}) if S.CODE_RE.match(code) else None
    if not c:
        raise ApiError(404, "not_found", "This challenge isn’t here any more.")
    maker = c["user_id"]
    if maker == uid:
        raise ApiError(409, "own", "This is your own challenge. Send it to a friend.")
    await _target(db, uid, maker)
    pair = S.pair_id(uid, maker)
    try:
        step = S.challenge_step(
            await db[FRIENDSHIPS].find_one({"_id": pair}), maker, await blocked_between(db, uid, maker)
        )
    except S.FriendError as e:
        raise _raise(e) from None
    t = now()
    await _save_pair(db, pair, maker, uid, step, "challenge", t)
    await db[FRIEND_CHALLENGES].update_one(
        {"_id": code, "solvers.user_id": {"$ne": uid}},
        {"$push": {"solvers": {"user_id": uid, "accepted_at": t, "result": await _result(db, uid, c["problem_id"])}}},
    )
    return {"friends": True, "path": problem_path({"kind": c["kind"], "id": c["problem_id"]})}


async def after_solve(db, uid: str, pid: str) -> int:
    """The practice hook: a friend's first solve of a challenged problem fills in "You vs friend". Never raises."""
    try:
        res = await _result(db, uid, pid)
        if not res:
            return 0
        r = await db[FRIEND_CHALLENGES].update_many(
            {"problem_id": pid, "solvers": {"$elemMatch": {"user_id": uid, "result": None}}},
            {"$set": {"solvers.$[s].result": res}},
            array_filters=[{"s.user_id": uid, "s.result": None}],
        )
        return r.modified_count
    except Exception:  # noqa: BLE001
        log.exception("friends: challenge result")
        return 0


# ---------- nudges ----------


def unsub_token(uid: str) -> str:
    return f"{uid}.{keyed_hash('friends-unsub', uid)[:32]}"


def unsub_user(token: str) -> str | None:
    uid, _, sig = (token or "").rpartition(".")
    return uid if uid and sig and same(sig, keyed_hash("friends-unsub", uid)[:32]) else None


class TokenIn(CamelModel):
    token: str = Field(min_length=10, max_length=200)


@public.post("/stop-nudges")
async def stop_nudges(body: TokenIn, request: Request, db: DB) -> dict[str, Any]:
    key = f"friends-unsub:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, [(20, timedelta(hours=1))])
    await rate_limit.record(db, key)
    uid = unsub_user(body.token)
    if not uid or not await db[USERS].find_one({"_id": uid}, {"_id": 1}):
        raise ApiError(404, "invalid_link", "This link doesn't work.")
    await db[USERS].update_one({"_id": uid}, {"$set": {"friends_nudges_off": True, "notify.email.friends": False}})
    return {"ok": True}


def quiet(t: datetime) -> bool:
    h = t.astimezone(IST).hour
    return h >= QUIET_FROM or h < QUIET_TO


def nudge_email(u: dict[str, Any], n: int) -> Email:
    site = get_settings().site_url.rstrip("/")
    first = (u.get("name") or "").split(" ")[0] or "there"
    link = f"{site}/me/messages?tab=friends"
    stop = f"{site}/stop-alerts#t={unsub_token(u['_id'])}&k=friends"
    what = "1 new message" if n == 1 else f"{n} new messages"
    why = "You get this at most once a day, only when friends sent something you haven't seen."
    lines = [
        f"Hi {first},",
        "",
        f"You have {what} from friends on Nm7.",
        "",
        f"Open Messages: {link}",
        "",
        why,
        f"Stop these emails: {stop}",
    ]
    html = (
        f'<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5"><p>Hi {escape(first)},</p>'
        f"<p>You have {escape(what)} from friends on Nm7.</p>"
        f'<p><a href="{escape(link)}">Open Messages</a></p>'
        f'<p style="color:#666;font-size:13px">{escape(why)} <a href="{escape(stop)}" style="color:#666">'
        "Stop these emails</a></p></div>"
    )
    return Email(
        to=u["email"],
        to_name=u.get("name", ""),
        subject=f"{what} from friends on Nm7",
        text="\n".join(lines),
        html=html,
    )


WHATSAPP_NUDGES_ON = False  # PLACEHOLDER, switched off: no WhatsApp friend nudges are sent (email nudges only)


async def notify_whatsapp(db, u: dict[str, Any], n: int) -> bool:
    """PLACEHOLDER, switched off (WHATSAPP_NUDGES_ON = False): nothing is ever sent. There is no WhatsApp sending for
    students yet; when there is, it goes here, only with WhatsApp consent and the person's settings."""
    if not WHATSAPP_NUDGES_ON:
        return False
    return False  # not built: even switched on, nothing is sent until a WhatsApp sender exists


async def send_nudges(db, mailer: Mailer, limit: int = 200, t: datetime | None = None) -> int:
    """One email a day at most per person with unread friend messages older than an hour; never in quiet hours."""
    t = t or now()
    if quiet(t):
        return 0
    rows = db[FRIEND_MESSAGES].aggregate(
        [
            {"$match": {"read_at": None, "at": {"$lt": t - NUDGE_AFTER}}},
            {"$group": {"_id": "$to", "n": {"$sum": 1}}},
            {"$limit": limit},
        ]
    )
    sent = 0
    async for r in await rows:
        uid = r["_id"]
        u = await db[USERS].find_one(
            {
                "_id": uid,
                "email_verified_at": {"$ne": None},
                "email_bounced": {"$ne": True},
                "deleted_at": None,
                "demo": {"$ne": True},
                "friends_nudges_off": {"$ne": True},
                "notify.email.friends": {"$ne": False},
                "$or": [{"friends_nudged_at": None}, {"friends_nudged_at": {"$lt": t - NUDGE_EVERY}}],
            },
            {"email": 1, "name": 1},
        )
        if not u:
            continue
        n = await unread_count(db, uid)
        if not n:
            continue
        await db[USERS].update_one({"_id": uid}, {"$set": {"friends_nudged_at": t}})
        await notify_whatsapp(db, u, n)
        if await send_safely(mailer, nudge_email(u, n)):
            sent += 1
    if sent:
        log.info("friend nudges: %d email(s) sent", sent)
    return sent


# ---------- admin ----------


@admin.get("")
async def reports(db: DB, _: AdminAuth("customers"), state: str = Query("open", max_length=6)) -> list[dict[str, Any]]:
    rows = (
        await db[FRIEND_REPORTS]
        .find({"state": state if state in ("open", "done") else "open"})
        .sort("at", -1)
        .to_list(500)
    )
    names = await _users(db, [r["from"] for r in rows])
    return [
        {
            "id": r["_id"],
            "reason": r["reason"],
            "note": r.get("note", ""),
            "at": ms(r["at"]),
            "about": {"id": r["about"], "name": r.get("about_name")},
            "from": names.get(r["from"]) or {"id": r["from"], "name": "Deleted account"},
            "messages": [{**m, "at": ms(m.get("at"))} for m in r.get("messages") or []],
            "resolution": r.get("resolution"),
            "resolvedNote": r.get("resolved_note"),
        }
        for r in rows
    ]


class ResolveIn(CamelModel):
    action: Literal["dismiss", "done"]
    note: str = Field("", max_length=300)


@admin.post("/{rid}/resolve")
async def resolve(rid: str, body: ResolveIn, request: Request, db: DB, auth: AdminAuth("customers")) -> dict[str, Any]:
    r = await db[FRIEND_REPORTS].find_one_and_update(
        {"_id": rid, "state": "open"},
        {
            "$set": {
                "state": "done",
                "resolution": body.action,
                "resolved_note": body.note.strip(),
                "resolved_at": now(),
            }
        },
    )
    if not r:
        raise ApiError(404, "not_found", "This report isn’t open any more.")
    await audit(
        db,
        auth.user.id,
        f"friend_report.{body.action}",
        target=r["about"],
        data={"note": body.note.strip()},
        ip=client_ip(request),
    )
    return {"ok": True}


# ---------- DPDP ----------


async def export(db, uid: str) -> dict[str, Any]:
    """For "Download my data": friends and requests, messages sent and received, blocks, reports I made, challenges,
    cards sent per day."""
    rows = [f async for f in db[FRIENDSHIPS].find({"users": uid})]
    blocks = [b async for b in db[FRIEND_BLOCKS].find({"blocker": uid})]
    names = await _users(db, [S.other(f["_id"], uid) for f in rows] + [b["blocked"] for b in blocks])

    def nm(x):
        return (names.get(x) or {}).get("name")

    return {
        "friends": [
            {
                "name": nm(S.other(f["_id"], uid)),
                "status": f["status"],
                "requestedByMe": f.get("requested_by") == uid,
                "since": ms(f.get("accepted_at")),
                "createdAt": ms(f.get("created_at")),
            }
            for f in rows
        ],
        "messages": [
            {
                "sent": m["from"] == uid,
                "kind": m["kind"],
                "text": m.get("text"),
                "reaction": m.get("reaction"),
                "card": m.get("card"),
                "challenge": m.get("challenge"),
                "at": ms(m["at"]),
            }
            async for m in db[FRIEND_MESSAGES].find({"$or": [{"from": uid}, {"to": uid}]}).sort("at", 1)
        ],
        "blocked": [{"name": nm(b["blocked"]), "at": ms(b.get("created_at"))} for b in blocks],
        "reportsMade": [
            {
                "about": r.get("about_name"),
                "reason": r["reason"],
                "note": r.get("note"),
                "state": r["state"],
                "at": ms(r["at"]),
            }
            async for r in db[FRIEND_REPORTS].find({"from": uid})
        ],
        "challenges": [
            {
                "code": c["_id"],
                "problem": c["problem_id"],
                "title": c.get("title"),
                "result": c.get("result"),
                "createdAt": ms(c.get("created_at")),
            }
            async for c in db[FRIEND_CHALLENGES].find({"user_id": uid})
        ],
        "cardsSentPerDay": [
            {"day": d["day"], "cards": d.get("n", 0)}
            async for d in db[SOCIAL_MARKS].find({"user_id": uid, "kind": "cards"})
        ],
    }


async def erase(db, uid: str) -> dict[str, int]:
    """Both sides: every friendship, message, block, report and challenge that names the person."""
    return {
        "friendships": (await db[FRIENDSHIPS].delete_many({"users": uid})).deleted_count,
        "friend_messages": await _erase_messages(db, uid),
        "friend_blocks": await _erase_blocks(db, uid),
        "friend_reports": await _erase_reports(db, uid),
        "friend_challenges": await _erase_challenges(db, uid),
    }
