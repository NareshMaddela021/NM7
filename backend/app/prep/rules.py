"""Company prep packs: the rules with no database (app/prep/service.py loads, checks and saves).

A pack is nm7's own preparation guide for one company's campus hiring test: the test pattern (sections, questions,
time, topics, the rounds after the test), a 4-week plan, two full-length mocks and section tests, interview questions
with model answers and a drive-day checklist. Every question is from nm7's own banks (the mock test engine's
bank.json, app/seek/mock/engine.py); nothing is copied from a company's papers. Packs show the company's name and one
letter only: no logo, no link to the company, no implied partnership ("Not affiliated with these companies").

The defaults are packs.json in this folder. Admin can change a pack's pattern (stored in the database, laid over the
file, with the date the pattern was last checked), hide a pack and add new packs (Admin > Practice > Company prep).

Links: every link a pack opens is an nm7 page (`link_ok`): nm7 practice, courses, the resume and interview pages and
the pack's own tabs. Never an outside practice site.

The mock tests: a pack's section list becomes a mock company test that the existing engine runs (`mock_test`):
`pack:<id>` is the full mock (all sections, the same questions and time), `pack:<id>~<section>` one section test.
Sections of kind "other" (a round nm7 doesn't run) are listed but left out of the mock.

The plan: four weeks (Basics, Speed, Full practice, Final), built from the pack's pattern (`plan`). A college can give a
pack to a batch as a drive prep sprint (app/college/sprints.py): the same four steps become the sprint's days
(`sprint_steps`) and C4's progress rules apply. On the student's own pack page a task's done state is worked out from
existing activity only (`plan_done`): a mock task from this pack's own finished mocks, every other task from the
practice records of the last 28 days (each active day of a kind completes the earliest open task of that kind, like
C4's sprints). Nothing new is recorded for the plan.
"""

import json
import re
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
KINDS = ("mcq", "coding", "essay", "other")
TABS = ("pattern", "plan", "mocks", "interview", "checklist")
INTERVIEW_TYPES = ("technical", "sql", "hr")
MOCK_PREFIX = "pack:"
SECTION_SEP = "~"
FULL_MOCKS = 2
PLAN_DAYS = 28  # the window of activity the pack page's plan counts
ID = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")
MAX_SECTIONS = 12
MAX_PACKS = 40
LIMITS = {"name": (2, 40), "company": (2, 40), "role": (2, 80), "section": (2, 60), "round": (2, 60),
          "line": (2, 200)}  # fmt: skip
PACK_KEYS = {"id", "name", "company", "letter", "role", "sections", "rounds", "notInMock", "notes", "lastChecked",
             "totalMinutes", "interview"}  # fmt: skip
SECTION_KEYS = {"id", "name", "kind", "questions", "minutes", "topics", "parts", "hardOnly", "sql", "sqlTopics"}

# frontend/src/content/aptitude/topics.json names (a test compares the two)
TOPIC_NAMES = {
    "percentages": "Percentages", "profit-loss": "Profit and loss", "ratio-proportion": "Ratio and proportion",
    "averages-ages": "Averages and ages", "time-work": "Time and work",
    "time-speed-distance": "Time, speed and distance",
    "interest": "Simple and compound interest", "pnc-probability": "Permutations, combinations and probability",
    "series": "Number and letter series", "coding-decoding": "Coding and decoding",
    "blood-relations": "Blood relations",
    "directions": "Directions and distance", "seating": "Seating arrangement", "syllogisms": "Syllogisms",
    "puzzles": "Puzzles", "reading-comprehension": "Reading comprehension",
    "sentence-correction": "Sentence correction", "vocabulary": "Vocabulary",
    "di-tables": "Data interpretation: tables", "di-charts": "Data interpretation: charts", "pseudocode": "Pseudocode",
    "ms-office": "MS Office", "networking-security": "Networking and security", "cloud": "Cloud computing",
    "cs-fundamentals": "CS fundamentals", "ai-literacy": "AI literacy",
}  # fmt: skip
VERBAL = frozenset({"reading-comprehension", "sentence-correction", "vocabulary"})

# nm7 pages a pack may open (the drive sprint pages, app/college/sprint_rules.TASK_LINKS, plus these)
STATIC_LINKS = frozenset({
    "/me/courses/ag", "/me/courses/aptitude", "/me/courses/da", "/me/courses/dsa", "/me/courses/ge", "/me/courses/js",
    "/me/courses/excel", "/me/courses/pb", "/me/courses/pe", "/me/courses/pm", "/me/courses/py", "/me/courses/sql",
    "/me/courses/dl", "/me/courses/ml", "/me/courses/nl", "/me/courses/mlops",
    "/me/courses/st",
    "/me/practice/aptitude",
    "/me/practice/aptitude/test", "/me/practice/aptitude/essay", "/me/practice/mock", "/me/practice/coding",
    "/me/practice/basics", "/me/practice/sql", "/me/simple/practice", "/me/jobs", "/me/ats", "/me/resumes",
    "/me/prep",
})  # fmt: skip

# the drive-day checklist: (key, text, auto). Auto items are worked out (never ticked); the others the student ticks.
CHECKLIST = (
    ("ats", "Resume ATS score 70 or more", True),
    ("portal", "Registered on the company's careers portal", False),
    ("documents", "Documents ready: marksheets, ID proof, photos and printed resumes", False),
    ("device", "Device and internet tested: laptop charged, webcam and microphone working, a steady connection", False),
    ("rules", "Test rules read: the company's instructions email, start time and what is allowed", False),
    ("mocks", f"{FULL_MOCKS} full mocks done", True),
)
TICKABLE = frozenset(k for k, _, auto in CHECKLIST if not auto)
ATS_GOAL = 70

# the 4-week plan's steps: (key, title, weight of 30 for a drive sprint)
WEEKS = (("basics", "Basics", 7), ("speed", "Speed", 8), ("full", "Full practice", 7), ("final", "Final", 8))

_EMOJI = re.compile("[←-⇿⌀-⏿─-➿⤀-⥿⬀-⯿️\U0001f000-\U0001faff]")
_LINKISH = re.compile(r"(://|www\.|\.(com|in|org|net|io)\b)", re.I)


# ---------- data ----------


@cache
def defaults() -> dict[str, Any]:
    return json.loads((HERE / "packs.json").read_text(encoding="utf-8"))


def default_packs() -> dict[str, dict[str, Any]]:
    return {p["id"]: p for p in defaults()["packs"]}


def interview_bank() -> list[dict[str, Any]]:
    return defaults()["interview"]


def merge(overrides: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Every pack (the file's in order, then Admin's own by creation) with Admin's changes laid over it:
    [{...pack, hidden, custom, edited}]. overrides = {id: {pack?, hidden?, custom?, created_at?}}."""
    out = []
    base = default_packs()
    for pid, p in base.items():
        o = overrides.get(pid) or {}
        out.append({**(o.get("pack") or p), "id": pid, "hidden": bool(o.get("hidden")), "custom": False,
                    "edited": bool(o.get("pack"))})  # fmt: skip
    own = [(pid, o) for pid, o in overrides.items() if pid not in base and o.get("pack")]
    own.sort(key=lambda x: (str(x[1].get("created_at") or ""), x[0]))
    for pid, o in own:
        out.append({**o["pack"], "id": pid, "hidden": bool(o.get("hidden")), "custom": True, "edited": True})
    return out


# ---------- checks ----------


def plain_issue(s: Any, limits: tuple[int, int]) -> str:
    """Why a text can't be used ("" when it can): plain words within the limits, no emoji or symbols, no links."""
    if not isinstance(s, str):
        return "must be text"
    t = " ".join(s.split())
    if not limits[0] <= len(t) <= limits[1]:
        return f"must be {limits[0]} to {limits[1]} characters"
    if "<" in t or ">" in t or any(ord(c) < 32 for c in t):
        return "plain text only"
    if _EMOJI.search(t):
        return "no emoji or symbols"
    if _LINKISH.search(t):
        return "no links or website names"
    return ""


def validate(p: dict[str, Any], topics: set[str], coding: set[str], sql: set[str], today: str) -> list[str]:
    """Everything wrong with a pack (empty when it is fine). topics: live aptitude topic ids; coding / sql: the
    coding and SQL practice topics."""
    bad: list[str] = []
    extra = set(p) - PACK_KEYS - {"hidden", "custom", "edited"}
    if extra:
        bad.append(f"unknown fields: {', '.join(sorted(extra))}")  # no logo, image or link fields
    if not isinstance(p.get("id"), str) or not ID.match(p["id"]):
        bad.append("id: lowercase letters, digits and dashes")
    for k in ("name", "company", "role"):
        if why := plain_issue(p.get(k), LIMITS[k]):
            bad.append(f"{k}: {why}")
    letter = p.get("letter")
    if not (isinstance(letter, str) and len(letter) == 1 and letter.isascii() and letter.isalnum()):
        bad.append("letter: one letter or digit")
    secs = p.get("sections")
    if not isinstance(secs, list) or not 1 <= len(secs) <= MAX_SECTIONS:
        bad.append(f"sections: 1 to {MAX_SECTIONS}")
        secs = []
    ids: set[str] = set()
    for i, s in enumerate(secs):
        bad += [f"section {i + 1}: {m}" for m in section_issues(s, topics, coding, sql)]
        sid = s.get("id") if isinstance(s, dict) else None
        if sid in ids:
            bad.append(f"section {i + 1}: the id {sid} is used twice")
        ids.add(sid)
    if secs and not any(isinstance(s, dict) and s.get("kind") != "other" for s in secs):
        bad.append("sections: at least one section nm7 can run in a mock")
    if secs and p.get("totalMinutes") != sum(int(s.get("minutes") or 0) for s in secs if isinstance(s, dict)):
        bad.append("totalMinutes: must be the sections' minutes added up")
    for k, lim, most in (("rounds", "round", 8), ("notInMock", "round", 6), ("notes", "line", 4)):
        v = p.get(k, [])
        if not isinstance(v, list) or len(v) > most:
            bad.append(f"{k}: at most {most}")
            continue
        bad += [f"{k}: {why}" for x in v if (why := plain_issue(x, LIMITS[lim]))]
    lc = p.get("lastChecked")
    try:
        if date.fromisoformat(lc).isoformat() > today:
            bad.append("lastChecked: not after today")
    except (TypeError, ValueError):
        bad.append("lastChecked: a date (YYYY-MM-DD)")
    known = {q["id"] for q in interview_bank()}
    iv = p.get("interview")
    if iv is not None and (not isinstance(iv, list) or not set(iv) <= known):
        bad.append("interview: question ids from the interview bank")
    return bad


def section_issues(s: Any, topics: set[str], coding: set[str], sql: set[str]) -> list[str]:
    if not isinstance(s, dict):
        return ["must be a section"]
    bad = []
    if set(s) - SECTION_KEYS:
        bad.append(f"unknown fields: {', '.join(sorted(set(s) - SECTION_KEYS))}")
    if not isinstance(s.get("id"), str) or not ID.match(s["id"]):
        bad.append("id: lowercase letters, digits and dashes")
    if why := plain_issue(s.get("name"), LIMITS["section"]):
        bad.append(f"name: {why}")
    kind = s.get("kind")
    if kind not in KINDS:
        bad.append(f"kind: one of {', '.join(KINDS)}")
    q, m = s.get("questions"), s.get("minutes")
    if not isinstance(q, int) or isinstance(q, bool) or not 1 <= q <= 200:
        bad.append("questions: 1 to 200")
    if not isinstance(m, int) or isinstance(m, bool) or not 1 <= m <= 240:
        bad.append("minutes: 1 to 240")
    tp = s.get("topics") or []
    if not isinstance(tp, list):
        return [*bad, "topics: a list"]
    if kind == "mcq":
        if not tp or not set(tp) <= topics:
            bad.append("topics: nm7 aptitude topics")
        parts = s.get("parts")
        if parts is not None:
            if not isinstance(parts, list) or not parts:
                bad.append("parts: a list")
            else:
                if sum(int(x.get("count") or 0) for x in parts) != q:
                    bad.append("parts: their counts must add up to the questions")
                if any(not set(x.get("topics") or []) or not set(x.get("topics") or []) <= set(tp) for x in parts):
                    bad.append("parts: topics from the section's topics")
    elif kind == "coding":
        if not set(tp) <= coding:
            bad.append("topics: nm7 coding topics")
        n = s.get("sql", 0)
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= (q if isinstance(q, int) else 0):
            bad.append("sql: 0 up to the questions")
        if not set(s.get("sqlTopics") or []) <= sql:
            bad.append("sqlTopics: nm7 SQL topics")
    elif kind == "essay":
        if q != 1:
            bad.append("questions: an essay section has 1")
    if s.get("hardOnly") and kind != "mcq":
        bad.append("hardOnly: multiple-choice sections only")
    return bad


def link_ok(link: str, pack_ids: set[str] | None = None) -> bool:
    """An nm7 page a pack may open."""
    path, _, query = link.partition("?")
    if path in STATIC_LINKS:
        return not query
    m = re.match(r"^/me/practice/aptitude/([a-z0-9-]+)$", path)
    if m:
        return m.group(1) in TOPIC_NAMES and not query
    m = re.match(r"^/me/prep/([a-z0-9-]+)$", path)
    if m:
        ok_q = not query or (query.startswith("tab=") and query[4:] in TABS)
        return ok_q and (pack_ids is None or m.group(1) in pack_ids)
    return False


# ---------- tidy ----------


def largest_remainder(total: int, weights: list[int]) -> list[int]:
    """`total` split in proportion to `weights` (each at least 1 while total allows)."""
    s = sum(weights) or 1
    raw = [total * w / s for w in weights]
    out = [int(r) for r in raw]
    order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - int(raw[i])), i))
    for i in range(total - sum(out)):
        out[order[i % len(order)]] += 1
    return out


def tidy(p: dict[str, Any]) -> dict[str, Any]:
    """A pack as stored: spaces tidied, the letter from the name when missing, parts rescaled to the questions (or
    dropped when their topics left the section), essays at 1 question, the total minutes added up."""
    p = {k: v for k, v in p.items() if k in PACK_KEYS}
    for k in ("name", "company", "role"):
        if isinstance(p.get(k), str):
            p[k] = " ".join(p[k].split())
    if not p.get("letter") and isinstance(p.get("name"), str) and p["name"]:
        p["letter"] = p["name"][0].upper()
    elif isinstance(p.get("letter"), str):
        p["letter"] = p["letter"].strip()[:1].upper()
    secs = []
    for s in p.get("sections") or []:
        if not isinstance(s, dict):
            secs.append(s)
            continue
        s = {k: v for k, v in s.items() if k in SECTION_KEYS}
        if isinstance(s.get("name"), str):
            s["name"] = " ".join(s["name"].split())
        if s.get("kind") == "essay":
            s["questions"] = 1
        if s.get("kind") != "mcq":
            s.pop("parts", None)
            s.pop("hardOnly", None)
        if s.get("kind") != "coding":
            s.pop("sql", None)
            s.pop("sqlTopics", None)
        parts = s.get("parts")
        if isinstance(parts, list) and parts:
            keep = set(s.get("topics") or [])
            if any(not set(x.get("topics") or []) <= keep for x in parts):
                s.pop("parts")
            elif isinstance(s.get("questions"), int) and sum(int(x.get("count") or 0) for x in parts) != s["questions"]:
                counts = largest_remainder(s["questions"], [int(x.get("count") or 1) for x in parts])
                s["parts"] = [{**x, "count": c} for x, c in zip(parts, counts, strict=True) if c > 0]
        if not s.get("hardOnly"):
            s.pop("hardOnly", None)
        secs.append(s)
    p["sections"] = secs
    for k in ("rounds", "notInMock", "notes"):
        p[k] = [" ".join(str(x).split()) for x in (p.get(k) or []) if str(x).strip()]
    p["totalMinutes"] = sum(int(s.get("minutes") or 0) for s in secs if isinstance(s, dict))
    return p


def starter(pid: str, name: str, company: str, role: str, today: str) -> dict[str, Any]:
    """A new pack Admin adds: the common campus pattern to edit from."""
    q = [t for t in TOPIC_NAMES if t in {"percentages", "profit-loss", "time-work", "time-speed-distance", "interest"}]
    return tidy({
        "id": pid, "name": name, "company": company, "role": role, "lastChecked": today,
        "sections": [
            {"id": "numerical", "name": "Numerical ability", "kind": "mcq", "questions": 20, "minutes": 25,
             "topics": [*q, "di-tables", "di-charts"]},
            {"id": "logical", "name": "Logical reasoning", "kind": "mcq", "questions": 20, "minutes": 25,
             "topics": ["series", "coding-decoding", "blood-relations", "directions", "seating", "syllogisms"]},
            {"id": "verbal", "name": "Verbal ability", "kind": "mcq", "questions": 20, "minutes": 20,
             "topics": sorted(VERBAL)},
            {"id": "coding", "name": "Coding", "kind": "coding", "questions": 2, "minutes": 45,
             "topics": ["arrays", "strings"]},
        ],
        "rounds": ["Technical interview", "HR interview"], "notInMock": [], "notes": [],
    })  # fmt: skip


# ---------- views ----------

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")  # fmt: skip


def month(day: str | None) -> str:
    """'December 2026' for a YYYY-MM-DD day ('' when there is none)."""
    try:
        d = date.fromisoformat(str(day))
    except ValueError:
        return ""
    return f"{MONTHS[d.month - 1]} {d.year}"


def practice_link(s: dict[str, Any]) -> str | None:
    """The nm7 practice page for a section."""
    kind = s.get("kind")
    if kind == "mcq":
        tp = s.get("topics") or []
        return f"/me/practice/aptitude/{tp[0]}" if len(tp) == 1 else "/me/practice/aptitude"
    if kind == "coding":
        return "/me/practice/sql" if s.get("sql", 0) >= s.get("questions", 0) else "/me/practice/coding"
    if kind == "essay":
        return "/me/practice/aptitude/essay"
    return None


def section_view(s: dict[str, Any]) -> dict[str, Any]:
    tp = s.get("topics") or []
    names = [{"id": t, "name": TOPIC_NAMES.get(t) or t.replace("-", " ").capitalize(),
              "link": f"/me/practice/aptitude/{t}" if s["kind"] == "mcq" else None} for t in tp]  # fmt: skip
    out = {
        "id": s["id"], "name": s["name"], "kind": s["kind"], "questions": s["questions"], "minutes": s["minutes"],
        "topics": names, "practice": practice_link(s), "inMock": s["kind"] != "other",
        "hardOnly": bool(s.get("hardOnly")),
        "sql": int(s.get("sql") or 0), "sqlTopics": list(s.get("sqlTopics") or []),
    }  # fmt: skip
    if s["kind"] == "coding" and 0 < out["sql"] < s["questions"]:
        out["sqlPractice"] = "/me/practice/sql"
    return out


def card(p: dict[str, Any]) -> dict[str, Any]:
    secs = p.get("sections") or []
    return {
        "id": p["id"], "name": p["name"], "company": p["company"], "letter": p["letter"], "role": p["role"],
        "sections": len(secs), "questions": sum(s["questions"] for s in secs if s["kind"] != "other"),
        "totalMinutes": p["totalMinutes"], "lastChecked": p["lastChecked"], "checkedMonth": month(p["lastChecked"]),
    }  # fmt: skip


# ---------- mock tests (the existing engine runs them) ----------


def mock_id(pack_id: str, section_id: str | None = None) -> str:
    return f"{MOCK_PREFIX}{pack_id}" + (f"{SECTION_SEP}{section_id}" if section_id else "")


def parse_mock_id(test_id: str) -> tuple[str, str | None] | None:
    """(pack id, section id or None) of a pack mock test id, else None."""
    if not isinstance(test_id, str) or not test_id.startswith(MOCK_PREFIX):
        return None
    pid, _, sid = test_id[len(MOCK_PREFIX) :].partition(SECTION_SEP)
    if not ID.match(pid) or (sid and not ID.match(sid)):
        return None
    return pid, sid or None


def coding_levels(n: int) -> dict[str, int]:
    """Coding problems by level: 1 medium; 2 easy + medium; 3 easy + medium + hard; more go round the levels."""
    if n <= 0:
        return {}
    if n == 1:
        return {"medium": 1}
    order = ("easy", "medium", "hard")
    out = {lv: 0 for lv in order}
    for i in range(n):
        out[order[i % 3]] += 1
    return {k: v for k, v in out.items() if v}


def engine_section(s: dict[str, Any]) -> dict[str, Any] | None:
    """A pack section as a mock engine section (None for a round nm7 doesn't run)."""
    q, base = s["questions"], {"id": s["id"], "name": s["name"], "minutes": s["minutes"]}
    if s["kind"] == "mcq":
        tp = list(s.get("topics") or [])
        kind = "verbal" if tp and set(tp) <= VERBAL else "aptitude"
        out = {**base, "kind": kind, "count": q, "whenAvailable": True}
        if s.get("parts"):
            out["parts"] = [{"topics": list(x["topics"]), "count": int(x["count"]),
                             **({"levels": {"hard": int(x["count"])}} if s.get("hardOnly") else {})}
                            for x in s["parts"]]  # fmt: skip
        else:
            out["topics"] = tp
            if s.get("hardOnly"):
                out["levels"] = {"hard": q}
        return out
    if s["kind"] == "coding":
        n_sql = int(s.get("sql") or 0)
        out = {**base, "kind": "coding", "levels": coding_levels(q - n_sql)}
        if n_sql:
            out["sql"] = {"medium": n_sql}
            if s.get("sqlTopics"):
                out["sqlTopics"] = list(s["sqlTopics"])
        return out
    if s["kind"] == "essay":
        return {**base, "kind": "essay", "count": 1, "marks": 10, "whenAvailable": True}
    return None


def mock_test(p: dict[str, Any], section_id: str | None = None) -> dict[str, Any] | None:
    """The engine's test for a pack's full mock (section_id None) or one section test (None when there is no such
    section, or it is a round nm7 doesn't run)."""
    secs = p.get("sections") or []
    if section_id:
        s = next((x for x in secs if x["id"] == section_id), None)
        e = engine_section(s) if s else None
        if not e:
            return None
        return {"id": mock_id(p["id"], section_id), "name": f"{p['name']} section test: {s['name']}",
                "company": p["company"], "sections": [e], "packId": p["id"]}  # fmt: skip
    built = [e for s in secs if (e := engine_section(s))]
    if not built:
        return None
    others = [s["name"] for s in secs if s["kind"] == "other"]
    return {"id": mock_id(p["id"]), "name": f"{p['name']} full mock", "company": p["company"], "sections": built,
            "notIncluded": others + list(p.get("notInMock") or []), "packId": p["id"]}  # fmt: skip


# ---------- the 4-week plan ----------


def _task(kind: str, title: str, link: str, minutes: int, **ref: Any) -> dict[str, Any]:
    return {"kind": kind, "title": title, "link": link, "minutes": minutes, **ref}


def plan(p: dict[str, Any]) -> list[dict[str, Any]]:
    """[{key, title, tasks: [{id, kind, title, link, minutes, test?, nth?}]}]: four weeks, each ending with its
    checkpoint. Kinds are the drive sprint's (sprint_rules.KINDS), so a college can give the same plan as a sprint."""
    pid, name = p["id"], p["name"]
    tab = f"/me/prep/{pid}?tab=mocks"
    secs = [s for s in p.get("sections") or [] if s["kind"] != "other"]
    mcq = [s for s in secs if s["kind"] == "mcq"]
    coding = next((s for s in secs if s["kind"] == "coding"), None)
    has_sql = any(int(s.get("sql") or 0) for s in secs)
    seen: list[str] = []
    for s in mcq:
        for t in s.get("topics") or []:
            if t not in seen:
                seen.append(t)
                break
    timed = _task("aptitude", "Checkpoint: a timed aptitude test", "/me/practice/aptitude/test", 30)
    basics = [_task("course", "Aptitude course: the next lesson", "/me/courses/aptitude", 20)]
    basics += [_task("aptitude", f"{TOPIC_NAMES.get(t, t)}: 10 practice questions", f"/me/practice/aptitude/{t}", 20)
               for t in seen[:3]]  # fmt: skip
    basics += [_task("coding", "Programming basics: solve 2 problems", "/me/practice/basics", 20), timed]
    speed = [
        _task("mock", f"Section test: {s['name']} ({s['questions']} questions in {s['minutes']} minutes)", tab,
              s["minutes"], test=mock_id(pid, s["id"]))
        for s in [x for x in secs if x["kind"] != "coding"][:4]
    ]  # fmt: skip
    if coding:
        speed.append(_task("coding", "Coding practice: solve 1 problem in 30 minutes", "/me/practice/coding", 30))
    if has_sql:
        speed.append(_task("sql", "SQL practice: solve 2 problems", "/me/practice/sql", 25))
    speed.append(
        _task("mock", f"Checkpoint: section test: {coding['name']}", tab, coding["minutes"],
              test=mock_id(pid, coding["id"]))
        if coding else {**timed}
    )  # fmt: skip
    total = p["totalMinutes"]
    full = [
        _task("mock", f"Full mock 1: {name} ({total} minutes)", tab, total, test=mock_id(pid), nth=1),
        _task("aptitude", "Aptitude practice: the topics your mock report shows as weak", "/me/practice/aptitude", 20),
        _task("coding", "Coding practice: solve 1 problem", "/me/practice/coding", 30) if coding
        else _task("aptitude", "A timed aptitude test", "/me/practice/aptitude/test", 30),
        _task("mock", f"Checkpoint: full mock 2: {name} ({total} minutes)", tab, total, test=mock_id(pid), nth=2),
    ]  # fmt: skip
    final = [
        _task("resume", f"Resume: run the ATS check and reach {ATS_GOAL} or more", "/me/ats", 20),
        _task("interview", "Interview practice: answer the 5 common questions", "/me/simple/practice", 20),
        _task("interview", f"Interview questions: read the {name} model answers, then answer out loud",
              f"/me/prep/{pid}?tab=interview", 25),
        _task("resume", "Resume: update your projects and skills", "/me/resumes", 20),
        _task("aptitude", "Final check: a timed aptitude test", "/me/practice/aptitude/test", 30),
    ]  # fmt: skip
    out = []
    for (key, title, _), tasks in zip(WEEKS, (basics, speed, full, final), strict=True):
        out.append({"key": key, "title": title,
                    "tasks": [{"id": f"{key}-{i + 1}", **t} for i, t in enumerate(tasks)]})  # fmt: skip
    return out


def plan_links(p: dict[str, Any]) -> list[str]:
    return [t["link"] for w in plan(p) for t in w["tasks"]]


def sprint_steps(p: dict[str, Any]) -> list[tuple[str, str, int, list[tuple], tuple]]:
    """The plan as drive sprint steps (sprint_rules.plan): (key, title, weight, rotation, checkpoint)."""
    out = []
    for (key, title, weight), w in zip(WEEKS, plan(p), strict=True):
        tasks = [(t["kind"], t["title"], t["link"], t["minutes"]) for t in w["tasks"]]
        out.append((key, title, weight, tasks[:-1] or tasks, tasks[-1]))
    return out


def plan_done(weeks: list[dict[str, Any]], acts: dict[str, set[str]], mocks: dict[str, Any]) -> set[str]:
    """Task ids done. acts = {kind: {IST days of the last PLAN_DAYS days with an activity of that kind}}; mocks =
    {full: number of finished full mocks of this pack, sections: {test id: True}}. A mock task is done from this
    pack's own mocks; every other task: each active day of its kind completes the earliest open task of that kind."""
    done: set[str] = set()
    tasks = [t for w in weeks for t in w["tasks"]]
    by_kind: dict[str, list[dict[str, Any]]] = {}
    for t in tasks:
        if t["kind"] == "mock" and t.get("test"):
            if t.get("nth"):
                if mocks.get("full", 0) >= t["nth"]:
                    done.add(t["id"])
            elif (mocks.get("sections") or {}).get(t["test"]):
                done.add(t["id"])
            continue
        by_kind.setdefault(t["kind"], []).append(t)
    for kind, ts in by_kind.items():
        done |= {t["id"] for t in ts[: len(acts.get(kind) or ())]}
    return done


# ---------- interview questions and the checklist ----------


def interview(p: dict[str, Any]) -> dict[str, list[dict[str, str]]]:
    want = p.get("interview")
    qs = [q for q in interview_bank() if want is None or q["id"] in want]
    return {t: [{"id": q["id"], "q": q["q"], "a": q["a"]} for q in qs if q["type"] == t] for t in INTERVIEW_TYPES}


def checklist(ticks: dict[str, Any], ats_best: int | None, full_mocks: int) -> list[dict[str, Any]]:
    """The checklist with each item's state. ticks = {key: when} (the student's own); the auto items are worked out:
    ats from the best of the latest ATS checks, mocks from this pack's finished full mocks."""
    out = []
    for key, text, auto in CHECKLIST:
        if key == "ats":
            done, note = (
                ats_best is not None and ats_best >= ATS_GOAL,
                (f"Best score: {ats_best}" if ats_best is not None else ""),
            )
        elif key == "mocks":
            done, note = full_mocks >= FULL_MOCKS, f"{min(full_mocks, FULL_MOCKS)} of {FULL_MOCKS} done"
        else:
            done, note = key in ticks, ""
        out.append({"key": key, "text": text, "auto": auto, "done": bool(done), "note": note})
    return out


def progress(weeks: list[dict[str, Any]], done: set[str], items: list[dict[str, Any]]) -> dict[str, int]:
    """A student's progress on a pack: plan tasks and checklist items done, of all."""
    total = sum(len(w["tasks"]) for w in weeks) + len(items)
    n = len(done) + sum(1 for x in items if x["done"])
    return {"pct": round(100 * n / total) if total else 0, "done": n, "total": total}
