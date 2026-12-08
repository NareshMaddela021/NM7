"""Written English: the essay topics (topics.json): 100 original topics in the style of campus written-English tests,
ten in each of ten themes, each with a short prompt. Kept apart from the multiple-choice bank (mock/bank.json): the
practice pages and the mock tests' essay sections both read them from here."""

import json
from functools import cache
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


@cache
def data() -> dict[str, Any]:
    return json.loads((HERE / "topics.json").read_text(encoding="utf-8"))


def topics() -> list[dict[str, Any]]:
    return data()["topics"]


def themes() -> list[dict[str, Any]]:
    return data()["themes"]


@cache
def _by_id() -> dict[str, dict[str, Any]]:
    return {t["id"]: t for t in topics()}


def topic_by_id(tid: str) -> dict[str, Any] | None:
    return _by_id().get(tid)
