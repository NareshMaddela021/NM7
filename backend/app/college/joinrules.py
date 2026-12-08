"""College joining: the pure rules (no database), shared by app/college/joining.py and its unit tests.

- Email domains: a college lists its own domains (jntua.ac.in). Public mail services (gmail.com, outlook.com …),
  throwaway services and bare public suffixes (ac.in, edu.in) are refused. A student's address matches a listed
  domain exactly or on a subdomain (student.jntua.ac.in matches jntua.ac.in): colleges often give students addresses
  on a subdomain, and the student still proves the address with an emailed code.
- The college code: 8 characters from an alphabet without look-alikes (no 0/O, 1/I/L), made with `secrets`.
  Rotating replaces it, so the old code stops matching at once. Compared in constant time.
- Verification: the college email (proved) or the college code = verified; picking from the list, a group join code
  or an approved "add my college" request = unverified. A membership is never moved from verified back to unverified.
"""

import hmac
import re
import secrets

from app.companies.checks import _TWO_PART, DISPOSABLE_DOMAINS, FREE_DOMAINS, email_domain, registrable

# ---------- email domains ----------
MAX_DOMAINS = 10
_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")
# extra public / ISP mail services seen in India on top of the companies list (never a college's own domain)
_MORE_PUBLIC = frozenset(
    "hotmail.in yahoo.co.uk outlook.co.in live.co.in bsnl.in vsnl.net airtelmail.in jio.com gmx.de web.de "
    "yahoo.com.sg googlegroups.com".split()
)
PUBLIC_DOMAINS = FREE_DOMAINS | _MORE_PUBLIC


def normalize_domain(value: str) -> str:
    """ "@Student.JNTUA.ac.in." -> "student.jntua.ac.in"; a pasted address or link gives its domain."""
    v = (value or "").strip().lower()
    if "@" in v:
        v = v.rsplit("@", 1)[-1]
    v = re.sub(r"^[a-z]+://", "", v).split("/", 1)[0].split(":", 1)[0].strip(".")
    return v[4:] if v.startswith("www.") else v


def domain_problem(domain: str) -> str | None:
    """None when a college may list this domain; else why not (plain words for the admin)."""
    d = normalize_domain(domain)
    labels = d.split(".")
    if not d or len(labels) < 2 or len(d) > 253 or not all(_LABEL.match(x) for x in labels) or labels[-1].isdigit():
        return f"“{domain}” isn’t a domain. Write it like jntua.ac.in."
    if d in _TWO_PART:
        return f"“{d}” is shared by many colleges. Add the college’s own domain, like jntua.{d}."
    if d in PUBLIC_DOMAINS or registrable(d) in PUBLIC_DOMAINS:
        return f"“{d}” is a public email service (like Gmail, Yahoo or Outlook), not the college’s own domain."
    if d in DISPOSABLE_DOMAINS or registrable(d) in DISPOSABLE_DOMAINS:
        return f"“{d}” is a throwaway email service."
    return None


def clean_domains(values: list[str]) -> list[str]:
    """Normalised, checked, without repeats (raises ValueError with the first problem)."""
    out: list[str] = []
    for v in values:
        if not (v or "").strip():
            continue
        if problem := domain_problem(v):
            raise ValueError(problem)
        d = normalize_domain(v)
        if d not in out:
            out.append(d)
    if len(out) > MAX_DOMAINS:
        raise ValueError(f"A college can list up to {MAX_DOMAINS} email domains.")
    return out


def domain_matches(email_or_domain: str, allowed: list[str]) -> str | None:
    """The listed domain this address belongs to (exactly, or a subdomain of it), else None."""
    d = normalize_domain(email_domain(email_or_domain) if "@" in (email_or_domain or "") else email_or_domain)
    if not d:
        return None
    for a in allowed or []:
        a = normalize_domain(a)
        if a and domain_problem(a) is None and (d == a or d.endswith("." + a)):
            return a
    return None


def domain_candidates(email_or_domain: str) -> list[str]:
    """Every domain a listed one could be for this address: student.jntua.ac.in -> itself and jntua.ac.in (never a
    bare public suffix), for one database lookup."""
    d = normalize_domain(email_domain(email_or_domain) if "@" in (email_or_domain or "") else email_or_domain)
    labels = d.split(".")
    out = [".".join(labels[i:]) for i in range(len(labels) - 1)]
    return [x for x in out if x not in _TWO_PART and "." in x]


# ---------- the college code ----------
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L
CODE_LENGTH = 8


def new_college_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def normalize_college_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


def college_code_matches(given: str, current: str | None) -> bool:
    """True only for the college's current code (an old, rotated code never matches)."""
    g, c = normalize_college_code(given), normalize_college_code(current or "")
    return bool(c) and len(g) == len(c) and hmac.compare_digest(g.encode(), c.encode())


def rotate_code(current: str | None) -> str:
    """A new code, never the same as the current one."""
    while True:
        code = new_college_code()
        if code != normalize_college_code(current or ""):
            return code


# ---------- verification ----------
VERIFIED, UNVERIFIED = "verified", "unverified"
METHOD_STATUS = {
    "domain": VERIFIED,  # the college email, proved with an emailed code (or the account's own confirmed email)
    "code": VERIFIED,  # the college's current code
    "list": UNVERIFIED,  # picked from the list
    "group_code": UNVERIFIED,  # joined one of the college's groups with its join code
    "request": UNVERIFIED,  # an "add my college" request that Nm7 approved
}


def status_for(method: str) -> str:
    return METHOD_STATUS.get(method, UNVERIFIED)


def keep_best(old: dict | None, method: str) -> tuple[str, str]:
    """(method, status) after a new join or check: a verified membership stays verified."""
    if old and old.get("status") == VERIFIED and status_for(method) != VERIFIED:
        return old.get("method") or method, VERIFIED
    return method, status_for(method)


# ---------- branch and year ----------
BRANCHES = (
    "Computer Science (CSE)",
    "Information Technology (IT)",
    "AI and Machine Learning",
    "AI and Data Science",
    "Data Science",
    "Cyber Security",
    "Electronics and Communication (ECE)",
    "Electrical and Electronics (EEE)",
    "Mechanical",
    "Civil",
    "Chemical",
    "Biotechnology",
    "B.Pharm / Pharm.D",
    "BCA",
    "MCA",
    "BBA",
    "MBA",
    "B.Com",
    "B.Sc",
    "Other",
)
OTHER = "Other"


def year_choices(this_year: int) -> list[int]:
    """Year of passing (batch): four years back to six years ahead."""
    return list(range(this_year - 4, this_year + 7))


def clean_branch(branch: str, other: str = "") -> str:
    """A branch from the list, or the student's own words for "Other" (raises ValueError)."""
    b = (branch or "").strip()
    if not b:
        return ""
    if b not in BRANCHES:
        raise ValueError("Please pick your branch from the list (or Other).")
    if b == OTHER:
        o = " ".join((other or "").split())[:60]
        if len(o) < 2:
            raise ValueError("Please type your branch.")
        return o
    return b
