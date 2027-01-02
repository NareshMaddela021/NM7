"""Plan SQL-COURSE-FIX (A1, E16), with no database (runs with `pytest --noconftest`): in the SQL course each part of a
lesson is done only from its own real completion (steps.real_steps on every read), the Video only with 90% real play
time (the Watch record of an uploaded video: POST .../steps/watch {watchedS, durationS, complete}), Coding practice
only from the course questions, the MCQ answers and explanations reach the browser only after a pass or 3 attempts,
and the one-off scripts/recompute_course_parts.py (dry run by default) makes the stored records say the same
without touching lesson completion, points or the certificate. Fake people only."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import COURSE_VIDEOS, LESSON_PROGRESS, LESSON_STEPS, POINTS_LEDGER
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import router as L
from app.lessons import sqlcourse as Q
from app.lessons import steps as S
from tests.points_fakedb import FakeDB

UID = "u-fake-parts"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
LESSON = "sql-3-2"


def _script():
    spec = importlib.util.spec_from_file_location("recompute_parts", ROOT / "backend/scripts/recompute_course_parts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def put(db, lesson: str = LESSON, uid: str = UID, **doc) -> dict:
    _id = f"{uid}:{C.stored_id(lesson)}"
    db[LESSON_STEPS].docs[_id] = {"_id": _id, "user_id": uid, "course": "sql", "lesson": C.stored_id(lesson), **doc}
    return db[LESSON_STEPS].docs[_id]


def solved(ids) -> dict:
    return {i: {"solved": True, "best": 10} for i in ids}


def keys(lesson: str = LESSON) -> dict:
    return Q.lesson_keys(lesson)


def test_leftover_steps_are_not_done_and_real_ones_are():
    k = keys()
    old = {"quiz": 1, "practise": 1, "assignment": 1, "watch": 1, "cheatsheet": 1, "understand": 1}
    # the old model: steps written with no real completion (a quiz at 2 of 5, one Practice > SQL problem, no video)
    doc = {"lesson": LESSON, "steps": old, "quiz": {"best": 2, "tries": 1}}
    assert set(S.real_steps(doc)) == {"cheatsheet", "understand"}
    # the real records: full marks, every course question solved, 90% watched
    doc = {"lesson": LESSON, "steps": old, "quiz": {"best": 5, "tries": 2}, "watch": {"pct": 90},
           "course_questions": solved([*k["practice"], k["assignment"]])}  # fmt: skip
    assert set(S.real_steps(doc)) == set(old)
    # completed before attempts were kept: a full-marks best is a real completion ("Completed earlier")
    assert "quiz" in S.real_steps({"lesson": LESSON, "steps": {"quiz": 1}, "quiz": {"best": 5}})
    # only some practice questions solved: not done
    some = solved(k["practice"][:-1])
    assert "practise" not in S.real_steps({"lesson": LESSON, "steps": {"practise": 1}, "course_questions": some})
    # other courses keep their records as they are
    assert S.real_steps({"lesson": "excel-1-1", "steps": {"practise": 1, "quiz": 1}}) == {"practise": 1, "quiz": 1}


async def test_the_lesson_list_and_state_show_only_real_parts_and_the_old_record_does_not_finish_it():
    db = FakeDB()
    put(db, steps={"quiz": 1, "practise": 1, "assignment": 1}, quiz={"best": 3, "tries": 1})
    _id = f"{UID}:{C.stored_id(LESSON)}"
    db[LESSON_PROGRESS].docs[_id] = {"_id": _id, "user_id": UID, "course": "sql", "lesson": C.stored_id(LESSON),
                                     "done_at": None}  # fmt: skip
    mine = await L.mine(AUTH, db)
    assert mine["steps"][LESSON] == []  # no Done parts from the old model
    # SCF-3: a lesson counts as finished only with every part really done; the old record is kept as it was
    assert LESSON not in mine["done"] and mine["courses"]["sql"]["done"] == 0
    assert _id in db[LESSON_PROGRESS].docs
    st = await S.state(LESSON, AUTH, db)
    assert st["steps"] == [] and st["quiz"]["best"] == 3


async def test_coding_practice_is_only_the_course_questions():
    db = FakeDB()
    with pytest.raises(ApiError) as e:  # a Practice > SQL problem no longer completes a course lesson's Coding practice
        await S.save_step(LESSON, "practise", S.StepIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "marked_on_server"
    assert not db[LESSON_STEPS].docs


async def test_the_video_counts_only_with_90_percent_real_play_time(monkeypatch):
    from datetime import timedelta

    db = FakeDB()
    clock = {"t": S.now()}
    monkeypatch.setattr(S, "now", lambda: clock["t"])
    with pytest.raises(ApiError) as e:  # no video: no Watch step
        await S.save_step(LESSON, "watch", S.StepIn(watched_s=100, complete=True), AUTH, db)
    assert e.value.code == "no_step"
    vid = f"sql:{C.stored_id(LESSON)}"
    db[COURSE_VIDEOS].docs[vid] = {
        "_id": vid,
        "course": "sql",
        "url": "https://pub-fake.r2.dev/v.mp4",
        "duration_s": 200.0,
    }
    # the one contract is #608's {watchedS, durationS, complete}: a bare {} or an old {watchedPct} is refused
    for body in ({}, {"watchedPct": 100}):
        with pytest.raises(ApiError) as e:
            await S.save_step(LESSON, "watch", S.StepIn.model_validate(body), AUTH, db)
        assert e.value.status == 422 and e.value.code == "watched_needed"
    for n in range(1, 18):  # the player saves as it plays: 170 s of 200 by the clock, then complete at 85%
        clock["t"] += timedelta(seconds=10)
        r = await S.save_step(LESSON, "watch", S.StepIn(watched_s=10 * n, complete=n == 17), AUTH, db)
    assert "watch" not in r["steps"] and r["watch"]["pct"] == 85  # complete below 90% is only progress
    clock["t"] += timedelta(seconds=20)
    r = await S.save_step(LESSON, "watch", S.StepIn(watched_s=190, complete=True), AUTH, db)
    assert "watch" in r["steps"] and r["watch"] == {"watchedS": 190.0, "durationS": 200.0, "pct": 95, "done": True}
    # real_steps reads the same record: a Watch step written by an old rule with no play time is not done
    doc = db[LESSON_STEPS].docs[f"{UID}:{C.stored_id(LESSON)}"]
    assert "watch" in S.real_steps(doc)
    assert "watch" not in S.real_steps({**doc, "watch": {"pct": 0}})
    assert (await S.state(LESSON, AUTH, db))["watch"]["done"] is True


async def test_mcq_answers_and_explanations_only_after_a_pass_or_3_attempts():
    db = FakeDB()
    key = S.extras_of(LESSON)["quiz"]
    why = S.extras_of(LESSON)["quizWhy"]
    wrong = [(a + 1) % 4 for a in key]
    for n in (1, 2):
        r = await S.save_step(LESSON, "quiz", S.StepIn(answers=wrong), AUTH, db)
        assert r["marked"]["results"] == [False] * 5  # right or wrong per question
        assert "reveal" not in r["quiz"], f"attempt {n} must not carry the answers"
        assert "reveal" not in (await S.state(LESSON, AUTH, db))["quiz"]
    r = await S.save_step(LESSON, "quiz", S.StepIn(answers=wrong), AUTH, db)
    assert r["quiz"]["reveal"] == {"key": key, "why": why}  # the 3rd attempt
    assert (await S.state(LESSON, AUTH, db))["quiz"]["reveal"]["key"] == key
    # a pass reveals at once
    other = FakeDB()
    r = await S.save_step(LESSON, "quiz", S.StepIn(answers=key), AUTH, other)
    assert "quiz" in r["steps"] and r["quiz"]["reveal"]["why"] == why
    # the explanations are on the server for the course-mode courses, one per question
    x = json.loads((ROOT / "backend/app/lessons/lesson_extras.json").read_text(encoding="utf-8"))["lessons"]
    for lesson, v in x.items():
        if v.get("quiz"):
            # the course-mode courses (SQL, DSA since PLAN DSA-BEGINNER, Python, JavaScript, Prompt engineering) reveal
            # them from the server
            code = ("dsa", "py", "js", "pe", "ge", "ag", "pm", "da", "st",
                "pb", "excel", "aptitude", "ml", "dl", "nl", "mlops")  # fmt: skip
            starts = ("sql-", *(f"{c}-" for c in code))
            assert ("quizWhy" in v) == lesson.startswith(starts), lesson
            assert "quizWhy" not in v or (len(v["quizWhy"]) == len(v["quiz"]) and all(v["quizWhy"])), lesson


async def test_the_recompute_script_is_a_dry_run_by_default_and_never_touches_points_or_completion():
    mod = _script()
    db = FakeDB()
    k = keys()
    put(db, steps={"quiz": 1, "practise": 1, "assignment": 1, "cheatsheet": 1}, quiz={"best": 2, "tries": 1})
    put(db, uid="u-fake-b", steps={"cheatsheet": 1}, quiz={"best": 5, "tries": 1},
        course_questions=solved(k["practice"]))  # fmt: skip
    put(db, lesson="sql-1-1", uid="u-fake-c", steps={"watch": 1, "intro": 1})
    for uid in (UID, "u-fake-b"):
        _id = f"{uid}:{C.stored_id(LESSON)}"
        db[LESSON_PROGRESS].docs[_id] = {"_id": _id, "user_id": uid, "course": "sql", "lesson": C.stored_id(LESSON)}
    db[POINTS_LEDGER].docs["p"] = {"_id": "p", "user_id": UID, "points": 5}
    before = json.dumps(db[LESSON_STEPS].docs, sort_keys=True, default=str)
    r = await mod.recompute(db)
    assert json.dumps(db[LESSON_STEPS].docs, sort_keys=True, default=str) == before  # nothing written
    assert r["records"] == 3 and r["changed"] == 3
    assert r["lessons"] == {LESSON: {"-quiz": 1, "-practise": 1, "-assignment": 1, "+quiz": 1, "+practise": 1},
                            "sql-1-1": {"-watch": 1}}  # fmt: skip
    assert r["kept_complete"] == {LESSON: 2}  # both finished on the old rule, neither with every part really done
    text = mod.report(r, False)
    assert "DRY RUN" in text and UID not in text and "u-fake-b" not in text  # counts only
    r = await mod.recompute(db, apply=True)
    a = db[LESSON_STEPS].docs[f"{UID}:{C.stored_id(LESSON)}"]
    assert set(a["steps"]) == {"cheatsheet"} and a["quiz"] == {"best": 2, "tries": 1}  # attempts kept
    assert set(db[LESSON_STEPS].docs[f"u-fake-b:{C.stored_id(LESSON)}"]["steps"]) == {"cheatsheet", "quiz", "practise"}
    assert set(db[LESSON_STEPS].docs["u-fake-c:sql-1-1"]["steps"]) == {"intro"}
    assert len(db[LESSON_PROGRESS].docs) == 2 and db[POINTS_LEDGER].docs["p"]["points"] == 5
    assert (await mod.recompute(db))["changed"] == 0  # once is enough
