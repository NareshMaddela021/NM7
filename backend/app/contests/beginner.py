"""The Beginner Contest (C5): every Saturday 6:00-7:00 pm IST, 4 Programming basics problems (no Hard), only for
students who are new to coding. Plugs into the contest core with register() calls only:

  kind       Kind("beginner"): source "basics" (basics_source.py, judged on the server through the T14 sandbox),
             scoring "solved_time" (the core rule: points per solved problem, ties by time, 5 minutes per wrong submit
             on problems solved later), schedule WEEKLY_BEGINNER, audience "beginner".
  problems   Easy 2, Easy 2, Medium 3, Medium 3 points (POINTS): lower than the Weekly Coding Contest's 3 / 4 / 5 / 7,
             and never Hard (check_contest refuses a contest with a Hard problem or a non-basics problem).
  not rated  extra["rated"] is False. C3 adds contest ratings in parallel; a rating pass should skip any kind whose
             extra["rated"] is False, so a contest for beginners never moves anyone's rating.
  activity   a smaller version of the core rule (activity_points): 20 for taking part, +10 for the top 10% with at
             least one problem solved, and no top-3 bonus. Chosen as the safest: the contest is shorter and easier,
             so it should not earn as much as the Weekly Coding Contest, and with no race for the top 3 there is
             nothing to gain from rushing. Still inside the practice points' 300-a-day cap. The automation pass reads
             it from kind.extra["activity_points"] (falling back to the core rule for kinds without one).
  audience   only students "new to coding" may register and take part, decided on the server by the same signal as
             Daily practice (app/seek/daily.py _new_coder): no Coding practice problem solved and not every basics
             badge passed, counting only records from BEFORE the contest's IST day, so the answer cannot change
             during the contest. It is checked on Register and again on every Run / Submit while live (refusal).
             Everyone else sees the contest with a friendly "for students new to coding" note (NOTE) and can use
             practise-after (no rank) once it has ended, like anyone. kind.extra["entry_check"] is that check, for any
             generic contest route.
  seed       the first Beginner Contest's 4 problems (beginner_seed.py, original, never in frontend/src), stored hidden
             in contest_problems for the next Saturday slot by ensure_seed, once.

No new collection: the contest uses the core's contests, contest_problems, contest_registrations, contest_submissions
and contest_entries (their DPDP lines come with the core).
"""

from datetime import date, datetime
from typing import Any

from pymongo.errors import DuplicateKeyError

from app.contests import basics_source  # noqa: F401  (registers the "basics" source)
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import scoring as S
from app.contests.schedule import Weekly, ist_day, utc
from app.core.db import CONTEST_PROBLEMS, CONTESTS

KEY = "beginner"
WEEKLY_BEGINNER = Weekly(weekday=5, hour=18, minute=0, minutes=60)  # Saturday 6:00-7:00 pm IST
LEVELS = ("easy", "easy", "medium", "medium")
POINTS = (2, 2, 3, 3)
PART = 20
TOP10 = 10
NOTE = "This contest is for students new to coding. You can practise its problems after it ends."
REFUSED = (
    "The Beginner Contest is for students new to coding (no Coding practice problem solved yet). "
    "You can practise its problems after it ends, and the Weekly Coding Contest is open to you."
)


def activity_points(rank: int | None, total: int, score: int) -> int:
    """The Beginner Contest's smaller activity points: 20 for taking part, +10 for the top 10% (rank <= ceil(M / 10))
    with at least one problem solved. No top-3 bonus."""
    if rank is None or total <= 0:
        return 0
    pts = PART
    if score > 0 and rank <= S.top10_cut(total):
        pts += TOP10
    return pts


async def refusal(db, uid: str, c: dict[str, Any]) -> str | None:
    """None when this person may register for / take part in this beginner contest, else the friendly reason.
    New to coding as of the start of the contest's IST day (records before that day only)."""
    from app.seek import daily

    return None if await daily._new_coder(db, uid, ist_day(c["start_at"])) else REFUSED


async def entry_check(db, user: dict[str, Any], c: dict[str, Any]) -> str | None:
    """The core's kind hook: called as (db, user document, contest)."""
    return await refusal(db, str(user["_id"]), c)


def _title(day: str) -> str:
    d = date.fromisoformat(day)
    return f"Beginner Contest, {d.day} {d:%b} {d.year}"


BEGINNER = K.register(
    K.Kind(
        key=KEY,
        label="Beginner Contest",
        source="basics",
        scoring="solved_time",
        schedule=WEEKLY_BEGINNER,
        minutes=WEEKLY_BEGINNER.minutes,
        problems=len(LEVELS),
        activity=True,
        audience="beginner",
        title=_title,
        extra={
            "rated": False,
            "levels": LEVELS,
            "points": POINTS,
            "activity_points": activity_points,
            "entry_check": entry_check,
            "note": NOTE,
        },
    )
)


def check_contest(problems: list[dict[str, Any]]) -> list[str]:
    """What stops a beginner contest being published: 4 basics problems, none Hard, each passing the source's check."""
    from app.contests import sources as SR

    out = []
    if len(problems) != BEGINNER.problems:
        out.append(f"A Beginner Contest has exactly {BEGINNER.problems} problems.")
    if any(p.get("level") == "hard" for p in problems):
        out.append("A Beginner Contest has no Hard problems.")
    if any((p.get("source") or "") != "basics" for p in problems):
        out.append("Every problem of a Beginner Contest is a Programming basics problem.")
    for i, p in enumerate(problems):
        src = SR.SOURCES.get(p.get("source") or "")
        for why in src.check(p) if src else []:
            out.append(f"Problem {RU.letter(i)}: {why}")
    return out


# ---------- what the page shows (no database) ----------


def _ms(at: datetime) -> int:
    return int(utc(at).timestamp() * 1000)


def may_see_problems(c: dict[str, Any], at: datetime, *, eligible: bool, registered: bool) -> bool:
    """Statements while live only for registered, eligible people; once it has ended, anyone (practise-after)."""
    if RU.over(c, at):
        return True
    return RU.phase(c, at) == "live" and eligible and registered


def view(
    c: dict[str, Any],
    problems: list[dict[str, Any]],
    at: datetime,
    *,
    eligible: bool,
    registered: bool,
    anonymous: bool = False,
    signed_in: bool = True,
) -> dict[str, Any]:
    """The contest as this person may see it now. Before the start: only the outline (letter, level, points), never a
    title or a statement. Problem views come from rules.problem_view (statements while live, solutions once ended)."""
    ph = RU.phase(c, at)
    ordered = sorted(problems, key=lambda x: x.get("order", 0))
    shown = []
    if may_see_problems(c, at, eligible=eligible, registered=registered):
        shown = [v for i, p in enumerate(ordered) if (v := RU.problem_view(p, c, at, i))]
    return {
        "id": c["_id"],
        "kind": KEY,
        "title": c.get("title") or BEGINNER.title_for(ist_day(c["start_at"])),
        "startAt": _ms(c["start_at"]),
        "endAt": _ms(c["end_at"]),
        "minutes": int((utc(c["end_at"]) - utc(c["start_at"])).total_seconds() // 60),
        "phase": ph,
        "secondsToStart": RU.seconds_to_start(c, at),
        "secondsLeft": RU.seconds_left(c, at) if ph == "live" else 0,
        "rated": False,
        "audience": "beginner",
        "eligible": bool(eligible),
        "note": "" if eligible else NOTE,
        "registered": bool(registered),
        "anonymous": bool(anonymous),
        "canRegister": signed_in and eligible and not registered and RU.can_register(c, at),
        "practice": RU.over(c, at),
        "outline": RU.outline(ordered),
        "problems": shown,
    }


# ---------- the seeded first contest ----------


def seed_docs(at: datetime) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The first Beginner Contest (the next Saturday slot at or after `at`) and its 4 seeded problems."""
    from app.contests.beginner_seed import PROBLEMS, SEED

    start, end = WEEKLY_BEGINNER.next_start(at)
    day = ist_day(start)
    cid = f"{KEY}-{day}"
    probs = []
    for i, p in enumerate(PROBLEMS):
        probs.append({**p, "_id": f"{cid}-{RU.letter(i).lower()}", "contest_id": cid, "order": i, "source": "basics",
                      "validated": {"by": "seed", "at": at}})  # fmt: skip
    c = {"_id": cid, "kind": KEY, "title": _title(day), "start_at": start, "end_at": end, "status": "published",
         "problems": [p["_id"] for p in probs], "scoring": BEGINNER.scoring, "created_by": "seed", "seed": SEED,
         "created_at": at}  # fmt: skip
    return c, probs


_seeded = False


async def ensure_seed(db, at: datetime) -> None:
    """Stores the first Beginner Contest once (idempotent; safe when two requests race). Problems first, so the
    contest never shows without them. Skipped when that slot already has a beginner contest made another way."""
    global _seeded
    if _seeded:
        return
    from app.contests.beginner_seed import SEED

    if await db[CONTESTS].find_one({"kind": KEY, "seed": SEED}, {"_id": 1}):
        _seeded = True
        return
    c, probs = seed_docs(at)
    if await db[CONTESTS].find_one({"_id": c["_id"]}, {"_id": 1}):
        _seeded = True
        return
    for p in probs:
        try:
            await db[CONTEST_PROBLEMS].insert_one(p)
        except DuplicateKeyError:
            pass
    try:
        await db[CONTESTS].insert_one(c)
    except DuplicateKeyError:
        pass
    _seeded = True
