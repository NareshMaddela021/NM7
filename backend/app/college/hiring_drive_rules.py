"""College hiring drives (PR H): the pure rules. No database here, so they are easy to test.

- `can_run_drives(member)`: who may run hiring drives for a college. The single permission check: PR D (department
  coordinators) wires its "run hiring drives" switch in here. Today: the super-admin, Owners and coordinators with full
  access (no group limit). Viewers, reviewers and coordinators limited to some groups may not (until PR D's switch).
- `eligible(row, overall, post)`: a sharing student (a row from readiness.consenting_students) is eligible for a posted
  drive when their batch, department and readiness Overall match the company's post.
- `funnel(...)`: eligible, opted in, shortlisted, interviewed, offers.
- `status(...)`: one student's place in a drive, for the college's eligible list.

Nothing here ever rejects anyone on its own: a company changes a stage by hand only (there is no automatic "not
selected", and no fraud flag or score rejects a student by itself).
"""

from typing import Any

from app.college.dashboard_rules import norm

INVITE_DAYS = 30  # the company's link works this long until the drive is posted (the college can send a new one)
MAX_ACTIVE = 100  # drives a college may have open at once
MAX_ROUND = 3000
STAGES = ("shortlisted", "interviewed", "offered", "not_selected")
STAGE_NAMES = {
    "none": "Opted in",
    "shortlisted": "Shortlisted",
    "interviewed": "Interviewed",
    "offered": "Offer made",
    "not_selected": "Not selected",
}
STATUS_NAMES = {
    "eligible": "Eligible",
    "opted_in": "Opted in",
    "shared": "Shared with the company",
    "withdrawn": "Withdrew",
    **{k: v for k, v in STAGE_NAMES.items() if k != "none"},
}
DRIVE_STATES = {"invited": "Waiting for the company", "posted": "Posted", "cancelled": "Cancelled"}
# What a student agrees to share by opting in (the same words on the student's card and in the API).
COMPANY_SEES = (
    "If you opt in and your college shares the list, the company sees your name, nm7 ID, department, batch, your "
    "five skill scores and Overall readiness, and the resume you shared with your college (without your phone, "
    "email, address or photo). Nothing is shared before you opt in, and withdrawing removes you from the company's "
    "list at once."
)


def _get(member: Any, key: str) -> Any:
    return member.get(key) if isinstance(member, dict) else getattr(member, key, None)


def can_run_drives(member: Any) -> bool:
    """The one place that decides who may run a college's hiring drives. `member` is a Scope (app/orgs/scope.py) or an
    org_staff row (dict with role, group_ids and perms, as app/orgs/coord.py keeps them)."""
    if member is None:
        return False
    role = _get(member, "role")
    if role in ("admin", "owner"):
        return True
    if role != "coordinator":
        return False
    if hasattr(member, "can"):  # a Scope: PR D's "run hiring drives" switch (app/orgs/coord.py)
        return bool(member.can("drives"))
    from app.orgs import coord

    perms = _get(member, "perms")
    return bool((perms if isinstance(perms, dict) else coord.LEGACY).get("drives"))


def tidy(s: str) -> str:
    return " ".join((s or "").split())


def eligible(row: dict[str, Any], overall: int | None, post: dict[str, Any] | None) -> bool:
    """Batch (passing year), department (any of the listed, case and spacing ignored; none listed = all) and readiness
    Overall at or above the minimum (a minimum above 0 needs a score: no score yet is not eligible)."""
    if not post:
        return False
    if post.get("batch") is not None and row.get("batch") != post["batch"]:
        return False
    depts = {norm(d) for d in post.get("departments") or [] if norm(d)}
    if depts and norm(row.get("branch")) not in depts:
        return False
    need = int(post.get("min_readiness") or 0)
    return need <= 0 or (overall is not None and overall >= need)


def visible(doc: dict[str, Any] | None) -> bool:
    """On the company's list: opted in and shared by the college (consent is checked again by the caller)."""
    return bool(doc and doc.get("opted_in") and doc.get("shared_at"))


def status(doc: dict[str, Any] | None) -> str:
    if not doc:
        return "eligible"
    if not doc.get("opted_in"):
        return "withdrawn" if doc.get("withdrawn_at") else "eligible"
    if not doc.get("shared_at"):
        return "opted_in"
    st = doc.get("stage") or "none"
    return st if st in STAGES else "shared"


def funnel(eligible_n: int, docs: list[dict[str, Any]]) -> dict[str, int]:
    """`docs`: the drive's student rows for students who still share with the college."""
    opted = [d for d in docs if d.get("opted_in")]
    seen = [d for d in opted if d.get("shared_at")]
    stage = [d.get("stage") or "none" for d in seen]
    return {
        "eligible": eligible_n,
        "optedIn": len(opted),
        "shared": len(seen),
        "shortlisted": sum(1 for s in stage if s in ("shortlisted", "interviewed", "offered")),
        "interviewed": sum(1 for s in stage if s in ("interviewed", "offered")),
        "offers": sum(1 for s in stage if s == "offered"),
    }


def post_view(post: dict[str, Any] | None) -> dict[str, Any] | None:
    if not post:
        return None
    return {
        "role": post.get("role", ""),
        "salaryLpa": post.get("salary_lpa"),
        "salaryMaxLpa": post.get("salary_max_lpa"),
        "city": post.get("city", ""),
        "batch": post.get("batch"),
        "departments": post.get("departments") or [],
        "minReadiness": int(post.get("min_readiness") or 0),
        "driveDate": post.get("drive_date"),
        "about": post.get("about", ""),
    }


def salary_text(post: dict[str, Any] | None) -> str:
    if not post or post.get("salary_lpa") is None:
        return ""
    lo, hi = post["salary_lpa"], post.get("salary_max_lpa")
    return f"{lo:g} to {hi:g} LPA" if hi is not None and hi > lo else f"{lo:g} LPA"
