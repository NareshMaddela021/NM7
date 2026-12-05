"""The /me dashboard menu in the person's own order: saved on the account per role, known items only, size-capped,
reset with `saved: null`, logged. Edit menu 2.0: items may sit in another group. Admin's default menu per role
(Admin > Setup > Dashboard menu): owner + two-step only, audited, sent to people with no menu of their own."""

from app.core.db import AUDIT_LOG, SESSIONS, USERS
from tests.conftest import signup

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
        {"groups": [["Jobs", ["jobs"]], ["Jobs", ["auto"]]]},  # group twice
        {"groups": [["Jobs", ["jobs", "jobs"]]]},  # item twice
        {"groups": [["Jobs", ["jobs"]], ["More", ["jobs"]]]},  # item in two groups
        {"hidden": ["x" * 500]},
        {"tabs": ["home", "jobs", "resumes", "orders", "auto"]},  # Home + 3 at most
        {"hidden": ["covers"] * 61},
        {"groups": [["Jobs", ["home", "jobs"]]]},  # Home stays in Overview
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
    "groups": [["Overview", ["home", "messages", "orders"]], ["Jobs", ["jobs", "findjobs", "practice"]]],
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
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": ADMIN_DEFAULT})
    assert r.status_code == 200, r.text
    assert r.json()["default"]["seeker"] == ADMIN_DEFAULT and r.json()["default"]["student"] is None
    home = (await client.get(URL)).json()
    assert home["menuDefault"]["seeker"] == ADMIN_DEFAULT and home["menu"] == {}
    log = await db[AUDIT_LOG].find_one({"action": "me_menu.default"})
    assert log and log["target"] == "me_menu.seeker" and log["data"]["to"] == ADMIN_DEFAULT
    assert log["data"]["from"] is None and log["data"]["reset"] is False
    # the same checks as a person's own menu
    bad = {"role": "seeker", "saved": {"hidden": ["settings"]}}
    assert (await owner.put(MENU_ADMIN, json=bad)).status_code == 422
    assert (await owner.put(MENU_ADMIN, json={"role": "admin", "saved": None})).status_code == 422

    # a person's own menu wins; "Apply to everyone" clears saved menus of that role only (needs confirm: true)
    await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": {"tabs": ["home", "learn"]}}})
    await client.put(f"{URL}/prefs", json={"menu": {"role": "student", "saved": {"tabs": ["home", "learn"]}}})
    assert (await owner.get(MENU_ADMIN)).json()["customised"] == {"seeker": 1, "student": 1}
    assert (await owner.post(f"{MENU_ADMIN}/apply-all", json={"role": "seeker", "confirm": False})).status_code == 422
    r = await owner.post(f"{MENU_ADMIN}/apply-all", json={"role": "seeker", "confirm": True})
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
    r = await owner.put(MENU_ADMIN, json={"role": "seeker", "saved": None})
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
