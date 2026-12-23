"""The Prompt engineering course in course mode on the server, the twin of test_jscourse.py. The keys file is the
frontend's course order and question ids (pecourse_keys.json is up to date); the course has Start here (two videos, no
quick check), chapters 1 to 10 and 39 planned lessons (41 video slots with Start here); there is no quick check, so
nothing is skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all 41.
A prompt question's result is never the browser's: the server scores the prompt again (a prompt with every must-have
passes, a generic one fails, a token count below the least the prompt can be is not taken). Runs on the test MongoDB
with fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import catalog as C
from app.lessons import exams as EX
from app.lessons import finished as F
from app.lessons import pecourse as P
from app.lessons.codecourse import course_module
from app.prompt_challenges import match as X

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [5, 5, 4, 4, 4, 4, 3, 4, 5, 1]  # lessons per chapter, 1 to 10

# a made-up prompt question (no lesson content is needed for the scoring rules)
LESSON = "pe-1-1"
QID = "pe-1-1-q1"
QUESTION = {
    "lesson": LESSON, "kind": "practice", "level": "Easy", "type": "prompt", "refTokens": 30,
    "mustHaves": [
        {"id": "role", "concepts": [["you are", "act as"], ["teacher", "tutor"]]},
        {"id": "task", "concepts": [["explain"]]},
        {"id": "topic", "concepts": [["token", "tokens"]]},
        {"id": "audience", "concepts": [["beginner", "student", "new"]]},
        {"id": "format", "concepts": [["3", "three"], ["bullet", "bullets", "points"]]},
    ],
}  # fmt: skip
GOOD = "You are a friendly teacher. Explain tokens to a beginner student in 3 short bullet points."
GENERIC = "Please help me with this task and do a good job."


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
    real = C.code_keys("pe")
    keys = {**real, "lessons": {**real["lessons"], LESSON: {"practice": [QID], "assignment": None}},
            "questions": {**real["questions"], QID: QUESTION}}  # fmt: skip
    monkeypatch.setattr(P.COURSE_MODE, "keys", lambda: keys)
    monkeypatch.setitem(C.LESSONS, "pe", (*C.LESSONS["pe"], LESSON))


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course pe` after changing the Prompt engineering course
    content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "pecourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("pe"))
    assert "Prompt engineering course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "pecourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["pe"]
    assert list(chapters) == [f"pe-ch{n}" for n in range(1, 11)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["pe"] == 39
    assert C.CODE_START["pe"] == ("pe-start-what", "pe-start-how")
    assert C.chapter_id("pe-1-1") == "pe-ch1" and C.chapter_id("pe-10-1") == "pe-ch10"
    assert [c["lang"] for c in order["chapters"]] == ["prompt"] * 6 + ["python"] + ["prompt"] * 3
    assert course_module("pe") is P and P.RUN_LANGS == ("prompt", "python")
    for lesson, k in C.code_keys("pe")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("p1")
    assert P.COURSE_MODE.quick_check is None and P.skipped_lessons() == ()
    assert await P.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await P.take_check(P.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("pe") == () and "pe" not in F.CHECKS
    p = await EX.chapter_progress(db, "p1", "pe")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "pe-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("pe"))
    assert len(items) == 10
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    lessons = [x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]
    assert len(lessons) == 39


def test_admin_has_41_video_slots():
    t = V.targets("pe")
    assert {x for ids in C.CODE_CHAPTERS["pe"].values() for x in ids} <= t
    assert {"pe-start-what", "pe-start-how"} <= t
    assert len({x for x in t if x.startswith("pe-")}) == 41


def test_the_server_scores_a_prompt_again():
    good = P.prompt_score(QUESTION, GOOD, X.min_tokens(GOOD))
    assert good["met"] == ["role", "task", "topic", "audience", "format"] and good["passed"] is True
    generic = P.prompt_score(QUESTION, GENERIC, 12)
    assert generic["met"] == [] and generic["score"] == 0 and generic["passed"] is False
    # a token count lower than the prompt can be is not taken: the server counts at least min_tokens
    low = P.prompt_score(QUESTION, GOOD * 3, 1)
    assert low["tokens"] == X.min_tokens(GOOD * 3) > 1
    assert low["tokenPoints"] < P.prompt_score(QUESTION, GOOD, 1)["tokenPoints"]


async def test_a_prompt_result_is_marked_on_the_server(db, one_question):
    me = auth("p2")
    # the browser says passed, but the prompt is generic: not solved
    r = await P.result(QID, P.ResultIn(lang="prompt", passed=True, prompt=GENERIC, tokens=12), me, db)
    assert r["solved"] is False and r["score"]["passed"] is False and r["score"]["met"] == []
    # the browser says not passed, but the prompt meets every must-have: solved, and Practise is done
    r = await P.result(QID, P.ResultIn(lang="prompt", passed=False, prompt=GOOD, tokens=20), me, db)
    assert r["solved"] is True and r["first"] is True and r["score"]["score"] >= 90
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    # a too-low token count is not taken
    r = await P.result(QID, P.ResultIn(lang="prompt", passed=True, prompt=GOOD, tokens=1), me, db)
    assert r["score"]["tokens"] == X.min_tokens(GOOD)
    # a prompt question takes a prompt, never a program's result; other languages never run here
    for lang in ("python", "javascript", "java"):
        with pytest.raises(ApiError) as e:
            await P.result(QID, P.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"


async def test_a_python_question_keeps_the_browsers_result(db, monkeypatch, one_question):
    py = {k: v for k, v in QUESTION.items() if k not in ("type", "mustHaves", "refTokens")}
    keys = P.COURSE_MODE.keys()
    monkeypatch.setattr(P.COURSE_MODE, "keys", lambda: {**keys, "questions": {**keys["questions"], QID: py}})
    me = auth("p3")
    with pytest.raises(ApiError):
        await P.result(QID, P.ResultIn(lang="prompt", passed=True, prompt=GOOD), me, db)
    r = await P.result(QID, P.ResultIn(lang="python", passed=True), me, db)
    assert r["solved"] is True and "score" not in r
