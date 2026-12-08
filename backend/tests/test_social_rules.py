"""Share cards and friends with no database (runs with `pytest --noconftest`): the card image (both sizes, all themes,
never code or answers, the college only when ticked, an uploaded photo's EXIF removed), notes (links refused,
including bare domains and disguises; at most 200 characters), the 20 cards a day limit and its IST day boundary,
milestones offered once, the friend streak and the friendship rules (both accept, a challenge link, block). The few
database calls run on the in-memory stand-in tests/points_fakedb.py. Fake people and data only."""

import os

os.environ.setdefault("APP_ENV", "test")  # with --noconftest: test settings, as the conftest sets them

import asyncio  # noqa: E402
import base64  # noqa: E402
import io  # noqa: E402
from copy import deepcopy  # noqa: E402
from dataclasses import fields  # noqa: E402
from datetime import UTC, datetime, timedelta  # noqa: E402

import pytest  # noqa: E402
from PIL import Image  # noqa: E402
from pydantic import ValidationError  # noqa: E402
from pymongo.errors import DuplicateKeyError  # noqa: E402

from app.core.db import SOCIAL_MARKS  # noqa: E402
from app.me.photo import clean_photo  # noqa: E402
from app.seek import points_rules as P  # noqa: E402
from app.social import card as C  # noqa: E402
from app.social import friends as F  # noqa: E402
from app.social import rules as S  # noqa: E402
from app.social import shares as SH  # noqa: E402
from tests.points_fakedb import Coll, FakeDB, _get, _match, _set  # noqa: E402

GRID = [[(w + d) % 5 for d in range(7)] for w in range(12)]
GRID[-1][4:] = [-1, -1, -1]
CODE_TEXT = "def two_sum(nums, target):"


def data(**kw) -> C.CardData:
    base = dict(name="Asha Rao", initials="AR", streak=12, action="Solved Two Sum (Medium) in 6 min", grid=GRID,
                total=1240, link="nm7.si/s/abcd2345", url="https://nm7.si/s/abcd2345?ref=ASHA2345")  # fmt: skip
    return C.CardData(**{**base, **kw})


def size_of(png: bytes) -> tuple[int, int]:
    return Image.open(io.BytesIO(png)).size


# ---------- the card ----------


@pytest.mark.parametrize("theme", S.THEMES)
def test_card_sizes_square_and_tall_for_every_theme(theme):
    assert size_of(C.render(data(theme=theme), "square")) == (1080, 1080)
    assert size_of(C.render(data(theme=theme), "tall")) == (1080, 1920)


def test_card_never_holds_code_or_answers():
    # the card's data has no field for code, answers or tests, so nothing like that can reach the image
    names = {f.name for f in fields(C.CardData)}
    assert names == {
        "name",
        "initials",
        "streak",
        "action",
        "grid",
        "total",
        "link",
        "url",
        "theme",
        "college",
        "photo",
    }
    assert not any(x in names for x in ("code", "answer", "answers", "tests", "solution"))
    # making a card refuses any other field from the browser
    with pytest.raises(ValidationError):
        SH.ShareIn(kind="solve", item="basics-e1", code=CODE_TEXT)
    with pytest.raises(ValidationError):
        SH.ShareIn(kind="solve", item="basics-e1", answer="42")
    # a stored share with stray fields still draws only the allowed ones
    doc = {"_id": "abcd2345", "user_id": "u1", "name": "Asha Rao", "action": "Solved a coding problem (Easy)",
           "theme": "night", "stats": {"streak": 3, "total": 40}, "grid": GRID, "ref": "ASHA2345",
           "code": CODE_TEXT, "answers": ["42"]}  # fmt: skip
    texts = " ".join(C.texts(SH.card_data(doc, None)))
    assert CODE_TEXT not in texts and "42" not in texts.replace("40 points", "")
    assert size_of(C.render(SH.card_data(doc, None), "square")) == (1080, 1080)


def test_card_shows_the_college_only_when_ticked():
    assert "Sri Venkateswara College" not in C.texts(data())
    assert "Sri Venkateswara College" in C.texts(data(college="Sri Venkateswara College"))
    plain, with_college = C.render(data()), C.render(data(college="Sri Venkateswara College"))
    assert plain != with_college
    # the share keeps the college only when "Show my college" was ticked (off by default)
    assert SH.ShareIn(kind="streak").show_college is False


def test_card_shows_everything_the_plan_lists():
    t = C.texts(data(college="JNTU"))
    for want in ("nm7", "Asha Rao", "JNTU", "12-day streak", "Solved Two Sum (Medium) in 6 min", "Last 12 weeks",
                 "1,240 points", "nm7.si/s/abcd2345"):  # fmt: skip
        assert want in t
    assert "AR" in t  # no photo: the initials


def jpeg_with_exif() -> str:
    img = Image.new("RGB", (640, 480), (200, 120, 60))
    exif = Image.Exif()
    exif[0x010F] = "FakeCam"  # Make
    exif[0x0110] = "Model 1"  # Model
    exif[0x0132] = "2026:12:01 10:00:00"  # DateTime
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif.tobytes())
    assert Image.open(io.BytesIO(buf.getvalue())).getexif().get(0x010F) == "FakeCam"
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def test_photo_for_one_card_has_its_exif_removed():
    clean = clean_photo(jpeg_with_exif())
    img = Image.open(io.BytesIO(clean))
    assert img.format == "WEBP" and img.size == (400, 400)
    assert not dict(img.getexif()) and "exif" not in img.info and b"FakeCam" not in clean
    png = C.render(data(photo=clean), "tall")
    assert size_of(png) == (1080, 1920)
    assert "AR" not in C.texts(data(photo=clean))  # the photo instead of the initials


def test_a_broken_photo_falls_back_to_the_initials():
    assert size_of(C.render(data(photo=b"not an image"))) == (1080, 1080)


# ---------- what the card says ----------


def test_action_texts():
    t0 = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
    assert S.minutes(t0, t0 + timedelta(minutes=6, seconds=10)) == 6
    assert S.minutes(t0, t0 + timedelta(hours=5)) is None and S.minutes(None, t0) is None
    assert S.solve_text("Two Sum", "coding", "medium", 6) == "Solved Two Sum (Medium) in 6 min"
    assert S.solve_text(None, "sql", "hard", None) == "Solved an SQL problem (Hard)"
    assert S.mock_text("General campus test", 81.6) == "Scored 82% in the General campus test mock test"
    assert S.streak_text(7) == "7-day practice streak"
    assert S.milestone_text("best_mock:88") == "New best mock test score: 88%"
    assert S.milestone_text("top10") == "Top 10 in my college this week"
    assert S.milestone_text("top10", "JNTU") == "Top 10 in JNTU this week"
    assert S.initials("asha rao") == "AR" and S.initials("") == "N"


def test_problem_titles_from_the_browser_are_checked():
    assert S.clean_title("  Top score of the   series ") == "Top score of the series"
    for bad in ("Visit example.com", "https://x.y", "x" * 61, "<script>", "a‮b", ""):
        assert S.clean_title(bad) is None


# ---------- notes ----------


@pytest.mark.parametrize(
    "text",
    [
        "see https://example.com",
        "http://x",
        "ftp://files",
        "www.example.com",
        "www . example . com",
        "go to example.com now",
        "bit.ly/abc",
        "nm7.si",
        "EXAMPLE.CO.IN",
        "mail me at friend@example.in",
        "10.0.0.1",
        "example dot com",
        "example[.]com",
        "example(dot)in",
        "ｅｘａｍｐｌｅ．ｃｏｍ",
        "hello。com",
        "javascript://alert",
    ],
)
def test_notes_with_links_are_refused(text):
    assert S.has_link(text)
    with pytest.raises(S.NoteError) as e:
        S.clean_note(text)
    assert e.value.code == "no_links"


@pytest.mark.parametrize(
    "text",
    ["Well done! Keep going.", "I solved it. Great work", "3.5 hours today", "e.g. this one", "Score 6.5/10",
     "See you at 9 a.m. tomorrow", "Ph.D level stuff"],
)  # fmt: skip
def test_ordinary_notes_pass(text):
    assert not S.has_link(text)
    assert S.clean_note(text) == text


def test_notes_are_200_characters_or_less():
    assert S.NOTE_MAX == 200
    assert S.clean_note("a" * 200) == "a" * 200
    assert S.clean_note("  " + "b" * 200 + "  ") == "b" * 200  # the spaces around don't count
    with pytest.raises(S.NoteError) as e:
        S.clean_note("a" * 201)
    assert e.value.code == "too_long"
    with pytest.raises(S.NoteError) as e:
        S.clean_note("   ")
    assert e.value.code == "empty"
    assert S.clean_note("hi\x00\x07 there") == "hi there"  # control characters go


def test_messages_take_only_the_four_kinds_and_no_files():
    F.MessageIn(kind="note", text="hi")
    F.MessageIn(kind="reaction", reaction="clap")
    for bad in ({"kind": "photo"}, {"kind": "file"}, {"kind": "note", "text": "hi", "file": "data:image/png;base64,AA"},
                {"kind": "note", "image": "x"}, {"kind": "reaction", "reaction": "heart"}):  # fmt: skip
        with pytest.raises(ValidationError):
            F.MessageIn(**bad)


# ---------- 20 cards a day (IST) ----------


class CounterColl(Coll):
    """Coll with the find_one_and_update the card counter uses (a conditional upsert, like MongoDB's)."""

    async def find_one_and_update(self, q: dict, upd: dict, upsert: bool = False, **_):
        await asyncio.sleep(0)
        below = (q.get("n") or {}).get("$lt")
        rest = {k: v for k, v in q.items() if k != "n"}
        doc = next(
            (d for d in self.docs.values() if _match(d, rest) and (below is None or (d.get("n") or 0) < below)), None
        )
        if doc is None:
            if not upsert:
                return None
            if q["_id"] in self.docs:
                raise DuplicateKeyError("E11000 duplicate key")
            doc = {"_id": q["_id"]}
            for k, v in (upd.get("$setOnInsert") or {}).items():
                _set(doc, k, v)
            self.docs[doc["_id"]] = doc
        for k, v in (upd.get("$inc") or {}).items():
            _set(doc, k, (_get(doc, k) or 0) + v)
        return deepcopy(doc)


class CounterDB(FakeDB):
    def __getitem__(self, name: str):
        return self.colls.setdefault(name, CounterColl())


def test_card_day_is_the_ist_day():
    before = datetime(2026, 12, 8, 18, 29, 59, tzinfo=UTC)  # 23:59:59 IST, 8 Dec
    after = datetime(2026, 12, 8, 18, 30, 0, tzinfo=UTC)  # 00:00 IST, 9 Dec
    assert S.cards_key("u1", before) == "u1:cards:2026-12-08"
    assert S.cards_key("u1", after) == "u1:cards:2026-12-09"
    assert S.under_card_limit(19) and not S.under_card_limit(20)


async def test_twenty_cards_a_day_then_refused_until_midnight_ist():
    db = CounterDB()
    late = datetime(2026, 12, 8, 18, 0, tzinfo=UTC)  # 23:30 IST
    await asyncio.gather(*(F._take_card(db, "u1", late) for _ in range(S.CARDS_A_DAY)))  # at the same time too
    with pytest.raises(Exception) as e:
        await F._take_card(db, "u1", late + timedelta(minutes=29))  # 23:59 IST: still the same day
    assert getattr(e.value, "status", None) == 429 and e.value.code == "card_limit"
    assert db[SOCIAL_MARKS].docs["u1:cards:2026-12-08"]["n"] == S.CARDS_A_DAY
    await F._take_card(db, "u1", late + timedelta(minutes=30))  # 00:00 IST: a new day
    assert db[SOCIAL_MARKS].docs["u1:cards:2026-12-09"]["n"] == 1
    await F._take_card(db, "u2", late)  # another person has their own count
    assert db[SOCIAL_MARKS].docs["u2:cards:2026-12-08"]["n"] == 1


# ---------- milestones ----------


async def test_milestones_fire_once_each():
    db = FakeDB()
    assert await SH.mark(db, "u1", "streak7") is True
    assert await SH.mark(db, "u1", "streak7") is False  # a second time: nothing
    assert await SH.mark(db, "u2", "streak7") is True  # someone else's own
    assert await SH.mark(db, "u1", "streak30") is True
    keys = sorted(d["key"] for d in db[SOCIAL_MARKS].docs.values() if d["user_id"] == "u1")
    assert keys == ["streak30", "streak7"]


def test_milestone_rules():
    assert S.streak_milestones(6) == []
    assert S.streak_milestones(7) == ["streak7"]
    assert S.streak_milestones(45) == ["streak7", "streak30"]
    assert S.streak_milestones(100) == ["streak7", "streak30", "streak100"]
    assert not S.is_new_best(70, [])  # the first test is not a "new best"
    assert S.is_new_best(71, [70, 40]) and not S.is_new_best(70, [70]) and not S.is_new_best(None, [10])
    week = {f"u{i}": i for i in range(1, 31)}  # u30 has the most points
    assert S.in_top10(week["u21"], week, 20) and not S.in_top10(week["u20"], week, 20)
    assert not S.in_top10(30, {"a": 30, "b": 1}, 20)  # too few members to rank
    assert not S.in_top10(0, week, 20)  # no points of one's own this week


# ---------- friend streak ----------


def test_friend_streak_counts_days_both_practised():
    today = "2026-12-08"
    mine = {P.shift(today, -i) for i in range(10)}  # me: the last 10 days
    theirs = {P.shift(today, -i) for i in (0, 1, 2, 4, 5)}  # them: missed 3 days ago
    assert S.friend_streak(mine, theirs, today) == 3
    assert S.friend_streak(mine, theirs - {today}, today) == 2  # today not done yet by them: still counts to yesterday
    assert S.friend_streak(mine, set(), today) == 0
    assert S.friend_streak(set(), mine, today) == 0


# ---------- friendships ----------


def test_a_friendship_needs_both_to_accept():
    assert S.pair_id("b", "a") == S.pair_id("a", "b") == "a|b"
    with pytest.raises(ValueError):
        S.pair_id("a", "a")
    step = S.request_step(None, "a", blocked=False)
    assert step == {"status": "pending", "requested_by": "a"}
    f = {"_id": "a|b", **step}
    assert S.request_step(f, "a", blocked=False)["status"] == "pending"  # asking again is still waiting
    assert not S.can_message(f, blocked=False)  # pending: no messages yet
    with pytest.raises(S.FriendError) as e:
        S.accept_step(f, "a", blocked=False)  # the asker can't accept their own request
    assert e.value.code == "waiting"
    assert S.accept_step(f, "b", blocked=False)["status"] == "accepted"
    assert S.request_step(f, "b", blocked=False)["status"] == "accepted"  # asking back = both said yes
    assert S.can_message({**f, "status": "accepted"}, blocked=False)
    with pytest.raises(S.FriendError):
        S.accept_step(None, "b", blocked=False)


def test_a_challenge_link_is_both_yeses():
    assert S.challenge_step(None, "maker", blocked=False) == {"status": "accepted", "requested_by": "maker"}
    with pytest.raises(S.FriendError):
        S.challenge_step(None, "maker", blocked=True)


def test_a_block_stops_everything():
    accepted = {"_id": "a|b", "status": "accepted", "requested_by": "a"}
    assert not S.can_message(accepted, blocked=True)
    for step in (S.request_step, S.accept_step):
        with pytest.raises(S.FriendError) as e:
            step(None, "a", blocked=True)
        assert e.value.status == 404
    assert S.other("a|b", "a") == "b" and S.other("a|b", "b") == "a"


def test_share_codes_and_links():
    code = S.new_code()
    assert S.CODE_RE.match(code) and len(code) == 8
    assert not S.CODE_RE.match("ABCD2345") and not S.CODE_RE.match("abcd23450")
    ln = SH.links(code, "ASHA2345")
    assert ln["url"].endswith(f"/s/{code}?ref=ASHA2345") and ln["square"] == f"/s/{code}/square.png"
    assert SH.problem_path({"kind": "sql", "id": "sql-select-e1"}) == "/me/practice/sql/sql-select-e1"
    assert SH.problem_path(None) is None


def test_nudges_wait_out_the_quiet_hours():
    assert F.quiet(datetime(2026, 12, 8, 16, 0, tzinfo=UTC))  # 21:30 IST
    assert F.quiet(datetime(2026, 12, 8, 2, 0, tzinfo=UTC))  # 07:30 IST
    assert not F.quiet(datetime(2026, 12, 8, 6, 0, tzinfo=UTC))  # 11:30 IST
    tok = F.unsub_token("u-fake-1")
    assert F.unsub_user(tok) == "u-fake-1" and F.unsub_user(tok[:-1] + "x") is None
    msg = F.nudge_email({"_id": "u-fake-1", "email": "asha@example.com", "name": "Asha Rao"}, 2)
    assert "2 new messages" in msg.subject and "k=friends" in msg.text
