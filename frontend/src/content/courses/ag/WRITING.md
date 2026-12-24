# Writing the Agentic AI course

This guide is for everyone who writes Agentic AI course content. Follow it exactly: the tests check most of it
(`src/lib/agcourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`). The course is
built exactly like the GenAI engineering course (`content/courses/ge/WRITING.md`); where they differ, this file says so.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who finished basic Python and the GenAI basics (calling an LLM,
messages, JSON output, function calling), Telugu-first.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "టూల్ ఇచ్చిన ఫలితం", "en": "observation", "meaning": "What a tool gave back, or its error message, as text." }`.
- Indian-neutral examples: Asha, Ravi, Priya, Kiran; rupees, timetables, fees, exam dates, college notices.
  Companies are always made up ("Name (a made-up ...)"); phones are 9000000000-style numbers. No web addresses at
  all (the checks refuse links, and anything ending in .com): a website in a problem is a stub text file.
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- **Nothing before its lesson.** A lesson may only use what was taught in it or earlier (course order is
  `content/agcourse/order.json`). Writers check this by hand.
- No AI is ever called. Never ask students for an API key, an account or a payment to finish a lesson. When a lesson
  shows a real key in use, it is read from an environment variable or a `.env` file, never written in code.
- Lesson titles are fixed: they match the video files. Never change a title in `order.json` or `course.json`.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/agcourse/order.json` |
| Step-through (Understand) and new words | `content/courses/ag/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/ag/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/agcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/ag/quizzes/ag-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 and 0.2, two videos) | `content/agcourse/start/*.json` |

Lesson ids are `ag-<chapter>-<n>` (`ag-3-1` is 3.1 The agent loop). There is no Chapter 0 and no quick check:
Start here is 0.1 and 0.2, then Chapters 1 to 9. There are no grand assignments. A lesson is finished when its course file
has `"finished": true`; then all three of its files are checked. When a chapter is finished, add its quiz id
(`"quiz": "ag-q<n>"`) to that chapter in `content/courses/ag/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course ag` so the server knows the new lessons.

## 2. Practice: Python programs with a practice LLM and practice tools (no AI, no key, no network)

Every practice problem and assignment is a Python program, run in the browser by Pyodide, like the GenAI engineering
course. No beginner limits: `def`, `class`, `import`, dictionaries, comprehensions and `try` are fine.

The heavy pieces are stubs, given as the problem's (or a test's) `files`, small, pure Python and deterministic:

- `llm.py`, the practice LLM: `ask_llm(goal, tools, history)` returns the model's next reply as JSON text, either a
  tool call `{"tool": "fee_calc", "args": {"course": "BTech", "hostel": true}}` or a final answer
  `{"final": "..."}`, optionally with `"thought"`. `tools` is a list of `{"name", "description"}`; `history` is the
  replies (role `assistant`) and observations (role `tool`, text) since the goal, alternating. The model is scripted
  by `RULES` at the top of the file: it reads the newest text (the goal, else the last observation) and uses the first
  rule whose `when` words are all in it; `"at": n` limits a rule to the moment n observations have come; `{obs}`,
  `{obs1}`, `{obs2}` ... in a reply are filled from the observations; `"any": true` lets it call a tool that is not in
  the list (a made-up tool). A reply may be a plain string (a reply that is not JSON). It checks its arguments and
  stops with a clear message when history is out of order.
- `tools.py`, the practice tools of a made-up college: `get_timetable(day)`, `fee_calc(course, hostel=False)`,
  `search_notices(query)`, `exam_date(subject)`; `TOOLS` (what the LLM is shown) and `FUNCTIONS` (name to function).
  Tools return text and raise `ValueError` with a clear message when they cannot do their job.
- Later lessons add their own stubs the same way (a web search, a code runner, a vector store, a graph runner, an MCP
  client and server). Keep them small and readable: students open them.
- Every test gives its own `llm.py` (different script) and `tools.py` (different data), so a program that prints a
  fixed text fails. The generator writes both per test and computes every expected output by running the solution in
  the browser's harness.
- Imports: only the Python standard library (`STDLIB` in `lib/gecourse/check.js`) and the problem's own stubs.
  LangGraph, the MCP SDK, LangChain, real LLM clients and the like are never imported in practice (checked). Teach
  them in the step-through and the cheat sheet by reading code marked read only, and test them with MCQs.
- `ask_ai(prompt)` with `ai` rules (the GenAI engineering course's stub) is still available where a plain text
  answer is enough.

```json
{
 "lesson": "ag-3-1", "finished": true,
 "intro": { "picture": { "caption": "..." }, "example": "an everyday example", "name": "what it is called",
            "definition": "one line", "usedIn": "where it is used" },
 "questions": [ 10 practice problems, then 1 assignment ]
}
```

```json
{
 "id": "ag-3-1-q1", "display": "3.1.1", "kind": "practice", "level": "Easy", "type": "program",
 "title": "...", "prompt": "The task: what the program reads, does and prints.",
 "files": { "llm.py": "the practice LLM with its RULES", "tools.py": "the practice tools and data" },
 "tests": [{ "in": "", "out": "what it prints" }, { "in": "...", "out": "...", "files": { ... }, "ai": [ ... ] }],
 "examples": [{ "test": 0, "why": "..." }, { "test": 1, "why": "..." }, { "test": 2, "why": "..." }],
 "hints": { "idea": "...", "approach": "...", "outline": "..." },
 "tutorial": { "steps": ["2 to 6"], "why": "..." },
 "solution": { "python": "..." }, "starter": { "python": "# a start that does not pass" },
 "mistake": { "text": "...", "why": "..." }
}
```

- Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `3.1.1` ... `3.1.10`, the assignment
  `Assignment 3.1`. Levels in order: 4 Easy, 4 Medium, 2 Hard; the assignment is Medium or Hard and joins the lesson
  with earlier ones.
- At least 5 tests, 3 of them examples. The solution passes all of them and the starter fails one
  (`lib/agcourse/solutions.test.js` runs them in python3 with the same harness as the browser).
- `ai` and `files` are optional; `mistake` is optional.

## 3. The step-through (`content/courses/ag/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Each step shows code
growing or changing and what it prints:

```json
{ "stage": "code", "label": "concept", "title": "...", "text": "...", "program": true,
  "prompt": ["the code, one line each"], "newLine": 1, "answer": ["what it prints, one line each"] }
```

- `"program": true`: `prompt` is a Python program and `answer` what it prints ("Your program", "What it prints").
  Without it, `prompt` is what is sent to an LLM and `answer` a made-up sample reply ("What is sent", "LLM answer
  (a sample)"). A step may show real LangGraph or MCP code with a made-up output: it is read, never run.
- `newLine` lights the line just added (or null). A guess step adds `"guess": { "question", "options", "answer",
  "explain" }`; its answer stays hidden until the student picks.
- `frames` and `revealFrames` are written by `node scripts/ag-steps.mjs <id>`; never by hand.

## 4. Cheat sheet and quiz (`content/courses/ag/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`; real library code is fine here, it is read, not run),
1 to 3 mistakes, and exactly 5 MCQs with 3 or 4 options, one right answer and an `explain`. A cheat sheet example
never solves a practice problem of the same lesson (checked).

## 5. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "ag-q3", "course": "ag", "chapter": 3, "title": "Chapter 3 quiz: Building an agent",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no
  answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.ag-q3`.
- The final exam: 85% to pass, 3 tries, 24 hours between (`content/courses/ag/exam.json`, added with the bank).

## 6. Checks

```
node scripts/ag-steps.mjs
npx vitest run src/lib/agcourse src/pages/me/courses/mode/AgCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course ag && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_agcourse.py
```
