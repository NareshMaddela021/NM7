"""The first Weekly Coding Contest's problems (data/first_contest.json, server-side only; never in frontend/src).

4 original problems written for contests (not from the practice bank): Easy 3, Medium 4, Medium 5, Hard 7 points, each
with a statement, 2 sample and 5 to 8 hidden tests (stdin / stdout), reference solutions in Python, JavaScript, Java
and C++, and an explanation shown after the contest. tests/test_contest_seed.py runs every reference against every test
(the repo's way of checking practice content); the problems are stored marked validated by "seed", and Admin can press
Validate to run them through the chosen code sandbox again before publishing.
"""

import json
from functools import cache
from pathlib import Path
from typing import Any

FILE = Path(__file__).parent / "data" / "first_contest.json"


@cache
def _load() -> list[dict[str, Any]]:
    return json.loads(FILE.read_text(encoding="utf-8"))["problems"]


def problems() -> list[dict[str, Any]]:
    """Fresh copies of the seed problems."""
    return json.loads(json.dumps(_load()))
