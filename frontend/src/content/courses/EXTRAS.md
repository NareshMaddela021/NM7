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
