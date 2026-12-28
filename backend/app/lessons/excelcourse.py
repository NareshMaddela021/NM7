"""Excel course mode: the Excel course's practice tasks and assignments, the same API as the Statistics course's
(app/lessons/stcourse.py; app/lessons/dsacourse.py documents the API and the records), under /api/me/excelcourse.

  - No quick check and no Chapter 0: nothing is skipped (GET /start answers {check: null, skips: []}, POST
    /start/check is 404). No grand assignments (exams.NO_GRAND lists every chapter).
  - A practice task or assignment is one of three kinds, all with lang "excel":
      "sheet"   one formula typed into a small sheet, judged in the student's browser by nm7's own spreadsheet engine
                on the sheet on screen and on hidden checks (frontend lib/excelcourse/judge.js). The browser's result
                is taken, as in the Python course.
      "choice"  an action Excel's menus do (a pivot, Power Query, a chart, a macro...): pick the one right option of
                3 or 4. The body carries the option picked ("2") and the server marks it again from
                excelcourse_keys.json, never trusting `passed` (as the Aptitude course does).
      "order"   put the steps of an action in order (shown mixed up). The body carries the order picked as the
                indexes of the steps ("2,0,1,3"); the steps are stored in the right order, so it is right when it
                reads 0,1,2,... for every step. Marked here again.
  - The course was the first Excel course (E1 to E3) moved into course mode: its 49 lessons keep their ids
    (excel-1-1 to excel-11-4), their lesson_progress records, steps, chapter quizzes (excel-q1 to excel-q11) and
    their old Practise tasks (excel_tasks, app/lessons/excel.py; router.solved_practice still counts them). A lesson
    upgraded to the new format (a course file in content/excelcourse/lessons, in excelcourse_keys.json) also counts
    its course practice tasks; its Practise step is recorded here when every one of them is solved.
"""

from typing import Any

from app.core.errors import ApiError
from app.lessons.aptitudecourse import right_answer as right_choice
from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn

__all__ = ["CheckIn", "ResultIn", "right_order"]

COURSE = "excel"
RUN_LANGS = ("excel",)
QUICK_CHECK = None  # no quick check
SKIP_CHAPTER = None  # nothing to skip


def right_order(q: dict[str, Any], given: str | None) -> bool:
    """Is "2,0,1,3" (the indexes of the steps in the order picked) the right order for an order exercise of n steps?"""
    parts = [x.strip() for x in str(given or "").split(",")]
    if not all(x.isdigit() for x in parts):
        return False
    return [int(x) for x in parts] == list(range(int(q.get("steps") or 0))) and len(parts) > 1


def mark(q: dict[str, Any], body: ResultIn) -> tuple[bool, dict[str, Any]]:
    """A formula task: the browser's result (judged on nm7's sheet). A choice or an order exercise: marked here."""
    kind = q.get("type")
    if kind not in ("choice", "order"):
        return body.passed, {}
    if body.answer is None:
        raise ApiError(422, "no_answer", "Pick an option or put the steps in order first.")
    return (right_choice(q, body.answer) if kind == "choice" else right_order(q, body.answer)), {}


COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, SKIP_CHAPTER, "This course checks Excel formulas only.", mark)
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
