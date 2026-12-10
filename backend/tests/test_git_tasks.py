"""nm7 Practice, Git (Courses G1) with no database (runs with `pytest --noconftest`): saving a try of a Git task,
solving it once, an unknown task id refused, a Git lesson done only once one of its 3 tasks is solved (git_tasks, not
coding_progress), progress x of 32, the practice tasks are real tasks, and the DPDP lines (retention, erase, Download
my data, the privacy page). Fake people only."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.db import CODING_PROGRESS, COLLECTIONS, GIT_TASKS, LESSON_PROGRESS
from app.core.errors import ApiError
from app.lessons import catalog as C
from app.lessons import gittasks as G
from app.lessons import router as L
from app.social import rules as social_rules
from app.trust import retention as R
from tests.points_fakedb import FakeDB

UID = "u-fake-git"
AUTH = SimpleNamespace(user=SimpleNamespace(id=UID))
ROOT = Path(__file__).resolve().parents[2]
LESSON = C.LESSONS["git"][0]


async def test_a_try_is_saved_and_a_task_is_solved_once():
    db = FakeDB()
    r = await G.check("git-e19", G.TryIn(commands="git commit -am x", passed=False), AUTH, db)
    assert r == {"solved": False, "first": False}
    r = await G.check("git-e19", G.TryIn(commands="git switch -c skills\ngit commit -am x", passed=True), AUTH, db)
    assert r == {"solved": True, "first": True}
    r = await G.check("git-e19", G.TryIn(commands="git status", passed=True), AUTH, db)
    assert r == {"solved": True, "first": False}
    doc = db[GIT_TASKS].docs[f"{UID}:git-e19"]
    assert doc["tries"] == 3 and doc["solved"] is True and doc["commands"] == "git status" and doc["user_id"] == UID
    mine = await G.mine(AUTH, db)
    assert mine["tasks"]["git-e19"]["solved"] is True and mine["tasks"]["git-e19"]["tries"] == 3


async def test_an_unknown_task_is_refused_and_long_commands_are_not_accepted():
    with pytest.raises(ApiError) as e:
        await G.check("excel-e1", G.TryIn(), AUTH, FakeDB())
    assert e.value.status == 404
    with pytest.raises(ValueError):
        G.TryIn(commands="git status\n" * 300)


async def test_a_git_lesson_needs_one_of_its_tasks_solved_and_counts_x_of_32():
    db = FakeDB()
    assert C.course_of(LESSON) == "git"
    with pytest.raises(ApiError) as e:
        await L.finish(LESSON, L.DoneIn(), AUTH, db)
    assert e.value.status == 409 and e.value.code == "practice_first"
    pid = C.PRACTICE[LESSON][0]
    db[CODING_PROGRESS].docs[f"{UID}:{pid}"] = {"_id": f"{UID}:{pid}", "user_id": UID, "pid": pid, "solved": True}
    with pytest.raises(ApiError):
        await L.finish(LESSON, L.DoneIn(), AUTH, db)  # a solve in the wrong place does not count
    await G.check(C.PRACTICE[LESSON][1], G.TryIn(passed=False), AUTH, db)
    with pytest.raises(ApiError):
        await L.finish(LESSON, L.DoneIn(), AUTH, db)
    await G.check(C.PRACTICE[LESSON][2], G.TryIn(commands="git reset --soft HEAD~1", passed=True), AUTH, db)
    r = await L.finish(LESSON, L.DoneIn(tries=4), AUTH, db)
    assert r["first"] is True and r["points"] == 5
    assert (
        r["courses"]["git"]["total"] == 32
        and r["courses"]["git"]["done"] == 1
        and r["courses"]["git"]["finished"] is False
    )
    assert db[LESSON_PROGRESS].docs[f"{UID}:{LESSON}"]["course"] == "git"
    again = await L.finish(LESSON, L.DoneIn(), AUTH, db)
    assert again["first"] is False and again["points"] == 0
    assert C.certificate("git", {}, {})["earned"] is False
    assert social_rules.COURSE_TITLES["git"] == "Git and GitHub basics"


def test_the_practice_tasks_of_git_lessons_are_real_tasks():
    tasks = ROOT / "frontend" / "src" / "content" / "git" / "tasks"
    ids = {t["id"] for f in tasks.glob("*.json") for t in json.loads(f.read_text(encoding="utf-8"))["tasks"]}
    for lid in C.LESSONS["git"]:
        assert set(C.PRACTICE[lid]) <= ids, lid
        assert all(G.TASK.match(t) for t in C.PRACTICE[lid])
        lesson = json.loads(
            (ROOT / "frontend" / "src" / "content" / "courses" / "git" / "lessons" / f"{lid}.json").read_text("utf-8")
        )
        assert lesson["scene"] == "git"


def test_dpdp_retention_erase_and_export():
    dt = R.TYPES["git_tasks"]
    assert dt.collection == GIT_TASKS and dt.days == 1095 and dt.field == "updated_at"
    assert GIT_TASKS in COLLECTIONS
    app = ROOT / "backend" / "app"
    assert "GIT_TASKS" in (app / "me" / "erase.py").read_text(encoding="utf-8")
    assert "gitTasks" in (app / "hire" / "vetting" / "trust.py").read_text(encoding="utf-8")
    assert "lessons_git.me" in (app / "main.py").read_text(encoding="utf-8")
    legal = (ROOT / "frontend" / "src" / "pages" / "legal" / "Legal.jsx").read_text(encoding="utf-8")
    assert "Git practice (the commands you last typed" in legal
