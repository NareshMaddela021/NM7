"""Daily practice, the rules with no database (runs with `pytest --noconftest`): the pick is deterministic from the IST
date and live content, nothing repeats within 30 days, the IST day boundary (23:59 vs 00:00), done detection for the
four item types, and the streak with one freeze per ISO week."""

import random
from datetime import UTC, datetime, timedelta

from app.seek import daily_rules as D
from app.seek.mock.engine import bank

DAY = "2026-12-08"  # a Tuesday


def real_pools():
    return D.pools(bank())


def at_ist(day: str, hh: int, mm: int, ss: int = 0) -> datetime:
    start, _ = D.day_range(day)
    return (start + timedelta(hours=hh, minutes=mm, seconds=ss)).astimezone(UTC)


def run_days(pool, first: str, n: int) -> dict[str, list[dict]]:
    """Picks n days in a row the way the router does: each day sees the stored sets of the days before."""
    stored: list[dict] = []
    out = {}
    for k in range(n):
        day = D.shift(first, k)
        items = D.pick(day, pool, D.recent_ids(stored, day))
        stored.append({"_id": day, "items": items})
        out[day] = items
    return out


# ---------- the pick ----------


def test_pick_is_deterministic_and_follows_the_plan():
    pool = real_pools()
    a = D.pick(DAY, pool, set())
    assert a == D.pick(DAY, real_pools(), set())  # same date, same content: same set
    assert [(x["kind"], x["level"]) for x in a] == list(D.PLAN)
    assert len(a) == D.TOTAL == 5
    assert a[0]["topic"] != a[1]["topic"]  # two aptitude topics
    assert a[2]["topic"] == "pseudocode" and a[0]["topic"] != "pseudocode" and a[1]["topic"] != "pseudocode"
    assert a[3]["id"].startswith("sql-") and not a[4]["id"].startswith("sql-")
    assert len({x["id"] for x in a}) == 5
    # the order the content arrives in does not matter (pools sort by id)
    b = bank()
    shuffled = {**b, "questions": random.Random(3).sample(b["questions"], len(b["questions"]))}
    assert D.pick(DAY, D.pools(shuffled), set()) == a
    # another day, another set
    assert D.pick(D.shift(DAY, 1), pool, set()) != a
    assert D.seed_of(DAY) == D.seed_of("2026-12-08") != D.seed_of("2026-12-09")


def test_pools_are_live_easy_and_medium_only():
    fake = {
        "topics": [
            {"id": "percentages", "group": "quant", "live": True},
            {"id": "series", "group": "reasoning", "live": False},
            {"id": "pseudocode", "group": "programming", "live": True},
            {"id": "networks", "group": "technical", "live": True},  # a group the daily set does not use
        ],
        "questions": [
            {"id": "apt-percentages-e1", "topic": "percentages", "level": "easy"},
            {"id": "apt-percentages-h1", "topic": "percentages", "level": "hard"},
            {"id": "apt-series-e1", "topic": "series", "level": "easy"},
            {"id": "apt-pseudocode-m1", "topic": "pseudocode", "level": "medium"},
            {"id": "apt-networks-e1", "topic": "networks", "level": "easy"},
        ],
        "codingProblems": [{"id": "basics-e1", "topic": "basics", "level": "easy"}],
        "sqlProblems": [{"id": "sql-select-h1", "topic": "select", "level": "hard"}],
    }
    p = D.pools(fake)
    assert [x["id"] for x in p["aptitude"]] == ["apt-percentages-e1"]
    assert [x["id"] for x in p["pseudocode"]] == ["apt-pseudocode-m1"]
    assert [x["id"] for x in p["coding"]] == ["basics-e1"]
    assert p["sql"] == []
    every = {x["id"] for k in D.KINDS for x in real_pools()[k]}
    live = {t["id"] for t in bank()["topics"] if t["live"]}
    assert all(q["topic"] in live for q in bank()["questions"] if q["id"] in every)


def test_no_item_repeats_within_30_days():
    days = run_days(real_pools(), "2026-01-01", 120)
    seen: dict[str, str] = {}
    for day, items in days.items():
        assert len(items) == 5
        for x in items:
            if x["id"] in seen:
                gap = (datetime.fromisoformat(day) - datetime.fromisoformat(seen[x["id"]])).days
                assert gap > D.NO_REPEAT_DAYS, (x["id"], seen[x["id"]], day)
            seen[x["id"]] = day


def test_a_small_pool_leaves_a_slot_out_rather_than_repeat():
    pool = {
        "aptitude": [{"id": f"apt-a-e{i}", "topic": f"t{i}", "level": "easy"} for i in range(1, 70)],
        "pseudocode": [{"id": f"apt-pseudocode-m{i}", "topic": "pseudocode", "level": "medium"} for i in range(1, 40)],
        "sql": [{"id": f"sql-s-e{i}", "topic": "select", "level": "easy"} for i in range(1, 40)],
        "coding": [
            {"id": "basics-e1", "topic": "basics", "level": "easy"},
            {"id": "basics-m1", "topic": "basics", "level": "medium"},
        ],
    }
    days = run_days(pool, "2026-03-01", 40)
    coding = [next((x["id"] for x in items if x["kind"] == "coding"), None) for items in days.values()]
    assert set(coding[:2]) == {"basics-e1", "basics-m1"}  # the easy one, then the medium one as the fallback level
    assert coding[2:31] == [None] * 29  # nothing new left: the slot is left out, never repeated
    assert coding[31] == coding[0]  # once its 30 days are over, the first one may come back
    assert all(len(items) == 4 for items in list(days.values())[2:31])


def test_recent_ids_only_counts_the_30_days_before():
    sets = [
        {"_id": D.shift(DAY, -31), "items": [{"id": "old"}]},
        {"_id": D.shift(DAY, -30), "items": [{"id": "edge"}]},
        {"_id": D.shift(DAY, -1), "items": [{"id": "yday"}]},
        {"_id": DAY, "items": [{"id": "today"}]},
    ]
    assert D.recent_ids(sets, DAY) == {"edge", "yday"}


# ---------- the IST day ----------


def test_ist_day_boundary():
    late = at_ist(DAY, 23, 59, 59)
    midnight = at_ist(DAY, 24, 0)
    assert late == datetime(2026, 12, 8, 18, 29, 59, tzinfo=UTC)
    assert D.ist_date(late) == DAY
    assert D.ist_date(midnight) == "2026-12-09"
    assert D.in_day(late, DAY) and not D.in_day(late, "2026-12-09")
    assert D.in_day(midnight, "2026-12-09") and not D.in_day(midnight, DAY)
    assert D.in_day(late.replace(tzinfo=None), DAY)  # a naive datetime is UTC
    # the set changes at 00:00 IST, not at 00:00 UTC
    pool = real_pools()
    assert D.pick(D.ist_date(late), pool, set()) != D.pick(D.ist_date(midnight), pool, set())
    assert D.ist_date(datetime(2026, 12, 8, 23, 0, tzinfo=UTC)) == "2026-12-09"  # 04:30 IST next day


def test_a_solve_at_2359_counts_for_that_day_and_one_at_0000_for_the_next():
    doc = {"log": [{"right": True, "at": at_ist(DAY, 23, 59)}], "right": True, "updated_at": at_ist(DAY, 23, 59)}
    assert D.mcq_done(doc, DAY) and not D.mcq_done(doc, "2026-12-09")
    sub = {"submissions": [{"verdict": "accepted", "at": at_ist(DAY, 24, 0)}]}
    assert D.code_done(sub, "2026-12-09") and not D.code_done(sub, DAY)


# ---------- done, per item type ----------


def test_done_aptitude_right_after_tries():
    item = {"id": "apt-percentages-e1", "kind": "aptitude"}
    wrong = {"right": False, "at": at_ist(DAY, 9, 0)}
    right = {"right": True, "at": at_ist(DAY, 9, 2)}
    assert not D.done_from(item, None, DAY)
    assert not D.done_from(item, {"log": [wrong], "right": False, "updated_at": wrong["at"]}, DAY)
    later_wrong = {"right": False, "at": at_ist(DAY, 9, 5)}
    doc = {"log": [wrong, right, later_wrong], "right": False, "updated_at": later_wrong["at"], "solved": True}
    assert D.done_from(item, doc, DAY)  # right once today, after any number of tries
    old = {"log": [{"right": True, "at": at_ist("2026-11-01", 9, 0)}], "right": True, "solved": True,
           "updated_at": at_ist("2026-11-01", 9, 0), "solved_at": at_ist("2026-11-01", 9, 0)}  # fmt: skip
    assert not D.done_from(item, old, DAY)  # solved weeks ago: not today's practice


def test_done_pseudocode_uses_the_aptitude_answers():
    item = {"id": "apt-pseudocode-m7", "kind": "pseudocode"}
    assert D.done_from(item, {"log": [], "right": True, "updated_at": at_ist(DAY, 12, 0)}, DAY)
    assert not D.done_from(item, {"log": [], "right": False, "updated_at": at_ist(DAY, 12, 0)}, DAY)


def test_done_sql_needs_an_accepted_submission_today():
    item = {"id": "sql-joins-e3", "kind": "sql"}
    doc = {"submissions": [{"lang": "sql", "verdict": "wrong", "at": at_ist(DAY, 8, 0)}]}
    assert not D.done_from(item, doc, DAY)
    doc["submissions"].append({"lang": "postgres", "verdict": "accepted", "at": at_ist(DAY, 8, 10)})
    assert D.done_from(item, doc, DAY)


def test_done_coding_accepted_today_or_first_solved_today():
    item = {"id": "arrays-e5", "kind": "coding"}
    assert D.done_from(item, {"solved": True, "solved_at": at_ist(DAY, 7, 0), "submissions": []}, DAY)
    error = {"verdict": "error", "at": at_ist(DAY, 7, 0)}
    old = {"solved": True, "solved_at": at_ist("2026-10-01", 7, 0), "submissions": [error]}
    assert not D.done_from(item, old, DAY)
    old["submissions"].append({"verdict": "accepted", "at": at_ist(DAY, 7, 30)})
    assert D.done_from(item, old, DAY)  # solved again today


# ---------- streak and freeze ----------


def days_of(first: str, n: int, skip: tuple[str, ...] = ()) -> set[str]:
    return {D.shift(first, k) for k in range(n)} - set(skip)


def test_streak_counts_days_in_a_row_and_today_does_not_break_it():
    assert D.streaks(set(), DAY) == {"current": 0, "best": 0, "frozen": set(), "freeze_used_this_week": False}
    st = D.streaks(days_of("2026-12-05", 3), DAY)  # Sat, Sun, Mon done; today (Tue) still going
    assert (st["current"], st["best"], st["frozen"]) == (3, 3, set())
    st = D.streaks(days_of("2026-12-05", 4), DAY)  # today done too
    assert st["current"] == 4


def test_one_freeze_covers_a_missed_day():
    # Mon 30 Nov .. Mon 7 Dec done except Thu 3 Dec: this week's (30 Nov - 6 Dec) freeze covers it
    done = days_of("2026-11-30", 8, skip=("2026-12-03",))
    st = D.streaks(done, DAY)
    assert st["frozen"] == {"2026-12-03"}
    assert st["current"] == 7 and st["best"] == 7  # the frozen day keeps the streak but is not counted
    assert st["freeze_used_this_week"] is False  # that was last ISO week
    cal = {c["day"]: c["state"] for c in D.calendar(done, st["frozen"], DAY)}
    assert cal["2026-12-03"] == "frozen" and cal["2026-12-02"] == "done" and cal[DAY] == "today"
    assert cal["2026-11-20"] == "missed" and len(cal) == 30


def test_only_one_freeze_per_iso_week():
    # Tue 1 and Thu 3 Dec missed in the same ISO week: the first is frozen, the second ends the streak
    done = days_of("2026-11-30", 8, skip=("2026-12-01", "2026-12-03"))
    st = D.streaks(done, DAY)
    assert st["frozen"] == {"2026-12-01"}
    assert st["current"] == 4  # Fri 4 .. Mon 7
    assert st["best"] == 4
    # two days missed in a row in the same week: the second ends it
    st = D.streaks(days_of("2026-11-30", 8, skip=("2026-12-02", "2026-12-03")), DAY)
    assert st["frozen"] == {"2026-12-02"} and st["current"] == 4
    # Sun 6 and Mon 7 are in two ISO weeks: each week's freeze covers one
    st = D.streaks(days_of("2026-11-30", 6), DAY)  # done Mon 30 .. Sat 5; Sun 6 and Mon 7 missed; today open
    assert st["frozen"] == {"2026-12-06", "2026-12-07"} and st["current"] == 6
    assert st["freeze_used_this_week"] is True  # Mon 7 used this week's


def test_no_freeze_without_a_streak_and_a_break_resets():
    st = D.streaks({"2026-11-02", "2026-11-03"}, DAY)  # long gap
    assert st["current"] == 0 and st["best"] == 2
    assert st["frozen"] == {"2026-11-04"}  # one used while the streak ran, then the streak ended
    st = D.streaks({DAY}, DAY)
    assert st["current"] == 1 and st["frozen"] == set()
