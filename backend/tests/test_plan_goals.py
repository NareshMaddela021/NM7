# ruff: noqa: E501  (dense test records)
"""Admin → Daily report → "Plan goals": each goal's number, "not enough data" under 5, "collecting since" for the
active-days record, the active days written by sign-in, demo accounts left out, and the section stored in today's
snapshot (the report's caching)."""

from datetime import timedelta

import pytest

from app.admin import plan_goals as pg
from app.auth.sessions import mark_active
from app.core.db import (
    AI_USAGE,
    APPLICATIONS,
    AUTO_ITEMS,
    HELPER_STATS,
    HIRE_SLOTS,
    SQUAD_CREDITS,
    SQUAD_INVITES,
    USERS,
)
from app.core.time import ist_day, now


async def person(db, uid, created, **extra):
    await db[USERS].insert_one({"_id": uid, "role": "customer", "email": f"{uid}@example.com", "email_lc": f"{uid}@example.com",
                                "name": uid, "created_at": created, **extra})  # fmt: skip


def by_key(out):
    return {g["key"]: g for g in out["goals"]}


async def test_empty_database_says_not_enough_data(db):
    out = await pg.section(db)
    g = by_key(out)
    assert set(g) == set(pg.DEFINITIONS) and len(g) == 10
    for k in (
        "firstReadyMinutes",
        "onboardingDone",
        "appsPerActive",
        "replyRate",
        "helperFillRate",
        "aiPerApplication",
        "invitesPerActive",
    ):
        assert g[k]["value"] is None and g[k]["enough"] is False, k
    assert g["interviewsWeek"]["value"] == 0 and g["interviewsWeek"]["enough"] is True
    assert g["whatsappOn"]["value"] == 0 and "isn't connected" in g["whatsappOn"]["note"]
    assert g["active3Days"]["value"] == 0 and g["active3Days"]["collectingSince"] == ist_day()
    assert all(x["definition"] and x["label"] for x in out["goals"])


async def test_goals_with_data(db, monkeypatch):
    t = now()
    for i in range(6):
        uid = f"s{i}"
        await person(db, uid, t - timedelta(days=2), **({"setup": {"jobseeker": {"done_at": t}}} if i < 3 else {}),
                     last_active_at=t - timedelta(hours=1), active_days=[ist_day(t - timedelta(days=d)) for d in range(i % 4 + 1)],
                     notify={"whatsapp": {"jobs": i < 2}}, **({"referred_by": "s0"} if i == 5 else {}))  # fmt: skip
        # first ready application i*10 minutes after sign-up (one Auto Apply item, one application on Nm7)
        await db[AUTO_ITEMS].insert_one(
            {
                "_id": f"it{i}",
                "user_id": uid,
                "job_id": f"j{i}",
                "state": "ready",
                "created_at": t - timedelta(days=2) + timedelta(minutes=10 * i + 5),
            }
        )
        await db[APPLICATIONS].insert_one(
            {
                "_id": f"a{i}",
                "user_id": uid,
                "key": f"k{i}",
                "job_id": f"j{i}",
                "created_at": t - timedelta(days=2) + timedelta(minutes=10 * i),
            }
        )
    await person(db, "demo1", t - timedelta(days=1), demo=True, last_active_at=t, active_days=[ist_day(t)] * 1)
    await person(db, "old", t - timedelta(days=30), last_active_at=t - timedelta(days=20))
    for k in range(5):  # interviews booked this week (and one demo, one older)
        await db[HIRE_SLOTS].insert_one({"_id": f"h{k}", "status": "booked", "booked_at": t - timedelta(days=1)})
    await db[HIRE_SLOTS].insert_one({"_id": "hd", "status": "booked", "booked_at": t, "demo": True})
    await db[HIRE_SLOTS].insert_one({"_id": "ho", "status": "booked", "booked_at": t - timedelta(days=9)})
    await db[HELPER_STATS].insert_one({"_id": ist_day(t), "fills": 2, "fields_filled": 8, "fields_total": 10})
    await db[AI_USAGE].insert_one({"_id": f"{ist_day(t)}|all", "day": ist_day(t), "n": 120})

    async def channels(_db, since, until, user_id=None):
        return {
            "internal": {"sent": 8, "replied": 2},
            "email": {"sent": 2, "replied": 1},
            "form": {"sent": 50, "replied": 50},
        }

    from app.autoapply import stats as aa_stats
    from app.college import reminders

    monkeypatch.setattr(aa_stats, "by_channel", channels)

    class Wa:
        available = True

    monkeypatch.setattr(reminders, "GATEWAY", Wa())
    await db[USERS].update_one(
        {"_id": "s5"},
        {
            "$set": {
                "active_days": [ist_day(t - timedelta(days=8))] + [ist_day(t - timedelta(days=d)) for d in range(3)]
            }
        },
    )

    g = by_key(await pg.section(db, t))
    assert g["firstReadyMinutes"]["value"] == 25 and g["firstReadyMinutes"]["base"] == 6  # median of 0, 10 … 50
    assert g["onboardingDone"]["value"] == 50.0 and g["onboardingDone"]["note"] == "3 of 6 sign-ups"
    # active days: s0 1 day, s1 2, s2 3, s3 4, s4 1, s5 3 of the last 7 (its older day not counted); demo never
    assert g["active3Days"]["value"] == 3 and g["active3Days"]["collectingSince"] is None
    assert g["appsPerActive"]["value"] == 1.0 and g["appsPerActive"]["base"] == 6
    assert g["replyRate"]["value"] == 30.0 and g["replyRate"]["note"] == "3 of 10 applications"  # Nm7 + email only
    assert g["interviewsWeek"]["value"] == 5
    assert g["whatsappOn"]["value"] == 33.3
    assert g["helperFillRate"]["value"] == 80.0
    assert g["aiPerApplication"]["value"] == 1.0 and g["aiPerApplication"]["unit"] == "₹"  # 120 × ₹0.05 ÷ 6
    assert g["invitesPerActive"]["value"] == 0  # a sign-up with a link alone isn't an invite sent
    assert g["invitesPerActive"]["parts"]["joined"] == 1 and g["invitesPerActive"]["parts"]["invited"] == 0


async def test_invites_use_the_squad_invite_counts(db):
    """Invited / joined / purchased - reward given / taken back on a refund, from app/me/squad.py's own records."""
    t = now()
    for i in range(6):
        await person(db, f"s{i}", t - timedelta(days=20), last_active_at=t - timedelta(hours=1))
    for i in range(4):  # friends who joined with s0's or s1's link this week (and one demo: never counted)
        await person(db, f"f{i}", t - timedelta(days=1), referred_by="s0" if i < 2 else "s1")
    await person(db, "fdemo", t - timedelta(days=1), referred_by="s0", demo=True)
    await person(db, "fold", t - timedelta(days=30), referred_by="s0")
    d = lambda k: ist_day(t - timedelta(days=k))  # noqa: E731
    await db[SQUAD_INVITES].insert_many([
        {"_id": f"s0:{d(0)}", "user_id": "s0", "day": d(0), "n": 5},
        {"_id": f"s0:{d(2)}", "user_id": "s0", "day": d(2), "n": 3},
        {"_id": f"s1:{d(1)}", "user_id": "s1", "day": d(1), "n": 4},
        {"_id": f"s2:{d(20)}", "user_id": "s2", "day": d(20), "n": 9},  # older than the window
    ])  # fmt: skip
    await db[SQUAD_CREDITS].insert_many([
        {"_id": "f0", "inviter_id": "s0", "at": t - timedelta(days=1), "status": "granted"},
        {"_id": "f1", "inviter_id": "s0", "at": t - timedelta(days=1), "status": "capped"},
        {"_id": "f2", "inviter_id": "s1", "at": t - timedelta(days=1), "status": "flagged"},
        {"_id": "f3", "inviter_id": "s1", "at": t - timedelta(days=2), "status": "refunded", "refunded_at": t - timedelta(hours=3)},
        {"_id": "fold", "inviter_id": "s0", "at": t - timedelta(days=25), "status": "granted"},  # older
    ])  # fmt: skip
    g = by_key(await pg.section(db, t))["invitesPerActive"]
    assert g["value"] == 2.0 and g["base"] == 6  # 12 invites sent ÷ 6 active people (the friends aren't active)
    assert g["parts"] == {"invited": 12, "senders": 2, "joined": 4, "purchased": 4, "rewardGiven": 2, "checking": 1,
                          "takenBack": 1}  # fmt: skip
    assert g["note"] == "12 invites sent, 6 active people"


async def test_tiny_denominator_withholds_the_number(db):
    t = now()
    for i in range(4):
        await person(db, f"u{i}", t - timedelta(days=1), setup={"student": {"done_at": t}}, last_active_at=t)
    g = by_key(await pg.section(db, t))
    assert (
        g["onboardingDone"]["value"] is None
        and g["onboardingDone"]["enough"] is False
        and g["onboardingDone"]["base"] == 4
    )
    assert g["appsPerActive"]["value"] is None and g["appsPerActive"]["base"] == 4
    assert pg.goal("replyRate", 12.5, "%", 5)["value"] == 12.5


async def test_sign_in_records_each_active_day_once_and_keeps_seven(db):
    t = now()
    old = [ist_day(t - timedelta(days=d)) for d in range(9, 1, -1)]  # 8 older days
    await person(db, "p", t, active_days=old)
    await mark_active(db, "p")
    await mark_active(db, "p")
    days = (await db[USERS].find_one({"_id": "p"}))["active_days"]
    assert days[-1] == ist_day(t) and days.count(ist_day(t)) == 1 and len(days) == 7


@pytest.fixture
async def owner(admin_client):
    return await admin_client("owner")


async def test_report_carries_the_plan_goals_from_the_snapshot(owner):
    r = await owner.get("/api/admin/daily-report")
    assert r.status_code == 200, r.text
    pgs = r.json()["today"]["planGoals"]
    assert pgs["windowDays"] == 7 and pgs["minBase"] == 5 and len(pgs["goals"]) == 10
