"""Round Q: the one-time tidy of careers-site (collector) jobs already on the board, with a dry run first.

For every collector job it works out what round Q's rules say (app/jobs/titles.py clean_title, app/jobs/facts.py):
  display_title   the clean title pages show (the stored title is never changed: search uses all of it)
  locations       the city the title or summary names when the location field named another one
  work_type       remote / hybrid only when the posting says so, else on-site (and `remote` with it)
  experience      the years the summary asks for (experience_min / experience_max) when the level was "not stated"
                  or only a hint from the title; never a level the collector sent as years or one an admin set

  python -m app.cli jobs-quality --dry-run      what would change (nothing is written)
  python -m app.cli jobs-quality --apply        write it
  Admin -> Jobs -> Data quality                  the same, with Dry run and Apply buttons

Batched (BATCH jobs a read, only the fields it needs), so memory stays flat on a small server; a run does as much as
fits in a time budget and keeps its place in settings (_id "jobs_quality_<mode>"), so the next call carries on where
it stopped (resumable). Idempotent: the rules read the job as it is, so a second Apply changes nothing.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Literal

from fastapi import APIRouter, Request
from pymongo import UpdateOne

from app.admin.deps import AdminAuth
from app.audit import audit
from app.auth.sessions import client_ip
from app.core.db import DB, JOBS, SETTINGS
from app.core.errors import ApiError
from app.core.schemas import CamelModel
from app.core.time import now
from app.jobs import facts
from app.jobs.model import BAND_YEARS
from app.jobs.titles import clean_title, split_title

Mode = Literal["dry", "apply"]
BATCH = 200
SAMPLES = 30
VERSION = 1
FIELDS = {"title": 1, "display_title": 1, "description": 1, "locations": 1, "work_type": 1, "remote": 1,
          "experience": 1, "experience_min": 1, "experience_max": 1, "slug": 1, "company.name": 1,
          "collector.location": 1, "collector.exp_from": 1, "status": 1}  # fmt: skip
QUERY = {"source": "collector", "status": {"$in": ["active", "review", "paused"]}}
REPORT_BANDS = ("fresher", "0-2", "2-5", "5-10", "10+", "not stated")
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


def plan(j: dict[str, Any]) -> dict[str, Any]:
    """The $set round Q's rules give this job ({} when it is already right). Pure: reads only the job."""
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
    if j.get("experience") != "internship" and (
        j.get("experience") == "not_stated" or exp_from in ("title", "description")
    ):
        got = facts.experience_from_text(summary)
        if got:
            want = {"experience": got["band"], "experience_min": got["min"], "experience_max": got["max"]}
            if any(j.get(k) != v for k, v in want.items()):
                sets.update(want)
                sets["collector.exp_from"] = "description"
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
            "bandsAfter": dict.fromkeys(REPORT_BANDS, 0), "samples": []}  # fmt: skip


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


async def state(db, mode: Mode) -> dict[str, Any] | None:
    return await db[SETTINGS].find_one({"_id": f"jobs_quality_{mode}"})


async def step(db, mode: Mode, *, restart: bool = False, budget_s: float = 20.0, batch: int = BATCH) -> dict[str, Any]:
    """Do as much of a run as fits in budget_s and save its place; call again until "done". A dry run writes no job;
    an apply run writes only what changes. A finished run starts again from the top when called with restart (Dry
    run always does; Apply does after a finished apply, and carries on after an unfinished one)."""
    async with _LOCK:
        st = await state(db, mode)
        if restart or not st or st.get("version") != VERSION or (mode == "apply" and st.get("done")):
            st = _fresh(mode)
        if st.get("done"):
            return st
        started = time.monotonic()
        while True:  # at least one batch a call, then as many as fit in the budget
            rows = [r async for r in db[JOBS].find({**QUERY, "_id": {"$gt": st["last_id"]}}, FIELDS)
                    .sort("_id", 1).limit(batch)]  # fmt: skip
            if not rows:
                st["done"], st["finished_at"] = True, now()
                break
            ops = []
            for r in rows:
                sets = plan(r)
                _tally(st, r, sets)
                if sets and mode == "apply":
                    ops.append(UpdateOne({"_id": r["_id"]}, {"$set": {**sets, "quality": {"v": VERSION, "at": now()}}}))
            if ops:
                await db[JOBS].bulk_write(ops, ordered=False)
            st["last_id"] = rows[-1]["_id"]
            if len(rows) < batch:
                st["done"], st["finished_at"] = True, now()
            await db[SETTINGS].replace_one({"_id": st["_id"]}, st, upsert=True)
            if st["done"] or time.monotonic() - started >= budget_s:
                break
            del rows, ops
        await db[SETTINGS].replace_one({"_id": st["_id"]}, st, upsert=True)
        return st


async def run(db, mode: Mode, batch: int = BATCH) -> dict[str, Any]:
    """A whole run to the end (the command line)."""
    st = await step(db, mode, restart=mode == "dry", batch=batch)
    while not st["done"]:
        st = await step(db, mode, batch=batch)
    return st


def out(st: dict[str, Any] | None) -> dict[str, Any] | None:
    """A run's report for Admin (camelCase, dates as ms)."""
    from app.me.service import ms

    if not st:
        return None
    return {"mode": st["mode"], "done": st["done"], "startedAt": ms(st.get("started_at")),
            "finishedAt": ms(st.get("finished_at")), "scanned": st["scanned"], "changed": st["changed"],
            "counts": st["counts"], "workMoves": st["workMoves"], "bandsBefore": st["bandsBefore"],
            "bandsAfter": st["bandsAfter"], "samples": st["samples"]}  # fmt: skip


# --- Admin -> Jobs -> Data quality ------------------------------------------------------------------------------------
#   GET  /api/admin/jobs-quality                     the last dry run and the last apply run
#   POST /api/admin/jobs-quality/dry-run {restart}    a dry run's next step (restart: from the top); nothing written
#   POST /api/admin/jobs-quality/apply {confirm}      an apply run's next step; confirm must be "apply"

router = APIRouter(prefix="/api/admin/jobs-quality", tags=["admin jobs"])


class StepIn(CamelModel):
    restart: bool = False
    confirm: str = ""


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
    st = await step(db, "apply")
    if st["done"]:
        await audit(db, auth.user.id, "job.quality_apply", target=None,
                    data={"scanned": st["scanned"], "changed": st["changed"], **st["counts"]},
                    ip=client_ip(request))  # fmt: skip
    return out(st) or {}


def report_text(st: dict[str, Any]) -> str:
    """A run's report as plain text (the command line)."""
    head = "DRY RUN (nothing written)" if st["mode"] == "dry" else "APPLIED"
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
    lines.append(f"  samples ({len(st['samples'])}):")
    for s in st["samples"]:
        b, a = s["before"], s["after"]
        diff = [f"{k}: {b[k]!r} -> {a[k]!r}" for k in ("title", "cities", "workType", "experience") if b[k] != a[k]]
        lines.append(f"    [{s['company']}] " + " | ".join(diff))
    return "\n".join(lines)
