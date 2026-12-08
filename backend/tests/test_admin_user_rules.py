"""Admin → Users (PR U1), without a database (pytest --noconftest): the role-to-tab table, the phone mask, the
search kinds, the secret stripping and the college fields."""

import pytest

from app.admin.roles import ROLES, USER_ACTIONS, USER_TABS, USER_TABS_ALL, user_actions, user_tabs
from app.admin.user_rules import classify_query, college_fields, mask_phone, status_of, strip_secrets


def test_role_to_tab_mapping():
    assert user_tabs("owner") == USER_TABS_ALL
    assert user_tabs("support") == ("overview", "money", "support")  # as the spec says: Support sees these three
    for role in ("ops", "finance", "quality", None, "nobody"):
        assert user_tabs(role) == ()  # no "customers" section: no user page at all
    assert "delete" in user_actions("owner") and "delete" not in user_actions("support")
    assert user_actions("finance") == ()


def test_every_role_with_tabs_can_open_the_page_and_tabs_are_known():
    for role, tabs in USER_TABS.items():
        assert role in ROLES and "customers" in ROLES[role]
        assert set(tabs) <= set(USER_TABS_ALL) and "overview" in tabs
    for role in USER_ACTIONS:
        assert role in USER_TABS


@pytest.mark.parametrize(
    ("phone", "masked"),
    [
        ("+91 98765 43421", "+91 ••••• ••421"),
        ("+919876543421", "+91 ••••• ••421"),
        ("9876543421", "+91 ••••• ••421"),
        ("+1 415 555 0123", "+1 ••••• ••123"),
        ("", ""),
        (None, ""),
        ("12", ""),
    ],
)
def test_phone_mask(phone, masked):
    assert mask_phone(phone) == masked
    if phone:
        assert "98765" not in mask_phone(phone)


@pytest.mark.parametrize(
    ("q", "kind", "value"),
    [
        ("nm7-26-001234", "nm7", "NM7-26-001234"),
        ("NM7 26 001234", "nm7", "NM7-26-001234"),
        ("nm726001234", "nm7", "NM7-26-001234"),
        ("Sai@Example.com", "email", "sai@example.com"),
        ("+91 98765 43421", "phone", "9876543421"),
        ("98765-43421", "phone", "9876543421"),
        ("Sai  Varsha", "text", "Sai Varsha"),
        ("26CSE014", "text", "26CSE014"),  # a roll number: searched as text and in roll numbers
        ("   ", "", ""),
    ],
)
def test_search_kinds(q, kind, value):
    assert classify_query(q) == (kind, value)


def test_secrets_never_leave():
    doc = {
        "name": "Test Person",
        "password_hash": "x",
        "totp_secret_enc": "x",
        "google": {"sub": "1", "access_token": "x"},
        "payments": [{"amount": 100, "card": {"last4": "4242"}, "card_last4": "4242", "method": "card"}],
        "kyc": {"doc": "x"},
        "id_document": "x",
        "aadhaar": "x",
        "certificates": [{"title": "Course", "file": b"%PDF"}],
        "nested": {"recoveryCodes": ["x"], "sessions": [1], "refreshToken": "x", "keep": 1},
    }
    out = strip_secrets(doc)
    text = repr(out)
    for bad in ("password", "totp", "token", "4242", "kyc", "id_document", "aadhaar", "PDF", "recovery", "sessions"):
        assert bad not in text
    assert out["name"] == "Test Person" and out["payments"][0]["method"] == "card" and out["nested"]["keep"] == 1


def test_status_and_college_fields():
    assert status_of({"deletion": {"erase_at": 1}, "email_verified_at": 1}) == "deleting"
    assert status_of({"disabled_at": 1, "email_verified_at": 1}) == "paused"
    assert status_of({}) == "unverified"
    assert status_of({"email_verified_at": 1}) == "active"
    defs = [
        {"key": "roll_number", "label": "Roll number"},
        {"key": "dept", "label": "Branch"},
        {"key": "batch", "label": "Batch"},
    ]
    got = college_fields({"roll_number": "26CSE014", "dept": "CSE", "batch": "2026"}, defs)
    assert got == {"roll": "26CSE014", "branch": "CSE", "year": "2026"}
    assert college_fields(None, None) == {"roll": "", "branch": "", "year": ""}
