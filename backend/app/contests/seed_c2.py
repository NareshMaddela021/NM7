"""The first Aptitude Sprint and the first SQL Challenge (contest PR C2), stored on the server only.

  seed/aptitude_sprint_1.json   30 original questions (not from the aptitude practice bank)
  seed/sql_challenge_1.json     4 original SQL problems, each with its schema, sample and hidden datasets, a reference
                                query and the rows it returns on every dataset (checked again by the publish gate)

ensure(db, at) adds each contest once (by its id, "kind-IST day", the id the weekly automation uses too), on its
planned day, or on the next slot of its kind when that day has already gone by. A contest is published only when
every problem passes its source's publish gate (validate); otherwise it stays a draft for Admin. Nothing is changed
once it exists, so Admin's edits are never undone by a restart.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.contests import kinds as K
from app.contests import sources as SR
from app.contests import sprint as SP
from app.contests import sqlchallenge as SQ
from app.contests.schedule import ist_day, utc
from app.core.db import CONTEST_PROBLEMS, CONTESTS
from app.core.time import now

HERE = Path(__file__).resolve().parent / "seed"
FILES = {"aptitude": "aptitude_sprint_1.json", "sql": "sql_challenge_1.json"}
_ = (SP, SQ)  # the kinds and sources register on import


def load(kind: str) -> dict[str, Any]:
    return json.loads((HERE / FILES[kind]).read_text(encoding="utf-8"))


def docs(kind: str, at: datetime) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """(contest, problems) for the seed of this kind, on its planned day or the next slot after `at`."""
    data = load(kind)
    k = K.get(kind)
    assert k.schedule is not None
    start, end = k.schedule.at(data["day"])
    if end <= utc(at):
        start, end = k.schedule.next_start(at)
    cid = f"{kind}-{ist_day(start)}"
    items = data["questions"] if kind == "aptitude" else data["problems"]
    problems = []
    for i, x in enumerate(items):
        p = {**x, "_id": f"{cid}-{i + 1:02d}", "contest_id": cid, "order": i, "source": k.source}
        if kind == "aptitude":
            p["points"] = SP.RIGHT
        problems.append(p)
    contest = {
        "_id": cid,
        "kind": kind,
        "title": k.title_for(ist_day(start)),
        "start_at": start,
        "end_at": end,
        "status": "published",
        "problems": [p["_id"] for p in problems],
        "scoring": k.scoring,
        "created_by": "seed",
        "created_at": utc(at),
    }
    return contest, problems


async def gate(problems: list[dict[str, Any]]) -> list[str]:
    """Problems that fail their source's publish gate (empty when all pass)."""
    bad = []
    for p in problems:
        r = await SR.get(p["source"]).validate(p, None)
        if not r.get("ok"):
            bad.append(p["_id"])
    return bad


async def ensure(db: Any, at: datetime | None = None) -> list[str]:
    """Adds the C2 seed contests that aren't there yet; returns the ids added."""
    at = at or now()
    added = []
    for kind in FILES:
        contest, problems = docs(kind, at)
        if await db[CONTESTS].find_one({"_id": contest["_id"]}, {"_id": 1}):
            continue
        bad = await gate(problems)
        for p in problems:
            p["validated"] = p["_id"] not in bad
            await db[CONTEST_PROBLEMS].update_one({"_id": p["_id"]}, {"$setOnInsert": p}, upsert=True)
        if bad:
            contest["status"] = "draft"
        r = await db[CONTESTS].update_one({"_id": contest["_id"]}, {"$setOnInsert": contest}, upsert=True)
        if r.upserted_id is not None:
            added.append(contest["_id"])
    return added
