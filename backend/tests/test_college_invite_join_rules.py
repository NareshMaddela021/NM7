"""College invite join (PR IV), the pure rules: a bulk invite's department and batch as branch and year, the
"verified by the college's list" view, and what a college sees for branch and year. No database; made-up data."""

from app.college import joinrules as J

YEAR = 2026
INV = {"department": "CSE", "batch": 2027, "joined_at": "t0"}


def test_an_invite_join_is_verified_and_group_codes_stay_unverified():
    assert J.status_for("invite") == J.VERIFIED
    assert J.status_for("group_code") == J.UNVERIFIED
    assert J.is_verified({"status": "verified"}) and not J.is_verified(None) and not J.is_verified({})
    # a verified membership stays verified (and keeps how it was verified) when an invite join comes later
    assert J.keep_best({"method": "domain", "status": J.VERIFIED}, "invite") == ("invite", J.VERIFIED)
    assert J.keep_best({"method": "group_code", "status": J.UNVERIFIED}, "invite") == ("invite", J.VERIFIED)


def test_department_and_batch_become_branch_and_year():
    assert J.branch_for_department("CSE") == "Computer Science (CSE)"
    assert J.branch_for_department("ece") == "Electronics and Communication (ECE)"
    assert J.branch_for_department("Marine  Engineering") == "Marine Engineering"  # the college's own words
    assert J.branch_for_department("") == "" and J.branch_for_department(None) == ""
    assert all(b in J.BRANCHES for b in J.DEPARTMENT_BRANCH.values())
    assert J.year_for_batch(2027, YEAR) == 2027
    assert J.year_for_batch(1990, YEAR) is None and J.year_for_batch(None, YEAR) is None
    assert J.year_for_batch(True, YEAR) is None and J.year_for_batch("2027", YEAR) is None
    assert J.invite_profile(INV, YEAR) == {"branch": "Computer Science (CSE)", "year": 2027}
    assert J.invite_profile({"department": "CSE"}, YEAR) == {"branch": "Computer Science (CSE)"}
    assert J.invite_profile(None, YEAR) == {}


def test_never_overwrites_what_the_student_gave():
    assert J.fill_missing({"branch": "Mechanical"}, {"branch": "Civil", "year": 2027}) == {
        "branch": "Mechanical",
        "year": 2027,
    }
    assert J.fill_missing(None, {"year": 2027}) == {"year": 2027}
    seen = J.with_invite({"method": "group_code", "status": "unverified", "year": 2028}, INV, YEAR)
    assert seen["status"] == J.VERIFIED and seen["method"] == "invite" and seen["verified_at"] == "t0"
    assert seen["year"] == 2028 and seen["branch"] == "Computer Science (CSE)"


def test_with_invite_view():
    assert J.with_invite(None, None, YEAR) is None
    c = {"method": "code", "status": "unverified"}
    assert J.with_invite(c, None, YEAR) is c  # no invite: unchanged
    legacy = J.with_invite(None, INV, YEAR)  # joined through an invite before the check was stored
    assert legacy == {
        "branch": "Computer Science (CSE)",
        "year": 2027,
        "method": "invite",
        "status": J.VERIFIED,
        "verified_at": "t0",
    }
    by_email = {"method": "domain", "status": J.VERIFIED, "verified_at": "t1", "domain": "x.ac.in"}
    kept = J.with_invite(by_email, INV, YEAR)
    assert kept["method"] == "domain" and kept["verified_at"] == "t1" and kept["year"] == 2027


def test_what_the_college_sees():
    m = {"college": {"branch": "Computer Science (CSE)", "year": 2027}}
    assert J.member_branch("ECE", m) == "ECE"  # the group's own branch question first
    assert J.member_branch("", m) == "Computer Science (CSE)" and J.member_branch(None, m) == "Computer Science (CSE)"
    assert J.member_branch("", {}) == ""
    assert J.member_year(m) == 2027
    assert J.member_year({**m, "academic": {"year": 2026}}) == 2026  # the marks for placements first
    assert J.member_year({"college": {"year": True}}) is None and J.member_year({}) is None
