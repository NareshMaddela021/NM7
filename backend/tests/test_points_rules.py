"""Practice points with no database (runs with `pytest --noconftest`): the points table per source and level, no
points for a re-solve, a mock test once per test per IST day and halved for 3+ tab warnings, the essay cap of 30, the
daily set 15 + 5, the 300-a-day cap (also with awards at the same time), the IST day boundary, the grid (shades,
Monday first, month labels), the activity streaks, and the backfill (idempotent, cap per historical day). The ledger
runs on a small in-memory stand-in for MongoDB (tests/points_fakedb.py). Fake people and data only."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from app.core.db import (
    APTITUDE_ANSWERS,
    CODING_PROGRESS,
    DAILY_PROGRESS,
    ESSAYS,
    MOCK_ATTEMPTS,
    POINTS_DAYS,
    POINTS_LEDGER,
    ROADMAP_PROGRESS,
)
from app.core.time import IST
from app.seek import points
from app.seek import points_backfill as B
from app.seek import points_rules as P
from app.seek.mock.engine import bank
from tests.points_fakedb import FakeDB

UID = "u-fake-1"
DAY = "2026-12-08"  # a Tuesday


def ist(day: str, hh: int = 10, mm: int = 0, ss: int = 0) -> datetime:
    y, m, d = (int(x) for x in day.split("-"))
    return datetime(y, m, d, hh, mm, ss, tzinfo=IST).astimezone(UTC)


def first(kind: str, level: str) -> str:
    rows = bank()["sqlProblems" if kind == "sql" else "codingProblems"]
    return next(p["id"] for p in rows if p["level"] == level)


def total(db, uid=UID, day=DAY) -> int:
    doc = db[POINTS_DAYS].docs.get(f"{uid}:{day}") or {}
    return doc.get("points", 0)


# ---------- the points table ----------


def test_points_table_per_source_and_level():
    assert [P.problem_points("coding", lv) for lv in ("easy", "medium", "hard")] == [10, 20, 40]
    assert [P.problem_points("sql", lv) for lv in ("easy", "medium", "hard")] == [10, 20, 30]
    assert P.problem_points("coding", "expert") == 0 and P.problem_points("other", "easy") == 0
    assert P.MCQ == 2 and P.PROOF == 25
    assert P.daily_points(False) == 15 and P.daily_points(True) == 20
    assert [P.essay_points(x) for x in (0, 5, 9, 10, 12)] == [0, 15, 27, 30, 30]
    assert P.essay_points(None) == 0 and P.essay_points("x") == 0
    assert [P.mock_points(p, 0) for p in (0, 57, 100, 140, -5, None)] == [0, 57, 100, 100, 0, 0]
    assert [P.mock_points(p, t) for p, t in ((80, 2), (80, 3), (75, 7))] == [80, 40, 37]  # half, rounded down


def test_the_cap_gives_the_part_up_to_300():
    assert P.grant(40, 0) == 40
    assert P.grant(40, 280) == 20
    assert P.grant(40, 300) == 0 and P.grant(40, 320) == 0


def test_award_keys_are_per_person_source_item_and_day_for_mock_tests():
    assert P.award_key("u1", "coding", "basics-e1") == "u1:coding:basics-e1"
    assert P.award_key("u1", "mock", "tcs", DAY) == f"u1:mock:tcs:{DAY}"


def test_the_ist_day_boundary():
    assert P.ist_day(ist(DAY, 23, 59, 59)) == DAY
    assert P.ist_day(ist(DAY, 23, 59, 59) + timedelta(seconds=1)) == "2026-12-09"
    assert P.ist_day(datetime(2026, 12, 8, 18, 29, tzinfo=UTC)) == DAY  # 23:59 IST
    assert P.ist_day(datetime(2026, 12, 8, 18, 30, tzinfo=UTC)) == "2026-12-09"  # 00:00 IST


def test_first_try_right_for_the_daily_bonus():
    t = datetime(2026, 12, 8, 5, tzinfo=UTC)
    items = [{"id": "apt-series-e1", "kind": "aptitude"}, {"id": "basics-e1", "kind": "coding"}]
    mcq = {"apt-series-e1": {"solved": True, "started_at": t, "solved_at": t}}
    code = {"basics-e1": {"submissions": [{"verdict": "accepted"}]}}
    assert P.first_try_right(items, mcq, code) is True
    later = {"apt-series-e1": {"solved": True, "started_at": t, "solved_at": t + timedelta(minutes=2)}}
    assert P.first_try_right(items, later, code) is False  # a wrong answer first
    assert (
        P.first_try_right(items, mcq, {"basics-e1": {"submissions": [{"verdict": "wrong"}, {"verdict": "accepted"}]}})
        is False
    )
    assert P.first_try_right(items, mcq, {}) is False  # not known: no bonus
    assert P.first_try_right([], mcq, code) is False


# ---------- the ledger (in-memory stand-in) ----------


async def test_a_solve_awards_once_by_level_and_a_resolve_gives_nothing():
    db = FakeDB()
    at = ist(DAY)
    assert await points.on_solve(db, UID, first("coding", "easy"), at) == 10
    assert await points.on_solve(db, UID, first("coding", "medium"), at) == 20
    assert await points.on_solve(db, UID, first("coding", "hard"), at) == 40
    assert await points.on_solve(db, UID, first("sql", "hard"), at) == 30
    assert await points.on_solve(db, UID, first("coding", "hard"), at + timedelta(days=3)) == 0  # re-solve
    assert await points.on_solve(db, UID, "not-a-real-problem", at) == 0  # not in the bank: nothing
    assert await points.on_answer(db, UID, "apt-percentages-e1", at) == 2
    assert await points.on_answer(db, UID, "apt-percentages-e1", at) == 0
    assert await points.on_answer(db, UID, "apt-percentages-e999", at) == 0
    assert total(db) == 102
    day = db[POINTS_DAYS].docs[f"{UID}:{DAY}"]
    assert day["count"] == 5 and day["n"] == {"coding": 3, "sql": 1, "mcq": 1}
    assert day["p"] == {"coding": 70, "sql": 30, "mcq": 2}
    assert len(db[POINTS_LEDGER].docs) == 5


async def test_mock_test_once_per_test_per_ist_day_and_halved_for_tab_warnings():
    db = FakeDB()

    def attempt(test, pct, tabs, at):
        return {"_id": f"a-{test}-{at.isoformat()}", "test_id": test, "status": "finished", "finished_at": at,
                "summary": {"pct": pct}, "honesty": {"tab": tabs}}  # fmt: skip

    assert await points.on_mock(db, UID, attempt("tcs", 64, 0, ist(DAY, 9))) == 64
    assert await points.on_mock(db, UID, attempt("tcs", 90, 0, ist(DAY, 15))) == 0  # same test, same IST day
    assert await points.on_mock(db, UID, attempt("infosys", 80, 3, ist(DAY, 16))) == 40  # 3 tab warnings: half
    assert await points.on_mock(db, UID, attempt("tcs", 90, 0, ist("2026-12-09", 0, 1))) == 90  # the next IST day
    assert await points.on_mock(db, UID, {**attempt("wipro", 70, 0, ist(DAY)), "status": "running"}) == 0
    assert total(db) == 104 and total(db, day="2026-12-09") == 90


async def test_essay_points_capped_at_30_only_with_feedback():
    db = FakeDB()
    assert await points.on_essay(db, UID, "e1", {"scores": {"overall": 7}}, ist(DAY)) == 21
    assert await points.on_essay(db, UID, "e2", {"scores": {"overall": 10}}, ist(DAY)) == 30
    assert await points.on_essay(db, UID, "e1", {"scores": {"overall": 9}}, ist(DAY)) == 0  # once per essay
    assert await points.on_essay(db, UID, "e3", None, ist(DAY)) == 0  # no AI feedback: nothing
    assert "u-fake-1:essay:e3" not in db[POINTS_LEDGER].docs


async def test_daily_set_15_plus_5_when_all_right_first_time():
    db = FakeDB()
    t = ist(DAY, 8)
    items = [{"id": "apt-series-e1", "kind": "aptitude"}, {"id": "sql-select-e1", "kind": "sql"}]
    await db[APTITUDE_ANSWERS].insert_one({"_id": f"{UID}:apt-series-e1", "qid": "apt-series-e1", "solved": True,
                                           "started_at": t, "solved_at": t})  # fmt: skip
    await db[CODING_PROGRESS].insert_one({"_id": f"{UID}:sql-select-e1", "pid": "sql-select-e1",
                                          "submissions": [{"verdict": "accepted"}]})  # fmt: skip
    assert await points.on_daily(db, UID, DAY, items, t) == 20
    assert await points.on_daily(db, UID, DAY, items, t) == 0
    other = "u-fake-2"
    assert await points.on_daily(db, other, DAY, items, t) == 15  # no first-try records for this person


async def test_proof_once_per_task():
    db = FakeDB()
    assert await points.on_proof(db, UID, "data-analyst", "s1-task-1", ist(DAY)) == 25
    assert await points.on_proof(db, UID, "data-analyst", "s1-task-1", ist(DAY)) == 0  # undo and done again


async def test_the_300_cap_per_ist_day_with_a_partial_award():
    db = FakeDB()
    at = ist(DAY)
    hard = [p["id"] for p in bank()["codingProblems"] if p["level"] == "hard"][:9]
    got = [await points.on_solve(db, UID, pid, at) for pid in hard]
    assert got == [40, 40, 40, 40, 40, 40, 40, 20, 0]  # 280, then 20 of 40, then nothing
    assert total(db) == 300
    assert db[POINTS_DAYS].docs[f"{UID}:{DAY}"]["count"] == 9  # capped awards still count as activities
    capped = db[POINTS_LEDGER].docs[f"{UID}:coding:{hard[7]}"]
    assert capped["want"] == 40 and capped["points"] == 20
    assert await points.on_answer(db, UID, "apt-series-e1", ist(DAY, 23, 59)) == 0
    assert await points.on_answer(db, UID, "apt-series-e2", ist("2026-12-09", 0, 0)) == 2  # a new IST day


async def test_the_cap_holds_with_awards_at_the_same_time():
    db = FakeDB()
    at = ist(DAY)
    hard = [p["id"] for p in bank()["codingProblems"] if p["level"] == "hard"][:20]
    got = await asyncio.gather(*(points.on_solve(db, UID, pid, at) for pid in hard))
    assert sum(got) == 300 and total(db) == 300
    assert sum(d["points"] for d in db[POINTS_LEDGER].docs.values()) == 300
    # the same item sent many times at once is awarded once
    db2 = FakeDB()
    pid = first("coding", "medium")
    same = await asyncio.gather(*(points.on_solve(db2, UID, pid, at) for _ in range(10)))
    assert sorted(same) == [0] * 9 + [20] and len(db2[POINTS_LEDGER].docs) == 1


async def test_an_award_never_raises():
    class Broken:
        def __getitem__(self, name):
            raise RuntimeError("database down")

    assert await points.on_solve(Broken(), UID, first("coding", "easy")) == 0
    assert await points.on_daily(Broken(), UID, DAY, []) == 0
    assert await points.on_mock(Broken(), UID, {"status": "finished", "test_id": "tcs"}) == 0


# ---------- the grid, streaks and stats ----------


def test_shades_by_activity_count():
    assert [P.level_of(n) for n in (0, 1, 2, 3, 5, 6, 9, 10, 40)] == [0, 1, 1, 2, 2, 3, 3, 4, 4]


def test_grid_is_53_weeks_monday_first_ending_today():
    rows = {DAY: {"points": 30, "count": 3, "n": {"coding": 2, "mcq": 1}, "p": {"coding": 28, "mcq": 2}}}
    g = P.grid(rows, DAY)
    assert len(g["weeks"]) == 53 and all(len(w) == 7 for w in g["weeks"])
    assert g["start"] == "2025-12-08"  # a Monday, 52 weeks before this week's Monday
    assert datetime.fromisoformat(g["start"]).weekday() == 0
    assert all(datetime.fromisoformat(w[0]["date"]).weekday() == 0 for w in g["weeks"])
    last = g["weeks"][-1]
    assert [c["date"] if c else None for c in last] == ["2026-12-07", DAY, None, None, None, None, None]
    today = last[1]
    assert today["count"] == 3 and today["points"] == 30 and today["level"] == 2
    assert today["sources"] == [
        {"source": "coding", "count": 2, "points": 28},
        {"source": "mcq", "count": 1, "points": 2},
    ]
    assert last[0] == {"date": "2026-12-07", "count": 0, "points": 0, "level": 0}
    assert len(P.grid(rows, DAY, weeks=12)["weeks"]) == 12  # the share card's last 12 weeks


def test_month_labels():
    g = P.grid({}, DAY)
    labels = [(m["week"], m["label"]) for m in g["months"]]
    assert labels[:2] == [(0, "Dec"), (4, "Jan")]  # column 0 keeps its label: the next one is 4 columns away
    names = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    assert [x[1] for x in labels] == names and labels[-1] == (52, "Dec")
    for w, label in labels:
        monday = g["weeks"][w][0]["date"]
        assert P.MONTHS[int(monday[5:7]) - 1] == label
        assert w == 0 or int(monday[8:10]) <= 7  # the first Monday of that month (column 0 starts the grid)
    g2 = P.grid({}, "2026-11-25")  # column 0 (24 Nov 2025) is dropped: Dec starts in column 1, they would overlap
    assert g2["months"][0] == {"week": 1, "label": "Dec"}


def test_activity_streaks_today_does_not_break_them():
    active = {"2026-12-01", "2026-12-02", "2026-12-03", "2026-12-05", "2026-12-06", "2026-12-07"}
    assert P.streaks(active, DAY) == {"current": 3, "best": 3}  # today has none yet: counts to yesterday
    assert P.streaks(active | {DAY}, DAY) == {"current": 4, "best": 4}
    assert P.streaks(active, "2026-12-09") == {"current": 0, "best": 3}  # yesterday missed: broken
    assert P.streaks(set(), DAY) == {"current": 0, "best": 0}


def test_stats_total_this_iso_week_streaks_and_year():
    rows = {
        "2026-12-06": {"points": 50, "count": 4},  # Sunday: last week
        "2026-12-07": {"points": 20, "count": 2},  # Monday
        DAY: {"points": 12, "count": 3},
        "2024-01-01": {"points": 99, "count": 9},  # older than the grid's year
    }
    st = P.stats(rows, DAY)
    assert st == {"total": 181, "week": 32, "currentStreak": 3, "bestStreak": 3, "activitiesYear": 9}


# ---------- the backfill ----------


def history():
    t = ist("2026-11-02", 10)
    hard = [p["id"] for p in bank()["codingProblems"] if p["level"] == "hard"][:9]
    return {
        CODING_PROGRESS: [{"_id": f"{UID}:{p}", "pid": p, "solved": True, "solved_at": t + timedelta(minutes=i)}
                          for i, p in enumerate(hard)]
        + [{"_id": f"{UID}:basics-e1", "pid": "basics-e1", "solved": False, "updated_at": t}],
        APTITUDE_ANSWERS: [{"qid": "apt-series-e1", "solved": True, "started_at": t, "solved_at": t},
                           {"qid": "apt-series-e2", "solved": False, "updated_at": t}],
        MOCK_ATTEMPTS: [
            {"_id": "m1", "test_id": "tcs", "status": "finished", "finished_at": ist("2026-11-03", 9),
             "summary": {"pct": 70}, "honesty": {"tab": 4}},
            {"_id": "m2", "test_id": "tcs", "status": "finished", "finished_at": ist("2026-11-03", 18),
             "summary": {"pct": 95}, "honesty": {}},
            {"_id": "m3", "test_id": "tcs", "status": "running"},
        ],
        DAILY_PROGRESS: [{"day": "2026-11-04", "done": ["apt-series-e1"], "complete": True,
                          "completed_at": ist("2026-11-04", 20)}],
        ROADMAP_PROGRESS: [{"slug": "data-analyst", "tasks": {
            "s1-task-1": {"done": True, "done_at": ist("2026-11-05"), "proof": {"type": "text", "text": "x"}},
            "s1-task-2": {"done": True},  # no proof: nothing
        }}],
        ESSAYS: [{"_id": "e1", "state": "checked", "feedback": {"scores": {"overall": 8}},
                  "checked_at": ist("2026-11-06")},
                 {"_id": "e2", "state": "basic", "feedback": None, "created_at": ist("2026-11-06")}],
    }  # fmt: skip


def test_backfill_collects_every_source():
    evs = B.collect(history(), proof_of=lambda raw: raw.get("proof"))
    by = {}
    for e in evs:
        by.setdefault(e["source"], []).append(e)
    assert len(by["coding"]) == 9 and all(e["want"] == 40 for e in by["coding"])
    assert [e["item"] for e in by["mcq"]] == ["apt-series-e1"]
    assert [(e["want"], e["meta"]["attempt"]) for e in by["mock"]] == [(35, "m1"), (95, "m2")]
    assert [e["want"] for e in by["daily"]] == [20]
    assert [e["item"] for e in by["proof"]] == ["data-analyst:s1-task-1"]
    assert [e["want"] for e in by["essay"]] == [24]
    assert evs == sorted(evs, key=lambda e: e["at"])


async def test_backfill_is_idempotent_and_caps_each_historical_day():
    db = FakeDB()
    evs = B.collect(history(), proof_of=lambda raw: raw.get("proof"))
    dry = await B.apply(db, UID, evs, write=False)
    assert not db[POINTS_LEDGER].docs  # a dry run writes nothing
    first_run = await B.apply(db, UID, evs, write=True)
    assert first_run == dry
    assert total(db, day="2026-11-02") == 300  # 9 hard problems (360) and an answer on one day: capped at 300
    assert total(db, day="2026-11-03") == 35  # the first tcs attempt of the day only (halved)
    assert total(db, day="2026-11-04") == 20 and total(db, day="2026-11-05") == 25 and total(db, day="2026-11-06") == 24
    rows = len(db[POINTS_LEDGER].docs)
    again = await B.apply(db, UID, evs, write=True)
    assert again == {"awards": 0, "points": 0} and len(db[POINTS_LEDGER].docs) == rows
    assert await B.apply(db, UID, evs, write=False) == {"awards": 0, "points": 0}
    # a live award already made is never made again by the backfill
    db2 = FakeDB()
    await points.on_answer(db2, UID, "apt-series-e1", ist("2026-11-02", 9))
    r = await B.apply(db2, UID, evs, write=True)
    assert r["awards"] == first_run["awards"] - 1


@pytest.mark.parametrize("pct,tabs,want", [(100, 0, 100), (100, 3, 50), (33, 5, 16)])
def test_mock_points_examples(pct, tabs, want):
    assert P.mock_points(pct, tabs) == want
