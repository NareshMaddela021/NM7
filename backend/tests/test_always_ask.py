"""Auto Apply v2 phase A: the "Always ask me" answers in the Job Profile (experience, current and expected CTC,
notice period, relocation, work authorisation): checked, saved once, never in the Job Profile's shared data, changes
audit-logged without the values, in Download my data, deleted with the account and after two years without a change."""

from datetime import timedelta

import pytest

from app.core.db import ALWAYS_ASK, AUDIT_LOG, JOB_PROFILES, USERS
from app.core.time import now
from app.profile import always_ask as AA
from app.trust import retention as R
from tests.conftest import signup

API = "/api/me/job-profile/always-ask"
FULL = {
    "experience": {"years": 2, "months": 6},
    "currentCtc": 6.5,
    "expectedCtc": 9,
    "notice": "30_days",
    "relocate": "yes",
    "workAuth": "india",
}


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture
def export_open(monkeypatch):
    """Download my data sits behind the vetting switch: open it for these tests."""
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)


async def test_empty_then_saved_and_shown_in_words(client, outbox, db):
    await signup(client, outbox)
    got = ok(await client.get(API))
    assert all(v is None for v in got["answers"].values()) and got["labels"]["currentCtc"] == "Current CTC"
    assert {o["value"] for o in got["options"]["notice"]} >= {"immediate", "30_days", "more_90"}
    got = ok(await client.put(API, json={"answers": FULL}))
    assert got["answers"]["experience"] == {"years": 2, "months": 6} and got["answers"]["currentCtc"] == 6.5
    t = got["texts"]
    assert t["experience"] == "2 years 6 months" and t["currentCtc"] == "₹6.5 lakh a year"
    assert t["expectedCtc"] == "₹9 lakh a year" and t["notice"] == "30 days"
    assert t["relocate"].startswith("Yes") and "no sponsorship" in t["workAuth"]
    # never in the Job Profile's own data (share links, experts, resumes)
    assert await db[JOB_PROFILES].count_documents({}) == 0
    assert ok(await client.get("/api/me/job-profile"))["data"] == {}


async def test_partial_save_and_clear(client, outbox, db):
    await signup(client, outbox)
    ok(await client.put(API, json={"answers": FULL}))
    got = ok(await client.put(API, json={"answers": {"notice": "immediate"}, "clear": ["current_ctc"]}))
    assert got["answers"]["notice"] == "immediate" and got["answers"]["currentCtc"] is None
    assert got["answers"]["expectedCtc"] == 9  # the rest stays
    r = await client.put(API, json={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "empty"
    got = ok(await client.delete(API))
    assert all(v is None for v in got["answers"].values()) and await db[ALWAYS_ASK].count_documents({}) == 0


@pytest.mark.parametrize(
    "bad",
    [
        {"experience": {"years": 51}},
        {"experience": {"years": 1, "months": 12}},
        {"experience": {"years": -1}},
        {"currentCtc": -1},
        {"currentCtc": 501},
        {"expectedCtc": 0},
        {"notice": "tomorrow"},
        {"relocate": "maybe"},
        {"workAuth": "anywhere"},
    ],
)
async def test_checked(client, outbox, db, bad):
    await signup(client, outbox)
    assert (await client.put(API, json={"answers": bad})).status_code == 422
    assert await db[ALWAYS_ASK].count_documents({}) == 0


def test_words():
    assert AA.text_of("experience", {"years": 0, "months": 0}) == "Fresher (no work experience)"
    assert AA.text_of("experience", {"years": 1, "months": 1}) == "1 year 1 month"
    assert AA.text_of("current_ctc", 0) == "No current salary"
    assert AA.text_of("notice", "more_90") == "More than 90 days"
    assert AA.text_of("relocate", None) == ""


async def test_audit_names_only_never_the_values(client, outbox, db):
    await signup(client, outbox)
    ok(await client.put(API, json={"answers": {"currentCtc": 12.34, "expectedCtc": 45.67}}))
    rows = await db[AUDIT_LOG].find({"action": "job_profile.always_ask_saved"}).to_list(None)
    assert len(rows) == 1 and rows[0]["data"]["saved"] == ["current_ctc", "expected_ctc"]
    assert "12.34" not in str(rows) and "45.67" not in str(rows)


async def test_download_my_data_and_erase(client, outbox, db, export_open):
    from app.me.erase import erase_user_data

    await signup(client, outbox)
    uid = (await db[USERS].find_one({"email": "sai@example.com"}))["_id"]
    ok(await client.put(API, json={"answers": FULL}))
    got = ok(await client.get("/api/me/data-export"))["alwaysAskAnswers"]
    assert got["answers"]["Current CTC"] == {"saved": 6.5, "words": "₹6.5 lakh a year"}
    assert got["answers"]["Notice period"]["words"] == "30 days"
    await erase_user_data(db, uid)
    assert await db[ALWAYS_ASK].count_documents({}) == 0


async def test_deleted_after_two_years_without_a_change(db):
    t = now()
    await db[ALWAYS_ASK].insert_many(
        [
            {"_id": "old", "user_id": "old", "answers": {"notice": "30_days"}, "updated_at": t - timedelta(days=731)},
            {"_id": "new", "user_id": "new", "answers": {"notice": "30_days"}, "updated_at": t - timedelta(days=700)},
        ]
    )
    assert R.TYPES[AA.DATA_TYPE].days == AA.KEEP_DAYS == 730
    counts = await R.run(db, force=True)
    assert counts[AA.DATA_TYPE] == 1
    assert {r["_id"] async for r in db[ALWAYS_ASK].find()} == {"new"}


async def test_remember_and_texts(db):
    assert await AA.remember(db, "u1", {"notice": "15_days", "nope": 1}) == ["notice"]
    assert await AA.texts(db, "u1") == {"notice": "15 days"}
    assert await AA.remember(db, "u1", {}) == []
