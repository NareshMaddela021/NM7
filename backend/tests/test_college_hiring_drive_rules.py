"""College hiring drives (PR H): the pure rules, no database. Who may run drives, eligibility (batch, department,
readiness), what the company may see, the funnel and student statuses. Made-up data only."""

from types import SimpleNamespace

from app.college import hiring_drive_rules as H

POST = {"batch": 2026, "departments": ["CSE", " it "], "min_readiness": 60}


def row(batch=2026, branch="cse", **kw):
    return {"batch": batch, "branch": branch, **kw}


def test_can_run_drives_owner_full_coordinator_and_pr_d_switch():
    assert H.can_run_drives(SimpleNamespace(role="admin", group_ids=None))
    assert H.can_run_drives(SimpleNamespace(role="owner", group_ids=None))
    assert not H.can_run_drives({"role": "viewer", "group_ids": None})
    assert not H.can_run_drives({"role": "reviewer", "group_ids": None})
    assert not H.can_run_drives(None)
    # PR D's "run hiring drives" switch (perms.drives, app/orgs/coord.py) decides for coordinators: off for a new one
    assert H.can_run_drives({"role": "coordinator", "group_ids": ["g1"], "perms": {"drives": True}})
    assert not H.can_run_drives({"role": "coordinator", "group_ids": None, "perms": {"drives": False}})
    assert not H.can_run_drives({"role": "coordinator", "group_ids": ["g1"], "perms": {"readiness": True}})
    # coordinators added before PR D (no perms saved) keep what they had (coord.LEGACY)
    assert H.can_run_drives({"role": "coordinator", "group_ids": None})


def test_can_run_drives_asks_the_scope_when_given_one():
    from app.orgs.scope import Scope

    on = Scope(actor_id="u1", role="coordinator", org_id="o1", group_ids=["g1"], perms={"drives": True})
    off = Scope(actor_id="u2", role="coordinator", org_id="o1", group_ids=["g1"], perms={"drives": False})
    assert H.can_run_drives(on) and not H.can_run_drives(off)


def test_eligible_batch_department_and_readiness():
    assert H.eligible(row(), 60, POST)
    assert H.eligible(row(branch="IT"), 90, POST)  # case and spacing ignored
    assert not H.eligible(row(), 59, POST)
    assert not H.eligible(row(), None, POST)  # no score yet: not eligible when a minimum is set
    assert not H.eligible(row(batch=2027), 90, POST)
    assert not H.eligible(row(batch=None), 90, POST)
    assert not H.eligible(row(branch="ECE"), 90, POST)
    assert not H.eligible(row(branch=""), 90, POST)
    open_post = {"batch": None, "departments": [], "min_readiness": 0}
    assert H.eligible(row(batch=None, branch=""), None, open_post)  # no limits: every sharing student
    assert not H.eligible(row(), 99, None)  # not posted yet


def test_visible_only_when_opted_in_and_shared():
    assert not H.visible(None)
    assert not H.visible({"opted_in": True, "shared_at": None})
    assert not H.visible({"opted_in": False, "shared_at": "t"})  # withdrew
    assert H.visible({"opted_in": True, "shared_at": "t"})


def test_status_and_funnel():
    docs = [
        {"opted_in": True, "shared_at": "t", "stage": "offered"},
        {"opted_in": True, "shared_at": "t", "stage": "interviewed"},
        {"opted_in": True, "shared_at": "t", "stage": "shortlisted"},
        {"opted_in": True, "shared_at": "t", "stage": "not_selected"},
        {"opted_in": True, "shared_at": "t", "stage": "none"},
        {"opted_in": True, "shared_at": None, "stage": "none"},
        {"opted_in": False, "shared_at": None, "withdrawn_at": "t", "stage": "shortlisted"},
    ]
    assert H.funnel(10, docs) == {"eligible": 10, "optedIn": 6, "shared": 5, "shortlisted": 3, "interviewed": 2,
                                  "offers": 1}  # fmt: skip
    assert [H.status(d) for d in docs] == ["offered", "interviewed", "shortlisted", "not_selected", "shared",
                                           "opted_in", "withdrawn"]  # fmt: skip
    assert H.status(None) == "eligible"
    assert all(s in H.STATUS_NAMES for s in ("eligible", "opted_in", "shared", "withdrawn", *H.STAGES))


def test_post_view_and_salary_text():
    p = {"role": "SDE", "salary_lpa": 4.5, "salary_max_lpa": 6.0, "city": "Pune", "batch": 2026,
         "departments": ["CSE"], "min_readiness": 55, "drive_date": "2027-01-10"}  # fmt: skip
    v = H.post_view(p)
    assert v["salaryLpa"] == 4.5 and v["minReadiness"] == 55 and v["driveDate"] == "2027-01-10"
    assert H.salary_text(p) == "4.5 to 6 LPA"
    assert H.salary_text({**p, "salary_max_lpa": None}) == "4.5 LPA"
    assert H.post_view(None) is None and H.salary_text(None) == ""


def test_company_sees_wording_names_what_is_shared():
    for word in ("opt in", "name", "nm7 ID", "skill scores", "resume", "withdrawing"):
        assert word in H.COMPANY_SEES
    assert "phone" in H.COMPANY_SEES and "without" in H.COMPANY_SEES
