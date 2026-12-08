"""The permanent nm7 ID (PR U1), without a database (pytest --noconftest): the format, the IST year rollover, the
per-year counter under many sign-ups at once, the backfill (sign-up order, idempotent) and search normalisation."""

import asyncio
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from pymongo.errors import DuplicateKeyError

from app.auth import nm7id
from app.auth.nm7id import format_id, normalize, plan_backfill, year_of
from app.core.db import COUNTERS, RECRUITERS, USERS


def _match(doc: dict, q: dict) -> bool:
    for k, want in q.items():
        have = doc.get(k)
        if isinstance(want, dict):
            for op, v in want.items():
                if op == "$ne" and have == v:
                    return False
                if op == "$lt" and not (have is not None and have < v):
                    return False
        elif want is None:
            if have is not None:
                return False
        elif have != want:
            return False
    return True


class Cursor:
    def __init__(self, docs):
        self.docs = docs

    def __aiter__(self):
        async def gen():
            for d in self.docs:
                await asyncio.sleep(0)
                yield deepcopy(d)

        return gen()


class Coll:
    """Just the calls nm7id makes; every call yields first, so gathered calls really interleave. A unique index on
    nm7_id is enforced, as in the real collections."""

    def __init__(self):
        self.docs: dict[Any, dict] = {}

    def _unique(self, doc_id, field, value):
        if field == "nm7_id" and value and any(d.get("nm7_id") == value and k != doc_id for k, d in self.docs.items()):
            raise DuplicateKeyError("E11000 duplicate key nm7_id")

    async def insert_one(self, doc):
        await asyncio.sleep(0)
        if doc["_id"] in self.docs:
            raise DuplicateKeyError("E11000")
        self.docs[doc["_id"]] = deepcopy(doc)

    async def find_one(self, q, projection=None):
        await asyncio.sleep(0)
        return next((deepcopy(d) for d in self.docs.values() if _match(d, q)), None)

    def find(self, q=None, projection=None):
        return Cursor([d for d in self.docs.values() if _match(d, q or {})])

    async def update_one(self, q, upd, upsert=False):
        await asyncio.sleep(0)
        doc = next((d for d in self.docs.values() if _match(d, q)), None)
        if doc is None:
            return SimpleNamespace(modified_count=0, upserted_id=None)
        for k, v in (upd.get("$set") or {}).items():
            self._unique(doc["_id"], k, v)
            doc[k] = v
        return SimpleNamespace(modified_count=1, upserted_id=None)

    async def find_one_and_update(self, q, upd, upsert=False, return_document=None):
        await asyncio.sleep(0)
        doc = self.docs.get(q["_id"])
        if doc is None:
            doc = self.docs[q["_id"]] = {"_id": q["_id"]}
        for k, v in upd["$inc"].items():
            doc[k] = doc.get(k, 0) + v  # one step: atomic, like the database's $inc
        return deepcopy(doc)


class FakeDB:
    def __init__(self):
        self.colls: dict[str, Coll] = {}

    def __getitem__(self, name):
        return self.colls.setdefault(name, Coll())


IST_NEW_YEAR = datetime(2026, 12, 31, 18, 30, tzinfo=UTC)  # 1 Jan 2027, 00:00 in India


def test_format_six_digits_then_seven():
    assert format_id(2026, 1) == "NM7-26-000001"
    assert format_id(2026, 1234) == "NM7-26-001234"
    assert format_id(2026, 999_999) == "NM7-26-999999"
    assert format_id(2026, 1_000_000) == "NM7-26-1000000"
    assert format_id(2100, 5) == "NM7-00-000005"
    with pytest.raises(ValueError):
        format_id(2026, 0)


def test_year_is_the_ist_year():
    assert year_of(IST_NEW_YEAR - timedelta(seconds=1)) == 2026
    assert year_of(IST_NEW_YEAR) == 2027  # still 31 Dec in UTC, already the new year in India
    assert year_of(datetime(2026, 12, 31, 20, 0)) == 2027  # a stored time without a zone is UTC


@pytest.mark.parametrize(
    ("typed", "want"),
    [
        ("NM7-26-001234", "NM7-26-001234"),
        ("nm7-26-001234", "NM7-26-001234"),
        ("nm726001234", "NM7-26-001234"),
        (" Nm7 26 001234 ", "NM7-26-001234"),
        ("NM7_26.001234", "NM7-26-001234"),
        ("nm7-26-1000000", "NM7-26-1000000"),
        ("NM7-26-0012345", None),  # 7 digits only exist past 999,999
        ("NM7-26-000000", None),
        ("NM7-26-12345", None),
        ("NM8-26-001234", None),
        ("sai@example.com", None),
        ("", None),
        (None, None),
    ],
)
def test_search_normalisation(typed, want):
    assert normalize(typed) == want


async def test_counter_under_many_signups_at_once():
    db = FakeDB()
    t = datetime(2026, 6, 1, tzinfo=UTC)
    for i in range(300):
        await db[USERS].insert_one({"_id": f"u{i}", "created_at": t, "nm7_id": None})
    got = await asyncio.gather(*(nm7id.assign(db, f"u{i}") for i in range(300)))
    assert len(set(got)) == 300 and None not in got
    assert sorted(got) == [format_id(2026, n) for n in range(1, 301)]
    assert db[COUNTERS].docs["nm7_id:2026"]["value"] == 300


async def test_assign_never_changes_an_id_and_years_count_apart():
    db = FakeDB()
    await db[USERS].insert_one({"_id": "a", "created_at": IST_NEW_YEAR - timedelta(minutes=1)})
    await db[USERS].insert_one({"_id": "b", "created_at": IST_NEW_YEAR})
    await db[RECRUITERS].insert_one({"_id": "r", "created_at": IST_NEW_YEAR})
    assert await nm7id.assign(db, "a") == "NM7-26-000001"
    assert await nm7id.assign(db, "b") == "NM7-27-000001"
    assert await nm7id.assign(db, "r", RECRUITERS) == "NM7-27-000002"  # one sequence for every account type
    assert await nm7id.assign(db, "a") == "NM7-26-000001"  # asked again: the same ID, no number used
    assert db[COUNTERS].docs["nm7_id:2026"]["value"] == 1


async def test_assign_failure_is_logged_not_raised(caplog):
    class Broken(FakeDB):
        def __getitem__(self, name):
            raise RuntimeError("database down")

    assert await nm7id.assign(Broken(), "x") is None
    assert "nm7 ID not assigned" in caplog.text


async def test_parallel_assign_for_one_account_gives_one_id():
    db = FakeDB()
    await db[USERS].insert_one({"_id": "a", "created_at": datetime(2026, 3, 1, tzinfo=UTC)})
    got = await asyncio.gather(*(nm7id.assign(db, "a") for _ in range(10)))
    assert len(set(got)) == 1  # numbers taken by the losers stay unused: never reused, never two IDs


def test_backfill_plan_is_sign_up_order_by_year():
    t = datetime(2025, 5, 1, tzinfo=UTC)
    rows = [
        {"_id": "late", "created_at": t + timedelta(days=300)},  # 2026 in IST
        {"_id": "b", "created_at": t},
        {"_id": "a", "created_at": t},  # same instant: then by id
        {"_id": "has", "created_at": t - timedelta(days=1), "nm7_id": "NM7-25-000009"},
        {"_id": "r1", "created_at": t + timedelta(days=1), "_coll": RECRUITERS},
    ]
    plan = plan_backfill(rows)
    assert plan == {2025: [(USERS, "a"), (USERS, "b"), (RECRUITERS, "r1")], 2026: [(USERS, "late")]}


async def test_backfill_numbers_in_order_and_is_idempotent():
    db = FakeDB()
    t = datetime(2024, 1, 10, tzinfo=UTC)
    for i, d in enumerate([5, 1, 3]):
        await db[USERS].insert_one({"_id": f"u{i}", "created_at": t + timedelta(days=d)})
    await db[USERS].insert_one({"_id": "kept", "created_at": t, "nm7_id": "NM7-24-000777"})
    await db[USERS].insert_one({"_id": "demo", "created_at": t, "demo": True})
    await db[USERS].insert_one({"_id": "gone", "created_at": t, "deleted_at": t})
    await db[RECRUITERS].insert_one({"_id": "rec", "created_at": t + timedelta(days=2)})
    await db[USERS].insert_one({"_id": "new", "created_at": datetime(2025, 2, 1, tzinfo=UTC)})

    dry = await nm7id.backfill(db, apply=False)
    assert dry == {"accounts": 5, "assigned": 0, "years": {"2024": 4, "2025": 1}}
    assert all(not d.get("nm7_id") for k, d in db[USERS].docs.items() if k != "kept")

    st = await nm7id.backfill(db, apply=True)
    assert st["assigned"] == 5
    ids = {k: d.get("nm7_id") for k, d in {**db[USERS].docs, **db[RECRUITERS].docs}.items()}
    assert ids["u1"] == "NM7-24-000001" and ids["rec"] == "NM7-24-000002"
    assert ids["u2"] == "NM7-24-000003" and ids["u0"] == "NM7-24-000004"
    assert ids["new"] == "NM7-25-000001" and ids["kept"] == "NM7-24-000777"
    assert ids["demo"] is None and ids["gone"] is None

    again = await nm7id.backfill(db, apply=True)
    assert again["assigned"] == 0 and again["accounts"] == 0
    assert {k: d.get("nm7_id") for k, d in db[USERS].docs.items()} == {k: ids[k] for k in db[USERS].docs}


async def test_backfill_and_signups_never_collide():
    db = FakeDB()
    t = datetime(2026, 2, 1, tzinfo=UTC)
    for i in range(50):
        await db[USERS].insert_one({"_id": f"old{i}", "created_at": t})
    for i in range(20):
        await db[USERS].insert_one({"_id": f"new{i}", "created_at": t + timedelta(days=200)})
    await asyncio.gather(nm7id.backfill(db, apply=True), *(nm7id.assign(db, f"new{i}") for i in range(20)))
    got = [d["nm7_id"] for d in db[USERS].docs.values()]
    assert len(got) == 70 and len(set(got)) == 70


async def test_migration_runs_once():
    db = FakeDB()
    await db[USERS].insert_one({"_id": "u", "created_at": datetime(2026, 1, 5, tzinfo=UTC)})
    assert await nm7id.run_migration(db) is True
    assert db[USERS].docs["u"]["nm7_id"] == "NM7-26-000001"
    assert await nm7id.run_migration(db) is False  # the marker is there and done
