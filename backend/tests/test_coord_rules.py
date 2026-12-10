"""Department coordinators (PR D): the pure rules in app/orgs/coord.py (no database). Made-up names only."""

import pytest

from app.core.errors import ApiError
from app.orgs import coord as C
from app.orgs.scope import Scope, staff_scope


def sc(role="coordinator", departments=None, perms=None, group_ids=None):
    return Scope(actor_id="u1", role=role, org_id="o1", group_ids=group_ids, staff_id="s1", departments=departments,
                 perms=perms)  # fmt: skip


def code(e):
    return e.value.code


def test_departments_are_trimmed_deduplicated_and_required():
    assert C.clean_departments(None) is None
    assert C.clean_departments(["  CSE ", "cse", "Civil  Engg"]) == ["CSE", "Civil Engg"]
    with pytest.raises(ApiError) as e:
        C.clean_departments(["", "  "])
    assert code(e) == "departments_required"
    with pytest.raises(ApiError) as e:
        C.clean_departments([f"D{i}" for i in range(C.MAX_DEPTS + 1)])
    assert code(e) == "too_many_departments"


def test_perms_defaults_legacy_and_roles():
    assert C.clean_perms(None) == C.DEFAULTS
    assert C.DEFAULTS["drives"] is False and C.DEFAULTS["billing"] is False
    assert C.clean_perms({"drives": True, "bogus": True}) == {**C.DEFAULTS, "drives": True}
    assert C.perms_of({"role": "coordinator"}) == C.LEGACY  # invited before PR D: as before, billing off
    assert C.perms_of({"role": "coordinator", "perms": {"plans": False}})["plans"] is False
    assert C.perms_of({"role": "owner", "perms": {"plans": False}}) is None
    assert C.departments_of({"departments": ["CSE"]}) == ["CSE"] and C.departments_of({}) is None


def test_can_by_role_and_switch():
    off = {k: False for k in C.PERMS}
    assert all(C.can(sc("owner", perms=off), p) for p in C.PERMS)
    assert all(C.can(sc("admin"), p) for p in C.PERMS)
    assert C.can(sc("viewer"), "readiness") and not C.can(sc("viewer"), "plans")
    assert not any(C.can(sc(perms=off), p) for p in C.PERMS)
    assert sc(perms={**off, "tests": True}).can("tests")
    assert sc(perms=None).can("drives") and not sc(perms=None).can("billing")  # legacy coordinator
    with pytest.raises(ApiError) as e:
        C.require(sc(perms=off), "plans")
    assert e.value.status == 403 and code(e) == "no_permission"


@pytest.mark.parametrize(
    ("method", "path", "perm"),
    [
        ("GET", "/api/org/o1/readiness/dashboard", "readiness"),
        ("GET", "/api/org/o1/readiness/at-risk", "readiness"),
        ("GET", "/api/org/o1/readiness/students/m1", "readiness"),
        ("GET", "/api/org/o1/readiness/export.csv", "readiness"),
        ("GET", "/api/org/o1/readiness/report.pdf", "readiness"),
        ("GET", "/api/org/o1/readiness/stats.csv", "readiness"),
        ("GET", "/api/org/o1/readiness/reports", "readiness"),
        ("PUT", "/api/org/o1/readiness/weekly-email", "readiness"),
        ("POST", "/api/org/o1/readiness/remind", "plans"),
        ("POST", "/api/org/o1/readiness/remind-all", "plans"),
        ("POST", "/api/org/o1/readiness/plans", "plans"),
        ("POST", "/api/org/o1/readiness/plans/all", "plans"),
        ("DELETE", "/api/org/o1/readiness/plans/p1", "plans"),
        ("POST", "/api/org/o1/sprints", "plans"),
        ("PUT", "/api/org/o1/sprints/s1", "plans"),
        ("GET", "/api/org/o1/sprints", None),
        ("POST", "/api/org/o1/test-hall", "tests"),
        ("POST", "/api/org/o1/test-hall/t1/publish", "tests"),
        ("GET", "/api/org/o1/test-hall/t1/results", None),
        ("GET", "/api/org/o1/drives", "drives"),
        ("POST", "/api/org/o1/hiring-drives", "drives"),
        ("GET", "/api/org/o1/coordinators/billing", "billing"),
        ("GET", "/api/org/o1", None),
    ],
)
def test_every_switch_guards_its_endpoints(method, path, perm):
    sub = C._ORG_PATH.sub("", path, count=1).rstrip("/")
    assert C.rule_for(method, sub) == perm
    off = {k: k != perm for k in C.PERMS}
    if perm:
        with pytest.raises(ApiError) as e:
            C.check_request(sc(perms=off), method, path)
        assert e.value.status == 403
        C.check_request(sc("owner"), method, path)  # Owners: everything
    C.check_request(sc(perms=dict.fromkeys(C.PERMS, True)), method, path)


@pytest.mark.parametrize(
    "path",
    ["/api/org/o1/shared-resumes", "/api/org/o1/groups/g1/dashboard", "/api/org/o1/groups/g1/roll-list",
     "/api/org/o1/kiosks", "/api/org/o1/offers", "/api/org/o1/alumni", "/api/org/o1/audit", "/api/org/o1/team",
     "/api/org/o1/practice-insights", "/api/org/o1/college-contests"],
)  # fmt: skip
def test_department_coordinators_only_open_department_aware_parts(path):
    with pytest.raises(ApiError) as e:
        C.check_request(sc(departments=["CSE"], perms=C.LEGACY), "GET", path)
    assert e.value.status == 404
    C.check_request(sc(perms=C.LEGACY), "GET", path)  # every department: as before


def test_department_aware_parts_stay_open():
    s = sc(departments=["CSE"], perms=dict.fromkeys(C.PERMS, True))
    for p in ("", "/readiness/dashboard", "/placement", "/placement/remind", "/sprints/s1", "/test-hall/t1/live",
              "/drives", "/coordinators/billing"):  # fmt: skip
        C.check_request(s, "GET", f"/api/org/o1{p}")


def test_limit_rows_is_the_department_filter():
    rows = [
        {"id": 1, "branch": "CSE"},
        {"id": 2, "branch": " cse "},
        {"id": 3, "branch": "ECE"},
        {"id": 4, "branch": ""},
    ]
    assert C.limit_rows(sc(), rows) == rows
    assert C.limit_rows(sc("owner"), rows) == rows
    assert [r["id"] for r in C.limit_rows(sc(departments=["CSE"]), rows)] == [1, 2]
    assert [r["id"] for r in C.limit_rows(sc(departments=["ece", "Mech"]), rows)] == [3]
    assert C.in_departments(None, "") and not C.in_departments(["CSE"], "") and C.in_departments(["CSE"], "Cse")


def test_what_a_department_coordinator_sees_changes_and_creates():
    s = sc(departments=["CSE"])
    assert C.sees_dept(s, "") and C.sees_dept(s, "cse") and not C.sees_dept(s, "ECE")
    assert not C.owns_dept(s, "") and C.owns_dept(s, "CSE") and not C.owns_dept(s, "ECE")
    assert C.owns_dept(sc(), "") and C.owns_dept(sc("owner"), "ECE")
    C.require_dept(s, "CSE")
    with pytest.raises(ApiError) as e:
        C.require_dept(s, "")
    assert e.value.status == 422 and code(e) == "dept_required"
    with pytest.raises(ApiError) as e:
        C.require_dept(s, "ECE")
    assert e.value.status == 403 and code(e) == "dept_outside"


def test_staff_scope_carries_departments_and_switches():
    st = {"_id": "s9", "org_id": "o1", "user_id": "u9", "role": "coordinator", "group_ids": None,
          "departments": ["CSE"], "perms": {"plans": False}}  # fmt: skip
    s = staff_scope(st)
    assert s.actor_id == "u9" and s.departments == ["CSE"] and s.staff_id == "s9"
    assert s.can("readiness") and not s.can("plans") and not s.can("billing")
    o = staff_scope({"_id": "s1", "org_id": "o1", "user_id": "u1", "role": "owner"})
    assert o.departments is None and o.perms is None and o.can("billing")


def test_viewers_keep_their_role_rules():
    v = sc("viewer")
    C.check_request(v, "GET", "/api/org/o1/drives")  # a viewer looks at drives as before
    C.check_request(v, "GET", "/api/org/o1/readiness/dashboard")
    assert not v.can("billing") and not v.can("plans")
