# Writing the Prompt engineering course

This guide is for everyone who writes Prompt engineering course content. Follow it exactly: the tests check most of
it (`src/lib/pecourse/*.test.js`). The course is built on the same engine as the Python and JavaScript courses
(`content/courses/py/WRITING.md`, `content/courses/js/WRITING.md`); where they differ, this file says so.

## 0. Who we write for

College students who have never used AI, from every branch (CSE and non-CSE), Telugu-first.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "AI కి మనం ఇచ్చే సూచన", "en": "prompt", "meaning": "The message you send to an AI." }`. The course shows
  them in a New words box in the step-through and on the cheat sheet.
- Indian-neutral examples: Asha, Ravi, Priya, Kiran; rupees, trains, cricket scores, exam marks, college IDs.
  Companies are always made up ("Name (a made-up ...)"); emails use example.com, phones 9000000000-style numbers.
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- **Nothing before its lesson.** A lesson may only use what was taught in it or earlier (course order is
  `content/pecourse/order.json`). The key ideas: 2.1 Role, Task, Context, Format; 2.4 user data goes inside tags;
  3.2 the few-shot pattern; 5.2 a schema with keys, types and null when missing; 6.4 user text is data, not
  instructions; 8.2 rubric scoring.
- No AI is ever called. Never ask students for an API key, an account or a payment. Never ask them to paste personal
  or customer data into a prompt.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/pecourse/order.json` |
| Step-through (Understand) and new words | `content/courses/pe/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/pe/extras/<id>.json` |
| Intro card, 10 practice items, the assignment | `content/pecourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/pe/quizzes/pe-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 and 0.2, two videos) | `content/pecourse/start/*.json` |

Lesson ids are `pe-<chapter>-<n>` (`pe-2-1` is 2.1 The four parts of a good prompt). There is no Chapter 0 and no
quick check: Start here is 0.1 and 0.2, then Chapter 1. There are no grand assignments. A lesson is finished when its
course file has `"finished": true`; then all three of its files are checked. When a chapter is finished, add its quiz
id (`"quiz": "pe-q<n>"`) to that chapter in `content/courses/pe/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course pe` so the server knows the new lessons' answers.

## 2. Cheat sheet and quiz (`content/courses/pe/extras/<id>.json`)

As the Python course: 3 to 6 key points, 1 to 5 examples (a prompt, or in Chapter 7 Python), 1 to 3 mistakes, and
exactly 5 MCQs with 3 or 4 options, one right answer and an `explain`. A cheat sheet example is never a practice
answer: use a different task than any practice item of the same lesson.

## 3. Practice items (`content/pecourse/lessons/<id>.json`)

```json
{
 "lesson": "pe-2-1", "finished": true,
 "intro": { "picture": { "caption": "..." }, "example": "an everyday example", "name": "what it is called",
            "definition": "one line", "usedIn": "where it is used" },
 "questions": [ 10 practice items, then 1 assignment ]
}
```

- Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `2.1.1` ... `2.1.10`, the assignment
  `Assignment 2.1`. Levels in order: 4 Easy, 4 Medium, 2 Hard (as Python); the assignment is Medium or Hard and combines
  the lesson with earlier ones (2.1's asks for "use only these facts", from 1.5).
- The pattern to copy is lesson 2.1 (`pe-2-1`, all three files).

### A prompt challenge (Chapters 1 to 6 and 8 to 10)

```json
{
 "id": "pe-2-1-q1", "display": "2.1.1", "kind": "practice", "level": "Easy", "type": "prompt",
 "title": "Ask for a leave email",
 "prompt": "The task, in 1 to 3 sentences: what the student's prompt must get the AI to do.",
 "output": "The shape of a good answer, in words.",
 "samples": ["sample input 1", "sample input 2"],
 "examples": [{ "input": "...", "answer": "...", "explain": "..." }, { ... }, { ... }],
 "mustHaves": [{ "id": "role", "text": "Gives the AI a role", "hint": "...", "concepts": [["you are", "act as"]] }],
 "hints": ["3 hints, from a nudge to almost the answer"],
 "tutorial": { "steps": ["2 to 6 steps"], "why": "Why the model prompt works." },
 "reference": "The model prompt: short and strong, meets all 5 must-haves.",
 "refTokens": 0,
 "mistake": "One line: a common slip and what it causes.",
 "starter": "Optional: a weak prompt the editor starts with (a fix-this challenge); it must not pass."
}
```

- The task statement is `prompt` (the same field every course question uses).
- Exactly 2 `samples`, 3 `examples` and 5 `mustHaves` in the Prompt challenges format
  (`content/promptChallenges/README.md`: `concepts` is a list of groups; every group must be found, any synonym of a
  group finds it). A generic prompt ("Please help me with this task and do a good job.") meets none of them.
- Scoring (`lib/promptChallenges/scoring.js`, again on the server with `backend/app/prompt_challenges/match.py`):
  15 per must-have met, plus up to 25 for fewer tokens than `refTokens`. 90 or more passes. No AI is called.
- `refTokens` is the reference prompt's token count, written by `node scripts/pe-steps.mjs`; never typed by hand.
- Nothing before its lesson (`lib/pecourse/check.js` TEACHES): no tags around data before 2.4, no labelled
  examples before 3.2, no step-by-step before 4.1, no JSON before 5.1, no schema before 5.2, no system message
  before 6.1, in a model prompt, a must-have, a step-through prompt or a cheat sheet example.
- All companies, people and numbers are made up; no links; no emojis.

## 3b. The step-through (`content/courses/pe/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `prompt`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Each step shows a prompt
growing or changing and a sample of what an AI could answer (made up: nothing is called):

```json
{ "stage": "prompt", "label": "concept", "title": "...", "text": "...",
  "prompt": ["one line each"], "newLine": 1, "answer": ["one line each"] }
```

`newLine` lights the line just added (or null). A guess step adds `"guess": { "question", "options", "answer",
"explain" }`; its answer stays hidden until the student picks. `tokens`, `frames` and `revealFrames` are written by
`node scripts/pe-steps.mjs <id>`; never by hand.

### A Python problem (Chapter 7 only)

Chapter 7's 10 problems and assignment are small Python programs, run in the browser with Pyodide (the Python
course's workspace). The program calls `ask_ai(prompt)`, a stub that returns a canned reply: no real AI, no key, no
network. Students have never coded, so the Python stays tiny and grows by lesson:

- 7.1: variables, text, `+`, `print()` and `ask_ai()`.
- 7.2: adds `input()` and f-strings (a template with variables).
- 7.3: adds a `for` loop over rows (read with `input()`, the count with `int()`), `if` / `else`, `==` and a counter.
- Never `def`, `class`, `import`, `lambda`, `try`, `while` or `with` in the code (checked; words inside a prompt string or a comment are fine).

```json
{
 "id": "pe-7-1-q1", "display": "7.1.1", "kind": "practice", "level": "Easy", "type": "program",
 "title": "...", "prompt": "The task: what the program must do and print.",
 "ai": [{ "when": ["notice", "canteen"], "say": "the canned reply" }],
 "tests": [{ "in": "", "out": "what it prints" }, { "in": "...", "out": "...", "ai": [ ...its own replies ] }],
 "examples": [{ "test": 0, "why": "..." }, { "test": 1, "why": "..." }, { "test": 2, "why": "..." }],
 "hints": { "idea": "...", "approach": "...", "outline": "..." },
 "tutorial": { "steps": ["2 to 6"], "why": "..." },
 "solution": { "python": "..." }, "starter": { "python": "# a start that does not pass" },
 "mistake": { "text": "...", "why": "..." }
}
```

- `ask_ai(prompt)` returns the `say` of the first rule whose `when` words all appear in the prompt (any case),
  else "(The practice AI did not understand this prompt. ...)". A test may give its own `ai` (a hidden test can make
  the AI answer differently, so the program must really use the reply and not print a fixed text).
- At least 5 tests, 3 of them examples. The solution passes all of them and the starter fails one
  (`lib/pecourse/solutions.test.js` runs them in python3 with the same harness as the browser).
- The step-through of a Chapter 7 lesson shows the program in `prompt` (one line each) with `"program": true`, and
  what it prints in `answer`.
- A cheat sheet example is Python and must not pass any problem of its lesson (checked).

## 4. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "pe-q2", "course": "pe", "chapter": 2, "title": "Chapter 2 quiz: Writing a clear prompt",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no
  answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.pe-q2`.
- The final exam: 85% to pass, 3 tries, 24 hours between (`content/courses/pe/exam.json`).

## 5. Checks

```
node scripts/pe-steps.mjs
npx vitest run src/lib/pecourse src/pages/me/courses/mode/PeCourseMode.test.jsx src/pages/me/courses/mode/dsa/PeWorkspace.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course pe && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_pecourse.py
```
