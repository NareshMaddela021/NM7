# Writing the Statistics course

This guide is for everyone who writes Statistics course content. Follow it exactly: the tests check most of it
(`src/lib/stcourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`). The course is
built exactly like the GenAI engineering course (`content/courses/ge/WRITING.md`); where they differ, this file says so.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who want to become data analysts and know basic Python (variables,
lists, loops, if, functions, a dict), Telugu-first. No statistics is assumed.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "మధ్యస్థ విలువ", "en": "median", "meaning": "The middle value after sorting." }`. Telugu goes in `words`
  (the New words box, shown in Noto Sans Telugu); a step's text uses the English term.
- Made-up college data only: marks, canteen bills, bus times, branches, hostel rooms, placement salaries, snacks.
  Indian-neutral names: Asha, Ravi, Priya, Kiran. Companies and brands are always made up; never a real one.
- No emojis, no arrows, no check marks, no links out of nm7 (the checks refuse links). Plain hyphens only.
- **Nothing before its lesson.** A lesson may only use what was taught in it or earlier (course order is
  `content/stcourse/order.json`). Writers check this by hand.
- Lesson titles are fixed: they match the video files. Never change a title in `order.json` or `course.json`.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/stcourse/order.json` |
| Step-through (Understand) and new words | `content/courses/st/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/st/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/stcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/st/quizzes/st-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 and 0.2, two videos) | `content/stcourse/start/*.json` |

Lesson ids are `st-<chapter>-<n>` (`st-1-1` is 1.1 Mean, median and mode). There is no Chapter 0 and no quick check:
Start here is 0.1 Why analysts need statistics and 0.2 Numbers and categories, then Chapters 1 to 8. There are no grand
assignments. A lesson is finished when its course file has `"finished": true`; then all three of its files are
checked. When a chapter is finished, add its quiz id (`"quiz": "st-q<n>"`) to that chapter in
`content/courses/st/course.json`, and run `cd backend && uv run python scripts/dsacourse_keys.py --course st` so the
server knows the new lessons.

## 2. Practice: plain Python on small lists of data

Every practice problem and assignment is a Python program run in the browser by Pyodide, reading its data with
`input()` and printing the answer.

- Only plain Python and the standard library: `sum`, `len`, `sorted`, a dict to count, `math`, and the `statistics`
  module (`mean`, `median`, `mode`, `multimode`, `stdev`, `pstdev`, `quantiles`, `NormalDist`, `correlation`,
  `linear_regression`). **No numpy, pandas or scipy** (checked): students see what each number really is.
  Charts (Chapter 2) are drawn as text, like a row of `#` per bar, never with a plotting library.
- No `files` and no `ai`: the data comes in the input.
- **Every problem says how to round**, for example "exactly 2 decimals (f\"{x:.2f}\")", and what to print on a tie
  ("the first one in the input"). Never leave a rounding or tie rule to the student's guess.
- Input formats: one line of numbers or words separated by spaces, or a first line n and then n lines.
- At least 5 tests (we write 6), the first 3 are the examples, each with a `why` that walks through the numbers.
  The hidden tests change the data (other counts, a tie, one value, an outlier), so a fixed answer fails.
- Every expected output is computed by running the solution (never typed by hand). The solution passes every test
  and the starter fails at least one (`lib/stcourse/solutions.test.js` runs them in python3 with the browser's harness).

The course file, a problem and the ids, displays and levels are exactly the GenAI engineering course's: ids
`<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `1.1.1` ... `1.1.10`, the assignment
`Assignment 1.1`; levels in order 4 Easy, 4 Medium, 2 Hard; the assignment is Medium or Hard and joins the lesson
with earlier ones (Start here included).

## 3. The step-through (`content/courses/st/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Every step is a small
program (`"program": true`) on a list of made-up data, and `answer` is what it really prints (run it).
`frames` and `revealFrames` are written by `node scripts/st-steps.mjs <id>`; never by hand.

## 4. Cheat sheet and quiz (`content/courses/st/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4
options, one right answer and an `explain`. A cheat sheet example never solves a practice problem of the same lesson
(checked: every example is run against every problem's tests).

## 5. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "st-q1", "course": "st", "chapter": 1, "title": "Chapter 1 quiz: Describing data",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no
  answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.st-q1`.
- The final exam: 85% to pass, 3 tries, 24 hours between (`content/courses/st/exam.json`, added with the bank).

## 6. Checks

```
node scripts/st-steps.mjs
npx vitest run src/lib/stcourse src/pages/me/courses/mode/StCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course st && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_stcourse.py
```
