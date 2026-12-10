"""College bulk invite, the row rules: every problem (red), every automatic fix (orange), department aliases, batch
and phone cleaning, group names and coordinators' own groups. Made-up students only."""

from datetime import UTC, datetime

from app.college import bulk_rules as B
from app.college.bulk_invite import csv_text, quiet, state_of

GOOD = {"roll_no": "21A01", "name": "Asha Rao", "email": "asha@example.com", "department": "CSE", "batch": "2026"}


def one(**kw):
    return B.check_rows([{**GOOD, **kw}])[0]


def codes(r):
    return r["problems"]


def test_a_good_row_has_no_problems_or_fixes():
    r = one()
    assert codes(r) == [] and r["fixes"] == []
    assert (r["department"], r["batch"], r["group"]) == ("CSE", 2026, "CSE 2026")


def test_each_error_type():
    assert codes(one(email="")) == ["email_missing"]
    assert codes(one(email="asha.example.com")) == ["email_invalid"]
    assert codes(one(email="asha@example")) == ["email_invalid"]
    assert codes(one(roll_no="")) == ["roll_missing"]
    assert codes(one(name=" ")) == ["name_missing"]
    assert codes(one(department="")) == ["department_missing"]
    assert codes(one(department="Underwater Basket Weaving")) == ["department_unknown"]
    assert codes(one(batch="next year")) == ["batch_invalid"]
    assert codes(one(name="Asha 2345 6789 0123")) == ["id_number"]  # an Aadhaar-like number is never stored


def test_duplicates_mark_every_copy():
    rows = B.check_rows(
        [
            GOOD,
            {**GOOD, "email": "other@example.com"},  # same roll number
            {**GOOD, "roll_no": "21A03", "email": "ASHA@example.com"},  # same email, other case
            {**GOOD, "roll_no": "21 a 04", "email": "x@example.com"},
            {**GOOD, "roll_no": "21A04", "email": "y@example.com"},  # same roll once spaces and case go
        ]
    )
    assert codes(rows[0]) == ["roll_duplicate", "email_duplicate"]
    assert codes(rows[1]) == ["roll_duplicate"]
    assert codes(rows[2]) == ["email_duplicate"]
    assert codes(rows[3]) == codes(rows[4]) == ["roll_duplicate"]


def test_department_aliases_are_fixed_and_shown():
    for written, code in [
        ("Electrical", "EEE"),
        ("Comp Sci", "CSE"),
        ("comp. sci.", "CSE"),
        ("Computer Science and Engineering", "CSE"),
        ("E.C.E", "ECE"),
        ("Mechanical Engineering", "MECH"),
        ("B.Tech CSE", "CSE"),
        ("cse", "CSE"),
        ("Information Technology", "IT"),
        ("AI and Data Science", "AIDS"),
    ]:
        r = one(department=written)
        assert codes(r) == [] and r["department"] == code, written
        assert r["fixes"] == [{"field": "department", "from": written, "to": code}], written
    assert one(department="EEE")["fixes"] == []  # already the code: nothing to show


def test_extra_departments_the_college_added():
    assert codes(B.check_rows([{**GOOD, "department": "Marine"}])[0]) == ["department_unknown"]
    r = B.check_rows([{**GOOD, "department": "marine"}], extra_departments=["Marine"])[0]
    assert codes(r) == [] and r["department"] == "Marine" and r["group"] == "Marine 2026"


def test_batch_and_phone_cleaning():
    r = one(batch="2022-2026")
    assert r["batch"] == 2026 and r["fixes"] == [{"field": "batch", "from": "2022-2026", "to": "2026"}]
    assert one(batch=2026.0)["batch"] == 2026 and one(batch=2026.0)["fixes"] == []  # a number from a spreadsheet
    r = one(batch="")
    assert r["batch"] is None and r["group"] == "CSE" and codes(r) == []
    assert one(phone="+91 98765 43210")["phone"] == "9876543210"
    r = one(phone="12345")
    assert r["phone"] == "" and r["fixes"] == [{"field": "phone", "from": "12345", "to": ""}] and codes(r) == []


def test_coordinators_only_into_their_own_groups():
    keys = {B.group_key("CSE", 2026)}
    rows = B.check_rows(
        [GOOD, {**GOOD, "roll_no": "2", "email": "b@example.com", "department": "ECE"}], allowed_keys=keys
    )
    assert codes(rows[0]) == [] and codes(rows[1]) == ["not_your_group"]


def test_counts_and_row_out():
    rows = B.check_rows([GOOD, {**GOOD, "roll_no": "2", "email": "", "department": "Electrical"}])
    rows.append(B.check_rows([{**GOOD, "roll_no": "3", "email": "c@example.com", "department": "Electrical"}])[0])
    rows[2]["i"] = 2
    assert B.counts(rows) == {"total": 3, "ok": 2, "problems": 1, "fixed": 1}
    out = B.row_out(rows[1])
    assert out["problems"] == [{"code": "email_missing", "message": B.MESSAGES["email_missing"]}]
    assert out["rollNo"] == "2" and out["department"] == "EEE"


def test_export_csv_quotes_formulas():
    t = datetime(2026, 12, 1, tzinfo=UTC)
    row = {"roll_no": "=1+2", "name": "+Asha", "email": "@x@example.com", "department": "-CSE", "batch": 2026,
           "phone": "", "group_id": "g", "status": "sent", "expires_at": datetime(2026, 12, 9, tzinfo=UTC)}  # fmt: skip
    text = csv_text([row], {"g": "CSE 2026"}, t)
    line = text.splitlines()[1]
    assert line.startswith("'=1+2,'+Asha,'@x@example.com,'-CSE,2026,,CSE 2026,not_opened")


def test_states_and_quiet_hours():
    t = datetime(2026, 12, 1, 6, 0, tzinfo=UTC)  # 11:30 IST
    exp = datetime(2026, 12, 9, tzinfo=UTC)
    assert state_of({"status": "sent", "expires_at": exp}, t) == "not_opened"
    assert state_of({"status": "sent", "expires_at": exp, "opened_at": t}, t) == "opened"
    assert state_of({"status": "sent", "expires_at": t}, t) == "expired"
    assert state_of({"status": "bounced", "expires_at": exp}, t) == "bounced"
    assert not quiet(t) and quiet(datetime(2026, 12, 1, 17, 0, tzinfo=UTC))  # 22:30 IST
