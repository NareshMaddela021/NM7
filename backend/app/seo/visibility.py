"""AI visibility log (Admin → SEO): each month a person asks ChatGPT, Perplexity and Google (AI Overview) the key
questions by hand, 3 tries each, and writes down whether Nm7 was cited, who was cited instead, and a note.

Manual logging only: Nm7 never queries, scrapes or automates those engines. The question list lives in the
settings document "seo" (editable by the owner, audit-logged); log rows keep their question's id, so editing or
removing a question never rewrites past months.
"""

import re
import secrets
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from app.core.db import AI_VISIBILITY, SETTINGS
from app.core.time import IST, now

SEO = "seo"  # the settings document: {questions: [{id, text}], referrals_on: bool}
ENGINES = {"chatgpt": "ChatGPT", "perplexity": "Perplexity", "google_aio": "Google AI Overview"}
TRIES = 3
MAX_QUESTIONS = 40
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

DEFAULT_QUESTIONS = [
    "best AI auto apply job tool in India for freshers",
    "free resume builder and job portal for freshers in India",
    "what is nm7.si",
    "free ATS resume checker for freshers in India",
    "how to check if an offer letter is fake",
    "how to do NSR registration",
    "best job portal for freshers in India",
    "AI resume builder free India",
    "how to write a resume for freshers with no experience",
    "ATS friendly resume format for freshers",
    "how to add projects on a resume",
    "how to find verified jobs and avoid job scams in India",
    "resume review by an expert in India",
    "free AI mock interview practice India",
    "LinkedIn profile tips for freshers in India",
    "how to get a job as a fresher in India",
    "placement portal for colleges in India",
    "AI in talent acquisition India",
    "Concentrix hiring process for freshers",
    "is nm7.si safe and legit",
]


def _qid(i: int) -> str:
    return f"q{i + 1:02d}"


def defaults() -> list[dict[str, str]]:
    return [{"id": _qid(i), "text": t} for i, t in enumerate(DEFAULT_QUESTIONS)]


async def get_doc(db: AsyncDatabase) -> dict[str, Any]:
    doc = await db[SETTINGS].find_one({"_id": SEO}) or {}
    return {"questions": doc.get("questions") or defaults(), "referrals_on": bool(doc.get("referrals_on"))}


async def save(db: AsyncDatabase, changes: dict[str, Any]) -> None:
    await db[SETTINGS].update_one({"_id": SEO}, {"$set": changes}, upsert=True)


def merge_questions(old: list[dict[str, str]], new: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The edited list: rows that keep a known id keep it (past log rows still point at them); new rows get a fresh
    id. Blank texts are dropped, duplicates (case-insensitive) kept once."""
    known = {q["id"] for q in old}
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for q in new:
        text = " ".join(str(q.get("text") or "").split())[:200]
        if not text or text.lower() in seen:
            continue
        seen.add(text.lower())
        qid = q.get("id") if q.get("id") in known else None
        out.append({"id": qid or f"q{secrets.token_hex(4)}", "text": text})
    return out


def this_month() -> str:
    return now().astimezone(IST).strftime("%Y-%m")


def month_ok(month: str) -> bool:
    return bool(MONTH_RE.match(month)) and month <= this_month()


def prev_months(month: str, n: int) -> list[str]:
    """`month` and the n-1 months before it, oldest first."""
    y, m = int(month[:4]), int(month[5:])
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return out[::-1]


def cell_id(month: str, q: str, engine: str, try_: int) -> str:
    return f"{month}|{q}|{engine}|{try_}"


def shares(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per engine: tries logged (cited yes or no), cited, and the share cited in whole percent (None: none logged)."""
    out = {}
    for e in ENGINES:
        mine = [r for r in rows if r["engine"] == e and r.get("cited") is not None]
        cited = sum(1 for r in mine if r["cited"])
        out[e] = {"logged": len(mine), "cited": cited, "share": round(100 * cited / len(mine)) if mine else None}
    return out


def trend(rows: list[dict[str, Any]], months: list[str]) -> list[dict[str, Any]]:
    """One entry per month (oldest first) with each engine's share, and the change from the month before."""
    out: list[dict[str, Any]] = []
    for m in months:
        s = shares([r for r in rows if r["month"] == m])
        if out:
            for e, v in s.items():
                before = out[-1]["engines"][e]["share"]
                v["change"] = None if v["share"] is None or before is None else v["share"] - before
        else:
            for v in s.values():
                v["change"] = None
        out.append({"month": m, "engines": s})
    return out


async def month_view(db: AsyncDatabase, month: str) -> dict[str, Any]:
    doc = await get_doc(db)
    months = prev_months(month, 6)
    rows = await db[AI_VISIBILITY].find({"month": {"$in": months}}).to_list(None)
    cells = [
        {"q": r["q"], "engine": r["engine"], "try": r["try"], "cited": r.get("cited"), "who": r.get("who", ""),
         "note": r.get("note", "")}
        for r in rows
        if r["month"] == month
    ]  # fmt: skip
    return {
        "month": month,
        "thisMonth": this_month(),
        "questions": doc["questions"],
        "engines": [{"key": k, "label": v} for k, v in ENGINES.items()],
        "tries": TRIES,
        "cells": cells,
        "summary": shares([r for r in rows if r["month"] == month]),
        "trend": trend(rows, months),
    }
