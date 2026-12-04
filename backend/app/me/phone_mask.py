"""Masked phone numbers on pages other people see: the country code and the first 2 digits stay, the rest become X.

'+91 98765 43210' -> '+91 98XXX XXXXX'. The full number reaches a visitor only from POST
/api/public/resumes/{slug}/phone (counted, at most REVEALS_PER_DAY per visitor), never in the page or its JSON.
The owner's own builder, preview and downloads are never masked.
"""

import re
from typing import Any

KEEP = 2  # digits kept after the country code
_CC = re.compile(r"^\s*(\+\d{1,3})(?=[\s\-.()])")


def mask_phone(phone: str) -> str:
    s = str(phone or "").strip()
    if not s:
        return ""
    head, rest = "", s
    m = _CC.match(s)
    if m:
        head, rest = m.group(1), s[m.end() :]
    elif s.startswith("+91") and len(re.sub(r"\D", "", s)) == 12:  # +919876543210
        head, rest = "+91 ", s[3:]
    elif s.startswith("+"):
        head, rest = s[:3] + " ", s[3:]
    kept, out = 0, []
    for ch in rest:
        if ch.isdigit():
            out.append(ch if kept < KEEP else "X")
            kept += 1
        else:
            out.append(ch)
    return head + "".join(out)


def _swap(v: Any, full: str, masked: str) -> Any:
    if isinstance(v, str):
        return v.replace(full, masked) if full and full in v else v
    if isinstance(v, list):
        return [_swap(x, full, masked) for x in v]
    if isinstance(v, dict):
        return {k: _swap(x, full, masked) for k, x in v.items()}
    return v


def masked_resume(data: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """The resume with its phone masked everywhere it appears (also typed into a summary or a line). True if masked."""
    personal = data.get("personal") or {}
    full = str(personal.get("phone") or "").strip()
    if not full:
        return data, False
    masked = mask_phone(full)
    out = _swap(data, full, masked)
    out["personal"] = {**(out.get("personal") or {}), "phone": masked}
    return out, True
