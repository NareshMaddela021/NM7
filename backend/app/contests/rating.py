"""Contest rating (C3): an Elo-style number per student, starting at 1200, updated once per rated contest when its
results become final (FINAL_AFTER after the end), from the final ranks with disqualified entries left out.

The formula (a standard multi-player generalisation of Elo: every contest is N-1 pairwise games per person):

  E_i  = 1/(N-1) * sum over j != i of  1 / (1 + 10 ** ((R_j - R_i) / 400))      expected score, 0..1
  S_i  = 1/(N-1) * (people ranked below i  +  0.5 * other people sharing i's rank)  actual score, 0..1
  K_i  = 40 for the first 5 rated contests, 32 up to 15, 24 up to 30, then 16        shrinks with contests taken
  d_i  = round(K_i * (S_i - E_i))      (half away from zero), the new rating max(FLOOR, R_i + d_i)

Dividing by N-1 keeps one contest's change within K whatever the size of the contest. N counts only the rated
people of this contest (active accounts with a final, not disqualified entry); with fewer than 2 nothing changes. The
sum over j is taken over the distinct ratings present (people with the same rating give the same term), so a big
contest stays cheap: O(N * distinct ratings), not O(N^2). Ratings are whole numbers and every sum runs in a fixed
order, so the same contest always gives the same result.

Rated contests: only public ones (rules.is_public: a kind for audience "everyone" and no org_id, so never a college
or org contest, and never a draft, which is never final) whose Kind.rated is True (kinds.py: extra["rated"], default
True; a kind turns it off with {"rated": False}). A contest doc may also carry "rated": False (made unrated by hand).
A contest that is not public is left alone entirely: no rating, no badges, no marker.

When: service.finalise calls on_final right after the results are stored and the contest is marked final. The
automation pass's catch_up is the fallback (a crash, a contest that waited for the copy-check review, or one that
waited for an earlier contest).

Idempotent and crash-safe (`on_final` may run again for the same contest, from the finalisation and from the catch-up
in the automation pass):
  1. the plan: one contest_rating_history row per person (_id = contest:user) with the rating and the number of rated
     contests BEFORE this one, and after. Rows already stored are reused as they are, so a re-run plans the same
     numbers even when some ratings were already moved.
  2. apply: contest_ratings[user] is set to the row's `after` only while it still holds the row's `contests_before`
     (a compare-and-set on the count; a new person's first rating is an insert, and a duplicate means it was done).
     The values are absolute, never increments, so nothing is applied twice.
  3. once the badges are given too, the contest is marked rating.at; later calls return at once (an unrated
     contest is marked as well, with rating.rated False).
Contests are rated in the order they end (catch_up sorts by end_at; on_final waits while an earlier public final
contest is not handled yet). While a contest still has open copy-check flags (contest_flags state "open") or entries
waiting for Admin's Keep / Disqualify (contest_entries review "pending") its rating and badges wait, and so do later
contests, so a later Disqualify can never leave a rating computed with that entry in it.

DPDP: contest_ratings and contest_rating_history are in the retention schedule (3 years after the last rated
contest), in "Download my data" and erased with the account (app/contests/record.py export / erase). The rating shows
on the Job Profile only when the student turns on "Show my contest rating" (privacy.contestRating, off by default).
"""

import logging
import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pymongo.errors import DuplicateKeyError

from app.contests import kinds as K
from app.contests import rules as RU
from app.core.db import CONTEST_ENTRIES, CONTEST_FLAGS, CONTEST_RATING_HISTORY, CONTEST_RATINGS, CONTESTS
from app.core.time import now
from app.trust import retention as R

log = logging.getLogger("nm7.contests.rating")

START = 1200
SCALE = 400
FLOOR = 100  # never below this, so a long bad run can't go to 0 or negative
K_STEPS = ((5, 40), (15, 32), (30, 24))  # (rated contests before this one <, K)
K_MIN = 16

R.register(R.DataType("contest_ratings", "Contest rating (your current rating and how many rated contests you took)",
                      1095, 365, 1825, CONTEST_RATINGS, field="updated_at", user_field="_id",
                      note="Deleted 3 years after your last rated contest, or with the account"))  # fmt: skip
R.register(R.DataType("contest_rating_history", "Contest rating history (rating before and after each rated contest)",
                      1095, 365, 1825, CONTEST_RATING_HISTORY, field="at",
                      note="Deleted 3 years after the contest, or with the account"))  # fmt: skip


# ---------- the maths (no database) ----------


def k_factor(contests_before: int) -> int:
    for below, k in K_STEPS:
        if contests_before < below:
            return k
    return K_MIN


def win_chance(r_me: float, r_other: float) -> float:
    """Elo's expected score of one game against one other person."""
    return 1.0 / (1.0 + 10.0 ** ((r_other - r_me) / SCALE))


def expected(r_me: int, ratings: list[int]) -> float:
    """E_i against everyone else in `ratings` (which includes r_me once, for the person themself)."""
    n = len(ratings)
    if n < 2:
        return 0.5
    counts: dict[int, int] = {}
    for r in ratings:
        counts[r] = counts.get(r, 0) + 1
    counts[r_me] -= 1  # not against myself
    total = 0.0
    for r in sorted(counts):
        if counts[r]:
            total += counts[r] * win_chance(r_me, r)
    return total / (n - 1)


def actual(rank: int, ranks: list[int]) -> float:
    """S_i from the final ranks: 1 for everyone ranked below, 0.5 for everyone else sharing the rank."""
    n = len(ranks)
    if n < 2:
        return 0.5
    below = sum(1 for r in ranks if r > rank)
    same = sum(1 for r in ranks if r == rank) - 1
    return (below + 0.5 * same) / (n - 1)


def round_half_away(x: float) -> int:
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


@dataclass(frozen=True)
class Seat:
    """One rated person in one contest: the final rank and the rating state before it."""

    uid: str
    rank: int
    before: int = START
    contests_before: int = 0


@dataclass(frozen=True)
class Change:
    uid: str
    rank: int
    before: int
    after: int
    delta: int
    k: int
    contests_before: int
    expected: float
    actual: float


def plan(seats: list[Seat]) -> dict[str, Change]:
    """The new rating of everyone in one contest. Fewer than 2 people: no change for anyone."""
    if len(seats) < 2:
        return {}
    ratings = [s.before for s in seats]
    ranks = [s.rank for s in seats]
    out: dict[str, Change] = {}
    for s in sorted(seats, key=lambda x: x.uid):
        e, a, k = expected(s.before, ratings), actual(s.rank, ranks), k_factor(s.contests_before)
        d = round_half_away(k * (a - e))
        after = max(FLOOR, s.before + d)
        out[s.uid] = Change(s.uid, s.rank, s.before, after, after - s.before, k, s.contests_before, round(e, 4),
                            round(a, 4))  # fmt: skip
    return out


def is_rated(kind: K.Kind | None, contest: dict[str, Any] | None = None) -> bool:
    """Kind.rated, and (given the contest) only a public one not made unrated by hand."""
    if contest is not None and (contest.get("rated") is False or not RU.is_public(contest)):
        return False
    return bool(kind and kind.rated)


def kind_of(c: dict[str, Any]) -> K.Kind | None:
    try:
        return K.get(c.get("kind"))
    except KeyError:
        return None


# ---------- with the database ----------


async def final_ranks(db, c: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """([{rank, result}], total) from the stored final rows: disqualified entries left out BEFORE ranking, deleted or
    disabled accounts left out (as on the final board, app/contests/board.py)."""
    from app.contests import board as B
    from app.contests import scoring as S

    rs, dq = await B.stored_results(db, c["_id"])
    ppl = await B.people(db, c["_id"], [r.uid for r in rs])
    rs = [r for r in rs if r.uid in ppl]
    ranked = S.rank(rs, ppl, dq)
    return ranked, len(ranked)


async def _state(db, uids: list[str]) -> dict[str, dict[str, Any]]:
    if not uids:
        return {}
    return {d["_id"]: d async for d in db[CONTEST_RATINGS].find({"_id": {"$in": uids}})}


async def _apply(db, row: dict[str, Any], t: datetime) -> bool:
    """Compare-and-set: move the rating only while it is still the one this contest started from."""
    uid, before_n = row["user_id"], int(row["contests_before"])
    upd = {"$set": {"rating": row["after"], "contests": before_n + 1, "last_contest": row["contest_id"],
                    "updated_at": t}, "$max": {"best": row["after"]}}  # fmt: skip
    try:
        if before_n == 0:
            r = await db[CONTEST_RATINGS].update_one({"_id": uid, "contests": 0}, upd, upsert=True)
        else:
            r = await db[CONTEST_RATINGS].update_one({"_id": uid, "contests": before_n}, upd)
    except DuplicateKeyError:  # the first rating was already stored (a re-run)
        return False
    return bool(r.matched_count or r.upserted_id)


async def rate(db, c: dict[str, Any], at: datetime | None = None) -> dict[str, Any]:
    """Rate one final contest (steps 1 to 3 above). Returns {rated, changed, skipped}."""
    t = at or now()
    cid = c["_id"]
    if (c.get("rating") or {}).get("at"):
        return {"rated": 0, "changed": 0, "skipped": "done"}
    if not is_rated(kind_of(c), c):
        return {"rated": 0, "changed": 0, "skipped": "unrated"}
    ranked, total = await final_ranks(db, c)
    stored = {d["user_id"]: d async for d in db[CONTEST_RATING_HISTORY].find({"contest_id": cid})}
    state = await _state(db, [r["result"].uid for r in ranked if r["result"].uid not in stored])
    seats = []
    for r in ranked:
        uid = r["result"].uid
        if uid in stored:
            seats.append(Seat(uid, r["rank"], int(stored[uid]["before"]), int(stored[uid]["contests_before"])))
        else:
            st = state.get(uid) or {}
            seats.append(Seat(uid, r["rank"], int(st.get("rating") or START), int(st.get("contests") or 0)))
    changes = plan(seats)
    rows = []
    for ch in changes.values():
        if ch.uid in stored:
            rows.append(stored[ch.uid])
            continue
        row = {"_id": f"{cid}:{ch.uid}", "contest_id": cid, "user_id": ch.uid, "kind": c.get("kind"),
               "title": c.get("title") or "", "rank": ch.rank, "total": total, "before": ch.before, "after": ch.after,
               "delta": ch.delta, "k": ch.k, "contests_before": ch.contests_before, "expected": ch.expected,
               "actual": ch.actual, "contest_end": c.get("end_at"), "at": t}  # fmt: skip
        try:
            await db[CONTEST_RATING_HISTORY].insert_one(row)
        except DuplicateKeyError:  # another run stored it meanwhile: use that one
            row = await db[CONTEST_RATING_HISTORY].find_one({"_id": row["_id"]}) or row
        rows.append(row)
    changed = 0
    for row in sorted(rows, key=lambda x: x["user_id"]):
        changed += await _apply(db, row, t)
    log.info("contest rating: %s rated %d people (%d moved)", cid, len(rows), changed)
    return {"rated": len(rows), "changed": changed, "skipped": None}


async def under_review(db, cid: str) -> bool:
    """Copy-check flags still open (or entries waiting for Admin's Keep / Disqualify): the final ranks may still lose
    a disqualified entry, so the rating and badges wait (the safe choice: never rate with someone later removed)."""
    if await db[CONTEST_FLAGS].find_one({"contest_id": cid, "state": "open"}, {"_id": 1}):
        return True
    return bool(await db[CONTEST_ENTRIES].find_one({"contest_id": cid, "review": "pending"}, {"_id": 1}))


async def earlier_waiting(db, c: dict[str, Any]) -> bool:
    """An earlier public final contest is not handled yet (it waits for its review): this one waits for it, so ratings
    always build in the order contests end. catch_up handles them oldest first."""
    if not c.get("end_at"):
        return False
    q = {"status": "final", "rating.at": {"$exists": False}, "end_at": {"$lt": c["end_at"]}, **RU.public_query()}
    return bool(await db[CONTESTS].find_one(q, {"_id": 1}))


async def on_final(db, contest: dict[str, Any] | str, at: datetime | None = None) -> dict[str, Any]:
    """Call once a contest's final rows (contest_entries) are stored and it is marked final. Safe to call again.
    Rates it (rated kinds only) and gives the per-contest badges and the 4-week streak badge."""
    from app.contests import badges

    c = await db[CONTESTS].find_one({"_id": contest}) if isinstance(contest, str) else contest
    if not c or c.get("status") != "final":
        return {"rated": 0, "changed": 0, "skipped": "not_final", "badges": 0}
    if not RU.is_public(c):  # college / org contests: never rated, no badges, not even marked
        return {"rated": 0, "changed": 0, "skipped": "not_public", "badges": 0}
    if (c.get("rating") or {}).get("at"):
        return {"rated": 0, "changed": 0, "skipped": "done", "badges": 0}
    if await under_review(db, c["_id"]):
        return {"rated": 0, "changed": 0, "skipped": "under_review", "badges": 0}
    if await earlier_waiting(db, c):
        return {"rated": 0, "changed": 0, "skipped": "waiting", "badges": 0}
    out = await rate(db, c, at)
    out["badges"] = await badges.award(db, c, at)
    mark = {"rating.at": at or now(), "rating.people": out["rated"], "rating.rated": out["skipped"] is None}
    await db[CONTESTS].update_one({"_id": c["_id"]}, {"$set": mark})  # only now: a crash before this re-runs all
    return out


async def catch_up(db, at: datetime | None = None, limit: int = 20) -> int:
    """The automation pass: final contests not handled yet (no rating.at), oldest end first. Returns how many."""
    n = 0
    q = {"status": "final", "rating.at": {"$exists": False}, **RU.public_query()}
    for c in [x async for x in db[CONTESTS].find(q).sort("end_at", 1).limit(limit)]:
        try:
            out = await on_final(db, c, at)
            if out["skipped"] in ("under_review", "waiting"):
                break  # keep the order: a later contest waits until this one's review is done
            n += 1
        except Exception:  # one bad contest must not stop the pass; the next pass tries again
            log.exception("contest rating: %s failed", c.get("_id"))
            break  # keep the order: never rate a later contest before an earlier one
    return n


async def rating_of(db, uid: str) -> dict[str, Any]:
    d = await db[CONTEST_RATINGS].find_one({"_id": uid}) or {}
    return {"rating": int(d.get("rating") or START), "contests": int(d.get("contests") or 0),
            "best": int(d["best"]) if d.get("best") else None, "rated": bool(d.get("contests"))}  # fmt: skip
