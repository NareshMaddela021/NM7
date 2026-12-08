"""College joining check, the pure rules (app/college/joinrules.py): domains (subdomains allowed), the public-mail
blocklist, the college code (rotation invalidates the old code), which way in gives which status, branch and year.
No database. Every college and address here is made up."""

import pytest

from app.college import joinrules as J


# ---------- domains ----------
def test_normalize_domain_takes_addresses_links_and_case():
    assert J.normalize_domain(" @Student.JNTUA.ac.in. ") == "student.jntua.ac.in"
    assert J.normalize_domain("asha@jntua.ac.in") == "jntua.ac.in"
    assert J.normalize_domain("https://www.jntua.ac.in/admissions") == "jntua.ac.in"


def test_domain_matching_exact_and_subdomains_but_not_lookalikes():
    allowed = ["jntua.ac.in", "srm.edu.in"]
    assert J.domain_matches("asha@jntua.ac.in", allowed) == "jntua.ac.in"
    # subdomains are allowed: colleges often give students addresses on one; the address is still proved by code
    assert J.domain_matches("asha@student.jntua.ac.in", allowed) == "jntua.ac.in"
    assert J.domain_matches("ravi@cse.student.srm.edu.in", allowed) == "srm.edu.in"
    assert J.domain_matches("student.jntua.ac.in", allowed) == "jntua.ac.in"
    # look-alikes never match
    assert J.domain_matches("asha@fakejntua.ac.in", allowed) is None
    assert J.domain_matches("asha@jntua.ac.in.evil.com", allowed) is None
    assert J.domain_matches("asha@gmail.com", allowed) is None
    assert J.domain_matches("", allowed) is None
    # a public suffix stored by mistake never matches everyone
    assert J.domain_matches("asha@anything.ac.in", ["ac.in"]) is None


def test_domain_candidates_never_include_a_public_suffix():
    assert J.domain_candidates("asha@student.jntua.ac.in") == ["student.jntua.ac.in", "jntua.ac.in"]
    assert J.domain_candidates("asha@iith.ac.in") == ["iith.ac.in"]
    assert J.domain_candidates("x@college.edu") == ["college.edu"]


@pytest.mark.parametrize(
    "domain",
    ["gmail.com", "GMAIL.com", "yahoo.com", "yahoo.co.in", "outlook.com", "hotmail.com", "live.com", "icloud.com",
     "rediffmail.com", "protonmail.com", "zoho.com", "mailinator.com", "yopmail.com", "mail.gmail.com"],
)  # fmt: skip
def test_public_and_throwaway_mail_domains_are_refused(domain):
    assert J.domain_problem(domain)
    with pytest.raises(ValueError):
        J.clean_domains([domain])


BAD_SHAPES = ["ac.in", "edu.in", "co.in", "in", "com", "not a domain", "jntua..ac.in", "-x.ac.in"]


@pytest.mark.parametrize("domain", BAD_SHAPES)
def test_bare_suffixes_and_bad_shapes_are_refused(domain):
    assert J.domain_problem(domain)


def test_college_domains_are_cleaned_and_deduplicated():
    assert J.clean_domains(["JNTUA.ac.in", "@jntua.ac.in", "", "student.jntua.ac.in"]) == [
        "jntua.ac.in",
        "student.jntua.ac.in",
    ]
    assert J.domain_problem("iith.ac.in") is None and J.domain_problem("college.edu") is None
    with pytest.raises(ValueError, match="up to"):
        J.clean_domains([f"c{i}.ac.in" for i in range(J.MAX_DOMAINS + 1)])


# ---------- the college code ----------
def test_codes_are_random_readable_and_compared_exactly():
    codes = {J.new_college_code() for _ in range(200)}
    assert len(codes) == 200
    for c in codes:
        assert len(c) == J.CODE_LENGTH and set(c) <= set(J.CODE_ALPHABET)
        assert not set(c) & set("01OIL")
    c = next(iter(codes))
    assert J.college_code_matches(c.lower(), c) and J.college_code_matches(f" {c[:4]}-{c[4:]} ", c)
    assert not J.college_code_matches(c[:-1], c)
    assert not J.college_code_matches("", "") and not J.college_code_matches(c, None)


def test_rotation_makes_the_old_code_stop_working():
    old = J.new_college_code()
    new = J.rotate_code(old)
    assert new != old
    assert J.college_code_matches(new, new)
    assert not J.college_code_matches(old, new)  # the college now holds `new`: the old code fails
    assert J.rotate_code(None)


# ---------- verification ----------
def test_which_way_in_gives_which_status():
    assert J.status_for("domain") == "verified"
    assert J.status_for("code") == "verified"
    assert J.status_for("list") == "unverified"
    assert J.status_for("group_code") == "unverified"
    assert J.status_for("request") == "unverified"
    assert J.status_for("anything else") == "unverified"


def test_a_verified_membership_never_goes_back_to_unverified():
    assert J.keep_best(None, "list") == ("list", "unverified")
    assert J.keep_best({"method": "list", "status": "unverified"}, "code") == ("code", "verified")
    assert J.keep_best({"method": "domain", "status": "verified"}, "list") == ("domain", "verified")
    assert J.keep_best({"method": "domain", "status": "verified"}, "code") == ("code", "verified")


# ---------- branch and year ----------
def test_branch_from_the_list_or_other_with_own_words():
    assert J.clean_branch("Mechanical") == "Mechanical"
    assert J.clean_branch("Other", "  Marine   Engineering ") == "Marine Engineering"
    assert J.clean_branch("") == ""
    assert J.OTHER == J.BRANCHES[-1]
    with pytest.raises(ValueError):
        J.clean_branch("Underwater basket weaving")
    with pytest.raises(ValueError):
        J.clean_branch("Other", " ")


def test_year_of_passing_choices():
    ys = J.year_choices(2026)
    assert ys[0] == 2022 and ys[-1] == 2032 and 2026 in ys
