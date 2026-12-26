"""The Power BI course in course mode on the server, the twin of test_pmcourse.py. The keys file is the frontend's
course order and question ids (pbcourse_keys.json is up to date); the course has Start here (two videos, no quick
check), chapters 1 to 6 and 18 planned lessons (20 video slots with Start here); there is no quick check, so nothing is
skipped; the exam lock asks every planned lesson and no grand assignment; Admin has a video slot for all 20. Every
question is a DAX measure or a short written design answer, and its result is never the browser's: the server scores
the text again. For every task of every finished lesson: the model answer scores 100, a generic answer and the starter
fail. Runs on the test MongoDB with fake people only."""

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
from app.lessons import pbcourse as P
from app.lessons.codecourse import course_module
from app.prompt_challenges import match as X

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [3, 3, 4, 3, 3, 2]  # lessons per chapter, 1 to 6
GENERIC = "Please help me with this task and do a good job."
LESSON = "pb-3-3"


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _questions() -> list[dict]:
    """Every question of every finished lesson, as the frontend has it (with its reference, starter and refTokens)."""
    out = []
    for f in sorted((CONTENT / "pbcourse" / "lessons").glob("*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        if x.get("finished"):
            out += x["questions"]
    return out


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course pb` after changing the Power BI course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "pbcourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("pb"))
    assert "Power BI course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "pbcourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["pb"]
    assert list(chapters) == [f"pb-ch{n}" for n in range(1, 7)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["pb"] == 18
    assert C.CODE_START["pb"] == ("pb-start-what", "pb-start-install")
    assert C.chapter_id("pb-1-1") == "pb-ch1" and C.chapter_id("pb-6-2") == "pb-ch6"
    assert [c["lang"] for c in order["chapters"]] == ["prompt"] * 6
    assert order["exam"] == {"passPercent": 85, "tries": 3, "waitHours": 24}
    assert course_module("pb") is P and P.RUN_LANGS == ("prompt",)
    # every finished lesson is live, in course order (the sample 3.3 first written; the others as their parts land)
    written = [
        x["id"]
        for c in order["chapters"]
        for x in c["lessons"]
        if (CONTENT / "pbcourse" / "lessons" / f"{x['id']}.json").exists()
    ]
    assert LESSON in written and C.LESSONS["pb"] == tuple(written)
    for lesson, k in C.code_keys("pb")["lessons"].items():
        assert len(k["practice"]) == 10 and k["assignment"] and k["assignment"] not in k["practice"], lesson
        assert all(x.startswith(f"{lesson}-") for x in [*k["practice"], k["assignment"]]), lesson


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("b1")
    assert P.COURSE_MODE.quick_check is None and P.skipped_lessons() == ()
    assert await P.my_start(me, db) == {"check": None, "skips": []}
    with pytest.raises(ApiError) as e:
        await P.take_check(P.CheckIn(answers=[0]), me, db)
    assert e.value.code == "not_found"
    assert F.check_lessons("pb") == () and "pb" not in F.CHECKS
    p = await EX.chapter_progress(db, "b1", "pb")
    assert p["chapters_done"] == 0 and p["next"]["chapter"] == "pb-ch1"


def test_the_exam_lock_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("pb"))
    assert len(items) == 6
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    assert len([x["id"] for its in items.values() for x in its if x["kind"] == "lesson"]) == 18


def test_admin_has_20_video_slots():
    t = V.targets("pb")
    assert {x for ids in C.CODE_CHAPTERS["pb"].values() for x in ids} <= t
    assert {"pb-start-what", "pb-start-install"} <= t
    assert len({x for x in t if x.startswith("pb-")}) == 20


def test_every_task_is_scored_again_on_the_server():
    """The server's keys carry each task's must-haves and refTokens: the model answer scores 100, a generic answer 0,
    the starter fails, the same as the browser (lib/pbcourse/content.test.js)."""
    qs = _questions()
    assert len(qs) == 11 * len(C.LESSONS["pb"])
    for q in qs:
        k = P.question(q["id"])
        assert k["type"] == "prompt" and k["refTokens"] == q["refTokens"], q["id"]
        assert X.min_tokens(q["reference"]) <= q["refTokens"], q["id"]
        model = P.prompt_score(k, q["reference"], q["refTokens"])
        assert model["score"] == 100 and model["passed"] is True, q["id"]
        generic = P.prompt_score(k, GENERIC, 12)
        assert generic["score"] == 0 and generic["passed"] is False, q["id"]
        if q.get("starter"):
            assert P.prompt_score(k, q["starter"], q["refTokens"])["passed"] is False, q["id"]


async def test_an_answer_is_marked_on_the_server(db):
    me = auth("b2")
    q = next(x for x in _questions() if x["id"] == f"{LESSON}-q1")
    # the browser says passed, but the answer is generic: not solved
    r = await P.result(q["id"], P.ResultIn(lang="prompt", passed=True, prompt=GENERIC, tokens=12), me, db)
    assert r["solved"] is False and r["score"]["passed"] is False and r["score"]["met"] == []
    # the wrong city: the browser says passed, the server says no
    wrong = q["reference"].replace('"Hyderabad"', '"Warangal"')
    r = await P.result(q["id"], P.ResultIn(lang="prompt", passed=True, prompt=wrong, tokens=q["refTokens"]), me, db)
    assert r["solved"] is False and "hyderabad" not in r["score"]["met"]
    # the browser says not passed, but the measure meets every must-have: solved
    good = P.ResultIn(lang="prompt", passed=False, prompt=q["reference"], tokens=q["refTokens"])
    r = await P.result(q["id"], good, me, db)
    assert r["solved"] is True and r["first"] is True and r["score"]["score"] == 100
    # a too-low token count is not taken
    r = await P.result(q["id"], P.ResultIn(lang="prompt", passed=True, prompt=q["reference"], tokens=1), me, db)
    assert r["score"]["tokens"] == X.min_tokens(q["reference"])
    for lang in ("python", "javascript", "dax"):
        with pytest.raises(ApiError) as e:
            await P.result(q["id"], P.ResultIn(lang=lang, passed=True), me, db)
        assert e.value.code == "runs_later"


def test_no_grand_assignments_and_the_course_everywhere():
    assert all(f"pb-ch{n}" in EX.NO_GRAND for n in range(1, 7))
    assert P.COURSE_MODE.me.prefix == "/api/me/pbcourse"
    assert V.START["pb"] == ("pb-start-what", "pb-start-install")
