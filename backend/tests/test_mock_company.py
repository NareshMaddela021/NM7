"""Mock company tests, the six company pattern-style tests (runs with `pytest --noconftest`): every section's question
count and minutes as specified, the topic mapping (groups, topics, the hard-only advanced section, Wipro's 12 / 12 / 12
split), the shared timer of a block (server-enforced: move only inside the block, one deadline, auto-advance), the SQL
question (SQLite only, the problem must be in the attempt, the result clipped, part marks per dataset), and a section
whose topics are not in the bank yet (Pseudocode, the technical topics): left out and listed under "Not included yet",
then switched on by a bank that has them, with no code change. Capgemini's technical section mixes four topics in fixed
parts (pseudocode 15, CS fundamentals 15, networking and cloud 5, AI literacy 5)."""

import copy
import json
import random
from datetime import UTC, datetime, timedelta

import pytest

from app.seek.mock import engine as E

T0 = datetime(2026, 12, 7, 10, 0, tzinfo=UTC)
COMPANY = ["tcs-nqt", "infosys", "wipro", "accenture", "cognizant-genc", "capgemini"]
PSEUDO = "pseudocode"  # the aptitude topic id the Pseudocode PR adds to frontend/src/content/aptitude/topics.json
TECH = ["ms-office", "networking-security", "cloud", "cs-fundamentals", "ai-literacy"]  # the Technical group
WAITING = {PSEUDO, *TECH}  # the topics the "waiting" sections need


def mins(m: float) -> timedelta:
    return timedelta(minutes=m)


def fresh(test_id: str, seed: int = 7, at: datetime = T0) -> dict:
    a = E.new_attempt(test_id, "u-test-1", at, random.Random(seed))
    a["_id"] = "a1"
    return a


def rows(test_id: str) -> list[tuple]:
    """(name, questions, minutes, block) per section the test has now."""
    v = E.test_view(E.catalog()[test_id])
    return [(s["name"], s["count"], s["seconds"] // 60, s["block"]) for s in v["sections"]]


def _raw_without_pseudocode() -> dict:
    """The real bank less the Pseudocode and Technical topics, so these tests read the same as the bank grows."""
    raw = json.loads((E.HERE / "bank.json").read_text(encoding="utf-8"))
    raw["topics"] = [t for t in raw["topics"] if t["id"] not in WAITING]
    raw["questions"] = [q for q in raw["questions"] if q["topic"] not in WAITING]
    raw["groups"] = sorted({t["group"] for t in raw["topics"]}, key=raw["groups"].index)
    return raw


@pytest.fixture(autouse=True)
def without_pseudocode(monkeypatch):
    fake = E.index_bank(_raw_without_pseudocode())
    monkeypatch.setattr(E, "bank", lambda: fake)
    return fake


@pytest.fixture
def with_pseudocode(monkeypatch, without_pseudocode):
    """A bank with a live Pseudocode topic (300 questions, 120 / 120 / 60), as the Pseudocode PR will add."""
    raw = _raw_without_pseudocode()
    raw["topics"].append({"id": PSEUDO, "group": "programming", "live": True})
    raw["groups"].append("programming")
    for lv, n in (("easy", 120), ("medium", 120), ("hard", 60)):
        raw["questions"] += [
            {"id": f"apt-{PSEUDO}-{lv[0]}{k}", "topic": PSEUDO, "level": lv, "text": f"What does this print? {k}",
             "options": ["1", "2", "3", "4"], "answer": k % 4}
            for k in range(1, n + 1)
        ]  # fmt: skip
    fake = E.index_bank(raw)
    monkeypatch.setattr(E, "bank", lambda: fake)
    return fake


# ---------- the catalog ----------


def test_the_catalog_builds_and_every_section_has_enough_questions():
    assert E.check_catalog() == []
    for tid in COMPANY:
        t = E.catalog()[tid]
        for s in E.live_sections(t):
            assert E.shortfalls(s) == [], (tid, s["id"])
            if s["kind"] not in ("coding", "essay"):
                assert E.section_topics(s), (tid, s["id"])


def test_names_and_companies_without_branding():
    names = {tid: (E.catalog()[tid]["name"], E.catalog()[tid]["company"]) for tid in COMPANY}
    assert names == {
        "tcs-nqt": ("TCS NQT-style test", "TCS"),
        "infosys": ("Infosys-style test", "Infosys"),
        "wipro": ("Wipro-style test", "Wipro"),
        "accenture": ("Accenture-style test", "Accenture"),
        "cognizant-genc": ("Cognizant GenC-style test", "Cognizant"),
        "capgemini": ("Capgemini-style test", "Capgemini"),
    }
    for tid in COMPANY:
        t = E.catalog()[tid]
        assert t["name"].endswith("-style test") and t["name"].startswith(t["company"])
        assert not {"logo", "image", "color", "brand"} & set(t)


def test_question_counts_and_minutes_are_exactly_as_specified():
    assert rows("tcs-nqt") == [
        ("Numerical ability", 20, 25, None),
        ("Verbal ability", 25, 25, None),
        ("Reasoning ability", 20, 25, None),
        ("Advanced quant and reasoning", 15, 25, None),
        ("Coding", 3, 90, None),
    ]
    assert rows("infosys") == [
        ("Logical reasoning", 15, 25, None),
        ("Mathematical ability", 10, 35, None),
        ("Verbal ability", 20, 20, None),
        ("Puzzles", 4, 10, None),
        ("Essay", 1, 20, None),
    ]
    assert rows("wipro") == [("Aptitude", 36, 48, None), ("Essay", 1, 20, None), ("Coding", 2, 60, None)]
    assert rows("accenture") == [
        ("Verbal ability", 17, 90, "cognitive"),
        ("Reasoning ability", 18, 90, "cognitive"),
        ("Numerical ability", 15, 90, "cognitive"),
        ("Coding", 2, 45, None),
    ]
    assert rows("cognizant-genc") == [
        ("Numerical ability", 25, 35, None),
        ("Logical reasoning", 35, 45, None),
        ("Verbal ability", 20, 20, None),
        ("Coding and SQL", 2, 60, None),
    ]
    assert rows("capgemini") == [("English", 30, 30, None), ("Coding", 2, 45, None)]
    acc = E.test_view(E.catalog()["accenture"])
    assert acc["seconds"] == (90 + 45) * 60  # the shared block counts once
    assert acc["blocks"] == [{"id": "cognitive", "name": "Cognitive and technical", "seconds": 90 * 60}]


def test_not_included_lists_the_rounds_nm7_does_not_run_and_the_missing_sections():
    ni = {tid: E.test_view(E.catalog()[tid])["notIncluded"] for tid in COMPANY}
    assert ni == {
        "tcs-nqt": [],
        "infosys": ["Pseudocode"],
        "wipro": [],
        "accenture": ["Pseudocode", "MS Office", "Networking, Security and Cloud"],
        "cognizant-genc": ["Communication round"],
        "capgemini": ["Technical", "Game-based test", "Behavioural"],
    }


# ---------- the topic mapping ----------


def _group(topic: str) -> str:
    return {t["id"]: t["group"] for t in E.bank()["topics"]}[topic]


def _secs(tid: str) -> dict:
    return {s["id"]: s for s in E.catalog()[tid]["sections"]}


def test_topic_mapping_per_company():
    groups = lambda s: {_group(x) for x in E.section_topics(s)}  # noqa: E731
    tcs = _secs("tcs-nqt")
    assert groups(tcs["numerical"]) == {"quant", "di"} and groups(tcs["reasoning"]) == {"reasoning"}
    assert groups(tcs["verbal"]) == {"verbal"} and groups(tcs["advanced"]) == {"quant", "reasoning"}
    assert tcs["advanced"]["levels"] == {"hard": 15}
    inf = _secs("infosys")
    assert E.section_topics(inf["puzzles"]) == ["puzzles"]
    assert groups(inf["logical"]) == {"reasoning"} and "puzzles" not in E.section_topics(inf["logical"])
    assert groups(inf["mathematical"]) == {"quant", "di"} and groups(inf["verbal"]) == {"verbal"}
    acc = _secs("accenture")
    assert groups(acc["verbal"]) == {"verbal"} and groups(acc["reasoning"]) == {"reasoning"}
    assert groups(acc["numerical"]) == {"quant", "di"}
    cog = _secs("cognizant-genc")
    assert groups(cog["numerical"]) == {"quant", "di"} and groups(cog["logical"]) == {"reasoning"}
    assert groups(_secs("capgemini")["english"]) == {"verbal"}
    for tid, sid in (("infosys", "pseudocode"), ("accenture", "pseudocode")):
        assert _secs(tid)[sid]["topics"] == [PSEUDO] and _secs(tid)[sid]["whenAvailable"] is True
    assert acc["ms-office"]["topics"] == ["ms-office"] and acc["ms-office"]["count"] == 12
    assert acc["networking"]["topics"] == ["networking-security", "cloud"] and acc["networking"]["count"] == 11
    assert acc["ms-office"]["whenAvailable"] is True and acc["networking"]["whenAvailable"] is True
    tech = _secs("capgemini")["technical"]
    assert tech["whenAvailable"] is True and (tech["count"], tech["minutes"]) == (40, 40)
    assert [(p.get("topics"), p["count"]) for p in tech["parts"]] == [
        ([PSEUDO], 15),
        (["cs-fundamentals"], 15),
        (["networking-security", "cloud"], 5),
        (["ai-literacy"], 5),
    ]


@pytest.mark.parametrize("seed", [1, 2, 3, 42])
def test_every_company_test_picks_exact_counts_with_no_repeats(seed):
    for tid in COMPANY:
        a = fresh(tid, seed)
        want = [c for _, c, _, _ in rows(tid)]
        got = [1 if s["kind"] == "essay" else len(s.get("items") or s.get("problems")) for s in a["sections"]]
        assert got == want, tid
        ids = [x["qid"] for s in a["sections"] for x in s.get("items", [])]
        ids += [p["pid"] for s in a["sections"] for p in s.get("problems", [])]
        assert len(ids) == len(set(ids)), tid


@pytest.mark.parametrize("seed", [1, 5, 9])
def test_tcs_advanced_is_hard_only_and_puzzles_are_puzzles(seed):
    adv = next(s for s in fresh("tcs-nqt", seed)["sections"] if s["id"] == "advanced")
    assert {x["level"] for x in adv["items"]} == {"hard"}
    assert {_group(x["topic"]) for x in adv["items"]} <= {"quant", "reasoning"}
    inf = {s["id"]: s for s in fresh("infosys", seed)["sections"]}
    assert {x["topic"] for x in inf["puzzles"]["items"]} == {"puzzles"}
    assert "puzzles" not in {x["topic"] for x in inf["logical"]["items"]}
    coding = next(s for s in fresh("tcs-nqt", seed)["sections"] if s["id"] == "coding")
    assert sorted(p["level"] for p in coding["problems"]) == ["easy", "hard", "medium"]


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_wipro_aptitude_is_12_quant_12_logical_12_verbal_in_one_section(seed):
    a = fresh("wipro", seed)
    apt = a["sections"][0]
    assert len(a["sections"]) == 3 and len(apt["items"]) == 36
    blocks = [[_group(x["topic"]) for x in apt["items"][k : k + 12]] for k in (0, 12, 24)]
    assert [set(b) for b in blocks] == [{"quant"}, {"reasoning"}, {"verbal"}]
    for b in (apt["items"][k : k + 12] for k in (0, 12, 24)):
        levels = [x["level"] for x in b]
        assert (levels.count("easy"), levels.count("medium"), levels.count("hard")) == (5, 5, 2)


# ---------- shared timer ----------


def test_a_block_starts_together_and_shares_one_deadline():
    a = fresh("accenture")
    block, coding = a["sections"][:3], a["sections"][3]
    assert [s["block"] for s in a["sections"]] == ["cognitive"] * 3 + [None]
    assert all(s["started_at"] == T0 and s["seconds"] == 90 * 60 for s in block)
    assert coding["started_at"] is None
    assert E.block_range(a, 1) == [0, 1, 2] and E.block_range(a, 3) == [3]
    assert a["blocks"] == {"cognitive": {"name": "Cognitive and technical", "seconds": 5400}}
    v = E.running_view(a, T0 + mins(10))
    assert v["section"]["block"] == "cognitive" and v["section"]["blockSections"] == [0, 1, 2]
    assert [s["block"] for s in v["sections"]] == ["cognitive"] * 3 + [None]
    assert v["section"]["remainingMs"] == 80 * 60 * 1000


def test_moving_inside_the_block_keeps_the_timer_and_answers():
    a = fresh("accenture")
    q0 = a["sections"][0]["items"][0]["qid"]
    E.save_answer(a, 0, q0, {"choice": 1}, T0 + mins(1))
    E.open_section(a, 2, T0 + mins(2))
    assert a["current"] == 2
    v = E.running_view(a, T0 + mins(30))
    assert v["section"]["id"] == "numerical" and v["section"]["remainingMs"] == 60 * 60 * 1000
    E.open_section(a, 0, T0 + mins(31))
    v = E.running_view(a, T0 + mins(31))
    assert v["section"]["id"] == "verbal" and v["section"]["items"][0]["choice"] == 1
    # a save to another section of the block (still on its way after a move) counts
    q1 = a["sections"][1]["items"][0]["qid"]
    E.save_answer(a, 1, q1, {"choice": 2}, T0 + mins(32))
    assert a["sections"][1]["items"][0]["choice"] == 2


def test_the_server_refuses_moves_outside_the_block():
    a = fresh("accenture")
    with pytest.raises(E.MockError) as e:
        E.open_section(a, 3, T0 + mins(1))  # coding starts only when the block ends
    assert e.value.code == "not_in_block"
    with pytest.raises(E.MockError) as e:
        E.save_code(a, 3, a["sections"][3]["problems"][0]["pid"], {"code": "x"}, T0 + mins(1))
    assert e.value.code == "section_not_started"
    with pytest.raises(E.MockError):
        E.open_section(a, 9, T0 + mins(1))
    g = fresh("general-campus")
    with pytest.raises(E.MockError) as e:
        E.open_section(g, 1, T0 + mins(1))  # no block: no moving between sections
    assert e.value.code == "not_in_block"
    E.open_section(g, 0, T0 + mins(1))  # the current section itself is fine


def test_the_block_auto_advances_at_its_deadline_and_never_reopens():
    a = fresh("accenture")
    E.open_section(a, 1, T0 + mins(5))
    assert not E.advance(a, T0 + mins(89.9))
    assert E.advance(a, T0 + mins(90))
    assert a["current"] == 3
    assert all(s["ended_by"] == "time" and s["ended_at"] == T0 + mins(90) for s in a["sections"][:3])
    assert a["sections"][3]["started_at"] == T0 + mins(90)
    with pytest.raises(E.MockError) as e:
        E.open_section(a, 0, T0 + mins(91))
    assert e.value.code == "not_in_block"
    # a save on its way within the grace still counts; after it, refused
    q = a["sections"][2]["items"][0]["qid"]
    E.save_answer(a, 2, q, {"choice": 0}, T0 + mins(90) + timedelta(seconds=5))
    with pytest.raises(E.MockError) as e:
        E.save_answer(a, 2, q, {"choice": 1}, T0 + mins(90) + timedelta(seconds=11))
    assert e.value.code == "time_up"


def test_away_for_the_whole_block_moves_on_by_the_server_clock():
    a = fresh("accenture")
    E.advance(a, T0 + mins(100))  # nobody asked for 100 minutes
    assert a["current"] == 3 and E.remaining_ms(a, T0 + mins(100)) == 35 * 60 * 1000


def test_submitting_inside_a_block_ends_the_whole_block():
    a = fresh("accenture")
    E.open_section(a, 1, T0 + mins(3))
    E.submit_section(a, 1, T0 + mins(20))
    assert a["current"] == 3 and a["sections"][3]["started_at"] == T0 + mins(20)
    assert [s["ended_by"] for s in a["sections"][:3]] == ["submit"] * 3
    with pytest.raises(E.MockError):
        E.submit_section(a, 0, T0 + mins(21))


def test_block_sections_report_their_share_of_the_shared_time():
    a = fresh("accenture")
    items = a["sections"][0]["items"]
    E.save_answer(a, 0, items[0]["qid"], {"choice": 0, "seconds": 120}, T0 + mins(2))
    E.save_answer(a, 0, items[1]["qid"], {"choice": 0, "seconds": 60}, T0 + mins(3))
    E.submit_section(a, 0, T0 + mins(40))
    E.submit_section(a, 3, T0 + mins(41))
    r = E.report_view(a)
    s = {x["id"]: x for x in r["sections"]}
    assert s["verbal"]["usedSeconds"] == 180 and s["verbal"]["block"] == "cognitive"
    assert s["coding"]["usedSeconds"] == 60 and s["coding"]["block"] is None
    assert r["blocks"]["cognitive"]["seconds"] == 5400


# ---------- SQL questions ----------


def _sql_attempt(seed: int = 3) -> tuple[dict, int, dict, dict]:
    a = fresh("cognizant-genc", seed)
    idx = next(i for i, s in enumerate(a["sections"]) if s["kind"] == "coding")
    code = next(p for p in a["sections"][idx]["problems"] if p["type"] == "code")
    sql = next(p for p in a["sections"][idx]["problems"] if p["type"] == "sql")
    for i in range(idx):
        E.submit_section(a, i, T0 + mins(i + 1))
    return a, idx, code, sql


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_the_coding_and_sql_section_has_one_of_each(seed):
    a, idx, code, sql = _sql_attempt(seed)
    sec = a["sections"][idx]
    assert [p["type"] for p in sec["problems"]] == ["code", "sql"]
    assert code["pid"] in E.bank()["problemById"] and code["level"] == "medium"
    assert sql["pid"] in E.bank()["sqlById"] and sql["level"] == "medium" and sql["lang"] == "sqlite"
    assert sql["topic"] in {"filtering", "joins", "aggregates", "subqueries"}
    assert sec["seconds"] == 60 * 60
    v = E.running_view(a, T0 + mins(5))
    assert [p["type"] for p in v["section"]["problems"]] == ["code", "sql"]


def test_sql_is_sqlite_only_and_must_be_in_the_attempt():
    a, idx, code, sql = _sql_attempt()
    at = T0 + mins(4)
    with pytest.raises(E.MockError) as e:
        E.save_code(a, idx, sql["pid"], {"lang": "python", "code": "print(1)"}, at)
    assert e.value.code == "bad_lang"
    with pytest.raises(E.MockError) as e:
        E.save_code(a, idx, code["pid"], {"lang": "sqlite", "code": "SELECT 1"}, at)
    assert e.value.code == "bad_lang"
    other = next(p["id"] for p in E.bank()["sqlProblems"] if p["id"] != sql["pid"])
    with pytest.raises(E.MockError) as e:
        E.save_code(a, idx, other, {"lang": "sqlite", "code": "SELECT 1"}, at)
    assert e.value.code == "not_found"


def test_sql_results_are_clipped_and_marked_per_dataset():
    a, idx, code, sql = _sql_attempt()
    at = T0 + mins(4)
    result = {
        "passed": 2, "total": 3, "verdict": "accepted",  # the browser cannot claim accepted with a dataset failing
        "cases": [
            {"ok": True, "input": "Sample rows", "expected": "4 rows, 2 columns", "got": "4 rows, 2 columns"},
            {"ok": True, "input": "Hidden test 1/2", "expected": "3 rows, 2 columns", "got": "3 rows, 2 columns"},
            {"ok": False, "input": "Hidden test 2/2", "expected": "5 rows, 2 columns", "got": "x" * 999},
        ],
    }  # fmt: skip
    q = "SELECT name, city FROM employees WHERE city = 'Pune';"
    p = E.save_code(a, idx, sql["pid"], {"lang": "sqlite", "code": q, "result": result}, at)
    assert p["result"]["verdict"] == "wrong" and len(p["result"]["cases"][2]["got"]) == E.MAX_TEXT
    E.save_code(a, idx, code["pid"], {"lang": "python", "code": "x", "result": {"passed": 10, "total": 10,
                                                                               "verdict": "accepted"}}, at)  # fmt: skip
    E.submit_section(a, idx, at)
    r = E.report_view(a)
    sec = next(s for s in r["sections"] if s["kind"] == "coding")
    got = {p["type"]: p for p in sec["problems"]}
    assert got["sql"]["code"] == q and got["sql"]["lang"] == "sqlite"
    assert got["sql"]["marks"] == 6 and got["sql"]["max"] == 10  # floor(10 * 2 / 3)
    assert [c["input"] for c in got["sql"]["result"]["cases"]] == ["Sample rows", "Hidden test 1/2", "Hidden test 2/2"]
    assert got["code"]["marks"] == 10
    assert sec["score"] == 16 and sec["max"] == 20 and sec["right"] == 1
    kinds = {t["kind"]: t for t in r["topics"] if t["kind"] in ("sql", "coding")}
    assert kinds["sql"]["topic"] == sql["topic"] and (kinds["sql"]["answered"], kinds["sql"]["right"]) == (1, 0)
    assert kinds["sql"]["weak"] is False  # one submitted problem is too few to call a topic weak
    assert kinds["coding"]["weak"] is False


def test_an_old_attempt_without_problem_types_still_reads():
    a = fresh("general-campus")
    for p in a["sections"][3]["problems"]:
        p.pop("type")
    E.advance(a, T0 + mins(500))
    r = E.report_view(a)
    assert {p["type"] for p in r["sections"][3]["problems"]} == {"code"}


# ---------- sections that wait for the bank ----------


def test_without_pseudocode_in_the_bank_its_sections_are_left_out():
    assert not WAITING & {t["id"] for t in E.bank()["topics"]}
    waits = (("infosys", "pseudocode"), ("accenture", "pseudocode"), ("accenture", "ms-office"),
             ("accenture", "networking"), ("capgemini", "technical"))  # fmt: skip
    for tid, sid in waits:
        t = E.catalog()[tid]
        assert sid not in [s["id"] for s in E.live_sections(t)]
        assert sid not in [s["id"] for s in fresh(tid)["sections"]]
        assert E.shortfalls(_secs(tid)[sid])
    assert E.shortfalls(_secs("infosys")["pseudocode"]) == [f"no topic {PSEUDO}", "no questions"]
    net = ["no topic networking-security", "no topic cloud", "no questions"]
    assert E.shortfalls(_secs("accenture")["networking"]) == net


def test_a_bank_with_pseudocode_switches_the_sections_on(with_pseudocode):
    assert E.check_catalog() == []
    assert rows("infosys") == [
        ("Logical reasoning", 15, 25, None),
        ("Mathematical ability", 10, 35, None),
        ("Verbal ability", 20, 20, None),
        ("Pseudocode", 5, 10, None),
        ("Puzzles", 4, 10, None),
        ("Essay", 1, 20, None),
    ]
    assert rows("accenture") == [
        ("Verbal ability", 17, 90, "cognitive"),
        ("Reasoning ability", 18, 90, "cognitive"),
        ("Numerical ability", 15, 90, "cognitive"),
        ("Pseudocode", 18, 90, "cognitive"),
        ("Coding", 2, 45, None),
    ]
    # Capgemini's technical section also needs the other technical topics, so it keeps waiting
    assert rows("capgemini") == [("English", 30, 30, None), ("Coding", 2, 45, None)]
    ni = {tid: E.test_view(E.catalog()[tid])["notIncluded"] for tid in ("infosys", "accenture", "capgemini")}
    assert ni == {
        "infosys": [],
        "accenture": ["MS Office", "Networking, Security and Cloud"],
        "capgemini": ["Technical", "Game-based test", "Behavioural"],
    }
    a = fresh("accenture")
    assert E.block_range(a, 0) == [0, 1, 2, 3] and a["sections"][3]["started_at"] == T0
    assert {x["topic"] for x in a["sections"][3]["items"]} == {PSEUDO} and len(a["sections"][3]["items"]) == 18
    inf = {s["id"]: s for s in fresh("infosys")["sections"]}
    levels = [x["level"] for x in inf["pseudocode"]["items"]]
    assert (levels.count("easy"), levels.count("medium"), levels.count("hard")) == (2, 2, 1)
    assert E.test_view(E.catalog()["capgemini"])["questions"] == 30 + 2


def test_a_thin_topic_keeps_a_section_off(with_pseudocode, monkeypatch):
    thin = copy.deepcopy(with_pseudocode)
    thin["questions"] = [q for q in thin["questions"] if not (q["topic"] == PSEUDO and q["level"] == "hard")]
    fake = E.index_bank(thin)
    monkeypatch.setattr(E, "bank", lambda: fake)
    assert "Pseudocode" in E.test_view(E.catalog()["infosys"])["notIncluded"]
    assert "Pseudocode" in E.test_view(E.catalog()["accenture"])["notIncluded"]
    assert E.check_catalog() == []  # waiting is not an error


def test_the_outline_marks_the_whole_block_current():
    a = fresh("accenture")
    E.open_section(a, 1, T0 + mins(1))
    v = E.running_view(a, T0 + mins(1))
    assert [s["state"] for s in v["sections"]] == ["current", "current", "current", "upcoming"]
    assert v["section"]["index"] == 1


def _real_bank(monkeypatch) -> dict:
    real = E.index_bank(json.loads((E.HERE / "bank.json").read_text(encoding="utf-8")))
    monkeypatch.setattr(E, "bank", lambda: real)
    return real


def test_the_real_bank_switches_every_waiting_section_on(monkeypatch):
    real = _real_bank(monkeypatch)
    assert E.check_catalog() == []
    assert sum(q["topic"] == PSEUDO for q in real["questions"]) == 300
    ni = {tid: E.test_view(E.catalog()[tid])["notIncluded"] for tid in ("infosys", "accenture", "capgemini")}
    assert ni == {"infosys": [], "accenture": [], "capgemini": ["Game-based test", "Behavioural"]}
    assert ("Pseudocode", 5, 10, None) in rows("infosys")
    assert rows("accenture") == [
        ("Verbal ability", 17, 90, "cognitive"),
        ("Reasoning ability", 18, 90, "cognitive"),
        ("Numerical ability", 15, 90, "cognitive"),
        ("Pseudocode", 18, 90, "cognitive"),
        ("MS Office", 12, 90, "cognitive"),
        ("Networking, Security and Cloud", 11, 90, "cognitive"),
        ("Coding", 2, 45, None),
    ]
    assert rows("capgemini") == [("English", 30, 30, None), ("Technical", 40, 40, None), ("Coding", 2, 45, None)]
    assert E.test_view(E.catalog()["capgemini"])["questions"] == 30 + 40 + 2
    for tid, sid in (("infosys", "pseudocode"), ("accenture", "pseudocode")):
        sec = next(s for s in fresh(tid, 3)["sections"] if s["id"] == sid)
        assert {x["topic"] for x in sec["items"]} == {PSEUDO}
        assert all(E.question_view(x["qid"]).get("code") for x in sec["items"])


@pytest.mark.parametrize("seed", [1, 2, 3, 42])
def test_the_real_bank_fills_the_accenture_technical_sections(monkeypatch, seed):
    _real_bank(monkeypatch)
    a = fresh("accenture", seed)
    secs = {s["id"]: s for s in a["sections"]}
    assert E.block_range(a, 0) == [0, 1, 2, 3, 4, 5]
    assert len(secs["ms-office"]["items"]) == 12 and {x["topic"] for x in secs["ms-office"]["items"]} == {"ms-office"}
    net = secs["networking"]["items"]
    assert len(net) == 11 and {x["topic"] for x in net} <= {"networking-security", "cloud"}
    qids = [x["qid"] for s in a["sections"] for x in s.get("items", [])]
    assert len(qids) == len(set(qids))


@pytest.mark.parametrize("seed", [1, 2, 3, 42])
def test_the_real_bank_fills_capgemini_technical_in_its_four_parts(monkeypatch, seed):
    _real_bank(monkeypatch)
    sec = next(s for s in fresh("capgemini", seed)["sections"] if s["id"] == "technical")
    items = sec["items"]
    assert len(items) == 40 and len({x["qid"] for x in items}) == 40
    topics = [x["topic"] for x in items]
    count = lambda ts: sum(t in ts for t in topics)  # noqa: E731
    assert count({PSEUDO}) == 15 and count({"cs-fundamentals"}) == 15
    assert count({"networking-security", "cloud"}) == 5 and count({"ai-literacy"}) == 5
    for x in items:  # what the test shows never carries the answer
        assert "answer" not in E.question_view(x["qid"])


def test_submit_test_inside_a_block_ends_the_block_and_the_rest():
    a = fresh("accenture")
    E.open_section(a, 2, T0 + mins(4))  # sections 0 and 1 of the block are open but not on screen
    E.submit_test(a, T0 + mins(20))
    assert a["status"] == "finished"
    assert [s["ended_by"] for s in a["sections"]] == ["submit"] * 4
    assert all(s["ended_at"] == T0 + mins(20) for s in a["sections"])
    coding = E.report_view(a)["sections"][3]
    assert coding["score"] == 0 and coding["usedSeconds"] == 0


def test_card_lines_have_no_stale_not_ready_wording():
    for tid in E.catalog():
        line = E.catalog()[tid].get("line", "").lower()
        assert "once it is ready" not in line and "once the bank" not in line, tid
