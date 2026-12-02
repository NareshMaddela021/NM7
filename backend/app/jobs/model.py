"""The job board's job post: what one job is, how it is checked, and how two copies of the same job are recognised.

A job comes from the morning job-collector (POST /api/jobs/ingest), from Admin → Jobs (one at a time or a bulk
import) or, later, from a verified company. Whatever the source, it goes through JobIn: the same checks, the same
cleaned values. Two posts are the same job when their dedupe key matches: company + title + places + apply link
(lower-case, spaces and punctuation folded), so re-sending a job updates it instead of adding a copy.
"""

import hashlib
import re
import secrets
import unicodedata
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.jobsearch import skills as dictionary

WORK_TYPES = {"onsite": "On-site", "hybrid": "Hybrid", "remote": "Remote"}
JOB_TYPES = {"full_time": "Full-time", "internship": "Internship", "contract": "Contract", "part_time": "Part-time"}
EXPERIENCE = {
    "internship": "Internship",
    "fresher": "Fresher",
    "0_1": "0–1 years",
    "1_3": "1–3 years",
    "3_5": "3–5 years",
    "5_8": "5–8 years",
    "8_12": "8–12 years",
    "12_15": "12–15 years",
    "15_plus": "15+ years",
    "not_stated": "Experience not stated",
    "3_plus": "3+ years",  # older jobs (before round J2); new jobs use 3_5 and up
}
# the levels offered in forms and filters (3_plus stays readable for old jobs, never offered for new ones)
BANDS = ("internship", "fresher", "0_1", "1_3", "3_5", "5_8", "8_12", "12_15", "15_plus")
# the years each level asks for: (lowest, highest or None for "and up")
BAND_YEARS: dict[str, tuple[int, int | None]] = {
    "internship": (0, 0), "fresher": (0, 0), "0_1": (0, 1), "1_3": (1, 3), "3_5": (3, 5), "5_8": (5, 8),
    "8_12": (8, 12), "12_15": (12, 15), "15_plus": (15, None), "3_plus": (3, None),
}  # fmt: skip
# a filter on one level also finds older jobs whose level it covers ("3–5 years" finds "3+ years")
ALSO = {"3_5": ("3_plus",)}


def with_older(levels) -> list[str]:
    """The levels to look for when someone picks these (adds the older 3_plus where it fits)."""
    out = list(dict.fromkeys(levels))
    for x in list(out):
        out += [y for y in ALSO.get(x, ()) if y not in out]
    return out


def band_for_years(lo: int | None, hi: int | None = None) -> str:
    """The level for a job asking for lo (to hi) years, by the lowest number (round J2)."""
    lo = lo or 0
    hi = hi if hi is not None else lo
    if hi <= 0:
        return "fresher"
    if lo == 0:
        return "0_1" if hi <= 1 else "1_3"
    for band, (a, b) in BAND_YEARS.items():
        if band in ("internship", "fresher", "0_1", "3_plus"):
            continue
        if lo >= a and (b is None or lo < b):
            return band
    return "15_plus"


def experience_error() -> str:
    return "Experience must be one of: " + ", ".join([*BANDS, "not_stated"]) + "."


APPLY = {"link": "Company website", "email": "By email", "nm7": "Apply on Nm7"}
STATUSES = ("active", "paused", "closed", "review")  # review: a company job waiting for Admin (C3)
SOURCES = ("collector", "admin", "bulk", "company")
PERIODS = ("monthly", "yearly")
URL_RE = re.compile(r"^https?://[^\s<>\"']{3,1990}$", re.I)
EMAIL_RE = re.compile(r"^[^\s@<>\"']+@[^\s@<>\"']+\.[^\s@<>\"']{2,}$")
# what the dedupe key and the edit check compare (everything a job says)
CONTENT = ("title", "company", "locations", "remote", "work_type", "job_type", "experience", "salary", "skills",
           "description", "apply", "closes_at")  # fmt: skip


def _fold(text: str) -> str:
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _tidy(text: Any, n: int) -> str:
    return " ".join(str(text or "").split())[:n]


class CompanyIn(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    website: str = Field("", max_length=300)
    logo: str = Field("", max_length=500)

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        return _tidy(v, 100)

    @field_validator("website", "logo")
    @classmethod
    def _url(cls, v):
        v = (v or "").strip()
        if v and not re.match(r"^https?://", v, re.I):
            v = "https://" + v
        if v and not URL_RE.match(v):
            raise ValueError("Give a full web address like https://company.com")
        return v


class SalaryIn(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")
    min: int | None = Field(None, ge=0, le=100_000_000)  # rupees
    max: int | None = Field(None, ge=0, le=100_000_000)
    period: Literal["monthly", "yearly"] = "yearly"

    @model_validator(mode="after")
    def _order(self):
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError("The lowest salary is more than the highest.")
        return self


class JobIn(BaseModel):
    """One job, as the collector, a bulk import or the admin form sends it (camelCase or snake_case keys)."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")
    title: str = Field(min_length=2, max_length=120)
    company: CompanyIn
    locations: list[str] = Field(default_factory=list, max_length=10)  # cities; empty with workType remote
    work_type: Literal["onsite", "hybrid", "remote"] = "onsite"
    job_type: Literal["full_time", "internship", "contract", "part_time"] = "full_time"
    experience: str = "fresher"  # one of EXPERIENCE (3_plus only for older jobs)
    salary: SalaryIn | None = None
    # the lowest qualification the job accepts (Phase 5 H8); "" = any
    education: Literal["", "10th", "12th", "iti", "diploma", "graduate", "postgraduate"] = ""
    skills: list[str] = Field(default_factory=list, max_length=30)
    description: str = Field(min_length=30, max_length=20_000)
    apply_method: Literal["link", "email", "nm7"] = "link"
    apply_url: str = Field("", max_length=2000)
    apply_email: str = Field("", max_length=200)
    # Auto Apply 2.0 (A3): where the company itself published the apply email (its posting or careers page). Auto
    # Apply emails only addresses with a source like this; never job boards or people pages.
    apply_email_source: str = Field("", max_length=2000)
    status: Literal["active", "paused", "closed"] = "active"
    posted_at: datetime | None = None  # default: now
    closes_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def _title(cls, v):
        return _tidy(v, 120)

    @field_validator("experience")
    @classmethod
    def _experience(cls, v):
        t = re.sub(r"[\s\-–]+", "_", str(v or "").strip().lower())
        t = re.sub(r"_?years?$", "", t).replace("+", "_plus").replace("__", "_")
        if t not in EXPERIENCE:
            raise ValueError(experience_error())
        return t

    @field_validator("locations")
    @classmethod
    def _locations(cls, v):
        from app.jobsearch.parse import canonical_cities

        # one spelling per city ("Bangalore" -> "Bengaluru", "PUNE" -> "Pune"), each once
        return canonical_cities(_tidy(x, 60) for x in v)

    @field_validator("skills")
    @classmethod
    def _skills(cls, v):
        out: list[str] = []
        for x in v:
            t = _tidy(x, 40)
            if not t:
                continue
            c = dictionary.canonical(t) or t  # the dictionary's name when known, else as written
            if c.lower() not in {o.lower() for o in out}:
                out.append(c)
        return out

    @field_validator("description")
    @classmethod
    def _description(cls, v):
        t = re.sub(r"\r\n?", "\n", str(v or "")).strip()
        return re.sub(r"\n{3,}", "\n\n", t)

    @field_validator("apply_url")
    @classmethod
    def _apply_url(cls, v):
        v = (v or "").strip()
        if v and not URL_RE.match(v):
            raise ValueError("The apply link must start with http:// or https://")
        return v

    @field_validator("apply_email_source")
    @classmethod
    def _apply_email_source(cls, v):
        v = (v or "").strip()
        if v and not URL_RE.match(v):
            raise ValueError("The apply email's source must be the web address of the company's page (https://…).")
        return v

    @field_validator("apply_email")
    @classmethod
    def _apply_email(cls, v):
        v = (v or "").strip()
        if v and not EMAIL_RE.match(v):
            raise ValueError("That apply email doesn’t look right.")
        return v.lower()

    @field_validator("posted_at", "closes_at")
    @classmethod
    def _tz(cls, v):
        if v is not None and v.tzinfo is None:
            v = v.replace(tzinfo=UTC)
        return v

    @model_validator(mode="after")
    def _rules(self):
        if self.apply_method == "link" and not self.apply_url:
            raise ValueError("A job applied for on the company website needs its apply link (applyUrl).")
        if self.apply_method == "email" and not self.apply_email:
            raise ValueError("A job applied for by email needs the email address (applyEmail).")
        if self.work_type != "remote" and not self.locations:
            raise ValueError("Give at least one city, or set workType to remote.")
        now = datetime.now(UTC)
        if self.posted_at and self.posted_at > now + timedelta(days=1):
            raise ValueError("postedAt is in the future.")
        if self.closes_at and self.closes_at < (self.posted_at or now) - timedelta(days=1):
            raise ValueError("closesAt is before the job was posted.")
        return self


# tracking added to a link by job boards and newsletters ("?utm_source=naukri"): the same posting, not another one
_TRACKING = re.compile(r"^(utm_\w+|gclid|fbclid|msclkid|mc_\w+|ref|referrer|refid|src|source|trk|trackingid|campaign)$")


def apply_key(apply_to: str) -> str:
    """The apply link or email as the dedupe key uses it: lower case, no fragment, no tracking parameters (the other
    parameters stay: "?jobId=123" names the posting), no trailing slash."""
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    v = apply_to.strip().lower()
    if "://" not in v:
        return v.rstrip("/")
    u = urlsplit(v)
    query = urlencode([(k, x) for k, x in parse_qsl(u.query, keep_blank_values=True) if not _TRACKING.match(k)])
    return urlunsplit((u.scheme, u.netloc, u.path, query, "")).rstrip("/")


def dedupe_key(
    company: str, title: str, locations: list[str], remote: bool, apply_to: str, legacy: bool = False
) -> str:
    """The same posting sent again has the same key. legacy: the key before tracking parameters were ignored (a job
    stored then is still found by it: app/jobs/service.save)."""
    places = "remote" if remote and not locations else "|".join(sorted(_fold(x) for x in locations))
    link = apply_to.strip().lower().rstrip("/") if legacy else apply_key(apply_to)
    raw = "\x1f".join([_fold(company), _fold(title), places, link])
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def dedupe_keys(job: "JobIn") -> list[str]:
    """[the key, the legacy key when it differs]."""
    remote = job.work_type == "remote"
    apply_to = job.apply_url if job.apply_method == "link" else job.apply_email if job.apply_method == "email" else ""
    keys = [dedupe_key(job.company.name, job.title, job.locations, remote, apply_to or "", legacy=x) for x in (0, 1)]
    return list(dict.fromkeys(keys))


def slug_for(title: str, company: str) -> str:
    base = "-".join(_fold(f"{title} {company}").split())[:70].strip("-") or "job"
    return f"{base}-{secrets.token_hex(3)}"


def to_doc(job: JobIn) -> dict[str, Any]:
    """The stored fields a JobIn decides (not the record's own: id, slug, source, dates, link check)."""
    remote = job.work_type == "remote"
    apply_to = job.apply_url if job.apply_method == "link" else job.apply_email if job.apply_method == "email" else ""
    salary = job.salary.model_dump() if job.salary and (job.salary.min or job.salary.max) else None
    return {
        "title": job.title,
        "company": job.company.model_dump(),
        "locations": job.locations,
        "remote": remote,
        "work_type": job.work_type,
        "job_type": job.job_type,
        "experience": job.experience,
        "salary": salary,
        "education": job.education,
        "skills": job.skills,
        "description": job.description,
        "apply": {
            "method": job.apply_method,
            "url": job.apply_url,
            "email": job.apply_email,
            **({"email_source": job.apply_email_source} if job.apply_email and job.apply_email_source else {}),
        },
        "closes_at": job.closes_at,
        "dedupe_key": dedupe_key(job.company.name, job.title, job.locations, remote, apply_to),
    }


def errors_of(exc: Exception, plain: bool = True) -> list[str]:
    """Messages for a failed JobIn: plain words for people (fix round item 34), "field: problem" for machines."""
    from pydantic import ValidationError

    if not isinstance(exc, ValidationError):
        return [str(exc)]
    if plain:
        return [plain_error(e) for e in exc.errors()]
    out = []
    for e in exc.errors():
        where = ".".join(str(x) for x in e.get("loc") or () if x != "__root__")
        msg = str(e.get("msg", "")).removeprefix("Value error, ")
        out.append(f"{where}: {msg}" if where else msg)
    return out


FIELD_WORDS = {
    "title": "Job title", "company": "Company", "company.name": "Company name", "company.website": "Company website",
    "description": "Description", "locations": "Locations", "skills": "Skills", "experience": "Experience",
    "jobType": "Job type", "job_type": "Job type", "workType": "Work type", "work_type": "Work type",
    "applyMethod": "How to apply", "apply_method": "How to apply", "applyUrl": "Apply link", "apply_url": "Apply link",
    "applyEmail": "Apply email", "apply_email": "Apply email", "closesAt": "Closing date", "closes_at": "Closing date",
    "applyEmailSource": "Apply email source", "apply_email_source": "Apply email source",
    "salary": "Salary", "salary.min": "Lowest salary", "salary.max": "Highest salary", "status": "Status",
}  # fmt: skip


def plain_error(e: dict[str, Any]) -> str:
    """One validation problem in plain words: "Job title is too short: use at least 2 letters." instead of
    "title: String should have at least 2 characters" (fix round item 34)."""
    loc = [str(x) for x in e.get("loc") or () if x not in ("__root__", "body") and not isinstance(x, int)]
    key = ".".join(loc)
    what = FIELD_WORDS.get(key) or FIELD_WORDS.get(loc[-1] if loc else "") or (loc[-1].replace("_", " ") if loc else "")
    what = what[:1].upper() + what[1:] if what else ""
    ctx = e.get("ctx") or {}
    kind = str(e.get("type", ""))
    msg = {
        "missing": "is missing.",
        "string_too_short": f"is too short: use at least {ctx.get('min_length')} letters.",
        "string_too_long": f"is too long: use at most {ctx.get('max_length')} letters.",
        "too_short": f"needs at least {ctx.get('min_length')}.",
        "too_long": f"can have at most {ctx.get('max_length')}.",
        "literal_error": f"must be one of: {str(ctx.get('expected', '')).replace(chr(39), '')}.",
        "enum": f"must be one of: {str(ctx.get('expected', '')).replace(chr(39), '')}.",
        "int_parsing": "must be a whole number.",
        "int_type": "must be a whole number.",
        "float_parsing": "must be a number.",
        "greater_than_equal": f"must be {ctx.get('ge')} or more.",
        "less_than_equal": f"must be {ctx.get('le')} or less.",
        "string_type": "must be text.",
        "list_type": "must be a list.",
        "date_from_datetime_parsing": "must be a date, like 2026-12-31.",
        "date_parsing": "must be a date, like 2026-12-31.",
        "datetime_parsing": "must be a date, like 2026-12-31.",
    }.get(kind)
    if msg is None:
        text = str(e.get("msg", "")).removeprefix("Value error, ")
        return f"{what}: {text}" if what and not text.startswith(what) else text
    return f"{what} {msg}" if what else msg[:1].upper() + msg[1:]
