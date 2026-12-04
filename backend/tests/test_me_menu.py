"""The /me dashboard menu in the person's own order: saved on the account per role, known items only, size-capped,
reset with `saved: null`, logged."""

from app.core.db import AUDIT_LOG, USERS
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
    ]
    for saved in bad:
        r = await client.put(f"{URL}/prefs", json={"menu": {"role": "seeker", "saved": saved}})
        assert r.status_code == 422, saved
    assert (await client.put(f"{URL}/prefs", json={"menu": {"role": "admin", "saved": None}})).status_code == 422
    assert (await client.get(URL)).json()["menu"] == {}
