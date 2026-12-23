# Writing the JavaScript course

This guide is for everyone who writes JavaScript course content. Follow it exactly: the tests check most of it
(`src/lib/jscourse/*.test.js`). The course is built the same way as the Python course (`content/courses/py/WRITING.md`);
where the two differ, this file says so.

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
  `content/jscourse/order.json`). `src/lib/jscourse/rule2.js` lists the ideas the tests can see in code
  (console.log 1.1, comments 1.3, let/const 2.1, maths 2.2, .length and template literals 2.3, prompt 2.4,
  Number()/String()/typeof 2.5, null/undefined/NaN 2.6, comparisons and true/false 3.1, if/else 3.2, else if 3.3,
  && || ! 3.4, switch and break 3.5, ? : 3.6, while 4.1, for 4.2, continue 4.3, Math.max/min 4.4, index and slice
  5.1, string methods 5.2, for..of 5.3, arrays and join 6.1, push/pop/shift/unshift/splice 6.3, sort 6.5, arrays
  inside arrays 6.6, objects 7.1, for..in and Object.keys 7.2, Map and Set 7.4, JSON 7.5, function 8.1, return 8.2,
  default parameters 8.3, arrow functions 8.4, recursion 8.6, try/catch 9.2, throw 9.3, map and forEach 10.1, filter
  10.2, reduce 10.3, find/some/every 10.4, spread and destructuring 10.5, class/constructor/this/new 11.1,
  extends/super 11.3, document 12.1, querySelector 12.2, textContent/style 12.3, addEventListener 12.4, createElement
  12.5, setTimeout 13.1, Promise and .then 13.2, async/await 13.3, fetch 13.4). Code in prose goes in `backticks` and
  is checked too. Keep to the ones it cannot see by hand: no condition inside a condition before 3.5 (as Python), no
  `break` inside a loop before 4.3 (switch teaches break in 3.5), no loop inside a loop before 4.5, `this` in a
  method from 11.2.
- Use `let` and `const` only, never `var`. Use `===` and `!==`, never `==` and `!=` (say why once, in 3.1).

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/jscourse/order.json` |
| Step-through (Understand) and new words | `content/courses/js/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/js/extras/<id>.json` |
| Intro card, 10 problems, the assignment | `content/jscourse/lessons/<id>.json` |
| Grand assignment of chapter n (not chapter 0) | `content/jscourse/grand/js-ch<n>.json` |
| Chapter quiz of chapter n | `content/courses/js/quizzes/js-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here | `content/jscourse/start/*.json` |

Lesson ids are `js-<chapter>-<n>` (`js-2-4` is 2.4 Getting input). Chapter 0's lessons are numbered 0.3 to 0.7 (Start
here is 0.1 and 0.2) and their ids are `js-0-3` to `js-0-7`. A lesson is finished when its course file has
`"finished": true`; then all three of its files are checked. When a chapter is finished, add its quiz id
(`"quiz": "js-q<n>"`) to that chapter in `content/courses/js/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course js` so the server knows the new lessons' answers.

## 2. The step-through (`content/courses/js/lessons/<id>.json`)

```json
{
 "id": "js-2-1", "course": "js", "chapter": 2, "n": 1, "title": "let and const", "minutes": 5, "video": null,
 "goal": "One line: what the student can do after this lesson.",
 "words": [{ "te": "...", "en": "variable", "meaning": "..." }],
 "programs": {
  "main": { "code": "const price = 40;\nconst qty = 3;\nconst total = price * qty;\nconsole.log(total);\n", "input": "" },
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
  lines). Run it to see its moments:
  `node scripts/js-steps.mjs --show 'let x = 1\nconsole.log(x)' 'typed input'`. Each line of that list is one
  moment (0, 1, 2, ...): one statement outside functions (a function call is one moment; a `while` test and a `for`
  loop's update are a moment each time round). A step's `trace: [from, to]` plays those moments; a guess's
  `reveal: [from, to]` plays after the student answers. Then `node scripts/js-steps.mjs js-2-1` records `code` and
  `frames` into the file (`node scripts/js-steps.mjs --check` checks every file). `programs.trap` has the same number
  of lines as `main` with one line different.
- What a frame shows: the line, the program's `let` / `const` names (in the order they are declared) with their
  values, and the screen (what `console.log` printed; an error the program stops on is the last frame's error, like
  `Line 3: TypeError: ...`). `prompt()` reads `input` a line at a time; its message is not shown on the screen.
- Everything recorded must be the same on every run: `Math.random` is seeded and `Date` is fixed at 1 January 2026,
  so do not print either. `setTimeout` runs on a pretend clock (no waiting). `fetch` (13.4) never goes to the
  network: give the answer in the program, `"main": { "code": "...", "fetch": { "https://...": { "the": "JSON" } } }`
  (a URL not in the map fails like a network error).
- Chapter 12 (a web page) cannot be recorded here: there is no page in the recorder. Its steps carry their frames by
  hand, like Chapter 0 (below): a `console` view with the lines you want shown, or a picture.
- Chapter 0 has no JavaScript: no `programs`, no `code`, no mistake step needed. Each step carries its own `frames`,
  by hand: `[{ "line": null, "vars": [], "checks": 0, "views": [VIEW] }]`, where VIEW is a picture:
  `{ "kind": "cards", "name": "Making tea", "items": ["Boil water", "Add tea leaves", "..."], "cur": 1 }` (numbered
  step cards; `cur` lights one, `missing` shows one as ?, `done` ticks some) or
  `{ "kind": "flow", "name": "...", "nodes": [{ "id": "a", "shape": "start", "text": "Start" }, { "id": "b",
  "shape": "io", "text": "Read the PIN" }, { "id": "c", "shape": "decision", "text": "Is the PIN right?" }, ...],
  "edges": [{ "from": "a", "to": "b" }, { "from": "c", "to": "d", "label": "Yes" }, { "from": "c", "to": "e",
  "label": "No" }], "cur": "b" }` (shapes: start, end, step, io, decision). Several frames in a step play as an
  animation. A guess step also has `revealFrames` by hand. Lessons 0.3, 0.4 and 0.6 are the same as the Python
  course's (`content/courses/py/lessons/py-0-3.json` and so on): copy them and change only the ids and any word
  Python.

## 3. Cheat sheet and quiz (`content/courses/js/extras/<id>.json`)

```json
{
 "lesson": "js-2-1",
 "cheatSheet": {
  "keyPoints": ["3 to 6 lines"],
  "syntax": [{ "code": "const city = \"Pune\";\nconsole.log(city);", "note": "what it shows and why" }],
  "mistakes": [{ "mistake": "...", "fix": "..." }]
 },
 "quiz": [{ "q": "...", "options": ["...", "...", "...", "..."], "answer": 2, "explain": "..." }]
}
```

- One page: 3 to 6 key points, 1 to 5 syntax examples (JavaScript only: no `langs`; Chapter 0 lessons 0.3 to 0.6:
  plain numbered steps or a flowchart in words, no code), 1 to 3 mistakes.
- **A cheat sheet example is never a practice answer.** Use different values and a different task than any
  practice problem of the same lesson (`lib/lessons/cheatSheetLeak.test.js` fails when a cheat sheet line matches a
  solution line).
- Quiz: exactly 5 MCQs, 3 or 4 options each, one right answer (spread `answer` across positions), `explain` says why.
  All 5 must be right to pass, so make them fair: one idea each, no trick wording.

## 4. Problems (`content/jscourse/lessons/<id>.json`)

```json
{
 "lesson": "js-2-4", "finished": true,
 "intro": { "picture": { "caption": "..." }, "example": "an everyday example", "name": "what it is called",
            "definition": "one line", "usedIn": "where it is used" },
 "questions": [ 10 practice problems, then 1 assignment ]
}
```

A problem:

```json
{
 "id": "js-2-4-q1", "display": "2.4.1", "kind": "practice", "level": "Easy",
 "title": "Greet by name",
 "prompt": "Read a name and print Hello, then the name.",
 "type": "program",
 "tests": [{ "in": "Asha\n", "out": "Hello Asha" }, { "in": "Ravi\n", "out": "Hello Ravi" }, ...],
 "examples": [{ "test": 0, "why": "..." }, { "test": 1, "why": "..." }, { "test": 2, "why": "..." }],
 "hints": { "idea": "...", "approach": "...", "outline": "..." },
 "tutorial": { "steps": ["2 to 6 steps of the idea"], "why": "Why it works. O(1) time and O(1) memory." },
 "mistake": { "text": "optional: a common slip", "why": "..." },
 "solution": { "javascript": "const name = prompt();\nconsole.log(\"Hello \" + name);\n" },
 "starter": { "javascript": "// Read the name, then print the greeting\n" }
}
```

- Ids `<lesson>-q1` to `-q10`, the assignment `-q11`; display `2.4.1` ... `2.4.10`, the assignment `Assignment 2.4`.
- Levels in order: chapters 1 to 3: 6 Easy, 3 Medium, 1 Hard. Chapters 4 to 14: 4 Easy, 4 Medium, 2 Hard.
- **Input is `prompt()`.** Each call gives the next line of the test's `in` as text (without the newline), and `null`
  when there are no lines left. Its message is not printed and not compared, so `prompt("Your name?")` and `prompt()`
  give the same output; write the message when it helps the student read the code. A number is read with
  `Number(prompt())` (2.5); before 2.5 read only text. Several values on one line: `prompt().split(" ")` (from 5.2).
- **Output is `console.log`.** Output is compared line by line, ignoring trailing spaces. `console.log(a, b)` puts one
  space between them, as in the browser; arrays and objects print the way Node prints them (`[ 1, 2, 3 ]`), so before
  printing an array join it (`a.join(" ")`) unless the lesson is about how arrays print.
- Problems are whole programs (`"type": "program"`) until 8.2 (functions). From 8.2 a problem can be a function:
  `"type": "function", "fn": "addMarks", "params": [{ "name": "a", "type": "int" }], "returns": "int"`, tests
  `[[[args...], expected], ...]`, and the solution defines `function addMarks(...)` (or `const addMarks = ...`, from
  8.4). Names are camelCase.
- **Examples and hidden tests.** A program that reads input has at least 5 tests: 3 are the examples, the rest are
  hidden edge cases (0, 1, an empty or one-letter text, a large number, a negative number, as the task allows).
- **Before input (lessons 2.1 to 2.3): no input.** The JavaScript course has no given values: a program before 2.4
  sets its own values with `const` and has exactly 1 test and 1 example (one right output). Prefer tasks where the
  student changes, fixes or adds lines of a starter that already has the values.
- **Chapter 1 (before variables):** a program that reads nothing has one right output: exactly 1 test and 1 example.
  Prefer tasks where the student changes, fixes or adds console.log lines.
- The starter fails at least one test (an empty program with a comment is fine; for a "fix it" task the starter is
  the broken program). The solution passes every test (`solutions.test.js` runs both, with the same runner the
  browser uses).
- `tutorial.why` names the time and the memory: `O(1) time and O(1) memory` (beginners: a short plain sentence before it).
- Hints: idea (what to think about), approach (which tool), outline (the steps in words, not the code).
- The assignment combines this lesson with earlier ones and uses only what was taught before. It is Medium or Hard.
- Nothing random and nothing that depends on today's date in any test output.
- Chapters 12 and 13 (web pages, async, fetch): a problem with `"web": true` runs on `lib/coding/harnessWebJs.js`.
  - A page: `"files": { "index.html": "<h1 id=\"title\">...</h1> ..." }` (the body is enough; up to 3000 characters).
    Each test's `in` is what the student does on the page after the script ran, one per line: `click #add`,
    `type #item Milk` (the field's value, then an input event), `change #size L` (a select; `on` / `off` for a
    checkbox), `press #item Enter` (keydown), `submit #form`. With `"outFile": "index.html"` the output ends with
    `--- index.html ---` and the page as tidy lines (one element per line, indented two spaces a level, an element
    with only text on one line, `style="color: red;"` and form values shown): run the solution to get them, never
    write them by hand. A test may have its own `files` (another page). Without a page, `prompt()` reads as always.
  - Timers run on a pretend clock (no waiting, in time order) and top-level `await` works.
  - `fetch` answers only from `"fetch": { "https://jsonplaceholder.typicode.com/users/1": { ...JSON } }` (the
    problem's, or a test's own); any other address fails with `TypeError: Failed to fetch`. A value
    `{ "status": 404, "body": {} }` answers with that status. That one free public API (no key) is the only address
    a problem or lesson may name: the lessons say students can open it in their own browser, the tests never need
    the internet.
  - The step-through of a Chapter 12 lesson: `programs.main.page` is its page, and each moment shows a second screen,
    "page", with the page as it is then. Clicks happen after a program ends, so explain a handler in the step text and
    keep the recorded program to what runs from top to bottom (it may call the handler function itself).

## 5. Chapter 0 exercises

Lessons 0.3 to 0.6 have exactly 6 exercises (Easy or Medium) and no assignment, with at least one of each type. No
code anywhere in Chapter 0 (no brackets, braces or equals signs in exercise text).

```json
{ "id": "js-0-4-q1", "display": "0.4.1", "kind": "practice", "level": "Easy", "type": "order",
  "title": "Make a cup of tea", "prompt": "Put the steps in order.",
  "steps": ["the steps in the RIGHT order (the page mixes them up)"], "hint": "...", "explain": "..." }
{ "type": "missing", "steps": ["all steps, right order"], "gap": 2, "options": ["3 or 4 choices"], "answer": 1, ... }
{ "type": "flow", "flow": { "nodes": [...], "edges": [...] }, "blank": "c", "options": [...], "answer": 0, ... }
```

For `missing`, `options[answer]` is the step at `gap`. For `flow`, `options[answer]` is the blank node's text; a
decision node has one Yes and one No edge.

Lesson 0.7 (Your first time in the editor) has 10 tiny typing tasks (6 Easy, 3 Medium, 1 Hard), each a program with
1 test whose prompt shows the exact line to type ("Type `console.log("Hello");` and press Run"); later tasks fix a
typo in the starter. They may use `console.log` (copied) even though it is taught in 1.1; nothing else.

## 6. Grand assignments and chapter quizzes

- Grand assignment (chapters 1 to 14): `{ "chapter": "js-ch2", "finished": true, "problem": { "id": "js-ch2-grand",
  "display": "Grand assignment 2", "kind": "grand", ... } }`. A bigger problem using the whole chapter (and earlier).
- Chapter quiz: `{ "id": "js-q2", "course": "js", "chapter": 2, "title": "Chapter 2 quiz: Values and variables",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions (like every nm7 chapter quiz) spread over
  the chapter's lessons, no answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under
  `quizzes.js-q2`: `[{ "answer": 1, "why": "..." }]`, one per question.
- The final exam (85% to pass, 3 tries, 24 hours between) is drawn from the finished chapters; nothing to write.

## 7. Checks

```
node scripts/js-steps.mjs <id>            # record the step-through frames
node scripts/js-steps.mjs --check         # every step-through is what the runs give
npx vitest run src/lib/jscourse src/lib/lessons/cheatSheetLeak.test.js
cd ../backend && uv run python scripts/dsacourse_keys.py --course js && uv run python scripts/lesson_extras.py
```
