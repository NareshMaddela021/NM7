"""nm7 Practice, Excel (Courses E1) with no database (runs with `pytest --noconftest`): saving a check of an Excel task,
solving it once, an unknown task id refused, an Excel lesson done only once one of its 3 tasks is solved (excel_tasks,
not coding_progress), progress x of 49, and the DPDP lines (retention, erase, Download my data, the privacy page).
Fake people only."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import CODING_PROGRESS, COLLECTIONS, EXCEL_TASKS, LESSON_PROGRESS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import excel as X
from app.lessons import router as L
from app.social import rules as social_rules
from app.trust import retention as R
from tests.points_fakedb import FakeDB

UID = "u-fake-excel"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]


async def test_a_check_is_saved_and_a_task_is_solved_once():
    db = FakeDB()
    r = await X.check("excel-e22", X.TryIn(formula="=B2*F1", passed=False), AUTH, db)
    assert r == {"solved": False, "first": False}
    r = await X.check("excel-e22", X.TryIn(formula="=B2*$F$1", passed=True), AUTH, db)
    assert r == {"solved": True, "first": True}
    r = await X.check("excel-e22", X.TryIn(formula="=B2*F$1", passed=True), AUTH, db)
    assert r == {"solved": True, "first": False}
    doc = db[EXCEL_TASKS].docs[f"{UID}:excel-e22"]
    assert doc["tries"] == 3 and doc["solved"] is True and doc["formula"] == "=B2*F$1" and doc["user_id"] == UID
    mine = await X.mine(AUTH, db)
    assert mine["tasks"]["excel-e22"]["solved"] is True and mine["tasks"]["excel-e22"]["tries"] == 3


async def test_an_unknown_task_is_refused_and_a_long_formula_is_not_accepted():
    with pytest.raises(ApiError) as e:
        await X.check("sql-joins-e1", X.TryIn(), AUTH, FakeDB())
    assert e.value.status == 404
    with pytest.raises(ValueError):
        X.TryIn(formula="=" + "A1+" * 300)


async def test_an_excel_lesson_needs_one_of_its_tasks_solved_and_counts_x_of_49():
    db = FakeDB()
    assert C.course_of("excel-2-3") == "excel"
    with pytest.raises(ApiError) as e:
        await L.finish("excel-2-3", L.DoneIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "practice_first"
    # a coding_progress solve with the same id does not count for an Excel lesson
    pid = C.PRACTICE["excel-2-3"][0]
    db[CODING_PROGRESS].docs[f"{UID}:{pid}"] = {"_id": f"{UID}:{pid}", "user_id": UID, "pid": pid, "solved": True}
    with pytest.raises(ApiError):
        await L.finish("excel-2-3", L.DoneIn(), AUTH, db)
    await X.check(C.PRACTICE["excel-2-3"][1], X.TryIn(formula="=B2*$G$1", passed=False), AUTH, db)
    with pytest.raises(ApiError):
        await L.finish("excel-2-3", L.DoneIn(), AUTH, db)
    await X.check(C.PRACTICE["excel-2-3"][2], X.TryIn(formula="=B2*$F$1", passed=True), AUTH, db)
    r = await L.finish("excel-2-3", L.DoneIn(tries=2), AUTH, db)
    assert r["first"] is True and r["points"] == 5
    # PR EXCEL-L: the course now plans 71 lessons (49 live); progress counts of the planned total
    # (the new lessons of chapters 12 to 18 go live as they are written)
    assert r["courses"]["excel"]["total"] == 71 and r["courses"]["excel"]["live"] == len(C.LESSONS["excel"]) >= 51
    assert r["courses"]["excel"]["done"] == 1
    assert r["courses"]["excel"]["finished"] is False
    assert db[LESSON_PROGRESS].docs[f"{UID}:excel-2-3"]["course"] == "excel"
    assert C.certificate("excel", {}, {})["earned"] is False
    assert social_rules.COURSE_TITLES["excel"] == "Excel for data analysts"


def test_the_practice_tasks_of_excel_lessons_are_real_tasks():
    import json

    tasks = ROOT / "frontend" / "src" / "content" / "excel" / "tasks"
    ids = {t["id"] for f in tasks.glob("*.json") for t in json.loads(f.read_text(encoding="utf-8"))["tasks"]}
    for lid in C.CERT_LESSONS["excel"]:  # the 49 lessons of the first course (a new lesson has only course tasks)
        assert set(C.PRACTICE[lid]) <= ids, lid
        assert all(X.TASK.match(t) for t in C.PRACTICE[lid])


def test_dpdp_retention_erase_and_export():
    dt = R.TYPES["excel_tasks"]
    assert dt.collection == EXCEL_TASKS and dt.days == 1095 and dt.field == "updated_at"
    assert EXCEL_TASKS in COLLECTIONS
    app = ROOT / "backend" / "app"
    assert "EXCEL_TASKS" in (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "excelTasks" in (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    assert "lessons_excel.me" in (app / "main.py").read_text(encoding="utf-8")
    legal = (ROOT / "frontend" / "src" / "pages" / "legal" / "Legal.jsx").read_text(encoding="utf-8")
    assert "Excel practice (your last formula" in legal
