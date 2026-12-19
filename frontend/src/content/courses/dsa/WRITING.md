# Writing the DSA course (PLAN DSA-BEGINNER)

This guide is for everyone who writes DSA course content: lesson steps, intro cards, cheat sheets, MCQ quizzes, coding
problems, assignments, grand assignments, chapter quizzes and the exam. Follow it exactly. The tests check most of it
(see "Checks" at the end). Lesson 1.1 `print` is the full worked example of every file: copy its shape.

## 0. Who we write for

College students who have never written code. Write beginner-simple English:

- Short sentences. One idea per sentence. No word before it is explained.
- Indian-neutral examples: names like Asha, Ravi, Priya; rupees, trains, cricket scores, exam marks, college IDs.
- No emojis, no arrows, no check marks (the no-emoji test fails on them). No links out of nm7.
- Never tell students where a lesson came from: no "New", "Moved", "Renamed" or "old lesson" anywhere they can see.

Every lesson teaches in the same order: **picture, then animation, then code, then the name**. First the student sees
the idea as a picture (boxes in a row, a screen), then watches it move, then sees the same steps as code, and only
then learns what people call it.

## 1. Where things live

| What | File | Who reads it |
| --- | --- | --- |
| Course order (chapters, lessons, x.y numbers) | `content/dsacourse/order.json` | course mode, tests |
| Planned lessons by id and title | `content/courses/dsa/course.json` | course page, server |
| Lesson steps (the video and the step-through) | `content/courses/dsa/lessons/<id>.json` | course mode Video |
| Cheat sheet and 5-question MCQ | `content/courses/dsa/extras/<id>.json` | course mode; answers stripped for students |
| Intro card, 10 problems, the assignment | `content/dsacourse/lessons/<id>.json` | course mode Coding, Assignment |
| Grand assignment of chapter n | `content/dsacourse/grand/dsa-ch<n>.json` | course mode chapter page |
| Chapter quiz of chapter n (id `dsa-q<20+n>`) | `content/courses/dsa/quizzes/dsa-q<20+n>.json` | course mode; answers on the server |
| Course exam bank | `content/courses/dsa/exam.json` | the server |
| Start here | `content/dsacourse/start/*.json` | course mode |

Lesson ids never change. A reused slot keeps its old lesson's id (`dsa-2-2` is now 3.3 Max and min) so student
progress stays with it. A new lesson has an id `dsa-b<chapter>-<k>` (like `dsa-b1-1`). `reuses` in order.json says
which old lesson a slot keeps (internal only). `redirects` sends a folded old id to its new lesson (`dsa-3-5`, the
old Collisions lesson, is now part of 5.6 `dsa-3-1`). Students only ever see the display number (5.6) and the title.

`course.json` lists every planned lesson by id and title in the order of `order.json` (a test keeps both the same);
a lesson is live when its steps file exists. Ids never change: a reused lesson keeps its old id (`dsa-3-2`), a new one
has a new id (`dsa-b1-1`). Chapter n's quiz is `dsa-q<20+n>`, an id no old quiz had, so an old quiz pass never counts
for a new chapter. Keep notes out of `course.json` (it is in every course page's download); write them here.

`links.json` gives every planned lesson its Coding practice topic (`content/coding/topics.json`; a live lesson's own
`topic` must match, `lib/lessons/links.test.js`) and `review` maps a Coding practice problem to the lesson that lists it
as a Practise problem.

## 2. Languages

- Chapter 1 is Python only. Its code panel has Plain steps and Python, and there is no language switch.
- From chapter 2 on, every lesson's code panel has Plain steps, Python, JavaScript, Java and C++. The student picks a
  language once and it is remembered on every lesson and problem.
- Python and JavaScript run in the browser. Java and C++ are shown (starter and solution) and say they will run later
  on the code runner. Write Java and C++ carefully by hand: they are not run by the tests yet.
- Videos are language-neutral (see 3). Code lives only in the code panel and the problems.

## 3. Lesson steps (`content/courses/dsa/lessons/<id>.json`)

The lesson file is what the video is made from, so its words carry the idea only: plain steps and pictures, never
real code. A step has:

- `stage`: `picture`, `animation`, `code` or `name`, in that order (each at least once; several steps may share a
  stage). The code stage points at the code panel ("look at the code panel"); its words still have no code.
- `label`: `concept`, `result`, `guess` (with `guess`) or `mistake` (with `bug`). Keep one Guess and one Common mistake.
- `title`, `text`, `trace` (and `reveal` for a Guess): the snapshots of a recorded run it plays.

What counts as code in step words (refused by `lib/dsacourse/neutral.js`): brackets that call something (`print(`,
`len(`), code keywords (def, elif, lambda, console), braces, semicolons, `==`, `!=`, `+=`, `=>`, `&&`, `||`, `//`,
a dot call (`.append(`), a colon at the end of a line, backticks. Allowed: plain maths (5 + 3 = 8, i < n), O(n),
O(log n), box names (best, low, high). The Plain steps lines of the code panel and the tracker names follow the same
rule. The Python line in the code panel and a Common mistake's `bug.text` are code and may use it.

Old lessons you reuse keep their runs, recorders and animations. Add `stage` to every step, reorder steps if needed so
the stages go picture, animation, code, name, and say the name only in the name stage (or later). Drop `tryIt`,
`practice` and `race` only when you move the lesson to the new format (its problems then live in the course file);
until then the old checks in `lib/lessons/dsa/dsaLessons.test.js` apply.

Frames are never typed by hand. A lesson names its runs (`runs.main`, a recorder from `lib/lessons/dsa/recorders*.js`
and its input); run `node scripts/dsa-steps.mjs` and it records the snapshots into the file. A chapter 1 idea that
needs a new picture gets a recorder in `lib/lessons/dsa/recordersBasics.js` (with a sample in
`recordersBasics.test.js`). The `console` view is the computer's screen.

## 4. The course file (`content/dsacourse/lessons/<id>.json`)

```
{ "lesson": "<id>", "finished": true, "intro": {...}, "questions": [10 practice problems, then 1 assignment] }
```

`finished: true` turns every check on. Leave it `false` while you write; a skeleton lesson has no file at all.

**Intro card** `intro`: `picture` `{ caption, views? }` (views: scene views like a recorded snapshot), `example` (an
everyday example), `name` (what it is called), `definition` (one line), `usedIn` (where it is used).

**Problems.** Ids `<lesson>-q1` to `<lesson>-q10`, then the assignment `<lesson>-q11`. `display` is `x.y.1` to
`x.y.10`, and `Assignment x.y` for the assignment. Each problem:

| Key | Rule |
| --- | --- |
| `kind` | `practice`, or `assignment` for the last one |
| `level` | problems 1 to 4 `Easy`, 5 to 8 `Medium`, 9 and 10 `Hard` (the assignment any) |
| `warmup` | problems 1 and 2 only: `change` (change one line) or `blank` (fill the `___`). The starter differs from the solution in exactly one line |
| `title`, `prompt` | short; the prompt says exactly what to show or give back |
| `type` | `program` (chapter 1: a whole program, tests `[{ in, out }]`) or `function` (from chapter 2: `fn`, `params` `[{ name, type }]`, `returns`, tests `[[args], expected]`) |
| `tests` | at least 4 for a function (the 3 examples and more), no two with the same input. Language-neutral JSON values; types int, long, double, string, bool and lists (`long[]`) |
| `examples` | exactly 3 `{ test: index into tests, why }`. A program that reads no input (1.1, before input is taught) has exactly 1 test and 1 example |
| `hints` | exactly `{ idea, approach, outline }`: 3 steps shown one at a time before the full answer |
| `tutorial` | `{ steps: 2 to 6, why }`: the full answer explained |
| `solution` | one per language of the lesson: `python` in chapter 1; `python`, `javascript`, `java`, `cpp` after |
| `starter` | required for programs and warm-ups (Python and JavaScript); else optional (the workspace makes one from the signature) |
| `mistake` | optional `{ text, why }`: a common wrong answer |

Function names are snake_case in the file (`find_first`); JavaScript uses camelCase (`findFirst`), Java and C++ put
the method in `class Solution`.

## 5. Extras (`content/courses/dsa/extras/<id>.json`)

`{ lesson, cheatSheet: { keyPoints (3 to 6), syntax (1 to 5 of { code, note, output?, langs? }), mistakes (1 to 3 of
{ mistake, fix }) }, quiz: 5 of { q, options (3 or 4), answer (index), explain } }`. Exactly one right answer; mix up
where it sits. The cheat sheet `code` is Python; `langs` may give `javascript`, `java`, `cpp` after chapter 1. The
quiz answers are taken out of what students download (the server marks them).

## 6. Rule 2: no idea before its lesson

Code (solutions, starters, cheat sheet lines, the Python and JavaScript in the code panel) and code in words (text in
backticks) may use only ideas taught in that lesson or earlier. `lib/dsacourse/rule2.js` `TEACHES` lists them: print
1.1, input 1.2, `//`, `%`, int and float 1.3, text methods and len 1.4, if 1.5, for 1.6, while 1.7, lists 1.8, def 1.9, sum 3.2,
max and min 3.3, slices 4.2, ord 4.3, join 4.4, dictionaries 5.1, sets 5.3, recursion 8.1, memo helpers 8.5, built-in
sort 9.7, bisect 10.4, deque 11.4, classes 12.1, heapq 14.2, bit operators 19.2. Plain English is always fine ("you
will meet dictionaries in chapter 5"). If a lesson truly needs to change this list, change `TEACHES` in the same PR
and say why.

## 7. Chapters, Start here and the exam

- **Grand assignment** (`content/dsacourse/grand/dsa-ch<n>.json`): `{ chapter: "dsa-ch<n>", finished, problem }`; the
  problem is like a lesson problem with id `dsa-ch<n>-grand`, display `Grand assignment <n>` and kind `grand`. It may
  use everything in its chapter.
- **Chapter quiz**: `content/courses/dsa/quizzes/dsa-q<20+n>.json` with 5 questions `{ q, options }` and no answers;
  the answers go into `backend/app/lessons/quiz_keys.json`. Then add `"quiz": "dsa-q<20+n>"` to the chapter in
  `course.json` (the quiz shows from then on).
- **Course exam**: `content/courses/dsa/exam.json`, the same format as SQL's (`lib/lessons/extras/examValidate.js`),
  multiple-choice only (`practical: 0` in every mix rule), 40 to 60 questions across all 20 chapters, pass 85%. It
  opens only when every chapter is done.
- **Quick check** (Start here): about 8 short Python questions; passing it (`pass` right answers or more) marks
  chapter 1 as done by the check. Students can still open chapter 1.

## 8. How students see it (course mode)

The course runs at `/me/courses/dsa/...` in the same course mode as SQL (`pages/me/courses/mode`, the DSA screens in
`mode/dsa`). Per lesson, in this order: **Video** (the uploaded video from Admin -> Courses -> DSA -> Lesson videos;
until then the step-through of your steps with the code panel), **Cheat sheet** (with PDF download), **MCQ practice**
(all 5 right), **Coding practice** (all 10 passed), **Assignment**. Then per chapter the **Grand assignment** and
the **Chapter quiz**; the **Course exam** opens after every chapter. A part shows "coming soon" until its file exists.
The code panel and the workspace have the language switch Python | JavaScript | Java | C++ (one choice, remembered;
hidden in chapter 1). Python and JavaScript run in the browser; Java and C++ show the code and say they will run on the
code runner later. Never write "New" or "Moved" anywhere a student can see; `reuses` in `order.json` is internal.

## 9. Adding or finishing a lesson

1. Find its slot in `order.json` (id, display, title). Do not change ids or the order without the plan owner.
2. Write or update the steps file; run `node scripts/dsa-steps.mjs`.
3. Write the extras and the course file; set `finished: true`.
4. Run the checks below until they pass, then regenerate the server's copies (below).

## Checks

```
cd frontend
node scripts/dsa-steps.mjs --check                     # frames are what the recorders give
npx vitest run src/lib/dsacourse src/lib/lessons/dsa   # format, rule 2, neutral video words, solutions run
npx vitest run src/lib/lessons/quiz.test.js src/lib/lessons/extras
cd ../backend
uv run python scripts/dsacourse_keys.py                # the server's problem ids (app/lessons/dsacourse_keys.json)
uv run python scripts/lesson_extras.py                 # MCQ answers for the server (lesson_extras.json)
uv run pytest -q tests/test_dsacourse.py tests/test_course_quizzes.py
```

`lib/dsacourse/content.test.js` checks every finished lesson (`check.js`), `solutions.test.js` runs every Python and
JavaScript solution (must pass every test) and starter (must fail one). When the last chapter is in, set
`"complete": true` in `order.json`: then every lesson, grand assignment, chapter quiz and the exam must exist.
