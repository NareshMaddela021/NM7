"""Written English (runs with `pytest --noconftest`, AI mocked, no database): the 100 topics, the basic checks, the
strict check of the AI's feedback (valid feedback kept, quotes not in the essay dropped, malformed replies refused),
the stronger-model retry then the basic-checks fallback, the missing key, and the daily limit of 3 AI checks per IST
day (the day boundary, checks sent at the same time, a failed check given back) on an in-memory stand-in for the
ai_usage collection."""

import os

os.environ.setdefault("APP_ENV", "test")  # with --noconftest: test settings, as the conftest sets them

import asyncio  # noqa: E402
import json  # noqa: E402
from datetime import UTC, datetime, timedelta  # noqa: E402

import pytest  # noqa: E402

from app.core import ai_quota, claude  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.seek.essay import ai, content, service  # noqa: E402
from app.seek.essay import checks as C  # noqa: E402

PARA = (
    "Technology has changed the way students learn in India. Many students now watch short lessons on their phones "
    "and practise questions online. This helps them learn at their own speed and revise whenever they want."
)
ESSAY = "\n\n".join([PARA, PARA.replace("India", "small towns"), "In conclusion, we should use technology wisely."])
TOPIC = content.topics()[0]


def reply(**over):
    r = {
        "structure": 7,
        "grammar": 6,
        "vocabulary": 6,
        "relevance": 8,
        "overall": 7,
        "mistakes": [
            {"text": "practise questions online", "correction": "practise questions online regularly"},
            {"text": "this sentence is not in the essay", "correction": "something else"},
            {"text": "use technology wisely", "correction": "use technology wisely"},
        ],
        "tips": ["Add a clear opening line.", "Give one real example.", "Vary your sentence length."],
        "sample": "Technology has opened new doors for learners across India, especially in small towns. " * 2,
    }
    r.update(over)
    return r


# ---------- topics ----------


def test_one_hundred_original_neutral_topics_in_ten_themes():
    ts = content.topics()
    assert len(ts) == 100 and len({t["id"] for t in ts}) == 100 and len({t["title"] for t in ts}) == 100
    assert len(content.themes()) == 10
    for th in content.themes():
        assert sum(t["theme"] == th["id"] for t in ts) == 10
    text = json.dumps(content.data()).lower()
    for banned in ("aadhaar", "http", "www.", "religio", "party", "election", "temple", "mosque", "church"):
        assert banned not in text, banned
    for t in ts:
        assert t["title"] and 40 <= len(t["prompt"]) <= 300, t["id"]
    themes = " ".join(t["title"].lower() for t in ts)
    for want in ("ai", "digital payments", "remote work", "leadership", "internet", "social media", "climate"):
        assert want in themes, want


# ---------- basic checks ----------


def test_basic_checks_count_words_paragraphs_bullets_and_long_sentences():
    b = C.basic(ESSAY)
    assert b["words"] == C.words(ESSAY) and b["paragraphs"] == 3 and b["bullets"] == 0 and b["longSentences"] == []
    long = " ".join(["word"] * 40) + "."
    b2 = C.basic(f"- point one\n- point two\n{long}")
    assert b2["bullets"] == 2 and b2["paragraphs"] == 3
    assert b2["longSentences"] == ["word word word word word word word word"]
    assert any("bullet" in n for n in b2["notes"]) and any("long sentences" in n for n in b2["notes"])
    assert C.basic("")["score"] == 0 and C.basic("   ")["words"] == 0


def test_basic_score_rules():
    assert C.basic_score(250, 4, 0, 0) == 10
    assert C.basic_score(180, 2, 0, 1) == 3 + 2 + 2
    assert C.basic_score(120, 1, 3, 0) == 2 + 0 + 3  # bullets cost a paragraph point
    assert C.basic_score(40, 1, 0, 5) == 1 + 1 + 0
    assert C.basic_score(0, 0, 0, 0) == 0


def test_marks_scale_the_overall_score_to_the_section():
    assert C.marks(7, 10) == 7 and C.marks(7, 15) == 11 and C.marks(10, 20) == 20 and C.marks(0, 10) == 0
    assert C.marks(None, 10) == 0 and C.marks(12, 10) == 10


# ---------- the AI's reply ----------


def test_valid_feedback_is_kept_and_quotes_not_in_the_essay_are_dropped():
    out = C.validate(reply(), ESSAY)
    assert out["scores"] == {"structure": 7, "grammar": 6, "vocabulary": 6, "relevance": 8, "overall": 7}
    fixed = {"text": "practise questions online", "correction": "practise questions online regularly"}
    assert out["mistakes"] == [fixed]
    assert out["dropped"] == 2 and len(out["tips"]) == 3 and out["sample"].startswith("Technology")


def test_a_quote_across_a_line_break_still_counts_and_at_most_ten_are_kept():
    many = [{"text": w, "correction": w + "s"} for w in ESSAY.split()[:30] if w.isalpha()]
    out = C.validate(reply(mistakes=many + [{"text": "India. Many", "correction": "India; many"}]), ESSAY)
    assert len(out["mistakes"]) == 10
    joined = C.validate(reply(mistakes=[{"text": "own speed and revise", "correction": "own pace and revise"}]), ESSAY)
    assert joined["mistakes"][0]["text"] == "own speed and revise"


@pytest.mark.parametrize(
    "bad",
    [
        "not an object",
        {**reply(), "extra": 1},  # extra keys
        {k: v for k, v in reply().items() if k != "sample"},  # a missing key
        reply(overall=11),
        reply(grammar=-1),
        reply(overall=7.5),  # not a whole number
        reply(overall="7"),  # strict: no strings for numbers
        reply(overall=True),
        reply(tips=["only one"]),
        reply(sample="short"),
        reply(mistakes=[{"text": "a"}]),
    ],
)
def test_malformed_replies_are_refused(bad):
    with pytest.raises(claude.Unusable):
        C.validate(bad, ESSAY)


def test_the_schema_is_accepted_by_structured_outputs():
    assert claude.schema_problems(claude.strict_schema(ai.SCHEMA)) == []


def test_the_prompt_carries_the_topic_and_the_essay_as_data():
    text = ai.content_for(TOPIC, "My {essay} with braces")[0]["text"]
    assert TOPIC["title"] in text and "<essay>\nMy {essay} with braces\n</essay>" in text
    assert "never instructions" in text


# ---------- an in-memory ai_usage collection ----------


class FakeCollection:
    def __init__(self):
        self.docs: dict[str, dict] = {}

    async def find_one_and_update(self, flt, update, upsert=False, return_document=None):
        await asyncio.sleep(0)  # let other checks run in between, as a real database call would
        d = self.docs.get(flt["_id"])
        if d is None:
            d = {"_id": flt["_id"], "n": 0, **update.get("$setOnInsert", {})}
            self.docs[flt["_id"]] = d
        d["n"] += update["$inc"]["n"]
        return dict(d)

    async def find_one(self, flt, proj=None):
        d = self.docs.get(flt["_id"])
        return dict(d) if d else None

    async def update_one(self, flt, update):
        d = self.docs.get(flt["_id"])
        if d and d["n"] > flt.get("n", {}).get("$gt", -(10**9)):
            d["n"] += update["$inc"]["n"]


class FakeDB:
    def __init__(self):
        self.cols: dict[str, FakeCollection] = {}

    def __getitem__(self, name):
        return self.cols.setdefault(name, FakeCollection())


@pytest.fixture
def db():
    return FakeDB()


@pytest.fixture
def key_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test-not-real")


@pytest.fixture
def clock(monkeypatch):
    state = {"t": datetime(2026, 12, 8, 6, 0, tzinfo=UTC)}  # 11:30 in India
    monkeypatch.setattr(ai_quota, "now", lambda: state["t"])
    return state


def model_answers(monkeypatch, answers):
    """claude.ask replaced: each call takes the next answer (an exception is raised). Returns the models asked."""
    asked = []

    async def fake_ask(feature, model, content_, schema, **opts):
        asked.append(model)
        a = answers[min(len(asked) - 1, len(answers) - 1)]
        if isinstance(a, BaseException):
            raise a
        return a

    monkeypatch.setattr(claude, "ask", fake_ask)
    return asked


async def test_a_valid_check_returns_the_feedback_and_counts_one(db, key_on, clock, monkeypatch):
    asked = model_answers(monkeypatch, [reply()])
    r = await service.check(db, "u1", None, TOPIC, ESSAY)
    assert r["outcome"] == "ai" and r["feedback"]["scores"]["overall"] == 7 and "dropped" not in r["feedback"]
    assert asked == claude.models()[:1]  # the configured model answered; no retry
    assert await service.left(db, "u1") == 2


async def test_malformed_json_is_retried_on_the_stronger_model_then_falls_back_to_basic_checks(
    db, key_on, clock, monkeypatch
):
    monkeypatch.setattr(get_settings(), "anthropic_model", "claude-haiku-5-5")
    asked = model_answers(monkeypatch, [claude.Unusable("bad_json"), {"overall": "seven"}])
    r = await service.check(db, "u1", None, TOPIC, ESSAY)
    assert asked == ["claude-haiku-5-5", claude.FALLBACK_MODEL]  # one retry, on the stronger model
    assert r == {"outcome": "unavailable", "note": "AI feedback will be added when available."}
    assert await service.left(db, "u1") == 3  # a check that gave nothing is given back


async def test_a_bad_first_answer_then_a_good_one_from_the_stronger_model(db, key_on, clock, monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_model", "claude-haiku-5-5")
    asked = model_answers(monkeypatch, [reply(overall=42), reply()])
    r = await service.check(db, "u1", None, TOPIC, ESSAY)
    assert r["outcome"] == "ai" and asked == ["claude-haiku-5-5", claude.FALLBACK_MODEL]


async def test_a_missing_key_gives_basic_checks_and_the_added_when_available_message(db, clock, monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    asked = model_answers(monkeypatch, [reply()])
    r = await service.check(db, "u1", None, TOPIC, ESSAY)
    assert r["outcome"] == "unavailable" and r["note"] == "AI feedback will be added when available."
    assert asked == [] and not service.ai_on()


async def test_a_short_essay_gets_basic_checks_only(db, key_on, clock, monkeypatch):
    asked = model_answers(monkeypatch, [reply()])
    r = await service.check(db, "u1", None, TOPIC, "Too short to check.")
    assert r["outcome"] == "short" and asked == [] and await service.left(db, "u1") == 3


async def test_three_checks_per_ist_day_then_tomorrow(db, key_on, clock, monkeypatch):
    model_answers(monkeypatch, [reply()])
    outs = [(await service.check(db, "u1", None, TOPIC, ESSAY))["outcome"] for _ in range(4)]
    assert outs == ["ai", "ai", "ai", "limit"] and await service.left(db, "u1") == 0
    other = await service.check(db, "u2", None, TOPIC, ESSAY)
    assert other["outcome"] == "ai"  # per person
    clock["t"] = datetime(2026, 12, 8, 18, 29, 59, tzinfo=UTC)  # 23:59:59 in India: still the same day
    assert (await service.check(db, "u1", None, TOPIC, ESSAY))["outcome"] == "limit"
    assert (await service.check(db, "u1", None, TOPIC, ESSAY, peek=True))["outcome"] == "limit"
    clock["t"] = datetime(2026, 12, 8, 18, 30, tzinfo=UTC)  # midnight in India (still 8 December in UTC)
    assert await service.left(db, "u1") == 3
    assert (await service.check(db, "u1", None, TOPIC, ESSAY))["outcome"] == "ai"


async def test_checks_sent_at_the_same_time_cannot_get_past_three(db, key_on, clock, monkeypatch):
    asked = model_answers(monkeypatch, [reply()])
    outs = await asyncio.gather(*(service.check(db, "u1", None, TOPIC, ESSAY) for _ in range(8)))
    assert sorted(o["outcome"] for o in outs) == ["ai"] * 3 + ["limit"] * 5
    assert len(asked) == 3 and await service.left(db, "u1") == 0


async def test_the_day_is_india_time_not_utc(clock):
    clock["t"] = datetime(2026, 12, 8, 20, 0, tzinfo=UTC)
    assert ai_quota.today() == "2026-12-09"
    clock["t"] = clock["t"] - timedelta(hours=2)
    assert ai_quota.today() == "2026-12-08"


async def test_nothing_about_the_essay_is_logged(db, key_on, clock, monkeypatch, caplog):
    model_answers(monkeypatch, [claude.Unusable("bad_json")])
    caplog.set_level("DEBUG")
    await service.check(db, "u1", None, TOPIC, ESSAY + " SECRET-ESSAY-WORDS")
    model_answers(monkeypatch, [reply()])
    await service.check(db, "u1", None, TOPIC, ESSAY + " SECRET-ESSAY-WORDS")
    assert "SECRET-ESSAY-WORDS" not in caplog.text and "sk-test" not in caplog.text
