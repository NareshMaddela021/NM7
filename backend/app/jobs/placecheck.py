"""Jobs whose title is only a place, and jobs outside India (30 Nov, the PM's live test).

"Your first pick" chose a careers-site job titled "Vilnius, Lithuania" (Western Union, Remote): the title is a city,
the job is abroad, and the cover note had no role in it. So:
  title_is_place(title)  the title is empty-ish or only places ("Vilnius, Lithuania", "Hyderabad", "Remote, India")
  abroad(job)            the job's location (or its title) names a place outside India and no Indian place
Auto Apply never picks or scores such jobs (engine.skip_reason), the collector holds new ones for review (reason
"title_is_place"), and Admin can move the ones already live to Collector review to fix their titles.
"""

from __future__ import annotations

import re
from typing import Any

from app.jobs.collector import FOREIGN, outside_india
from app.jobs.titles import _is_place

# a word that says what the job is (any one of these and the title is not "only a place")
JOB_WORD = re.compile(
    r"\b(engineer|develop|manag|analy|execut|officer|associate|special|consult|lead|intern|trainee|design|account|"
    r"architect|admin|scien|technic|operat|supervis|assist|coordinat|represent|agent|advis|teach|tutor|nurse|doctor|"
    r"driver|director|head|writer|editor|test|program|clerk|cashier|sale|market|support|recruit|partner|staff|worker|"
    r"helper|guard|cook|chef|pharma|counsel|audit|lawyer|legal|hr\b|financ|controll|plann|buyer|investigat|research|"
    r"professor|lectur|fellow|apprentic|expert|strateg|produc|artist|photograph|mechanic|electric|weld|plumb|fitter|"
    r"machin|inspect|survey|data|software|cloud|security|service|business|product|project|quality|customer|content|"
    r"graphic|web|network|system|devops|java|python|react|sap|oracle|bank|insurance|loan|credit|risk|tax|payroll|"
    r"store|retail|ware|logist|supply|procure|purchas|medical|clinical|lab|health|care|hotel|front|office|call|"
    r"telecall|bpo|voice|process|delivery|field|site|civil|mechanical|electrical|chemical|teller|tele)\w*",
    re.I,
)
_PARTS = re.compile(r"\s*[,|/–—]\s*|\s+-\s+|\s*\(\s*|\s*\)\s*")
_NAME = re.compile(r"[A-Z][a-z]{2,}")  # one capitalised word: a town the place list doesn't know ("Vilnius")


def title_is_place(title: str) -> bool:
    """True when the title says no job: empty-ish (under 3 letters) or only places."""
    t = " ".join(str(title or "").split())
    if len(re.sub(r"[^A-Za-z]", "", t)) < 3:
        return True
    if JOB_WORD.search(t):
        return False
    parts = [p.strip(" .[]") for p in _PARTS.split(t) if p.strip(" .[]")]
    if not parts:
        return True
    known = [_is_place(p) or bool(FOREIGN.fullmatch(p)) for p in parts]
    if all(known):
        return True
    # a known place plus one name-only word ("Vilnius, Lithuania")
    return any(known) and all(ok or bool(_NAME.fullmatch(p)) for ok, p in zip(known, parts, strict=True))


def abroad(j: dict[str, Any]) -> bool:
    """The job's location field, cities or title name a place outside India and no Indian place."""
    loc = " | ".join([str((j.get("collector") or {}).get("location") or ""), *map(str, j.get("locations") or [])])
    return outside_india(loc) or outside_india(str(j.get("title") or ""))


def bad_job(j: dict[str, Any]) -> str | None:
    """ "bad_title" / "outside_india" (Auto Apply never picks or scores the job), else None."""
    from app.jobs.titles import display_title

    if title_is_place(str(j.get("title") or "")) or title_is_place(display_title(j)):
        return "bad_title"
    if abroad(j):
        return "outside_india"
    return None
