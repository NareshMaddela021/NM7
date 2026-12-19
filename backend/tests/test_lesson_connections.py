"""nm7 Courses K3 with no database (runs with `pytest --noconftest`): Admin -> Practice -> Courses overrides (hide a
lesson, edit its words; the SQL, tables and expected rows can never be edited, so the checked results stay true),
a hidden lesson keeps progress, Daily practice's "Today's lesson", and the coordinator's course summary. The records
run on the in-memory stand-in (tests/points_fakedb.py). Fake people only."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.college import practice_rules as PR
from app.core.db import CODING_PROGRESS, COLLECTIONS, LESSON_OVERRIDES, LESSON_PROGRESS, LESSON_STEPS
from app.core.errors import ApiError
from app.core.time import IST
from app.lessons import admin as A
from app.lessons import catalog as C
from app.lessons import finished as F
from app.lessons import overrides as O
from app.lessons import router as L
from app.seek import daily
from app.trust import retention as R
from tests.lesson_helpers import do_checked_steps
from tests.points_fakedb import FakeDB

UID = "u-fake-k3"
ADMIN = SimpleNamespace(user=SimpleNamespace(id="a-fake-admin"))
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content" / "courses"
LIVE = C.LESSONS["sql"]
WORD_FIELDS = {"title", "goal", "text", "question", "right", "wrong", "task", "hint"}


def ist(day: str, hh: int = 10) -> datetime:
    y, m, d = (int(x) for x in day.split("-"))
    return datetime(y, m, d, hh, 0, tzinfo=IST).astimezone(UTC)


@pytest.fixture
def audited(monkeypatch):
    log: list[dict] = []

    async def fake_audit(db, actor, action, target=None, data=None, ip=None, session=None):
        log.append({"actor": actor, "action": action, "target": target, "data": data or {}})

    monkeypatch.setattr(A, "audit", fake_audit)
    monkeypatch.setattr(A, "client_ip", lambda request: None)
    return log


# ---------- what may be edited ----------


def test_only_words_can_be_edited_never_sql_tables_or_rows():
    ok = {"title": "LEFT JOIN", "goal": "Keep every row.", "recap.0": "A line.", "steps.2.text": "Narration.",
          "steps.0.title": "A title", "steps.3.guess.question": "How many?", "steps.3.guess.right": "Yes.",
          "steps.3.guess.wrong": "No.", "tryIt.task": "Write it.", "tryIt.hint": "Look again.",
          "tryIt.hints.1.text": "Check NULL."}  # fmt: skip
    assert O.clean_text(ok) == ok
    for path in ("steps.0.sql", "steps.1.exec", "steps.2.actions", "steps.2.actions.0.sql", "tables.0.rows",
                 "tables.0.rows.1.2", "tables.0.name", "tryIt.solution", "tryIt.starter", "tryIt.expect",
                 "tryIt.expect.rows.0", "tryIt.ordered", "steps.3.guess.options.0", "steps.3.guess.answer",
                 "steps.3.guess.verify", "tryIt.hints.0.when", "practice.0", "topic", "id", "scene", "ordered",
                 "arch.card.title", "steps.0.label", "title.x", "__proto__", ""):  # fmt: skip
        with pytest.raises(O.TextError):
            O.clean_text({path: "x"})


def test_edited_words_have_no_links_and_a_length_limit():
    for bad in ("See https://example.org", "www.example.org", "go to example.com"):
        with pytest.raises(O.TextError):
            O.clean_text({"goal": bad})
    with pytest.raises(O.TextError):
        O.clean_text({"goal": "x" * (O.MAX_WORDS + 1)})
    with pytest.raises(O.TextError):
        O.clean_text({"goal": 5})
    assert O.clean_text({"goal": "  Tidy\x07 words  "}) == {"goal": "Tidy words"}


def test_every_text_path_of_the_real_lessons_is_a_word_field():
    """Walk every leaf of every lesson file: the paths an admin may edit are words only, and the SQL, tables, Try it
    expected rows, Guess options and answers are never among them."""

    def leaves(x, path=""):
        if isinstance(x, dict):
            for k, v in x.items():
                yield from leaves(v, f"{path}.{k}" if path else k)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                yield from leaves(v, f"{path}.{i}")
        else:
            yield path, x

    files = list((CONTENT).glob("*/lessons/*.json"))
    assert files
    seen = 0
    for f in files:
        for path, value in leaves(json.loads(f.read_text(encoding="utf-8"))):
            if O.TEXT_PATHS.match(path):
                seen += 1
                assert path.split(".")[-1] in WORD_FIELDS or path.startswith(("recap.", "keyPoints.")), path
                assert isinstance(value, str), path
            for word in ("sql", "exec", "solution", "starter", "expect", "rows", "columns", "options", "answer",
                         "verify", "when", "tables"):  # fmt: skip
                if word in path.split("."):
                    assert not O.TEXT_PATHS.match(path), path
    assert seen > 10


def test_merged_and_public():
    assert O.merged({"goal": "a", "title": "b"}, {"goal": "", "recap.0": "c"}) == {"recap.0": "c", "title": "b"}
    ov = {"sql-1-1": {"hidden": True, "text": {"goal": "x"}}, "sql-3-3": {"hidden": False, "text": {"goal": "y"}},
          "sql-1-2": {"hidden": False, "text": {}}}  # fmt: skip
    assert O.public(ov) == {"hidden": ["sql-1-1"], "text": {"sql-3-3": {"goal": "y"}}}


def test_lesson_stats_completion_and_drop_off():
    ids = ("sql-1-1", "sql-1-2", "sql-1-3", "sql-1-4")
    counts = {"sql-1-1": {"done": 10, "tries": 1.24}, "sql-1-2": {"done": 6, "tries": 3}, "sql-1-4": {"done": 2}}
    rows = O.lesson_stats(ids, counts, {"sql-1-2": {"hidden": True, "text": {"goal": "x", "title": "y"}}})
    assert [r["done"] for r in rows] == [10, 6, 0, 2]
    assert [r["dropOff"] for r in rows] == [None, 40, 100, None]  # after a lesson nobody finished: no share
    assert rows[0]["avgTries"] == 1.2 and rows[2]["avgTries"] is None
    assert rows[1]["hidden"] is True and rows[1]["edited"] == 2


# ---------- the admin endpoints ----------


async def test_admin_hides_and_edits_and_every_change_is_audited(audited):
    db = FakeDB()
    r = await A.save("sql-3-3", A.LessonIn(text={"goal": "New goal.", "steps.1.text": "New words."}), None, db, ADMIN)
    assert r == {"id": "sql-3-3", "hidden": False, "text": {"goal": "New goal.", "steps.1.text": "New words."}}
    r = await A.save("sql-3-3", A.LessonIn(hidden=True, text={"goal": ""}), None, db, ADMIN)
    assert r["hidden"] is True and r["text"] == {"steps.1.text": "New words."}
    doc = db[LESSON_OVERRIDES].docs["sql-3-3"]
    assert doc["updated_by"] == "a-fake-admin" and doc["hidden"] is True
    assert [a["action"] for a in audited] == ["lesson.override", "lesson.override"]
    assert audited[0]["data"] == {"course": "sql", "fields": ["goal", "steps.1.text"]}  # paths, never the words
    assert audited[1]["data"] == {"course": "sql", "hidden": True, "fields": ["goal"]}
    with pytest.raises(ApiError) as e:
        await A.save("sql-3-3", A.LessonIn(text={"steps.1.sql": "DROP TABLE x"}), None, db, ADMIN)
    assert e.value.status == 400
    assert db[LESSON_OVERRIDES].docs["sql-3-3"]["text"] == {"steps.1.text": "New words."}  # nothing saved
    with pytest.raises(ApiError) as e:
        await A.save("sql-99-1", A.LessonIn(hidden=True), None, db, ADMIN)
    assert e.value.status == 404
    assert len(audited) == 2


async def test_a_hidden_lesson_disappears_and_keeps_progress(audited):
    db = FakeDB()
    pid = C.PRACTICE["sql-1-1"][0]  # a lesson is done once one of its practice problems is solved
    db[CODING_PROGRESS].docs[f"{UID}:{pid}"] = {"_id": f"{UID}:{pid}", "user_id": UID, "pid": pid, "solved": True}
    await do_checked_steps(db, AUTH, "sql-1-1")  # PR L1: its Cheat sheet, Quiz and Assignment
    await L.finish("sql-1-1", L.DoneIn(tries=1), AUTH, db)
    await A.save("sql-1-1", A.LessonIn(hidden=True), None, db, ADMIN)
    assert (await L.overrides(AUTH, db))["hidden"] == ["sql-1-1"]
    with pytest.raises(ApiError) as e:
        await L.finish("sql-1-1", L.DoneIn(), AUTH, db)
    assert e.value.status == 404
    assert f"{UID}:sql-1-1" in db[LESSON_PROGRESS].docs  # kept
    assert "sql-1-1" in (await L.mine(AUTH, db))["done"]
    await A.save("sql-1-1", A.LessonIn(hidden=False), None, db, ADMIN)
    assert (await L.overrides(AUTH, db))["hidden"] == []
    assert (await L.finish("sql-1-1", L.DoneIn(), AUTH, db))["first"] is False  # back as it was


def test_overrides_are_not_personal_data():
    assert LESSON_OVERRIDES in COLLECTIONS
    assert all(t.collection != LESSON_OVERRIDES for t in R.TYPES.values())
    assert "Not personal data" in (O.__doc__ or "")


# ---------- Daily practice: Today's lesson ----------


async def _done(db, lesson: str, at: datetime, tries: int = 0):
    key = C.stored_id(lesson)  # saved as the server saves it (PR L6-SQL: catalog.STORED)
    db[LESSON_PROGRESS].docs[f"{UID}:{key}"] = {"_id": f"{UID}:{key}", "user_id": UID, "course": "sql",
                                                "lesson": key, "done_at": at, "tries": tries}  # fmt: skip
    db[LESSON_STEPS].docs[f"{UID}:{key}"] = F.all_parts_record(UID, lesson, at)  # SCF-3: every part really done


async def test_todays_lesson_only_for_students_in_a_course():
    db = FakeDB()
    assert await daily.today_lesson(db, UID, "2026-12-09") is None
    await _done(db, LIVE[0], ist("2026-12-07"))
    assert await daily.today_lesson(db, UID, "2026-12-09") == {"course": "sql", "id": LIVE[1], "done": False}
    # finished today: the same lesson all day, now done
    await _done(db, LIVE[1], ist("2026-12-09", 11))
    assert await daily.today_lesson(db, UID, "2026-12-09") == {"course": "sql", "id": LIVE[1], "done": True}
    assert (await daily.today_lesson(db, UID, "2026-12-10"))["id"] == LIVE[2]


async def test_todays_lesson_reads_the_strict_rule():
    """SCF-3: a SQL lesson with only an old record (parts not really done) is not finished: it is Today's lesson."""
    db = FakeDB()
    await _done(db, LIVE[0], ist("2026-12-07"))
    await _done(db, LIVE[1], ist("2026-12-07"))
    db[LESSON_STEPS].docs.pop(f"{UID}:{C.stored_id(LIVE[1])}")
    assert await daily.today_lesson(db, UID, "2026-12-09") == {"course": "sql", "id": LIVE[1], "done": False}
    db[LESSON_STEPS].docs.pop(f"{UID}:{C.stored_id(LIVE[0])}")
    assert await daily.today_lesson(db, UID, "2026-12-09") is None  # no lesson really finished: not in a course yet


async def test_todays_lesson_skips_hidden_lessons_and_ends_with_the_course():
    db = FakeDB()
    await _done(db, LIVE[0], ist("2026-12-07"))
    db[LESSON_OVERRIDES].docs[LIVE[1]] = {"_id": LIVE[1], "hidden": True, "text": {}}
    assert (await daily.today_lesson(db, UID, "2026-12-09"))["id"] == LIVE[2]
    for i, lid in enumerate(LIVE):
        await _done(db, lid, ist("2026-12-07") - timedelta(hours=i))
    assert await daily.today_lesson(db, UID, "2026-12-09") is None


# ---------- the coordinator's course summary ----------


def test_course_summary_hardest_lessons_need_three_students():
    per = {
        "u1": {"sql-1-1": 0, "sql-3-3": 4, "sql-3-4": 9},
        "u2": {"sql-1-1": 1, "sql-3-3": 6, "sql-3-4": 9},
        "u3": {"sql-1-1": 0, "sql-3-3": 2},
        "u4": {},
        "u5": {"sql-1-2": 7, "sql-1-3": 1},
    }
    s = PR.course_summary(per)
    assert s["students"] == 4 and s["avgLessons"] == 2.5
    assert s["hardest"] == [{"lesson": "sql-3-3", "students": 3, "avgTries": 4.0},
                            {"lesson": "sql-1-1", "students": 3, "avgTries": 0.3}]  # fmt: skip
    hid = PR.course_summary(per, hidden={"sql-3-3", "sql-1-2"})
    assert [h["lesson"] for h in hid["hardest"]] == ["sql-1-1"] and hid["students"] == 4
    assert PR.course_summary({}) == {"students": 0, "avgLessons": 0, "hardest": []}


def test_student_row_shows_lessons_finished():
    m = {"id": "m1", "name": "Fake Student", "roll": "1", "branch": "CSE", "group": "G"}
    row = PR.student_row(m, {}, {}, {}, "2026-12-09", 0, 4)
    assert row["lessons"] == 4 and PR.public_row(row)["lessons"] == 4
    assert "lessons" not in [k for k, _ in PR.CSV_FIELDS]  # the CSV columns are unchanged
