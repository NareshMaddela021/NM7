"""nm7 Courses, Aptitude visually, with no database (runs with `pytest --noconftest`): its lessons' Practise questions
are real Placement aptitude questions (the 26-topic bank or the course-only sets), a lesson is done only once one of
its questions is answered right in Placement aptitude practice (aptitude_answers, not coding_progress), progress reads
x of 46, and the course-only topics are accepted for answers but kept out of the 2,700 summary. Fake people only."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import APTITUDE_ANSWERS, CODING_PROGRESS, LESSON_PROGRESS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import router as L
from app.seek import aptitude as A
from tests.points_fakedb import FakeDB

UID = "u-fake-aptitude-course"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"


def bank_ids() -> set[str]:
    ids = set()
    for folder in (CONTENT / "aptitude" / "questions", CONTENT / "aptitude" / "extra" / "questions"):
        for f in folder.glob("*.json"):
            ids |= {q["id"] for q in json.loads(f.read_text(encoding="utf-8"))}
    return ids


def answer(db, qid: str, solved: bool = True) -> None:
    db[APTITUDE_ANSWERS].docs[f"{UID}:{qid}"] = {"_id": f"{UID}:{qid}", "user_id": UID, "qid": qid, "solved": solved}


def test_practice_questions_are_real_aptitude_questions_of_a_known_topic():
    ids = bank_ids()
    assert C.PLANNED["aptitude"] == 120 and len(C.CERT_LESSONS["aptitude"]) == 46  # PR APT-L: the first 46 of 120
    for lid in C.CERT_LESSONS["aptitude"]:
        assert set(C.PRACTICE[lid]) <= ids, lid
        assert all(A.qid_topic(q) for q in C.PRACTICE[lid]), lid


def test_course_only_topics_match_the_frontend_and_stay_out_of_the_26():
    extra = json.loads((CONTENT / "aptitude" / "extra" / "topics.json").read_text(encoding="utf-8"))
    assert tuple(t["id"] for t in extra["topics"]) == A.COURSE_TOPICS
    assert not set(A.COURSE_TOPICS) & set(A.TOPICS) and len(A.TOPICS) == 26
    assert A.qid_topic("apt-number-system-e1") == "number-system"
    assert A.qid_topic("apt-number-nothing-e1") is None


async def test_an_aptitude_lesson_needs_a_right_aptitude_answer_and_counts_x_of_120():
    db = FakeDB()
    lid = "aptitude-4-1"
    assert C.course_of(lid) == "aptitude"
    with pytest.raises(ApiError) as e:
        await L.finish(lid, L.DoneIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "practice_first"
    first = C.PRACTICE[lid][0]
    db[CODING_PROGRESS].docs[f"{UID}:{first}"] = {"_id": f"{UID}:{first}", "user_id": UID, "solved": True}  # wrong
    answer(db, C.PRACTICE[lid][1], solved=False)  # tried, not right
    with pytest.raises(ApiError):
        await L.finish(lid, L.DoneIn(), AUTH, db)
    answer(db, C.PRACTICE[lid][2])  # answered right on the aptitude topic page
    r = await L.finish(lid, L.DoneIn(tries=2), AUTH, db)
    assert r["first"] is True and r["points"] == 5
    assert r["courses"]["aptitude"] == {"done": 1, "live": len(C.LESSONS["aptitude"]), "total": 120, "finished": False}
    assert db[LESSON_PROGRESS].docs[f"{UID}:{lid}"]["course"] == "aptitude"
    again = await L.finish(lid, L.DoneIn(), AUTH, db)
    assert again["first"] is False and again["points"] == 0
    with pytest.raises(ApiError) as e:
        await L.finish("aptitude-11-1", L.DoneIn(), AUTH, db)  # no such lesson (the old ids end at chapter 10)
    assert e.value.status == 404


async def test_other_courses_still_read_coding_progress():
    db = FakeDB()
    pid = C.PRACTICE["sql-1-1"][0]
    answer(db, pid)  # an aptitude record with the same id does not count for SQL
    assert await L.solved_practice(db, UID, "sql-1-1") is False
    db[CODING_PROGRESS].docs[f"{UID}:{pid}"] = {"_id": f"{UID}:{pid}", "user_id": UID, "solved": True}
    assert await L.solved_practice(db, UID, "sql-1-1") is True
