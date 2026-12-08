#!/usr/bin/env python3
"""Builds one Nm7 Placement aptitude topic file from a Python source file, checking every question.

    python3 scripts/aptitude/build_topic.py <topic-id> scripts/aptitude/topics/<topic-id>.py [--balance] [--partial]
                                            [--verify]
    python3 scripts/aptitude/build_topic.py --self-test

The source defines QUESTIONS, a list of dicts (write them by hand or generate them with code), and for reading
comprehension also PASSAGES = {"rc-1": {"title": ..., "text": ...}}. See scripts/aptitude/README.md for the format
and two complete examples. Ids are given in order per level (e1..e40, m1..m40, h1..h20) unless an entry sets
"id": "m7"; "similar" may use the short ids ("m7") or full ones ("apt-<topic>-m7").

Each question is checked before anything is written:
  - quant and DI: "check" (a Python expression string, a function, or a value) gives the exact answer with
    fractions.Fraction; every option is read as a number (plain, 1,25,000, 3/4, 2 1/2, 2½, 25%, ₹1,250, Rs 12.5 lakh,
    3:4 and 2:3:5 ratios, 10:30 am, durations like "2 hours 30 minutes" / "2.5 hours" / "45 days", a number with a
    unit such as "54 km/h") or taken from "values" [one per option, None for a non-number]; exactly one option must
    equal the answer, and it must be "answer". A percentage reads as its number (25% is 25). Durations in different
    units are turned into "time_unit" (or the largest unit used). DI checks can read the question's data with
    col("Name"), row("Label"), series("Name"), labels.
  - reasoning: "solve", a function that tries every possibility (arrangements, family trees, letter shifts, Venn
    cases) and returns the option indices consistent with the question; it must return exactly {answer}. A numeric
    series question may use "check" instead.
  - verbal: no code check (an independent review marks each question); "check" / "solve" are used if given.
  - programming (pseudocode): "code" is the pseudocode shown (monospace, at most 40 lines of 72 characters) and
    "python" its Python translation, run with PRELUDE below (C-style "/" and "mod", show() for Print); exactly one
    option must equal what it prints, and it must be "answer". "subtopic" names the idea tested. Both stay in the
    source; the build also writes scripts/aptitude/verified/<topic>.json (each id with its subtopic, the printed
    output, the code's SHA-256 and the translation) so the app's tests can re-check the answers without Python.
  - technical (MS Office, networking and security, cloud, CS fundamentals, AI literacy): what a program can work out
    is worked out by tech_verify.py, from a source-only key: "excel" (a small spreadsheet evaluator; formula copies
    with $ references), "sql" (run on SQLite), "ip" (Python's ipaddress) or "complexity" (the code is run for growing
    n and must fit exactly one class clearly); exactly one option must equal the result, and it must be "answer". The
    rest have no code check (an independent review reads them). "code" (a monospace block, as in pseudocode) is
    optional. No two questions in the group read nearly the same: within the topic the masked 5-gram check is an
    error (over text and code), and across the five topics so is a difflib ratio of 0.9 or more on the normalised text.
  - every question: level, text, 4 options distinct after normalising (and as numbers), answer 0..3, 3 hints,
    solution, shortcut, mistake {option: a wrong option, text}, distractors explaining every wrong option, 2 or 3
    similar ids in this topic, seconds 15..600 (default 45 / 75 / 120 by level), data only and always for DI (a table
    {caption, columns, rows} or a chart {type bar|line|pie, title, labels, series [{name, values}]}), a passage only and
    always for reading comprehension (3 to 5 questions per passage); no outside sites, links, "asked by <company>",
    emoji, arrows or check marks.
  - the topic: 40 easy, 40 medium, 20 hard, or the topic's own "plan" in topics.json (pseudocode: 120 / 120 / 60)
    (--partial checks a draft and never writes; --verify builds in memory and fails if the written files differ),
    each answer slot A..D between 15% and 35% of the topic (--balance swaps options so the answers spread evenly; then no text may say
    "option B"), no question that is a near-duplicate (numbers masked, word 5-grams, Jaccard > 0.8) of one in any other
    topic file already built, and no two questions in the topic with the same text.

Writes frontend/src/content/aptitude/questions/<topic>.json (one question per line) and, for reading comprehension,
passages/<topic>.json.
"""

import copy
import hashlib
import inspect
import ipaddress
import json
import math
import random
import re
import runpy
import signal
import sys
import tempfile
from difflib import SequenceMatcher
from fractions import Fraction
from pathlib import Path

import tech_verify

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend/src/content/aptitude"
LEVEL = {"e": "easy", "m": "medium", "h": "hard"}
PLAN = {"easy": 40, "medium": 40, "hard": 20}
SECONDS = {"easy": 45, "medium": 75, "hard": 120}
CODE_CHECK = {"quant": "check", "di": "check", "reasoning": "solve", "programming": "python"}
BANNED = re.compile(r"indiabix|prepinsta|geeksforgeeks|geeks for geeks|javatpoint|lofoya|sawaal|freshersworld|"
                    r"asked by \w|https?:|www\.", re.IGNORECASE)  # fmt: skip
# the characters frontend/src/noEmoji.test.js bans: arrows, symbols used as icons, emoji, VS16, keycap
SYMBOLS = re.compile("[\u2190-\u21ff\u2300-\u23ff\u2460-\u24ff\u25a0-\u25ff\u2600-\u27bf\u2900-\u297f\u2b00-\u2bff"
                     "\U0001f000-\U0001faff\ufe0f\u20e3]")  # fmt: skip
LETTER_REF = re.compile(r"\b(?:option|choice|answer)\s*\(?[A-D]\)?(?![a-z])|\([a-d]\)")
OUT_KEYS = ["id", "topic", "level", "passage", "text", "code", "data", "options", "answer", "hints", "solution",
            "shortcut", "mistake", "distractors", "similar", "seconds"]  # fmt: skip
SOURCE_ONLY = {"check", "solve", "values", "time_unit", "python", "subtopic", "excel", "sql", "ip", "complexity"}
TECHNICAL = "technical"  # the group whose answers tech_verify.py works out where it can
SIMILAR_RATIO = 0.9  # technical: difflib ratio of two normalised questions at or over which they are near-duplicates
VERIFIED = ROOT / "scripts/aptitude/verified"
# Pseudocode topics (group "programming"): each question's "python" (a translation of its "code") runs with these
# helpers, which pin down the conventions the topic intro states: "/" between integers truncates toward zero (C
# style, so -7 / 2 is -3), "mod" keeps the sign of the left number (-7 mod 2 is -1), and every Print adds one value to
# a single output line (values separated by one space). Comparisons are written as int(...) where the pseudocode
# uses them as numbers (true is 1, false is 0), and C operator precedence is written out with brackets.
PRELUDE = """
def div(a, b):
    if b == 0:
        raise ZeroDivisionError("division by zero in the pseudocode")
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q

def mod(a, b):
    return a - div(a, b) * b

__out = []

def show(*xs):
    __out.extend(str(x) for x in xs)
"""


WORKED_OUT = {}  # technical topic -> {kind: how many answers tech_verify.py worked out} (filled by build)


class Bad(Exception):
    pass


def topics():
    return {t["id"]: t for t in json.loads((CONTENT / "topics.json").read_text(encoding="utf-8"))["topics"]}


# ---- reading options as exact values -------------------------------------------------------------------------------

VULGAR = {"½": " 1/2", "⅓": " 1/3", "⅔": " 2/3", "¼": " 1/4", "¾": " 3/4", "⅕": " 1/5", "⅖": " 2/5", "⅗": " 3/5",
          "⅘": " 4/5", "⅙": " 1/6", "⅚": " 5/6", "⅛": " 1/8", "⅜": " 3/8", "⅝": " 5/8", "⅞": " 7/8"}  # fmt: skip
NUM = r"[-+]?(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?|\.\d+)"
TIME_UNITS = {"day": 86400, "hour": 3600, "minute": 60, "second": 1}
TIME_WORD = {"days": "day", "day": "day", "hours": "hour", "hour": "hour", "hrs": "hour", "hr": "hour", "h": "hour",
             "minutes": "minute", "minute": "minute", "mins": "minute", "min": "minute", "seconds": "second",
             "second": "second", "secs": "second", "sec": "second", "s": "second"}  # fmt: skip
SCALE = {"lakh": 100000, "lakhs": 100000, "lac": 100000, "crore": 10**7, "crores": 10**7, "thousand": 1000,
         "hundred": 100, "k": 1000}  # fmt: skip
DURATION = re.compile(rf"^(?:({NUM})\s*({'|'.join(sorted(TIME_WORD, key=len, reverse=True))})\b\.?\s*(?:and\s+)?)+$",
                      re.IGNORECASE)  # fmt: skip
DURATION_PART = re.compile(rf"({NUM})\s*({'|'.join(sorted(TIME_WORD, key=len, reverse=True))})\b", re.IGNORECASE)


def frac(s):
    s = s.strip()
    m = re.fullmatch(r"([-+]?)(\d+)\s+(\d+)/(\d+)", s)
    if m:
        v = int(m.group(2)) + Fraction(int(m.group(3)), int(m.group(4)))
        return -v if m.group(1) == "-" else v
    return Fraction(s)


def parse_option(text):
    """An option's exact value: ("num", Fraction) | ("ratio", tuple) | ("time", {unit: Fraction}) | None."""
    t = str(text).strip()
    for k, v in VULGAR.items():
        t = t.replace(k, v)
    t = re.sub(r"^(?:₹|rs\.?|inr)\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    t = re.sub(r"\s+", " ", t).strip().rstrip(".")
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})\s*([ap])\.?\s*m\.?", t, re.IGNORECASE)
    if m:
        h, mi = int(m.group(1)) % 12, int(m.group(2))
        return ("num", Fraction(h + (12 if m.group(3).lower() == "p" else 0)) + Fraction(mi, 60))
    if re.fullmatch(r"\d+(?:\.\d+)?(?:\s*:\s*\d+(?:\.\d+)?)+", t):
        parts = [Fraction(p) for p in re.split(r"\s*:\s*", t)]
        return ("ratio", norm_ratio(parts))
    if DURATION.fullmatch(t):
        out = {}
        for n, u in DURATION_PART.findall(t):
            unit = TIME_WORD[u.lower()]
            out[unit] = out.get(unit, 0) + frac(n)
        return ("time", out)
    m = re.fullmatch(rf"({NUM})\s*(%|percent|per cent)?\s*(?:([A-Za-z]+)\b)?\s*(.*)", t)
    if m:
        v = frac(m.group(1))
        scale = (m.group(3) or "").lower()
        rest = m.group(4).strip()
        if scale in SCALE:
            v *= SCALE[scale]
        elif scale:
            rest = f"{scale} {rest}".strip()  # a unit word such as km, kg, years, metres
        if rest and not re.fullmatch(r"[A-Za-z°/.\s²³-]+(?:\s*(?:per|an?|each)\s+[A-Za-z]+)?", rest):
            return None
        return ("num", v)
    return None


def norm_ratio(parts):
    if any(p <= 0 for p in parts):
        return tuple(parts)
    den = math.lcm(*[p.denominator for p in parts])
    ints = [int(p * den) for p in parts]
    g = math.gcd(*ints)
    return tuple(i // g for i in ints)


def option_values(q):
    """One exact value per option (None where an option is not a number)."""
    if "values" in q:
        vals = list(q["values"])
        if len(vals) != len(q["options"]):
            raise Bad("values needs one entry per option")
        return [None if v is None else as_value(v) for v in vals]
    parsed = [parse_option(o) for o in q["options"]]
    units = {u for p in parsed if p and p[0] == "time" for u in p[1]}
    if units:
        one = len(units) == 1 and all(p is None or p[0] != "time" or len(p[1]) == 1 for p in parsed)
        unit = q.get("time_unit") or (None if one else max(units, key=TIME_UNITS.get))
        if unit and unit.rstrip("s") in TIME_UNITS:
            unit = unit.rstrip("s")
        out = []
        for p in parsed:
            if p and p[0] == "time":
                if unit:
                    secs = sum(v * TIME_UNITS[u] for u, v in p[1].items())
                    out.append(("num", secs / TIME_UNITS[unit]))
                else:
                    out.append(("num", next(iter(p[1].values()))))
            else:
                out.append(p)
        parsed = out
    return parsed


def as_value(v):
    """A check's answer (or a "values" entry) as ("num", Fraction) | ("ratio", tuple) | ("text", str)."""
    if isinstance(v, bool):
        raise Bad("a check returned True / False, not a value")
    if isinstance(v, (int, Fraction)):
        return ("num", Fraction(v))
    if isinstance(v, float):
        return ("num", Fraction(repr(v)))
    if isinstance(v, (tuple, list)):
        return ("ratio", norm_ratio([Fraction(x) for x in v]))
    if isinstance(v, str):
        p = parse_option(v)
        if p and p[0] == "time":
            return ("num", next(iter(p[1].values()))) if len(p[1]) == 1 else ("text", v)
        return p or ("text", norm_text(v))
    raise Bad(f"a check returned {type(v).__name__}, not a number, ratio or text")


def same(a, b):
    if a is None or b is None:
        return False
    if a[0] == "ratio" and b[0] == "num":
        a, b = b, a
    if a[0] == "num" and b[0] == "ratio":
        return len(b[1]) == 2 and b[1][1] != 0 and a[1] == Fraction(b[1][0], b[1][1])
    return a == b


def norm_text(s):
    return re.sub(r"[\s,]", "", re.sub(r"rs\.?|₹|inr", "", str(s).lower())).rstrip(".")


# ---- running a question's check / solve ----------------------------------------------------------------------------


def data_env(q):
    d = q.get("data") or {}
    table = d.get("table") or {}
    chart = d.get("chart") or {}
    cols = table.get("columns") or []

    def num(v):
        return Fraction(str(v).replace(",", "")) if isinstance(v, (int, float, str)) else v

    def col(name):
        k = cols.index(name)
        return [num(r[k]) for r in table.get("rows") or []]

    def row(label):
        for r in table.get("rows") or []:
            if str(r[0]) == str(label):
                return [num(x) for x in r[1:]]
        raise Bad(f"no table row {label}")

    def series(name=None):
        ss = chart.get("series") or []
        s = ss[0] if name is None else next((x for x in ss if x["name"] == name), None)
        if s is None:
            raise Bad(f"no chart series {name}")
        return [num(v) for v in s["values"]]

    return {"col": col, "row": row, "series": series, "labels": chart.get("labels") or [r[0] for r in table.get("rows") or []]}


def env_for(q):
    return {"Fraction": Fraction, "F": Fraction, "math": math, "comb": math.comb, "perm": math.perm,
            "factorial": math.factorial, "gcd": math.gcd, "lcm": math.lcm, "q": q, **data_env(q)}  # fmt: skip


def call(fn, q):
    n = len(inspect.signature(fn).parameters)
    return fn(q) if n else fn()


def run_check(q):
    c = q["check"]
    if isinstance(c, str):
        v = eval(c, env_for(q))  # noqa: S307  (our own source files)
    elif callable(c):
        v = call(c, q)
    else:
        v = c
    target = as_value(v)
    vals = option_values(q)
    hits = [k for k, x in enumerate(vals) if same(x, target)]
    if target[0] == "text":
        hits = [k for k, o in enumerate(q["options"]) if norm_text(o) == target[1]]
    if hits != [q["answer"]]:
        shown = [None if x is None else str(x[1]) for x in vals]
        raise Bad(f"check gives {target[1]} which matches options {hits}, answer is {q['answer']} (options read as {shown})")


def run_python(source, seconds=5):
    """Runs a pseudocode question's Python translation with PRELUDE; -> the printed line (values joined by spaces)."""
    ns = {"__name__": "pseudocode"}

    def stop(*_):
        raise Bad(f"the Python translation ran for over {seconds} s")

    old = signal.signal(signal.SIGALRM, stop) if hasattr(signal, "SIGALRM") else None
    if old is not None:
        signal.alarm(seconds)
    try:
        exec(compile(PRELUDE + "\n" + source, "<python>", "exec"), ns)  # noqa: S102  (our own source files)
    finally:
        if old is not None:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)
    return " ".join(" ".join(ns["_" + "_out"]).split())


def same_output(a, b):
    return " ".join(str(a).split()) == " ".join(str(b).split())


def run_program(q):
    got = run_python(q["python"])
    hits = [k for k, o in enumerate(q["options"]) if same_output(o, got)]
    if hits != [q["answer"]]:
        raise Bad(f"the Python translation prints {got!r}, which matches options {hits}; answer is {q['answer']}")
    q["_output"] = got


def check_code(code):
    if not isinstance(code, str) or not code.strip():
        raise Bad("a pseudocode question needs code")
    lines = code.split("\n")
    if "\t" in code or len(lines) > 40 or any(len(x) > 72 for x in lines) or code != code.strip("\n"):
        raise Bad("code: no tabs, at most 40 lines of at most 72 characters, no blank first or last line")


def run_technical(q):
    """Works out a technical question's answer where a program can (tech_verify.py); -> the kind checked, or None."""
    try:
        got = tech_verify.work_out(q)
    except Bad:
        raise
    except Exception as e:  # a formula, query or snippet that does not run
        raise Bad(f"could not work the answer out: {type(e).__name__}: {e}") from e
    if got is None:
        return None
    kind, value = got
    hits = tech_verify.matches(kind, value, q["options"])
    if hits != [q["answer"]]:
        raise Bad(f"{kind} check gives {value!r}, which matches options {hits}; answer is {q['answer']}")
    if kind == "excel":
        other = tech_verify.cross_check_excel(q["excel"], value)
        if other not in ("same", "skipped"):
            raise Bad(f"excel cross-check: {other}")
        q["_cross_checked"] = other == "same"
    q["_verified"] = kind
    return kind


def run_solve(q):
    got = call(q["solve"], q)
    got = {got} if isinstance(got, int) else set(got)
    if got != {q["answer"]}:
        raise Bad(f"solve() says options {sorted(got)} fit, answer is {q['answer']}")


# ---- structure -----------------------------------------------------------------------------------------------------


def check_data(d):
    if not isinstance(d, dict) or not (d.get("table") or d.get("chart")):
        raise Bad("data must be {table} or {chart}")
    if d.get("table"):
        t = d["table"]
        if not t.get("caption") or len(t.get("columns") or []) < 2 or not t.get("rows"):
            raise Bad("a table needs a caption, 2+ columns and rows")
        if any(len(r) != len(t["columns"]) for r in t["rows"]):
            raise Bad("a table row has the wrong number of cells")
    if d.get("chart"):
        c = d["chart"]
        if c.get("type") not in ("bar", "line", "pie") or not c.get("title"):
            raise Bad("a chart needs type bar / line / pie and a title")
        if len(c.get("labels") or []) < 2 or not c.get("series"):
            raise Bad("a chart needs 2+ labels and a series")
        if c["type"] == "pie" and len(c["series"]) != 1:
            raise Bad("a pie chart has exactly one series")
        for s in c["series"]:
            vals = s.get("values") or []
            if not s.get("name") or len(vals) != len(c["labels"]):
                raise Bad(f"series {s.get('name')} needs a name and one value per label")
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 for v in vals):
                raise Bad(f"series {s.get('name')} values must be numbers >= 0")


def texts(q):
    """Every piece of text a person reads (for the banned-word and letter checks)."""
    out = [q.get("text", ""), q.get("code", ""), q.get("solution", ""), q.get("shortcut", ""), *q.get("options", []),
           *q.get("hints", [])]
    out += [(q.get("mistake") or {}).get("text", ""), *[str(v) for v in (q.get("distractors") or {}).values()]]
    d = q.get("data") or {}
    out.append(json.dumps(d, ensure_ascii=False))
    return [str(x) for x in out]


def check_question(q, group, rc, passages):
    for k in ("text", "solution", "shortcut"):
        if not isinstance(q.get(k), str) or not q[k].strip():
            raise Bad(f"{k} is missing")
    opts = q.get("options")
    if not isinstance(opts, list) or len(opts) != 4 or any(not isinstance(o, str) or not o.strip() for o in opts):
        raise Bad("needs exactly 4 non-empty text options")
    if len({norm_text(o) for o in opts}) != 4:
        raise Bad("options are not distinct")
    vals = option_values(q) if group in ("quant", "di") or "values" in q else []
    nums = [v for v in vals if v is not None]
    if len(set(nums)) != len(nums):
        raise Bad(f"two options have the same value: {opts}")
    if not isinstance(q.get("answer"), int) or isinstance(q["answer"], bool) or not 0 <= q["answer"] <= 3:
        raise Bad("answer must be 0..3")
    hints = q.get("hints")
    if not isinstance(hints, list) or len(hints) != 3 or any(not isinstance(h, str) or not h.strip() for h in hints):
        raise Bad("needs 3 hints")
    wrong = [k for k in range(4) if k != q["answer"]]
    m = q.get("mistake") or {}
    if m.get("option") not in wrong or not str(m.get("text", "")).strip():
        raise Bad("mistake needs {option: a wrong option, text}")
    dk = sorted(int(k) for k in (q.get("distractors") or {}))
    if dk != wrong or any(not str(v).strip() for v in q["distractors"].values()):
        raise Bad(f"distractors must explain every wrong option {wrong}")
    if not isinstance(q.get("seconds"), int) or not 15 <= q["seconds"] <= 600:
        raise Bad("seconds must be 15..600")
    if group == "programming":
        check_code(q.get("code"))
        if "python" not in q:
            raise Bad("a pseudocode question needs its Python translation")
    elif group == TECHNICAL and "code" in q:
        check_code(q["code"])
    elif "code" in q:
        raise Bad("only pseudocode and technical questions carry code")
    if group == "di":
        if "data" not in q:
            raise Bad("a DI question needs data")
        check_data(q["data"])
    elif "data" in q:
        raise Bad("only DI questions carry data")
    if rc:
        if q.get("passage") not in passages:
            raise Bad(f"passage {q.get('passage')} is not in PASSAGES")
    elif "passage" in q:
        raise Bad("only reading comprehension has passages")
    for t in texts(q):
        if BANNED.search(t):
            raise Bad(f"names an outside site, a company or a link: {BANNED.search(t).group(0)!r}")
        if SYMBOLS.search(t):
            raise Bad(f"has an emoji, arrow or check mark: {SYMBOLS.search(t).group(0)!r}")
    need = CODE_CHECK.get(group)
    if need == "check" and "check" not in q:
        raise Bad("a quant / DI question needs a check")
    if need == "solve" and "solve" not in q and "check" not in q:
        raise Bad("a reasoning question needs solve (or a check for a numeric series)")
    if group == TECHNICAL:
        run_technical(q)
    elif any(k in q for k in tech_verify.KINDS):
        raise Bad("excel / sql / ip / complexity checks are for technical questions")
    if "python" in q:
        run_program(q)
    if "check" in q:
        run_check(q)
        if group == TECHNICAL:
            q["_verified"] = "check"
    if "solve" in q:
        run_solve(q)


# ---- near-duplicates -----------------------------------------------------------------------------------------------


def shingles(text):
    s = re.sub(r"\d[\d,]*(?:\.\d+)?", " # ", str(text).lower().replace("**", ""))
    words = re.sub(r"[^a-z#]+", " ", s).split()
    if len(words) < 5:
        return {tuple(words)}
    return {tuple(words[i : i + 5]) for i in range(len(words) - 4)}


def norm_question(text):
    """A question as compared for near-duplicates: lower case, ** and punctuation dropped, spaces collapsed."""
    return " ".join(re.sub(r"[^a-z0-9√%$=<>+*/^-]+", " ", str(text).lower().replace("**", "")).split())


def similar_pairs(mine, pool, limit=SIMILAR_RATIO):
    """[(my id, other id, ratio)] for each pair whose normalised texts are a difflib ratio of `limit` or more apart."""
    out, seen = [], set()
    for a, x in mine:
        for b, y in pool:
            if a == b or (b, a) in seen:
                continue
            m = SequenceMatcher(None, x, y, autojunk=False)
            if m.real_quick_ratio() < limit or m.quick_ratio() < limit:
                continue
            r = m.ratio()
            if r >= limit:
                seen.add((a, b))
                out.append((a, b, round(r, 2)))
    return out


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def near_duplicates(mine, others, limit=0.8):
    """[(my id, other id, score)] for every pair above the limit."""
    index = {}
    for oid, sh in others:
        for g in sh:
            index.setdefault(g, set()).add(oid)
    found = []
    sh_of = dict(others)
    for qid, sh in mine:
        cands = set().union(*[index.get(g, set()) for g in sh]) if sh else set()
        for oid in cands:
            j = jaccard(sh, sh_of[oid])
            if j > limit:
                found.append((qid, oid, round(j, 2)))
    return found


# ---- the topic -----------------------------------------------------------------------------------------------------


def balance(qs):
    """Moves each answer to an evenly spread slot (A..D in a shuffled cycle) by swapping two options."""
    rnd = random.Random(f"{qs[0]['topic']}:{len(qs)}" if qs else "x")
    slots = []
    while len(slots) < len(qs):
        block = [0, 1, 2, 3]
        rnd.shuffle(block)
        slots += block
    for q, want in zip(qs, slots, strict=False):
        for t in texts({k: v for k, v in q.items() if k != "code"}):
            if LETTER_REF.search(t):
                raise Bad(f"{q['id']}: --balance moves options, so the text may not name one: {LETTER_REF.search(t).group(0)!r}")
        a = q["answer"]
        if a == want:
            continue
        swap = {a: want, want: a}
        q["options"][a], q["options"][want] = q["options"][want], q["options"][a]
        if "values" in q:
            q["values"][a], q["values"][want] = q["values"][want], q["values"][a]
        q["answer"] = want
        q["mistake"]["option"] = swap.get(q["mistake"]["option"], q["mistake"]["option"])
        q["distractors"] = {str(swap.get(int(k), int(k))): v for k, v in q["distractors"].items()}
        if "solve" in q:
            q["solve"] = remap_solve(q["solve"], swap)
    return qs


def remap_solve(fn, swap):
    def solved(*args):
        got = fn(*args)
        got = {got} if isinstance(got, int) else set(got)
        return {swap.get(k, k) for k in got}

    solved.__signature__ = inspect.signature(fn)
    return solved


def plan_of(meta):
    """The topic's easy / medium / hard counts: its own "plan" in topics.json, else the shared one (40 / 40 / 20)."""
    plan = (meta or {}).get("plan") or PLAN
    return {lv: plan[lv] for lv in PLAN}


def prepare(topic, raw):
    """Source entries -> questions with ids, topic, level, string distractor keys and default seconds."""
    used, qs = set(), []
    for k, src in enumerate(raw):
        q = copy.deepcopy(src)  # --balance swaps options: never in the source's own lists
        lv = q.get("level")
        if lv not in PLAN:
            raise Bad(f"entry {k + 1}: level must be easy / medium / hard")
        if "id" in q:
            short = str(q["id"]).rsplit("-", 1)[-1]
            if not re.fullmatch(r"[emh][1-9]\d*", short) or LEVEL[short[0]] != lv:
                raise Bad(f"entry {k + 1}: id {q['id']} does not fit level {lv}")
            if short in used:
                raise Bad(f"entry {k + 1}: id {short} is used twice")
            used.add(short)
            q["_short"] = short
        qs.append(q)
    counters = {"e": 0, "m": 0, "h": 0}
    for q in qs:
        if "_short" not in q:
            p = q["level"][0]
            counters[p] += 1
            while f"{p}{counters[p]}" in used:
                counters[p] += 1
            q["_short"] = f"{p}{counters[p]}"
            used.add(q["_short"])
        q["id"] = f"apt-{topic}-{q.pop('_short')}"
        q["topic"] = topic
        q.setdefault("seconds", SECONDS[q["level"]])
        if isinstance(q.get("mistake"), (tuple, list)):
            q["mistake"] = {"option": q["mistake"][0], "text": q["mistake"][1]}
        if isinstance(q.get("mistake"), dict):
            q["mistake"] = dict(q["mistake"])
        q["distractors"] = {str(k): v for k, v in (q.get("distractors") or {}).items()}
        q["similar"] = [s if str(s).startswith("apt-") else f"apt-{topic}-{s}" for s in q.get("similar") or []]
    order = {"e": 0, "m": 1, "h": 2}
    qs.sort(key=lambda q: (order[q["id"].rsplit("-", 1)[1][0]], int(q["id"].rsplit("-", 1)[1][1:])))
    return qs


def build(topic, raw, passages=None, *, content=CONTENT, partial=False, do_balance=False):
    """-> (questions for the file, passages for the file or None, errors, warnings)."""
    meta = topics().get(topic)
    if not meta:
        raise Bad(f"{topic} is not a topic in topics.json")
    group, rc = meta["group"], topic == "reading-comprehension"
    plan = plan_of(meta)
    passages = passages or {}
    errors, warnings = [], []
    qs = prepare(topic, raw)
    if do_balance:
        balance(qs)
    ids = {q["id"] for q in qs}
    for q in qs:
        try:
            check_question(q, group, rc, passages)
        except Bad as e:
            errors.append(f"{q['id']}: {e}")
        except Exception as e:  # a broken check / solve function
            errors.append(f"{q['id']}: check or solve failed: {type(e).__name__}: {e}")
        sim = q.get("similar") or []
        if not 2 <= len(sim) <= 3 or len(set(sim)) != len(sim) or any(s == q["id"] or s not in ids for s in sim):
            errors.append(f"{q['id']}: similar must be 2 or 3 other ids in this topic, got {sim}")
    if group == TECHNICAL:
        WORKED_OUT[topic] = {}
        for q in qs:
            if q.get("_verified"):
                WORKED_OUT[topic][q["_verified"]] = WORKED_OUT[topic].get(q["_verified"], 0) + 1
            if q.get("_cross_checked"):
                WORKED_OUT[topic]["excel also by formulas"] = WORKED_OUT[topic].get("excel also by formulas", 0) + 1
    counts = {lv: sum(1 for q in qs if q["level"] == lv) for lv in PLAN}
    full = counts == plan
    if not full and not partial:
        errors.append(f"counts {counts}, planned {plan} (use --partial to check a draft)")
    if full or len(qs) >= 20:
        for k in range(4):
            share = sum(1 for q in qs if q["answer"] == k) / len(qs)
            if not 0.15 <= share <= 0.35:
                errors.append(f"answer {'ABCD'[k]} is {share:.0%} of the topic (keep 15% to 35%; --balance spreads them)")
    if rc:
        per = {}
        for q in qs:
            per[q.get("passage")] = per.get(q.get("passage"), 0) + 1
        for pid, p in passages.items():
            n = per.get(pid, 0)
            if not str((p or {}).get("text", "")).strip() or not str(p.get("title", "")).strip():
                errors.append(f"passage {pid}: needs a title and text")
            elif BANNED.search(p["text"]) or SYMBOLS.search(p["text"]):
                errors.append(f"passage {pid}: has an outside site, link or emoji")
            if not 3 <= n <= 5 and not partial:
                errors.append(f"passage {pid}: {n} questions (3 to 5)")
    elif passages:
        errors.append("only reading comprehension has PASSAGES")
    seen = {}
    for q in qs:
        key = re.sub(r"\s+", " ", (q["text"] + "\n" + q.get("code", "")).strip().lower())
        if key in seen and not rc:
            errors.append(f"{q['id']}: the same text as {seen[key]}")
        seen.setdefault(key, q["id"])
    tech = group == TECHNICAL
    whole = (lambda q: q["text"] + "\n" + q.get("code", "")) if tech else (lambda q: q["text"])
    others, tech_others = [], []
    tech_topics = {k for k, t in topics().items() if t["group"] == TECHNICAL}
    for f in sorted((content / "questions").glob("*.json")):
        if f.stem == topic:
            continue
        rows = json.loads(f.read_text(encoding="utf-8"))
        others += [(o["id"], shingles(o["text"])) for o in rows]
        if tech and f.stem in tech_topics:
            tech_others += [(o["id"], norm_question(whole(o))) for o in rows]
    for a, b, j in near_duplicates([(q["id"], shingles(q["text"])) for q in qs], others):
        errors.append(f"{a}: near-duplicate of {b} (similarity {j})")
    within = near_duplicates([(q["id"], shingles(whole(q))) for q in qs], [(q["id"], shingles(whole(q))) for q in qs])
    close = sorted({tuple(sorted((a, b))) for a, b, _ in within if a != b})
    if tech:
        mine = [(q["id"], norm_question(whole(q))) for q in qs]
        errors += [f"{a}: near-duplicate of {b} in this topic (word 5-grams, numbers masked)" for a, b in close]
        pairs = similar_pairs(mine, mine + tech_others)
        errors += [f"{a}: near-duplicate of {b} (normalised text, ratio {r})" for a, b, r in pairs]
    elif close and group != "programming":  # pseudocode questions share one prompt; their code differs
        warnings.append(f"{len(close)} pairs in this topic read almost the same with numbers masked, e.g. {close[:3]}")
    out = [{k: q[k] for k in OUT_KEYS if k in q and k not in SOURCE_ONLY} for q in qs]
    if group == "programming":
        out = {"questions": out, "verified": [verified_row(q) for q in qs]}
    return out, (passages if rc else None), errors, warnings


def verified_row(q):
    """What the app's tests re-check without Python: the snippet, its translation and what the translation printed."""
    return {"id": q["id"], "level": q["level"], "subtopic": q.get("subtopic", ""), "output": q.get("_output"),
            "code_sha256": hashlib.sha256(q.get("code", "").encode("utf-8")).hexdigest(), "python": q.get("python", "")}


def rendered(out, passages):
    """{relative path: file text} for what build() made."""
    verified = None
    if isinstance(out, dict):
        out, verified = out["questions"], out["verified"]
    files = {}
    lines = [json.dumps(q, ensure_ascii=False, separators=(", ", ": ")) for q in out]
    files["questions"] = "[\n" + ",\n".join(lines) + "\n]\n"
    if passages is not None:
        files["passages"] = json.dumps(passages, ensure_ascii=False, indent=1) + "\n"
    if verified is not None:
        rows = [json.dumps(v, ensure_ascii=False, separators=(", ", ": ")) for v in verified]
        files["verified"] = "[\n" + ",\n".join(rows) + "\n]\n"
    return files


def paths_for(topic, content=CONTENT, verified_dir=VERIFIED):
    return {"questions": content / "questions" / f"{topic}.json", "passages": content / "passages" / f"{topic}.json",
            "verified": verified_dir / f"{topic}.json"}  # fmt: skip


def verify(topic, out, passages, content=CONTENT, verified_dir=VERIFIED):
    """--verify: [the files that differ from what the source builds now] (nothing is written)."""
    where = paths_for(topic, content, verified_dir)
    return [str(where[k].relative_to(ROOT) if where[k].is_relative_to(ROOT) else where[k])
            for k, text in rendered(out, passages).items()
            if not where[k].exists() or where[k].read_text(encoding="utf-8") != text]  # fmt: skip


def write(topic, out, passages, content=CONTENT, verified_dir=VERIFIED):
    if isinstance(out, dict) or passages is not None:
        where = paths_for(topic, content, verified_dir)
        for k, text in rendered(out, passages).items():
            where[k].parent.mkdir(parents=True, exist_ok=True)
            where[k].write_text(text, encoding="utf-8")
        return
    (content / "questions").mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(q, ensure_ascii=False, separators=(", ", ": ")) for q in out]
    (content / "questions" / f"{topic}.json").write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")
    if passages is not None:
        (content / "passages").mkdir(parents=True, exist_ok=True)
        text = json.dumps(passages, ensure_ascii=False, indent=1) + "\n"
        (content / "passages" / f"{topic}.json").write_text(text, encoding="utf-8")


def main(argv):
    flags = {a for a in argv if a.startswith("--")}
    args = [a for a in argv if not a.startswith("--")]
    if "--self-test" in flags:
        return self_test()
    if len(args) != 2:
        print(__doc__)
        return 2
    topic, source = args
    ns = runpy.run_path(source)
    try:
        out, passages, errors, warnings = build(topic, ns["QUESTIONS"], ns.get("PASSAGES"),
                                                partial="--partial" in flags, do_balance="--balance" in flags)  # fmt: skip
    except Bad as e:
        print(f"FAILED: {e}")
        return 1
    for w in warnings:
        print(f"note: {w}")
    if errors:
        print(f"FAILED: {len(errors)} problems")
        for e in errors:
            print(f"  {e}")
        return 1
    n = len(out["questions"] if isinstance(out, dict) else out)
    kinds = WORKED_OUT.get(topic)
    if kinds is not None:
        main_kinds = {k: v for k, v in kinds.items() if k in tech_verify.KINDS or k == "check"}
        print("worked out by a program: " + (", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) or "none")
              + f"; {n - sum(main_kinds.values())} reviewed by hand")  # fmt: skip
    if "--partial" in flags:
        print(f"draft OK: {n} questions checked; nothing written (--partial)")
        return 0
    if "--verify" in flags:
        stale = verify(topic, out, passages)
        if stale:
            print(f"FAILED: out of date with {source} (run the builder to write them): {', '.join(stale)}")
            return 1
        print(f"verify OK: {n} questions match {source}")
        return 0
    write(topic, out, passages)
    print(f"wrote {n} questions to frontend/src/content/aptitude/questions/{topic}.json")
    return 0


# ---- self-test (python3 scripts/aptitude/build_topic.py --self-test) -----------------------------------------------


def _quant(k, level, sim):
    """A generated percentage question (k picks the numbers) for the full-topic self-test."""
    words = ["shop", "school", "village", "factory", "library", "stadium", "market", "college", "station", "farm"]
    things = ["pens", "books", "chairs", "tickets", "bags", "lamps", "mangoes", "bottles", "kites", "cups"]
    pct = [10, 20, 25, 40, 50][k % 5]
    n = 40 * (k + 3)
    ans = n * pct // 100
    opts = list(dict.fromkeys(str(x) for x in (ans, ans + 10, n - ans, ans * 2, ans + 20, ans + 30)))[:4]
    return {
        "level": level,
        "text": f"A {words[k % 10]} in town {k} has {n} {things[(k // 10) % 10]}; batch {k} of them is {pct}% sold. How many are sold?",
        "options": opts,
        "answer": 0,
        "check": f"Fraction({n} * {pct}, 100)",
        "hints": ["Percent means out of 100.", f"{pct}% of {n}.", f"{n} x {pct} / 100."],
        "solution": f"{pct}% of {n} = {ans}.",
        "shortcut": f"{pct}% is {Fraction(pct, 100)} of the whole.",
        "mistake": {"option": 1, "text": "A slip while multiplying."},
        "distractors": {"1": "A slip while multiplying.", "2": "Another slip.", "3": "A third slip."},
        "similar": sim,
    }


def self_test():
    ok = 0

    def eq(a, b, what):
        nonlocal ok
        if a != b:
            raise AssertionError(f"{what}: {a!r} != {b!r}")
        ok += 1

    F = Fraction
    # options read as exact values
    for text, want in [("₹1,250", ("num", F(1250))), ("Rs. 1,25,000", ("num", F(125000))), ("25%", ("num", F(25))),
                       ("3/4", ("num", F(3, 4))), ("2 1/2", ("num", F(5, 2))), ("2½", ("num", F(5, 2))),
                       ("12.5", ("num", F(25, 2))), ("-3", ("num", F(-3))), ("3:4", ("ratio", (3, 4))),
                       ("6 : 8 : 10", ("ratio", (3, 4, 5))), ("1.5:2", ("ratio", (3, 4))), ("₹2.5 lakh", ("num", F(250000))),
                       ("54 km/h", ("num", F(54))), ("45 days", ("time", {"day": F(45)})), ("12 years", ("num", F(12))),
                       ("2 hours 30 minutes", ("time", {"hour": F(2), "minute": F(30)})), ("10:30 am", ("num", F(21, 2))),
                       ("1:15 p.m.", ("num", F(53, 4))), ("₹40 per kg", ("num", F(40))), ("None of these", None),
                       ("Cannot be determined", None)]:  # fmt: skip
        eq(parse_option(text), want, f"parse {text}")
    q = {"options": ["2 hours 30 minutes", "2.5 hours", "150 minutes", "3 hours"]}
    eq([v[1] for v in option_values(q)], [F(5, 2), F(5, 2), F(5, 2), F(3)], "durations in mixed units -> hours")
    q = {"options": ["2 hours 30 minutes", "3 hours", "150 minutes", "1 hour"], "time_unit": "minutes"}
    eq([v[1] for v in option_values(q)], [F(150), F(180), F(150), F(60)], "time_unit")
    eq([v[1] for v in option_values({"options": ["12 days", "15 days", "18 days", "20 days"]})], [12, 15, 18, 20], "one unit")
    eq(same(("num", F(3, 4)), ("ratio", (3, 4))), True, "a fraction equals a 2-part ratio")
    eq(as_value(0.1), ("num", F(1, 10)), "floats read exactly")
    base = {"text": "What is 15% of ₹800?", "options": ["₹120", "₹680", "₹100", "₹135"], "answer": 0,
            "hints": ["a", "b", "c"], "solution": "s", "shortcut": "t", "mistake": {"option": 1, "text": "m"},
            "distractors": {"1": "x", "2": "y", "3": "z"}, "seconds": 45, "check": "F(15, 100) * 800"}  # fmt: skip
    check_question(dict(base), "quant", False, {})
    ok += 1

    def fails(patch, group="quant", match=""):
        nonlocal ok
        try:
            check_question({**base, **patch}, group, False, {})
        except Bad as e:
            if match not in str(e):
                raise AssertionError(f"{patch}: wrong reason {e}") from None
            ok += 1
            return
        raise AssertionError(f"{patch} should fail")

    fails({"answer": 1, "mistake": {"option": 0, "text": "m"}, "distractors": {"0": "a", "2": "b", "3": "c"}}, match="check gives 120")
    fails({"options": ["₹120", "120", "₹100", "₹135"]}, match="not distinct")
    fails({"options": ["₹120", "₹120.0", "₹100", "₹135"]}, match="same value")
    fails({"check": "F(15, 100) * 1000"}, match="matches options []")
    fails({"distractors": {"1": "x"}}, match="distractors")
    fails({"mistake": {"option": 0, "text": "m"}}, match="mistake")
    fails({"hints": ["a"]}, match="3 hints")
    fails({"text": "Seen on www.example.com"}, match="outside site")
    fails({"text": "This was asked by Acme in 2024"}, match="outside site")
    fails({"solution": "Done \u2714"}, match="emoji")
    fails({"seconds": 5}, match="seconds")
    fails({"data": {"table": {"caption": "c", "columns": ["a", "b"], "rows": [[1, 2]]}}}, match="only DI")
    nocheck = dict(base)
    del nocheck["check"]
    try:
        check_question(nocheck, "quant", False, {})
        raise AssertionError("a quant question without a check should fail")
    except Bad:
        ok += 1
    # DI: checks read the data
    di = {**base, "text": "Total cups?", "options": ["6,000", "5,700", "6,300", "4,500"], "answer": 0,
          "data": {"table": {"caption": "Cups", "columns": ["Month", "Cups"], "rows": [["Jan", 1200], ["Feb", 1500], ["Mar", 1800], ["Apr", 1500]]}},
          "check": "sum(col('Cups'))"}  # fmt: skip
    check_question(di, "di", False, {})
    ok += 1
    chart = {**di, "data": {"chart": {"type": "pie", "title": "t", "labels": ["a", "b"], "series": [{"name": "s", "values": [60, 40]}]}},
             "options": ["3:2", "2:3", "1:1", "3:1"], "check": "tuple(series())"}  # fmt: skip
    check_question(chart, "di", False, {})
    ok += 1
    # reasoning: solve() must find exactly the answer
    from itertools import permutations

    def who_second():
        found = set()
        for p in permutations("ABCDE"):
            if p[0] == "A" and p[2] == "C" and p[3] == "B" and p[1] != "E":
                found.add("DEBC".index(p[1]))
        return found

    seat = {**base, "options": ["D", "E", "B", "C"], "answer": 0, "solve": who_second}
    del seat["check"]
    check_question(seat, "reasoning", False, {})
    ok += 1
    try:
        check_question({**seat, "answer": 1, "mistake": {"option": 0, "text": "m"}, "distractors": {"0": "a", "2": "b", "3": "c"}},
                       "reasoning", False, {})  # fmt: skip
        raise AssertionError("solve should disagree")
    except Bad as e:
        eq("solve() says options [0]" in str(e), True, "solve mismatch")
    # pseudocode: the Python translation must print exactly the answer
    code_q = {**base, "text": "What is printed?", "code": "Integer a\nSet a = -7\nPrint a / 2, a mod 2",
              "python": "a = -7\nshow(div(a, 2), mod(a, 2))",
              "options": ["-3 -1", "-4 1", "-3 1", "-4 -1"]}  # fmt: skip
    del code_q["check"]
    check_question(dict(code_q), "programming", False, {})
    eq(run_python("show(div(7, -2), mod(7, -2), div(-9, -4), mod(-9, -4))"), "-3 1 2 -1", "C-style / and mod")
    eq(run_python("show(1)\nshow('x', 2)"), "1 x 2", "Print joins with spaces")
    moved = {"answer": 1, "mistake": {"option": 0, "text": "m"}, "distractors": {"0": "a", "2": "b", "3": "c"}}
    for patch, match in [(moved, "prints '-3 -1'"),
                         ({"python": "show(-7 // 2, -7 % 2)"}, "matches options [1]"),
                         ({"code": ""}, "needs code"), ({"code": "x" * 80}, "72 characters")]:  # fmt: skip
        try:
            check_question({**code_q, **patch}, "programming", False, {})
            raise AssertionError(f"{patch} should fail")
        except Bad as e:
            eq(match in str(e), True, f"pseudocode check refuses {patch}: {e}")
    try:
        check_question({k: v for k, v in code_q.items() if k != "python"}, "programming", False, {})
        raise AssertionError("a pseudocode question without python should fail")
    except Bad:
        ok += 1
    try:
        check_question({**base, "code": "Print 1"}, "quant", False, {})
        raise AssertionError("code outside pseudocode should fail")
    except Bad:
        ok += 1
    # technical: excel, sql, ip and complexity answers are worked out; code is allowed but not required
    tech = {**base, "text": "What does it return?", "options": ["60", "30", "3", "20"], "answer": 0}
    del tech["check"]
    cases = [
        ({"excel": {"cells": {"A1": 12, "A2": 18, "A3": 30}, "formula": "=SUM(A1:A3)"}}, "60"),
        ({"excel": {"cells": {}, "formula": "=-2^2"}}, "4"),
        ({"excel": {"cells": {}, "formula": "=MOD(-7,3)"}}, "2"),
        ({"excel": {"cells": {"A1": 5, "B1": 0}, "formula": "=A1/B1"}}, "#DIV/0!"),
        ({"excel": {"copy": ["=$A1*B$1", "B2", "D4"]}}, "=$A3*D$1"),
        ({"sql": {"setup": "CREATE TABLE t (x); INSERT INTO t VALUES (1), (NULL), (3);",
                  "query": "SELECT COUNT(x) FROM t"}}, "2"),
        ({"sql": {"setup": "CREATE TABLE t (x); INSERT INTO t VALUES (1), (NULL);",
                  "query": "SELECT x FROM t WHERE x NOT IN (SELECT NULL)", "rows": True}}, "0"),
        ({"ip": lambda: str(ipaddress.ip_network("192.168.5.130/25", strict=False).broadcast_address)},
         "192.168.5.255"),
        ({"complexity": {"python": "def f(n):\n    i = 1\n    while i < n:\n        work()\n        i *= 2"}},
         "O(log n)"),
        ({"complexity": {"python": "def f(n):\n    for i in range(n):\n"
                                   "        for j in range(i):\n            work()"}}, "O(n^2)"),
    ]  # fmt: skip
    for patch, want in cases:
        q = {**tech, **patch, "options": [want, "w1", "w2", "w3"]}
        check_question(q, TECHNICAL, False, {})
        eq(q["_verified"], next(iter(patch)), f"technical check {want}")
        moved = {**q, "answer": 1, "mistake": {"option": 0, "text": "m"}, "distractors": {"0": "a", "2": "b", "3": "c"}}
        try:
            check_question(moved, TECHNICAL, False, {})
            raise AssertionError(f"a wrong answer for {want} should fail")
        except Bad as e:
            eq("matches options [0]" in str(e), True, f"technical mismatch {want}")
    check_question({**tech, "code": "SELECT 1;"}, TECHNICAL, False, {})
    try:
        unclear = {"python": "def f(n):\n    for i in range(n % 7):\n        work()"}
        check_question({**tech, "complexity": unclear}, TECHNICAL, False, {})
        raise AssertionError("an unclear complexity should fail")
    except Bad as e:
        eq("could not work the answer out" in str(e), True, "unclear complexity refused")
    try:
        check_question({**tech, "sql": {"setup": "", "query": "SELECT 60"}}, "verbal", False, {})
        raise AssertionError("sql outside the technical group should fail")
    except Bad:
        ok += 1
    x = [("a", norm_question("Which port does HTTPS use by default?")),
         ("b", norm_question("Which device joins two different networks?"))]
    eq([p[:2] for p in similar_pairs(x[:1], x)], [], "different questions are not near-duplicates")
    y = [("c", norm_question("Which port does **HTTPS** use, by default?"))]
    eq([p[:2] for p in similar_pairs(y, x)], [("c", "a")], "a reworded copy is a near-duplicate")
    # near-duplicates: numbers masked
    a = shingles("A train 120 m long passes a pole in 6 seconds. Find its speed in km/h.")
    b = shingles("A train 150 m long passes a pole in 9 seconds. Find its speed in km/h.")
    c = shingles("Ravi walks 4 km north, turns right and walks 3 km. How far is he from the start?")
    eq(jaccard(a, b), 1.0, "numbers masked")
    eq(near_duplicates([("x", a)], [("y", b), ("z", c)]), [("x", "y", 1.0)], "near-duplicate found")
    # README examples are complete and pass
    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    code = re.search(r"```python\n(.*?)```", readme, re.S).group(1)
    ns = {}
    exec(compile(code, "README.md", "exec"), ns)  # noqa: S102  (our own README)
    qs = prepare("percentages", [x for x in ns["QUESTIONS"] if x.get("check")])
    check_question(qs[0], "quant", False, {})
    rq = prepare("seating", [x for x in ns["QUESTIONS"] if x.get("solve")])
    check_question(rq[0], "reasoning", False, {})
    ok += 2
    # a whole generated topic: counts, spread (with --balance), similar ids, write and read back
    raw = []
    for k in range(100):
        lv = "easy" if k < 40 else "medium" if k < 80 else "hard"
        p, start = lv[0], {"easy": 0, "medium": 40, "hard": 80}[lv]
        n = k - start + 1
        raw.append(_quant(k, lv, [f"{p}{n % PLAN[lv] + 1}", f"{p}{(n + 1) % PLAN[lv] + 1}"]))
    with tempfile.TemporaryDirectory() as tmp:
        content = Path(tmp)
        out, _, errors, _ = build("percentages", [dict(r) for r in raw], content=content)
        eq(any("answer A is 100%" in e for e in errors), True, "unbalanced answers refused")
        out, _, errors, warnings = build("percentages", [dict(r) for r in raw], content=content, do_balance=True)
        eq(errors, [], "a full balanced topic builds")
        eq([sum(1 for q in out if q["answer"] == k) for k in range(4)], [25, 25, 25, 25], "answers spread")
        eq(out[0]["id"], "apt-percentages-e1", "ids")
        eq(out[99]["id"], "apt-percentages-h20", "ids")
        eq("check" in out[0], False, "source-only keys dropped")
        write("percentages", out, None, content)
        back = json.loads((content / "questions/percentages.json").read_text(encoding="utf-8"))
        eq(len(back), 100, "written")
        _, _, errors, _ = build("profit-loss", [dict(r) for r in raw], content=content, do_balance=True)
        eq(any("near-duplicate of apt-percentages" in e for e in errors), True, "near-duplicates across topics refused")
        _, _, errors, _ = build("percentages", [dict(r) for r in raw[:10]], content=content, partial=True)
        eq([e for e in errors if "similar" not in e], [], "a draft checks without the counts")
    print(f"self-test OK ({ok} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
