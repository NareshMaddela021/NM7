"""The contest board, and the contest Scope / Source in #515's leaderboard registries (app/social/leaderboards.py):

  SCOPES["contest"]   (db, contest_id) -> [ranking.Entry]: everyone with a counted submit, name and college
                      ("Anonymous" and no college for people who chose Show as Anonymous)
  SOURCES["contest"]  (db, uids, period, scope=Scope("contest", id)) -> {uid: score}  (in SCOPED: it needs the scope)

leaderboards.ranked(db, Scope("contest", id), period, "contest") therefore works like any board (points only). The
contest page itself uses `standings`, which also breaks ties by time (scoring.rank): live from the submissions while
the contest runs (kept LIVE_TTL, the page refreshes every 30 s), from the stored final rows (contest_entries) once
the results are final.

Who is shown: the contest's participants whose account is still active (deleted or disabled accounts drop out),
minus people blocked either way (left out after ranking, so ranks stay the same for everyone), minus disqualified
entries (left out before ranking, in the final results). Rows: rank, name, college, score, solved, time only.
"""

import time
from typing import Any

from app.college import joinrules as J
from app.contests import rules as RU
from app.contests import scoring as S
from app.core.db import (
    CONTEST_ENTRIES,
    CONTEST_PROBLEMS,
    CONTEST_REGISTRATIONS,
    CONTEST_SUBMISSIONS,
    CONTESTS,
    MEMBERSHIPS,
    ORGANIZATIONS,
    USERS,
)
from app.core.time import now
from app.social import leaderboards as LB
from app.social import ranking as RK
from app.social.ranking import Entry, Period, Scope

LIVE_TTL = 20.0  # seconds a live board is kept in memory (the page asks every 30 s)
_live: dict[str, tuple[float, Any]] = {}


def forget(contest_id: str | None = None) -> None:
    if contest_id is None:
        _live.clear()
    else:
        _live.pop(contest_id, None)


async def colleges_of(db, uids: list[str]) -> dict[str, str]:
    """{uid: college name} from verified, consented college memberships (the first one found per person)."""
    out: dict[str, str] = {}
    if not uids:
        return out
    q = {"user_id": {"$in": uids}, "left_at": None, "consent.given": True, "college.status": J.VERIFIED}
    ms_ = [m async for m in db[MEMBERSHIPS].find(q, {"user_id": 1, "org_id": 1})]
    orgs = {o["_id"]: o.get("name") or "" async for o in db[ORGANIZATIONS].find(
        {"_id": {"$in": list({m["org_id"] for m in ms_})}, "type": "college"}, {"name": 1})}  # fmt: skip
    for m in ms_:
        if m["user_id"] not in out and orgs.get(m["org_id"]):
            out[m["user_id"]] = orgs[m["org_id"]]
    return out


async def people(db, contest_id: str, uids: list[str]) -> dict[str, S.Person]:
    """{uid: Person} for active accounts only, with the person's per-contest Anonymous choice."""
    uids = sorted(set(uids))
    if not uids:
        return {}
    users = {u["_id"]: u async for u in db[USERS].find(
        {"_id": {"$in": uids}}, {"name": 1, "role": 1, "deleted_at": 1, "disabled_at": 1})}  # fmt: skip
    anon = {r["user_id"]: bool(r.get("anonymous")) async for r in db[CONTEST_REGISTRATIONS].find(
        {"contest_id": contest_id, "user_id": {"$in": uids}}, {"user_id": 1, "anonymous": 1})}  # fmt: skip
    cols = await colleges_of(db, uids)
    return {u: S.person_of(d, cols.get(u, ""), anon.get(u, False)) for u, d in users.items() if RK.active_account(d)}


async def counted_subs(db, contest_id: str) -> list[dict[str, Any]]:
    q = {"contest_id": contest_id, "practice": {"$ne": True}}
    return [s async for s in db[CONTEST_SUBMISSIONS].find(q, {"user_id": 1, "pid": 1, "verdict": 1, "at": 1})]


async def points_of(db, contest_id: str) -> dict[str, int]:
    return {p["_id"]: int(p.get("points") or 0) async for p in db[CONTEST_PROBLEMS].find(
        {"contest_id": contest_id}, {"points": 1})}  # fmt: skip


def scoring_of(c: dict[str, Any]) -> str:
    """The contest's scoring rule: stored on it, else its kind's (the Aptitude Sprint's "sprint"), else C1's."""
    from app.contests import kinds as K

    kind = K.KINDS.get(c.get("kind") or "")
    return c.get("scoring") or (kind.scoring if kind else "solved_time")


async def live_results(db, c: dict[str, Any]) -> list[S.Result]:
    return S.results(await counted_subs(db, c["_id"]), c["start_at"], await points_of(db, c["_id"]), scoring_of(c))


async def stored_results(db, contest_id: str) -> tuple[list[S.Result], set[str]]:
    """The final rows (contest_entries) as Results, and who was disqualified."""
    rs, dq = [], set()
    async for e in db[CONTEST_ENTRIES].find({"contest_id": contest_id}):
        rs.append(S.Result(e["user_id"], int(e.get("score") or 0), int(e.get("solved") or 0), int(e.get("time") or 0),
                           e.get("problems") or {}, int(e.get("submits") or 1)))  # fmt: skip
        if e.get("disqualified"):
            dq.add(e["user_id"])
    return rs, dq


async def standings(db, c: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, S.Person]]:
    """(ranked, people) of a contest: from the stored final rows when final, else live (cached LIVE_TTL)."""
    hit = _live.get(c["_id"])
    if c.get("status") != "final" and hit and hit[0] > time.monotonic():
        return hit[1]
    if c.get("status") == "final":
        rs, dq = await stored_results(db, c["_id"])
    else:
        rs, dq = await live_results(db, c), set()
    ppl = await people(db, c["_id"], [r.uid for r in rs])
    rs = [r for r in rs if r.uid in ppl]  # deleted / disabled accounts drop out
    out = (S.rank(rs, ppl, dq), ppl)
    if c.get("status") != "final":
        _live[c["_id"]] = (time.monotonic() + LIVE_TTL, out)
    return out


async def view(db, c: dict[str, Any], me: str | None, top: int = S.TOP) -> dict[str, Any]:
    ranked, ppl = await standings(db, c)
    hide = await LB.blocked_with(db, me) if me else set()
    return S.board(ranked, ppl, me=me, hide=hide, top=top)


# ---------- #515's registries ----------


async def contest_entries(db, contest_id: str | None) -> list[Entry]:
    c = contest_id and await db[CONTESTS].find_one({"_id": contest_id})
    if not c or not RU.is_public(c) or RU.hides_verdicts(c, now()):  # college / non-public kinds stay out; a Sprint
        return []  # shows no scores until it has ended
    ranked, ppl = await standings(db, c)
    out = []
    for r in ranked:
        p = ppl[r["result"].uid]
        out.append(Entry(uid=p.uid, name=S.ANON if p.anonymous else p.name, college="" if p.anonymous else p.college))
    return out


async def contest_points(db, uids: list[str], per: Period, scope: Scope | None = None) -> dict[str, int]:
    c = scope and scope.id and await db[CONTESTS].find_one({"_id": scope.id})
    if not c or not RU.is_public(c) or RU.hides_verdicts(c, now()):
        return {}
    want = set(uids)
    ranked, _ = await standings(db, c)
    return {r["result"].uid: r["result"].score for r in ranked if r["result"].uid in want}


def period_of(c: dict[str, Any]) -> Period:
    """The contest's own IST days (ranking.custom)."""
    from app.contests.schedule import ist_day

    return RK.custom(ist_day(c["start_at"]), ist_day(c["end_at"]))


LB.SCOPES["contest"] = contest_entries
LB.SOURCES["contest"] = contest_points  # type: ignore[assignment]
LB.SCOPED.add("contest")
