"""nm7 Courses, PR L6-SQL: SQL chapter 8 got a new lesson 8.3 (All types of keys) and Foreign keys, Upserts and
Transactions moved to 8.4, 8.5 and 8.6. Records keep the id they were saved under and are read as today's id
(catalog.STORED), so existing progress, steps, notes, admin words and points move with the lesson, the new lesson
starts empty, and nothing in the database is rewritten. Runs with `pytest --noconftest`; fake people only."""

import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from app.college import atrisk_rules as A
from app.core.db import (
    CODING_PROGRESS,
    LESSON_NOTES,
    LESSON_OVERRIDES,
    LESSON_PROGRESS,
    LESSON_STEPS,
    POINTS_LEDGER,
    SETTINGS,
)
from app.lessons import catalog as C
from app.lessons import overrides as O
from app.lessons import router as L
from app.lessons import steps as S
from tests.lesson_helpers import do_checked_steps
from tests.points_fakedb import FakeDB

UID = "u-fake-renumber"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
OLD = datetime(2026, 11, 2, 10, 0, tzinfo=UTC)
MOVED = {"sql-8-3": "sql-8-4", "sql-8-4": "sql-8-5", "sql-8-5": "sql-8-6"}  # old id -> today's id


def old_done(db, old: str, at: datetime = OLD) -> None:
    """A lesson finished before the renumbering: saved under its old id (exactly what the old server wrote)."""
    db[LESSON_PROGRESS].docs[f"{UID}:{old}"] = {"_id": f"{UID}:{old}", "user_id": UID, "course": "sql",
                                                "lesson": old, "done_at": at, "tries": 2, "created_at": at}  # fmt: skip
    db[POINTS_LEDGER].docs[f"{UID}:lesson:{old}"] = {"_id": f"{UID}:lesson:{old}", "user_id": UID, "points": 5}


def solve(db, pid: str) -> None:
    db[CODING_PROGRESS].docs[f"{UID}:{pid}"] = {"_id": f"{UID}:{pid}", "user_id": UID, "pid": pid, "solved": True}


def test_the_id_map():
    assert C.LESSONS["sql"][C.LESSONS["sql"].index("sql-8-1") :][:6] == tuple(f"sql-8-{n}" for n in range(1, 7))
    assert C.PLANNED["sql"] == 61 == len(C.LESSONS["sql"])
    for old, new in MOVED.items():
        assert C.stored_id(new) == old and C.public_id(old) == new
    assert C.stored_id("sql-8-3") == "sql-8-keys" and C.public_id("sql-8-keys") == "sql-8-3"
    assert C.stored_id("sql-3-2") == "sql-3-2" == C.public_id("sql-3-2")  # lessons that never moved
    stored = set(C.STORED.values())
    assert "sql-8-keys" not in C.LESSONS["sql"] and len(stored) == len(C.STORED)  # the new lesson's id is new
    assert C.PRACTICE["sql-8-4"] == ("sql-joins-e12", "sql-joins-e13", "sql-joins-e16")  # Foreign keys' problems moved


def test_the_frontend_has_the_same_map():
    js = (ROOT / "frontend" / "src" / "lib" / "lessons" / "renumber.js").read_text(encoding="utf-8")
    pairs = dict(re.findall(r"'(sql-8-\d)': '(sql-8-[a-z0-9]+)'", js.split("STORED = {", 1)[1].split("}", 1)[0]))
    assert pairs == C.STORED


async def test_progress_moves_with_the_lesson_and_points_are_never_given_twice():
    db = FakeDB()
    old_done(db, "sql-8-3")  # Foreign keys, finished before: now lesson 8.4
    mine = await L.mine(AUTH, db)
    assert "sql-8-4" in mine["done"] and "sql-8-3" not in mine["done"]  # the new 8.3 starts empty
    assert mine["courses"]["sql"]["done"] == 1 and mine["courses"]["sql"]["total"] == 61
    solve(db, C.PRACTICE["sql-8-4"][0])
    r = await L.finish("sql-8-4", L.DoneIn(), AUTH, db)
    assert r["first"] is False and r["points"] == 0  # grandfathered: no new steps asked, no points again
    assert set(db[LESSON_PROGRESS].docs) == {f"{UID}:sql-8-3"}  # nothing new written, nothing rewritten
    solve(db, C.PRACTICE["sql-8-3"][0])
    await do_checked_steps(db, AUTH, "sql-8-3")  # its Cheat sheet, Quiz and Assignment, when it has them
    r = await L.finish("sql-8-3", L.DoneIn(), AUTH, db)  # All types of keys: a new lesson, new points
    assert r["first"] is True and r["points"] == 5
    assert db[LESSON_PROGRESS].docs[f"{UID}:sql-8-keys"]["lesson"] == "sql-8-keys"
    assert f"{UID}:lesson:sql-8-keys" in db[POINTS_LEDGER].docs
    assert set((await L.mine(AUTH, db))["done"]) == {"sql-8-3", "sql-8-4"}


async def test_steps_and_notes_move_with_the_lesson():
    db = FakeDB()
    db[LESSON_STEPS].docs[f"{UID}:sql-8-4"] = {"_id": f"{UID}:sql-8-4", "user_id": UID, "course": "sql",
                                               "lesson": "sql-8-4", "steps": {"understand": OLD}}  # fmt: skip
    note = {"lesson": "sql-8-4", "text": "ON CONFLICT", "updated_at": OLD}
    db[LESSON_NOTES].docs[f"{UID}:sql-8-4"] = {"_id": f"{UID}:sql-8-4", "user_id": UID, "course": "sql", **note}
    st = await S.state("sql-8-5", AUTH, db)  # Upserts, once 8.4
    assert st["steps"] == ["understand"] and st["note"]["text"] == "ON CONFLICT"
    assert (await S.state("sql-8-4", AUTH, db))["note"] is None  # Foreign keys has its own (none)
    assert [n["lesson"] for n in (await S.my_notes(AUTH, db))["notes"]] == ["sql-8-5"]
    assert (await L.mine(AUTH, db))["steps"] == {"sql-8-5": ["understand"]}
    await S.save_note("sql-8-5", S.NoteIn(text="Upsert: insert or update"), AUTH, db)
    assert db[LESSON_NOTES].docs[f"{UID}:sql-8-4"]["text"] == "Upsert: insert or update"  # same record, updated
    await S.save_step("sql-8-3", "intro", S.StepIn(), AUTH, db)
    assert f"{UID}:sql-8-keys" in db[LESSON_STEPS].docs


async def test_admin_words_move_with_the_lesson():
    db = FakeDB()
    db[LESSON_OVERRIDES].docs["sql-8-5"] = {"_id": "sql-8-5", "hidden": True, "text": {}}  # Transactions, hidden before
    assert await O.hidden_ids(db) == {"sql-8-6"}


def test_study_plan_tasks_name_the_lesson_they_meant():
    old = {
        "type": "lesson",
        "course": "sql",
        "ref": "sql-8-3",
        "title": "SQL course: lesson 8.3",
        "path": "/me/courses/sql/sql-8-3",
    }
    assert A.lesson_task(old) | {} == {**old, "title": "SQL course: lesson 8.4", "path": "/me/courses/sql/sql-8-4"}
    ctx = {"lessons": {"sql": ("sql-8-2", "sql-8-3")}, "lessons_done": {"sql-8-2"}}
    (task,) = A._lessons(ctx, "sql")
    assert task["ref"] == "sql-8-keys" and task["path"] == "/me/courses/sql/sql-8-3"
    assert A.task_done(task, 1, {"lessons": {"sql-8-keys"}}, "2026-12-01")
    assert A.lesson_task(task)["title"] == "SQL course: lesson 8.3"


LIVE = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)  # the first server start with lesson 8.3 (any moment after OLD)


async def test_lesson_8_3_go_live_is_stored_once_at_server_start(monkeypatch):
    db = FakeDB()
    monkeypatch.setattr(L, "now", lambda: LIVE)
    await L.mark_added(db)
    assert db[SETTINGS].docs["sql_lesson_8_3_live_at"]["at"] == LIVE
    assert await L.added_times(db) == {"sql-8-3": LIVE}
    monkeypatch.setattr(L, "now", lambda: LIVE + timedelta(days=5))
    await L.mark_added(db)  # a later start (a redeploy) leaves it as it is
    assert await L.added_times(db) == {"sql-8-3": LIVE}
    assert list(db[SETTINGS].docs) == ["sql_lesson_8_3_live_at"]


def test_server_start_stores_the_go_live_of_lesson_8_3():
    main = (Path(__file__).resolve().parents[1] / "app/main.py").read_text(encoding="utf-8")
    work = main.split("async def startup_work(db)", 1)[1].split("\nasync def ", 1)[0]
    assert "await lessons_router.mark_added(db)" in work  # filled at go-live, by the server start


def test_a_new_lesson_never_takes_a_certificate_away():
    ids = C.LESSONS["sql"]
    added = {"sql-8-3": LIVE}
    passed = dict.fromkeys(C.QUIZZES["sql"].values(), OLD)
    before = {x: OLD for x in ids if x != "sql-8-3"}  # all 60 old lessons, finished before 8.3 went live
    assert C.certificate("sql", before, passed, added)["earned"] is True
    assert C.certificate("sql", before, passed, added)["lessons"] == 61
    just = {**before, "sql-9-1": LIVE - timedelta(seconds=1)}  # the last one a second before go-live: still kept
    assert C.certificate("sql", just, passed, added)["earned"] is True
    late = {**before, "sql-9-1": LIVE + timedelta(seconds=1)}  # finished after: 8.3 is needed
    assert C.certificate("sql", late, passed, added)["earned"] is False
    assert C.certificate("sql", {**late, "sql-8-3": LIVE + timedelta(days=1)}, passed, added)["earned"]
    assert C.certificate("sql", before, passed)["earned"] is False  # no stored go-live: 8.3 is asked of everyone
    naive = {k: v.replace(tzinfo=None) for k, v in before.items()}  # Mongo hands back naive UTC times
    assert C.certificate("sql", naive, {k: v.replace(tzinfo=None) for k, v in passed.items()}, added)["earned"] is True


def test_download_my_data_names_todays_lesson():
    from app.hire.vetting import trust as T

    assert T._lesson_ids({"lesson": "sql-8-3", "text": "x"}) == {"lesson": "sql-8-4", "text": "x"}
    assert T._lesson_ids({"lesson": "sql-8-keys"})["lesson"] == "sql-8-3"
