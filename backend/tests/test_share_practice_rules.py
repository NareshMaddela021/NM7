"""Share after practice with no database (runs with `pytest --noconftest`): the "Today's set done" panel once per IST
day, the first-practice note, Share buttons only on a first solve, private cards to friends with no public link,
the daily card limit with each friend counting as one, blocked people never getting a card, the note check and the
pages a card may open. The few database calls run on the in-memory stand-in tests/points_fakedb.py. Fake people and
data only."""

import os

os.environ.setdefault("APP_ENV", "test")  # with --noconftest: test settings, as the conftest sets them

import asyncio  # noqa: E402
from copy import deepcopy  # noqa: E402
from datetime import UTC, datetime, timedelta  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from app.core.db import DAILY_PROGRESS, FRIEND_MESSAGES, FRIENDSHIPS, POINTS_DAYS, SHARE_CARDS, SOCIAL_MARKS  # noqa: E402
from app.core.errors import ApiError  # noqa: E402
from app.social import practice as PR  # noqa: E402
from app.social import rules as S  # noqa: E402
from tests.points_fakedb import FakeDB, _match  # noqa: E402

NOON = datetime(2026, 12, 8, 6, 30, tzinfo=UTC)  # 12:00 IST, 8 Dec
DAY = "2026-12-08"


def practised(db, uid="u1", day=DAY, count=1, pts=2):
    db[POINTS_DAYS].docs[f"{uid}:{day}"] = {"_id": f"{uid}:{day}", "user_id": uid, "day": day, "points": pts,
                                            "count": count, "n": {}, "p": {}}  # fmt: skip


def set_done(db, uid="u1", day=DAY):
    db[DAILY_PROGRESS].docs[f"{uid}:{day}"] = {"_id": f"{uid}:{day}", "user_id": uid, "day": day, "complete": True}


# ---------- what a page may show ----------


def test_the_panel_wins_over_the_note_and_the_button_needs_a_first_solve():
    assert S.practice_offer(first_solve=True, set_done=True, first_today=True) == {
        "panel": True,
        "note": False,
        "firstSolve": True,
    }
    assert S.practice_offer(first_solve=False, set_done=False, first_today=True) == {
        "panel": False,
        "note": True,
        "firstSolve": False,
    }
    assert S.practice_offer(first_solve=False, set_done=False, first_today=False) == {
        "panel": False,
        "note": False,
        "firstSolve": False,
    }


def test_offer_keys_are_per_person_and_ist_day():
    late = datetime(2026, 12, 8, 18, 29, tzinfo=UTC)  # 23:59 IST
    assert S.offer_key("u1", "panel", late) == "u1:panel:2026-12-08"
    assert S.offer_key("u1", "panel", late + timedelta(minutes=1)) == "u1:panel:2026-12-09"
    assert S.offer_key("u1", "note", late) == "u1:note:2026-12-08"
    with pytest.raises(ValueError):
        S.offer_key("u1", "anything", late)


async def test_the_panel_is_offered_once_per_ist_day():
    db = FakeDB()
    practised(db, count=5, pts=60)
    set_done(db)
    first = await PR.after_practice(db, "u1", in_set=True, got=2, first_solve=True, at=NOON)
    assert first["panel"] is True and first["note"] is False and first["streak"] == 1 and first["points"] == 60
    again = await PR.after_practice(db, "u1", in_set=True, got=0, first_solve=False, at=NOON + timedelta(hours=1))
    assert again["panel"] is False  # another of the 5 pages, the same day: not again
    assert db[SOCIAL_MARKS].docs["u1:panel:2026-12-08"]["kind"] == "practice_panel"
    tomorrow = NOON + timedelta(days=1)
    practised(db, day="2026-12-09", count=5)
    set_done(db, day="2026-12-09")
    assert (await PR.after_practice(db, "u1", in_set=True, got=2, first_solve=True, at=tomorrow))["panel"] is True
    practised(db, uid="u2", count=5)
    set_done(db, uid="u2")
    assert (await PR.after_practice(db, "u2", in_set=True, got=2, first_solve=True, at=NOON))["panel"] is True


async def test_no_panel_when_the_item_is_not_in_todays_set_or_the_set_is_not_done():
    db = FakeDB()
    practised(db, count=3)
    assert (await PR.after_practice(db, "u1", in_set=True, got=2, first_solve=True, at=NOON))["panel"] is False
    set_done(db)
    assert (await PR.after_practice(db, "u1", in_set=False, got=2, first_solve=True, at=NOON))["panel"] is False
    assert "u1:panel:2026-12-08" not in db[SOCIAL_MARKS].docs  # not used up by a page that showed nothing


async def test_the_small_note_only_on_the_first_practice_of_the_day_and_once():
    db = FakeDB()
    practised(db, count=1)
    out = await PR.after_practice(db, "u1", in_set=False, got=2, first_solve=True, at=NOON)
    assert out["note"] is True and out["panel"] is False and out["streak"] == 1
    assert (await PR.after_practice(db, "u1", in_set=False, got=2, first_solve=True, at=NOON))["note"] is False
    db2 = FakeDB()
    practised(db2, count=2)  # a second activity today: no note
    assert (await PR.after_practice(db2, "u1", in_set=False, got=2, first_solve=True, at=NOON))["note"] is False
    db3 = FakeDB()
    practised(db3, count=1)  # a repeat earns nothing, so it is not today's first practice
    assert (await PR.after_practice(db3, "u1", in_set=False, got=0, first_solve=False, at=NOON))["note"] is False


async def test_share_buttons_only_on_a_first_solve():
    db = FakeDB()
    practised(db, count=4)
    assert (await PR.after_practice(db, "u1", in_set=False, got=2, first_solve=True, at=NOON))["firstSolve"] is True
    assert (await PR.after_practice(db, "u1", in_set=False, got=0, first_solve=False, at=NOON))["firstSolve"] is False


async def test_after_practice_never_raises():
    class Broken:
        def __getitem__(self, name):
            raise RuntimeError("database down")

    out = await PR.after_practice(Broken(), "u1", in_set=True, got=2, first_solve=True, at=NOON)
    assert out == {"panel": False, "note": False, "firstSolve": True, "streak": 0, "points": 0}


# ---------- private cards ----------


@pytest.mark.parametrize(
    "path",
    [
        "/me/practice/daily",
        "/me/practice/coding/two-sum",
        "/me/practice/sql/top_customers",
        "/me/practice/aptitude/percentages?q=apt-percentages-m12",
        "/me/practice/aptitude/essay",
        "/me/practice/mock",
        "/me/learn/data-analyst",
    ],
)
def test_cards_open_only_allowed_nm7_pages(path):
    assert S.route_ok(path)


@pytest.mark.parametrize(
    "path",
    [
        "https://nm7.si/me/practice/daily",
        "//evil.example/me/practice/daily",
        "javascript:alert(1)",
        "/s/abcd2345",  # never the public share page
        "/me/practice/daily?next=https://evil.example",
        "/me/practice/coding/../../admin",
        "/me/settings",
        "/me/practice/mock/report/65a1b2c3d4e5f60718293a4b",  # a mock report is the owner's own
        "/me/learn/data-analyst/../x",
        "/me/practice/daily\n",
        "",
        None,
        123,
    ],
)
def test_other_pages_and_outside_sites_are_refused(path):
    assert not S.route_ok(path)


def test_a_card_payload_is_small_and_has_no_public_link():
    c = S.card_payload("streak", action="12-day practice streak", route="/me/practice/daily", streak=12, points=40)
    assert c == {
        "kind": "streak",
        "action": "12-day practice streak",
        "route": "/me/practice/daily",
        "private": True,
        "streak": 12,
        "points": 40,
    }
    assert "code" not in c and "url" not in c and "image" not in c
    s = S.card_payload("score", action="Scored 7/10 in a Written English essay", route="/me/practice/aptitude/essay",
                       score=7, out_of=10)  # fmt: skip
    assert s["score"] == 7 and s["outOf"] == 10
    with pytest.raises(ValueError):
        S.card_payload("photo", action="x", route="/me/practice/daily")
    with pytest.raises(ValueError):
        S.card_payload("solved", action="Solved it", route="https://evil.example")
    with pytest.raises(ValueError):
        S.card_payload("solved", action="Solved it, see example.com", route="/me/practice/daily")
    with pytest.raises(ValueError):
        S.card_payload("streak", action="x" * 121, route="/me/practice/daily")
    with pytest.raises(ValueError):
        S.card_payload("streak", action="streak", route="/me/practice/daily", streak=-1)
    with pytest.raises(ValueError):
        S.card_payload("streak", action="streak", route="/me/practice/daily", streak="12")


def test_card_words():
    assert S.answer_text("percentages", "medium") == "Solved an aptitude question (Medium)"
    assert S.answer_text("pseudocode", "hard") == "Solved a pseudocode question (Hard)"
    assert S.answer_text("cloud", None) == "Solved a technical MCQ"
    assert S.essay_text(7) == "Scored 7/10 in a Written English essay"
    assert S.SEND_KINDS["daily"] == "streak" and S.SEND_KINDS["mock"] == "score" and S.SEND_KINDS["answer"] == "solved"


def test_only_accepted_friends_with_no_block_get_a_card():
    ok, skipped = S.card_recipients(
        "me", ["f1", "f2", "f1", "me", "pending", "blocked", "stranger", ""], {"f1", "f2", "blocked"}, {"blocked"}
    )
    assert ok == ["f1", "f2"]  # each once, never me
    assert skipped == ["pending", "blocked", "stranger"]  # a pending request gets nothing, and nothing is kept


def test_each_friend_counts_as_one_card():
    assert S.cards_fit(0, 20) and S.cards_fit(17, 3)
    assert not S.cards_fit(18, 3) and not S.cards_fit(0, 21) and not S.cards_fit(0, 0)


# ---------- the endpoint, on the stand-in database ----------


class CardColl:
    """The few collection calls send_cards makes: insert_many, update_many and the card counter's conditional upsert."""

    def __init__(self):
        self.docs: dict = {}

    async def insert_many(self, rows):
        await asyncio.sleep(0)
        for r in rows:
            self.docs[r["_id"]] = deepcopy(r)

    async def update_many(self, q, upd):
        for d in self.docs.values():
            if _match(d, q):
                d.update(upd.get("$set") or {})

    async def find_one(self, q, projection=None):
        await asyncio.sleep(0)
        return next((deepcopy(d) for d in self.docs.values() if _match(d, q)), None)

    async def find_one_and_update(self, q, upd, upsert=False, **_):
        from pymongo.errors import DuplicateKeyError

        await asyncio.sleep(0)
        below = (q.get("n") or {}).get("$lt")
        doc = self.docs.get(q["_id"])
        if doc is not None and below is not None and (doc.get("n") or 0) >= below:
            doc = None
        if doc is None:
            if q["_id"] in self.docs:
                raise DuplicateKeyError("E11000 duplicate key")
            doc = {"_id": q["_id"], **(upd.get("$setOnInsert") or {})}
            self.docs[q["_id"]] = doc
        for k, v in (upd.get("$inc") or {}).items():
            doc[k] = (doc.get(k) or 0) + v
        return deepcopy(doc)


class CardDB(FakeDB):
    def __getitem__(self, name):
        return self.colls.setdefault(name, CardColl())


@pytest.fixture
def send(monkeypatch):
    from app.core import rate_limit
    from app.social import friends as F
    from app.social import practice

    friends = {"f1", "f2", "f3", "blocked_by_me", "blocked_me"}

    async def nothing(*a, **k):
        return None

    async def blocks(db, uid):
        return {"blocked_by_me"}, {"blocked_me"}

    async def friend_ids(db, uid):
        return set(friends)

    async def users(db, ids):
        return {i: {"id": i, "name": i, "initials": "F"} for i in ids}

    async def record(db, uid, kind, item):
        card = S.card_payload("streak", action="5-day practice streak", route="/me/practice/daily", streak=5, points=9)
        return {"action": card["action"], "card": card}

    monkeypatch.setattr(rate_limit, "check", nothing)
    monkeypatch.setattr(rate_limit, "record", nothing)
    monkeypatch.setattr(F, "_blocks", blocks)
    monkeypatch.setattr(F, "friend_ids", friend_ids)
    monkeypatch.setattr(F, "_users", users)
    monkeypatch.setattr(practice, "card_record", record)
    db = CardDB()
    auth = SimpleNamespace(user=SimpleNamespace(id="me"))

    async def go(to, note=None):
        body = F.CardsIn(to=to, card={"kind": "streak"}, note=note)
        return await F.send_cards(body, auth, db)

    return go, db


async def test_in_app_sends_make_no_public_share(send):
    go, db = send
    out = await go(["f1", "f2"], note="Your turn tomorrow")
    assert out["sent"] == 2 and out["skipped"] == 0 and out["cardsLeftToday"] == S.CARDS_A_DAY - 2
    msgs = list(db[FRIEND_MESSAGES].docs.values())
    assert sorted(m["to"] for m in msgs) == ["f1", "f2"]
    assert all(m["kind"] == "card" and m["card"]["private"] and m["text"] == "Your turn tomorrow" for m in msgs)
    assert all("code" not in m["card"] and "url" not in m["card"] for m in msgs)
    assert db[SHARE_CARDS].docs == {}  # no share record, so no /s/ page
    assert all(d["last"] == "Sent a card" for d in db[FRIENDSHIPS].docs.values()) or not db[FRIENDSHIPS].docs


async def test_blocked_people_never_get_a_card(send):
    go, db = send
    out = await go(["f1", "blocked_by_me", "blocked_me", "pending"])
    assert out["sent"] == 1 and out["skipped"] == 3
    assert [m["to"] for m in db[FRIEND_MESSAGES].docs.values()] == ["f1"]
    with pytest.raises(ApiError) as e:
        await go(["blocked_me"])
    assert e.value.status == 404 and e.value.code == "not_friends"


async def test_each_recipient_counts_against_the_daily_limit(send):
    go, db = send
    t = datetime.now(UTC)
    db[SOCIAL_MARKS].docs[S.cards_key("me", t)] = {"_id": S.cards_key("me", t), "user_id": "me", "kind": "cards",
                                                   "n": 18}  # fmt: skip
    with pytest.raises(ApiError) as e:
        await go(["f1", "f2", "f3"])  # 3 more would be 21
    assert e.value.status == 429 and e.value.code == "card_limit" and "2 cards left" in e.value.message
    assert db[FRIEND_MESSAGES].docs == {}  # nothing sent at all
    out = await go(["f1", "f2"])
    assert out["sent"] == 2 and out["cardsLeftToday"] == 0
    assert db[SOCIAL_MARKS].docs[S.cards_key("me", t)]["n"] == S.CARDS_A_DAY


async def test_notes_are_checked_on_the_server(send):
    go, _ = send
    with pytest.raises(ApiError) as e:
        await go(["f1"], note="see nm7 dot com for more")
    assert e.value.code == "no_links"
    with pytest.raises(ApiError) as e:
        await go(["f1"], note="https://example.com")
    assert e.value.code == "no_links"
    with pytest.raises(ApiError) as e:
        await go(["f1"], note="a" * 201)
    assert e.value.code == "too_long"
    assert (await go(["f1"], note="   "))["sent"] == 1  # an empty note is just no note


def test_the_send_takes_only_friends_and_a_card_kind():
    from app.social import friends as F

    F.CardsIn(to=["f1"], card={"kind": "answer", "item": "apt-percentages-e1"})
    for bad in (
        {"to": [], "card": {"kind": "streak"}},
        {"to": [f"f{i}" for i in range(21)], "card": {"kind": "streak"}},  # more than a day's cards
        {"to": ["f1"], "card": {"kind": "photo"}},
        {"to": ["f1"], "card": {"kind": "streak", "url": "https://example.com"}},  # numbers and pages: server's own
        {"to": ["f1"], "card": {"kind": "streak", "streak": 900}},
        {"to": ["f1"], "card": {"kind": "streak"}, "share": "abcd2345"},  # never a public share card
    ):
        with pytest.raises(ValidationError):
            F.CardsIn(**bad)
