# Writing the Power BI course

This guide is for everyone who writes Power BI course content. Follow it exactly: the tests check most of it
(`src/lib/pbcourse/*.test.js`). The course is built on the same engine as the AI product management course
(`content/courses/pm/WRITING.md`) and reuses the Prompt engineering course's rules (`lib/pbcourse/check.js` calls
`lib/pecourse/check.js`); where they differ, this file says so. Sample lesson: 3.3 CALCULATE and filters.

## 0. Who we write for

College students and fresh graduates in AP and Telangana who want a data analyst role, from every branch,
Telugu-first. No coding is needed: students click in Power BI Desktop and write short DAX formulas.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "వడపోత సందర్భం", "en": "filter context", "meaning": "All the filters on one number in a report." }`.
  One English word has one Telugu word in every lesson: column నిలువు వరుస, filter వడపోత, table పట్టిక, model
  నమూనా, refresh తాజాపరచడం, layout అమరిక (look at the earlier lessons' `words` before you pick one).
- Made-up names only: Asha, Ravi, Priya, Kiran; Annapurna Stores (a made-up shop chain) and its shops in Hyderabad,
  Warangal, Vijayawada, Guntur and Tirupati. No real companies or brands in examples and data.
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only. A menu path is written with commas,
  never ">": Column tools, Sort by column, MonthNo.
- **Nothing before its lesson** (course order: `content/pbcourse/order.json`; `lib/pbcourse/check.js` TEACHES): no
  IF or DIVIDE before 3.1, no CALCULATE or ALL before 3.3, no time intelligence (TOTALYTD, SAMEPERIODLASTYEAR,
  DATEADD...) before 3.4, no Sort by column before 4.1, no slicer or Edit interactions before 4.2, no drill-down or
  tooltip before 5.2, no publishing or row-level security before 5.3, in a model answer, a must-have, a step-through
  measure or a cheat sheet example. A task's description may say "Month slicer = March" to give an example's report
  state. Add a rule when a lesson brings a new DAX function.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/pbcourse/order.json` |
| Step-through (Understand) and new words | `content/courses/pb/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/pb/extras/<id>.json` |
| Intro card, 10 practice tasks, the assignment | `content/pbcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/pb/quizzes/pb-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| The final exam (42 MCQs) | `content/courses/pb/exam.json` |
| Start here (0.1 and 0.2, two videos) | `content/pbcourse/start/*.json` |
| The sample dataset (four CSV files) | `public/downloads/pb/` (`lib/pbcourse/downloads.js` lists them) |

Lesson ids are `pb-<chapter>-<n>` (`pb-3-3` is 3.3 CALCULATE and filters). Titles are exactly the video files'
titles. There is no Chapter 0 and no quick check: Start here is 0.1 and 0.2, then Chapters 1 to 6 (18 lessons, 20
video slots). There are no grand assignments. A lesson is finished when its course file has `"finished": true`; then
all three of its files are checked. When a chapter is finished, add its quiz id (`"quiz": "pb-q<n>"`) to that chapter
in `content/courses/pb/course.json`, and run `cd backend && uv run python scripts/dsacourse_keys.py --course pb`.

## 2. The sample dataset

Annapurna Stores' sales, January to June 2026, a star schema: `Sales.csv` (the fact table: SaleID, Date, StoreID,
ProductID, Channel, Quantity, Amount), `Products.csv`, `Stores.csv` and `Dates.csv` (dimension tables), joined
one-to-many on ProductID, StoreID and Date. The file names are the table names. Every number in a task's examples
is what its measure returns on these files: compute them with a script, never by hand. The measures a lesson may
assume are those taught before it (from 3.3: Total Sales = SUM(Sales[Amount]), Total Quantity =
SUM(Sales[Quantity]), Orders = COUNTROWS(Sales)).

## 3. Practice tasks (`content/pbcourse/lessons/<id>.json`)

The same file and question format as a Prompt engineering prompt challenge, with `"answerKind"` on every question:

- `"answerKind": "dax"`: the student writes a DAX measure. The screen says "Your measure" and counts tokens. A DAX
  task has a `starter` (the measure's name and `=`, or a broken measure to fix).
- `"answerKind": "written"`: a short design answer in plain words (why a number looks wrong, which measures a page
  needs). The screen says "Your answer" and counts words.
- `prompt`: the business question and the measure's exact name. `samples`: the model (tables, columns,
  relationships) and the measures the student already has. `examples`: 3, each a report state ("A card, Month slicer
  = February") and what the measure shows on the sample dataset.
- Scored by a checklist of 5 must-haves (15 each) plus up to 25 for fewer tokens than `refTokens`; 90 or more passes,
  scored again on the server (`backend/app/lessons/pbcourse.py`). Power BI never runs here.
- **Writing robust must-haves.** Matching is by word stems, in any order, within a short window; brackets, quotes,
  `=` and `||` are invisible. So tie the parts that must go together into one phrase: `"stores city"` (the right
  table and column), `"city hyderabad"` (the right column and value), `"all stores"` (ALL on the right table),
  `"divide total sales"`. Never write a rule that depends on a word being absent. A measure name must not hold a word
  another rule looks for (Snacks Packets, not Snacks Quantity, when a rule wants Total Quantity). The model answer
  scores 100, a generic answer 0 and the starter fails (checked); try right answers written other ways (SUM inline,
  spaces and new lines, REMOVEFILTERS for ALL) and wrong ones (another city, the wrong table) before you finish.
- 10 practice tasks (4 Easy, 4 Medium, 2 Hard), ids `<lesson>-q1` to `-q10`, display `3.3.1` ... `3.3.10`; then the
  assignment `<lesson>-q11`, display `Assignment 3.3`, Medium or Hard, joining the lesson with earlier ones.
- `"type"` is always `"prompt"` (the scoring engine). `refTokens` is written by
  `node scripts/pe-steps.mjs --course pb`; never typed by hand.

## 4. The step-through (`content/courses/pb/lessons/<id>.json`)

Stages in order `picture`, `draft`, `name`, 4 to 7 steps, exactly one guess and one common mistake, `"course": "pb"`.
Each step shows the measure (and the small made-up table it reads) line by line (`prompt`) and what the report shows
(`answer`). The two views are named "Your measure" and "What the report shows"; a step may name its own
(`"views": { "left": "Your measure", "right": "Table visual by City" }`). `frames` and `revealFrames` are written by
`node scripts/pe-steps.mjs --course pb <id>`; never by hand.

## 5. Cheat sheet, quizzes and the exam

- Cheat sheet: 3 to 6 key points, 1 to 5 examples (`syntax`: `{ "code": "a DAX measure", "note": "..." }`) with other
  names and values than the tasks, 1 to 3 mistakes. No example may pass a task of the same lesson (checked in
  `lib/pbcourse/content.test.js` and `lib/lessons/cheatSheetLeak.test.js`).
- 5 MCQs with 3 or 4 options, one right answer, an `explain`, the right answers in different places.
- Chapter quiz: `{ "id": "pb-q3", "course": "pb", "chapter": 3, "title": "Chapter 3 quiz: DAX", "questions": [...] }`,
  exactly 5 questions, no answers in the file.
- The final exam (`content/courses/pb/exam.json`, copied to `backend/app/lessons/course_tests.json` by
  `scripts/lesson_extras.py`): a bank of 42 MCQs, 7 per chapter (ids `pb-ch<n>-m<k>`); each try takes 18, 3 from every
  chapter, in 60 minutes; 85% to pass, 3 tries, 24 hours between (`order.json` exam). Numbers from the sample dataset.

## 6. Checks

```
node scripts/pe-steps.mjs --course pb
npx vitest run src/lib/pbcourse src/lib/lessons/cheatSheetLeak.test.js src/pages/me/courses/mode/PbCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course pb && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_pbcourse.py
```
