"""A tiny in-memory stand-in for the few MongoDB calls the points ledger makes, so its rules (no double award, the
atomic daily cap, the backfill) run with `pytest --noconftest` and no database. Every call yields to the event loop
first, so awards sent with asyncio.gather really interleave between the read and the write of the cap."""

import asyncio
from copy import deepcopy
from types import SimpleNamespace
from typing import Any

from pymongo.errors import DuplicateKeyError


def _get(doc: dict, path: str) -> Any:
    cur: Any = doc
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _set(doc: dict, path: str, value: Any) -> None:
    *head, last = path.split(".")
    for part in head:
        doc = doc.setdefault(part, {})
    doc[last] = value


def _match(doc: dict, q: dict) -> bool:
    for k, want in q.items():
        if k == "$or":
            if not any(_match(doc, sub) for sub in want):
                return False
            continue
        have = _get(doc, k)
        if isinstance(want, dict) and any(op.startswith("$") for op in want):
            for op, v in want.items():
                if op == "$in" and have not in v:
                    return False
                if op == "$gte" and (have is None or have < v):
                    return False
                if op == "$lte" and (have is None or have > v):
                    return False
                if op == "$lt" and (have is None or have >= v):
                    return False
                if op == "$exists" and (_get(doc, k) is not None) != bool(v):
                    return False
        elif have != want:
            return False
    return True


class Cursor:
    def __init__(self, docs: list[dict]):
        self.docs = docs

    def sort(self, key: str, direction: int = 1) -> "Cursor":
        self.docs.sort(key=lambda d: _get(d, key), reverse=direction < 0)
        return self

    def limit(self, n: int) -> "Cursor":
        self.docs = self.docs[:n]
        return self

    def __aiter__(self):
        async def gen():
            for d in self.docs:
                yield deepcopy(d)

        return gen()


class Coll:
    def __init__(self):
        self.docs: dict[Any, dict] = {}

    async def insert_one(self, doc: dict):
        await asyncio.sleep(0)
        if doc["_id"] in self.docs:
            raise DuplicateKeyError("E11000 duplicate key")
        self.docs[doc["_id"]] = deepcopy(doc)
        return SimpleNamespace(inserted_id=doc["_id"])

    async def find_one(self, q: dict, projection: dict | None = None):
        await asyncio.sleep(0)
        for d in self.docs.values():
            if _match(d, q):
                return deepcopy(d)
        return None

    def find(self, q: dict | None = None, projection: dict | None = None) -> Cursor:
        return Cursor([deepcopy(d) for d in self.docs.values() if _match(d, q or {})])

    async def aggregate(self, pipeline: list[dict]) -> Cursor:
        """$match only; the other stages are not applied (like find's projection)."""
        await asyncio.sleep(0)
        docs = list(self.docs.values())
        for st in pipeline:
            if "$match" in st:
                docs = [d for d in docs if _match(d, st["$match"])]
        return Cursor(docs)

    async def count_documents(self, q: dict, limit: int = 0) -> int:
        n = sum(1 for d in self.docs.values() if _match(d, q))
        return min(n, limit) if limit else n

    async def distinct(self, key: str):
        return sorted({_get(d, key) for d in self.docs.values() if _get(d, key) is not None})

    async def delete_one(self, q: dict):
        await asyncio.sleep(0)
        key = next((k for k, d in self.docs.items() if _match(d, q)), None)
        if key is not None:
            del self.docs[key]
        return SimpleNamespace(deleted_count=int(key is not None))

    async def update_one(self, q: dict, upd: dict, upsert: bool = False):
        await asyncio.sleep(0)
        doc = next((d for d in self.docs.values() if _match(d, q)), None)
        upserted = None
        if doc is None:
            if not upsert:
                return SimpleNamespace(matched_count=0, modified_count=0, upserted_id=None)
            if q.get("_id") in self.docs:
                raise DuplicateKeyError("E11000 duplicate key")
            doc = {k: v for k, v in q.items() if not isinstance(v, dict)}
            for k, v in (upd.get("$setOnInsert") or {}).items():
                _set(doc, k, v)
            self.docs[doc["_id"]] = doc
            upserted = doc["_id"]
        for k, v in (upd.get("$set") or {}).items():
            _set(doc, k, v)
        for k in upd.get("$unset") or {}:
            *head, last = k.split(".")
            parent = _get(doc, ".".join(head)) if head else doc
            if isinstance(parent, dict):
                parent.pop(last, None)
        for k, v in (upd.get("$inc") or {}).items():
            _set(doc, k, (_get(doc, k) or 0) + v)
        for k, v in (upd.get("$max") or {}).items():
            cur = _get(doc, k)
            _set(doc, k, v if cur is None or v > cur else cur)
        for k, v in (upd.get("$min") or {}).items():
            cur = _get(doc, k)
            _set(doc, k, v if cur is None or v < cur else cur)
        for k, v in (upd.get("$push") or {}).items():  # $push, with $each and a negative $slice (keep the last n)
            each = v["$each"] if isinstance(v, dict) and "$each" in v else [v]
            items = [*(_get(doc, k) or []), *each]
            cut = v.get("$slice") if isinstance(v, dict) else None
            _set(doc, k, items[cut:] if isinstance(cut, int) and cut < 0 else items)
        return SimpleNamespace(matched_count=0 if upserted else 1, modified_count=1, upserted_id=upserted)


class FakeDB:
    def __init__(self):
        self.colls: dict[str, Coll] = {}

    def __getitem__(self, name: str) -> Coll:
        return self.colls.setdefault(name, Coll())
