"""Company prep packs (no database): the default packs are valid (every link an nm7 page or topic, timings add up, no
logos, links or emoji), the mock tests the engine builds from a pattern, the 4-week plan and its done state, the drive
sprint steps, Admin's changes laid over the file, the checklist and the checks Admin's edits go through."""

import json
import random
import re
from datetime import UTC, datetime
from pathlib import Path

from app.college import sprint_rules as SR
from app.prep import rules as R
from app.seek.mock import engine as E

ROOT = Path(__file__).parents[2]
TODAY = "2026-12-10"
BANK = E.bank()
TOPICS = {t["id"] for t in BANK["topics"] if t["live"]}
CODING = {t if isinstance(t, str) else t["id"] for t in BANK["codingTopics"]}
SQL = {t if isinstance(t, str) else t["id"] for t in BANK["sqlTopics"]}
STARTING = ("tcs-nqt", "infosys", "wipro", "accenture", "cognizant-genc", "capgemini")


def packs():
    return list(R.default_packs().values())


def test_the_six_starting_packs_are_there_and_valid():
    assert [p["id"] for p in packs()] == list(STARTING)
    for p in packs():
        assert R.validate(p, TOPICS, CODING, SQL, TODAY) == [], p["id"]
        assert p["totalMinutes"] == sum(s["minutes"] for s in p["sections"])  # timings add up
        assert len(p["letter"]) == 1 and p["letter"] == p["name"][0]


def test_no_logos_links_or_emoji_in_the_pack_file():
    raw = (Path(R.HERE) / "packs.json").read_text(encoding="utf-8")
    assert not re.search(r"logo|\.png|\.svg|\.jpe?g|https?:|www\.", raw, re.I)
    assert not R._EMOJI.search(raw)
    data = json.loads(raw)
    for p in data["packs"]:
        assert set(p) <= R.PACK_KEYS
    for q in data["interview"]:
        assert q["type"] in R.INTERVIEW_TYPES and len(q["a"]) > 80  # a real model answer


def test_every_link_is_an_nm7_page_or_topic():
    ids = {p["id"] for p in packs()}
    app = (ROOT / "frontend/src/App.jsx").read_text(encoding="utf-8")
    for p in packs():
        links = R.plan_links(p) + [x for s in p["sections"] for x in (R.practice_link(s),) if x]
        links += [t["link"] for s in p["sections"] for t in R.section_view(s)["topics"] if t["link"]]
        for link in links:
            assert link.startswith("/me/") and R.link_ok(link, ids), (p["id"], link)
    # the pages themselves are routes of the app
    for path in (
        "practice/aptitude/:topic",
        "practice/aptitude/test",
        "practice/aptitude/essay",
        "practice/coding",
        "practice/sql",
        "practice/basics",
        "courses/:course",
        "prep",
        "prep/:id",
        "ats",
        "resumes",
    ):
        assert f'path="{path}"' in app, path
    assert not R.link_ok("https://example.com/practice")
    assert not R.link_ok("/me/practice/aptitude/not-a-topic")
    assert not R.link_ok("/me/prep/tcs-nqt?tab=nope")


def test_topic_names_match_the_aptitude_topics_file():
    f = json.loads((ROOT / "frontend/src/content/aptitude/topics.json").read_text(encoding="utf-8"))
    assert R.TOPIC_NAMES == {t["id"]: t["name"] for t in f["topics"]}


def test_full_mock_has_the_patterns_sections_and_time():
    for p in packs():
        t = R.mock_test(p)
        runnable = [s for s in p["sections"] if s["kind"] != "other"]
        assert [s["id"] for s in t["sections"]] == [s["id"] for s in runnable]
        assert sum(E.section_seconds(s) for s in t["sections"]) == 60 * sum(s["minutes"] for s in runnable)
        for s, e in zip(runnable, t["sections"], strict=True):
            assert E.section_count(e) == s["questions"], (p["id"], s["id"])
        a = E.new_attempt(t["id"], "u1", datetime(2026, 12, 10, tzinfo=UTC), random.Random(1), test=t)
        assert a["test_id"] == "pack:" + p["id"] and a["status"] == "running"
        assert len(a["sections"]) == len(E.live_sections(t))
        for sec in a["sections"]:
            n = len(sec.get("items") or sec.get("problems") or [None])
            want = next(x for x in p["sections"] if x["id"] == sec["id"])["questions"]
            assert n == want, (p["id"], sec["id"])  # nm7's own banks fill every section


def test_hard_only_and_sql_sections():
    tcs = R.default_packs()["tcs-nqt"]
    adv = R.engine_section(next(s for s in tcs["sections"] if s["id"] == "advanced"))
    assert adv["levels"] == {"hard": 15}
    cog = R.default_packs()["cognizant-genc"]
    c = R.engine_section(next(s for s in cog["sections"] if s["kind"] == "coding"))
    assert c["levels"] == {"medium": 1} and c["sql"] == {"medium": 1}
    assert R.coding_levels(3) == {"easy": 1, "medium": 1, "hard": 1}


def test_second_mock_leaves_out_the_first_ones_questions():
    p = R.default_packs()["wipro"]
    t = R.mock_test(p)
    at = datetime(2026, 12, 10, tzinfo=UTC)
    a = E.new_attempt(t["id"], "u1", at, random.Random(2), test=t)
    first = {x["qid"] for s in a["sections"] for x in s.get("items") or []}
    first |= {x["pid"] for s in a["sections"] for x in s.get("problems") or []}
    b = E.new_attempt(t["id"], "u1", at, random.Random(3), test=t, avoid=frozenset(first))
    second = {x["qid"] for s in b["sections"] for x in s.get("items") or []}
    assert second and not second & first


def test_section_tests_and_mock_ids():
    p = R.default_packs()["infosys"]
    t = R.mock_test(p, "pseudocode")
    assert t["id"] == "pack:infosys~pseudocode" and len(t["sections"]) == 1
    assert R.parse_mock_id("pack:infosys~pseudocode") == ("infosys", "pseudocode")
    assert R.parse_mock_id("pack:infosys") == ("infosys", None)
    assert R.parse_mock_id("tcs-nqt") is None and R.parse_mock_id("pack:Bad Id") is None
    assert R.mock_test(p, "nope") is None
    other = {**p, "sections": [*p["sections"], {"id": "gd", "name": "Group discussion", "kind": "other",
                                                "questions": 1, "minutes": 15, "topics": []}]}  # fmt: skip
    assert R.mock_test(other, "gd") is None
    assert "Group discussion" in R.mock_test(other)["notIncluded"]


def test_plan_has_four_weeks_of_nm7_tasks():
    for p in packs():
        weeks = R.plan(p)
        assert [w["title"] for w in weeks] == ["Basics", "Speed", "Full practice", "Final"]
        kinds = {t["kind"] for w in weeks for t in w["tasks"]}
        assert kinds <= set(SR.KINDS)
        mocks = [t for w in weeks for t in w["tasks"] if t.get("nth")]
        assert [t["nth"] for t in mocks] == [1, 2]


def test_plan_done_from_activity_and_this_packs_mocks():
    p = R.default_packs()["tcs-nqt"]
    weeks = R.plan(p)
    none = R.plan_done(weeks, {}, {"full": 0, "sections": {}})
    assert none == set()
    acts = {"aptitude": {"2026-12-01", "2026-12-02"}, "course": {"2026-12-03"}}
    done = R.plan_done(weeks, acts, {"full": 1, "sections": {"pack:tcs-nqt~numerical": True}})
    apt = [t["id"] for w in weeks for t in w["tasks"] if t["kind"] == "aptitude"]
    assert set(apt[:2]) <= done and apt[2] not in done  # each active day completes the earliest open task
    assert "basics-1" in done  # the course lesson
    full = [t for w in weeks for t in w["tasks"] if t.get("nth")]
    assert full[0]["id"] in done and full[1]["id"] not in done
    sec = next(t for w in weeks for t in w["tasks"] if t.get("test") == "pack:tcs-nqt~numerical")
    assert sec["id"] in done
    # another pack's mocks never count here
    other = R.plan_done(weeks, {"mock": {"2026-12-01", "2026-12-02"}}, {"full": 0, "sections": {}})
    assert not any(t["kind"] == "mock" and t["id"] in other for w in weeks for t in w["tasks"])


def test_sprint_from_a_pack_uses_its_plan():
    p = R.default_packs()["accenture"]
    start, length = SR.window(TODAY, "2027-01-20")
    mock = {"id": R.mock_id(p["id"]), "name": "Accenture full mock"}
    plan = SR.plan(start, length, mock, R.sprint_steps(p))
    assert len(plan["days"]) == length == 30
    assert [m["title"] for m in plan["milestones"]] == ["Basics", "Speed", "Full practice", "Final"]
    titles = {d["title"] for d in plan["days"]}
    assert any("Full mock 1: Accenture" in t for t in titles)
    assert all(d["kind"] in SR.KINDS and R.link_ok(d["link"]) for d in plan["days"])
    # progress uses C4's rule
    pr = SR.progress(plan["days"], {"course": {start}}, SR._shift(start, 1))
    assert pr["done"] == 1


def test_admin_changes_lay_over_the_file():
    base = R.default_packs()["tcs-nqt"]
    edited = {**base, "lastChecked": "2026-12-09", "sections": [{**base["sections"][0], "minutes": 30},
                                                               *base["sections"][1:]]}  # fmt: skip
    edited = R.tidy(edited)
    assert edited["totalMinutes"] == base["totalMinutes"] + 5
    own = R.starter("hcl", "HCL", "HCL", "Graduate engineer trainee", TODAY)
    merged = R.merge({"tcs-nqt": {"pack": edited}, "wipro": {"hidden": True},
                      "hcl": {"pack": own, "custom": True, "created_at": "2026-12-01"}})  # fmt: skip
    by = {p["id"]: p for p in merged}
    assert by["tcs-nqt"]["lastChecked"] == "2026-12-09" and by["tcs-nqt"]["edited"]
    assert by["wipro"]["hidden"] and not by["infosys"]["hidden"]
    assert by["hcl"]["custom"] and [p["id"] for p in merged][-1] == "hcl"
    assert R.validate(own, TOPICS, CODING, SQL, TODAY) == []
    assert R.month("2026-12-09") == "December 2026"


def test_admin_edits_are_checked():
    base = R.default_packs()["infosys"]

    def issues(**ch):
        return R.validate(R.tidy({**base, **ch}), TOPICS, CODING, SQL, TODAY)

    assert issues() == []
    assert any("lastChecked" in m for m in issues(lastChecked="2027-01-01"))
    assert any("name" in m for m in issues(name="Infosys \U0001f680"))
    assert any("role" in m for m in issues(role="See www.example.com"))
    bad = [{**base["sections"][0], "topics": ["not-a-topic"]}]
    assert any("topics" in m for m in issues(sections=bad))
    assert any("unknown fields" in m for m in R.validate({**base, "logo": "x.png"}, TOPICS, CODING, SQL, TODAY))
    # a wrong total is refused before tidy fixes it
    assert any("totalMinutes" in m for m in R.validate({**base, "totalMinutes": 1}, TOPICS, CODING, SQL, TODAY))
    # parts follow a new question count
    wipro = R.default_packs()["wipro"]
    sec = {**wipro["sections"][0], "questions": 30}
    t = R.tidy({**wipro, "sections": [sec, *wipro["sections"][1:]]})
    assert [x["count"] for x in t["sections"][0]["parts"]] == [10, 10, 10]
    assert R.validate(t, TOPICS, CODING, SQL, TODAY) == []


def test_checklist_and_progress():
    items = R.checklist({"portal": "x"}, 72, 1)
    by = {x["key"]: x for x in items}
    assert by["ats"]["done"] and by["ats"]["auto"]
    assert by["portal"]["done"] and not by["portal"]["auto"]
    assert not by["mocks"]["done"] and by["mocks"]["note"] == "1 of 2 done"
    assert not R.checklist({}, 69, 2)[0]["done"] and R.checklist({}, 69, 2)[-1]["done"]
    assert R.TICKABLE == {"portal", "documents", "device", "rules"}
    weeks = R.plan(R.default_packs()["wipro"])
    pr = R.progress(weeks, set(), items)
    assert pr["done"] == 2 and pr["total"] == sum(len(w["tasks"]) for w in weeks) + len(items)


def test_interview_questions_by_type():
    iv = R.interview(R.default_packs()["tcs-nqt"])
    assert all(iv[t] for t in R.INTERVIEW_TYPES)
    only = R.interview({**R.default_packs()["tcs-nqt"], "interview": ["h-about"]})
    assert only["hr"][0]["id"] == "h-about" and not only["technical"]
