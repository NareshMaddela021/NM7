# Writing the GenAI engineering course

This guide is for everyone who writes GenAI engineering course content. Follow it exactly: the tests check most of
it (`src/lib/gecourse/*.test.js`). The course is built on the same engine as the Python and Prompt engineering courses
(`content/courses/py/WRITING.md`, `content/courses/pe/WRITING.md`); where they differ, this file says so.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who finished basic Python (the Python course), Telugu-first.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "పదాలను సంఖ్యల జాబితాగా మార్చడం", "en": "embedding", "meaning": "A list of numbers that stands for a piece of text." }`.
- Indian-neutral examples: Asha, Ravi, Priya, Kiran; rupees, trains, exam marks, college notices, a hostel FAQ.
  Companies are always made up ("Name (a made-up ...)"); phones are 9000000000-style numbers. No web addresses at
  all (the checks refuse links, and anything ending in .com): a website in a problem is a stub text file.
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- **Nothing before its lesson.** A lesson may only use what was taught in it or earlier (course order is
  `content/gecourse/order.json`). Writers check this by hand.
- No AI is ever called. Never ask students for an API key, an account or a payment to finish a lesson. When a lesson
  shows a real key in use (2.1, 10.2), it is read from an environment variable or a `.env` file, never written in code.
- Lesson titles are fixed: they match the video files. Never change a title in `order.json` or `course.json`.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/gecourse/order.json` |
| Step-through (Understand) and new words | `content/courses/ge/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/ge/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/gecourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/ge/quizzes/ge-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 and 0.2, two videos) | `content/gecourse/start/*.json` |

Lesson ids are `ge-<chapter>-<n>` (`ge-7-2` is 7.2 Chat with a PDF). There is no Chapter 0 and no quick check:
Start here is 0.1 and 0.2, then Chapter 1. There are no grand assignments. A lesson is finished when its course file
has `"finished": true`; then all three of its files are checked. When a chapter is finished, add its quiz id
(`"quiz": "ge-q<n>"`) to that chapter in `content/courses/ge/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course ge` so the server knows the new lessons.

## 2. Practice: Python programs with stubs (no AI, no key, no network)

Every practice problem and assignment is a Python program, run in the browser by Pyodide in the Python course's
workspace, like the Prompt engineering course's Chapter 7. These students know Python, so there are no beginner
limits: `def`, `class`, `import`, dictionaries and list comprehensions are fine.

The heavy pieces are stubs: small, pure Python, deterministic.

- `ask_ai(prompt)`: built into the runner. It returns the `say` of the first rule in `ai` whose `when` words all
  appear in the prompt (any case), else "(The practice AI did not understand this prompt. ...)".
- `files`: a `.py` stub module the program imports, in place of an LLM client, a PDF loader, an embedding model, a
  vector store or a LangChain-like piece. Example: `"files": { "pdf.py": "def load_pdf(name): ..." }`, and the
  student writes `from pdf import load_pdf`. Text files (`notes.txt`, `faq.csv`) are fine too.
- A test may give its own `ai` or `files` (a hidden test can change the stub's answers, so a program that prints a
  fixed text fails).
- Imports: only the Python standard library (`json`, `re`, `math`, `collections`, `dataclasses` ... the list is
  `STDLIB` in `lib/gecourse/check.js`) and the problem's own stub modules. LangChain, Streamlit, transformers,
  FastAPI, pydantic, requests, numpy and the like are never imported in practice (checked). Teach them in the
  step-through and the cheat sheet by reading code, and test them with MCQs.
- What the student writes is the real logic around the stubs: building messages, parsing and validating answers,
  retries, trimming history, splitting text into chunks, cosine similarity, ranking, citing sources, caching.

```json
{
 "lesson": "ge-7-2", "finished": true,
 "intro": { "picture": { "caption": "..." }, "example": "an everyday example", "name": "what it is called",
            "definition": "one line", "usedIn": "where it is used" },
 "questions": [ 10 practice problems, then 1 assignment ]
}
```

```json
{
 "id": "ge-7-2-q1", "display": "7.2.1", "kind": "practice", "level": "Easy", "type": "program",
 "title": "...", "prompt": "The task: what the program reads, does and prints.",
 "files": { "pdf.py": "def load_pdf(name):\n    ...", "notes.txt": "..." },
 "ai": [{ "when": ["leave", "rules"], "say": "the canned reply" }],
 "tests": [{ "in": "", "out": "what it prints" }, { "in": "...", "out": "...", "files": { ... }, "ai": [ ... ] }],
 "examples": [{ "test": 0, "why": "..." }, { "test": 1, "why": "..." }, { "test": 2, "why": "..." }],
 "hints": { "idea": "...", "approach": "...", "outline": "..." },
 "tutorial": { "steps": ["2 to 6"], "why": "..." },
 "solution": { "python": "..." }, "starter": { "python": "# a start that does not pass" },
 "mistake": { "text": "...", "why": "..." }
}
```

- Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `7.2.1` ... `7.2.10`, the assignment
  `Assignment 7.2`. Levels in order: 4 Easy, 4 Medium, 2 Hard; the assignment is Medium or Hard and joins the lesson
  with earlier ones.
- At least 5 tests, 3 of them examples. The solution passes all of them and the starter fails one
  (`lib/gecourse/solutions.test.js` runs them in python3 with the same harness as the browser).
- `ai` and `files` are optional; `mistake` is optional.

## 3. The step-through (`content/courses/ge/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Each step shows code
growing or changing and what it prints:

```json
{ "stage": "code", "label": "concept", "title": "...", "text": "...", "program": true,
  "prompt": ["the code, one line each"], "newLine": 1, "answer": ["what it prints, one line each"] }
```

- `"program": true`: `prompt` is a Python program and `answer` what it prints ("Your program", "What it prints").
  Without it, `prompt` is what is sent to an LLM and `answer` a made-up sample reply ("What is sent", "LLM answer
  (a sample)"). A step may show real LangChain or FastAPI code with a made-up output: it is read, never run.
- `newLine` lights the line just added (or null). A guess step adds `"guess": { "question", "options", "answer",
  "explain" }`; its answer stays hidden until the student picks.
- `frames` and `revealFrames` are written by `node scripts/ge-steps.mjs <id>`; never by hand.

## 4. Cheat sheet and quiz (`content/courses/ge/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`; real library code is fine here, it is read, not run),
1 to 3 mistakes, and exactly 5 MCQs with 3 or 4 options, one right answer and an `explain`. A cheat sheet example
never solves a practice problem of the same lesson (checked).

## 5. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "ge-q7", "course": "ge", "chapter": 7, "title": "Chapter 7 quiz: RAG",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no
  answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.ge-q7`.
- The final exam: 85% to pass, 3 tries, 24 hours between (`content/courses/ge/exam.json`, added with the bank).

## 6. Checks

```
node scripts/ge-steps.mjs
npx vitest run src/lib/gecourse src/pages/me/courses/mode/GeCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course ge && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_gecourse.py
```
