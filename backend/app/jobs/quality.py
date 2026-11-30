"""Round Q: the one-time tidy of careers-site (collector) jobs already on the board, with a dry run first.

For every collector job it works out what round Q's rules say (app/jobs/titles.py clean_title, app/jobs/facts.py):
  display_title   the clean title pages show (the stored title is never changed: search uses all of it)
  locations       the city the title or summary names when the location field named another one
  work_type       remote / hybrid only when the posting says so, else on-site (and `remote` with it)
  experience      the years the summary asks for (experience_min / experience_max) when the level was "not stated"
                  or only a hint from the title; never a level the collector sent as years or one an admin set

  python -m app.cli jobs-quality --dry-run      what would change (nothing is written)
  python -m app.cli jobs-quality --apply        write it
  python -m app.cli jobs-quality --apply --safe write titles, cities and work types only (experience later)
  Admin -> Jobs -> Data quality                  the same, with Dry run and Apply buttons

The dry run also lists the 20 biggest experience changes (29 Nov, the PM's live dry run: big jumps such as 8-12
years -> 1-3): the job, its old and new level, where the old level came from (the company's own years, the
collector's guess from the title, the words of the posting, or an admin) and the exact sentence the new one was read
from. A level an admin set is never changed (an admin's edit marks it collector.exp_from "admin"; older edits are
found in the audit log).

Batched (BATCH jobs a read, only the fields it needs), so memory stays flat on a small server; a run does as much as
fits in a time budget and keeps its place in settings (_id "jobs_quality_<mode>"), so the next call carries on where
it stopped (resumable). Idempotent: the rules read the job as it is, so a second Apply changes nothing.

30 Nov (PM, live): Apply stopped partway and stayed stuck. The Dry run (same rules, no writes) always finished, so
the rules were fine; the write was not. One job in a batch could not be written: the change sets "collector.city_from"
(or "collector.exp_from") and that job's `collector` is empty (null) rather than an object, which MongoDB refuses.
The batch write raised, the request failed before the run saved its place, so every next Apply retried the same
batch and never reached the jobs after it (the 794 left). Now: such a job gets a whole `collector` object instead,
any job that still can't be written is skipped and listed (id and reason, Admin shows them) instead of stopping the
run, and the place is always saved. VERSION 3 starts a fresh run, so the old stuck place is dropped.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Literal

from fastapi import APIRouter, Request
from pymongo import UpdateOne
from pymongo.errors import BulkWriteError

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core.db import AUDIT_LOG, DB, JOBS, SETTINGS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.jobs import facts
from app.jobs.model import BAND_YEARS
from app.jobs.titles import clean_title, split_title

Mode = Literal["dry", "apply"]
BATCH = 200
SAMPLES = 30
VERSION = 3  # 2: the biggest experience changes, safe-only apply, admin levels kept; 3: skip and list unwritable jobs
FAILURES = 20  # how many jobs that could not be written are listed (all are counted)
BIGGEST = 20
FIELDS = {"title": 1, "display_title": 1, "description": 1, "locations": 1, "work_type": 1, "remote": 1,
          "experience": 1, "experience_min": 1, "experience_max": 1, "slug": 1, "company.name": 1,
          "collector.location": 1, "collector.exp_from": 1, "status": 1, "apply.url": 1}  # fmt: skip
QUERY = {"source": "collector", "status": {"$in": ["active", "review", "paused"]}}
REPORT_BANDS = ("fresher", "0-2", "2-5", "5-10", "10+", "not stated")
Parts = Literal["all", "safe"]  # safe: titles, cities and work types only (no experience)
EXPERIENCE_KEYS = ("experience", "experience_min", "experience_max", "collector.exp_from")
# where a job's level came from (collector.exp_from), in Admin's words
FROM = {"years": "source (the company's years)", "title": "collector guess (from the title)",
        "exp_text": "source (the experience field)", "description": "read from the summary",
        "page": "read from the job page", "text": "source (the experience field)", "admin": "admin",
        "": "not stated"}  # fmt: skip
_LOCK = asyncio.Lock()  # one step at a time on this server


def report_band(experience: str, years_min: int | None = None) -> str:
    """The report's bands: fresher, 0-2, 2-5, 5-10, 10+ years, not stated."""
    if experience in ("fresher", "internship"):
        return "fresher"
    if experience not in BAND_YEARS:
        return "not stated"
    lo = years_min if years_min is not None else BAND_YEARS[experience][0]
    return "0-2" if lo < 2 else "2-5" if lo < 5 else "5-10" if lo < 10 else "10+"


def _summary(j: dict[str, Any]) -> str:
    from app.jobs.collector import PLACEHOLDER

    d = str(j.get("description") or "")
    return "" if d == PLACEHOLDER else d


def plan(j: dict[str, Any], admin_set: bool = False, why: dict[str, Any] | None = None) -> dict[str, Any]:
    """The $set round Q's rules give this job ({} when it is already right). Pure: reads only the job. admin_set: an
    admin set this job's level (never changed). why: filled with the sentence a new level was read from."""
    title = str(j.get("title") or "")
    summary = _summary(j)
    meta = j.get("collector") or {}
    sets: dict[str, Any] = {}
    shown = clean_title(title)
    if j.get("display_title") != shown:
        sets["display_title"] = shown
    cur = list(j.get("locations") or [])
    cities, src = facts.city_for(cur, title, summary)
    if src and cities != cur:
        sets["locations"] = cities
        sets["collector.city_from"] = src
    work = facts.work_type_for(meta.get("location") or ", ".join(cur), title, summary)
    if work != j.get("work_type") and (work == "remote" or cities):  # on-site needs a city to show
        sets["work_type"] = work
    remote = sets.get("work_type", j.get("work_type")) == "remote"
    if bool(j.get("remote")) != remote:
        sets["remote"] = remote
    exp_from = meta.get("exp_from") or ""
    if (
        not admin_set
        and exp_from != "admin"
        and j.get("experience") != "internship"
        and (j.get("experience") == "not_stated" or exp_from in ("title", "description"))
    ):
        got = facts.experience_from_text(summary)
        if got:
            want = {"experience": got["band"], "experience_min": got["min"], "experience_max": got["max"]}
            if any(j.get(k) != v for k, v in want.items()):
                sets.update(want)
                sets["collector.exp_from"] = "description"
                if why is not None:
                    why["sentence"] = got.get("sentence") or ""
    return sets


def _shown(j: dict[str, Any]) -> dict[str, Any]:
    return {"title": j.get("display_title") or split_title(str(j.get("title") or "")),
            "cities": list(j.get("locations") or []), "workType": j.get("work_type") or "",
            "experience": j.get("experience") or "not_stated"}  # fmt: skip


def _fresh(mode: Mode) -> dict[str, Any]:
    return {"_id": f"jobs_quality_{mode}", "mode": mode, "version": VERSION, "done": False, "last_id": "",
            "started_at": now(), "finished_at": None, "scanned": 0, "changed": 0,
            "counts": {"titles": 0, "cities": 0, "workTypes": 0, "experience": 0},
            "workMoves": {}, "bandsBefore": dict.fromkeys(REPORT_BANDS, 0),
            "bandsAfter": dict.fromkeys(REPORT_BANDS, 0), "samples": [], "biggest": [], "parts": "all",
            "failed": 0, "failures": []}  # fmt: skip


def _low(experience: str, years_min: int | None) -> int | None:
    if experience in ("fresher", "internship"):
        return 0
    if experience not in BAND_YEARS:
        return None
    return years_min if years_min is not None else BAND_YEARS[experience][0]


def _keep_biggest(st: dict[str, Any], j: dict[str, Any], sets: dict[str, Any], why: dict[str, Any]) -> None:
    """Keep the BIGGEST largest experience jumps (by the lowest years asked, before vs after)."""
    old, new = j.get("experience") or "not_stated", sets.get("experience")
    if not new or new == old:
        return
    a, b = _low(old, j.get("experience_min")), _low(new, sets.get("experience_min"))
    if a is None or b is None:
        return  # "not stated" -> a level is a fill, not a jump
    jump = abs(b - a)
    exp_from = (j.get("collector") or {}).get("exp_from") or ""
    title = j.get("display_title") or split_title(str(j.get("title") or ""))
    row = {"id": j["_id"], "slug": j.get("slug") or "", "title": title, "company": (j.get("company") or {}).get(
        "name", ""), "applyUrl": (j.get("apply") or {}).get("url") or "",
        "before": old, "after": new, "beforeYears": [j.get("experience_min"), j.get("experience_max")],
        "afterYears": [sets.get("experience_min"), sets.get("experience_max")], "jump": jump,
        "from": FROM.get(exp_from, exp_from), "sentence": why.get("sentence") or ""}  # fmt: skip
    big = st.setdefault("biggest", [])
    if len(big) < BIGGEST or jump > big[-1]["jump"]:
        big.append(row)
        big.sort(key=lambda r: (-r["jump"], r["id"]))
        del big[BIGGEST:]


def _tally(st: dict[str, Any], j: dict[str, Any], sets: dict[str, Any]) -> None:
    st["scanned"] += 1
    before = _shown(j)
    after_doc = {**j, **{k: v for k, v in sets.items() if "." not in k}}
    after = {**_shown(after_doc), "title": after_doc.get("display_title") or before["title"]}
    st["bandsBefore"][report_band(before["experience"], j.get("experience_min"))] += 1
    st["bandsAfter"][report_band(after["experience"], after_doc.get("experience_min"))] += 1
    if not sets:
        return
    moved = False
    for key, field in (("titles", "title"), ("cities", "cities"), ("workTypes", "workType"),
                       ("experience", "experience")):  # fmt: skip
        if before[field] != after[field]:
            st["counts"][key] += 1
            moved = True
    if before["workType"] != after["workType"]:
        k = f"{before['workType']}->{after['workType']}"
        st["workMoves"][k] = st["workMoves"].get(k, 0) + 1
    if moved:
        st["changed"] += 1
        if len(st["samples"]) < SAMPLES:
            st["samples"].append({"id": j["_id"], "slug": j.get("slug") or "", "company": (j.get("company") or {})
                                  .get("name", ""), "before": before, "after": after})  # fmt: skip


def write_sets(j: dict[str, Any], sets: dict[str, Any]) -> dict[str, Any]:
    """The $set to write: "collector.x" keys become one whole `collector` object when the job's collector is missing,
    null or not an object (MongoDB can't set a field inside null; 30 Nov, the stuck Apply)."""
    meta = j.get("collector")
    if isinstance(meta, dict) or not any(k.startswith("collector.") for k in sets):
        return sets
    out = {k: v for k, v in sets.items() if not k.startswith("collector.")}
    out["collector"] = {k.split(".", 1)[1]: v for k, v in sets.items() if k.startswith("collector.")}
    return out


def _failed(st: dict[str, Any], job_id: Any, why: str) -> None:
    st["failed"] = st.get("failed", 0) + 1
    rows = st.setdefault("failures", [])
    if len(rows) < FAILURES:
        rows.append({"id": job_id, "why": why[:200]})


async def state(db, mode: Mode) -> dict[str, Any] | None:
    return await db[SETTINGS].find_one({"_id": f"jobs_quality_{mode}"})


async def admin_levels(db) -> set[str]:
    """Jobs whose level an admin changed before admin edits were marked (the audit log's job.edit entries)."""
    rows = db[AUDIT_LOG].find({"action": "job.edit", "data.changed": "experience"}, {"target": 1})
    return {r["target"] async for r in rows if r.get("target")}


async def step(db, mode: Mode, *, restart: bool = False, budget_s: float = 20.0, batch: int = BATCH,
               parts: Parts = "all") -> dict[str, Any]:  # fmt: skip
    """Do as much of a run as fits in budget_s and save its place; call again until "done". A dry run writes no job;
    an apply run writes only what changes (parts "safe": titles, cities and work types, no experience). A finished run
    starts again from the top when called with restart (Dry run always does; Apply does after a finished apply, and
    carries on after an unfinished one with the same parts)."""
    async with _LOCK:
        st = await state(db, mode)
        if mode == "dry":
            parts = "all"  # a dry run always shows everything, experience included
        if (restart or not st or st.get("version") != VERSION or (mode == "apply" and st.get("done"))
                or st.get("parts", "all") != parts):  # fmt: skip
            st = _fresh(mode)
            st["parts"] = parts
        admins = await admin_levels(db)
        if st.get("done"):
            return st
        started = time.monotonic()
        while True:  # at least one batch a call, then as many as fit in the budget
            rows = [r async for r in db[JOBS].find({**QUERY, "_id": {"$gt": st["last_id"]}}, FIELDS)
                    .sort("_id", 1).limit(batch)]  # fmt: skip
            if not rows:
                st["done"], st["finished_at"] = True, now()
                break
            ops, ids = [], []
            for r in rows:
                why: dict[str, Any] = {}
                try:
                    sets = plan(r, admin_set=r["_id"] in admins, why=why)
                except Exception as e:  # one odd job never stops the run: it is listed instead
                    _failed(st, r["_id"], f"rules: {type(e).__name__}: {e}")
                    continue
                if parts == "safe":
                    sets = {k: v for k, v in sets.items() if k not in EXPERIENCE_KEYS}
                _tally(st, r, sets)
                _keep_biggest(st, r, sets, why)
                if sets and mode == "apply":
                    ops.append(
                        UpdateOne(
                            {"_id": r["_id"]}, {"$set": {**write_sets(r, sets), "quality": {"v": VERSION, "at": now()}}}
                        )
                    )
                    ids.append(r["_id"])
            if ops:
                try:
                    await db[JOBS].bulk_write(ops, ordered=False)  # unordered: the others are written anyway
                except BulkWriteError as e:
                    for err in e.details.get("writeErrors") or []:
                        _failed(st, ids[err["index"]], str(err.get("errmsg") or err.get("code")))
            st["last_id"] = rows[-1]["_id"]
            if len(rows) < batch:
                st["done"], st["finished_at"] = True, now()
            await db[SETTINGS].replace_one({"_id": st["_id"]}, st, upsert=True)
            if st["done"] or time.monotonic() - started >= budget_s:
                break
            del rows, ops
        await db[SETTINGS].replace_one({"_id": st["_id"]}, st, upsert=True)
        return st


async def run(db, mode: Mode, batch: int = BATCH, parts: Parts = "all") -> dict[str, Any]:
    """A whole run to the end (the command line)."""
    st = await step(db, mode, restart=mode == "dry", batch=batch, parts=parts)
    while not st["done"]:
        st = await step(db, mode, batch=batch, parts=parts)
    return st


def out(st: dict[str, Any] | None) -> dict[str, Any] | None:
    """A run's report for Admin (camelCase, dates as ms)."""
    from app.me.service import ms

    if not st:
        return None
    return {"mode": st["mode"], "done": st["done"], "startedAt": ms(st.get("started_at")),
            "finishedAt": ms(st.get("finished_at")), "scanned": st["scanned"], "changed": st["changed"],
            "counts": st["counts"], "workMoves": st["workMoves"], "bandsBefore": st["bandsBefore"],
            "bandsAfter": st["bandsAfter"], "samples": st["samples"], "biggest": st.get("biggest") or [],
            "parts": st.get("parts", "all"), "failed": st.get("failed", 0),
            "failures": st.get("failures") or []}  # fmt: skip


# --- Admin -> Jobs -> Data quality ------------------------------------------------------------------------------------
#   GET  /api/admin/jobs-quality                     the last dry run and the last apply run
#   POST /api/admin/jobs-quality/dry-run {restart}    a dry run's next step (restart: from the top); nothing written
#   POST /api/admin/jobs-quality/apply {confirm, parts} an apply run's next step; confirm must be "apply"; parts
#                                                     "safe": titles, cities and work types only (experience later)

router = APIRouter(prefix="/api/admin/jobs-quality", tags=["admin jobs"])


class StepIn(CamelModel):
    restart: bool = False
    confirm: str = ""
    parts: Parts = "all"


@router.get("")
async def latest(db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    return {"dry": out(await state(db, "dry")), "apply": out(await state(db, "apply"))}


@router.post("/dry-run")
async def dry_run(body: StepIn, db: DB, _: AdminAuth("jobs")) -> dict[str, Any]:
    return out(await step(db, "dry", restart=body.restart)) or {}


@router.post("/apply")
async def apply(body: StepIn, request: Request, db: DB, auth: AdminAuth("jobs")) -> dict[str, Any]:
    if body.confirm != "apply":
        raise ApiError(400, "confirm", 'Confirm the change: send confirm "apply".')
    st = await step(db, "apply", parts=body.parts)
    if st["done"]:
        await audit(db, auth.user.id, "job.quality_apply", target=None,
                    data={"scanned": st["scanned"], "changed": st["changed"], "parts": body.parts, **st["counts"],
                          "failed": st.get("failed", 0)},
                    ip=client_ip(request))  # fmt: skip
    return out(st) or {}


def report_text(st: dict[str, Any]) -> str:
    """A run's report as plain text (the command line)."""
    head = "DRY RUN (nothing written)" if st["mode"] == "dry" else "APPLIED"
    if st["mode"] == "apply" and st.get("parts") == "safe":
        head += " (titles, cities and work types only)"
    c = st["counts"]
    lines = [
        f"{head}: {st['scanned']} careers-site jobs read, {st['changed']} would change"
        if st["mode"] == "dry"
        else f"{head}: {st['scanned']} careers-site jobs read, {st['changed']} changed",
        f"  titles {c['titles']} · cities {c['cities']} · work types {c['workTypes']} · experience {c['experience']}",
        "  work type moves: " + (", ".join(f"{k} {v}" for k, v in sorted(st["workMoves"].items())) or "none"),
        "  experience band   before  after",
    ]
    for b in REPORT_BANDS:
        lines.append(f"    {b:<14} {st['bandsBefore'][b]:>7} {st['bandsAfter'][b]:>6}")
    if st.get("failed"):
        lines.append(f"  not written: {st['failed']} jobs")
        lines += [f"    {f['id']}: {f['why']}" for f in st.get("failures") or []]
    lines.append(f"  samples ({len(st['samples'])}):")
    for s in st["samples"]:
        b, a = s["before"], s["after"]
        diff = [f"{k}: {b[k]!r} -> {a[k]!r}" for k in ("title", "cities", "workType", "experience") if b[k] != a[k]]
        lines.append(f"    [{s['company']}] " + " | ".join(diff))
    if st.get("biggest"):
        lines.append(f"  biggest experience changes ({len(st['biggest'])}):")
        for r in st["biggest"]:
            lines.append(f"    [{r['company']}] {r['title']}: {r['before']} -> {r['after']} (was: {r['from']})")
            lines.append(f"      read: {r['sentence']!r}")
    return "\n".join(lines)
