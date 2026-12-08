"""Team and access (PR U2), without a database (pytest --noconftest): the role/section table and that roles.py and
frontend roles.js agree, Custom ticks, the last-Owner rule, "access until", invite expiry and single use, and the
separate admin sign-in key. Made-up data only."""

import os
import re
import typing
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

os.environ.setdefault("APP_ENV", "test")  # keyed hashes need settings; CI's conftest sets the same

import pytest  # noqa: E402

from app.admin.roles import (  # noqa: E402
    ALL_SECTIONS,
    CUSTOM_SECTIONS,
    ROLE_LABELS,
    ROLES,
    USER_ACTIONS,
    USER_TABS,
    can,
    clean_sections,
    sections_of,
    user_actions,
    user_tabs,
)
from app.admin.team_rules import (  # noqa: E402
    INVITE_MAX_ATTEMPTS,
    INVITE_TTL,
    access_ended,
    access_until_from_date,
    invite_hash,
    invite_issue,
    last_owner_blocks,
    member_status,
    role_issue,
    until_date,
)
from app.core.time import IST  # noqa: E402

ROLES_JS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "pages" / "admin" / "roles.js"
T = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)


# ---------- roles.py and roles.js ----------


def _js() -> str:
    return ROLES_JS.read_text(encoding="utf-8")


def _js_list(text: str) -> list[str]:
    return re.findall(r"'([a-z_]+)'", text)


def js_roles() -> dict[str, tuple[str, list[str]]]:
    block = re.search(r"export const ROLES = \{(.*?)\n\};", _js(), re.S).group(1)
    out = {}
    for key, label, perms in re.findall(r"^\s*(\w+): \{ label: '([^']+)', can: \[([^\]]*)\] \},?$", block, re.M):
        out[key] = (label, _js_list(perms))
    return out


def js_table(name: str) -> dict[str, list[str]]:
    block = re.search(rf"export const {name} = \{{(.*?)\n\}};", _js(), re.S).group(1)
    return {k: _js_list(v) for k, v in re.findall(r"^\s*(\w+): \[([^\]]*)\],?$", block, re.M)}


def test_roles_py_and_roles_js_agree():
    js = js_roles()
    assert set(js) == set(ROLES)
    for key, (label, perms) in js.items():
        assert label == ROLE_LABELS[key]
        assert set(perms) == ROLES[key], key
    custom = re.search(r"export const CUSTOM_SECTIONS = \[([^\]]*)\]", _js()).group(1)
    assert _js_list(custom) == list(CUSTOM_SECTIONS)
    tabs = js_table("USER_TABS")  # owner: every tab (USER_TAB_LABELS), written as a map in roles.js
    assert {k: tuple(v) for k, v in tabs.items()} == {k: v for k, v in USER_TABS.items() if k != "owner"}
    actions = js_table("USER_ACTIONS")
    assert {k: tuple(v) for k, v in actions.items()} == USER_ACTIONS


def test_the_api_role_list_is_roles_py():
    from app.admin.team import RoleKey

    assert set(typing.get_args(RoleKey)) == set(ROLES)


def test_every_role_has_a_label_and_known_sections():
    assert set(ROLE_LABELS) == set(ROLES)
    assert [ROLE_LABELS[r] for r in ("jobs_companies", "colleges", "content", "practice", "custom")] == [
        "Jobs and companies",
        "Colleges",
        "Content",
        "Practice",
        "Custom",
    ]
    for role, perms in ROLES.items():
        assert perms <= set(ALL_SECTIONS), role
        if role != "owner":
            assert "team" not in perms  # only Owners add people and change roles


def test_new_role_mapping():
    assert sections_of("jobs_companies") == {"dashboard", "jobs", "companies"}
    assert sections_of("colleges") == {"dashboard", "organizations"}
    assert sections_of("content") == {"dashboard", "seo"}
    assert sections_of("practice") == {"dashboard", "jobs"}
    for role in ("jobs_companies", "colleges", "content", "practice"):
        assert not can(role, "customers") and not can(role, "payments") and not can(role, "team")
        assert user_tabs(role) == () and user_actions(role) == ()  # no Users section: no user page


# ---------- Custom ticks ----------


def test_custom_ticks():
    assert sections_of("custom") == set()
    assert sections_of("custom", ["jobs", "seo"]) == {"jobs", "seo"}
    assert can("custom", "jobs", ["jobs"]) and not can("custom", "orders", ["jobs"])
    # Team and access can never be ticked, unknown names are dropped, repeats folded
    assert clean_sections(["team", "seo", "seo", "nope"]) == ["seo"]
    assert not can("custom", "team", ["team"])
    # other roles ignore ticks
    assert can("finance", "payments", []) and not can("finance", "jobs", ["jobs"])
    # the Users section ticked: the same tabs and actions as Support
    assert user_tabs("custom", ["customers"]) == user_tabs("support")
    assert user_actions("custom", ["customers"]) == user_actions("support")
    assert user_tabs("custom", ["jobs"]) == ()
    assert "team" not in CUSTOM_SECTIONS and set(CUSTOM_SECTIONS) == set(ALL_SECTIONS) - {"team"}


def test_role_issue():
    assert role_issue("ops", [], None) is None
    assert role_issue("custom", ["jobs"], None) is None
    assert role_issue("custom", [], None) == "Tick at least one section for Custom."
    assert "Team and access" in role_issue("custom", ["team"], None)
    assert role_issue("superuser", [], None) == "Pick one of the roles."
    until = datetime(2027, 1, 1, tzinfo=IST)
    assert role_issue("support", [], until) is None
    assert "Owners have no end date" in role_issue("owner", [], until)  # time can never remove the last Owner


# ---------- the last Owner ----------


def test_last_owner_rule():
    one = {"a"}
    for change in ({"removing": True}, {"switching_off": True}, {"new_role": "ops"}):
        assert last_owner_blocks("a", "owner", one, **change)
        assert not last_owner_blocks("a", "owner", {"a", "b"}, **change)  # another active Owner stays
    assert not last_owner_blocks("a", "owner", one, new_role="owner")  # Owner to Owner (e.g. a new date) is fine
    assert not last_owner_blocks("a", "owner", one)  # nothing that loses an Owner
    assert not last_owner_blocks("x", "ops", one, removing=True)  # not an Owner
    assert not last_owner_blocks("c", "owner", one, removing=True)  # an Owner who isn't active (switched off)


# ---------- access until ----------


def test_access_until_from_date():
    today = date(2026, 12, 8)
    end = access_until_from_date("2026-12-20", today)
    assert end == datetime(2026, 12, 20, 0, 0, tzinfo=IST)  # access ends as the date starts, in India
    assert end.astimezone(UTC) == datetime(2026, 12, 19, 18, 30, tzinfo=UTC)
    assert until_date(end) == "2026-12-20"
    assert access_until_from_date(None, today) is None and access_until_from_date("", today) is None
    for bad in ("2026-12-08", "2026-12-01", "20-12-2026", "tomorrow", "2030-01-01"):
        with pytest.raises(ValueError):
            access_until_from_date(bad, today)


def test_access_ends_on_the_date():
    end = access_until_from_date("2026-12-20", date(2026, 12, 8))
    assert not access_ended(None, T)
    assert not access_ended(end, end - timedelta(seconds=1))
    assert access_ended(end, end) and access_ended(end, end + timedelta(days=1))


def test_member_status():
    end = datetime(2026, 12, 10, tzinfo=IST)
    ready = {"password_hash": "x", "totp_secret_enc": "y", "disabled_at": None, "admin_access_until": end}
    assert member_status(ready, T) == "active"
    assert member_status({**ready, "password_hash": ""}, T) == "invited"
    assert member_status({**ready, "disabled_at": T}, T) == "off"
    assert member_status(ready, end) == "ended"
    assert member_status({**ready, "disabled_at": T}, end + timedelta(days=1)) == "ended"


# ---------- invites ----------


def test_invite_expires_after_48_hours_and_works_once():
    assert INVITE_TTL == timedelta(hours=48)
    inv = {"used_at": None, "expires_at": T + INVITE_TTL, "attempts": 0}
    assert invite_issue(inv, T) is None
    assert invite_issue(inv, T + timedelta(hours=47, minutes=59)) is None
    assert invite_issue(inv, T + INVITE_TTL) == "expired"
    assert invite_issue({**inv, "used_at": T}, T) == "used"
    assert invite_issue({**inv, "attempts": INVITE_MAX_ATTEMPTS}, T) == "locked"
    assert invite_issue(None, T) == "missing"


def test_invite_token_is_stored_as_a_keyed_hash():
    from app.core.security import hash_token

    token = "made-up-token-for-tests-0123456789"
    h = invite_hash(token)
    assert h == invite_hash(token) and token not in h and len(h) == 64
    assert h != hash_token(token)  # its own purpose: a session token hash can never match an invite
    assert invite_hash(token + "x") != h


# ---------- the separate admin sign-in ----------


def test_linked_admin_sign_in_never_shares_the_customer_key():
    from app.auth.models import User

    person = User(email="Asha.Test@example.com", name="Asha Test", role="customer", password_hash="")
    admin = User(
        email="Asha.Test@example.com",
        name="Asha Test",
        role="admin",
        admin_role="support",
        password_hash="",
        linked_user_id=person.id,
    )
    assert person.email_lc == "asha.test@example.com"
    assert admin.email_lc == "asha.test@example.com#admin"  # not an address: no customer flow can find it
    removed = User(**{**admin.model_dump(by_alias=True), "admin_removed_at": T})
    assert removed.email_lc == f"asha.test@example.com#removed:{admin.id}"  # freed for a later invite
    old = User(email="ops@example.com", name="Ops", role="admin", admin_role="ops", password_hash="")
    assert old.email_lc == "ops@example.com"  # admins made with the CLI keep their key
