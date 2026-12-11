"""College test hall rules (PR T; no database): section picking and the live totals, the per-student paper (same
difficulty, different questions, stable on refresh, shuffled options mapped back), the server's timing and the
deadline, one attempt, grading (the right options never in the student's view), tab-switch flags, the results
ranking and stats, readiness items. Made-up questions only."""

from datetime import UTC, datetime, timedelta

import pytest

from app.college import readiness_rules as RR
from app.college import testhall_rules as R
from app.seek.mock import engine as E

T0 = datetime(2027, 1, 10, 4, 30, tzinfo=UTC)  # 10:00 IST


def fake_bank():
    groups = ("quant", "reasoning", "verbal", "di", "technical")
    topics = [{"id": f"t-{g}-{i}", "group": g, "live": True} for g in groups for i in range(2)]
    qs = []
    for t in topics:
        for lv in ("easy", "medium", "hard"):
            for i in range(12):
                qs.append({"id": f"{t['id']}-{lv[0]}{i}", "topic": t["id"], "level": lv, "text": f"Question {i}",
                           "options": ["A", "B", "C", "D"], "answer": i % 4})  # fmt: skip
    return E.index_bank({"topics": topics, "questions": qs, "codingProblems": [], "sqlProblems": []})


POOLS = {
    "coding": [{"id": f"pg:c{lv}{i}", "level": lv} for lv in ("easy", "medium", "hard") for i in range(4)],
    "sql": [{"id": f"cp:s{lv}{i}", "level": lv} for lv in ("easy", "medium", "hard") for i in range(3)],
}


def a_test(**kw):
    t = {"_id": "t1", "name": "Mid-term placement test", "seed": "secret-seed", "status": "published",
         "open_at": T0, "close_at": T0 + timedelta(hours=3), "minutes": 60, "cutoff": 50,
         "sections": [{"key": "quant", "count": 10, "level": "mixed"}, {"key": "verbal", "count": 5, "level": "easy"},
                      {"key": "coding", "count": 2, "level": "mixed"}, {"key": "sql", "count": 1, "level": "hard"}],
         "rules": {"tab_limit": 3, "shuffle": True, "block_copy": True, "show_score": False}}  # fmt: skip
    return t | kw


def test_totals_and_level_mix():
    t = a_test()
    assert R.totals(t["sections"]) == {"sections": 4, "questions": 18, "minutes": 10 + 5 + 40 + 8,
                                       "marks": 10 + 5 + 20 + 5}  # fmt: skip
    assert R.level_mix(10, "mixed") == {"easy": 4, "medium": 4, "hard": 2}
    assert R.level_mix(5, "hard") == {"hard": 5}
    # adding and removing a section changes the totals
    more = [*t["sections"], {"key": "di", "count": 4, "level": "medium"}]
    assert R.totals(more)["sections"] == 5 and R.totals(more)["marks"] == 44
    assert R.totals(more[1:])["questions"] == 12


def test_check_setup():
    assert R.check_setup(a_test()) == []
    bad = a_test(name=" ", sections=[{"key": "quant", "count": 99, "level": "x"}, {"key": "quant", "count": 1,
                                                                                  "level": "easy"}])  # fmt: skip
    assert set(R.check_setup(bad)) >= {"name", "sections", "count", "level"}
    assert R.check_setup(a_test(sections=[{"key": "chess", "count": 1, "level": "easy"}])) == ["section"]
    assert R.check_setup(a_test(close_at=T0)) == ["window"]
    assert R.check_setup(a_test(minutes=200)) == ["minutes"]  # longer than the window
    assert R.check_setup(a_test(rules={"tab_limit": 4})) == ["tab_limit"]


def test_capacity_and_short_sections():
    cap = R.mcq_capacity(fake_bank()) | R.problem_capacity(POOLS)
    assert cap["quant"] == {"easy": 24, "medium": 24, "hard": 24} and cap["sql"]["hard"] == 3
    assert R.short_sections(a_test()["sections"], cap) == []
    assert R.short_sections([{"key": "sql", "count": 4, "level": "hard"}], cap) == ["sql"]
    assert R.short_sections([{"key": "sql", "count": 4, "level": "mixed"}], cap) == []


def test_each_student_gets_own_mix_of_the_same_difficulty():
    b, t = fake_bank(), a_test()
    p1, p1b, p2 = R.build_paper(t, "u1", b, POOLS), R.build_paper(t, "u1", b, POOLS), R.build_paper(t, "u2", b, POOLS)
    assert p1 == p1b  # stable: a refresh shows the same paper
    ids = lambda p: [it.get("q") or it.get("p") for s in p for it in s["items"]]  # noqa: E731
    assert ids(p1) != ids(p2)
    for a, c in zip(p1, p2, strict=True):
        assert a["key"] == c["key"] and len(a["items"]) == len(c["items"])
        assert sorted(i["level"] for i in a["items"]) == sorted(i["level"] for i in c["items"])
    quant = p1[0]["items"]
    assert sorted(i["level"] for i in quant) == ["easy"] * 4 + ["hard"] * 2 + ["medium"] * 4
    assert all(b["byId"][i["q"]]["topic"].startswith("t-quant") for i in quant)
    assert len(set(ids(p1))) == len(ids(p1))  # no question twice
    assert any(i["perm"] != [0, 1, 2, 3] for s in p1 if s["kind"] == "mcq" for i in s["items"])  # options shuffled
    # another test (another seed) gives another paper to the same student
    assert ids(R.build_paper(a_test(seed="other"), "u1", b, POOLS)) != ids(p1)


def test_no_shuffle_keeps_easy_to_hard_and_option_order():
    b = fake_bank()
    p = R.build_paper(a_test(rules={"tab_limit": 3, "shuffle": False}), "u1", b, POOLS)
    levels = [i["level"] for i in p[0]["items"]]
    assert levels == sorted(levels, key=["easy", "medium", "hard"].index)
    assert all(i["perm"] == [0, 1, 2, 3] for i in p[0]["items"])


def test_question_view_never_has_the_answer_and_grading_maps_shuffled_options():
    b = fake_bank()
    paper = R.build_paper(a_test(), "u1", b, POOLS)
    it = paper[0]["items"][0]
    v = R.question_view(it, b)
    assert "answer" not in v and len(v["options"]) == 4
    q = b["byId"][it["q"]]
    right = it["perm"].index(q["answer"])  # where the right option is shown
    a = {"paper": paper, "answers": {"0:0": right, "0:1": None}, "code": {"2:0": {"passed": 3, "total": 4}}}
    g = R.grade(a, b)
    assert g["sections"][0]["score"] == 1 and g["sections"][0]["answered"] == 1
    assert g["sections"][2]["score"] == 7  # 10 marks x 3 of 4 tests, rounded down
    assert g["max"] == 40 and g["score"] == 8 and g["pct"] == 20
    wrong = {"paper": paper, "answers": {"0:0": (right + 1) % 4}}
    assert R.grade(wrong, b)["score"] == 0
    assert R.skill_pcts(g) == {"aptitude": pytest.approx(100 / 15), "coding": 35.0, "sql": 0.0}


def test_server_timing_deadline_and_one_attempt():
    t = a_test()
    assert R.deadline_for(t, T0) == T0 + timedelta(minutes=60)
    late = T0 + timedelta(hours=2, minutes=30)  # 30 minutes before the close: the close wins
    assert R.deadline_for(t, late) == t["close_at"]
    assert R.deadline_for(t, late, 10) == t["close_at"] + timedelta(minutes=10)  # extra time goes past the close
    a = {"status": "running", "started_at": T0, "deadline": T0 + timedelta(minutes=60)}
    assert R.in_time(a, T0 + timedelta(minutes=60, seconds=2))
    assert not R.in_time(a, T0 + timedelta(minutes=60, seconds=5)) and R.overdue(a, T0 + timedelta(minutes=61))
    assert R.seconds_used(a, T0 + timedelta(minutes=10)) == 600
    with pytest.raises(R.HallError) as e:
        R.can_start(t, {"status": "submitted"}, T0 + timedelta(minutes=5))
    assert e.value.code == "one_attempt"
    with pytest.raises(R.HallError) as e:
        R.can_start(t, {"status": "invited"}, T0 - timedelta(minutes=1))
    assert e.value.code == "not_open"
    with pytest.raises(R.HallError) as e:
        R.can_start(t, {"status": "invited"}, t["close_at"])
    assert e.value.code == "closed"
    R.can_start(t, {"status": "running"}, t["close_at"])  # a running attempt resumes after the close
    assert [R.phase(t, x) for x in (T0 - timedelta(1), T0, t["close_at"])] == ["scheduled", "open", "closed"]
    assert R.phase(a_test(status="draft"), T0) == "draft"


def test_flags_are_for_review_only_and_ranking():
    a = {"honesty": {"tab": 3, "fullscreen": 1, "paste": 2}, "submitted_by": "tabs"}
    keys = [f["key"] for f in R.flags(a)]
    assert keys == ["tab", "fullscreen", "copy_paste", "auto_submitted"]
    assert R.flags({"honesty": {}}) == []
    rows = [{"name": "B", "score": 30, "pct": 60, "seconds": 900, "flags": R.flags(a)},
            {"name": "A", "score": 30, "pct": 60, "seconds": 600, "flags": []},
            {"name": "C", "score": 40, "pct": 80, "seconds": 1200, "flags": []},
            {"name": "D", "score": 30, "pct": 60, "seconds": 600, "flags": []}]  # fmt: skip
    r = R.ranked(rows)
    assert [(x["name"], x["rank"]) for x in r] == [("C", 1), ("A", 2), ("D", 2), ("B", 4)]
    assert next(x for x in r if x["name"] == "B")["score"] == 30  # a flag never changes a score
    s = R.stats(r, 70, 6)
    assert (s["submitted"], s["average"], s["highest"], s["cleared"], s["clearedPct"], s["flagged"]) == (
        4, 32.5, 40, 1, 25, 1)  # fmt: skip
    assert R.stats([], 70, 3)["average"] is None
    counts = R.live_counts([{"status": "invited"}, {"status": "running", "honesty": {"tab": 1}},
                            {"status": "submitted", "honesty": {}}])  # fmt: skip
    assert counts == {"invited": 3, "started": 2, "submitted": 1, "inProgress": 1, "notStarted": 1, "flagged": 1}


def test_home_window_and_privacy_text():
    t = a_test()
    assert not R.on_home(t, T0 - timedelta(days=1, minutes=1))
    assert R.on_home(t, T0 - timedelta(hours=23))
    assert R.on_home(t, t["close_at"] + timedelta(days=13)) and not R.on_home(t, t["close_at"] + timedelta(days=15))
    assert not R.on_home(a_test(status="draft"), T0)
    p = R.privacy_text("JNTU Anantapur")
    assert "JNTU Anantapur" in p and "don't see your answers" in p and "stop sharing" in p


def test_readiness_items_use_the_same_recency_weighting():
    docs = [{"result": {"sections": [{"skill": "aptitude", "score": 8, "max": 10}, {"skill": "coding", "score": 5,
                                                                                    "max": 20}]},
             "finished_at": T0}]  # fmt: skip
    apt = RR.college_test_items(docs, "aptitude")
    assert apt == [RR.Item(80.0, T0, RR.UNITS["college_test"])]
    assert RR.college_test_items(docs, "sql") == []
    assert RR.SOURCE_WEIGHTS["aptitude"]["college_tests"] == RR.SOURCE_WEIGHTS["aptitude"]["mock_tests"]
    assert RR.recency_weight(T0, T0 + timedelta(days=61)) == RR.OLDER_WEIGHT
    assert all("college_tests" in RR.SOURCE_WEIGHTS[k] for k in ("aptitude", "coding", "sql"))
