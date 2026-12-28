"""The Aptitude course in course mode on the server (PR APT-L): Aptitude, visually moved into the long-format course of
120 lessons in 22 chapters, with the sample lesson 3.2 Quadratic equations, bank style.

  - the keys file is the frontend's course order and questions (aptitudecourse_keys.json is up to date); 22 chapters,
    120 planned lessons, 120 video slots on Admin, no quick check, no grand assignments, the exam asks every lesson;
  - every practice question is marked again on the server from the answer sent (an option or a number), never from the
    browser's `passed`, and every stored answer is solved again here in Python (exact fractions);
  - a chapter quiz of 15 questions (aptitude-q<20 + chapter>) takes 15 answers and passes at 12; the old 5-question
    quizzes still take 5 and pass at 4;
  - existing learners keep everything: a lesson finished before stays finished (and its old URL is still its id), an old
    quiz pass stays counted (the old quizzes are still marked), an old lesson's Practise is still its Placement aptitude
    answers, and the certificate keeps its first rule (the 46 lessons and the 11 old quizzes) for anyone who met it
    before the course exam went live;
  - every chapter ends with its 15-question quiz (aptitude-q21 to aptitude-q42) and the course has its exam bank (60
    questions, papers of 40): every key and every exam answer is worked out again here from its solve spec.
Runs on the test MongoDB (or a fake one) with fake people only."""

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from math import isqrt
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import APTITUDE_ANSWERS, COURSE_QUIZZES, LESSON_PROGRESS, LESSON_STEPS, SETTINGS
from app.core.errors import ApiError
from app.courses import videos as V
from app.lessons import aptitudecourse as G
from app.lessons import catalog as C
from app.lessons import exam_rules as ER
from app.lessons import exams as EX
from app.lessons import router as L
from app.lessons import steps as S
from app.lessons.codecourse import course_module
from tests import apt_solve as AS
from tests.points_fakedb import FakeDB

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
SIZES = [8, 7, 4, 4, 6, 7, 4, 6, 4, 5, 5, 3, 2, 8, 2, 6, 7, 2, 7, 7, 14, 2]  # lessons per chapter, 1 to 22
SAMPLE = "aptitude-n3-2"
AT = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)
RELATIONS = ["x > y", "x < y", "x ≥ y", "x ≤ y", "x = y or the relation cannot be established"]


def auth(uid: str) -> SimpleNamespace:
    return SimpleNamespace(user=SimpleNamespace(id=uid))


def _keys_script():
    spec = importlib.util.spec_from_file_location("dsacourse_keys", ROOT / "backend" / "scripts" / "dsacourse_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def course_file(lesson: str) -> dict:
    return json.loads((CONTENT / "aptitudecourse" / "lessons" / f"{lesson}.json").read_text(encoding="utf-8"))


# ---------- the shell ----------


def test_the_keys_file_is_up_to_date():
    """Run `uv run python scripts/dsacourse_keys.py --course aptitude` after changing the Aptitude course content."""
    mod = _keys_script()
    have = (ROOT / "backend" / "app" / "lessons" / "aptitudecourse_keys.json").read_text(encoding="utf-8")
    assert have == mod.text(mod.Paths("aptitude"))
    assert "Aptitude course mode" in json.loads(have)["_note"]
    assert json.loads(have)["quickCheck"] is None


def test_the_catalog_follows_the_course_order():
    order = json.loads((CONTENT / "aptitudecourse" / "order.json").read_text(encoding="utf-8"))
    chapters = C.CODE_CHAPTERS["aptitude"]
    assert list(chapters) == [f"aptitude-ch{n}" for n in range(1, 23)] == [c["id"] for c in order["chapters"]]
    assert [len(ids) for ids in chapters.values()] == SIZES
    assert C.PLANNED["aptitude"] == 120 and order["startHere"] == []
    # a lesson's chapter is its place in the new order, never the digits of its id
    assert C.chapter_id("aptitude-0-1") == "aptitude-ch1" and C.chapter_id("aptitude-3-2") == "aptitude-ch6"
    assert C.chapter_id("aptitude-8-5") == "aptitude-ch16" and C.chapter_id(SAMPLE) == "aptitude-ch3"
    assert C.code_keys("aptitude")["titles"]["aptitude-ch3"] == "Algebra"
    assert course_module("aptitude") is G and G.RUN_LANGS == ("aptitude",)
    assert [c["lang"] for c in order["chapters"]] == ["aptitude"] * 22
    # live: the 46 first lessons and every long-format lesson whose course file is finished (the sample 3.2, the
    # part 2 templates 1.6, 19.2 and 21.2, and the lessons the later parts add)
    written = {
        f.stem
        for f in (CONTENT / "aptitudecourse" / "lessons").glob("*.json")
        if json.loads(f.read_text(encoding="utf-8")).get("finished")
    }
    assert {SAMPLE, "aptitude-n1-6", "aptitude-n19-2", "aptitude-n21-2"} <= written
    assert set(C.LESSONS["aptitude"]) == {*C.CERT_LESSONS["aptitude"], *written}
    k = C.code_keys("aptitude")["lessons"][SAMPLE]
    assert len(k["practice"]) == 10 and k["assignment"] == f"{SAMPLE}-q11"
    assert order["exam"] == {"passPercent": ER.PASS_MARK, "tries": ER.TRIES, "waitHours": 24}
    assert (ER.PASS_MARK, ER.TRIES, ER.WAIT.total_seconds()) == (85, 3, 24 * 3600)


async def test_no_quick_check_and_nothing_skipped(db):
    me = auth("apt1")
    assert G.COURSE_MODE.quick_check is None and G.skipped_lessons() == ()
    assert await G.my_start(me, db) == {"check": None, "skips": []}
    p = await EX.chapter_progress(db, "apt1", "aptitude")
    assert p["chapters_done"] == 0 and p["chapters_total"] == 22 and p["next"]["chapter"] == "aptitude-ch1"


def test_the_exam_asks_every_lesson_and_no_grand_assignment():
    items = dict(EX.chapter_items("aptitude"))
    assert len(items) == 22
    assert [x for its in items.values() for x in its if x["kind"] == "grand"] == []
    assert len([x for its in items.values() for x in its if x["kind"] == "lesson"]) == 120
    quizzes = {ch: x["id"] for ch, its in items.items() for x in its if x["kind"] == "quiz"}
    # every chapter ends with its 15-question quiz (aptitude-q<20 + chapter>); the old 5-question ones complete nothing
    assert quizzes == C.QUIZZES["aptitude"] == {f"aptitude-ch{n}": f"aptitude-q{20 + n}" for n in range(1, 23)}
    assert all(C.quiz_size(q) == (15, 12) and len(C.quiz_key(q)) == 15 for q in quizzes.values())


def test_admin_has_120_video_slots():
    t = V.targets("aptitude")
    assert len(t) == 120 and t == {x for ids in C.CODE_CHAPTERS["aptitude"].values() for x in ids}
    names = (CONTENT / "aptitudecourse" / "videos.txt").read_text(encoding="utf-8").splitlines()
    order = json.loads((CONTENT / "aptitudecourse" / "order.json").read_text(encoding="utf-8"))
    lessons = [x for c in order["chapters"] for x in c["lessons"]]
    assert [x["id"] for x in lessons] == [x for ids in C.CODE_CHAPTERS["aptitude"].values() for x in ids]
    assert names == [f"{x['display']} {x['title']}" for x in lessons]


# ---------- marking ----------


async def test_an_answer_is_marked_on_the_server_never_from_passed(db):
    me = auth("apt2")
    q = C.code_keys("aptitude")["questions"]
    first = f"{SAMPLE}-q1"
    right = str(q[first]["answer"])
    wrong = str((q[first]["answer"] + 1) % 5)
    r = await G.result(first, G.ResultIn(lang="aptitude", passed=True, answer=wrong), me, db)
    assert r["solved"] is False  # the browser's passed is not trusted
    r = await G.result(first, G.ResultIn(lang="aptitude", passed=False, answer=right), me, db)
    assert r["solved"] is True and r["first"] is True
    number = f"{SAMPLE}-q4"
    assert q[number]["type"] == "number"
    r = await G.result(number, G.ResultIn(lang="aptitude", passed=True, answer="12"), me, db)
    assert r["solved"] is False
    r = await G.result(number, G.ResultIn(lang="aptitude", passed=False, answer=f" {q[number]['answer']} "), me, db)
    assert r["solved"] is True
    with pytest.raises(ApiError) as e:
        await G.result(first, G.ResultIn(lang="python", passed=True, answer=right), me, db)
    assert e.value.code == "runs_later"
    with pytest.raises(ApiError) as e:
        await G.result(first, G.ResultIn(lang="aptitude", passed=True), me, db)
    assert e.value.code == "no_answer"


async def test_practise_and_assignment_complete_once_all_are_right(db):
    me = auth("apt3")
    keys = C.code_keys("aptitude")
    k = keys["lessons"][SAMPLE]
    for qid in k["practice"][:-1]:
        r = await G.result(
            qid, G.ResultIn(lang="aptitude", passed=False, answer=str(keys["questions"][qid]["answer"])), me, db
        )
    assert r["progress"]["practiceDone"] is False
    last = k["practice"][-1]
    r = await G.result(
        last, G.ResultIn(lang="aptitude", passed=False, answer=str(keys["questions"][last]["answer"])), me, db
    )
    assert r["progress"]["practiceDone"] is True and "practise" in r["progress"]["steps"]
    asg = k["assignment"]
    r = await G.result(
        asg, G.ResultIn(lang="aptitude", passed=False, answer=str(keys["questions"][asg]["answer"])), me, db
    )
    assert "assignment" in r["progress"]["steps"]
    # the browser cannot record a long-format lesson's Practise itself
    with pytest.raises(ApiError) as e:
        await S.save_step(SAMPLE, "practise", S.StepIn(), auth("apt3b"), db)
    assert e.value.code == "marked_on_server"


def test_read_number_and_right_answer():
    assert G.read_number("7/2") == Fraction(7, 2) and G.read_number(" -4 ") == -4 and G.read_number("1,200") == 1200
    assert G.read_number("ten") is None and G.read_number("1/0") is None and G.read_number("") is None
    assert G.right_answer({"type": "number", "answer": 3.5, "tolerance": 0}, "7/2")
    assert not G.right_answer({"type": "choice", "answer": 2}, "x > y")


# ---------- every answer solved again ----------


def _roots(e: list[int]) -> list[Fraction]:
    a, b, c = e
    if a == 0:
        return [Fraction(-c, b)]
    d = b * b - 4 * a * c
    s = isqrt(d)
    assert d >= 0 and s * s == d, e
    return sorted({Fraction(-b - s, 2 * a), Fraction(-b + s, 2 * a)})


def _relation(xs: list[Fraction], ys: list[Fraction]) -> int:
    pairs = [(x > y) - (x < y) for x in xs for y in ys]
    if all(p == 0 for p in pairs):
        return 4
    for k, ok in enumerate((lambda p: p > 0, lambda p: p < 0, lambda p: p >= 0, lambda p: p <= 0)):
        if all(ok(p) for p in pairs):
            return k
    return 4


def _params(spec: dict) -> dict[str, Fraction]:
    out = {}
    for name, p in (spec.get("params") or {}).items():
        if "hcf" in p:
            from math import gcd

            out[name] = Fraction(gcd(*p["hcf"]))
        elif "linear" in p:
            (a1, b1), (a2, b2) = p["linear"]
            out[name] = Fraction(b2 - b1, a1 - a2)
        else:
            raise AssertionError(name)
    return out


def _value(form, vars_: dict) -> Fraction:
    if isinstance(form, int | float):
        return Fraction(form)
    return sum((n * (1 if k == "c" else vars_[k]) for k, n in form.items()), Fraction(0))


def _solve(spec: dict):
    v = _params(spec)
    eq = lambda e, extra=None: [int(_value(f, {**v, **(extra or {})})) for f in e]  # noqa: E731
    if spec["kind"] == "compare":
        return _relation(_roots(eq(spec["x"])), _roots(eq(spec["y"])))
    if spec["kind"] == "sum":
        rs = _roots(eq(spec["x"]))
        return sum(rs * (2 if len(rs) == 1 else 1), Fraction(0))
    if spec["kind"] == "coefficient":
        f = lambda k: (lambda a, b, c: a * spec["root"] ** 2 + b * spec["root"] + c)(  # noqa: E731
            *[_value(x, {**v, spec["find"]: k}) for x in spec["eq"]]
        )
        return -f(Fraction(0)) / (f(Fraction(1)) - f(Fraction(0)))
    raise AssertionError(spec["kind"])


def _stored_answer_ok(q: dict) -> None:
    if q["solve"]["kind"] in ("compare", "sum", "coefficient"):
        got = _solve(q["solve"])
        assert Fraction(q["answer"]) == got, (q["id"], q["answer"], got)
        if q["solve"]["kind"] == "compare":
            assert q["options"] == RELATIONS
        return
    got = AS.solve(q["solve"], q)  # the generic verifier, worked again in Python (tests/apt_solve.py)
    if q["type"] == "choice":
        assert got == q["answer"], (q["id"], q["answer"], got)
    else:
        assert abs(float(got) - float(q["answer"])) <= float(q.get("tolerance") or 0) + 1e-9, (
            q["id"],
            q["answer"],
            got,
        )


def test_every_stored_answer_is_the_solved_one():
    keys = C.code_keys("aptitude")["questions"]
    files = sorted((CONTENT / "aptitudecourse" / "lessons").glob("*.json"))
    assert files
    n = 0
    for path in files:
        lesson = json.loads(path.read_text(encoding="utf-8"))
        for q in lesson["questions"]:
            _stored_answer_ok(q)
            assert keys[q["id"]]["answer"] == q["answer"] and keys[q["id"]]["type"] == q["type"]
            n += 1
        levels = [q["level"] for q in lesson["questions"] if q["kind"] == "practice"]
        assert levels == ["Easy"] * 4 + ["Medium"] * 4 + ["Hard"] * 2, path.name
    assert n >= 11 * len(files)


def test_the_python_verifier_works_specs_out_like_the_browser():
    """tests/apt_solve.py on the cases lib/aptitudecourse/solve.test.js works by hand: the two verifiers agree."""
    ev = AS.evaluate
    assert ev("0.1 + 0.2 == 0.3") == 1 and ev("-2**2") == -4 and ev("-7 // 2") == -4 and ev("-7 % 3") == 2
    assert ev("rnd(2.345, 2)") == Fraction(47, 20) and ev("rnd(-2.5)") == -3  # half away from zero, not round()
    assert (
        ev("8 ** (2/3)") == 4
        and ev("log(1/9, 3) + log(1000, 10)") == 1
        and ev("sqrt(49/4) + cbrt(27)") == Fraction(13, 2)
    )
    assert ev("nCr(9, 2) + nPr(5, 2) + fact(5)") == 176 and ev("10000 * (1 + 10/100)**3") == 13310
    for bad in ("x = 2", "__import__('os')", "a.b", "1/0", "[1][0]", "f(2)"):
        with pytest.raises((ValueError, SyntaxError, ZeroDivisionError)):
            ev(bad, {"a": Fraction(1)})
    choice = lambda opts, **kw: {"type": "choice", "options": opts, **kw}  # noqa: E731
    assert (
        AS.option_value("₹1,250") == 1250
        and AS.option_value("2 1/2") == Fraction(5, 2)
        and AS.option_value("x > y") is None
    )
    assert (
        AS.solve(
            {"kind": "expr", "vars": {"cp": "400", "sp": "cp * 1.25"}, "expr": "sp"},
            choice(["₹450", "₹500", "₹525", "₹550"]),
        )
        == 1
    )
    q = {"type": "number", "visuals": [{"table": {"head": ["Y", "A"], "rows": [["2021", 120], ["2022", 150]]}}]}
    assert AS.solve({"kind": "expr", "expr": "(cell(1, 1) - cell(0, 1)) / cell(0, 1) * 100"}, q) == 25
    spec = {
        "kind": "arrange",
        "sets": {"p": ["A", "B", "C", "D", "E"]},
        "rules": ["A == 1", "near(B, A)", "C - D == 2", "E != 5"],
        "of": ["C == 3", "C == 4", "C == 5", "D == 4"],
        "want": "true",
    }
    assert AS.solve(spec, choice(["3", "4", "5", "D 4"])) == 2
    with pytest.raises(ValueError):
        AS.solve({**spec, "rules": ["A == 1"]}, choice(["3", "4", "5", "D 4"]))
    figq = lambda items: {"type": "number", "visuals": [{"fig": {"items": items}}]}  # noqa: E731
    sq = [{"rect": [10, 10, 80, 80]}, {"line": [10, 10, 90, 90]}, {"line": [90, 10, 10, 90]}]
    assert AS.solve({"kind": "count", "shape": "triangle"}, figq(sq)) == 8
    tri = [
        {"poly": [50, 10, 10, 90, 90, 90]},
        {"line": [50, 10, 30, 90]},
        {"line": [50, 10, 70, 90]},
        {"line": [30, 50, 70, 50]},
    ]
    assert AS.solve({"kind": "count", "shape": "triangle"}, figq(tri)) == 12
    grid = [{"rect": [0, 0, 100, 100]}, {"line": [50, 0, 50, 100]}, {"line": [0, 50, 100, 50]}]
    assert (
        AS.solve({"kind": "count", "shape": "rectangle"}, figq(grid)) == 9
        and AS.solve({"kind": "count", "shape": "square"}, figq(grid)) == 5
    )
    clock = lambda t: {"items": [{"clock": [50, 50, 40], "time": t}]}  # noqa: E731
    assert AS.fig_key(clock("3:40"), {"flip": "lr"}) == AS.fig_key(clock("8:20"))
    assert AS.fig_key({"items": [{"text": "R", "at": [50, 50]}]}, {"flip": "lr"}) != AS.fig_key(
        {"items": [{"text": "R", "at": [50, 50]}]}
    )
    parts = ["Each of the boys", "have done", "the homework", "on time."]
    fixed = ["Each of the boys", "has done", "the homework", "on time."]
    assert AS.solve({"kind": "edit", "parts": parts, "fixed": fixed}, choice([*parts, "No error"])) == 1
    assert (
        AS.solve(
            {"kind": "fill", "text": "She has lived here ___ 2019.", "fixed": "She has lived here since 2019."},
            choice(["for", "since", "from", "by"]),
        )
        == 1
    )


# ---------- the 15-question chapter quiz ----------


async def test_a_long_chapter_quiz_takes_15_answers_and_passes_at_12(monkeypatch):
    assert C.quiz_size("aptitude-q23") == (15, 12) and C.quiz_size("aptitude-q42") == (15, 12)
    assert C.quiz_size("aptitude-q3") == (5, 4) and C.quiz_size("sql-q1") == (5, 4)
    assert C.quiz_size("aptitude-q20") == (5, 4) and C.quiz_size("aptitude-q43") == (5, 4)
    key = [{"answer": k % 4, "why": f"note {k}"} for k in range(15)]
    real = C.quiz_key
    monkeypatch.setattr(C, "quiz_key", lambda q: key if q == "aptitude-q23" else real(q))
    monkeypatch.setitem(C.QUIZZES["aptitude"], "aptitude-ch3", "aptitude-q23")  # Chapter 3's, once it is written
    db = FakeDB()
    me = auth("apt-quiz")
    right = [x["answer"] for x in key]
    eleven = [*right[:11], *[(a + 1) % 4 for a in right[11:]]]
    r = await L.take_quiz("aptitude-q23", L.QuizIn(answers=eleven), me, db)
    assert r["right"] == 11 and r["total"] == 15 and r["passed"] is False
    twelve = [*right[:12], *[(a + 1) % 4 for a in right[12:]]]
    r = await L.take_quiz("aptitude-q23", L.QuizIn(answers=twelve), me, db)
    assert r["right"] == 12 and r["passed"] is True
    with pytest.raises(ApiError) as e:
        await L.take_quiz("aptitude-q23", L.QuizIn(answers=right[:5]), me, db)
    assert e.value.code == "bad_answers"
    with pytest.raises(ApiError) as e:  # an old quiz still takes exactly 5
        await L.take_quiz("aptitude-q0", L.QuizIn(answers=[0] * 15), me, db)
    assert e.value.code == "bad_answers"


# ---------- existing learners keep everything ----------


async def test_an_old_finished_lesson_stays_finished_with_its_old_id():
    db = FakeDB()
    uid = "apt-old-1"
    lid = "aptitude-0-1"  # 1.1 Fractions as parts, finished on the old lesson page
    db[LESSON_PROGRESS].docs[f"{uid}:{lid}"] = {"_id": f"{uid}:{lid}", "user_id": uid, "course": "aptitude",
                                                "lesson": lid, "done_at": AT}  # fmt: skip
    db[LESSON_STEPS].docs[f"{uid}:{lid}"] = {"_id": f"{uid}:{lid}", "user_id": uid, "lesson": lid,
                                             "steps": {"understand": AT, "practise": AT}}  # fmt: skip
    mine = await L.mine(auth(uid), db)
    assert lid in mine["done"]
    assert mine["courses"]["aptitude"]["done"] == 1 and mine["courses"]["aptitude"]["total"] == 120
    assert {"understand", "practise"} <= set(mine["steps"][lid])  # not a STRICT course: the steps it saved stay
    r = await L.finish(lid, L.DoneIn(), auth(uid), db)  # finishing again asks nothing new (no new steps needed)
    assert r["first"] is False and r["courses"]["aptitude"]["done"] == 1
    assert C.course_of(lid) == "aptitude" and lid in C.LESSONS["aptitude"]  # /me/courses/aptitude/aptitude-0-1 opens


async def test_an_old_lessons_practise_is_still_its_placement_aptitude_answers():
    db = FakeDB()
    uid = "apt-old-2"
    lid = "aptitude-4-1"  # 7.1 Two people, one wall
    with pytest.raises(ApiError) as e:
        await L.finish(lid, L.DoneIn(), auth(uid), db)
    assert e.value.code == "practice_first"
    qid = C.PRACTICE[lid][0]
    db[APTITUDE_ANSWERS].docs[f"{uid}:{qid}"] = {"_id": f"{uid}:{qid}", "user_id": uid, "qid": qid, "solved": True}
    assert await L.solved_practice(db, uid, lid) is True
    r = await L.finish(lid, L.DoneIn(), auth(uid), db)
    assert r["first"] is True and r["points"] == 5
    # an old lesson's Practise step can still be saved from the browser (the old rule), unlike 3.2's
    got = await S.save_step(lid, "practise", S.StepIn(), auth(uid), db)
    assert "practise" in got["steps"]


async def test_old_quiz_passes_stay_counted_and_the_certificate_keeps_its_first_rule_until_the_exam():
    db = FakeDB()
    uid = "apt-old-3"
    for lesson in C.CERT_LESSONS["aptitude"]:
        db[LESSON_PROGRESS].docs[f"{uid}:{lesson}"] = {"_id": f"{uid}:{lesson}", "user_id": uid, "course": "aptitude",
                                                       "lesson": lesson, "done_at": AT}  # fmt: skip
    for quiz in C.CERT_QUIZZES["aptitude"].values():
        db[COURSE_QUIZZES].docs[f"{uid}:{quiz}"] = {"_id": f"{uid}:{quiz}", "user_id": uid, "quiz": quiz,
                                                    "course": "aptitude", "passed": True, "passed_at": AT,
                                                    "best": 5, "tries": 1}  # fmt: skip
    # the first rule is unchanged: the 46 lessons and the 11 old quizzes (3.2 and the new quizzes are not asked)
    done = dict.fromkeys(C.CERT_LESSONS["aptitude"], AT)
    passed = dict.fromkeys(C.CERT_QUIZZES["aptitude"].values(), AT)
    old = C.certificate("aptitude", done, passed)
    assert old["earned"] is True and old["lessons"] == 46 and old["quizzes"] == 11
    assert C.certificate("aptitude", dict.fromkeys(C.CERT_LESSONS["aptitude"][1:], AT), passed)["earned"] is False
    # the course has its exam now: a certificate earned the first way before the exam went live stays valid
    assert EX.bank("aptitude") is not None
    await db[SETTINGS].insert_one({"_id": "course_exam_live_at.aptitude", "at": AT + timedelta(days=1)})
    mine = await L.mine(auth(uid), db)
    cert = mine["certificates"]["aptitude"]
    assert cert["earned"] is True and cert["rule"] == "exam" and cert["lessons"] == 46 and cert["quizzes"] == 11
    assert all(mine["quizzes"][q]["passed"] for q in C.CERT_QUIZZES["aptitude"].values())
    # an old quiz is still marked (a pass stays counted), but Chapter 1 is now completed by its new quiz
    assert C.quiz_course("aptitude-q0") == "aptitude" and C.quiz_size("aptitude-q0") == (5, 4)
    assert C.QUIZZES["aptitude"]["aptitude-ch1"] == "aptitude-q21"
    items = dict(EX.chapter_items("aptitude"))
    assert [x["id"] for x in items["aptitude-ch1"] if x["kind"] == "quiz"] == ["aptitude-q21"]
    # once the exam was live before the first rule was met, only the exam earns it
    db2 = FakeDB()
    db2[LESSON_PROGRESS].docs.update(db[LESSON_PROGRESS].docs)
    db2[COURSE_QUIZZES].docs.update(db[COURSE_QUIZZES].docs)
    await db2[SETTINGS].insert_one({"_id": "course_exam_live_at.aptitude", "at": AT - timedelta(days=1)})
    assert (await L.mine(auth(uid), db2))["certificates"]["aptitude"]["earned"] is False


async def test_an_old_quiz_is_still_marked_with_5_answers():
    db = FakeDB()
    me = auth("apt-old-4")
    right = [k["answer"] for k in C.quiz_key("aptitude-q0")]
    r = await L.take_quiz("aptitude-q0", L.QuizIn(answers=right), me, db)
    assert r["passed"] is True and r["total"] == 5
    assert db[COURSE_QUIZZES].docs["apt-old-4:aptitude-q0"]["course"] == "aptitude"


# ---------- the chapter quizzes and the course exam: every answer worked out again in Python ----------


def _solved(spec: dict, options: list[str]) -> int:
    if spec["kind"] in ("compare", "sum", "coefficient"):
        assert options == RELATIONS
        return int(_solve(spec))
    return AS.solve(spec, {"type": "choice", "options": options})


def test_every_chapter_quiz_key_is_the_solved_one():
    for n in range(1, 23):
        qid = f"aptitude-q{20 + n}"
        quiz = json.loads((CONTENT / "courses" / "aptitude" / "quizzes" / f"{qid}.json").read_text(encoding="utf-8"))
        assert quiz["chapter"] == n and len(quiz["questions"]) == 15
        lessons = set(C.CODE_CHAPTERS["aptitude"][f"aptitude-ch{n}"])
        for i, (q, k) in enumerate(zip(quiz["questions"], C.quiz_key(qid), strict=True)):
            assert q["lesson"] in lessons and 4 <= len(q["options"]) <= 5
            assert _solved(k["solve"], q["options"]) == k["answer"], (qid, i + 1)


def test_the_exam_bank_is_solved_again_and_drawn_from_every_chapter():
    bank = EX.bank("aptitude")
    assert bank and len(bank["questions"]) == 60
    assert ER.BANK_MIN <= len(bank["questions"]) <= ER.BANK_MAX
    assert ER.MIN_MINUTES <= bank["settings"]["minutes"] <= ER.MAX_MINUTES
    assert {q["chapter"] for q in bank["questions"]} == {f"aptitude-ch{n}" for n in range(1, 23)}
    for q in bank["questions"]:
        assert q["type"] == "mcq" and _solved(q["solve"], q["options"]) == q["answer"], q["id"]
        assert set(ER.question_view(q)) == {"id", "type", "chapter", "q", "options"}  # no answer, no spec
    paper = ER.pick_paper(bank, "seed-1")
    assert len(paper) == bank["settings"]["count"] == 40
