"""Contest problems never live in the repository (it is public): the importer reads only a file the admin keeps outside
it, checks every problem, and stores them on a draft contest not validated; the Admin upload route does the same
checks in memory. A guard keeps problem files out of app/contests. Small fake problems only (tests/contest_problems.py).
Runs with `pytest --noconftest`."""

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.contests import importer as IM
from app.contests.router import read_upload
from app.core.db import CONTEST_PROBLEMS, CONTESTS
from tests.contest_fakedb import FakeDB
from tests.contest_problems import fake_problem, fake_problems

CONTESTS_DIR = Path(IM.__file__).resolve().parent
T = datetime(2026, 12, 10, tzinfo=UTC)


def run(coro):
    return asyncio.run(coro)


def write(path: Path, problems) -> Path:
    path.write_text(json.dumps({"problems": problems}), encoding="utf-8")
    return path


def db_with(status="draft", cid="c1"):
    db = FakeDB()
    run(db[CONTESTS].insert_one({"_id": cid, "kind": "coding", "status": status}))
    return db


def test_tmp_path_is_outside_the_repo(tmp_path):
    assert not IM.inside_repo(tmp_path)  # else the next tests would prove nothing


def test_a_file_inside_the_repo_is_refused(tmp_path):
    with pytest.raises(IM.ImportRefused, match="outside the repository"):
        IM.read_file(IM.REPO / "backend" / "problems.json")  # refused before it is even read
    # any repo root counts: the same file is refused when its folder is the repo
    f = write(tmp_path / "p.json", fake_problems(1))
    with pytest.raises(IM.ImportRefused, match="outside the repository"):
        IM.read_file(f, repo=tmp_path)
    with pytest.raises(IM.ImportRefused, match="outside the repository"):
        IM.read_file(tmp_path / "sub" / ".." / "p.json", repo=tmp_path)


def test_a_file_outside_the_repo_is_read(tmp_path):
    f = write(tmp_path / "p.json", fake_problems(2))
    got = IM.read_file(f)
    assert [p["key"] for p in got] == ["a", "b"] and got[0]["title"] == "Fake problem A"


def test_bad_problems_list_every_issue(tmp_path):
    no_title = {**fake_problem("a"), "title": ""}
    few_hidden = {**fake_problem("b"), "hidden": []}
    dup = fake_problem("b")
    bad_source = {**fake_problem("c"), "source": "nope"}
    problems = [no_title, few_hidden, dup, bad_source, "not a problem"]
    with pytest.raises(IM.ImportRefused) as e:
        IM.read_file(write(tmp_path / "bad.json", problems))
    msg = str(e.value)
    assert "Problem 1 (a): A title" in msg
    assert "Problem 2 (b): Add 3 to" in msg
    assert "Problem 3: needs a unique key" in msg
    assert "Problem 4: unknown source 'nope'" in msg
    assert "Problem 5: not an object" in msg
    with pytest.raises(IM.ImportRefused) as e2:  # the Admin upload route: the same checks, in memory
        read_upload({"problems": problems})
    assert str(e2.value) == msg
    for empty in ({}, {"problems": []}, [], "x"):
        with pytest.raises(IM.ImportRefused, match="at least one problem"):
            read_upload(empty)
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(IM.ImportRefused, match="Could not read"):
        IM.read_file(tmp_path / "broken.json")
    assert read_upload({"problems": fake_problems(4)})[3]["points"] == 7


@pytest.mark.parametrize("status", ["published", "finalising", "final"])
def test_a_non_draft_contest_is_refused(status):
    db = db_with(status)
    with pytest.raises(IM.ImportRefused, match="draft"):
        run(IM.import_problems(db, "c1", fake_problems(1), at=T))
    assert run(db[CONTEST_PROBLEMS].count_documents({})) == 0
    with pytest.raises(IM.ImportRefused, match="No contest"):
        run(IM.import_problems(db, "missing", fake_problems(1), at=T))


def test_problems_are_stored_not_validated():
    db = db_with()
    assert run(IM.import_problems(db, "c1", fake_problems(3), at=T)) == {"added": 3, "replaced": 0, "kept": 0}
    docs = sorted(run(db[CONTEST_PROBLEMS].find({"contest_id": "c1"}).to_list()), key=lambda d: d["order"])
    assert [d["_id"] for d in docs] == ["c1:a", "c1:b", "c1:c"] and [d["order"] for d in docs] == [0, 1, 2]
    assert all(d["validated"] is None and d["imported"] and d["source"] == "coding" for d in docs)
    assert "key" not in docs[0] and docs[0]["hidden"] == fake_problem("a")["hidden"]


def test_keep_or_replace_problems_with_the_same_key():
    db = db_with()
    run(IM.import_problems(db, "c1", fake_problems(2), at=T))
    changed = [{**fake_problem("a"), "title": "Fake problem A, edited"}, fake_problem("c")]
    assert run(IM.import_problems(db, "c1", changed, at=T)) == {"added": 1, "replaced": 0, "kept": 1}
    a = run(db[CONTEST_PROBLEMS].find_one({"_id": "c1:a"}))
    assert a["title"] == "Fake problem A"
    assert run(db[CONTEST_PROBLEMS].find_one({"_id": "c1:c"}))["order"] >= 2  # after the earlier problems
    run(db[CONTEST_PROBLEMS].update_one({"_id": "c1:a"}, {"$set": {"validated": {"ok": True}}}))
    assert run(IM.import_problems(db, "c1", changed[:1], replace=True, at=T)) == {"added": 0, "replaced": 1, "kept": 0}
    a = run(db[CONTEST_PROBLEMS].find_one({"_id": "c1:a"}))
    assert a["title"] == "Fake problem A, edited" and a["order"] == 0 and a["validated"] is None


def test_no_contest_problem_files_in_the_repo():
    """Contest statements, hidden tests and solutions live only in the database, never under app/contests."""
    assert not (CONTESTS_DIR / "data").exists()
    assert not list(CONTESTS_DIR.rglob("*.json"))
    for f in CONTESTS_DIR.rglob("*.py"):
        text = f.read_text(encoding="utf-8")
        assert '"hidden": [{' not in text and "'hidden': [{" not in text, f
