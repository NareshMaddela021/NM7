"""DSA course mode (PLAN DSA-BEGINNER, DSA-0): the DSA course's coding problems, grand assignments and the Start here
quick check.

Each finished DSA lesson has 10 practice problems and 1 assignment (frontend content/dsacourse/lessons/<lesson>.json;
their ids are copied here by scripts/dsacourse_keys.py into dsacourse_keys.json). Python and JavaScript run in the
student's browser (Pyodide and a worker, the same engines as Practice > DSA) against the problem's language-neutral
tests; like Practice > DSA (app/seek/coding.py), the browser reports the result. Java and C++ are shown but run later
on the code runner, so a pass is taken only for Python or JavaScript (409 runs_later otherwise): nothing here starts a
runner or any paid service. They are a separate set from Practice > DSA: nothing here reads or writes coding_progress.

  GET  /api/me/dsacourse/lessons/{lesson}              {lesson, questions: {id: {solved, tries, solvedAt, lang}},
                                                       practiceDone, assignmentDone, steps}
  POST /api/me/dsacourse/questions/{id}/result         {lang, passed, passedTests, totalTests}: one Submit. The first
                                                       pass marks the problem solved; every practice problem solved
                                                       completes the lesson's Coding practice, the assignment its
                                                       Assignment (lesson_steps, the first time only). -> {questionId,
                                                       solved, first, progress}
  POST /api/me/dsacourse/grand/{chapter}/result        {lang, passed, ...}: a chapter's grand assignment (stored with
                                                       the other courses' grand assignments, 10 points once)
  GET  /api/me/dsacourse/start                         {check: {passed, best, tries, total, pass, passedAt} | null}
  POST /api/me/dsacourse/start/check {answers}         the quick check, marked here against its key. Passing it
                                                       (pass right answers or more) marks chapter 1 as done by the
                                                       check: its lessons count as finished (app/lessons/finished.py)
                                                       for progress and the exam lock, from the first pass on; the
                                                       student can still open chapter 1. -> {right, total, passed,
                                                       results, key, why, check}

Records: lesson_steps (per lesson, as the SQL course: course_questions.<id> {solved, solved_at, tries, lang,
last_at}; the quick check in the record "<uid>:dsa-start-check": check {best, tries, passed, passed_at, attempts}) and
grand_assignments. Both are in the retention schedule (3 years after the last change), erased with the account
(app/me/erase.py) and in Download my data (app/hire/vetting/trust.py). Owner only. Rate limited per person.
"""

from app.lessons.codecourse import CheckIn, CodeCourse, ResultIn, check_passed

__all__ = ["CheckIn", "ResultIn", "check_passed"]

COURSE = "dsa"
RUN_LANGS = ("python", "javascript")  # run in the browser; Java and C++ run later on the code runner
QUICK_CHECK = "dsa-start-check"
PYTHON_CHAPTER = "dsa-ch1"  # the chapter the quick check skips

# The shared code (app/lessons/codecourse.py) with the DSA course's settings; the names below are the module's API.
COURSE_MODE = CodeCourse(COURSE, RUN_LANGS, PYTHON_CHAPTER,
                         "Java and C++ will run on the code runner later. Use Python or JavaScript.")  # fmt: skip
me = COURSE_MODE.me
M = COURSE_MODE
keys, question, lesson_keys, grand_of = M.keys, M.question, M.lesson_keys, M.grand_of
skipped_lessons, lesson_view, practice_done = M.skipped_lessons, M.lesson_view, M.practice_done
check_view, mark_check = M.check_view, M.mark_check
my_lesson, result, grand_result = M.my_lesson, M.result, M.grand_result
my_start, take_check = M.my_start, M.take_check
