# ruff: noqa: E501
"""WhatsApp updates (the job seeker channel): the Admin switch (OFF by default: hidden, nothing sent), opt-in with a
code sent over WhatsApp (the existing one-time code store) and its own consent purpose with withdraw and retention,
the daily "N new jobs fit you" with Show jobs → one card per job with Approve / Skip acting on Auto Apply 2.0 items
(one tap = one application), "one question needs you", reply alerts, the weekly summary, quiet hours, the daily cap,
STOP, the signed webhook, the Meta client's request (mocked, no network) and the template texts for Meta."""

import hashlib
import json
import re
from datetime import datetime, time, timedelta
from pathlib import Path

import httpx
import pytest

from app.autoapply import wa as W
from app.autoapply import wa_texts as WT
from app.autoapply import weekly
from app.core.db import APPLICATIONS, AUTO_ITEMS, AUTO_REPLIES, EMAIL_CODES, USERS, WA_UPDATE_LOGS, WA_UPDATE_PREFS
from app.core.time import IST, now
from app.site import save_site
from app.trust import consent as C
from app.trust import retention as R
from app.trust.agent import meta
from app.trust.agent import providers as P
from tests.test_auto_apply_engine import company_job, no_ai, roomy  # noqa: F401
from tests.test_auto_apply_v2 import run as aa_run
from tests.test_auto_apply_v2 import tester
from tests.test_companies_posting import verified
from tests.test_companies_signup import no_network  # noqa: F401
from tests.test_trust_t5 import signed, wa_msg

ME = "/api/me/whatsapp-updates"
ADMIN = "/api/admin/whatsapp-updates"
WA = "/api/public/trust/agent/whatsapp"
PHONE = "9876512345"
WA_ID = "91" + PHONE


@pytest.fixture(autouse=True)
def clear_sent():
    P.SENT.clear()


def at(days: int = 1, hour: int = 11) -> datetime:
    d = (now().astimezone(IST) + timedelta(days=days)).date()
    return datetime.combine(d, time(hour, 0), IST)


async def switch(db, on=True, per_day=3):
    await save_site(db, {"wa_updates": {"on": on, "per_day": per_day}})


async def seeker(client, outbox, db, jobs=2):
    """An Auto Apply 2.0 tester (Approve each) with `jobs` jobs waiting for approval and a phone in the profile."""
    session, cid = await verified(client, outbox, db)
    titles = ["Junior Data Analyst", "Data Analyst Trainee", "Data Analyst Intern"][:jobs]
    for t in titles:
        await company_job(client, session, cid, t)
    uid = await tester(client, outbox, db)
    await aa_run(db)
    assert await db[AUTO_ITEMS].count_documents({"user_id": uid, "state": "waiting_approval"}) == jobs
    assert (await client.patch("/api/me/profile", json={"phone": PHONE})).status_code == 200
    return uid


async def opt_in(client, lang="en"):
    r = await client.post(f"{ME}/code", json={"consent": True, "lang": lang})
    assert r.status_code == 200, r.text
    sent = P.SENT[-1]
    assert sent["name"] == "nm7_verify" and sent["to"] == WA_ID and sent["lang"] == lang
    code = sent["params"][0]
    assert sent["url_params"] == [code] and re.fullmatch(r"\d{6}", code)
    r = await client.post(f"{ME}/verify", json={"code": code})
    assert r.status_code == 200, r.text
    assert r.json()["on"] is True and r.json()["phone"].endswith(PHONE[-5:])
    return r.json()


def interactive(phone: str, payload: str, title: str = "") -> dict:
    m = {"from": phone, "id": f"wamid.in.{hashlib.sha1(f'{payload}{now().timestamp()}'.encode()).hexdigest()[:12]}",
         "timestamp": str(int(now().timestamp())), "type": "interactive",
         "interactive": {"type": "button_reply", "button_reply": {"id": payload, "title": title or payload}}}  # fmt: skip
    return {
        "object": "whatsapp_business_account",
        "entry": [{"id": "1", "changes": [{"field": "messages", "value": {"messages": [m]}}]}],
    }


async def hook(client, body: dict) -> list[str]:
    raw, h = signed(body)
    r = await client.post(WA, content=raw, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["handled"]


# --- the switch ------------------------------------------------------------------------------------------------------------


async def test_switch_off_by_default_hides_everything_and_sends_nothing(client, outbox, db):
    uid = await seeker(client, outbox, db)
    assert (await client.get(ME)).status_code == 404
    assert (await client.post(f"{ME}/code", json={"consent": True})).status_code == 404
    # someone opted in while it was on; the switch goes OFF again: no pass, no reply to a tap
    await switch(db)
    await opt_in(client)
    await switch(db, on=False)
    P.SENT.clear()
    assert await W.run(db, at()) == {}
    assert await hook(client, interactive(WA_ID, "nm7u:show")) == ["updates_off"]
    assert all(s["kind"] != "template" for s in P.SENT)
    assert not [s for s in P.SENT if s["kind"] == "text"]
    # a Stop still counts while it is off
    assert await hook(client, wa_msg(WA_ID, text="STOP")) == ["updates_stopped", "unknown_number"]
    assert (await db[WA_UPDATE_PREFS].find_one({"_id": uid}))["on"] is False


async def test_admin_switch_counts_and_templates(client, outbox, db, admin_client):
    await seeker(client, outbox, db)
    adm = await admin_client()
    r = await adm.get(ADMIN)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["on"] is False and d["perDay"] == 3 and d["people"]["on"] == 0
    assert {t["name"] for t in d["templates"]} == set(WT.TEMPLATES) and d["provider"]["key"] == "mock"
    assert "token" not in json.dumps(d).lower().replace("whatsapp_access_token", "")
    r = await adm.put(ADMIN, json={"on": True, "perDay": 2})
    assert r.status_code == 200 and r.json()["on"] is True and r.json()["perDay"] == 2
    assert (await adm.put(ADMIN, json={"on": True, "perDay": 9})).status_code == 422
    await opt_in(client)
    await W.run(db, at())
    d = (await adm.get(ADMIN)).json()
    assert d["people"]["on"] == 1 and d["d30"].get("jobs_today") == 1 and d["d30"].get("verify") == 1
    assert (await client.get(ADMIN)).status_code in (401, 403)


# --- opt-in, consent, retention --------------------------------------------------------------------------------------------


async def test_opt_in_needs_consent_and_the_right_code(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await switch(db)
    d = (await client.get(ME)).json()
    assert (
        d["on"] is False
        and d["consent"] == "not_given"
        and "STOP" in d["consentText"]
        and "90 days" in d["consentText"]
    )
    r = await client.post(f"{ME}/code", json={"lang": "te"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "consent_needed"
    assert (await client.post(f"{ME}/code", json={"consent": True, "phone": "12345"})).status_code == 400
    r = await client.post(f"{ME}/code", json={"consent": True, "lang": "te"})
    assert r.status_code == 200, r.text
    assert await C.has(db, uid, W.PURPOSE)
    code = P.SENT[-1]["params"][0]
    # only a keyed hash of the code is stored; the message log never has it
    row = await db[EMAIL_CODES].find_one({"user_id": uid, "purpose": W.OTP_PURPOSE})
    assert row and code not in json.dumps(row, default=str)
    assert all(
        code not in (lg.get("text") or "") for lg in await db[WA_UPDATE_LOGS].find({"user_id": uid}).to_list(None)
    )
    wrong = "000000" if code != "000000" else "111111"
    assert (await client.post(f"{ME}/verify", json={"code": wrong})).json()["error"]["code"] == "invalid_code"
    # a second code at once is refused (the existing send limit)
    assert (await client.post(f"{ME}/code", json={"consent": True})).status_code == 429
    r = await client.post(f"{ME}/verify", json={"code": code})
    assert r.json()["on"] is True and r.json()["lang"] == "te"
    assert (await client.post(f"{ME}/verify", json={"code": code})).status_code == 400  # used up
    # turning it off and on again
    assert (await client.put(ME, json={"on": False, "lang": "hi"})).json()["on"] is False
    assert (await client.put(ME, json={"on": True, "lang": "hi"})).json()["on"] is True


async def test_withdraw_deletes_the_texts_and_stops(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await switch(db)
    await opt_in(client)
    await W.run(db, at())
    assert await db[WA_UPDATE_LOGS].count_documents({"user_id": uid}) >= 2
    r = await client.delete(f"{ME}/consent")
    assert r.status_code == 200 and r.json()["consent"] == "withdrawn" and r.json()["on"] is False
    assert await db[WA_UPDATE_LOGS].count_documents({"user_id": uid}) == 0
    P.SENT.clear()
    await db[AUTO_ITEMS].update_many({"user_id": uid}, {"$set": {"wa_told_at": None}})
    assert "jobs_today" not in await W.run(db, at(days=2))
    assert not P.SENT
    assert (await client.put(ME, json={"on": True})).status_code == 409  # prove the number again first
    # retention: the logs are a data type tied to the purpose, cleaned by the daily job; prefs stay (a Stop is kept)
    assert R.TYPES["wa_update_logs"].purpose == W.PURPOSE and R.TYPES["wa_update_logs"].days == 90
    assert R.TYPES["wa_update_prefs"].purpose is None
    await db[WA_UPDATE_LOGS].insert_one(
        {"user_id": uid, "kind": "x", "dir": "out", "created_at": now() - timedelta(days=91)}
    )
    assert await R.clean_type(db, R.TYPES["wa_update_logs"], 90, now()) == 1


# --- the daily message, Show jobs, Approve / Skip -------------------------------------------------------------------------------


async def test_daily_jobs_approve_and_skip_each(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await switch(db)
    await opt_in(client)
    P.SENT.clear()
    got = await W.run(db, at())
    assert got.get("jobs_today") == 1
    tpl = [s for s in P.SENT if s["kind"] == "template"]
    assert len(tpl) == 1 and tpl[0]["name"] == "nm7_jobs_today" and tpl[0]["params"][:2] == ["Sai", "2"]
    assert tpl[0]["payloads"] == ["nm7u:show", "nm7u:stop"]
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0  # nothing sent before a tap
    # once a day: the same day again sends nothing more
    P.SENT.clear()
    assert "jobs_today" not in await W.run(db, at(hour=15))
    assert not P.SENT
    # Show jobs → one card per job, each with Approve / Skip for that one item
    assert await hook(client, wa_msg(WA_ID, payload="nm7u:show", text="Show jobs")) == ["shown"]
    cards = [s for s in P.SENT if s["kind"] == "text" and s["buttons"]]
    assert len(cards) == 2 and all(len(c["buttons"]) == 2 for c in cards)
    approve = cards[0]["buttons"][0][0]
    skip = cards[1]["buttons"][1][0]
    assert approve.startswith("nm7u:a:") and skip.startswith("nm7u:s:")
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0  # showing is not approving
    assert await hook(client, interactive(WA_ID, approve, "Approve")) == ["approved"]
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 1
    assert "Sent:" in P.SENT[-1]["text"]
    assert await hook(client, interactive(WA_ID, skip, "Skip")) == ["skipped"]
    it = await db[AUTO_ITEMS].find_one({"_id": skip.removeprefix("nm7u:s:")})
    assert it["state"] == "skipped" and it["reason"] == "candidate"
    # the same tap again (or a made-up id) does nothing
    assert await hook(client, interactive(WA_ID, approve)) == ["gone"]
    assert await hook(client, interactive(WA_ID, "nm7u:a:no-such-item")) == ["gone"]
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 1
    # Meta retries a webhook: the same message id is handled once
    body = interactive(WA_ID, "nm7u:show")
    assert await hook(client, body) == ["none_waiting"]
    assert await hook(client, body) == ["duplicate"]
    # an unknown number's tap is not ours to act on
    assert await hook(client, interactive("919999988888", "nm7u:show")) == ["unknown_number"]


async def test_quiet_hours_and_the_daily_cap(client, outbox, db):
    uid = await seeker(client, outbox, db)
    await switch(db, per_day=1)
    await opt_in(client)
    P.SENT.clear()
    assert await W.run(db, at(hour=22)) == {"quiet_hours": 1}
    assert await W.run(db, at(days=2, hour=7)) == {"quiet_hours": 1}
    assert not P.SENT
    # a reply and a question are waiting too, but only one message a day goes (the most useful first)
    t = at()
    await db[AUTO_REPLIES].insert_one({"user_id": uid, "received_at": now() + timedelta(seconds=2), "company": "Acme Labs",
                                       "title": "Junior Data Analyst", "kind": "other", "subject": "Re", "text": "Thanks"})  # fmt: skip
    got = await W.run(db, t)
    assert got == {"reply": 1, "daily_cap": 1}
    assert [s["name"] for s in P.SENT] == ["nm7_reply"]
    assert P.SENT[0]["params"] == ["Sai", "Acme Labs", "Junior Data Analyst"]
    assert await W.run(db, t + timedelta(hours=1)) == {"daily_cap": 1}
    # the next day the jobs go; the reply is never told twice
    got = await W.run(db, t + timedelta(days=1))
    assert got.get("jobs_today") == 1 and "reply" not in got


async def test_question_and_weekly_summary(client, outbox, db, monkeypatch):
    uid = await seeker(client, outbox, db)
    await switch(db, per_day=5)
    await opt_in(client)
    it = await db[AUTO_ITEMS].find_one({"user_id": uid, "state": "waiting_approval"})
    await db[AUTO_ITEMS].update_one({"_id": it["_id"]}, {"$set": {"state": "needs_answer", "missing": ["q1"]}})
    t = at()
    monkeypatch.setattr(weekly, "WEEKDAY", t.weekday())
    P.SENT.clear()
    got = await W.run(db, t)
    assert got == {"question": 1, "jobs_today": 1, "week": 1}
    names = [s["name"] for s in P.SENT]
    assert names == ["nm7_question", "nm7_jobs_today", "nm7_week"]
    q = P.SENT[0]
    assert q["params"][0] == "Sai" and q["params"][1] == it["title"]
    # once per job and once per week
    P.SENT.clear()
    await db[AUTO_ITEMS].update_many({"user_id": uid}, {"$set": {"wa_told_at": now()}})
    assert await W.run(db, t + timedelta(hours=2)) == {}
    assert not P.SENT


# --- STOP ------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("words", ["STOP", "band karo", "ఆపు"])
async def test_stop_in_any_language_turns_it_off_at_once(client, outbox, db, words):
    uid = await seeker(client, outbox, db, jobs=1)
    await switch(db)
    await opt_in(client)
    P.SENT.clear()
    got = await hook(client, wa_msg(WA_ID, text=words))
    assert got[0] == "updates_stopped"  # the calling agent reads the same Stop for its own channel
    assert "won't get WhatsApp updates" in P.SENT[-1]["text"]
    p = await db[WA_UPDATE_PREFS].find_one({"_id": uid})
    assert p["on"] is False and p["opt_out_at"]
    P.SENT.clear()
    assert await W.run(db, at()) == {}
    assert not P.SENT
    d = (await client.get(ME)).json()
    assert d["on"] is False and d["optedOutAt"]
    # turning it on again is opting back in
    assert (await client.put(ME, json={"on": True})).json()["on"] is True
    assert (await W.run(db, at())).get("jobs_today") == 1


async def test_stop_button_and_plain_text_goes_to_the_calling_agent(client, outbox, db):
    uid = await seeker(client, outbox, db, jobs=1)
    await switch(db)
    await opt_in(client)
    assert await hook(client, wa_msg(WA_ID, payload="nm7u:stop", text="Stop")) == ["updates_stopped"]
    assert (await db[WA_UPDATE_PREFS].find_one({"_id": uid}))["on"] is False
    # an ordinary message isn't for this channel
    assert await hook(client, wa_msg(WA_ID, text="hello")) == ["unknown_number"]


async def test_webhook_signature_is_checked(client, outbox, db):
    await seeker(client, outbox, db, jobs=1)
    await switch(db)
    await opt_in(client)
    raw, h = signed(interactive(WA_ID, "nm7u:show"), secret="wrong-secret")
    assert (await client.post(WA, content=raw, headers=h)).status_code == 401
    assert (await client.post(WA, content=raw, headers={"Content-Type": "application/json"})).status_code == 401


# --- the Meta client (mocked transport) and the texts --------------------------------------------------------------------------


async def test_meta_client_request_shapes_with_a_mock_transport(monkeypatch, caplog):
    from app.core.config import get_settings

    s = get_settings()
    monkeypatch.setattr(s, "whatsapp_access_token", "secret-token-value")
    monkeypatch.setattr(s, "whatsapp_phone_number_id", "12345")
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append((str(req.url), req.headers["authorization"], json.loads(req.content)))
        return (
            httpx.Response(200, json={"messages": [{"id": "wamid.X"}]})
            if len(seen) == 1
            else httpx.Response(400, json={"error": {"code": 132001}})
        )

    monkeypatch.setattr(meta, "HTTP_CLIENT", httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    m = meta.MetaCloud()
    assert await m.send_template(WA_ID, "en", ["482913"], [], name="nm7_verify", url_params=["482913"]) == "wamid.X"
    url, auth, body = seen[0]
    assert url.endswith("/12345/messages") and auth == "Bearer secret-token-value"
    comps = body["template"]["components"]
    assert body["template"]["name"] == "nm7_verify" and comps[1] == {
        "type": "button",
        "sub_type": "url",
        "index": "0",
        "parameters": [{"type": "text", "text": "482913"}],
    }
    with pytest.raises(P.SendError):
        await m.send_text(WA_ID, "x", [("nm7u:a:1", "Approve")])
    assert "secret-token-value" not in caplog.text


def test_template_texts_for_meta():
    doc = (Path(__file__).resolve().parents[2] / "docs" / "whatsapp" / "templates.md").read_text()
    for name, x in WT.TEMPLATES.items():
        assert name in doc and x["category"] in ("UTILITY", "AUTHENTICATION")
        assert set(x["body"]) == {"en", "hi", "te"} and set(x["buttons"]) == {"en", "hi", "te"}
        n = len(x["vars"])
        for lang, body in x["body"].items():
            assert set(re.findall(r"\{\{(\d+)\}\}", body)) == {str(i) for i in range(1, n + 1)}, (name, lang)
            assert body in doc, (name, lang)
        for _v, sample in x["vars"]:
            assert sample in doc
        assert all(len(b) <= 20 for bs in x["buttons"].values() for b in bs)
        assert len(WT.PAYLOADS[name]) == len(x["buttons"]["en"]) or x["category"] == "AUTHENTICATION"
    assert all(x["category"] == "UTILITY" for k, x in WT.TEMPLATES.items() if k != "nm7_verify")
    every = json.dumps([WT.TEMPLATES, WT.MSG, WT.CARD_BUTTONS], ensure_ascii=False).lower()
    for bad in ("pay", "₹", "rupee", "upi", "fee", "guarantee"):
        assert bad not in every, bad
    assert all(len(b) <= 20 for pair in WT.CARD_BUTTONS.values() for b in pair)
    assert W.PURPOSE in C.PURPOSES and C.PURPOSES[W.PURPOSE].title == "WhatsApp updates"


async def test_admin_paused_user_gets_no_approve(client, outbox, db):
    uid = await seeker(client, outbox, db, jobs=1)
    await switch(db)
    await opt_in(client)
    await hook(client, interactive(WA_ID, "nm7u:show"))
    approve = next(s for s in P.SENT if s["kind"] == "text" and s["buttons"])["buttons"][0][0]
    await db[USERS].update_one({"_id": uid}, {"$set": {"auto_apply.admin_paused": True}})
    assert await hook(client, interactive(WA_ID, approve)) == ["approve_refused"]
    assert await db[APPLICATIONS].count_documents({"user_id": uid}) == 0
