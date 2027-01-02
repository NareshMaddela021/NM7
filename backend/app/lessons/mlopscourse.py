"""MLOps course mode: the MLOps course's practice items and assignments, the same API as the NLP course's
(app/lessons/nlcourse.py; app/lessons/dsacourse.py documents the API and the records), under /api/me/mlopscourse.

  - No quick check and no Chapter 0: Start here is three videos (0.1 to 0.3), so nothing is skipped (GET /start
    answers {check: null, skips: []}, POST /start/check is 404). No grand assignments (exams.NO_GRAND lists every
    chapter, 1 to 10).
  - Every practice item and assignment is a Python program ("type": "program", lang "python") in plain Python, numpy
    and pandas (scikit-learn only where the Machine learning course runs it; reading the small made-up course files:
    flats, four months of requests, runs, request logs, hourly error counts, sales, LLM calls and the gate's metrics),
    run in the student's browser (Pyodide): no install, no network. MLflow, DVC, FastAPI, Docker, GitHub Actions and
    Evidently do not run there, so the practice writes the logic itself (input checks, comparing runs, percentiles,
    error rates, PSI, a quality gate, release, rollback and retrain rules, token cost); the lessons show the tools'
    code to read, with steps to run it on the student's own computer. The browser's result is taken, as in the NLP
    course.
"""

from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn

__all__ = ["CheckIn", "ResultIn"]

COURSE = "mlops"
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
