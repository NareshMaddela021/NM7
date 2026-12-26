"""Excel course mode: the Excel course's practice tasks and assignments, the same API as the Statistics course's
(app/lessons/stcourse.py; app/lessons/dsacourse.py documents the API and the records), under /api/me/excelcourse.

  - No quick check and no Chapter 0: nothing is skipped (GET /start answers {check: null, skips: []}, POST
    /start/check is 404). No grand assignments (exams.NO_GRAND lists every chapter).
  - Every practice task and assignment is one formula typed into a small sheet ("type": "sheet", lang "excel"),
    judged in the student's browser by nm7's own spreadsheet engine on the sheet on screen and on hidden checks
    (frontend lib/excelcourse/judge.js). The browser's result is taken, as in the Python course.
  - The course was the first Excel course (E1 to E3) moved into course mode: its 49 lessons keep their ids
    (excel-1-1 to excel-11-4), their lesson_progress records, steps, chapter quizzes (excel-q1 to excel-q11) and
    their old Practise tasks (excel_tasks, app/lessons/excel.py; router.solved_practice still counts them). A lesson
    upgraded to the new format (a course file in content/excelcourse/lessons, in excelcourse_keys.json) also counts
    its course practice tasks; its Practise step is recorded here when every one of them is solved.
"""

from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn

__all__ = ["CheckIn", "ResultIn"]

COURSE = "excel"
RUN_LANGS = ("excel",)
QUICK_CHECK = None  # no quick check
SKIP_CHAPTER = None  # nothing to skip

COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, SKIP_CHAPTER, "This course checks Excel formulas only.")
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
