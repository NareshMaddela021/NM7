"""Hotfix 3 Dec: GET /api/jobs failed with "Sort exceeded memory limit of 33554432 bytes" (code 292). The search's
order now comes from an index, so the database never sorts the board in memory."""

import pytest
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import OperationFailure

from app.core.db import JOBS, ensure_indexes
from app.jobs import search as S
from app.jobs import searchtext as T
from tests.test_jobs_public import add as add_job

LIMIT = "internalQueryMaxBlockingSortMemoryUsageBytes"
DISK = "allowDiskUseByDefault"


@pytest.fixture
async def tiny_sort_memory(db):
    """The database's in-memory sort limit cut to 1 KB: the live failure, with a handful of jobs."""
    admin = db.client.admin
    old = await admin.command({"getParameter": 1, LIMIT: 1, DISK: 1})
    # and no spilling to disk, as on the free Atlas tier (a local server spills by default since 6.0)
    await admin.command({"setParameter": 1, LIMIT: 1024, DISK: False})
    try:
        yield
    finally:
        await admin.command({"setParameter": 1, LIMIT: old[LIMIT], DISK: old[DISK]})


async def _board(db, n=8):
    for i in range(n):
        await add_job(db, title=f"Python Developer {i}", description="Builds things. " * 200)


def _stages(plan):
    out = [plan.get("stage")]
    for k in ("inputStage", "queryPlan"):
        if k in plan:
            out += _stages(plan[k])
    for p in plan.get("inputStages", []):
        out += _stages(p)
    return out


async def test_the_sort_index_is_made_on_start(db):
    await ensure_indexes(db)
    info = await db[JOBS].index_information()
    assert info[S.SORT_INDEX]["key"] == [("status", ASCENDING), ("posted_at", DESCENDING), ("_id", ASCENDING)]


async def test_browsing_never_sorts_in_memory(db):
    await ensure_indexes(db)
    await _board(db)
    base = await S.base_query(db, S.clean_params({}))
    plan = await db[JOBS].find(base, S._BROWSE).sort(S.SORT).hint(S.SORT_INDEX).limit(S.CAP_ALL).explain()
    stages = _stages(plan["queryPlanner"]["winningPlan"])
    assert "SORT" not in stages and "IXSCAN" in stages


async def test_the_board_loads_past_the_memory_limit(db, tiny_sort_memory):
    await ensure_indexes(db)
    await _board(db)
    base = await S.base_query(db, S.clean_params({}))
    with pytest.raises(OperationFailure) as e:  # what production did: an in-memory sort of whole job documents
        await db[JOBS].find(base).sort(S.SORT).hint({"_id": 1}).to_list(None)
    assert e.value.code == S.SORT_TOO_BIG
    rows = await S._find(db, base, S.CAP_ALL, False)
    assert len(rows) == 8
    assert [r["posted_at"] for r in rows] == sorted((r["posted_at"] for r in rows), reverse=True)
    assert all("description" not in r for r in rows)  # the list fields only


async def test_a_search_with_words_falls_back_to_the_index(db, tiny_sort_memory):
    await ensure_indexes(db)
    await _board(db)
    base = await S.base_query(db, S.clean_params({}))
    q = {"$and": [base, S.builtin_query(T.parse_query("python"))]}
    rows = await S._find(db, q, S.CAP_WORDS, True)
    assert len(rows) == 8 and all("description" not in r for r in rows)


async def test_without_the_index_the_search_still_answers(db):
    await ensure_indexes(db)
    await _board(db, 3)
    await db[JOBS].drop_index(S.SORT_INDEX)
    try:
        base = await S.base_query(db, S.clean_params({}))
        assert len(await S._find(db, base, S.CAP_ALL, False)) == 3
    finally:
        await ensure_indexes(db)
