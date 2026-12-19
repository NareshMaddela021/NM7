"""PLAN DSA-BEGINNER (DSA-0): the DSA course in course mode on the server. The order and problem ids are the frontend's
(dsacourse_keys.json is up to date); the course has 20 chapters and 109 planned lessons; a lesson's chapter comes from
the order; a course problem is passed only in Python or JavaScript (Java and C++ run later, no runner is called) and
completes Coding practice and the Assignment; the strict rule finishes a DSA lesson only with every part done; a
passed quick check finishes chapter 1; the exam lock asks every planned lesson and every grand assignment; Admin has a
video slot for every DSA lesson and the Start here items. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import GRAND_ASSIGNMENTS, LESSON_STEPS
from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import dsacourse as D
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons import steps as S

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
T0 = datetime(2026, 12, 1, 6, 0, tzinfo=UTC)
LESSON = "dsa-b1-1"  # 1.1 print: the finished example lesson


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py` after changing the DSA course content."""
    mod = _keys_script()
    assert (ROOT / "backend" / "app" / "lessons" / "dsacourse_keys.json").read_text(encoding="utf-8") == mod.text()


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "dsacourse" / "order.json").read_text(encoding="utf-8"))
    assert len(C.DSA_CHAPTERS) == 20 and C.PLANNED["dsa"] == 109
    assert list(C.DSA_CHAPTERS) == [c["id"] for c in order["chapters"]]
    assert C.DSA_START == ("dsa-start-what", "dsa-start-how", "dsa-start-check")
    planned = [x for ids in C.DSA_CHAPTERS.values() for x in ids]
    files = {p.stem for p in (CONTENT / "courses" / "dsa" / "lessons").glob("*.json")}
    assert C.LESSONS["dsa"] == tuple(x for x in planned if x in files)  # the live ones, in course order
    assert C.chapter_id("dsa-2-2") == "dsa-ch3" and C.chapter_id("dsa-b1-1") == "dsa-ch1"
    assert C.chapter_id("dsa-10-4") == "dsa-ch15"  # never from the digits of the id
    assert "dsa-3-5" not in planned and C.dsa_keys()["redirects"] == {"dsa-3-5": "dsa-3-1"}
    assert D.lesson_keys(LESSON) == {
        "practice": [f"{LESSON}-q{n}" for n in range(1, 11)],
        "assignment": f"{LESSON}-q11",
    }


def test_a_finished_lesson_has_the_course_parts():
    assert S.applicable(LESSON) == ["intro", "understand", "cheatsheet", "quiz", "practise", "assignment"]
    assert S.extras_of(LESSON)["quizWhy"]  # the MCQ explanations are sent by the server (reveal)
    kept = [x for x in C.LESSONS["dsa"] if C.PRACTICE.get(x) and not S._course_questions(x)]
    for x in kept:  # a kept lesson not rewritten yet
        assert S.applicable(x) == ["understand", "practise"], x
    assert kept or len(C.LESSONS["dsa"]) == C.PLANNED["dsa"]  # none is left once every chapter is written


async def solve_all(db, uid: str, lesson: str, lang: str = "python") -> dict:
    k = D.lesson_keys(lesson)
    r = {}
    for qid in [*k["practice"], k["assignment"]]:
        r = await D.result(qid, D.ResultIn(lang=lang, passed=True, passed_tests=1, total_tests=1), auth(uid), db)
    return r


async def test_a_problem_passes_only_in_python_or_javascript_and_completes_the_parts(db):
    uid, me = "d1", auth("d1")
    q1 = f"{LESSON}-q1"
    for lang in ("java", "cpp"):
        with pytest.raises(ApiError) as e:
            await D.result(q1, D.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.status == 409 and e.value.code == "runs_later"
    r = await D.result(q1, D.ResultIn(lang="python", passed=False, passed_tests=0, total_tests=1), me, db)
    assert r["solved"] is False and r["first"] is False
    r = await D.result(q1, D.ResultIn(lang="javascript", passed=True, passed_tests=1, total_tests=1), me, db)
    assert r["solved"] is True and r["first"] is True
    assert r["progress"]["questions"][q1]["tries"] == 2 and r["progress"]["practiceDone"] is False
    with pytest.raises(ApiError) as e:
        await D.result("dsa-nope-q1", D.ResultIn(lang="python", passed=True), me, db)
    assert e.value.status == 404
    r = await solve_all(db, uid, LESSON)
    assert r["progress"]["practiceDone"] is True and r["progress"]["assignmentDone"] is True
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{LESSON}"})
    assert {"practise", "assignment"} <= set(doc["steps"])
    with pytest.raises(ApiError) as e:  # Coding practice is marked by the course problems, never by hand
        await S.save_step(LESSON, "practise", S.StepIn(), me, db)
    assert e.value.code == "marked_on_server"


async def test_strict_rule_and_the_quick_check(db):
    uid, me = "d2", auth("d2")
    await solve_all(db, uid, LESSON)
    assert LESSON not in await F.finished_map(db, uid)  # the read, cheat sheet and MCQ are left
    assert await F.sql_missing(db, uid, LESSON) == ["understand", "cheatsheet", "quiz"]
    await S.save_step(LESSON, "understand", S.StepIn(), me, db)
    await S.save_step(LESSON, "cheatsheet", S.StepIn(), me, db)
    wrong = [(a + 1) % 3 for a in S.extras_of(LESSON)["quiz"]]
    await S.save_step(LESSON, "quiz", S.StepIn(answers=wrong), me, db)
    assert LESSON not in await F.finished_map(db, uid)  # the MCQ needs full marks
    await S.save_step(LESSON, "quiz", S.StepIn(answers=S.extras_of(LESSON)["quiz"]), me, db)
    assert LESSON in await F.finished_map(db, uid)
    # the quick check: below the pass mark nothing changes; a pass finishes every chapter 1 lesson
    other, them = "d3", auth("d3")
    key = C.dsa_keys()["quickCheck"]["key"]
    low = [(a + 1) % 2 for a in key]
    r = await D.take_check(D.CheckIn(answers=low), them, db)
    assert r["passed"] is False and r["key"] is None and r["why"] is None  # no answers off a failed first try
    assert not set(C.DSA_CHAPTERS["dsa-ch1"]) & set(await F.finished_map(db, other))
    with pytest.raises(ApiError) as e:
        await D.take_check(D.CheckIn(answers=[0]), them, db)
    assert e.value.code == "bad_answers"
    r = await D.take_check(D.CheckIn(answers=key), them, db)
    assert r["passed"] is True and r["check"]["passed"] is True and r["check"]["tries"] == 2
    done = await F.finished_map(db, other)
    assert set(C.DSA_CHAPTERS["dsa-ch1"]) <= set(done)
    assert not set(C.DSA_CHAPTERS["dsa-ch2"]) & set(done)
    assert await F.sql_missing(db, other, LESSON) == []
    assert r["key"] == key and len(r["why"]) == len(key)  # shown once passed
    assert (await D.my_start(them, db))["check"]["passed"] is True
    # chapter 1 is complete for the exam lock: its lessons, grand assignment and quiz are skipped by the check
    p = await EX.chapter_progress(db, other, "dsa")
    assert p["chapters_done"] == 1 and p["next"]["chapter"] == "dsa-ch2"
    # a later failed try never takes the pass back
    await D.take_check(D.CheckIn(answers=low), them, db)
    assert set(C.DSA_CHAPTERS["dsa-ch1"]) <= set(await F.finished_map(db, other))


async def test_the_exam_lock_asks_every_planned_lesson_and_grand_assignment(db):
    items = dict(EX.chapter_items("dsa"))
    assert len(items) == 20
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert lessons == [x for ids in C.DSA_CHAPTERS.values() for x in ids]  # written or not
    grands = [x["id"] for its in items.values() for x in its if x["kind"] == "grand"]
    assert grands == list(C.DSA_CHAPTERS)
    p = await EX.chapter_progress(db, "d4", "dsa")
    assert p["complete"] is False and p["chapters_total"] == 20 and p["next"]["id"] == "dsa-b1-1"
    # a chapter whose grand assignment is not written yet
    # (once every chapter is written, a chapter that does not exist)
    unwritten = next((ch for ch in C.DSA_CHAPTERS if not D.grand_of(ch)), "dsa-ch21")
    with pytest.raises(ApiError) as e:
        await D.grand_result(unwritten, D.ResultIn(lang="python", passed=True), auth("d4"), db)
    assert e.value.status == 404
    assert not await db[GRAND_ASSIGNMENTS].find_one({"user_id": "d4"})


def test_admin_has_a_video_slot_for_every_dsa_lesson_and_start_here():
    t = V.targets("dsa")
    assert {x for ids in C.DSA_CHAPTERS.values() for x in ids} <= t
    assert {"dsa-start-what", "dsa-start-how"} <= t and "dsa-start-check" not in t
    assert "start-video" in V.targets("sql") and "dsa-b1-1" not in V.targets("sql")
