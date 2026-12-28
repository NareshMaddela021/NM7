"""The Excel course in course mode on the server (PR EXCEL-L), the twin of test_stcourse.py, and the proof that moving
the course keeps every existing learner's progress. The keys file is the frontend's course order and question ids
(excelcourse_keys.json is up to date); the course has Start here (two videos, no quick check), chapters 1 to 18 and 71
planned lessons (73 video slots with Start here); the exam lock asks every planned lesson and no grand assignment. The
browser judges a formula on nm7's own sheet, so its result is taken, and only lang "excel" is accepted.

Progress kept (nothing is renamed or migrated): course id "excel" and the 49 old lesson ids (excel-1-1 to excel-11-4)
stay live; a lesson finished before (its lesson_progress record) stays finished and its 5 points are never given again,
also lesson 6.4, which now has more steps; its saved steps are shown as they were (not STRICT); old Practise tasks
solved in excel_tasks still count; chapter quizzes excel-q1 to excel-q11 passed before still count for the chapters and
the certificate, which is still the 49 lessons and 11 quizzes. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import COURSE_QUIZZES, EXCEL_TASKS, LESSON_PROGRESS, LESSON_STEPS, POINTS_LEDGER, SETTINGS
from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import exams as EX
from app.lessons import excelcourse as X
from app.lessons import finished as F
from app.lessons import router as L
from app.lessons import steps as S
from app.lessons.codecourse import course_module
from tests.points_fakedb import FakeDB

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [5, 5, 6, 4, 3, 5, 4, 4, 5, 4, 4, 3, 3, 4, 4, 3, 3, 2]  # lessons per chapter, 1 to 18
LESSON = "excel-6-4"
OLD_49 = tuple(f"excel-{c}-{n}" for c, k in enumerate(SIZES[:11], 1) for n in range(1, k + 1))
AT = datetime(2026, 11, 2, 6, 0, tzinfo=UTC)


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def right_answers(quiz: str) -> list[int]:
    return [q["answer"] for q in C.quiz_key(quiz)]


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course excel` after changing the Excel course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "excelcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("excel"))
    assert "Excel course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "excelcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["excel"]
    assert list(chapters) == [f"excel-ch{n}" for n in range(1, 19)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["excel"] == 71
    assert C.CODE_START["excel"] == ("excel-start-why", "excel-start-screen")
    assert C.chapter_id("excel-6-4") == "excel-ch6" and C.chapter_id("excel-18-2") == "excel-ch18"
    assert [c["lang"] for c in order["chapters"]] == ["excel"] * 18
    assert order["exam"] == {"passPercent": 85, "tries": 3, "waitHours": 24}
    assert course_module("excel") is X and X.RUN_LANGS == ("excel",)
    k = C.code_keys("excel")["lessons"]
    assert {LESSON, "excel-13-1", "excel-14-1"} <= set(k)  # the sample and the two templates (more as they are written)
    for lesson in k:
        assert len(k[lesson]["practice"]) == 10 and k[lesson]["assignment"] == f"{lesson}-q11"


def test_the_49_old_lessons_keep_their_ids_quizzes_and_practice_tasks():
    assert C.LESSONS["excel"][:49] == OLD_49  # every old lesson is still live, in course order
    new = C.LESSONS["excel"][49:]  # then new ones (chapters 12 to 18), once written
    assert all(int(C.chapter_id(x).removeprefix("excel-ch")) >= 12 for x in new)
    assert {"excel-13-1", "excel-14-1"} <= set(C.LESSONS["excel"])
    assert C.CERT_LESSONS["excel"] == OLD_49
    # chapters 1 to 11 keep their quizzes; chapters 12 to 18 have their own now
    assert C.QUIZZES["excel"] == {f"excel-ch{n}": f"excel-q{n}" for n in range(1, 19)}
    assert C.CERT_QUIZZES["excel"] == {f"excel-ch{n}": f"excel-q{n}" for n in range(1, 12)}
    assert all(C.course_of(x) == "excel" for x in OLD_49)
    assert all(len(C.PRACTICE[x]) == 3 for x in OLD_49)  # the old Practise tasks are still the lessons'
    assert C.PRACTICE[LESSON] == ("excel-m19", "excel-m20", "excel-m21")
    assert all(x in V.targets("excel") for x in OLD_49)  # their uploaded videos stay with them


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("x1")
    assert X.COURSE_MODE.quick_check is None and X.skipped_lessons() == ()
    assert await X.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await X.take_check(X.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("excel") == () and "excel" not in F.CHECKS
    assert not F.strict("excel")  # finished lessons are their lesson_progress records, as before


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("excel"))
    assert len(items) == 18
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    assert len([x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]) == 71
    quizzes = [x["id"] for its in items.values() for x in its if x["kind"] == "quiz"]
    assert quizzes == [f"excel-q{n}" for n in range(1, 19)]
    assert all(f"excel-ch{n}" in EX.NO_GRAND for n in range(1, 19))


def test_admin_has_73_video_slots():
    t = V.targets("excel")
    assert {x for ids in C.CODE_CHAPTERS["excel"].values() for x in ids} <= t
    assert {"excel-start-why", "excel-start-screen"} <= t
    assert len({x for x in t if x.startswith("excel-")}) == 73
    assert V.START["excel"] == ("excel-start-why", "excel-start-screen")


async def test_a_result_is_the_browsers_and_only_excel_is_accepted(db):
    me = auth("x2")
    q = f"{LESSON}-q1"
    r = await X.result(q, X.ResultIn(lang="excel", passed=False), me, db)
    assert r["solved"] is False
    r = await X.result(q, X.ResultIn(lang="excel", passed=True), me, db)
    assert r["solved"] is True and r["first"] is True
    for lang in ("python", "sql", "prompt"):
        with pytest.raises(ApiError) as e:
            await X.result(q, X.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"
    with pytest.raises(ApiError):  # an old lesson has no course questions yet
        await X.my_lesson("excel-6-3", me, db)
    assert X.COURSE_MODE.me.prefix == "/api/me/excelcourse"


async def test_practise_of_the_sample_lesson_is_its_course_tasks_or_the_old_tasks(db):
    """6.4's Practise step is recorded by its 10 course tasks (not a POST), and router.solved_practice (the lesson done
    check) counts those or, as before, an old Practise task solved in excel_tasks."""
    me = auth("x3")
    with pytest.raises(ApiError) as e:
        await S.save_step(LESSON, "practise", S.StepIn(), me, db)
    assert e.value.code == "marked_on_server"
    assert await L.solved_practice(db, "x3", LESSON) is False
    k = X.lesson_keys(LESSON)
    for qid in k["practice"]:
        await X.result(qid, X.ResultIn(lang="excel", passed=True), me, db)
    doc = await db[LESSON_STEPS].find_one({"_id": f"x3:{LESSON}"})
    assert "practise" in doc["steps"] and "assignment" not in doc["steps"]
    assert await L.solved_practice(db, "x3", LESSON) is True
    await X.result(k["assignment"], X.ResultIn(lang="excel", passed=True), me, db)
    assert "assignment" in (await db[LESSON_STEPS].find_one({"_id": f"x3:{LESSON}"}))["steps"]
    # an old learner: one old task of 6.4 solved before counts as it always did
    await db[EXCEL_TASKS].insert_one({"_id": "x4:excel-m20", "user_id": "x4", "task": "excel-m20", "solved": True})
    assert await L.solved_practice(db, "x4", LESSON) is True
    # an old lesson: its Practise step is still the old rule (one of its 3 tasks solved)
    assert await L.solved_practice(db, "x4", "excel-6-3") is False
    await db[EXCEL_TASKS].insert_one({"_id": "x4:excel-m16", "user_id": "x4", "task": "excel-m16", "solved": True})
    assert C.PRACTICE["excel-6-3"][0] == "excel-m16"
    assert await L.solved_practice(db, "x4", "excel-6-3") is True
    r = await S.save_step("excel-6-3", "practise", S.StepIn(), auth("x4"), db)
    assert "practise" in r["steps"]


async def test_a_lesson_finished_before_stays_finished_and_its_steps_stay():
    """A learner who finished 6.4 (and 1.1) on the old lesson page: lesson_progress stays, the lessons count as done in
    every place (GET /api/me/lessons, the finished map the exam lock and colleges read), POST /done gives 0 points again
    even though 6.4 now has a cheat sheet, quiz and assignment, and the saved steps are shown as they were."""
    db = FakeDB()
    uid, me = "x5", auth("x5")
    for lesson in ("excel-1-1", LESSON):
        await db[LESSON_PROGRESS].insert_one({"_id": f"{uid}:{lesson}", "user_id": uid, "course": "excel",
                                              "lesson": lesson, "done_at": AT, "tries": 0})  # fmt: skip
        await db[POINTS_LEDGER].insert_one({"_id": f"{uid}:lesson:{lesson}", "user_id": uid, "points": 5})
    await db[LESSON_STEPS].insert_one({"_id": f"{uid}:{LESSON}", "user_id": uid, "course": "excel", "lesson": LESSON,
                                       "steps": {"understand": AT, "practise": AT}})  # fmt: skip
    mine = await L.mine(me, db)
    assert {"excel-1-1", LESSON} <= set(mine["done"])
    assert mine["courses"]["excel"]["done"] == 2 and mine["courses"]["excel"]["total"] == 71
    assert mine["steps"][LESSON] == ["understand", "practise"]  # not STRICT: what was saved is shown
    assert set(await F.finished_map(db, uid)) == {"excel-1-1", LESSON}
    assert set(S.applicable(LESSON)) >= {"intro", "cheatsheet", "quiz", "assignment"}  # 6.4 has more steps now
    r = await L.finish(LESSON, L.DoneIn(), me, db)
    assert r["first"] is False and r["points"] == 0  # still finished, paid once
    assert len([k for k in db[POINTS_LEDGER].docs if k.endswith(f":lesson:{LESSON}")]) == 1


async def test_a_new_learner_finishes_6_4_only_with_its_new_steps():
    db = FakeDB()
    uid, me = "x6", auth("x6")
    await db[EXCEL_TASKS].insert_one({"_id": f"{uid}:excel-m19", "user_id": uid, "task": "excel-m19", "solved": True})
    with pytest.raises(ApiError) as e:
        await L.finish(LESSON, L.DoneIn(), me, db)
    assert e.value.code == "steps_first"
    assert set(e.value.extra["missing"]) >= {"cheatsheet", "quiz", "assignment"}


async def test_old_quiz_passes_and_the_certificate_still_count():
    """Chapter quizzes passed before (excel-q1 to excel-q11 in course_quizzes) still count: GET /api/me/lessons
    shows them passed, and a learner with all 49 old lessons and 11 quizzes keeps the certificate though the course now
    plans 71 lessons (the 22 new ones are not asked of it). The course now has an exam: a certificate earned this way
    before the exam went live stays valid (exams.merge_certificate), so the exam goes live a day after AT here."""
    db = FakeDB()
    uid, me = "x7", auth("x7")
    await db[SETTINGS].insert_one({"_id": "course_exam_live_at.excel", "at": AT + timedelta(days=1)})
    for lesson in OLD_49:
        await db[LESSON_PROGRESS].insert_one({"_id": f"{uid}:{lesson}", "user_id": uid, "course": "excel",
                                              "lesson": lesson, "done_at": AT, "tries": 0})  # fmt: skip
    for n in range(1, 12):
        quiz = f"excel-q{n}"
        await db[COURSE_QUIZZES].insert_one({"_id": f"{uid}:{quiz}", "user_id": uid, "course": "excel", "quiz": quiz,
                                             "passed": True, "passed_at": AT, "best": 5, "tries": 1})  # fmt: skip
    mine = await L.mine(me, db)
    assert all(mine["quizzes"][f"excel-q{n}"]["passed"] for n in range(1, 12))
    cert = mine["certificates"]["excel"]
    assert cert["earned"] is True and cert["lessons"] == 49 and cert["quizzes"] == 11
    assert await L.finished(db, uid, "excel") is True
    # one old lesson missing: no certificate (the rule is unchanged)
    del db[LESSON_PROGRESS].docs[f"{uid}:excel-11-4"]
    assert (await L.mine(me, db))["certificates"]["excel"]["earned"] is False


def test_old_addresses_still_open_the_same_lesson():
    """/me/courses/excel/<old id> opens the lesson in course mode: every old id is in the course order, with its
    chapter, and nothing redirects it."""
    order = json.loads((CONTENT / "excelcourse" / "order.json").read_text(encoding="utf-8"))
    ids = {lesson["id"] for c in order["chapters"] for lesson in c["lessons"]}
    assert set(OLD_49) <= ids and not order.get("redirects")


async def test_choice_and_order_tasks_are_marked_on_the_server(db):
    """13.1's tasks are not formulas: a choice task (pick one option) and an order task (put the steps in order). The
    browser's `passed` is never trusted for them; the server marks the answer it is sent from excelcourse_keys.json.
    A formula task is still the browser's result."""
    me = auth("x8")
    keys = X.keys()["questions"]
    choice = next(q for q, k in keys.items() if k["lesson"] == "excel-13-1" and k.get("type") == "choice")
    order = next(q for q, k in keys.items() if k["lesson"] == "excel-13-1" and k.get("type") == "order")
    right = str(keys[choice]["answer"])
    wrong = str((keys[choice]["answer"] + 1) % keys[choice]["options"])
    r = await X.result(choice, X.ResultIn(lang="excel", passed=True, answer=wrong), me, db)
    assert r["solved"] is False  # the browser said passed, the answer is wrong
    r = await X.result(choice, X.ResultIn(lang="excel", passed=False, answer=right), me, db)
    assert r["solved"] is True
    n = keys[order]["steps"]
    mixed = ",".join(str(x) for x in [1, 0, *range(2, n)])
    assert (await X.result(order, X.ResultIn(lang="excel", passed=True, answer=mixed), me, db))["solved"] is False
    ok = ",".join(str(x) for x in range(n))
    assert (await X.result(order, X.ResultIn(lang="excel", passed=False, answer=ok), me, db))["solved"] is True
    with pytest.raises(ApiError) as e:
        await X.result(order, X.ResultIn(lang="excel", passed=True), me, db)
    assert e.value.code == "no_answer"
    assert X.right_order({"steps": 3}, "0,1,2")
    assert not X.right_order({"steps": 3}, "0,1") and not X.right_order({"steps": 3}, "a")
    # a formula task of the template 14.1 is still the browser's
    assert (await X.result("excel-14-1-q1", X.ResultIn(lang="excel", passed=True), me, db))["solved"] is True


async def test_the_13_1_practise_step_needs_all_ten_marked_right(db):
    me = auth("x9")
    k = X.lesson_keys("excel-13-1")
    keys = X.keys()["questions"]

    def answer(q: str) -> str:
        return str(keys[q]["answer"]) if keys[q]["type"] == "choice" else ",".join(map(str, range(keys[q]["steps"])))

    for q in k["practice"]:
        await X.result(q, X.ResultIn(lang="excel", passed=True, answer=answer(q)), me, db)
    assert await X.practice_done(db, "x9", "excel-13-1") is True
    assert await L.solved_practice(db, "x9", "excel-13-1") is True
