"""Leaderboards, the rules with no database (app/social/leaderboards.py loads and saves; these decide). Built as a
generic ranking so Contests can reuse it: a board is a SCOPE (who can be on it), a PERIOD (which IST days count) and
FILTERS (branch, year), ranked by a points source.

  Scope    kind + id: "college" (one college organization's members), "colleges" (the all-colleges ranking). A contest
           later adds kind "contest" (its participants) with its own entries loader (leaderboards.SCOPES).
  Period   kind + IST days start..end (both included): "week" (the ISO week, Monday first, to today), "month" (the
           1st to today), "all" (every kept day to today), "days" (the last N days, the all-colleges ranking: 30) and
           "custom" (a contest's own dates). Days are IST (points_days.day), never the browser's date.
  Filters  branch and year of passing (from the college membership); a filtered board is ranked within the filter.

Who is on a college board (eligible_member + shown): a member of that college organization who joined with consent
(consent.given), is approved and has not left, whose membership is verified (college email domain or college code,
app/college/joinrules.py), whose account is an active customer account, and who turned on "Show me on leaderboards"
(the "Hide me from leaderboards" setting is on until they do: opt-in, see SHOW_DEFAULT). Hidden people never appear
and are left out before ranking, so the ranks others see never count them. People with 0 points in the period are not
ranked (the student's own row is still pinned, without a rank).

Ranking: most points first; equal points share a rank and the next rank skips (1, 2, 2, 4); within a tie the order
is by name, then id, so it never jumps between reads. What a row shows: only name, college, branch and year (plus the
rank and points it is ranked by). Never an id, email, photo or anything else (row_out).

All-colleges ranking: each college's verified, consented, shown members; "active" = at least one practice activity
in the last 30 IST days; the score is the average points per active student over those 30 days. A college needs at
least MIN_ACTIVE (20) active students to be ranked; below that it is listed for its own students only, with how many
more it needs.

Weekly snapshot: after each IST week ends, the top SNAPSHOT_TOP of every college's week board and the all-colleges
ranking as it stood at the end of that week (snapshot_docs).
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from app.college import joinrules as J
from app.seek import points_rules as P

PERIODS = ("week", "month", "all")
COLLEGES_DAYS = 30
MIN_ACTIVE = 20
TOP = 100  # rows in one board response (the student's own row is pinned on top of these)
SNAPSHOT_TOP = 10  # rows kept per college in the weekly snapshot
LAST_WEEK_SHOWN = 3  # last week's top shown under the board
SHOW_DEFAULT = False  # "Hide me from leaderboards" is on until the student agrees (CONSENT_TEXT)
NO_NAME = "Nm7 learner"
CONSENT_TEXT = (
    "Show me on Nm7 leaderboards: my name, college, branch, year of passing and practice points are shown to verified "
    "students of my college, and count towards my college's average in the all-colleges ranking."
)


# ---------- scope, period, filters ----------


@dataclass(frozen=True)
class Scope:
    kind: str  # "college" | "colleges" (later: "contest")
    id: str | None = None

    def key(self) -> str:
        return f"{self.kind}:{self.id or ''}"


@dataclass(frozen=True)
class Period:
    kind: str  # "week" | "month" | "all" | "days" | "custom"
    start: str | None  # IST day, None = from the first kept day
    end: str

    def key(self) -> str:
        return f"{self.kind}:{self.start or ''}:{self.end}"


@dataclass(frozen=True)
class Filters:
    branch: str | None = None
    year: int | None = None

    def matches(self, e: "Entry") -> bool:
        return (not self.branch or e.branch == self.branch) and (self.year is None or e.year == self.year)

    def out(self) -> dict[str, Any]:
        return {"branch": self.branch or None, "year": self.year}


@dataclass(frozen=True)
class Entry:
    """Someone who may be on a board: only what a row can show, and the id to rank and pin with (never sent)."""

    uid: str
    name: str
    college: str
    branch: str = ""
    year: int | None = None


def period(kind: str, today: str) -> Period:
    """This week (ISO, Monday first), this month or all time, ending today (IST)."""
    if kind == "week":
        return Period("week", P.monday(today), today)
    if kind == "month":
        return Period("month", today[:8] + "01", today)
    if kind == "all":
        return Period("all", None, today)
    raise ValueError(f"unknown period {kind!r}")


def last_days(today: str, n: int = COLLEGES_DAYS) -> Period:
    """The last n IST days, today included."""
    return Period("days", P.shift(today, -(n - 1)), today)


def custom(start: str, end: str) -> Period:
    """A contest's own dates (IST days, both included)."""
    if date.fromisoformat(start) > date.fromisoformat(end):
        raise ValueError("start after end")
    return Period("custom", start, end)


def previous_week(today: str) -> Period:
    """The last whole ISO week before today's (Monday to Sunday, IST): what the weekly snapshot keeps."""
    mon = P.shift(P.monday(today), -7)
    return Period("week", mon, P.shift(mon, 6))


def today_ist(at: datetime) -> str:
    return P.ist_day(at)


# ---------- who is on a board ----------


def eligible_member(m: dict[str, Any] | None) -> bool:
    """A college membership that may be on its college's board: joined with consent, approved, not left, verified."""
    if not m or m.get("left_at") is not None:
        return False
    if not (m.get("consent") or {}).get("given"):
        return False
    if m.get("approval") == "pending" or m.get("approval") == "rejected":
        return False
    return J.is_verified(m.get("college"))  # the one rule (a bulk invite join counts: app/college/invite_proof.py)


def active_account(u: dict[str, Any] | None) -> bool:
    return bool(u) and u.get("role", "customer") == "customer" and not u.get("deleted_at") and not u.get("disabled_at")


def shown(u: dict[str, Any] | None) -> bool:
    """The person turned "Hide me from leaderboards" off (agreed to be shown). Not set = SHOW_DEFAULT (hidden)."""
    v = (u or {}).get("leaderboard_show")
    return SHOW_DEFAULT if v is None else bool(v)


def entry_of(m: dict[str, Any], u: dict[str, Any], college: str) -> Entry:
    c = m.get("college") or {}
    year = c.get("year")
    return Entry(
        uid=u["_id"],
        name=(u.get("name") or "").strip() or NO_NAME,
        college=college,
        branch=str(c.get("branch") or ""),
        year=int(year) if isinstance(year, int) else None,
    )


def entries(members: list[dict[str, Any]], users: dict[str, dict[str, Any]], college: str) -> list[Entry]:
    """The college board's entries: eligible memberships of active, shown accounts (one per person)."""
    out: dict[str, Entry] = {}
    for m in members:
        u = users.get(m.get("user_id"))
        if eligible_member(m) and active_account(u) and shown(u) and u["_id"] not in out:
            out[u["_id"]] = entry_of(m, u, college)
    return list(out.values())


# ---------- ranking ----------


def rank(es: list[Entry], points: dict[str, int], filters: Filters | None = None) -> list[dict[str, Any]]:
    """[{rank, points, entry}] for the entries in the filter with points > 0: most points first, equal points share a
    rank and the next one skips (1, 2, 2, 4), ties ordered by name then id."""
    f = filters or Filters()
    pts = [(int(points.get(e.uid) or 0), e) for e in es if f.matches(e)]
    pts = [x for x in pts if x[0] > 0]
    pts.sort(key=lambda x: (-x[0], x[1].name.casefold(), x[1].uid))
    out: list[dict[str, Any]] = []
    for i, (p, e) in enumerate(pts):
        r = out[-1]["rank"] if out and out[-1]["points"] == p else i + 1
        out.append({"rank": r, "points": p, "entry": e})
    return out


def row_out(r: dict[str, Any], me: str | None = None) -> dict[str, Any]:
    """What a row shows: name, college, branch, year (and its rank and points). Nothing else, never an id."""
    e: Entry = r["entry"]
    return {
        "rank": r.get("rank"),
        "name": e.name,
        "college": e.college,
        "branch": e.branch,
        "year": e.year,
        "points": int(r.get("points") or 0),
        "me": bool(me) and e.uid == me,
    }


ROW_FIELDS = frozenset({"rank", "name", "college", "branch", "year", "points", "me"})


def board(es: list[Entry], points: dict[str, int], *, me: str | None = None, filters: Filters | None = None,
          hide: set[str] | frozenset[str] = frozenset(), me_entry: Entry | None = None,
          me_points: int = 0, top: int = TOP) -> dict[str, Any]:  # fmt: skip
    """{rows, me, total}: the top rows (people in `hide`, e.g. blocked either way, are left out of what this viewer
    sees, after ranking, so everyone's rank stays the same), the viewer's own row pinned (with its rank when ranked;
    without one when hidden, at 0 points or outside the filter) and how many are ranked."""
    ranked = rank(es, points, filters)
    mine = next((r for r in ranked if r["entry"].uid == me), None) if me else None
    rows = [row_out(r, me) for r in ranked if r["entry"].uid not in hide][:top]
    pinned = None
    if mine:
        pinned = row_out(mine, me)
    elif me and me_entry:
        pinned = row_out({"rank": None, "points": me_points, "entry": me_entry}, me)
    return {"rows": rows, "me": pinned, "total": len(ranked)}


def choices(es: list[Entry]) -> dict[str, list]:
    """The branch and year filters: the values present on the board."""
    return {
        "branches": sorted({e.branch for e in es if e.branch}),
        "years": sorted({e.year for e in es if e.year is not None}),
    }


# ---------- all colleges ----------


def college_stats(members: dict[str, list[str]], days: dict[str, dict[str, int]]) -> dict[str, dict[str, Any]]:
    """{org: {active, points, average}} from each college's shown members and their totals over the 30 days
    ({uid: {points, count}}). Active = at least one activity; the average is over active students only."""
    out: dict[str, dict[str, Any]] = {}
    for org, uids in members.items():
        act = [u for u in set(uids) if int((days.get(u) or {}).get("count") or 0) > 0]
        total = sum(int(days[u].get("points") or 0) for u in act)
        out[org] = {"active": len(act), "points": total, "average": round(total / len(act), 1) if act else 0.0}
    return out


def rank_colleges(stats: dict[str, dict[str, Any]], names: dict[str, str],
                  min_active: int = MIN_ACTIVE) -> list[dict[str, Any]]:  # fmt: skip
    """[{rank, orgId, college, active, average}] for the colleges with at least `min_active` active students, by
    average points per active student (equal averages share a rank), ties by more active students, then name."""
    ok = [(o, s) for o, s in stats.items() if s["active"] >= min_active and o in names]
    ok.sort(key=lambda x: (-x[1]["average"], -x[1]["active"], names[x[0]].casefold(), x[0]))
    out: list[dict[str, Any]] = []
    for i, (o, s) in enumerate(ok):
        r = out[-1]["rank"] if out and out[-1]["average"] == s["average"] else i + 1
        out.append({"rank": r, "orgId": o, "college": names[o], "active": s["active"], "average": s["average"]})
    return out


def college_out(r: dict[str, Any]) -> dict[str, Any]:
    return {"rank": r.get("rank"), "college": r["college"], "active": r["active"], "average": r["average"]}


def my_college(stats: dict[str, dict[str, Any]], ranked: list[dict[str, Any]], org: str | None, name: str,
               min_active: int = MIN_ACTIVE) -> dict[str, Any] | None:  # fmt: skip
    """My college's line: its rank, or how many more active students it needs to be ranked."""
    if not org:
        return None
    hit = next((r for r in ranked if r["orgId"] == org), None)
    s = stats.get(org) or {"active": 0, "average": 0.0}
    return {
        "rank": hit["rank"] if hit else None,
        "college": name,
        "active": s["active"],
        "average": s["average"],
        "needed": max(0, min_active - s["active"]),
    }


# ---------- the weekly snapshot ----------


def snapshot_docs(week: Period, boards: dict[str, list[Entry]], week_points: dict[str, int],
                  colleges: list[dict[str, Any]], at: datetime, top: int = SNAPSHOT_TOP) -> list[dict]:  # fmt: skip
    """The week's stored copy: one doc per college with ranked people (its top `top`, ties at the edge included only
    up to `top` rows) and one doc with the all-colleges ranking. Rows keep the user id only so the person's rows can
    be found for "Download my data", hiding and erasing; it is never sent to anyone."""
    docs: list[dict[str, Any]] = []
    for org, es in sorted(boards.items()):
        ranked = rank(es, week_points)[:top]
        if not ranked:
            continue
        rows = [{"user_id": r["entry"].uid, **{k: v for k, v in row_out(r).items() if k != "me"}} for r in ranked]
        docs.append({"_id": f"college:{org}:{week.start}", "kind": "college", "scope_id": org, "week": week.start,
                     "end": week.end, "rows": rows, "created_at": at})  # fmt: skip
    docs.append({"_id": f"colleges:{week.start}", "kind": "colleges", "scope_id": None, "week": week.start,
                 "end": week.end, "colleges": [dict(c) for c in colleges], "rows": [], "created_at": at})  # fmt: skip
    return docs


def snapshot_rows(doc: dict[str, Any] | None, keep: set[str] | frozenset[str], me: str | None = None,
                  top: int = LAST_WEEK_SHOWN) -> list[dict[str, Any]]:  # fmt: skip
    """A stored week's rows as shown now: only people still on the board (`keep`: shown, not blocked, still members),
    without the id."""
    out = []
    for r in (doc or {}).get("rows") or []:
        if r.get("user_id") in keep:
            out.append({**{k: r.get(k) for k in ROW_FIELDS if k != "me"}, "me": bool(me) and r["user_id"] == me})
    return out[:top]
