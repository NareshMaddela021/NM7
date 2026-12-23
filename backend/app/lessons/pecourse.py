"""Prompt engineering course mode: the Prompt engineering course's practice items and assignments, the same API as
the Python course's (app/lessons/pycourse.py; app/lessons/dsacourse.py documents the API and the records), under
/api/me/pecourse.

  - No quick check and no Chapter 0: nothing is skipped (GET /start answers {check: null, skips: []}, POST
    /start/check is 404). No grand assignments (exams.NO_GRAND lists every chapter).
  - A prompt challenge (Chapters 1 to 6 and 8 to 10, "type": "prompt", lang "prompt"): the browser scores the
    student's prompt, but its `passed` is never trusted. The body carries the prompt text (at most 4,000 characters)
    and the browser's token count; the server scores the prompt again with app/prompt_challenges/match.py against the
    question's must-haves and refTokens (pecourse_keys.json), never taking a token count below match.min_tokens (as
    app/prompt_challenges/router.py does), and passed = score >= 90. No AI is ever called.
  - A Python problem (Chapter 7, "type": "program", lang "python"): run in the student's browser (Pyodide, with a
    stub ask_ai() that returns canned answers), the browser's result as in the Python course.
"""

from typing import Any

from app.core.errors import ApiError
from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn
from app.prompt_challenges import match as X

__all__ = ["CheckIn", "ResultIn"]

COURSE = "pe"
RUN_LANGS = ("prompt", "python")
QUICK_CHECK = None  # no quick check
SKIP_CHAPTER = None  # nothing to skip


def prompt_score(q: dict[str, Any], prompt: str, tokens: int) -> dict[str, Any]:
    """The server's score of a prompt for a prompt question ({score, checklist, tokenPoints, met, tokens, passed}): the
    token count is never below the least the prompt can be."""
    text = (prompt or "").strip()
    n = max(int(tokens or 0), X.min_tokens(text))
    s = X.score({"mustHaves": q.get("mustHaves") or [], "refTokens": q.get("refTokens") or 0}, text, n)
    return {**s, "tokens": n, "passed": bool(text) and s["score"] >= X.PASS}


def mark(q: dict[str, Any], body: ResultIn) -> tuple[bool, dict[str, Any]]:
    """A result of this course: a prompt question is scored here, a Python one keeps the browser's result. The
    language must be the question's own (prompt for a prompt question, python for a program)."""
    want = "prompt" if q.get("type") == "prompt" else "python"
    if body.lang != want:
        what = "prompt" if want == "prompt" else "Python program"
        raise ApiError(409, "runs_later", f"This question takes a {what}.")
    if want == "python":
        return body.passed, {}
    s = prompt_score(q, body.prompt or "", body.tokens or 0)
    return s["passed"], {"score": s}


COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, SKIP_CHAPTER, "This course takes prompts, and Python in Chapter 7.", mark)
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
