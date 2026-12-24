"""AI product management course mode: the AI product management course's practice tasks and assignments, the same API
as the Prompt engineering course's (app/lessons/pecourse.py; app/lessons/dsacourse.py documents the API and the
records), under /api/me/pmcourse.

  - No quick check and no Chapter 0: nothing is skipped (GET /start answers {check: null, skips: []}, POST
    /start/check is 404). No grand assignments (exams.NO_GRAND lists every chapter). No code anywhere.
  - Every question is "type": "prompt", lang "prompt": a prompt or a short written PM task ("answerKind": "prompt" or
    "written"; only the browser's wording differs). The browser scores the answer, but its `passed` is never trusted:
    the body carries the text (at most 4,000 characters) and the browser's token count, and the server scores it again
    exactly as the Prompt engineering course does (pecourse.prompt_score: the question's must-haves and refTokens from
    pmcourse_keys.json, a token count never below match.min_tokens, passed = score >= 90). No AI is ever called.
"""

from typing import Any

from app.core.errors import ApiError
from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn
from app.lessons.pecourse import prompt_score

__all__ = ["CheckIn", "ResultIn", "prompt_score"]

COURSE = "pm"
RUN_LANGS = ("prompt",)
QUICK_CHECK = None  # no quick check
SKIP_CHAPTER = None  # nothing to skip


def mark(q: dict[str, Any], body: ResultIn) -> tuple[bool, dict[str, Any]]:
    """A result of this course: every question is scored here from the text the student wrote."""
    if body.lang != "prompt" or q.get("type") != "prompt":
        raise ApiError(409, "runs_later", "This question takes a written answer.")
    s = prompt_score(q, body.prompt or "", body.tokens or 0)
    return s["passed"], {"score": s}


COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, SKIP_CHAPTER, "This course takes written answers and prompts.", mark)
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
