"""The Machine learning course in course mode on the server, the twin of test_stcourse.py. The keys file is the
frontend's course order and question ids (mlcourse_keys.json is up to date); the course has Start here (four videos,
0.1 to 0.4, no quick check), chapters 1 to 20 and 92 planned lessons (96 video slots with Start here); there is no
quick check, so nothing is skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video
slot for all 96. Every question is a Python program (numpy, pandas, scikit-learn) run in the browser, so its result is
the browser's, and only Python is taken. Runs on the test MongoDB with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import exam_rules as X
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons import mlcourse as G
from app.lessons.codecourse import course_module

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [7, 7, 7, 4, 5, 5, 4, 4, 5, 7, 5, 4, 5, 4, 2, 4, 2, 3, 3, 5]  # lessons per chapter, 1 to 20
START = ("ml-start-what", "ml-start-learns", "ml-start-india", "ml-start-tools")

# a made-up Python question (no lesson content is needed for the rules)
LESSON = "ml-1-1"
QID = "ml-1-1-q1"
QUESTION = {"lesson": LESSON, "kind": "practice", "level": "Easy"}


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def one_question(monkeypatch):
    """The course with QUESTION in LESSON, live (the keys and the catalog, for this test only)."""
    real = C.code_keys("ml")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(G.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "ml", (*C.LESSONS["ml"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course ml` after changing the Machine learning course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "mlcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("ml"))
    assert "Machine learning course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "mlcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["ml"]
    assert list(chapters) == [f"ml-ch{n}" for n in range(1, 21)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["ml"] == 92
    assert C.CODE_START["ml"] == START
    assert C.chapter_id("ml-3-3") == "ml-ch3" and C.chapter_id("ml-20-5") == "ml-ch20"
    assert C.code_keys("ml")["titles"]["ml-ch3"] == "Linear regression"
    assert [c["lang"] for c in order["chapters"]] == ["python"] * 20
    assert course_module("ml") is G and G.RUN_LANGS == ("python",)
    # every planned lesson is live (3.3 was the sample) and every chapter has its quiz
    assert C.LESSONS["ml"] == tuple(f"ml-{c}-{k}" for c, n in enumerate(SIZES, start=1) for k in range(1, n + 1))
    assert len(C.LESSONS["ml"]) == C.PLANNED["ml"] == 92
    assert C.QUIZZES["ml"] == {f"ml-ch{n}": f"ml-q{n}" for n in range(1, 21)}
    for lesson, k in C.code_keys("ml")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson
    assert set(C.code_keys("ml")["lessons"]) == set(C.LESSONS["ml"])
    for lesson in C.LESSONS["ml"]:
        levels = [C.code_keys("ml")["questions"][f"{lesson}-q{n}"]["level"] for n in range(1, 12)]
        assert levels[:10] == ["Easy"] * 4 + ["Medium"] * 4 + ["Hard"] * 2 and levels[10] in ("Medium", "Hard"), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("m1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await G.take_check(G.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("ml") == () and "ml" not in F.CHECKS
    p = await EX.chapter_progress(db, "m1", "ml")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "ml-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("ml"))
    assert len(items) == 20
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 92
    assert all(f"ml-ch{n}" in EX.NO_GRAND for n in range(1, 21))


def test_the_course_exam_covers_every_chapter_and_keeps_its_answers_on_the_server():
    """content/courses/ml/exam.json, copied to course_tests.json: 60 questions, 3 per chapter, 30 a try (6 from each
    block of four chapters) in 75 minutes; 85 percent, 3 tries 24 hours apart (the rules every course exam keeps)."""
    assert "ml" in EX.exam_courses()
    b = EX.bank("ml")
    assert b["title"] == "Machine learning, step by step"
    qs = b["questions"]
    assert len(qs) == 60 and all(q["type"] == "mcq" for q in qs)
    per = {f"ml-ch{n}": [q["id"] for q in qs if q["chapter"] == f"ml-ch{n}"] for n in range(1, 21)}
    assert all(ids == [f"{ch}-m{k}" for k in (1, 2, 3)] for ch, ids in per.items())
    s = b["settings"]
    assert (s["count"], s["minutes"]) == (30, 75) and X.MIN_MINUTES <= s["minutes"] <= X.MAX_MINUTES
    assert [r["chapters"] for r in s["mix"]] == [[f"ml-ch{n}" for n in range(k, k + 4)] for k in (1, 5, 9, 13, 17)]
    assert [(r["mcq"], r["practical"]) for r in s["mix"]] == [(6, 0)] * 5
    paper = X.pick_paper(b, "seed-1")
    assert len(paper) == len(set(paper)) == 30
    assert all(sum(p.startswith(f"ml-ch{n}-") for n in range(k, k + 4) for p in paper) == 6 for k in (1, 5, 9, 13, 17))
    by_id = {q["id"]: q for q in qs}
    assert all("answer" not in X.question_view(by_id[i]) for i in paper)
    assert (X.PASS_MARK, X.TRIES, X.WAIT.total_seconds()) == (85, 3, 24 * 3600)
    assert X.passes(26, 30) and not X.passes(25, 30)  # 86.7 passes, 83.3 fails


def test_admin_has_96_video_slots():
    t = V.targets("ml")
    assert {x for ids in C.CODE_CHAPTERS["ml"].values() for x in ids} <= t
    assert set(START) <= t and V.START["ml"] == START
    assert len({x for x in t if x.startswith("ml-")}) == 96


async def test_a_python_result_is_the_browsers_and_only_python_runs(db, one_question):
    me = auth("m2")
    r = await G.result(QID, G.ResultIn(lang="python", passed=False), me, db)
    assert r["solved"] is False and r["first"] is False
    r = await G.result(QID, G.ResultIn(lang="python", passed=True), me, db)
    assert r["solved"] is True and r["first"] is True
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    for lang in ("prompt", "javascript", "java"):
        with pytest.raises(ApiError) as e:
            await G.result(QID, G.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"


def test_the_course_everywhere():
    assert G.COURSE_MODE.me.prefix == "/api/me/mlcourse"
    from app.college.course_assign_rules import COURSE_NAMES
    from app.social.rules import COURSE_TITLES

    assert COURSE_NAMES["ml"] == "Machine learning" and COURSE_TITLES["ml"] == "Machine learning, step by step"
