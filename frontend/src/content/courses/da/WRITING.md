# Writing the Data analysis course

This guide is for everyone who writes Data analysis course content. Follow it exactly: the tests check most of it
(`src/lib/dacourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`). The course is
built like the GenAI engineering course (`content/courses/ge/WRITING.md`); where they differ, this file says so.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who know basic Python (the nm7 Python course: lists, dicts, loops,
functions, f-strings) and nothing about pandas yet, Telugu-first.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "గుంపులుగా విడదీయడం", "en": "groupby", "meaning": "Split the rows into groups by a column's value." }`.
- Indian-neutral, made-up data only: college marks, hostel fees, canteen bills, a small shop's sales; people Asha,
  Ravi, Priya, Kiran; places and shops made up (Kaveri College, Godavari Stores). No real company or brand names.
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- **Nothing before its lesson.** A lesson may only use what was taught in it or earlier (course order is
  `content/dacourse/order.json`): no `pivot_table` or `merge` before 3.2 and 3.3, no charts before Chapter 4.
  Writers check this by hand.
- Lesson titles are fixed: they match the video files. Never change a title in `order.json` or `course.json`.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/dacourse/order.json` |
| Step-through (Understand) and new words | `content/courses/da/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/da/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/dacourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/da/quizzes/da-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 and 0.2, two videos) | `content/dacourse/start/*.json` |

Lesson ids are `da-<chapter>-<n>` (`da-3-1` is 3.1 groupby). There is no Chapter 0 and no quick check: Start here is
0.1 and 0.2, then Chapters 1 to 7. There are no grand assignments. A lesson is finished when its course file has
`"finished": true`; then all three of its files are checked. When a chapter is finished, add its quiz id
(`"quiz": "da-q<n>"`) to that chapter in `content/courses/da/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course da` so the server knows the new lessons.

## 2. Practice: Python programs with pandas, on CSV files

Every practice problem and assignment is a Python program with `"packages": ["pandas"]`: the browser's Python
(Pyodide) loads pandas before the program runs (`lib/coding/engine-coding.js`), then sets fixed display options
(`PACKAGE_SETUP` in `lib/coding/harnessStdio.js`: width 100, at most 20 columns and 60 rows), so a printed table is
the same in every browser and in the checker.

- The data is a CSV file in the test's `files` (`{ "marks.csv": "name,branch,marks\n..." }`), written into the
  program's folder before it runs. The program reads it with `pd.read_csv("marks.csv")` and prints its answer;
  `input()` is not used unless the task says so. Every test has its own file (other rows, other groups, edge cases:
  one group, a missing value, ties), so a program that prints a fixed answer fails the hidden tests. The problem's
  `files` are the first test's.
- Print plain values, not types: `print(branch, total)`, `round(x, 2)`, `int(n)`, or a table with `.to_string()`.
  Never print a Series with its `Name: ..., dtype: ...` line or a `dtype` (it differs between pandas versions), and
  never print a whole list of numpy numbers (`[np.int64(3)]`).
- Imports: pandas and the Python standard library only (checked).

```json
{
 "id": "da-3-1-q1", "display": "3.1.1", "kind": "practice", "level": "Easy", "type": "program",
 "title": "...", "prompt": "The task: which file, what to work out, exactly what to print.",
 "packages": ["pandas"],
 "files": { "marks.csv": "the first test's data" },
 "tests": [{ "in": "", "out": "what it prints", "files": { "marks.csv": "..." } }],
 "examples": [{ "test": 0, "why": "..." }, { "test": 1, "why": "..." }, { "test": 2, "why": "..." }],
 "hints": { "idea": "...", "approach": "...", "outline": "..." },
 "tutorial": { "steps": ["2 to 6"], "why": "... (time and memory)" },
 "solution": { "python": "..." }, "starter": { "python": "# a start that does not pass" },
 "mistake": { "text": "...", "why": "..." }
}
```

- Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `3.1.1` ... `3.1.10`, the assignment
  `Assignment 3.1`. Levels in order: 4 Easy, 4 Medium, 2 Hard; the assignment is Medium or Hard and joins the lesson
  with earlier ones.
- At least 5 tests, 3 of them examples. The solution passes all of them and the starter fails one
  (`lib/dacourse/solutions.test.js` runs them in python3 with pandas 3 and the same harness and display options as the
  browser; it is skipped where python3 has no pandas 3).

## 3. The step-through (`content/courses/da/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Every step is
`"program": true`: `prompt` is the code (the data built with `pd.DataFrame({...})` so it is on screen) and `answer`
what it really prints (the generator runs it). `frames` and `revealFrames` are written by
`node scripts/da-steps.mjs <id>`; never by hand.

## 4. Cheat sheet and quiz (`content/courses/da/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4
options, one right answer and an `explain`. A cheat sheet example never solves a practice problem of the same lesson
(checked: each example is run against every problem).

## 5. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "da-q3", "course": "da", "chapter": 3, "title": "Chapter 3 quiz: Summarising",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no
  answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.da-q3`.
- The final exam (`content/courses/da/exam.json`): 49 MCQs, 7 per chapter, with their answers (copied to the server
  only by `scripts/lesson_extras.py`); a try takes 3 from each chapter (21), 60 minutes, 85% to pass, 3 tries, 24 hours
  between.

## 6. Checks

```
node scripts/da-steps.mjs
npx vitest run src/lib/dacourse src/pages/me/courses/mode/DaCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course da && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_dacourse.py
```
