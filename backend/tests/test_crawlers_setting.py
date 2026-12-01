"""Round P4/G5: Admin's "Allow AI training crawlers" setting for robots.txt. On by default, read publicly by the
website's /robots.txt function, and every change is written to the audit log."""

from app.core.db import AUDIT_LOG


async def test_default_on_and_public(client):
    r = await client.get("/api/public/crawlers")
    assert r.status_code == 200
    assert r.json() == {"aiTraining": True}
    assert "max-age" in r.headers.get("cache-control", "")


async def test_admin_turns_it_off_and_on_with_audit(client, db, admin_client):
    owner = await admin_client("owner")
    assert (await owner.get("/api/admin/settings")).json()["crawlers"] == {"aiTraining": True}
    r = await owner.put("/api/admin/settings", json={"crawlers": {"aiTraining": False}})
    assert r.status_code == 200 and r.json()["crawlers"] == {"aiTraining": False}
    assert (await client.get("/api/public/crawlers")).json() == {"aiTraining": False}
    entry = await db[AUDIT_LOG].find_one({"action": "settings.changed", "data.crawlers": {"$exists": True}})
    assert entry["data"]["crawlers"] == {"from": {"ai_training": True}, "to": {"ai_training": False}}
    # saving the same value again writes nothing new
    await owner.put("/api/admin/settings", json={"crawlers": {"aiTraining": False}})
    assert await db[AUDIT_LOG].count_documents({"data.crawlers": {"$exists": True}}) == 1
    await owner.put("/api/admin/settings", json={"crawlers": {"aiTraining": True}})
    assert (await client.get("/api/public/crawlers")).json() == {"aiTraining": True}
    assert await db[AUDIT_LOG].count_documents({"data.crawlers": {"$exists": True}}) == 2


async def test_only_admins_change_it(client, db, admin_client):
    r = await client.put("/api/admin/settings", json={"crawlers": {"aiTraining": False}})
    assert r.status_code in (401, 403)
    bad = await (await admin_client("owner")).put("/api/admin/settings", json={"crawlers": {"aiTraining": "maybe"}})
    assert bad.status_code == 422
    assert (await client.get("/api/public/crawlers")).json() == {"aiTraining": True}
