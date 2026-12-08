"""Mock company tests, the rules with no database (runs with `pytest --noconftest`): the General campus test's
sections and topics, picks (counts, level balance, no repeats), the server's section clock (auto-advance at the
deadline, the next section starting where the last one ended, resume with the right time left), the deadline plus
grace for saves, submit, scoring, weak topics, and no right answers before the test is over."""

import json
import random
from datetime import UTC, datetime, timedelta

import pytest

from app.seek.mock import engine as E

T0 = datetime(2026, 12, 7, 10, 0, tzinfo=UTC)
TEST = "general-campus"


def fresh(seed: int = 7, at: datetime = T0) -> dict:
    a = E.new_attempt(TEST, "u-test-1", at, random.Random(seed))
    a["_id"] = "a1"
    return a


def secs(minutes: float) -> timedelta:
    return timedelta(minutes=minutes)


def test_catalog_builds_and_maps_topics_by_group():
    assert E.check_catalog() == []
    t = E.catalog()[TEST]
    assert t["name"] == "General campus test"
    rows = [(s["id"], s["name"], s["kind"], E.section_count(s), s["minutes"]) for s in t["sections"]]
    assert rows == [
        ("numerical", "Numerical", "aptitude", 20, 25),
        ("logical", "Logical reasoning", "aptitude", 20, 25),
        ("verbal", "Verbal", "verbal", 20, 20),
        ("coding", "Coding", "coding", 2, 45),
    ]
    b = E.bank()
    group = {x["id"]: x["group"] for x in b["topics"]}
    num, log, verb, _ = t["sections"]
    assert {group[x] for x in E.section_topics(num)} == {"quant", "di"}
    assert {group[x] for x in E.section_topics(log)} == {"reasoning"}
    assert set(E.section_topics(verb)) == {"reading-comprehension", "sentence-correction", "vocabulary"}
    view = E.test_view(t)
    assert view["seconds"] == (25 + 25 + 20 + 45) * 60 and view["questions"] == 62


def test_level_mix_is_40_40_20():
    assert E.level_mix(20) == {"easy": 8, "medium": 8, "hard": 4}
    assert E.level_mix(10) == {"easy": 4, "medium": 4, "hard": 2}
    assert sum(E.level_mix(7).values()) == 7


@pytest.mark.parametrize("seed", [1, 2, 3, 42, 999])
def test_picks_have_the_right_counts_balance_and_no_repeats(seed):
    a = fresh(seed)
    b = E.bank()
    all_ids = []
    for s in a["sections"]:
        if s["kind"] == "coding":
            levels = sorted(p["level"] for p in s["problems"])
            assert levels == ["easy", "medium"]
            assert len({p["topic"] for p in s["problems"]}) == 2  # different topics
            assert all(p["pid"] in b["problemById"] for p in s["problems"])
            all_ids += [p["pid"] for p in s["problems"]]
            continue
        items = s["items"]
        assert len(items) == 20
        levels = [x["level"] for x in items]
        assert (levels.count("easy"), levels.count("medium"), levels.count("hard")) == (8, 8, 4)
        topics = {x["topic"] for x in items}
        sec_cfg = next(c for c in E.catalog()[TEST]["sections"] if c["id"] == s["id"])
        assert topics <= set(E.section_topics(sec_cfg))
        assert len(topics) >= min(7, len(E.section_topics(sec_cfg)))  # spread over the topics, not one topic
        for x in items:
            q = b["byId"][x["qid"]]
            assert q["topic"] == x["topic"] and q["level"] == x["level"]
        all_ids += [x["qid"] for x in items]
    assert len(all_ids) == len(set(all_ids)) == 62


def test_picks_differ_between_attempts():
    one = [x["qid"] for x in fresh(1)["sections"][0]["items"]]
    two = [x["qid"] for x in fresh(2)["sections"][0]["items"]]
    assert one != two


def test_pick_mcq_never_repeats_even_when_the_pool_is_small():
    pool = {"t": [{"id": f"q{i}", "level": "easy" if i < 3 else "hard"} for i in range(5)]}
    used = {"q0"}
    got = E.pick_mcq(pool, {"easy": 3, "medium": 2, "hard": 1}, random.Random(1), used)
    ids = [q["id"] for q in got]
    assert len(ids) == len(set(ids)) == 4 and "q0" not in ids  # only 4 left; falls back to any level


def test_only_the_first_section_starts_and_time_comes_from_the_server():
    a = fresh()
    assert a["sections"][0]["started_at"] == T0
    assert all(s["started_at"] is None for s in a["sections"][1:])
    assert E.remaining_ms(a, T0 + timedelta(seconds=90)) == (25 * 60 - 90) * 1000


def test_resume_after_reload_gets_the_right_time_left():
    a = fresh()
    E.save_answer(a, 0, a["sections"][0]["items"][0]["qid"], {"choice": 2}, T0 + secs(3))
    stored = json.loads(json.dumps(a, default=str))  # what a reload reads back has the same start time
    assert stored["sections"][0]["started_at"].startswith("2026-12-07 10:00:00")
    later = T0 + secs(10)
    v = E.running_view(a, later)
    assert v["section"]["remainingMs"] == 15 * 60 * 1000
    assert v["section"]["items"][0]["choice"] == 2 and v["serverNow"] == int(later.timestamp() * 1000)


def test_time_left_is_the_same_after_a_trip_through_mongo():
    """Mongo keeps milliseconds only: times are cut to whole ms, so a reload never loses a millisecond."""
    t = T0 + timedelta(microseconds=319087)
    a = fresh(at=t)
    assert a["sections"][0]["started_at"].microsecond == 319000
    assert E.remaining_ms(a, t) == 25 * 60 * 1000
    assert E.remaining_ms(a, t + timedelta(microseconds=900)) == 25 * 60 * 1000
    E.advance(a, t + secs(25) + timedelta(microseconds=500))
    nxt = a["sections"][1]
    assert nxt["started_at"].microsecond == 319000
    assert E.remaining_ms(a, t + secs(25) + secs(1)) == (nxt["seconds"] - 60) * 1000


def test_auto_advance_at_the_deadline_keeps_the_answers():
    a = fresh()
    qid = a["sections"][0]["items"][3]["qid"]
    E.save_answer(a, 0, qid, {"choice": 1, "flagged": True}, T0 + secs(24))
    assert not E.advance(a, T0 + secs(24.9))
    assert E.advance(a, T0 + secs(25))
    s0, s1 = a["sections"][0], a["sections"][1]
    assert (s0["ended_by"], s0["ended_at"]) == ("time", T0 + secs(25))
    assert a["current"] == 1 and s1["started_at"] == T0 + secs(25)
    assert s0["items"][3]["choice"] == 1 and s0["items"][3]["flagged"] is True


def test_the_clock_never_stops_while_away_so_several_sections_close_in_order():
    a = fresh()
    E.advance(a, T0 + secs(25 + 25 + 5))  # away for 55 minutes
    assert a["current"] == 2
    assert [s["ended_by"] for s in a["sections"]] == ["time", "time", None, None]
    assert a["sections"][2]["started_at"] == T0 + secs(50)
    assert E.remaining_ms(a, T0 + secs(55)) == 15 * 60 * 1000
    E.advance(a, T0 + secs(200))
    assert a["status"] == "finished" and a["finished_at"] == T0 + secs(115)
    assert a["summary"]["max"] == 80


def test_saves_after_the_deadline_plus_grace_are_refused_within_grace_accepted():
    a = fresh()
    items = a["sections"][0]["items"]
    late = T0 + secs(25) + timedelta(seconds=5)  # on its way when the time ran out
    E.advance(a, late)
    assert a["current"] == 1
    E.save_answer(a, 0, items[0]["qid"], {"choice": 0}, late)
    assert items[0]["choice"] == 0
    too_late = T0 + secs(25) + E.GRACE + timedelta(seconds=1)
    with pytest.raises(E.MockError) as e:
        E.save_answer(a, 0, items[1]["qid"], {"choice": 0}, too_late)
    assert (e.value.status, e.value.code) == (409, "time_up")
    assert items[1]["choice"] is None


def test_a_submitted_section_never_reopens_and_later_sections_cannot_be_answered_early():
    a = fresh()
    E.submit_section(a, 0, T0 + secs(5))
    assert a["current"] == 1 and a["sections"][1]["started_at"] == T0 + secs(5)
    with pytest.raises(E.MockError) as e:
        E.save_answer(
            a,
            0,
            a["sections"][0]["items"][0]["qid"],
            {"choice": 1},
            T0
            + secs(
                5,
            ),
        )
    assert e.value.code == "section_closed"
    with pytest.raises(E.MockError) as e:
        E.submit_section(a, 0, T0 + secs(6))
    assert e.value.code == "section_closed"
    with pytest.raises(E.MockError) as e:
        E.save_answer(a, 2, a["sections"][2]["items"][0]["qid"], {"choice": 1}, T0 + secs(6))
    assert e.value.code == "section_not_started"


def test_an_expired_section_closes_by_time_even_when_submit_comes_late():
    a = fresh()
    with pytest.raises(E.MockError):
        E.submit_section(a, 0, T0 + secs(26))
    assert a["sections"][0]["ended_by"] == "time" and a["current"] == 1


def test_bad_answers_are_refused():
    a = fresh()
    with pytest.raises(E.MockError) as e:
        E.save_answer(a, 0, "apt-percentages-e999", {"choice": 1}, T0)
    assert e.value.status == 404
    with pytest.raises(E.MockError):
        E.save_answer(a, 0, a["sections"][0]["items"][0]["qid"], {"choice": 9}, T0)
    with pytest.raises(E.MockError):
        E.save_code(a, 0, "basics-e1", {"code": "x"}, T0)


def _right(qid):
    return E.answer_of(qid)


def _wrong(qid):
    return (E.answer_of(qid) + 1) % 4


def _finish_with(a, right_per_section, coding_results):
    at = T0
    for i, s in enumerate(a["sections"]):
        at = at + secs(1)
        if s["kind"] == "coding":
            for p, r in zip(s["problems"], coding_results, strict=True):
                E.save_code(a, i, p["pid"], {"lang": "python", "code": "def f():\n    pass\n", "result": r}, at)
        else:
            for k, x in enumerate(s["items"]):
                if k < right_per_section[i]:
                    E.save_answer(a, i, x["qid"], {"choice": _right(x["qid"])}, at)
                elif k < right_per_section[i] + 2:
                    E.save_answer(a, i, x["qid"], {"choice": _wrong(x["qid"])}, at)
        E.submit_section(a, i, at + secs(2))
        at = at + secs(2)
    return a


def test_scoring_per_section_and_total():
    a = _finish_with(
        fresh(),
        [15, 10, 20, 0],
        [
            {"passed": 12, "total": 12, "verdict": "accepted", "cases": []},
            {"passed": 5, "total": 10, "verdict": "wrong", "cases": [{"ok": False, "input": "n = 3", "got": "1"}]},
        ],
    )
    assert a["status"] == "finished"
    r = E.report_view(a)
    s = {x["id"]: x for x in r["sections"]}
    assert (s["numerical"]["score"], s["numerical"]["max"], s["numerical"]["wrong"], s["numerical"]["skipped"]) == (
        15,
        20,
        2,
        3,
    )
    assert s["numerical"]["accuracy"] == round(100 * 15 / 17)
    assert s["verbal"]["score"] == 20 and s["verbal"]["wrong"] == 0  # 20 right leaves nothing to get wrong
    assert s["coding"]["score"] == 10 + 5 and s["coding"]["max"] == 20 and s["coding"]["right"] == 1
    assert r["summary"] == {"score": 15 + 10 + 20 + 15, "max": 80, "pct": round(100 * 60 / 80)}
    assert s["numerical"]["usedSeconds"] == 3 * 60  # server time: started, then submitted 3 minutes later
    assert s["numerical"]["avgSeconds"] == 9
    coding = s["coding"]["problems"]
    assert coding[0]["code"].startswith("def f") and coding[1]["result"]["cases"][0]["input"] == "n = 3"
    assert coding[1]["marks"] == 5


def test_a_browser_cannot_claim_accepted_without_passing_every_test():
    r = E.clean_result({"passed": 3, "total": 5, "verdict": "accepted", "cases": [{"ok": "yes", "input": "x" * 999}]})
    assert r["verdict"] == "wrong" and r["cases"][0]["ok"] is False and len(r["cases"][0]["input"]) == E.MAX_TEXT
    assert E.clean_result({"passed": 9, "total": 4, "verdict": "wrong"})["passed"] == 4


def test_weak_topics_are_the_low_ones_with_the_level_missed_most():
    a = _finish_with(fresh(3), [20, 0, 20, 0], [None, None])
    for x in a["sections"][1]["items"]:
        x["choice"] = _wrong(x["qid"])  # every reasoning question answered wrong
    topics = E.report_view(a)["topics"]
    weak = [t for t in topics if t["weak"]]
    assert weak and all(t["pct"] < E.WEAK_PCT and t["answered"] >= E.WEAK_MIN_ANSWERED for t in weak)
    assert {t["kind"] for t in weak} == {"aptitude"}  # coding was never submitted, so it is skipped, not weak
    reasoning = {x["id"] for x in E.bank()["topics"] if x["group"] == "reasoning"}
    assert {t["topic"] for t in weak} <= {x["topic"] for x in a["sections"][1]["items"]} <= reasoning
    assert all(t["level"] in E.LEVELS for t in topics)
    answered = [t for t in topics if t["answered"]]
    assert [t["pct"] for t in answered] == sorted(t["pct"] for t in answered)
    assert all(t["answered"] == 0 for t in topics[len(answered) :])  # topics with nothing answered come last


def _mcq(topic: str, level: str = "easy") -> dict:
    """A bank question of the topic and level (any one)."""
    return next(q for q in E.bank()["byId"].values() if q.get("topic") == topic and q.get("level") == level)


def _attempt_of(rows: list[tuple[str, str]], coding: list[tuple[str, str | None]] = ()) -> dict:
    """A finished attempt from (topic, "right" | "wrong" | "skip") rows and (topic, verdict | None) problems."""
    items = []
    for topic, how in rows:
        q = _mcq(topic)
        choice = None if how == "skip" else q["answer"] if how == "right" else (q["answer"] + 1) % 4
        items.append({"qid": q["id"], "topic": topic, "level": "easy", "choice": choice})
    probs = [
        {
            "pid": f"p{k}",
            "topic": t,
            "level": "easy",
            "type": "code",
            "result": {"passed": 1, "total": 1, "verdict": v} if v else None,
        }
        for k, (t, v) in enumerate(coding)
    ]
    return {"sections": [{"kind": "aptitude", "items": items}, {"kind": "coding", "problems": probs}]}


def _topics_with_answers() -> list[str]:
    return sorted({q["topic"] for q in E.bank()["byId"].values() if q.get("topic") and q.get("level") == "easy"})


def test_weak_topics_count_only_answered_questions():
    t = _topics_with_answers()
    # 9 skipped and 1 wrong in one topic: one answer is too few; 2 wrong and 8 skipped in another: weak at 0%
    a = _attempt_of([(t[0], "skip")] * 9 + [(t[0], "wrong")] + [(t[1], "skip")] * 8 + [(t[1], "wrong")] * 2)
    rows = {r["topic"]: r for r in E.topic_stats(a)}
    assert (rows[t[0]]["answered"], rows[t[0]]["skipped"], rows[t[0]]["weak"]) == (1, 9, False)
    assert (rows[t[1]]["answered"], rows[t[1]]["pct"], rows[t[1]]["weak"]) == (2, 0, True)


def test_a_skipped_only_topic_is_never_weak():
    t = _topics_with_answers()
    a = _attempt_of([(t[0], "skip")] * 10, [("arrays", None)])
    rows = E.topic_stats(a)
    assert not any(r["weak"] for r in rows) and all(r["pct"] == 0 and r["answered"] == 0 for r in rows)


def test_weak_topics_sort_by_accuracy_then_answered_and_stop_at_five():
    t = _topics_with_answers()
    a = _attempt_of(
        [(t[0], "right"), (t[0], "wrong"), (t[0], "wrong")]  # 33%, 3 answered
        + [(t[1], "wrong")] * 2  # 0%, 2 answered
        + [(t[2], "wrong")] * 4  # 0%, 4 answered
        + [(t[3], "right"), (t[3], "wrong")]  # 50%
        + [(t[4], "wrong")] * 3  # 0%, 3 answered
        + [(t[5], "right"), (t[5], "wrong"), (t[5], "wrong"), (t[5], "wrong")]  # 25%
        + [(t[6], "right")] * 2  # 100%: not weak
        + [(t[7], "right"), (t[7], "wrong"), (t[7], "wrong"), (t[7], "wrong"), (t[7], "wrong")]  # 20%
    )
    weak = [r["topic"] for r in E.topic_stats(a) if r["weak"]]
    assert weak == [t[2], t[4], t[1], t[7], t[5]]  # 0% (4, 3, 2 answered), then 20%, 25%; 33% and 50% cut at five
    assert len(weak) == E.WEAK_MAX


def test_a_submitted_coding_problem_counts_as_answered():
    a = _attempt_of([], [("arrays", "wrong"), ("arrays", "error"), ("strings", None)])
    rows = {r["topic"]: r for r in E.topic_stats(a)}
    assert (rows["arrays"]["answered"], rows["arrays"]["right"], rows["arrays"]["weak"]) == (2, 0, True)
    assert (rows["strings"]["answered"], rows["strings"]["skipped"], rows["strings"]["weak"]) == (0, 1, False)


def test_an_old_finished_attempt_reads_with_the_new_rule():
    a = fresh(3)
    E.submit_test(a, T0 + secs(1))  # every question skipped
    a["summary"] = {"score": 0, "max": 80, "pct": 0}  # stored by the old code
    r = E.report_view(a)
    assert r["topics"] and not any(t["weak"] for t in r["topics"])
    assert all(s["skipped"] == s["count"] for s in r["sections"])


def test_no_right_answers_before_the_test_is_over():
    a = fresh()
    v = E.running_view(a, T0 + secs(1))
    text = json.dumps(v)
    assert '"answer"' not in text and '"right"' not in text
    for q in v["section"]["questions"]:
        assert set(q) <= {"qid", "topic", "level", "text", "options", "passage", "data"}
    assert [s["state"] for s in v["sections"]] == ["current", "upcoming", "upcoming", "upcoming"]
    assert "items" not in v["sections"][1] and "questions" not in v["sections"][1]
    with pytest.raises(E.MockError) as e:
        E.report_view(a)
    assert e.value.code == "not_finished"
    # the next section only shows its own questions, still without answers
    E.submit_section(a, 0, T0 + secs(2))
    v = E.running_view(a, T0 + secs(2))
    assert v["section"]["id"] == "logical" and '"answer"' not in json.dumps(v)


def test_verbal_section_sends_the_reading_passages_it_needs():
    for seed in range(40):
        a = fresh(seed)
        rc = [x for x in a["sections"][2]["items"] if x["topic"] == "reading-comprehension"]
        if rc:
            break
    a["current"] = 2
    a["sections"][2]["started_at"] = T0
    v = E.running_view(a, T0)
    need = {q["passage"] for q in v["section"]["questions"] if q.get("passage")}
    assert need and need == set(v["passages"])


def test_honesty_counts_are_on_the_report_and_never_end_the_test():
    a = fresh()
    a["honesty"] = {"tab": 4, "fullscreen": 2}
    assert a["status"] == "running" and E.running_view(a, T0)["honesty"] == {"tab": 4, "fullscreen": 2}
    E.advance(a, T0 + secs(500))
    assert E.report_view(a)["honesty"] == {"tab": 4, "fullscreen": 2}


def test_history_view_has_the_score():
    a = _finish_with(fresh(), [1, 1, 1, 0], [None, None])
    h = E.history_view(a)
    assert h["name"] == "General campus test" and h["status"] == "finished" and h["max"] == 80


def test_submit_test_closes_every_section_and_later_ones_score_zero_with_zero_time():
    a = fresh()
    q = a["sections"][0]["items"][0]
    E.save_answer(a, 0, q["qid"], {"choice": E.answer_of(q["qid"])}, T0 + secs(2))
    E.submit_section(a, 0, T0 + secs(5))
    at = T0 + secs(9) + timedelta(microseconds=123456)  # cut to whole ms like every stored time
    E.submit_test(a, at)
    cut = E.whole_ms(at)
    assert a["status"] == "finished" and a["finished_at"] == cut
    assert all(s["ended_at"] is not None for s in a["sections"])
    assert a["sections"][1]["ended_by"] == "submit" and a["sections"][1]["ended_at"] == cut
    r = E.report_view(a)
    assert r["sections"][0]["score"] == 1
    assert r["sections"][1]["usedSeconds"] == 4 * 60
    for s in r["sections"][2:]:  # never started: unanswered, 0 marks, 0 time
        assert s["score"] == 0 and s["answered"] == 0 and s["usedSeconds"] == 0 and s["skipped"] == s["count"]
    assert r["summary"]["score"] == 1
    # no save reaches a closed section afterwards, even within the grace
    with pytest.raises(E.MockError) as e:
        E.save_answer(a, 2, a["sections"][2]["items"][0]["qid"], {"choice": 1}, cut)
    assert e.value.code == "section_closed"


def test_submit_test_again_is_safe_and_keeps_the_same_finished_state():
    a = fresh()
    E.submit_test(a, T0 + secs(3))
    before = E.snapshot(a)
    E.submit_test(a, T0 + secs(8))
    assert E.snapshot(a) == before and a["finished_at"] == T0 + secs(3)


def test_submit_test_after_the_time_ran_out_closes_by_time_first():
    a = fresh()
    E.submit_test(a, T0 + secs(30))  # numerical (25 min) ran out at 25 min; logical runs on
    assert a["sections"][0]["ended_by"] == "time" and a["sections"][0]["ended_at"] == T0 + secs(25)
    assert a["sections"][1]["ended_by"] == "submit" and a["sections"][1]["ended_at"] == T0 + secs(30)
    assert a["status"] == "finished"
