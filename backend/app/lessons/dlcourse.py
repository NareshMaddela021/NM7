"""Deep learning course mode: the Deep learning course's practice items and assignments, the same API as the
Machine learning course's (app/lessons/mlcourse.py; app/lessons/dsacourse.py documents the API and the records),
under /api/me/dlcourse.

  - No quick check and no Chapter 0: Start here is four videos (0.1 to 0.4), so nothing is skipped (GET /start
    answers {check: null, skips: []}, POST /start/check is 404). No grand assignments (exams.NO_GRAND lists every
    chapter, 1 to 17).
  - Every practice item and assignment is a Python program ("type": "program", lang "python") with numpy (and pandas
    where it reads one of the small made-up CSV files: handwritten digits, crop leaves, flat prices, product reviews,
    hourly electricity demand), run in the student's browser (Pyodide): no install, no network. PyTorch does not run
    there, so the practice works each step out by hand in numpy; the lessons show PyTorch code to read and try in
    Google Colab. The browser's result is taken, as in the Data analysis course.
"""

from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn

__all__ = ["CheckIn", "ResultIn"]

COURSE = "dl"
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
