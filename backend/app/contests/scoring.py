"""Contest scoring with no database: one person's judged submits -> a Result, the ranking, the activity points and
the board rows.

SCORING maps a rule key (kinds.Kind.scoring) to a function (subs, start, points) -> Result. C1's rule
"solved_time":
  score    the sum of the points of the problems solved (an accepted submit). No partial credit: 9 of 10 tests is 0.
  time     for each SOLVED problem: seconds from the contest's start to its first accepted submit, plus PENALTY
           (5 minutes) for every wrong submit on it before that accept. Wrong submits on a problem never solved cost
           nothing; submits after the accept are ignored; a compile error is not a wrong submit (sources.Verdict).
  solved   how many problems were solved
Only counted submits are given here (made while live, by a registered person, not in practise-after mode).

Ranking (rank): most points first, then less total time. People with the same points AND the same time share a rank
and the next rank skips (1, 2, 2, 4); within a tie the order is by name then id so it never jumps. Everyone who made
at least one counted submit is ranked (with 0 points too); "Rank N of M" uses M = everyone ranked. Disqualified
people are left out BEFORE ranking (their rows leave the final ranks).

Activity points (activity_points), once per contest through the practice points ledger (the 300-a-day cap applies
there): 20 for taking part, +50 / 30 / 20 for ranks 1 / 2 / 3, +10 for the top 10% (rank <= ceil(M / 10)). The bonuses
need at least one problem solved.

Board rows show only rank, name, college, score, solved and time ("Show as Anonymous": the name is "Anonymous" and the
college is left out). Never an id, an email or anything else.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.contests.schedule import utc
from app.contests.sources import NOT_PENALISED

PENALTY = 300  # seconds per wrong submit on a problem solved later
PART = 20
TOP3 = (50, 30, 20)
TOP10 = 10
TOP10_SHARE = 0.10
TOP = 100  # rows in one board response (the viewer's own row is pinned on top)
ANON = "Anonymous"
NO_NAME = "Nm7 learner"
ROW_FIELDS = frozenset({"rank", "name", "college", "score", "solved", "time", "me"})


@dataclass
class Result:
    uid: str
    score: int = 0
    solved: int = 0
    time: int = 0  # seconds, penalties included
    problems: dict[str, dict[str, Any]] = field(default_factory=dict)  # pid: {solved, wrong, at}
    submits: int = 0

    def out(self) -> dict[str, Any]:
        return {"score": self.score, "solved": self.solved, "time": self.time, "problems": self.problems}


@dataclass(frozen=True)
class Person:
    """Someone on a contest board: only what a row can show, and the id to rank and pin with (never sent)."""

    uid: str
    name: str
    college: str = ""
    anonymous: bool = False


def solved_time(subs: list[dict[str, Any]], start: datetime, points: dict[str, int]) -> Result:
    uid = subs[0]["user_id"] if subs else ""
    r = Result(uid)
    t0 = utc(start)
    for s in sorted(subs, key=lambda x: (utc(x["at"]), str(x.get("_id", "")))):
        pid = s["pid"]
        if pid not in points:
            continue
        r.submits += 1
        p = r.problems.setdefault(pid, {"solved": False, "wrong": 0, "at": None})
        if p["solved"]:
            continue
        if s.get("verdict") == "accepted":
            at = max(0, int((utc(s["at"]) - t0).total_seconds()))
            p.update(solved=True, at=at)
            r.score += int(points[pid])
            r.solved += 1
            r.time += at + PENALTY * p["wrong"]
        elif s.get("verdict") not in NOT_PENALISED:
            p["wrong"] += 1
    return r


SCORING: dict[str, Callable[[list[dict[str, Any]], datetime, dict[str, int]], Result]] = {"solved_time": solved_time}


def results(
    subs: list[dict[str, Any]], start: datetime, points: dict[str, int], rule: str = "solved_time"
) -> list[Result]:
    """One Result per person with at least one counted submit."""
    by: dict[str, list[dict[str, Any]]] = {}
    for s in subs:
        if not s.get("practice"):
            by.setdefault(s["user_id"], []).append(s)
    out = [SCORING[rule](xs, start, points) for xs in by.values()]
    return [r for r in out if r.submits]


def rank(rs: list[Result], people: dict[str, Person] | None = None,
         leave_out: set[str] | frozenset[str] = frozenset()) -> list[dict[str, Any]]:  # fmt: skip
    """[{rank, result}] best first; `leave_out` (disqualified) is removed before ranking."""
    ppl = people or {}

    def name(r: Result) -> str:
        p = ppl.get(r.uid)
        return (p.name if p else "").casefold()

    xs = [r for r in rs if r.uid not in leave_out]
    xs.sort(key=lambda r: (-r.score, r.time, name(r), r.uid))
    out: list[dict[str, Any]] = []
    for i, r in enumerate(xs):
        prev = out[-1]["result"] if out else None
        same = prev is not None and prev.score == r.score and prev.time == r.time
        out.append({"rank": out[-1]["rank"] if same else i + 1, "result": r})
    return out


def top10_cut(total: int) -> int:
    return max(1, math.ceil(total * TOP10_SHARE)) if total else 0


def activity_points(rank_: int | None, total: int, score: int) -> int:
    """Taking part 20; ranks 1 / 2 / 3 +50 / 30 / 20; top 10% +10. Bonuses need a problem solved."""
    if rank_ is None:
        return 0
    pts = PART
    if score > 0:
        if 1 <= rank_ <= 3:
            pts += TOP3[rank_ - 1]
        if rank_ <= top10_cut(total):
            pts += TOP10
    return pts


def person_of(u: dict[str, Any], college: str = "", anonymous: bool = False) -> Person:
    return Person(uid=u["_id"], name=(u.get("name") or "").strip() or NO_NAME, college=college or "",
                  anonymous=bool(anonymous))  # fmt: skip


def row_out(r: dict[str, Any], p: Person | None, me: str | None = None) -> dict[str, Any]:
    res: Result = r["result"]
    mine = bool(me) and res.uid == me
    anon = bool(p and p.anonymous)
    return {
        "rank": r.get("rank"),
        "name": ANON if anon and not mine else ((p.name if p else "") or NO_NAME),
        "college": "" if anon and not mine else (p.college if p else ""),
        "score": res.score,
        "solved": res.solved,
        "time": res.time,
        "me": mine,
    }


def board(ranked: list[dict[str, Any]], people: dict[str, Person], *, me: str | None = None,
          hide: set[str] | frozenset[str] = frozenset(), top: int = TOP) -> dict[str, Any]:  # fmt: skip
    """{rows, me, total}: the top rows without the people in `hide` (blocked either way; left out AFTER ranking so
    everyone's rank stays the same), the viewer's own row pinned (None when not ranked) and how many are ranked.
    The viewer sees their own row by name even when they chose Anonymous."""
    rows = [row_out(r, people.get(r["result"].uid), me) for r in ranked if r["result"].uid not in hide][:top]
    mine = next((r for r in ranked if r["result"].uid == me), None) if me else None
    return {"rows": rows, "me": row_out(mine, people.get(me), me) if mine else None, "total": len(ranked)}
