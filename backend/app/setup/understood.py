"""Batch P1b: "What Nm7 understood", the card shown right after the job seeker's one-screen onboarding and on the /me
home until the person closes it. Everything comes from what the person gave us; nothing is guessed:

  current role       the latest job on the Job Profile (its title), else the Job Profile's headline
  years              the months of dated work on the Job Profile (overlapping jobs counted once); none when no job
                     has dates
  target role, city  the onboarding answers (the first target role; the first city, or remote)
  join time          the notice period answered (Auto Apply's notice period / Ready to join's notice days)
  skills by years    each skill on the Job Profile, with the years the resume itself shows for it: a number written
                     next to the skill ("Python (3 years)"), else the dated jobs whose title or lines name the skill.
                     A skill no dated job names is shown without years: years are never made up
  pay                the expected pay answered (Ready to join's salary)

  GET  /api/me/setup/jobseeker/understood            the card (show: false once closed)
  POST /api/me/setup/jobseeker/understood/dismiss    close it (it stays closed; the Edit link still opens onboarding)
"""

import re
from datetime import date
from typing import Any

from app.core.db import JOB_PROFILES, USERS
from app.core.time import now
from app.me.service import ms
from app.setup import steps as S

MAX_SKILLS = 30
_YEARS_IN = re.compile(r"\(?\s*(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\s*\)?", re.I)


def _month(v: str, end: bool = False) -> int | None:
    """'2021-04' → a month number; '2021' → January (or December for an end); anything else → None."""
    m = re.match(r"^(\d{4})(?:-(\d{1,2}))?", str(v or "").strip())
    if not m:
        return None
    y, mo = int(m.group(1)), int(m.group(2) or (12 if end else 1))
    if not (1950 <= y <= 2100 and 1 <= mo <= 12):
        return None
    return y * 12 + mo - 1


def months_of(e: dict[str, Any], today: date | None = None) -> set[int]:
    """The months one job covers (empty when it has no usable start date)."""
    start = _month(e.get("from", ""))
    if start is None:
        return set()
    t = today or now().date()
    end = t.year * 12 + t.month - 1 if e.get("current") or not e.get("to") else _month(e.get("to", ""), end=True)
    if end is None or end < start:
        return set()
    return set(range(start, end + 1))


def _years(months: int) -> int | None:
    return months // 12 if months else None


def _skills(p: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for g in p.get("skillGroups") or []:
        for s in str((g or {}).get("value") or "").split(","):
            s = " ".join(s.split())
            if s and s.lower() not in (o.lower() for o in out):
                out.append(s)
    return out[:MAX_SKILLS]


def _named(skill: str, text: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(skill.lower())}(?![a-z0-9])", text) is not None


def skills_by_years(p: dict[str, Any], today: date | None = None) -> list[dict[str, Any]]:
    """[{years: n | None, skills: [...]}], most years first; the skills without years last."""
    jobs = [(months_of(e, today), f"{e.get('title') or ''}\n{e.get('description') or ''}".lower())
            for e in p.get("exp") or [] if e]  # fmt: skip
    groups: dict[int | None, list[str]] = {}
    for raw in _skills(p):
        name, years = raw, None
        if m := _YEARS_IN.search(raw):
            years = int(float(m.group(1)))
            name = " ".join(_YEARS_IN.sub("", raw).split()).strip(" -:") or raw
        else:
            used: set[int] = set()
            for months, text in jobs:
                if months and _named(raw, text):
                    used |= months
            years = _years(len(used))
        groups.setdefault(years, []).append(name)
    known = sorted((k for k in groups if k is not None), reverse=True)
    return [{"years": k, "skills": groups[k]} for k in [*known, *([None] if None in groups else [])]]


def current_role(p: dict[str, Any]) -> str:
    """The latest job's title (a current one first, else the latest start), else the headline."""
    exp = [e for e in p.get("exp") or [] if e and (e.get("title") or "").strip()]
    if exp:
        best = max(exp, key=lambda e: (bool(e.get("current")), _month(e.get("from", "")) or 0))
        return " ".join(best["title"].split())[:80]
    return " ".join(str((p.get("personal") or {}).get("headline") or "").split())[:80]


def total_years(p: dict[str, Any], today: date | None = None) -> int | None:
    """Whole years of dated work (overlapping jobs counted once); None when no job has dates; 0 under a year."""
    used: set[int] = set()
    for e in p.get("exp") or []:
        used |= months_of(e or {}, today)
    return len(used) // 12 if used else None


async def card(db, uid: str) -> dict[str, Any]:
    from app.setup.store import existing, switches_for

    u = await db[USERS].find_one({"_id": uid}) or {}
    saved = (u.get("setup") or {}).get("jobseeker") or {}
    # the saved answers, and what existing data gives (Ready to join's pay, Auto Apply's notice period, ...)
    a = {**(await existing(db, u, "jobseeker", await switches_for(db, uid))), **(saved.get("answers") or {})}
    p = ((await db[JOB_PROFILES].find_one({"_id": uid}, {"data": 1})) or {}).get("data") or {}
    pay = a.get("pay") if (a.get("pay") or {}).get("amount") else None
    roles = a.get("roles") or ([a["job"]] if a.get("job") else [])
    notice = a.get("notice") if a.get("notice") in S.NOTICE_DAYS else None
    return {
        "show": bool(saved.get("done_at")) and not saved.get("understood_closed_at"),
        "done": bool(saved.get("done_at")),
        "role": current_role(p),
        "years": total_years(p),
        "target": roles[0] if roles else "",
        "targets": roles,
        "city": (a.get("cities") or [""])[0],
        "remote": bool(a.get("remote")),
        "notice": notice,
        "noticeDays": S.NOTICE_DAYS[notice] if notice else None,
        "skills": skills_by_years(p),
        "pay": {"amount": pay["amount"], "unit": pay.get("unit") or "month"} if pay else None,
        "closedAt": ms(saved.get("understood_closed_at")),
    }


async def close(db, uid: str) -> None:
    await db[USERS].update_one({"_id": uid}, {"$set": {"setup.jobseeker.understood_closed_at": now()}})
