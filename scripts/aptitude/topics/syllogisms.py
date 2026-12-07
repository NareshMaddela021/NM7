"""Syllogisms: 40 easy, 40 medium, 20 hard.

Every question is written as data next to its text: the terms (the nouns, numbered 0..3), the statements, and the
conclusions or options. solve() checks them over every Venn model. With k terms there are 2**k - 1 regions (every
non-empty combination of "inside" and "outside" the circles, leaving out the region outside all of them); a model
says which regions have at least one member, so there are 2**(2**k - 1) models (32,768 for four terms). A model
fits when every statement holds in it and no term is empty.

  - "All A are B": no member of A outside B.  "No A is B": no member in both.
  - "Some A are B": a member in both.  "Some A are not B": a member of A outside B.
  - "Only a few A are B": some A are B and some A are not B.
  - A definite conclusion follows when it holds in every fitting model.
  - "Some A being B is a possibility" / "All A being B is a possibility" follows when it holds in at least one
    fitting model and the matching definite statement does not already hold in all of them (no question here sets a
    possibility that is already certain).
  - "Either I or II follows" is right when neither follows on its own, both are definite statements about the same
    two terms, and every fitting model makes exactly one of them true.
"""

from functools import cache
from itertools import combinations

# ------------------------------------------------------------------------------------------------ the engine


def _regions(k):
    return list(range(1, 2**k))


def _mask(k, test):
    """Bit mask (over regions) of the regions r for which test(r) is true."""
    m = 0
    for i, r in enumerate(_regions(k)):
        if test(r):
            m |= 1 << i
    return m


@cache
def _both(k, a, b):
    return _mask(k, lambda r: r >> a & 1 and r >> b & 1)


@cache
def _only(k, a, b):
    return _mask(k, lambda r: r >> a & 1 and not r >> b & 1)


def _holds(k, m, s):
    t, a, b = s
    if t == "all":
        return not m & _only(k, a, b)
    if t == "no":
        return not m & _both(k, a, b)
    if t == "some":
        return bool(m & _both(k, a, b))
    if t == "somenot":
        return bool(m & _only(k, a, b))
    if t == "fewonly":
        return bool(m & _both(k, a, b)) and bool(m & _only(k, a, b))
    raise ValueError(f"not a definite statement: {s}")


@cache
def _models(k, statements):
    terms = [_mask(k, lambda r, t=t: r >> t & 1) for t in range(k)]
    return tuple(
        m for m in range(1, 2 ** (2**k - 1)) if all(m & t for t in terms) and all(_holds(k, m, s) for s in statements)
    )


def models(k, statements):
    """Every model (set of occupied regions, as a bit mask) in which all statements hold and no term is empty."""
    return list(_models(k, tuple(tuple(s) for s in statements)))


BASE = {"p_some": "some", "p_all": "all"}


def follows(k, ms, c):
    """Does conclusion c follow over the fitting models ms?"""
    if c[0] in BASE:
        base = (BASE[c[0]], c[1], c[2])
        hits = sum(1 for m in ms if _holds(k, m, base))
        return 0 < hits < len(ms)
    return bool(ms) and all(_holds(k, m, c) for m in ms)


def either(k, ms, c1, c2):
    if c1[0] in BASE or c2[0] in BASE or {c1[1], c1[2]} != {c2[1], c2[2]}:
        return False
    if follows(k, ms, c1) or follows(k, ms, c2):
        return False
    return all(_holds(k, m, c1) != _holds(k, m, c2) for m in ms)


def verdict(k, ms, cs):
    """(the conclusions that follow, an either-or pair among the rest or ())."""
    f = tuple(i for i, c in enumerate(cs) if follows(k, ms, c))
    rest = [i for i in range(len(cs)) if i not in f]
    pair = ()
    for i, j in combinations(rest, 2):
        if either(k, ms, cs[i], cs[j]):
            pair = (i, j)
            break
    return f, pair


def solve_syllogism(spec):
    """The option indices that are right (see the module docstring)."""
    k, st, mode, vals = spec["k"], spec["st"], spec["mode"], spec["vals"]
    ms = models(k, st)
    if not ms:
        return set()
    if mode == "verdict":  # vals: (follows, either pair) per option
        got = verdict(k, ms, spec["cs"])
        return {i for i, v in enumerate(vals) if (tuple(v[0]), tuple(v[1])) == got}
    if mode == "which":  # vals: conclusions; the right ones follow
        return {i for i, c in enumerate(vals) if follows(k, ms, c)}
    if mode == "whichnot":  # vals: conclusions; the right one does not follow
        return {i for i, c in enumerate(vals) if not follows(k, ms, c)}
    if mode == "add":  # vals: an extra statement; right if the statements stay consistent and the conclusion follows
        out = set()
        for i, s in enumerate(vals):
            ms2 = models(k, [*st, s])
            if ms2 and follows(k, ms2, spec["c"]):
                out.add(i)
        return out
    if mode == "pair":  # vals: two statement numbers; right if those two alone make the conclusion follow
        return {i for i, (a, b) in enumerate(vals) if follows(k, models(k, [st[a], st[b]]), spec["c"])}
    raise ValueError(mode)


def S(spec):
    """A solve() for one question (the builder calls it with no arguments)."""
    return lambda: solve_syllogism(spec)


# ------------------------------------------------------------------------------------------------ questions

QUESTIONS = [
    {
        "level": "easy",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. No marker is a lock.\n2. No lock is a scooter.\nConclusions:\nI. Some markers are not locks.\nII. Some markers are locks.\nWhich option fits?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 2, 1), ("no", 1, 0)],
                "mode": "verdict",
                "cs": [("somenot", 2, 1), ("some", 2, 1)],
                "vals": [((0,), ()), ((), (0, 1)), ((0, 1), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (Some markers are not locks): follows; it holds in every case that fits statement 1, so it is certain.\nII (Some markers are locks): does not follow; the statements rule it out: "No marker is a lock" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: 'Takes II as following, but the statements rule it out: "No marker is a lock" is certain.',
            3: 'Misses that I follows; takes II as following, but the statements rule it out: "No marker is a lock" is certain.',
        },
        "similar": ["e2", "e3"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. No farmer is a pearl.\n2. Some bags are pearls.\nConclusions:\nI. All farmers are bags.\nII. Some pearls are bags.\nWhich of these is correct?",
        "options": [
            "Only conclusion II follows",
            "Either I or II follows",
            "Neither I nor II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 2, 1), ("some", 0, 1)],
                "mode": "verdict",
                "cs": [("all", 2, 0), ("some", 1, 0)],
                "vals": [((1,), ()), ((), (0, 1)), ((), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": "I (All farmers are bags): does not follow; the statements allow some farmers that are not bags, so it is not certain.\nII (Some pearls are bags): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Only conclusion II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Misses that II follows.",
            3: "Takes I as following, but the statements allow some farmers that are not bags, so it is not certain; misses that II follows.",
        },
        "similar": ["e1", "e3"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. No table is a chair.\n2. All cables are chairs.\nConclusions:\nI. No cable is a table.\nII. Some tables are not chairs.\nWhich option fits?",
        "options": [
            "Both I and II follow",
            "Neither I nor II follows",
            "Either I or II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 2, 1), ("all", 0, 1)],
                "mode": "verdict",
                "cs": [("no", 0, 2), ("somenot", 2, 1)],
                "vals": [((0, 1), ()), ((), ()), ((), (0, 1)), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (No cable is a table): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nII (Some tables are not chairs): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows; misses that II follows."},
        "distractors": {
            1: "Misses that I follows; misses that II follows.",
            2: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. All belts are towers.\n2. All towers are bells.\nConclusions:\nI. No belt is a bell.\nII. All bells are towers.\nWhich of these is correct?",
        "options": [
            "Neither I nor II follows",
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 2), ("all", 2, 0)],
                "mode": "verdict",
                "cs": [("no", 1, 0), ("all", 0, 2)],
                "vals": [((), ()), ((), (0, 1)), ((0, 1), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (No belt is a bell): does not follow; the statements rule it out: "Some belts are bells" is certain.\nII (All bells are towers): does not follow; the statements allow some bells that are not towers, so it is not certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: 'Takes I as following, but the statements rule it out: "Some belts are bells" is certain; takes II as following, but the statements allow some bells that are not towers, so it is not certain.',
            3: 'Takes I as following, but the statements rule it out: "Some belts are bells" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. All rickshaws are drivers.\n2. No driver is a token.\nConclusions:\nI. No token is a driver.\nII. All drivers are rickshaws.\nWhich of these is correct?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 0), ("no", 0, 1)],
                "mode": "verdict",
                "cs": [("no", 1, 0), ("all", 0, 2)],
                "vals": [((0,), ()), ((), (0, 1)), ((0, 1), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": "I (No token is a driver): follows; it holds in every case that fits statement 2, so it is certain.\nII (All drivers are rickshaws): does not follow; the statements allow some drivers that are not rickshaws, so it is not certain.\nSo: Only conclusion I follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Takes II as following, but the statements allow some drivers that are not rickshaws, so it is not certain.",
            3: "Misses that I follows; takes II as following, but the statements allow some drivers that are not rickshaws, so it is not certain.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. No engineer is an onion.\n2. All buckets are onions.\nConclusions:\nI. Some onions are not buckets.\nII. Some onions are buckets.\nWhich of these is correct?",
        "options": [
            "Only conclusion II follows",
            "Either I or II follows",
            "Only conclusion I follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 0, 1), ("all", 2, 1)],
                "mode": "verdict",
                "cs": [("somenot", 1, 2), ("some", 1, 2)],
                "vals": [((1,), ()), ((), (0, 1)), ((0,), ()), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": "I (Some onions are not buckets): does not follow; the statements allow every one of the onions to be among the buckets, so it is not certain.\nII (Some onions are buckets): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Only conclusion II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Takes I as following, but the statements allow every one of the onions to be among the buckets, so it is not certain; misses that II follows.",
            3: "Takes I as following, but the statements allow every one of the onions to be among the buckets, so it is not certain.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Some fish are tickets.\n2. No frog is a ticket.\nConclusions:\nI. Some fish are not frogs.\nII. Some tickets are not frogs.\nWhat can be concluded?",
        "options": [
            "Both I and II follow",
            "Either I or II follows",
            "Only conclusion I follows",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 0, 2), ("no", 1, 2)],
                "mode": "verdict",
                "cs": [("somenot", 0, 1), ("somenot", 2, 1)],
                "vals": [((0, 1), ()), ((), (0, 1)), ((0,), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some fish are not frogs): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nII (Some tickets are not frogs): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Misses that II follows.",
            3: "Misses that I follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Some stamps are jackets.\n2. All dogs are stamps.\nConclusions:\nI. No stamp is a jacket.\nII. All stamps are jackets.\nWhich of these is correct?",
        "options": [
            "Neither I nor II follows",
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 2, 0), ("all", 1, 2)],
                "mode": "verdict",
                "cs": [("no", 2, 0), ("all", 2, 0)],
                "vals": [((), ()), ((), (0, 1)), ((0, 1), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (No stamp is a jacket): does not follow; the statements rule it out: "Some stamps are jackets" is certain.\nII (All stamps are jackets): does not follow; the statements allow some stamps that are not jackets, so it is not certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: 'Takes I as following, but the statements rule it out: "Some stamps are jackets" is certain; takes II as following, but the statements allow some stamps that are not jackets, so it is not certain.',
            3: 'Takes I as following, but the statements rule it out: "Some stamps are jackets" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. No editor is a doctor.\n2. All doctors are crowns.\nConclusions:\nI. No doctor is an editor.\nII. Some editors are doctors.\nWhich option fits?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Only conclusion II follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 0, 1), ("all", 1, 2)],
                "mode": "verdict",
                "cs": [("no", 1, 0), ("some", 0, 1)],
                "vals": [((0,), ()), ((), (0, 1)), ((1,), ()), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (No doctor is an editor): follows; it holds in every case that fits statement 1, so it is certain.\nII (Some editors are doctors): does not follow; the statements rule it out: "No editor is a doctor" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: 'Misses that I follows; takes II as following, but the statements rule it out: "No editor is a doctor" is certain.',
            3: 'Takes II as following, but the statements rule it out: "No editor is a doctor" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All students are potters.\n2. All students are pens.\nConclusions:\nI. Some students are not pens.\nII. Some potters are pens.\nWhat can be concluded?",
        "options": [
            "Only conclusion II follows",
            "Only conclusion I follows",
            "Either I or II follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 0), ("all", 2, 1)],
                "mode": "verdict",
                "cs": [("somenot", 2, 1), ("some", 0, 1)],
                "vals": [((1,), ()), ((0,), ()), ((), (0, 1)), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": 'I (Some students are not pens): does not follow; the statements rule it out: "All students are pens" is certain.\nII (Some potters are pens): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nSo: Only conclusion II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": 'Takes I as following, but the statements rule it out: "All students are pens" is certain; misses that II follows.',
        },
        "distractors": {
            1: 'Takes I as following, but the statements rule it out: "All students are pens" is certain; misses that II follows.',
            2: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Some temples are lions.\n2. All tablets are temples.\nConclusions:\nI. Some tablets are temples.\nII. Some temples are tablets.\nWhich option fits?",
        "options": [
            "Both I and II follow",
            "Either I or II follows",
            "Neither I nor II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 2, 1), ("all", 0, 2)],
                "mode": "verdict",
                "cs": [("some", 0, 2), ("some", 2, 0)],
                "vals": [((0, 1), ()), ((), (0, 1)), ((), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some tablets are temples): follows; it holds in every case that fits statement 2, so it is certain.\nII (Some temples are tablets): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Misses that I follows; misses that II follows.",
            3: "Misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. No dancer is a ruler.\n2. Some painters are dancers.\nConclusions:\nI. Some painters are rulers.\nII. Some dancers are rulers.\nWhat can be concluded?",
        "options": [
            "Neither I nor II follows",
            "Only conclusion I follows",
            "Either I or II follows",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 2, 1), ("some", 0, 2)],
                "mode": "verdict",
                "cs": [("some", 0, 1), ("some", 2, 1)],
                "vals": [((), ()), ((0,), ()), ((), (0, 1)), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (Some painters are rulers): does not follow; the statements allow painters and rulers to have nothing in common, so it is not certain.\nII (Some dancers are rulers): does not follow; the statements rule it out: "No dancer is a ruler" is certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow painters and rulers to have nothing in common, so it is not certain.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow painters and rulers to have nothing in common, so it is not certain.",
            2: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            3: 'Takes II as following, but the statements rule it out: "No dancer is a ruler" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. All potatoes are soldiers.\n2. No potato is a cat.\nConclusions:\nI. Some soldiers are potatoes.\nII. No soldier is a potato.\nWhich option fits?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Neither I nor II follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 0), ("no", 1, 2)],
                "mode": "verdict",
                "cs": [("some", 0, 1), ("no", 0, 1)],
                "vals": [((0,), ()), ((), (0, 1)), ((), ()), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (Some soldiers are potatoes): follows; it holds in every case that fits statement 1, so it is certain.\nII (No soldier is a potato): does not follow; the statements rule it out: "Some soldiers are potatoes" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Misses that I follows.",
            3: 'Takes II as following, but the statements rule it out: "Some soldiers are potatoes" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. All files are tigers.\n2. No file is a sock.\nConclusions:\nI. All tigers are socks.\nII. Some files are tigers.\nWhich option fits?",
        "options": [
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Only conclusion I follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 2), ("no", 0, 1)],
                "mode": "verdict",
                "cs": [("all", 2, 1), ("some", 0, 2)],
                "vals": [((1,), ()), ((), ()), ((0,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": 'I (All tigers are socks): does not follow; the statements rule it out: "Some tigers are not socks" is certain.\nII (Some files are tigers): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Only conclusion II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that II follows."},
        "distractors": {
            1: "Misses that II follows.",
            2: 'Takes I as following, but the statements rule it out: "Some tigers are not socks" is certain; misses that II follows.',
            3: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All leaves are roofs.\n2. All roofs are chemists.\nConclusions:\nI. Some leaves are chemists.\nII. Some roofs are chemists.\nWhich of these is correct?",
        "options": [
            "Both I and II follow",
            "Only conclusion I follows",
            "Either I or II follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 1), ("all", 1, 2)],
                "mode": "verdict",
                "cs": [("some", 0, 2), ("some", 1, 2)],
                "vals": [((0, 1), ()), ((0,), ()), ((), (0, 1)), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some leaves are chemists): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nII (Some roofs are chemists): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that II follows."},
        "distractors": {
            1: "Misses that II follows.",
            2: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Misses that I follows; misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. All buttons are markets.\n2. No drum is a button.\nConclusions:\nI. Some drums are markets.\nII. All markets are drums.\nWhich of these is correct?",
        "options": [
            "Neither I nor II follows",
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 1), ("no", 2, 0)],
                "mode": "verdict",
                "cs": [("some", 2, 1), ("all", 1, 2)],
                "vals": [((), ()), ((), (0, 1)), ((0, 1), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (Some drums are markets): does not follow; the statements allow drums and markets to have nothing in common, so it is not certain.\nII (All markets are drums): does not follow; the statements rule it out: "Some markets are not drums" is certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: 'Takes I as following, but the statements allow drums and markets to have nothing in common, so it is not certain; takes II as following, but the statements rule it out: "Some markets are not drums" is certain.',
            3: 'Takes II as following, but the statements rule it out: "Some markets are not drums" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. No weaver is a diya.\n2. All tailors are diyas.\nConclusions:\nI. Some weavers are not diyas.\nII. No diya is a tailor.\nWhich of these is correct?",
        "options": [
            "Only conclusion I follows",
            "Both I and II follow",
            "Neither I nor II follows",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 0, 2), ("all", 1, 2)],
                "mode": "verdict",
                "cs": [("somenot", 0, 2), ("no", 2, 1)],
                "vals": [((0,), ()), ((0, 1), ()), ((), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (Some weavers are not diyas): follows; it holds in every case that fits statement 1, so it is certain.\nII (No diya is a tailor): does not follow; the statements rule it out: "Some diyas are tailors" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Takes II as following, but the statements rule it out: "Some diyas are tailors" is certain.',
        },
        "distractors": {
            1: 'Takes II as following, but the statements rule it out: "Some diyas are tailors" is certain.',
            2: "Misses that I follows.",
            3: 'Misses that I follows; takes II as following, but the statements rule it out: "Some diyas are tailors" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. All laptops are sarees.\n2. Some guards are sarees.\nConclusions:\nI. Some laptops are guards.\nII. Some sarees are laptops.\nWhat can be concluded?",
        "options": [
            "Only conclusion II follows",
            "Both I and II follow",
            "Either I or II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 0), ("some", 1, 0)],
                "mode": "verdict",
                "cs": [("some", 2, 1), ("some", 0, 2)],
                "vals": [((1,), ()), ((0, 1), ()), ((), (0, 1)), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": "I (Some laptops are guards): does not follow; the statements allow laptops and guards to have nothing in common, so it is not certain.\nII (Some sarees are laptops): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Only conclusion II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow laptops and guards to have nothing in common, so it is not certain.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow laptops and guards to have nothing in common, so it is not certain.",
            2: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Takes I as following, but the statements allow laptops and guards to have nothing in common, so it is not certain; misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Some cameras are samosas.\n2. All schools are samosas.\nConclusions:\nI. Some samosas are cameras.\nII. Some samosas are schools.\nWhich of these is correct?",
        "options": [
            "Both I and II follow",
            "Only conclusion II follows",
            "Only conclusion I follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 0, 1), ("all", 2, 1)],
                "mode": "verdict",
                "cs": [("some", 1, 0), ("some", 1, 2)],
                "vals": [((0, 1), ()), ((1,), ()), ((0,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some samosas are cameras): follows; it holds in every case that fits statement 1, so it is certain.\nII (Some samosas are schools): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: "Misses that II follows.",
            3: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. All clerks are monkeys.\n2. All clerks are coins.\nConclusions:\nI. Some coins are not clerks.\nII. Some monkeys are not coins.\nWhich of these is correct?",
        "options": [
            "Neither I nor II follows",
            "Only conclusion II follows",
            "Both I and II follow",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 2), ("all", 1, 0)],
                "mode": "verdict",
                "cs": [("somenot", 0, 1), ("somenot", 2, 0)],
                "vals": [((), ()), ((1,), ()), ((0, 1), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": "I (Some coins are not clerks): does not follow; the statements allow every one of the coins to be among the clerks, so it is not certain.\nII (Some monkeys are not coins): does not follow; the statements allow every one of the monkeys to be among the coins, so it is not certain.\nSo: Neither I nor II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Takes II as following, but the statements allow every one of the monkeys to be among the coins, so it is not certain.",
        },
        "distractors": {
            1: "Takes II as following, but the statements allow every one of the monkeys to be among the coins, so it is not certain.",
            2: "Takes I as following, but the statements allow every one of the coins to be among the clerks, so it is not certain; takes II as following, but the statements allow every one of the monkeys to be among the coins, so it is not certain.",
            3: "Takes I as following, but the statements allow every one of the coins to be among the clerks, so it is not certain.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. All caps are sailors.\n2. No sailor is a wave.\nConclusions:\nI. No wave is a cap.\nII. Some caps are waves.\nWhich option fits?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Only conclusion II follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 2), ("no", 2, 0)],
                "mode": "verdict",
                "cs": [("no", 0, 1), ("some", 1, 0)],
                "vals": [((0,), ()), ((), (0, 1)), ((1,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (No wave is a cap): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nII (Some caps are waves): does not follow; the statements rule it out: "No cap is a wave" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: 'Misses that I follows; takes II as following, but the statements rule it out: "No cap is a wave" is certain.',
            3: "Misses that I follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. All parrots are wells.\n2. Some parrots are shoes.\nConclusions:\nI. Some shoes are not parrots.\nII. Some wells are shoes.\nWhich option fits?",
        "options": [
            "Only conclusion II follows",
            "Either I or II follows",
            "Both I and II follow",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 1), ("some", 2, 0)],
                "mode": "verdict",
                "cs": [("somenot", 0, 2), ("some", 1, 0)],
                "vals": [((1,), ()), ((), (0, 1)), ((0, 1), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": "I (Some shoes are not parrots): does not follow; the statements allow every one of the shoes to be among the parrots, so it is not certain.\nII (Some wells are shoes): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nSo: Only conclusion II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Takes I as following, but the statements allow every one of the shoes to be among the parrots, so it is not certain.",
            3: "Misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. All cooks are deer.\n2. Some deer are bottles.\nConclusions:\nI. Some bottles are deer.\nII. Some cooks are deer.\nWhich of these is correct?",
        "options": [
            "Both I and II follow",
            "Neither I nor II follows",
            "Only conclusion I follows",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 1), ("some", 1, 0)],
                "mode": "verdict",
                "cs": [("some", 0, 1), ("some", 2, 1)],
                "vals": [((0, 1), ()), ((), ()), ((0,), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some bottles are deer): follows; it holds in every case that fits statement 2, so it is certain.\nII (Some cooks are deer): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {"option": 1, "text": "Misses that I follows; misses that II follows."},
        "distractors": {
            1: "Misses that I follows; misses that II follows.",
            2: "Misses that II follows.",
            3: "Misses that I follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Some players are lenses.\n2. All players are judges.\nConclusions:\nI. All players are lenses.\nII. No lens is a judge.\nWhich option fits?",
        "options": [
            "Neither I nor II follows",
            "Both I and II follow",
            "Only conclusion II follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 0, 1), ("all", 0, 2)],
                "mode": "verdict",
                "cs": [("all", 0, 1), ("no", 1, 2)],
                "vals": [((), ()), ((0, 1), ()), ((1,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (All players are lenses): does not follow; the statements allow some players that are not lenses, so it is not certain.\nII (No lens is a judge): does not follow; the statements rule it out: "Some lenses are judges" is certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": 'Takes I as following, but the statements allow some players that are not lenses, so it is not certain; takes II as following, but the statements rule it out: "Some lenses are judges" is certain.',
        },
        "distractors": {
            1: 'Takes I as following, but the statements allow some players that are not lenses, so it is not certain; takes II as following, but the statements rule it out: "Some lenses are judges" is certain.',
            2: 'Takes II as following, but the statements rule it out: "Some lenses are judges" is certain.',
            3: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. No door is a charger.\n2. All doors are ponds.\nConclusions:\nI. Some ponds are doors.\nII. Some chargers are ponds.\nWhich of these is correct?",
        "options": [
            "Only conclusion I follows",
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 2, 0), ("all", 2, 1)],
                "mode": "verdict",
                "cs": [("some", 1, 2), ("some", 0, 1)],
                "vals": [((0,), ()), ((1,), ()), ((), ()), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": "I (Some ponds are doors): follows; it holds in every case that fits statement 2, so it is certain.\nII (Some chargers are ponds): does not follow; the statements allow chargers and ponds to have nothing in common, so it is not certain.\nSo: Only conclusion I follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; takes II as following, but the statements allow chargers and ponds to have nothing in common, so it is not certain.",
        },
        "distractors": {
            1: "Misses that I follows; takes II as following, but the statements allow chargers and ponds to have nothing in common, so it is not certain.",
            2: "Misses that I follows.",
            3: "Takes II as following, but the statements allow chargers and ponds to have nothing in common, so it is not certain.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. No river is a bangle.\n2. Some lamps are bangles.\nConclusions:\nI. No lamp is a river.\nII. Some rivers are not bangles.\nWhich option fits?",
        "options": [
            "Only conclusion II follows",
            "Both I and II follow",
            "Neither I nor II follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 2, 1), ("some", 0, 1)],
                "mode": "verdict",
                "cs": [("no", 0, 2), ("somenot", 2, 1)],
                "vals": [((1,), ()), ((0, 1), ()), ((), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": "I (No lamp is a river): does not follow; the statements allow some lamps to be rivers, so it is not certain.\nII (Some rivers are not bangles): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Only conclusion II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow some lamps to be rivers, so it is not certain.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow some lamps to be rivers, so it is not certain.",
            2: "Misses that II follows.",
            3: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Some pianos are bridges.\n2. All bridges are crows.\nConclusions:\nI. Some bridges are pianos.\nII. Some crows are pianos.\nWhich of these is correct?",
        "options": [
            "Both I and II follow",
            "Only conclusion I follows",
            "Either I or II follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 0, 2), ("all", 2, 1)],
                "mode": "verdict",
                "cs": [("some", 2, 0), ("some", 1, 0)],
                "vals": [((0, 1), ()), ((0,), ()), ((), (0, 1)), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some bridges are pianos): follows; it holds in every case that fits statement 1, so it is certain.\nII (Some crows are pianos): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that II follows."},
        "distractors": {
            1: "Misses that II follows.",
            2: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Misses that I follows; misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All trees are hills.\n2. All trees are auditors.\nConclusions:\nI. Some auditors are not trees.\nII. No tree is an auditor.\nWhich option fits?",
        "options": [
            "Neither I nor II follows",
            "Either I or II follows",
            "Only conclusion I follows",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 2), ("all", 0, 1)],
                "mode": "verdict",
                "cs": [("somenot", 1, 0), ("no", 0, 1)],
                "vals": [((), ()), ((), (0, 1)), ((0,), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (Some auditors are not trees): does not follow; the statements allow every one of the auditors to be among the trees, so it is not certain.\nII (No tree is an auditor): does not follow; the statements rule it out: "Some trees are auditors" is certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: "Takes I as following, but the statements allow every one of the auditors to be among the trees, so it is not certain.",
            3: 'Takes II as following, but the statements rule it out: "Some trees are auditors" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. All thrones are cities.\n2. All carrots are thrones.\nConclusions:\nI. Some thrones are carrots.\nII. No throne is a city.\nWhat can be concluded?",
        "options": [
            "Only conclusion I follows",
            "Neither I nor II follows",
            "Only conclusion II follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 0), ("all", 1, 2)],
                "mode": "verdict",
                "cs": [("some", 2, 1), ("no", 2, 0)],
                "vals": [((0,), ()), ((), ()), ((1,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (Some thrones are carrots): follows; it holds in every case that fits statement 2, so it is certain.\nII (No throne is a city): does not follow; the statements rule it out: "Some thrones are cities" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: 'Misses that I follows; takes II as following, but the statements rule it out: "Some thrones are cities" is certain.',
            3: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. All sands are cycles.\n2. No sand is a tabla.\nConclusions:\nI. Some tablas are not cycles.\nII. Some tablas are not sands.\nWhat can be concluded?",
        "options": [
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Either I or II follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 2), ("no", 1, 0)],
                "mode": "verdict",
                "cs": [("somenot", 0, 2), ("somenot", 0, 1)],
                "vals": [((1,), ()), ((), ()), ((), (0, 1)), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": "I (Some tablas are not cycles): does not follow; the statements allow every one of the tablas to be among the cycles, so it is not certain.\nII (Some tablas are not sands): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Only conclusion II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that II follows."},
        "distractors": {
            1: "Misses that II follows.",
            2: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Takes I as following, but the statements allow every one of the tablas to be among the cycles, so it is not certain.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. No coach is a gem.\n2. Some coaches are brushes.\nConclusions:\nI. Some brushes are not gems.\nII. Some brushes are coaches.\nWhich of these is correct?",
        "options": [
            "Both I and II follow",
            "Neither I nor II follows",
            "Either I or II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 1, 2), ("some", 1, 0)],
                "mode": "verdict",
                "cs": [("somenot", 0, 2), ("some", 0, 1)],
                "vals": [((0, 1), ()), ((), ()), ((), (0, 1)), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some brushes are not gems): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nII (Some brushes are coaches): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows; misses that II follows."},
        "distractors": {
            1: "Misses that I follows; misses that II follows.",
            2: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Misses that II follows.",
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. All forts are watches.\n2. All forests are forts.\nConclusions:\nI. Some forts are not forests.\nII. No watch is a fort.\nWhich option fits?",
        "options": [
            "Neither I nor II follows",
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 2), ("all", 1, 0)],
                "mode": "verdict",
                "cs": [("somenot", 0, 1), ("no", 2, 0)],
                "vals": [((), ()), ((), (0, 1)), ((0, 1), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (Some forts are not forests): does not follow; the statements allow every one of the forts to be among the forests, so it is not certain.\nII (No watch is a fort): does not follow; the statements rule it out: "Some watches are forts" is certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: 'Takes I as following, but the statements allow every one of the forts to be among the forests, so it is not certain; takes II as following, but the statements rule it out: "Some watches are forts" is certain.',
            3: 'Takes II as following, but the statements rule it out: "Some watches are forts" is certain.',
        },
        "similar": ["e1", "e2"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. All diamonds are parcels.\n2. All boxes are parcels.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some parcels are boxes.",
            "Some diamonds are not boxes.",
            "Some boxes are diamonds.",
            "No diamond is a box.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 0), ("all", 1, 0)],
                "mode": "which",
                "vals": [("some", 0, 1), ("somenot", 2, 1), ("some", 1, 2), ("no", 2, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some parcels are boxes" follows: it holds in every case that fits statement 2, so it is certain.\n"Some diamonds are not boxes": does not follow: the statements allow every one of the diamonds to be among the boxes, so it is not certain.\n"Some boxes are diamonds": does not follow: the statements allow boxes and diamonds to have nothing in common, so it is not certain.\n"No diamond is a box": does not follow: the statements allow some diamonds to be boxes, so it is not certain.\nSo the answer is "Some parcels are boxes".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow every one of the diamonds to be among the boxes, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow every one of the diamonds to be among the boxes, so it is not certain.",
            2: "Does not follow: the statements allow boxes and diamonds to have nothing in common, so it is not certain.",
            3: "Does not follow: the statements allow some diamonds to be boxes, so it is not certain.",
        },
        "similar": ["e34", "e35"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. All voters are stars.\n2. No dosa is a star.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some dosas are not stars.",
            "Some dosas are voters.",
            "All stars are dosas.",
            "All dosas are voters.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 2), ("no", 1, 2)],
                "mode": "which",
                "vals": [("somenot", 1, 2), ("some", 1, 0), ("all", 2, 1), ("all", 1, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some dosas are not stars" follows: it holds in every case that fits statement 2, so it is certain.\n"Some dosas are voters": does not follow: the statements rule it out: "No dosa is a voter" is certain.\n"All stars are dosas": does not follow: the statements rule it out: "Some stars are not dosas" is certain.\n"All dosas are voters": does not follow: the statements rule it out: "Some dosas are not voters" is certain.\nSo the answer is "Some dosas are not stars".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Does not follow: the statements rule it out: "No dosa is a voter" is certain.',
        },
        "distractors": {
            1: 'Does not follow: the statements rule it out: "No dosa is a voter" is certain.',
            2: 'Does not follow: the statements rule it out: "Some stars are not dosas" is certain.',
            3: 'Does not follow: the statements rule it out: "Some dosas are not voters" is certain.',
        },
        "similar": ["e33", "e35"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. All raincoats are benches.\n2. All gloves are raincoats.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some gloves are raincoats.",
            "Some gloves are not benches.",
            "Some benches are not raincoats.",
            "No bench is a raincoat.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 1), ("all", 2, 0)],
                "mode": "which",
                "vals": [("some", 2, 0), ("somenot", 2, 1), ("somenot", 1, 0), ("no", 1, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some gloves are raincoats" follows: it holds in every case that fits statement 2, so it is certain.\n"Some gloves are not benches": does not follow: the statements rule it out: "All gloves are benches" is certain.\n"Some benches are not raincoats": does not follow: the statements allow every one of the benches to be among the raincoats, so it is not certain.\n"No bench is a raincoat": does not follow: the statements rule it out: "Some benches are raincoats" is certain.\nSo the answer is "Some gloves are raincoats".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Does not follow: the statements rule it out: "All gloves are benches" is certain.',
        },
        "distractors": {
            1: 'Does not follow: the statements rule it out: "All gloves are benches" is certain.',
            2: "Does not follow: the statements allow every one of the benches to be among the raincoats, so it is not certain.",
            3: 'Does not follow: the statements rule it out: "Some benches are raincoats" is certain.',
        },
        "similar": ["e33", "e34"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. No jalebi is a paratha.\n2. All jalebis are whistles.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some jalebis are not parathas.",
            "All parathas are jalebis.",
            "All jalebis are parathas.",
            "Some parathas are not whistles.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 2, 0), ("all", 2, 1)],
                "mode": "which",
                "vals": [("somenot", 2, 0), ("all", 0, 2), ("all", 2, 0), ("somenot", 0, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some jalebis are not parathas" follows: it holds in every case that fits statement 1, so it is certain.\n"All parathas are jalebis": does not follow: the statements rule it out: "Some parathas are not jalebis" is certain.\n"All jalebis are parathas": does not follow: the statements rule it out: "Some jalebis are not parathas" is certain.\n"Some parathas are not whistles": does not follow: the statements allow every one of the parathas to be among the whistles, so it is not certain.\nSo the answer is "Some jalebis are not parathas".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Does not follow: the statements rule it out: "Some parathas are not jalebis" is certain.',
        },
        "distractors": {
            1: 'Does not follow: the statements rule it out: "Some parathas are not jalebis" is certain.',
            2: 'Does not follow: the statements rule it out: "Some jalebis are not parathas" is certain.',
            3: "Does not follow: the statements allow every one of the parathas to be among the whistles, so it is not certain.",
        },
        "similar": ["e33", "e34"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All candles are notes.\n2. Some lakes are notes.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some candles are notes.",
            "Some candles are not notes.",
            "Some lakes are candles.",
            "Some lakes are not candles.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 2), ("some", 0, 2)],
                "mode": "which",
                "vals": [("some", 1, 2), ("somenot", 1, 2), ("some", 0, 1), ("somenot", 0, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some candles are notes" follows: it holds in every case that fits statement 1, so it is certain.\n"Some candles are not notes": does not follow: the statements rule it out: "All candles are notes" is certain.\n"Some lakes are candles": does not follow: the statements allow lakes and candles to have nothing in common, so it is not certain.\n"Some lakes are not candles": does not follow: the statements allow every one of the lakes to be among the candles, so it is not certain.\nSo the answer is "Some candles are notes".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Does not follow: the statements rule it out: "All candles are notes" is certain.',
        },
        "distractors": {
            1: 'Does not follow: the statements rule it out: "All candles are notes" is certain.',
            2: "Does not follow: the statements allow lakes and candles to have nothing in common, so it is not certain.",
            3: "Does not follow: the statements allow every one of the lakes to be among the candles, so it is not certain.",
        },
        "similar": ["e33", "e34"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All mangoes are actors.\n2. Some actors are biscuits.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some actors are mangoes.",
            "All biscuits are mangoes.",
            "Some biscuits are not mangoes.",
            "Some biscuits are mangoes.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 0), ("some", 0, 2)],
                "mode": "which",
                "vals": [("some", 0, 1), ("all", 2, 1), ("somenot", 2, 1), ("some", 2, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some actors are mangoes" follows: it holds in every case that fits statement 1, so it is certain.\n"All biscuits are mangoes": does not follow: the statements allow some biscuits that are not mangoes, so it is not certain.\n"Some biscuits are not mangoes": does not follow: the statements allow every one of the biscuits to be among the mangoes, so it is not certain.\n"Some biscuits are mangoes": does not follow: the statements allow biscuits and mangoes to have nothing in common, so it is not certain.\nSo the answer is "Some actors are mangoes".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow some biscuits that are not mangoes, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow some biscuits that are not mangoes, so it is not certain.",
            2: "Does not follow: the statements allow every one of the biscuits to be among the mangoes, so it is not certain.",
            3: "Does not follow: the statements allow biscuits and mangoes to have nothing in common, so it is not certain.",
        },
        "similar": ["e33", "e34"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. All erasers are ships.\n2. All erasers are calendars.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some calendars are erasers.",
            "All calendars are erasers.",
            "All ships are erasers.",
            "Some ships are not erasers.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 2), ("all", 0, 1)],
                "mode": "which",
                "vals": [("some", 1, 0), ("all", 1, 0), ("all", 2, 0), ("somenot", 2, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some calendars are erasers" follows: it holds in every case that fits statement 2, so it is certain.\n"All calendars are erasers": does not follow: the statements allow some calendars that are not erasers, so it is not certain.\n"All ships are erasers": does not follow: the statements allow some ships that are not erasers, so it is not certain.\n"Some ships are not erasers": does not follow: the statements allow every one of the ships to be among the erasers, so it is not certain.\nSo the answer is "Some calendars are erasers".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow some calendars that are not erasers, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow some calendars that are not erasers, so it is not certain.",
            2: "Does not follow: the statements allow some ships that are not erasers, so it is not certain.",
            3: "Does not follow: the statements allow every one of the ships to be among the erasers, so it is not certain.",
        },
        "similar": ["e33", "e34"],
        "seconds": 50,
    },
    {
        "level": "easy",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Some mugs are singers.\n2. Some mugs are sitars.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some singers are mugs.",
            "No sitar is a singer.",
            "Some mugs are not singers.",
            "Some sitars are not mugs.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 0, 1), ("some", 0, 2)],
                "mode": "which",
                "vals": [("some", 1, 0), ("no", 2, 1), ("somenot", 0, 1), ("somenot", 2, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some singers are mugs" follows: it holds in every case that fits statement 1, so it is certain.\n"No sitar is a singer": does not follow: the statements allow some sitars to be singers, so it is not certain.\n"Some mugs are not singers": does not follow: the statements allow every one of the mugs to be among the singers, so it is not certain.\n"Some sitars are not mugs": does not follow: the statements allow every one of the sitars to be among the mugs, so it is not certain.\nSo the answer is "Some singers are mugs".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow some sitars to be singers, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow some sitars to be singers, so it is not certain.",
            2: "Does not follow: the statements allow every one of the mugs to be among the singers, so it is not certain.",
            3: "Does not follow: the statements allow every one of the sitars to be among the mugs, so it is not certain.",
        },
        "similar": ["e33", "e34"],
        "seconds": 50,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Not a single folder is a router.\n2. All rangolis are routers.\nConclusions:\nI. Each router is a rangoli.\nII. Some routers are not rangolis.\nWhich of these is correct?",
        "options": [
            "Either I or II follows",
            "Neither I nor II follows",
            "Only conclusion II follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 1, 2), ("all", 0, 2)],
                "mode": "verdict",
                "cs": [("all", 2, 0), ("somenot", 2, 0)],
                "vals": [((), (0, 1)), ((), ()), ((1,), ()), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; but look again at I and II together.",
        ],
        "solution": "I (All routers are rangolis): does not follow; the statements allow some routers that are not rangolis, so it is not certain.\nII (Some routers are not rangolis): does not follow; the statements allow every one of the routers to be among the rangolis, so it is not certain.\nI and II talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Either I or II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
            2: "Takes II as following, but the statements allow every one of the routers to be among the rangolis, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            3: "Takes I as following, but the statements allow some routers that are not rangolis, so it is not certain; takes II as following, but the statements allow every one of the routers to be among the rangolis, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["m2", "m3"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Not a single apple is a shawl.\n2. Some flutes are not shawls.\n3. Each clock is a shawl.\nConclusions:\nI. No apple is a clock.\nII. No clock is a flute.\nWhich of these is correct?",
        "options": [
            "Only conclusion I follows",
            "Neither I nor II follows",
            "Either I or II follows",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 0, 1), ("somenot", 3, 1), ("all", 2, 1)],
                "mode": "verdict",
                "cs": [("no", 0, 2), ("no", 2, 3)],
                "vals": [((0,), ()), ((), ()), ((), (0, 1)), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": "I (No apple is a clock): follows; it holds in every case that fits statements 1 and 3, so it is certain.\nII (No clock is a flute): does not follow; the statements allow some clocks to be flutes, so it is not certain.\nSo: Only conclusion I follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            3: "Misses that I follows; takes II as following, but the statements allow some clocks to be flutes, so it is not certain.",
        },
        "similar": ["m1", "m3"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Every plate is a pilot.\n2. All cakes are plates.\n3. No cake is a goat.\nConclusions:\nI. All goats are cakes.\nII. There are some cakes that are plates.\nWhich option fits?",
        "options": [
            "Only conclusion II follows",
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 1, 2), ("all", 0, 1), ("no", 0, 3)],
                "mode": "verdict",
                "cs": [("all", 3, 0), ("some", 0, 1)],
                "vals": [((1,), ()), ((), (0, 1)), ((0, 1), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": 'I (All goats are cakes): does not follow; the statements rule it out: "Some goats are not cakes" is certain.\nII (Some cakes are plates): follows; it holds in every case that fits statement 2, so it is certain.\nSo: Only conclusion II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: 'Takes I as following, but the statements rule it out: "Some goats are not cakes" is certain.',
            3: 'Takes I as following, but the statements rule it out: "Some goats are not cakes" is certain; misses that II follows.',
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Every umbrella is a poet.\n2. Some radios are umbrellas.\nConclusions:\nI. Some umbrellas are radios.\nII. Some poets are umbrellas.\nWhat can be concluded?",
        "options": [
            "Both I and II follow",
            "Either I or II follows",
            "Only conclusion I follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 2), ("some", 0, 1)],
                "mode": "verdict",
                "cs": [("some", 1, 0), ("some", 2, 1)],
                "vals": [((0, 1), ()), ((), (0, 1)), ((0,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some umbrellas are radios): follows; it holds in every case that fits statement 2, so it is certain.\nII (Some poets are umbrellas): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Misses that II follows.",
            3: "Misses that I follows; misses that II follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. No cups are windows.\n2. Some windows are not cows.\n3. Some trains are not cows.\nConclusions:\nI. Some trains are not cups.\nII. Some trains are not windows.\nWhat can be concluded?",
        "options": [
            "Neither I nor II follows",
            "Both I and II follow",
            "Only conclusion II follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 0, 3), ("somenot", 3, 1), ("somenot", 2, 1)],
                "mode": "verdict",
                "cs": [("somenot", 2, 0), ("somenot", 2, 3)],
                "vals": [((), ()), ((0, 1), ()), ((1,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": "I (Some trains are not cups): does not follow; the statements allow every one of the trains to be among the cups, so it is not certain.\nII (Some trains are not windows): does not follow; the statements allow every one of the trains to be among the windows, so it is not certain.\nSo: Neither I nor II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow every one of the trains to be among the cups, so it is not certain; takes II as following, but the statements allow every one of the trains to be among the windows, so it is not certain.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow every one of the trains to be among the cups, so it is not certain; takes II as following, but the statements allow every one of the trains to be among the windows, so it is not certain.",
            2: "Takes II as following, but the statements allow every one of the trains to be among the windows, so it is not certain.",
            3: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Each leader is a wallet.\n2. Only a few wallets are buses.\n3. No wallets are ties.\nConclusions:\nI. At least some buses are leaders.\nII. No buses are leaders.\nWhat can be concluded?",
        "options": [
            "Either I or II follows",
            "Both I and II follow",
            "Only conclusion II follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 0, 3), ("fewonly", 3, 1), ("no", 3, 2)],
                "mode": "verdict",
                "cs": [("some", 1, 0), ("no", 1, 0)],
                "vals": [((), (0, 1)), ((0, 1), ()), ((1,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; but look again at I and II together.",
        ],
        "solution": "I (Some buses are leaders): does not follow; the statements allow buses and leaders to have nothing in common, so it is not certain.\nII (No bus is a leader): does not follow; the statements allow some buses to be leaders, so it is not certain.\nI and II talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Either I or II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow buses and leaders to have nothing in common, so it is not certain; takes II as following, but the statements allow some buses to be leaders, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow buses and leaders to have nothing in common, so it is not certain; takes II as following, but the statements allow some buses to be leaders, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            2: "Takes II as following, but the statements allow some buses to be leaders, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            3: "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Some lawyers are roads.\n2. At least some kurtas are lawyers.\nConclusions:\nI. All kurtas being roads is a possibility.\nII. Each road is a kurta.\nWhich of these is correct?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Both I and II follow",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 1, 2), ("some", 0, 1)],
                "mode": "verdict",
                "cs": [("p_all", 0, 2), ("all", 2, 0)],
                "vals": [((0,), ()), ((), (0, 1)), ((0, 1), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": "I (All kurtas being roads is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nII (All roads are kurtas): does not follow; the statements allow some roads that are not kurtas, so it is not certain.\nSo: Only conclusion I follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Takes II as following, but the statements allow some roads that are not kurtas, so it is not certain.",
            3: "Misses that I follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. No rock is a key.\n2. Some keys are not kettles.\n3. Every violin is a key.\nConclusions:\nI. Each rock is a key.\nII. No kettle is a key.\nWhat can be concluded?",
        "options": [
            "Neither I nor II follows",
            "Only conclusion I follows",
            "Both I and II follow",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 1, 0), ("somenot", 0, 3), ("all", 2, 0)],
                "mode": "verdict",
                "cs": [("all", 1, 0), ("no", 3, 0)],
                "vals": [((), ()), ((0,), ()), ((0, 1), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (All rocks are keys): does not follow; the statements rule it out: "Some rocks are not keys" is certain.\nII (No kettle is a key): does not follow; the statements allow some kettles to be keys, so it is not certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Takes I as following, but the statements rule it out: "Some rocks are not keys" is certain.',
        },
        "distractors": {
            1: 'Takes I as following, but the statements rule it out: "Some rocks are not keys" is certain.',
            2: 'Takes I as following, but the statements rule it out: "Some rocks are not keys" is certain; takes II as following, but the statements allow some kettles to be keys, so it is not certain.',
            3: "Takes II as following, but the statements allow some kettles to be keys, so it is not certain.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. No banana is a banker.\n2. All cashiers are bananas.\n3. All horses are bananas.\nConclusions:\nI. Some cashiers are horses.\nII. No cashier is a horse.\nWhich option fits?",
        "options": [
            "Either I or II follows",
            "Only conclusion II follows",
            "Only conclusion I follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 1, 3), ("all", 2, 1), ("all", 0, 1)],
                "mode": "verdict",
                "cs": [("some", 2, 0), ("no", 2, 0)],
                "vals": [((), (0, 1)), ((1,), ()), ((0,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; but look again at I and II together.",
        ],
        "solution": "I (Some cashiers are horses): does not follow; the statements allow cashiers and horses to have nothing in common, so it is not certain.\nII (No cashier is a horse): does not follow; the statements allow some cashiers to be horses, so it is not certain.\nI and II talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Either I or II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes II as following, but the statements allow some cashiers to be horses, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Takes II as following, but the statements allow some cashiers to be horses, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            2: "Takes I as following, but the statements allow cashiers and horses to have nothing in common, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            3: "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Some trucks are shells.\n2. No truck is a palace.\nConclusions:\nI. Some palaces are not trucks.\nII. At least some trucks are palaces.\nWhich of these is correct?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Neither I nor II follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 1, 0), ("no", 1, 2)],
                "mode": "verdict",
                "cs": [("somenot", 2, 1), ("some", 1, 2)],
                "vals": [((0,), ()), ((), (0, 1)), ((), ()), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (Some palaces are not trucks): follows; it holds in every case that fits statement 2, so it is certain.\nII (Some trucks are palaces): does not follow; the statements rule it out: "No truck is a palace" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: "Misses that I follows.",
            3: 'Takes II as following, but the statements rule it out: "No truck is a palace" is certain.',
        },
        "similar": ["m1", "m2"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. No grapes are idlis.\n2. No shop is a grape.\n3. Only a few shops are desks.\nConclusions:\nI. All desks being grapes is a possibility.\nII. All idlis can be shops.\nWhich option fits?",
        "options": [
            "Only conclusion II follows",
            "Both I and II follow",
            "Only conclusion I follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 0, 2), ("no", 3, 0), ("fewonly", 3, 1)],
                "mode": "verdict",
                "cs": [("p_all", 1, 0), ("p_all", 2, 3)],
                "vals": [((1,), ()), ((0, 1), ()), ((0,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": 'I (All desks being grapes is a possibility): does not follow; the statements force "Some desks are not grapes", so it is not possible.\nII (All idlis being shops is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nSo: Only conclusion II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": 'Takes I as following, but the statements force "Some desks are not grapes", so it is not possible.',
        },
        "distractors": {
            1: 'Takes I as following, but the statements force "Some desks are not grapes", so it is not possible.',
            2: 'Takes I as following, but the statements force "Some desks are not grapes", so it is not possible; misses that II follows.',
            3: "Misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Some flowers are sparrows.\n2. Only a few flowers are nurses.\n3. Some phones are not sparrows.\nConclusions:\nI. At least some flowers are nurses.\nII. Some sparrows are flowers.\nWhich option fits?",
        "options": [
            "Both I and II follow",
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 2, 0), ("fewonly", 2, 1), ("somenot", 3, 0)],
                "mode": "verdict",
                "cs": [("some", 2, 1), ("some", 0, 2)],
                "vals": [((0, 1), ()), ((1,), ()), ((), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some flowers are nurses): follows; it holds in every case that fits statement 2, so it is certain.\nII (Some sparrows are flowers): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: "Misses that I follows; misses that II follows.",
            3: "Misses that II follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Some guitars are not writers.\n2. Only a few planets are guitars.\nConclusions:\nI. No planet is a guitar.\nII. It is possible that all planets are guitars.\nWhich of these is correct?",
        "options": [
            "Neither I nor II follows",
            "Either I or II follows",
            "Only conclusion I follows",
            "Only conclusion II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("somenot", 1, 2), ("fewonly", 0, 1)],
                "mode": "verdict",
                "cs": [("no", 0, 1), ("p_all", 0, 1)],
                "vals": [((), ()), ((), (0, 1)), ((0,), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (No planet is a guitar): does not follow; the statements rule it out: "Some planets are guitars" is certain.\nII (All planets being guitars is a possibility): does not follow; the statements force "Some planets are not guitars", so it is not possible.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: 'Takes I as following, but the statements rule it out: "Some planets are guitars" is certain.',
            3: 'Takes II as following, but the statements force "Some planets are not guitars", so it is not possible.',
        },
        "similar": ["m1", "m2"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. At least some gardens are cheques.\n2. Every cheque is a laddoo.\n3. Some gardens are not rings.\nConclusions:\nI. Some cheques are rings.\nII. No cheque is a ring.\nWhat can be concluded?",
        "options": [
            "Either I or II follows",
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 1, 2), ("all", 2, 0), ("somenot", 1, 3)],
                "mode": "verdict",
                "cs": [("some", 2, 3), ("no", 2, 3)],
                "vals": [((), (0, 1)), ((1,), ()), ((), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; but look again at I and II together.",
        ],
        "solution": "I (Some cheques are rings): does not follow; the statements allow cheques and rings to have nothing in common, so it is not certain.\nII (No cheque is a ring): does not follow; the statements allow some cheques to be rings, so it is not certain.\nI and II talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Either I or II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes II as following, but the statements allow some cheques to be rings, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Takes II as following, but the statements allow some cheques to be rings, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            2: "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
            3: "Takes I as following, but the statements allow cheques and rings to have nothing in common, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. All pencils are stones.\n2. Each island is a pencil.\n3. Only a few villages are islands.\nConclusions:\nI. It is possible that all villages are stones.\nII. Every pencil is a village.\nWhich option fits?",
        "options": [
            "Only conclusion I follows",
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Both I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 3, 1), ("all", 2, 3), ("fewonly", 0, 2)],
                "mode": "verdict",
                "cs": [("p_all", 0, 1), ("all", 3, 0)],
                "vals": [((0,), ()), ((1,), ()), ((), ()), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": "I (All villages being stones is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nII (All pencils are villages): does not follow; the statements allow some pencils that are not villages, so it is not certain.\nSo: Only conclusion I follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; takes II as following, but the statements allow some pencils that are not villages, so it is not certain.",
        },
        "distractors": {
            1: "Misses that I follows; takes II as following, but the statements allow some pencils that are not villages, so it is not certain.",
            2: "Misses that I follows.",
            3: "Takes II as following, but the statements allow some pencils that are not villages, so it is not certain.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. At least some kites are clouds.\n2. At least some walls are clouds.\nConclusions:\nI. All walls are clouds.\nII. All walls are kites.\nWhat can be concluded?",
        "options": [
            "Neither I nor II follows",
            "Both I and II follow",
            "Only conclusion I follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 2, 1), ("some", 0, 1)],
                "mode": "verdict",
                "cs": [("all", 0, 1), ("all", 0, 2)],
                "vals": [((), ()), ((0, 1), ()), ((0,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": "I (All walls are clouds): does not follow; the statements allow some walls that are not clouds, so it is not certain.\nII (All walls are kites): does not follow; the statements allow some walls that are not kites, so it is not certain.\nSo: Neither I nor II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow some walls that are not clouds, so it is not certain; takes II as following, but the statements allow some walls that are not kites, so it is not certain.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow some walls that are not clouds, so it is not certain; takes II as following, but the statements allow some walls that are not kites, so it is not certain.",
            2: "Takes I as following, but the statements allow some walls that are not clouds, so it is not certain.",
            3: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "similar": ["m1", "m2"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Each book is a spoon.\n2. Some spoons are not gates.\n3. Some gates are not teachers.\nConclusions:\nI. All gates are books.\nII. Not all gates are books.\nWhat can be concluded?",
        "options": [
            "Either I or II follows",
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 3, 1), ("somenot", 1, 2), ("somenot", 2, 0)],
                "mode": "verdict",
                "cs": [("all", 2, 3), ("somenot", 2, 3)],
                "vals": [((), (0, 1)), ((1,), ()), ((), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; but look again at I and II together.",
        ],
        "solution": "I (All gates are books): does not follow; the statements allow some gates that are not books, so it is not certain.\nII (Some gates are not books): does not follow; the statements allow every one of the gates to be among the books, so it is not certain.\nI and II talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Either I or II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes II as following, but the statements allow every one of the gates to be among the books, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Takes II as following, but the statements allow every one of the gates to be among the books, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            2: "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
            3: "Takes I as following, but the statements allow some gates that are not books, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Some boats are anklets.\n2. Every boat is a storm.\n3. No snakes are boats.\nConclusions:\nI. Some anklets are not snakes.\nII. No boat is an anklet.\nWhat can be concluded?",
        "options": [
            "Only conclusion I follows",
            "Either I or II follows",
            "Only conclusion II follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 0, 1), ("all", 0, 2), ("no", 3, 0)],
                "mode": "verdict",
                "cs": [("somenot", 1, 3), ("no", 0, 1)],
                "vals": [((0,), ()), ((), (0, 1)), ((1,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (Some anklets are not snakes): follows; it holds in every case that fits statements 1 and 3, so it is certain.\nII (No boat is an anklet): does not follow; the statements rule it out: "Some boats are anklets" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "distractors": {
            1: "Misses that I follows; pairs I and II as either-or, but one of them already follows by itself.",
            2: 'Misses that I follows; takes II as following, but the statements rule it out: "Some boats are anklets" is certain.',
            3: "Misses that I follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. All managers are camels.\n2. There are some camels that are chains.\nConclusions:\nI. There are some chains that are managers.\nII. At least some camels are managers.\nWhich of these is correct?",
        "options": [
            "Only conclusion II follows",
            "Both I and II follow",
            "Only conclusion I follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 2), ("some", 2, 1)],
                "mode": "verdict",
                "cs": [("some", 1, 0), ("some", 2, 0)],
                "vals": [((1,), ()), ((0, 1), ()), ((0,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows.",
        ],
        "solution": "I (Some chains are managers): does not follow; the statements allow chains and managers to have nothing in common, so it is not certain.\nII (Some camels are managers): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Only conclusion II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow chains and managers to have nothing in common, so it is not certain.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow chains and managers to have nothing in common, so it is not certain.",
            2: "Takes I as following, but the statements allow chains and managers to have nothing in common, so it is not certain; misses that II follows.",
            3: "Misses that II follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Each ticket is a shell.\n2. Some letters are not tickets.\n3. Not a single lion is a ticket.\nConclusions:\nI. At least some shells are tickets.\nII. Some lions are not tickets.\nWhat can be concluded?",
        "options": [
            "Both I and II follow",
            "Only conclusion II follows",
            "Neither I nor II follows",
            "Either I or II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 2, 3), ("somenot", 0, 2), ("no", 1, 2)],
                "mode": "verdict",
                "cs": [("some", 3, 2), ("somenot", 1, 2)],
                "vals": [((0, 1), ()), ((1,), ()), ((), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows.",
        ],
        "solution": "I (Some shells are tickets): follows; it holds in every case that fits statement 1, so it is certain.\nII (Some lions are not tickets): follows; it holds in every case that fits statement 3, so it is certain.\nSo: Both I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: "Misses that I follows; misses that II follows.",
            3: "Misses that I follows; misses that II follows; pairs I and II as either-or, but one of them already follows by itself.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. No teacher is a cake.\n2. No cat is a teacher.\n3. Not a single teacher is a mug.\nConclusions:\nI. Some mugs are not cats.\nII. Some teachers are cakes.\nWhat can be concluded?",
        "options": [
            "Neither I nor II follows",
            "Both I and II follow",
            "Either I or II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 0, 3), ("no", 1, 0), ("no", 0, 2)],
                "mode": "verdict",
                "cs": [("somenot", 2, 1), ("some", 0, 3)],
                "vals": [((), ()), ((0, 1), ()), ((), (0, 1)), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (Some mugs are not cats): does not follow; the statements allow every one of the mugs to be among the cats, so it is not certain.\nII (Some teachers are cakes): does not follow; the statements rule it out: "No teacher is a cake" is certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": 'Takes I as following, but the statements allow every one of the mugs to be among the cats, so it is not certain; takes II as following, but the statements rule it out: "No teacher is a cake" is certain.',
        },
        "distractors": {
            1: 'Takes I as following, but the statements allow every one of the mugs to be among the cats, so it is not certain; takes II as following, but the statements rule it out: "No teacher is a cake" is certain.',
            2: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            3: "Takes I as following, but the statements allow every one of the mugs to be among the cats, so it is not certain.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. No palace is a crow.\n2. Every palace is a laptop.\nConclusions:\nI. All crows are laptops.\nII. Some crows are not laptops.\nWhat can be concluded?",
        "options": [
            "Either I or II follows",
            "Only conclusion I follows",
            "Both I and II follow",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 0, 1), ("all", 0, 2)],
                "mode": "verdict",
                "cs": [("all", 1, 2), ("somenot", 1, 2)],
                "vals": [((), (0, 1)), ((0,), ()), ((0, 1), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; but look again at I and II together.",
        ],
        "solution": "I (All crows are laptops): does not follow; the statements allow some crows that are not laptops, so it is not certain.\nII (Some crows are not laptops): does not follow; the statements allow every one of the crows to be among the laptops, so it is not certain.\nI and II talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Either I or II follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Takes I as following, but the statements allow some crows that are not laptops, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Takes I as following, but the statements allow some crows that are not laptops, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            2: "Takes I as following, but the statements allow some crows that are not laptops, so it is not certain; takes II as following, but the statements allow every one of the crows to be among the laptops, so it is not certain; misses that I and II form an either-or pair: in every case exactly one of them is true.",
            3: "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["m1", "m2"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Each fish is a cashier.\n2. Some cashiers are not tokens.\n3. Some fish are not walls.\nConclusions:\nI. It is possible that all tokens are walls.\nII. Every cashier is a token.\nWhich option fits?",
        "options": [
            "Only conclusion I follows",
            "Both I and II follow",
            "Only conclusion II follows",
            "Neither I nor II follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 3, 2), ("somenot", 2, 0), ("somenot", 3, 1)],
                "mode": "verdict",
                "cs": [("p_all", 0, 1), ("all", 2, 0)],
                "vals": [((0,), ()), ((0, 1), ()), ((1,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own.",
        ],
        "solution": 'I (All tokens being walls is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nII (All cashiers are tokens): does not follow; the statements rule it out: "Some cashiers are not tokens" is certain.\nSo: Only conclusion I follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": 'Takes II as following, but the statements rule it out: "Some cashiers are not tokens" is certain.',
        },
        "distractors": {
            1: 'Takes II as following, but the statements rule it out: "Some cashiers are not tokens" is certain.',
            2: 'Misses that I follows; takes II as following, but the statements rule it out: "Some cashiers are not tokens" is certain.',
            3: "Misses that I follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All wells are shawls.\n2. Some chargers are wells.\n3. Every charger is a monkey.\nConclusions:\nI. No well is a shawl.\nII. Every charger is a shawl.\nWhat can be concluded?",
        "options": [
            "Neither I nor II follows",
            "Either I or II follows",
            "Only conclusion II follows",
            "Only conclusion I follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 0, 2), ("some", 3, 0), ("all", 3, 1)],
                "mode": "verdict",
                "cs": [("no", 0, 2), ("all", 3, 2)],
                "vals": [((), ()), ((), (0, 1)), ((1,), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own.",
        ],
        "solution": 'I (No well is a shawl): does not follow; the statements rule it out: "Some wells are shawls" is certain.\nII (All chargers are shawls): does not follow; the statements allow some chargers that are not shawls, so it is not certain.\nSo: Neither I nor II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: "Takes II as following, but the statements allow some chargers that are not shawls, so it is not certain.",
            3: 'Takes I as following, but the statements rule it out: "Some wells are shawls" is certain.',
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Some kites are ties.\n2. Each sock is a kite.\nWhich of the following conclusions follows?",
        "options": [
            "Some ties being socks is a possibility.",
            "Some ties are socks.",
            "Some ties are not kites.",
            "Some socks are ties.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 2, 0), ("all", 1, 2)],
                "mode": "which",
                "vals": [("p_some", 0, 1), ("some", 0, 1), ("somenot", 0, 2), ("some", 1, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some ties being socks is a possibility" follows: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"Some ties are socks": does not follow: the statements allow ties and socks to have nothing in common, so it is not certain.\n"Some ties are not kites": does not follow: the statements allow every one of the ties to be among the kites, so it is not certain.\n"Some socks are ties": does not follow: the statements allow socks and ties to have nothing in common, so it is not certain.\nSo the answer is "Some ties being socks is a possibility".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow ties and socks to have nothing in common, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow ties and socks to have nothing in common, so it is not certain.",
            2: "Does not follow: the statements allow every one of the ties to be among the kites, so it is not certain.",
            3: "Does not follow: the statements allow socks and ties to have nothing in common, so it is not certain.",
        },
        "similar": ["m26", "m27"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Only a few lamps are pencils.\n2. Each cow is a pencil.\n3. Only a few ponds are cows.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some lamps are not cows.",
            "All ponds are pencils.",
            "No lamp is a pencil.",
            "All lamps are cows.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("fewonly", 2, 3), ("all", 1, 3), ("fewonly", 0, 1)],
                "mode": "which",
                "vals": [("somenot", 2, 1), ("all", 0, 3), ("no", 2, 3), ("all", 2, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some lamps are not cows" follows: it holds in every case that fits statements 1 and 2, so it is certain.\n"All ponds are pencils": does not follow: the statements allow some ponds that are not pencils, so it is not certain.\n"No lamp is a pencil": does not follow: the statements rule it out: "Some lamps are pencils" is certain.\n"All lamps are cows": does not follow: the statements rule it out: "Some lamps are not cows" is certain.\nSo the answer is "Some lamps are not cows".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow some ponds that are not pencils, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow some ponds that are not pencils, so it is not certain.",
            2: 'Does not follow: the statements rule it out: "Some lamps are pencils" is certain.',
            3: 'Does not follow: the statements rule it out: "Some lamps are not cows" is certain.',
        },
        "similar": ["m25", "m27"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. All dogs are forts.\n2. Each village is a dog.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some dogs are villages.",
            "All dogs are villages.",
            "Some dogs are not forts.",
            "Some villages are not forts.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 0, 2), ("all", 1, 0)],
                "mode": "which",
                "vals": [("some", 0, 1), ("all", 0, 1), ("somenot", 0, 2), ("somenot", 1, 2)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some dogs are villages" follows: it holds in every case that fits statement 2, so it is certain.\n"All dogs are villages": does not follow: the statements allow some dogs that are not villages, so it is not certain.\n"Some dogs are not forts": does not follow: the statements rule it out: "All dogs are forts" is certain.\n"Some villages are not forts": does not follow: the statements rule it out: "All villages are forts" is certain.\nSo the answer is "Some dogs are villages".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow some dogs that are not villages, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow some dogs that are not villages, so it is not certain.",
            2: 'Does not follow: the statements rule it out: "All dogs are forts" is certain.',
            3: 'Does not follow: the statements rule it out: "All villages are forts" is certain.',
        },
        "similar": ["m25", "m26"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Each farmer is a samosa.\n2. Some clouds are samosas.\n3. Every onion is a farmer.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some samosas are farmers.",
            "All clouds are farmers.",
            "Some farmers are not onions.",
            "Some clouds are onions.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 3, 0), ("some", 2, 0), ("all", 1, 3)],
                "mode": "which",
                "vals": [("some", 0, 3), ("all", 2, 3), ("somenot", 3, 1), ("some", 2, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some samosas are farmers" follows: it holds in every case that fits statement 1, so it is certain.\n"All clouds are farmers": does not follow: the statements allow some clouds that are not farmers, so it is not certain.\n"Some farmers are not onions": does not follow: the statements allow every one of the farmers to be among the onions, so it is not certain.\n"Some clouds are onions": does not follow: the statements allow clouds and onions to have nothing in common, so it is not certain.\nSo the answer is "Some samosas are farmers".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow some clouds that are not farmers, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow some clouds that are not farmers, so it is not certain.",
            2: "Does not follow: the statements allow every one of the farmers to be among the onions, so it is not certain.",
            3: "Does not follow: the statements allow clouds and onions to have nothing in common, so it is not certain.",
        },
        "similar": ["m25", "m26"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. No temple is a star.\n2. No temple is an apple.\nWhich of the following conclusions definitely follows?",
        "options": [
            "No star is a temple.",
            "Some apples are stars.",
            "Some stars are not apples.",
            "No apple is a star.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("no", 0, 2), ("no", 0, 1)],
                "mode": "which",
                "vals": [("no", 2, 0), ("some", 1, 2), ("somenot", 2, 1), ("no", 1, 2)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"No star is a temple" follows: it holds in every case that fits statement 1, so it is certain.\n"Some apples are stars": does not follow: the statements allow apples and stars to have nothing in common, so it is not certain.\n"Some stars are not apples": does not follow: the statements allow every one of the stars to be among the apples, so it is not certain.\n"No apple is a star": does not follow: the statements allow some apples to be stars, so it is not certain.\nSo the answer is "No star is a temple".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow apples and stars to have nothing in common, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow apples and stars to have nothing in common, so it is not certain.",
            2: "Does not follow: the statements allow every one of the stars to be among the apples, so it is not certain.",
            3: "Does not follow: the statements allow some apples to be stars, so it is not certain.",
        },
        "similar": ["m25", "m26"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Some soldiers are belts.\n2. All parathas are belts.\n3. Some bags are not soldiers.\nWhich of the following conclusions definitely follows?",
        "options": [
            "Some parathas are belts.",
            "No paratha is a bag.",
            "No belt is a soldier.",
            "Some bags are not parathas.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 2, 1), ("all", 0, 1), ("somenot", 3, 2)],
                "mode": "which",
                "vals": [("some", 0, 1), ("no", 0, 3), ("no", 1, 2), ("somenot", 3, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Only one option survives every picture.",
        ],
        "solution": '"Some parathas are belts" follows: it holds in every case that fits statement 2, so it is certain.\n"No paratha is a bag": does not follow: the statements allow some parathas to be bags, so it is not certain.\n"No belt is a soldier": does not follow: the statements rule it out: "Some belts are soldiers" is certain.\n"Some bags are not parathas": does not follow: the statements allow every one of the bags to be among the parathas, so it is not certain.\nSo the answer is "Some parathas are belts".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "Does not follow: the statements allow some parathas to be bags, so it is not certain.",
        },
        "distractors": {
            1: "Does not follow: the statements allow some parathas to be bags, so it is not certain.",
            2: 'Does not follow: the statements rule it out: "Some belts are soldiers" is certain.',
            3: "Does not follow: the statements allow every one of the bags to be among the parathas, so it is not certain.",
        },
        "similar": ["m25", "m26"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Each potter is a candle.\n2. No candle is a note.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "Some notes being potters is a possibility.",
            "No note is a potter.",
            "Some notes are not potters.",
            "Some potters are candles.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 1), ("no", 1, 0)],
                "mode": "whichnot",
                "vals": [("p_some", 0, 2), ("no", 0, 2), ("somenot", 0, 2), ("some", 2, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"Some notes being potters is a possibility" does not follow: the statements force "No note is a potter", so it is not even possible.\n"No note is a potter": this one does follow: it holds in every case that fits statements 1 and 2, so it is certain.\n"Some notes are not potters": this one does follow: it holds in every case that fits statements 1 and 2, so it is certain.\n"Some potters are candles": this one does follow: it holds in every case that fits statement 1, so it is certain.\nSo the answer is "Some notes being potters is a possibility".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: it holds in every case that fits statements 1 and 2, so it is certain.",
        },
        "distractors": {
            1: "This one does follow: it holds in every case that fits statements 1 and 2, so it is certain.",
            2: "This one does follow: it holds in every case that fits statements 1 and 2, so it is certain.",
            3: "This one does follow: it holds in every case that fits statement 1, so it is certain.",
        },
        "similar": ["m32", "m33"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. There are some chemists that are frogs.\n2. No chemist is a guitar.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "Some guitars are chemists.",
            "Some chemists are not guitars.",
            "Some frogs are not guitars.",
            "No guitar is a chemist.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("some", 2, 0), ("no", 2, 1)],
                "mode": "whichnot",
                "vals": [("some", 1, 2), ("somenot", 2, 1), ("somenot", 0, 1), ("no", 1, 2)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"Some guitars are chemists" does not follow: the statements rule it out: "No guitar is a chemist" is certain.\n"Some chemists are not guitars": this one does follow: it holds in every case that fits statement 2, so it is certain.\n"Some frogs are not guitars": this one does follow: it holds in every case that fits statements 1 and 2, so it is certain.\n"No guitar is a chemist": this one does follow: it holds in every case that fits statement 2, so it is certain.\nSo the answer is "Some guitars are chemists".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: it holds in every case that fits statement 2, so it is certain.",
        },
        "distractors": {
            1: "This one does follow: it holds in every case that fits statement 2, so it is certain.",
            2: "This one does follow: it holds in every case that fits statements 1 and 2, so it is certain.",
            3: "This one does follow: it holds in every case that fits statement 2, so it is certain.",
        },
        "similar": ["m31", "m33"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. Every roof is a train.\n2. Each train is a bell.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "Some trains are not bells.",
            "All trains being roofs is a possibility.",
            "Some roofs are trains.",
            "Some trains are bells.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 0), ("all", 0, 2)],
                "mode": "whichnot",
                "vals": [("somenot", 0, 2), ("p_all", 0, 1), ("some", 1, 0), ("some", 0, 2)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"Some trains are not bells" does not follow: the statements rule it out: "All trains are bells" is certain.\n"All trains being roofs is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"Some roofs are trains": this one does follow: it holds in every case that fits statement 1, so it is certain.\n"Some trains are bells": this one does follow: it holds in every case that fits statement 2, so it is certain.\nSo the answer is "Some trains are not bells".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "distractors": {
            1: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            2: "This one does follow: it holds in every case that fits statement 1, so it is certain.",
            3: "This one does follow: it holds in every case that fits statement 2, so it is certain.",
        },
        "similar": ["m31", "m32"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. Each cup is a bridge.\n2. All bridges are doctors.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "No cup is a doctor.",
            "All cups are doctors.",
            "Some bridges are cups.",
            "Some doctors are bridges.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 2, 0), ("all", 0, 1)],
                "mode": "whichnot",
                "vals": [("no", 2, 1), ("all", 2, 1), ("some", 0, 2), ("some", 1, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"No cup is a doctor" does not follow: the statements rule it out: "Some cups are doctors" is certain.\n"All cups are doctors": this one does follow: it holds in every case that fits statements 1 and 2, so it is certain.\n"Some bridges are cups": this one does follow: it holds in every case that fits statement 1, so it is certain.\n"Some doctors are bridges": this one does follow: it holds in every case that fits statement 2, so it is certain.\nSo the answer is "No cup is a doctor".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: it holds in every case that fits statements 1 and 2, so it is certain.",
        },
        "distractors": {
            1: "This one does follow: it holds in every case that fits statements 1 and 2, so it is certain.",
            2: "This one does follow: it holds in every case that fits statement 1, so it is certain.",
            3: "This one does follow: it holds in every case that fits statement 2, so it is certain.",
        },
        "similar": ["m31", "m32"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. Each idli is a tailor.\n2. No idli is a plate.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "Some idlis being plates is a possibility.",
            "Some tailors are idlis.",
            "All plates being tailors is a possibility.",
            "Some tailors being plates is a possibility.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 3,
                "st": [("all", 1, 2), ("no", 1, 0)],
                "mode": "whichnot",
                "vals": [("p_some", 1, 0), ("some", 2, 1), ("p_all", 0, 2), ("p_some", 2, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"Some idlis being plates is a possibility" does not follow: the statements force "No idli is a plate", so it is not even possible.\n"Some tailors are idlis": this one does follow: it holds in every case that fits statement 1, so it is certain.\n"All plates being tailors is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"Some tailors being plates is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nSo the answer is "Some idlis being plates is a possibility".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: it holds in every case that fits statement 1, so it is certain.",
        },
        "distractors": {
            1: "This one does follow: it holds in every case that fits statement 1, so it is certain.",
            2: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            3: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "similar": ["m31", "m32"],
        "seconds": 80,
    },
    {
        "level": "medium",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All caps are flowers.\n2. Some boats are not flowers.\n3. Each cap is a wallet.\nConclusions:\nI. Some boats being flowers is a possibility.\nII. No caps are boats.\nIII. At least some caps are boats.\nWhich option is correct?",
        "options": [
            "Only I and either II or III follow",
            "Either II or III follows",
            "Only I follows",
            "Either I or III follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 1, 0), ("somenot", 2, 0), ("all", 1, 3)],
                "mode": "verdict",
                "cs": [("p_some", 2, 0), ("no", 1, 2), ("some", 1, 2)],
                "vals": [((0,), (1, 2)), ((), (1, 2)), ((0,), ()), ((), (0, 2))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own; III does not follow on its own; but look again at II and III together.",
        ],
        "solution": "I (Some boats being flowers is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nII (No cap is a boat): does not follow; the statements allow some caps to be boats, so it is not certain.\nIII (Some caps are boats): does not follow; the statements allow caps and boats to have nothing in common, so it is not certain.\nII and III talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Only I and either II or III follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: "Misses that II and III form an either-or pair: in every case exactly one of them is true.",
            3: "Misses that I follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. No forests are brushes.\n2. All dosas are brushes.\n3. At least some flutes are dosas.\nConclusions:\nI. Every brush is a forest.\nII. Some forests being flutes is a possibility.\nIII. Some dosas are flutes.\nWhich option is correct?",
        "options": ["Only II and III follow", "All three follow", "Only III follows", "Only II follows"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 1, 3), ("all", 0, 3), ("some", 2, 0)],
                "mode": "verdict",
                "cs": [("all", 3, 1), ("p_some", 1, 2), ("some", 0, 2)],
                "vals": [((1, 2), ()), ((0, 1, 2), ()), ((2,), ()), ((1,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows; III follows.",
        ],
        "solution": 'I (All brushes are forests): does not follow; the statements rule it out: "Some brushes are not forests" is certain.\nII (Some forests being flutes is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nIII (Some dosas are flutes): follows; it holds in every case that fits statement 3, so it is certain.\nSo: Only II and III follow.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": 'Takes I as following, but the statements rule it out: "Some brushes are not forests" is certain.',
        },
        "distractors": {
            1: 'Takes I as following, but the statements rule it out: "Some brushes are not forests" is certain.',
            2: "Misses that II follows.",
            3: "Misses that III follows.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Each phone is a wave.\n2. No phone is a planet.\n3. Each wave is a goat.\nConclusions:\nI. Some waves are not phones.\nII. All waves are planets.\nIII. Some planets being phones is a possibility.\nWhich option is correct?",
        "options": ["None of them follows", "Either II or III follows", "Either I or III follows", "Only III follows"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 2, 3), ("no", 2, 1), ("all", 3, 0)],
                "mode": "verdict",
                "cs": [("somenot", 3, 2), ("all", 3, 1), ("p_some", 1, 2)],
                "vals": [((), ()), ((), (1, 2)), ((), (0, 2)), ((2,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; III does not follow on its own.",
        ],
        "solution": 'I (Some waves are not phones): does not follow; the statements allow every one of the waves to be among the phones, so it is not certain.\nII (All waves are planets): does not follow; the statements rule it out: "Some waves are not planets" is certain.\nIII (Some planets being phones is a possibility): does not follow; the statements force "No planet is a phone", so it is not even possible.\nSo: None of them follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs II and III as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs II and III as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: "Pairs I and III as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            3: 'Takes III as following, but the statements force "No planet is a phone", so it is not even possible.',
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. All watches are managers.\n2. All watches are sparrows.\n3. Some sparrows are not benches.\nConclusions:\nI. It is possible that some watches are benches.\nII. Not a single bench is a manager.\nIII. There are some managers that are benches.\nWhich option is correct?",
        "options": [
            "Only I and either II or III follow",
            "Either II or III follows",
            "Only I follows",
            "None of them follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 0, 3), ("all", 0, 1), ("somenot", 1, 2)],
                "mode": "verdict",
                "cs": [("p_some", 0, 2), ("no", 2, 3), ("some", 3, 2)],
                "vals": [((0,), (1, 2)), ((), (1, 2)), ((0,), ()), ((), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own; III does not follow on its own; but look again at II and III together.",
        ],
        "solution": "I (Some watches being benches is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nII (No bench is a manager): does not follow; the statements allow some benches to be managers, so it is not certain.\nIII (Some managers are benches): does not follow; the statements allow managers and benches to have nothing in common, so it is not certain.\nII and III talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Only I and either II or III follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: "Misses that II and III form an either-or pair: in every case exactly one of them is true.",
            3: "Misses that I follows; misses that II and III form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "medium",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Every jalebi is a radio.\n2. Not all jalebis are shoes.\n3. Some buses are jalebis.\nConclusions:\nI. No jalebis are buses.\nII. All radios can be buses.\nIII. Every jalebi is a bus.\nWhich option is correct?",
        "options": ["Only II follows", "Only I and II follow", "None of them follows", "Only II and III follow"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 1, 0), ("somenot", 1, 2), ("some", 3, 1)],
                "mode": "verdict",
                "cs": [("no", 1, 3), ("p_all", 0, 3), ("all", 1, 3)],
                "vals": [((1,), ()), ((0, 1), ()), ((), ()), ((1, 2), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows; III does not follow on its own.",
        ],
        "solution": 'I (No jalebi is a bus): does not follow; the statements rule it out: "Some jalebis are buses" is certain.\nII (All radios being buses is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nIII (All jalebis are buses): does not follow; the statements allow some jalebis that are not buses, so it is not certain.\nSo: Only II follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": 'Takes I as following, but the statements rule it out: "Some jalebis are buses" is certain.',
        },
        "distractors": {
            1: 'Takes I as following, but the statements rule it out: "Some jalebis are buses" is certain.',
            2: "Misses that II follows.",
            3: "Takes III as following, but the statements allow some jalebis that are not buses, so it is not certain.",
        },
        "similar": ["m1", "m2"],
        "seconds": 90,
    },
    {
        "level": "hard",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. No judges are locks.\n2. Only a few judges are drivers.\n3. Only a few letters are drivers.\nConclusions:\nI. It is possible that all letters are drivers.\nII. Some locks are judges.\nIII. No lock is a judge.\nWhich option is correct?",
        "options": [
            "Only III follows",
            "Only II and III follow",
            "Only I and III follow",
            "Only III and either I or II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 1, 0), ("fewonly", 1, 3), ("fewonly", 2, 3)],
                "mode": "verdict",
                "cs": [("p_all", 2, 3), ("some", 0, 1), ("no", 0, 1)],
                "vals": [((2,), ()), ((1, 2), ()), ((0, 2), ()), ((2,), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; III follows.",
        ],
        "solution": 'I (All letters being drivers is a possibility): does not follow; the statements force "Some letters are not drivers", so it is not possible.\nII (Some locks are judges): does not follow; the statements rule it out: "No lock is a judge" is certain.\nIII (No lock is a judge): follows; it holds in every case that fits statement 1, so it is certain.\nSo: Only III follows.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": 'Takes II as following, but the statements rule it out: "No lock is a judge" is certain.',
        },
        "distractors": {
            1: 'Takes II as following, but the statements rule it out: "No lock is a judge" is certain.',
            2: 'Takes I as following, but the statements force "Some letters are not drivers", so it is not possible.',
            3: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "similar": ["h2", "h3"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. Only a few rocks are pilots.\n2. Only a few pilots are carrots.\n3. All stones are rocks.\nConclusions:\nI. No rock is a carrot.\nII. There are some rocks that are carrots.\nIII. All rocks can be stones.\nWhich option is correct?",
        "options": [
            "Only III and either I or II follow",
            "Only III follows",
            "Either I or II follows",
            "Either I or III follows",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("fewonly", 1, 0), ("fewonly", 0, 3), ("all", 2, 1)],
                "mode": "verdict",
                "cs": [("no", 1, 3), ("some", 1, 3), ("p_all", 1, 2)],
                "vals": [((2,), (0, 1)), ((2,), ()), ((), (0, 1)), ((), (0, 2))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; III follows; but look again at I and II together.",
        ],
        "solution": "I (No rock is a carrot): does not follow; the statements allow some rocks to be carrots, so it is not certain.\nII (Some rocks are carrots): does not follow; the statements allow rocks and carrots to have nothing in common, so it is not certain.\nIII (All rocks being stones is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nI and II talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Only III and either I or II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Misses that I and II form an either-or pair: in every case exactly one of them is true.",
            2: "Misses that III follows.",
            3: "Misses that III follows.",
        },
        "similar": ["h1", "h3"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. Only a few storms are raincoats.\n2. Each raincoat is a writer.\n3. No coaches are raincoats.\nConclusions:\nI. Some raincoats are not coaches.\nII. All writers being storms is a possibility.\nIII. There are some storms that are coaches.\nWhich option is correct?",
        "options": ["Only I and II follow", "All three follow", "Only II follows", "Only I follows"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("fewonly", 3, 0), ("all", 0, 2), ("no", 1, 0)],
                "mode": "verdict",
                "cs": [("somenot", 0, 1), ("p_all", 2, 3), ("some", 3, 1)],
                "vals": [((0, 1), ()), ((0, 1, 2), ()), ((1,), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows; III does not follow on its own.",
        ],
        "solution": "I (Some raincoats are not coaches): follows; it holds in every case that fits statement 3, so it is certain.\nII (All writers being storms is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nIII (Some storms are coaches): does not follow; the statements allow storms and coaches to have nothing in common, so it is not certain.\nSo: Only I and II follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "Takes III as following, but the statements allow storms and coaches to have nothing in common, so it is not certain.",
        },
        "distractors": {
            1: "Takes III as following, but the statements allow storms and coaches to have nothing in common, so it is not certain.",
            2: "Misses that I follows.",
            3: "Misses that II follows.",
        },
        "similar": ["h1", "h2"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. No shop is an actor.\n2. No shops are voters.\n3. Some actors are gates.\nConclusions:\nI. Each voter is an actor.\nII. Not all shops are gates.\nIII. All gates are voters.\nWhich option is correct?",
        "options": ["None of them follows", "Either I or III follows", "Only III follows", "Either I or II follows"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 1, 2), ("no", 1, 0), ("some", 2, 3)],
                "mode": "verdict",
                "cs": [("all", 0, 2), ("somenot", 1, 3), ("all", 3, 0)],
                "vals": [((), ()), ((), (0, 2)), ((2,), ()), ((), (0, 1))],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II does not follow on its own; III does not follow on its own.",
        ],
        "solution": "I (All voters are actors): does not follow; the statements allow some voters that are not actors, so it is not certain.\nII (Some shops are not gates): does not follow; the statements allow every one of the shops to be among the gates, so it is not certain.\nIII (All gates are voters): does not follow; the statements allow some gates that are not voters, so it is not certain.\nSo: None of them follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Pairs I and III as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "distractors": {
            1: "Pairs I and III as either-or, but they are not the only two possibilities (both can be false together, or both true).",
            2: "Takes III as following, but the statements allow some gates that are not voters, so it is not certain.",
            3: "Pairs I and II as either-or, but they are not the only two possibilities (both can be false together, or both true).",
        },
        "similar": ["h1", "h2"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Some students are not desks.\n2. No desk is a rangoli.\n3. Some rangolis are gems.\nConclusions:\nI. There are some rangolis that are students.\nII. Some gems being students is a possibility.\nIII. No rangoli is a student.\nWhich option is correct?",
        "options": [
            "Only II and either I or III follow",
            "Only II follows",
            "Either I or III follows",
            "Only I and II follow",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("somenot", 2, 0), ("no", 0, 3), ("some", 3, 1)],
                "mode": "verdict",
                "cs": [("some", 3, 2), ("p_some", 1, 2), ("no", 3, 2)],
                "vals": [((1,), (0, 2)), ((1,), ()), ((), (0, 2)), ((0, 1), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I does not follow on its own; II follows; III does not follow on its own; but look again at I and III together.",
        ],
        "solution": "I (Some rangolis are students): does not follow; the statements allow rangolis and students to have nothing in common, so it is not certain.\nII (Some gems being students is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nIII (No rangoli is a student): does not follow; the statements allow some rangolis to be students, so it is not certain.\nI and III talk about the same two groups, neither is certain, and in every case exactly one of them is true, so they form an either-or pair.\nSo: Only II and either I or III follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out. Either-or needs two non-certain conclusions about the same pair, one 'some/no' or 'all/some not', that cannot both be false.",
        "mistake": {
            "option": 1,
            "text": "Misses that I and III form an either-or pair: in every case exactly one of them is true.",
        },
        "distractors": {
            1: "Misses that I and III form an either-or pair: in every case exactly one of them is true.",
            2: "Misses that II follows.",
            3: "Takes I as following, but the statements allow rangolis and students to have nothing in common, so it is not certain; misses that I and III form an either-or pair: in every case exactly one of them is true.",
        },
        "similar": ["h1", "h2"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. All lakes are weavers.\n2. Some weavers are lawyers.\n3. Each door is a lake.\nConclusions:\nI. Some lawyers being doors is a possibility.\nII. Some weavers are not doors.\nIII. Every weaver is a lawyer.\nWhich option is correct?",
        "options": ["Only I follows", "None of them follows", "Only I and II follow", "Only I and III follow"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 0, 1), ("some", 1, 2), ("all", 3, 0)],
                "mode": "verdict",
                "cs": [("p_some", 2, 3), ("somenot", 1, 3), ("all", 1, 2)],
                "vals": [((0,), ()), ((), ()), ((0, 1), ()), ((0, 2), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own; III does not follow on its own.",
        ],
        "solution": "I (Some lawyers being doors is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nII (Some weavers are not doors): does not follow; the statements allow every one of the weavers to be among the doors, so it is not certain.\nIII (All weavers are lawyers): does not follow; the statements allow some weavers that are not lawyers, so it is not certain.\nSo: Only I follows.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {"option": 1, "text": "Misses that I follows."},
        "distractors": {
            1: "Misses that I follows.",
            2: "Takes II as following, but the statements allow every one of the weavers to be among the doors, so it is not certain.",
            3: "Takes III as following, but the statements allow some weavers that are not lawyers, so it is not certain.",
        },
        "similar": ["h1", "h2"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. No piano is a banker.\n2. Every sand is a banker.\n3. Some singers are bankers.\nConclusions:\nI. All bankers being singers is a possibility.\nII. All bankers can be pianos.\nIII. Not a single sand is a piano.\nWhich option is correct?",
        "options": ["Only I and III follow", "All three follow", "Only III follows", "Only I follows"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 1, 2), ("all", 3, 2), ("some", 0, 2)],
                "mode": "verdict",
                "cs": [("p_all", 2, 0), ("p_all", 2, 1), ("no", 3, 1)],
                "vals": [((0, 2), ()), ((0, 1, 2), ()), ((2,), ()), ((0,), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II does not follow on its own; III follows.",
        ],
        "solution": 'I (All bankers being singers is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nII (All bankers being pianos is a possibility): does not follow; the statements force "No banker is a piano", so it is not possible.\nIII (No sand is a piano): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nSo: Only I and III follow.',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": 'Takes II as following, but the statements force "No banker is a piano", so it is not possible.',
        },
        "distractors": {
            1: 'Takes II as following, but the statements force "No banker is a piano", so it is not possible.',
            2: "Misses that I follows.",
            3: "Misses that III follows.",
        },
        "similar": ["h1", "h2"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. No road is a parrot.\n2. All keys are roads.\n3. Some parrots are bangles.\nConclusions:\nI. Some bangles are not keys.\nII. Not all keys are parrots.\nIII. All roads being keys is a possibility.\nWhich option is correct?",
        "options": ["All three follow", "Only I and III follow", "Only I and II follow", "Only II and III follow"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 2, 1), ("all", 3, 2), ("some", 1, 0)],
                "mode": "verdict",
                "cs": [("somenot", 0, 3), ("somenot", 3, 1), ("p_all", 2, 3)],
                "vals": [((0, 1, 2), ()), ((0, 2), ()), ((0, 1), ()), ((1, 2), ())],
            }
        ),
        "hints": [
            "Draw one circle per group and start with the most restrictive statements ('All' and 'No').",
            "Test I: can you draw a picture that fits every statement but breaks it? Do the same for the others.",
            "I follows; II follows; III follows.",
        ],
        "solution": "I (Some bangles are not keys): follows; it holds in every case that fits statements 1 and 2 and 3, so it is certain.\nII (Some keys are not parrots): follows; it holds in every case that fits statements 1 and 2, so it is certain.\nIII (All roads being keys is a possibility): follows; nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nSo: All three follow.",
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {"option": 1, "text": "Misses that II follows."},
        "distractors": {1: "Misses that II follows.", 2: "Misses that III follows.", 3: "Misses that I follows."},
        "similar": ["h1", "h2"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Treat the statements as facts. Which conclusions can be drawn from them?\nStatements:\n1. Some tables are mangoes.\n2. Every deer is a mango.\n3. There are some markers that are deer.\nConclusion: All markers are mangoes.\nWhich statement, added to the ones above, makes the conclusion follow?",
        "options": [
            "All markers are deer.",
            "Some tables are markers.",
            "All tables are mangoes.",
            "All tables are markers.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 0, 2), ("all", 1, 2), ("some", 3, 1)],
                "mode": "add",
                "c": ("all", 3, 2),
                "vals": [("all", 3, 1), ("some", 0, 3), ("all", 0, 2), ("all", 0, 3)],
            }
        ),
        "hints": [
            "Find which two groups the conclusion links, and which group could connect them.",
            "The added statement must close the gap that currently lets the conclusion fail.",
            "Try each option and look for a picture that still breaks the conclusion.",
        ],
        "solution": 'As it stands, the conclusion does not follow: the statements allow some markers that are not mangoes.\nAdding "All markers are deer": every case that fits all the statements now has "All markers are mangoes", so it follows.\n"Some tables are markers": not enough; the statements allow some markers that are not mangoes still.\n"All tables are mangoes": not enough; the statements allow some markers that are not mangoes still.\n"All tables are markers": not enough; the statements allow some markers that are not mangoes still.',
        "shortcut": "Work backwards: the missing link must join the two terms of the conclusion through a term already in the statements. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Even with "Some tables are markers" added, the statements allow some markers that are not mangoes.',
        },
        "distractors": {
            1: 'Even with "Some tables are markers" added, the statements allow some markers that are not mangoes.',
            2: 'Even with "All tables are mangoes" added, the statements allow some markers that are not mangoes.',
            3: 'Even with "All tables are markers" added, the statements allow some markers that are not mangoes.',
        },
        "similar": ["h10", "h11"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. All calendars are biscuits.\n2. Each biscuit is a ruler.\nConclusion: Some rulers are rings.\nWhich statement, added to the ones above, makes the conclusion follow?",
        "options": [
            "Some biscuits are rings.",
            "Some rulers are biscuits.",
            "Some rings are not calendars.",
            "Some rulers are calendars.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 2, 0), ("all", 0, 1)],
                "mode": "add",
                "c": ("some", 1, 3),
                "vals": [("some", 0, 3), ("some", 1, 0), ("somenot", 3, 2), ("some", 1, 2)],
            }
        ),
        "hints": [
            "Find which two groups the conclusion links, and which group could connect them.",
            "The added statement must close the gap that currently lets the conclusion fail.",
            "Try each option and look for a picture that still breaks the conclusion.",
        ],
        "solution": 'As it stands, the conclusion does not follow: the statements allow rulers and rings to have nothing in common.\nAdding "Some biscuits are rings": every case that fits all the statements now has "Some rulers are rings", so it follows.\n"Some rulers are biscuits": not enough; the statements allow rulers and rings to have nothing in common still.\n"Some rings are not calendars": not enough; the statements allow rulers and rings to have nothing in common still.\n"Some rulers are calendars": not enough; the statements allow rulers and rings to have nothing in common still.',
        "shortcut": "Work backwards: the missing link must join the two terms of the conclusion through a term already in the statements. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Even with "Some rulers are biscuits" added, the statements allow rulers and rings to have nothing in common.',
        },
        "distractors": {
            1: 'Even with "Some rulers are biscuits" added, the statements allow rulers and rings to have nothing in common.',
            2: 'Even with "Some rings are not calendars" added, the statements allow rulers and rings to have nothing in common.',
            3: 'Even with "Some rulers are calendars" added, the statements allow rulers and rings to have nothing in common.',
        },
        "similar": ["h9", "h11"],
        "seconds": 120,
    },
    {
        "level": "hard",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. All clocks are engineers.\n2. All engineers are horses.\n3. All editors are engineers.\nConclusion: All engineers are editors.\nWhich statement, added to the ones above, makes the conclusion follow?",
        "options": [
            "All horses are editors.",
            "Some horses are not editors.",
            "All engineers are clocks.",
            "No clock is an editor.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 3, 1), ("all", 1, 2), ("all", 0, 1)],
                "mode": "add",
                "c": ("all", 1, 0),
                "vals": [("all", 2, 0), ("somenot", 2, 0), ("all", 1, 3), ("no", 3, 0)],
            }
        ),
        "hints": [
            "Find which two groups the conclusion links, and which group could connect them.",
            "The added statement must close the gap that currently lets the conclusion fail.",
            "Try each option and look for a picture that still breaks the conclusion.",
        ],
        "solution": 'As it stands, the conclusion does not follow: the statements allow some engineers that are not editors.\nAdding "All horses are editors": every case that fits all the statements now has "All engineers are editors", so it follows.\n"Some horses are not editors": not enough; the statements allow some engineers that are not editors still.\n"All engineers are clocks": not enough; the statements allow some engineers that are not editors still.\n"No clock is an editor": not enough; the statements allow some engineers that are not editors still.',
        "shortcut": "Work backwards: the missing link must join the two terms of the conclusion through a term already in the statements. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Even with "Some horses are not editors" added, the statements allow some engineers that are not editors.',
        },
        "distractors": {
            1: 'Even with "Some horses are not editors" added, the statements allow some engineers that are not editors.',
            2: 'Even with "All engineers are clocks" added, the statements allow some engineers that are not editors.',
            3: 'Even with "No clock is an editor" added, the statements allow some engineers that are not editors.',
        },
        "similar": ["h9", "h10"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. There are some buttons that are markets.\n2. No nurses are buttons.\nConclusion: No market is a nurse.\nWhich statement, added to the ones above, makes the conclusion follow?",
        "options": [
            "All markets are buttons.",
            "All markets are snakes.",
            "Some markets are not buttons.",
            "Some markets are snakes.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 3, 2), ("no", 1, 3)],
                "mode": "add",
                "c": ("no", 2, 1),
                "vals": [("all", 2, 3), ("all", 2, 0), ("somenot", 2, 3), ("some", 2, 0)],
            }
        ),
        "hints": [
            "Find which two groups the conclusion links, and which group could connect them.",
            "The added statement must close the gap that currently lets the conclusion fail.",
            "Try each option and look for a picture that still breaks the conclusion.",
        ],
        "solution": 'As it stands, the conclusion does not follow: the statements allow some markets to be nurses.\nAdding "All markets are buttons": every case that fits all the statements now has "No market is a nurse", so it follows.\n"All markets are snakes": not enough; the statements allow some markets to be nurses still.\n"Some markets are not buttons": not enough; the statements allow some markets to be nurses still.\n"Some markets are snakes": not enough; the statements allow some markets to be nurses still.',
        "shortcut": "Work backwards: the missing link must join the two terms of the conclusion through a term already in the statements. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": 'Even with "All markets are snakes" added, the statements allow some markets to be nurses.',
        },
        "distractors": {
            1: 'Even with "All markets are snakes" added, the statements allow some markets to be nurses.',
            2: 'Even with "Some markets are not buttons" added, the statements allow some markets to be nurses.',
            3: 'Even with "Some markets are snakes" added, the statements allow some markets to be nurses.',
        },
        "similar": ["h9", "h10"],
        "seconds": 120,
    },
    {
        "level": "hard",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Some chairs are scooters.\n2. At least some umbrellas are chairs.\n3. All scooters are pearls.\n4. Some chairs are not umbrellas.\nConclusion: Some pearls are chairs.\nWhich two statements together are enough for the conclusion?",
        "options": ["Statements 1 and 3", "Statements 2 and 3", "Statements 2 and 4", "Statements 3 and 4"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 1, 3), ("some", 0, 1), ("all", 3, 2), ("somenot", 1, 0)],
                "mode": "pair",
                "c": ("some", 2, 1),
                "vals": [(0, 2), (1, 2), (1, 3), (2, 3)],
            }
        ),
        "hints": [
            "The two statements must share a term, and between them cover both groups in the conclusion.",
            "Rule out pairs that do not mention both groups of the conclusion.",
            "Of the remaining pairs, check which combination is forced by the rule card.",
        ],
        "solution": 'Statements 1 and 3 together force "Some pearls are chairs": it holds in every case that fits those two.\nStatements 2 and 3: the statements allow pearls and chairs to have nothing in common, so they are not enough.\nStatements 2 and 4: the statements allow pearls and chairs to have nothing in common, so they are not enough.\nStatements 3 and 4: the statements allow pearls and chairs to have nothing in common, so they are not enough.',
        "shortcut": "Look only for the two statements that share a middle term and connect the two ends of the conclusion. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "With only statements 2 and 3, the statements allow pearls and chairs to have nothing in common.",
        },
        "distractors": {
            1: "With only statements 2 and 3, the statements allow pearls and chairs to have nothing in common.",
            2: "With only statements 2 and 4, the statements allow pearls and chairs to have nothing in common.",
            3: "With only statements 3 and 4, the statements allow pearls and chairs to have nothing in common.",
        },
        "similar": ["h14", "h15"],
        "seconds": 140,
    },
    {
        "level": "hard",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. Some auditors are not pens.\n2. All auditors are stamps.\n3. Some pens are cameras.\n4. Some cameras are not pens.\nConclusion: Some stamps are not pens.\nWhich two statements together are enough for the conclusion?",
        "options": ["Statements 1 and 2", "Statements 2 and 4", "Statements 1 and 3", "Statements 2 and 3"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("somenot", 2, 0), ("all", 2, 1), ("some", 0, 3), ("somenot", 3, 0)],
                "mode": "pair",
                "c": ("somenot", 1, 0),
                "vals": [(0, 1), (1, 3), (0, 2), (1, 2)],
            }
        ),
        "hints": [
            "The two statements must share a term, and between them cover both groups in the conclusion.",
            "Rule out pairs that do not mention both groups of the conclusion.",
            "Of the remaining pairs, check which combination is forced by the rule card.",
        ],
        "solution": 'Statements 1 and 2 together force "Some stamps are not pens": it holds in every case that fits those two.\nStatements 2 and 4: the statements allow every one of the stamps to be among the pens, so they are not enough.\nStatements 1 and 3: the statements allow every one of the stamps to be among the pens, so they are not enough.\nStatements 2 and 3: the statements allow every one of the stamps to be among the pens, so they are not enough.',
        "shortcut": "Look only for the two statements that share a middle term and connect the two ends of the conclusion. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "With only statements 2 and 4, the statements allow every one of the stamps to be among the pens.",
        },
        "distractors": {
            1: "With only statements 2 and 4, the statements allow every one of the stamps to be among the pens.",
            2: "With only statements 1 and 3, the statements allow every one of the stamps to be among the pens.",
            3: "With only statements 2 and 3, the statements allow every one of the stamps to be among the pens.",
        },
        "similar": ["h13", "h15"],
        "seconds": 140,
    },
    {
        "level": "hard",
        "text": "Given the statements, which of the conclusions follow?\nStatements:\n1. Not all towers are cities.\n2. At least some cities are schools.\n3. Some cities are erasers.\n4. Not a single city is a tower.\nConclusion: Some erasers are not towers.\nWhich two statements together are enough for the conclusion?",
        "options": ["Statements 3 and 4", "Statements 1 and 4", "Statements 1 and 2", "Statements 2 and 3"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("somenot", 2, 3), ("some", 3, 0), ("some", 3, 1), ("no", 3, 2)],
                "mode": "pair",
                "c": ("somenot", 1, 2),
                "vals": [(2, 3), (0, 3), (0, 1), (1, 2)],
            }
        ),
        "hints": [
            "The two statements must share a term, and between them cover both groups in the conclusion.",
            "Rule out pairs that do not mention both groups of the conclusion.",
            "Of the remaining pairs, check which combination is forced by the rule card.",
        ],
        "solution": 'Statements 3 and 4 together force "Some erasers are not towers": it holds in every case that fits those two.\nStatements 1 and 4: the statements allow every one of the erasers to be among the towers, so they are not enough.\nStatements 1 and 2: the statements allow every one of the erasers to be among the towers, so they are not enough.\nStatements 2 and 3: the statements allow every one of the erasers to be among the towers, so they are not enough.',
        "shortcut": "Look only for the two statements that share a middle term and connect the two ends of the conclusion. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "With only statements 1 and 4, the statements allow every one of the erasers to be among the towers.",
        },
        "distractors": {
            1: "With only statements 1 and 4, the statements allow every one of the erasers to be among the towers.",
            2: "With only statements 1 and 2, the statements allow every one of the erasers to be among the towers.",
            3: "With only statements 2 and 3, the statements allow every one of the erasers to be among the towers.",
        },
        "similar": ["h13", "h14"],
        "seconds": 140,
    },
    {
        "level": "hard",
        "text": "Consider the statements as true and judge the conclusions.\nStatements:\n1. All sitars are sailors.\n2. Every sailor is a tree.\n3. Some gloves are not sailors.\n4. Some gloves are sitars.\nConclusion: All sitars are trees.\nWhich two statements together are enough for the conclusion?",
        "options": ["Statements 1 and 2", "Statements 2 and 3", "Statements 2 and 4", "Statements 1 and 3"],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("all", 1, 3), ("all", 3, 0), ("somenot", 2, 3), ("some", 2, 1)],
                "mode": "pair",
                "c": ("all", 1, 0),
                "vals": [(0, 1), (1, 2), (1, 3), (0, 2)],
            }
        ),
        "hints": [
            "The two statements must share a term, and between them cover both groups in the conclusion.",
            "Rule out pairs that do not mention both groups of the conclusion.",
            "Of the remaining pairs, check which combination is forced by the rule card.",
        ],
        "solution": 'Statements 1 and 2 together force "All sitars are trees": it holds in every case that fits those two.\nStatements 2 and 3: the statements allow some sitars that are not trees, so they are not enough.\nStatements 2 and 4: the statements allow some sitars that are not trees, so they are not enough.\nStatements 1 and 3: the statements allow some sitars that are not trees, so they are not enough.',
        "shortcut": "Look only for the two statements that share a middle term and connect the two ends of the conclusion. Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'.",
        "mistake": {
            "option": 1,
            "text": "With only statements 2 and 3, the statements allow some sitars that are not trees.",
        },
        "distractors": {
            1: "With only statements 2 and 3, the statements allow some sitars that are not trees.",
            2: "With only statements 2 and 4, the statements allow some sitars that are not trees.",
            3: "With only statements 1 and 3, the statements allow some sitars that are not trees.",
        },
        "similar": ["h13", "h14"],
        "seconds": 140,
    },
    {
        "level": "hard",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Not a single file is a potato.\n2. Not all potatoes are whistles.\n3. Only a few whistles are rickshaws.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "No rickshaw is a whistle.",
            "Some whistles being potatoes is a possibility.",
            "All rickshaws being potatoes is a possibility.",
            "Some whistles being files is a possibility.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("no", 0, 2), ("somenot", 2, 3), ("fewonly", 3, 1)],
                "mode": "whichnot",
                "vals": [("no", 1, 3), ("p_some", 3, 2), ("p_all", 1, 2), ("p_some", 3, 0)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"No rickshaw is a whistle" does not follow: the statements rule it out: "Some rickshaws are whistles" is certain.\n"Some whistles being potatoes is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"All rickshaws being potatoes is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"Some whistles being files is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nSo the answer is "No rickshaw is a whistle".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "distractors": {
            1: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            2: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            3: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "similar": ["h18", "h19"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Only a few leaves are buckets.\n2. No bucket is a coin.\n3. Only a few rivers are buckets.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "No river is a coin.",
            "Some coins being rivers is a possibility.",
            "Some coins are not buckets.",
            "All coins being leaves is a possibility.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("fewonly", 1, 2), ("no", 2, 0), ("fewonly", 3, 2)],
                "mode": "whichnot",
                "vals": [("no", 3, 0), ("p_some", 0, 3), ("somenot", 0, 2), ("p_all", 0, 1)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"No river is a coin" does not follow: the statements allow some rivers to be coins, so it is not certain.\n"Some coins being rivers is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"Some coins are not buckets": this one does follow: it holds in every case that fits statement 2, so it is certain.\n"All coins being leaves is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nSo the answer is "No river is a coin".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "distractors": {
            1: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            2: "This one does follow: it holds in every case that fits statement 2, so it is certain.",
            3: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "similar": ["h17", "h19"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Read the statements and decide which of the conclusions logically follow. Take the statements as true, even if they seem odd.\nStatements:\n1. Only a few folders are diyas.\n2. Only a few laddoos are folders.\n3. Only a few laddoos are tigers.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "No tiger is a folder.",
            "Some folders being tigers is a possibility.",
            "All folders being laddoos is a possibility.",
            "All diyas being folders is a possibility.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("fewonly", 2, 3), ("fewonly", 0, 2), ("fewonly", 0, 1)],
                "mode": "whichnot",
                "vals": [("no", 1, 2), ("p_some", 2, 1), ("p_all", 2, 0), ("p_all", 3, 2)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"No tiger is a folder" does not follow: the statements allow some tigers to be folders, so it is not certain.\n"Some folders being tigers is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"All folders being laddoos is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"All diyas being folders is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\nSo the answer is "No tiger is a folder".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "distractors": {
            1: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            2: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            3: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "similar": ["h17", "h18"],
        "seconds": 130,
    },
    {
        "level": "hard",
        "text": "Assume every statement below is true, however strange it sounds, and decide which conclusions must follow.\nStatements:\n1. There are some islands that are books.\n2. Some islands are ships.\n3. No books are tablas.\nWhich of the following conclusions does NOT follow?",
        "options": [
            "No ship is an island.",
            "Some islands being tablas is a possibility.",
            "Some tablas are not books.",
            "Some ships are islands.",
        ],
        "answer": 0,
        "solve": S(
            {
                "k": 4,
                "st": [("some", 2, 1), ("some", 2, 3), ("no", 1, 0)],
                "mode": "whichnot",
                "vals": [("no", 3, 2), ("p_some", 2, 0), ("somenot", 0, 1), ("some", 3, 2)],
            }
        ),
        "hints": [
            "Draw the smallest picture the statements allow, then try to break each option.",
            "An option that you can break with one valid picture does not follow.",
            "Three options survive every picture; find the one that can be broken.",
        ],
        "solution": '"No ship is an island" does not follow: the statements rule it out: "Some ships are islands" is certain.\n"Some islands being tablas is a possibility": this one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.\n"Some tablas are not books": this one does follow: it holds in every case that fits statement 3, so it is certain.\n"Some ships are islands": this one does follow: it holds in every case that fits statement 2, so it is certain.\nSo the answer is "No ship is an island".',
        "shortcut": "Rule card: All+All gives All; All+No gives No; Some+All gives Some; Some+No gives Some-not (from the 'some' side); two 'some' statements, or 'some not' with anything, give nothing definite between the ends. 'Some A are B' can be turned round to 'Some B are A'; 'All A are B' only to 'Some B are A'. A possibility follows unless the statements rule it out.",
        "mistake": {
            "option": 1,
            "text": "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
        },
        "distractors": {
            1: "This one does follow: nothing in the statements rules it out, and it is not already certain, so the possibility holds.",
            2: "This one does follow: it holds in every case that fits statement 3, so it is certain.",
            3: "This one does follow: it holds in every case that fits statement 2, so it is certain.",
        },
        "similar": ["h17", "h18"],
        "seconds": 130,
    },
]
