"""The Beginner Contest with no database (runs with `pytest --noconftest`): the Saturday 6:00-7:00 pm IST slot and its
IST boundaries, the kind (basics source, not rated, smaller activity points, beginner audience), no Hard problems, the
beginner-only check (decided from records before the contest's IST day), the basics source's judging and output
compare (the Programming basics rules and messages, scripts/basics/compare_cases.json), hidden-until-start views, and
the seeded first contest: original problems, kept out of frontend/src, every reference solution run against every
test. Fake people and data only."""

import asyncio
import json
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.contests import basics_source as BS
from app.contests import beginner as BG
from app.contests import kinds as K
from app.contests import rules as RU
from app.contests import scoring as S
from app.contests import sources as SR
from app.contests.beginner_seed import PROBLEMS, SEED
from app.contests.schedule import ist_day, ist_text
from app.core.time import IST
from app.trust.code.providers import CaseResult

ROOT = Path(__file__).resolve().parents[2]


def ist(y, m, d, hh=0, mm=0, ss=0) -> datetime:
    return datetime(y, m, d, hh, mm, ss, tzinfo=IST).astimezone(UTC)


# ---------- schedule (IST) ----------


def test_saturday_6pm_ist_for_one_hour():
    s = BG.WEEKLY_BEGINNER
    start, end = s.at("2026-12-12")  # a Saturday
    assert start == datetime(2026, 12, 12, 12, 30, tzinfo=UTC)
    assert end == ist(2026, 12, 12, 19) and end - start == timedelta(hours=1)
    assert ist_text(start) == "Sat 12 Dec, 6:00 pm IST"
    with pytest.raises(ValueError):
        s.at("2026-12-13")  # a Sunday


def test_next_and_current_slot_at_the_ist_boundaries():
    s = BG.WEEKLY_BEGINNER
    assert s.next_start(ist(2026, 12, 8, 10))[0] == ist(2026, 12, 12, 18)  # Tuesday: this Saturday
    assert s.next_start(ist(2026, 12, 12, 17, 59, 59))[0] == ist(2026, 12, 12, 18)
    assert s.next_start(ist(2026, 12, 12, 18))[0] == ist(2026, 12, 12, 18)  # exactly 6 pm: today's
    assert s.next_start(ist(2026, 12, 12, 18, 0, 1))[0] == ist(2026, 12, 19, 18)
    # Friday 19:00 UTC is already Saturday 00:30 IST: that Saturday evening, by the IST day
    assert s.next_start(datetime(2026, 12, 11, 19, 0, tzinfo=UTC))[0] == ist(2026, 12, 12, 18)
    # Saturday 18:45 UTC is Sunday 00:15 IST: next Saturday
    assert s.next_start(datetime(2026, 12, 12, 18, 45, tzinfo=UTC))[0] == ist(2026, 12, 19, 18)
    assert s.current_or_next(ist(2026, 12, 12, 18, 59, 59))[0] == ist(2026, 12, 12, 18)  # running
    assert s.current_or_next(ist(2026, 12, 12, 19))[0] == ist(2026, 12, 19, 18)  # ended exactly now
    assert ist_day(s.at("2026-12-12")[0]) == "2026-12-12"


def test_the_kind_plugs_into_the_core():
    k = K.get("beginner")
    assert k is BG.BEGINNER and k in K.weekly()
    assert (k.source, k.scoring, k.audience, k.minutes, k.problems) == ("basics", "solved_time", "beginner", 60, 4)
    assert k.extra["rated"] is False  # not rated (C3's rating pass skips it)
    assert k.title_for("2026-12-12") == "Beginner Contest, 12 Dec 2026"
    assert SR.get("basics") is BS.BASICS
    assert k.extra["entry_check"] is BG.entry_check and k.extra["activity_points"] is BG.activity_points


def test_points_lower_than_the_coding_contest_and_no_hard():
    assert BG.LEVELS == ("easy", "easy", "medium", "medium") and "hard" not in BG.LEVELS
    assert BG.POINTS == (2, 2, 3, 3)
    assert max(BG.POINTS) < 7 and sum(BG.POINTS) < 3 + 4 + 5 + 7  # the Weekly Coding Contest's points
    assert [p["level"] for p in PROBLEMS] == list(BG.LEVELS)
    assert [p["points"] for p in PROBLEMS] == list(BG.POINTS)


def test_smaller_activity_points():
    assert BG.activity_points(None, 10, 5) == 0  # did not take part
    assert BG.activity_points(1, 10, 10) == 30  # top 10%, no top-3 bonus
    assert BG.activity_points(2, 10, 10) == 20
    assert BG.activity_points(1, 10, 0) == 20  # the bonus needs a problem solved
    assert BG.activity_points(11, 101, 2) == 30 and BG.activity_points(12, 101, 2) == 20  # ceil(101 / 10) = 11
    for r in (1, 2, 3):
        assert BG.activity_points(r, 50, 10) < S.activity_points(r, 50, 10)


# ---------- no Hard problems ----------


def basics_problem(**kw):
    return {**PROBLEMS[0], "source": "basics", **kw}


def test_a_hard_problem_is_refused():
    assert BS.BASICS.check(basics_problem()) == []
    assert any("no Hard" in x for x in BS.BASICS.check(basics_problem(level="hard")))
    assert BS.BASICS.check(basics_problem(points=11))
    assert BS.BASICS.check(basics_problem(hidden=PROBLEMS[0]["hidden"][:2]))
    assert BS.BASICS.check(basics_problem(reference={"c": "int main(){}"}))  # the sandbox has no C


def test_contest_check_needs_four_basics_problems_none_hard():
    four = [{**p, "source": "basics"} for p in PROBLEMS]
    assert BG.check_contest(four) == []
    hard = [*four[:3], {**four[3], "level": "hard"}]
    assert "A Beginner Contest has no Hard problems." in BG.check_contest(hard)
    assert any("exactly 4" in x for x in BG.check_contest(four[:3]))
    coding = [*four[:3], {**four[3], "source": "coding"}]
    assert any("Programming basics" in x for x in BG.check_contest(coding))


# ---------- beginner only (server side) ----------


def test_refusal_uses_new_to_coding_as_of_the_contest_day(monkeypatch):
    from app.seek import daily

    asked = []

    async def fake(db, uid, day):
        asked.append((uid, day))
        return uid == "new-1"

    monkeypatch.setattr(daily, "_new_coder", fake)
    c = {"_id": "beginner-2026-12-12", "start_at": ist(2026, 12, 12, 18), "end_at": ist(2026, 12, 12, 19)}
    assert asyncio.run(BG.refusal(None, "new-1", c)) is None
    why = asyncio.run(BG.refusal(None, "coder-1", c))
    assert why == BG.REFUSED and "new to coding" in why
    assert asked == [("new-1", "2026-12-12"), ("coder-1", "2026-12-12")]  # records before the contest's IST day


# ---------- the basics source: compare and judging ----------


def test_compare_matches_the_programming_basics_cases():
    path = ROOT / "scripts/basics/compare_cases.json"
    if not path.exists():
        pytest.skip("scripts/basics is not in this checkout")
    cases = json.loads(path.read_text())
    assert len(cases) >= 10
    for c in cases:
        assert BS.compare(c["expected"], c["got"]) == (c["ok"], c["message"]), c


def test_compare_rules():
    assert BS.compare("Fee: 6\n", "Fee: 6") == (True, "")  # one final new line ignored
    assert BS.compare("Fee: 6\n", "Fee: 6   \t\n") == (True, "")  # spaces at the end ignored
    assert BS.compare("a\r\nb\r\n", "a\nb\n") == (True, "")
    ok, msg = BS.compare("Fee: 6\n", "Fee: 6\n\n")  # a second final new line is a real blank line
    assert not ok and msg == "Expected 1 line but you printed 2 lines. The extra line 2 is a blank line."
    ok, msg = BS.compare("Fee: 6\n", "fee: 6\n")
    assert not ok and "case-sensitive" in msg
    assert not BS.compare("Fee: 6\n", " Fee: 6\n")[0]  # leading spaces count


class FakeSandbox:
    """Runs nothing: prints what the code names (right / extra blank line / wrong case / crash...)."""

    key, label, test = "fake", "fake", True

    def __init__(self):
        self.calls = []

    async def run(self, source, language, cases, limits):
        self.calls.append((language, len(cases)))
        if source == "ce":
            return [CaseResult("compile_error", "", "Main.java:3: error: ';' expected") for _ in cases]
        if source == "crash":
            return [CaseResult("runtime_error", "", "ValueError: invalid literal") for _ in cases]
        if source == "blank":
            return [CaseResult("ran", c.expected + "\n") for c in cases]
        if source == "hidden":
            return [CaseResult("ran", c.expected if i < 2 else "Fee: -1\n") for i, c in enumerate(cases)]
        if source == "short":
            return [CaseResult("ran", c.expected) for c in cases[:1]]
        return [CaseResult("ran", c.expected.rstrip("\n") + "  ") for c in cases]


def judge(code, samples_only=False, lang="python"):
    box = FakeSandbox()
    v = asyncio.run(BS.BASICS.judge(PROBLEMS[0], {"language": lang, "code": code}, SR.Judge(box), samples_only))
    return v, box


def test_judge_runs_in_the_sandbox_samples_only_or_all():
    v, box = judge("right", samples_only=True)
    assert v.accepted and (v.passed, v.total) == (2, 2) and box.calls == [("python", 2)]
    v, box = judge("right")
    assert v.accepted and (v.passed, v.total) == (7, 7) and v.message == ""
    assert len(v.samples) == 2 and all(s["passed"] for s in v.samples)  # only the visible samples come back


def test_judge_messages_are_clear_and_hidden_tests_stay_hidden():
    v, _ = judge("blank")
    assert v.verdict == "wrong" and v.penalised
    assert v.message == "Sample 1: Expected 1 line but you printed 2 lines. The extra line 2 is a blank line."
    v, _ = judge("hidden")
    assert v.verdict == "wrong" and v.message == BS.HIDDEN_FAILED and v.passed == 2
    out = json.dumps(v.out())
    for t in PROBLEMS[0]["hidden"]:
        assert json.dumps(t["expected"]) not in out and json.dumps(t["stdin"]) not in out
    v, _ = judge("ce")
    assert v.verdict == "compile_error" and not v.penalised and "did not compile" in v.message
    assert "expected" in v.error
    v, _ = judge("crash")
    assert v.verdict == "runtime_error" and v.penalised and "stopped with an error" in v.message
    v, _ = judge("short")
    assert v.verdict == "runtime_error"
    v, box = judge("right", lang="c")
    assert v.verdict == "compile_error" and box.calls == []  # never sent to the sandbox
    assert "message" in v.out() and v.out()["verdict"] == "compile_error"


def test_publish_gate_runs_every_reference():
    box = FakeSandbox()
    r = asyncio.run(BS.BASICS.validate({**PROBLEMS[1], "source": "basics"}, SR.Judge(box)))
    assert r["ok"] and set(r["languages"]) == {"python", "javascript", "java", "cpp"}


# ---------- hidden until start ----------


START = ist(2026, 12, 12, 18)
END = START + timedelta(hours=1)
SECRET_KEYS = RU.LIVE_KEYS | RU.ENDED_KEYS | RU.NEVER_KEYS


def seeded():
    c, probs = BG.seed_docs(ist(2026, 12, 8, 10))
    return c, probs


def keys_of(view):
    return {k for p in view["problems"] for k in p} | {k for p in view["outline"] for k in p}


def test_seed_is_the_next_saturday_slot():
    c, probs = seeded()
    assert c["_id"] == "beginner-2026-12-12" and (c["start_at"], c["end_at"]) == (START, END)
    assert c["status"] == "published" and c["kind"] == "beginner" and c["seed"] == SEED
    assert c["problems"] == [p["_id"] for p in probs] == [f"beginner-2026-12-12-{x}" for x in "abcd"]
    assert all(p["source"] == "basics" and p["contest_id"] == c["_id"] for p in probs)
    assert BG.check_contest(probs) == []


def test_nothing_of_a_problem_before_the_start():
    c, probs = seeded()
    for who in ({"eligible": True, "registered": True}, {"eligible": False, "registered": False}):
        v = BG.view(c, probs, START - timedelta(seconds=1), **who)
        assert v["phase"] == "upcoming" and v["problems"] == []
        assert not keys_of(v) & SECRET_KEYS
        text = json.dumps(v)
        for p in PROBLEMS:
            assert p["title"] not in text and p["statement"][:40] not in text
        assert [o["level"] for o in v["outline"]] == list(BG.LEVELS)
    assert BG.view(c, probs, START - timedelta(hours=2), eligible=True, registered=False)["canRegister"]


def test_live_only_for_registered_beginners_and_never_hidden_tests():
    c, probs = seeded()
    at = START + timedelta(minutes=5)
    v = BG.view(c, probs, at, eligible=True, registered=True)
    assert v["phase"] == "live" and len(v["problems"]) == 4 and v["secondsLeft"] == 55 * 60
    assert v["problems"][0]["title"] == "Late library book" and v["problems"][0]["basics"]
    assert not keys_of(v) & (RU.ENDED_KEYS | RU.NEVER_KEYS)
    assert v["problems"][0]["hiddenCount"] == 5 and "Fee: 479" not in json.dumps(v)
    assert BG.view(c, probs, at, eligible=True, registered=False)["problems"] == []
    other = BG.view(c, probs, at, eligible=False, registered=False)
    assert other["problems"] == [] and other["note"] == BG.NOTE and not other["canRegister"]
    assert not BG.view(c, probs, at, eligible=True, registered=False)["canRegister"]  # closed at the start


def test_after_the_end_anyone_can_practise_with_solutions():
    c, probs = seeded()
    v = BG.view(c, probs, END, eligible=False, registered=False)
    assert v["phase"] == "ended" and v["practice"] and len(v["problems"]) == 4
    assert v["problems"][2]["solutions"]["python"] and v["problems"][2]["explanation"]
    assert not keys_of(v) & RU.NEVER_KEYS


def test_ensure_seed_is_idempotent():
    class Coll:
        def __init__(self):
            self.docs = {}

        async def find_one(self, q, proj=None):
            return next((d for d in self.docs.values() if all(d.get(k) == v for k, v in q.items())), None)

        async def insert_one(self, d):
            from pymongo.errors import DuplicateKeyError

            if d["_id"] in self.docs:
                raise DuplicateKeyError("dup")
            self.docs[d["_id"]] = d

    db = {"contests": Coll(), "contest_problems": Coll()}
    BG._seeded = False
    try:
        asyncio.run(BG.ensure_seed(db, ist(2026, 12, 8, 10)))
        BG._seeded = False
        asyncio.run(BG.ensure_seed(db, ist(2026, 12, 20, 10)))  # a later run never makes a second seeded contest
    finally:
        BG._seeded = False
    assert list(db["contests"].docs) == ["beginner-2026-12-12"] and len(db["contest_problems"].docs) == 4


# ---------- the seeded problems: original, server-side, verified ----------


def bank_texts():
    out = set()
    for f in sorted((ROOT / "frontend/src/content/basics").rglob("*.json")):
        data = json.loads(f.read_text())
        probs = data.get("problems") if isinstance(data, dict) else None
        items = probs.values() if isinstance(probs, dict) else (probs or [])
        for p in items:
            if isinstance(p, dict):
                for k in ("title", "text"):
                    if isinstance(p.get(k), str):
                        out.add(p[k].strip().casefold())
    return out


def test_seed_problems_are_original_and_not_in_the_frontend():
    bank = bank_texts()
    if not bank:
        pytest.skip("the frontend basics bank is not in this checkout")
    for p in PROBLEMS:
        assert p["title"].casefold() not in bank and p["statement"].strip().casefold() not in bank
    for f in (ROOT / "frontend/src").rglob("*"):
        if f.is_file() and f.suffix in (".js", ".jsx", ".json"):
            text = f.read_text(errors="ignore")
            for p in PROBLEMS:
                assert p["statement"][:60] not in text, f
                assert p["reference"]["python"] not in text, f


def run_ref(lang, code, stdin, tmp):
    if lang == "python":
        cmd = ["python3", "-c", code]
    elif lang == "javascript":
        cmd = ["node", "-e", code]
    elif lang == "cpp":
        exe = tmp / "main"
        if not exe.exists():
            (tmp / "main.cpp").write_text(code)
            subprocess.run(["g++", "-O1", "-o", str(exe), str(tmp / "main.cpp")], check=True, capture_output=True)
        cmd = [str(exe)]
    else:
        if not (tmp / "Main.class").exists():
            (tmp / "Main.java").write_text(code)
            subprocess.run(["javac", "-d", str(tmp), str(tmp / "Main.java")], check=True, capture_output=True)
        cmd = ["java", "-cp", str(tmp), "Main"]
    r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


TOOL = {"python": "python3", "javascript": "node", "cpp": "g++", "java": "javac"}


@pytest.mark.parametrize("lang", ["python", "javascript", "cpp", "java"])
def test_every_seed_reference_solution_passes_every_test(lang, tmp_path):
    if not shutil.which(TOOL[lang]):
        if lang == "python":
            raise AssertionError("python3 is needed")
        pytest.skip(f"{TOOL[lang]} is not installed here")
    for i, p in enumerate(PROBLEMS):
        assert BS.BASICS.check({**p, "source": "basics"}) == [], p["title"]
        assert set(p["reference"]) == {"python", "javascript", "java", "cpp"}
        work = tmp_path / str(i)
        work.mkdir()
        for t in [*p["samples"], *p["hidden"]]:
            got = run_ref(lang, p["reference"][lang], t["stdin"], work)
            assert BS.compare(t["expected"], got) == (True, ""), (p["title"], t["stdin"], got)
            assert got == t["expected"], (p["title"], t["stdin"])  # exact, not just within the compare rule


def test_entry_check_takes_the_user_document():
    import asyncio

    seen = {}

    async def fake(db, uid, c):
        seen["uid"] = uid
        return None

    orig = BG.refusal
    BG.refusal = fake
    try:
        assert asyncio.run(BG.entry_check(None, {"_id": "u1"}, {})) is None
    finally:
        BG.refusal = orig
    assert seen["uid"] == "u1"
