"""p3a "Verified first" in Hire now: candidates with skill evidence rank first on the same match, with a "Verified"
label and "Ready to join in N days".

Verified = a current "Skill verified" badge (Vetting V2: skill check AND practical task passed, not expired, not held
back after an integrity review) that the candidate chose to share with companies (the same per-skill "share" switch
as their skill check results), AND a complete profile (Vetting V1 level "Profile ready" or above: complete resume,
ATS 60+, expected salary, notice period and a city or remote in Ready to join).

Only skill evidence decides it: never name, gender, age, religion, caste, college, language or where someone is from
(the Vetting Trust T12 rules). It is a tie-break inside the existing order, never a filter on its own: unverified
people are still shown, and a company may choose "Verified only". An integrity flag never removes anyone: a held
badge only stops counting as verified.

Ready to join in N days: from the candidate's own Ready to join record — the earliest join date if they gave one,
else their notice period. Unknown (neither saved): nothing is shown; never a guess.
"""

from datetime import date, datetime
from typing import Any

from app.core.db import SKILL_ATTEMPTS
from app.core.time import IST, now


def ready_in_days(p: dict[str, Any] | None, t: datetime | None = None) -> int | None:
    """Days until the candidate can join (0 = now), from their join date, else their notice period; None if unknown."""
    p = p or {}
    jd = p.get("join_date")
    if jd:
        try:
            return max(0, (date.fromisoformat(jd) - (t or now()).astimezone(IST).date()).days)
        except ValueError:
            return None
    n = p.get("notice_days")
    return int(n) if isinstance(n, int) and n >= 0 else None


def live(badge: dict[str, Any], t: datetime) -> bool:
    """A badge that counts now: not expired and not held back by an integrity review."""
    return not badge.get("held") and bool(badge.get("expires_at")) and badge["expires_at"] > t


async def shared_skills(db, badges: dict[str, list[dict[str, Any]]], t: datetime) -> dict[str, list[str]]:
    """user id -> the skills of their live badges they agreed to share (a shared, finished attempt of that skill)."""
    want = {(uid, b["test"]) for uid, bs in badges.items() for b in bs if live(b, t)}
    if not want:
        return {}
    q = {"user_id": {"$in": list({u for u, _ in want})}, "share": True, "submitted_at": {"$ne": None}}
    ok = {(a["user_id"], a["skill"]) async for a in db[SKILL_ATTEMPTS].find(q, {"user_id": 1, "skill": 1})}
    out: dict[str, list[str]] = {}
    for uid, skill in sorted(want & ok):
        out.setdefault(uid, []).append(skill)
    return out


def label(shared: list[str] | None, level: int) -> dict[str, Any] | None:
    """{skills} when the candidate counts as Verified (shared live badge and a complete profile), else None."""
    return {"skills": list(shared)} if shared and level >= 1 else None


def first(row: dict[str, Any]) -> int:
    """The tie-break: 0 for Verified (first), 1 otherwise."""
    return 0 if row.get("verifiedLabel") else 1
