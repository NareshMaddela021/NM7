# nm7 Courses: the lesson format

Lessons are data. A lesson is one JSON file; there is no code per lesson. The animation engine
(`src/lib/lessons/engine.js`) plays it, and `src/lib/lessons/lessons.test.js` runs every lesson's SQL in sql.js
against the lesson's own tables, so everything a step shows is checked.

## Where things live

| What | Where |
|---|---|
| Course cards (Courses page) | `content/courses/courses.json`: `{courses: [{id, status: live \| next \| later, title, line}]}` |
| A course's chapters and every planned lesson | `content/courses/<course>/course.json` (SQL: 10 chapters, 64 lessons; their order and display numbers also in `content/sqlcourse/order.json`, PR CM3) |
| Lessons | `content/courses/<course>/lessons/<id>.json` (a lesson is live when its file exists) |
| Engine (pure: states, frames, checks) | `src/lib/lessons/engine.js` (+ `engine.test.js`) |
| Watch player rules (Next, chips, Guess, Play all) | `src/lib/lessons/player.js` (+ `player.test.js`) |
| Course list, lesson loading, Try it hints | `src/lib/lessons/index.js` |
| My progress (browser side) | `src/lib/lessons/store.js`, the 6 steps and My notes `src/lib/lessons/stepStore.js` |
| Page words (English, Telugu and Hindi drafts) | `src/lib/lessons/strings.js` |
| Pages | `src/pages/me/courses/` (`CoursesHome`, `CoursePage`, `LessonPage`, `Scene`, `TryIt`, `Practise`), `src/styles/courses.css` |
| Routes | `/me/courses`, `/me/courses/:course`, `/me/courses/:course/:lesson` (`src/App.jsx`) |
| API | `GET /api/me/lessons`, `POST /api/me/lessons/{lesson}/done` (`backend/app/lessons/router.py`) |
| Server's list of live lessons | `backend/app/lessons/catalog.py` `LESSONS` (a test compares it with the files) |
| Progress data | MongoDB `lesson_progress`, `_id = user:lesson` (retention `course_lessons`, erase, Download my data) |
| Points | source `lesson` in `backend/app/seek/points_rules.py` (5 per lesson, once), `points.on_lesson` |

Every lesson has 6 steps (Watch, Understand, Cheat sheet, Quiz, Practise, Assignment). The Cheat sheet, Quiz and
Assignment of a lesson live in its extras file: see [EXTRAS.md](EXTRAS.md).

To add a lesson: write its JSON file, add its id to `catalog.py` `SQL_CHAPTERS` (in course order, with `order.json`)
and its 3 practice ids to `PRACTICE`, run the tests.

SQL rule 2 (PR CM3): no SQL course content may use a keyword before the lesson that teaches it, in course order.
`src/lib/sqlcourse/rule2.js` `TEACHES` maps each keyword to its lesson; `rule2.test.js` scans every SQL course file
(lessons, intros, extras, quizzes, grand assignments, the exam, `content/sqlcourse/`). Rewrite the content when it
fails; a plain-English forward mention ("you will learn GROUP BY later") is allowed.

## course.json

```json
{ "id": "sql", "title": "SQL, step by step", "line": "...", "minutesPerLesson": 5, "certificate": null,
  "chapters": [ { "id": "sql-ch1", "title": "Tables and queries", "quiz": null,
                  "lessons": [ { "id": "sql-1-1", "title": "How websites and apps talk to a database" } ] } ] }
```

Lesson ids are `<course>-<chapter>-<n>`. `quiz` (per chapter) and `certificate` are the hooks for K2.

The course page (PR L2) also reads `<course>/overview.json`: `intro` (About this course, a short paragraph: what the
course is and how it teaches) and `learn` (What you'll learn: 5 or 6 short points written from the course's real
chapters), nm7's own words, loaded only by the course page (so every lesson page stays small). Total hours
and "This course includes" are never typed in: `lib/lessons/overview.js` works them out from the lesson files (their
`minutes`, `video`) and the lesson extras (cheat sheets, quizzes, assignments), and shows how.

## A lesson file

```json
{
  "id": "sql-3-3", "course": "sql", "chapter": 3, "n": 3, "title": "LEFT JOIN", "minutes": 5,
  "topic": "joins",
  "goal": "One line under the title: what the lesson shows.",
  "scene": "tables",
  "ordered": false,
  "tables": [ { "name": "students", "columns": [["id", "INTEGER"], ["name", "TEXT"]], "rows": [[1, "Asha"]] } ],
  "steps": [ ... ],
  "recap": ["Two or three lines shown when Step through is done."],
  "keyPoints": ["2 to 4 short bullets: the lesson page's Key points box."],
  "level": "beginner",
  "video": null,
  "tryIt": { ... },
  "practice": ["sql-joins-e11", "sql-joins-e12", "sql-joins-e15"]
}
```

- `id`, `chapter`, `n` and `title` must match `course.json`.
- `topic`: an SQL practice topic id (`content/sql/topics.json`).
- `scene`: `tables` (query, sample tables, result) or `arch` (app, server, database). An `arch` lesson also has
  `"arch": {"app": "Jobs for you", "server": "nm7 server", "db": "Database", "card": {"title": "{1}", "meta": "{2} · {3} LPA"}}`:
  the app draws one card per result row; `{k}` is the row's cell k. The database box shows the first table shown.
- `tables`: the sample tables. `setupSql()` turns them into `CREATE TABLE` and `INSERT`; Try it and the tests use exactly
  that. Values are numbers, text or `null`. Keep them small (3 to 8 rows) and original.
- `ordered`: compare results in row order (default false; set true when the query has ORDER BY that matters).
- `practice`: exactly 3 existing SQL practice problem ids (`content/sql/problems/<topic>.json`). The server keeps
  the same ids in `backend/app/lessons/catalog.py` `PRACTICE` (a test compares them): a lesson is done only once one of
  them is solved.
- `keyPoints`: 2 to 4 short bullets, true to the lesson (the right column's Key points; a test checks the count).
- `level` (optional): `beginner` (the default), `intermediate` or `advanced`; the chip in the lesson header.
- `video` (optional, none yet): `{"src": "/videos/<id>.mp4", "minutes": 2, "poster": "...", "captions": "..."}`
  (files served by nm7, never a link out). The lesson page has a hidden first step, Video, that shows only when a
  lesson has one; with no `video` nothing is rendered.
- No links: all learning stays inside nm7 (the test refuses `http`, `www.` and `.com`).

## Steps (Watch)

4 to 7 steps. Each step:

```json
{ "label": "concept", "title": "ON pairs rows", "text": "The narration.",
  "actions": [ ... ], "sql": "SELECT ... (what the result shows at the end of this step)",
  "exec": "UPDATE ... (optional: a data change this step makes)",
  "guess": { ... }, "reveal": [ ... ] }
```

- `label`: `concept`, `result`, `guess` or `mistake` (shown as Concept, Result, Your guess, Common mistake; the old key `trap` still loads as `mistake`). `guess` goes with a
  `guess` object, and every lesson has at least one Guess step.
- `actions`: the step's new part, played in order. Arriving at a step shows the end of the step before it at once,
  then plays only these actions.
- `sql`: needed whenever the step changes the result table. The test runs it and the result on screen must be exactly
  its rows and columns. It may be narrower than the query on screen (for example `... WHERE s.id = 1` while only Asha's
  rows are in).
- `exec`: an UPDATE / INSERT / DELETE the step shows (with a `set` action); later checks run after it.
- `guess`: `{question, options: [2 to 4], answer: index, right, wrong, verify?}`. Next is blocked until it is answered;
  the first answer counts and shows `right` or `wrong` (do not start them with "Right" or "Not quite": the page adds
  that). `verify` is an SQL query whose first value must equal the right option.
- `reveal`: actions played after the answer (only on Guess steps).

## Actions (the engine's vocabulary)

Rows are referred to as `[table, index]` (0-based); `"result"` is the result table.

| type | fields | what you see |
|---|---|---|
| `show` | `table` | the table appears, rows load in one by one |
| `hide` | `table` | the table goes away |
| `type` | `sql`, `target`: `query` (default) or `server` | the query types out; only the part that differs from what is there is erased and typed |
| `highlight` | `line` or `lines: [..]` (`-1` clears) | query clauses (lines) light up one by one |
| `mark` | `table`, `rows: [..]`, `as`, `oneByOne` | rows get a mark: `lit`, `scan`, `match`, `miss`, `dim`, `out`, `stale`, `fresh`, or `""` to clear |
| `unmark` | `table?` | clears marks (all tables and lines when no table is given) |
| `scan` | `table`, `row`, `against`, `matches: [..]`, `link` (default true) | a left row scans the right rows with a moving highlight; matches turn green with a line drawn to each; no match shakes |
| `link` | `from: [t, i]`, `to: [t, i]` | draws a line between two rows |
| `result` | `columns`, `rows?` | the result table appears (empty, or with rows at once) |
| `clearResult` | | the result table goes away |
| `emit` | `rows`, `from?: [t, i]` or one per row, `miss?` | each row flies into the result from its source and lands with a flash; the row count bumps. `miss`: the source shakes and the row lands with NULL in grey |
| `filter` | `rows: [..]`, `table?` (default `result`) | WHERE: rows are crossed out, then slide away |
| `group` | `table`, `by` (column) | GROUP BY: rows drop into buckets one by one |
| `rank` | `column`, `values` | window functions: rank numbers appear one by one in a new result column |
| `set` | `table`, `row`, `col`, `value` | a cell changes with a flash (pair it with the step's `exec`) |
| `check` | `sql`, `ordered?` | nothing visible: the test checks the result on screen at this moment |
| `wait` | `ms` | a pause |
| `pill` | `text`, `from`, `to` (`app`, `server`, `db`) | arch: a labelled pill flies between boxes |
| `screen` | `as`: `empty`, `skeleton`, `cards` | arch: the app shows nothing, placeholder cards, or one card per result row (they pop in) |

An unknown action, table, row or column fails the lesson's test. With prefers-reduced-motion the page shows each
step's end state: the same steps, no movement. Tables sit side by side on wide screens and stack on phones.

## Try it

```json
{ "task": "What to write.", "starter": "the query with the common mistake", "solution": "the right query",
  "ordered": false, "names": false, "expect": {"columns": [..], "rows": [[..]]},
  "hints": [ {"when": {"sql": "=\\s*null"}, "text": "..."}, {"when": {"result": "columns"}, "text": "..."} ],
  "hint": "the hint when no rule fits" }
```

It runs in the SQL practice editor and runner (sql.js in a worker) on the lesson's tables and is judged like SQL
practice (same rows; order only when `ordered`). The test checks: the solution gives `expect`, the starter runs and is
wrong, and the starter gets a hint from `hints` (not the fallback). `when` is `{sql: regex}` (case-insensitive, on the
person's SQL) or `{result: error | empty | columns | rows | names}`. `names: true` also requires the column
names to match (the Aliases lesson). Right opens Practise.

## The lesson page

Top step bar: (Video, hidden unless the lesson has one) Step through (the Watch steps, Guess steps included; at your
own pace), Try it (1 small query), Practise (3 nm7 problems); each turns green when done, with Back and Next: <step>
under it. The right column (below on phones): Your progress (steps of this lesson, lessons of the course with a bar),
the chapter's lessons with the quiz row, and Key points. Try it right opens Practise; the lesson is done (5 points
once, the streak) when at least 1 of the 3 practice problems is solved: `POST /done` checks that on the server
(`coding_progress` solved for one of `catalog.PRACTICE[lesson]`) and answers 409 `practice_first` otherwise.

## Extension points

- Chapter quizzes (K2, built): `course.json` chapter `quiz` names `quizzes/<id>.json`, which holds only
  `{id, course, chapter, title, questions: [{q, code?, options}]}`: never the answers. The answer key and a note per
  question are on the server only (`backend/app/lessons/quiz_keys.json`); `POST /api/me/lessons/quizzes/<id>`
  `{answers}` marks them (4 of 5 passes) and only then returns the key and notes. The first pass gives 10 points once
  (source `lesson`, item `quiz:<id>`, `points_rules.COURSE_QUIZ`). Results: MongoDB `course_quizzes` (retention
  `course_quizzes`, erase, Download my data). Page: the quiz row opens `pages/me/courses/Quiz.jsx`;
  `src/lib/lessons/quiz.js`.
- Certificate (K2, built): earned with every planned lesson done and every chapter quiz passed (`catalog.certificate`,
  worked out, nothing stored). The course page's certificate row shows what is left, or the certificate with Share
  (`ShareCardSheet`, kind `course`). On the Job Profile only with "Show my course certificates" on
  (`privacy.courseCert`, off by default; `pages/me/CourseCertCard.jsx`).
- Practise links and connections (K3): `lesson.practice` and `lesson.topic` say which SQL problems and topic a lesson
  belongs to; `lessonInfo()`, `currentLesson()` and `nextLesson()` in `src/lib/lessons/index.js`.
- Admin (K3): lessons are plain files; a hidden lesson or edited text can be laid over them by id.

## Connections (K3)

Every link to a lesson goes by id through the course plan and only to a live lesson (`lessonInfo(...).live`: its file is
in the app and Admin has not hidden it). A lesson that isn't here yet is never linked; the place shows nothing, or the
course page.

| Where | What | Code |
|---|---|---|
| A lesson's practice topic | `content/courses/sql/links.json` `topic` (all 64 lessons; a live lesson's own `topic` must match) | `src/lib/lessons/links.js` |
| SQL topic page | See how it works: the topic's live lessons | `TopicLessons` in `pages/me/courses/LessonLinks.jsx`, `SqlHome.jsx` |
| Practice | SQL card: New to SQL? Take the course | `PracticeHome.jsx` (`course` on the track) |
| SQL problem page | Review: lesson (the answer's idea on the problem's topic, `reviewLesson`); after 2 wrong Submits (lib/basics `wrongTries`) a suggestion under the editor | `SqlProblem.jsx` |
| Learning paths | An SQL step's course tasks (Finish SQL course chapters 1 to 3, 4 to 6, 7 to 10), done from lesson progress, linked inside nm7 only | `CourseTasks`, `Roadmap.jsx` |
| Daily practice | Today's lesson for a student in a course (an extra, not one of the 5) | backend `daily.today_lesson`, `TodayLesson`, `DailyHome.jsx` |
| Mock test report | An SQL weak topic links its live lessons | `MockReport.jsx` |
| SQL Challenge | After the end, the reference query's lessons (`lessonsForSql`) | `ContestSql.jsx` |
| Home | Continue your course | `ContinueCourse` (its own chunk), `MeHome.jsx` |
| Coordinator Practice | Lessons finished per student, the batch's hardest lessons (consenting members only, as the rest of the page) | backend `college/practice.py`, `practice_rules.course_summary`, `pages/org/StudentPractice.jsx` |
| Admin, Practice, Courses | Completion and drop-off per lesson, preview, hide, edit words | backend `app/lessons/admin.py`, `overrides.py`; `pages/admin/live/LessonsAdmin.jsx` |

Admin overrides live in MongoDB `lesson_overrides` (`_id` = lesson id: `hidden`, `text` as `{path: words}`), audit logged
(`lesson.override`). Students get them from `GET /api/me/lessons/overrides` (`store.js` `loadOverrides`; `withOverrides`
and `applyText` in `index.js`). Only the paths in `TEXT_PATH` (title, goal, recap lines, step titles and text, a Guess's
question and replies, Try it's task and hints) can change, and only where the file already has words, so the SQL,
tables, Guess options and expected rows the tests check never change. Not personal data (no student in it), so no
retention, erase or export line.

# DSA, visually (course `dsa`)

Same lesson page, flow and server rules as SQL (Step through, Try it, Practise, hidden Video slot, Key points, 5 points
once, streaks, the lesson done only once a practice problem is solved). 16 chapters, 83 planned lessons in
`dsa/course.json` (so progress reads x of 83); D1 has chapters 1 to 5 (25 lessons), D2 adds 6 to 11, D3 12 to 16 with
the 16 chapter quizzes and the certificate in the SQL format above: `dsa/quizzes/dsa-q<n>.json` (questions only), the
answer keys in `backend/app/lessons/quiz_keys.json` next to SQL's, `catalog.QUIZZES["dsa"]`, and the certificate
(`DSA, visually`, every lesson and every chapter quiz; earned only once all 83 lessons are live). A DSA lesson has `"scene": "dsa"`; `lessons.test.js` checks only SQL lessons and
`src/lib/lessons/dsa/dsaLessons.test.js` checks every DSA lesson.

## The generator approach

Lesson files stay JSON with no code per lesson. The shared algorithm recorders (`src/lib/lessons/dsa/recorders.js`,
one per algorithm type, never per lesson) RUN the real algorithm on a lesson's input and record a snapshot at each step
that matters. A lesson names its runs and, per step, which snapshots the step plays; `node scripts/dsa-steps.mjs`
(from `frontend/`) runs the recorders and stores the snapshots in the file (`--check` changes nothing and fails when a
file is stale; `--show <algo> '<input json>' [variant]` prints a run, numbered, to pick the ranges). The test runs the
recorders again, so a stored box, pointer, tracker value or check count can never be wrong. The browser never loads
the recorders: `src/lib/lessons/dsa/play.js` plays the stored snapshots.

A snapshot: `{line, vars: [[name, value]], checks, views: [view]}`: the code line key lit, the tracker box, the race
bar's "this way" count, and the stage.

## A DSA lesson file (source fields; the build fills the rest)

```json
{ "id": "dsa-1-1", "course": "dsa", "chapter": 1, "n": 1, "title": "...", "minutes": 5, "topic": "arrays",
  "goal": "...", "scene": "dsa", "level": "beginner", "video": null,
  "runs": { "main": { "algo": "linearSearch", "input": { "a": [42, 17], "target": 17 } },
            "trap": { "algo": "linearSearch", "input": { "...": "..." }, "variant": "noStop" } },
  "race": { "mine": "Stop at the match", "simple": "Check every box", "unit": "checks" },
  "code": { "plain": [["start", "Start at box 0"], [null, "..."]], "python": [], "java": [], "cpp": [], "javascript": [] },
  "steps": [ { "label": "concept | result | guess | mistake", "title": "...", "text": "...", "run": "main",
               "trace": [0, 3], "reveal": [4, 5], "speed": "fast",
               "guess": { "question": "...", "options": ["4", "5"], "answer": 0, "right": "...", "wrong": "...",
                          "verify": { "var": "answer" } },
               "race": { "n": 1000000 }, "where": ["..."],
               "bug": { "key": "found", "nth": 0, "text": { "plain": "...", "python": "...", "java": "...", "cpp": "...", "javascript": "..." } } } ],
  "recap": ["..."], "keyPoints": ["2 to 4"],
  "tryIt": { "task": "...", "fn": "find_first", "params": [{ "name": "nums", "type": "long[]" }], "returns": "long",
             "tests": [[[[4, 7], 7], 1]], "hidden": [[[[], 5], -1]],
             "starter": { "python": "...", "javascript": "...", "java": "...", "cpp": "..." }, "solution": { "...": "..." },
             "hints": [{ "when": { "code": "regex", "lang": "python" } }, { "when": { "fails": [0, 1] } }, { "when": { "error": true } }],
             "hint": "..." },
  "practice": ["arrays-e7", "arrays-e1", "arrays-e2"] }
```

- `runs.main` is required; `lesson.race.other` (the simple way's count for the main input) is filled by the build.
- Step `trace` / `reveal`: inclusive ranges of the run's snapshots (`frames` / `revealFrames` after the build). A Guess
  plays `trace`, waits for the answer, then plays `reveal`. `verify` says which tracker value (or `checks`) in the last
  revealed snapshot is the right option; the test checks it. `speed: "fast"` plays a long step quicker.
- Every lesson has a Guess step and a Common mistake step. A Common mistake step plays a classic-bug variant of the recorder (its `run`)
  and may swap one code line for the buggy one in every view (`bug.key`, `nth` picks one of several lines with that key).
- The cost step: `race` (big-input arguments for the recorder's `cost()`, filled with `mine` and `other`) and `where`
  (the "Where it's used" box), on exactly one step.
- `code`: Plain steps and the 4 languages, `[key, text]` per line; every key a snapshot lights (and every bug key)
  must exist in all 5. The panel opens in the student's coding language (`practicePrefs.lang`).
- `tryIt` is a small Coding practice problem (`lib/lessons/dsa/tryit.js` `tryProblem`), run by the existing practice
  runner (`lib/coding/run.js`: Python and JavaScript in the browser, Java and C++ on nm7's code runner) and judged the
  same way. Plain steps is for reading only, so Try it runs in Python, JavaScript, Java and C++; C exists only in
  Programming basics (whole programs). Indexes in `fails` count `tests` first, then `hidden`.
- `practice`: 3 Coding practice problems from `content/coding/problems/<topic>.json`; the server keeps them in
  `catalog.PRACTICE` (D1 block) and checks one is solved in `coding_progress`.

## DSA scenes (view kinds)

`array` (boxes with index labels; named pointers `ptrs` that slide, several on one index stack up; `out` ranges greyed
with a dashed outline; `found` pops green; `scan`; `swap`; `win` window; `marks`; `addr` memory addresses), `buckets`
(hash buckets with chains; `probe`, `hit`, `found`), `stack` (plates; `pushed`, `popped`), `queue` (`deque`, `in`,
`out`, `popped`), `list` (nodes with arrows, `ptrs`), `tree` (`cur`, visit `order`), `graph` (nodes and edges, `cur`,
`order`, `frontier`), `grid`, `dp` (a table filling cell by cell, `cur`, `from`), `calls` (the recursion call stack).
Drawn by `src/pages/me/courses/DsaScene.jsx` with the code panel, tracker and race bar; moves animate with CSS and
reduced motion turns that off. Recorders for chapters 6 to 16 to build on: `binarySearch` (low, mid, high, thrown-away
halves, found; variants `ltBug`, `highMid`; tested on the Plan D reference list), `stackOps`, `queueOps`, `listWalk`,
`treeBfs`, `graphBfs`, `gridFlood`, `dpStairs`, `fibCalls`. A new algorithm adds a recorder (run, cost, keys, variants)
to `RECORDERS` and a sample in `recorders.test.js`.

D2 (chapters 6 to 11, 35 lessons, ids in the `catalog.py` D2 block) adds these recorders, each with its classic-bug
variants: sorting `bubbleSort`, `selectionSort`, `insertionSort`, `mergeSort`, `quickSort`, `sortTable` (the five
sorts' compares and moves in a `grid`); binary search `firstLast`, `answerSearch`, `rotatedSearch`, `lowerBound`;
stack and queue `brackets`, `nextGreater`, `roundRobin`, `dequeRotate`, `windowMax`; linked lists `listEdit`,
`listReverse`, `floydCycle`, `listMerge`; recursion `factCalls`, `fibTree` (the call tree; repeated calls marked
`bad`), `pathsMemo`, `subsets`, `permutations`, `nQueens`; trees `treeWords`, `treeDfs`, `treeLevels`, `treeHeight`,
`bstInsert`, `bstValidate`, `bstLca`. A `list` view may carry a `name` and a tail whose arrow goes back to an earlier
node (drawn as "back to x"). The exponential recorders (`fibTree`, `pathsMemo`, `permutations`, `nQueens`) take a small
`race.n` on the cost step (chapter 10 allows n from 8). Try it trees use the `long?[]` type (level order, null for no
node) with the same small build helper in every language.

Chapters 12 to 16 (D3) have their recorders in `src/lib/lessons/dsa/recordersD3.js` (merged into `RECORDERS`; samples
and picture checks in `recordersD3.test.js`): heaps (`heapCheck`, `heapOps`, `topK`), graphs (`adjList`, `bfsPath`,
`graphDfs`, `islands`, `topoSort`, `dijkstra`, `unionFind`), greedy (`activities`, `greedyCoins`, `mergeIntervals`),
DP (`fibMemo`, `climbStairs`, `houseRobber`, `coinChange`, `lis`, `gridPaths`, `lcs`, `knapsack`) and bits and tries
(`popCount`, `xorSingle`, `trie`). Graph views may also carry a node `label` (shown instead of the id), an edge weight
(`[a, b, w]`), `directed` (edges drawn with a head) and `marks` (`ok`, `lit`, `bad`). The race bar writes a count past a
million million as "about 10^k" (a plain recursion can need more steps than atoms).

## Connections (D3)

The K3 connections work for DSA too (`src/lib/lessons/links.js`, `pages/me/courses/LessonLinks.jsx`). `dsa/links.json`
gives every planned lesson its Coding practice topic (`topic`, so links work before a lesson file exists) and maps each
Practise problem to its lesson (`review`). Coding practice topic page: See how it works. Coding problem page: Review:
<lesson> (the lesson that practises it, else the first live lesson of its topic), suggested in a note after 2 wrong
Submits like SQL. Mock test report: a weak coding topic links its lessons. Contest solutions: the explanation's words
pick lessons (`dsaLessonsForText`). Daily practice's Today's lesson, Home's Continue your course (the course of the
latest lesson done) and Learning paths (a DSA step: chapters 1 to 5, 6 to 11, 12 to 16) work for DSA. The DSA course
page suggests Programming basics first to a student with no coding solves (a note, never a lock). Coordinator
Practice page and Admin Courses list DSA lessons. Links only ever go to live lessons inside nm7.

# Excel for data analysts (course `excel`)

Same lesson page, flow and server rules as SQL (Step through, Try it, Practise, hidden Video slot, Key points, 5 points
once, streaks, the lesson done only once a practice task is solved). 11 chapters, 49 planned lessons in
`excel/course.json` (progress reads x of 49): E1 has chapters 1 to 4, the engine, the grid scenes, the live sheet, the
.xlsx download and the Easy tasks; E2 adds chapters 5 to 8 and the Medium tasks; E3 adds 9 to 11 with the pivot and
chart scenes, the Hard tasks, the chapter quizzes and the certificate (SQL format above). An Excel lesson has
`"scene": "excel"`; `src/lib/excel/excelLessons.test.js` checks every Excel lesson (lessons.test.js only SQL ones).

## The spreadsheet engine (`src/lib/excel/`, our own, no outside library)

| File | What |
|---|---|
| `refs.js` | A1 addresses, `$` (absolute, mixed), ranges, shifting a reference, the F4 cycle |
| `formula.js` | tokenizer (positions for colouring), parser (Excel's operator order), printer, `shiftFormula` (fill down / right), `normalize` |
| `values.js` | values (number, text, TRUE/FALSE, empty, `XlError`, `Arr` blocks), coercion, comparison, dates as 1900 serials, number formats (`0.00`, `#,##0`, `0%`, `₹#,##0`, `dd-mm-yyyy`, `mmm`, `dddd` ...) |
| `functions.js` | about 100 functions (maths, statistics, logic, text, dates, lookups, COUNTIF family, FILTER / SORT / UNIQUE / SEQUENCE), each tested against Excel's results in `engine.test.js` |
| `evaluate.js`, `sheet.js` | working out a formula; a sheet with recalculation, spills (`#SPILL!`), circles (`#CYCLE!`), `fill(range)` |
| `explain.js` | "How Excel works it out": references replaced by values, then one piece worked out at a time |
| `recorder.js`, `steps.js`, `play.js` | the scene recorder (actions -> snapshots), filling a lesson file, the browser player |
| `judge.js` | judging a formula on the live sheet (Try it and tasks) and the hints |
| `xlsx.js` | Download this sheet: a minimal .xlsx writer (stored zip, CRC-32), no dependency |
| `tasks.js`, `store.js`, `strings.js` | the task bank, my solved tasks (`/api/me/excel`), the words (merged into lib/lessons/strings.js) |

A sheet (lessons and tasks): `{ "rows": [["Item", "Price"], ["Mouse", 450]], "cells": {"E1": "=B2"}, "fmt": {"B2:B5":
"₹#,##0"}, "today": "2026-04-15", "view": {"rows": 8, "cols": 6} }`. `rows` start at A1; a formula is text starting with
`=`; text like `"2026-04-15"` becomes a date; `"'900"` stays text; `today` makes TODAY() fixed (default 2026-04-15);
`view` (optional) is the smallest grid the scene shows.

## The generator approach (like DSA)

Lesson files stay JSON with no code per lesson. Each step lists actions (`do`, and `reveal` for a Guess step's answer);
`node scripts/excel-steps.mjs` (from `frontend/`) plays them in order on the real engine and stores a snapshot after each
moment (`lesson.start`, `steps[k].frames`, `steps[k].revealFrames`, `lesson.view`); `--check` changes nothing and fails
when a file is stale; `--explain '<sheet json>' '=FORMULA' [cell]` prints tracker lines. The test plays them again, so a
value, formula, arrow or tracker line on screen can never be wrong. The browser never loads the recorder to watch.

## An Excel lesson file (source fields; the script fills the rest)

```json
{ "id": "excel-2-3", "course": "excel", "chapter": 2, "n": 3, "title": "...", "minutes": 5, "topic": "references",
  "goal": "...", "scene": "excel", "level": "beginner", "video": null,
  "sheet": { "rows": [["Item", "Price", "Qty", "GST", "GST rate", 0.18], ["Laptop bag", 900, 2]], "fmt": {"F1": "0%"} },
  "steps": [ { "label": "concept | result | guess | mistake", "title": "...", "text": "...",
               "do": [ {"type": "=B2*C2*F1", "in": "D2"}, {"explain": "D2"} ],
               "guess": { "question": "...", "options": ["=B3*C3*F1", "=B3*C3*F2"], "answer": 1, "right": "...", "wrong": "...",
                          "verify": { "cell": "D3", "as": "formula | value" } },
               "reveal": [ {"fill": "D2:D3"} ], "where": ["..."] } ],
  "recap": ["..."], "keyPoints": ["2 to 4"],
  "tryIt": { "task": "...", "sheet": { "...": "optional, else the lesson's" }, "cell": "E2", "fill": "E6",
             "starter": "=B2*C2*(1-H1)", "solution": "=B2*C2*(1-$H$1)", "needs": ["SUM"],
             "hints": [ {"when": {"formula": "regex"}}, {"when": {"result": "first | error | number | norefs"}} ], "hint": "..." },
  "practice": ["excel-e22", "excel-e23", "excel-e24"],
  "sheets": "Google Sheets difference, when there is one (shown under Try it)" }
```

- 4 to 9 steps; every lesson has a Guess step (its right option is checked against the recording: `verify.cell` in the
  last snapshot of the step, its formula or its shown text), a Common mistake step and one step with `where` (Where it's used).
- Try it (`ExcelTryIt.jsx` on `LiveSheet.jsx`): the student's formula goes in `cell` (it must start with `=` and read
  cells: a typed number or a formula with no reference is never right), Fill down / right to `fill` like the fill
  handle, and every result cell is compared with the solution's (`judge.js`). The test checks: the solution is right,
  the starter is wrong and gets a hint from `hints` (not the fallback). Right opens Practise.
- `practice`: 3 Excel task ids; the server keeps them in `catalog.PRACTICE` (E1 block) and checks one is solved in
  `excel_tasks`.

## Actions (the recorder's vocabulary)

| action | fields | what you see |
|---|---|---|
| `select` | range | the selection; the formula bar shows the first cell |
| `type` | formula or text, `in`, `arrows` (default true) | the formula types into the bar piece by piece with references coloured on the sheet; Enter: the value appears, arrows from the cells it reads |
| `fill` | `"D2:D5"` (first cell is the source) | the fill handle: a dashed box grows cell by cell, each copied formula shifted and its value appearing |
| `f4` | cell, `ref`, `presses` (default 1) | F4 on that reference: F1, $F$1, F$1, $F1 (key chip, padlocks on locked cells) |
| `arrows` | cell | arrows from the cells its formula reads |
| `explain` | cell | the tracker, one line at a time, ending in the value (and what the cell shows when formatted) |
| `set` | cell, `value` | a typed value changes; every cell that changes flashes |
| `mark` | range, `as` (`lit`, `scan`, `dim`, `good`, `bad`, `match`, `miss`, `""`), `oneByOne` | cells marked |
| `clear` | `true` or a list (`arrows`, `marks`, `trk`, `sel`, `bar`, `fill`, `head`, `key`, `cf`) | overlays cleared |
| `sort` | range (data rows), `by` (column letter), `desc` | rows reorder (empty values last) |
| `filter` / `unfilter` | range (with its header row), `col`, `rule` (a COUNTIF criterion like `"Pune"`, `">1000"`) | filter buttons, then the rows that fail hide |
| `freeze`, `scroll` | rows | a frozen header line; rows scroll under it |
| `format` | range, `fmt` | a number format (₹, %, dates, decimals) |
| `style` | range, `as` (`head`, `bold`, `""`) | header or bold cells |
| `cf` | range, `rule` (criterion) or `formula` (like `"=$C2>1000"`, relative to the top-left), `as` (`good`, `bad`, `warn`) | conditional formatting colours cells one by one |
| `lookup` | cell (with VLOOKUP, HLOOKUP, XLOOKUP or MATCH) | the first column is scanned row by row to the match (green) or none (red), then the returned cell lights with an arrow |
| `key` | text or null | a key chip (Ctrl+D, Ctrl+Shift+L) |
| `wait` | seconds | a pause |

E2 adds five actions in `lib/excel/actionsE2.js` (registered with `registerAction`, loaded by `steps.js`): `dropdown`
(cell, `list` range or items, `pick` or `typed`: the Data validation list, drawn by the `list` view in
`ExcelListView.jsx`), `dedupe` (range with header, `by` columns: Remove duplicates), `split` (one column, `by`
delimiter, `into` column: Text to columns), `insertCol` (column, `header`, `values`: references move, a typed VLOOKUP
column number does not) and `erase` (range).

E3: pivot and chart scenes plug in with `registerAction(name, fn)` in `lib/excel/recorder.js` (they put
`snapshot.views: [{kind, ...}]`) and one line in `pages/me/courses/excelViews.js` (`XL_VIEWS.<kind> = Component`), drawn
under the sheet. Snapshot fields are listed at the top of `recorder.js`.

E3 added them in `lib/excel/scenes.js` (loaded by `steps.js`), drawn by `pages/me/courses/ExcelViews.jsx`:

| action | fields | what it shows |
| --- | --- | --- |
| `pivot` | `pivot` (source range), `rows`, `cols`, `values`, `agg` (`sum`, `count`, `average`), `at`, `filter`, `group` (`month`, `quarter`, `year`), `show: "pct"`, `fmt` | the field wells, then each source row drops into its bucket; the pivot table is written into the sheet at `at` (so a Guess can ask about its cells) |
| `pivotSet` | `pivotSet: {...}` (any pivot field, `null` removes one; `slicer` adds slicer buttons) | the pivot laid out again |
| `pivotRefresh` | `true` | the pivot reads its data again (it does not follow edits until refreshed) |
| `chart` | `chart` (range: labels in the first column, series names in the first row), `type` (`column`, `bar`, `line`, `pie`, `combo`), `title`, `line` (series drawn as lines in a combo), `right` (those on a right axis), `id` | the chart draws from the range point by point |
| `redraw` | `true` | charts, sparklines and KPI cards read their ranges again (they follow their data) |
| `spark` | `spark` (range), `in` (cells), `type`, `by: "col"` | one sparkline per row (or column), high and low marked |
| `kpi` | `kpi: [{label, cell}]` | dashboard number cards showing what each cell shows |
| `goalSeek` | `goalSeek` (formula cell), `to`, `by` (input cell), `digits` | Goal Seek's tries, one frame each, then the answer typed into `by` |
| `unview` | `true`, a kind or an id | removes views |

E3 also adds the 11 chapter quizzes (`excel/quizzes/excel-q<n>.json`, 5 questions each; every question names the lesson
it checks, `"lesson": "excel-9-4"`, and a wrong answer links Review: that lesson once it is live; keys in
`backend/app/lessons/quiz_keys.json`), the certificate (all 49 lessons and 11 quizzes, on the Job Profile only with
Show my course certificates on) and the connections (`lib/lessons/links.js`): an Excel step of a Learning path (the
Data Analyst path's Excel & data fundamentals, and any step with Excel in its title) gets Finish Excel course chapters
1 to 4, 5 to 8 and 9 to 11; the MS Office technical MCQs show Review: <lesson> after Check answer
(`excel/links.json`, 54 existing questions mapped to planned lessons); Home's Continue card and Daily practice's
Today's lesson work for Excel; the coordinator page and Admin Courses show Excel lessons.

## Excel practice (`/me/practice/excel`, `/me/practice/excel/:id`)

Tasks are `content/excel/tasks/<level>.json`: `{ "level": "easy", "tasks": [ { "id": "excel-e1", "level": "easy",
"topic": "formulas", "title": "...", "text": "...", "sheet": {...}, "cell": "D2", "fill": "D6", "solution": "=B2*C2",
"needs": [], "starter": null, "hints": [...], "hint": "...", "sheets": "Google Sheets note (optional)" } ] }`. Ids
`excel-e<n>` (Easy, E1: `excel-e1` to `excel-e60`, three per lesson of chapters 1 to 4 in course order), `excel-m<n>` (Medium, E2: `medium.json`), `excel-h<n>` (Hard, E3: `hard.json`).
`excelTasks.test.js` checks each task (the solution passes on every result cell with no error, a typed answer never
passes, the sheet downloads). Every task and lesson has Download this sheet (.xlsx, made in the browser). The Practice
page has an Excel card (New to Excel? Take the course). Saved per person in MongoDB `excel_tasks` (`_id =
user:task`: last formula, tries, solved, solved_at; retention `excel_tasks` 3 years, erase, Download my data; API
`GET /api/me/excel`, `PUT /api/me/excel/{task}`, `backend/app/lessons/excel.py`). No practice points for a task in E1.

## Who touches what (E2, E3)

- Add: lesson files (`excel/lessons/excel-<ch>-<n>.json`, then `node scripts/excel-steps.mjs`), task files
  (`content/excel/tasks/medium.json`, `hard.json`), their ids in `backend/app/lessons/catalog.py` (an `E2` / `E3` block
  after E1's: `LESSONS["excel"] += (...)`, `PRACTICE.update({...})`), new functions in `functions.js` with tests in
  `engine.test.js`, new recorder actions via `registerAction` in a new file, new views in `excelViews.js`.
- Leave as they are unless a bug: `LessonPage.jsx`, `LiveSheet.jsx`, `ExcelGrid.jsx`, `judge.js`, `sheet.js`,
  `formula.js`, the backend `excel.py` and the DPDP lines.

# How the web works and APIs (course `web`)

Same lesson page, flow and server rules as SQL and DSA (Step through, Try it, Practise, hidden Video slot, Key points,
5 points once, the lesson done only once a practice task is solved on the server). 10 chapters numbered 0 to 9
(`"chapterBase": 0` in `web/course.json`; use `chapterOf(course, n)` from `lib/lessons`, never `chapters[n - 1]`), 44
planned lessons. W1 has chapters 0 to 3 (16 lessons) and the Easy API tasks; W2 adds chapters 4 to 6 and the Medium
tasks, W3 chapters 7 to 9, the Hard tasks, the chapter quizzes, the certificate and the connections.
`src/lib/lessons/web/webLessons.test.js` checks every web lesson.

## A web lesson file

```json
{ "id": "web-3-1", "course": "web", "chapter": 3, "n": 1, "title": "...", "minutes": 5, "level": "beginner",
  "goal": "...", "scene": "web", "video": null,
  "newWords": ["millisecond", "connection", "round trip"],
  "nodes": ["browser", "dns", "server", "db"],
  "steps": [ { "label": "concept | result | guess | mistake", "title": "...", "text": "...",
               "frames": [{ "address": { "text": "nm7.si/jobs", "lock": true }, "typing": true }],
               "guess": { "question": "...", "options": ["..."], "answer": 0, "right": "...", "wrong": "..." },
               "revealFrames": [{ "msg": { "from": "browser", "to": "dns", "label": "where is nm7.si?", "kind": "ask" } }] } ],
  "recap": ["..."], "keyPoints": ["2 to 4"],
  "tryIt": { "task": "...", "start": { "method": "GET", "url": "https://practice.nm7.si/api/jobs", "headers": [], "body": "" },
             "check": { "method": "GET", "path": "/api/jobs/2", "status": 200, "body": { "has": { "id": 2 } } },
             "hints": [{ "when": { "path": "^/api/jobs$" }, "text": "..." }, { "when": { "status": 404 }, "text": "..." }],
             "hint": "...", "solution": { "method": "GET", "url": "https://practice.nm7.si/api/jobs/2", "headers": [], "body": "" } },
  "practice": ["api-e4", "api-e6", "api-e7"],
  "mcqs": ["apt-networking-security-e9"] }
```

- Frames: the fields are listed at the top of `src/lib/lessons/web/play.js` (nodes, address with the https lock, notes,
  wire = the On the wire panel as real HTTP text, timing = DNS, connect, request, server, download in ms, page, and a
  one-frame `msg` that flies between two boxes and makes the box it reaches glow). Drawn by
  `src/pages/me/courses/WebScene.jsx`; reduced motion shows each frame's end at once, and on a phone the stage, the
  wire panel and the timing bar stack.
- Every lesson has a Guess step and a Common mistake step, 2 to 4 key points, a Try it on the request tester and 3 practice tasks.
- `mcqs`: optional links to existing Aptitude questions (Networking and security) only; never new questions here.

## New words and the "from zero" glossary

`web/glossary/ch<N>.json` lists each term, the lesson that teaches it and its plain meaning (aliases allowed). A
lesson's `newWords` is exactly its glossary terms and shows at the top of the lesson. The test fails when any step,
recap, key point, Try it text or hint uses a term (whole word or phrase, any letter case, plural s/es) before the
lesson that teaches it. Words with a `/` (paths such as /api/jobs) are not read as words. `web/glossary/allow.json`
is the small allowlist of everyday words that are also terms (get, post, put, delete): those count only when written
in capitals as the method. Keep it small and say why for each. A term is taught once: HTTPS, URL, path and JSON are
already taught in chapters 1 and 2.

## The request tester and the practice API

The tester (`src/pages/me/courses/RequestTester.jsx`: method GET, POST, PUT, DELETE, URL, headers, JSON body, Send,
Reset, the answer with status, headers and body) sends every request to nm7's own API, `POST /api/practice-api/send`
(backend `app/practice_api`). The lessons show the address `https://practice.nm7.si/api/...`; no such domain is needed
or called: the tester puts the method, address, headers and body in one envelope, and the backend answers that address
from the signed-in student's own sandbox (`sandbox.py`, pure functions, fake jobs, students and applications only,
never a real collection). The envelope also keeps the student's own headers (Authorization) apart from nm7's sign-in.
Any other host answers `unknown_host`. Limits: a body of at most 4 KB (413), at most 50 items per list (409), 20
headers, 30 requests a minute and 1000 a day. Reset puts the sandbox back to the starting data.

Try it is judged in the browser (`src/lib/lessons/web/judge.js`); practice tasks are judged on the server
(`app/practice_api/judge.py`). Both read the same `check` (method, path or pathRe, query or noQuery, requestHeaders,
status, headers, body, after) and both run `web/judge-cases.json`, so they always agree.

## The API practice bank

Split in two so the server never sends a right answer to the browser: the words (`title`, `task`, `start`, `hint`) in
`web/practice/<level>.json`, and the check with one right and one wrong request (and an optional `setup`) in backend
`app/practice_api/tasks/<level>.json`. Ids are `api-e<n>`, `api-m<n>`, `api-h<n>`; a test checks both files list the
same ids, that every right request passes on a fresh sandbox and every wrong one fails. Practice at
`/me/practice/api`; a solve is saved in `api_practice` and counts for lesson done (`catalog.API_PRACTICE_COURSES`).

## Chapters 7 to 9, quizzes, certificate and connections (W3)

- Chapters 7 to 9 (Speed, Security, Real apps and interviews; 14 lessons, ids in the `catalog.py` W3 block) and 33 Hard
  tasks (`api-h1` to `api-h33`: caching with ETag and If-None-Match, filters, pages and versions, signing in with a
  token, Origin, text kept as typed, PUT that replaces everything, and "fix it" requests). Their words are in
  `glossary/ch7.json` to `ch9.json`. The security lessons teach the idea and the defence only, with examples on the
  sandbox and made-up names; no working attack aimed at a real website.
- Quizzes: `quizzes/web-q0.json` to `web-q9.json` (chapter 0 to 9; `chapter.quiz` in `course.json`), keys in
  `quiz_keys.json`, `QUIZZES["web"]` in `catalog.py`. The glossary test checks that a quiz uses only words taught by the
  end of its chapter (chapters 4 to 6 use W2's words).
- Certificate: `certificate` in `course.json`, earned like SQL's and DSA's once all 44 lessons and all 10 quizzes are
  done (so only once W1, W2 and W3 are all in); on the Job Profile only with "Show my course certificates" on.
- Connections (`src/lib/lessons/links.js`, data in `web/links.json`): a Networking and security question's explanation
  shows Review: <the first live lesson that lists it in `mcqs`> (`review`, kept equal to the lessons by a test); SQL
  lesson 1's side column links What happens when you type a URL (`related`); Home's Start and Continue cards count web
  lessons; the Full Stack Developer path's web steps get course tasks (`WEB_STEPS`: chapters 0 to 3, 4 to 6, 7 to 9).
  Daily practice's Today's lesson, the coordinator Practice page and Admin, Practice, Courses read the live web lessons
  like the others (Admin's preview shows a web lesson's Try it request). No new stored data: quiz results use
  `course_quizzes` like SQL's and DSA's.

## Stored data (DPDP)

- `practice_api_sandbox`: one student's changed fake data. Deleted 7 days after the last change (owner can set 1 to 30;
  a TTL index at 30 days), erased with the account, in Download my data.
- `api_practice`: which API tasks a student solved, when and how many tries. Kept 3 years after the last change (90
  days to 5 years), erased with the account, in Download my data.


# Aptitude, visually (course `aptitude`)

Chapters count from 0 (`"chapterBase": 0` in course.json, as for Web), so ids are `aptitude-<chapter>-<n>` and Chapter 0 is
Number basics. A lesson is plain JSON in `aptitude/lessons/` with `"scene": "apt"`; there is no code per lesson.

- **newWords**: 1 to 5 `{ word, means }`, shown as the New words list at the top of the lesson.
- **Glossary** (`aptitude/glossary/*.json`): each method or term, the words that name it and the lesson that teaches
  it. `lib/lessons/apt/fromZero.test.js` fails when a step, Guess, tracker line, Shortcut panel line, recap, key point,
  New word or Try it text uses a word before its lesson (whole words, any case). The `allow` list holds the few
  plain-English phrases that contain a term ("multiple choice"), each with a reason. Where it's used boxes may point
  ahead and are not checked. A teaching lesson must list its term in New words.
- **Steps**: `view` (a scene: with a `kind` it replaces the picture, without one it changes the picture before),
  `play: { "<path>": [from, to, by?] }` animates one value, a Guess has `verify` (the scene value its answer must
  equal, checked in tests) and `reveal: { view?, play? }`, `shortcut: { name, args, short, long }` opens the Shortcut
  vs long way panel (both ways are worked out by the method and must agree), `where: [...]` is Where it's used.
  A step with `"label": "mistake"` is shown to the student as Common mistake (the shared step labels; the old key
  `trap` still loads as `mistake`).
- **Scenes** (`lib/lessons/apt/scenes/*.js`, drawn by `pages/me/courses/apt/scenes/*Views.jsx`): bars, ratio,
  change, numbers (multiples, factors, groups, cycle, digits, area, grid), levels, ages, alligation, wall, tank, move,
  money, count, family, compass, seats, chart. Every number shown is computed from the view's data.
- **Methods** (`lib/lessons/apt/methods/*.js`): each returns `{ answer, unit, text, short, long, check }`.
- **Try it**: a timed question (about 45 s, never blocks), a number or `options`, `wrong: [{ value | option, text }]`
  for common wrong answers, a `hint`, and a `method` whose shortcut working is shown after a right answer.
- **Practise**: 3 Placement aptitude question ids. A lesson is done once one of them is answered right on the topic
  page (checked on the server from aptitude_answers). Topics the 26-topic bank lacks have small course-only sets in
  `content/aptitude/extra/` in the same format (not part of the 2,700, no points).
- **Quizzes, certificate, connections (A3)**: `quizzes/aptitude-q0.json` to `aptitude-q10.json` (5 questions each, every
  question names a lesson of its own chapter; keys in `backend/app/lessons/quiz_keys.json`, `QUIZZES["aptitude"]` in
  `catalog.py`), the certificate once all 46 lessons and all 11 quizzes are done, and the connections in
  `lib/lessons/links.js` (`aptitude/links.json`: a Placement aptitude topic's See how it works, a question's Review:
  <lesson>, a mock report's weak topic, Home, Daily practice, the coordinator page and Admin Courses).

New scenes and methods are new files: both folders are loaded with `import.meta.glob`, so the shared engine is not
edited.

# AI basics for everyone (course `ai`)

Same lesson page, flow and server rules as SQL and DSA (Step through, Try it, Practise, hidden Video slot, Key points,
5 points once, streaks, the lesson done only once a practice item is solved). 8 chapters, 34 planned lessons in
`ai/course.json`: the plan's Chapter 0 to 7 show as chapters 1 to 8 (ids `ai-1-1` to `ai-8-3`), so the reference
lesson, Predicting the next word (the plan's Ch1 lesson 1), is `ai-2-1`. I1 has chapters 1 to 4 (the plan's 0 to 3,
18 lessons); I2 adds chapters 5 to 8 (16 lessons: AI at work, safety and ethics, beyond chat, interview questions), the
8 chapter quizzes (`ai/quizzes/ai-q1` to `ai-q8`, keys only in `backend/app/lessons/quiz_keys.json`) and the
certificate (every lesson and every chapter quiz; on the Job Profile only if the student turns it on), in the SQL
format above. The course is now complete (34 of 34).

**No AI calls per student.** Every scene, next-word chance, chat reply, workbench answer and check is pre-written
lesson data. Nothing in the course calls a model or any outside service, so it costs nothing to run
(`lib/lessons/ai/aiLessons.test.js` checks the course code for it).

| What | Where |
|---|---|
| Plan, glossary | `ai/course.json`, `ai/glossary.json` (each term: `term`, `forms`, `means`, the `lesson` that introduces it) |
| Lessons | `ai/lessons/<id>.json` (`"scene": "ai"`) |
| Scene frames, Try it judges | `src/lib/lessons/ai/play.js` (+ `play.test.js`) |
| New words, the order check | `src/lib/lessons/ai/glossary.js`, `aiLessons.test.js` |
| Page words (English, Telugu and Hindi drafts) | `src/lib/lessons/ai/strings.js` (merged into `strings.js`) |
| Pages | `AiScene.jsx` (scenes and New words), `AiTryIt.jsx`, `styles/aicourse.css` |
| Server | `catalog.py` I1 and I2 blocks (`LESSONS["ai"]`, `PRACTICE`, `PRACTICE_STORE["ai"]`, `QUIZZES["ai"]`); `router.finish` checks `aptitude_answers` |
| Connections (I2) | `ai/links.json` + `src/lib/lessons/ai/links.js`: AI literacy questions show Learn it (`AiLinks.jsx`, Aptitude page), the resume and interview prep pages suggest `ai-5-4` and `ai-5-5`, prompt tasks link their lessons |
| Elsewhere (I2) | `lib/lessons/links.js` (Home Continue follows the latest lesson in SQL or AI, Start card offers AI too, AI Engineer path tasks), Daily practice and the coordinator Practice page name the course, Admin Courses previews AI Try it answers (`ai/admin.js`) |
| Prompt practice (I2) | 60 tasks in `src/content/prompts/tasks.json` (no answers), keys in `backend/app/seek/prompt_keys.json`, marked by `app/seek/prompts.py`; page `pages/me/practice/PromptPractice.jsx` at `/me/practice/prompts`. 2 points once per task. New stored data `prompt_answers`: retention 3 years, erased with the account, in Download my data |

## An AI lesson file

```json
{ "id": "ai-2-1", "course": "ai", "chapter": 2, "n": 1, "title": "...", "minutes": 5, "topic": "ai-literacy",
  "goal": "...", "scene": "ai", "level": "beginner", "video": null, "newWords": ["predict"],
  "steps": [ { "label": "concept | result | guess | mistake", "title": "...", "text": "...", "scene": { "type": "predict", "...": "..." },
               "guess": { "question": "...", "options": ["..."], "answer": 1, "right": "...", "wrong": "..." },
               "where": ["the Where it's used box: exactly one step"] } ],
  "recap": ["..."], "keyPoints": ["2 to 4"], "tryIt": { "type": "nextWord", "...": "..." },
  "practice": ["apt-ai-literacy-e1", "apt-ai-literacy-m15", "apt-ai-literacy-e10"] }
```

- 4 to 8 steps, at least one Guess and one Common mistake step (`"label": "mistake"`, shown as Common mistake by
  `AI_PLAYER.labels`), one step with `where`.
- `newWords`: exactly the glossary terms whose `lesson` is this lesson, in glossary order; shown as New words under the
  title with their meanings.
- **Order from zero** (the glossary-order test): no lesson text (steps, scenes, Guess, Where it's used, key points,
  recap, Try it, the New words meanings) and no chapter quiz uses a glossary term, or one of its `forms` (whole words,
  any case), before the lesson that introduces it. `ALLOW` in `aiLessons.test.js` is the short list of deliberate
  exceptions, each with its reason (it fails when an entry is no longer needed).
- `practice`: 3 different existing Placement aptitude AI literacy questions (`content/aptitude/questions/ai-literacy.json`);
  Practise opens them at `/me/practice/aptitude/ai-literacy?q=<id>`, and a right answer there (`aptitude_answers`
  `solved`) is what `POST /done` checks.

## Scenes (`step.scene`)

| type | fields | what you see |
|---|---|---|
| `keyboard` | `typed`, `suggest: [3]`, `pick`, `next?` | a phone keyboard: the suggestion row, the picked one lights, then it is added |
| `predict` | `text`, `rounds: [{bars: [[word, chance, label?]], pick?}]`, `loop?`, `then?`, `wrong?`, `note?` | the text box's word chips, the LLM box pulsing while it scores, the chance bars growing (top highlighted, picked outlined), the word added; `loop` lights read, score, pick, add; `pick: null` stops after the bars; `then` adds more words; `wrong` words are red |
| `generate` | `prompt`, `words`, `wrong?: [index]`, `loop?`, `note?` | the ask, then the answer word by word |
| `chat` | `msgs: [{from: you \| them \| ai, who?, text, wrong?: [phrase]}]`, `note?` | chat bubbles one at a time (an AI reply pulses first); wrong phrases red |
| `compare` | `left` / `right`: `{title, lines, tone?}`, `note?` | two columns, left then right, line by line |
| `tokens` | `text`, `pieces`, `note?` | the text cut into token chips, then the count |
| `cards` | `title?`, `items: [{text, tag?, tone?}]`, `note?` | cards one at a time, then their tags |

`note` is `{text, tone: ok | bad | info}`. A Guess step stops at the scene's gate (predict: bars grown, nothing picked;
chat: before the last message; compare: after the left column; tokens: before the count; cards: before the tags;
keyboard and generate: at the start; `hold: <frame>` overrides) and plays the rest after the answer. Every chance set
sums to 100, highest first (the test checks it).

## Try it (`tryIt.type`)

- `nextWord` (Think like an LLM): `rounds: [{text, options, bars, why}]`, `pass: 2` of 3. After each pick the chances
  (top highlighted, my pick outlined) and the why.
- `findFact`: `ask?`, `sentences: [{text, made?, why?}]` (exactly one `made`), `why`, `hint?`. Tap the made-up part.
- `workbench` (the prompt workbench): `start: {prompt, answer}`, `steps: [{question?, options: [{text, good?, why,
  prompt?, answer?}]}]` (one `good` per step, with the better pre-written prompt and answer it reveals).
- `sort` (card sorting, e.g. safe or not safe to paste): `bins: [2 names]`, `cards: [{text, bin: 0 | 1, why}]`.

# Git and GitHub basics (course `git`)

Same lesson page, flow and server rules as the other courses (Step through, Try it, Practise, hidden Video slot, Lesson
info panel, 5 points once, streaks, the lesson done only once a practice task is solved on the server). 10 chapters, 32
planned lessons in `git/course.json`; ids `git-<chapter>-<n>`. **G1** has the engine, the practice terminal, the
practice GitHub, chapters 1 to 4 (13 lessons) and the Easy tasks; **G2** adds chapters 5 to 7 (merge conflicts, GitHub
basics, working with others) and the Medium tasks; **G3** chapters 8 to 10 (good habits, show your work, interview
questions), the Hard tasks, the remaining chapter quizzes and so the certificate. The sample lesson is `git-4-1`,
Branches: work on a copy without breaking main.

**Nothing real is touched.** The terminal is a pure JavaScript Git (`src/lib/lessons/git/model.js`): no real Git, no
files on the student's computer, no network. The practice GitHub (`hub.js`) is a pretend GitHub inside nm7: no account,
nothing reaches the real GitHub. Its repository addresses look like `https://practice.nm7.si/hub/<owner>/<repo>.git`
(`HUB_ADDRESS`); no such site is needed or called, only the model reads them, and it is the only address a lesson or
task may contain (the test refuses any other link).

| What | Where |
|---|---|
| Plan, glossary | `git/course.json`, `git/glossary.json` (every term of all 10 chapters: `term`, `forms`, `means`, the `lesson` that teaches it, `case: true` for HEAD, Git, GitHub, README) |
| Lessons | `git/lessons/<id>.json` (`"scene": "git"`) |
| Practice tasks | `content/git/tasks/easy.json` (G1), `medium.json` (G2), `hard.json` (G3): `{ level, tasks: [task] }` |
| Simulated Git | `src/lib/lessons/git/model.js` (`run(world, line, task)`, `runAll`), `diff.js` (line diff, three-way merge with conflict markers), `commit.js` (stable ids) |
| Practice GitHub | `src/lib/lessons/git/hub.js` (repos, push, fetch, clone, pull requests, reviews, comments, merge, live site, scripted teammates) |
| Checks, hints, tracker | `src/lib/lessons/git/tasks.js` (`check`, `goalsDone`, `hintFor`, `setupWorld`, `trackerOf`, `ask`) |
| Graph layout, player | `graph.js` (lanes, HEAD, merge lines), `play.js` (`GIT_PLAYER`: runs each step's commands into frames) |
| New words, order check | `glossary.js`, `gitLessons.test.js` (lessons, tasks, quizzes, glossary order), `model.test.js` (the model) |
| Page words | `src/lib/lessons/git/strings.js` (`gx.*`, merged into `strings.js`) |
| Pages | `pages/me/courses/git/`: `GitScene.jsx` (scene, New words), `GitParts.jsx` (graph, file box, command bar, tracker), `GitTerminal.jsx` (the practice terminal), `HubPanel.jsx` (practice GitHub), `GitTryIt.jsx`, `GitPractise.jsx`; `pages/me/practice/GitHome.jsx`, `GitTask.jsx` (`/me/practice/git`, `/me/practice/git/:id`); `styles/gitcourse.css`. All lazy-loaded per course from `LessonPage.jsx` |
| Server | `catalog.py` G1 block (`PLANNED["git"]`, `LESSONS["git"]`, `PRACTICE`); `app/lessons/gittasks.py` (`GET /api/me/git`, `PUT /api/me/git/{task}`), `router.solved_practice` reads `git_tasks` for this course |
| Stored data (DPDP) | `git_tasks` (`_id = user:task`: last commands typed, at most 2000 characters, tries, solved, solved_at): retention 3 years after the last change (90 days to 5 years), erased with the account, in Download my data, on the privacy page. No practice points for a task |

## The world and the terminal

A world is `{ repo, hub }`. `run(world, line, task?)` returns `{ world, lines, tone: ok | warn | err, code }` and never
changes the old world. Commands: `ls`, `cat`, `echo "text" > file` / `>> file` (`\n` for a new line), `touch`, `rm`,
`help`, `clear`; `git init | add <file> | . | -A | commit -m "msg" | -am | status | log [--oneline] | diff [--staged] [a b] |
show [id] | branch [name] [-d] | switch <name> | -c <name> | checkout <name> | -b <name> | <commit id> | merge <name>
[--no-ff] [--abort] | restore [--staged] <file> | reset [--soft | --hard] HEAD~1 | config user.name | remote add | -v |
push [-u origin <branch>] | pull | fetch | clone <address>`. Every error has a code (`no-repo`, `nothing-staged`,
`no-message`, `no-branch`, `dirty`, `conflict`, `unmerged`, `markers`, `rejected`, `no-upstream`, `bad-url`, ... see
`model.js`) and words that say what to do next. A task with `"branchFirst": true` makes a commit on main answer with
the code `main-commit` and say it is the common mistake. The terminal also has a file editor (the pencil in the file
list) for conflicts.

## A Git lesson file

```json
{ "id": "git-4-1", "course": "git", "chapter": 4, "n": 1, "title": "...", "minutes": 5, "level": "beginner",
  "topic": "branches", "scene": "git", "video": null, "goal": "...",
  "newWords": ["live site", "branch", "git branch", "git switch"],
  "start": { "files": { "index.html": "<h1>Asha</h1>" }, "run": ["git init", "git add .", "git commit -m \"Add home page\""],
             "focus": "index.html", "site": true, "show": ["cmd", "graph", "files", "tracker"],
             "hub": { "user": "you", "repos": [ { "name": "portfolio", "site": true, "files": { "README.md": "# portfolio" } } ] } },
  "steps": [ { "label": "concept | result | guess | mistake", "title": "...", "text": "...",
               "run": ["git branch contact-page", { "write": "index.html", "text": "new content" }],
               "focus": "index.html", "show": ["cmd", "graph"], "allowError": false,
               "guess": { "question": "...", "options": ["main", "contact-page"], "answer": 0, "right": "...", "wrong": "...",
                          "verify": { "ask": "branch" } },
               "revealRun": ["git status"], "where": ["the Where it's used box: exactly one step"] } ],
  "recap": ["..."], "keyPoints": ["2 to 4"], "tryIt": { "...": "a task (below), without id, level, title or after" },
  "practice": ["git-e19", "git-e20", "git-e18"] }
```

- `start` is run silently (every command must succeed); `"merge": "<branch>"` then runs git merge on that branch and
  must stop on a conflict, so a lesson or task can start in the middle of a merge conflict (chapter 5). Then each step's `run` plays in order: a command types into the
  command bar, then its answer and the new graph, files and tracker appear; `{ write, text }` is an edit of a file
  ("You edit index.html"). A Guess step stops after `run` and plays `revealRun` after the answer.
- `verify.ask` (checked by the test against the simulated Git at the end of the step): `commits`, `branch`, `branches`,
  `staged`, `changed`, `untracked`, `files`, `msg`, `tip:<branch>`, `state:<path>`, `lines:<path>`, `conflicts`, `merge`
  (yes / no); on the practice GitHub `hubcommits` (commits on its main), `pr` (the newest pull request: open / merged /
  closed / none), `review` (approved / changes requested / no review), `prComments`. The right option must equal that value.
- A command that fails is allowed only in a step with `"allowError": true` (show the helpful error on purpose).
- `show` picks the panels (`cmd`, `graph`, `files`, `tracker`, and `hub`: the practice GitHub's branches and pull
  requests, `HubBox.jsx`; default the first four, carried to later steps); `focus` is the file
  in the file box; `site: true` adds the live site to the tracker (main's index.html, or the practice GitHub's main
  when the repository has `site: true`).
- 4 to 8 steps, at least one Guess and one Common mistake step (`"label": "mistake"`), exactly one step with `where`,
  2 to 4 key points. No links (only the practice GitHub address).
- `newWords`: exactly the glossary terms whose `lesson` is this lesson, in glossary order.
- **Order from zero** (the glossary-order test): no lesson text (titles, steps, Guess, Where it's used, key points, recap,
  Try it words and hints) and no practice task text uses a glossary term (or a form; whole words) before the lesson that
  teaches it. Commands (`run`, `revealRun`, `start`, `solution`, `wrong`, a goal's `cmd`) are code and are not checked.
  The glossary already lists the terms of all 10 chapters (push, pull, merge conflict, pull request, review, README ...),
  so G2 and G3 can write in parallel; add a term only for your own lessons and keep course order. `ALLOW` in
  `gitLessons.test.js` is for deliberate exceptions, each with its reason.
- `practice`: 3 different task ids whose `after` is this lesson or earlier.

## A task (Try it and practice)

```json
{ "id": "git-e19", "level": "easy", "after": "git-4-1", "topic": "branches", "title": "Start a branch for a new section",
  "text": "What to do, in words taught by `after`.",
  "start": { "files": {}, "run": [], "focus": "index.html", "site": true, "hub": { "user": "you", "allowCreate": false, "repos": [] } },
  "branchFirst": true,
  "goals": [ { "text": "Make a branch called skills and move to it", "cmd": "git switch -c skills", "check": { "on": "skills" } } ],
  "hints": [ { "when": { "code": "main-commit" }, "text": "..." }, { "when": { "cmd": "^git push$" }, "text": "..." },
             { "when": { "check": { "all": [ { "branch": "skills" }, { "on": "main" } ] } }, "text": "..." }, { "when": { "goal": 0 }, "text": "..." } ],
  "hint": "the hint when no rule fits",
  "solution": ["git switch -c skills", "..."], "wrong": ["the common mistake, as commands"] }
```

- Goals tick live as the world reaches them; all ticked solves the task (Try it opens Practise; a practice task is
  saved with `PUT /api/me/git/<id>`). `cmd` (optional) shows the command to type next to the goal (for the first
  chapters).
- Checks (`tasks.js` `check`, one key each; `{ not }`, `{ all: [] }`, `{ any: [] }` combine them): `inited`, `clean`,
  `staged` (path or list), `nothingStaged`, `untracked`, `changed`, `tracked`, `file` (+ `has`, `lacks`), `noFile`,
  `committed` (path, + `has`, `lacks`, `branch`), `notCommitted`, `commits` (n on HEAD or `branch`), `commitsMin`,
  `headMsg` (regex), `anyMsg`, `branch`, `noBranch`, `branches` (n), `on`, `detached`, `merged` (+ `into`, default
  main), `mergeCommit`, `merging`, `noMarkers` (path), `unchanged` (a branch still where it started), `ran` (regex on
  any command typed), `opened` / `shown` (a ref, read in the start world: the student typed `git checkout <id>` /
  `git switch --detach <id>` / `git show <id>` naming that commit), `headIs`, `sameAsHead` (path), and for the practice GitHub `remote`, `upstream`, `pushed`
  (branch), `hubBranch`, `noHubBranch`, `hubFile` (+ `has`, `branch`), `upToDate`, `pr` (`{ state, from, review:
  approved | changes, comments: n }`), `site` (text on the live site), `cloned`.
- Hint rules, first match wins: `{ cmd: regex }` (the last command), `{ code }` (the last answer's code), `{ check }`
  (true now), `{ goal: k }` (goal k not done). The test checks: the solution reaches every goal, the start does not,
  `wrong` does not and gets a hint from a rule.
- Practice GitHub in a task: `start.hub.repos` are created with `createRepo` (`name`, `owner`, `about`, `files` for a
  first commit, `site`, `history: [{ branch, by, msg, files }]` for earlier commits by others, `script: [{ on: 'pr-open' |
  'pr-update', from?, review?: { by, state: approve | changes | comment, text }, comment?: { by, text } }]` for a teammate
  who reviews). `allowCreate: true` shows Create repository. The terminal then has a Practice GitHub tab: the repository
  page (address, files, commits, live site), Compare and open a pull request, the pull request (commits, changed lines,
  conversation, review, comment, Merge pull request, Delete branch). A teammate's push before the task starts is a
  `history` entry; one during a lesson is `hubCommit` (tests and future steps may add a `{ "hub": ... }` run item in G2).
- Ids: `git-e<n>` (Easy, G1: 1 to 25, chapters 1 to 4), `git-m<n>` (Medium, G2: 1 to 21, chapters 5 to 7), `git-h<n>` (Hard, G3).
- A practice GitHub action in a `solution` or `wrong` try is a run item, `{ "hub": { "do": "openPr" | "review" | "comment" |
  "merge" | "commit", "repo": "<owner>/<name>", ... } }` (what the student does in the Practice GitHub tab); it acts as the
  hub's `user` unless it names `by`. A check with `branch` beside its key (`committed`, `hubFile`, `mergeCommit` ...)
  reads that branch; `{ "branch": name }` alone asks whether the branch exists.

## Who touches what (G2, G3)

- Add: lesson files, task files (`medium.json`, `hard.json`), terms in `glossary.json` only for new ideas, quiz files
  `git/quizzes/git-q<n>.json` with keys in `backend/app/lessons/quiz_keys.json`, the chapter's `"quiz"` in `course.json`
  and `QUIZZES["git"]` (G1 has `git-q1` to `git-q4`: G2 and G3 widen its range; `test_course_quizzes` allows
  `"quiz": null` only while the course is not complete), a catalog block after G1's (`LESSONS["git"] += (...)`, `PRACTICE.update({...})`, then the sort).
- New model commands or checks: add them in `model.js` / `tasks.js` with a test in `model.test.js`; keep `run` pure.
- Leave as they are unless a bug: `LessonPage.jsx`, `GitTerminal.jsx`, `play.js`, `graph.js`, the backend `gittasks.py`
  and the DPDP lines.

## G3 additions (chapters 8 to 10)

- Model: `.gitignore` (one pattern a line, `*`, a trailing `/` for a folder, `#` comments; ignored files are hidden
  from `git status`, `git add <file>` refuses one with the code `ignored` unless `-f`, `git add .` skips them), `git rm
  [--cached] <file>`, `git stash` (`push`, `list`, `pop`, `apply`, `drop`; codes `no-changes`, `no-stash`,
  `stash-conflict`), `git rebase <branch>` (codes `dirty`, `rebase-conflict`, `rebase-merges`). A practice GitHub
  repository with `locked: true` owned by someone else refuses a push (`no-access`); fork it instead.
- Practice GitHub profile (`hub.js`, shown in `GitProfile.jsx`, the Profile tab of the practice GitHub): bio, the
  profile README (the repository named like the user), up to 6 pinned repositories (`PIN_MAX`), a contribution graph
  from commit days (`history[].day`), repository About, forks. Run items `{ "hub": { "do": "pin" | "unpin" | "bio" |
  "about" | "fork" | "create", ... } }`.
- Checks: `ignored`, `stashed`, `pinned` (name or `min`), `bio`, `profileReadme`, `about` (+ `repo`), `forked`,
  `activeDays`, `hubRepo`. Asks: `ignored`, `tracked:<path>`, `stash`, `pinned`, `days`, `profile`, `site`.
- Hard tasks `git-h1` to `git-h20` in `hard.json`; chapter quizzes `git-q5` to `git-q10` (each question names its
  `lesson`); the certificate needs every lesson and quiz.
- Links: `git/links.json` (`places`: `profile` under the Job Profile GitHub link, `projects` on the Projects page, shown
  by `pages/me/courses/GitLinks.jsx`, only while live), `GIT_STEPS` in `lib/lessons/links.js` (the Git steps of the
  learning paths and the chapter blocks each asks for), Home and Daily practice through `HOME_COURSES`.
