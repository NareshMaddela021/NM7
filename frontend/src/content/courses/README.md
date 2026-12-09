# nm7 Courses: the lesson format

Lessons are data. A lesson is one JSON file; there is no code per lesson. The animation engine
(`src/lib/lessons/engine.js`) plays it, and `src/lib/lessons/lessons.test.js` runs every lesson's SQL in sql.js
against the lesson's own tables, so everything a step shows is checked.

## Where things live

| What | Where |
|---|---|
| Course cards (Courses page) | `content/courses/courses.json`: `{courses: [{id, status: live \| next \| later, title, line}]}` |
| A course's chapters and every planned lesson | `content/courses/<course>/course.json` (SQL: 10 chapters, 60 lessons) |
| Lessons | `content/courses/<course>/lessons/<id>.json` (a lesson is live when its file exists) |
| Engine (pure: states, frames, checks) | `src/lib/lessons/engine.js` (+ `engine.test.js`) |
| Watch player rules (Next, chips, Guess, Play all) | `src/lib/lessons/player.js` (+ `player.test.js`) |
| Course list, lesson loading, Try it hints | `src/lib/lessons/index.js` |
| My progress (browser side) | `src/lib/lessons/store.js` |
| Page words (English, Telugu and Hindi drafts) | `src/lib/lessons/strings.js` |
| Pages | `src/pages/me/courses/` (`CoursesHome`, `CoursePage`, `LessonPage`, `Scene`, `TryIt`, `Practise`), `src/styles/courses.css` |
| Routes | `/me/courses`, `/me/courses/:course`, `/me/courses/:course/:lesson` (`src/App.jsx`) |
| API | `GET /api/me/lessons`, `POST /api/me/lessons/{lesson}/done` (`backend/app/lessons/router.py`) |
| Server's list of live lessons | `backend/app/lessons/catalog.py` `LESSONS` (a test compares it with the files) |
| Progress data | MongoDB `lesson_progress`, `_id = user:lesson` (retention `course_lessons`, erase, Download my data) |
| Points | source `lesson` in `backend/app/seek/points_rules.py` (5 per lesson, once), `points.on_lesson` |

To add a lesson: write its JSON file, add its id to `catalog.py` `LESSONS` (chapters 4 to 10 are the `K2_LESSONS`
block) and its 3 practice ids to `PRACTICE`, run the tests.

## course.json

```json
{ "id": "sql", "title": "SQL, step by step", "line": "...", "minutesPerLesson": 5, "certificate": null,
  "chapters": [ { "id": "sql-ch1", "title": "Tables and queries", "quiz": null,
                  "lessons": [ { "id": "sql-1-1", "title": "How websites and apps talk to a database" } ] } ] }
```

Lesson ids are `<course>-<chapter>-<n>`. `quiz` (per chapter) and `certificate` are the hooks for K2.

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

- `label`: `concept`, `result`, `guess` or `trap` (shown as Concept, Result, Your guess, Trap). `guess` goes with a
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
| A lesson's practice topic | `content/courses/sql/links.json` `topic` (all 60 lessons; a live lesson's own `topic` must match) | `src/lib/lessons/links.js` |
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
the chapter quizzes (`chapter.quiz`, null until then) and the certificate (`certificate`, null until then) in the SQL
format above. A DSA lesson has `"scene": "dsa"`; `lessons.test.js` checks only SQL lessons and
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
  "steps": [ { "label": "concept | result | guess | trap", "title": "...", "text": "...", "run": "main",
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
- Every lesson has a Guess step and a Trap step. A Trap step plays a classic-bug variant of the recorder (its `run`)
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
| Server | `catalog.py` I1 and I2 blocks (`LESSONS["ai"]`, `PRACTICE`, `APTITUDE_PRACTICE`, `QUIZZES["ai"]`); `router.finish` checks `aptitude_answers` |
| Connections (I2) | `ai/links.json` + `src/lib/lessons/ai/links.js`: AI literacy questions show Learn it (`AiLinks.jsx`, Aptitude page), the resume and interview prep pages suggest `ai-5-4` and `ai-5-5`, prompt tasks link their lessons |
| Elsewhere (I2) | `lib/lessons/links.js` (Home Continue follows the latest lesson in SQL or AI, Start card offers AI too, AI Engineer path tasks), Daily practice and the coordinator Practice page name the course, Admin Courses previews AI Try it answers (`ai/admin.js`) |
| Prompt practice (I2) | 60 tasks in `src/content/prompts/tasks.json` (no answers), keys in `backend/app/seek/prompt_keys.json`, marked by `app/seek/prompts.py`; page `pages/me/practice/PromptPractice.jsx` at `/me/practice/prompts`. 2 points once per task. New stored data `prompt_answers`: retention 3 years, erased with the account, in Download my data |

## An AI lesson file

```json
{ "id": "ai-2-1", "course": "ai", "chapter": 2, "n": 1, "title": "...", "minutes": 5, "topic": "ai-literacy",
  "goal": "...", "scene": "ai", "level": "beginner", "video": null, "newWords": ["predict"],
  "steps": [ { "label": "concept | result | guess | trap", "title": "...", "text": "...", "scene": { "type": "predict", "...": "..." },
               "guess": { "question": "...", "options": ["..."], "answer": 1, "right": "...", "wrong": "..." },
               "where": ["the Where it's used box: exactly one step"] } ],
  "recap": ["..."], "keyPoints": ["2 to 4"], "tryIt": { "type": "nextWord", "...": "..." },
  "practice": ["apt-ai-literacy-e1", "apt-ai-literacy-m15", "apt-ai-literacy-e10"] }
```

- 4 to 8 steps, at least one Guess and one Trap step, one step with `where`.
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
