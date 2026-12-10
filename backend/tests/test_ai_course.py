"""nm7 Courses, AI basics for everyone (runs with `pytest --noconftest`): the live lessons are the lesson files, each
lesson's 3 Practise items are existing Placement aptitude AI literacy questions, and a lesson is done only once one of
them is answered right (aptitude_answers, not coding_progress). 5 points once, like every course. No new stored data:
it reuses lesson_progress and aptitude_answers, which already have their DPDP lines. Fake people only."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import APTITUDE_ANSWERS, CODING_PROGRESS, LESSON_PROGRESS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import router as L
from tests.points_fakedb import FakeDB

UID = "u-fake-ai-course"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"


def answer(db, qid: str, solved: bool = True) -> None:
    db[APTITUDE_ANSWERS].docs[f"{UID}:{qid}"] = {"_id": f"{UID}:{qid}", "user_id": UID, "qid": qid, "solved": solved}


def test_ai_practice_items_are_ai_literacy_questions():
    bank = {q["id"] for q in json.loads((CONTENT / "aptitude" / "questions" / "ai-literacy.json").read_text("utf-8"))}
    assert C.LESSONS["ai"] and C.PLANNED["ai"] == 34
    for lid in C.LESSONS["ai"]:
        assert set(C.PRACTICE[lid]) <= bank, lid
        lesson = json.loads((CONTENT / "courses" / "ai" / "lessons" / f"{lid}.json").read_text("utf-8"))
        assert lesson["topic"] == "ai-literacy" and lesson["scene"] == "ai"


async def test_ai_lesson_needs_a_right_ai_literacy_answer():
    db = FakeDB()
    lid = C.LESSONS["ai"][0]
    assert C.course_of(lid) == "ai"
    with pytest.raises(ApiError) as e:
        await L.finish(lid, L.DoneIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "practice_first"
    pid = C.PRACTICE[lid][0]
    answer(db, pid, solved=False)  # tried, not right
    db[CODING_PROGRESS].docs[f"{UID}:{pid}"] = {"_id": f"{UID}:{pid}", "user_id": UID, "solved": True}  # wrong place
    with pytest.raises(ApiError):
        await L.finish(lid, L.DoneIn(), AUTH, db)
    answer(db, C.PRACTICE[lid][2])  # any one of the three
    r = await L.finish(lid, L.DoneIn(tries=1), AUTH, db)
    assert r["first"] is True and r["points"] == 5
    assert r["courses"]["ai"]["total"] == 34 and r["courses"]["ai"]["done"] == 1
    assert db[LESSON_PROGRESS].docs[f"{UID}:{lid}"]["course"] == "ai"
    again = await L.finish(lid, L.DoneIn(), AUTH, db)
    assert again["first"] is False and again["points"] == 0
