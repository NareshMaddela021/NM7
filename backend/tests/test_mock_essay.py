"""Mock company tests, the essay section (runs with `pytest --noconftest`, AI mocked, an in-memory stand-in for the two
collections it touches): the Infosys- and Wipro-style essay sections are on (one essay, 20 minutes) and no longer
"Not included yet", the topic comes from the Written English topics, the text autosaves until the check starts, the
score is the AI's overall score scaled to the section's marks, over the daily limit the essay is scored by the basic
checks and its AI feedback is queued (and added later without changing the score), and the report carries the
feedback. Only one request checks an essay at a time."""

import os

os.environ.setdefault("APP_ENV", "test")  # with --noconftest: test settings, as the conftest sets them

import asyncio  # noqa: E402
import copy  # noqa: E402
import random  # noqa: E402
from datetime import UTC, datetime, timedelta  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402
from bson import ObjectId  # noqa: E402

from app.core import ai_quota  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.seek.essay import checks as C  # noqa: E402
from app.seek.essay import content  # noqa: E402
from app.seek.essay import service as essay_service  # noqa: E402
from app.seek.mock import engine as E  # noqa: E402
from app.seek.mock import router as mock_router  # noqa: E402
from tests.test_essay_checks import ESSAY, model_answers, reply  # noqa: E402

T0 = datetime(2026, 12, 8, 4, 0, tzinfo=UTC)


def fresh(test_id: str, seed: int = 7) -> dict:
    a = E.new_attempt(test_id, "u-test-1", T0, random.Random(seed))
    a["_id"] = "a1"
    return a


def essay_index(a: dict) -> int:
    return next(i for i, s in enumerate(a["sections"]) if s["kind"] == "essay")


def finished_with_essay(test_id: str = "wipro", text: str = ESSAY) -> dict:
    a = fresh(test_id)
    i = essay_index(a)
    E.submit_section(a, a["current"], T0 + timedelta(minutes=1))  # the sections before the essay
    while a["current"] < i:
        E.submit_section(a, a["current"], T0 + timedelta(minutes=2))
    E.save_essay(a, i, text, T0 + timedelta(minutes=3))
    E.submit_test(a, T0 + timedelta(minutes=4))
    return a


# ---------- the catalog and the attempt ----------


def test_infosys_and_wipro_have_an_essay_section_switched_on():
    assert E.check_catalog() == []
    for tid in ("infosys", "wipro"):
        v = E.test_view(E.catalog()[tid])
        ess = [s for s in v["sections"] if s["kind"] == "essay"]
        assert [(s["name"], s["count"], s["seconds"]) for s in ess] == [("Essay", 1, 20 * 60)]
        assert "Essay" not in v["notIncluded"]
        assert E.catalog()[tid]["sections"][-1 if tid == "infosys" else 1]["id"] == "essay"
    assert E.shortfalls({"kind": "essay"}) == []


def test_without_topics_the_essay_section_waits(monkeypatch):
    monkeypatch.setattr(content, "topics", lambda: [])
    v = E.test_view(E.catalog()["wipro"])
    assert "Essay" in v["notIncluded"] and all(s["kind"] != "essay" for s in v["sections"])


def test_the_essay_section_has_a_topic_and_saves_its_text():
    a = fresh("wipro")
    i = essay_index(a)
    es = a["sections"][i]["essay"]
    assert content.topic_by_id(es["topic"]) and es["state"] == "pending" and a["sections"][i]["marks"] == 10
    E.submit_section(a, 0, T0 + timedelta(minutes=5))
    v = E.running_view(a, T0 + timedelta(minutes=5))
    assert v["section"]["kind"] == "essay" and v["section"]["essay"]["topic"]["title"]
    assert v["section"]["essay"]["minutes"] == 20 and "feedback" not in v["section"]["essay"]
    assert v["sections"][i]["count"] == 1
    saved = E.save_essay(a, i, "Line one.\r\nLine two.", T0 + timedelta(minutes=6))
    assert saved["text"] == "Line one.\nLine two." and saved["words"] == 4
    with pytest.raises(E.MockError):
        E.save_essay(a, 0, "x", T0 + timedelta(minutes=6))  # not the essay section (and already over)
    with pytest.raises(E.MockError) as e:
        E.save_answer(a, i, "q", {"choice": 1}, T0 + timedelta(minutes=6))
    assert e.value.code == "bad_section"


def test_text_is_refused_once_the_check_started():
    a = finished_with_essay()
    i = essay_index(a)
    a["sections"][i]["essay"]["state"] = "checking"
    a["sections"][i]["ended_by"] = "time"
    with pytest.raises(E.MockError) as e:
        E.save_essay(a, i, "more", a["sections"][i]["ended_at"])
    assert e.value.code == "time_up"


# ---------- the score ----------


def test_before_the_check_the_basic_score_counts_then_the_ai_score_scaled():
    a = finished_with_essay()
    i = essay_index(a)
    basic = C.basic(ESSAY)["score"]
    assert E.section_score(a["sections"][i])["score"] == basic and E.section_score(a["sections"][i])["max"] == 10
    fb = C.validate(reply(overall=8), ESSAY)
    E.set_essay_check(a, i, "ai", fb, "", T0 + timedelta(minutes=5))
    sc = E.section_score(a["sections"][i])
    assert sc["score"] == 8 and sc["max"] == 10 and sc["answered"] == 1 and sc["skipped"] == 0
    assert a["summary"] == E.summary(a)


def test_the_score_scales_to_the_section_marks():
    a = finished_with_essay()
    i = essay_index(a)
    a["sections"][i]["marks"] = 15
    E.set_essay_check(a, i, "ai", C.validate(reply(overall=7), ESSAY), "", T0)
    assert E.section_score(a["sections"][i])["score"] == 11 and E.section_score(a["sections"][i])["max"] == 15


def test_an_empty_essay_scores_zero():
    a = finished_with_essay(text="")
    i = essay_index(a)
    E.set_essay_check(a, i, "short", None, essay_service.SHORT, T0)
    sc = E.section_score(a["sections"][i])
    assert sc["score"] == 0 and sc["skipped"] == 1 and a["sections"][i]["essay"]["state"] == "basic"


def test_over_the_limit_the_basic_score_stays_and_the_feedback_is_queued_then_added():
    a = finished_with_essay()
    i = essay_index(a)
    E.set_essay_check(a, i, "limit", None, essay_service.LIMIT, T0)
    es = a["sections"][i]["essay"]
    basic = C.basic(ESSAY)["score"]
    assert es["state"] == "queued" and es["score10"] == basic and es["scored_by"] == "basic"
    before = E.section_score(a["sections"][i])["score"]
    E.set_essay_check(a, i, "ai", C.validate(reply(overall=9), ESSAY), "", T0 + timedelta(days=1))
    assert es["state"] == "checked" and es["feedback"]["scores"]["overall"] == 9
    assert E.section_score(a["sections"][i])["score"] == before  # scored by the basic checks; the feedback is added


def test_the_report_shows_the_essay_and_its_feedback():
    a = finished_with_essay()
    i = essay_index(a)
    E.set_essay_check(a, i, "ai", C.validate(reply(), ESSAY), "", T0)
    r = E.report_view(a)
    row = r["sections"][i]
    assert row["kind"] == "essay" and row["score"] == 7 and row["max"] == 10
    ev = row["essay"]
    assert ev["text"] == ESSAY and ev["state"] == "checked" and ev["scoredBy"] == "ai" and ev["marks"] == 10
    assert ev["feedback"]["mistakes"][0]["text"] == "practise questions online" and len(ev["feedback"]["tips"]) == 3
    assert ev["basic"]["paragraphs"] == 3 and ev["topic"]["title"]
    assert all(t["kind"] != "essay" for t in r["topics"])


# ---------- the router's check, with an in-memory collection ----------


def _get(doc, path):
    for k in path.split("."):
        if isinstance(doc, list):
            doc = doc[int(k)]
        elif isinstance(doc, dict):
            doc = doc.get(k)
        else:
            return None
    return doc


def _set(doc, path, value):
    keys = path.split(".")
    for k in keys[:-1]:
        doc = doc[int(k)] if isinstance(doc, list) else doc.setdefault(k, {})
    if isinstance(doc, list):
        doc[int(keys[-1])] = value
    else:
        doc[keys[-1]] = value


def _match(doc, flt):
    for k, want in flt.items():
        if k == "$or":
            if not any(_match(doc, f) for f in want):
                return False
            continue
        got = _get(doc, k)
        if isinstance(want, dict):
            for op, v in want.items():
                if op == "$in":
                    ok = got in v
                elif op == "$lt":
                    ok = got is not None and got < v
                else:  # $gt
                    ok = got is not None and got > v
                if not ok:
                    return False
        elif got != want:
            return False
    return True


class Col:
    def __init__(self):
        self.docs: list[dict] = []

    async def find_one(self, flt, proj=None):
        await asyncio.sleep(0)
        d = next((d for d in self.docs if _match(d, flt)), None)
        return copy.deepcopy(d)

    async def update_one(self, flt, update):
        await asyncio.sleep(0)
        d = next((d for d in self.docs if _match(d, flt)), None)
        if d is None:
            return SimpleNamespace(matched_count=0, modified_count=0)
        for k, v in update.get("$set", {}).items():
            _set(d, k, copy.deepcopy(v))
        for k, v in update.get("$inc", {}).items():
            _set(d, k, (_get(d, k) or 0) + v)
        return SimpleNamespace(matched_count=1, modified_count=1)

    async def find_one_and_update(self, flt, update, upsert=False, return_document=None):
        await asyncio.sleep(0)
        d = next((d for d in self.docs if _match(d, flt)), None)
        if d is None:
            d = {**flt, **update.get("$setOnInsert", {})}
            self.docs.append(d)
        for k, v in update.get("$inc", {}).items():
            d[k] = d.get(k, 0) + v
        return copy.deepcopy(d)


class DB:
    def __init__(self):
        self.cols: dict[str, Col] = {}

    def __getitem__(self, name):
        return self.cols.setdefault(name, Col())


@pytest.fixture
def db():
    return DB()


@pytest.fixture
def key_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-test-not-real")


@pytest.fixture
def clock(monkeypatch):
    state = {"t": T0 + timedelta(minutes=10)}
    monkeypatch.setattr(mock_router, "now", lambda: state["t"])
    monkeypatch.setattr(ai_quota, "now", lambda: state["t"])
    return state


async def stored(db, a) -> dict:
    a["user_id"], a["_id"] = "u-test-1", ObjectId()
    db[mock_router.MOCK_ATTEMPTS].docs.append(copy.deepcopy(a))
    return a


async def test_the_report_check_scores_the_essay_with_the_ai(db, key_on, clock, monkeypatch):
    asked = model_answers(monkeypatch, [reply(overall=6)])
    a = await stored(db, finished_with_essay())
    i = essay_index(a)
    out = await mock_router.essay_followup(db, "u-test-1", None, a)
    es = out["sections"][i]["essay"]
    assert len(asked) == 1 and es["state"] == "checked" and es["score10"] == 6 and es["scored_by"] == "ai"
    assert E.report_view(out)["sections"][i]["score"] == 6 and out["rev"] >= 2
    assert out["summary"] == E.summary(out)
    again = await mock_router.essay_followup(db, "u-test-1", None, out)
    assert len(asked) == 1 and again["sections"][i]["essay"] == es  # checked once
    assert await essay_service.left(db, "u-test-1") == 2


async def test_over_the_limit_a_mock_essay_gets_basic_checks_and_its_feedback_is_queued(db, key_on, clock, monkeypatch):
    asked = model_answers(monkeypatch, [reply(overall=9)])
    for _ in range(3):  # today's 3 checks are used on practice essays
        await ai_quota.take(db, "essay", "u-test-1")
    a = await stored(db, finished_with_essay())
    i = essay_index(a)
    out = await mock_router.essay_followup(db, "u-test-1", None, a)
    es = out["sections"][i]["essay"]
    basic = C.basic(ESSAY)["score"]
    assert asked == [] and es["state"] == "queued" and es["score10"] == basic and es["note"] == essay_service.LIMIT
    assert E.report_view(out)["sections"][i]["score"] == basic
    # opening the report again the same day: still queued, nothing counted as refused again
    out = await mock_router.essay_followup(db, "u-test-1", None, out)
    assert asked == [] and out["sections"][i]["essay"]["state"] == "queued"
    # the next IST day: the queued feedback is added, the score stays the basic one
    clock["t"] = clock["t"] + timedelta(days=1)
    out = await mock_router.essay_followup(db, "u-test-1", None, out)
    es = out["sections"][i]["essay"]
    assert len(asked) == 1 and es["state"] == "checked" and es["feedback"]["scores"]["overall"] == 9
    assert es["score10"] == basic and E.report_view(out)["sections"][i]["essay"]["scoredBy"] == "basic"


async def test_ai_unavailable_scores_by_basic_checks_and_says_it_comes_later(db, clock, monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    a = await stored(db, finished_with_essay())
    i = essay_index(a)
    out = await mock_router.essay_followup(db, "u-test-1", None, a)
    es = out["sections"][i]["essay"]
    assert es["state"] == "queued" and es["note"] == "AI feedback will be added when available."
    assert E.report_view(out)["sections"][i]["essay"]["note"] == "AI feedback will be added when available."


async def test_two_report_requests_at_once_check_the_essay_once(db, key_on, clock, monkeypatch):
    asked = model_answers(monkeypatch, [reply()])
    a = await stored(db, finished_with_essay())
    i = essay_index(a)
    outs = await asyncio.gather(*(mock_router.essay_followup(db, "u-test-1", None, copy.deepcopy(a)) for _ in range(4)))
    assert len(asked) == 1 and await essay_service.left(db, "u-test-1") == 2
    final = await db[mock_router.MOCK_ATTEMPTS].find_one({"_id": a["_id"]})
    assert final["sections"][i]["essay"]["state"] == "checked"
    assert any(o["sections"][i]["essay"]["state"] in ("checked", "checking") for o in outs)


def test_only_finished_attempts_with_an_unchecked_essay_are_due():
    a = fresh("wipro")
    assert mock_router.essays_due(a, T0) == []
    a = finished_with_essay()
    i = essay_index(a)
    assert mock_router.essays_due(a, T0) == [i]
    a["sections"][i]["essay"].update(state="checking", checking_at=T0)
    assert mock_router.essays_due(a, T0 + timedelta(minutes=1)) == []
    assert mock_router.essays_due(a, T0 + timedelta(minutes=11)) == [i]  # a check that never finished
    a["sections"][i]["essay"]["state"] = "checked"
    assert mock_router.essays_due(a, T0 + timedelta(hours=1)) == []
    assert mock_router.essays_due(fresh("general-campus"), T0) == []
