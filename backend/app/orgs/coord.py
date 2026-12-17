"""Department coordinators (PR D): the one place that decides what a coordinator may see and do.

An Owner (or Nm7) adds coordinators on the college Team page with a name, an email, one or more departments and
five permission switches. The org_staff row keeps them:

  departments: ["CSE", "ECE"] | None    None (or missing) = every department
  perms: {readiness, plans, tests, drives, billing} | None
         readiness  see readiness and points (Dashboard readiness parts, at-risk list, student card, reports, exports)
         plans      remind students and assign catch-up plans and drive prep sprints
         tests      assign company prep packs and create / run test hall tests
         drives     run hiring drives                                   (off for a new coordinator)
         billing    see the plan, seats and usage (read only)           (off for a new coordinator)
         None (a coordinator invited before PR D): everything they could do before, billing still off.

Everything is decided on the server from the Scope (app/orgs/scope.py):

- `limit_rows(scope, rows)` is the single filter on students: every college endpoint picks people through
  `readiness.consenting_students` (or `common.members_of`, the placement dashboard), and each of those runs it, so a
  department coordinator never sees or acts on a student of another department. A student whose department is not
  given is shown only to staff who see every department.
- `check_request` runs inside `org_scope` on every /api/org/{org_id}/… request: a switch that is off answers 403
  ("no_permission"); a department-limited coordinator opening a part of the portal that is not department-aware
  (shared resumes, groups' resume dashboards, kiosks, offers, …) gets 404, as for anything outside a scope.
- `require_dept` / `sees_dept` / `owns_dept`: what a department coordinator may create, see and change (a test or a
  sprint with a department field).
Owners and Nm7's admins see and do everything, as before.
"""

import re
from typing import Any

from app.core.errors import ApiError

PERMS = ("readiness", "plans", "tests", "drives", "billing")
DEFAULTS = {"readiness": True, "plans": True, "tests": True, "drives": False, "billing": False}
LEGACY = {"readiness": True, "plans": True, "tests": True, "drives": True, "billing": False}
PERM_TEXT = {
    "readiness": "see readiness and points",
    "plans": "send reminders or assign plans",
    "tests": "assign prep packs or create tests",
    "drives": "run hiring drives",
    "billing": "see billing and seats",
}
MAX_DEPTS = 30
DEPT_MAX_LEN = 80

# (methods, path after /api/org/{org_id}, permission). The first match wins.
_RW = ("POST", "PUT", "PATCH", "DELETE")
RULES: tuple[tuple[tuple[str, ...], re.Pattern[str], str], ...] = (
    (_RW, re.compile(r"^/readiness/(remind|remind-all|plans)(/|$)"), "plans"),
    (
        ("GET",),
        re.compile(r"^/readiness/(dashboard|at-risk|students|reports|report\.pdf|export\.csv|stats\.csv)(/|$)"),
        "readiness",
    ),  # fmt: skip
    (("PUT",), re.compile(r"^/readiness/weekly-email$"), "readiness"),
    (_RW, re.compile(r"^/sprints(/|$)"), "plans"),
    (_RW, re.compile(r"^/courses(/|$)"), "plans"),  # PR L4: assign a course
    (("GET",), re.compile(r"^/courses(/|$)"), "readiness"),  # PR L4: course numbers per batch
    (_RW, re.compile(r"^/test-hall(/|$)"), "tests"),
    (("GET", *_RW), re.compile(r"^/(drives|hiring-drives)(/|$)"), "drives"),
    (("GET",), re.compile(r"^/coordinators/billing$"), "billing"),
)
# the parts of the portal a department-limited coordinator may open (each filters students by department)
DEPT_AREAS = re.compile(
    r"^(|/readiness(/.*)?|/placement(/remind|/missing\.csv)?|/sprints(/.*)?|/courses(/.*)?|/test-hall(/.*)?|/drives(/.*)?"
    r"|/hiring-drives(/.*)?|/coordinators/.*)$"
)
_ORG_PATH = re.compile(r"^/api/org/[^/]+")
NOT_FOUND = ApiError(404, "not_found", "We couldn’t find that.")


def norm(s: Any) -> str:
    """A department as compared everywhere (any case or spacing): the college Dashboard's rule."""
    return " ".join(str(s or "").split()).casefold()


def clean_departments(v: list[str] | None) -> list[str] | None:
    """Trimmed, de-duplicated (any case), at most MAX_DEPTS; None stays None (every department)."""
    if v is None:
        return None
    out: dict[str, str] = {}
    for d in v:
        d = " ".join(str(d or "").split())[:DEPT_MAX_LEN]
        if d:
            out.setdefault(d.casefold(), d)
    if not out:
        raise ApiError(400, "departments_required", "Choose at least one department, or give access to all.")
    if len(out) > MAX_DEPTS:
        raise ApiError(400, "too_many_departments", f"Choose at most {MAX_DEPTS} departments.")
    return list(out.values())


def clean_perms(v: dict[str, Any] | None) -> dict[str, bool]:
    """The five switches; anything missing takes the new-coordinator default, unknown keys are dropped."""
    v = v or {}
    return {k: bool(v[k]) if k in v and v[k] is not None else DEFAULTS[k] for k in PERMS}


def departments_of(st: dict[str, Any]) -> list[str] | None:
    d = st.get("departments")
    return list(d) if isinstance(d, list) else None


def perms_of(st: dict[str, Any]) -> dict[str, bool] | None:
    """A coordinator's switches (LEGACY when they were invited before PR D); None for other roles."""
    if st.get("role") != "coordinator":
        return None
    p = st.get("perms")
    return {k: bool(p.get(k, LEGACY[k])) for k in PERMS} if isinstance(p, dict) else dict(LEGACY)


def can(scope: Any, perm: str) -> bool:
    if scope.role in ("admin", "owner"):
        return True
    if scope.role == "viewer":
        return perm == "readiness"
    p = scope.perms if scope.perms is not None else LEGACY
    return bool(p.get(perm))


def require(scope: Any, perm: str) -> None:
    if not can(scope, perm):
        raise ApiError(403, "no_permission", f"Your access doesn’t let you {PERM_TEXT[perm]}. Ask your Owner.")


def effective(scope: Any) -> dict[str, bool]:
    return {k: can(scope, k) for k in PERMS}


def rule_for(method: str, sub: str) -> str | None:
    for methods, rx, perm in RULES:
        if method in methods and rx.match(sub):
            return perm
    return None


def check_request(scope: Any, method: str, path: str) -> None:
    """Called by org_scope for staff: department-limited areas (404) and permission switches (403)."""
    sub = _ORG_PATH.sub("", path, count=1).rstrip("/")
    if scope.departments is not None and not DEPT_AREAS.match(sub):
        raise NOT_FOUND
    perm = rule_for(method.upper(), sub) if scope.role == "coordinator" else None  # viewers: their role decides
    if perm:
        require(scope, perm)


def _set(depts: list[str] | None) -> set[str] | None:
    return None if depts is None else {norm(d) for d in depts}


def in_departments(depts: list[str] | None, branch: Any) -> bool:
    s = _set(depts)
    return s is None or (bool(norm(branch)) and norm(branch) in s)


def limit_rows(scope: Any, rows: list[dict[str, Any]], key: str = "branch") -> list[dict[str, Any]]:
    """THE filter: only the students of the scope's departments (everyone when it sees every department)."""
    s = _set(getattr(scope, "departments", None))
    if s is None:
        return rows
    return [r for r in rows if norm(r.get(key)) in s]


def sees_dept(scope: Any, dept: Any) -> bool:
    """A test or sprint for one department is seen by that department's coordinators; one for every department
    (empty) by everyone (its students lists still show only their own students)."""
    return scope.departments is None or not norm(dept) or norm(dept) in _set(scope.departments)


def owns_dept(scope: Any, dept: Any) -> bool:
    """May change it: every-department staff always; a department coordinator only inside their departments."""
    return scope.departments is None or (bool(norm(dept)) and norm(dept) in _set(scope.departments))


def require_dept(scope: Any, dept: Any) -> None:
    """What a department coordinator creates or changes must be for one of their departments."""
    if owns_dept(scope, dept):
        return
    if not norm(dept):
        raise ApiError(422, "dept_required", "Choose one of your departments.")
    raise ApiError(403, "dept_outside", "That department isn’t one of yours.")


# ---------- DPDP: a coordinator's departments, name and switches are their personal data ----------

_ACCESS = {"departments": "", "perms": "", "name": ""}


async def _clean_removed(db, cutoff: Any, cap: int) -> int:
    """Removed coordinators: their departments, name and switches are cleared a while after removal."""
    from app.core.db import ORG_STAFF

    q = {"status": "removed", "removed_at": {"$lt": cutoff},
         "$or": [{k: {"$exists": True}} for k in _ACCESS]}  # fmt: skip
    ids = [d["_id"] async for d in db[ORG_STAFF].find(q, {"_id": 1}).limit(cap)]
    if not ids:
        return 0
    return (await db[ORG_STAFF].update_many({"_id": {"$in": ids}}, {"$unset": _ACCESS})).modified_count


async def erase(db, uid: str) -> int:
    """Account erase: clear my departments, name and switches on every college team I am (or was) on."""
    from app.core.db import ORG_STAFF

    return (await db[ORG_STAFF].update_many({"user_id": uid}, {"$unset": _ACCESS})).modified_count


async def export(db, uid: str) -> list[dict[str, Any]]:
    """Download my data: the colleges I help run, my role, departments and permission switches."""
    from app.core.db import ORG_STAFF, ORGANIZATIONS

    proj = {"org_id": 1, "role": 1, "status": 1, "departments": 1, "perms": 1, "name": 1, "group_ids": 1}
    rows = await db[ORG_STAFF].find({"user_id": uid}, proj).to_list(None)
    names = {o["_id"]: o.get("name") or "" async for o in db[ORGANIZATIONS].find(
        {"_id": {"$in": [r["org_id"] for r in rows]}}, {"name": 1})}  # fmt: skip
    return [{"college": names.get(r["org_id"], ""), "role": r.get("role"), "status": r.get("status"),
             "name": r.get("name") or "", "departments": departments_of(r) or "all",
             "groups": "all" if r.get("group_ids") is None else len(r["group_ids"]),
             "permissions": perms_of(r)} for r in rows]  # fmt: skip


def _register() -> None:
    from app.trust import retention as RT

    note = "Cleared by the daily job a year after the coordinator is removed, or with the account"
    label = "College coordinator access (name, departments, permission switches)"
    RT.register(RT.DataType("coordinator_access", label, 365, 30, 1095, clean=_clean_removed, erase=erase, note=note))


_register()
