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
