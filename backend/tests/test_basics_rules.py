"""Programming basics with no database (runs with `pytest --noconftest`): 5 points for a basics problem's first solve
(0 when the solution was opened first, still an activity), inside the 300-a-day cap; checkpoints marked again on the
server (4 of 5 passes), +10 once per topic and the badge; the certificate from all 25 badges, shown on the Job
Profile only with its switch on (off by default); Daily practice giving a "new to coding" student one basics problem
in place of the coding item, decided once a day; the share text and links. The ledger and the collections run on the
in-memory stand-in (tests/points_fakedb.py). Fake people and data only."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.core.db import BASICS_CHECKPOINTS, CODING_PROGRESS, DAILY_PROGRESS, JOB_PROFILES, POINTS_DAYS, POINTS_LEDGER
from app.core.errors import ApiError
from app.core.time import IST
from app.profile.service import privacy_of
from app.seek import basics, daily, points
from app.seek import daily_rules as D
from app.seek import points_rules as P
from app.seek.mock.engine import bank
from app.social import rules as S
from tests.points_fakedb import FakeDB

UID = "u-fake-basics"
DAY = "2026-12-08"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))


def ist(day: str, hh: int = 10) -> datetime:
    y, m, d = (int(x) for x in day.split("-"))
    return datetime(y, m, d, hh, 0, tzinfo=IST).astimezone(UTC)


def basics_ids(n: int) -> list[str]:
    return [p["id"] for p in bank()["basicsProblems"]][:n]


def key(topic: str) -> list[int]:
    return basics.answer_key(topic, "python")


# ---------- the bank ----------


def test_the_bank_has_25_topics_471_problems_and_a_key_per_topic():
    b = bank()
    assert len(b["basicsTopics"]) == 25
    assert len(b["basicsProblems"]) == 471
    assert {p["topic"] for p in b["basicsProblems"]} == set(b["basicsTopics"])
    for t in b["basicsTopics"]:
        k = key(t)
        assert len(k) == 5 and all(0 <= a <= 3 for a in k), t
    for lang in ("c", "cpp", "java", "javascript"):  # C, C++, Java and JavaScript have their own checkpoint questions
        k = basics.answer_key("variables", lang)
        assert len(k) == 5 and all(0 <= a <= 3 for a in k), lang
    assert basics.answer_key("variables", "ruby") is None
    assert points.problem_of("pb-variables-1") == ("basics", "easy")
    assert points.problem_of("basics-e1")[0] == "coding"  # the old Coding practice "Basics & math" stays coding


# ---------- points ----------


def test_points_table():
    assert P.BASICS == 5 and P.CHECKPOINT == 10
    assert [P.problem_points("basics", lv) for lv in ("easy", "medium", "hard")] == [5, 5, 5]
    assert "basics" in P.SOURCES


async def test_a_basics_solve_gives_5_once_and_0_after_seeing_the_solution():
    db = FakeDB()
    a, b, c = basics_ids(3)
    at = ist(DAY)
    assert await points.on_solve(db, UID, a, at) == 5
    assert await points.on_solve(db, UID, a, at + timedelta(days=1)) == 0  # re-solve
    assert await points.on_solve(db, UID, b, at, saw_solution=True) == 0  # solution opened first: no points
    assert db[POINTS_LEDGER].docs[f"{UID}:basics:{b}"]["meta"] == {"level": "easy", "solutionShown": True}
    assert await points.on_solve(db, UID, b, at) == 0  # and never later either
    assert await points.on_solve(db, UID, c, at) == 5
    day = db[POINTS_DAYS].docs[f"{UID}:{DAY}"]
    assert day["points"] == 10 and day["count"] == 3  # the 0-point solve still counts for the streak and the grid
    assert day["n"] == {"basics": 3}


async def test_basics_points_stay_inside_the_300_cap():
    db = FakeDB()
    at = ist(DAY)
    hard = [p["id"] for p in bank()["codingProblems"] if p["level"] == "hard"][:7]
    for pid in hard:
        await points.on_solve(db, UID, pid, at)  # 280
    got = [await points.on_solve(db, UID, pid, at) for pid in basics_ids(6)]
    assert got == [5, 5, 5, 5, 0, 0]
    assert db[POINTS_DAYS].docs[f"{UID}:{DAY}"]["points"] == 300


async def test_a_checkpoint_gives_10_once_per_topic():
    db = FakeDB()
    assert await points.on_checkpoint(db, UID, "variables", ist(DAY)) == 10
    assert await points.on_checkpoint(db, UID, "variables", ist(DAY) + timedelta(days=2)) == 0
    assert await points.on_checkpoint(db, UID, "input", ist(DAY)) == 10
    assert f"{UID}:basics:checkpoint:variables" in db[POINTS_LEDGER].docs


# ---------- checkpoints and the certificate ----------


def test_mark_4_of_5_passes():
    k = [0, 1, 2, 3, 0]
    assert basics.mark(k, k) == {"results": [True] * 5, "right": 5, "total": 5, "passed": True}
    assert basics.mark([1, 1, 2, 3, 0], k)["passed"] is True
    assert basics.mark([1, 0, 2, 3, 0], k) == {
        "results": [False, False, True, True, True],
        "right": 3,
        "total": 5,
        "passed": False,
    }
    assert basics.mark([], k)["right"] == 0
    assert basics.mark([0], [])["passed"] is False


def test_the_certificate_needs_every_topic():
    t1, t2 = datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 5, tzinfo=UTC)
    docs = [{"topic": "a", "passed": True, "passed_at": t1}, {"topic": "b", "passed": True, "passed_at": t2}]
    assert basics.certificate(docs, ["a", "b"]) == {"earned": True, "at": int(t2.timestamp() * 1000), "topics": 2}
    assert basics.certificate(docs[:1], ["a", "b"])["earned"] is False
    assert basics.certificate([{"topic": "a", "passed": False}, docs[1]], ["a", "b"])["earned"] is False
    assert basics.certificate([], [])["earned"] is False


async def test_the_checkpoint_endpoint_marks_again_gives_points_once_and_the_badge():
    db = FakeDB()
    right = key("variables")
    wrong = [(a + 1) % 4 for a in right]
    r = await basics.check("variables", basics.CheckpointIn(lang="python", answers=wrong), AUTH, db)
    assert r["passed"] is False and r["points"] == 0 and r["right"] == 0
    r = await basics.check("variables", basics.CheckpointIn(lang="python", answers=right), AUTH, db)
    assert r == {**basics.mark(right, right), "firstPass": True, "points": 10, "certificate": False}
    r = await basics.check("variables", basics.CheckpointIn(lang="python", answers=right), AUTH, db)
    assert r["firstPass"] is False and r["points"] == 0
    doc = db[BASICS_CHECKPOINTS].docs[f"{UID}:variables"]
    assert doc["tries"] == 3 and doc["best"] == 5 and doc["passed"] is True and doc["passed_at"]
    mine = await basics.mine(AUTH, db)
    assert mine["checkpoints"] == {"variables": {"passed": True, "best": 5, "tries": 3}}
    assert mine["certificate"]["earned"] is False and mine["certificate"]["showOnJobProfile"] is False


async def test_the_last_badge_earns_the_certificate():
    db = FakeDB()
    topics = basics.topics()
    for t in topics[:-1]:
        await basics.check(t, basics.CheckpointIn(answers=key(t)), AUTH, db)
    assert await basics.all_badges(db, UID) is False
    r = await basics.check(topics[-1], basics.CheckpointIn(answers=key(topics[-1])), AUTH, db)
    assert r["certificate"] is True
    assert await basics.all_badges(db, UID) is True
    assert (await basics.certificate_of(db, UID))["earned"] is True


async def test_an_unknown_topic_or_language_is_not_found():
    db = FakeDB()
    with pytest.raises(ApiError) as e:
        await basics.check("nope", basics.CheckpointIn(answers=[0] * 5), AUTH, db)
    assert e.value.status == 404
    r = await basics.check(
        "variables", basics.CheckpointIn(lang="java", answers=basics.answer_key("variables", "java")), AUTH, db
    )
    assert r["right"] == 5  # a language with its own questions is marked against its own key
    with pytest.raises(ValidationError):
        basics.CheckpointIn(lang="ruby", answers=[0] * 5)


async def test_the_certificate_switch_is_off_by_default():
    db = FakeDB()
    assert privacy_of(None)["basics_cert"] is False
    assert privacy_of({"privacy": {"basics_cert": True}})["basics_cert"] is True
    assert await basics.shows_certificate(db, UID) is False
    await db[JOB_PROFILES].insert_one({"_id": UID, "privacy": {"basics_cert": True}})
    assert await basics.shows_certificate(db, UID) is True


# ---------- Daily practice: new to coding ----------


def test_the_daily_basics_item_is_a_fixed_turn_by_date():
    pool = D.pools(bank())["basics"]
    every = bank()["basicsProblems"]
    assert len(pool) == sum(1 for p in every if p["level"] != "hard") > 300  # Easy and Medium, like the other kinds
    a = D.basics_item(DAY, pool)
    assert a == D.basics_item(DAY, list(reversed(pool)))  # never depends on the order it came in
    assert a["kind"] == "basics" and a["id"].startswith("pb-")
    week = {D.basics_item(D.shift(DAY, n), pool)["id"] for n in range(30)}
    assert len(week) == 30  # a different problem every day
    assert D.basics_item(DAY, []) is None


def test_who_is_new_to_coding_and_the_swap():
    assert D.is_new_coder(0, False) is True
    assert D.is_new_coder(1, False) is False  # has solved a coding problem: keeps the coding item
    assert D.is_new_coder(0, True) is False  # every basics badge: ready for coding
    items = [{"id": "q1", "kind": "aptitude"}, {"id": "c1", "kind": "coding"}, {"id": "s1", "kind": "sql"}]
    b = {"id": "pb-variables-1", "kind": "basics", "topic": "variables", "level": "easy"}
    assert D.personal(items, True, b) == [items[0], b, items[2]]
    assert D.personal(items, False, b) == items
    assert D.personal(items, True, None) == items
    assert "basics" in D.CODE_KINDS  # done when solved on the practice page (coding_progress)
    doc = {"solved": True, "solved_at": ist(DAY)}
    assert D.done_from(b, doc, DAY) is True


async def test_items_for_swaps_for_a_new_coder_and_saves_nothing():
    db = FakeDB()
    items = [{"id": "q1", "kind": "aptitude"}, {"id": "c1", "kind": "coding"}]
    t = ist(DAY)
    got = await daily.items_for(db, UID, DAY, items, t)
    assert got[1]["kind"] == "basics" and got[0] == items[0]
    assert db[DAILY_PROGRESS].docs == {}  # nothing saved about the person just for viewing the set
    # solving a coding problem later that day does not change today's set; tomorrow it is the coding item again
    coding = bank()["codingProblems"][0]["id"]
    await db[CODING_PROGRESS].insert_one(
        {"_id": f"{UID}:{coding}", "user_id": UID, "pid": coding, "solved": True, "solved_at": t}
    )
    assert (await daily.items_for(db, UID, DAY, items, t))[1]["kind"] == "basics"
    tomorrow = D.shift(DAY, 1)
    assert await daily.items_for(db, UID, tomorrow, items, ist(tomorrow)) == items


async def test_an_older_coding_solve_without_a_time_still_counts():
    db = FakeDB()
    coding = bank()["codingProblems"][0]["id"]
    await db[CODING_PROGRESS].insert_one({"_id": f"{UID}:{coding}", "user_id": UID, "pid": coding, "solved": True})
    assert await daily._new_coder(db, UID, DAY) is False


async def test_a_basics_solve_does_not_end_new_to_coding():
    db = FakeDB()
    pid = basics_ids(1)[0]
    await db[CODING_PROGRESS].insert_one({"_id": f"{UID}:{pid}", "user_id": UID, "pid": pid, "solved": True})
    assert await daily._new_coder(db, UID, DAY) is True


# ---------- sharing ----------


def test_share_links_and_text():
    assert S.practice_route("basics", "pb-variables-1") == "/me/practice/basics/pb-variables-1"
    assert S.practice_route("sql", "s1") == "/me/practice/sql/s1"
    assert S.practice_route("coding", "basics-e1") == "/me/practice/coding/basics-e1"
    assert S.solve_text(None, "basics", "easy", None) == "Solved a Programming basics problem (Easy)"
