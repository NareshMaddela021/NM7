"""1 Dec: job level against the person's level, in one place. Used by the quick start's "Jobs matched for you" (GET
/api/jobs?level=..., level=me works it out for the signed-in person), "Your first pick" and Auto Apply (1.0 and 2.0:
engine.level_ok).

The job's level: its years (experience_min, else its experience band) where it states them, and the words of its title
(Senior, Lead, Manager, Head, ...; Intern, Trainee, ...). Words that only look like a level are not counted: "Senior
Living", "Senior Care", "Lead Generation", and the company's own name inside the title ("Senior Infotech").
"Associate" is not a senior word.

The person's level ("internship" / "fresher" / "0_1" / "1_3" / "3_5" / "5_8" / "8_plus", or "" when not known):
their dated work (Job Profile, else resume), else the level they picked (quick start, Auto Apply rules, job alert),
else a student / fresher sign (the student role, a target role such as "Junior Data Analyst" or "Intern", or a
resume with education and no work at all). Never guessed past that: "" hides nothing.

What each level never sees:
  internship, fresher, 0_1   senior titles, jobs asking 3+ years
  1_3                        senior titles, jobs asking 5+ years
  3_5                        top titles (Head, Director, VP, ...), jobs asking 8+ years, internships
  5_8                        jobs asking 12+ years, internships and fresher jobs
  8_plus                     internships, fresher and 0-1 year jobs
and rank() puts the jobs at their own level first (students and freshers: internship, fresher, 0-2 years).
"""

from __future__ import annotations

import re
from typing import Any

from app.jobs.model import BAND_YEARS

_SENIOR = (
    r"\b(?:senior(?!\s+(?:living|care|citizens?|homes?|school|secondary))|sr|lead(?!\s*-?\s*gen)|manager|head|"
    r"principal|director|architect|vp|vice\s+president|chief|avp|staff\s+engineer)\b"
)
_TOP = r"\b(?:head|principal|director|vp|vice\s+president|chief|avp)\b"
_INTERN = r"\b(?:intern|interns|internship|trainee|apprentice|apprenticeship|fresher|freshers)\b"
SENIOR = re.compile(_SENIOR, re.I)
TOP = re.compile(_TOP, re.I)
INTERN = re.compile(_INTERN, re.I)
# a target role or headline that says the person is starting out
_STARTING = re.compile(r"\b(?:junior|jr|intern|internship|trainee|fresher|freshers|entry[\s-]level|graduate)\b", re.I)

EARLY = ("internship", "fresher", "student", "0_1")
LEVELS = ("internship", "fresher", "0_1", "1_3", "3_5", "5_8", "8_plus")
_TO_LEVEL = {"student": "fresher", "8_12": "8_plus", "12_15": "8_plus", "15_plus": "8_plus", "3_plus": "3_5"}
_ORDER = {lv: n for n, lv in enumerate(LEVELS)}
# the most years a job may ask for at each level (a job asking this many or more is hidden)
MAX_NEED = {"internship": 3, "fresher": 3, "0_1": 3, "1_3": 5, "3_5": 8, "5_8": 12}
# the job bands hidden for experienced people (too junior for them)
TOO_JUNIOR = {"3_5": ("internship",), "5_8": ("internship", "fresher"), "8_plus": ("internship", "fresher", "0_1")}
_NEAR = {
    "internship": ("internship", "fresher", "0_1"), "fresher": ("internship", "fresher", "0_1"),
    "0_1": ("internship", "fresher", "0_1"), "1_3": ("0_1", "1_3"), "3_5": ("1_3", "3_5", "3_plus"),
    "5_8": ("3_5", "3_plus", "5_8"), "8_plus": ("5_8", "8_12", "12_15", "15_plus"),
}  # fmt: skip
MIN_COMPANY = 4  # a company name shorter than this is never taken out of the title ("EY" is in many words)


def norm(level: str | None) -> str:
    """A level as the person or the page gave it ("8_12" -> "8_plus", "student" -> "fresher"); "" when unknown."""
    lv = _TO_LEVEL.get(str(level or ""), str(level or ""))
    return lv if lv in _ORDER else ""


def lowest(levels: list[str] | tuple[str, ...]) -> str:
    """The lowest of the levels someone picked ("" when none is a level)."""
    known = [norm(x) for x in levels or [] if norm(x)]
    return min(known, key=_ORDER.__getitem__) if known else ""


def from_years(years: float | None) -> str:
    if years is None:
        return ""
    return "0_1" if years < 1 else "1_3" if years < 3 else "3_5" if years < 5 else "5_8" if years < 8 else "8_plus"


def person_level(
    years: float | None = None,
    has_work: bool | None = None,
    picked: list[str] | tuple[str, ...] = (),
    roles: list[str] | tuple[str, ...] = (),
    student: bool = False,
    has_edu: bool = False,
) -> str:
    """The person's level from what they gave us (see the module's notes); "" when it isn't clear."""
    if years:
        return from_years(years)
    if lv := lowest(picked):
        return lv
    if student or any(_STARTING.search(str(r or "")) for r in roles or []):
        return "fresher"
    if has_work is False and has_edu:
        return "fresher"
    return ""  # work without dates, or nothing to go by: not known


# --- the job --------------------------------------------------------------------------------------------------------


def _title(j: dict[str, Any]) -> str:
    """The stored title with the company's own name taken out ("Analyst - Senior Infotech" -> "analyst - ")."""
    t = str(j.get("title") or "").lower()
    c = str((j.get("company") or {}).get("name") or "").lower().strip()
    return t.replace(c, " ") if len(c) >= MIN_COMPANY else t


def need(j: dict[str, Any]) -> float | None:
    """The fewest years the job asks for, when it says (experience_min first, else its band)."""
    lo = j.get("experience_min")
    if isinstance(lo, int | float) and not isinstance(lo, bool):
        return float(lo)
    b = BAND_YEARS.get(str(j.get("experience") or ""))
    return float(b[0]) if b else None


def is_intern(j: dict[str, Any]) -> bool:
    if j.get("job_type") == "internship" or j.get("experience") == "internship":
        return True
    return need(j) is None and INTERN.search(_title(j)) is not None


def hidden(level: str, j: dict[str, Any], picked: list[str] | tuple[str, ...] = ()) -> bool:
    """Whether a person at this level should not be shown (or sent to) this job. picked: the levels they chose
    themselves in their Auto Apply rules; a job below them stays open when they picked its level."""
    lv = norm(level)
    if not lv:
        return False
    n = need(j)
    if lv in MAX_NEED and n is not None and n >= MAX_NEED[lv]:
        return True
    title = _title(j)
    if lv in ("internship", "fresher", "0_1", "1_3") and SENIOR.search(title):
        return True
    if lv == "3_5" and TOP.search(title):
        return True
    if lv in TOO_JUNIOR:
        band, intern = j.get("experience"), is_intern(j)
        too_low = band in TOO_JUNIOR[lv] or j.get("job_type") == "internship" or (intern and lv != "3_5")
        chose = band in (picked or ()) or (intern and "internship" in (picked or ()))
        if too_low and not chose:
            return True
    return False


def rank(level: str, j: dict[str, Any]) -> int:
    """0: the job is at the person's own level; 1: it doesn't say; 2: a level next to theirs."""
    lv = norm(level)
    if not lv:
        return 1
    if lv in ("internship", "fresher", "0_1"):
        hi = j.get("experience_max")
        if is_intern(j) or (isinstance(hi, int | float) and hi <= 2) or INTERN.search(_title(j)):
            return 0
    if str(j.get("experience") or "") in _NEAR[lv]:
        return 0
    return 1 if need(j) is None else 2


# --- the same rule in the database (GET /api/jobs?level=...) ---------------------------------------------------------


def _title_not(pattern: str) -> dict[str, Any]:
    """The stored title, without the company's own name, doesn't match the pattern (as _title() does)."""
    company = {"$toLower": {"$ifNull": ["$company.name", ""]}}
    find = {"$cond": [{"$gte": [{"$strLenCP": {"$trim": {"input": company}}}, MIN_COMPANY]},
                      {"$trim": {"input": company}}, "~~no company~~"]}  # fmt: skip
    title = {"$replaceAll": {"input": {"$toLower": {"$ifNull": ["$title", ""]}}, "find": find, "replacement": " "}}
    return {"$expr": {"$not": [{"$regexMatch": {"input": title, "regex": pattern, "options": "i"}}]}}


def _need_below(n: int) -> dict[str, Any]:
    """The job doesn't ask for n or more years (its experience_min, else its band)."""
    bands = [b for b, (lo, _hi) in BAND_YEARS.items() if lo >= n]
    return {
        "$or": [
            {"experience_min": {"$type": "number", "$lt": n}},
            {"$and": [{"experience_min": {"$not": {"$type": "number"}}}, {"experience": {"$nin": bands}}]},
        ]
    }


def db_filter(level: str) -> list[dict[str, Any]]:
    """hidden() as database filters (no picked levels: the job board's quick start results)."""
    lv = norm(level)
    if not lv:
        return []
    out: list[dict[str, Any]] = []
    if lv in MAX_NEED:
        out.append(_need_below(MAX_NEED[lv]))
    if lv in ("internship", "fresher", "0_1", "1_3"):
        out.append(_title_not(_SENIOR))
    if lv == "3_5":
        out.append(_title_not(_TOP))
    if lv in TOO_JUNIOR:
        out.append({"experience": {"$nin": list(TOO_JUNIOR[lv])}})
        out.append({"job_type": {"$ne": "internship"}})
        if lv != "3_5":  # an intern / trainee title on a job that gives no years
            stated = {"$or": [{"experience_min": {"$type": "number"}},
                              {"experience": {"$in": list(BAND_YEARS)}}]}  # fmt: skip
            out.append({"$or": [stated, _title_not(_INTERN)]})
    return out


# --- the signed-in person ------------------------------------------------------------------------------------------


async def level_for(db, u: dict[str, Any]) -> str:
    """The person's level for GET /api/jobs?level=me and the quick start's results."""
    from app.core.db import JOB_PROFILES, RESUMES
    from app.jobsearch.score import Resume
    from app.setup.understood import months_of

    uid = u["_id"]
    prof = ((await db[JOB_PROFILES].find_one({"_id": uid}, {"data": 1})) or {}).get("data") or {}
    used: set[int] = set()
    for e in prof.get("exp") or []:
        used |= months_of(e or {})
    years: float | None = len(used) / 12 if used else None
    res = await db[RESUMES].find_one({"user_id": uid, "active": True}) or await db[RESUMES].find_one(
        {"user_id": uid}, sort=[("updated_at", -1)]
    )
    r = Resume((res or {}).get("data") or {}) if res else None
    if not years and r is not None and r.years:
        years = r.years
    has_work = (bool(prof.get("exp")) or bool(r and r.roles)) if (prof or r) else None
    has_edu = bool(prof.get("edu")) or bool(r and r.edu)
    setup = u.get("setup") or {}
    s = (setup.get("jobseeker") or {}).get("answers") or {}
    picked = [x for x in [s.get("experience")] if x]
    picked += list((u.get("auto_apply") or {}).get("experience") or []) + list(
        (u.get("job_alert") or {}).get("experience") or []
    )
    roles = [u.get("target_role") or "", *(s.get("roles") or []), s.get("job") or ""]
    roles += [str((prof.get("personal") or {}).get("headline") or "")]
    student = "student" in (u.get("roles") or []) or bool(setup.get("student"))
    return person_level(years, has_work, picked, roles, student, has_edu)
