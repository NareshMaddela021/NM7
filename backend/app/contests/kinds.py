"""Contest kinds: what differs between the Weekly Coding Contest and the contests that come later (Aptitude Sprint,
SQL Challenge, college contests, the Beginner Contest). A contest stores its kind's key; everything else is looked up
here, so a new kind is one register() call in its own module and no change to the core.

  key          stored on the contest ("coding")
  label        "Weekly Coding Contest"
  source       the problem source (sources.SOURCES key) its problems use: "coding"; later "sql", "aptitude", "basics"
  scoring      the scoring rule (scoring.SCORING key): "solved_time"
  schedule     a schedule.Weekly slot for the automatic weekly contest, or None (made by hand in Admin)
  minutes      length when made by hand
  problems     how many problems an automatic contest has
  activity     whether taking part earns practice activity points (scoring.activity_points)
  audience     who may register: "everyone"; later "college" (one college's verified members) or "beginner"
  title        the automatic contest's title for its IST start day
  extra        anything a later kind needs (rating, badges, ...). The core reads four optional hooks from it:
                 "entry_check"     (db, user, contest) -> None | refusal, sync or async: called by the generic
                                   register, run and submit; a refusal (a message string, False, or a dict with
                                   ok False and a message) answers 403 not_eligible with that message
                 "activity_points" (rank, total, score) -> int: the points pass uses it instead of the core rule
                 "rated"           bool, default True: Kind.rated; a rating PR skips unrated kinds
                 "path"            the student pages' path ("/me/practice/college-contests"), default
                                   "/me/practice/contests": the reminder email links to {path}/{contest id}
               and two flags:
                 "page"            the kind runs on its own pages: a page under the contest (C2: "sprint", "sql" ->
                                   /me/practice/contests/{id}/sql) or a whole path starting with "/" (the Beginner
                                   Contest: "/me/practice/contests/beginner"); rules.contest_path builds the link.
                                   The generic problem, Run and
                                   Submit routes answer 404 for it (rules.own_page), and its contest takes only
                                   problems of the kind's own source (the publish gate)
                 "hidden_verdicts" bool: while the contest is not over, no "solved", score or board row is shown
                                   (rules.hides_verdicts; the Aptitude Sprint)

RESERVED names the kinds later PRs add, so nothing else takes those keys meanwhile.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.contests.schedule import WEEKLY_CODING, Weekly

RESERVED = ("aptitude", "sql", "college", "beginner")
AUDIENCES = ("everyone", "college", "beginner")


@dataclass(frozen=True)
class Kind:
    key: str
    label: str
    source: str
    scoring: str
    schedule: Weekly | None = None
    minutes: int = 90
    problems: int = 4
    activity: bool = True
    audience: str = "everyone"
    title: Callable[[str], str] | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def rated(self) -> bool:
        """Whether a rating counts this kind's contests (extra["rated"], default True)."""
        return bool(self.extra.get("rated", True))

    def points_for(self, rank: int | None, total: int, score: int) -> int:
        """Activity points for one result: 0 when the kind earns none; else extra["activity_points"] when the kind
        sets it, else the core rule (scoring.activity_points)."""
        if not self.activity:
            return 0
        hook = self.extra.get("activity_points")
        if hook:
            return max(0, int(hook(rank, total, score) or 0))
        from app.contests import scoring as S

        return S.activity_points(rank, total, score)

    def title_for(self, day: str) -> str:
        return self.title(day) if self.title else f"{self.label}, {day}"


KINDS: dict[str, Kind] = {}


def register(kind: Kind) -> Kind:
    if kind.audience not in AUDIENCES:
        raise ValueError(f"unknown audience {kind.audience!r}")
    KINDS[kind.key] = kind
    return kind


NOT_ELIGIBLE = "This contest is not open to you."


def refusal_of(out: Any) -> str | None:
    """What an entry_check returned, as a refusal message or None (allowed). None, True and "" allow; a string is the
    message; False refuses with NOT_ELIGIBLE; a dict refuses when ok is False (its message, else NOT_ELIGIBLE)."""
    if out is None or out is True or out == "":
        return None
    if out is False:
        return NOT_ELIGIBLE
    if isinstance(out, str):
        return out.strip()[:300] or NOT_ELIGIBLE
    if isinstance(out, dict):
        if out.get("ok", False) is True:
            return None
        return str(out.get("message") or "").strip()[:300] or NOT_ELIGIBLE
    return NOT_ELIGIBLE  # anything unexpected refuses: the safe side


def get(key: str | None) -> Kind:
    k = KINDS.get(key or "")
    if not k:
        raise KeyError(f"unknown contest kind {key!r}")
    return k


def weekly() -> list[Kind]:
    """The kinds that make a contest by themselves every week (the automation pass)."""
    return [k for k in KINDS.values() if k.schedule]


def _coding_title(day: str) -> str:
    from datetime import date

    d = date.fromisoformat(day)
    return f"Weekly Coding Contest, {d.day} {d:%b} {d.year}"


CODING = register(
    Kind(
        key="coding",
        label="Weekly Coding Contest",
        source="coding",
        scoring="solved_time",
        schedule=WEEKLY_CODING,
        minutes=WEEKLY_CODING.minutes,
        problems=4,
        title=_coding_title,
        extra={"rated": True},  # C3: the contest rating (app/contests/rating.py is_rated)
    )
)
