# Aptitude course: how a lesson is written

The long-format Aptitude course (course id `aptitude`) has 120 lessons in 22 chapters, one video each, no Start here and
no Chapter 0. The order, the numbers students see and each lesson's exam tags are in
`content/aptitudecourse/order.json`; `videos.txt` there lists the 120 video names as Admin "Upload many" reads them.

## Ids

- The 46 lessons of Aptitude, visually keep their ids (`aptitude-<old chapter from 0>-<n>`, so `aptitude-0-1` is 1.1 and
  `aptitude-3-2` is 6.2). Their records (progress, steps, quizzes, Placement aptitude answers) stay as they are.
- Every new lesson is `aptitude-n<chapter>-<n>` (`aptitude-n3-2` is 3.2). Ids never change.
- A chapter's 15-question quiz will be `aptitude-q<20 + chapter>` (12 of 15 to pass). Until it is written, a chapter
  that holds the lessons of an old 5-question quiz (`aptitude-q0` to `aptitude-q10`) keeps that quiz.

## A finished lesson has three files

1. `content/courses/aptitude/lessons/<id>.json`: the step-through on the Aptitude scenes (`scene: "apt"`): 4 to 7 steps,
   exactly one `guess` (with `verify`, the scene value it asks for) and one `mistake`, one `where` step, at least one
   Shortcut vs long way panel, `words` (new words, Telugu first: `{ te, en, meaning }`), `keyPoints` and `recap`.
   Chapter 21 (English) is written in English only.
2. `content/courses/aptitude/extras/<id>.json`: the cheat sheet (3 to 6 key points, 1 to 5 worked examples, 1 to 3
   common mistakes) and 5 MCQs. No cheat sheet example may be an equation a practice question asks to solve
   (`lib/lessons/cheatSheetLeak.test.js`).
3. `content/aptitudecourse/lessons/<id>.json`: `finished: true`, the intro card and 11 questions: 10 practice (4 Easy,
   4 Medium, 2 Hard) and 1 assignment that combines the lesson with lessons taught before it only. Each question is
   `type: "choice"` (options and the answer's index) or `type: "number"` (the answer and a tolerance), with a hint, a
   full worked solution (`solution`, one line per step) and, where it helps, the speed trick (`trick`).

Every answer comes from a `solve` spec and is worked out by a script, never typed by hand: `lib/aptitudecourse/quad.js`
solves it in the browser tests and `backend/tests/test_aptitudecourse.py` solves it again in Python. After writing a
lesson run `backend/.venv/bin/python scripts/dsacourse_keys.py --course aptitude` and `scripts/lesson_extras.py`.

Made-up names only (Indian names are fine). No emoji, arrows or links.
