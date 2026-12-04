"""Integrations, card "Job platforms" (step C, I4): reading a "your application was submitted" mail from a job platform.

Plain rules only (no AI): who really sent it, whether it says an application went in, and the role, company and job
link it names. Nothing here opens, fetches or follows a link: the link is only read from the text and kept as a
reference for the person to tap.

A mail counts only when it comes from one of the five platforms' own mail domains (naukri.com, foundit.in,
hirist.tech / hirist.com, iimjobs.com, instahyre.com, or a sub-domain of one), either
  - straight to the person's Nm7 application address (they gave it to the platform), and the sender's SPF, DKIM and
    DMARC results (when the mail carries them) do not fail; or
  - forwarded by the person themselves: the outer sender is their own account email, and the forwarded block's
    "From:" line is a platform address.
A look-alike domain (naukri.com.example.net, naukri-jobs.in, naukri.com@gmail.com), a forward from anyone else, or a
failed SPF / DKIM / DMARC check is ignored (the mail stays an ordinary mail to the address).
"""

import re
from email.utils import parseaddr
from typing import Any
from urllib.parse import urlparse

# key → (name, its mail and web domains)
PLATFORMS: dict[str, tuple[str, tuple[str, ...]]] = {
    "naukri": ("Naukri", ("naukri.com",)),
    "foundit": ("Foundit", ("foundit.in",)),
    "hirist": ("Hirist", ("hirist.tech", "hirist.com")),
    "iimjobs": ("IIMjobs", ("iimjobs.com",)),
    "instahyre": ("Instahyre", ("instahyre.com",)),
}
KEYS = tuple(PLATFORMS)
MAX_FIELD = 120


def name_of(key: str) -> str:
    return PLATFORMS[key][0] if key in PLATFORMS else ""


def platform_of_host(host: str) -> str | None:
    """The platform whose domain this is (exactly, or a sub-domain of it); None for anything else, look-alikes too."""
    h = (host or "").strip().lower().rstrip(".")
    if not h or not re.fullmatch(r"[a-z0-9.-]+", h):
        return None
    for key, (_, doms) in PLATFORMS.items():
        if any(h == d or h.endswith("." + d) for d in doms):
            return key
    return None


def platform_of_address(addr: str) -> str | None:
    addr = (addr or "").strip().lower()
    if addr.count("@") != 1:
        return None
    local, dom = addr.split("@")
    return platform_of_host(dom) if local else None


def platform_of_link(url: str) -> str | None:
    """The platform a pasted job link is on (https / http only). Only read: Nm7 never opens it."""
    try:
        u = urlparse((url or "").strip())
        if u.scheme not in ("https", "http") or u.username or u.password or u.port not in (None, 80, 443):
            return None
        return platform_of_host(u.hostname or "")
    except ValueError:  # a broken port or host
        return None


# ---------- who sent it ----------

_FWD = re.compile(
    r"^[ \t>]*(-{2,}[ \t]*forwarded message[ \t]*-{2,}|begin forwarded message:?|"
    r"-{2,}[ \t]*original message[ \t]*-{2,}|-{2,}[ \t]*forwarded by .*-{2,})[ \t]*$",
    re.I | re.M,
)
_HEAD = re.compile(r"^[ \t>]*\**(from|subject|date|sent|to)\**[ \t]*:[ \t]*(.*)$", re.I | re.M)


def forwarded_block(text: str) -> dict[str, str] | None:
    """The headers of the first forwarded mail in the text ({from, subject}), when there is one."""
    m = _FWD.search(text or "")
    if not m:
        return None
    rest = text[m.end() : m.end() + 2000]
    out: dict[str, str] = {}
    for h in _HEAD.finditer(rest):
        k = h.group(1).lower()
        if k not in out:
            out[k] = h.group(2).replace("*", "").strip()
        if "from" in out and "subject" in out:
            break
    if "from" not in out:
        return None
    out["body"] = rest
    return out


def auth_failed(headers: dict[str, str]) -> bool:
    """Any of SPF, DKIM or DMARC failed (the provider's verdicts or the Authentication-Results header)."""
    for k in ("x-ses-spf-verdict", "x-ses-dkim-verdict", "x-ses-dmarc-verdict"):
        if str(headers.get(k) or "").upper() == "FAIL":
            return True
    auth = " ".join([headers.get("authentication-results", ""), headers.get("arc-authentication-results", "")]).lower()
    return bool(re.search(r"\b(spf|dkim|dmarc)=(fail|softfail)\b", auth))


def real_sender(sender: str, text: str, own_email: str, headers: dict[str, str]) -> dict[str, Any] | None:
    """{platform, from, forwarded, subject?} when the mail truly comes from a platform, else None (ignored)."""
    sender = (sender or "").strip().lower()
    if auth_failed(headers):
        return None
    direct = platform_of_address(sender)
    if direct:
        return {"platform": direct, "from": sender, "forwarded": False}
    own = (own_email or "").strip().lower()
    if not own or sender != own:
        return None  # forwarded by someone else: never trusted
    blk = forwarded_block(text)
    if not blk:
        return None
    addr = parseaddr(blk["from"])[1].strip().lower()
    key = platform_of_address(addr)
    if not key:
        return None
    return {"platform": key, "from": addr, "forwarded": True, "subject": blk.get("subject") or ""}


# ---------- what it says ----------

_APPLIED = re.compile(
    r"\b(application (has been |was |is )?(successfully )?(sent|submitted|received|delivered|shared)|"
    r"you(?:'|’)?ve (successfully )?applied|you have (successfully )?applied|applied successfully|successfully applied|"
    r"thanks? (you )?for applying|your application (for|to)|applied\s*[:\-–]|application sent\b)",
    re.I,
)
_NOT_APPLIED = re.compile(
    r"\b(job alerts?|jobs? recommendations?|recommended jobs|jobs for you|matching jobs|new jobs (for|matching)|"
    r"profile (views?|viewed)|recruiters? (viewed|are looking)|complete your profile|verify your|one[- ]time password|"
    r"\botp\b|reset your password|password reset|not (been )?shortlisted|unfortunately|regret to)\b",
    re.I,
)
_STOP = r"(?=\s+(?:has|have|was|is|on|via|through)\b|[.,!|\n]|\s*$)"
_PATTERNS = [
    # "Your application to Nimbus AI for the role of ML Engineer has been sent"
    re.compile(
        r"application (?:to|with) (?P<company>[^\n.,!|]{2,80}?) for (?:the )?(?:role|position|post|job) (?:of )?"
        r"[\"“']?(?P<role>[^\n\"”'|]{2,100}?)[\"”']?" + _STOP,
        re.I,
    ),
    # "applied for Data Analyst at Orbit Labs", "application for the position of X at Y", "applying for X with Y"
    re.compile(
        r"(?:appl(?:ied|ying|ication)) (?:for|to) (?:the )?(?:(?:role|position|post|job) (?:of )?)?"
        r"[\"“']?(?P<role>[^\n\"”'|]{2,100}?)[\"”']? (?:at|with|in) (?P<company>[^\n.,!|]{2,80}?)" + _STOP,
        re.I,
    ),
    # subject lines: "Application sent: Data Analyst at Orbit Labs", "Applied: Product Manager - Lumen Retail"
    re.compile(
        r"(?:application (?:sent|submitted|received)|applied)\s*[:\-–]\s*(?P<role>[^\n|]{2,100}?)\s+"
        r"(?:at|with|-|–|\|)\s+(?P<company>[^\n|]{2,80}?)\s*$",
        re.I | re.M,
    ),
]
_ROLE_LINE = re.compile(r"^[ \t]*\**(?:job title|job role|role|position|designation|profile)\**[ \t]*[:\-][ \t]*(.+)$",
                        re.I | re.M)  # fmt: skip
_COMPANY_LINE = re.compile(r"^[ \t]*\**(?:company name|company|organi[sz]ation|employer|hiring company)\**[ \t]*[:\-]"
                           r"[ \t]*(.+)$", re.I | re.M)  # fmt: skip
_LINK = re.compile(r"https?://[^\s<>\"'()\[\]]+", re.I)


def _clean(v: str) -> str:
    v = re.sub(r"[*_`]+", "", v or "")
    v = " ".join(v.split()).strip(" .,;:!-–|\"“”'")
    return v[:MAX_FIELD]


def is_applied(subject: str, text: str) -> bool:
    both = f"{subject}\n{text[:4000]}"
    return bool(_APPLIED.search(both)) and not _NOT_APPLIED.search(both)


def role_company(subject: str, text: str) -> tuple[str, str]:
    for src in (subject, text[:6000]):
        for pat in _PATTERNS:
            m = pat.search(src or "")
            if m:
                role, company = _clean(m.group("role")), _clean(m.group("company"))
                if role and company:
                    return role, company
    r = _ROLE_LINE.search(text or "")
    c = _COMPANY_LINE.search(text or "")
    return (_clean(r.group(1)) if r else "", _clean(c.group(1)) if c else "")


def job_link(text: str, platform: str) -> str:
    """The first https link on the platform's own site that has a path (the job). Read only, never opened."""
    for u in _LINK.findall(text or ""):
        u = u.rstrip(".,;:!?")
        if len(u) <= 500 and u.lower().startswith("https://") and platform_of_link(u) == platform:
            if (urlparse(u).path or "/") != "/":
                return u
    return ""


def parse(sender: str, subject: str, text: str, own_email: str, headers: dict[str, str] | None = None):
    """A platform's "your application was submitted" mail → {platform, company, role, link, from, forwarded}; anything
    else (another mail, a job alert, a look-alike or spoofed sender, a forward from someone else) → None."""
    who = real_sender(sender, text, own_email, headers or {})
    if not who:
        return None
    subj = who.get("subject") or subject or ""
    subj = re.sub(r"^\s*((fwd?|fw|re)\s*:\s*)+", "", subj, flags=re.I)
    if not is_applied(subj, text):
        return None
    role, company = role_company(subj, text)
    if not company:
        return None
    return {
        "platform": who["platform"],
        "company": company,
        "role": role,
        "link": job_link(text, who["platform"]),
        "from": who["from"],
        "forwarded": who["forwarded"],
    }
