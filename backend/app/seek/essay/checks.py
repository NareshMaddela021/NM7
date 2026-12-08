"""Written English, the rules with no database or network: the basic checks (word count, paragraphs, bullets, very
long sentences, and a basic score out of 10), the strict check of the AI's feedback, and the mock-test marks.

The basic checks are what a person always gets: with AI feedback, when the AI is unavailable or the key is missing, and
when today's AI checks are used up. The basic score (used for a mock test's essay when no AI score is there yet) is:
  words (4): 200-300 -> 4, 150-199 or 301-350 -> 3, 100-149 or 351-450 -> 2, any other -> 1
  paragraphs (3): 3 or more -> 3, 2 -> 2, 1 -> 1, less 1 when the essay uses bullets (never below 0)
  long sentences over 35 words (3): none -> 3, one -> 2, two -> 1, more -> 0
An empty essay scores 0.

The AI's reply is checked strictly here (`validate`): exactly the expected keys and types (pydantic, strict, no extra
keys), every score a whole number 0-10, 3 tips, one sample paragraph of a sensible length. Each mistake must quote text
that really is in the essay (spaces and line breaks aside) with a different correction; the others are dropped, and at
most 10 are kept. Anything else raises Unusable, so the caller tries the stronger model once and then falls back to
the basic checks.
"""

import math
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from app.core.claude import Unusable

MINUTES = 20  # the practice editor's timer, and the mock tests' essay sections
TARGET = (200, 300)  # words
AI_MIN_WORDS = 50  # shorter essays get the basic checks only (an AI check would say little and use a daily check)
MAX_CHARS = 6000  # about 1,000 words: far over the target, so nothing real is cut
LONG_SENTENCE = 35  # words
MAX_MISTAKES = 10
TIPS = 3
SCORES = ("structure", "grammar", "vocabulary", "relevance", "overall")
MAX_TEXT = 300  # a mistake's quote or correction, a tip
SAMPLE_CHARS = (40, 1500)

_WORD = re.compile(r"[A-Za-z0-9À-￿]+(?:['’.-][A-Za-z0-9À-￿]+)*")
_BULLET = re.compile(r"^\s*(?:[-*•●▪>]|\d{1,2}[.)])\s+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")


def clip(text: str) -> str:
    """The essay as stored: Windows line ends made plain, at most MAX_CHARS."""
    return str(text or "").replace("\r\n", "\n").replace("\r", "\n")[:MAX_CHARS]


def words(text: str) -> int:
    return len(_WORD.findall(text or ""))


def paragraphs(text: str) -> list[str]:
    """Paragraphs: the blocks of text between line breaks (a blank line or a single one), bullet lines included."""
    return [p.strip() for p in re.split(r"\n+", text or "") if p.strip()]


def bullets(text: str) -> int:
    return sum(1 for line in (text or "").split("\n") if _BULLET.match(line))


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_END.split(text or "") if s.strip()]


def long_sentences(text: str) -> list[str]:
    """The sentences over LONG_SENTENCE words, each as its first eight words (so the person can find it)."""
    out = []
    for s in sentences(text):
        w = _WORD.findall(s)
        if len(w) > LONG_SENTENCE:
            out.append(" ".join(w[:8]))
    return out


def basic_score(n_words: int, n_paras: int, n_bullets: int, n_long: int) -> int:
    if n_words == 0:
        return 0
    lo, hi = TARGET
    if lo <= n_words <= hi:
        w = 4
    elif 150 <= n_words < lo or hi < n_words <= 350:
        w = 3
    elif 100 <= n_words < 150 or 350 < n_words <= 450:
        w = 2
    else:
        w = 1
    p = max(0, min(3, n_paras) - (1 if n_bullets else 0))
    s = max(0, 3 - n_long)
    return w + p + s


def basic(text: str) -> dict[str, Any]:
    """The basic checks of an essay: counts, the long sentences, short notes and a score out of 10."""
    t = clip(text)
    n_words = words(t)
    n_paras = len(paragraphs(t))
    n_bullets = bullets(t)
    long = long_sentences(t)
    lo, hi = TARGET
    notes = []
    if n_words < lo:
        notes.append(f"Aim for {lo} to {hi} words; this essay has {n_words}.")
    elif n_words > hi:
        notes.append(f"Aim for {lo} to {hi} words; this essay has {n_words}. Cut what repeats.")
    if n_paras < 3:
        notes.append("Write at least three paragraphs: an opening, the body and a conclusion.")
    if n_bullets:
        notes.append("Write in full sentences and paragraphs; avoid bullet points in an essay.")
    if long:
        notes.append(f"Split very long sentences (over {LONG_SENTENCE} words) into shorter ones.")
    return {
        "words": n_words,
        "paragraphs": n_paras,
        "bullets": n_bullets,
        "longSentences": long[:5],
        "score": basic_score(n_words, n_paras, n_bullets, len(long)),
        "notes": notes,
    }


def marks(score10: int | float | None, section_marks: int) -> int:
    """A score out of 10 scaled to the section's marks, rounded half up (7/10 of 10 marks = 7; 7/10 of 15 = 11)."""
    if score10 is None:
        return 0
    v = max(0.0, min(10.0, float(score10)))
    return min(section_marks, math.floor(v * section_marks / 10 + 0.5))


# ---------- the AI's reply ----------


class _Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class MistakeIn(_Strict):
    text: str
    correction: str


class ReplyIn(_Strict):
    structure: int
    grammar: int
    vocabulary: int
    relevance: int
    overall: int
    mistakes: list[MistakeIn]
    tips: list[str]
    sample: str


def _flat(s: str) -> str:
    return " ".join(s.split())


def validate(raw: Any, essay: str) -> dict[str, Any]:
    """The AI's parsed reply -> the stored feedback, or Unusable (see the module doc). `dropped` counts the mistakes
    left out because their text is not in the essay (or the correction is the same)."""
    try:
        r = ReplyIn.model_validate(raw)
    except ValidationError as e:
        raise Unusable("invalid") from e
    scores = {k: getattr(r, k) for k in SCORES}
    if any(not (0 <= v <= 10) for v in scores.values()):
        raise Unusable("out_of_range")
    tips = [" ".join(t.split()) for t in r.tips if t.strip()]
    if len(tips) < TIPS or any(len(t) > MAX_TEXT for t in tips[:TIPS]):
        raise Unusable("tips")
    sample = r.sample.strip()
    if not (SAMPLE_CHARS[0] <= len(sample) <= SAMPLE_CHARS[1]):
        raise Unusable("sample")
    flat = _flat(essay)
    kept: list[dict[str, str]] = []
    seen: set[str] = set()
    dropped = 0
    for m in r.mistakes:
        quote, fix = _flat(m.text), _flat(m.correction)
        ok = quote and fix and quote != fix and len(quote) <= MAX_TEXT and len(fix) <= MAX_TEXT and quote in flat
        if not ok:
            dropped += 1
            continue
        if quote in seen:
            continue
        seen.add(quote)
        kept.append({"text": quote, "correction": fix})
    return {
        "scores": scores,
        "mistakes": kept[:MAX_MISTAKES],
        "tips": tips[:TIPS],
        "sample": sample,
        "dropped": dropped,
    }
