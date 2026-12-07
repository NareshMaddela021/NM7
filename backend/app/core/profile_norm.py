"""One clean-up for resume and Job Profile data read from a file, photos or another site (the frontend has the same
rules in frontend/src/lib/profileNormalize.js, used by every Job Profile copy):

- skills split on commas and semicolons only (a line break inside a skill is a space), trailing full stops removed,
  "PostgreSQL. JSON" is two skills, duplicates dropped (case and punctuation ignored, the first spelling kept);
- "Present", "Current", "Till date", "Now", "Ongoing" end dates mean currently working, with no end date;
- separators (· | - – — , ; :) and spaces trimmed at both ends of one-line text; email and link case never changed;
- a 10-digit Indian mobile kept as "+91 98765 43210"; other numbers left as they are;
- template placeholders ("[Company Name]", "Your Name", lorem ipsum, example.com emails, 98XXX XXXXX) skipped.

Pure functions only (no database), so they are tested without one.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.core.phone import pretty

# ---------- text ----------

_EDGE = re.compile(r"^[\s·|\-–—,;:•]+|[\s·|\-–—,;:•]+$")


def clean_text(v: Any) -> str:
    """One-line text: spaces collapsed, separators and spaces trimmed at both ends."""
    return _EDGE.sub("", " ".join(v.split())) if isinstance(v, str) else ""


def clean_contact(v: Any) -> str:
    """An email or link: spaces and stray separators at the ends only. The case is never changed."""
    if not isinstance(v, str):
        return ""
    return re.sub(r"^[,;|·]+|[,;|·.]+$", "", re.sub(r"\s+", "", v))


# ---------- template placeholders ----------

_BRACKETS = re.compile(r"\[[^\]\n]*[A-Za-z][^\]\n]*\]")
_LOREM = re.compile(r"\blorem\s+ipsum\b", re.I)
_YOUR = re.compile(
    r"\byour\s+(?:full\s+)?(?:name|e-?mail|phone(?:\s+number)?|mobile|company(?:\s+name)?|city|address|job\s+title"
    r"|college|university|school)\b",
    re.I,
)
_SAMPLE_EMAIL = re.compile(r"@example\.com\b", re.I)
_SAMPLE_PHONE = re.compile(r"(?:^|[^A-Za-z])\d*[Xx]{3,}(?![A-Za-z])")
_SAMPLE_PHONE_IN_TEXT = re.compile(r"\b\d{2,5}[Xx]{3,}\b|\b[Xx]{5}\s?[Xx]{5}\b")


def is_placeholder(v: Any, kind: str = "line") -> bool:
    """A template's placeholder or sample value. "line": a one-line field, every rule; "text": a paragraph, where only
    brackets, lorem ipsum and sample emails / phones count."""
    s = v if isinstance(v, str) else ""
    if not s.strip():
        return False
    if _BRACKETS.search(s) or _LOREM.search(s) or _SAMPLE_EMAIL.search(s):
        return True
    if kind == "text":
        return bool(_SAMPLE_PHONE_IN_TEXT.search(s))
    return bool(_YOUR.search(s) or _SAMPLE_PHONE.search(s))


def clean_paragraph(v: Any) -> str:
    """A paragraph without its placeholder lines."""
    if not isinstance(v, str):
        return ""
    lines = [ln.rstrip() for ln in v.replace("\r", "").split("\n") if not is_placeholder(ln, "text")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


# ---------- comparing ----------


def norm_key(v: Any) -> str:
    """The same value however it is written: case, spaces and punctuation ignored; + and # count (C, C++, C#)."""
    s = unicodedata.normalize("NFKD", clean_text(str(v if v is not None else "")).lower())
    k = "".join(c for c in s if c.isalnum() or c in "+#")
    return k or s


# ---------- dates and phones ----------

_NOW = re.compile(
    r"^(?:present|current(?:ly)?(?:\s+working)?|till\s*(?:date|now)|to\s*date|now|ongoing|continuing)$", re.I
)


def is_present(v: Any) -> bool:
    """ "Present", "Current", "Till date", "Now", "Ongoing" (any case)."""
    return isinstance(v, str) and bool(_NOW.match(clean_text(v).rstrip(".")))


def norm_phone(v: Any) -> str:
    """A 10-digit Indian mobile as "+91 98765 43210"; anything else as it was (trimmed); a sample number dropped."""
    s = v.strip() if isinstance(v, str) else ""
    return "" if not s or is_placeholder(s) or is_sample_phone(s) else pretty(s)


def is_sample_phone(v: Any) -> bool:
    """A made-up number: one digit repeated ("77777 77777") or counting up ("12345 67890"), with or without +91 / 0."""
    d = re.sub(r"\D", "", v) if isinstance(v, str) else ""
    if len(d) < 10:
        return False
    ten = d[-10:]
    return len(set(ten)) == 1 or ten in "01234567890123456789"


# ---------- skills ----------

_BULLET = re.compile(r"^[•\u25cf\u25aa\u25a0\u25e6\u2023\-*\u27a2\u27a4\u2713\u2714\u25ba\u25b6·]\s*")
_CATEGORY = re.compile(r"^([A-Za-z][A-Za-z0-9 /&+().]{1,40}?)\s*(?::|\s[–—-]\s)\s*(.*)$")
_ABBR = {"e.g", "i.e", "etc", "vs", "viz", "approx", "no", "dr", "mr", "ms", "mrs", "jr", "sr", "st"}


def _category(text: str) -> bool:
    m = _CATEGORY.match(_BULLET.sub("", text))
    return bool(m) and len(m.group(1).split()) <= 5


def join_skill_lines(lines: list[str]) -> list[str]:
    """In a comma (or semicolon) list a line break is a space (a wrapped line), except before a bullet or a new
    "Category: ..." line. Lines with no comma or semicolon anywhere are a one-skill-per-line list and stay apart."""
    rows = [t for t in (" ".join(str(raw or "").split()) for raw in lines) if t]
    comma_list = any(re.search(r"[,;]", t) for t in rows)
    out: list[str] = []
    for t in rows:
        fresh = bool(_BULLET.match(t)) or _category(t)
        if not out or fresh or not comma_list:
            out.append(t)
        else:
            out[-1] = f"{out[-1]} {t}"
    return out


def _split_top(s: str) -> list[str]:
    out: list[str] = []
    depth = 0
    cur = ""
    for i, c in enumerate(s):
        if c in "([{":
            depth += 1
        elif c in ")]}" and depth:
            depth -= 1
        if depth == 0 and c in ",;":
            out.append(cur)
            cur = ""
            continue
        if depth == 0 and c == "." and re.match(r"\s+[A-Z]", s[i + 1 :]):
            m = re.search(r"[A-Za-z.]+$", cur)
            word = m.group(0) if m else ""
            if len(word) >= 2 and "." not in word and word.lower() not in _ABBR:
                out.append(cur)
                cur = ""
                continue
        cur += c
    out.append(cur)
    return out


def _tidy_skill(s: str) -> str:
    return _EDGE.sub("", clean_text(_BULLET.sub("", s)).rstrip("."))


def dedupe(items: list[str], seen: set[str] | None = None) -> list[str]:
    """The first spelling of each value (case and punctuation ignored)."""
    seen = set() if seen is None else seen
    out = []
    for s in items:
        t = clean_text(s).rstrip(".").strip() if isinstance(s, str) else ""
        k = norm_key(t)
        if k and k not in seen:
            seen.add(k)
            out.append(t)
    return out


def split_skills(value: Any) -> list[str]:
    """A skills value (one string, or a list of strings) -> its skills, in order, once each, without placeholders."""
    parts = value if isinstance(value, list) else [value]
    out: list[str] = []
    for v in parts:
        if not isinstance(v, str):
            continue
        text = ", ".join(join_skill_lines(v.replace("\r", "").split("\n")))
        out += [s for s in map(_tidy_skill, _split_top(text)) if s and len(s) <= 80 and not is_placeholder(s)]
    return dedupe(out)


# ---------- entries ----------

IDENT = {
    "exp": ("role", "company"),
    "proj": ("title",),
    "edu": ("institution", "degree"),
    "certs": ("name",),
}
NOW_FLAG = {"exp": "current", "edu": "current", "proj": "ongoing"}
PARAGRAPH = {"description", "summary", "lines"}
CONTACT_KEYS = {"url", "email", "linkedin", "github", "portfolio", "website"}


def entry_key(kind: str, it: dict[str, Any]) -> str:
    """Two entries are the same when their naming fields match however they are written."""
    return "|".join(norm_key(it.get(f)) for f in IDENT.get(kind, ()))


def norm_entry(kind: str, it: dict[str, Any], *, now_word: str = "") -> dict[str, Any] | None:
    """One entry cleaned; None when a naming field is a template placeholder. A "Present"-like end date sets the
    entry's current / ongoing flag and empties the end date (or, with `now_word`, writes that word instead, for an
    answer that has no flag)."""
    if not isinstance(it, dict) or any(is_placeholder(it.get(f)) for f in IDENT.get(kind, ())):
        return None
    out = dict(it)
    for k, v in out.items():
        if isinstance(v, str):
            if k in PARAGRAPH or "\n" in v:
                out[k] = clean_paragraph(v)
            elif k in CONTACT_KEYS:
                out[k] = "" if is_placeholder(v) else clean_contact(v)
            else:
                out[k] = "" if is_placeholder(v) else clean_text(v)
        elif k == "lines" and isinstance(v, list):
            out[k] = [
                ln for ln in (clean_text(x) for x in v if isinstance(x, str)) if ln and not is_placeholder(ln, "text")
            ]
    if is_present(out.get("to")):
        if now_word:
            out["to"] = now_word
        else:
            out["to"] = ""
            if kind in NOW_FLAG:
                out[NOW_FLAG[kind]] = True
    return out
