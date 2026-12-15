"""The /me dashboard menu in the person's own order: saved on the account per role, known items only, size-capped,
reset with `saved: null`, logged. Edit menu 2.0: items may sit in another group. Admin's default menu per role
(Admin > Setup > Dashboard menu): owner + two-step only, audited, sent to people with no menu of their own.
Dashboard menu upgrade: Owner only (also against a role holding Settings), the Owner's two-step code on every change,
audit entries with old -> new for every rename, add and remove, "Undo last save" within 7 days, and the server
refusing bad names and shortcut targets."""

from datetime import timedelta

import pyotp

from app.admin.roles import ROLES
from app.core.db import AUDIT_LOG, SESSIONS, SETTINGS, USERS
from app.core.security import decrypt
from app.core.time import now
from app.site import SITE
from tests.conftest import signup


async def fresh_code(db, email="owner@nm7.si") -> str:
    """A two-step code the Owner has not used yet (each code works once; the test frees the last step first)."""
    await db[USERS].update_one({"email": email}, {"$set": {"totp_last_step": None}})
    u = await db[USERS].find_one({"email": email})
    return pyotp.TOTP(decrypt(u["totp_secret_enc"])).now()


URL = "/api/me/simple"
SAVED = {
    "groups": [["Overview", ["home", "messages", "orders"]], ["Resume tools", ["profile", "resumes", "ats"]]],
    "hidden": ["covers"],
    "tabs": ["home", "jobs", "resumes"],
}


async def test_menu_saved_per_role_and_reset(client, outbox, db):
    await signup(client, outbox, email="menu@example.com", name="Menu Person")
    assert (await client.get(URL)).json()["menu"] == {}
    r = await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": SAVED}})
    assert r.status_code == 200, r.text
    assert r.json()["menu"] == {"seeker": SAVED}
    assert (await client.get(URL)).json()["menu"]["seeker"] == SAVED  # the same on every device: it is on the account
    await client.put(f"{URL}/prefs", json={"menu": {"role": "student", "saved": {"tabs": ["home", "learn"]}}})
    menu = (await client.get(URL)).json()["menu"]
    assert menu["seeker"] == SAVED and menu["student"] == {"groups": [], "hidden": [], "tabs": ["home", "learn"]}
    # other prefs untouched; reset goes back to the default order
    r = (await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": None}})).json()
    assert "seeker" not in r["menu"] and "student" in r["menu"]
    uid = (await db[USERS].find_one({"email": "menu@example.com"}))["_id"]
    logs = [a async for a in db[AUDIT_LOG].find({"actor_id": uid, "action": "simple.prefs"})]
    assert any((a.get("data") or {}).get("menu") == {"role": "seeker", "reset": True} for a in logs)


async def test_menu_only_known_items_and_capped(client, outbox):
    await signup(client, outbox, email="menu2@example.com", name="Menu Two")
    bad = [
        {"groups": [["Overview", ["home", "nope"]]]},  # unknown item
        {"groups": [["Secret", ["home"]]]},  # unknown group
        {"groups": [["Manual apply", ["jobs"]], ["Manual apply", ["auto"]]]},  # group twice
        {"groups": [["Manual apply", ["jobs", "jobs"]]]},  # item twice
        {"groups": [["Manual apply", ["jobs"]], ["More", ["jobs"]]]},  # item in two groups
        {"hidden": ["x" * 500]},
        {"tabs": ["home", "jobs", "resumes", "orders", "auto"]},  # Home + 3 at most
        {"hidden": ["covers"] * 61},
        {"groups": [["Manual apply", ["home", "jobs"]]]},  # Home stays in Overview
        {"hidden": ["settings"]},  # Profile & settings can't be hidden
        {"hidden": ["home"]},
    ]
    for saved in bad:
        r = await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": saved}})
        assert r.status_code == 422, saved
    assert (await client.put(f"{URL}/prefs", json={"menu": {"role": "admin", "saved": None}})).status_code == 422
    assert (await client.get(URL)).json()["menu"] == {}


async def test_menu_items_may_move_to_another_group(client, outbox):
    await signup(client, outbox, email="menu3@example.com", name="Menu Three")
    saved = {
        "groups": [["Resume tools", ["resumes", "practice", "templates"]], ["Learning", ["skills", "learn"]]],
        "hidden": ["covers"],
        "tabs": ["home", "practice"],
    }
    r = await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": saved}})
    assert r.status_code == 200, r.text
    assert r.json()["menu"]["seeker"] == saved


MENU_ADMIN = "/api/admin/me-menu"
ADMIN_DEFAULT = {
    "groups": [["Overview", ["home", "messages", "orders"]], ["Manual apply", ["jobs", "findjobs", "practice"]]],
    "hidden": ["upgrade"],
    "tabs": ["home", "jobs"],
}


async def test_admin_default_menu(client, outbox, db, admin_client, make_client):
    me = await signup(client, outbox, email="menu4@example.com", name="Menu Four")
    assert (await client.get(URL)).json()["menuDefault"] == {"seeker": None, "student": None}
    owner = await admin_client("owner")
    r = await owner.get(MENU_ADMIN)
    assert r.status_code == 200, r.text
    assert r.json()["default"] == {"seeker": None, "student": None}

    # save the job seekers' default: people without their own menu get it at once; audited with before and after
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": ADMIN_DEFAULT, "code": await fresh_code(db)})
    assert r.status_code == 200, r.text
    assert r.json()["default"]["seeker"] == ADMIN_DEFAULT and r.json()["default"]["student"] is None
    home = (await client.get(URL)).json()
    assert home["menuDefault"]["seeker"] == ADMIN_DEFAULT and home["menu"] == {}
    log = await db[AUDIT_LOG].find_one({"action": "me_menu.default"})
    assert log and log["target"] == "me_menu.seeker" and log["data"]["to"] == ADMIN_DEFAULT
    assert log["data"]["from"] is None and log["data"]["reset"] is False
    # the same checks as a person's own menu
    bad = {"role": "seeker", "saved": {"hidden": ["settings"]}, "code": "123456"}
    assert (await owner.put(MENU_ADMIN, json=bad)).status_code == 422
    assert (await owner.put(MENU_ADMIN, json={"role": "admin", "saved": None})).status_code == 422

    # a person's own menu wins; "Apply to everyone" clears saved menus of that role only (needs confirm: true)
    await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": {"tabs": ["home", "learn"]}}})
    await client.put(f"{URL}/prefs", json={"menu": {"role": "student", "saved": {"tabs": ["home", "learn"]}}})
    assert (await owner.get(MENU_ADMIN)).json()["customised"] == {"seeker": 1, "student": 1}
    assert (await owner.post(f"{MENU_ADMIN}/apply-all", json={"role": "seeker", "confirm": False})).status_code == 422
    r = await owner.post(f"{MENU_ADMIN}/apply-all", json={"role": "seeker", "confirm": True})
    assert r.status_code == 403 and r.json()["error"]["code"] == "code_needed"  # the two-step code too
    r = await owner.post(
        f"{MENU_ADMIN}/apply-all", json={"role": "seeker", "confirm": True, "code": await fresh_code(db)}
    )
    assert r.status_code == 200, r.text
    assert r.json()["cleared"] == 1 and r.json()["customised"] == {"seeker": 0, "student": 1}
    menu = (await client.get(URL)).json()["menu"]
    assert "seeker" not in menu and "student" in menu
    log = await db[AUDIT_LOG].find_one({"action": "me_menu.apply_all"})
    assert log and log["data"] == {"role": "seeker", "cleared": 1}
    assert (await db[USERS].find_one({"_id": me["id"]}))["simple"]["menu"] == {
        "student": {"groups": [], "hidden": [], "tabs": ["home", "learn"]}
    }

    # back to Nm7's original
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": None, "code": await fresh_code(db)})
    assert r.json()["default"]["seeker"] is None
    assert await db[AUDIT_LOG].find_one({"action": "me_menu.default", "data.reset": True})

    # owner role and two-step only; customers can't
    sup = await admin_client("support", "sup@nm7.si")
    assert (await sup.get(MENU_ADMIN)).status_code == 403
    assert (await sup.put(MENU_ADMIN, json={"role": "seeker", "saved": None})).status_code == 403
    assert (await client.get(MENU_ADMIN)).status_code == 403
    assert (await make_client().get(MENU_ADMIN)).status_code == 401
    await db[SESSIONS].update_many({}, {"$set": {"two_step": False}})
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": ADMIN_DEFAULT})
    assert r.status_code == 403 and r.json()["error"]["code"] == "admin_only"
    r = await owner.post(f"{MENU_ADMIN}/apply-all", json={"role": "student", "confirm": True})
    assert r.status_code == 403


UPGRADE = {
    "groups": [
        ["Overview", ["home", "orders", "messages"]],
        ["s_tests1", ["x_mock01"]],
        ["Manual apply", ["jobs", "findjobs", "x_gov001"]],
        ["More", ["covers", "settings", "help"]],
    ],
    "hidden": [],
    "tabs": ["home", "jobs"],
    "names": {"practice": "Practice zone"},
    "groupNames": {"Manual apply": "Work & offers"},
    "sections": [{"id": "s_tests1", "name": "Tests"}],
    "items": [
        {"key": "x_mock01", "name": "Mock tests", "icon": "book", "to": "/me/practice/mock", "section": "s_tests1"},
        {"key": "x_gov001", "name": "Govt jobs", "icon": "globe", "to": "https://example.org/jobs", "external": True,
         "section": "Manual apply"},
    ],
    "heading": ["practice"],
    "newUntil": {"x_mock01": "2099-12-31", "practice": "2020-01-01"},
}  # fmt: skip


async def test_menu_editor_owner_only_and_two_step_code(client, outbox, db, admin_client, monkeypatch):
    owner = await admin_client("owner")
    body = {"role": "seeker", "saved": UPGRADE}
    # no code, a wrong code, a used code: refused, nothing saved
    r = await owner.put(MENU_ADMIN, json=body)
    assert r.status_code == 403 and r.json()["error"]["code"] == "code_needed"
    r = await owner.put(MENU_ADMIN, json={**body, "code": "000000"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "code_wrong"
    code = await fresh_code(db)
    assert (await owner.put(MENU_ADMIN, json={**body, "code": code})).status_code == 200
    r = await owner.put(MENU_ADMIN, json={**body, "code": code})  # a code works once
    assert r.status_code == 403 and r.json()["error"]["code"] == "code_wrong"
    # a role that holds Settings but is not the Owner can't open or change it (e.g. a Custom role ticked for Settings)
    monkeypatch.setitem(ROLES, "ops", ROLES["ops"] | {"settings"})
    ops = await admin_client("ops", "ops@nm7.si")
    assert (await ops.get(MENU_ADMIN)).status_code == 403
    assert (await ops.put(MENU_ADMIN, json={**body, "code": await fresh_code(db, "ops@nm7.si")})).status_code == 403
    assert (await ops.post(f"{MENU_ADMIN}/undo", json={"role": "seeker", "code": "123456"})).status_code == 403
    me = await signup(client, outbox, email="menu5@example.com", name="Menu Five")
    assert me and (await client.put(MENU_ADMIN, json=body)).status_code == 403


async def test_menu_editor_saves_escaped_names_and_people_get_them(client, outbox, db, admin_client):
    await signup(client, outbox, email="menu6@example.com", name="Menu Six")
    owner = await admin_client("owner")
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": UPGRADE, "code": await fresh_code(db)})
    assert r.status_code == 200, r.text
    stored = r.json()["default"]["seeker"]
    assert stored["groupNames"] == {"Manual apply": "Work &amp; offers"}  # stored escaped, rendered as text
    assert stored["items"][1]["to"] == "https://example.org/jobs" and stored["items"][1]["external"] is True
    assert r.json()["undo"]["seeker"] and r.json()["today"]
    home = (await client.get(URL)).json()
    assert home["menuDefault"]["seeker"]["names"] == {"practice": "Practice zone"}
    assert home["menuDefault"]["seeker"]["newUntil"] == {
        "x_mock01": "2099-12-31"
    }  # the ended tag is gone (server date)
    assert len(home["today"]) == 10
    # a person's own menu may list Admin's sections and items by id, never names or links of its own
    own = {"groups": [["s_tests1", ["x_mock01", "learn"]]], "hidden": ["x_gov001"], "tabs": ["home", "x_mock01"]}
    r = await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": own}})
    assert r.status_code == 200, r.text
    assert "names" not in r.json()["menu"]["seeker"]


async def test_menu_editor_audit_old_new_and_undo(client, outbox, db, admin_client):
    owner = await admin_client("owner")
    await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": UPGRADE, "code": await fresh_code(db)})
    changed = {
        **UPGRADE,
        "names": {"practice": "Practice hub"},
        "sections": [{"id": "s_tests1", "name": "Tests and more"}],
        "items": [UPGRADE["items"][0]],
        "groups": [g if g[0] != "Manual apply" else ["Manual apply", ["jobs", "findjobs"]] for g in UPGRADE["groups"]],
    }
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": changed, "code": await fresh_code(db)})
    assert r.status_code == 200, r.text
    logs = [a async for a in db[AUDIT_LOG].find({"action": "me_menu.change"})]
    got = {(a["data"]["kind"], a["data"]["key"], a["data"]["from"], a["data"]["to"]) for a in logs}
    assert ("rename_item", "practice", None, "Practice zone") in got  # the first save
    assert ("add_section", "s_tests1", None, "Tests") in got
    assert ("add_item", "x_gov001", None, "Govt jobs (https://example.org/jobs)") in got
    assert ("rename_section", "Manual apply", None, "Work & offers") in got  # plain text in the log
    assert ("rename_item", "practice", "Practice zone", "Practice hub") in got  # the second save: old -> new
    assert ("rename_section", "s_tests1", "Tests", "Tests and more") in got
    assert ("remove_item", "x_gov001", "Govt jobs (https://example.org/jobs)", None) in got
    assert all(a["actor_id"] and a["target"] == "me_menu.seeker" for a in logs)

    # Undo last save: back to the version before, audited, then nothing left to undo
    r = await owner.post(f"{MENU_ADMIN}/undo", json={"role": "seeker"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "code_needed"
    r = await owner.post(f"{MENU_ADMIN}/undo", json={"role": "seeker", "code": await fresh_code(db)})
    assert r.status_code == 200, r.text
    assert r.json()["default"]["seeker"]["names"] == {"practice": "Practice zone"}
    assert r.json()["undo"]["seeker"] is None
    undo_log = await db[AUDIT_LOG].find_one(
        {"action": "me_menu.change", "data.via": "me_menu.undo", "data.key": "practice"}
    )
    assert undo_log["data"]["from"] == "Practice hub" and undo_log["data"]["to"] == "Practice zone"
    r = await owner.post(f"{MENU_ADMIN}/undo", json={"role": "seeker", "code": await fresh_code(db)})
    assert r.status_code == 409

    # more than 7 days after a save: Undo is closed
    await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": changed, "code": await fresh_code(db)})
    old = now() - timedelta(days=7, minutes=1)
    await db[SETTINGS].update_one({"_id": SITE}, {"$set": {"me_menu_prev.seeker.at": old}})
    assert (await owner.get(MENU_ADMIN)).json()["undo"]["seeker"] is None
    r = await owner.post(f"{MENU_ADMIN}/undo", json={"role": "seeker", "code": await fresh_code(db)})
    assert r.status_code == 409


async def test_menu_editor_rejects_bad_targets_and_names(db, admin_client):
    owner = await admin_client("owner")
    item = UPGRADE["items"][0]

    def with_item(**kw):
        groups = [g for g in UPGRADE["groups"] if g[0] != "Manual apply"]
        return {**UPGRADE, "items": [{**item, **kw}], "groups": groups}

    bad = [
        with_item(to="javascript:alert(1)", external=True),
        with_item(to="data:text/html,hi", external=True),
        with_item(to="http://example.org", external=True),
        with_item(to="//example.org", external=True),
        with_item(to="https://example.org"),  # outside link without the tick
        with_item(to="/admin"),  # not on the allow-list
        with_item(to="/me/practice/mock", external=True),  # the tick needs an https link
        with_item(name="<b>Mock</b>"),
        with_item(name="x"),
        with_item(name="x" * 29),
        with_item(name="Go to nm7.si"),
        with_item(icon="rocket"),
        {**UPGRADE, "names": {"practice": "https://evil.example"}},
        {**UPGRADE, "groupNames": {"Manual apply": "x" * 25}},
        {**UPGRADE, "groupNames": {"Manual apply": "tests"}},  # the same as the new section, ignoring case
        {**UPGRADE, "groupNames": {"Manual apply": "Overview"}},
        {**UPGRADE, "groups": [UPGRADE["groups"][1], UPGRADE["groups"][0], *UPGRADE["groups"][2:]]},  # Overview first
        {**UPGRADE, "groups": [*UPGRADE["groups"][:1], UPGRADE["groups"][-1], *UPGRADE["groups"][1:-1]]},  # More last
        {**UPGRADE, "sections": []},  # a group id with no section
        {**UPGRADE, "newUntil": {"x_mock01": "2026-02-30"}},
    ]
    for saved in bad:
        r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": saved, "code": "123456"})
        assert r.status_code == 422, saved
    assert (await owner.get(MENU_ADMIN)).json()["default"]["seeker"] is None


async def test_menu_editor_move_to_section_is_audited(client, outbox, db, admin_client):
    """PR J: Admin's "Move to section" (an nm7 item into another section) is saved and logged with old -> new."""
    owner = await admin_client("owner")
    moved = {
        "groups": [
            ["Overview", ["home", "orders", "messages"]],
            ["Manual apply", ["findjobs", "matches", "savedjobs", "jobs"]],
            ["Jobs automation", ["auto", "autoresults", "integrations", "alerts", "hire"]],
            ["More", ["settings", "help"]],
        ],
        "hidden": [],
        "tabs": ["home", "jobs"],
    }
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": moved, "code": await fresh_code(db)})
    assert r.status_code == 200, r.text
    assert r.json()["default"]["seeker"]["groups"][2][1][-1] == "hire"
    logs = [a async for a in db[AUDIT_LOG].find({"action": "me_menu.change", "data.kind": "move_item"})]
    got = {(a["data"]["key"], a["data"]["from"], a["data"]["to"]) for a in logs}
    assert got == {("hire", "Manual apply", "Jobs automation")}
    assert all(a["target"] == "me_menu.seeker" and a["data"]["via"] == "me_menu.default" for a in logs)


async def test_menu_open_sections_saved_per_device_without_an_audit_row(client, outbox, db):
    """PR MS: which drop-down sections are open, per role and device, on the account (no activity-log row per click)."""
    await signup(client, outbox, email="menuopen@example.com", name="Menu Open")
    assert (await client.get(URL)).json()["menuOpen"] == {}
    body = {"menuOpen": {"role": "seeker", "device": "desk", "open": {"Learning": True, "More": False}}}
    r = await client.put(f"{URL}/prefs", json=body)
    assert r.status_code == 200, r.text
    await client.put(f"{URL}/prefs", json={"menuOpen": {"role": "seeker", "device": "phone", "open": {"More": True}}})
    got = (await client.get(URL)).json()["menuOpen"]
    assert got == {"seeker": {"desk": {"Learning": True, "More": False}, "phone": {"More": True}}}
    bad = await client.put(f"{URL}/prefs", json={"menuOpen": {"role": "seeker", "device": "desk", "open": {"x": 1}}})
    assert bad.status_code == 422
    uid = (await db[USERS].find_one({"email": "menuopen@example.com"}))["_id"]
    assert await db[AUDIT_LOG].count_documents({"actor_id": uid, "action": "simple.prefs"}) == 0
