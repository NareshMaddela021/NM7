"""nm7 Courses with no database (runs with `pytest --noconftest`): the server's list of live lessons matches the lesson
files, a finished lesson gives 5 points once (inside the 300-a-day cap, counted for the streak and the grid), an
unknown lesson is refused, progress per course, and the DPDP lines (retention, erase, Download my data). The ledger
runs on the in-memory stand-in (tests/points_fakedb.py). Fake people only."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import CODING_PROGRESS, COLLECTIONS, LESSON_PROGRESS, LESSON_STEPS, POINTS_DAYS, POINTS_LEDGER
from app.core.errors import ApiError
from app.core.time import IST
from app.lessons import catalog as C
from app.lessons import dsacourse as D
from app.lessons import router as L
from app.lessons import steps as S
from app.seek import points
from app.seek import points_rules as P
from app.trust import retention as R
from tests.lesson_helpers import do_checked_steps
from tests.points_fakedb import FakeDB

UID = "u-fake-lessons"
DAY = "2026-12-08"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content" / "courses"
# PLAN DSA-BEGINNER: kept DSA lessons move to course questions chapter by chapter; these are still on the old rule
OLD_DSA = [x for x in C.LESSONS["dsa"] if C.PRACTICE.get(x) and not S._course_questions(x)]
# another old lesson that shares none of the first one's practice problems (some neighbours share one)
OTHER_DSA = next((x for x in OLD_DSA[1:] if not set(C.PRACTICE[x]) & set(C.PRACTICE[OLD_DSA[0]])), None)


def every_dsa_lesson_is_moved() -> bool:
    """Once every chapter is written no DSA lesson is left on the old rule: then all 109 are live and each has its
    course problems (10 practice and an assignment) and the course parts."""
    if OLD_DSA:
        return False
    assert len(C.LESSONS["dsa"]) == C.PLANNED["dsa"] == 109
    for x in C.LESSONS["dsa"]:
        k = D.lesson_keys(x)
        assert S._course_questions(x) and k and len(k["practice"]) == 10 and k["assignment"], x
        assert {"understand", "practise", "assignment"} <= set(S.applicable(x)), x
    return True


def ist(day: str, hh: int = 10) -> datetime:
    y, m, d = (int(x) for x in day.split("-"))
    return datetime(y, m, d, hh, 0, tzinfo=IST).astimezone(UTC)


def test_the_live_lessons_are_the_lesson_files():
    for course, ids in C.LESSONS.items():
        files = {p.stem for p in (CONTENT / course / "lessons").glob("*.json")}
        assert files == set(ids), files ^ set(ids)  # a lesson is live on the server exactly when its file exists
        plan = json.loads((CONTENT / course / "course.json").read_text(encoding="utf-8"))
        planned = [lesson["id"] for ch in plan["chapters"] for lesson in ch["lessons"]]
        assert len(planned) == C.PLANNED[course]
        assert [x for x in planned if x in ids] == list(ids)  # in course order


def test_the_practice_problems_are_the_lesson_files():
    old_way = set()
    for course, ids in C.LESSONS.items():
        for lid in ids:
            lesson = json.loads((CONTENT / course / "lessons" / f"{lid}.json").read_text(encoding="utf-8"))
            if "practice" not in lesson:
                # PLAN DSA-BEGINNER, PLAN PY, JavaScript and Prompt engineering: a code course lesson's problems are its
                # course questions (PR APT-L: a long-format Aptitude lesson's; a new Excel lesson, chapters 12 to 18)
                assert (
                    course
                    in (
                        "dsa",
                        "py",
                        "js",
                        "pe",
                        "ge",
                        "ag",
                        "pm",
                        "da",
                        "st",
                        "pb",
                        "aptitude",
                        "excel",
                        "ml",
                        "dl",
                        "nl",
                        "mlops",
                    )
                    and lid not in C.PRACTICE
                ), lid
                continue
            old_way.add(lid)
            assert C.PRACTICE[lid] == tuple(lesson["practice"]), lid
            assert len(set(C.PRACTICE[lid])) == 3, lid
    assert set(C.PRACTICE) == old_way


def solve(db, pid: str, solved: bool = True) -> None:
    db[CODING_PROGRESS].docs[f"{UID}:{pid}"] = {"_id": f"{UID}:{pid}", "user_id": UID, "pid": pid, "solved": solved}


def test_points_rules():
    assert P.LESSON == 5 and "lesson" in P.SOURCES
    assert C.course_of("sql-3-3") == "sql"
    assert C.course_of("sql-99-1") is None


async def test_a_lesson_gives_5_once_and_counts_as_an_activity():
    db = FakeDB()
    at = ist(DAY)
    assert await points.on_lesson(db, UID, "sql-1-1", at) == 5
    assert await points.on_lesson(db, UID, "sql-1-1", at + timedelta(days=3)) == 0
    assert await points.on_lesson(db, UID, "sql-1-2", at) == 5
    day = db[POINTS_DAYS].docs[f"{UID}:{DAY}"]
    assert day["points"] == 10 and day["count"] == 2 and day["n"] == {"lesson": 2}
    assert f"{UID}:lesson:sql-1-1" in db[POINTS_LEDGER].docs
    cell = P.cell(DAY, day)
    assert cell["sources"] == [{"source": "lesson", "count": 2, "points": 10}]


async def test_lesson_points_stay_inside_the_300_cap():
    db = FakeDB()
    at = ist(DAY)
    for k in range(59):
        await points.award(db, UID, "mcq", f"q{k}", 5, at)  # 295
    assert await points.on_lesson(db, UID, "sql-1-1", at) == 5
    assert await points.on_lesson(db, UID, "sql-1-2", at) == 0
    assert db[POINTS_DAYS].docs[f"{UID}:{DAY}"]["count"] == 61  # still an activity


async def test_finish_needs_one_practice_problem_solved():
    """PLAN DSA-BEGINNER: the DSA course uses the strict rule; a lesson kept from before (no course problems yet) still
    needs one of its 3 practice problems solved for its Practise part, and its step-through read."""
    if every_dsa_lesson_is_moved():
        return
    db = FakeDB()
    OLD, OTHER = OLD_DSA[0], OTHER_DSA
    with pytest.raises(ApiError) as e:
        await L.finish(OLD, L.DoneIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "steps_first"
    assert e.value.extra["missing"] == ["understand", "practise"]
    await S.save_step(OLD, "understand", S.StepIn(), AUTH, db)
    solve(db, C.PRACTICE[OLD][0], solved=False)  # tried, not solved
    solve(db, C.PRACTICE[OTHER][2])  # another lesson's problem
    with pytest.raises(ApiError) as e:
        await S.save_step(OLD, "practise", S.StepIn(), AUTH, db)
    assert e.value.code == "practice_first"
    with pytest.raises(ApiError):
        await L.finish(OLD, L.DoneIn(), AUTH, db)
    assert f"{UID}:{OLD}" not in db[LESSON_PROGRESS].docs and not db[POINTS_LEDGER].docs
    solve(db, C.PRACTICE[OLD][2])  # any one of the three is enough
    await S.save_step(OLD, "practise", S.StepIn(), AUTH, db)
    r = await L.finish(OLD, L.DoneIn(), AUTH, db)
    assert r["first"] is True and r["points"] == 5


async def test_a_sql_lesson_needs_every_part_and_no_practice_sql_solve_stands_in():
    """SCF-3: the SQL course's POST /done asks every part really done; a Practice > SQL solve is not enough."""
    db = FakeDB()
    for pid in C.PRACTICE["sql-1-1"]:
        solve(db, pid)
    with pytest.raises(ApiError) as e:
        await L.finish("sql-1-1", L.DoneIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "steps_first"
    assert e.value.extra["missing"] == ["understand", "cheatsheet", "quiz", "practise", "assignment"]
    assert f"{UID}:sql-1-1" not in db[LESSON_PROGRESS].docs and not db[POINTS_LEDGER].docs
    await do_checked_steps(db, AUTH, "sql-1-1")
    r = await L.finish("sql-1-1", L.DoneIn(), AUTH, db)
    assert r["first"] is True and r["points"] == 5


async def test_finish_endpoint_saves_once_and_reports_progress():
    db = FakeDB()
    solve(db, C.PRACTICE["sql-1-1"][1])
    await do_checked_steps(db, AUTH, "sql-1-1")
    r = await L.finish("sql-1-1", L.DoneIn(tries=2), AUTH, db)
    assert r["first"] is True and r["points"] == 5
    assert r["courses"]["sql"]["done"] == 1 and r["courses"]["sql"]["total"] == 64
    assert r["courses"]["sql"]["finished"] is False
    doc = db[LESSON_PROGRESS].docs[f"{UID}:sql-1-1"]
    assert doc["course"] == "sql" and doc["tries"] == 2 and doc["user_id"] == UID
    again = await L.finish("sql-1-1", L.DoneIn(tries=9), AUTH, db)
    assert again["first"] is False and again["points"] == 0
    assert db[LESSON_PROGRESS].docs[f"{UID}:sql-1-1"]["tries"] == 2  # the first finish is kept
    mine = await L.mine(AUTH, db)
    assert list(mine["done"]) == ["sql-1-1"] and isinstance(mine["done"]["sql-1-1"], int)
    assert mine["pointsPerLesson"] == 5
    with pytest.raises(ApiError) as e:
        await L.finish("sql-9-9", L.DoneIn(), AUTH, db)
    assert e.value.status == 404


def test_progress_finishes_only_when_every_planned_lesson_is_done():
    assert C.progress(set())["sql"] == {"done": 0, "live": len(C.LESSONS["sql"]), "total": 64, "finished": False}
    assert C.progress(set(C.LESSONS["sql"]))["sql"]["finished"] is (len(C.LESSONS["sql"]) == 64)


def test_dsa_practice_problems_are_coding_practice_problems_of_the_lesson_topic():
    bank = ROOT / "frontend" / "src" / "content" / "coding" / "problems"
    for lid in C.LESSONS["dsa"]:
        lesson = json.loads((CONTENT / "dsa" / "lessons" / f"{lid}.json").read_text(encoding="utf-8"))
        if lid not in C.PRACTICE:  # a new DSA course lesson (its own course questions)
            continue
        ids = {p["id"] for p in json.loads((bank / f"{lesson['topic']}.json").read_text(encoding="utf-8"))}
        assert set(C.PRACTICE[lid]) <= ids, lid


async def finish_a_moved_dsa_lesson(db) -> tuple[dict, str]:
    """A DSA lesson in the new format (a reused slot, so it once had Coding practice problems): finished only when its
    read, cheat sheet, MCQ and every course problem are done; a Coding practice solve no longer stands in."""
    lesson = next(x for x in C.LESSONS["dsa"] if C.PRACTICE.get(x))
    assert C.course_of(lesson) == "dsa"
    for pid in C.PRACTICE[lesson]:
        solve(db, pid)
    with pytest.raises(ApiError) as e:
        await L.finish(lesson, L.DoneIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "steps_first"
    x = S.extras_of(lesson)
    for step in S.applicable(lesson):
        if step in ("practise", "assignment"):
            continue
        await S.save_step(lesson, step, S.StepIn(answers=x["quiz"]) if step == "quiz" else S.StepIn(), AUTH, db)
    with pytest.raises(ApiError) as e:  # the course problems are left
        await L.finish(lesson, L.DoneIn(), AUTH, db)
    assert e.value.code == "steps_first" and e.value.extra["missing"] == ["practise", "assignment"]
    # every course problem solved, as app/lessons/dsacourse.py records it (like tests/lesson_helpers.py for SQL)
    k = D.lesson_keys(lesson)
    solved = {f"course_questions.{q}.solved": True for q in [*k["practice"], k["assignment"]]}
    await db[LESSON_STEPS].update_one({"_id": f"{UID}:{C.stored_id(lesson)}"},
                                      {"$set": {"steps.practise": 1, "steps.assignment": 1, **solved}})  # fmt: skip
    return await L.finish(lesson, L.DoneIn(tries=1), AUTH, db), lesson


async def test_dsa_lesson_needs_a_coding_practice_solve_and_counts_x_of_109():
    db = FakeDB()
    if every_dsa_lesson_is_moved():
        r, old = await finish_a_moved_dsa_lesson(db)
    else:
        old, other = OLD_DSA[0], OTHER_DSA
        assert C.course_of(old) == "dsa"
        with pytest.raises(ApiError) as e:
            await L.finish(old, L.DoneIn(), AUTH, db)
        assert e.value.status == 409 and e.value.code == "steps_first"
        await S.save_step(old, "understand", S.StepIn(), AUTH, db)
        solve(db, C.PRACTICE[other][0])  # another lesson's problem
        solve(db, C.PRACTICE[old][1], solved=False)  # tried, not solved
        with pytest.raises(ApiError):
            await S.save_step(old, "practise", S.StepIn(), AUTH, db)
        solve(db, C.PRACTICE[old][0])  # solved on Coding practice
        await S.save_step(old, "practise", S.StepIn(), AUTH, db)
        r = await L.finish(old, L.DoneIn(tries=1), AUTH, db)
    assert r["first"] is True and r["points"] == 5
    # PLAN DSA-BEGINNER: 109 planned lessons; the 82 kept from before and the new ones written so far are live
    live = len(C.LESSONS["dsa"])
    assert C.PLANNED["dsa"] == 109 and 83 <= live <= 109
    assert r["courses"]["dsa"] == {"done": 1, "live": live, "total": 109, "finished": False}
    assert r["courses"]["sql"]["done"] == 0
    assert db[LESSON_PROGRESS].docs[f"{UID}:{old}"]["course"] == "dsa"
    with pytest.raises(ApiError) as e:
        await L.finish("dsa-21-1", L.DoneIn(), AUTH, db)  # no such lesson
    assert e.value.status == 404
    every_lesson = {x: ist(DAY) for x in C.LESSONS["dsa"]}
    # every live lesson done: not earned while the course is still being written (the course exam earns it)
    assert C.certificate("dsa", every_lesson, {})["earned"] is (live == 109 and not C.QUIZZES["dsa"])


def test_dpdp_retention_erase_and_export():
    dt = R.TYPES["course_lessons"]
    assert dt.collection == LESSON_PROGRESS and dt.days == 1095 and dt.field == "updated_at"
    assert LESSON_PROGRESS in COLLECTIONS
    app = ROOT / "backend" / "app"
    assert "LESSON_PROGRESS" in (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "courseLessons" in (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    legal = (ROOT / "frontend" / "src" / "pages" / "legal" / "Legal.jsx").read_text(encoding="utf-8")
    assert "Courses lessons" in legal
