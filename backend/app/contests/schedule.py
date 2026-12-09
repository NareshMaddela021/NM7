"""Contest schedules: IST date maths with no database. Every time stored and compared is UTC; a slot is written in IST
(Asia/Kolkata, UTC+5:30, no daylight saving) because that is what students read.

  Weekly(weekday, hour, minute, minutes)   one slot a week, e.g. the Weekly Coding Contest: Sunday 20:00 IST for 90
                                           minutes (WEEKLY_CODING). weekday is Python's (Monday 0 ... Sunday 6).
  slot.at(day)                             the occurrence on an IST day ("YYYY-MM-DD"): (start, end) in UTC
  slot.next_start(at)                      the first occurrence starting at or after `at`
  slot.current_or_next(at)                 the occurrence still running at `at`, else the next one
  slot.day_of(start)                       the IST day an occurrence starts on (the contest's id uses it)

The IST boundary: Sunday 20:00 IST is Sunday 14:30 UTC, and Monday 00:00 IST is Sunday 18:30 UTC, so the IST day,
never the UTC day, decides which week a moment belongs to.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from app.core.time import IST


def utc(at: datetime) -> datetime:
    """Aware UTC (Mongo hands back naive UTC datetimes)."""
    return at.replace(tzinfo=UTC) if at.tzinfo is None else at.astimezone(UTC)


def ist_day(at: datetime) -> str:
    return utc(at).astimezone(IST).date().isoformat()


def ist_text(at: datetime) -> str:
    """'Sun 13 Dec, 8:00 pm IST' for emails and notifications."""
    d = utc(at).astimezone(IST)
    h = d.hour % 12 or 12
    return f"{d:%a} {d.day} {d:%b}, {h}:{d:%M} {'am' if d.hour < 12 else 'pm'} IST"


@dataclass(frozen=True)
class Weekly:
    weekday: int  # Monday 0 ... Sunday 6, in IST
    hour: int  # IST
    minute: int
    minutes: int  # how long it runs

    def at(self, day: str | date) -> tuple[datetime, datetime]:
        """(start, end) in UTC of the slot on this IST day (the day must be the slot's weekday)."""
        d = date.fromisoformat(day) if isinstance(day, str) else day
        if d.weekday() != self.weekday:
            raise ValueError(f"{d} is not the slot's weekday")
        start = datetime.combine(d, time(self.hour, self.minute), IST).astimezone(UTC)
        return start, start + timedelta(minutes=self.minutes)

    def next_start(self, at: datetime) -> tuple[datetime, datetime]:
        """The first occurrence that starts at or after `at`."""
        t = utc(at)
        d = t.astimezone(IST).date()
        d += timedelta(days=(self.weekday - d.weekday()) % 7)
        start, end = self.at(d)
        if start < t:
            start, end = self.at(d + timedelta(days=7))
        return start, end

    def current_or_next(self, at: datetime) -> tuple[datetime, datetime]:
        """The occurrence running at `at` (start <= at < end), else the next one."""
        t = utc(at)
        start, end = self.next_start(t - timedelta(minutes=self.minutes))
        if end <= t:  # only when the slot ended exactly at t
            start, end = self.next_start(t)
        return start, end

    def day_of(self, start: datetime) -> str:
        return ist_day(start)


WEEKLY_CODING = Weekly(weekday=6, hour=20, minute=0, minutes=90)  # Sunday 8:00-9:30 pm IST
