"""Round Q: the facts a careers-site job states in its words, read carefully (the collector for new jobs, the
backfill in app/jobs/quality.py for the jobs already here).

experience_from_text(): the years a posting asks for ("2-4 years of experience", "3+ years", "minimum 5 yrs",
  "0-1 year") or that it is for freshers ("freshers", "entry level", "graduates 2025", "batch 2025/2026"). A number
  counts only next to words about experience or a requirement, never "5 years warranty" or "founded 20 years ago".
work_type_for(): remote only when the posting says so (remote role, work from home, WFH), hybrid only when it says
  hybrid, else on-site. A "Remote" in the location field alone doesn't count when the words say field work, on-site
  or office.
city_for(): the city the title names (or the summary's "Location:" / "based in" line), when the location field names
  another one ("Area Service Engineer Hyderabad" listed under Kolkata is in Hyderabad).
"""

from __future__ import annotations

import math
import re
from typing import Any

from app.jobs.collector import cities_of, city_from, city_labelled
from app.jobs.model import band_for_years

# --- experience -----------------------------------------------------------------------------------------------------

_N = r"(\d{1,2}(?:\.\d)?)"
_YR = r"(?:years?|yrs?)\b"
_RANGE = re.compile(rf"(?<![\d.]){_N}\s*\+?\s*(?:-|–|—|to)\s*{_N}\s*\+?\s*{_YR}", re.I)
_MONTHS = re.compile(rf"(?<![\d.]){_N}\s*(?:(?:-|–|to)\s*{_N}\s*)?months?\b", re.I)
_PLUS = re.compile(rf"(?<![\d.]){_N}\s*(?:\+|plus)\s*{_YR}", re.I)
_MIN = re.compile(rf"\b(?:minimum(?:\s+of)?|min\.?|at\s*least|atleast)\s+{_N}\s*\+?\s*{_YR}", re.I)
_OVER = re.compile(rf"\b(?:over|more\s+than|upwards\s+of)\s+{_N}\s*\+?\s*{_YR}", re.I)
_MIN_AFTER = re.compile(rf"(?<![\d.]){_N}\s*{_YR}\s*(?:minimum|min\b|or\s+more|and\s+above)", re.I)
_UPTO = re.compile(rf"\b(?:up\s*to|upto|max(?:imum)?(?:\s+of)?)\s+{_N}\s*{_YR}", re.I)
_PLAIN = re.compile(rf"(?<![\d.]){_N}\s*{_YR}", re.I)
# words that make a number of years about the person's experience
_EXP = re.compile(r"\b(experience[ds]?|exp\b|relevant|hands[\s-]on|track\s+record|background\s+in|working\s+in)", re.I)
_ASK = re.compile(
    r"\b(candidates?|applicants?|you\s+(?:have|bring|should|must|need)|requires?|required|must\s+have|should\s+have|"
    r"looking\s+for|seeking|ideal|eligib\w*|need(?:s|ed)?)\b",
    re.I,
)
# a number of years about something else: right after it ...
_NOT_AFTER = re.compile(
    r"^\W{0,3}(?:of\s+)?(?:warranty|guarantee|ago\b|old\b|of\s+age|aged?\b|bond|contract|service\s+agreement|"
    r"degree|course|program|programme|diploma|b\.?\s*tech|validity|lease|loan|term\b|tenure|history|legacy|"
    r"existence|excellence|in\s+business|of\s+(?:service|operations|excellence|history|legacy|existence|"
    r"serving|delivering|providing|trust|innovation))",
    re.I,
)
# ... or just before it
_NOT_BEFORE = re.compile(
    r"\b(?:we\s+have|we've|we\s+bring|our\s+company|the\s+company|company\s+(?:has|with)|founded|established|"
    r"since|celebrat\w*|over\s+the\s+(?:last|past)|for\s+the\s+(?:last|past)|aged?|age\s+of|warranty|anniversary|"
    r"in\s+business\s+for|has\s+been|have\s+been|legacy\s+of|history\s+of)\b[^.]{0,30}$",
    re.I,
)
_FRESHER = re.compile(
    r"\bfreshers?\b|\bentry[\s-]level\b|\bno\s+(?:prior\s+|previous\s+)?(?:work\s+)?experience\s+(?:is\s+)?"
    r"(?:required|needed|necessary)\b|\b(?:recent|fresh)\s+graduates?\b|"
    r"\b(?:graduates?|graduating|pass(?:ed)?[\s-]?outs?|batch(?:es)?)\s*(?:of\s+|in\s+|:\s*|-\s*)?20(?:2[3-9])\b|"
    r"\b20(?:2[3-9])\s*(?:[/&,-]\s*(?:20)?2[3-9]\s*)?(?:batch|pass[\s-]?outs?|graduates?)\b",
    re.I,
)
_NOT_FRESHER = re.compile(
    r"\b(?:no|not\s+(?:for|open\s+to|suitable\s+for))\s+freshers?\b|\bfreshers?\s+(?:need|should|must)\s+not\b|"
    r"\bnot\s+(?:an?\s+)?entry[\s-]level\b",
    re.I,
)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+(?=[A-Z(])|\n+|\s+[•●▪–|]\s+")


def _ok(sentence: str, m: re.Match, sure: bool) -> bool:
    """A match counts when the sentence is about experience (or a requirement, or the text is an experience field)
    and the words around it are not about the company, a warranty or someone's age."""
    if _NOT_AFTER.search(sentence[m.end() :]) or _NOT_BEFORE.search(sentence[: m.start()]):
        return False
    return sure or bool(_EXP.search(sentence) or _ASK.search(sentence))


def _years(sentence: str, sure: bool) -> tuple[float, float | None] | None:
    kinds = ((_RANGE, "range"), (_MIN, "min"), (_MIN_AFTER, "min"), (_OVER, "plus"), (_PLUS, "plus"),
             (_UPTO, "upto"), (_MONTHS, "months"), (_PLAIN, "plain"))  # fmt: skip
    for rx, kind in kinds:
        for m in rx.finditer(sentence):
            if kind in ("plain", "months", "upto") and not (sure or _EXP.search(sentence)):
                continue  # "3 years" alone needs the word experience nearby; "3+ years" or a range a requirement
            if not _ok(sentence, m, sure or kind == "min"):  # "minimum 5 yrs" is a requirement on its own
                continue
            if kind == "range":
                lo, hi = float(m.group(1)), float(m.group(2))
                if lo <= hi <= 40:
                    return lo, hi
            elif kind == "upto":
                n = float(m.group(1))
                if n <= 30:
                    return 0.0, n
            elif kind == "months":
                hi_m = float(m.group(2) or m.group(1))
                if hi_m <= 36:
                    return 0.0, float(max(1, math.ceil(hi_m / 12)))
            else:
                n = float(m.group(1))
                if n <= 30:
                    return n, None
    return None


def experience_from_text(text: str, sure: bool = False) -> dict[str, Any] | None:
    """{band, min, max, fresher} from a posting's words, or None when it doesn't say. sure: the text is an
    experience field ("2-4 years"), so a number needs no word about experience next to it."""
    t = str(text or "").replace("\r", "\n")
    if not t.strip():
        return None
    fresher = bool(_FRESHER.search(t)) and not _NOT_FRESHER.search(t)
    found, said = None, ""
    for sentence in _SENTENCE.split(t):
        found = _years(sentence, sure)
        if found:
            said = " ".join(sentence.split())[:300]  # the sentence it read (Admin's dry run shows it)
            break
    if found:
        lo, hi = found
        if fresher:
            lo = 0.0
        lo_i = int(lo)
        hi_i = math.ceil(hi) if hi is not None else None
        band = band_for_years(lo_i, hi_i if hi_i is not None else lo_i)
        if hi_i is None and lo_i == 0:
            band = "fresher"
        return {"band": band, "min": lo_i, "max": hi_i, "fresher": lo_i == 0, "sentence": said}
    if fresher:
        m = _FRESHER.search(t)
        said = " ".join(t[max(0, m.start() - 120) : m.end() + 120].split())[:300]
        return {"band": "fresher", "min": 0, "max": 0, "fresher": True, "sentence": said}
    return None


# --- work type ------------------------------------------------------------------------------------------------------

_REMOTE = re.compile(
    r"\b(?:fully[\s-]remote|100\s*%\s*remote|remote[\s-]first|remote[\s-](?:role|job|position|opportunity|"
    r"work(?:ing)?|basis|set[\s-]?up|only|india)|work(?:ing)?\s+remotely|(?:is|as)\s+(?:a\s+)?remote\b|"
    r"work[\s-]from[\s-]home|wfh|home[\s-]based|work[\s-]from[\s-]anywhere|"
    r"(?:work(?:ing)?\s+(?:mode|model|type|arrangement|style|location)|mode|location)\s*[:\-–]\s*(?:fully\s+)?remote)"
    r"(?!\s+(?:allowance|policy|options?|days?|flexibility|benefits?|once|twice|occasionally))",
    re.I,
)
_NOT_REMOTE = re.compile(
    r"\bnot\s+(?:a\s+)?remote\b|\bno\s+remote\b|\bnon[\s-]remote\b|\bremote\s+(?:work\s+)?(?:is\s+)?not\s+"
    r"(?:available|possible|allowed|an\s+option|offered)\b|\bno\s+(?:work[\s-]from[\s-]home|wfh)\b",
    re.I,
)
_HYBRID = re.compile(
    r"\bhybrid\s+(?:work(?:ing)?|model|mode|role|position|job|arrangement|set[\s-]?up|schedule|policy|opportunity|"
    r"basis|working\s+model)\b|\b(?:is|as)\s+(?:a\s+)?hybrid\b(?!\s+(?:cloud|app|mobile|integration|infra))|"
    r"\(hybrid\)|\bwork(?:ing)?\s+hybrid\b|"
    r"(?:work(?:ing)?\s+(?:mode|model|type|arrangement|style|location)|mode|location)\s*[:\-–]\s*hybrid\b|"
    r"\b\d\s+days?\s+(?:a\s+week\s+|per\s+week\s+)?(?:in|from|at)\s+(?:the\s+)?office\b",
    re.I,
)
_TITLE_REMOTE = re.compile(r"[(\[\-–|,]\s*remote\b|\bremote\s*[)\]]|\bremote\s*$|^\s*remote\s*[-:|]", re.I)
_TITLE_HYBRID = re.compile(r"[(\[\-–|,]\s*hybrid\b|\bhybrid\s*[)\]]|\bhybrid\s*$", re.I)
_ONSITE = re.compile(
    r"\b(?:on[\s-]?site|in[\s-]office|work(?:ing)?\s+from\s+(?:the\s+)?office|wfo|office[\s-]based|"
    r"field[\s-](?:role|job|work|support|service|sales|engineer|visits?|based|force|operations?)|"
    r"travel(?:ling|ing)?\s+(?:to|across|within|extensively)|customer\s+sites?|client\s+sites?|"
    r"shop\s+floor|plant\b|factory|warehouse|hospital)\b",
    re.I,
)


def work_type_for(location: str, title: str, text: str) -> str:
    """remote / hybrid / onsite from what the posting says (round Q). The words (title and description) decide; the
    location field's "Remote" or "Hybrid" counts when the words don't say on-site, field or office work."""
    words = text or ""
    if _HYBRID.search(words) or _TITLE_HYBRID.search(title or ""):
        return "hybrid"
    negated = bool(_NOT_REMOTE.search(words))
    if not negated and (_REMOTE.search(words) or _TITLE_REMOTE.search(title or "")):
        return "remote"
    loc_work = cities_of(location or "")[1]
    if loc_work == "hybrid":
        return "hybrid"
    if loc_work == "remote" and not negated and not _ONSITE.search(f"{title}\n{words}"):
        return "remote"
    return "onsite"


# --- city -----------------------------------------------------------------------------------------------------------


def _overlap(a: list[str], b: list[str]) -> bool:
    return bool({x.lower() for x in a} & {x.lower() for x in b})


def city_for(current: list[str], title: str, summary: str) -> tuple[list[str], str]:
    """(cities, where from): the title's city when the location field names another one, else the summary's (one or
    two cities it names, or its "Location:" line) when it names another one; else the cities as they are."""
    cur = [c for c in current or [] if c.lower() != "india"]
    named = city_from(title or "")
    if named:  # the title decides when it names a city (so the summary never undoes it on a second run)
        return (named, "title") if not _overlap(named, cur) else (list(current or []), "")
    # the summary overrides a named city only on its own "Location:" / "based in" line; it fills a missing one from
    # any one or two cities it names
    said = city_labelled(summary or "") or ([] if cur else city_from(summary or "", most=2))
    if said and not _overlap(said, cur):
        return said, "summary"
    return list(current or []), ""
