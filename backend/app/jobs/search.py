"""PR C: the /jobs search engine. Ranking, role families, typo tolerance, filters that combine with counts per value
(facets), sorts and the "No exact match" fallback. GET /api/jobs (app/jobs/public.py) calls run().

How a search runs
  1. The words: parse_query (app/jobs/searchtext.py) splits them into concepts (each must match: a word, or a role
     family term such as "customer support") and filter words (a city, "fresher", "work from home").
  2. Candidates: the live jobs (plus Phase 6 support and the quick start's level, in the database) whose search tokens
     match every concept: the word itself, its role family, a close variant, or a typo fix for a word no job has.
     Engine "builtin" (the default, any MongoDB): the multikey index on search.k. Engine "atlas" (JOBS_SEARCH_ENGINE=
     atlas, only once the Atlas Search index exists: python -m app.cli job-search-atlas): $search with fuzzy and the
     synonyms collection; it falls back to builtin on any error. Jobs not indexed yet (search.v missing) are found
     the old way (the words in the title, company or skills).
  3. Filters and facets, in the app over the candidates: experience, city, work mode, job type, salary range, posted
     within, company, skills, education. Each facet counts its values with every other filter applied.
  4. Order: relevance (title as shown > title as posted > skills > company > description; the whole phrase in the
     title beats scattered words; a little for newer jobs), newest, or best match (the person's match score,
     app/jobs/fit.py, over the first MAX_RANKED).
  5. Nothing found (or only one or two): nearby jobs, with what was relaxed (nearby experience levels, then the least
     important filter, then any of the words and related role families), shown as "No exact match".
"""

from __future__ import annotations

import asyncio
import logging
import math
import re
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any

from pymongo.errors import OperationFailure, PyMongoError

from app.core.db import JOBS
from app.core.shortcache import ShortCache, key_of, seconds
from app.core.time import now
from app.jobs import searchtext as T
from app.jobs.model import BAND_YEARS, BANDS, EXPERIENCE, JOB_TYPES, WORK_TYPES, with_older
from app.jobs.titles import SENIOR

log = logging.getLogger("nm7.jobs.search")

POSTED = {"6h": timedelta(hours=6), "24h": timedelta(hours=24), "3d": timedelta(days=3), "7d": timedelta(days=7)}
SALARY_STEPS = (200000, 300000, 500000, 800000, 1200000)
EDU_RANK = {"10th": 1, "12th": 2, "iti": 3, "diploma": 4, "graduate": 5, "postgraduate": 6}
CAP_WORDS = 5000  # candidates for a search with words (the newest first beyond that)
CAP_ALL = 15000  # every live job, for browsing without words
FEW = 3  # fewer exact results than this: nearby jobs are shown below them
NEARBY = 6
TOP_VALUES = {"city": 30, "company": 15, "skills": 20}
# the order filters are let go of when nothing matches: the least important first
DROP_ORDER = (
    "posted", "salary_max", "salary_min", "education", "skills", "company", "experience", "job_type", "work", "city",
)  # fmt: skip
# the title as shown counts most; the title as posted (a careers-site code line such as "Engineering | Data Analyst
# Programme | Bengaluru", shown as "Engineering") much less, so a job shown under another title isn't near the top
FIELD_W = {"dt": 10.0, "t": 3.5, "s": 5.0, "c": 4.0, "k": 2.0}
PROJ = {
    "title": 1, "display_title": 1, "source": 1, "company.name": 1, "locations": 1, "remote": 1, "work_type": 1,
    "job_type": 1, "experience": 1, "experience_min": 1, "experience_max": 1, "salary": 1, "education": 1,
    "skills": 1, "posted_at": 1, "updated_at": 1, "created_at": 1, "search.v": 1, "search.d": 1, "slug": 1,
}  # fmt: skip


# --- filters ----------------------------------------------------------------------------------------------------------


@dataclass
class Filters:
    experience: list[str] = field(default_factory=list)
    cities: list[str] = field(default_factory=list)
    remote: bool = False  # the older "remote=true" / city=remote: remote jobs (or in the cities, when both are set)
    work: list[str] = field(default_factory=list)
    job_type: list[str] = field(default_factory=list)
    salary_min: int = 0  # rupees a year: the top of the job's range is at least this
    salary_max: int = 0  # rupees a year: the bottom of the job's range is at most this
    posted: str = ""
    companies: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    education: str = ""  # the person's level: jobs open to it (or not saying)

    def keys_set(self) -> list[str]:
        out = []
        for k, v in (("experience", self.experience), ("city", self.cities or self.remote), ("work", self.work),
                     ("job_type", self.job_type), ("salary_min", self.salary_min), ("salary_max", self.salary_max),
                     ("posted", self.posted), ("company", self.companies), ("skills", self.skills),
                     ("education", self.education)):  # fmt: skip
            if v:
                out.append(k)
        return out

    def without(self, key: str) -> Filters:
        blank = {"experience": {"experience": []}, "city": {"cities": [], "remote": False}, "work": {"work": []},
                 "job_type": {"job_type": []}, "salary_min": {"salary_min": 0}, "salary_max": {"salary_max": 0},
                 "posted": {"posted": ""}, "company": {"companies": []}, "skills": {"skills": []},
                 "education": {"education": ""}}  # fmt: skip
        return replace(self, **blank[key])


def csv_of(v: str | None, allowed=None, n: int = 20) -> list[str]:
    out = []
    for x in str(v or "").split(","):
        x = " ".join(x.split())
        if x and (allowed is None or x in allowed) and x not in out:
            out.append(x)
    return out[:n]


def yearly(s: dict[str, Any] | None, end: str) -> int | None:
    if not s:
        return None
    v = s.get(end)
    if v is None:
        v = s.get("min" if end == "max" else "max")
    if v is None:
        return None
    return int(v) * 12 if s.get("period") == "monthly" else int(v)


def job_bands(j: dict[str, Any]) -> set[str]:
    """The experience levels a job is found under: its own (3_plus also as 3–5 years); with PR A's experience_min /
    experience_max, every level the years overlap."""
    lo, hi = j.get("experience_min"), j.get("experience_max")
    if isinstance(lo, int | float):
        hi = hi if isinstance(hi, int | float) else lo
        out = set()
        for b in BANDS:
            a, z = BAND_YEARS[b]
            if b in ("internship",):
                continue
            if a <= hi and (z is None or lo <= z) and not (b == "fresher" and lo > 0):
                out.add(b)
        if j.get("job_type") == "internship" or j.get("experience") == "internship":
            out.add("internship")
        return out or {j.get("experience") or "not_stated"}
    b = j.get("experience") or "not_stated"
    return {b, "3_5"} if b == "3_plus" else {b}


def _edu_ok(j: dict[str, Any], level: str) -> bool:
    need = EDU_RANK.get(j.get("education") or "", 0)
    have = EDU_RANK.get(level, 0)
    return not need or need <= have or {need, have} == {2, 3}  # 12th and ITI side by side (as fit.py)


@dataclass
class Prepared:
    """A filter set made ready for many checks (sets and times worked out once)."""

    f: Filters
    exp: set[str]
    cities: set[str]
    work: set[str]
    jt: set[str]
    since: datetime | None
    companies: set[str]
    skills: set[str]


def prepare(f: Filters, t: datetime) -> Prepared:
    return Prepared(
        f, set(with_older(f.experience)), {c.lower() for c in f.cities}, set(f.work), set(f.job_type),
        t - POSTED[f.posted] if f.posted in POSTED else None, {c.lower() for c in f.companies},
        {s.lower() for s in f.skills},
    )  # fmt: skip


def check(p: Prepared, key: str, j: dict[str, Any]) -> bool:
    f = p.f
    if key == "experience":
        return bool(job_bands(j) & p.exp)
    if key == "city":
        here = any(str(c).lower() in p.cities for c in j.get("locations") or ())
        if f.remote:
            return bool(j.get("remote")) or (bool(p.cities) and here)
        return here
    if key == "work":
        return j.get("work_type") in p.work or ("remote" in p.work and bool(j.get("remote")))
    if key == "job_type":
        return j.get("job_type") in p.jt
    if key == "salary_min":
        top = yearly(j.get("salary"), "max")
        return top is not None and top >= f.salary_min
    if key == "salary_max":
        low = yearly(j.get("salary"), "min")
        return low is not None and low <= f.salary_max
    if key == "posted":
        at = j.get("posted_at")
        return bool(at) and p.since is not None and at >= p.since
    if key == "company":
        return str((j.get("company") or {}).get("name") or "").lower() in p.companies
    if key == "skills":
        return any(str(s).lower() in p.skills for s in j.get("skills") or ())
    if key == "education":
        return _edu_ok(j, f.education)
    return True


def apply(jobs: list[dict[str, Any]], f: Filters, t: datetime) -> list[dict[str, Any]]:
    p = prepare(f, t)
    keys = f.keys_set()
    return [j for j in jobs if all(check(p, k, j) for k in keys)]


FACETS = ("experience", "city", "work", "job_type", "salary", "posted", "company", "skills", "education")


def _facet_values(key: str, j: dict[str, Any], t: datetime) -> list[str]:
    if key == "experience":
        return [b for b in job_bands(j) if b != "3_plus"]
    if key == "city":
        return [str(c) for c in j.get("locations") or ()]
    if key == "work":
        out = [j.get("work_type") or "onsite"]
        return out + (["remote"] if j.get("remote") and "remote" not in out else [])
    if key == "job_type":
        return [j.get("job_type") or "full_time"]
    if key == "salary":
        top = yearly(j.get("salary"), "max")
        return [str(n) for n in SALARY_STEPS if top is not None and top >= n]
    if key == "posted":
        at = j.get("posted_at")
        return [k for k, d in POSTED.items() if at and at >= t - d]
    if key == "company":
        name = str((j.get("company") or {}).get("name") or "")
        return [name] if name else []
    if key == "skills":
        return [str(s) for s in j.get("skills") or ()]
    if key == "education":
        return [lv for lv in EDU_RANK if _edu_ok(j, lv)]
    return []


_VALUES: dict[str, tuple[Any, dict[str, list[str]]]] = {}  # job id -> (its last change, its facet values)


def _static_values(j: dict[str, Any]) -> dict[str, list[str]]:
    """A job's values for every facet but "posted" (which moves with the clock), cached per job and change."""
    # the data-quality backfill (PR A) changes these without touching updated_at, so they are part of the key
    key = (
        j.get("updated_at") or j.get("posted_at"),
        j.get("experience"),
        j.get("experience_min"),
        j.get("experience_max"),
        j.get("work_type"),
        j.get("remote"),
        tuple(j.get("locations") or ()),
    )
    hit = _VALUES.get(j["_id"])
    if hit and hit[0] == key:
        return hit[1]
    t = datetime.now().astimezone()
    vals = {fac: _facet_values(fac, j, t) for fac in FACETS if fac != "posted"}
    if len(_VALUES) > _FIELDS_MAX:
        _VALUES.clear()
    _VALUES[j["_id"]] = (key, vals)
    return vals


# a facet and the filter keys it ignores while counting (salary counts with the salary filters off)
_FACET_FILTERS = {"experience": ("experience",), "city": ("city",), "work": ("work",), "job_type": ("job_type",),
                  "salary": ("salary_min",), "posted": ("posted",), "company": ("company",), "skills": ("skills",),
                  "education": ("education",)}  # fmt: skip


def facets(jobs: list[dict[str, Any]], f: Filters, t: datetime) -> dict[str, list[dict[str, Any]]]:
    """Counts per value, each facet with every other filter applied (picking a city shows how many jobs each other
    city has with the same other filters). One pass: a job that fails no filter counts in every facet; a job that
    fails only one counts only in that filter's facet."""
    p = prepare(f, t)
    keys = f.keys_set()
    counts: dict[str, dict[str, int]] = {k: {} for k in FACETS}
    owner = {fk: fac for fac, fks in _FACET_FILTERS.items() for fk in fks}
    for j in jobs:
        failed = [k for k in keys if not check(p, k, j)]
        if len(failed) > 1:
            continue
        if failed:
            fac = owner.get(failed[0])
            targets = (fac,) if fac else ()
        else:
            targets = FACETS
        vals = _static_values(j)
        for fac in targets:
            c = counts[fac]
            for v in vals[fac] if fac != "posted" else _facet_values("posted", j, t):
                c[v] = c.get(v, 0) + 1
    out: dict[str, list[dict[str, Any]]] = {}
    chosen = {"city": f.cities, "company": f.companies, "skills": f.skills}
    for fac, c in counts.items():
        rows = sorted(c.items(), key=lambda kv: (-kv[1], kv[0].lower()))
        if fac in TOP_VALUES:
            keep = rows[: TOP_VALUES[fac]]
            have = {k.lower() for k, _ in keep}
            keep += [(v, c.get(v, 0)) for v in chosen[fac] if v.lower() not in have]  # what's picked stays listed
            rows = keep
        elif fac == "experience":
            rows = sorted(rows, key=lambda kv: list(EXPERIENCE).index(kv[0]) if kv[0] in EXPERIENCE else 99)
        elif fac in ("salary", "posted", "education"):
            order = {"salary": [str(n) for n in SALARY_STEPS], "posted": list(POSTED), "education": list(EDU_RANK)}
            rows = sorted(rows, key=lambda kv: order[fac].index(kv[0]) if kv[0] in order[fac] else 99)
        out[fac] = [{"value": v, "count": n} for v, n in rows]
    return out


# --- ranking ----------------------------------------------------------------------------------------------------------

_FIELDS: dict[str, tuple[Any, T.Fields]] = {}  # job id -> (its last change, its fields): tokenising is the slow part
_FIELDS_MAX = 40000


def fields_cached(j: dict[str, Any]) -> T.Fields:
    key = (j.get("updated_at"), j.get("title"), j.get("display_title"), (j.get("search") or {}).get("v"))
    hit = _FIELDS.get(j["_id"])
    if hit and hit[0] == key:
        return hit[1]
    f = T.fields_of(j)
    f.senior = bool(SENIOR.search(T.shown_title(j)))
    if not f.k:  # not indexed yet: its title, skills, company and families
        f.k = set(f.dt) | set(f.t) | f.s | f.c | f.fam_title | f.fam_raw | f.fam_skills
    if len(_FIELDS) > _FIELDS_MAX:
        _FIELDS.clear()
    _FIELDS[j["_id"]] = (key, f)
    return f


def _contains(seq: list[str], sub: list[str]) -> bool:
    n = len(sub)
    return n > 0 and any(seq[i : i + n] == sub for i in range(len(seq) - n + 1))


_SENIOR_WORDS = {"senior", "lead", "manager", "head", "principal", "director", "architect", "chief", "vp"}


def concept_score(c: T.Concept, F: T.Fields, dts: set[str], ts: set[str], idf: dict[str, float]) -> tuple[float, bool]:
    """(score, found in the title, skills or company). Each word of an alternative counts at its best field ("Spring
    Boot Developer" with the skill Java: java in the skills, developer in the title); every word found, or at least
    half of them in a title."""
    fields = (("dt", dts), ("t", ts), ("s", F.s | F.fam_skills), ("c", F.c), ("k", F.k))
    best = {"words": 0.0, "fam": 0.0}
    strong = False
    for a in c.alts:
        per = []
        for x in a.toks:
            w, where = 0.0, ""
            for name, have in fields:
                if x in have and FIELD_W[name] > w:
                    w, where = FIELD_W[name], name
            per.append((w, where))
        got = [(w, where) for w, where in per if w > 0]
        if not got:
            continue
        cov = len(got) / len(per)
        if cov < 1 and (cov < 0.5 or any(where not in ("dt", "t") for _, where in got)):
            continue
        # rarer words count more ("java developer": java over developer), each at its best field
        weights = [idf.get(x, 1.0) for x in a.toks]
        found = sum(wt * w for wt, (w, _) in zip(weights, per, strict=True))
        sc = a.weight * found / sum(weights) * cov
        group = "fam" if a.kind == "fam" else "words"
        if sc > best[group]:
            best[group] = sc
            strong = strong or any(where != "k" for _, where in got)
    # the better of the words and the family, and a little of the other ("Software Engineer - Java" for "java
    # developer": the family, and java in the title)
    hi, lo = max(best.values()), min(best.values())
    return hi + 0.35 * lo, strong


def score(j: dict[str, Any], qry: T.Query, t: datetime, extra: float = 0.0,
          idf: dict[str, float] | None = None) -> tuple[float, bool, bool]:  # fmt: skip
    """(relevance, an exact match, every concept found somewhere). An exact match has every concept somewhere and at
    least one in the title, skills or company: a word only in the description ("Power BI is a plus") never makes a
    job a match on its own (those jobs can still be shown as nearby)."""
    F = fields_cached(j)
    dts = set(F.dt) | F.fam_title
    ts = set(F.t) | F.fam_raw
    total, every, strong = 0.0, True, False
    for c in qry.concepts:
        s, st = concept_score(c, F, dts, ts, idf or {})
        if s <= 0:
            every = False
        strong = strong or st
        total += s
    lit = qry.literal
    if lit:
        dt_words = T.content(F.dt)
        if len(lit) > 1 and _contains(F.dt, lit):
            total += 8
        if all(w in dts for w in lit):
            total += 4
        if dt_words == lit:
            total += 6
        elif dt_words[: len(lit)] == lit:
            total += 2
        total -= 0.2 * max(0, len(dt_words) - len(lit) - 1)
        if F.senior and not (_SENIOR_WORDS & set(lit)):
            total -= 4  # "customer support": the many senior jobs don't crowd out the rest
    at = j.get("posted_at")
    if at:
        total += 0.5 ** (max(0.0, (t - at).total_seconds()) / (14 * 86400))  # newer a little higher (at most 1)
    return total + extra, every and strong, every


def idf_of(qry: T.Query, cands: list[dict[str, Any]]) -> dict[str, float]:
    """How rare each searched word is among the candidates (1 for a word every one has, more for rarer ones)."""
    words = {x for c in qry.concepts for a in c.alts if a.kind == "words" and len(a.toks) > 1 for x in a.toks}
    if not words or not cands:
        return {}
    n = len(cands)
    df = dict.fromkeys(words, 0)
    for j in cands:
        k = fields_cached(j).k
        for x in words:
            if x in k:
                df[x] += 1
    return {x: 1 + math.log((n + 1) / (d + 1)) for x, d in df.items()}


def newest_key(j: dict[str, Any]):
    at = j.get("posted_at")
    return (-(at.timestamp() if at else 0), str(j["_id"]))


# --- the engines ------------------------------------------------------------------------------------------------------


def _concept_filter(c: T.Concept) -> dict[str, Any]:
    ors: list[dict[str, Any]] = []
    singles: set[str] = set()
    for a in c.alts:
        if len(a.toks) == 1:
            singles.add(a.toks[0])
        else:
            ors.append({"search.k": {"$all": list(a.toks)}})
    if singles:
        ors.append({"search.k": {"$in": sorted(singles)}})
    return ors[0] if len(ors) == 1 else {"$or": ors}


def _legacy(c: T.Concept) -> dict[str, Any]:
    """A job not indexed yet: the concept's words (or its first typo fix) at a word start in the title, company or
    skills, as the search did before."""
    opts = list(dict.fromkeys(tuple(map(T.plain, a.toks)) for a in c.alts if a.kind in ("words", "typo")))
    rx = "|".join(r"\s*".join(r"\b" + re.escape(w) for w in toks) for toks in opts)
    pat = {"$regex": rx, "$options": "i"}
    return {"$or": [{"title": pat}, {"company.name": pat}, {"skills": pat}]}


def builtin_query(qry: T.Query, any_word: bool = False, extra: list[T.Concept] | None = None) -> dict[str, Any]:
    concepts = [*qry.concepts, *(extra or [])]
    op = "$or" if any_word else "$and"
    indexed = {"search.v": T.VERSION, op: [_concept_filter(c) for c in concepts]}
    legacy = {"search.v": {"$ne": T.VERSION}, op: [_legacy(c) for c in concepts]}
    return {"$or": [indexed, legacy]}


_BROWSE = {k: v for k, v in PROJ.items() if k not in ("source", "created_at", "search.v")}  # titles: for collapse


SORT = [("posted_at", -1), ("_id", 1)]
SORT_INDEX = "jobs_live_sort"  # status, posted_at -1, _id 1 (app/core/db.py): gives SORT without an in-memory sort
SORT_TOO_BIG = 292  # QueryExceededMemoryLimitNoDiskUseAllowed: an in-memory sort past 32 MB


async def _find(db, query: dict[str, Any], cap: int, words: bool) -> list[dict[str, Any]]:
    """Hotfix 3 Dec: the newest `cap` jobs that match, in SORT order, with the list fields only (never the
    description). Browsing walks SORT_INDEX, so the database never sorts the board in memory (that failed past
    32 MB). A search with words lets the database pick its index (the words' index is faster), and walks SORT_INDEX
    only if that sort would be too big. allowDiskUse is not used: the free Atlas tier does not honour it. If the
    index is missing (a start where it could not be made), the query runs as before."""
    proj = {**PROJ, "search.k": 1} if words else _BROWSE

    async def go(hint: str | None) -> list[dict[str, Any]]:
        cur = db[JOBS].find(query, proj).sort(SORT).limit(cap)
        return await (cur.hint(hint) if hint else cur).to_list(None)

    if words:
        try:
            return await go(None)
        except OperationFailure as e:
            if e.code != SORT_TOO_BIG:
                raise
            log.warning("job search: sort too big for memory, walking %s instead", SORT_INDEX)
    try:
        return await go(SORT_INDEX)
    except OperationFailure as e:
        if e.code == SORT_TOO_BIG:
            raise
        log.warning("job search: %s not usable (%s), sorting without it", SORT_INDEX, e.code)
        return await go(None)


def atlas_pipeline(qry: T.Query, base: dict[str, Any], cap: int, index: str = "jobs_search",
                   synonyms: str = "job_terms") -> list[dict[str, Any]]:  # fmt: skip
    """$search over the words: fuzzy on the titles and skills, synonyms on the titles, skills and description; the
    usual filters after it. The app ranks the result (Atlas's score is added to it)."""
    text = " ".join(" ".join(map(T.plain, c.words)) for c in qry.concepts)
    should = [
        {"text": {"query": text, "path": ["display_title", "title"], "fuzzy": {"maxEdits": 1, "prefixLength": 1},
                  "score": {"boost": {"value": 3}}}},
        {"text": {"query": text, "path": ["display_title", "title", "skills", "description"], "synonyms": synonyms}},
        {"text": {"query": text, "path": "skills", "fuzzy": {"maxEdits": 1, "prefixLength": 1},
                  "score": {"boost": {"value": 2}}}},
        {"text": {"query": text, "path": "company.name", "score": {"boost": {"value": 2}}}},
        {"phrase": {"query": text, "path": ["display_title", "title"], "score": {"boost": {"value": 5}}}},
    ]  # fmt: skip
    return [
        {"$search": {"index": index, "compound": {"should": should, "minimumShouldMatch": 1}}},
        {"$match": base},
        {"$limit": cap},
        {"$project": {**PROJ, "search.k": 1, "_atlas": {"$meta": "searchScore"}}},
    ]


# Hotfix 1 Dec: every search read up to 15,000 jobs from the database, so a busy minute moved the whole board many
# times over (slow answers while the server's CPU stayed low). The same candidates are now shared for 60 s, one load
# per key at a time, and at most 4 different heavy loads run together (app/core/shortcache.py).
CANDIDATES = ShortCache(ttl=60, max_entries=200, limit=4, stale=1800)  # ttl from seconds(); stale: served, refreshed


async def retrieve(db, qry: T.Query, base: dict[str, Any], engine: str, any_word: bool = False,
                   extra: list[T.Concept] | None = None) -> tuple[list[dict[str, Any]], str]:  # fmt: skip
    """(candidates, the engine that found them), shared for 60 s between requests that ask for the same thing.
    The list is shared: callers never change it in place."""
    CANDIDATES.ttl = seconds()
    key = key_of("retrieve", repr(qry.concepts), base, engine, any_word, repr(extra))
    return await CANDIDATES.get(key, lambda: _retrieve(db, qry, base, engine, any_word, extra))


async def _retrieve(db, qry: T.Query, base: dict[str, Any], engine: str, any_word: bool = False,
                    extra: list[T.Concept] | None = None) -> tuple[list[dict[str, Any]], str]:  # fmt: skip
    if not qry.concepts and not extra:
        return await _find(db, base, CAP_ALL, False), "builtin"
    if engine == "atlas" and not any_word:
        try:
            rows = await (await db[JOBS].aggregate(atlas_pipeline(qry, base, CAP_WORDS))).to_list(None)
            return rows, "atlas"
        except PyMongoError as e:  # no Atlas Search here, or the index isn't built: the builtin engine
            log.warning("job search: Atlas Search failed (%s); using the builtin engine", type(e).__name__)
    q = {"$and": [base, builtin_query(qry, any_word, extra)]}
    return await _find(db, q, CAP_WORDS, True), "builtin"


# --- typo fixes -------------------------------------------------------------------------------------------------------

_SPELLER: T.Speller | None = None


def speller() -> T.Speller:
    global _SPELLER
    if _SPELLER is None:
        _SPELLER = T.Speller(dict.fromkeys(T.known_words(), 1))
    return _SPELLER


async def typo_fixes(db, qry: T.Query, base: dict[str, Any]) -> dict[str, str]:
    """{typed word: the word to search instead} for the one-word concepts that (almost) no job has as typed and a
    known job word is close to ("analist" -> analyst, "devloper" -> developer, "custmer" -> customer)."""
    sp = speller()
    todo = [c.words[0] for c in qry.concepts if len(c.words) == 1 and T.max_edits(c.words[0])
            and T.SENSE not in c.words[0] and not any(a.kind == "fam" for a in c.alts)]  # fmt: skip
    if not todo:
        return {}

    async def jobs_with(w: str) -> int:
        return await db[JOBS].count_documents({"$and": [base, {"search.k": w}]}, limit=50)

    typed = dict(zip(todo, await asyncio.gather(*(jobs_with(w) for w in todo)), strict=True))
    todo = [w for w in todo if typed[w] < 5]
    cands = {w: [x for x, _d, _n in sp.candidates(w)][:8] for w in todo}
    words = sorted({x for v in cands.values() for x in v})
    df = dict(zip(words, await asyncio.gather(*(jobs_with(w) for w in words)), strict=True)) if words else {}
    out = {}
    for w in todo:
        if cands[w]:
            fixes = T.Speller({x: df.get(x, 0) for x in cands[w]}).corrections(w, typed[w], 1)
            if fixes:
                out[w] = fixes[0]
    return out


def corrected(qry: T.Query, fixes: dict[str, str]) -> T.Query:
    """The search again with the typo fixes in place, so fixed words can form a role family ("custmer support"); the
    fixed words count a little less than typed ones."""
    words = [fixes.get(w, T.plain(w)) for c in qry.concepts for w in c.words]
    again = T.parse_query(" ".join(words), qry.prefer)
    fixed = set(fixes.values())
    for c in again.concepts:
        if fixed & set(c.words):
            for a in c.alts:
                a.weight *= T.W_TYPO
    return replace(qry, concepts=again.concepts)


# --- the search -------------------------------------------------------------------------------------------------------


@dataclass
class Result:
    rows: list[dict[str, Any]]  # the exact matches, in order (projection only)
    facets: dict[str, list[dict[str, Any]]]
    understood: dict[str, Any]
    sort: str
    engine: str
    nearby: dict[str, Any] | None = None
    scores: dict[str, float] = field(default_factory=dict)


def merge_hints(f: Filters, qry: T.Query) -> tuple[Filters, dict[str, Any]]:
    """The filter words in the search box become filters (a filter picked on the page wins)."""
    used: dict[str, Any] = {}
    if qry.cities and not f.cities and not f.remote:
        f = replace(f, cities=qry.cities)
        used["cities"] = qry.cities
    if qry.work and not f.work:
        f = replace(f, work=qry.work)
        used["work"] = qry.work
    if qry.experience and not f.experience:
        exp = ["fresher", "internship", "0_1"] if "fresher" in qry.experience else list(qry.experience)
        f = replace(f, experience=exp)
        used["experience"] = qry.experience
    if qry.job_type and not f.job_type:
        f = replace(f, job_type=qry.job_type)
        used["jobType"] = qry.job_type
    return f, used


def _wider(levels: list[str]) -> list[str]:
    order = list(BANDS)
    out = list(levels)
    for lv in levels:
        if lv in order:
            i = order.index(lv)
            out += order[max(0, i - 1) : i + 2]
    return list(dict.fromkeys([*out, "not_stated"]))


def rank(rows: list[dict[str, Any]], qry: T.Query, sort: str, t: datetime, scores: dict[str, float]) -> list:
    if sort == "relevance" and qry.concepts:
        return sorted(rows, key=lambda j: (-scores.get(j["_id"], 0.0), newest_key(j)))
    return sorted(rows, key=newest_key)


HOME_BOOST = 4.0  # signed in: a job in the person's own city ranks above an equal one elsewhere
REMOTE_BOOST = 2.0  # then remote jobs; never enough to lift a weak match over a strong one (a boost, not a filter)


def place_boost(j: dict[str, Any], home: set[str]) -> float:
    """The person's own city first, then remote jobs, then the rest (home: their cities in lower case)."""
    if not home:
        return 0.0
    if any(str(c).lower() in home for c in j.get("locations") or ()):
        return HOME_BOOST
    return REMOTE_BOOST if j.get("remote") or j.get("work_type") == "remote" else 0.0


async def run(db, q: str, f: Filters, base: dict[str, Any], sort: str = "", engine: str = "builtin",
              t: datetime | None = None, prefer: set[str] | frozenset[str] = frozenset(),
              home: set[str] | frozenset[str] = frozenset()) -> Result:  # fmt: skip
    """`prefer`: the searcher's own role families (searchsense): the sense of a word that means two jobs, typed on
    its own ("warehouse" for a warehouse associate, a data warehouse for a data engineer). `home`: the signed-in
    person's own cities (lower case): with words, their city's jobs rank first, then remote, then the rest."""
    home = {c.lower() for c in home}
    t = t or now()
    qry = T.parse_query(q, prefer)
    f, hints = merge_hints(f, qry)
    understood: dict[str, Any] = {**hints}
    if qry.typed and not T.words(qry.raw):  # only punctuation ("("): nothing to look for
        return Result([], facets([], f, t), understood, sort or "relevance", engine)
    if qry.concepts:
        if fixes := await typo_fixes(db, qry, base):
            qry = corrected(qry, fixes)
            understood["corrected"] = [{"from": a, "to": b} for a, b in fixes.items()]
        fams = {a.toks[0][len(T.FAM) :] for c in qry.concepts for a in c.alts if a.kind == "fam"}
        understood["families"] = sorted(T.families()[x].label for x in fams if x in T.families())
    sort = sort if sort in ("relevance", "new", "match") else ("relevance" if qry.concepts else "new")
    cands, used = await retrieve(db, qry, base, engine)
    scores: dict[str, float] = {}
    if qry.concepts:
        top = max((float(c.get("_atlas") or 0) for c in cands), default=0.0)
        idf = idf_of(qry, cands)
        kept, loose = [], []
        for j in cands:
            atl = float(j.get("_atlas") or 0)
            s, ok, every = score(j, qry, t, (5 * atl / top if top else 0.0) + place_boost(j, home), idf)
            scores[j["_id"]] = s
            if ok or (used == "atlas" and top and atl >= 0.5 * top):
                kept.append(j)
            elif every:
                loose.append(j)
        cands = kept
    else:
        loose = []
    exact = apply(cands, f, t)
    res = Result(rank(exact, qry, sort, t, scores), facets(cands, f, t), understood, sort, used, scores=scores)
    if len(exact) < FEW and (qry.concepts or f.keys_set()):
        mine = {j["_id"] for j in exact}
        res.nearby = await nearby(db, qry, f, base, cands, loose, mine, t, FEW - len(exact), scores, home)
    return res


async def nearby(db, qry: T.Query, f: Filters, base: dict[str, Any], cands: list[dict[str, Any]],
                 loose: list[dict[str, Any]], exact: set[str], t: datetime, need: int,
                 scores: dict[str, float], home: set[str] | None = None) -> dict[str, Any] | None:  # fmt: skip
    """Jobs close to the search, and what was let go to find them: nearby experience levels, then the filters
    (least important first), then jobs with the words only in their description, then any of the words and the
    role families next to them."""
    relaxed: list[dict[str, Any]] = []
    cur = f
    scores = dict(scores)

    def found(rows):
        return [j for j in rows if j["_id"] not in exact]

    def done(rows):
        return len(found(rows)) >= need

    steps: list[tuple[dict[str, Any], Filters]] = []
    nf = cur
    if nf.experience:
        wider = _wider(nf.experience)
        nf = replace(nf, experience=wider)
        steps.append(({"kind": "experience", "values": [x for x in wider if x not in cur.experience]}, nf))
    for key in DROP_ORDER:
        if key not in nf.keys_set():
            continue
        if key == "city" and nf.cities and not nf.remote:  # remote jobs first, then anywhere
            nf = replace(nf, remote=True)
            steps.append(({"kind": "remote"}, nf))
        nf = nf.without(key)
        steps.append(({"kind": "dropped", "filter": key}, nf))
    rows: list[dict[str, Any]] = []
    for what, nf in steps:
        relaxed.append(what)
        cur = nf
        rows = apply(cands, cur, t)
        if done(rows):
            break
    if not done(rows) and loose:
        relaxed.append({"kind": "description"})
        cands = cands + loose
        rows = apply(cands, cur, t)
    if not done(rows) and qry.concepts:
        # any of the words, and the role families next to them
        fams = T.families()
        rel = [T.Concept(fams[r].label, [T.Alt("fam", (T.FAM + r,), T.W_RELATED)]) for r in T.related_families(qry)]
        if len(qry.concepts) > 1 or rel:
            more, _ = await retrieve(db, qry, base, "builtin", any_word=True, extra=rel)
            wide = T.Query(raw=qry.raw, concepts=[*qry.concepts, *rel])
            for j in more:
                scores[j["_id"]] = score(j, wide, t, place_boost(j, home or set()))[0]
            rows = apply(more, cur, t)
            relaxed.append({"kind": "words", "related": [T.families()[r].label for r in T.related_families(qry)]})
    if qry.concepts:
        for j in rows:
            if j["_id"] not in scores:
                scores[j["_id"]] = score(j, qry, t, place_boost(j, home or set()))[0]
    rows = found(rows)
    if not rows:
        return None
    rows = (
        sorted(rows, key=lambda j: (-scores.get(j["_id"], 0.0), newest_key(j)))
        if qry.concepts
        else sorted(rows, key=newest_key)
    )
    return {"relaxed": relaxed, "total": len(rows), "rows": rows[:NEARBY]}


# --- one card per job: identical postings, and the same job in more places ------------------------------------------
# PM live test: "customer support" showed "Customer Support Executive / Teleperformance" nine times in a row, Mohali
# three times. Identical postings (same company, title, places and description) are shown once; the same job (title
# and company) in other places is folded into its best-ranked card, which lists the other places.


def _fold(v: Any) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(v or "").lower()))


def _same_job(j: dict[str, Any]) -> tuple[str, str]:
    return _fold((j.get("company") or {}).get("name")), _fold(j.get("display_title") or j.get("title"))


def _same_posting(j: dict[str, Any]) -> tuple[Any, ...] | None:
    d = (j.get("search") or {}).get("d")
    if not d:  # not indexed with a fingerprint yet: never taken for a copy
        return None
    places = tuple(sorted(_fold(x) for x in j.get("locations") or [])) or ("remote",)
    return (*_same_job(j), places, d)


@dataclass
class Collapsed:
    rows: list[dict[str, Any]]  # one per job, in order; each with "_places": the same job's other postings
    postings: int  # the postings these cards stand for (copies not counted)
    copies: int  # identical postings left out


def collapse(rows: list[dict[str, Any]], group: bool = True) -> Collapsed:
    """The rows in the same order, identical postings once, and (group) the same job in other places folded into
    the first card of it as `_places` (nothing else is hidden: every place stays one click away)."""
    seen: set[tuple[Any, ...]] = set()
    first: dict[tuple[str, str], dict[str, Any]] = {}
    out: list[dict[str, Any]] = []
    postings = copies = 0
    for j in rows:
        key = _same_posting(j)
        if key is not None:
            if key in seen:
                copies += 1
                continue
            seen.add(key)
        postings += 1
        sj = _same_job(j)
        if group and sj[0] and sj[1] and sj in first:
            first[sj]["_places"].append(j)
            continue
        j = {**j, "_places": []}
        if group:
            first[sj] = j
        out.append(j)
    return Collapsed(out, postings, copies)


# --- keeping each job's search tokens up to date ----------------------------------------------------------------------

INDEX_BATCH = 500
_INDEX_PROJ = {"title": 1, "display_title": 1, "source": 1, "skills": 1, "company.name": 1, "description": 1,
               "updated_at": 1}  # fmt: skip


def indexed(doc: dict[str, Any]) -> dict[str, Any]:
    """The job's `search` field, stamped with the job's last change (a later change is indexed again)."""
    return {**T.search_field(doc), "at": doc.get("updated_at")}


def stale_query() -> dict[str, Any]:
    return {"$or": [{"search.v": {"$ne": T.VERSION}}, {"$expr": {"$gt": ["$updated_at", "$search.at"]}}]}


async def reindex(db, limit: int = 4000) -> int:
    """Jobs never indexed, indexed by an older version, or changed since (any writer): their tokens again. Run by the
    automation pass (capped) and at start-up; GET /api/jobs finds the rest the old way meanwhile."""
    from pymongo import UpdateOne

    done = 0
    while done < limit:
        rows = await db[JOBS].find(stale_query(), _INDEX_PROJ).limit(min(INDEX_BATCH, limit - done)).to_list(None)
        if not rows:
            break
        ops = [UpdateOne({"_id": j["_id"]}, {"$set": {"search": indexed(j)}}) for j in rows]
        await db[JOBS].bulk_write(ops, ordered=False)
        done += len(rows)
        if len(rows) < INDEX_BATCH:
            break
    if done:
        log.info("job search: %d job(s) indexed", done)
    return done


# --- a search's settings from its URL (the page, saved searches and their alerts) -------------------------------------

PARAMS = ("q", "experience", "city", "remote", "jobType", "workType", "salary", "salaryMax", "posted", "company",
          "skills", "education", "support", "level", "excludeStaffing", "excludeCompany", "sort")  # fmt: skip


def clean_params(raw: dict[str, Any]) -> dict[str, str]:
    """Only the search's own URL values, each as short text (what a saved search keeps)."""
    out: dict[str, str] = {}
    for k in PARAMS:
        v = raw.get(k)
        if isinstance(v, list):
            v = v[0] if v else ""
        v = " ".join(str(v or "").split())[: 80 if k == "q" else 300]
        if v and v.lower() not in ("false", "0") or (k == "q" and v):
            out[k] = v
    return out


def filters_from(p: dict[str, str]) -> Filters:
    """The filters of a search's URL values (unknown values dropped), as GET /api/jobs reads them."""
    from app.jobsearch import skills as dictionary
    from app.jobsearch.parse import canonical_city

    def num(k: str) -> int:
        try:
            return max(0, min(100_000_000, int(str(p.get(k) or "0"))))
        except ValueError:
            return 0

    places = csv_of(p.get("city"), None, 10)
    edu = p.get("education") or ""
    return Filters(
        experience=csv_of(str(p.get("experience") or "").replace("8_plus", "8_12,12_15,15_plus"), EXPERIENCE),
        cities=[canonical_city(c) for c in places if c.lower() != "remote"],
        remote=str(p.get("remote") or "").lower() in ("true", "1") or any(c.lower() == "remote" for c in places),
        work=csv_of(p.get("workType"), WORK_TYPES),
        job_type=csv_of(p.get("jobType"), JOB_TYPES),
        salary_min=num("salary"),
        salary_max=num("salaryMax"),
        posted=p.get("posted") if p.get("posted") in POSTED else "",
        companies=csv_of(p.get("company"), None, 10),
        skills=[dictionary.canonical(x) or x for x in csv_of(p.get("skills"), None, 10)],
        education=edu if edu in EDU_RANK else "",
    )


async def base_query(db, p: dict[str, str]) -> dict[str, Any]:
    """Live jobs, with Phase 6 support, the quick start's level and the "Exclude" filter (staffing agencies, chosen
    companies: app/companies/company_type.py), which the database applies."""
    from app.companies import company_type as CT
    from app.jobs.public import live_filter
    from app.jobs.titles import level_filter

    and_: list[dict[str, Any]] = [live_filter()]
    if p.get("support"):
        from app.seek.support import job_filters

        and_ += await job_filters(db, p["support"])
    and_ += level_filter(p.get("level") or "")
    if str(p.get("excludeStaffing") or "").lower() in ("true", "1"):
        and_.append(await CT.staffing_exclusion(db))
    if names := csv_of(p.get("excludeCompany"), None, 10):
        and_.append(CT.company_exclusion(names))
    return {"$and": and_}


async def warm_board(db, engine: str = "builtin") -> int:
    """Hotfix 2: load the whole board's candidates (what /jobs and the home page count ask for first) into the shared
    cache right after a start, so the first visitors don't wait on the database. Returns how many jobs."""
    base = await base_query(db, clean_params({}))
    rows, _ = await retrieve(db, T.parse_query(""), base, engine)
    return len(rows)


async def warm(db) -> int:
    """Works out every live job's ranking fields and facet values once (after a start), so the first searches are
    as fast as the rest."""
    from app.jobs.public import live_filter

    n = 0
    async for j in db[JOBS].find(live_filter(), {**PROJ, "search.k": 1}).limit(CAP_ALL):
        fields_cached(j)
        _static_values(j)
        n += 1
    return n


# --- Atlas Search (optional engine) -----------------------------------------------------------------------------------

ATLAS_INDEX = "jobs_search"
ATLAS_SYNONYMS = "job_search_synonyms"  # the collection Atlas reads the synonyms from (made from search_terms.json)


def atlas_definition() -> dict[str, Any]:
    """The Atlas Search index on the jobs collection (python -m app.cli job-search-atlas creates it)."""
    text = {"type": "string", "analyzer": "lucene.english"}
    return {
        "mappings": {"dynamic": False, "fields": {
            "title": text, "display_title": text, "description": text, "skills": {"type": "string"},
            "company": {"type": "document", "fields": {"name": {"type": "string"}}},
        }},
        "synonyms": [{"name": "job_terms", "analyzer": "lucene.english", "source": {"collection": ATLAS_SYNONYMS}}],
    }  # fmt: skip


def atlas_synonyms() -> list[dict[str, Any]]:
    """search_terms.json as Atlas synonym documents: each family and variant group is one equivalent set; each
    abbreviation maps to what it stands for."""
    data = T.terms()
    out: list[dict[str, Any]] = []
    for f in data["families"]:
        out.append({"_id": f"family:{f['id']}", "mappingType": "equivalent", "synonyms": sorted(set(f["terms"]))})
    for i, g in enumerate(data["variants"]):
        out.append({"_id": f"variant:{i}", "mappingType": "equivalent", "synonyms": sorted(set(g))})
    for short, full in sorted(data["abbreviations"].items()):
        if short != full:
            out.append({"_id": f"abbr:{short}", "mappingType": "explicit", "input": [short], "synonyms": [short, full]})
    return out


async def atlas_setup(db) -> dict[str, Any]:
    """Writes the synonyms collection and creates (or updates) the Atlas Search index. Atlas only: on plain MongoDB
    the index command fails and nothing else changes. Then set JOBS_SEARCH_ENGINE=atlas."""
    from pymongo import ReplaceOne

    syn = atlas_synonyms()
    await db[ATLAS_SYNONYMS].bulk_write([ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in syn])
    await db[ATLAS_SYNONYMS].delete_many({"_id": {"$nin": [d["_id"] for d in syn]}})
    existing = [i async for i in await db[JOBS].list_search_indexes(ATLAS_INDEX)]
    if existing:
        await db[JOBS].update_search_index(ATLAS_INDEX, atlas_definition())
        return {"synonyms": len(syn), "index": "updated"}
    from pymongo.operations import SearchIndexModel

    await db[JOBS].create_search_index(SearchIndexModel(definition=atlas_definition(), name=ATLAS_INDEX))
    return {"synonyms": len(syn), "index": "created"}
