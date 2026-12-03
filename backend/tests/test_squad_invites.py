"""Squad invites: OFF until Admin turns it on; WhatsApp invites are counted (never a friend's number). Nothing is
given for a sign-up. An invited friend's FIRST paid plan payment (Razorpay webhook or checkout) gives both 5 extra
Auto Apply applications a day for 7 days (once per friend; the inviter capped a month; bonus days line up back to
back); a refund takes both back. The inviter's network, phone, UPI ID or card on the friend's payment is flagged for
Admin (who can give it anyway), never banned. No expert review codes are left anywhere."""

from datetime import timedelta
from pathlib import Path

import pytest

from app.autoapply import engine, v2engine
from app.core.db import AUDIT_LOG, COUPONS, ORDERS, SQUAD_BONUSES, SQUAD_CREDITS, SQUAD_INVITES, USERS
from app.core.time import now
from app.me import squad
from app.site import get_site
from tests.conftest import buy, payment_event, send_webhook, signup


def browser(make_client, ip):
    c = make_client()
    c.headers["X-Forwarded-For"] = ip
    return c


async def turn_on(admin_client, cap=10):
    owner = await admin_client("owner")
    r = await owner.put("/api/admin/squad", json={"on": True, "monthlyCap": cap})
    assert r.status_code == 200, r.text
    return owner


@pytest.fixture
async def inviter(make_client, outbox):
    c = browser(make_client, "192.168.1.5")
    await signup(c, outbox, "asha@example.com", name="Asha Rao")
    return c


async def friend(make_client, outbox, code, i, ip=None):
    c = browser(make_client, ip or f"10.0.0.{i + 10}")
    await signup(c, outbox, f"f{i}@example.com", name=f"Friend {i}", ref=code)
    return c


async def uid(db, email):
    return (await db[USERS].find_one({"email": email}))["_id"]


PAID = [0]


async def pay(c, make_client, db, **payment):
    """A plan bought and paid through Razorpay's payment.captured webhook (payment: what the entity carries)."""
    created, _ = await buy(c, pay=False)
    amount = (await db[ORDERS].find_one({"_id": created["orderId"]}))["amount"]
    PAID[0] += 1
    pid = f"pay_SQ{PAID[0]}"
    event = payment_event("payment.captured", created["razorpayOrderId"], pid, amount, **payment)
    r = await send_webhook(make_client(), event, f"evt_{pid}")
    assert r.status_code == 200, r.text
    return created["orderId"], pid


async def refund_webhook(make_client, pid):
    entity = {"id": f"rfnd_{pid}", "payment_id": pid, "amount": 100, "status": "processed"}
    event = {"event": "refund.processed", "payload": {"refund": {"entity": entity}}}
    r = await send_webhook(make_client(), event, f"evt_r_{pid}")
    assert r.status_code == 200, r.text


async def test_off_by_default(inviter, make_client, outbox, db, razorpay):
    assert (await inviter.get("/api/me/squad")).json() == {"on": False}
    r = await inviter.post("/api/me/squad/invites", json={"template": "college"})
    assert r.status_code == 404
    code = (await inviter.get("/api/me/referral")).json()["code"]
    f = await friend(make_client, outbox, code, 1)
    await pay(f, make_client, db)
    assert await db[SQUAD_CREDITS].count_documents({}) == 0  # nothing while the switch is off
    assert await db[SQUAD_BONUSES].count_documents({}) == 0


async def test_nothing_for_a_sign_up_alone(inviter, make_client, outbox, db, admin_client):
    await turn_on(admin_client)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    f = await friend(make_client, outbox, code, 1)
    assert await db[SQUAD_CREDITS].count_documents({}) == 0 and await db[SQUAD_BONUSES].count_documents({}) == 0
    me = (await inviter.get("/api/me/squad")).json()
    assert me["friends"] == [{"name": "Friend", "joinedAt": me["friends"][0]["joinedAt"], "status": "joined"}]
    assert me["bonus"] is None and (await f.get("/api/me/squad/bonus")).json() == {"bonus": None}


async def test_first_payment_gives_both_the_bonus_then_it_ends(
    inviter, make_client, outbox, db, admin_client, razorpay
):
    owner = await turn_on(admin_client)
    me = (await inviter.get("/api/me/squad")).json()
    assert me["on"] is True and me["sent"] == 0 and me["friends"] == [] and me["code"]
    assert me["extraADay"] == 5 and me["bonusDays"] == 7
    for t in ("college", "team", "general"):
        assert (await inviter.post("/api/me/squad/invites", json={"template": t})).status_code == 201
    assert (await inviter.post("/api/me/squad/invites", json={"template": "spam"})).status_code == 422
    assert (await inviter.get("/api/me/squad")).json()["sent"] == 3
    day = squad.day_of(now())
    assert await squad.invites_between(db, day, day) == {"invites": 3, "senders": 1}
    row = await db[SQUAD_INVITES].find_one({})
    assert row["by"] == {"college": 1, "team": 1, "general": 1} and set(row) >= {"user_id", "day", "n", "expires_at"}

    aid = await uid(db, "asha@example.com")
    f = await friend(make_client, outbox, me["code"], 1)
    fid = await uid(db, "f1@example.com")
    site = await get_site(db)
    today = engine.today()
    base = {}
    for who in (aid, fid):
        base[who] = await v2engine.left_today(db, await db[USERS].find_one({"_id": who}), site, today)

    order_id, pid = await pay(f, make_client, db)
    credit = await db[SQUAD_CREDITS].find_one({})
    assert credit["status"] == "granted" and credit["flags"] == [] and credit["_id"] == fid
    assert credit["order_id"] == order_id and credit["razorpay_payment_id"] == pid
    # both: +5 on top of the daily limit (the Auto Apply sending limit, 2.0 and the first Auto Apply)
    for who in (aid, fid):
        u = await db[USERS].find_one({"_id": who})
        assert await v2engine.left_today(db, u, site, today) == base[who] + 5
        assert await engine.bonus_today(db, who) == 5
        b = (await (inviter if who == aid else f).get("/api/me/squad/bonus")).json()["bonus"]
        assert b["extra"] == 5
    rows = await db[SQUAD_BONUSES].find({}).to_list(10)
    assert {r["user_id"] for r in rows} == {aid, fid}
    for r in rows:
        assert r["ends_at"] - r["starts_at"] == timedelta(days=7) and r["revoked_at"] is None
    t = now()
    assert await squad.extra_today(db, aid, t + timedelta(days=6, hours=23)) == 5  # still on day 7
    assert await squad.extra_today(db, aid, t + timedelta(days=7, minutes=1)) == 0  # back to normal after
    theirs = (await inviter.get("/api/me/squad")).json()
    assert theirs["friends"][0]["status"] == "purchased" and theirs["bonus"]["extra"] == 5
    assert (await f.get("/api/me/squad")).json()["mine"] == "purchased"

    # a second payment by the friend gives nothing more
    await pay(f, make_client, db)
    assert await db[SQUAD_CREDITS].count_documents({}) == 1 and await db[SQUAD_BONUSES].count_documents({}) == 2

    # the week is over: the limit is back to normal
    await db[SQUAD_BONUSES].update_many(
        {}, {"$set": {"starts_at": t - timedelta(days=8), "ends_at": t - timedelta(days=1)}}
    )
    for who in (aid, fid):
        u = await db[USERS].find_one({"_id": who})
        assert await v2engine.left_today(db, u, site, today) == base[who]
        assert await engine.bonus_today(db, who) == 0
    assert (await inviter.get("/api/me/squad/bonus")).json() == {"bonus": None}

    ov = (await owner.get("/api/admin/squad")).json()
    assert ov["on"] is True and ov["invites"]["today"] == {"invites": 3, "senders": 1}
    assert ov["credits"] == {"granted": 1, "capped": 0, "flagged": 0, "refunded": 0, "bonuses": 2}
    assert ov["rows"][0]["friend"]["name"] == "Friend 1" and ov["rows"][0]["inviter"]["name"] == "Asha Rao"
    assert ov["rows"][0]["orderId"] == order_id and ov["rows"][0]["inviterBonus"] is True
    assert await db[AUDIT_LOG].count_documents({"action": "squad.reward_given"}) == 1


async def test_checkout_verify_also_counts(inviter, make_client, outbox, db, admin_client, razorpay):
    await turn_on(admin_client)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    f = await friend(make_client, outbox, code, 1)
    await buy(f)  # /verify got there first; the webhook afterwards would not give it again
    assert (await db[SQUAD_CREDITS].find_one({}))["status"] == "granted"
    assert await db[SQUAD_BONUSES].count_documents({}) == 2


async def test_refund_takes_both_back(inviter, make_client, outbox, db, admin_client, razorpay):
    owner = await turn_on(admin_client)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    f = await friend(make_client, outbox, code, 1)
    _, pid = await pay(f, make_client, db)
    aid, fid = await uid(db, "asha@example.com"), await uid(db, "f1@example.com")
    assert await engine.bonus_today(db, aid) == 5
    await refund_webhook(make_client, pid)
    credit = await db[SQUAD_CREDITS].find_one({})
    assert credit["status"] == "refunded" and credit["refunded_at"]
    assert await engine.bonus_today(db, aid) == 0 and await engine.bonus_today(db, fid) == 0
    assert await db[SQUAD_BONUSES].count_documents({"revoked_at": None}) == 0  # kept, ended (recorded)
    assert await db[AUDIT_LOG].count_documents({"action": "squad.reward_taken_back"}) == 1
    assert (await inviter.get("/api/me/squad")).json()["friends"][0]["status"] == "refunded"
    assert (await f.get("/api/me/squad")).json()["mine"] == "refunded"
    assert (await owner.get("/api/admin/squad")).json()["credits"]["refunded"] == 1
    # the Daily report's invite funnel (plan goals) counts it as purchased and taken back, no longer given
    week = await squad.funnel(db, now() - timedelta(days=7))
    assert week["joined"] == 1 and week["purchased"] == 1 and week["takenBack"] == 1 and week["rewardGiven"] == 0
    # the same refund event again, or another payment, changes nothing
    await refund_webhook(make_client, pid)
    await pay(f, make_client, db)
    assert await db[AUDIT_LOG].count_documents({"action": "squad.reward_taken_back"}) == 1
    assert await engine.bonus_today(db, aid) == 0


async def test_bonus_days_line_up_back_to_back(inviter, make_client, outbox, db, admin_client, razorpay):
    await turn_on(admin_client)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    for i in (1, 2):
        await pay(await friend(make_client, outbox, code, i), make_client, db)
    aid = await uid(db, "asha@example.com")
    mine = await db[SQUAD_BONUSES].find({"user_id": aid}).sort("starts_at", 1).to_list(5)
    assert len(mine) == 2 and mine[1]["starts_at"] == mine[0]["ends_at"]
    b = await squad.active_bonus(db, aid)
    assert b["extra"] == 5 and b["until"] == mine[1]["ends_at"]  # +5 a day (never +10) for 14 days
    assert await squad.extra_today(db, aid, now() + timedelta(days=13)) == 5
    assert await squad.extra_today(db, aid, now() + timedelta(days=14, minutes=1)) == 0


async def test_monthly_cap_for_the_inviter(inviter, make_client, outbox, db, admin_client, razorpay):
    await turn_on(admin_client, cap=1)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    for i in (1, 2):
        await pay(await friend(make_client, outbox, code, i), make_client, db)
    rows = {r["status"] async for r in db[SQUAD_CREDITS].find({})}
    assert rows == {"granted", "capped"}
    aid = await uid(db, "asha@example.com")
    assert await db[SQUAD_BONUSES].count_documents({"user_id": aid}) == 1  # capped at 1 this month
    assert await db[SQUAD_BONUSES].count_documents({"why": "joined"}) == 2  # friends still get theirs
    statuses = sorted(x["status"] for x in (await inviter.get("/api/me/squad")).json()["friends"])
    assert statuses == ["purchased", "purchased_capped"]
    week = await squad.funnel(db, now() - timedelta(days=7))
    assert week["purchased"] == 2 and week["rewardGiven"] == 2 and week["takenBack"] == 0  # capped still given


async def test_same_phone_or_card_is_flagged_never_banned(inviter, make_client, outbox, db, admin_client, razorpay):
    owner = await turn_on(admin_client)
    await db[USERS].update_one({"email": "asha@example.com"}, {"$set": {"phone": "+919876543210"}})
    code = (await inviter.get("/api/me/squad")).json()["code"]
    # the phone typed at checkout is the inviter's
    f = await friend(make_client, outbox, code, 1)
    await pay(f, make_client, db, contact="+91 98765 43210")
    credit = await db[SQUAD_CREDITS].find_one({"_id": await uid(db, "f1@example.com")})
    assert credit["status"] == "flagged" and "same_phone" in credit["flags"]
    assert await db[SQUAD_BONUSES].count_documents({}) == 0
    assert (await inviter.get("/api/me/squad")).json()["friends"][0]["status"] == "checking"
    assert await db[AUDIT_LOG].count_documents({"action": "squad.reward_flagged"}) == 1
    assert (await db[USERS].find_one({"_id": credit["_id"]})).get("disabled_at") is None  # never banned

    # the inviter's own card (paid for the inviter's own plan earlier), and the inviter's UPI ID
    card = {"last4": "4242", "network": "Visa", "issuer": "HDFC"}
    await pay(inviter, make_client, db, method="card", card=card)
    await pay(inviter, make_client, db, vpa="asha@okhdfc")
    g = await friend(make_client, outbox, code, 2)
    await pay(g, make_client, db, method="card", card=card)
    h = await friend(make_client, outbox, code, 3)
    await pay(h, make_client, db, vpa="ASHA@okhdfc")
    g_row = await db[SQUAD_CREDITS].find_one({"_id": await uid(db, "f2@example.com")})
    h_row = await db[SQUAD_CREDITS].find_one({"_id": await uid(db, "f3@example.com")})
    assert g_row["status"] == "flagged" and "same_card" in g_row["flags"]
    assert h_row["status"] == "flagged" and "same_upi" in h_row["flags"]
    # the inviter's own network at sign-up
    k = await friend(make_client, outbox, code, 4, ip="192.168.1.5")
    await pay(k, make_client, db)
    k_row = await db[SQUAD_CREDITS].find_one({"_id": await uid(db, "f4@example.com")})
    assert k_row["status"] == "flagged" and k_row["flags"]
    assert await db[SQUAD_BONUSES].count_documents({}) == 0

    # admin gives the first one anyway (audited)
    support = await admin_client("support")
    r = await support.post(f"/api/admin/squad/{credit['_id']}/grant")
    assert r.status_code == 200 and r.json()["status"] == "granted"
    assert await db[SQUAD_BONUSES].count_documents({}) == 2
    assert (await support.post(f"/api/admin/squad/{credit['_id']}/grant")).status_code == 404
    assert await db[AUDIT_LOG].count_documents({"action": "squad.credit_approved"}) == 1
    assert (await owner.get("/api/admin/squad")).json()["credits"]["flagged"] == 3


async def test_no_self_invite_and_inviter_buying_gives_nothing(
    inviter, make_client, outbox, db, admin_client, razorpay
):
    await turn_on(admin_client)
    await pay(inviter, make_client, db)  # the inviter was not invited by anyone
    assert await db[SQUAD_CREDITS].count_documents({}) == 0
    code = (await inviter.get("/api/me/squad")).json()["code"]
    # signing up again with your own code (an unverified retry of your own address) never sets referred_by
    aid = await uid(db, "asha@example.com")
    assert (await db[USERS].find_one({"_id": aid})).get("referred_by") is None
    assert code


async def test_account_deletion_forgets_bonus(inviter, make_client, outbox, db, admin_client, razorpay):
    await turn_on(admin_client)
    code = (await inviter.get("/api/me/squad")).json()["code"]
    f = await friend(make_client, outbox, code, 1)
    await pay(f, make_client, db)
    fid = await uid(db, "f1@example.com")
    await squad.forget_user(db, fid)
    assert await db[SQUAD_BONUSES].count_documents({"user_id": fid}) == 0
    assert await db[SQUAD_CREDITS].count_documents({"_id": fid}) == 0


async def test_admin_switch_needs_settings_permission(admin_client):
    support = await admin_client("support")
    assert (await support.put("/api/admin/squad", json={"on": True})).status_code == 403
    assert (await support.get("/api/admin/squad")).json()["on"] is False


def _source() -> str:
    return Path(squad.__file__).read_text()


async def test_no_expert_review_reward_left(db):
    src = _source()
    for gone in ("personal_free_code", "friend_code", "inviter_code", "Expert rewrite", "SQUAD-"):
        assert gone not in src
    assert await db[COUPONS].count_documents({"only.kind": "user"}) == 0
