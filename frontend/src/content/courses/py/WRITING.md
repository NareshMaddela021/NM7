# Writing the Python course (PLAN PY)

This guide is for everyone who writes Python course content. Follow it exactly: the tests check most of it
(`src/lib/pycourse/*.test.js`). Sample lesson 4.2 `for and range` in the approved plan is the pattern for every lesson.

## 0. Who we write for

College students who have never written code, from every branch (CSE and non-CSE), Telugu-first.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "విలువను దాచుకునే పెట్టె", "en": "variable", "meaning": "A named box that holds one value." }`. The
  course shows them in a New words box in the step-through and on the cheat sheet. In step text, say the idea in plain
  words first and give the English term only in the last (name) step.
- Indian-neutral examples: Asha, Ravi, Priya, Kiran; rupees, trains, cricket scores, exam marks, college IDs.
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- **Nothing before its lesson.** A lesson may only use what was taught in it or earlier (course order is
  `content/pycourse/order.json`). `src/lib/pycourse/rule2.js` lists the ideas the tests can see in code (print from
  1.1, comments 1.3, variables 2.1, maths 2.2, len 2.3, input 2.4, int/float/str 2.5, comparisons and True/False 3.1,
  if/else 3.2, elif 3.3, and/or/not 3.4, while 4.1, for/range 4.2, break/continue 4.3, indexing 5.1, string methods
  5.2, `in` 5.3, f-strings 5.4, lists 6.1, ...). Code in prose goes in `backticks` and is checked too. Keep to the
  ones it cannot see by hand: no condition inside a condition before 3.5, no loop inside a loop before 4.5.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/pycourse/order.json` |
| Step-through (Understand) and new words | `content/courses/py/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/py/extras/<id>.json` |
| Intro card, 10 problems, the assignment | `content/pycourse/lessons/<id>.json` |
| Grand assignment of chapter n (not chapter 0) | `content/pycourse/grand/py-ch<n>.json` |
| Chapter quiz of chapter n | `content/courses/py/quizzes/py-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here | `content/pycourse/start/*.json` |

Lesson ids are `py-<chapter>-<n>` (`py-2-4` is 2.4 input). Chapter 0's lessons are numbered 0.3 to 0.7 (Start here is
0.1 and 0.2) and their ids are `py-0-3` to `py-0-7`. A lesson is finished when its course file has `"finished": true`;
then all three of its files are checked.

## 2. The step-through (`content/courses/py/lessons/<id>.json`)

```json
{
 "id": "py-2-1", "course": "py", "chapter": 2, "n": 1, "title": "Variables", "minutes": 5, "video": null,
 "goal": "One line: what the student can do after this lesson.",
 "words": [{ "te": "...", "en": "variable", "meaning": "..." }],
 "programs": {
  "main": { "code": "price = 40\nqty = 3\ntotal = price * qty\nprint(total)\n", "input": "" },
  "trap": { "code": "the same program with exactly ONE line wrong (the common mistake)" }
 },
 "steps": [
  { "stage": "picture", "label": "concept", "title": "...", "text": "...", "trace": [0, 0] },
  { "stage": "animation", "label": "guess", "title": "...", "text": "...", "trace": [1, 1], "reveal": [2, 2],
    "guess": { "question": "...", "options": ["...", "..."], "answer": 1, "right": "...", "wrong": "..." } },
  { "stage": "code", "label": "mistake", "run": "trap", "title": "...", "text": "...", "trace": [0, 3] },
  { "stage": "name", "label": "concept", "title": "...", "text": "...", "trace": [3, 3] }
 ],
 "keyPoints": ["3 to 6 short lines"],
 "recap": ["2 to 4 short lines"]
}
```

- 4 to 7 steps. `stage` goes picture, animation, code, name (each step's stage is the same as or after the one
  before; the last step is `name`). `label`: concept, result, guess (exactly one, with `guess` and `reveal`), mistake
  (exactly one from chapter 1, with `"run": "trap"`).
- **Frames are never typed by hand** (chapter 1 on). `programs.main` is the lesson's one example, short (3 to 10
  lines). Run it to see its moments: `node scripts/py-steps.mjs --show 'x = 1\nprint(x)' 'typed input'`. Each line
  of that list is one moment (0, 1, 2, ...). A step's `trace: [from, to]` plays those moments; a guess's
  `reveal: [from, to]` plays after the student answers. Then `node scripts/py-steps.mjs py-2-1` records `code` and
  `frames` into the file. `programs.trap` has the same number of lines as `main` with one line different.
- Chapter 0 has no Python: no `programs`, no `code`, no mistake step needed. Each step carries its own `frames`, by
  hand: `[{ "line": null, "vars": [], "checks": 0, "views": [VIEW] }]`, where VIEW is a picture:
  `{ "kind": "cards", "name": "Making tea", "items": ["Boil water", "Add tea leaves", "..."], "cur": 1 }` (numbered
  step cards; `cur` lights one, `missing` shows one as ?, `done` ticks some) or
  `{ "kind": "flow", "name": "...", "nodes": [{ "id": "a", "shape": "start", "text": "Start" }, { "id": "b",
  "shape": "io", "text": "Read the PIN" }, { "id": "c", "shape": "decision", "text": "Is the PIN right?" }, ...],
  "edges": [{ "from": "a", "to": "b" }, { "from": "c", "to": "d", "label": "Yes" }, { "from": "c", "to": "e",
  "label": "No" }], "cur": "b" }` (shapes: start, end, step, io, decision). Several frames in a step play as an
  animation. A guess step also has `revealFrames` by hand.

## 3. Cheat sheet and quiz (`content/courses/py/extras/<id>.json`)

```json
{
 "lesson": "py-2-1",
 "cheatSheet": {
  "keyPoints": ["3 to 6 lines"],
  "syntax": [{ "code": "city = \"Pune\"\nprint(city)", "note": "what it shows and why" }],
  "mistakes": [{ "mistake": "...", "fix": "..." }]
 },
 "quiz": [{ "q": "...", "options": ["...", "...", "...", "..."], "answer": 2, "explain": "..." }]
}
```

- One page: 3 to 6 key points, 1 to 5 syntax examples (Chapter 0 lessons 0.3 to 0.6: plain numbered steps or a flowchart in words, no code), 1 to 3 mistakes.
- **A cheat sheet example is never a practice answer.** Use different values and a different task than any
  practice problem of the same lesson (`lib/lessons/cheatSheetLeak.test.js` fails when a cheat sheet line matches a
  solution line).
- Quiz: exactly 5 MCQs, 3 or 4 options each, one right answer (spread `answer` across positions), `explain` says why.
  All 5 must be right to pass, so make them fair: one idea each, no trick wording.

## 4. Problems (`content/pycourse/lessons/<id>.json`)

```json
{
 "lesson": "py-2-4", "finished": true,
 "intro": { "picture": { "caption": "..." }, "example": "an everyday example", "name": "what it is called",
            "definition": "one line", "usedIn": "where it is used" },
 "questions": [ 10 practice problems, then 1 assignment ]
}
```

A problem:

```json
{
 "id": "py-2-4-q1", "display": "2.4.1", "kind": "practice", "level": "Easy",
 "title": "Greet by name",
 "prompt": "Read a name and print Hello, then the name.",
 "type": "program",
 "tests": [{ "in": "Asha\n", "out": "Hello Asha" }, { "in": "Ravi\n", "out": "Hello Ravi" }, ...],
 "examples": [{ "test": 0, "why": "..." }, { "test": 1, "why": "..." }, { "test": 2, "why": "..." }],
 "hints": { "idea": "...", "approach": "...", "outline": "..." },
 "tutorial": { "steps": ["2 to 6 steps of the idea"], "why": "Why it works. O(1) time and O(1) memory." },
 "mistake": { "text": "optional: a common slip", "why": "..." },
 "solution": { "python": "name = input()\nprint(\"Hello\", name)\n" },
 "starter": { "python": "# Read the name, then print the greeting\n" }
}
```

- Ids `<lesson>-q1` to `-q10`, the assignment `-q11`; display `2.4.1` ... `2.4.10`, the assignment `Assignment 2.4`.
- Levels in order: chapters 1 to 3: 6 Easy, 3 Medium, 1 Hard. Chapters 4 to 14: 4 Easy, 4 Medium, 2 Hard.
- Problems are whole programs (`"type": "program"`) until 8.2 (functions). Output is compared line by line,
  ignoring trailing spaces.
- **Examples and hidden tests.** A program that reads input has at least 5 tests: 3 are the examples, the rest are
  hidden edge cases (0, 1, an empty or one-letter text, a large number, a negative number, as the task allows).
- **Before input (lessons 2.1 to 2.3): given values.** The program is given its values: `"given": ["price",
  "qty"]` and each test's `in` gives them one per line, in that order: `"in": "price = 40\nqty = 3"`. The runner
  puts them in front of the student's first line, so the student writes code that uses `price` and `qty`. Values
  are a number or a quoted text. The starter says so in a comment: `# price and qty are given to you`. Same
  example and hidden-test rule as input (at least 5 tests). Do not reassign the given names in the solution.
- **Chapter 1 (before variables):** a program that is given nothing and reads nothing has one right output: exactly
  1 test and 1 example. Prefer tasks where the student changes, fixes or adds print lines.
- The starter fails at least one test (an empty program with a comment is fine; for a "fix it" task the starter is
  the broken program). The solution passes every test (`solutions.test.js` runs both in python3).
- `tutorial.why` names the time and the memory: `O(1) time and O(1) memory` (beginners: a short plain sentence before it).
- Hints: idea (what to think about), approach (which tool), outline (the steps in words, not the code).
- The assignment combines this lesson with earlier ones and uses only what was taught before. It is Medium or Hard.

### Files (Chapters 10 and 11)

A program can be given files that are ready before it runs, and can write a file that is then checked.
- `"files": { "marks.txt": "82\n67\n" }` on the problem: written into a fresh empty folder before each test runs
  (names end in .txt, .csv or .py; a .py file is a module the program can import, 11.4). A test can give its own
  `"files"` instead (hidden tests use other contents: an empty file, one line, many lines).
- `"outFile": "report.txt"`: the file the program writes (10.2 on). After the run it is read back and added to the
  output under the line `--- report.txt ---`, so each test's `out` is what the program prints, then that line, then
  the file's lines. A program that does not make the file fails with "your program did not make the file report.txt".
- Each example shows its input and then each file (File marks.txt, then its text); the Testcase tab shows them too.
- The step-through can use files the same way: `"programs": { "main": { "code": "...", "files": { ... } } }`.
- Nothing random and nothing that depends on today's date in any test output (random: use random.seed(n) given in the
  problem, or check only what does not change; datetime: build dates from numbers the test gives).

## 5. Chapter 0 exercises

Lessons 0.3 to 0.6 have exactly 6 exercises (Easy or Medium) and no assignment, with at least one of each type. No
code anywhere in Chapter 0 (no brackets, braces or equals signs in exercise text).

```json
{ "id": "py-0-4-q1", "display": "0.4.1", "kind": "practice", "level": "Easy", "type": "order",
  "title": "Make a cup of tea", "prompt": "Put the steps in order.",
  "steps": ["the steps in the RIGHT order (the page mixes them up)"], "hint": "...", "explain": "..." }
{ "type": "missing", "steps": ["all steps, right order"], "gap": 2, "options": ["3 or 4 choices"], "answer": 1, ... }
{ "type": "flow", "flow": { "nodes": [...], "edges": [...] }, "blank": "c", "options": [...], "answer": 0, ... }
```

For `missing`, `options[answer]` is the step at `gap`. For `flow`, `options[answer]` is the blank node's text; a
decision node has one Yes and one No edge.

Lesson 0.7 (Your first time in the editor) has 10 tiny typing tasks (6 Easy, 3 Medium, 1 Hard), each a program with
1 test whose prompt shows the exact line to type ("Type `print("Hello")` and press Run"); later tasks fix a typo in
the starter. They may use `print` (copied) even though print is taught in 1.1; nothing else.

## 6. Grand assignments and chapter quizzes

- Grand assignment (chapters 1 to 14): `{ "chapter": "py-ch2", "finished": true, "problem": { "id": "py-ch2-grand",
  "display": "Grand assignment 2", "kind": "grand", ... } }`. A bigger problem using the whole chapter (and earlier).
- Chapter quiz: `{ "id": "py-q2", "course": "py", "chapter": 2, "title": "Chapter 2 quiz: Values and variables",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions (like every nm7 chapter quiz) spread over the chapter's lessons, no answers in the file. The answers go in
  `backend/app/lessons/quiz_keys.json` under `quizzes.py-q2`: `[{ "answer": 1, "why": "..." }]`, one per question.

## 7. Checks

```
node scripts/py-steps.mjs <id>            # record the step-through frames
npx vitest run src/lib/pycourse src/lib/lessons/cheatSheetLeak.test.js
```
