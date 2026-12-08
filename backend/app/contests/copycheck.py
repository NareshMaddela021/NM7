"""The copy check, with no database: after a contest ends, accepted submissions to the same problem in the same
language are compared pairwise, and pairs that look alike are flagged for Admin. A flag is a warning only: nobody is
ever disqualified or refused by it; Admin decides Keep or Disqualify with a reason (app/contests/service.py).

Normalising (normalise): comments and string / character contents are removed, whitespace is dropped (the code is
split into tokens), keywords and operators stay as they are, and every other identifier is renamed by the order it
first appears (v1, v2, ...). Renaming variables, re-indenting or adding comments therefore changes nothing.

Similarity (similarity): the Jaccard overlap of the two token sequences' K-grams (shingles of K tokens), 0.0 to 1.0.

Flag (flag_pair) when the similarity is at least SIM_FLAG (0.90), or at least SIM_WITH_TABS (0.75) and either person
left the contest tab TABS_FLAG (3) or more times. Short programs (fewer than MIN_TOKENS tokens after normalising) are
not compared: tiny correct answers look alike by nature. At most MAX_PER_PROBLEM accepted programs per problem and
language are compared (the earliest accepted per person), so one check stays a few seconds.
"""

import re
from itertools import combinations
from typing import Any

K = 4
SIM_FLAG = 0.90
SIM_WITH_TABS = 0.75
TABS_FLAG = 3
MIN_TOKENS = 25
MAX_PER_PROBLEM = 600

KEYWORDS = frozenset(
    """
    and as assert async await break class continue def del elif else except false finally for from global if import in
    is lambda none nonlocal not or pass raise return true try while with yield print range len int str list dict set
    input map sum min max sorted abs
    var let const function new this typeof instanceof null undefined of switch case default do throw catch console log
    require
    public private protected static void main string system out println boolean char byte short long float double final
    extends implements interface package super throws
    include using namespace std cout cin endl vector auto bool unsigned struct template typename sizeof
    """.split()
)
_BLOCK = re.compile(r"/\*.*?\*/", re.S)
_LINE = re.compile(r"(//|#(?!include)).*?$", re.M)
_STR = re.compile(r"(\"\"\"|''')(?:.|\n)*?\1|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`")
_TOKEN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|\d+(?:\.\d+)?|==|!=|<=|>=|\+\+|--|&&|\|\||<<|>>|->|::|\S")


def normalise(code: str) -> list[str]:
    """The code as tokens with comments, string contents and whitespace gone and identifiers renamed by order."""
    text = _STR.sub(" STR ", str(code or ""))
    text = _BLOCK.sub(" ", text)
    text = _LINE.sub(" ", text)
    names: dict[str, str] = {}
    out = []
    for t in _TOKEN.findall(text):
        if t == "STR":
            out.append("STR")
        elif t[0].isalpha() or t[0] == "_":
            low = t.lower()
            if low in KEYWORDS:
                out.append(low)
            else:
                out.append(names.setdefault(t, f"v{len(names) + 1}"))
        elif t[0].isdigit():
            out.append("NUM")
        else:
            out.append(t)
    return out


def shingles(tokens: list[str], k: int = K) -> frozenset[tuple[str, ...]]:
    if len(tokens) < k:
        return frozenset({tuple(tokens)}) if tokens else frozenset()
    return frozenset(tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1))


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


def similarity(code_a: str, code_b: str) -> float:
    return round(jaccard(shingles(normalise(code_a)), shingles(normalise(code_b))), 3)


def flag_pair(sim: float, tabs_a: int, tabs_b: int) -> bool:
    return sim >= SIM_FLAG or (sim >= SIM_WITH_TABS and max(int(tabs_a or 0), int(tabs_b or 0)) >= TABS_FLAG)


def check(subs: list[dict[str, Any]], tabs: dict[str, int]) -> list[dict[str, Any]]:
    """Flags from accepted counted submissions ({user_id, pid, language, code, at, verdict}) and tab-switch counts per
    person: [{pid, language, users: [a, b], similarity, tabs: {a: n, b: n}}], most alike first."""
    first: dict[tuple[str, str, str], dict[str, Any]] = {}
    for s in sorted(subs, key=lambda x: x["at"]):
        if s.get("verdict") != "accepted" or s.get("practice"):
            continue
        first.setdefault((s["pid"], s.get("language") or "", s["user_id"]), s)
    groups: dict[tuple[str, str], list[tuple[str, frozenset]]] = {}
    for (pid, lang, uid), s in first.items():
        toks = normalise(s.get("code") or "")
        if len(toks) < MIN_TOKENS:
            continue
        g = groups.setdefault((pid, lang), [])
        if len(g) < MAX_PER_PROBLEM:
            g.append((uid, shingles(toks)))
    flags = []
    for (pid, lang), g in sorted(groups.items()):
        for (ua, sa), (ub, sb) in combinations(g, 2):
            sim = round(jaccard(sa, sb), 3)
            ta, tb = int(tabs.get(ua) or 0), int(tabs.get(ub) or 0)
            if flag_pair(sim, ta, tb):
                a, b = sorted((ua, ub))
                flags.append({"pid": pid, "language": lang, "users": [a, b], "similarity": sim,
                              "tabs": {a: tabs.get(a, 0) or 0, b: tabs.get(b, 0) or 0}})  # fmt: skip
    flags.sort(key=lambda f: (-f["similarity"], f["pid"], f["users"]))
    return flags
