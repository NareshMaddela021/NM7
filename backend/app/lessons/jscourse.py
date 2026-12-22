"""JavaScript course mode: the JavaScript course's coding problems, grand assignments and the Start here quick
check, the same as the Python course's (app/lessons/pycourse.py; app/lessons/dsacourse.py documents the API and the
records), under /api/me/jscourse.

  - Only JavaScript runs (in the student's browser); the course offers no other language.
  - The quick check (js-start-check) skips Chapter 0, Before you code: passing it counts that chapter's lessons as
    finished (app/lessons/finished.py) and its chapter quiz as passed for the exam lock (exams.py). Chapter 0 has no
    grand assignment.
  - Chapter 0 lessons have no code: their practice items are picture exercises (put steps in order, find the
    missing step, finish a flowchart) or tiny typing tasks, checked in the browser like a problem's tests, and no
    assignment (jscourse_keys.json "assignment": null).
"""

from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn

__all__ = ["CheckIn", "ResultIn"]

COURSE = "js"
RUN_LANGS = ("javascript",)
QUICK_CHECK = "js-start-check"
SKIP_CHAPTER = "js-ch0"  # the chapter the quick check skips: Before you code

COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, SKIP_CHAPTER, "This course runs JavaScript only.")
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
