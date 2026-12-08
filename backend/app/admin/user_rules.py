"""Admin → Users (PR U1): the pure rules of the user page, kept apart so they are tested without a database.

- `mask_phone`: '+91 98765 43421' -> '+91 ••••• ••421' (the Show button, with a reason, gives the rest).
- `strip_secrets`: every answer of the user page goes through it, so a password hash, an authenticator secret, a
  token, card details or an ID document can never reach the screen, whatever a stored document holds.
- `classify_query`: what a typed search is (an nm7 ID in any case, with or without dashes; an email; a phone; text).
"""

import re
from typing import Any

from app.auth.nm7id import normalize

BULLETS = "•••••"
# a key with one of these in its name is dropped from every user-page answer, at any depth
SECRET_KEY = re.compile(
    r"password|passwd|totp|secret|token|recovery|session|hash|cvv|cvc|card|vpa_full|bank_account|account_number|"
    r"ifsc|aadhaar|aadhar|pan_number|\bpan\b|id_doc|id_document|id_proof|kyc|passport|licen[cs]e_no|selfie|face_|"
    r"otp|cookie|api_key|webhook|signature|_enc$",
    re.I,
)
# file bytes and similar blobs are never sent either (a certificate's file, a proof upload, a photo)
BLOB_KEY = re.compile(r"^(file|bytes|data_b64|blob|raw|photo|image)$", re.I)


def mask_phone(phone: str | None) -> str:
    """Country code, five dots, two dots and the last 3 digits: '+91 ••••• ••421'. Empty when there is no number."""
    s = str(phone or "").strip()
    digits = re.sub(r"\D", "", s)
    if len(digits) < 4:
        return ""
    if s.startswith("+"):
        national = digits[-10:] if len(digits) > 10 else digits
        cc = "+" + (digits[: len(digits) - len(national)] or "91")
    else:
        cc = "+91"
    return f"{cc} {BULLETS} ••{digits[-3:]}"


def _secret(key: str) -> bool:
    return bool(SECRET_KEY.search(key) or BLOB_KEY.match(key))


def strip_secrets(v: Any) -> Any:
    """A copy without any secret-looking or file field, at any depth (dicts and lists)."""
    if isinstance(v, dict):
        return {k: strip_secrets(x) for k, x in v.items() if not (isinstance(k, str) and _secret(k))}
    if isinstance(v, list):
        return [strip_secrets(x) for x in v]
    if isinstance(v, (bytes, bytearray, memoryview)):
        return None
    return v


def classify_query(q: str | None) -> tuple[str, str]:
    """(kind, value): ("nm7", "NM7-26-001234") | ("email", "a@b.in") | ("phone", "9876543210") | ("text", q) |
    ("", "") for an empty search."""
    s = " ".join(str(q or "").split())
    if not s:
        return "", ""
    if nid := normalize(s):
        return "nm7", nid
    if "@" in s:
        return "email", s.lower()
    digits = re.sub(r"\D", "", s)
    if len(digits) >= 5 and re.fullmatch(r"[\d\s+\-()]+", s):
        return "phone", digits[-10:]
    return "text", s


def device_label(ua: str | None) -> str:
    """'Chrome on Android' from a browser's user agent (or '' when unknown)."""
    from app.companies.security import device_label as label

    return label(ua or "") if ua else ""


def status_of(u: dict[str, Any]) -> str:
    """deleting (asked to delete, within the 7 days) · paused · unverified (email not confirmed) · active."""
    if u.get("deletion"):
        return "deleting"
    if u.get("disabled_at"):
        return "paused"
    if not u.get("email_verified_at"):
        return "unverified"
    return "active"


def sign_in_methods(u: dict[str, Any]) -> list[str]:
    out = []
    if u.get("password_hash"):
        out.append("password")
    if (u.get("google") or {}).get("sub"):
        out.append("google")
    return out


ROLL_FIELD = re.compile(r"roll|reg(istration)?\s*(no|number)|enrol", re.I)
BRANCH_FIELD = re.compile(r"branch|dept|department|stream|trade", re.I)
YEAR_FIELD = re.compile(r"\byear\b|batch|passing", re.I)


def college_fields(field_values: dict[str, Any] | None, defs: list[dict[str, Any]] | None) -> dict[str, str]:
    """{roll, branch, year} from a membership's answers to its group's own questions (by the question's key/label)."""
    out = {"roll": "", "branch": "", "year": ""}
    fv = field_values or {}
    labels = {d.get("key"): f"{d.get('key', '')} {d.get('label', '')}" for d in defs or [] if isinstance(d, dict)}
    for k, v in fv.items():
        text = labels.get(k) or str(k)
        val = str(v or "").strip()
        if not val:
            continue
        for name, rx in (("roll", ROLL_FIELD), ("branch", BRANCH_FIELD), ("year", YEAR_FIELD)):
            if not out[name] and rx.search(text):
                out[name] = val
                break
    return out
