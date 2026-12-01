# ruff: noqa: E501  (option tables: one per line)
"""The quick start of each individual role: which steps, which answers, and when a step counts as answered.

The browser has the same rules (frontend/src/lib/quickStart.js); tests keep both honest.

  job seeker: one screen (Batch P1a): resume or LinkedIn link (required to finish) · target roles (up to 3) · cities
              and remote · expected pay and notice period · work style and relocation. Older answers (job, experience,
              college, course, faster) are still accepted and mapped as before.
  student:    college → course → looking → age (under-18 parent check; only where Vetting Trust is on) → faster
  expert:     expertise → years → services (L4 reviewer only where the vetting engine is on) → faster

Every step can be skipped; only name, contact and role are required (they come from sign-up and the picker). The one
exception: a job seeker finishes the one screen only with a resume or a LinkedIn profile link (`can_finish`).
"""

import re
from typing import Any, Literal

from pydantic import ConfigDict, Field, field_validator

from app.core.schemas import CamelModel

ROLES = ("jobseeker", "student", "expert")
EXPERIENCE = ("fresher", "0_1", "1_3", "3_5", "5_8", "8_plus")
EXPERIENCE_LABEL = {"fresher": "Fresher", "0_1": "0–1 years", "1_3": "1–3 years", "3_5": "3–5 years",
                    "5_8": "5–8 years", "8_plus": "8+ years"}  # fmt: skip
LOOKING = ("internship", "first_job", "live_project", "learning")
# the same domains as the expert application (frontend/src/lib/expert.js DOMAINS)
DOMAINS = ("Data & analytics", "Software engineering", "Product", "Design", "Finance", "Marketing & HR", "Sales",
           "Operations & supply chain", "Management", "Healthcare", "Education", "Govt / PSU", "Core engineering")  # fmt: skip
YEARS = ("1_3", "3_5", "5_8", "8_12", "12_plus")
SERVICES = ("resume_review", "mock_interview", "career_guidance", "l4_reviewer")
MAX_CITIES = 3
MAX_ROLES = 3
# the notice periods Auto Apply's rules know (app/autoapply/rules.NOTICE) and their days for Ready to join
NOTICE_DAYS = {"immediate": 0, "15_days": 15, "30_days": 30, "60_days": 60, "90_days": 90}
STYLES = ("on_site", "hybrid", "remote")
# only a public profile address is kept, as the person typed it: nm7.si never opens or reads LinkedIn
LINKEDIN = re.compile(r"^(https?://)?([a-z]{2,3}\.)?linkedin\.com/in/[A-Za-z0-9\-_%.]{2,100}/?$", re.I)


def _clean(v: str) -> str:
    return " ".join(str(v or "").split())


class Pay(CamelModel):
    """Expected pay: rupees a month (25000) or lakhs a year (3.5), as Ready to join keeps it."""

    model_config = ConfigDict(extra="forbid")
    amount: float = Field(gt=0, le=10_000_000)
    unit: Literal["month", "lpa"] = "month"


class Answers(CamelModel):
    """One PUT's answers. Unknown keys are refused; null clears an answer."""

    model_config = ConfigDict(extra="forbid")
    job: str | None = Field(None, max_length=80)
    cities: list[str] | None = Field(None, max_length=MAX_CITIES)
    remote: bool | None = None
    experience: Literal[EXPERIENCE] | None = None  # type: ignore[valid-type]
    college: str | None = Field(None, max_length=120)
    course: str | None = Field(None, max_length=80)
    year: int | None = Field(None, ge=1980, le=2040)
    looking: list[Literal[LOOKING]] | None = Field(None, max_length=len(LOOKING))  # type: ignore[valid-type]
    expertise: list[Literal[DOMAINS]] | None = Field(None, max_length=5)  # type: ignore[valid-type]
    years: Literal[YEARS] | None = None  # type: ignore[valid-type]
    services: list[Literal[SERVICES]] | None = Field(None, max_length=len(SERVICES))  # type: ignore[valid-type]
    faster: Literal["used"] | None = None
    # the job seeker's one screen
    resume: Literal["uploaded"] | None = None  # set after the browser read the resume into the Job Profile
    linkedin: str | None = Field(None, max_length=160)
    roles: list[str] | None = Field(None, max_length=MAX_ROLES)
    pay: Pay | None = None
    notice: Literal[tuple(NOTICE_DAYS)] | None = None  # type: ignore[valid-type]
    style: Literal[STYLES] | None = None  # type: ignore[valid-type]
    relocate: bool | None = None

    @field_validator("linkedin")
    @classmethod
    def _linkedin(cls, v):
        if v is None:
            return v
        v = "".join(str(v).split())
        if not v:
            return None
        if not LINKEDIN.match(v):
            raise ValueError("Give your LinkedIn profile link, like linkedin.com/in/your-name.")
        return v if v.lower().startswith("http") else f"https://{v}"

    @field_validator("roles")
    @classmethod
    def _roles(cls, v):
        if v is None:
            return v
        out: list[str] = []
        for r in v:
            r = _clean(r)[:80]
            if r and r.lower() not in (o.lower() for o in out):
                out.append(r)
        return out

    @field_validator("job", "college", "course")
    @classmethod
    def _text(cls, v):
        return _clean(v) if v is not None else v

    @field_validator("cities")
    @classmethod
    def _cities(cls, v):
        if v is None:
            return v
        from app.jobsearch.parse import canonical_city

        out: list[str] = []
        for c in v:
            c = canonical_city(_clean(c)[:60])
            if c and c.lower() not in ("remote", "india") and c not in out:
                out.append(c)
        return out

    @field_validator("looking", "expertise", "services")
    @classmethod
    def _unique(cls, v):
        return list(dict.fromkeys(v)) if v is not None else v


# the job seeker's one screen (older answers stay valid too)
ONE_SCREEN = ("resume", "linkedin", "roles", "pay", "notice", "style", "relocate")
# the answers each role's quick start may hold
KEYS: dict[str, tuple[str, ...]] = {
    "jobseeker": ("job", "cities", "remote", "experience", "college", "course", "year", "faster", *ONE_SCREEN),
    "student": ("college", "course", "year", "looking", "faster"),
    "expert": ("expertise", "years", "services", "faster"),
}
ALL_STEPS: dict[str, tuple[str, ...]] = {
    "jobseeker": ("resume", "roles", "city", "pay", "style"),
    "student": ("college", "course", "looking", "age", "faster"),
    "expert": ("expertise", "years", "services", "faster"),
}


def steps_for(role: str, answers: dict[str, Any], switches: dict[str, bool]) -> list[str]:
    """The steps this person sees now, in order."""
    if role == "jobseeker":
        return list(ALL_STEPS["jobseeker"])
    if role == "student":
        return ["college", "course", "looking", *(["age"] if switches.get("trust") else []), "faster"]
    return ["expertise", "years", "services", "faster"]


def answered(step: str, a: dict[str, Any]) -> bool:
    if step == "city":
        return bool(a.get("cities")) or bool(a.get("remote"))
    if step == "resume":
        return bool(a.get("resume") or a.get("linkedin") or a.get("faster"))
    if step == "roles":
        return bool(a.get("roles") or a.get("job"))
    if step == "pay":
        return bool(a.get("pay") or a.get("notice"))
    if step == "style":
        return bool(a.get("style")) or a.get("relocate") is not None
    if step == "age":
        return a.get("age") in ("adult", "parent_ok", "parent_asked")
    key = {"job": "job", "experience": "experience", "college": "college", "course": "course", "looking": "looking",
           "expertise": "expertise", "years": "years", "services": "services", "faster": "faster"}[step]  # fmt: skip
    return bool(a.get(key))


def can_finish(role: str, a: dict[str, Any]) -> bool:
    """A job seeker's one screen needs a resume or a LinkedIn profile link; every other answer can be skipped."""
    return role != "jobseeker" or answered("resume", a)


def resume(steps: list[str], a: dict[str, Any], skipped: list[str], at: str | None, done: bool) -> str:
    """Where the person picks up: the saved step (or the first), moved past steps already answered or skipped;
    "results" when nothing is left."""
    if done:
        return "results"
    i = steps.index(at) if at in steps else 0
    for s in steps[i:]:
        if not answered(s, a) and s not in skipped:
            return s
    return "results"
