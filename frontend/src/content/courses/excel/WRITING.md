# Writing the Excel course (chapters 12 to 18)

This guide is for everyone who writes the new lessons of the Excel course, 12.1 Excel Tables (Ctrl+T) to 18.2 Excel
shortcuts that save hours (22 lessons, ids `excel-12-1` to `excel-18-2`). Follow it exactly: the tests check most of
it (`src/lib/excelcourse/*.test.js`, `src/lib/excel/excelLessons.test.js`, `src/lib/lessons/cheatSheetLeak.test.js`).
The course runs on the code courses' course mode, like Statistics and Power BI (`content/courses/st/WRITING.md`,
`content/courses/pb/WRITING.md`); where they differ, this file says so.

Templates, one of each kind, written to the standard of the approved sample 6.4 XLOOKUP:

- **14.1 LET**, a formula lesson: every task is a formula judged on nm7's own sheet.
- **13.1 Import and clean with Power Query**, an action lesson: every task is a choice or an order task.

Copy their shape. Their generators are examples of how to write a lesson (see section 9).

The 49 lessons of chapters 1 to 11, the sample 6.4 and Start here are finished and live: never change their files.

## 0. Who we write for

College students and fresh graduates in Andhra Pradesh and Telangana who want an office or data analyst job, from
every branch, Telugu-first. They know chapters 1 to 11 of this course and nothing more.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** The step-through file has `words`, 1 to 6 entries
  `{ "te": "అమలైన దశలు", "en": "Applied Steps", "meaning": "The list of every cleaning step, run again on each refresh." }`.
  Telugu goes in `words` only; a step's text uses the English term. One English word keeps one Telugu word across
  lessons: refresh తాజాపరచడం, import దిగుమతి, clean శుభ్రపరచడం, header row శీర్షిక వరుస, name పేరు, value విలువ,
  calculation చివరి లెక్క (look at the earlier lessons' `words` before you pick one).
- Made-up names only: Asha, Ravi, Priya, Kiran, Divya, Suresh; Annapurna Stores (a made-up shop chain) with shops in
  Hyderabad, Warangal, Vijayawada, Guntur and Tirupati; colleges, canteens, hostels, bills. Never a real company or
  brand.
- No emojis, no arrows, no check marks, no links out of nm7 (checked). Plain hyphens only. A menu path is written with
  commas, never ">": Data, Get Data, From File, From Text/CSV.
- Menus and buttons are Excel for Microsoft 365 on Windows, named exactly as on screen (Close & Load, Use First Row as
  Headers, What-If Analysis, Scenario Manager). Check every menu path and every fact; a learner will try it.
- Lesson titles are fixed: they match the video files. Never change a title.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/excelcourse/order.json` (shared, do not edit) |
| Step-through (Understand) and new words | `content/courses/excel/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/excel/extras/<id>.json` |
| Intro card, 10 practice tasks, the assignment | `content/excelcourse/lessons/<id>.json` |
| Chapter quizzes 12 to 18 | `content/courses/excel/quizzes/excel-q<n>.json`, added once a chapter is finished (not by lesson writers) |

A lesson exists only when all three of its files are written and its course file has `"finished": true`; then it goes
live (the server's catalog reads the step-through files) and all three files are checked. Write all three together.
There are no grand assignments and no quick check.

Generated files (never typed by hand, but committed): the `frames`, `revealFrames`, `start` and `view` of a
step-through (`node scripts/excel-steps.mjs <id>`), `backend/app/lessons/excelcourse_keys.json`
(`scripts/dsacourse_keys.py --course excel`) and `backend/app/lessons/lesson_extras.json` (`scripts/lesson_extras.py`).

## 2. The three task kinds

Every lesson has 10 practice tasks (4 Easy, 4 Medium, 2 Hard), ids `<lesson>-q1` to `-q10`, display `14.1.1` ...
`14.1.10`, then 1 assignment `<lesson>-q11`, display `Assignment 14.1`, Medium or Hard, last. Titles at most 60
characters; no two tasks with the same prompt or the same model answer.

| Kind | What the student does | Marked |
| --- | --- | --- |
| `"type": "sheet"` | types one formula into a small sheet, filled down or spilling | in the browser on nm7's sheet and on 2 to 5 hidden copies of it (`lib/excelcourse/judge.js`); the server takes the result |
| `"type": "choice"` | picks the one right option of 3 or 4 | in the browser and again on the server (`app/lessons/excelcourse.py`) |
| `"type": "order"` | puts 4 to 7 steps in order (shown mixed up, moved with Up and Down) | in the browser and again on the server |

**Formula lessons use only sheet tasks**: 12.2, 12.3, 14.1 to 14.4, 16.1 to 16.3, 18.1. **Action lessons** (Excel
does it through its menus, nm7's sheet cannot judge the clicks) may use choice and order tasks, and sheet tasks where a
formula fits: 12.1, 13.1 to 13.3, 15.1 to 15.4, 17.1 to 17.3, 18.2 (`ACTION_LESSONS` in `lib/excelcourse/check.js`).
Prefer a sheet task whenever the idea can be a formula (15.4 with FORECAST.LINEAR, 12.1 with a table that grows); prefer
a task that makes the student think (what does the table show after these steps? which step fixes this data?) over a
menu-path recall question.

### 2.1 Sheet tasks (as 6.4 and 14.1)

```
{ "id", "display", "kind": "practice" | "assignment", "level", "type": "sheet", "title", "prompt",
  "sheet": { "rows": [[...], ...], "fmt"?, "cells"?, "today"?, "tables"?, "names"? },
  "cell": "C2", "fill": "C5" | null, "spill"?: "E6", "solution": "=LET(...)", "starter": "=LET(",
  "needs": ["LET"], "checks": [{ "name", "set": { "B2": 200 } }], "examples": [{ "cell", "set"?, "why" }] x 3,
  "hints": { "idea", "approach", "outline" }, "fixes": [{ "when", "text" }], "tutorial": { "steps", "why" },
  "mistake": { "text", "why" } }
```

- The sheet: 2 to 16 rows, at most 12 columns, starting at A1. Text that looks like an ISO date becomes a date.
  `"tables": { "Sales": "A1:D9" }` makes an Excel Table (header row first; it grows by itself when a row is typed
  under it); `"names": { "Rate": "$F$1", "GST": "=LAMBDA(amt, amt*18%)" }` are Name Manager names. Tables come in
  12.1, structured references in 12.2, names in 12.3 (checked).
- `fill`: the last cell the formula is filled to (down or right), like the fill handle; every cell is checked.
  `spill`: for a formula that spills (SEQUENCE, TEXTSPLIT, FILTER, SORT, UNIQUE), the last cell of the block; it is
  typed once (`fill` null) and every cell of the block is checked.
- **Hidden checks** (2 to 5): copies of the sheet with some cells set to other values: other codes, a missing code,
  a value on a boundary, a new row under a table, a new rate. Every check must change the sheet, and at least one must
  change the answers, so a typed value, or a formula that only fits the cells on screen, fails (checked). A formula
  that reads no cell (no reference, no table, no name of the sheet) never passes.
- `needs`: the functions the task asks for, each in the solution; a practice task of a lesson that teaches a function
  needs one of them; the assignment needs an earlier lesson's function too. A lesson with no function of its own
  (12.2, 12.3, 16.1, 18.1) may leave `needs` empty and let the hidden checks do the work.
- `starter`: what the cell holds at first; it must fail (usually `=LET(` or `=` for the assignment).
- `examples`: exactly 3 cells of the task, each with a `why` that walks through the numbers; the answer shown is
  worked out by the model formula (write the `why` from `show.mjs`, never by hand).
- `fixes`: hints for the classic mistakes, the first that fits is shown: `{ "result": "first" }` (first row right,
  filled rows wrong: a missing $), `"number"` (a typed value), `"norefs"`, `"error"`, or `{ "formula": "regex" }`.
- `prompt` says where the formula goes, what it must use and what to show in the odd cases (not found, 0, a tie).

### 2.2 Choice tasks (as 13.1)

```
{ "id", "display", "kind", "level", "type": "choice", "title", "prompt", "sheet"?: { "rows": ... },
  "options": [3 or 4, all different], "answer": 0-based index, "hint", "solution": [2 to 6 lines] }
```

- `sheet` (optional) shows the task's data on nm7's sheet, read only: a file before Power Query, a pivot's source, a
  table before a sort. Use it for tasks that ask what the result will be; work that result out with a script.
- `solution` is the worked explanation shown after answering, right or wrong: why the right option is right, and why
  the tempting wrong ones are wrong.
- Wrong options are real mistakes students make (the step that drops the rows, the menu next to the right one), never
  silly ones. Spread the right answers over the positions across the lesson.

### 2.3 Order tasks (as 13.1)

```
{ "id", "display", "kind", "level", "type": "order", "title", "prompt", "sheet"?, "steps": [4 to 7, in the right
  order], "hint", "solution": [2 to 6 lines] }
```

- **There must be exactly one right order.** Pick steps where each needs the one before it (the headings must be on
  top before Use First Row as Headers; a column must have a name before you select it; errors appear only after the
  type is changed; Close & Load is last). Never two steps that could swap (Trim and Capitalize Each Word on the same
  column); keep only one of them.
- The steps are stored in the right order; the screen mixes them up the same way every time (`lib/lessons/mixed.js`).

### 2.4 The assignment

Medium or Hard, joining this lesson with earlier ones. A sheet assignment `needs` a function of an earlier lesson. A
choice or order assignment names the earlier lesson it joins in its prompt, like "(12.2)" (checked).

## 3. Nothing before its lesson

A lesson uses only what was taught in it or earlier (`content/excelcourse/order.json`). For functions this is checked
in every model formula, step-through formula and cheat sheet example (`TEACHES` in `lib/excelcourse/check.js`). Taught
before chapter 12, all allowed in chapters 12 to 18:

| Lesson | Functions |
| --- | --- |
| 3.1 to 3.6 | SUM, AVERAGE, MIN, MAX, COUNT; COUNTA, COUNTBLANK; ROUND, ROUNDUP, ROUNDDOWN; IF; AND, OR, NOT; IFS |
| 4.1 to 4.4 | LEFT, RIGHT, MID, LEN; TRIM, UPPER, LOWER, PROPER; CONCAT, CONCATENATE, TEXTJOIN; FIND, SEARCH, SUBSTITUTE |
| 5.1 to 5.3 | DATE, YEAR, MONTH, DAY; TODAY, DATEDIF, EOMONTH, EDATE; WEEKDAY, TEXT |
| 6.1 to 6.5 | VLOOKUP, COLUMN; INDEX, MATCH (6.3); XLOOKUP; IFERROR, IFNA |
| 7.1, 7.2 | COUNTIF, SUMIF, AVERAGEIF; COUNTIFS, SUMIFS, AVERAGEIFS, MAXIFS, MINIFS |
| 8.2 to 8.4 | ISBLANK, ISNUMBER, ISTEXT, ISERROR, NA; TEXTBEFORE, TEXTAFTER; VALUE |
| 10.4, 11.1 | SUMPRODUCT; FILTER, SORT, SORTBY, UNIQUE, TAKE, ROWS |

Taught in chapters 12 to 18, never before their lesson:

| Lesson | What comes in |
| --- | --- |
| 12.1 | Excel Tables (`sheet.tables`), Ctrl+T, Total Row |
| 12.2 | Structured references: Sales[Amount], Sales[@Qty], Sales[#All] |
| 12.3 | Named ranges (`sheet.names`), Name Manager |
| 13.1 to 13.3 | Power Query: import and clean, Append and Merge, refresh |
| 14.1 | LET |
| 14.2 | LAMBDA (called in place, by a LET name or by a Name Manager name) |
| 14.3 | SEQUENCE, TEXTSPLIT, XMATCH |
| 14.4 | RANK, RANK.EQ, MEDIAN, PERCENTILE, PERCENTILE.INC, QUARTILE, QUARTILE.INC, LARGE, SMALL |
| 15.1 to 15.3 | Scenario Manager, Data tables, Solver |
| 15.4 | Forecast Sheet; FORECAST, FORECAST.LINEAR |
| 16.2 | PMT |
| 16.3 | NPV, IRR |
| 17.1 to 17.3 | Macros, VBA, protecting and sharing |

A function in no row is not taught in this course and is never used (ABS, POWER, MOD, INT, CEILING, INDIRECT,
OFFSET...): use operators instead (^ for a power). If your lesson truly needs one, report it (section 10);
do not add it yourself.

## 4. What nm7's sheet can work out

Every function in the tables above works as in Excel 365 (`lib/excel/functions.js`, checked against Excel's results in
`lib/excel/engine.test.js`), plus Excel Tables and structured references (a column, `@` this row, `[[Qty]:[Amount]]`,
`#All`, `#Data`, `#Headers`; a table name alone is its data), Name Manager names (a range, a constant, a LAMBDA), LET
and LAMBDA. Not there: MAP, BYROW, REDUCE and the other LAMBDA helpers, pivot tables, charts, Power Query, Goal Seek,
Scenario Manager, Data tables, Solver, macros and formatting: teach those with choice and order tasks, and show
their data or result as a sheet.

## 5. The step-through (`content/courses/excel/lessons/<id>.json`)

Played on nm7's own sheet with the formula bar, coloured references, arrows and marks. Shape (see 14.1 and 13.1):

- `id`, `course: "excel"`, `chapter`, `n`, `title` (as order.json), `minutes`, `topic`, `goal`, `scene: "excel"`,
  `level` (beginner, intermediate or advanced), `video: null`, `words` (1 to 6, Telugu first), `sheet`.
- 4 to 7 `steps`, labels `concept`, `result`, `guess`, `mistake`; exactly one `guess` (3 or 4 options, the right one
  checked against the recording: `verify: { cell, as: "value" }` reads the cell after the reveal); at least one
  `mistake`; one step has a `where` box (where it is used, 3 or 4 lines). Each step has `title`, `text` and `do`, a
  list of actions: `{ "type": "=LET(...)", "in": "D2" }`, `{ "fill": "D2:D5" }`, `{ "set": "B2", "value": "Hyderabad" }`
  (null empties a cell), `{ "select": "A1:D7" }`, `{ "mark": "B2", "as": "good" | "bad" | "lit" }`,
  `{ "explain": "D2" }` (How Excel works it out), `{ "lookup": "F2" }`, `{ "clear": true }`. An action lesson shows the
  data before and after with `set` actions (13.1).
- `recap` (2 to 4 lines) and `keyPoints` (2 to 4 short lines). No `tryIt` and no `practice` in a new lesson (its
  practice is its course file).
- Run `node scripts/excel-steps.mjs <id>`: it plays the actions on the engine and writes every frame. Never edit frames.

## 6. The course file (`content/excelcourse/lessons/<id>.json`)

`{ "lesson": "<id>", "finished": true, "intro": { "picture": { "caption" }, "example", "name", "definition",
"usedIn" }, "questions": [10 practice tasks, then the assignment] }`. The intro is the reading card: a real-life
picture in words, a short everyday example, the name, a one-line definition and where it is used.

## 7. Cheat sheet and quiz (`content/courses/excel/extras/<id>.json`)

- `cheatSheet`: 3 to 6 `keyPoints`; 1 to 5 `syntax` examples `{ "code", "note" }` (a formula, or a menu path for an
  action lesson); 1 to 3 `mistakes` `{ "mistake", "fix" }`.
- **The leak check** (`lib/lessons/cheatSheetLeak.test.js`): no cheat sheet example may pass a task of its own lesson.
  A formula example is typed into every sheet task's cell and must fail it (use other names, other layouts, other
  cells). For choice and order tasks, no example or key point may hold a right option of 4 words or more word for word,
  or every step of an order task in order. Teach the idea with another case; never change the task to pass the check.
- `quiz`: exactly 5 MCQs `{ "q", "options": [3 or 4], "answer", "explain" }`, the right answers in different places.

## 8. Checks (run for your own lessons; all must pass)

```
cd frontend
python3 <your generator>                       # writes the three files
node scripts/excel-steps.mjs excel-14-1        # fills the step-through frames
node /tmp/claude-0/s/766412343598/scratchpad/xl2/show.mjs excel-14-1 /path/to/worktree   # what every model formula gives, on screen and on each hidden check
cd ../backend && .venv/bin/python scripts/dsacourse_keys.py --course excel && .venv/bin/python scripts/lesson_extras.py
cd ../frontend
npx vitest run src/lib/excelcourse src/lib/excel/excelLessons.test.js src/lib/lessons/cheatSheetLeak.test.js -t excel-14-1
npx vitest run src/lib/excelcourse src/lib/excel src/lib/lessons/cheatSheetLeak.test.js src/pages/me/courses/mode/ExcelCourseMode.test.jsx
npx eslint --quiet src
cd ../backend && .venv/bin/python -m pytest -q tests/test_excelcourse.py tests/test_excel_tasks.py tests/test_lessons.py
```

What they check: the three files' shape and the rules above (`content.test.js`); every model formula passes the sheet
and every hidden check, the starter fails, a hard-coded answer fails, every example is a real cell
(`solutions.test.js`); every choice and order task is right only with its own answer, starts mixed up, and agrees with
the server's keys; the step-through is exactly what the engine records and its guess is right
(`excelLessons.test.js`); no cheat sheet leak.

## 9. Examples

The generators of the templates are plain Python that writes the three files; copy one:

- `/tmp/claude-0/s/766412343598/scratchpad/xl2/gen141.py`: 14.1 LET, sheet tasks.
- `/tmp/claude-0/s/766412343598/scratchpad/xl2/gen131.py`: 13.1 Power Query, choice and order tasks.
- `/tmp/claude-0/s/766412343598/scratchpad/xl2/show.mjs`: prints what each model formula gives.
- `/tmp/claude-0/s/766412343598/scratchpad/xl/gen64.py`: the approved sample 6.4 XLOOKUP.

gen141.py and gen131.py take the worktree as their first argument (`python3 gen141.py /path/to/worktree`).

## 10. What writers never change

Shared files: `order.json`, `course.json`, everything in `src/lib` (the engine, the checks, `TEACHES`,
`ACTION_LESSONS`), the screens, the backend code and its tests, other lessons' files. If your lesson needs a change
there (a function the engine lacks, a new task kind, a rule), write it in your report and keep your lesson within
what exists. The generated keys files are rebuilt, never merged by hand: after a rebase, run the two backend scripts
again.
