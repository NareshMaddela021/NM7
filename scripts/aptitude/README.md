# Placement aptitude: writing a topic

Each of the 26 topics (`frontend/src/content/aptitude/topics.json`) gets 100 questions: 40 easy, 40 medium, 20 hard,
unless its line in `topics.json` sets its own `"plan"` (Pseudocode: 300 questions, 120 / 120 / 60; Cloud: 60,
24 / 24 / 12; AI literacy: 40, 16 / 16 / 8; see below).
You write them in a Python source file, `scripts/aptitude/topics/<topic>.py`, and the builder checks every question
and writes the app's file:

```
python3 scripts/aptitude/build_topic.py <topic> scripts/aptitude/topics/<topic>.py            # check and write
python3 scripts/aptitude/build_topic.py <topic> scripts/aptitude/topics/<topic>.py --partial  # check a draft only
python3 scripts/aptitude/build_topic.py <topic> scripts/aptitude/topics/<topic>.py --balance  # spread answers A..D
python3 scripts/aptitude/build_topic.py <topic> scripts/aptitude/topics/<topic>.py --verify   # are the files up to date?
python3 scripts/aptitude/build_topic.py --self-test                                            # test the builder
```

It writes `frontend/src/content/aptitude/questions/<topic>.json` (and `passages/<topic>.json` for reading
comprehension). Nothing is written unless every check passes. Then `npx vitest run src/content/aptitude` (from
`frontend/`) checks the written file again. A topic shows in the app as soon as its file is there (open it at
`/me/practice/aptitude/<topic>`); it is listed for everyone once its line in `topics.json` has `"live": true`.

## The source file

`QUESTIONS` is a list of dicts (write them out, or build them with loops and functions). Reading comprehension also
has `PASSAGES = {"rc-1": {"title": "...", "text": "..."}}` and each of its questions sets `"passage": "rc-1"`
(3 to 5 questions per passage).

| Key | What |
| --- | --- |
| `level` | `"easy"`, `"medium"` or `"hard"`. Ids are given in order per level (`e1`..`e40`, `m1`..`m40`, `h1`..`h20`); set `"id": "m7"` to fix one. |
| `text` | The question. Plain text; `**bold**` and line breaks (`\n`) work. |
| `options` | Exactly 4 strings, distinct (also as numbers: `"0.5"` and `"1/2"` are the same option). |
| `answer` | 0 to 3, the right option. |
| `hints` | 3 hints, from gentle to nearly the answer. |
| `solution` | Step by step. |
| `shortcut` | The faster trick. |
| `mistake` | `{"option": <a wrong option>, "text": "the common mistake that leads to it"}` |
| `distractors` | `{<wrong option>: "the mistake that gives this option"}` for every wrong option. |
| `similar` | 2 or 3 ids in the same topic, e.g. `["e4", "m2"]`. |
| `seconds` | Suggested time, 15 to 600 (default 45 / 75 / 120 by level). |
| `data` | DI only: `{"table": {"caption", "columns", "rows"}}` or `{"chart": {"type": "bar" / "line" / "pie", "title", "xLabel", "yLabel", "unit", "labels", "series": [{"name", "values"}]}}`. A pie chart has one series. |
| `passage` | Reading comprehension only: the passage id. |
| `check` | Quant and DI (required): the exact answer, as a Python expression string, a function, or a value. |
| `values` | Optional: the exact value of each option (`None` for a non-number), when the text can't be read as a number. |
| `time_unit` | Optional: when options mix units (`"2 hours 30 minutes"`, `"150 minutes"`), the unit the check returns. |
| `solve` | Reasoning (required, or a `check` for a numeric series): a function that tries every possibility and returns the set of option indices that fit. |
| `code` | Pseudocode only (required): the snippet, shown monospace exactly as written; at most 40 lines of 72 characters, no tabs. |
| `python` | Pseudocode only (required, stays in the source): the snippet translated to Python; the builder runs it. |
| `subtopic` | Pseudocode only (stays in the source): the idea tested, e.g. `"loops"`. |
| `excel`, `sql`, `ip`, `complexity` | Technical only (optional, stay in the source): what the builder works out itself; see Technical below. |

### How `check` is compared

The check runs with `Fraction` (also `F`), `math`, `comb`, `perm`, `factorial`, `gcd`, `lcm`, and for DI `col("Column")`,
`row("Row label")`, `series("Series name")` (or `series()` for the first) and `labels`, all read from the question's
own `data`. It may return an int, a `Fraction`, a float (read exactly, so `0.1` is 1/10), a tuple for a ratio
(`(2, 3)` equals the option `2:3` or `4:6`), or a string (compared with the options as text or as a number).

Options are read like this: `1250`, `1,25,000`, `12.5`, `3/4`, `2 1/2`, `2½`, `₹1,250`, `Rs. 12.5 lakh`, `25%`
(reads as 25, not 0.25), `3:4` and `2:3:5` (ratios), `10:30 am` (10.5), `54 km/h` / `12 years` / `₹40 per kg`
(the number), and durations: `45 days`; `2 hours 30 minutes` and `2.5 hours` and `150 minutes` all become hours (the
largest unit used) unless `time_unit` says otherwise. `None of these` and `Cannot be determined` are not numbers.
Exactly one option must equal the check's answer, and it must be `answer`.

### `solve` for reasoning

`solve()` (or `solve(q)`, getting the question) must try every case, not reason its way to one answer: every
arrangement for seating, every relation for blood relations, every shift for coding, every Venn model for syllogisms.
It returns the option indices that are consistent with the question; the builder requires exactly `{answer}`. For
"Cannot be determined" questions, return that option's index when more than one case fits.

### Other rules the builder checks

- Each answer slot A, B, C, D is 15% to 35% of the topic. `--balance` spreads them by swapping two options per
  question (so then no text may say "option B"; the page labels the common mistake's option itself).
- No near-duplicates of questions in other topic files (numbers masked, word 5-grams, Jaccard over 0.8), and no two
  questions with the same text in a topic.
- Our own words, Indian context. Never name outside practice sites, never link anywhere, never say a company asked a
  question ("the kind asked in service-company campus tests" is fine). No emoji, arrows or check-mark symbols; the
  rupee and degree signs are fine.

### Pseudocode (`scripts/aptitude/topics/pseudocode.py`)

Build with `--balance`. Each question's `python` runs with a small prelude: `div(a, b)` and `mod(a, b)` are integer
division and remainder that truncate toward zero (C style: `div(-7, 2)` is -3, `mod(-7, 3)` is -1) and `show(...)`
is Print (every value goes on one line, separated by one space). Exactly one option must equal what it prints, and
it must be `answer`, or nothing is written. Translate line for line and write C precedence out with brackets (Python
puts `&`, `^`, `|` above the comparisons; C puts them below), use `int(a > b)` where a comparison is used as a
number, `range(lo, hi + 1)` for an inclusive for loop, 0-based lists for arrays and strings, `global` for globals,
and a module-level variable for a `static` one. The topic's `intro` in `topics.json` tells the learner the same rules.

The build also writes `scripts/aptitude/verified/pseudocode.json`: per question its id, level, subtopic, the printed
output, the SHA-256 of the code and the translation. `aptitudeTopics.test.js` re-checks the app's file against it
without Python (the code shown is the code that ran, the output is the answer and no other option), and with python3
(required on CI) runs `--verify`, which re-runs every translation and fails if a file is out of date.

### Technical (MS Office, networking and security, cloud, CS fundamentals, AI literacy)

The five sources build their questions with `scripts/aptitude/techkit.py` (`Topic.add(level, subtopic, text, right,
[(wrong, why) x 3], hints, solution, shortcut, ...)`). Build with `--balance`. A technical question may show `code`
(an SQL query with its tables, a short Python or C snippet), labelled Code in the app. Where the answer can be worked
out by a program, the source says how and the builder (`scripts/aptitude/tech_verify.py`, standard library only)
works it out; exactly one option must equal the result and it must be `answer`, or nothing is written:

- `excel`: `{"cells": {"A1": 12, ...}, "formula": "=SUM(A1:A3)"}`, or `{"copy": [formula, "C2", "D5"]}` for what a
  copied formula becomes. A small Excel evaluator works it out (precedence, blanks, text, the common functions). If the
  `formulas` package is installed the builder also checks the value with it and fails on a difference; CI does not need it.
- `sql`: `{"setup": "CREATE TABLE ...; INSERT ...", "query": "SELECT ..."}`, run on SQLite in memory.
- `ip`: a function returning the answer, computed with Python's `ipaddress`.
- `complexity`: `{"python": "def f(n): ... work()"}`; the builder counts `work()` calls for growing `n` and fits a
  Big-O class. It refuses a fit that is not clear-cut, so only use it for loops whose growth is unambiguous.
- `check`: as for quant (a number).

The rest (concepts, definitions, which tool does what) are reviewed by hand. In the technical group a masked 5-gram
near-duplicate inside a topic is an error, and so is a question whose text (and code) is 90% or more the same as
another technical question by `difflib`.

## Two complete examples

```python
from fractions import Fraction
from itertools import permutations

QUESTIONS = [
    {
        "level": "easy",
        "text": "A shirt marked at ₹800 is sold at a **15%** discount. What is the selling price?",
        "options": ["₹680", "₹120", "₹785", "₹920"],
        "answer": 0,
        "check": "800 * (1 - Fraction(15, 100))",
        "hints": ["The discount is a part of the marked price.", "15% of ₹800 is ₹120.", "Take ₹120 away from ₹800."],
        "solution": "Discount = 15% of ₹800 = ₹120.\nSelling price = ₹800 - ₹120 = ₹680.",
        "shortcut": "Pay 85% of the price: 0.85 x 800 = ₹680.",
        "mistake": {"option": 1, "text": "Stopping at the discount (₹120) instead of the price paid."},
        "distractors": {
            1: "This is the discount, not the price paid.",
            2: "Took 15 rupees off instead of 15 percent.",
            3: "Added 15% instead of taking it off.",
        },
        "similar": ["e2", "m1"],
        "seconds": 45,
    },
]


def _second_from_left():
    """Every order of A..E (left to right, facing north) that fits the clues; the option for seat 2."""
    options = ["D", "E", "B", "C"]
    fits = set()
    for row in permutations("ABCDE"):
        if row[0] == "A" and row[2] == "C" and row.index("B") == row.index("C") + 1 and row[1] != "E":
            fits.add(options.index(row[1]))
    return fits


QUESTIONS += [
    {
        "level": "easy",
        "text": "Five friends A, B, C, D and E sit in a row facing north. C is in the middle. A is at the left end. "
                "B sits to the immediate right of C. E does not sit next to A.\nWho sits second from the left?",
        "options": ["D", "E", "B", "C"],
        "answer": 0,
        "solve": _second_from_left,
        "hints": ["Fix A at place 1 and C at place 3.", "B is at place 4.", "E cannot be at place 2."],
        "solution": "Places 1 to 5 from the left: A = 1, C = 3, B = 4.\nE is not next to A, so E is not at 2: E = 5, D = 2.",
        "shortcut": "Only places 2 and 5 are left; E cannot take 2.",
        "mistake": {"option": 1, "text": "Missing the clue that E is not next to A."},
        "distractors": {1: "Ignored that E does not sit next to A.", 2: "Counted from the right end.", 3: "Gave the middle seat."},
        "similar": ["e2", "m1"],
        "seconds": 60,
    },
]
```

The first is a quant question (`check`), the second a reasoning question (`solve`); in a real file each would live in
its own topic's source. `--self-test` runs both examples through the checks.

## What the app gets

One JSON list per topic, one question per line, in id order:

```json
{"id": "apt-percentages-e1", "topic": "percentages", "level": "easy", "text": "...", "options": ["₹680", "₹120", "₹785", "₹920"], "answer": 0, "hints": ["...", "...", "..."], "solution": "...", "shortcut": "...", "mistake": {"option": 1, "text": "..."}, "distractors": {"1": "...", "2": "...", "3": "..."}, "similar": ["apt-percentages-e2", "apt-percentages-m1"], "seconds": 45}
```

DI questions also carry `data`, reading comprehension questions `passage`. The `check`, `solve`, `values` and
`time_unit` keys stay in the source.
