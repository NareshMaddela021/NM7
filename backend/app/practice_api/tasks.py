"""nm7 practice API: the API practice bank's checks (the server side). The words of each task (title, what to do, the
hint) are frontend data (frontend/src/content/courses/web/practice/<level>.json); the check and a right and a wrong
request per task are here only (tasks/<level>.json: easy from W1, medium and hard added later), so the server decides
when a task is solved. tests/test_practice_api.py runs every task's right request against a fresh sandbox (it must
pass) and its wrong one (it must fail), and compares the ids with the frontend files."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

DIR = Path(__file__).with_name("tasks")


@lru_cache(maxsize=1)
def bank() -> dict[str, dict[str, Any]]:
    """task id -> {level, check, solution, wrong} from every tasks/<level>.json."""
    out: dict[str, dict[str, Any]] = {}
    for p in sorted(DIR.glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        for tid, t in data["tasks"].items():
            assert tid not in out, tid
            out[tid] = {**t, "level": data["level"]}
    return out


def task(tid: str) -> dict[str, Any] | None:
    return bank().get(tid)
