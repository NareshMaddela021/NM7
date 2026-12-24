# Writing the AI product management course

This guide is for everyone who writes AI product management course content. Follow it exactly: the tests check most
of it (`src/lib/pmcourse/*.test.js`). The course is built on the same engine as the Prompt engineering course
(`content/courses/pe/WRITING.md`) and reuses its rules (`lib/pmcourse/check.js` calls `lib/pecourse/check.js`); where
they differ, this file says so.

## 0. Who we write for

College students and fresh graduates in AP and Telangana who want a product role, from every branch, Telugu-first.
No coding is needed anywhere in the course.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** Each lesson file has `words`, 1 to 6 entries
  `{ "te": "యూజర్ కోసం ప్రోడక్ట్ చేసే ఒక పని", "en": "feature", "meaning": "One thing the product does for the user." }`.
- Indian-neutral examples: Asha, Ravi, Priya, Kiran; rupees, college fees, bus passes, kirana shops, exam results.
  Companies and products are always made up ("Name (a made-up ...)"); numbers are made up too.
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- **Nothing before its lesson** (course order: `content/pmcourse/order.json`; `lib/pmcourse/check.js` TEACHES): no
  test set before 5.1, no A/B test before 5.3, no SQL before 6.3, no DPDP Act before 7.2, in a model answer, a
  must-have, a step-through document or a cheat sheet example. Add a rule there when a lesson brings a new named idea.
- No AI is ever called. Never ask students for an API key, an account or a payment. Never ask them to paste personal
  or customer data anywhere.

## 1. Where things live

| What | File |
| --- | --- |
| Course order (chapters, lessons, numbers) | `content/pmcourse/order.json` |
| Step-through (Understand) and new words | `content/courses/pm/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/pm/extras/<id>.json` |
| Intro card, 10 practice tasks, the assignment | `content/pmcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/pm/quizzes/pm-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 and 0.2, two videos) | `content/pmcourse/start/*.json` |

Lesson ids are `pm-<chapter>-<n>` (`pm-3-2` is 3.2 Designing for AI mistakes). Titles are exactly the video files'
titles. There is no Chapter 0 and no quick check: Start here is 0.1 and 0.2, then Chapters 1 to 9 (28 lessons, 30
video slots). There are no grand assignments. A lesson is finished when its course file has `"finished": true`; then
all three of its files are checked. When a chapter is finished, add its quiz id (`"quiz": "pm-q<n>"`) to that chapter
in `content/courses/pm/course.json`, and run `cd backend && uv run python scripts/dsacourse_keys.py --course pm` so
the server knows the new lessons' answers.

## 2. Cheat sheet and quiz (`content/courses/pm/extras/<id>.json`)

As the Prompt engineering course: 3 to 6 key points, 1 to 5 examples (`syntax`: `{ "code": "an example prompt or a
short piece of PM writing", "note": "..." }`), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4 options, one right
answer and an `explain`. A cheat sheet example never passes a practice task of the same lesson (checked).

## 3. Practice tasks (`content/pmcourse/lessons/<id>.json`)

The same file and question format as a Prompt engineering prompt challenge (`content/courses/pe/WRITING.md` section
3), with one more key on every question: `"answerKind"`.

- `"answerKind": "prompt"`: the student writes a prompt (for a no-code prototype, a test, a summary...). The screen
  says "Your prompt" and counts tokens.
- `"answerKind": "written"`: the student writes a short piece of PM work: a problem statement, a user story, a spec
  section, a metric choice, a rollout plan, an interview answer. The screen says "Your answer" and counts words.
  `samples` are the cases the answer is about; `reference` is the model answer.
- Both are scored alike: a checklist of 5 must-haves (15 each) plus up to 25 for fewer tokens than `refTokens`; 90 or
  more passes, scored again on the server (`backend/app/lessons/pmcourse.py`). A must-have's `concepts` are the
  product ideas the answer must name (the user, the metric, the fallback...), never a generic word: a generic answer
  ("Please help me with this task and do a good job.") meets none of them.
- 10 practice tasks (4 Easy, 4 Medium, 2 Hard), ids `<lesson>-q1` to `-q10`, display `3.2.1` ... `3.2.10`; then the
  assignment `<lesson>-q11`, display `Assignment 3.2`, Medium or Hard, joining the lesson with earlier ones.
- `"type"` is always `"prompt"` (the scoring engine). `refTokens` is written by
  `node scripts/pe-steps.mjs --course pm`; never typed by hand.

## 3b. The step-through (`content/courses/pm/lessons/<id>.json`)

As the Prompt engineering course, with `"course": "pm"` and stages in order `picture`, `draft`, `name`. Each step
shows a document growing line by line (`prompt`, one line each: a spec, a problem statement, a prompt...) and what it
leads to (`answer`, one line each). The two views are named "Your spec" and "What the team builds"; a step may name
its own: `"views": { "left": "Your problem statement", "right": "What the team hears" }`. No token count and no code.
`frames` and `revealFrames` are written by `node scripts/pe-steps.mjs --course pm <id>`; never by hand.

## 4. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "pm-q2", "course": "pm", "chapter": 2, "title": "Chapter 2 quiz: Finding AI use cases",
  "questions": [...] }`, exactly 5 questions spread over the chapter's lessons, no answers in the file.
- The final exam: 85% to pass, 3 tries, 24 hours between (`content/courses/pm/exam.json`, later).

## 5. Checks

```
node scripts/pe-steps.mjs --course pm
npx vitest run src/lib/pmcourse src/pages/me/courses/mode/PmCourseMode.test.jsx src/pages/me/courses/mode/dsa/PeWorkspace.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course pm && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_pmcourse.py
```
