"""An in-memory stand-in for the MongoDB calls the contest code makes, so its flows run with `pytest --noconftest`
and no database (the Mongo API tests in test_contests_api.py cover the same against a real one in CI). Fake data
only."""

import asyncio
from copy import deepcopy
from types import SimpleNamespace
from typing import Any

from pymongo.errors import DuplicateKeyError


def get(doc: Any, path: str) -> Any:
    cur = doc
    for part in path.split("."):
        if isinstance(cur, list):
            cur = [x.get(part) if isinstance(x, dict) else None for x in cur]
            continue
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def put(doc: dict, path: str, value: Any) -> None:
    *head, last = path.split(".")
    for part in head:
        doc = doc.setdefault(part, {})
    doc[last] = value


def _cmp(have: Any, op: str, v: Any) -> bool:
    vals = have if isinstance(have, list) else [have]
    if op == "$ne":
        return all(x != v for x in vals) if isinstance(have, list) else have != v
    if op == "$nin":
        return have not in v
    if op == "$in":
        return any(x in v for x in vals)
    if op == "$exists":
        return (have is not None) == bool(v)
    ok = [x for x in vals if x is not None]
    if not ok:
        return False
    return any({"$gt": x > v, "$gte": x >= v, "$lt": x < v, "$lte": x <= v}[op] for x in ok)


def match(doc: dict, q: dict | None) -> bool:
    for k, want in (q or {}).items():
        if k == "$or":
            if not any(match(doc, s) for s in want):
                return False
            continue
        have = get(doc, k)
        if isinstance(want, dict) and want and all(o.startswith("$") for o in want):
            if not all(_cmp(have, o, v) for o, v in want.items()):
                return False
        elif isinstance(have, list) and not isinstance(want, list):
            if want not in have:
                return False
        elif have != want:
            return False
    return True


class Cursor:
    def __init__(self, docs: list[dict]):
        self.docs = docs

    def sort(self, key, direction: int = 1) -> "Cursor":
        keys = key if isinstance(key, list) else [(key, direction)]
        for k, d in reversed(keys):
            self.docs.sort(
                key=lambda x, k=k: (get(x, k) is None, get(x, k) if get(x, k) is not None else 0), reverse=d < 0
            )
        return self

    def limit(self, n: int) -> "Cursor":
        self.docs = self.docs[:n] if n else self.docs
        return self

    async def to_list(self, n=None):
        return deepcopy(self.docs)

    def __aiter__(self):
        async def gen():
            for d in self.docs:
                yield deepcopy(d)

        return gen()


class Coll:
    def __init__(self):
        self.docs: dict[Any, dict] = {}
        self.n = 0

    async def insert_one(self, doc: dict):
        await asyncio.sleep(0)
        if "_id" not in doc:
            self.n += 1
            doc["_id"] = f"auto{self.n:06d}"
        if doc["_id"] in self.docs:
            raise DuplicateKeyError("E11000 duplicate key")
        self.docs[doc["_id"]] = deepcopy(doc)
        return SimpleNamespace(inserted_id=doc["_id"])

    async def insert_many(self, docs):
        for d in docs:
            await self.insert_one(d)

    async def find_one(self, q=None, projection=None, sort=None):
        await asyncio.sleep(0)
        for d in self.docs.values():
            if match(d, q):
                return deepcopy(d)
        return None

    def find(self, q=None, projection=None) -> Cursor:
        return Cursor([deepcopy(d) for d in self.docs.values() if match(d, q)])

    async def count_documents(self, q=None, limit: int = 0) -> int:
        n = sum(1 for d in self.docs.values() if match(d, q))
        return min(n, limit) if limit else n

    async def distinct(self, key: str, q=None):
        return sorted({get(d, key) for d in self.docs.values() if match(d, q) and get(d, key) is not None})

    def _apply(self, doc: dict, upd: dict) -> None:
        for k, v in (upd.get("$set") or {}).items():
            put(doc, k, deepcopy(v))
        for k, v in (upd.get("$inc") or {}).items():
            put(doc, k, (get(doc, k) or 0) + v)
        for k, v in (upd.get("$max") or {}).items():
            cur = get(doc, k)
            put(doc, k, v if cur is None or v > cur else cur)
        for k in upd.get("$unset") or {}:
            doc.pop(k, None)

    async def update_one(self, q, upd, upsert: bool = False):
        await asyncio.sleep(0)
        doc = next((d for d in self.docs.values() if match(d, q)), None)
        if doc is None:
            if not upsert:
                return SimpleNamespace(matched_count=0, modified_count=0, upserted_id=None)
            if q.get("_id") in self.docs:
                raise DuplicateKeyError("E11000 duplicate key")
            doc = {k: v for k, v in q.items() if not isinstance(v, dict) and not k.startswith("$")}
            for k, v in (upd.get("$setOnInsert") or {}).items():
                put(doc, k, v)
            self._apply(doc, upd)
            self.docs[doc["_id"]] = doc
            return SimpleNamespace(matched_count=0, modified_count=0, upserted_id=doc["_id"])
        self._apply(doc, upd)
        return SimpleNamespace(matched_count=1, modified_count=1, upserted_id=None)

    async def update_many(self, q, upd):
        n = 0
        for d in self.docs.values():
            if match(d, q):
                self._apply(d, upd)
                n += 1
        return SimpleNamespace(matched_count=n, modified_count=n)

    async def find_one_and_update(self, q, upd, **kw):
        doc = next((d for d in self.docs.values() if match(d, q)), None)
        if doc is None:
            return None
        before = deepcopy(doc)
        self._apply(doc, upd)
        return before

    async def replace_one(self, q, new, upsert=False):
        self.docs[new["_id"]] = deepcopy(new)
        return SimpleNamespace(matched_count=1)

    async def delete_one(self, q):
        for k, d in list(self.docs.items()):
            if match(d, q):
                del self.docs[k]
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    async def delete_many(self, q):
        gone = [k for k, d in self.docs.items() if match(d, q)]
        for k in gone:
            del self.docs[k]
        return SimpleNamespace(deleted_count=len(gone))


class FakeDB:
    def __init__(self):
        self.colls: dict[str, Coll] = {}

    def __getitem__(self, name: str) -> Coll:
        return self.colls.setdefault(name, Coll())
