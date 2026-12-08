"""The first contest's seed (app/contests/data/first_contest.json): 4 original problems (Easy 3, Medium 4, Medium 5,
Hard 7), each passing the coding source's checks, not taken from the practice bank, and every reference solution (Python,
JavaScript, Java, C++) giving the expected output on every sample and hidden test. The programs run here, in the test
only, the way the repo's practice content scripts verify solutions (scripts/coding); on the live site the publish gate
runs them through the code sandbox instead. Languages whose compiler is missing on this machine are skipped (CI has
them). Runs with `pytest --noconftest`."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from app.contests import seed
from app.contests import sources as SR
from app.trust.code.providers import same_output

ROOT = Path(__file__).resolve().parents[2]
P = seed.problems()


def test_four_original_problems_with_the_agreed_points():
    assert [(p["level"], p["points"]) for p in P] == [("easy", 3), ("medium", 4), ("medium", 5), ("hard", 7)]
    for p in P:
        assert SR.get("coding").check(p) == [], p["title"]
        assert set(p["reference"]) == {"python", "javascript", "java", "cpp"}
        assert len(p["samples"]) == 2 and len(p["hidden"]) >= 5
        assert all(len(t["stdin"]) <= SR.MAX_IO for t in p["samples"] + p["hidden"])


def test_not_from_the_practice_bank_and_not_in_the_frontend():
    titles = {p["title"].casefold() for p in P}
    bank: set[str] = set()
    for f in (ROOT / "frontend/src/content").rglob("*.json"):
        text = f.read_text(encoding="utf-8")
        for t in titles:
            assert t not in text.casefold(), f"{t} appears in {f}"
        bank.add(f.name)
    assert bank  # the practice content was there to compare with
    for p in P:  # no statement text in the frontend bundle sources either
        snippet = p["statement"][:60]
        for f in (ROOT / "frontend/src").rglob("*.js*"):
            assert snippet not in f.read_text(encoding="utf-8", errors="ignore"), f


def _run(cmd: list[str], stdin: str, cwd: str) -> str:
    r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=60, cwd=cwd)
    assert r.returncode == 0, r.stderr[:500]
    return r.stdout


def _runner(lang: str, code: str, tmp: str):
    d = Path(tmp)
    if lang == "python":
        (d / "main.py").write_text(code)
        return [sys.executable, "-I", "main.py"]
    if lang == "javascript":
        if not shutil.which("node"):
            pytest.skip("node is not installed here")
        (d / "main.js").write_text(code)
        return ["node", "main.js"]
    if lang == "java":
        if not (shutil.which("javac") and shutil.which("java")):
            pytest.skip("java is not installed here")
        (d / "Main.java").write_text(code)
        subprocess.run(["javac", "Main.java"], cwd=tmp, check=True, capture_output=True, timeout=120)
        return ["java", "-Xss64m", "Main"]
    if not shutil.which("g++"):
        pytest.skip("g++ is not installed here")
    (d / "main.cpp").write_text(code)
    subprocess.run(["g++", "-O2", "-o", "main", "main.cpp"], cwd=tmp, check=True, capture_output=True, timeout=120)
    return ["./main"]


@pytest.mark.parametrize("lang", ["python", "javascript", "java", "cpp"])
@pytest.mark.parametrize("key", [p["key"] for p in P])
def test_every_reference_passes_every_test(key, lang):
    p = next(x for x in P if x["key"] == key)
    with tempfile.TemporaryDirectory() as tmp:
        cmd = _runner(lang, p["reference"][lang], tmp)
        for i, t in enumerate(p["samples"] + p["hidden"]):
            got = _run(cmd, t["stdin"], tmp)
            assert same_output(got, t["expected"]), f"{key} {lang} test {i}: {got[:80]!r} != {t['expected'][:80]!r}"


def test_the_seed_file_is_server_side_only():
    f = Path(seed.__file__).parent / "data" / "first_contest.json"
    assert f.exists() and "frontend" not in str(f)
    assert json.loads(f.read_text())["problems"]
