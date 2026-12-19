# nm7 Courses: lesson extras (the 6-step lesson)

Every lesson shows 6 steps: **1 Watch** (its video, only when the lesson file has `video.src`), **2 Understand**
(Step through), **3 Cheat sheet**, **4 Quiz**, **5 Practise** (Try it and the lesson's 3 practice problems) and
**6 Assignment**. Steps 3, 4 and 6 come from the lesson's extras file. A lesson without one (or without one of its
parts) shows that step as "Coming soon"; it is skipped for completion, so nobody gets stuck. A lesson is complete only
when every step it has is done.

All words are nm7's own. Never copy a cheat sheet, question or task from another site or book.

## Where it lives

| What | Where |
|---|---|
| A lesson's extras | `content/courses/<course>/extras/<lesson id>.json` (one file per lesson, loaded only with its lesson) |
| Loader, check runner, rules | `src/lib/lessons/extras/` (`index.js`, `sqlChecks.js`, `validate.js`) |
| Tests every file must pass | `src/lib/lessons/extras/extras.test.js` |
| Step rules (which steps count, completion) | `src/lib/lessons/steps.js` (+ `steps.test.js`) |
| The server's copy (quiz key, number of checks) | `backend/app/lessons/lesson_extras.json`, written by `backend/scripts/lesson_extras.py` |

After adding or changing an extras file, run `cd backend && uv run python scripts/lesson_extras.py` and commit the
JSON it writes (`backend/tests/test_lesson_steps.py` fails while it is out of date), then `npx vitest run
src/lib/lessons/extras`.

## The file

```json
{
  "lesson": "sql-3-2",
  "cheatSheet": {
    "keyPoints": ["4 to 6 short lines: what to remember."],
    "syntax": [{ "code": "SELECT s.name\nFROM students s\nJOIN submissions x ON x.student_id = s.id;", "note": "What it does." }],
    "mistakes": [{ "mistake": "The Common mistake, in a few words.", "fix": "What to do instead." }]
  },
  "quiz": [
    { "q": "The question?", "options": ["A", "B", "C", "D"], "answer": 2, "explain": "Why C is right (and the others are not)." }
  ],
  "assignment": {
    "engine": "sql",
    "prompt": "What to build, in plain words.",
    "starter": "SELECT ...;",
    "solution": "SELECT ...;",
    "checks": [
      { "label": "Returns two columns named student and problem", "type": "columns", "columns": ["student", "problem"] },
      { "label": "Joins on student_id", "type": "uses", "pattern": "student_id" },
      { "label": "One row per submission: 3 rows", "type": "rowCount", "n": 3 },
      { "label": "The right rows, in order", "type": "result", "ordered": true }
    ]
  }
}
```

Each of `cheatSheet`, `quiz` and `assignment` may be left out until it is written.

**SQL course (Plan SQLP): no `assignment` here.** A SQL lesson has exactly one assignment: the last question of
`content/sqlcourse/questions/<lesson>.json`, marked on the server. Its extras file holds only `cheatSheet` and `quiz`
(the tests and `backend/scripts/lesson_extras.py` refuse an extras assignment for a lesson with course questions). See
`content/sqlcourse/WRITING.md`.

### Rules (checked by the tests)

- `lesson` is the file's own lesson id, and the lesson file exists.
- **Cheat sheet**: at least 1 key point, 1 syntax line (`code`, optional `note`) and 1 Common mistake (`mistake`,
  `fix`). It fits on one page: keep it to about 5 key points, 4 syntax lines and 3 mistakes. The PDF download is
  made in the browser from these same words. SQL course only: a syntax line may carry `result` (`columns`, `rows`,
  `total`), the exact rows SQLite gives for that query on the lesson's database; never type it by hand,
  `node scripts/sqlcourse-cheats.mjs <lesson>` writes it (lib/sqlcourse/cheats.js) and content.test.js checks it.
- **Quiz**: exactly 5 questions. Each has 2 to 5 different options and **exactly one right answer**: `answer` is one
  whole-number index (0 is the first option), never a list. `explain` is shown right after the answer, right or
  wrong. Mix up where the right answer sits.
- **Assignment**: 1 task with at least 1 check, each with a `label` the student sees next to a pass or fail mark.
  Every check must pass on `solution` and the `starter` must fail at least one (the tests run both).
  `engine` is one the lesson page can check (`ASSIGNMENT_ENGINES` in `src/lib/lessons/extras/index.js`, today `sql`).
  A new engine adds its checker there, in `validate.js` and in `backend/scripts/lesson_extras.py` `ENGINES`.

### SQL checks

The query runs in the same SQLite as Try it, on the lesson's tables (or the assignment's own `tables`, in the lesson
file's format).

| `type` | Passes when |
|---|---|
| `result` (`ordered`: true to compare the order too) | the rows are the solution's rows (the SQL practice judge's rule) |
| `columns` (`columns`: names) | the result's column names are these, in this order (any case) |
| `rowCount` (`n`) | the result has exactly n rows |
| `uses` (`pattern`) | the query text matches the regular expression (case does not matter) |
| `avoids` (`pattern`) | the query text does not match it |

## How the steps are recorded

The server (`backend/app/lessons/steps.py`) records each step for the account. The Quiz is marked there against
its copy of the key; the Assignment's checks run in the browser (like Try it and SQL practice) and the results are
saved. `POST /api/me/lessons/{lesson}/done` gives the lesson's 5 points once, only when Practise, Cheat sheet, Quiz
and Assignment (those the lesson has) are done. A lesson finished before the 6 steps stays finished, and its points
are never given again.

## Topic intro and lesson intro (PR L6-SQL)

Two reading steps come before Watch, each only where the lesson has it (never shown as "Coming soon"):

| Step | What | File |
|---|---|---|
| **Topic** | The chapter's topic intro, a page of its own (`/me/courses/<course>/topic/<chapter id>`, with Download as PDF). On the chapter's first lesson it is that lesson's first step; "I've read this, start lesson N.1" records it. | `content/courses/<course>/intros/<chapter id>.json` (`sql-ch3.json`) |
| **Intro** | The lesson intro card, "What is X?" in about a minute, above the step bar. "Got it" records it. | `content/courses/<course>/intros/<lesson id>.json` (`sql-3-2.json`) |

Both count for completion like any step (`lib/lessons/steps.js`: `INTRO_STEPS`, `barSteps`; the server records them in
`app/lessons/steps.py` like Watch and Understand: reading is not checked by `POST /done`). A lesson finished before
stays finished. Loader: `src/lib/lessons/extras/intros.js` (`loadLessonIntros` gives `{ lessonIntro, topicIntro }`;
merge them into the lesson's extras). Rules: `introValidate.js`; tests: `intros.test.js` (SQL: every chapter has a topic
intro and every lesson an intro card). Plain, simple English for freshers; ideas only from earlier lessons. After adding
or changing one, run `cd backend && uv run python scripts/lesson_extras.py` (it records which lessons have them).

### A lesson intro card

```json
{
  "lesson": "sql-3-2",
  "name": "INNER JOIN",
  "definition": "One line: what it is.",
  "when": "One line: when you use it.",
  "picture": { "...": "a picture, below" },
  "example": "A real example a fresher knows.",
  "needs": ["sql-3-1"],
  "usedIn": "Where it is used for real."
}
```

The card is headed "What is <name>?". `needs` ("You need") is 1 or 2 lesson ids of the same course, each **earlier**
in course order (only the course's first lesson has none). The words of name, definition, when, example, usedIn and the
picture's caption are at most 170 (about a minute). No links out.

### A topic intro

```json
{
  "chapter": "sql-ch3",
  "name": "Joins",
  "what": "One line: what is it?",
  "why": ["1 to 4 lines: why we need it."],
  "example": "A real-life example.",
  "picture": { "...": "See it: small tables with lines for the matches, the result and the SQL (sql is required)" },
  "types": [{ "name": "LEFT JOIN", "line": "One line each.", "picture": { "...": "optional, where a small diagram fits" } }],
  "keywords": [{ "word": "foreign key", "meaning": "A column that holds another table's key." }]
}
```

1 to 8 types, 3 to 10 key words. **In this chapter** (the lessons and the grand assignment) is not in the file: the page
lists the chapter's lessons from `course.json`.

### A picture

Data, drawn by the SQL scene engine (`lib/lessons/engine.js` via `lib/lessons/extras/picture.js`), never an image file:

```json
{
  "tables": [{ "name": "students", "columns": [["id", "INTEGER"], ["name", "TEXT"]], "rows": [[1, "Asha"]] }],
  "show": ["students"],
  "sql": "SELECT ...",
  "result": { "columns": ["name"], "rows": [["Asha"]] },
  "ordered": false,
  "links": [[["students", 0], ["submissions", 1]]],
  "marks": [{ "table": "students", "rows": [0], "as": "match" }],
  "caption": "One line under the picture."
}
```

1 to 3 tables of at most 6 rows and 5 columns. `show` (default: all) picks the tables drawn; `links` draw lines between
rows; `marks` use the engine's marks (`match`, `miss`, `lit`, `dim`, `out`, `stale` ...; `"result"` is the result
table). The tests run `sql` in sql.js on the picture's tables: it must run, and `result` must be exactly its rows (in
order when `ordered`). An unknown table, row or column fails like a lesson step.

## Grand assignments and the course exam (PR L3)

Each chapter can end with a **grand assignment** (one bigger task on the whole chapter), and each course can have a
**course exam**. Both are checked on the nm7 server, never in the browser: no app code imports these files (a test
fails if one does). `cd backend && uv run python scripts/lesson_extras.py` copies them to
`backend/app/lessons/course_tests.json`; the server sends the questions without their answers or solutions.

| What | Where |
|---|---|
| A chapter's grand assignment | `content/courses/<course>/grand/<chapter id>.json` (SQL: all 10 chapters) |
| A course's exam bank | `content/courses/<course>/exam.json` (SQL: 53 questions, 39 multiple choice and 14 practical) |
| The format, as made-up test data | `src/lib/lessons/exam/fixtures/sql-sample-bank.json` (tests only, never live) |
| Rules and tests | `src/lib/lessons/extras/examValidate.js`, `exam.test.js`; backend `tests/test_course_exams.py` |
| Server rules (paper, marks, time, tries) | `backend/app/lessons/exam_rules.py`, endpoints in `exams.py` |

### Grand assignment

```json
{
  "chapter": "sql-ch2",
  "title": "Orders that need a call",
  "engine": "sql",
  "prompt": "What to build, in plain words.",
  "tables": [{ "name": "orders", "columns": [["id", "INTEGER"], ["status", "TEXT"]], "rows": [[1, "unpaid"]] }],
  "starter": "SELECT ...;",
  "solution": "SELECT ...;",
  "checks": [{ "label": "Finds a missing phone with IS NULL", "type": "uses", "pattern": "\\bis\\s+null\\b" }]
}
```

It has its own `tables` (lesson format) and the same check types as an Assignment. Every check must pass on `solution`
and the `starter` must fail one: the tests run both in sql.js and again in the server's SQLite. Passing it once gives
10 points (source "lesson", item `grand:<chapter>`, once per chapter ever).

### Course exam bank

```json
{
  "course": "sql",
  "settings": {
    "minutes": 75,
    "count": 30,
    "practicalMarks": 2,
    "mix": [{ "chapters": ["sql-ch1", "sql-ch2"], "mcq": 8, "practical": 2 }]
  },
  "questions": [
    { "id": "sql-ch1-m1", "chapter": "sql-ch1", "type": "mcq", "q": "The question?", "options": ["A", "B", "C"], "answer": 1 },
    { "id": "sql-ch2-p1", "chapter": "sql-ch2", "type": "practical", "engine": "sql", "prompt": "...", "tables": [], "starter": "", "solution": "...", "checks": [] }
  ]
}
```

Rules (checked by the tests):

- **40 to 60 questions**, each tagged with a `chapter` of the course and a unique `id`.
- **Multiple choice** (`mcq`): 2 to 5 different options and **exactly one right answer** (`answer`: one option index).
  1 mark each.
- **Practical** (`practical`): a task like a grand assignment (own `tables`, `starter`, `solution`, `checks`; the
  solution passes every check, the starter fails one). `practicalMarks` marks each, only when every check passes.
- **settings**: `minutes` 60 to 90; `count` questions per paper; `mix`: rules of chapters with how many multiple-choice
  and practical questions each paper takes from them. The rules add up to `count`, no chapter is in two rules, every
  question's chapter is in one, and each rule's pool has more questions than it takes, so each try gets a different
  mix (the questions used least in my earlier tries come first).
- **Pass mark 85%** (marks x 100 >= 85 x total: 84.9% fails, 85.0% passes). **3 tries** in all, **24 hours** from the
  end of one to the start of the next, none after a pass. The server keeps the time: answers later than the deadline
  are refused and the try is submitted at its deadline. A failed try lists the chapters to revise (most wrong first).
  The right answers are never shown, not even after a try.
- **Certificate**: for a course with an exam bank, passing the exam earns the course certificate, with a verify code
  (`/verify/<code>`); courses without one keep the old rule (every lesson and chapter quiz). A certificate earned the
  old way before the exam went live stays valid: the server stores that moment at its first start with the course's
  exam bank (settings `course_exam_live_at.<course>`, never overwritten), so no date goes in the bank. A lesson added
  later (SQL 8.3, `catalog.ADDED_LATER`, settings `sql_lesson_8_3_live_at`) is not asked of an old-way certificate
  whose other lessons were all done before it went live; the server checks both stored times. The pass gives 25 points (item `exam:<course>`, once per course ever).
