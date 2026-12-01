"""The load test's one-time sign-in links (app/admin/loadtest.py): off without LOADTEST_KEY, test users only, a wrong
key looks like "off", brute force and floods are stopped, every link is audited, and the k6 script's list of test
user ids (loadtest/test-users.js) is the real one."""

import re
from pathlib import Path

import pytest

from app.admin import loadtest, test_users
from app.core.config import get_settings
from app.core.db import AUDIT_LOG, USERS
from app.core.testusers import IDS, uid_of

URL = "/api/public/loadtest/sign-in-link"
KEY = "k" * 40


@pytest.fixture
def key_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "loadtest_key", KEY)


async def test_off_without_a_key(client, db):
    await test_users.create(db)
    r = await client.post(URL, json={"n": 1}, headers={"X-Loadtest-Key": KEY})
    assert r.status_code == 404


async def test_short_key_counts_as_off(client, db, monkeypatch):
    monkeypatch.setattr(get_settings(), "loadtest_key", "short")
    await test_users.create(db)
    assert (await client.post(URL, json={"n": 1}, headers={"X-Loadtest-Key": "short"})).status_code == 404


async def test_link_signs_in_a_test_user_once(client, db, make_client, key_on):
    await test_users.create(db)
    r = await client.post(URL, json={"n": 2}, headers={"X-Loadtest-Key": KEY})
    assert r.status_code == 200 and r.json()["user"] == uid_of(2)
    vu = make_client()
    signed = await vu.post("/api/public/demo-student", json={"token": r.json()["token"]})
    assert signed.json() == {"path": "/me"}
    assert (await vu.post("/api/public/demo-student", json={"token": r.json()["token"]})).status_code == 400
    me = (await vu.get("/api/auth/me")).json()
    assert me["email"].endswith("@test.nm7.invalid") and me["id"] in IDS
    # the run's own resume save: only that test user's resume
    resumes = (await vu.get("/api/me/resumes")).json()
    key = resumes[0]["id"]
    saved = await vu.patch(f"/api/me/resumes/{key}", json={"data": resumes[0]["data"]})
    assert saved.status_code == 200
    u = await db[USERS].find_one({"_id": uid_of(2)})
    assert u["test_opened_at"] is not None  # removing the test users erases what the run made
    entry = await db[AUDIT_LOG].find_one({"action": "loadtest_sign_in_link"})
    assert entry["target"] == uid_of(2) and entry["actor_id"] == "loadtest"


async def test_never_a_real_person(client, db, key_on):
    for n in (0, 101, -1):
        assert (await client.post(URL, json={"n": n}, headers={"X-Loadtest-Key": KEY})).status_code == 422
    # test users not created (or removed): nothing to sign in as
    assert (await client.post(URL, json={"n": 1}, headers={"X-Loadtest-Key": KEY})).status_code == 404
    # an account with a test user's id that is not marked made-up is never touched
    await db[USERS].insert_one({"_id": uid_of(5), "email": "real@example.com", "role": "customer", "demo": False})
    assert (await client.post(URL, json={"n": 5}, headers={"X-Loadtest-Key": KEY})).status_code == 404
    assert (await db[USERS].find_one({"_id": uid_of(5)})).get("demo_login_hash") is None


async def test_wrong_key_looks_off_and_is_limited(client, db, key_on):
    await test_users.create(db)
    for _ in range(loadtest.BAD_KEYS_PER_HOUR):
        r = await client.post(URL, json={"n": 1}, headers={"X-Loadtest-Key": "x" * 40})
        assert r.status_code == 404
    assert (await client.post(URL, json={"n": 1})).status_code == 429
    # stopped even with the right key now, from that address
    assert (await client.post(URL, json={"n": 1}, headers={"X-Loadtest-Key": KEY})).status_code == 429


async def test_links_per_hour_capped(client, db, key_on, monkeypatch):
    monkeypatch.setattr(loadtest, "LINKS_PER_HOUR", 3)
    await test_users.create(db)
    codes = [(await client.post(URL, json={"n": 1}, headers={"X-Loadtest-Key": KEY})).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_k6_script_knows_the_real_test_user_ids():
    js = (Path(__file__).resolve().parents[2] / "loadtest" / "test-users.js").read_text()
    assert tuple(re.findall(r"'([0-9a-f-]{36})'", js)) == IDS
    assert "test.nm7.invalid" in js
