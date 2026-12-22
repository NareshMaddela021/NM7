"""PLAN PY: the Python course in course mode on the server. The keys file is the frontend's course order and problem
ids (pycourse_keys.json is up to date); the course has Start here, chapters 0 to 14 and 76 planned lessons (78 video
slots with Start here); a problem is passed only in Python and completes Coding practice and the Assignment;
Chapter 0 lessons have exercises and no assignment; the strict rule finishes a lesson only with every part done; a
passed quick check finishes Chapter 0; the exam lock asks every planned lesson and every grand assignment except
Chapter 0's; Admin has a video slot for all 78. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import LESSON_STEPS
from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons import pycourse as P
from app.lessons import steps as S

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
LESSON = "py-1-1"  # 1.1 What a program is
CH0 = "py-0-4"  # 0.4 Steps for everything: picture exercises, no assignment


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course py` after changing the Python course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "pycourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("py"))


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "pycourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["py"]
    assert list(chapters) == [f"py-ch{n}" for n in range(15)] == [c["id"] for c in order["chapters"]]
    assert C.PLANNED["py"] == 76
    assert C.CODE_START["py"] == ("py-start-what", "py-start-how", "py-start-check")
    assert C.chapter_id("py-0-3") == "py-ch0" and C.chapter_id("py-14-6") == "py-ch14"
    practice = [f"{LESSON}-q{n}" for n in range(1, 11)]
    assert P.lesson_keys(LESSON) == {"practice": practice, "assignment": f"{LESSON}-q11"}
    assert P.lesson_keys(CH0) == {"practice": [f"{CH0}-q{n}" for n in range(1, 7)], "assignment": None}
    assert len(P.lesson_keys("py-0-7")["practice"]) == 10


def test_lesson_parts():
    assert S.applicable(LESSON) == ["intro", "understand", "cheatsheet", "quiz", "practise", "assignment"]
    assert S.applicable(CH0) == ["intro", "understand", "cheatsheet", "quiz", "practise"]  # no assignment in Chapter 0


async def solve_all(db, uid: str, lesson: str) -> dict:
    k = P.lesson_keys(lesson)
    r = {}
    for qid in [*k["practice"], *([k["assignment"]] if k["assignment"] else [])]:
        r = await P.result(qid, P.ResultIn(lang="python", passed=True, passed_tests=1, total_tests=1), auth(uid), db)
    return r


async def test_a_problem_passes_only_in_python_and_completes_the_parts(db):
    uid, me = "p1", auth("p1")
    q1 = f"{LESSON}-q1"
    for lang in ("javascript", "java", "cpp"):
        with pytest.raises(ApiError) as e:
            await P.result(q1, P.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"
    r = await P.result(q1, P.ResultIn(lang="python", passed=True, passed_tests=1, total_tests=1), me, db)
    assert r["solved"] is True and r["first"] is True
    r = await solve_all(db, uid, LESSON)
    assert r["progress"]["practiceDone"] is True and r["progress"]["assignmentDone"] is True
    r = await solve_all(db, uid, CH0)
    assert r["progress"]["practiceDone"] is True
    doc = await db[LESSON_STEPS].find_one({"_id": f"{uid}:{CH0}"})
    assert "practise" in doc["steps"] and "assignment" not in doc["steps"]


async def test_strict_rule_and_the_quick_check_skips_chapter_0(db):
    uid, me = "p2", auth("p2")
    await solve_all(db, uid, CH0)
    assert CH0 not in await F.finished_map(db, uid)
    await S.save_step(CH0, "understand", S.StepIn(), me, db)
    await S.save_step(CH0, "cheatsheet", S.StepIn(), me, db)
    await S.save_step(CH0, "quiz", S.StepIn(answers=S.extras_of(CH0)["quiz"]), me, db)
    assert CH0 in await F.finished_map(db, uid)
    other, them = "p3", auth("p3")
    key = C.code_keys("py")["quickCheck"]["key"]
    r = await P.take_check(P.CheckIn(answers=[(a + 1) % 2 for a in key]), them, db)
    assert r["passed"] is False
    r = await P.take_check(P.CheckIn(answers=key), them, db)
    assert r["passed"] is True
    done = set(await F.finished_map(db, other))
    assert set(C.CODE_CHAPTERS["py"]["py-ch0"]) <= done
    assert not set(C.CODE_CHAPTERS["py"]["py-ch1"]) & done
    p = await EX.chapter_progress(db, other, "py")
    assert p["chapters_done"] == 1 and p["next"]["chapter"] == "py-ch1"


def test_the_exam_lock_asks_every_lesson_and_a_grand_assignment_except_chapter_0():
    items = dict(EX.chapter_items("py"))
    assert len(items) == 15
    grands = [x["id"] for its in items.values() for x in its if x["kind"] == "grand"]
    assert grands == [f"py-ch{n}" for n in range(1, 15)]
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 76


def test_admin_has_78_video_slots():
    t = V.targets("py")
    assert {x for ids in C.CODE_CHAPTERS["py"].values() for x in ids} <= t
    assert {"py-start-what", "py-start-how"} <= t and "py-start-check" not in t
    assert len({x for x in t if x.startswith("py-")}) == 78
