"""Dashboard menu upgrade, the pure rules (no database): names (lengths, < >, links, duplicate section names, Overview
first and More last), outside links and the allow-list (the same list as frontend/src/lib/meMenu.js), names stored
escaped, the "New" tag's end date by the server's date, "Undo last save" within 7 days, and the audit's old -> new."""

import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.simple.me_menu import (
    D1_GONE,
    ITEM_NAME,
    KEYS,
    LEGACY_TARGETS,
    SECTION_NAME,
    TARGETS,
    AdminMenu,
    SavedMenu,
    link_issue,
    live_default,
    menu_changes,
    menu_today,
    name_issue,
    new_tag_on,
    target_issue,
    undo_open,
)

FRONT = Path(__file__).resolve().parents[2] / "frontend" / "src"
ITEM = {"key": "x_mock01", "name": "Mock tests", "icon": "book", "to": "/me/practice/mock", "section": "s_tests1"}
BASE = {
    "groups": [["Overview", ["home"]], ["s_tests1", ["x_mock01"]], ["Manual apply", ["jobs"]], ["More", ["help"]]],
    "sections": [{"id": "s_tests1", "name": "Tests"}],
    "items": [ITEM],
}


def ok(**kw) -> AdminMenu:
    return AdminMenu.model_validate({**BASE, **kw})


def bad(**kw) -> None:
    with pytest.raises(ValidationError):
        AdminMenu.model_validate({**BASE, **kw})


def test_name_lengths_and_plain_text():
    assert "at least 2" in name_issue("A", ITEM_NAME)
    assert name_issue("ab", ITEM_NAME) == ""
    assert name_issue("x" * 28, ITEM_NAME) == ""
    assert "at most 28" in name_issue("x" * 29, ITEM_NAME)
    assert name_issue("x" * 24, SECTION_NAME) == ""
    assert "at most 24" in name_issue("x" * 25, SECTION_NAME)
    for b in ["<b>Jobs</b>", "a > b", "https://x.com", "Visit www.site", "nm7.si jobs", "javascript:alert", "data:x"]:
        assert name_issue(b, ITEM_NAME), b
    for g in ["Jobs & offers", "My CV, my way", "Practice (new)", "ఉద్యోగాలు", "Step 1: start", "  spaced   out "]:
        assert name_issue(g, ITEM_NAME) == "", g


def test_admin_menu_validation():
    m = ok(names={"practice": "  Practice   zone "}, groupNames={"More": "Everything else"})
    assert m.names == {"practice": "Practice zone"}
    bad(names={"practice": "x"})
    bad(names={"practice": "<i>Practice</i>"})
    bad(names={"practice": "see example.com"})
    bad(names={"nope": "Fine name"})
    bad(groupNames={"Manual apply": "x" * 25})
    bad(groupNames={"Manual apply": "TESTS"})  # the same as a new section, ignoring case
    bad(groupNames={"Manual apply": "more"})  # the same as nm7's More
    bad(sections=[{"id": "s_tests1", "name": "Tests"}, {"id": "s_tests2", "name": "tests"}])
    bad(groups=[["s_tests1", ["x_mock01"]], ["Overview", ["home"]], ["More", ["help"]]])  # Overview stays first
    bad(groups=[["Overview", ["home"]], ["More", ["help"]], ["s_tests1", ["x_mock01"]]])  # More stays last
    bad(groups=[["Overview", ["home"]], ["s_other1", ["x_mock01"]]])  # an unknown section id
    bad(groups=[["Overview", ["home", "x_other1"]]])  # an unknown item id
    bad(items=[{**ITEM, "section": "s_none01"}])
    bad(items=[ITEM, ITEM])
    bad(items=[{**ITEM, "icon": "rocket"}])
    bad(newUntil={"x_mock01": "2026-02-30"})
    bad(newUntil={"x_mock01": "soon"})
    bad(heading=["nope"])


def test_outside_links_and_the_allow_list():
    assert link_issue("https://example.org/jobs?x=1#top") == ""
    for b in [
        "javascript:alert(1)", "JavaScript:alert(1)", "data:text/html,hi", "http://example.org", "//example.org",
        "https://", "https://example", "https://user@example.org", "https://example.org:8443/", "https://exa mple.org",
        'https://example.org/"x', "ftp://example.org", "", "https://example.org/" + "a" * 300, "https://exa\nmple.org",
    ]:  # fmt: skip
        assert link_issue(b), b
    assert target_issue("https://example.org", False)  # no tick: an nm7 page only
    assert target_issue("https://example.org", True) == ""
    assert target_issue("/me/practice/mock", False) == ""
    assert target_issue("/me/practice/mock", True)
    assert target_issue("/admin", False)
    bad(items=[{**ITEM, "to": "javascript:alert(1)", "external": True}])
    bad(items=[{**ITEM, "to": "https://example.org"}])
    bad(items=[{**ITEM, "to": "/admin/team"}])
    assert (
        ok(items=[{**ITEM, "to": " https://example.org/a ", "external": True}]).items[0].to == "https://example.org/a"
    )


def test_allow_list_is_the_same_as_the_frontend():
    src = (FRONT / "lib" / "meMenu.js").read_text(encoding="utf-8")
    block = src[src.index("export const TARGETS = [") : src.index("];", src.index("export const TARGETS = ["))]
    assert set(re.findall(r"to: '([^']+)'", block)) == set(TARGETS)
    deeps = ("/me/prep#mock-tests", "/me/practice/prompts?tab=challenges", "/me/interviews", "/me/practice/daily")
    for deep in (*deeps, "/me/practice/aptitude/essay", "/me/practice/aptitude"):
        assert deep in TARGETS
    assert any(t.startswith("/me/learn/") for t in TARGETS)
    assert "/me/find-jobs?experience=fresher" in TARGETS
    start = src.index("export const LEGACY_TARGETS = {")
    legacy = src[start : src.index("};", start)]
    assert dict(re.findall(r"'([^']+)': '([^']+)'", legacy)) == LEGACY_TARGETS


def test_old_public_jobs_shortcut_is_kept_and_moved_inside_the_dashboard():
    # PR G: a shortcut saved with /jobs?... still counts, and is stored as /me/find-jobs?...
    assert target_issue("/jobs?saved=1", False) == ""
    assert ok(items=[{**ITEM, "to": "/jobs?experience=fresher"}]).items[0].to == "/me/find-jobs?experience=fresher"
    assert all(v in TARGETS for v in LEGACY_TARGETS.values())


def test_names_stored_escaped():
    m = ok(groupNames={"Manual apply": "Work & offers"}, sections=[{"id": "s_tests1", "name": 'Tom\'s "tests"'}])
    out = m.stored()
    assert out["groupNames"] == {"Manual apply": "Work &amp; offers"}
    assert out["sections"][0]["name"] == "Tom&#x27;s &quot;tests&quot;"
    assert "heading" not in ok(heading=["practice"]).stored()  # the tick counts only for a renamed item


def test_personal_menu_lists_admin_ids_only():
    s = SavedMenu.model_validate({"groups": [["s_tests1", ["x_mock01", "learn"]]], "hidden": ["x_gov001"]})
    assert s.stored() == {"groups": [["s_tests1", ["x_mock01", "learn"]]], "hidden": ["x_gov001"], "tabs": []}
    for b in ({"groups": [["s_TESTS", ["home"]]]}, {"hidden": ["x_<b>"]}, {"groups": [["Secret", ["home"]]]}):
        with pytest.raises(ValidationError):
            SavedMenu.model_validate(b)
    assert "home" in KEYS


def test_new_tag_expiry_by_server_date():
    assert new_tag_on("2026-12-10", date(2026, 12, 8))
    assert new_tag_on("2026-12-10", date(2026, 12, 10))
    assert not new_tag_on("2026-12-10", date(2026, 12, 11))
    assert not new_tag_on("2026-13-01", date(2026, 12, 8))
    assert not new_tag_on(None, date(2026, 12, 8))
    menu = {"groups": [], "newUntil": {"jobs": "2026-12-10", "auto": "2026-12-01"}}
    assert live_default(menu, date(2026, 12, 8))["newUntil"] == {"jobs": "2026-12-10"}
    assert live_default(None, date(2026, 12, 8)) is None
    # the server's day is India time: 20:00 UTC on 8 December is already 9 December in India
    assert menu_today(datetime(2026, 12, 8, 20, 0, tzinfo=UTC)) == date(2026, 12, 9)


def test_undo_within_7_days():
    at = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    assert undo_open(at, at)
    assert undo_open(at, at + timedelta(days=7))
    assert not undo_open(at, at + timedelta(days=7, seconds=1))
    assert not undo_open(at, at - timedelta(seconds=1))
    assert not undo_open(None, at)
    assert undo_open(at.replace(tzinfo=None), at + timedelta(days=1))  # a stored date without a time zone is UTC


def test_audit_old_new_for_every_rename_add_and_remove():
    old = ok(names={"practice": "Practice zone"}, groupNames={"Manual apply": "Work & offers"}).stored()
    new = ok(
        names={"practice": "Practice hub", "jobs": "Applied"},
        sections=[{"id": "s_tests1", "name": "Tests and more"}, {"id": "s_extra1", "name": "Extra"}],
        items=[ITEM, {**ITEM, "key": "x_gov001", "name": "Govt jobs", "to": "https://example.org", "external": True}],
        groups=[*BASE["groups"][:-1], ["s_extra1", []], ["More", ["help"]]],
        hidden=["jobs"],
    ).stored()
    got = {(c["kind"], c["key"], c["from"], c["to"]) for c in menu_changes(old, new)}
    assert ("rename_item", "practice", "Practice zone", "Practice hub") in got
    assert ("rename_item", "jobs", None, "Applied") in got
    assert ("rename_section", "Manual apply", "Work & offers", None) in got  # back to nm7's name; plain text
    assert ("rename_section", "s_tests1", "Tests", "Tests and more") in got
    assert ("add_section", "s_extra1", None, "Extra") in got
    assert ("add_item", "x_gov001", None, "Govt jobs (https://example.org)") in got
    assert ("hide_item", "jobs", "shown", "hidden") in got
    removed = {(c["kind"], c["key"]) for c in menu_changes(new, None)}
    assert {("remove_item", "x_mock01"), ("remove_item", "x_gov001"), ("remove_section", "s_extra1")} <= removed
    assert menu_changes(old, old) == []


def test_move_to_section_is_in_the_audit():
    """PR J: Admin's "Move to section" is logged like every other change, with the section before and after (nm7's
    own section for the role when the default had no saved menu yet)."""
    from app.simple.me_menu import sections_of

    before = ok(groups=[["Overview", ["home"]], ["Manual apply", ["jobs", "hire"]], ["More", ["help"]]]).stored()
    after = ok(groups=[["Overview", ["home"]], ["Manual apply", ["jobs"]], ["More", ["help", "hire"]]]).stored()
    got = {(c["kind"], c["key"], c["from"], c["to"]) for c in menu_changes(before, after, "seeker")}
    assert ("move_item", "hire", "Manual apply", "More") in got
    assert not any(k == "move_item" and key == "jobs" for k, key, _, _ in got)
    # the first save: moved away from nm7's own section
    first = {(c["kind"], c["key"], c["from"], c["to"]) for c in menu_changes(None, after, "student")}
    assert ("move_item", "hire", "Manual apply", "More") in first
    # into a section Admin added: its id; a shortcut added in the same save is an add, not a move
    added = ok(groups=[["Overview", ["home"]], ["s_tests1", ["x_mock01", "auto"]], ["More", ["help"]]]).stored()
    moves = {(c["key"], c["to"]) for c in menu_changes(None, added, "seeker") if c["kind"] == "move_item"}
    assert ("auto", "s_tests1") in moves and not any(k == "x_mock01" for k, _ in moves)
    # a default saved before the split reads its Jobs section as the two new ones: no false moves
    legacy = {"groups": [["Overview", ["home"]], ["Jobs", ["findjobs", "jobs", "auto", "integrations", "hire"]]]}
    assert sections_of(legacy)["auto"] == "Jobs automation" and sections_of(legacy)["hire"] == "Manual apply"
    assert [c for c in menu_changes(legacy, None, "seeker") if c["kind"] == "move_item"] == []
    assert menu_changes(after, after, "seeker") == []


def test_menu_saved_before_the_split_stays_valid():
    from app.simple.me_menu import AUTOMATION, DEFAULT_GROUPS, GROUPS, LEGACY_JOBS

    old = {"groups": [["Overview", ["home"]], ["Jobs", ["jobs", "auto", "practice"]]], "hidden": ["auto"], "tabs": []}
    assert SavedMenu.model_validate(old).stored()["groups"][1][0] == LEGACY_JOBS  # an older open tab may still save it
    bad(groupNames={"Jobs": "Work"})  # no longer shown, so it can't be renamed
    assert ok(groupNames={"Manual apply": "Apply myself", "Jobs automation": "Nm7 applies"}).group_names
    bad(groupNames={"Manual apply": "Jobs automation"})  # each section its own name
    for role, sections in DEFAULT_GROUPS.items():
        assert set(sections.values()) <= GROUPS, role
        assert {k for k, g in sections.items() if g == "Jobs automation"} == AUTOMATION
        assert {"findjobs", "jobs", "hire", "alerts"} <= set(sections) <= KEYS
        # PR D1: former items are no longer in a default section, but they stay valid keys (old menus still save)
        assert not {"matches", "savedjobs", "autoresults", "contests", "promptchallenges"} & set(sections)
        assert {"matches", "savedjobs", "autoresults", "contests", "promptchallenges"} <= KEYS


# ---------- PR MS: section switches, "Starts open / Starts closed" and the person's open sections ----------


def test_sections_switched_off_and_start_closed_are_stored():
    m = ok(offGroups=["Manual apply"], closed=["Manual apply", "s_tests1"])
    out = m.stored()
    assert out["offGroups"] == ["Manual apply"] and out["closed"] == ["Manual apply", "s_tests1"]
    plain = ok().stored()
    assert "offGroups" not in plain and "closed" not in plain  # nm7's default: nothing extra saved
    assert ok(closed=[]).stored()["closed"] == []  # every section starts open (More too)


@pytest.mark.parametrize(
    "kw",
    [
        {"offGroups": ["Overview"]},  # Overview is always on
        {"closed": ["Overview"]},  # and always open
        {"offGroups": ["More"]},  # holds Help & referral (listed) and Profile & settings (its nm7 section)
        {"offGroups": ["Nope"]},
        {"offGroups": ["s_other1"]},  # not a section of this menu
        {"closed": ["Jobs"]},  # the old section is gone
        {"offGroups": ["Manual apply", "Manual apply"]},
    ],
)
def test_section_switch_rules(kw):
    with pytest.raises(ValidationError):
        ok(**kw)


def test_more_may_go_off_once_the_always_on_items_moved_out():
    groups = [["Overview", ["home", "settings", "help"]], ["s_tests1", ["x_mock01"]], ["More", ["covers"]]]
    assert ok(groups=groups, offGroups=["More"]).stored()["offGroups"] == ["More"]


def test_audit_logs_section_switches_and_start():
    old = {"groups": [], "hidden": ["covers"], "tabs": []}
    new = {"groups": [], "hidden": [], "tabs": [], "offGroups": ["Learning"], "closed": ["Learning"]}
    got = {(c["kind"], c["key"], c["from"], c["to"]) for c in menu_changes(old, new, "seeker")}
    assert ("section_off", "Learning", "on", "off") in got
    assert ("section_start", "Learning", "open", "closed") in got
    assert ("section_start", "More", "closed", "open") in got  # More starts closed by default
    assert ("show_item", "covers", "hidden", "shown") in got
    back = {(c["kind"], c["key"]) for c in menu_changes(new, old, "seeker")}
    assert ("section_on", "Learning") in back


def test_open_sections_pref_rules():
    from app.simple.me_menu import MenuOpenIn

    v = MenuOpenIn.model_validate({"role": "student", "device": "phone", "open": {"Learning": True, "More": False}})
    assert v.open == {"Learning": True, "More": False}
    for bad in (
        {"role": "student", "device": "tv", "open": {}},
        {"role": "student", "device": "desk", "open": {"<script>": True}},
        {"role": "student", "device": "desk", "open": {f"s_abcd{i:02d}": True for i in range(40)}},
    ):
        with pytest.raises(ValidationError):
            MenuOpenIn.model_validate(bad)


def test_d1_old_shortcuts_to_moved_pages_are_kept_and_moved():
    # PR D1: a shortcut saved with a page that became a tab still counts, and is stored as the tab
    assert target_issue("/me/certificates", False) == ""
    assert ok(items=[{**ITEM, "to": "/me/payments"}]).items[0].to == "/me/orders?tab=payments"
    assert ok(items=[{**ITEM, "to": "/me/practice/mock"}]).items[0].to == "/me/prep#mock-tests"


def test_d1_gone_keys_match_the_frontend():
    src = (FRONT / "lib" / "meMenu.js").read_text(encoding="utf-8")
    line = src[src.index("export const D1_GONE = [") : src.index("];", src.index("export const D1_GONE = ["))]
    assert set(re.findall(r"'([a-z]+)'", line)) == D1_GONE
    assert D1_GONE <= KEYS
