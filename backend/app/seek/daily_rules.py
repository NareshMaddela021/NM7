"""Daily practice, the rules with no database (the router in app/seek/daily.py loads and saves; these decide).

The set: every IST day one set of 5 items, the same for everyone: 2 aptitude questions (one Easy, one Medium, from two
different topics of the quant / reasoning / verbal / data groups), 1 pseudocode question (Medium), 1 SQL problem (Easy)
and 1 coding problem (Easy), about 15 minutes in all. The pick is a pure function of the IST date, the content lists
and the items used on the 30 days before: a random.Random seeded from the date picks from each pool in id order, and
any item used in the last 30 days is left out. The router stores each day's pick the first time it is asked for, so a
day's set never changes and the 30-day rule holds even when content changes later.

Live content only: the pools come from the server's copy of the question bank (app/seek/mock/bank.json, written by
scripts/mock/build_bank.py from frontend/src/content): an aptitude topic must be "live" in topics.json, and a coding or
SQL problem is in the bank only when its topic file is in the app, which is what the practice pages show.

Done: an item counts for a day when it was solved during that IST day (server time, never the browser's date): a
practice answer marked right on the aptitude page (after any number of tries), or a coding / SQL submission accepted
(every test or dataset passed). Older solves do not count: the set is today's practice.

New to coding: a student who is new to coding gets 1 Programming basics problem in place of the coding problem (the
other 4 items are the same as everyone's). The basics problem of a day is a pure function of the date too
(`basics_item`: a fixed shuffle of every basics problem, one a day in turn, so none repeats for 471 days). Who is new
to coding is decided once per person per day and kept with their day (daily_progress.new_coder), so their set never
changes during the day; see `is_new_coder` for the signal.

Streak: consecutive IST days with all 5 done. One freeze per ISO week (Monday to Sunday) is used automatically on the
first missed day of that week while a streak is running: the streak goes on (the frozen day itself is not counted).
Today never breaks a streak while it is still going.
"""

import hashlib
import random
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.core.time import IST

NO_REPEAT_DAYS = 30
CALENDAR_DAYS = 30
APTITUDE_GROUPS = ("quant", "reasoning", "verbal", "di")  # pseudocode ("programming") has its own slot
PSEUDOCODE_TOPIC = "pseudocode"
KINDS = ("aptitude", "pseudocode", "sql", "coding", "basics")
CODE_KINDS = ("sql", "coding", "basics")  # checked against coding_progress (the others: aptitude_answers)
# (kind, level) per slot, in the order shown; a slot with nothing left at its level tries the other easy / medium level
PLAN = (
    ("aptitude", "easy"),
    ("aptitude", "medium"),
    ("pseudocode", "medium"),
    ("sql", "easy"),
    ("coding", "easy"),
)
TOTAL = len(PLAN)
OTHER_LEVEL = {"easy": "medium", "medium": "easy"}


# ---------- days ----------


def ist_date(at: datetime) -> str:
    """The IST calendar day (YYYY-MM-DD) of a server time."""
    return at.astimezone(IST).date().isoformat()


def day_range(day: str) -> tuple[datetime, datetime]:
    """[start, end) of an IST day as aware datetimes."""
    d = date.fromisoformat(day)
    start = datetime(d.year, d.month, d.day, tzinfo=IST)
    return start, start + timedelta(days=1)


def in_day(at: datetime | None, day: str) -> bool:
    if not isinstance(at, datetime):
        return False
    if at.tzinfo is None:  # Mongo hands back naive UTC datetimes unless tz_aware is on
        at = at.replace(tzinfo=UTC)
    start, end = day_range(day)
    return start <= at < end


def shift(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def iso_week(day: str) -> tuple[int, int]:
    y, w, _ = date.fromisoformat(day).isocalendar()
    return y, w


# ---------- pools and the pick ----------


def pools(bank: dict[str, Any]) -> dict[str, list[dict[str, str]]]:
    """{kind: [{id, topic, level}]} of live Easy / Medium content, in id order within each level."""
    live = {t["id"]: t.get("group") for t in bank.get("topics") or [] if t.get("live")}
    keep = ("easy", "medium")

    def rows(items, ok) -> list[dict[str, str]]:
        out = [{"id": x["id"], "topic": x["topic"], "level": x["level"]} for x in items if x["level"] in keep and ok(x)]
        return sorted(out, key=lambda x: x["id"])

    qs = bank.get("questions") or []
    return {
        "aptitude": rows(qs, lambda q: live.get(q["topic"]) in APTITUDE_GROUPS and q["topic"] != PSEUDOCODE_TOPIC),
        "pseudocode": rows(qs, lambda q: q["topic"] == PSEUDOCODE_TOPIC and q["topic"] in live),
        "sql": rows(bank.get("sqlProblems") or [], lambda p: True),
        "coding": rows(bank.get("codingProblems") or [], lambda p: True),
        "basics": rows(bank.get("basicsProblems") or [], lambda p: True),
    }


def seed_of(day: str) -> int:
    return int.from_bytes(hashlib.sha256(f"nm7-daily:{day}".encode()).digest()[:8], "big")


def pick(day: str, pool: dict[str, list[dict[str, str]]], recent: set[str]) -> list[dict[str, str]]:
    """The day's set: [{id, kind, topic, level}] in PLAN order. `recent` is every item id used on the 30 days before;
    none of them is picked, and the two aptitude questions come from different topics while possible. A slot that
    has nothing left at either level is left out (the set is then shorter), never filled with a recent item."""
    rand = random.Random(seed_of(day))
    chosen: list[dict[str, str]] = []
    used = set(recent)
    for kind, level in PLAN:
        topics = {x["topic"] for x in chosen if x["kind"] == kind}
        item = None
        for lv in (level, OTHER_LEVEL[level]):
            free = [x for x in pool.get(kind) or [] if x["level"] == lv and x["id"] not in used]
            spread = [x for x in free if x["topic"] not in topics]
            options = spread or free
            if options:
                item = rand.choice(options)
                break
        if item:
            used.add(item["id"])
            chosen.append({"id": item["id"], "kind": kind, "topic": item["topic"], "level": item["level"]})
    return chosen


def recent_ids(sets: list[dict[str, Any]], day: str) -> set[str]:
    """Item ids of the stored sets from the 30 days before `day` (each set: {_id: day, items: [...]})."""
    first = shift(day, -NO_REPEAT_DAYS)
    return {x["id"] for s in sets if first <= s["_id"] < day for x in s.get("items") or []}


# ---------- new to coding: a basics problem in place of the coding one ----------


def basics_item(day: str, basics: list[dict[str, str]]) -> dict[str, str] | None:
    """The day's Programming basics problem: {id, kind: "basics", topic, level}, from a fixed shuffle of every basics
    problem (seeded, so the order never depends on the server), one a day in turn; None when there are none."""
    if not basics:
        return None
    order = sorted(basics, key=lambda x: x["id"])
    random.Random("nm7-daily-basics").shuffle(order)
    n = date.fromisoformat(day).toordinal()
    x = order[n % len(order)]
    return {"id": x["id"], "kind": "basics", "topic": x["topic"], "level": x["level"]}


def is_new_coder(coding_solved: int, all_badges: bool) -> bool:
    """New to coding: no Coding practice problem solved yet (Programming basics and SQL do not count) and not every
    basics topic badge earned. The safest signal the site already has: there is no "I am new to coding" answer
    anywhere, and a student who has solved even one coding problem keeps the usual coding item, so nobody who already
    codes is moved to easier work; a new student gets the basics problem until they solve their first coding problem."""
    return coding_solved == 0 and not all_badges


def personal(items: list[dict[str, str]], new_coder: bool, basics: dict[str, str] | None) -> list[dict[str, str]]:
    """The day's set for one person: a new coder's coding item is swapped for the day's basics problem."""
    if not new_coder or not basics:
        return items
    return [basics if x["kind"] == "coding" else x for x in items]


# ---------- done ----------


def mcq_done(doc: dict[str, Any] | None, day: str) -> bool:
    """An aptitude / pseudocode practice answer (aptitude_answers) marked right during the IST day, after any number
    of tries: a right try in its log, or the last answer right and saved that day."""
    if not doc:
        return False
    if any(t.get("right") and in_day(t.get("at"), day) for t in doc.get("log") or []):
        return True
    return bool(doc.get("right")) and in_day(doc.get("updated_at"), day)


def code_done(doc: dict[str, Any] | None, day: str) -> bool:
    """A coding or SQL problem (coding_progress) accepted during the IST day: an accepted submission that day, or the
    first solve that day."""
    if not doc:
        return False
    if any(s.get("verdict") == "accepted" and in_day(s.get("at"), day) for s in doc.get("submissions") or []):
        return True
    return bool(doc.get("solved")) and in_day(doc.get("solved_at"), day)


def done_from(item: dict[str, str], doc: dict[str, Any] | None, day: str) -> bool:
    return code_done(doc, day) if item["kind"] in CODE_KINDS else mcq_done(doc, day)


# ---------- streak ----------


def streaks(complete: set[str], today: str) -> dict[str, Any]:
    """{current, best, frozen: set of days, freeze_used_this_week} from the IST days with all items done. Walks the days
    in order from the first complete one, so a week's freeze goes to its first missed day."""
    days = sorted(d for d in complete if d <= today)
    current = best = 0
    frozen: set[str] = set()
    if days:
        weeks: set[tuple[int, int]] = set()
        d = days[0]
        while d <= today:
            if d in complete:
                current += 1
                best = max(best, current)
            elif d == today:
                pass  # today is still going
            elif current > 0 and iso_week(d) not in weeks:
                weeks.add(iso_week(d))
                frozen.add(d)
            else:
                current = 0
            d = shift(d, 1)
    return {
        "current": current,
        "best": best,
        "frozen": frozen,
        "freeze_used_this_week": any(iso_week(f) == iso_week(today) for f in frozen),
    }


def calendar(complete: set[str], frozen: set[str], today: str, n: int = CALENDAR_DAYS) -> list[dict[str, str]]:
    """The last n IST days ending today, oldest first: {day, state} with state done / frozen / today / missed."""
    out = []
    for k in range(n - 1, -1, -1):
        d = shift(today, -k)
        state = "done" if d in complete else "frozen" if d in frozen else "today" if d == today else "missed"
        out.append({"day": d, "state": state})
    return out
