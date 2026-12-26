"""Aptitude course mode (PR APT-L): the long-format Aptitude course's practice questions and assignments, the same API
as the Statistics course's (app/lessons/stcourse.py; app/lessons/dsacourse.py documents the API and the records), under
/api/me/aptitudecourse.

  - No quick check and no Chapter 0: nothing is skipped (GET /start answers {check: null, skips: []}, POST
    /start/check is 404). No grand assignments (exams.NO_GRAND lists every chapter).
  - Nothing runs: every question is "type": "choice" (one right option) or "type": "number" (a number typed, right
    within its tolerance), lang "aptitude". The browser shows right or wrong and the worked solution, but its `passed`
    is never trusted: the body carries the answer (the option picked, or the number typed) and the server marks it
    again here from aptitudecourse_keys.json (written by scripts/dsacourse_keys.py --course aptitude).
  - The course was Aptitude, visually (A1 to A3) moved into course mode: its 46 lessons keep their ids, their
    lesson_progress records, steps, chapter quizzes (aptitude-q0 to aptitude-q10) and their old Practise questions
    (3 Placement aptitude questions each, aptitude_answers; router.solved_practice still counts them). A long-format
    lesson (a course file in content/aptitudecourse/lessons, in aptitudecourse_keys.json) counts its course practice
    questions instead; its Practise step is recorded here when all 10 are solved.
"""

import re
from fractions import Fraction
from typing import Any

from app.core.errors import ApiError
from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn

__all__ = ["CheckIn", "ResultIn", "read_number", "right_answer"]

COURSE = "aptitude"
RUN_LANGS = ("aptitude",)
QUICK_CHECK = None  # no quick check
SKIP_CHAPTER = None  # nothing to skip

_NUMBER = re.compile(r"^-?\d+(\.\d+)?(/\d+(\.\d+)?)?$")


def read_number(text: str | None) -> Fraction | None:
    """A typed answer as an exact number: "6", "-4", "3.5", "7/2", " 12 " (None when it is not a number). Commas and
    a rupee sign are dropped, as the browser does (lib/aptitudecourse/answer.js readAnswer)."""
    t = re.sub(r"[\s,\u20b9]", "", str(text or ""))
    if not t or not _NUMBER.match(t):
        return None
    try:
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return None


def right_answer(q: dict[str, Any], given: str | None) -> bool:
    """Is this answer right for the question's keys ({type: choice, answer} or {type: number, answer, tolerance})?"""
    if q.get("type") == "choice":
        g = str(given or "").strip()
        return g.isdigit() and int(g) == int(q["answer"])
    if q.get("type") == "number":
        n = read_number(given)
        if n is None:
            return False
        return abs(n - Fraction(str(q["answer"]))) <= Fraction(str(q.get("tolerance") or 0))
    return False


def mark(q: dict[str, Any], body: ResultIn) -> tuple[bool, dict[str, Any]]:
    """A result of this course: marked here from the answer the student gave, never from the browser's `passed`."""
    if body.lang != "aptitude" or q.get("type") not in ("choice", "number"):
        raise ApiError(409, "runs_later", "This question takes an option or a number.")
    if body.answer is None:
        raise ApiError(422, "no_answer", "Pick an option or type a number first.")
    return right_answer(q, body.answer), {}


COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, SKIP_CHAPTER, "This course takes an option or a number.", mark)
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
