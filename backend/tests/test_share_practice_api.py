"""Share after practice (API, with MongoDB): the "Today's set done" panel once per IST day on whichever practice page
solves the 5th item, the small note on the first practice of the day, firstSolve only on a first right answer
(aptitude, coding, a learning-path task), private cards to friends that make no public share record or /s/ page, the
daily card limit with each friend counting, blocked and pending people never getting a card, the note check, the
card in Messages -> Friends with its page, the unread badge, the email nudge, and DPDP: in "Download my data", erased
and in the retention schedule. The rules themselves are in tests/test_share_practice_rules.py. Fake people only."""

from datetime import timedelta

import pytest

from app.core.db import FRIEND_MESSAGES, SHARE_CARDS, SOCIAL_MARKS, USERS
from app.core.time import ist_day, now
from app.me.erase import erase_user_data
from app.seek import daily
from app.social import friends as F
from app.social import rules as S
from app.trust import retention as R
from tests.conftest import signup

DAILY = "/api/me/daily"
CARDS = "/api/me/friends/cards"


@pytest.fixture(autouse=True)
def fresh_sets():
    daily._sets.clear()
    yield
    daily._sets.clear()


async def solve(client, item, right=True):
    if item["kind"] in ("aptitude", "pseudocode"):
        return await client.put(f"/api/me/aptitude/answers/{item['id']}", json={"choice": 0, "right": right})
    lang = "sql" if item["kind"] == "sql" else "python"
    sub = {"lang": lang, "verdict": "accepted" if right else "wrong", "passed": 3, "total": 3, "ms": 900}
    return await client.put(
        f"/api/me/coding/{item['id']}", json={"lang": lang, "code": "x", "passed": right, "submission": sub}
    )


async def two(make_client, outbox):
    a, b = make_client(), make_client()
    ua = await signup(a, outbox, email="asha@example.com", name="Asha Rao")
    ub = await signup(b, outbox, email="ravi@example.com", name="Ravi Kumar")
    return a, ua["id"], b, ub["id"]


async def befriend(a, b, uid_a, uid_b):
    assert (await a.post("/api/me/friends/requests", json={"userId": uid_b})).json()["status"] == "pending"
    assert (await b.post(f"/api/me/friends/requests/{uid_a}/accept")).json()["status"] == "accepted"


async def test_panel_once_per_day_on_the_page_that_solves_the_fifth_item(client, outbox, db):
    me = await signup(client, outbox)
    items = (await client.get(DAILY)).json()["items"]
    shares = []
    for item in items:
        r = await solve(client, item)
        assert r.status_code == 200, r.text
        shares.append(r.json()["share"])
    assert [s["panel"] for s in shares] == [False, False, False, False, True]  # only where the 5th was solved
    assert shares[0]["note"] is True and not any(s["note"] for s in shares[1:])  # the first practice of the day
    assert shares[-1]["streak"] == 1 and shares[-1]["points"] > 0
    assert all(s["firstSolve"] for s in shares)
    again = (await solve(client, items[0])).json()["share"]  # a repeat, the same day
    assert again["panel"] is False and again["note"] is False and again["firstSolve"] is False
    mark = await db[SOCIAL_MARKS].find_one({"_id": f"{me['id']}:panel:{ist_day()}"})
    assert mark["kind"] == "practice_panel" and mark["expires_at"] > now()


async def test_first_solve_flag_only_once_per_question(client, outbox):
    await signup(client, outbox)
    qid = "apt-percentages-e1"
    wrong = await client.put(f"/api/me/aptitude/answers/{qid}", json={"choice": 1, "right": False})
    assert "share" not in wrong.json()  # nothing to share after a wrong answer
    first = await client.put(f"/api/me/aptitude/answers/{qid}", json={"choice": 0, "right": True})
    assert first.json()["share"]["firstSolve"] is True
    second = await client.put(f"/api/me/aptitude/answers/{qid}", json={"choice": 0, "right": True})
    assert second.json()["share"]["firstSolve"] is False
    save = await client.put("/api/me/coding/two-sum", json={"code": "x"})
    assert "share" not in save.json()  # an autosave carries no share block


async def test_learning_path_task_share_only_the_first_time(client, outbox):
    await signup(client, outbox)
    base = "/api/me/roadmaps/data-analyst/tasks/s1-task-1"
    await client.put(f"{base}/proof", json={"type": "github", "value": "https://github.com/asha-test/sales-tracker"})
    assert (await client.post(f"{base}/done", json={"done": True})).json()["share"]["firstSolve"] is True
    await client.post(f"{base}/done", json={"done": False})
    assert (await client.post(f"{base}/done", json={"done": True})).json()["share"]["firstSolve"] is False


async def test_private_card_to_friends_makes_no_public_link(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await befriend(a, b, uid_a, uid_b)
    items = (await a.get(DAILY)).json()["items"]
    await solve(a, items[0])
    r = await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "streak"}, "note": "Beat this tomorrow"})
    assert r.status_code == 201, r.text
    assert r.json()["sent"] == 1 and r.json()["cardsLeftToday"] == S.CARDS_A_DAY - 1
    assert await db[SHARE_CARDS].count_documents({}) == 0  # no share record, so no /s/ page
    assert (await b.get("/api/me/friends/unread")).json()["unread"] == 1  # the badge
    msgs = (await b.get(f"/api/me/friends/{uid_a}/messages")).json()["messages"]
    assert len(msgs) == 1 and msgs[0]["kind"] == "card" and msgs[0]["text"] == "Beat this tomorrow"
    card = msgs[0]["card"]
    assert card["kind"] == "streak" and card["streak"] == 1 and card["route"] == "/me/practice/daily"
    assert card["private"] is True and "url" not in card and "code" not in card
    # a solved question: the card opens that question
    await a.put("/api/me/aptitude/answers/apt-percentages-m3", json={"choice": 0, "right": True})
    r = await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "answer", "item": "apt-percentages-m3"}})
    assert r.json()["card"]["route"] == "/me/practice/aptitude/percentages?q=apt-percentages-m3"
    assert r.json()["card"]["kind"] == "solved" and r.json()["card"]["level"] == "medium"
    r = await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "answer", "item": "apt-percentages-m4"}})
    assert r.status_code == 404  # not solved: nothing to share


async def test_cards_only_to_accepted_friends_never_blocked_or_pending(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    c = make_client()
    uid_c = (await signup(c, outbox, email="kiran@example.com", name="Kiran Das"))["id"]
    await solve(a, (await a.get(DAILY)).json()["items"][0])
    await a.post("/api/me/friends/requests", json={"userId": uid_c})  # pending: nothing is queued for later
    r = await a.post(CARDS, json={"to": [uid_c], "card": {"kind": "streak"}})
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_friends"
    await befriend(a, b, uid_a, uid_b)
    r = await a.post(CARDS, json={"to": [uid_b, uid_c], "card": {"kind": "streak"}})
    assert r.json()["sent"] == 1 and r.json()["skipped"] == 1
    await c.post(f"/api/me/friends/requests/{uid_a}/accept")  # accepting later sends nothing by itself
    assert await db[FRIEND_MESSAGES].count_documents({"to": uid_c}) == 0
    await b.post(f"/api/me/friends/{uid_a}/block")
    r = await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "streak"}})
    assert r.status_code == 404
    assert await db[FRIEND_MESSAGES].count_documents({"to": uid_b}) == 0


async def test_each_friend_counts_against_the_daily_limit(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    c = make_client()
    uid_c = (await signup(c, outbox, email="kiran@example.com", name="Kiran Das"))["id"]
    await befriend(a, b, uid_a, uid_b)
    await befriend(a, c, uid_a, uid_c)
    await solve(a, (await a.get(DAILY)).json()["items"][0])
    t = now()
    mark = {"_id": S.cards_key(uid_a, t), "user_id": uid_a, "kind": "cards", "n": 19, "day": ist_day(t)}
    await db[SOCIAL_MARKS].insert_one({**mark, "created_at": t, "expires_at": t + timedelta(days=3)})
    r = await a.post(CARDS, json={"to": [uid_b, uid_c], "card": {"kind": "streak"}})
    assert r.status_code == 429 and r.json()["error"]["code"] == "card_limit"
    assert await db[FRIEND_MESSAGES].count_documents({}) == 0
    assert (await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "streak"}})).status_code == 201
    assert (await a.get("/api/me/friends")).json()["cardsLeftToday"] == 0


async def test_notes_are_checked_and_the_request_takes_nothing_else(make_client, outbox):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await befriend(a, b, uid_a, uid_b)
    await solve(a, (await a.get(DAILY)).json()["items"][0])
    for note, code in (("go to nm7.si now", "no_links"), ("x" * 201, "too_long")):
        r = await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "streak"}, "note": note})
        assert r.status_code == 422 and r.json()["error"]["code"] == code
    r = await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "streak", "route": "https://evil.example"}})
    assert r.status_code == 422


async def test_card_messages_trigger_the_email_nudge(make_client, outbox, db):
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await befriend(a, b, uid_a, uid_b)
    await solve(a, (await a.get(DAILY)).json()["items"][0])
    await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "streak"}})
    noon = now().replace(hour=6, minute=30, second=0, microsecond=0)  # 12:00 IST: not in the quiet hours
    await db[FRIEND_MESSAGES].update_many({}, {"$set": {"at": noon - timedelta(hours=2)}})
    before = len(outbox.sent)
    assert await F.send_nudges(db, outbox, t=noon) == 1
    assert outbox.sent[-1].to == "ravi@example.com" and len(outbox.sent) == before + 1
    await db[USERS].update_one({"_id": uid_b}, {"$set": {"friends_nudged_at": None, "notify.email.friends": False}})
    assert await F.send_nudges(db, outbox, t=noon) == 0  # the recipient's setting is respected


async def test_export_erase_and_retention(make_client, outbox, db, monkeypatch):
    from app.hire.vetting import access

    async def public(db):
        return {"public": True, "testers": []}

    monkeypatch.setattr(access, "settings", public)  # Download my data sits behind the vetting switch
    a, uid_a, b, uid_b = await two(make_client, outbox)
    await befriend(a, b, uid_a, uid_b)
    await solve(a, (await a.get(DAILY)).json()["items"][0])
    await a.post(CARDS, json={"to": [uid_b], "card": {"kind": "streak"}})
    exp = (await a.get("/api/me/data-export")).json()
    assert exp["shareCards"]["practiceOffers"][0]["offer"] == "note"
    assert any(m["kind"] == "card" and m["card"]["private"] for m in exp["friends"]["messages"])
    keys = {x["key"] for x in await R.schedule(db)}
    assert {"share_milestones", "friend_messages"} <= keys
    await erase_user_data(db, uid_a)
    assert await db[SOCIAL_MARKS].count_documents({"user_id": uid_a}) == 0
    assert await db[FRIEND_MESSAGES].count_documents({}) == 0
