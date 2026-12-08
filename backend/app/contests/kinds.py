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
  extra        anything a later kind needs (rating, badges, ...), read only by that kind's own code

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

    def title_for(self, day: str) -> str:
        return self.title(day) if self.title else f"{self.label}, {day}"


KINDS: dict[str, Kind] = {}


def register(kind: Kind) -> Kind:
    if kind.audience not in AUDIENCES:
        raise ValueError(f"unknown audience {kind.audience!r}")
    KINDS[kind.key] = kind
    return kind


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
