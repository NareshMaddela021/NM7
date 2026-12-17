"""Leaderboards (PR D of the social plan, free): my college's board (This week / This month / All time, branch and
year filters, my own row pinned), the all-colleges ranking (average points per active student over 30 days, at least
20 active students) and the weekly snapshot. The rules are in app/social/ranking.py; points come from PR A's server
ledger (points_days, IST days); colleges and consent from PR C's college memberships.

  GET /api/me/leaderboard?period=week|month|all&branch=&year=
        {state, college, period, start, end, filters, branches, years, rows, me, total, hidden, lastWeek}
        state "ok", or "no_college" (no college joined with consent) / "unverified" (joined, not verified yet: the
        board shows names, so only verified members of the college see it) with no rows.
  GET /api/me/leaderboard/colleges      {start, end, minActive, rows, mine}
  GET /api/me/leaderboard/settings      {hidden, consentText}
  PUT /api/me/leaderboard/settings {hidden}
        "Hide me from leaderboards": on until the student turns it off, which records the consent words and the time
        (users.leaderboard_show, users.leaderboard_consent). Turning it on again removes the person from the stored
        weekly snapshots too.

Blocks (app/social/friends.py): a person I blocked, or who blocked me, is left out of the rows I see (after ranking,
so everyone's rank stays the same for everyone); they still count in the ranking itself.

Cheap reads: one aggregation over points_days per board (index day + user_id / user_id + day), kept in memory for
CACHE_TTL (2 minutes) per scope and period (filters and blocks are applied to the cached list); the all-colleges
ranking is kept for COLLEGES_TTL (15 minutes). The rows a read returns are checked against the accounts again (one
_id lookup), so someone who just hid themselves never shows, even from another server's cache.

Reuse (Contests): a board is a Scope + Period + Filters ranked by a points source. SCOPES maps a scope kind to its
entries loader (college: verified, consented, shown members) and SOURCES a source name to its points loader
(practice: the points ledger); `ranked` and ranking.board work for any of them. A contest adds its scope (its
participants) and source (its scores) and uses ranking.custom(start, end) as its period.

Weekly snapshot: the automation pass calls `weekly_if_due`; once the IST week is over (from Monday) it stores, under
the heavy lease, the top 10 of every college's week board and the all-colleges ranking at the end of that week
(leaderboard_weeks, one doc per college per week and one for all colleges).

DPDP: shown only with the student's consent (opt-in; the setting holds the exact words and when), only name, college,
branch and year (plus rank and points), only to verified members of the same college. leaderboard_weeks is in the
retention schedule (1 year, "leaderboard_weeks"), in "Download my data" (export: my setting and my rows in stored
weeks) and erased with the account (erase: my rows are removed from every stored week); the setting lives on the
account and goes with it.
"""

import logging
import time
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Query

from app.auth.deps import CustomerAuth
from app.college import invite_proof as IP
from app.core.db import DB, FRIEND_BLOCKS, LEADERBOARD_WEEKS, MEMBERSHIPS, ORGANIZATIONS, POINTS_DAYS, USERS
from app.core.schemas import CamelModel
from app.core.time import now
from app.me.service import ms
from app.social import ranking as RK
from app.social.ranking import Entry, Filters, Period, Scope
from app.trust import retention as R

log = logging.getLogger("nm7.leaderboards")

me = APIRouter(prefix="/api/me/leaderboard", tags=["leaderboards"])

CACHE_TTL = 120.0  # seconds: one college board per period
COLLEGES_TTL = 900.0  # seconds: the all-colleges ranking
CHUNK = 1000  # ids per $in
_cache: dict[str, tuple[float, Any]] = {}


async def _erase_weeks(db, uid: str) -> int:
    """The person's rows go from every stored week (the week docs themselves stay for the others)."""
    r = await db[LEADERBOARD_WEEKS].update_many({"rows.user_id": uid}, {"$pull": {"rows": {"user_id": uid}}})
    return r.modified_count


R.register(
    R.DataType(
        "leaderboard_weeks",
        "Weekly leaderboard snapshots (each college's top 10 of the week and the all-colleges ranking)",
        365,
        30,
        730,
        LEADERBOARD_WEEKS,
        field="created_at",
        user_field="rows.user_id",
        erase=_erase_weeks,
        note="Deleted 1 year after the week; your rows go when you hide yourself or delete your account",
    )
)


# ---------- cache ----------


def _get(key: str) -> Any:
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    _cache.pop(key, None)
    return None


def _put(key: str, value: Any, ttl: float) -> Any:
    if len(_cache) > 2000:  # never grows without end: drop what has run out, then the oldest
        t = time.monotonic()
        for k in [k for k, (exp, _) in _cache.items() if exp <= t] or list(_cache)[:500]:
            _cache.pop(k, None)
    _cache[key] = (time.monotonic() + ttl, value)
    return value


def forget(scope: Scope | None = None) -> None:
    """Drop cached boards (one scope's, or all)."""
    if scope is None:
        _cache.clear()
        return
    for k in [k for k in _cache if k.startswith(f"board|{scope.key()}|")]:
        _cache.pop(k, None)
    _cache.pop(f"entries|{scope.key()}", None)


# ---------- loading ----------


def _chunks(xs: list[str]) -> list[list[str]]:
    return [xs[i : i + CHUNK] for i in range(0, len(xs), CHUNK)]


async def _accounts(db, uids) -> dict[str, dict[str, Any]]:
    proj = {"name": 1, "role": 1, "deleted_at": 1, "disabled_at": 1, "leaderboard_show": 1}
    out: dict[str, dict[str, Any]] = {}
    for part in _chunks(sorted(set(uids))):
        async for u in db[USERS].find({"_id": {"$in": part}}, proj):
            out[u["_id"]] = u
    return out


def _live_college(o: dict[str, Any] | None, demo_ok: bool = False) -> bool:
    """A real, active college. The demo college (app/orgs/demo.py) only with demo_ok: its own made-up students see
    its board in a demo; it is never in the all-colleges ranking, the weekly snapshots or anyone real's board."""
    return (bool(o) and o.get("type") == "college" and o.get("status", "active") == "active"
            and (demo_ok or not o.get("demo")))  # fmt: skip


async def college_entries(db, org_id: str | None, demo_ok: bool = False) -> list[Entry]:
    """The college board's entries (ranking.entries): verified, consented, approved members, shown accounts."""
    o = org_id and await db[ORGANIZATIONS].find_one({"_id": org_id}, {"name": 1, "type": 1, "status": 1, "demo": 1})
    if not _live_college(o, demo_ok):
        return []
    q = {"org_id": org_id, "left_at": None, "consent.given": True,
         **IP.verified_query(await IP.invited_membership_ids(db, org_id))}  # fmt: skip
    members = [m async for m in db[MEMBERSHIPS].find(q, {"user_id": 1, "left_at": 1, "consent": 1, "approval": 1,
                                                          "college": 1})]  # fmt: skip
    members = await IP.apply_invites(db, members)  # PR IV: verified by the college's list (bulk invite)
    users = await _accounts(db, [m["user_id"] for m in members])
    return RK.entries(members, users, o["name"])


async def practice_points(db, uids: list[str], per: Period) -> dict[str, int]:
    """{uid: points} over the period's IST days from the points ledger's day totals (one aggregation per chunk)."""
    out: dict[str, int] = {}
    day: dict[str, str] = {"$lte": per.end}
    if per.start:
        day["$gte"] = per.start
    for part in _chunks(list(uids)):
        rows = await db[POINTS_DAYS].aggregate([
            {"$match": {"user_id": {"$in": part}, "day": day}},
            {"$group": {"_id": "$user_id", "points": {"$sum": "$points"}}},
        ])  # fmt: skip
        async for r in rows:
            out[r["_id"]] = int(r["points"] or 0)
    return out


Loader = Callable[[Any, str | None], Awaitable[list[Entry]]]
Source = Callable[[Any, list[str], Period], Awaitable[dict[str, int]]]


async def demo_college_entries(db, org_id: str | None) -> list[Entry]:
    """D3: the demo college's own board (only a demo student of it ever asks for this scope)."""
    return await college_entries(db, org_id, demo_ok=True)


SCOPES: dict[str, Loader] = {"college": college_entries, "demo_college": demo_college_entries}
SOURCES: dict[str, Source] = {"practice": practice_points}
# Sources whose points belong to one scope (a contest's scores): they are called with scope=... as well
SCOPED: set[str] = set()


async def entries_for(db, scope: Scope) -> list[Entry]:
    key = f"entries|{scope.key()}"
    hit = _get(key)
    if hit is not None:
        return hit
    return _put(key, await SCOPES[scope.kind](db, scope.id), CACHE_TTL)


async def ranked(db, scope: Scope, per: Period, source: str = "practice") -> tuple[list[Entry], dict[str, int]]:
    """(entries, points) of a board, cached CACHE_TTL per scope, period and source."""
    key = f"board|{scope.key()}|{per.key()}|{source}"
    hit = _get(key)
    if hit is not None:
        return hit
    es = await entries_for(db, scope)
    uids = [e.uid for e in es]
    if not es:
        pts = {}
    elif source in SCOPED:
        pts = await SOURCES[source](db, uids, per, scope=scope)  # type: ignore[call-arg]
    else:
        pts = await SOURCES[source](db, uids, per)
    return _put(key, (es, pts), CACHE_TTL)


async def blocked_with(db, uid: str) -> set[str]:
    """People I blocked or who blocked me (friends' block rules)."""
    out: set[str] = set()
    async for b in db[FRIEND_BLOCKS].find({"$or": [{"blocker": uid}, {"blocked": uid}]}, {"blocker": 1, "blocked": 1}):
        out.add(b["blocked"] if b["blocker"] == uid else b["blocker"])
    return out


async def _still_shown(db, uids: list[str]) -> set[str]:
    users = await _accounts(db, uids)
    return {u for u, d in users.items() if RK.active_account(d) and RK.shown(d)}


async def my_membership(db, uid: str, demo_ok: bool = False) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """My college membership (joined with consent, approved, not left) and its college: a verified one first. The
    demo college counts only for a demo person (demo_ok)."""
    q = {"user_id": uid, "left_at": None, "consent.given": True, "approval": {"$nin": ["pending", "rejected"]}}
    ms_ = await IP.apply_invites(db, await db[MEMBERSHIPS].find(q).to_list(None))
    if not ms_:
        return None
    orgs = {o["_id"]: o async for o in db[ORGANIZATIONS].find({"_id": {"$in": [m["org_id"] for m in ms_]}})}
    pairs = [(m, orgs[m["org_id"]]) for m in ms_ if _live_college(orgs.get(m["org_id"]), demo_ok)]
    if not pairs:
        return None
    pairs.sort(key=lambda p: (RK.eligible_member(p[0]), p[0].get("joined_at") or now()), reverse=True)
    return pairs[0]


# ---------- the all-colleges ranking ----------


async def _all_entries(db) -> tuple[dict[str, list[Entry]], dict[str, str]]:
    """Every college's board entries ({org: [Entry]}) and names, from one pass over verified memberships."""
    q = {"left_at": None, "consent.given": True, **IP.verified_query(await IP.invited_membership_ids(db))}
    proj = {"user_id": 1, "org_id": 1, "left_at": 1, "consent": 1, "approval": 1, "college": 1}
    by_org: dict[str, list[dict[str, Any]]] = {}
    seen: set[str] = set()
    found = await IP.apply_invites(db, await db[MEMBERSHIPS].find(q, proj).to_list(None))  # PR IV: bulk invite joins
    for m in found:
        if m["user_id"] in seen:  # one college per student
            continue
        seen.add(m["user_id"])
        by_org.setdefault(m["org_id"], []).append(m)
    names: dict[str, str] = {}
    for part in _chunks(list(by_org)):
        async for o in db[ORGANIZATIONS].find({"_id": {"$in": part}}, {"name": 1, "type": 1, "status": 1, "demo": 1}):
            if _live_college(o):
                names[o["_id"]] = o["name"]
    users = await _accounts(db, list(seen))
    return {org: RK.entries(ms_, users, names[org]) for org, ms_ in by_org.items() if org in names}, names


async def _day_totals(db, per: Period) -> dict[str, dict[str, int]]:
    """{uid: {points, count}} over the period's days, for everyone with a row (index day + user_id)."""
    day: dict[str, str] = {"$lte": per.end}
    if per.start:
        day["$gte"] = per.start
    rows = await db[POINTS_DAYS].aggregate([
        {"$match": {"day": day}},
        {"$group": {"_id": "$user_id", "points": {"$sum": "$points"}, "count": {"$sum": "$count"}}},
    ])  # fmt: skip
    return {r["_id"]: {"points": int(r["points"] or 0), "count": int(r["count"] or 0)} async for r in rows}


async def all_colleges(db, today: str) -> dict[str, Any]:
    """{period, boards, names, stats, ranked} for the 30 days ending `today`, cached COLLEGES_TTL."""
    key = f"colleges|{today}"
    hit = _get(key)
    if hit is not None:
        return hit
    per = RK.last_days(today)
    boards, names = await _all_entries(db)
    days = await _day_totals(db, per)
    stats = RK.college_stats({o: [e.uid for e in es] for o, es in boards.items()}, days)
    out = {"period": per, "boards": boards, "names": names, "stats": stats, "ranked": RK.rank_colleges(stats, names)}
    return _put(key, out, COLLEGES_TTL)


# ---------- student ----------


class SettingsIn(CamelModel):
    hidden: bool


def _int(v: str | None) -> int | None:
    try:
        return int(v) if v not in (None, "") else None
    except ValueError:
        return None


@me.get("")
async def my_board(
    auth: CustomerAuth,
    db: DB,
    period: Literal["week", "month", "all"] = "week",
    branch: str | None = Query(None, max_length=80),
    year: str | None = Query(None, max_length=6),
) -> dict[str, Any]:
    uid = auth.user.id
    today = RK.today_ist(now())
    per = RK.period(period, today)
    u = await db[USERS].find_one({"_id": uid}, {"leaderboard_show": 1})
    base: dict[str, Any] = {"period": period, "start": per.start, "end": per.end, "hidden": not RK.shown(u),
                            "consentText": RK.CONSENT_TEXT, "rows": [], "me": None, "total": 0, "branches": [],
                            "years": [], "filters": {"branch": None, "year": None}, "lastWeek": None}  # fmt: skip
    mine = await my_membership(db, uid, demo_ok=bool(getattr(auth.user, "demo", False)))
    if not mine:
        return {**base, "state": "no_college", "college": None}
    m, o = mine
    college = {"id": o["_id"], "name": o["name"]}
    if not RK.eligible_member(m):
        return {**base, "state": "unverified", "college": college}
    scope = Scope("demo_college" if o.get("demo") else "college", o["_id"])
    es, pts = await ranked(db, scope, per)
    f = Filters(branch=(branch or "").strip() or None, year=_int(year))
    hide = await blocked_with(db, uid)
    me_entry = RK.entry_of(m, {"_id": uid, "name": auth.user.name}, o["name"])
    me_points = pts.get(uid)
    if me_points is None:
        me_points = (await practice_points(db, [uid], per)).get(uid, 0)
    # the rows to show are checked against the accounts again: someone who just hid themselves (on any server's
    # cache) never shows; ranks stay as cached until the cache runs out
    cand = [r["entry"].uid for r in RK.rank(es, pts, f) if r["entry"].uid not in hide][: RK.TOP]
    still = await _still_shown(db, cand)
    hide |= {i for i in cand if i not in still and i != uid}
    out = RK.board(es, pts, me=uid, filters=f, hide=hide, me_entry=me_entry, me_points=me_points)
    week = RK.previous_week(today)
    snap = await db[LEADERBOARD_WEEKS].find_one({"_id": f"college:{o['_id']}:{week.start}"})
    on_board = {e.uid for e in es} & (await _still_shown(db, [r["user_id"] for r in (snap or {}).get("rows", [])]))
    last = None
    if snap:
        last = {"start": week.start, "end": week.end, "rows": RK.snapshot_rows(snap, on_board - hide, uid)}
    return {
        **base,
        **RK.choices(es),
        "state": "ok",
        "college": college,
        "filters": f.out(),
        "rows": out["rows"],
        "me": out["me"],
        "total": out["total"],
        "lastWeek": last,
    }


@me.get("/colleges")
async def colleges(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    today = RK.today_ist(now())
    data = await all_colleges(db, today)
    per: Period = data["period"]
    mine = await my_membership(db, auth.user.id)
    org, name = (mine[1]["_id"], mine[1]["name"]) if mine and RK.eligible_member(mine[0]) else (None, "")
    return {
        "start": per.start,
        "end": per.end,
        "minActive": RK.MIN_ACTIVE,
        "days": RK.COLLEGES_DAYS,
        "rows": [RK.college_out(r) for r in data["ranked"][: RK.TOP]],
        "mine": RK.my_college(data["stats"], data["ranked"], org, name),
    }


@me.get("/settings")
async def get_settings_(auth: CustomerAuth, db: DB) -> dict[str, Any]:
    u = await db[USERS].find_one({"_id": auth.user.id}, {"leaderboard_show": 1})
    return {"hidden": not RK.shown(u), "consentText": RK.CONSENT_TEXT}


@me.put("/settings")
async def save_settings(body: SettingsIn, auth: CustomerAuth, db: DB) -> dict[str, Any]:
    uid = auth.user.id
    t = now()
    consent = {"given": not body.hidden, "text": RK.CONSENT_TEXT, "at": t}
    await db[USERS].update_one({"_id": uid}, {"$set": {"leaderboard_show": not body.hidden,
                                                       "leaderboard_consent": consent}})  # fmt: skip
    if body.hidden:
        await _erase_weeks(db, uid)
    mine = await my_membership(db, uid)
    if mine:
        forget(Scope("college", mine[1]["_id"]))
    _cache.pop(f"colleges|{RK.today_ist(t)}", None)
    return {"hidden": body.hidden, "consentText": RK.CONSENT_TEXT}


# ---------- the weekly snapshot ----------


async def snapshot(db, week: Period, at: datetime | None = None) -> int:
    """Store the week's snapshot (replacing one made before for the same week); returns the docs written."""
    t = at or now()
    boards, names = await _all_entries(db)
    uids = [e.uid for es in boards.values() for e in es]
    week_points = await practice_points(db, uids, Period("week", week.start, week.end)) if uids else {}
    days = await _day_totals(db, RK.last_days(week.end))
    stats = RK.college_stats({o: [e.uid for e in es] for o, es in boards.items()}, days)
    cols = RK.rank_colleges(stats, names)
    docs = RK.snapshot_docs(week, boards, week_points, cols, t)
    for d in docs:  # the all-colleges doc is last: it marks the week as done
        await db[LEADERBOARD_WEEKS].replace_one({"_id": d["_id"]}, d, upsert=True)
    return len(docs)


async def weekly_if_due(db, at: datetime | None = None) -> int:
    """From Monday (IST): last week's snapshot, once (heavy lease). Returns the docs written (0 when not due)."""
    from app.core.heavy import heavy_or_skip

    t = at or now()
    week = RK.previous_week(RK.today_ist(t))
    if await db[LEADERBOARD_WEEKS].find_one({"_id": f"colleges:{week.start}"}, {"_id": 1}):
        return 0
    async with heavy_or_skip(db) as ok:
        if not ok:
            return 0
        n = await snapshot(db, week, t)
    log.info("leaderboards: snapshot of the week from %s (%d docs)", week.start, n)
    return n


# ---------- DPDP ----------


async def export(db, uid: str) -> dict[str, Any]:
    """For "Download my data": my setting (with the consent words and when) and my rows in stored weeks."""
    u = await db[USERS].find_one({"_id": uid}, {"leaderboard_show": 1, "leaderboard_consent": 1}) or {}
    c = u.get("leaderboard_consent") or {}
    weeks = []
    async for d in db[LEADERBOARD_WEEKS].find({"rows.user_id": uid}).sort("week", 1):
        r = next((x for x in d.get("rows") or [] if x.get("user_id") == uid), None)
        if r:
            weeks.append({"week": d["week"], "end": d.get("end"), "rank": r.get("rank"), "points": r.get("points"),
                          "name": r.get("name"), "college": r.get("college"), "branch": r.get("branch"),
                          "year": r.get("year")})  # fmt: skip
    return {
        "hiddenFromLeaderboards": not RK.shown(u),
        "consent": {"given": bool(c.get("given")), "text": c.get("text"), "at": ms(c.get("at"))} if c else None,
        "weeklySnapshots": weeks,
    }


async def erase(db, uid: str) -> dict[str, int]:
    """With the account: my rows in every stored week (the setting goes with the account itself)."""
    return {"leaderboard_weeks": await _erase_weeks(db, uid)}
