"""Mock company tests: the server's copy of the question bank (app/seek/mock/bank.json) matches the frontend content
it is built from (scripts/mock/build_bank.py), and keeps no hints or solutions. Runs with `pytest --noconftest`."""

import importlib.util
from pathlib import Path

import pytest

from app.seek.mock import engine as E

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "mock" / "build_bank.py"
CONTENT = ROOT / "frontend" / "src" / "content"


def _builder():
    spec = importlib.util.spec_from_file_location("mock_build_bank", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.skipif(not (SCRIPT.exists() and CONTENT.exists()), reason="needs the whole repository (frontend content)")
def test_bank_is_up_to_date_with_the_frontend_content():
    text = _builder().build(CONTENT)
    current = (Path(E.__file__).parent / "bank.json").read_text(encoding="utf-8")
    assert current == text, "bank.json is out of date: run python3 scripts/mock/build_bank.py"


def test_bank_has_every_question_and_problem_without_solutions():
    b = E.bank()
    assert len(b["questions"]) == 2300 and len(b["codingProblems"]) == 1000
    assert len(b["byId"]) == 2300 and len(b["problemById"]) == 1000
    for q in b["questions"]:
        assert set(q) <= {"id", "topic", "level", "text", "options", "answer", "passage", "data", "code"}
        assert ("code" in q) == (q["topic"] == "pseudocode")
        assert 0 <= q["answer"] < len(q["options"])
    assert {p["level"] for p in b["codingProblems"]} == {"easy", "medium", "hard"}
    assert len(b["codingTopics"]) == 20 and len(b["topics"]) == 21


def test_pseudocode_questions_show_their_code_but_never_the_answer():
    qid = next(q["id"] for q in E.bank()["questions"] if q["topic"] == "pseudocode")
    v = E.question_view(qid)
    assert v["code"] and "answer" not in v
