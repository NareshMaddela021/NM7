"""Nm7 Practice, Written English (API, AI mocked): an essay with valid feedback is stored and shown, the 3-per-IST-day
limit (save, Check tomorrow, checked the next day when opened), the missing key (basic checks and "AI feedback will be
added when available"), checks sent at the same time, owner-only access, the mock tests' essay section end to end, and
DPDP: in the retention schedule, in "Download my data" and erased with the account."""

import asyncio
from datetime import timedelta

import pytest

from app.core import ai_quota
from app.core.config import get_settings
from app.core.db import ESSAYS
from app.core.time import now
from app.me.erase import erase_user_data
from app.seek.essay import ai
from app.seek.essay import checks as C
from app.seek.essay import router as essay_router
from app.seek.mock import router as mock_router
from app.trust import retention as R
from tests.conftest import signup

URL = "/api/me/essays"
PARA = (
    "Remote work lets people save hours of travel every week and spend that time with family or on learning. "
    "Companies can hire talent from small towns, and employees can work from places where living costs are lower."
)
ESSAY = "\n\n".join([PARA, PARA, "In the end, a mix of office days and home days may suit most teams best."])


def feedback(overall=7):
    return {
        "scores": {"structure": 7, "grammar": 6, "vocabulary": 6, "relevance": 8, "overall": overall},
        "mistakes": [{"text": "save hours of travel", "correction": "save many hours of travel"}],
        "tips": ["Open with a clear view.", "Add one real example.", "End with a short summary."],
        "sample": "Remote work saves travel time and lets companies hire across India, but teams still need to meet.",
    }


@pytest.fixture
def key_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test-not-real")


@pytest.fixture
def model(monkeypatch):
    calls = []

    async def fake(topic, text, stats=None):
        calls.append(topic["id"])
        await asyncio.sleep(0)
        return feedback()

    monkeypatch.setattr(ai, "call_model", fake)
    return calls


@pytest.fixture
def clock(monkeypatch):
    state = {"t": now()}
    for mod in (ai_quota, essay_router, mock_router):
        monkeypatch.setattr(mod, "now", lambda: state["t"])
    return state


async def write(client, text=ESSAY, topic="essay-001"):
    r = await client.post(URL, json={"topicId": topic, "text": text, "seconds": 600})
    assert r.status_code == 200, r.text
    return r.json()


async def test_valid_feedback_is_stored_and_shown(client, outbox, key_on, model, db):
    await signup(client, outbox)
    first = (await client.get(URL)).json()
    assert len(first["topics"]) == 100 and first["left"] == 3 and first["perDay"] == 3 and first["aiOn"] is True
    e = await write(client)
    assert e["state"] == "checked" and e["feedback"]["scores"]["overall"] == 7 and e["left"] == 2
    assert e["basic"]["words"] == C.words(ESSAY) and e["basic"]["paragraphs"] == 3
    assert e["topic"]["title"] == first["topics"][0]["title"] and e["text"] == ESSAY
    again = (await client.get(f"{URL}/{e['id']}")).json()
    assert again["feedback"] == e["feedback"] and len(model) == 1
    lst = (await client.get(URL)).json()
    assert lst["left"] == 2 and lst["essays"][0]["overall"] == 7 and "text" not in lst["essays"][0]


async def test_three_a_day_then_save_and_check_tomorrow(client, outbox, key_on, model, clock):
    await signup(client, outbox)
    for _ in range(3):
        assert (await write(client))["state"] == "checked"
    over = await write(client)
    assert over["state"] == "saved" and over["left"] == 0 and over["feedback"] is None
    assert "check it tomorrow" in over["note"] and over["basic"]["words"] > 0
    assert len(model) == 3
    q = (await client.post(f"{URL}/{over['id']}/queue")).json()
    assert q["state"] == "queued"
    assert (await client.get(f"{URL}/{over['id']}")).json()["state"] == "queued" and len(model) == 3
    clock["t"] = clock["t"] + timedelta(days=1)  # the next IST day
    later = (await client.get(f"{URL}/{over['id']}")).json()
    assert later["state"] == "checked" and later["feedback"]["scores"]["overall"] == 7 and later["left"] == 2


async def test_a_saved_essay_can_be_checked_on_a_later_day(client, outbox, key_on, model, clock):
    await signup(client, outbox)
    for _ in range(3):
        await write(client)
    over = await write(client)
    assert (await client.post(f"{URL}/{over['id']}/check")).json()["state"] == "saved"  # still none left today
    clock["t"] = clock["t"] + timedelta(days=1)
    assert (await client.post(f"{URL}/{over['id']}/check")).json()["state"] == "checked"


async def test_missing_key_gives_basic_checks_and_the_message(client, outbox, model, monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    await signup(client, outbox)
    e = await write(client)
    assert e["state"] == "queued" and e["note"] == "AI feedback will be added when available."
    assert e["basic"]["score"] == C.basic(ESSAY)["score"] and e["aiOn"] is False and model == []


async def test_checks_sent_at_the_same_time_stop_at_three(client, outbox, key_on, model):
    await signup(client, outbox)
    rs = await asyncio.gather(*(client.post(URL, json={"topicId": "essay-002", "text": ESSAY}) for _ in range(6)))
    states = sorted(r.json()["state"] for r in rs)
    assert states == ["checked"] * 3 + ["saved"] * 3 and len(model) == 3


async def test_only_the_owner_sees_an_essay(client, outbox, make_client, key_on, model):
    await signup(client, outbox)
    e = await write(client)
    other = make_client()
    await signup(other, outbox, email="ravi@example.com", name="Ravi Teja")
    assert (await other.get(f"{URL}/{e['id']}")).status_code == 404
    assert (await other.post(f"{URL}/{e['id']}/check")).status_code == 404
    assert (await other.get(URL)).json()["essays"] == []
    assert (await client.get(f"{URL}/not-an-id")).status_code == 404


async def test_bad_input_is_refused(client, outbox, key_on, model):
    await signup(client, outbox)
    assert (await client.post(URL, json={"topicId": "nope", "text": ESSAY})).status_code == 404
    assert (await client.post(URL, json={"topicId": "essay-001", "text": "   "})).status_code == 400


async def test_retention_export_and_erase(client, outbox, key_on, model, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):  # Download my data lives on the vetting router, open once the engine is public
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)
    me = await signup(client, outbox)
    dt = R.TYPES["essays"]
    assert (dt.days, dt.min_days, dt.max_days) == (1095, 90, 1825) and dt.collection == ESSAYS
    await write(client)
    ex = (await client.get("/api/me/data-export")).json()
    assert ex["essays"][0]["text"] == ESSAY and ex["essays"][0]["feedback"]["scores"]["overall"] == 7
    out = await erase_user_data(db, me["id"])
    assert out["essays"] == 1 and await db[ESSAYS].count_documents({"user_id": me["id"]}) == 0


async def test_the_wipro_essay_section_end_to_end(client, outbox, key_on, model, clock):
    await signup(client, outbox)
    a = (await client.post("/api/me/mock/attempts", json={"testId": "wipro"})).json()
    aid = a["id"]
    assert [s["kind"] for s in a["sections"]] == ["aptitude", "essay", "coding"]
    r = (await client.post(f"/api/me/mock/attempts/{aid}/sections/0/submit")).json()
    assert r["section"]["kind"] == "essay" and r["section"]["essay"]["topic"]["title"]
    saved = await client.put(f"/api/me/mock/attempts/{aid}/essay", json={"section": 1, "text": ESSAY})
    assert saved.status_code == 200 and saved.json()["words"] == C.words(ESSAY)
    report = (await client.post(f"/api/me/mock/attempts/{aid}/submit")).json()
    sec = report["sections"][1]
    assert sec["essay"]["state"] == "checked" and sec["score"] == 7 and sec["max"] == 10
    assert sec["essay"]["feedback"]["tips"] and len(model) == 1
    assert (await client.get(URL)).json()["left"] == 2
    late = await client.put(f"/api/me/mock/attempts/{aid}/essay", json={"section": 1, "text": "more"})
    assert late.status_code == 409
