"""Share your streak: a card image made on our server, a public page nm7.si/s/<code>, and the Share prompts.

  POST   /api/me/shares {kind, item?, title?, theme, size?, showCollege, photo, image?}
                         a new card. kind: solve (item = a problem I solved), daily (today's set, finished), mock (item
                         = a finished mock test attempt), streak (my activity streak), milestone (item = a milestone I
                         reached), answer (item = an aptitude / pseudocode / technical MCQ question I solved), essay
                         (item = my AI-checked essay), proof (item = slug:task, a learning-path task done with proof),
                         contest (item = a contest id: "Rank N of M in the Weekly Coding Contest", from my final, not
                         disqualified result), course (item = a course id, once its certificate is earned: every
                         lesson and chapter quiz of nm7 Courses).
                         Only this makes a public link (/s/<code>): a card sent to friends inside nm7 doesn't
                         (POST /api/me/friends/cards).
                         What the card says is worked out here from my own records, never taken from the
                         browser (the one exception: a problem's title, which the server's question bank doesn't have;
                         it is checked by rules.clean_title). photo: profile (my profile photo, read when the card is
                         drawn, so removing the photo removes it from my cards), upload (a photo just for this card:
                         re-encoded with no EXIF, kept only inside this share and deleted with it) or initials.
                         The college shows only with showCollege (off by default).
  GET    /api/me/shares      my cards (newest first), for Settings -> My share cards
  DELETE /api/me/shares/{code}   deletes the card, its photo and its images: the link and the image answer 404
  GET    /api/me/shares/prompt   the next milestone to offer a Share for (each one is offered once), or null
  GET    /api/public/s/{code}            what the public page shows: name, the action, the image paths, the problem
                                         to try, the referral code. Rate limited; 404 once deleted.
  GET    /api/public/s/{code}/{size}.png the card image (square 1080x1080, tall 1080x1920), drawn once and cached per
                                         card and size. Rate limited; 404 once deleted.
  GET    /api/public/s/{code}/preview    a small HTML page with the Open Graph and Twitter tags for link-preview
                                         robots (vercel.json sends only their user agents here), like shared jobs

Every public answer says noindex (X-Robots-Tag, and the robots meta on the preview page). The link carries the
person's referral code (nm7.si/s/<code>?ref=CODE): a friend who signs up from it is `referred_by` them, exactly like
a Squad invite or the referral link. Nothing new is given for a sign-up; Squad invites and referral rewards keep their
own rules (app/me/squad.py, app/me/rewards.py).

Milestones (rules.py): the practice hooks in app/seek/points.py call `after_award` once they saved an award; a
milestone reached is written once (social_marks, _id user:m:key) and offered once by GET /prompt. "Top 10 in college
this week" is worked out with points.points_between over the members of the same college organization (members who
joined with consent and are approved), only for colleges with at least TOP10_MIN_MEMBERS members; PR D's leaderboards
can replace it.

DPDP: purpose (the person chose to make a card and share it), in the retention schedule (a card 1 year after it was
made, its cached images 30 days, milestone marks 3 years), erased with the account (app/me/erase.py) and in "Download
my data" (app/hire/vetting/trust.py). Owner only: the list, delete and prompt read the signed-in person's own rows.
"""

import asyncio
import logging
from datetime import timedelta
from html import escape
from typing import Any, Literal
from urllib.parse import quote

from bson import Binary, ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Request, Response
from pydantic import ConfigDict, Field
from pymongo.errors import DuplicateKeyError

from app.auth.deps import CustomerAuth
from app.auth.sessions import client_ip
from app.core import rate_limit
from app.core.config import get_settings
from app.core.db import (
    CODING_PROGRESS,
    DAILY_PROGRESS,
    DB,
    MEMBERSHIPS,
    MOCK_ATTEMPTS,
    ORGANIZATIONS,
    POINTS_LEDGER,
    PROFILE_PHOTOS,
    SHARE_CARD_IMAGES,
    SHARE_CARDS,
    SOCIAL_MARKS,
)
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.photo import clean_photo
from app.me.service import ms, referral_code
from app.seek import points
from app.seek import points_rules as P
from app.social import card as C
from app.social import rules as S
from app.trust import retention as R

log = logging.getLogger("nm7.share")

me = APIRouter(prefix="/api/me/shares", tags=["share cards"])
public = APIRouter(prefix="/api/public/s", tags=["share cards"])

PAGE_RULES = [(120, timedelta(hours=1))]  # public page reads per address
IMAGE_RULES = [(300, timedelta(hours=1))]  # public image reads per address (link previews fetch a few)
CREATE_RULES = [(50, timedelta(days=1))]  # new cards per person
TOP10_MIN_MEMBERS = 20
NOT_FOUND = ApiError(404, "not_found", "This share isn’t here any more.")
NOINDEX = {"X-Robots-Tag": "noindex, nofollow"}


async def _clean_old_cards(db, cutoff, cap: int) -> int:
    codes = [d["_id"] async for d in db[SHARE_CARDS].find({"created_at": {"$lt": cutoff}}, {"_id": 1}).limit(cap)]
    if codes:
        await db[SHARE_CARD_IMAGES].delete_many({"code": {"$in": codes}})
    return (await db[SHARE_CARDS].delete_many({"_id": {"$in": codes}})).deleted_count if codes else 0


async def _erase_cards(db, uid: str) -> int:
    await db[SHARE_CARD_IMAGES].delete_many({"user_id": uid})
    return (await db[SHARE_CARDS].delete_many({"user_id": uid})).deleted_count


R.register(
    R.DataType(
        "share_cards",
        "Share cards (what each card says, its theme and a photo added only for it)",
        365,
        30,
        1095,
        SHARE_CARDS,
        clean=_clean_old_cards,
        erase=_erase_cards,
        note="Until you delete the card; the daily job deletes a card (and its photo) 1 year after it was made",
    )
)
R.register(
    R.DataType(
        "share_card_images",
        "Share card images (drawn once and kept to show them quickly)",
        30,
        1,
        90,
        SHARE_CARD_IMAGES,
        note="Drawn again when needed; deleted with the card or the account",
    )
)
R.register(
    R.DataType(
        "share_milestones",
        "Share prompts already offered (7/30/100-day streak, first Hard, ..., and the day the practice panel or note "
        "was offered)",
        1095,
        90,
        1825,
        SOCIAL_MARKS,
        note="Deleted 3 years after the milestone (the once-a-day practice offers after 3 days), or with the account",
    )
)


# ---------- college ----------


async def colleges_of(db, uid: str) -> list[dict[str, Any]]:
    """The college organizations the person joined with consent (approved, not left)."""
    q = {"user_id": uid, "left_at": None, "consent.given": True, "approval": {"$ne": "pending"}}
    org_ids = list({m["org_id"] async for m in db[MEMBERSHIPS].find(q, {"org_id": 1})})
    if not org_ids:
        return []
    return [o async for o in db[ORGANIZATIONS].find({"_id": {"$in": org_ids}, "type": "college"}, {"name": 1})]


async def college_members(db, org_ids: list[str]) -> list[str]:
    q = {"org_id": {"$in": org_ids}, "left_at": None, "consent.given": True, "approval": {"$ne": "pending"}}
    return list({m["user_id"] async for m in db[MEMBERSHIPS].find(q, {"user_id": 1})})


async def college_name(db, uid: str) -> str | None:
    cols = await colleges_of(db, uid)
    return cols[0]["name"] if cols else None


# ---------- milestones ----------


async def mark(db, uid: str, key: str) -> bool:
    """A milestone reached: written once (True the first time)."""
    t = now()
    try:
        await db[SOCIAL_MARKS].insert_one(
            {
                "_id": f"{uid}:m:{key}",
                "user_id": uid,
                "kind": "milestone",
                "key": key,
                "created_at": t,
                "shown_at": None,
            }
        )
        return True
    except DuplicateKeyError:
        return False


async def _top10(db, uid: str, today: str) -> bool:
    cols = await colleges_of(db, uid)
    if not cols:
        return False
    members = await college_members(db, [c["_id"] for c in cols])
    if len(members) < TOP10_MIN_MEMBERS:
        return False
    week = await points.points_between(db, members, P.monday(today), today)
    return S.in_top10(week.get(uid, 0), week, TOP10_MIN_MEMBERS)


async def after_award(db, uid: str, source: str, attempt: dict[str, Any] | None = None) -> list[str]:
    """Called by the practice hooks after an award: writes the milestones reached. Never raises."""
    fired: list[str] = []
    try:
        today = P.ist_day(now())
        rows = await points.day_rows(db, uid, end=today)
        st = P.stats(rows, today)
        keys = S.streak_milestones(st["currentStreak"])
        if source in ("coding", "sql"):
            q = {"user_id": uid, "source": {"$in": ["coding", "sql"]}, "meta.level": "hard"}
            if await db[POINTS_LEDGER].find_one(q, {"_id": 1}):
                keys.append("first_hard")
        if source == "mock" and attempt:
            pct = (attempt.get("summary") or {}).get("pct")
            q = {"user_id": uid, "status": "finished", "_id": {"$ne": attempt.get("_id")}}
            earlier = [(a.get("summary") or {}).get("pct") async for a in db[MOCK_ATTEMPTS].find(q, {"summary.pct": 1})]
            if S.is_new_best(pct, earlier):
                keys.append(S.best_mock_key(round(float(pct))))
        if not await db[SOCIAL_MARKS].find_one({"_id": f"{uid}:m:top10"}, {"_id": 1}) and await _top10(db, uid, today):
            keys.append("top10")
        for k in keys:
            if await mark(db, uid, k):
                fired.append(k)
    except Exception:  # noqa: BLE001
        log.exception("share: milestones")
    return fired


@me.get("/prompt")
async def prompt(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    """The oldest milestone not offered yet, offered now (once)."""
    uid = auth.user.id
    doc = await db[SOCIAL_MARKS].find_one_and_update(
        {"user_id": uid, "kind": "milestone", "shown_at": None}, {"$set": {"shown_at": now()}}, sort=[("created_at", 1)]
    )
    if not doc:
        return {"milestone": None}
    return {"milestone": {"key": doc["key"], "text": S.milestone_text(doc["key"])}}


# ---------- making a card ----------


class ShareIn(CamelModel):
    model_config = ConfigDict(extra="forbid")  # a card never takes code, answers or anything else

    kind: Literal["solve", "daily", "mock", "streak", "milestone", "answer", "essay", "proof", "contest", "course"]
    item: str | None = Field(None, max_length=60)
    title: str | None = Field(None, max_length=120)
    theme: Literal["violet", "night", "sunrise"] = "violet"
    show_college: bool = False
    photo: Literal["profile", "upload", "initials"] = "initials"
    image: str | None = Field(None, max_length=7_100_000)


def site() -> str:
    return get_settings().site_url.rstrip("/")


def host() -> str:
    return site().split("://", 1)[-1]


def links(code: str, ref: str | None) -> dict[str, str]:
    url = f"{site()}/s/{code}"
    return {
        "url": url + (f"?ref={quote(ref)}" if ref else ""),
        "short": f"{host()}/s/{code}",
        "square": f"/s/{code}/square.png",
        "tall": f"/s/{code}/tall.png",
    }


async def _solve(db, uid: str, pid: str | None, title: str | None) -> dict[str, Any]:
    found = points.problem_of(pid or "")
    doc = (
        await db[CODING_PROGRESS].find_one({"_id": f"{uid}:{pid}"}, {"started_at": 1, "solved_at": 1})
        if found
        else None
    )
    if not found or not (doc or {}).get("solved_at"):
        raise ApiError(404, "not_solved", "Solve this problem first, then share it.")
    kind, level = found
    mins = S.minutes(doc.get("started_at"), doc.get("solved_at"))
    return {"action": S.solve_text(S.clean_title(title), kind, level, mins), "problem": {"kind": kind, "id": pid}}


async def _action(db, uid: str, body: ShareIn, college: str | None) -> dict[str, Any]:
    if body.kind == "solve":
        return await _solve(db, uid, body.item, body.title)
    if body.kind == "daily":
        day = P.ist_day(now())
        if not (await db[DAILY_PROGRESS].find_one({"_id": f"{uid}:{day}"}, {"complete": 1}) or {}).get("complete"):
            raise ApiError(409, "not_done", "Finish all of today’s Daily practice first.")
        return {"action": S.DAILY_TEXT, "item": day}
    if body.kind == "mock":
        from app.seek.mock.engine import catalog

        try:
            oid = ObjectId(body.item or "")
        except (InvalidId, TypeError):
            raise ApiError(404, "not_found", "This test attempt isn't here.") from None
        a = await db[MOCK_ATTEMPTS].find_one(
            {"_id": oid, "user_id": uid, "status": "finished"}, {"test_id": 1, "summary.pct": 1}
        )
        if not a:
            raise ApiError(404, "not_found", "This test attempt isn't here.")
        name = (catalog().get(a.get("test_id")) or {}).get("name") or "company"
        return {"action": S.mock_text(name, (a.get("summary") or {}).get("pct"))}
    if body.kind == "milestone":
        key = body.item or ""
        if not await db[SOCIAL_MARKS].find_one({"_id": f"{uid}:m:{key}"}, {"_id": 1}):
            raise ApiError(404, "not_found", "Reach this milestone first, then share it.")
        return {"action": S.milestone_text(key, college)}
    if body.kind in ("answer", "essay", "proof", "contest", "course"):  # share after practice (app/social/practice.py)
        from app.social.practice import card_record

        return {"action": (await card_record(db, uid, body.kind, body.item))["action"]}
    return {}  # streak: from the stats


async def _new_code(db, doc: dict[str, Any]) -> str:
    for _ in range(8):
        code = S.new_code()
        try:
            await db[SHARE_CARDS].insert_one({"_id": code, **doc})
            return code
        except DuplicateKeyError:
            continue
    raise ApiError(503, "busy", "Please try again.")


def view(d: dict[str, Any]) -> dict[str, Any]:
    return {
        "code": d["_id"],
        "kind": d["kind"],
        "action": d["action"],
        "theme": d["theme"],
        "size": d.get("size", "square"),
        "showCollege": bool(d.get("college")),
        "photo": d.get("photo_mode", "initials"),
        "views": int(d.get("views") or 0),
        "createdAt": ms(d.get("created_at")),
        **links(d["_id"], d.get("ref")),
    }


def default_message(d: dict[str, Any]) -> str:
    return f"{d['action']}. {d['stats']['streak']}-day practice streak on nm7. Join me:"


@me.post("", status_code=201)
async def create(body: ShareIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    key = f"share-create:{uid}"
    await rate_limit.check(db, key, CREATE_RULES, "That’s a lot of cards today. Please try again tomorrow.")
    photo = None
    if body.photo == "upload":
        if not body.image:
            raise ApiError(400, "bad_photo", "Choose a photo for this card, or use your initials.")
        photo = Binary(clean_photo(body.image))  # a new 400x400 WebP: no EXIF, no location
    college = await college_name(db, uid) if body.show_college else None
    made = await _action(db, uid, body, college)
    summary = await points.summary(db, uid, weeks=12)
    st = summary["stats"]
    if body.kind == "streak":
        if st["currentStreak"] < 1:
            raise ApiError(409, "no_streak", "Practise something today to start your streak, then share it.")
        made["action"] = S.streak_text(st["currentStreak"])
    t = now()
    doc = {
        "user_id": uid,
        "kind": body.kind,
        "item": made.get("item", body.item),
        "action": made["action"],
        "problem": made.get("problem"),
        "theme": body.theme,
        "size": "square",
        "name": (auth.user.name or "").strip()[:60] or "Nm7 learner",
        "college": college,
        "photo_mode": body.photo,
        "photo": photo,
        "stats": {"streak": st["currentStreak"], "total": st["total"]},
        "grid": S.grid_levels(summary["grid"]),
        "ref": await referral_code(db, auth.user),
        "views": 0,
        "created_at": t,
    }
    await rate_limit.record(db, key)
    code = await _new_code(db, doc)
    doc["_id"] = code
    return {**view(doc), "message": default_message(doc)}


@me.get("")
async def mine(auth: CustomerAuth, db: DB) -> list[dict[str, Any]]:
    cur = db[SHARE_CARDS].find({"user_id": auth.user.id}, {"photo": 0, "grid": 0}).sort("created_at", -1).limit(200)
    return [view(d) async for d in cur]


async def delete_card(db, uid: str, code: str) -> bool:
    r = await db[SHARE_CARDS].delete_one({"_id": code, "user_id": uid})
    if not r.deleted_count:
        return False
    await db[SHARE_CARD_IMAGES].delete_many({"code": code})
    return True


@me.delete("/{code}", status_code=204)
async def delete(code: str, auth: CustomerAuth, db: DB) -> None:
    if not S.CODE_RE.match(code) or not await delete_card(db, auth.user.id, code):
        raise NOT_FOUND
    return None


# ---------- the image ----------


async def _photo(db, d: dict[str, Any]) -> tuple[bytes | None, str]:
    """The photo bytes and a stamp of which photo it is (the cache is drawn again when the stamp changes)."""
    if d.get("photo_mode") == "upload" and d.get("photo"):
        return bytes(d["photo"]), "upload"
    if d.get("photo_mode") == "profile":
        p = await db[PROFILE_PHOTOS].find_one({"_id": d["user_id"]}, {"data": 1, "updated_at": 1})
        if p and p.get("data"):
            return bytes(p["data"]), f"profile:{p.get('updated_at')}"
    return None, "none"


def card_data(d: dict[str, Any], photo: bytes | None) -> C.CardData:
    ln = links(d["_id"], d.get("ref"))
    return C.CardData(
        name=d["name"],
        initials=S.initials(d["name"]),
        streak=int(d["stats"]["streak"]),
        action=d["action"],
        grid=d.get("grid") or [],
        total=int(d["stats"]["total"]),
        link=ln["short"],
        url=ln["url"],
        theme=d["theme"],
        college=d.get("college"),
        photo=photo,
    )


async def image(db, d: dict[str, Any], size: str) -> bytes:
    photo, stamp = await _photo(db, d)
    key = f"{d['_id']}:{size}"
    cached = await db[SHARE_CARD_IMAGES].find_one({"_id": key})
    if cached and cached.get("stamp") == stamp:
        return bytes(cached["data"])
    png = await asyncio.to_thread(C.render, card_data(d, photo), size)
    await db[SHARE_CARD_IMAGES].replace_one(
        {"_id": key},
        {
            "code": d["_id"],
            "user_id": d["user_id"],
            "size": size,
            "stamp": stamp,
            "data": Binary(png),
            "created_at": now(),
        },
        upsert=True,
    )
    return png


# ---------- the public page ----------


async def _limited(db, request: Request, prefix: str, rules) -> None:
    key = f"{prefix}:{client_ip(request) or '-'}"
    await rate_limit.check(db, key, rules)
    await rate_limit.record(db, key)


async def _card(db, code: str, fields: dict | None = None) -> dict[str, Any]:
    d = await db[SHARE_CARDS].find_one({"_id": code}, fields) if S.CODE_RE.match(code or "") else None
    if not d:
        raise NOT_FOUND
    return d


def problem_path(p: dict[str, Any] | None) -> str | None:
    if not p:
        return None
    return S.practice_route(p["kind"], quote(p["id"], safe=""))


@public.get("/{code}")
async def page(code: str, request: Request, response: Response, db: DB) -> dict[str, Any]:
    response.headers.update(NOINDEX)
    await _limited(db, request, "share-page", PAGE_RULES)
    d = await _card(db, code, {"photo": 0, "grid": 0})
    await db[SHARE_CARDS].update_one({"_id": code}, {"$inc": {"views": 1}})
    ln = links(code, d.get("ref"))
    return {
        "code": code,
        "name": d["name"],
        "action": d["action"],
        "theme": d["theme"],
        "images": {"square": ln["square"], "tall": ln["tall"]},
        "problem": problem_path(d.get("problem")),
        "ref": d.get("ref"),
        "url": ln["url"],
    }


@public.get("/{code}/{size}.png")
async def png(code: str, size: str, request: Request, db: DB) -> Response:
    if size not in S.SIZES:
        raise NOT_FOUND
    await _limited(db, request, "share-image", IMAGE_RULES)
    d = await _card(db, code)
    data = await image(db, d, size)
    return Response(data, media_type="image/png", headers={**NOINDEX, "Cache-Control": "public, max-age=60"})


@public.get("/{code}/preview", include_in_schema=False)
async def preview(code: str, request: Request, db: DB) -> Response:
    from app.jobs.share import _page

    await _limited(db, request, "share-page", PAGE_RULES)
    d = (
        await db[SHARE_CARDS].find_one({"_id": code}, {"name": 1, "action": 1, "ref": 1})
        if S.CODE_RE.match(code)
        else None
    )
    if not d:
        return _page(
            title="This share isn’t on Nm7 any more · Nm7",
            desc="Practise coding, SQL and aptitude free on Nm7.",
            url=site(),
            image=f"{site()}/og-jobs-v2.png",
            alt="Nm7",
            status=404,
            body="<h1>This share isn’t on Nm7 any more</h1>",
            size=(1200, 630),
            robots="noindex, nofollow",
        )
    ln = links(code, d.get("ref"))
    title = f"{d['name']} on Nm7: {d['action']}"
    desc = "Practise coding, SQL and aptitude free on Nm7 and start your own streak."
    return _page(
        title=title[:120],
        desc=desc,
        url=f"{site()}/s/{code}",
        image=site() + ln["square"],
        alt=f"{d['name']}'s Nm7 practice card",
        status=200,
        body=f"<h1>{escape(d['name'])}</h1><p>{escape(d['action'])}</p>",
        size=(1080, 1080),
        robots="noindex, nofollow",
    )


# ---------- DPDP ----------


async def export(db, uid: str) -> dict[str, Any]:
    """For "Download my data": every card (without the image bytes) and the milestones offered."""
    cards = []
    async for d in db[SHARE_CARDS].find({"user_id": uid}, {"photo": 0}).sort("created_at", 1):
        cards.append(
            {
                **view(d),
                "name": d.get("name"),
                "college": d.get("college"),
                "stats": d.get("stats"),
                "photoAddedForThisCard": d.get("photo_mode") == "upload",
            }
        )
    marks = [
        {"milestone": m["key"], "at": ms(m.get("created_at")), "offeredAt": ms(m.get("shown_at"))}
        async for m in db[SOCIAL_MARKS].find({"user_id": uid, "kind": "milestone"}).sort("created_at", 1)
    ]
    offers = [
        {"offer": m["kind"].removeprefix("practice_"), "day": m.get("day"), "at": ms(m.get("created_at"))}
        async for m in db[SOCIAL_MARKS].find({"user_id": uid, "kind": {"$in": ["practice_panel", "practice_note"]}})
    ]
    return {"cards": cards, "milestones": marks, "practiceOffers": offers}


async def erase(db, uid: str) -> dict[str, int]:
    return {
        "share_cards": await _erase_cards(db, uid),
        "share_milestones": (await db[SOCIAL_MARKS].delete_many({"user_id": uid})).deleted_count,
    }
