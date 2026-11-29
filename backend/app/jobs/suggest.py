"""PR C: the /jobs search box's suggestions (GET /api/jobs/suggest?q=).

Roles (the clean role names and the role families of search_terms.json), skills (the skills dictionary), companies
and cities with open jobs (with how many). A word of a suggestion starting with what was typed counts; a whole
suggestion starting with it ranks first. When nothing starts with it, close spellings are tried ("devlo" -> developer).
The companies and cities are read from the board at most every CACHE_FOR seconds; everything else is in memory.
"""

from __future__ import annotations

import time
from functools import cache
from typing import Any

from app.core.db import JOBS
from app.jobs import searchtext as T

CACHE_FOR = 600  # seconds
LIMIT = 8
PER_KIND = {"role": 4, "skill": 3, "company": 2, "city": 2}
_LIVE: dict[str, Any] = {"at": 0.0, "db": "", "company": [], "city": []}


@cache
def _static() -> dict[str, list[tuple[str, list[str]]]]:
    """(label, its folded words) for the roles and skills."""
    from app.jobs.titles import role_names
    from app.jobsearch import skills as dictionary

    roles: list[str] = []
    seen: set[str] = set()
    for name in [*role_names(), *(f.label for f in T.families().values())]:
        for part in name.split(" / "):
            part = part.strip()
            if part and part.lower() not in seen:
                seen.add(part.lower())
                roles.append(part[:1].upper() + part[1:])
    skills = [n for n in dictionary.names() if dictionary.kind(n) in ("tech", "tool", "cert")]
    return {"role": [(r, T.words(r)) for r in roles], "skill": [(s, T.words(s)) for s in skills]}


async def _live(db) -> dict[str, list[tuple[str, list[str], int]]]:
    """Companies and cities with open jobs, most jobs first (cached)."""
    from app.jobs.public import live_filter

    if _LIVE["db"] == db.name and time.monotonic() - _LIVE["at"] < CACHE_FOR:
        return _LIVE
    comp = await (await db[JOBS].aggregate([
        {"$match": live_filter()}, {"$group": {"_id": "$company.name", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}}, {"$limit": 3000},
    ])).to_list(None)  # fmt: skip
    city = await (await db[JOBS].aggregate([
        {"$match": live_filter()}, {"$unwind": "$locations"}, {"$group": {"_id": "$locations", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}}, {"$limit": 500},
    ])).to_list(None)  # fmt: skip
    _LIVE.update(
        at=time.monotonic(), db=db.name,
        company=[(c["_id"], T.words(c["_id"]), c["n"]) for c in comp if c["_id"]],
        city=[(c["_id"], T.words(c["_id"]), c["n"]) for c in city if c["_id"]],
    )  # fmt: skip
    return _LIVE


def reset() -> None:
    _LIVE.update(at=0.0, db="")


def _rank(typed: list[str], label_words: list[str]) -> int | None:
    """0: the whole suggestion starts with the typed words; 1: its words start with them in order; 2: each typed word
    starts some word; None: no match."""
    if not typed or not label_words:
        return None
    joined = " ".join(label_words)
    if joined.startswith(" ".join(typed)):
        return 0
    n = len(typed)
    for i in range(len(label_words) - n + 1):
        if all(label_words[i + k].startswith(typed[k]) if k == n - 1 else label_words[i + k] == typed[k]
               for k in range(n)):  # fmt: skip
            return 1
    if all(any(w.startswith(t) for w in label_words) for t in typed):
        return 2
    return None


def _close(typed: list[str]) -> list[str]:
    """The last word's close spellings among the known job words (for "devlo", "analist", "custmer")."""
    from app.jobs.search import speller

    last = typed[-1]
    if len(last) < 4:
        return []
    sp = speller()
    out = [w for w, _d, _n in sp.candidates(last)][:3]
    # a prefix typed with a typo ("devlo"): the known words whose start is one edit away, role words first
    if not out:
        role_words = {w for _lab, ws in _static()["role"] for w in ws}
        n = len(last)
        near = []
        for w in T.known_words():
            if len(w) > n:
                d = min(T.distance(w[:n], last, 1), T.distance(w[: n + 1], last, 1))
                if d <= 1:
                    near.append((d, w not in role_words, len(w), w))
        out = [w for *_k, w in sorted(near)[:3]]
    return out


async def suggest(db, q: str) -> list[dict[str, Any]]:
    typed = T.words(q)[:5]
    if not typed:
        return []
    static = _static()
    live = await _live(db)
    pools = {
        "role": [(lab, w, 0) for lab, w in static["role"]],
        "skill": [(lab, w, 0) for lab, w in static["skill"]],
        "company": live["company"],
        "city": live["city"],
    }

    def pick(words_: list[str]) -> dict[str, list[tuple[int, int, str]]]:
        found: dict[str, list[tuple[int, int, str]]] = {}
        for kind, rows in pools.items():
            hits = []
            for lab, w, n in rows:
                r = _rank(words_, w)
                if r is not None:
                    hits.append((r, -n, len(lab), lab))
            hits.sort()
            found[kind] = [(h[0], -h[1], h[3]) for h in hits[: PER_KIND[kind] + 2]]
        return found

    found = pick(typed)
    if not any(found.values()):
        for fix in _close(typed):
            found = pick([*typed[:-1], fix])
            if any(found.values()):
                break
    out: list[dict[str, Any]] = []
    for kind in ("role", "skill", "company", "city"):
        for _r, n, lab in found.get(kind, [])[: PER_KIND[kind]]:
            if lab.lower() not in {o["label"].lower() for o in out}:
                out.append({"kind": kind, "label": lab, **({"count": n} if kind in ("company", "city") else {})})
    # the best first: whole-start matches of any kind, then the rest in kind order
    out.sort(key=lambda o: 0 if " ".join(T.words(o["label"])).startswith(" ".join(typed)) else 1)
    return out[:LIMIT]
