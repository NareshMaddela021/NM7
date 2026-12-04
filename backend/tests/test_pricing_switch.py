"""Free for now: Admin → Settings → "Pricing visible" (app/pricing_switch.py). OFF (a fresh site's default): no prices
sent to the website, nothing for sale, downloads and the Tailor, Interview and LinkedIn packs free for every account,
Expert rewrite and Career Launch paused, colleges see no amounts, no pay / renew reminder emails. ON: as before."""

import pytest

from app import pricing_switch
from app.automation import run_rules
from app.core.db import SETTINGS
from app.jobsearch.access import has
from app.linkedin.pack import pack_status
from app.wapay.settings import payment_mode
from tests.test_coupons import apply, make, person
from tests.test_student_pass import ALL, everything


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def hide(db):
    await db[SETTINGS].update_one({"_id": "site"}, {"$set": {"pricing": {"visible": False}}}, upsert=True)


def test_a_fresh_site_hides_prices():
    assert pricing_switch.SHIPPED_DEFAULT is False


async def test_hidden_prices_send_no_amounts(client, db):
    await hide(db)
    pub = (await client.get("/api/public/prices")).json()
    assert pub["visible"] is False
    assert all(p["price"] is None for p in pub["plans"].values())
    assert pub["plans"]["expert"]["active"] is False and pub["plans"]["launch"]["active"] is False
    assert all(a["price"] is None and a["active"] is False for a in pub["addons"].values())
    org = (await client.get("/api/public/org-plans")).json()
    assert org["pricingVisible"] is False
    assert all(p.get("price") is None and not p.get("onSale") for p in org["plans"])


async def test_hidden_prices_make_everything_free_and_nothing_for_sale(make_client, outbox, db, razorpay):
    await hide(db)
    assert await payment_mode(db) == "off"
    c, me = await person(make_client, outbox)
    uid = me["id"]
    assert await everything(c, db, uid) == ALL
    assert (await pack_status(db, uid))["source"] == "free"
    assert await has(db, uid, "tailor") and await has(db, uid, "interview")
    jobs = (await c.get("/api/me/jobs/access")).json()
    assert jobs["tailorSource"] == "free" and jobs["onSale"] == {"tailor": False, "interview": False}
    li = (await c.get("/api/me/linkedin/pack/status")).json()
    assert li["owned"] is True and li["onSale"] is False
    r = await c.post("/api/orders", json={"planId": "diy", "addons": []})
    assert r.status_code >= 400  # nothing can be bought


async def test_expert_plans_are_paused_even_with_a_free_code(owner, make_client, outbox, db):
    await make(owner, code="EXPERT100", type="free", items=("expert",))
    await hide(db)
    c, _ = await person(make_client, outbox)
    r = await apply(c, "EXPERT100", item="expert")
    assert r.status_code == 409 and r.json()["error"]["code"] == "plan_paused"


async def test_the_admin_switch_brings_prices_back(owner, client, db):
    await hide(db)
    s = (await owner.get("/api/admin/settings")).json()
    assert s["pricing"] == {"visible": False}
    r = await owner.put("/api/admin/settings", json={"pricing": {"visible": True}})
    assert r.status_code == 200 and r.json()["pricing"] == {"visible": True}
    pub = (await client.get("/api/public/prices")).json()
    assert pub["visible"] is True and pub["plans"]["diy"]["price"] == 99 and pub["plans"]["expert"]["active"] is True
    assert await payment_mode(db) == "razorpay"


async def test_no_pay_or_renew_emails_while_hidden(db, outbox):
    await hide(db)
    from app.billing.subscription import run_reminders
    from app.me import student_pass
    from app.payments import reminders

    assert await reminders.send_reminders(db, outbox) == 0
    assert await student_pass.send_reminders(db, outbox) == 0
    assert await run_reminders(db, 0, outbox) == 0
    await run_rules(db, outbox)
    assert outbox.sent == []
