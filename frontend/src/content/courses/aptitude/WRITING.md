# Writing the Aptitude course

This guide is for everyone who writes lessons of the long-format Aptitude course (course id `aptitude`). Follow it
exactly: the tests check most of it (`src/lib/aptitudecourse/*.test.js`, `src/lib/lessons/apt/*.test.js`,
`src/lib/lessons/cheatSheetLeak.test.js` and `backend/tests/test_aptitudecourse.py`). Start from the template lesson
of your kind and copy its shape:

| Kind | Template | What it shows |
| --- | --- | --- |
| Numbers and algebra (Chapters 1 to 13, 15, 18, 20) | 1.6 Simplification and BODMAS, `aptitude-n1-6` | `expr` answers, choice and number questions, a figure scene with worked-out facts |
| Figures (Chapters 11 to 13, 16, 19) | 19.2 Mirror and water images, `aptitude-n19-2` | a figure in the question, a figure per option, `fig` answers, clocks |
| English (Chapter 21) | 21.2 Error spotting, `aptitude-n21-2` | English only, `edit` and `fill` answers, a reading passage |
| Bank-style equations | 3.2 Quadratic equations, bank style, `aptitude-n3-2` (the approved sample) | `compare` answers |

## 0. Who we write for

College students and job seekers in Andhra Pradesh and Telangana preparing for bank exams (IBPS PO and Clerk, SBI PO
and Clerk, RRB), SSC (CGL, CHSL), railways (RRB NTPC, Group D) and campus placements (TCS NQT, Infosys, AMCAT).
Telugu-first and from zero: the course assumes school maths only.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term**, in the step-through's `words` (1 to 5 entries):
  `{ "te": "సూక్ష్మీకరణ", "en": "simplification", "meaning": "Working out a long sum, step by step, until one number is left." }`.
  Telugu appears only in `words`; every other text is simple English with the English term.
- **Chapter 21 (English for aptitude tests) is taught fully in English**: no Telugu anywhere, and its `words` are
  `{ "en", "meaning" }` only (21.2 shows it).
- Made-up names only: Asha, Ravi, Priya, Kiran, Meena. No real companies, brands or people.
- No emoji, no arrow characters (and no `->`, `<-`, `=>` written as arrows), no check marks, no links out of nm7.
  × and ÷ are fine in text; in `solve` expressions write `*` and `/`.
- **Nothing before its lesson.** A lesson uses only what it teaches and what the lessons before it in
  `content/aptitudecourse/order.json` taught. The step-through's words are checked against the glossary
  (`content/courses/aptitude/glossary/terms.json`, `lib/lessons/apt/fromZero.test.js`): for example no "remainder" or
  "factor" before Chapter 2, no "ratio" before 6.1, no "clockwise" before 14.4, no "elimination" before 22.1. The
  assignment joins the lesson with earlier lessons only (19.2's joins clock angles, 15.1).
- **Existing lessons are never touched.** The 46 lessons of Aptitude, visually (`aptitude-<old chapter>-<n>`) and 3.2
  stay exactly as they are: learners' progress hangs on their files and ids. Only the missing lessons
  (`aptitude-n<chapter>-<n>` with no file yet) are written. Lesson numbers, titles and ids in `order.json` and
  `course.json` match the videos and never change.

## 1. Files and ids

A finished lesson is three files, all named by its id (`aptitude-n<chapter>-<n>`, so 1.6 is `aptitude-n1-6`):

| What | File |
| --- | --- |
| Step-through, new words, key points, recap | `content/courses/aptitude/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/aptitude/extras/<id>.json` |
| Intro card, 10 practice questions and the assignment | `content/aptitudecourse/lessons/<id>.json` (`"finished": true`) |
| Course order, numbers, titles, exam tags (shared, never edit) | `content/aptitudecourse/order.json` |
| Chapter quiz of chapter n (section 7) | `content/courses/aptitude/quizzes/aptitude-q<20 + n>.json`, keys in `backend/app/lessons/quiz_keys.json` |

Question ids are `<id>-q1` to `<id>-q10` (display `1.6.1` to `1.6.10`) and the assignment `<id>-q11` (display
`Assignment 1.6`). The step-through's `id`, `course`, `chapter`, `n`, `title` and `minutes` match `order.json`.

**Exam tags.** Each lesson in `order.json` already lists the exams it is asked in (`placements`, `banking`, `ssc`,
`railways`; students filter the course by them). Write the lesson's examples and questions for those exams: a lesson
tagged `banking` only (3.2) is all bank style; one tagged with all four mixes styles and says which exam each example
is from. If a tag looks wrong, report it; never edit `order.json`.

## 2. The step-through (`content/courses/aptitude/lessons/<id>.json`)

Copy a template. Keys: `id`, `course`, `chapter`, `n`, `title`, `minutes`, `goal`, `scene: "apt"`,
`level: "beginner"`, `video: null`, `words`, `steps`, `recap` (2 to 4 lines), `keyPoints` (2 to 4).

- **5 to 7 steps**, labels `concept`, `result`, `guess`, `mistake`: exactly one `guess` step, exactly one `mistake`
  step, and last the "Where it's used" step (`where`: 2 or 3 lines naming the exams). Each step has a short `title` and
  a `text` that works the example in words; every number in it must be right.
- **At least one exam-style worked example**, its exam named in its title or text ("An IBPS Clerk style question:
  ..."), in that exam's real style (section 6).
- Every step shows a **scene** (`view`), and every number a scene shows is worked out from its data. The scenes you
  will use most:
  - `fig`: a figure (section 5) with `facts`, labelled values worked out from expressions
    (`[["Answer", "18 + 24 / 6 * 2 - 5"]]`, the language of section 4); an `op` (a mirror, water or turn) with
    `show: ["after"]`; `choices` (2 to 4 answer figures) with `show: ["answer"]`; `count: ["triangles"]` (or rectangles,
    squares) for counting figures.
  - `chart`: `bar`, `line`, `pie`, `table` or `mixed` (bars and lines) for data interpretation.
  - `sentence`: an English sentence in parts with `fixed` (the corrected parts) and `show: ["error", "fix"]`.
  - the scenes of Aptitude, visually (`lib/lessons/apt/scenes/*.js`): bars, ratio, change, numbers, levels, ages,
    alligation, wall, tank, move, money, count, picks, series, code, family, compass, seats, venn, quad, options, plan.
    Each file says what data its scene takes.
  A view without `kind` is laid over the view before it (`{ "show": ["after", "answer"] }`).
- **The guess**: `guess: { question, options (2 to 4), answer, right, wrong, verify }`. `verify` names the scene value
  the guess asks for (a `facts` label, `answer` for `choices`, `error` for a sentence); the test checks the right
  option is that value. Keep the answer hidden until the reveal: the step's own view shows a partial fact and
  `reveal: { "view": { ... } }` adds the answer (1.6 and 21.2 show how). `right` and `wrong` never start with "Right"
  or "Not quite".
- **At least one Shortcut vs long way panel**: `shortcut: { name, args, short, long }` (about how many seconds each
  way takes, short below long). The method works the answer two ways and the test checks that they agree: `simplify`
  (your smart working, every line checked, against plain BODMAS; 1.6), `figurePick` (the rule and one clue against
  checking every line; 19.2), `errorSpot` (the likely rule first against reading every part; 21.2), and the methods of
  Aptitude, visually (`lib/lessons/apt/methods/*.js`: percentOf, profitLoss, workTogether, sdt, compoundInterest,
  combinations, nextTerm, relationOf, seatSolve, syllogism, pieAngle and more).
- **The mistake step** shows the common wrong answer next to the right one (two `facts`, or an `op` drawing the wrong
  change).

## 3. Cheat sheet and MCQs (`content/courses/aptitude/extras/<id>.json`)

`{ "lesson", "cheatSheet": { "keyPoints" (3 to 6), "syntax" (1 to 5 worked examples { "code", "note" }),
"mistakes" (1 to 3 { "mistake", "fix" }) }, "quiz": [5 MCQs] }`. `code` is a short worked example in plain lines.

- **The leak rule** (`lib/aptitudecourse/leak.js`): no cheat sheet entry may give away a practice question or the
  assignment. No entry may hold every number (of two or more digits) of a question's prompt together with its answer,
  no equation a question asks to solve, and no English question's sentence or its corrected form. Teach with other
  numbers and other sentences.
- **5 MCQs**: `{ "q", "options" (3 or 4), "answer", "explain", "solve" }`. The right answer sits in at least two
  different places across the five. Every MCQ has a `solve` spec like a practice question's (section 4), worked out as
  a choice question on its own options; the build takes `answer`, `explain` and `solve` out before the browser gets
  the file.

## 4. Practice questions, the assignment, and how every answer is worked out

The course file `content/aptitudecourse/lessons/<id>.json` is `{ "lesson", "finished": true, "intro", "questions" }`.

- `intro`: `{ "picture": { "caption" }, "example" (one everyday or exam scene, up to 300 characters), "name" (the
  lesson title), "definition" (up to 200), "usedIn" (which exams and how many questions, up to 200) }`.
- **10 practice questions**, 4 Easy, 4 Medium, 2 Hard in that order, then **1 assignment** (Medium or Hard) that joins
  this lesson with earlier lessons only. Easy is one step of the lesson's method; Medium is the usual exam question;
  Hard is the hardest form the tagged exams ask (bank mains, SSC CGL tier 2), never trickier than real papers.
- A question: `id`, `display`, `kind` (`practice` or `assignment`), `level`, `type`, `title` (up to 60 characters),
  `prompt` (up to 700), `hint`, `solution` (2 to 12 lines, the full working, one step a line), `solve`, `answer`, and
  where it helps `trick` (one line starting "Speed trick:"). Optional: `equations` (lines shown under the prompt),
  `passage` (a reading passage or caselet, up to 3000 characters), `visuals` (1 to 3 tables, charts or figures,
  section 5), `optionFigs` (one figure per option), `solutionVisual` (a table, chart or figure shown with the
  solution).
- `type: "choice"`: `options`, 4 or 5 as in the real paper (bank papers 5, SSC and RRB 4, placements 4 or 5), all
  different, and `answer` the right option's index. A figure question's options are `["(a)", "(b)", "(c)", "(d)"]`
  with `optionFigs`. `type: "number"`: `answer` a number and `tolerance` (0 for exact answers; the prompt says how to
  round, or that a fraction like 7/4 is fine). Most questions are choice questions, as real papers are; 2 or 3 of the
  11 may be typed numbers, as in TCS NQT.
- **The worked solution** gives each step with its numbers and ends with the answer: its last line contains it (the
  number, the option's text, or the option's label for a figure question: "So the answer is (b)."). An English
  question's solution also writes the corrected sentence in full.

### Every answer is worked out, never typed

Every question stores how its answer is found: its `solve` spec. `node scripts/apt-answers.mjs --write <id>` works
every spec out (`lib/aptitudecourse/solve.js`) and stores the answers; `lib/aptitudecourse/solutions.test.js` checks
each stored answer against its spec again, and `backend/tests/apt_solve.py` works the same specs out once more in
Python. If a spec gives no single answer (no option has the value, two options do, a puzzle has two solutions), the
script says why. The kinds:

| Kind | Spec | Gives |
| --- | --- | --- |
| `expr` | `{ "kind": "expr", "vars": { "cp": "400", "sp": "cp * 1.25" }, "expr": "sp - cp" }` | the number; for a choice question the one option with that value (`"₹100"`, `"3/8"`, `"2 1/2"`, `"12.5%"`, `"4√3 cm"`, `"45 km/h"` all read as numbers) |
| `each` | `{ "kind": "each", "of": ["3/4", "5/8", "7/12", "2/3"], "want": "max" }` (and `vars`) | the option whose expression is the `max`, `min`, `true` or `false` one (one expression per option) |
| `arrange` | `{ "kind": "arrange", "sets": { "p": ["A", "B", "C", "D", "E"] }, "circle": false, "rules": ["A == 1", "near(B, A)", "C - D == 2"], "of": [...], "want": "true" }` or with `"expr"` | seating, floor, box, order and scheduling puzzles: every placement is tried and exactly one may keep every rule; then `of` and `want`, or `expr`, on it |
| `count` | `{ "kind": "count", "shape": "triangle" }` (or `rectangle`, `square`) | the shapes the lines of the question's figure make |
| `fig` | `{ "kind": "fig", "op": { "flip": "lr" } }` (`"tb"`, `{ "turn": 90 }`, or a list of changes done in order) | the one option figure that is the question's figure after the change |
| `edit` | `{ "kind": "edit", "parts": [4 parts], "fixed": [the same parts, at most one corrected] }` | error spotting: the options are the parts in order, then "No error" |
| `fill` | `{ "kind": "fill", "text": "She has lived here ___ 2019.", "fixed": "She has lived here since 2019." }` (with `none` and `orig` for "No improvement") | the option that, put in the blank, gives the fixed sentence: fill in the blanks, sentence improvement, cloze |
| `order` | `{ "kind": "order", "fixed": "QPSR" }` | para jumbles: the option with those letters in that order |
| `key` | `{ "kind": "key", "answer": "Brave", "why": "Valiant means showing courage." }` | only where nothing can be computed: vocabulary (synonyms, antonyms, idioms, one-word substitution, spelling) and judgement questions (17.3 to 17.7). Name the answer by its option text and say why |
| `compare`, `sum`, `coefficient` | the bank-style quadratic equations of 3.2 (`lib/aptitudecourse/quad.js`) | |

**The expression language** is Python's syntax cut down, worked out in exact fractions (`0.1 + 0.2 == 0.3` is true):
numbers, names from `vars`, `+ - * / // % **` and brackets (`-2**2` is -4, as in Python), `== != < <= > >=` (chains
like `1 < x < 5` work), `and or not`, and the functions `sqrt cbrt abs floor ceil rnd(x, places) min max gcd lcm
fact nCr nPr log(x, base)`. `rnd` rounds half away from zero (2.345 to 2.35), as exams do. A data interpretation
question reads its own data, so its answer always matches what is drawn: `cell(row, col)` is a cell of its table's
body (counted from 0, the first column included) and `pt(series, label)` a value of its chart. In `arrange` rules an
item's name stands for its place (1 to the number of places), `near(a, b)` is 1 for neighbours (around the circle too)
and `cw(a, b)` counts places clockwise from a to b. Clock times are minutes past 12 (19.2: `(720 - t) % 720` is the
mirror time).

Write the spec the way a student solves the question, never from the answer: `85 * 7 / 35`, not `17`.

## 5. Tables, charts and figures

A question's `visuals` and `solutionVisual` and the step-through's `chart` and `fig` scenes use one format
(`lib/aptitudecourse/visual.js`, drawn by `pages/me/courses/apt/AptVisual.jsx`, which loads only when a question has
one):

- `{ "table": { "title": "Sales (₹ lakh)", "head": ["Year", "A", "B"], "rows": [["2021", 120, 80], ["2022", 150, 90]] } }`:
  2 to 8 columns, 1 to 12 rows, numbers as numbers. A missing-data table (20.6) puts `"?"` in the cell.
- `{ "chart": { "type": "bar", "title": "...", "labels": [...], "series": [{ "name": "...", "values": [...] }] } }`:
  `bar` (1 to 3 series side by side), `line`, `pie` (one series; shares and angles are worked out), `mixed` (the first
  series as bars, the others as lines, with their values). A caselet (20.5) is a `passage`.
- `{ "fig": { "w": 100, "h": 100, "items": [...], "caption": "..." } }`, a figure (`lib/aptitudecourse/fig.js`), y
  going down. Shapes: `line [x1, y1, x2, y2]`, `path [x, y, ...]` (open), `poly [x, y, ...]` (closed),
  `rect [x, y, w, h]`, `circle [cx, cy, r]`, `dot [x, y]`, `arc [cx, cy, r, from, to]` (degrees clockwise from 3
  o'clock), `text "A"` with `at [x, y]` (up to 16 characters), `clock [cx, cy, r]` with `time "3:40"` (the hands are
  worked out), `g [...]` (a group). Style: `fill` (`none`, `black`, `grey`, `white`, `hatch`, and `tint1` to `tint3`
  for Venn diagrams), `dash`, `bold`, `arrow` (an arrowhead at the end), `size` (text). A change
  `t: { "flip": "lr" | "tb", "turn": degrees clockwise, "scale", "move": [dx, dy], "about": [x, y] }` on any shape, group
  or the whole figure: "lr" is a mirror image, "tb" a water image, and text flips with it.
- What it draws: triangles with labelled corners, angle arcs, circles and tangents, coordinate axes, outlines of
  solids, heights and distances, seating plans (a circle or a row of `text` names), floor and box puzzles, Venn
  diagrams (tinted circles), clocks, figure series (a `g` turned step by step), paper folding (dashed fold lines, `dot`
  holes), embedded figures, dice and cube nets (`rect` faces with `text` numbers), counting figures. Draw a mirror
  option as `{ "items": [{ "g": [the question's items], "t": { "flip": "lr" } }] }`; the `fig` verifier finds it.
  Keep labels away from the edges (5 to 95 in a 100 by 100 figure) and look at every figure in the preview.

## 6. Exam accuracy

Write original questions in each exam's style. Never copy a past paper's or a coaching book's text, numbers or
figures; change the story, the numbers and the order of the options.

- **Bank (IBPS, SBI)**: 5 options, the fifth often "None of these" or "Cannot be determined"; "What will come in place
  of the question mark (?)"; simplification and approximation, number series (missing and wrong number), quadratic
  equations (the five relations of 3.2), data interpretation sets (table, bar, line, pie and caselet, about 5 questions
  on one set, values in thousands or lakhs, rounding as the question says), arithmetic word problems, puzzles and
  seating (floor, box, circular and linear, about 5 questions per puzzle), inequalities (coded and direct),
  syllogisms (with "only a few" and possibility in mains), error spotting, cloze, para jumbles, reading comprehension.
- **SSC (CGL, CHSL)**: 4 options; algebra identities, geometry (triangle centres, circles and tangents, chords,
  polygons), mensuration, trigonometry (ratios, identities, heights and distances), number system, percentages and
  money, mirror and water images, paper folding, counting figures, embedded figures, analogy and classification, spot
  the error, synonyms, idioms, one-word substitution, active and passive voice, direct and indirect speech.
- **Railways (RRB NTPC, Group D)**: 4 options; BODMAS, percentages, ratios, time and work, speed, clocks and calendars,
  coding, series, directions, blood relations, simple geometry and mensuration.
- **Placements (TCS NQT, Infosys, AMCAT)**: 4 options or a typed number (TCS NQT has typed answers); number system
  (remainders, unit digits, divisibility), permutations and probability, time and work, speed, data sufficiency,
  seating and scheduling puzzles, coding and decoding, critical reasoning, reading comprehension, sentence completion.
- Facts that must be right: Indian grouping (2,40,000), ₹ before the number with no space, km/h and m/s, interest per
  annum and "compounded annually" written out, a year of 365 days unless the question says otherwise, odd days and
  leap years as 15.2 teaches. Where an exam has a convention (11:60 for mirror clocks, "if I were", 22/7 for π unless
  told), say it in the solution.

## 7. Chapter quizzes and the final exam (never in a lesson PR)

- **Chapter quiz**: 15 questions spread over the chapter's lessons; 12 of 15 to pass (the server checks both:
  `catalog.quiz_size`). File `content/courses/aptitude/quizzes/aptitude-q<20 + chapter>.json` (Chapter 1 is
  `aptitude-q21`, Chapter 22 `aptitude-q42`): `{ "id", "course": "aptitude", "chapter", "title": "Chapter 1 quiz: Number
  basics", "questions": [{ "q", "options" (4 or 5), "lesson" }] }`, with no answers in the file. The keys go in
  `backend/app/lessons/quiz_keys.json` under `quizzes`, `aptitude-q21`: 15 `{ "answer", "why", "solve" }` in order,
  each `solve` worked out like a practice question's (`lib/aptitudecourse/content.test.js` checks them). The chapter in
  `content/courses/aptitude/course.json` then names `"quiz": "aptitude-q21"` in place of its old 5-question quiz. A
  quiz is written when all its chapter's lessons are finished, in its own PR.
- **Final exam**: `content/courses/aptitude/exam.json`, a bank of 40 to 60 questions, 60 to 90 minutes, 85% to pass,
  3 tries 24 hours apart (as the Statistics course's `exam.json`). Written last.

## 8. Checks for your own lessons

From `frontend/` (the backend lines from `backend/`), for your lesson ids only:

```
node scripts/apt-answers.mjs --write aptitude-n1-6        # works out and stores every answer
npx vitest run src/lib/aptitudecourse src/lib/lessons/apt src/lib/lessons/cheatSheetLeak.test.js -t aptitude-n1-6
npx vitest run src/lib/aptitudecourse/solutions.test.js -t "question 1.6."
cd ../backend && .venv/bin/python -m pytest -q tests/test_aptitudecourse.py -k stored_answer
```

`-t aptitude-n1-6` runs the tests named by the id (the step-through, words, extras, course file and leak tests); the
solutions tests are named by display. The whole course, before handing in:
`npx vitest run src/lib/aptitudecourse src/lib/lessons/apt src/lib/lessons/cheatSheetLeak.test.js`. Look at your
lesson in the preview too: every figure, table and chart, a question answered right and wrong, the step-through at a
phone's width. The generated files (`backend/app/lessons/aptitudecourse_keys.json`, `lesson_extras.json`, written by
`scripts/dsacourse_keys.py --course aptitude` and `scripts/lesson_extras.py`) are made again when lesson PRs are
joined; do not hand them in.

## 9. Before you hand in

- Every answer came from `apt-answers.mjs`, never typed; every solution's last line states the answer.
- The leak test is clean; the numbers in the step-through's text are the scene's numbers.
- Telugu only in `words` (none in Chapter 21); no arrows, emoji or links; made-up names.
- Nothing is used before its lesson; the assignment joins earlier lessons only.
- The style fits the lesson's exam tags, and every question is original.

## 10. Shared files

A lesson PR changes only its own three files. Never edit a shared file in it: `order.json`, `course.json`,
`videos.txt`, the glossary, `quiz_keys.json`, the scenes and methods (`lib/lessons/apt`), the verifier
(`lib/aptitudecourse`), `backend/tests/apt_solve.py`, the styles, the generated keys files, or any file of an existing
lesson. If a lesson needs a new scene, method, solve kind, glossary term or a fix to a shared file, write the lesson
as far as it goes and report what it needs.
