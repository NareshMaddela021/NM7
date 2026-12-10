"""Mock company tests: the rules, with no database (the router loads an attempt, calls these, and saves it back).

A test (catalog.json) is an ordered list of sections. A section has its own time and question source:
  aptitude / verbal  `count` multiple-choice questions from the aptitude topics of `groups` (or the listed `topics`),
                     40 / 40 / 20 easy / medium / hard unless `levels` says otherwise (for example {"hard": 15}).
                     With `parts` (each with its own groups / topics, count and optional levels) the section is made
                     of those parts in turn, for example 12 quant, 12 logical and 12 verbal questions in one section.
  coding             `levels` coding problems (for example {"easy": 1, "medium": 1}), each from a different topic, and
                     `sql` SQL practice problems (SQLite, optionally only from `sqlTopics`). Both run in the browser
                     with the practice judges; the server checks the problem is in the attempt and clips the result.
  essay              one essay on a topic picked from the Written English topics (app/seek/essay/topics.json, not the
                     multiple-choice bank), worth `marks`. Its score is the AI's overall score out of 10 scaled to
                     the marks; until the AI has marked it (or when today's AI checks are used up or the AI is
                     unavailable) the basic checks' score out of 10 is used instead (app/seek/essay/checks.py). The
                     router runs the AI check once the test is over (`essay_followup` in router.py) and stores the
                     result with `set_essay_check`.

A section with `whenAvailable` is built only when the question bank can fill it (its topic is in bank.json with enough
questions at each level). Until then it is left out and listed under "Not included yet" (`not_included`), so a new
aptitude topic (for example Pseudocode) switches its sections on with no code change.

Shared timers: sections with the same `block` (one of the test's `blocks`, each with its own minutes) share one
deadline. They start together, the person can move between them (`open_section`) until the block's time is over, and
submitting or the time running out ends all of them at once. Block sections must sit next to each other.

Timing is the server's: a section (or block) starts when the one before it ends (a submitted section: at the submit; a
section whose time ran out: at its deadline, so the clock never stops while the person is away), its deadline is its
start plus its time, and `advance` closes every section whose deadline has passed. Answers saved after a deadline plus
GRACE (network delay) are refused; a finished section never opens again. Right answers are only in `report_view`,
which needs a finished attempt; `running_view` sends questions without them.

Honesty counts (tab switches, full-screen exits) are warnings only: they never submit or reject anything.
"""

import json
import math
import random
from copy import deepcopy
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Any

from app.seek.essay import checks as essay_checks
from app.seek.essay import content as essay_content

HERE = Path(__file__).resolve().parent
GRACE = timedelta(seconds=10)
LEVELS = ("easy", "medium", "hard")
PLAN = {"easy": 40, "medium": 40, "hard": 20}  # per aptitude topic (frontend/src/content/aptitude/topics.json)
MCQ = ("aptitude", "verbal")
ESSAY = "essay"
KINDS = (*MCQ, "coding", ESSAY)
ESSAY_MARKS = 10  # an essay section's marks unless the catalog says `marks`
CODING_MARKS = 10  # one coding or SQL problem; part marks by the share of tests (datasets) passed
MAX_CASES = 30
MAX_TEXT = 300
WEAK_PCT = 60  # a topic under 60% right (of the questions answered in it) is a weak topic
WEAK_MIN_ANSWERED = 2  # a topic needs at least this many answered questions to be called weak
WEAK_MAX = 5  # the report shows at most this many weak topics
SQL_LANG = "sqlite"  # SQL questions in a mock test are SQLite only


class MockError(Exception):
    """A request the rules refuse: status, code and a plain message (the router turns it into an ApiError)."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


# ---------- data ----------


@cache
def bank() -> dict[str, Any]:
    b = json.loads((HERE / "bank.json").read_text(encoding="utf-8"))
    return index_bank(b)


def index_bank(b: dict[str, Any]) -> dict[str, Any]:
    """Adds the lookups the rules use (also used by the tests to build a fake bank)."""
    b.setdefault("sqlProblems", [])
    b.setdefault("basicsTopics", [])
    b.setdefault("basicsProblems", [])  # Programming basics: points and Daily practice only, never in a mock test
    b.setdefault("basicsCheckpoints", {})
    b["byId"] = {q["id"]: q for q in b["questions"]}
    b["problemById"] = {p["id"]: p for p in b["codingProblems"]}
    b["sqlById"] = {p["id"]: p for p in b["sqlProblems"]}
    return b


@cache
def catalog() -> dict[str, dict[str, Any]]:
    tests = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))["tests"]
    return {t["id"]: t for t in tests}


def test_of(test_id: str) -> dict[str, Any]:
    t = catalog().get(test_id)
    if not t:
        raise MockError(404, "not_found", "This test isn't here.")
    return t


def parts_of(sec: dict[str, Any]) -> list[dict[str, Any]]:
    """A multiple-choice section's parts: its `parts`, or the section itself as one part."""
    if sec.get("parts"):
        return sec["parts"]
    return [{k: sec[k] for k in ("groups", "topics", "count", "levels") if k in sec}]


def part_topics(part: dict[str, Any]) -> list[str]:
    """The live aptitude topics a part draws from, in the order of topics.json."""
    b = bank()
    want = set(part.get("topics") or [])
    groups = set(part.get("groups") or [])
    return [t["id"] for t in b["topics"] if t["live"] and (t["id"] in want or t["group"] in groups)]


def section_topics(sec: dict[str, Any]) -> list[str]:
    """Every live aptitude topic a multiple-choice section draws from (all its parts), in the order of topics.json."""
    ids = {x for part in parts_of(sec) for x in part_topics(part)}
    return [t["id"] for t in bank()["topics"] if t["id"] in ids]


def part_mix(part: dict[str, Any]) -> dict[str, int]:
    return part.get("levels") or level_mix(int(part["count"]))


def sql_pool(sec: dict[str, Any]) -> list[dict[str, Any]]:
    want = set(sec.get("sqlTopics") or [])
    return [p for p in bank()["sqlProblems"] if not want or p["topic"] in want]


def section_count(sec: dict[str, Any]) -> int:
    if sec["kind"] == ESSAY:
        return 1
    if sec["kind"] == "coding":
        return sum((sec.get("levels") or {}).values()) + sum((sec.get("sql") or {}).values())
    return int(sec["count"])


def shortfalls(sec: dict[str, Any]) -> list[str]:
    """What the bank is missing to build this section (empty when it can be built)."""
    b = bank()
    out = []
    if sec["kind"] in MCQ:
        known = {t["id"] for t in b["topics"]}
        for part in parts_of(sec):
            out += [f"no topic {x}" for x in part.get("topics") or [] if x not in known]
            topics = set(part_topics(part))
            pool = [q for q in b["questions"] if q["topic"] in topics]
            if not pool:
                out.append("no questions")
                continue
            for lv, n in part_mix(part).items():
                if sum(1 for q in pool if q["level"] == lv) < n:
                    out.append(f"not enough {lv} questions")
    elif sec["kind"] == "coding":
        for lv, n in (sec.get("levels") or {}).items():
            if sum(1 for p in b["codingProblems"] if p["level"] == lv) < n:
                out.append(f"not enough {lv} problems")
        pool = sql_pool(sec)
        for lv, n in (sec.get("sql") or {}).items():
            if sum(1 for p in pool if p["level"] == lv) < n:
                out.append(f"not enough {lv} SQL problems")
    elif sec["kind"] == ESSAY and not essay_content.topics():
        out.append("no essay topics")
    return out


def available(sec: dict[str, Any]) -> bool:
    return not shortfalls(sec)


def live_sections(t: dict[str, Any]) -> list[dict[str, Any]]:
    """The sections an attempt of this test has now: every section, less the `whenAvailable` ones the bank cannot fill
    yet."""
    return [s for s in t["sections"] if not s.get("whenAvailable") or available(s)]


def not_included(t: dict[str, Any]) -> list[str]:
    """What the test does not have yet: the `whenAvailable` sections the bank cannot fill, then the test's own list
    (rounds nm7 does not run, such as an essay)."""
    waiting = [s["name"] for s in t["sections"] if s.get("whenAvailable") and not available(s)]
    return waiting + list(t.get("notIncluded") or [])


def section_seconds(sec: dict[str, Any], t: dict[str, Any] | None = None) -> int:
    """A section's time: its own minutes, or its block's (shared) minutes."""
    if sec.get("block"):
        return int(((t or {}).get("blocks") or {})[sec["block"]]["minutes"]) * 60
    return int(sec["minutes"]) * 60


def test_view(t: dict[str, Any]) -> dict[str, Any]:
    """A test as the list page shows it (no questions)."""
    live = live_sections(t)
    secs = [
        {"id": s["id"], "name": s["name"], "kind": s["kind"], "count": section_count(s),
         "sql": sum((s.get("sql") or {}).values()), "seconds": section_seconds(s, t), "block": s.get("block")}
        for s in live
    ]  # fmt: skip
    blocks = []
    for s in secs:
        if s["block"] and s["block"] not in [b["id"] for b in blocks]:
            blocks.append({"id": s["block"], "name": t["blocks"][s["block"]]["name"], "seconds": s["seconds"]})
    seconds = sum(s["seconds"] for s in secs if not s["block"]) + sum(b["seconds"] for b in blocks)
    return {
        "id": t["id"],
        "name": t["name"],
        "company": t.get("company"),
        "line": t.get("line", ""),
        "sections": secs,
        "blocks": blocks,
        "notIncluded": not_included(t),
        "seconds": seconds,
        "questions": sum(s["count"] for s in secs),
    }


def check_catalog() -> list[str]:
    """Problems with catalog.json (empty when every test can be built). A `whenAvailable` section the bank cannot
    fill yet is not a problem (it is left out), but its shape is still checked."""
    out = []
    ids: set[str] = set()
    for t in catalog().values():
        if t["id"] in ids:
            out.append(f"{t['id']}: duplicate test id")
        ids.add(t["id"])
        blocks = t.get("blocks") or {}
        seen_blocks: list[str] = []
        sec_ids: set[str] = set()
        for k, s in enumerate(t["sections"]):
            where = f"{t['id']}/{s['id']}"
            if s["id"] in sec_ids:
                out.append(f"{where}: duplicate section id")
            sec_ids.add(s["id"])
            if s["kind"] not in KINDS:
                out.append(f"{where}: unknown kind {s['kind']}")
                continue
            if s["kind"] in MCQ and s.get("parts") and sum(int(p["count"]) for p in s["parts"]) != int(s["count"]):
                out.append(f"{where}: parts do not add up to the count")
            if s["kind"] in MCQ:
                for part in parts_of(s):
                    if not (part.get("groups") or part.get("topics")):
                        out.append(f"{where}: no groups or topics")
                    if part.get("levels") and sum(part["levels"].values()) != int(part["count"]):
                        out.append(f"{where}: levels do not add up to the count")
            if section_count(s) <= 0:
                out.append(f"{where}: no questions")
            if s["kind"] == ESSAY and (int(s.get("count", 1)) != 1 or int(s.get("marks", ESSAY_MARKS)) <= 0):
                out.append(f"{where}: an essay section has one essay and some marks")
            if not s.get("whenAvailable"):
                out += [f"{where}: {x}" for x in shortfalls(s)]
            b = s.get("block")
            if b:
                if b not in blocks or int(blocks[b].get("minutes", 0)) <= 0:
                    out.append(f"{where}: unknown block {b}")
                if "minutes" in s:
                    out.append(f"{where}: a block section takes the block's time")
                if b in seen_blocks and t["sections"][k - 1].get("block") != b:
                    out.append(f"{where}: the sections of block {b} are not next to each other")
                seen_blocks.append(b)
            elif int(s.get("minutes", 0)) <= 0:
                out.append(f"{where}: no time")
        if not live_sections(t):
            out.append(f"{t['id']}: no sections")
    return out


# ---------- picks ----------


def level_mix(n: int) -> dict[str, int]:
    """How many easy / medium / hard questions a set of n has (40 / 40 / 20, as the aptitude tests)."""
    total = sum(PLAN.values())
    hard = math.floor(n * PLAN["hard"] / total + 0.5)
    easy = math.ceil((n - hard) / 2)
    return {"easy": easy, "medium": n - hard - easy, "hard": hard}


def pick_mcq(pool: dict[str, list[dict]], mix: dict[str, int], rand: random.Random, used: set[str]) -> list[dict]:
    """Questions for one section: the level mix, going round the topics in turn (so they are spread out), never a
    question in `used` (which grows). Falls back to any level only when the pool runs out of one."""
    topics = [t for t in pool if pool[t]]
    rand.shuffle(topics)
    left = {t: [q for q in pool[t] if q["id"] not in used] for t in topics}
    for t in topics:
        rand.shuffle(left[t])
    levels = [lv for lv in LEVELS for _ in range(mix.get(lv, 0))]
    rand.shuffle(levels)
    out: list[dict] = []
    turn = 0

    def take(match) -> dict | None:
        nonlocal turn
        for k in range(len(topics)):
            t = topics[(turn + k) % len(topics)]
            for i, q in enumerate(left[t]):
                if match(q):
                    turn = (turn + k + 1) % len(topics)
                    return left[t].pop(i)
        return None

    for lv in levels:
        got = take(lambda q, lv=lv: q["level"] == lv) or take(lambda q: True)
        if not got:
            break
        used.add(got["id"])
        out.append(got)
    return out


def pick_problems(pool: list[dict], levels: dict[str, int], rand: random.Random, used: set[str]) -> list[dict]:
    """Problems: `levels` of each level, each from a different topic where possible."""
    out: list[dict] = []
    topics_used: set[str] = set()
    for lv in LEVELS:
        cands = [p for p in pool if p["level"] == lv and p["id"] not in used]
        rand.shuffle(cands)
        for _ in range(levels.get(lv, 0)):
            p = next((c for c in cands if c["topic"] not in topics_used), None) or (cands[0] if cands else None)
            if not p:
                break
            cands.remove(p)
            used.add(p["id"])
            topics_used.add(p["topic"])
            out.append(p)
    return out


def pick_coding(levels: dict[str, int], rand: random.Random, used: set[str]) -> list[dict]:
    """Coding problems: `levels` of each level, each from a different topic where possible."""
    return pick_problems(bank()["codingProblems"], levels, rand, used)


def _problem(p: dict[str, Any], kind: str) -> dict[str, Any]:
    return {"pid": p["id"], "topic": p["topic"], "level": p["level"], "type": kind,
            "lang": SQL_LANG if kind == "sql" else None, "code": "", "result": None}  # fmt: skip


def new_attempt(
    test_id: str,
    user_id: str,
    at: datetime,
    rand: random.Random,
    test: dict[str, Any] | None = None,
    avoid: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """A new attempt with its questions picked and the first section (or block) started at `at`. test: a test that
    is not in the catalog (a company prep pack's mock, app/prep/rules.mock_test); avoid: question and problem ids to
    leave out (a pack's second full mock leaves out the first one's), used only while the bank can still fill every
    section without them."""
    if avoid:
        tried = _new_attempt(test_id, user_id, at, rand, test, set(avoid))
        if _full(tried, test or test_of(test_id)):
            return tried
    return _new_attempt(test_id, user_id, at, rand, test, set())


def _full(a: dict[str, Any], t: dict[str, Any]) -> bool:
    """Every section of the attempt got all its questions and problems."""
    want = {s["id"]: section_count(s) for s in live_sections(t)}
    for sec in a["sections"]:
        if sec["kind"] == ESSAY:
            continue
        n = len(sec.get("items") or sec.get("problems") or [])
        if n < want.get(sec["id"], 0):
            return False
    return True


def _new_attempt(test_id: str, user_id: str, at: datetime, rand: random.Random, test: dict[str, Any] | None,
                 used: set[str]) -> dict[str, Any]:  # fmt: skip
    at = whole_ms(at)
    t = test or test_of(test_id)
    b = bank()
    sections = []
    for s in live_sections(t):
        sec: dict[str, Any] = {
            "id": s["id"],
            "name": s["name"],
            "kind": s["kind"],
            "block": s.get("block"),
            "seconds": section_seconds(s, t),
            "started_at": None,
            "ended_at": None,
            "ended_by": None,
        }
        if s["kind"] == ESSAY:
            sec["marks"] = int(s.get("marks", ESSAY_MARKS))
            sec["essay"] = new_essay(rand.choice(essay_content.topics())["id"])
        elif s["kind"] == "coding":
            sec["problems"] = [_problem(p, "code") for p in pick_coding(s.get("levels") or {}, rand, used)] + [
                _problem(p, "sql") for p in pick_problems(sql_pool(s), s.get("sql") or {}, rand, used)
            ]
        else:
            qs = []
            for part in parts_of(s):
                pool = {tp: [q for q in b["questions"] if q["topic"] == tp] for tp in part_topics(part)}
                qs += pick_mcq(pool, part_mix(part), rand, used)
            sec["items"] = [
                {"qid": q["id"], "topic": q["topic"], "level": q["level"], "choice": None, "flagged": False,
                 "visited": False, "seconds": 0}
                for q in qs
            ]  # fmt: skip
        sections.append(sec)
    blocks = {k: {"name": v["name"], "seconds": int(v["minutes"]) * 60} for k, v in (t.get("blocks") or {}).items()
              if any(s["block"] == k for s in sections)}  # fmt: skip
    a = {
        "user_id": user_id,
        "test_id": t["id"],
        "name": t["name"],
        "status": "running",
        "current": 0,
        "sections": sections,
        "blocks": blocks,
        "honesty": {"tab": 0, "fullscreen": 0},
        "summary": None,
        "rev": 0,
        "created_at": at,
        "updated_at": at,
        "finished_at": None,
    }
    for i in block_range(a, 0):
        sections[i]["started_at"] = at
    return a


# ---------- time ----------

MS = timedelta(milliseconds=1)


def whole_ms(at: datetime) -> datetime:
    """`at` cut to whole milliseconds. Mongo keeps datetimes to the millisecond, so every time the engine stores or
    compares is cut first: the time left is then the same before and after the attempt goes through Mongo."""
    return at.replace(microsecond=at.microsecond // 1000 * 1000)


def block_range(a: dict[str, Any], idx: int) -> list[int]:
    """The sections that share section idx's timer (its block), or just idx."""
    b = a["sections"][idx].get("block")
    if not b:
        return [idx]
    return [i for i, s in enumerate(a["sections"]) if s.get("block") == b]


def deadline(sec: dict[str, Any]) -> datetime | None:
    return sec["started_at"] + timedelta(seconds=sec["seconds"]) if sec.get("started_at") else None


def remaining_ms(a: dict[str, Any], at: datetime) -> int:
    """Milliseconds left in the current section or block (0 when the attempt is over)."""
    if a["status"] != "running":
        return 0
    d = deadline(a["sections"][a["current"]])
    return max(0, (d - whole_ms(at)) // MS) if d else 0


def close_section(a: dict[str, Any], idx: int, at: datetime, by: str) -> None:
    """Ends section idx and every section of its block ("submit" or "time") at `at`; starts the next section (or block)
    there, or finishes the attempt."""
    if a["sections"][idx]["ended_at"] is not None:
        return
    at = whole_ms(at)
    members = block_range(a, idx)
    for i in members:
        sec = a["sections"][i]
        if sec["ended_at"] is None:
            sec["ended_at"], sec["ended_by"] = at, by
    nxt = max(members) + 1
    if nxt < len(a["sections"]):
        a["current"] = nxt
        for i in block_range(a, nxt):
            a["sections"][i]["started_at"] = at
    else:
        a["status"], a["finished_at"] = "finished", at
        a["summary"] = summary(a)
    a["updated_at"] = at


def advance(a: dict[str, Any], at: datetime) -> bool:
    """Closes every section (or block) whose time is over, each at its own deadline. True when something changed."""
    changed = False
    at = whole_ms(at)
    while a["status"] == "running":
        idx = a["current"]
        d = deadline(a["sections"][idx])
        if d is None or at < d:
            break
        close_section(a, idx, d, "time")
        changed = True
    return changed


def submit_section(a: dict[str, Any], idx: int, at: datetime) -> None:
    """The person ends section idx early (after the confirm); in a block, the whole block ends. An expired section
    closes by time instead."""
    at = whole_ms(at)
    advance(a, at)
    if a["status"] != "running" or idx not in block_range(a, a["current"]):
        raise MockError(409, "section_closed", "This section is already over.")
    close_section(a, idx, at, "submit")


def submit_test(a: dict[str, Any], at: datetime) -> None:
    """The person ends the whole test now (after the confirm): the current section, every section of its shared-timer
    block and every later section close as submitted at `at`. A section that never started starts and ends at `at`,
    so it counts as unanswered with 0 time. Sections whose time ran out first close by time (advance). Safe to repeat:
    a finished attempt is left as it is."""
    at = whole_ms(at)
    advance(a, at)
    if a["status"] != "running":
        return
    for sec in a["sections"]:
        if sec["ended_at"] is None:
            if sec["started_at"] is None:
                sec["started_at"] = at
            sec["ended_at"], sec["ended_by"] = at, "submit"
    a["status"], a["finished_at"] = "finished", at
    a["summary"] = summary(a)
    a["updated_at"] = at


def open_section(a: dict[str, Any], idx: int, at: datetime) -> None:
    """Moves to another section of the current block (the timer does not change). Any other section is refused: a
    finished one never opens again and a later one starts only when this block ends."""
    at = whole_ms(at)
    advance(a, at)
    if a["status"] != "running":
        raise MockError(409, "section_closed", "This test is already over.")
    if not (0 <= idx < len(a["sections"])):
        raise MockError(404, "not_found", "This section isn't here.")
    if idx not in block_range(a, a["current"]):
        raise MockError(409, "not_in_block", "You can only move between the sections that share this timer.")
    if a["current"] != idx:
        a["current"] = idx
        a["updated_at"] = at


def _open_for_save(a: dict[str, Any], idx: int, at: datetime) -> dict[str, Any]:
    """The section if an answer may still be saved to it: started, not submitted, and before its deadline plus
    GRACE (so a save that was on its way when the time ran out still counts)."""
    if not (0 <= idx < len(a["sections"])):
        raise MockError(404, "not_found", "This section isn't here.")
    sec = a["sections"][idx]
    d = deadline(sec)
    if d is None:
        raise MockError(409, "section_not_started", "This section hasn't started yet.")
    if sec["ended_by"] == "submit":
        raise MockError(409, "section_closed", "This section is already over.")
    if whole_ms(at) > d + GRACE:
        raise MockError(409, "time_up", "Time is up for this section. Your earlier answers are saved.")
    return sec


def _after_save(a: dict[str, Any], at: datetime) -> None:
    at = whole_ms(at)
    advance(a, at)
    if a["status"] == "finished":
        a["summary"] = summary(a)  # a late save (within the grace) after the last section closed
    a["updated_at"] = at


def save_answer(a: dict[str, Any], idx: int, qid: str, patch: dict[str, Any], at: datetime) -> dict[str, Any]:
    """Autosave of one question: choice (0..3 or None to clear), flagged, visited, seconds (time on it so far)."""
    sec = _open_for_save(a, idx, at)
    if sec["kind"] not in MCQ:
        raise MockError(400, "bad_section", "This section has no multiple-choice questions.")
    item = next((x for x in sec["items"] if x["qid"] == qid), None)
    if not item:
        raise MockError(404, "not_found", "This question isn't in your test.")
    if "choice" in patch:
        c = patch["choice"]
        n = len(bank()["byId"][qid]["options"])
        if c is not None and not (isinstance(c, int) and 0 <= c < n):
            raise MockError(400, "bad_choice", "Pick one of the options.")
        item["choice"] = c
        item["visited"] = True
    if "flagged" in patch:
        item["flagged"] = bool(patch["flagged"])
    if patch.get("visited"):
        item["visited"] = True
    if "seconds" in patch:
        item["seconds"] = max(0, min(int(patch["seconds"]), sec["seconds"]))
    _after_save(a, at)
    return item


def new_essay(topic_id: str) -> dict[str, Any]:
    """An essay section's state: the topic, the text, and the check. state: pending (not checked yet), checking (the
    AI check is running), checked (AI feedback), queued (scored by the basic checks; the AI feedback comes later),
    basic (too short or empty for an AI check: the basic checks only)."""
    return {"topic": topic_id, "text": "", "words": 0, "state": "pending", "basic": None, "feedback": None,
            "score10": None, "scored_by": None, "note": "", "checking_at": None}  # fmt: skip


def save_essay(a: dict[str, Any], idx: int, text: str, at: datetime) -> dict[str, Any]:
    """Autosave of the essay's text. Refused once the AI check has started (the text it marks is final)."""
    sec = _open_for_save(a, idx, at)
    if sec["kind"] != ESSAY:
        raise MockError(400, "bad_section", "This section has no essay.")
    if sec["essay"]["state"] != "pending":
        raise MockError(409, "time_up", "Time is up for this section. Your earlier answers are saved.")
    t = essay_checks.clip(text)
    sec["essay"]["text"] = t
    sec["essay"]["words"] = essay_checks.words(t)
    _after_save(a, at)
    return sec["essay"]


def essay_score10(es: dict[str, Any]) -> int:
    """The essay's score out of 10: the stored one (AI or basic, fixed when it was checked), else the basic checks'."""
    if es.get("score10") is not None:
        return int(es["score10"])
    return essay_checks.basic(es.get("text", ""))["score"]


def set_essay_check(a: dict[str, Any], idx: int, outcome: str, feedback: dict[str, Any] | None, note: str,
                    at: datetime) -> None:  # fmt: skip
    """Stores an essay check on a finished attempt and updates its score. outcome: ai (feedback; the score is the AI's
    overall unless the essay was already scored by the basic checks, which stays), limit or unavailable (scored by the
    basic checks now, AI feedback queued), short (basic checks only, nothing queued)."""
    es = a["sections"][idx]["essay"]
    es["basic"] = essay_checks.basic(es.get("text", ""))
    es["checking_at"] = None
    es["note"] = note
    if outcome == "ai":
        es["feedback"] = feedback
        es["state"] = "checked"
        if es.get("score10") is None:
            es["score10"], es["scored_by"] = int(feedback["scores"]["overall"]), "ai"
    else:
        es["state"] = "queued" if outcome in ("limit", "unavailable") else "basic"
        if es.get("score10") is None:
            es["score10"], es["scored_by"] = es["basic"]["score"], "basic"
    a["summary"] = summary(a)
    a["updated_at"] = whole_ms(at)


def essay_view(sec: dict[str, Any], report: bool) -> dict[str, Any]:
    es = sec["essay"]
    t = essay_content.topic_by_id(es["topic"]) or {"id": es["topic"], "title": "Essay", "prompt": ""}
    out = {"topic": {"id": t["id"], "title": t["title"], "prompt": t["prompt"]}, "text": es.get("text", ""),
           "words": es.get("words", 0), "minutes": essay_checks.MINUTES,
           "target": list(essay_checks.TARGET)}  # fmt: skip
    if report:
        out.update(state=es.get("state"), basic=es.get("basic") or essay_checks.basic(es.get("text", "")),
                   feedback=es.get("feedback"), note=es.get("note", ""), score10=essay_score10(es),
                   scoredBy=es.get("scored_by"), marks=sec.get("marks", ESSAY_MARKS))  # fmt: skip
    return out


def _clip(v: Any) -> str:
    return str(v if v is not None else "")[:MAX_TEXT]


def clean_result(r: dict[str, Any] | None) -> dict[str, Any] | None:
    """A Submit result from the browser (the coding or SQL practice judge, with the hidden tests): kept short. For an
    SQL question each case is one dataset (input: its name; expected / got: the row counts, or the error)."""
    if not r:
        return None
    total = max(0, min(int(r.get("total") or 0), 500))
    passed = max(0, min(int(r.get("passed") or 0), total))
    verdict = r.get("verdict") if r.get("verdict") in ("accepted", "wrong", "error") else "wrong"
    if verdict == "accepted" and (passed != total or not total):
        verdict = "wrong"
    cases = [
        {"ok": c.get("ok") if c.get("ok") in (True, False, None) else False, "input": _clip(c.get("input")),
         "expected": _clip(c.get("expected")), "got": _clip(c.get("got")), "error": _clip(c.get("error"))}
        for c in (r.get("cases") or [])[:MAX_CASES] if isinstance(c, dict)
    ]  # fmt: skip
    return {"passed": passed, "total": total, "verdict": verdict, "cases": cases}


def save_code(a: dict[str, Any], idx: int, pid: str, body: dict[str, Any], at: datetime) -> dict[str, Any]:
    """Autosave of one coding or SQL problem's code (and language); with `result`, the last Submit's test results.
    An SQL problem is SQLite only; a coding problem never takes SQLite."""
    sec = _open_for_save(a, idx, at)
    if sec["kind"] != "coding":
        raise MockError(400, "bad_section", "This section has no coding problems.")
    p = next((x for x in sec["problems"] if x["pid"] == pid), None)
    if not p:
        raise MockError(404, "not_found", "This problem isn't in your test.")
    lang = body.get("lang")
    is_sql = p.get("type") == "sql"
    if lang and (lang == SQL_LANG) != is_sql:
        raise MockError(400, "bad_lang", "SQL questions here use SQLite." if is_sql else "Pick a coding language.")
    if body.get("code") is not None:
        p["code"] = body["code"]
    if lang:
        p["lang"] = lang
    if body.get("result") is not None:
        p["result"] = clean_result(body["result"])
    _after_save(a, at)
    return p


# ---------- scoring ----------


def answer_of(qid: str) -> int | None:
    q = bank()["byId"].get(qid)
    return q["answer"] if q else None


def coding_marks(p: dict[str, Any]) -> int:
    r = p.get("result") or {}
    return math.floor(CODING_MARKS * r["passed"] / r["total"]) if r.get("total") else 0


def section_score(sec: dict[str, Any]) -> dict[str, Any]:
    used = 0
    if sec.get("started_at") and sec.get("ended_at"):
        used = max(0, min(sec["seconds"], round((sec["ended_at"] - sec["started_at"]).total_seconds())))
    if sec.get("block") and sec["kind"] in MCQ:
        used = min(used, sum(int(x.get("seconds") or 0) for x in sec["items"]))  # its share of the shared time
    if sec["kind"] == ESSAY:
        mx = int(sec.get("marks", ESSAY_MARKS))
        done = 1 if (sec["essay"].get("text") or "").strip() else 0
        score = essay_checks.marks(essay_score10(sec["essay"]), mx) if done else 0
        return {
            "score": score, "max": mx, "right": 0, "wrong": 0, "skipped": 1 - done, "answered": done, "count": 1,
            "accuracy": round(100 * score / mx) if mx else 0, "usedSeconds": used, "avgSeconds": used,
        }  # fmt: skip
    if sec["kind"] == "coding":
        probs = sec["problems"]
        tried = [p for p in probs if p.get("result")]
        full = sum(1 for p in probs if (p.get("result") or {}).get("verdict") == "accepted")
        score = sum(coding_marks(p) for p in probs)
        n = len(probs)
        return {
            "score": score, "max": CODING_MARKS * n, "right": full, "wrong": len(tried) - full,
            "skipped": n - len(tried), "answered": len(tried), "count": n,
            "accuracy": round(100 * full / len(tried)) if tried else 0,
            "usedSeconds": used, "avgSeconds": round(used / n) if n else 0,
        }  # fmt: skip
    items = sec["items"]
    answered = [x for x in items if x.get("choice") is not None]
    right = sum(1 for x in answered if x["choice"] == answer_of(x["qid"]))
    n = len(items)
    return {
        "score": right, "max": n, "right": right, "wrong": len(answered) - right, "skipped": n - len(answered),
        "answered": len(answered), "count": n, "accuracy": round(100 * right / len(answered)) if answered else 0,
        "usedSeconds": used, "avgSeconds": round(used / n) if n else 0,
    }  # fmt: skip


def topic_stats(a: dict[str, Any]) -> list[dict[str, Any]]:
    """Per topic: right of answered (and skipped of total), the share right of the answered, and the level answered
    wrong most (for "practise this level"). Skipped questions say nothing about a topic, so they never make it weak:
    a weak topic has at least WEAK_MIN_ANSWERED answered and under WEAK_PCT right of them; the weakest WEAK_MAX are
    marked (lowest share right first, then the most answered). A coding or SQL problem counts as answered once it was
    submitted (it has a result) and as right when accepted. Computed from the stored questions each time the report
    is read, so attempts finished before this rule read the same way."""
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    for sec in a["sections"]:
        if sec["kind"] == ESSAY:
            continue  # no topic to practise from the bank; the essay's feedback is in its review
        if sec["kind"] == "coding":
            quads = [
                ("sql" if p.get("type") == "sql" else "coding", p["topic"], p["level"], bool(p.get("result")),
                 (p.get("result") or {}).get("verdict") == "accepted")
                for p in sec["problems"]
            ]  # fmt: skip
        else:
            quads = [("aptitude", x["topic"], x["level"], x.get("choice") is not None,
                      x.get("choice") is not None and x["choice"] == answer_of(x["qid"]))
                     for x in sec["items"]]  # fmt: skip
        for kind, topic, level, done, ok in quads:
            r = rows.setdefault(
                (kind, topic),
                {"kind": kind, "topic": topic, "right": 0, "answered": 0, "skipped": 0, "total": 0, "wrong_at": {}},
            )
            r["total"] += 1
            if not done:
                r["skipped"] += 1
                continue
            r["answered"] += 1
            if ok:
                r["right"] += 1
            else:
                r["wrong_at"][level] = r["wrong_at"].get(level, 0) + 1
    out = []
    for r in rows.values():
        wrong_at = r.pop("wrong_at")
        r["pct"] = round(100 * r["right"] / r["answered"]) if r["answered"] else 0
        r["level"] = max(LEVELS, key=lambda lv: (wrong_at.get(lv, 0), -LEVELS.index(lv))) if wrong_at else "easy"
        r["weak"] = False
        out.append(r)
    out.sort(key=lambda r: (r["answered"] == 0, r["pct"], -r["answered"], r["topic"]))
    weak = [r for r in out if r["answered"] >= WEAK_MIN_ANSWERED and r["pct"] < WEAK_PCT]
    for r in weak[:WEAK_MAX]:
        r["weak"] = True
    return out


def summary(a: dict[str, Any]) -> dict[str, Any]:
    secs = [section_score(s) for s in a["sections"]]
    score = sum(s["score"] for s in secs)
    mx = sum(s["max"] for s in secs)
    return {"score": score, "max": mx, "pct": round(100 * score / mx) if mx else 0}


# ---------- views ----------


def _ms(dt: datetime | None) -> int | None:
    return round(whole_ms(dt).timestamp() * 1000) if dt else None


def _section_state(a: dict[str, Any], i: int) -> str:
    sec = a["sections"][i]
    if sec["ended_at"] is not None:
        return "done"
    return "current" if a["status"] == "running" and i in block_range(a, a["current"]) else "upcoming"


def _outline(a: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"id": s["id"], "name": s["name"], "kind": s["kind"], "seconds": s["seconds"], "state": _section_state(a, i),
         "count": 1 if s["kind"] == ESSAY else len(s.get("items") or s.get("problems") or []),
         "block": s.get("block")}
        for i, s in enumerate(a["sections"])
    ]  # fmt: skip


def question_view(qid: str) -> dict[str, Any]:
    """A question as the test shows it: never its answer."""
    q = bank()["byId"][qid]
    out = {k: q[k] for k in ("topic", "level", "text", "options") if k in q}
    out["qid"] = qid
    if q.get("passage"):
        out["passage"] = q["passage"]
    if q.get("data"):
        out["data"] = q["data"]
    if q.get("code"):
        out["code"] = q["code"]  # a pseudocode snippet, an SQL query or a code sample
    return out


def running_view(a: dict[str, Any], at: datetime) -> dict[str, Any]:
    """The attempt while it runs: the current section's questions and saved state, the time left (server clock)."""
    idx = a["current"]
    sec = a["sections"][idx]
    body: dict[str, Any] = {"index": idx, "id": sec["id"], "name": sec["name"], "kind": sec["kind"],
                            "seconds": sec["seconds"], "remainingMs": remaining_ms(a, at),
                            "block": sec.get("block"), "blockSections": block_range(a, idx)}  # fmt: skip
    passages: dict[str, Any] = {}
    if sec["kind"] == ESSAY:
        body["essay"] = essay_view(sec, report=False)
    elif sec["kind"] == "coding":
        body["problems"] = [
            {"pid": p["pid"], "topic": p["topic"], "level": p["level"], "type": p.get("type", "code"),
             "lang": p.get("lang"), "code": p.get("code", ""), "result": p.get("result")}
            for p in sec["problems"]
        ]  # fmt: skip
    else:
        body["questions"] = [question_view(x["qid"]) for x in sec["items"]]
        body["items"] = [
            {"qid": x["qid"], "choice": x.get("choice"), "flagged": bool(x.get("flagged")),
             "visited": bool(x.get("visited")), "seconds": x.get("seconds", 0)}
            for x in sec["items"]
        ]  # fmt: skip
        for q in body["questions"]:
            if q.get("passage") and q["passage"] in bank()["passages"]:
                passages[q["passage"]] = bank()["passages"][q["passage"]]
    return {
        "id": str(a["_id"]) if a.get("_id") is not None else None,
        "testId": a["test_id"],
        "name": a["name"],
        "status": "running",
        "serverNow": _ms(at),
        "startedAt": _ms(a["created_at"]),
        "sections": _outline(a),
        "blocks": deepcopy(a.get("blocks") or {}),
        "section": body,
        "passages": passages,
        "honesty": dict(a.get("honesty") or {}),
        "grace": int(GRACE.total_seconds()),
    }


def report_view(a: dict[str, Any]) -> dict[str, Any]:
    """The finished attempt: scores, the time per section, weak topics, honesty counts and the full review."""
    if a["status"] != "finished":
        raise MockError(409, "not_finished", "The report opens when the test is over.")
    sections = []
    for s in a["sections"]:
        row: dict[str, Any] = {"id": s["id"], "name": s["name"], "kind": s["kind"], "seconds": s["seconds"],
                               "block": s.get("block"), "endedBy": s.get("ended_by"), **section_score(s)}  # fmt: skip
        if s["kind"] == ESSAY:
            row["essay"] = essay_view(s, report=True)
        elif s["kind"] == "coding":
            row["problems"] = [
                {"pid": p["pid"], "topic": p["topic"], "level": p["level"], "type": p.get("type", "code"),
                 "lang": p.get("lang"), "code": p.get("code", ""), "result": p.get("result"), "marks": coding_marks(p),
                 "max": CODING_MARKS}
                for p in s["problems"]
            ]  # fmt: skip
        else:
            row["items"] = [
                {"qid": x["qid"], "topic": x["topic"], "level": x["level"], "choice": x.get("choice"),
                 "answer": answer_of(x["qid"]),
                 "right": x.get("choice") is not None and x["choice"] == answer_of(x["qid"]),
                 "flagged": bool(x.get("flagged")), "seconds": x.get("seconds", 0)}
                for x in s["items"]
            ]  # fmt: skip
        sections.append(row)
    return {
        "id": str(a["_id"]) if a.get("_id") is not None else None,
        "testId": a["test_id"],
        "name": a["name"],
        "status": "finished",
        "startedAt": _ms(a["created_at"]),
        "finishedAt": _ms(a.get("finished_at")),
        "summary": a.get("summary") or summary(a),
        "blocks": deepcopy(a.get("blocks") or {}),
        "sections": sections,
        "topics": topic_stats(a),
        "honesty": dict(a.get("honesty") or {}),
    }


def history_view(a: dict[str, Any]) -> dict[str, Any]:
    s = a.get("summary") or {}
    return {
        "id": str(a["_id"]),
        "testId": a["test_id"],
        "name": a["name"],
        "status": a["status"],
        "score": s.get("score"),
        "max": s.get("max"),
        "pct": s.get("pct"),
        "at": _ms(a["created_at"]),
        "finishedAt": _ms(a.get("finished_at")),
    }


def snapshot(a: dict[str, Any]) -> dict[str, Any]:
    return deepcopy({k: a[k] for k in ("status", "current", "sections", "summary", "finished_at")})
