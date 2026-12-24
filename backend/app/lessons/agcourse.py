"""Agentic AI course mode: the Agentic AI course's practice items and assignments, the same API as the GenAI
engineering course's (app/lessons/gecourse.py; app/lessons/dsacourse.py documents the API and the records), under
/api/me/agcourse.

  - No quick check and no Chapter 0: nothing is skipped (GET /start answers {check: null, skips: []}, POST
    /start/check is 404). No grand assignments (exams.NO_GRAND lists every chapter).
  - Every practice item and assignment is a Python program ("type": "program", lang "python"), run in the student's
    browser (Pyodide) with small stubs in place of an LLM and the agent's tools (a scripted practice LLM, llm.py, whose
    replies are tool calls or final answers, and stub tools, tools.py, given as files the program imports): no AI, no
    key, no network. The browser's result is taken, as in the Python course.
"""

from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn

__all__ = ["CheckIn", "ResultIn"]

COURSE = "ag"
RUN_LANGS = ("python",)
QUICK_CHECK = None  # no quick check
SKIP_CHAPTER = None  # nothing to skip

COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, SKIP_CHAPTER, "This course runs Python only.")
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
