"""Contest rules with no database: the phase by the server's clock, the timer lock and what of a problem may leave
the server in each phase.

Phases (phase(contest, at)):
  draft     not published: only Admin sees it
  upcoming  published, before start_at: registration is open; NOTHING of the problems leaves the server except how
            many there are, their letter, level and points (outline)
  live      start_at <= now < end_at: registered people see statements and visible samples and may Run and Submit
  ended     after end_at, results not final yet (about 15 minutes, FINAL_AFTER): reference solutions and
            explanations unlock, practise-after mode opens, nothing counts any more
  final     results stored (contest_entries): the archive

The timer is the server's only. Nothing that counts is accepted outside [start_at, end_at): a submit that reaches
the server at or after end_at is refused with 409 contest_over, whatever the browser's clock says, and there is no
grace (a late request must never count). Hidden tests never leave the server in any phase; Submit answers only how
many passed.

Public audience: the public contest pages (list, detail, register, problems, submit, board, share) and the "contest"
leaderboard scope show only contests whose kind's audience is "everyone" and that carry no org_id. A college contest
(kind "college", with org_id) or a kind that is not registered is never public: 404 there, and left out of lists.
"""

from datetime import datetime, timedelta
from typing import Any

from app.contests.schedule import utc
from app.core.errors import ApiError

PHASES = ("draft", "upcoming", "live", "ended", "final")
FINAL_AFTER = timedelta(minutes=15)  # results become final this long after the end (the automation pass)
LETTERS = "ABCDEFGHIJ"
# Keys that may only appear in a problem view once the contest has started / ended. tests check every response.
LIVE_KEYS = frozenset({"title", "statement", "samples", "starter", "languages", "inputFormat", "outputFormat"})
ENDED_KEYS = frozenset({"solution", "solutions", "explanation", "reference"})
NEVER_KEYS = frozenset({"hidden", "tests", "expected_hidden"})

TEXT = {
    "not_started": "This contest hasn't started yet.",
    "contest_over": "Time is up. The contest has ended, so this submit was not counted.",
    "not_registered": "Register for this contest to take part.",
    "registration_closed": "Registration closed when the contest started. You can practise its problems after it ends.",
    "draft": "This contest isn't published.",
}


def phase(c: dict[str, Any], at: datetime) -> str:
    if c.get("status") == "draft":
        return "draft"
    if c.get("status") == "final":
        return "final"
    t = utc(at)
    if t < utc(c["start_at"]):
        return "upcoming"
    if t < utc(c["end_at"]):
        return "live"
    return "ended"


def public_kinds() -> list[str]:
    from app.contests import kinds as K

    return sorted(k for k, v in K.KINDS.items() if v.audience == "everyone")


def is_public(c: dict[str, Any] | None) -> bool:
    """True only for a contest everyone may see: its kind is registered for audience "everyone" and it has no org_id."""
    from app.contests import kinds as K

    if not c or c.get("org_id"):
        return False
    kind = K.KINDS.get(c.get("kind") or "")
    return bool(kind) and kind.audience == "everyone"


def public_query() -> dict[str, Any]:
    """The Mongo filter for is_public (missing org_id and org_id None both match {"org_id": None})."""
    return {"kind": {"$in": public_kinds()}, "org_id": None}


def own_page(c: dict[str, Any] | None) -> bool:
    """True when the contest's kind runs on its own pages (kind.extra["page"]: C2's Aptitude Sprint and SQL Challenge,
    and the Beginner Contest).
    The generic problem, Run and Submit routes refuse such a contest (404), so they can't skip its rules or scoring."""
    from app.contests import kinds as K

    kind = K.KINDS.get((c or {}).get("kind") or "")
    return bool(kind and kind.extra.get("page"))


CONTESTS_PATH = "/me/practice/contests"


def contest_path(c: dict[str, Any]) -> str:
    """The site path that opens this contest for a student (the reminder email's link). kind.extra["page"] is either
    a page under the contest ("sprint", "sql": /me/practice/contests/{id}/sprint, C2) or a whole path starting with "/"
    for a kind with one page of its own (the Beginner Contest: /me/practice/contests/beginner); no page is the generic
    contest page /me/practice/contests/{id}. A kind with its own section of pages (kind.extra["path"], the College
    Contest: /me/practice/college-contests) opens the contest under that section: {path}/{id}."""
    from app.contests import kinds as K

    kind = K.KINDS.get(c.get("kind") or "")
    page = str((kind.extra.get("page") if kind else None) or "")
    if page.startswith("/"):
        return page
    if section := str((kind.extra.get("path") if kind else None) or "").rstrip("/"):
        return f"{section}/{c['_id']}"
    return f"{CONTESTS_PATH}/{c['_id']}/{page}" if page else f"{CONTESTS_PATH}/{c['_id']}"


def hides_verdicts(c: dict[str, Any], at: datetime) -> bool:
    """True while nothing may say whether an answer is right (kind.extra["hidden_verdicts"], the Aptitude Sprint):
    until the contest has ended no per-problem "solved", score or board row leaves the server, so nobody can try the
    options one by one."""
    from app.contests import kinds as K

    kind = K.KINDS.get(c.get("kind") or "")
    return bool(kind and kind.extra.get("hidden_verdicts")) and not over(c, at)


def started(c: dict[str, Any], at: datetime) -> bool:
    return phase(c, at) in ("live", "ended", "final")


def over(c: dict[str, Any], at: datetime) -> bool:
    return phase(c, at) in ("ended", "final")


def can_register(c: dict[str, Any], at: datetime) -> bool:
    return phase(c, at) == "upcoming"


def due_final(c: dict[str, Any], at: datetime) -> bool:
    return phase(c, at) == "ended" and utc(at) >= utc(c["end_at"]) + FINAL_AFTER


def lock(c: dict[str, Any], at: datetime) -> str | None:
    """None while a counted submit is allowed, else the reason (TEXT key)."""
    p = phase(c, at)
    if p == "draft":
        return "draft"
    if p == "upcoming":
        return "not_started"
    if p in ("ended", "final"):
        return "contest_over"
    return None


def require_live(c: dict[str, Any], at: datetime) -> None:
    """The server-held timer: raises 409 outside the live window (404 for a draft)."""
    why = lock(c, at)
    if why == "draft":
        raise ApiError(404, "not_found", "This contest isn't here.")
    if why:
        raise ApiError(409, why, TEXT[why])


def seconds_left(c: dict[str, Any], at: datetime) -> int:
    return max(0, int((utc(c["end_at"]) - utc(at)).total_seconds()))


def seconds_to_start(c: dict[str, Any], at: datetime) -> int:
    return max(0, int((utc(c["start_at"]) - utc(at)).total_seconds()))


def letter(i: int) -> str:
    return LETTERS[i] if 0 <= i < len(LETTERS) else str(i + 1)


def outline(problems: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What anyone may see before the start: the letter, level and points. Never a title or a statement."""
    return [{"id": p["_id"], "letter": letter(i), "level": p.get("level"), "points": int(p.get("points") or 0)}
            for i, p in enumerate(sorted(problems, key=lambda x: x.get("order", 0)))]  # fmt: skip


def problem_view(p: dict[str, Any], c: dict[str, Any], at: datetime, index: int = 0) -> dict[str, Any] | None:
    """A problem as a student may see it now: None before the start; the statement and samples while live; with the
    reference solutions and the explanation once the contest has ended. The hidden tests never."""
    from app.contests import sources

    if not started(c, at):
        return None
    src = sources.get(p.get("source") or "coding")
    out = {"id": p["_id"], "letter": letter(index), "level": p.get("level"), "points": int(p.get("points") or 0),
           **src.public(p)}  # fmt: skip
    if over(c, at):
        out.update(src.solution(p))
    return out
