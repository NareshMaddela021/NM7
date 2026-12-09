"""nm7 Courses I2, AI basics for everyone chapters 4 to 7 (runs with `pytest --noconftest`): the live lessons and
their Practise items match the lesson files, every chapter has a quiz whose key matches its question file, the
certificate needs all 34 lessons and all 8 quizzes, and Prompt practice marks each answer on the server (a hint when
wrong, the explanation when right, 2 points once). Prompt practice adds prompt_answers, so its DPDP lines (retention,
erase, Download my data, the Legal page) are checked too. No AI is called anywhere. Fake people only."""

import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import COLLECTIONS, POINTS_LEDGER, PROMPT_ANSWERS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.seek import prompts as PR
from app.social.rules import COURSE_TITLES
from app.trust import retention as R
from tests.points_fakedb import FakeDB

UID = "u-fake-prompts"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
AI = CONTENT / "courses" / "ai"
AT = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_chapters_4_to_7_are_live_with_their_practice():
    i2 = [lid for lid in C.LESSONS["ai"] if int(lid.split("-")[1]) >= 5]
    assert len(i2) == 16 and len(C.LESSONS["ai"]) == C.PLANNED["ai"] == 34
    plan = [ls["id"] for ch in read(AI / "course.json")["chapters"] for ls in ch["lessons"]]
    assert list(C.LESSONS["ai"]) == plan
    for lid in i2:
        assert tuple(read(AI / "lessons" / f"{lid}.json")["practice"]) == C.PRACTICE[lid], lid


def test_eight_quizzes_with_keys_on_the_server_only():
    assert C.QUIZZES["ai"] == {f"ai-ch{n}": f"ai-q{n}" for n in range(1, 9)}
    for quiz in C.QUIZZES["ai"].values():
        qs, key = read(AI / "quizzes" / f"{quiz}.json")["questions"], C.quiz_key(quiz)
        assert len(qs) == len(key) == C.QUIZ_QUESTIONS and C.quiz_course(quiz) == "ai"
        for q, k in zip(qs, key, strict=True):
            assert "answer" not in q and 0 <= k["answer"] < len(q["options"]) and k["why"]


def test_certificate_needs_every_lesson_and_every_quiz():
    done = dict.fromkeys(C.LESSONS["ai"], AT)
    passed = dict.fromkeys(C.QUIZZES["ai"].values(), AT)
    cert = C.certificate("ai", done, passed)
    assert cert["earned"] is True and cert["at"] == AT and cert["lessons"] == 34 and cert["quizzes"] == 8
    passed.pop("ai-q5")
    assert C.certificate("ai", done, passed)["earned"] is False
    assert COURSE_TITLES["ai"] == "AI basics for everyone"


def test_prompt_keys_match_the_tasks():
    tasks, keys = read(CONTENT / "prompts" / "tasks.json")["tasks"], PR._keys()
    assert len(tasks) == len(keys) == PR.TOTAL == 60
    for t in tasks:
        assert PR.TASK.match(t["id"]) and "answer" not in t, t["id"]
        k = keys[t["id"]]
        assert 0 <= k["answer"] < len(t["options"]) <= 4 and k["hint"] and k["why"]
    assert {t["kind"] for t in tasks} == {"better", "missing", "fix"}


async def test_prompt_answer_is_marked_on_the_server_with_points_once():
    db = FakeDB()
    task = "prompt-better-1"
    right = PR.task_key(task)["answer"]
    wrong = PR.AnswerIn(choice=(right + 1) % 2)
    r = await PR.answer(task, wrong, AUTH, db)
    assert r["right"] is False and r["hint"] and "answer" not in r and "why" not in r and r["points"] == 0
    r = await PR.answer(task, PR.AnswerIn(choice=right), AUTH, db)
    assert r["right"] and r["first"] and r["points"] == 2 and r["why"] and r["answer"] == right and r["tries"] == 2
    again = await PR.answer(task, PR.AnswerIn(choice=right), AUTH, db)
    assert again["first"] is False and again["points"] == 0 and again["solved"]
    assert len(db[POINTS_LEDGER].docs) == 1
    mine = await PR.mine(AUTH, db)
    assert mine["solved"] == 1 and mine["total"] == 60 and mine["answers"][task]["tries"] == 3
    doc = db[PROMPT_ANSWERS].docs[f"{UID}:{task}"]
    assert doc["kind"] == "better" and "choice" not in doc  # the option picked is not kept
    for bad in ("prompt-better-21", "prompt-other-1", "sql-1-1"):
        with pytest.raises(ApiError) as e:
            await PR.answer(bad, PR.AnswerIn(choice=0), AUTH, db)
        assert e.value.status == 404


def test_prompt_answers_dpdp_lines():
    t = R.TYPES["prompt_answers"]
    assert t.collection == PROMPT_ANSWERS and PROMPT_ANSWERS in COLLECTIONS
    app = ROOT / "backend" / "app"
    assert "PROMPT_ANSWERS" in (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "PROMPT_ANSWERS" in (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    legal = (ROOT / "frontend" / "src" / "pages" / "legal" / "Legal.jsx").read_text(encoding="utf-8")
    assert "Prompt practice" in legal
