"""nm7 Practice, Prompt challenges: the score of a prompt, worked out again on the server (no AI is ever called).

A line-by-line copy of frontend/src/lib/promptChallenges/scoring.js (the formula and the matching rules are written
there); tests/test_prompt_challenges.py runs both on the same cases and every challenge's reference prompt.

Tokens: the browser counts them with a real tokenizer (gpt-tokenizer, cl100k_base encoding). The server cannot run
that tokenizer, so it never takes a count below `min_tokens`: a lower bound of the same encoding (each run of letters
is at least one token, each run of digits at least one token per 3 digits), so a count sent lower than the prompt can
possibly be is raised to it.
"""

import math
import re
import unicodedata
from typing import Any

MUST_HAVES = 5
PER_MUST_HAVE = 15
CHECKLIST_MAX = MUST_HAVES * PER_MUST_HAVE
TOKENS_MAX = 25
PASS = 90
WINDOW_EXTRA = 3

NUMBERS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
           "nine": "9", "ten": "10"}  # fmt: skip

_ISE = re.compile(r"is(e|ed|es|ing|ation|ations)$")
_ES = re.compile(r"(sses|xes|ches|shes|zes)$")
_S_KEEP = re.compile(r"(ss|us|is)$")
_MARKS = re.compile("[̀-ͯ]")
_NOT_WORD = re.compile(r"[^a-z0-9]+")


def stem(word: str) -> str:
    w = word
    if len(w) <= 3 or w.isdigit():
        return w
    w = _ISE.sub(r"iz\1", w)
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 4 and w.endswith("ied"):
        w = w[:-3] + "y"
    elif w.endswith("ing") and len(w) - 3 >= 3:
        w = w[:-3]
    elif w.endswith("ed") and not w.endswith("eed") and len(w) - 2 >= 3:
        w = w[:-2]
    elif _ES.search(w):
        w = w[:-2]
    elif w.endswith("ly") and len(w) - 2 >= 4:
        w = w[:-2]
    elif w.endswith("s") and not _S_KEEP.search(w):
        w = w[:-1]
    if len(w) >= 4 and w[-1] == w[-2] and not w[-1].isdigit():
        w = w[:-1]
    if len(w) >= 4 and w.endswith("e"):
        w = w[:-1]
    return w


def words(text: str | None) -> list[str]:
    s = _MARKS.sub("", unicodedata.normalize("NFKD", text or "")).lower()
    return [stem(NUMBERS.get(w, w)) for w in _NOT_WORD.sub(" ", s).split()]


def has_phrase(stems: list[str], phrase: str) -> bool:
    want = words(phrase)
    if not want:
        return False
    if len(want) == 1:
        return want[0] in stems
    span = len(want) + WINDOW_EXTRA
    for s, w in enumerate(stems):
        if w not in want:
            continue
        win = stems[s : s + span]
        if all(x in win for x in want):
            return True
    return False


def meets(stems: list[str], must_have: dict[str, Any]) -> bool:
    groups = must_have.get("concepts") or []
    return bool(groups) and all(any(has_phrase(stems, syn) for syn in g) for g in groups)


def half(x: float) -> int:
    return math.floor(x + 0.5)


def token_points(tokens: int, ref_tokens: int, met: int) -> int:
    t = int(tokens or 0)
    if t <= 0 or met <= 0:
        return 0
    ratio = min(1.0, (int(ref_tokens or 0) or 1) / t)
    return half(TOKENS_MAX * ratio * (met / MUST_HAVES))


def score(challenge: dict[str, Any], prompt: str, tokens: int) -> dict[str, Any]:
    stems = words(prompt)
    met = [m["id"] for m in challenge.get("mustHaves") or [] if meets(stems, m)]
    checklist = len(met) * PER_MUST_HAVE
    tp = token_points(tokens, challenge.get("refTokens") or 0, len(met))
    return {"score": checklist + tp, "checklist": checklist, "tokenPoints": tp, "met": met}


_LETTERS = re.compile(r"[^\W\d_]+")
_DIGITS = re.compile(r"\d+")


def min_tokens(text: str) -> int:
    """The fewest tokens the prompt can be in the cl100k_base encoding (its pre-tokenizer never joins two runs of
    letters, and splits digits into groups of at most 3)."""
    return len(_LETTERS.findall(text or "")) + sum(math.ceil(len(d) / 3) for d in _DIGITS.findall(text or ""))
