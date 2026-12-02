"""A blank resume: what the builder saves on a first visit to the dashboard (frontend lib/customerStore.js loadLive,
blankResume) before the person has typed anything. It holds at most the account's own name, email and phone.

The quick start (/start/jobseeker, app/setup/store.py) and the Easy dashboard's readiness (app/simple/readiness.py)
treat such a document as no resume at all, so they still ask for one. Mirrors isEmptyResume in
frontend/src/lib/sampleData.js, except that the account's name, email and phone don't count as content.
Only the standard library."""

from typing import Any

_ACCOUNT = {"name", "email", "phone"}  # filled in from the account, not typed by the person
_LISTS = ("exp", "intern", "edu", "proj", "certs", "ach", "langs", "custom", "skillGroups")
_TEXT = ("summary", "hobbies", "strengths")


def _has_text(v: Any) -> bool:
    if isinstance(v, str):
        return bool(v.strip())
    if isinstance(v, dict):
        return any(_has_text(x) for k, x in v.items() if k not in ("id",))
    if isinstance(v, list):
        return any(_has_text(x) for x in v)
    return False


def is_blank_resume(data: Any) -> bool:
    if not isinstance(data, dict) or not data:
        return True
    personal = data.get("personal") if isinstance(data.get("personal"), dict) else {}
    if any(_has_text(v) for k, v in personal.items() if k not in _ACCOUNT):
        return False
    if any(_has_text(data.get(k)) for k in _TEXT):
        return False
    if _has_text(data.get("links")) or _has_text(data.get("pinfo")):
        return False
    for k in _LISTS:
        items = data.get(k) if isinstance(data.get(k), list) else []
        for e in items:
            if k == "skillGroups" and isinstance(e, dict):
                if _has_text(e.get("value")):
                    return False
            elif _has_text({x: y for x, y in e.items() if x not in ("id", "label")} if isinstance(e, dict) else e):
                return False
    return True
