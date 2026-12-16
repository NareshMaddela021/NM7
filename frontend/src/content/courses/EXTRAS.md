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

### Rules (checked by the tests)

- `lesson` is the file's own lesson id, and the lesson file exists.
- **Cheat sheet**: at least 1 key point, 1 syntax line (`code`, optional `note`) and 1 Common mistake (`mistake`,
  `fix`). It fits on one page: keep it to about 5 key points, 4 syntax lines and 3 mistakes. The PDF download is
  made in the browser from these same words.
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
