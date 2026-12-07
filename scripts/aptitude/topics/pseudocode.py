"""Pseudocode: 120 easy, 120 medium, 60 hard output questions.

Build with:  python3 scripts/aptitude/build_topic.py pseudocode scripts/aptitude/topics/pseudocode.py --balance

Every question is written by a small template (one per idea) that fills in numbers, and carries:
  - "code": the pseudocode the learner reads (the placement-test style: "Integer a, b", "Set a = 5",
    "for (each i from 1 to 3)", "end for", "Print a");
  - "python": a line-for-line Python translation, run by the builder with its PRELUDE (div / mod truncate toward
    zero like C, show() is Print). The builder runs it and fails unless its output is exactly the stored answer;
  - the answer itself, worked out here a second, independent way (a formula, or a plain Python expression that does
    not copy the snippet's steps), and three wrong options, each from a named mistake.

The conventions the snippets follow (and topics.json's "intro" tells the learner): integer "/" truncates toward
zero, "mod" keeps the sign of the left number, C operator precedence (the translation writes the brackets out),
comparisons used as numbers are 1 / 0, for loops include both ends, arrays and strings start at 0, integers are
passed by value and arrays / objects by reference, every Print adds a value to one line separated by spaces.
"""

import math
import re
from functools import reduce

QUESTIONS = []
SUBTOPICS = ["operators", "conditionals", "loops", "functions", "arrays-strings", "bitwise", "division-modulo",
             "scope", "oop"]  # fmt: skip
SECONDS = {"easy": 60, "medium": 90, "hard": 150}
ASK = [
    "What will be the output of the following pseudocode?",
    "What does the following pseudocode print?",
    "What is printed when this pseudocode runs?",
    "Find the output of the pseudocode below.",
]
_ask = [0]


def tdiv(a, b):
    """Integer division toward zero, written independently of the builder's div()."""
    return int(math.copysign(abs(a) // abs(b), a * b)) if a * b != 0 else 0


def tmod(a, b):
    return int(math.copysign(abs(a) % abs(b), a)) if a != 0 else 0


def norm(s):
    return re.sub(r"[\s,]", "", re.sub(r"rs\.?|₹|inr", "", str(s).lower())).rstrip(".")


def L(*lines):
    return "\n".join(lines)


def fmt(v):
    if isinstance(v, (list, tuple)):
        return " ".join(str(x) for x in v)
    return str(v)


def Q(level, sub, code, py, expect, wrong, hints, solution, shortcut, text=None, seconds=None):
    """One question. expect: the answer (worked out independently); wrong: [(value, why)] candidates, the first
    three that differ from the answer and from each other become the wrong options."""
    level = {"e": "easy", "m": "medium", "h": "hard"}[level]
    assert sub in SUBTOPICS, sub
    right = fmt(expect)
    seen = {norm(right)}
    picked = []
    for v, why in wrong:
        s = fmt(v)
        if norm(s) in seen or not s.strip():
            continue
        seen.add(norm(s))
        picked.append((s, why))
        if len(picked) == 3:
            break
    if len(picked) < 3:
        raise ValueError(f"not enough distinct wrong options for {sub} {level}: {right} / {wrong}\n{code}")
    if text is None:
        text = ASK[_ask[0] % len(ASK)]
        _ask[0] += 1
    QUESTIONS.append({
        "level": level,
        "subtopic": sub,
        "text": text,
        "code": code,
        "python": py,
        "options": [right] + [s for s, _ in picked],
        "answer": 0,
        "hints": hints,
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": 1, "text": picked[0][1]},
        "distractors": {k + 1: why for k, (_, why) in enumerate(picked)},
        "seconds": seconds or SECONDS[level],
    })


# ================================================================ 1. operators and precedence

def op_mul_add(a, b, c):
    code = L("Integer a, b, x", f"Set a = {a}, b = {b}", f"x = a + b * {c}", "Print x")
    py = L(f"a = {a}; b = {b}", f"x = a + (b * {c})", "show(x)")
    Q("e", "operators", code, py, a + b * c,
      [((a + b) * c, "Worked left to right and added a and b before multiplying."),
       (a + b + c, "Read * as +."),
       (a * b * c, "Multiplied all three numbers."),
       (a * c + b, "Multiplied a instead of b by the number.")],
      ["* is done before +.", f"First b * {c}.", f"b * {c} = {b * c}."],
      f"Multiplication comes first: b * {c} = {b * c}. Then a + {b * c} = {a + b * c}.",
      "Do every * / mod before any + or -.")


def op_mod_add(a, b, c):
    code = L("Integer a, b, x", f"Set a = {a}, b = {b}", f"x = a + b mod {c}", "Print x")
    py = L(f"a = {a}; b = {b}", f"x = a + mod(b, {c})", "show(x)")
    Q("e", "operators", code, py, a + b % c,
      [((a + b) % c, "Added first and then took the remainder; mod is done before +."),
       (a + b // c, "Took the quotient b / c instead of the remainder."),
       (a + b, "Ignored the mod."),
       (a + c, "Used the divisor in place of the remainder.")],
      ["mod has the same precedence as * and /.", f"Work out b mod {c} first.", f"{b} mod {c} = {b % c}."],
      f"mod binds tighter than +: {b} mod {c} = {b % c}, then {a} + {b % c} = {a + b % c}.",
      "Treat mod like *: it goes before +.")


def op_paren_div(a, b, c, d):
    s = a + b
    code = L("Integer a, b, x", f"Set a = {a}, b = {b}", f"x = (a + b) / {c} * {d}", "Print x")
    py = L(f"a = {a}; b = {b}", f"x = div(a + b, {c}) * {d}", "show(x)")
    exact = s * d / c
    Q("e", "operators", code, py, (s // c) * d,
      [(s // (c * d), f"Worked right to left and did {c} * {d} first; / and * go left to right."),
       (f"{exact:g}", f"Kept the fraction: integer / drops it, so {s} / {c} is {s // c}."),
       (a + (b // c) * d, "Ignored the brackets."),
       ((s // c) + d, "Added the last number instead of multiplying.")],
      ["Brackets first.", "/ and * have the same precedence: go left to right.", f"{s} / {c} = {s // c} (integer)."],
      f"(a + b) = {s}. Then left to right: {s} / {c} = {s // c} (the fraction is dropped), and {s // c} * {d} = {(s // c) * d}.",
      "Same-level operators go left to right; integer / drops the fraction straight away.")


def op_compare_sum(a, b, c):
    code = L("Integer a, b, c, x", f"Set a = {a}, b = {b}, c = {c}", "x = (a > b) + (b > c) + (a == c) + (a < c)",
             "Print x")
    py = L(f"a = {a}; b = {b}; c = {c}", "x = int(a > b) + int(b > c) + int(a == c) + int(a < c)", "show(x)")
    parts = [a > b, b > c, a == c, a < c]
    n = sum(parts)
    Q("e", "operators", code, py, n,
      [(4 - n, "Counted the false comparisons instead of the true ones."),
       (a + b + c, "Added the numbers instead of the 1 / 0 results."),
       (n + 1 if n < 4 else n - 1, "Counted one false comparison as true." if n < 4 else "Missed one true comparison."),
       (4, "Took every comparison as true."),
       (0, "Thought a comparison has no number value.")],
      ["A comparison gives 1 when true, 0 when false.", "Check each of the four comparisons.",
       f"Here they give {', '.join(str(int(p)) for p in parts)}."],
      f"a > b is {int(parts[0])}, b > c is {int(parts[1])}, a == c is {int(parts[2])}, a < c is {int(parts[3])}. "
      f"Sum = {n}.",
      "Count how many of the comparisons are true.")


def op_mixed(a, b, c, d, e, f):
    code = L("Integer x", f"x = {a} - {b} * {c} / {d} + {e} mod {f}", "Print x")
    py = L(f"x = {a} - div({b} * {c}, {d}) + mod({e}, {f})", "show(x)")
    want = a - (b * c) // d + e % f
    Q("m", "operators", code, py, want,
      [(a - b * (c // d) + e % f, f"Did {c} / {d} first; * and / go left to right, so {b} * {c} comes first."),
       ((a - b) * c // d + e % f, f"Did {a} - {b} first; - comes after * and /."),
       (a - (b * c) // d + e // f, "Took the quotient for mod instead of the remainder."),
       (a - (b * c) // d + e, "Dropped the mod."),
       (a - (b * c) // d - e % f, "Subtracted the last part as well.")],
      ["* / and mod first, left to right.", f"{b} * {c} = {b * c}, then / {d}.", f"{e} mod {f} = {e % f}."],
      f"{b} * {c} = {b * c}; {b * c} / {d} = {(b * c) // d}; {e} mod {f} = {e % f}. "
      f"Then {a} - {(b * c) // d} + {e % f} = {want}.",
      "Underline the * / mod parts, work them out, then do + and - left to right.")


def op_logic(a, b, c):
    code = L("Integer a, b, c, s", f"Set a = {a}, b = {b}, c = {c}, s = 0",
             "if (a > b || b > c && c > a)", "    s = s + 1", "end if",
             "if ((a > b || b > c) && c > a)", "    s = s + 2", "end if",
             "if (!(a > b) && c >= b)", "    s = s + 4", "end if", "Print s")
    py = L(f"a = {a}; b = {b}; c = {c}; s = 0",
           "if (a > b) or ((b > c) and (c > a)):", "    s = s + 1",
           "if ((a > b) or (b > c)) and (c > a):", "    s = s + 2",
           "if (not (a > b)) and (c >= b):", "    s = s + 4", "show(s)")
    p, q_, r = a > b, b > c, c > a
    one = p or (q_ and r)
    two = (p or q_) and r
    three = (not p) and c >= b
    want = one * 1 + two * 2 + three * 4
    left = (p or q_) and r  # reading the first condition left to right
    Q("m", "operators", code, py, want,
      [(left * 1 + two * 2 + three * 4, "Read the first condition left to right; && is done before ||."),
       (want ^ 2, "Got the second condition wrong; its brackets make c > a decide it."),
       (want ^ 4, "Misread the ! in the third condition."),
       (want ^ 1, "Got the first condition wrong."),
       (7 - want, "Swapped true and false for every condition.")],
      ["&& binds tighter than ||.", "a > b || (b > c && c > a) is the first condition.",
       f"The three conditions are {int(one)}, {int(two)} and {int(three)}."],
      f"a > b is {int(p)}, b > c is {int(q_)}, c > a is {int(r)}. First: {int(p)} || ({int(q_)} && {int(r)}) = {int(one)}. "
      f"Second: ({int(p)} || {int(q_)}) && {int(r)} = {int(two)}. Third: !{int(p)} && (c >= b) = {int(three)}. "
      f"s = {want}.",
      "Put brackets around every && before you start.")


def op_shift_add(a, b, c):
    code = L("Integer a, x", f"Set a = {a}", f"x = a << {b} + {c}", "Print x")
    py = L(f"a = {a}", f"x = a << ({b} + {c})", "show(x)")
    Q("m", "operators", code, py, a << (b + c),
      [((a << b) + c, "Shifted first; + binds tighter than <<."),
       (a * (b + c), "Read << as multiply by the number."),
       (a << b, f"Dropped the + {c}."),
       (a * 2 * (b + c), "Took each shift step as adding 2a."),
       (a + b + c, "Read << as +.")],
      ["+ comes before << in C precedence.", f"So the shift amount is {b} + {c}.", "a << n is a times 2 to the n."],
      f"+ is done first: {b} + {c} = {b + c}. Then {a} << {b + c} = {a} x {2 ** (b + c)} = {a << (b + c)}.",
      "Shifts are weaker than + and -: add first, then shift.")


def op_bitand_eq(a, b, c, d):
    code = L("Integer a, b, x, y", f"Set a = {a}, b = {b}", f"x = a & b == {c}", f"y = a | b > {d}", "Print x, y")
    py = L(f"a = {a}; b = {b}", f"x = a & int(b == {c})", f"y = a | int(b > {d})", "show(x, y)")
    x, y = a & int(b == c), a | int(b > d)
    xw, yw = int((a & b) == c), int((a | b) > d)
    Q("h", "operators", code, py, [x, y],
      [([xw, yw], "Did & and | first; in C they come after == and >."),
       ([xw, y], "Did & before ==; & is weaker than ==."),
       ([x, yw], "Did | before >; | is weaker than >."),
       ([a & b, a | b], "Ignored the comparisons.")],
      ["In C, == and > bind tighter than & and |.", f"x = a & (b == {c}).", f"b == {c} is {int(b == c)}, b > {d} is {int(b > d)}."],
      f"x = a & (b == {c}) = {a} & {int(b == c)} = {x}. y = a | (b > {d}) = {a} | {int(b > d)} = {y}.",
      "& ^ | sit below the comparisons: compare first, then combine the bits.")


def op_short_circuit(n, use_or):
    if use_or:
        cond, pycond = "if (check(i) == 1 || check(i + 1) == 1)", "if check(i) == 1 or check(i + 1) == 1:"
        s = n * (n + 1) // 2
        calls = n + n // 2
        nos = 2 * n
    else:
        cond, pycond = "if (check(i) == 0 && check(i + 1) == 1)", "if check(i) == 0 and check(i + 1) == 1:"
        s = sum(range(2, n + 1, 2))
        calls = n + n // 2
        nos = 2 * n
    code = L("Integer calls = 0", "Integer check(Integer x)", "    calls = calls + 1", "    return x mod 2",
             "end function", "Integer i, s = 0", f"for (each i from 1 to {n})", f"    {cond}", "        s = s + i",
             "    end if", "end for", "Print s, calls")
    py = L("calls = 0", "def check(x):", "    global calls", "    calls = calls + 1", "    return mod(x, 2)",
           "s = 0", f"for i in range(1, {n} + 1):", f"    {pycond}", "        s = s + i", "show(s, calls)")
    Q("h", "operators", code, py, [s, calls],
      [([s, nos], "Called check twice every time; the second test is skipped once the answer is known."),
       ([s, n], "Thought the second check is never called."),
       ([sum(range(1, n + 1, 2)), calls], "Added only odd i; for even i the second check is true." if use_or
        else "Added the odd values of i; the test passes when i is even."),
       ([calls, s], "Printed the two values the other way round.")],
      ["|| stops when its left side is true; && stops when its left side is false.",
       "check(x) is 1 for odd x.", f"The second call happens for {n // 2} values of i."],
      f"For each i, check(i) runs ({n} calls). {'For even i the left side is false, so' if use_or else 'For even i the left side is true, so'} "
      f"check(i + 1) also runs: {n // 2} more calls, {calls} in all. s = {s}.",
      "Count only the calls that are needed to decide the condition.")


for a_, b_, c_ in [(4, 3, 2), (7, 2, 5), (10, 4, 3), (6, 5, 4)]:
    op_mul_add(a_, b_, c_)
for a_, b_, c_ in [(10, 17, 5), (3, 20, 6), (8, 14, 4), (5, 23, 7)]:
    op_mod_add(a_, b_, c_)
for args in [(7, 6, 4, 3), (9, 8, 5, 2), (11, 3, 4, 5), (20, 5, 6, 4)]:
    op_paren_div(*args)
for args in [(5, 3, 8), (2, 7, 2), (9, 9, 4), (4, 1, 6)]:
    op_compare_sum(*args)
for args in [(30, 7, 4, 3, 17, 5), (50, 9, 5, 4, 22, 6), (25, 6, 7, 4, 19, 4), (40, 8, 3, 5, 29, 8)]:
    op_mixed(*args)
for args in [(3, 5, 7), (8, 2, 6), (4, 4, 1), (2, 9, 5)]:
    op_logic(*args)
for args in [(3, 1, 2), (5, 2, 1), (1, 3, 2), (7, 2, 1)]:
    op_shift_add(*args)
for args in [(6, 4, 4, 3), (10, 2, 2, 1), (12, 4, 4, 2)]:
    op_bitand_eq(*args)
for n_, u_ in [(5, True), (6, False), (7, True)]:
    op_short_circuit(n_, u_)


# ================================================================ 2. conditionals

def cond_even_odd(x, y):
    code = L("Integer x, y", f"Set x = {x}, y = {y}", "if (x mod 2 == 0)", "    y = y + x", "else", "    y = y - x",
             "end if", "Print y")
    py = L(f"x = {x}; y = {y}", "if mod(x, 2) == 0:", "    y = y + x", "else:", "    y = y - x", "show(y)")
    even = x % 2 == 0
    want = y + x if even else y - x
    Q("e", "conditionals", code, py, want,
      [(y - x if even else y + x, f"Took the other branch; {x} is {'even' if even else 'odd'}."),
       (y, "Thought y does not change."),
       (x, "Printed x instead of y."),
       (want + x if even else want - x, "Added (or took away) x twice.")],
      ["x mod 2 is 0 for an even x.", f"{x} mod 2 = {x % 2}.", f"So the {'if' if even else 'else'} branch runs."],
      f"{x} mod 2 = {x % 2}, so {'x is even and y = y + x' if even else 'x is odd and y = y - x'} = {want}.",
      "Decide even or odd first; only one branch runs.")


def cond_else_if(n, p, q, r):
    code = L("Integer n, r", f"Set n = {n}, r = 0", "if (n > 10)", f"    r = r + {p}", "else if (n > 5)",
             f"    r = r + {q}", "end if", "if (n > 3)", f"    r = r + {r}", "end if", "Print r")
    py = L(f"n = {n}; r = 0", "if n > 10:", f"    r = r + {p}", "elif n > 5:", f"    r = r + {q}",
           "if n > 3:", f"    r = r + {r}", "show(r)")
    first = p if n > 10 else q if n > 5 else 0
    last = r if n > 3 else 0
    want = first + last
    sep = (p if n > 10 else 0) + (q if n > 5 else 0) + last
    Q("e", "conditionals", code, py, want,
      [(sep, "Treated else if as a separate if; it is skipped once the first test is true."),
       (first, "Stopped after the first if-else; the last if is a separate test."),
       (last, "Missed the first if-else block."),
       (p + q + r, "Ran every block."),
       (want + r, "Added the last block twice.")],
      ["An else if runs only when the tests above it are false.", "The last if is separate: it is always tested.",
       f"With n = {n}: first block adds {first}, last adds {last}."],
      f"n = {n}: {'n > 10, so r = r + ' + str(p) if n > 10 else 'n > 10 is false; n > 5, so r = r + ' + str(q)}. "
      f"Then n > 3 is {'true' if n > 3 else 'false'}, adding {last}. r = {want}.",
      "Inside one if / else if chain at most one block runs; a new if starts a new chain.")


def cond_signs(a, b):
    code = L("Integer a, b", f"Set a = {a}, b = {b}", "if (a > 0 && b > 0)", "    Print a * b",
             "else if (a > 0 || b > 0)", "    Print a + b", "else", "    Print a - b", "end if")
    py = L(f"a = {a}; b = {b}", "if a > 0 and b > 0:", "    show(a * b)", "elif a > 0 or b > 0:",
           "    show(a + b)", "else:", "    show(a - b)")
    want = a * b if a > 0 and b > 0 else a + b if a > 0 or b > 0 else a - b
    Q("e", "conditionals", code, py, want,
      [(a * b, "Took && as true; both numbers must be above 0."),
       (a + b, "Took the else if branch."),
       (a - b, "Took the else branch."),
       (b - a, "Took the else branch and subtracted the wrong way round."),
       (abs(a) + abs(b), "Dropped the minus signs.")],
      ["&& needs both sides true; || needs one.", f"a > 0 is {'true' if a > 0 else 'false'}, b > 0 is {'true' if b > 0 else 'false'}.",
       "Only the first true branch runs."],
      f"a > 0 is {'true' if a > 0 else 'false'} and b > 0 is {'true' if b > 0 else 'false'}, so the "
      f"{'first' if a > 0 and b > 0 else 'second' if a > 0 or b > 0 else 'last'} branch prints {want}.",
      "Check the signs, then pick the one branch that runs.")


def cond_ternary(a, b):
    c = a - b if a > b else b - a
    want = c // 2 if c % 2 == 0 else c * 3 + 1
    code = L("Integer a, b, c", f"Set a = {a}, b = {b}", "c = (a > b) ? a - b : b - a",
             "c = (c mod 2 == 0) ? c / 2 : c * 3 + 1", "Print c")
    py = L(f"a = {a}; b = {b}", "c = (a - b) if (a > b) else (b - a)", "c = div(c, 2) if (mod(c, 2) == 0) else (c * 3 + 1)",
           "show(c)")
    Q("e", "conditionals", code, py, want,
      [(c, "Stopped after the first line."),
       (c * 3 + 1 if c % 2 == 0 else c // 2, f"Took the wrong side of the second ?: ; {c} is {'even' if c % 2 == 0 else 'odd'}."),
       (a - b if a <= b else b - a, "Took the wrong side of the first ?: and got a negative c."),
       ((a - b if a <= b else b - a) * 3 + 1, "Used a negative c in the second line.")],
      ["x ? y : z gives y when x is true, else z.", f"First c = {c}.", f"{c} is {'even' if c % 2 == 0 else 'odd'}."],
      f"a > b is {'true' if a > b else 'false'}, so c = {c}. {c} mod 2 = {c % 2}, so c = "
      f"{f'{c} / 2' if c % 2 == 0 else f'{c} * 3 + 1'} = {want}.",
      "?: is a short if-else: test, then take one of the two values.")


def cond_leap(years):
    def leap(y):
        return y % 400 == 0 or (y % 4 == 0 and y % 100 != 0)
    want = sum(leap(y) for y in years)
    arr = ", ".join(str(y) for y in years)
    code = L("Integer years[4] = {" + arr + "}", "Integer i, y, count = 0", "for (each i from 0 to 3)",
             "    y = years[i]", "    if (y mod 400 == 0)", "        count = count + 1",
             "    else if (y mod 100 == 0)", "        count = count + 0", "    else if (y mod 4 == 0)",
             "        count = count + 1", "    end if", "end for", "Print count")
    py = L(f"years = [{arr}]", "count = 0", "for i in range(0, 3 + 1):", "    y = years[i]",
           "    if mod(y, 400) == 0:", "        count = count + 1", "    elif mod(y, 100) == 0:",
           "        count = count + 0", "    elif mod(y, 4) == 0:", "        count = count + 1", "show(count)")
    Q("m", "conditionals", code, py, want,
      [(sum(y % 4 == 0 for y in years), "Only checked mod 4; years like 1900 that end in 00 are caught first."),
       (sum(y % 4 == 0 and y % 100 != 0 for y in years), "Missed the mod 400 test that comes first."),
       (4 - want, "Counted the years that do not reach count = count + 1."),
       (want + 1 if want < 4 else want - 1, "Slipped on one year."),
       (sum(y % 400 == 0 for y in years), "Only counted the mod 400 years."),
       (4, "Counted every year."),
       (0, "Thought no year reaches count = count + 1."),
       (want - 1 if want > 0 else want + 2, "Slipped on one year.")],
      ["The tests run in order; the first true one wins.", "A year ending in 00 needs mod 400 to count.",
       "Go through the four years one by one."],
      "Year by year: " + "; ".join(f"{y} {'counts' if leap(y) else 'does not'}" for y in years) + f". count = {want}.",
      "This is the leap-year rule: every 4 years, except 00 years, except every 400.")


def cond_switch(n, w):
    k = n % 4
    p, q, r, s = w
    # fall through from the matching case until break (after case 1) or the end
    order = [(0, p), (1, q), (2, r), (3, s)]
    want = 0
    started = False
    for case, add in order:
        if case == k:
            started = True
        if started:
            want += add
            if case == 1:
                break
    nobreak = {0: p, 1: q, 2: r, 3: s}[k]
    code = L("Integer n, x", f"Set n = {n}, x = 0", "switch (n mod 4)", f"    case 0: x = x + {p}",
             f"    case 1: x = x + {q}", "            break", f"    case 2: x = x + {r}", f"    default: x = x + {s}",
             "end switch", "Print x")
    py = L(f"n = {n}; x = 0", "k = mod(n, 4)", "# cases fall through until break",
           "if k == 0:", f"    x = x + {p}", "if k in (0, 1):", f"    x = x + {q}",
           "if k in (2, 3):", "    if k == 2:", f"        x = x + {r}", f"    x = x + {s}", "show(x)")
    Q("m", "conditionals", code, py, want,
      [(nobreak, "Stopped at the end of the matching case; without break it falls through to the next one."),
       (p + q + r + s, "Ran every case."),
       (sum(x for c, x in order if c >= k), "Kept going past the break."),
       (s, "Took the default only."),
       (want + s, "Also ran the default.")],
      [f"n mod 4 = {k}.", "A case without break falls into the next case.", "break leaves the switch."],
      f"n mod 4 = {k}, so it starts at {'case ' + str(k) if k < 3 else 'default'} and runs on until a break or the end: x = {want}.",
      "Find the starting case, then run down to the first break.")


def cond_triangle(a, b, c):
    if a + b <= c or a + c <= b or b + c <= a:
        want = 0
    elif a == b == c:
        want = 3
    elif a == b or b == c or a == c:
        want = 2
    else:
        want = 1
    why = {0: "Thought the sides cannot make a triangle.", 1: "Thought no two sides are equal.",
           2: "Thought exactly two sides are equal.", 3: "Thought all three sides are equal."}
    if want != 0:
        why[2 if want != 2 else 1] = why[2 if want != 2 else 1]
    code = L("Integer a, b, c, t", f"Set a = {a}, b = {b}, c = {c}", "if (a + b <= c || a + c <= b || b + c <= a)",
             "    t = 0", "else if (a == b && b == c)", "    t = 3", "else if (a == b || b == c || a == c)", "    t = 2",
             "else", "    t = 1", "end if", "Print t")
    py = L(f"a = {a}; b = {b}; c = {c}", "if a + b <= c or a + c <= b or b + c <= a:", "    t = 0",
           "elif a == b and b == c:", "    t = 3", "elif a == b or b == c or a == c:", "    t = 2", "else:", "    t = 1",
           "show(t)")
    Q("m", "conditionals", code, py, want, [(v, why[v]) for v in (0, 1, 2, 3) if v != want],
      ["The first test checks whether the sides can make a triangle.", f"a + b = {a + b}, a + c = {a + c}, b + c = {b + c}.",
       "Then count equal sides."],
      f"Sums of two sides: {a + b}, {a + c}, {b + c}; "
      + ("one is not more than the third side, so t = 0." if want == 0 else
         f"each is more than the third side, so it is a triangle; {['', 'no sides', 'two sides', 'all sides'][want]} equal, t = {want}."),
      "Triangle test first; only then look at equal sides.")


def cond_swaps(a, b, c, passes):
    lines = ["Integer a, b, c, t", f"Set a = {a}, b = {b}, c = {c}", "if (a > b)", "    t = a", "    a = b", "    b = t",
             "end if", "if (b > c)", "    t = b", "    b = c", "    c = t", "end if"]
    pyl = [f"a = {a}; b = {b}; c = {c}", "if a > b:", "    t = a; a = b; b = t", "if b > c:", "    t = b; b = c; c = t"]
    if passes == 3:
        lines += ["if (a > b)", "    t = a", "    a = b", "    b = t", "end if"]
        pyl += ["if a > b:", "    t = a; a = b; b = t"]
    lines.append("Print a, b, c")
    pyl.append("show(a, b, c)")
    v = [a, b, c]
    for i, j in [(0, 1), (1, 2), (0, 1)][:passes]:
        if v[i] > v[j]:
            v[i], v[j] = v[j], v[i]
    srt = sorted([a, b, c])
    Q("m", "conditionals", L(*lines), L(*pyl), v,
      [(srt if v != srt else [a, b, c], "Assumed the numbers end up sorted; only two swaps are tested." if v != srt
        else "Thought no swap happens."),
       (sorted([a, b, c], reverse=True), "Sorted from largest to smallest."),
       ([a, b, c], "Thought no swap happens."),
       ([v[1], v[0], v[2]], "Mixed up a and b after the swap."),
       ([c, b, a], "Reversed the numbers."),
       ([min(a, b), max(a, b), c], "Stopped after the first if."),
       ([v[0], v[2], v[1]], "Mixed up b and c after the swap.")],
      ["Each if swaps two neighbours when they are out of order.", "Follow a, b, c after every if.",
       f"After the first if: {min(a, b)}, {max(a, b)}, {c}."],
      f"Start {a}, {b}, {c}. Trace each if in order: the result is {v[0]}, {v[1]}, {v[2]}.",
      "Write the three values down and update them after each if; do not assume a full sort.")


def cond_sequential(x, y):
    code = L("Integer x, y", f"Set x = {x}, y = {y}", "if (x > y)", "    x = x - y", "end if", "if (x > y)",
             "    x = x - y", "end if", "if (x < y)", "    y = y - x", "end if", "Print x, y")
    py = L(f"x = {x}; y = {y}", "if x > y:", "    x = x - y", "if x > y:", "    x = x - y", "if x < y:", "    y = y - x",
           "show(x, y)")
    steps, X, Y = [], x, y
    for kind in ("x", "x", "y"):
        if kind == "x" and X > Y:
            X -= Y
            steps.append(f"{X + Y} > {Y}, so x = {X}")
        elif kind == "x":
            steps.append(f"{X} > {Y} is false")
        elif X < Y:
            Y -= X
            steps.append(f"{X} < {Y + X}, so y = {Y}")
        else:
            steps.append(f"{X} < {Y} is false")
    # mistake 1: every test uses the starting x and y (the changes still happen)
    A, B = x, y
    for kind in ("x", "x", "y"):
        if kind == "x" and x > y:
            A -= B
        elif kind == "y" and x < y:
            B -= A
    # mistake 2: read as one if / else if chain (only the first true block runs)
    C, D = x, y
    if x > y:
        C -= D
    elif x < y:
        D -= C
    Q("h", "conditionals", code, py, [X, Y],
      [([A, B], "Tested every if with the starting values; each if sees what the one before it left."),
       ([C, D], "Read the three ifs as one if / else if chain; they are separate, so each one is tested."),
       ([x, y], "Thought nothing changes."),
       ([Y, X], "Printed y and x the other way round.")],
      ["Each if uses the values left by the lines above it.", "Trace x and y after every block.",
       f"After the first if: x = {x - y if x > y else x}, y = {y}."],
      f"Start x = {x}, y = {y}. " + "; ".join(steps) + f". It prints {X} {Y}.",
      "Keep a two-column table for x and y and update it after each block.")


def _sw(i):
    """What one pass of cond_switch_loop adds for this i."""
    return (i + 1) if i % 3 == 0 else 1 if i % 3 == 1 else 2 * i


def cond_switch_loop(n):
    code = L("Integer i, s = 0", f"for (each i from 1 to {n})", "    switch (i mod 3)", "        case 0: s = s + i",
             "        case 1: s = s + 1", "                break", "        default: s = s + 2 * i", "    end switch",
             "end for", "Print s")
    py = L("s = 0", f"for i in range(1, {n} + 1):", "    k = mod(i, 3)", "    if k == 0:", "        s = s + i",
           "    if k in (0, 1):", "        s = s + 1", "    else:", "        s = s + 2 * i", "show(s)")
    want = sum((i + 1) if i % 3 == 0 else 1 if i % 3 == 1 else 2 * i for i in range(1, n + 1))
    nofall = sum(i if i % 3 == 0 else 1 if i % 3 == 1 else 2 * i for i in range(1, n + 1))
    Q("h", "conditionals", code, py, want,
      [(nofall, "Stopped at the end of case 0; it falls through into case 1 and adds 1 more."),
       (want + sum(2 * i for i in range(1, n + 1) if i % 3 != 2), "Ignored the break, so case 1 ran on into default."),
       (sum(range(1, n + 1)), "Added i every time."),
       (want - _sw(n), f"Stopped the loop at {n - 1}; it includes {n}."),
       (want + _sw(n + 1), f"Ran the loop on to {n + 1}.")],
      ["i mod 3 picks the case.", "case 0 has no break: it falls into case 1.", "case 1 ends with break."],
      f"For i mod 3 = 0 add i + 1, for 1 add 1, for 2 add 2i. Over i = 1 to {n}: s = {want}.",
      "Write what each remainder adds, then add up over the loop.")


for x_, y_ in [(6, 10), (7, 20), (12, 3), (9, 15)]:
    cond_even_odd(x_, y_)
for args in [(12, 1, 2, 4), (7, 3, 5, 10), (11, 6, 2, 3), (9, 2, 7, 1)]:
    cond_else_if(*args)
for a_, b_ in [(4, -3), (-2, -6), (5, 7)]:
    cond_signs(a_, b_)
for a_, b_ in [(9, 3), (4, 11), (15, 7)]:
    cond_ternary(a_, b_)
for ys in [(1900, 2000, 2024, 2023), (2100, 1996, 2400, 2004), (1800, 2020, 2022, 1600)]:
    cond_leap(ys)
for n_, w_ in [(8, (1, 2, 4, 8)), (10, (5, 3, 2, 1)), (12, (3, 6, 9, 12)), (14, (2, 5, 7, 10))]:
    cond_switch(n_, w_)
for args in [(3, 4, 5), (5, 5, 8), (2, 3, 6)]:
    cond_triangle(*args)
for args in [(9, 4, 2, 2), (5, 8, 1, 2), (7, 3, 1, 3), (6, 2, 4, 3)]:
    cond_swaps(*args)
for x_, y_ in [(17, 5), (14, 6), (13, 4)]:
    cond_sequential(x_, y_)
for n_ in [6, 8, 7]:
    cond_switch_loop(n_)


# ================================================================ 3. loops and nested loops

def loop_multiples(n, k):
    m = n // k
    want = k * m * (m + 1) // 2
    code = L("Integer i, s = 0", f"for (each i from 1 to {n})", f"    if (i mod {k} == 0)", "        s = s + i",
             "    end if", "end for", "Print s")
    py = L("s = 0", f"for i in range(1, {n} + 1):", f"    if mod(i, {k}) == 0:", "        s = s + i", "show(s)")
    Q("e", "loops", code, py, want,
      [(n * (n + 1) // 2, "Added every i; only the multiples pass the if."),
       (m, "Counted the multiples instead of adding them."),
       (want - k * m, f"Stopped before {k * m}; the loop includes {n}."),
       (want + k * (m + 1), f"Went one multiple past {n}.")],
      [f"Only multiples of {k} are added.", f"The multiples of {k} up to {n}: {', '.join(str(k * i) for i in range(1, m + 1))}.",
       "Add them."],
      f"The multiples of {k} from 1 to {n} are {', '.join(str(k * i) for i in range(1, m + 1))}; their sum is {want}.",
      f"{k} x (1 + 2 + ... + {m}) = {k} x {m * (m + 1) // 2} = {want}.")


def loop_digit_sum(n):
    want = sum(int(ch) for ch in str(n))
    code = L("Integer n, s", f"Set n = {n}, s = 0", "while (n > 0)", "    s = s + n mod 10", "    n = n / 10",
             "end while", "Print s")
    py = L(f"n = {n}; s = 0", "while n > 0:", "    s = s + mod(n, 10)", "    n = div(n, 10)", "show(s)")
    Q("e", "loops", code, py, want,
      [(len(str(n)), "Counted the digits instead of adding them."),
       (int(str(n)[::-1]), "Built the reversed number; the loop only adds the digits."),
       (want - n % 10, "Missed the last digit."),
       (want - int(str(n)[0]), "Stopped one pass early and missed the first digit.")],
      ["n mod 10 is the last digit.", "n / 10 drops the last digit.", "So s adds every digit once."],
      f"The loop adds the digits of {n} from the right: {' + '.join(str(n)[::-1])} = {want}.",
      "mod 10 and / 10 in a loop walk through the digits.")


def loop_doubling(n):
    c = max(0, (n - 1).bit_length())
    code = L("Integer i, c", "Set i = 1, c = 0", f"while (i < {n})", "    i = i * 2", "    c = c + 1", "end while",
             "Print c, i")
    py = L("i = 1; c = 0", f"while i < {n}:", "    i = i * 2", "    c = c + 1", "show(c, i)")
    Q("e", "loops", code, py, [c, 2 ** c],
      [([c - 1, 2 ** (c - 1)], f"Stopped one step early; the loop runs while i < {n}."),
       ([c + 1, 2 ** (c + 1)], "Ran one extra step."),
       ([c, 2 ** (c - 1)], "Printed i from before the last doubling."),
       ([n // 2, n], "Took i as going up to exactly n.")],
      ["i doubles every pass: 1, 2, 4, 8, ...", f"Stop as soon as i is {n} or more.", f"The first power of 2 not below {n} is {2 ** c}."],
      f"i goes 1, 2, 4, ... and stops at {2 ** c}, the first value not below {n}. That took {c} doublings.",
      "Find the first power of 2 that is at least n; c is its power.")


def loop_product(n, start):
    want = math.prod(range(start, n + 1))
    code = L("Integer i, p = 1", f"for (each i from {start} to {n})", "    p = p * i", "end for", "Print p")
    py = L("p = 1", f"for i in range({start}, {n} + 1):", "    p = p * i", "show(p)")
    Q("e", "loops", code, py, want,
      [(want // n, f"Stopped before {n}; the loop includes both ends."),
       (sum(range(start, n + 1)), "Added instead of multiplying."),
       (want * (n + 1), f"Went on to {n + 1}."),
       (want // start if start > 1 else want * 0 + math.prod(range(2, n)), f"Left out {start}." if start > 1 else "Left out the last number.")],
      ["p starts at 1 and is multiplied by each i.", f"i takes every value from {start} to {n}.",
       f"{' x '.join(str(i) for i in range(start, n + 1))}."],
      f"p = {' x '.join(str(i) for i in range(start, n + 1))} = {want}.",
      "A product loop from start to n multiplies every number in the range.")


def loop_nested_count(n, kind):
    if kind == "j>=i":
        inner, pyin, want = "for (each j from i to {n})", "for j in range(i, {n} + 1):", n * (n + 1) // 2
    elif kind == "j<i":
        inner, pyin, want = "for (each j from 1 to i - 1)", "for j in range(1, (i - 1) + 1):", n * (n - 1) // 2
    elif kind == "j>i":
        inner, pyin, want = "for (each j from i + 1 to {n})", "for j in range((i + 1), {n} + 1):", n * (n - 1) // 2
    else:
        inner, pyin, want = "for (each j from 1 to {n})", "for j in range(1, {n} + 1):", n * n
    inner, pyin = inner.format(n=n), pyin.format(n=n)
    code = L("Integer i, j, c = 0", f"for (each i from 1 to {n})", f"    {inner}", "        c = c + 1", "    end for",
             "end for", "Print c")
    py = L("c = 0", f"for i in range(1, {n} + 1):", f"    {pyin}", "        c = c + 1", "show(c)")
    Q("m", "loops", code, py, want,
      [(n * n, "Ran the inner loop the full n times for every i."),
       (n * (n + 1) // 2, "Counted the inner loop as running i times (or one time too many)."),
       (n * (n - 1) // 2, "Counted the inner loop one time too few each pass."),
       (2 * n, "Added the two loop lengths instead of counting passes."),
       (n, "Counted only the outer loop.")],
      ["Count how many times the inner loop runs for each i.", f"For i = 1 the inner loop runs "
       f"{ {'j>=i': n, 'j<i': 0, 'j>i': n - 1, 'all': n}[kind]} times.", "Add those counts over all i."],
      f"The inner loop runs {', '.join(str(x) for x in [ {'j>=i': n - i + 1, 'j<i': i - 1, 'j>i': n - i, 'all': n}[kind] for i in range(1, n + 1)])} "
      f"times for i = 1 to {n}: {want} in all.",
      "Triangle loops give n(n + 1) / 2 or n(n - 1) / 2; a square loop gives n x n.")


def loop_nested_product(a, b):
    want = (a * (a + 1) // 2) * (b * (b + 1) // 2)
    code = L("Integer i, j, s = 0", f"for (each i from 1 to {a})", f"    for (each j from 1 to {b})",
             "        s = s + i * j", "    end for", "end for", "Print s")
    py = L("s = 0", f"for i in range(1, {a} + 1):", f"    for j in range(1, {b} + 1):", "        s = s + i * j", "show(s)")
    Q("m", "loops", code, py, want,
      [(sum(i + j for i in range(1, a + 1) for j in range(1, b + 1)), "Added i + j instead of i * j."),
       (a * b, "Counted the passes."),
       (math.factorial(a) * math.factorial(b), "Multiplied everything together."),
       ((a * (a + 1) // 2) + (b * (b + 1) // 2), "Added the two sums instead of multiplying them.")],
      ["Every pair (i, j) adds i * j.", "Sum over j first: i x (1 + ... + b).",
       f"That gives (1 + ... + {a}) x (1 + ... + {b})."],
      f"s = (1 + ... + {a}) x (1 + ... + {b}) = {a * (a + 1) // 2} x {b * (b + 1) // 2} = {want}.",
      "A double sum of i * j splits into the product of two single sums.")


def loop_break_continue(n, k, m):
    want = 0
    for i in range(1, n + 1):
        if i % m == 0:
            continue
        if i > k:
            break
        want += i
    code = L("Integer i, s = 0", f"for (each i from 1 to {n})", f"    if (i mod {m} == 0)", "        continue",
             "    end if", f"    if (i > {k})", "        break", "    end if", "    s = s + i", "end for", "Print s")
    py = L("s = 0", f"for i in range(1, {n} + 1):", f"    if mod(i, {m}) == 0:", "        continue",
           f"    if i > {k}:", "        break", "    s = s + i", "show(s)")
    Q("m", "loops", code, py, want,
      [(sum(range(1, k + 1)), f"Also added the multiples of {m}; continue skips them."),
       (sum(i for i in range(1, n + 1) if i % m), "Read break as continue: the loop stops for good."),
       (want - max(i for i in range(1, k + 1) if i % m), "Stopped one number early."),
       (sum(i for i in range(1, k + 2) if i % m), f"Added the first number above {k} before breaking.")],
      ["continue skips to the next i.", "break leaves the loop at once.", f"So add the numbers up to {k} that are not multiples of {m}."],
      f"The numbers from 1 to {k} that are not multiples of {m} are added; the first one above {k} breaks the loop. s = {want}.",
      "Skip the multiples, stop at the first number past the limit.")


def loop_do_while(n, step):
    x, c = n, 0
    while True:
        x -= step
        c += 1
        if not x > 0:
            break
    code = L("Integer n, c", f"Set n = {n}, c = 0", "do", f"    n = n - {step}", "    c = c + 1", "while (n > 0)",
             "Print n, c")
    py = L(f"n = {n}; c = 0", "while True:", f"    n = n - {step}", "    c = c + 1", "    if not (n > 0):", "        break",
           "show(n, c)")
    wx, wc = n, 0
    while wx > 0:
        wx -= step
        wc += 1
    Q("m", "loops", code, py, [x, c],
      [([wx, wc] if [wx, wc] != [x, c] else [x + step, c - 1],
        "Treated it as a while loop that tests first; a do-while runs its body at least once." if [wx, wc] != [x, c]
        else "Stopped one pass early."),
       ([x + step, c - 1], "Stopped one pass early."),
       ([x - step, c + 1], "Ran one pass too many."),
       ([0, abs(n) // step], "Thought n stops exactly at 0."),
       ([x, c + 1], "Counted the final test as a pass.")],
      ["A do-while runs the body first and tests afterwards.", f"Each pass takes {step} off n.", "Stop when n is no longer above 0."],
      f"n goes {', '.join(str(n - step * i) for i in range(1, c + 1))}; after {c} pass{'es' if c > 1 else ''} n = {x}, which is not above 0.",
      "Do the body once, then keep going while the test is true.")


def loop_fib(n):
    f = [0, 1]
    while len(f) < n + 3:
        f.append(f[-1] + f[-2])
    code = L("Integer a, b, c, i", "Set a = 0, b = 1", f"for (each i from 1 to {n})", "    c = a + b", "    a = b",
             "    b = c", "end for", "Print a")
    py = L("a = 0; b = 1", f"for i in range(1, {n} + 1):", "    c = a + b", "    a = b", "    b = c", "show(a)")
    Q("m", "loops", code, py, f[n],
      [(f[n + 1], "Printed b; a holds the smaller of the two."),
       (f[n - 1], "Ran one pass too few."),
       (f[n + 2], "Printed c from one pass later."),
       (n * (n + 1) // 2, "Added 1 to n as a plain sum.")],
      ["a and b are two Fibonacci numbers next to each other.", "Each pass moves them one step: 0 1 1 2 3 5 ...",
       f"After {n} passes a is the {n}th Fibonacci number."],
      f"a takes the values {', '.join(str(x) for x in f[1:n + 1])}; after {n} passes a = {f[n]}.",
      "a after n passes is F(n) with F(0) = 0, F(1) = 1.")


def loop_inner_break(n, k):
    want = sum(min(n, k // i) for i in range(1, n + 1))
    code = L("Integer i, j, c = 0", f"for (each i from 1 to {n})", f"    for (each j from 1 to {n})",
             f"        if (i * j > {k})", "            break", "        end if", "        c = c + 1", "    end for",
             "end for", "Print c")
    py = L("c = 0", f"for i in range(1, {n} + 1):", f"    for j in range(1, {n} + 1):", f"        if i * j > {k}:",
           "            break", "        c = c + 1", "show(c)")
    first = next((i for i in range(1, n + 1) if k // i < n), None)
    both = n * (first - 1) + min(n, k // first) if first else n * n
    Q("h", "loops", code, py, want,
      [(both, "Thought break leaves both loops; it only leaves the inner one."),
       (n * n, "Ignored the break."),
       (sum(1 for i in range(1, n + 1) for j in range(1, n + 1) if i * j < k), f"Used i * j < {k} instead of i * j <= {k}."),
       (want + sum(1 for i in range(1, n + 1) if k // i < n), "Counted the pass that breaks as well; break comes before c = c + 1."),
       (sum(min(n, (k - 1) // i) for i in range(1, n + 1)) + 0, f"Broke at i * j = {k} too; the test is i * j > {k}.")],
      ["break ends only the loop it is in.", f"For each i, j runs while i * j <= {k}.", f"That is min({n}, {k} / i) passes."],
      f"For i = 1 to {n}, the inner loop counts {', '.join(str(min(n, k // i)) for i in range(1, n + 1))}: total {want}.",
      "For each i count the j values with i * j within the limit.")


def loop_two_pointers(n):
    c = -(-n // 3)
    code = L("Integer i, j, c", f"Set i = 0, j = {n}, c = 0", "while (i < j)", "    i = i + 2", "    j = j - 1",
             "    c = c + 1", "end while", "Print c, i, j")
    py = L(f"i = 0; j = {n}; c = 0", "while i < j:", "    i = i + 2", "    j = j - 1", "    c = c + 1", "show(c, i, j)")
    Q("h", "loops", code, py, [c, 2 * c, n - c],
      [([n // 2, n // 2 * 2, n - n // 2], "Moved only i; j also comes down by 1 each pass."),
       ([c - 1, 2 * (c - 1), n - c + 1], "Stopped one pass early."),
       ([c + 1, 2 * (c + 1), n - c - 1], "Ran one pass too many."),
       ([c, 2 * c, n], "Forgot that j changes.")],
      ["Each pass the gap j - i shrinks by 3.", f"The gap starts at {n}.", f"It closes after {n} / 3 passes, rounded up."],
      f"The gap j - i starts at {n} and shrinks by 3 a pass, so the loop runs {c} times: i = {2 * c}, j = {n - c}.",
      "Track the gap, not the two numbers.")


def loop_collatz(n):
    x, c, peak = n, 0, n
    while x != 1:
        x = x // 2 if x % 2 == 0 else 3 * x + 1
        c += 1
        peak = max(peak, x)
    code = L("Integer n, c", f"Set n = {n}, c = 0", "while (n != 1)", "    if (n mod 2 == 0)", "        n = n / 2",
             "    else", "        n = 3 * n + 1", "    end if", "    c = c + 1", "end while", "Print c")
    py = L(f"n = {n}; c = 0", "while n != 1:", "    if mod(n, 2) == 0:", "        n = div(n, 2)", "    else:",
           "        n = 3 * n + 1", "    c = c + 1", "show(c)")
    Q("h", "loops", code, py, c,
      [(c + 1, "Counted the starting number as a step."),
       (c - 1, "Stopped one step early, before reaching 1."),
       (peak, "Gave the largest value reached instead of the count."),
       (c + 2, "Counted the start and the end.")],
      ["Halve even numbers, do 3n + 1 for odd ones.", "Count the steps until n is 1.", f"Start from {n} and write the chain."],
      f"The chain is {n}" + "".join(f", {v}" for v in _collatz_chain(n)[1:]) + f": {c} steps.",
      "Write the chain out; there is no formula.")


def _collatz_chain(n):
    out = [n]
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        out.append(n)
    return out


for n_, k_ in [(20, 4), (15, 3), (30, 7), (25, 6)]:
    loop_multiples(n_, k_)
for n_ in [4072, 9135, 50607]:
    loop_digit_sum(n_)
for n_ in [20, 50, 9]:
    loop_doubling(n_)
for n_, s_ in [(5, 1), (6, 3), (4, 2), (7, 5)]:
    loop_product(n_, s_)
for n_, k_ in [(5, "j>=i"), (6, "j<i"), (7, "j>i"), (4, "all")]:
    loop_nested_count(n_, k_)
for a_, b_ in [(3, 4), (4, 2), (5, 3)]:
    loop_nested_product(a_, b_)
for args in [(20, 10, 3), (15, 8, 4), (30, 12, 5)]:
    loop_break_continue(*args)
for n_, s_ in [(10, 3), (-2, 4), (12, 5)]:
    loop_do_while(n_, s_)
for n_ in [7, 9, 10]:
    loop_fib(n_)
for n_, k_ in [(4, 6), (5, 8), (6, 10)]:
    loop_inner_break(n_, k_)
for n_ in [10, 14, 9]:
    loop_two_pointers(n_)
for n_ in [6, 7]:
    loop_collatz(n_)


# ================================================================ 4. functions and recursion

def fn_simple(a, b, k):
    want = (a * a - k) + (b * b - k)
    code = L("Integer f(Integer x)", f"    return x * x - {k}", "end function", f"Print f({a}) + f({b})")
    py = L("def f(x):", f"    return x * x - {k}", f"show(f({a}) + f({b}))")
    Q("e", "functions", code, py, want,
      [((a + b) ** 2 - k, "Added the arguments first and called f once."),
       (want + k, f"Took away {k} only once."),
       (a * a + b * b, f"Forgot the - {k}."),
       (2 * a - k + 2 * b - k, "Read x * x as 2 x.")],
      ["Work out each call separately.", f"f({a}) = {a} x {a} - {k}.", f"f({a}) = {a * a - k}, f({b}) = {b * b - k}."],
      f"f({a}) = {a * a - k} and f({b}) = {b * b - k}; their sum is {want}.",
      "Evaluate each call on its own, then add.")


def fn_by_value(a, k):
    code = L("Integer change(Integer x)", f"    x = x + {k}", "    return x * 2", "end function", "Integer a, b",
             f"Set a = {a}", "b = change(a)", "Print a, b")
    py = L("def change(x):", f"    x = x + {k}", "    return x * 2", f"a = {a}", "b = change(a)", "show(a, b)")
    Q("e", "functions", code, py, [a, 2 * (a + k)],
      [([a + k, 2 * (a + k)], "Thought the function changes a; an Integer is passed by value, so only the copy x changes."),
       ([a, 2 * a + k], f"Doubled before adding {k}."),
       ([a, a + k], "Forgot the * 2 in the return."),
       ([2 * (a + k), 2 * (a + k)], "Thought a takes the returned value.")],
      ["Integers are passed by value.", "x is a copy of a.", f"change returns ({a} + {k}) x 2."],
      f"x is a copy, so a stays {a}. change returns ({a} + {k}) x 2 = {2 * (a + k)}.",
      "Changing a value parameter never changes the caller's variable.")


def fn_rec_sum(n, step):
    want = sum(range(n, 0, -step))
    code = L("Integer f(Integer n)", "    if (n <= 0)", "        return 0", "    end if", f"    return n + f(n - {step})",
             "end function", f"Print f({n})")
    py = L("def f(n):", "    if n <= 0:", "        return 0", f"    return n + f(n - {step})", f"show(f({n}))")
    Q("e", "functions", code, py, want,
      [(n * (n + 1) // 2 if step != 1 else n * (n - 1) // 2,
        f"Added every number up to {n}; the call steps down by {step}." if step != 1 else f"Left out {n} itself."),
       (want - n, f"Left out {n} itself."),
       (want + 1, "Took the base case as returning 1."),
       (math.prod(range(n, 0, -step)), "Multiplied instead of adding.")],
      ["Each call adds n and calls itself with a smaller n.", f"The calls are f({n}), f({n - step}), ...",
       "The base case returns 0."],
      f"f({n}) = {' + '.join(str(x) for x in range(n, 0, -step))} + 0 = {want}.",
      "Unfold the calls into a sum.")


def fn_rec_power(b, e):
    code = L("Integer power(Integer b, Integer e)", "    if (e == 0)", "        return 1", "    end if",
             "    return b * power(b, e - 1)", "end function", f"Print power({b}, {e})")
    py = L("def power(b, e):", "    if e == 0:", "        return 1", "    return b * power(b, e - 1)", f"show(power({b}, {e}))")
    Q("e", "functions", code, py, b ** e,
      [(b * e, "Multiplied b by e."),
       (b ** (e - 1), "Stopped one call early."),
       (b ** (e + 1), "Ran one call too many."),
       (e ** b, "Swapped base and power.")],
      ["power(b, 0) is 1.", f"Each call multiplies by {b}.", f"There are {e} multiplications."],
      f"power({b}, {e}) = {' x '.join([str(b)] * e)} x 1 = {b ** e}.",
      "power(b, e) multiplies b by itself e times.")


def fn_fib(n):
    f = [0, 1]
    while len(f) <= n + 2:
        f.append(f[-1] + f[-2])
    code = L("Integer fib(Integer n)", "    if (n < 2)", "        return n", "    end if",
             "    return fib(n - 1) + fib(n - 2)", "end function", f"Print fib({n})")
    py = L("def fib(n):", "    if n < 2:", "        return n", "    return fib(n - 1) + fib(n - 2)", f"show(fib({n}))")
    Q("m", "functions", code, py, f[n],
      [(f[n + 1], "Started the sequence at 1, 1 instead of 0, 1."),
       (f[n - 1], "Counted one term short."),
       (2 ** (n - 1), "Took each call as doubling."),
       (n * (n - 1) // 2, "Added the numbers below n.")],
      ["fib(0) = 0 and fib(1) = 1.", "Each value is the sum of the two before it.", "0 1 1 2 3 5 8 ..."],
      f"Building up: {', '.join(f'fib({i}) = {f[i]}' for i in range(max(0, n - 3), n + 1))}. So fib({n}) = {f[n]}.",
      "Build the table from the bottom instead of following the calls.")


def fn_binary(n):
    bits = bin(n)[2:]
    code = L("fun(Integer n)", "    if (n > 0)", "        fun(n / 2)", "        Print n mod 2", "    end if", "end function",
             f"fun({n})")
    py = L("def fun(n):", "    if n > 0:", "        fun(div(n, 2))", "        show(mod(n, 2))", f"fun({n})")
    Q("m", "functions", code, py, list(bits),
      [(list(bits[::-1]), "Printed before the recursive call; the Print comes after it, so the order flips."),
       (list(bits) + ["0"], "Printed for n = 0 as well."),
       (list(bin(n // 2)[2:]), "Missed the last digit."),
       (list(bin(n + 1)[2:]), "Slipped in one division.")],
      ["Each call first calls fun(n / 2), then prints.", "So the deepest call prints first.",
       f"That writes {n} in binary."],
      f"The remainders of {n} divided by 2 again and again are {' '.join(bits[::-1])}; printing after the call reverses them: {' '.join(bits)}.",
      "Print after the recursive call: the output comes out in reverse order of the calls.")


def fn_gcd(a, b):
    g = math.gcd(a, b)
    code = L("Integer gcd(Integer a, Integer b)", "    if (b == 0)", "        return a", "    end if",
             "    return gcd(b, a mod b)", "end function", "Integer g", f"g = gcd({a}, {b})", f"Print g, {a} * {b} / g")
    py = L("def gcd(a, b):", "    if b == 0:", "        return a", "    return gcd(b, mod(a, b))", f"g = gcd({a}, {b})",
           f"show(g, div({a} * {b}, g))")
    Q("m", "functions", code, py, [g, a * b // g],
      [([a * b // g, g], "Swapped the HCF and the LCM."),
       ([a % b, a * b // (a % b)], "Stopped after one step."),
       ([g, a * b], "Forgot to divide by g."),
       ([min(a, b), max(a, b)], "Gave the smaller and the larger number.")],
      ["gcd(a, b) = gcd(b, a mod b) until b is 0.", f"{a} mod {b} = {a % b}.", "a x b / HCF is the LCM."],
      f"gcd({a}, {b}) -> gcd({b}, {a % b}) -> ... ends at {g}. Then {a} x {b} / {g} = {a * b // g}.",
      "This is Euclid's method; the second value is the LCM.")


def fn_reverse(n):
    want = int(str(n)[::-1])
    code = L("Integer rev(Integer n, Integer r)", "    if (n == 0)", "        return r", "    end if",
             "    return rev(n / 10, r * 10 + n mod 10)", "end function", f"Print rev({n}, 0)")
    py = L("def rev(n, r):", "    if n == 0:", "        return r", "    return rev(div(n, 10), r * 10 + mod(n, 10))",
           f"show(rev({n}, 0))")
    Q("m", "functions", code, py, want,
      [(n, "Thought the number comes back unchanged."),
       (sum(int(c) for c in str(n)), "Added the digits."),
       (str(n)[::-1] if str(n)[::-1] != str(want) else want * 10, "Kept the leading zero; it is a number, so the zero drops." if str(n)[::-1] != str(want)
        else "Added an extra zero."),
       (int(str(n)[:0:-1]) if len(str(n)) > 1 else n + 1, "Missed the first digit."),
       (want // 10, "Missed the last step.")],
      ["n mod 10 is the last digit; it is moved into r.", "r * 10 + digit builds the number from the left.",
       "When n is 0, r is returned."],
      f"The digits of {n} move into r from the last one: r = {want}.",
      "rev builds the digits backwards; leading zeros vanish in a number.")


def fn_two_step(n, a, b):
    f = {0: a, 1: b}
    for i in range(2, n + 1):
        f[i] = f[i - 1] + 2 * f[i - 2]
    code = L("Integer g(Integer n)", "    if (n == 0)", f"        return {a}", "    end if", "    if (n == 1)",
             f"        return {b}", "    end if", "    return g(n - 1) + 2 * g(n - 2)", "end function", f"Print g({n})")
    py = L("def g(n):", "    if n == 0:", f"        return {a}", "    if n == 1:", f"        return {b}",
           "    return g(n - 1) + 2 * g(n - 2)", f"show(g({n}))")
    alt = {0: a, 1: b}
    for i in range(2, n + 1):
        alt[i] = 2 * alt[i - 1] + alt[i - 2]
    Q("m", "functions", code, py, f[n],
      [(f[n - 1], "Stopped one step early."),
       (alt[n], "Doubled the wrong term: the 2 multiplies g(n - 2)."),
       (f[n] + f[n - 1], "Went one step too far."),
       (f[n - 1] + f[n - 2], "Forgot the 2.")],
      [f"g(0) = {a}, g(1) = {b}.", "Each value is the one before plus twice the one before that.",
       "Build g(2), g(3), ... in order."],
      f"g values: {', '.join(str(f[i]) for i in range(n + 1))}. So g({n}) = {f[n]}.",
      "Fill a table from g(0) up instead of following the calls.")


def fn_count_calls(n):
    f = [0, 1]
    while len(f) <= n + 2:
        f.append(f[-1] + f[-2])
    calls = 2 * f[n + 1] - 1
    code = L("Integer calls = 0", "Integer fib(Integer n)", "    calls = calls + 1", "    if (n < 2)", "        return n",
             "    end if", "    return fib(n - 1) + fib(n - 2)", "end function", "Integer x", f"x = fib({n})",
             "Print x, calls")
    py = L("calls = 0", "def fib(n):", "    global calls", "    calls = calls + 1", "    if n < 2:", "        return n",
           "    return fib(n - 1) + fib(n - 2)", f"x = fib({n})", "show(x, calls)")
    Q("h", "functions", code, py, [f[n], calls],
      [([f[n], n + 1], "Counted one call per value of n; fib calls itself twice, so values repeat."),
       ([f[n], 2 ** n], "Took the calls as doubling every level."),
       ([f[n], calls - 1], "Did not count the first call."),
       ([f[n + 1], calls], "Started the sequence at 1, 1.")],
      ["Every call adds 1 to calls, including the first.", "calls(n) = 1 + calls(n - 1) + calls(n - 2).",
       "calls(0) = calls(1) = 1."],
      f"calls for n = 0, 1, 2, ...: {', '.join(str(2 * f[i + 1] - 1) for i in range(n + 1))}. So fib({n}) = {f[n]} with {calls} calls.",
      "The number of calls is 2 x fib(n + 1) - 1.")


def fn_print_around(n, step):
    down = list(range(n, 0, -step))
    want = down + down[::-1]
    code = L("fun(Integer n)", "    if (n <= 0)", "        return", "    end if", "    Print n", f"    fun(n - {step})",
             "    Print n", "end function", f"fun({n})")
    py = L("def fun(n):", "    if n <= 0:", "        return", "    show(n)", f"    fun(n - {step})", "    show(n)", f"fun({n})")
    Q("h", "functions", code, py, want,
      [(down, "Missed the Print after the call; it runs as each call returns."),
       (down + down, "Printed the second half in the same order; the calls return deepest first."),
       (down[::-1] + down, "Swapped the two halves."),
       (down + [0, 0] + down[::-1], "Printed for n = 0 too; that call returns first.")],
      ["The first Print runs on the way down.", "The second Print runs on the way back up.", "Deepest call returns first."],
      f"On the way down: {' '.join(map(str, down))}. On the way back: {' '.join(map(str, down[::-1]))}.",
      "Print before the call goes down; print after the call comes back in reverse.")


def fn_choose(n, k):
    code = L("Integer f(Integer n, Integer k)", "    if (k == 0 || k == n)", "        return 1", "    end if",
             "    return f(n - 1, k - 1) + f(n - 1, k)", "end function", f"Print f({n}, {k})")
    py = L("def f(n, k):", "    if k == 0 or k == n:", "        return 1", "    return f(n - 1, k - 1) + f(n - 1, k)",
           f"show(f({n}, {k}))")
    Q("h", "functions", code, py, math.comb(n, k),
      [(math.perm(n, k), "Counted arrangements (order matters); this is Pascal's rule for selections."),
       (math.comb(n - 1, k), "Stopped one row early."),
       (2 ** n, "Added the whole row."),
       (n * k, "Multiplied n and k.")],
      ["This is Pascal's triangle.", "f(n, k) is the number of ways to choose k from n.", f"C({n}, {k})."],
      f"f(n, k) = f(n - 1, k - 1) + f(n - 1, k) with 1 at the edges is C(n, k). C({n}, {k}) = {math.comb(n, k)}.",
      "Recognise the rule: it is n choose k.")


for args in [(3, 4, 1), (5, 2, 3), (6, 3, 10)]:
    fn_simple(*args)
for a_, k_ in [(5, 3), (8, 10), (12, 4)]:
    fn_by_value(a_, k_)
for n_, s_ in [(6, 1), (10, 2), (12, 3)]:
    fn_rec_sum(n_, s_)
for b_, e_ in [(2, 5), (3, 4), (5, 3)]:
    fn_rec_power(b_, e_)
for n_ in [8, 10, 11]:
    fn_fib(n_)
for n_ in [13, 10, 22]:
    fn_binary(n_)
for a_, b_ in [(84, 36), (75, 45), (126, 48)]:
    fn_gcd(a_, b_)
for n_ in [1234, 5670, 9081]:
    fn_reverse(n_)
for args in [(5, 1, 1), (4, 2, 3)]:
    fn_two_step(*args)
for n_ in [5, 6, 7]:
    fn_count_calls(n_)
for n_, s_ in [(3, 1), (7, 2), (9, 3)]:
    fn_print_around(n_, s_)
for n_, k_ in [(5, 2), (6, 3)]:
    fn_choose(n_, k_)


# ================================================================ 5. arrays and strings

def arr_max(vals):
    n = len(vals)
    m = max(vals)
    p = vals.index(m)
    lit = ", ".join(map(str, vals))
    code = L(f"Integer arr[{n}] = {{{lit}}}", "Integer i, m, p", "Set m = arr[0], p = 0", f"for (each i from 1 to {n - 1})",
             "    if (arr[i] > m)", "        m = arr[i]", "        p = i", "    end if", "end for", "Print m, p")
    py = L(f"arr = [{lit}]", "m = arr[0]; p = 0", f"for i in range(1, {n - 1} + 1):", "    if arr[i] > m:",
           "        m = arr[i]", "        p = i", "show(m, p)")
    last = len(vals) - 1 - vals[::-1].index(m)
    Q("e", "arrays-strings", code, py, [m, p],
      [([m, p + 1], "Counted positions from 1; arrays start at index 0."),
       ([min(vals), vals.index(min(vals))], "Found the smallest value."),
       ([m, last] if last != p else [vals[-1], n - 1], "Used >= instead of >, so a later equal value would win." if last != p
        else "Took the last element."),
       ([vals[-1], n - 1], "Took the last element."),
       ([vals[0], 0], "Thought m never changes from arr[0]."),
       ([sorted(set(vals))[-2], vals.index(sorted(set(vals))[-2])], "Took the second largest value.")],
      ["m keeps the largest value seen so far.", "p is its index.", "Indexes start at 0."],
      f"The largest value is {m}, first seen at index {p} (counting from 0).",
      "Find the maximum, then count its position from 0.")


def arr_index(vals, i, j):
    lit = ", ".join(map(str, vals))
    want = vals[i] + vals[vals[j]]
    code = L(f"Integer a[{len(vals)}] = {{{lit}}}", f"Print a[{i}] + a[a[{j}]]")
    py = L(f"a = [{lit}]", f"show(a[{i}] + a[a[{j}]])")
    one = lambda k: vals[k - 1]  # noqa: E731  (reading the indexes as if they started at 1)
    Q("e", "arrays-strings", code, py, want,
      [(one(i) + one(one(j)), "Counted from 1; index 0 is the first element."),
       (vals[i] + vals[j], f"Stopped at a[{j}] instead of using it as an index."),
       (vals[i] + vals[j] + vals[vals[j]], "Added a[j] as well."),
       (i + vals[j], "Added the index instead of the element.")],
      ["a[0] is the first element.", f"a[{j}] = {vals[j]}.", f"So a[a[{j}]] is a[{vals[j]}]."],
      f"a[{i}] = {vals[i]}. a[{j}] = {vals[j]}, so a[a[{j}]] = a[{vals[j]}] = {vals[vals[j]]}. Sum = {want}.",
      "Work from the inside: find the inner index first.")


def str_len_char(s, k):
    code = L("String s", f"Set s = \"{s}\"", f"Print length(s), s[{k}]")
    py = L(f"s = \"{s}\"", f"show(len(s), s[{k}])")
    Q("e", "arrays-strings", code, py, [len(s), s[k]],
      [([len(s), s[k - 1]], "Counted from 1; s[0] is the first letter."),
       ([len(s) - 1, s[k]], "Took the last index as the length."),
       ([len(s), s[k + 1]], "Counted one letter too far."),
       ([len(s) + 1, s[k]], "Counted one letter extra.")],
      ["length counts every letter.", "s[0] is the first letter.", f"s[{k}] is letter number {k + 1}."],
      f"\"{s}\" has {len(s)} letters. Counting from 0, s[{k}] = {s[k]}.",
      "Index = position - 1.")


def str_reverse(s):
    n = len(s)
    code = L("String s, r", f"Set s = \"{s}\", r = \"\"", "Integer i", f"for (each i from {n - 1} down to 0)",
             "    r = r + s[i]", "end for", "Print r")
    py = L(f"s = \"{s}\"; r = \"\"", f"for i in range({n - 1}, 0 - 1, -1):", "    r = r + s[i]", "show(r)")
    Q("e", "arrays-strings", code, py, s[::-1],
      [(s, "Thought r copies s in order; i counts down."),
       (s[:0:-1], "Stopped at index 1; the loop includes 0."),
       (s[-2::-1], "Started at the second-last letter."),
       (s[::-1][1:] + s[-1], "Moved the last letter to the end.")],
      ["i goes from the last index down to 0.", "Each letter is added to the end of r.", "So r is s backwards."],
      f"Taking s[{n - 1}] down to s[0] gives \"{s[::-1]}\".",
      "A loop from the last index down to 0 reverses the string.")


def arr_reverse(vals, full):
    n = len(vals)
    lit = ", ".join(map(str, vals))
    stop = n - 1 if full else n // 2 - 1
    code = L(f"Integer a[{n}] = {{{lit}}}", "Integer i, t", f"for (each i from 0 to {stop})", "    t = a[i]",
             f"    a[i] = a[{n - 1} - i]", f"    a[{n - 1} - i] = t", "end for",
             f"for (each i from 0 to {n - 1})", "    Print a[i]", "end for")
    py = L(f"a = [{lit}]", f"for i in range(0, {stop} + 1):", "    t = a[i]", f"    a[i] = a[{n - 1} - i]",
           f"    a[{n - 1} - i] = t", f"for i in range(0, {n - 1} + 1):", "    show(a[i])")
    want = vals if full else vals[::-1]
    Q("m", "arrays-strings", code, py, want,
      [(vals[::-1] if full else vals, "Thought the loop reverses the array; it swaps every pair twice, so nothing moves."
        if full else "Thought the swaps cancel out; the loop stops at the middle."),
       (vals[::-1][: n // 2] + vals[n // 2:], "Only changed the first half."),
       (vals[1:] + vals[:1], "Moved every element one place left."),
       (sorted(vals), "Sorted the array.")],
      ["Each pass swaps a[i] with a[n - 1 - i].", f"The loop runs i = 0 to {stop}.",
       "Swapping a pair twice puts it back." if full else "Stopping at the middle swaps each pair once."],
      ("Every pair is swapped once on the way to the middle and again on the way back, so the array is unchanged."
       if full else f"Each pair is swapped once, so the array is reversed: {' '.join(map(str, want))}."),
      "Count how many times each pair is swapped: once reverses, twice restores.")


def str_vowels(s):
    v = sum(c in "aeiou" for c in s)
    code = L("String s", f"Set s = \"{s}\"", "Character ch", "Integer i, c = 0", "for (each i from 0 to length(s) - 1)",
             "    ch = s[i]", "    if (ch == 'a' || ch == 'e' || ch == 'i' || ch == 'o' || ch == 'u')", "        c = c + 1",
             "    end if", "end for", "Print c, length(s) - c")
    py = L(f"s = \"{s}\"", "c = 0", "for i in range(0, (len(s) - 1) + 1):",
           "    ch = s[i]", "    if ch == 'a' or ch == 'e' or ch == 'i' or ch == 'o' or ch == 'u':", "        c = c + 1",
           "show(c, len(s) - c)")
    Q("m", "arrays-strings", code, py, [v, len(s) - v],
      [([len(s) - v, v], "Swapped vowels and the rest."),
       ([len(set(c for c in s if c in "aeiou")), len(s) - v], "Counted each vowel letter only once."),
       ([v, len(s)], "Took the length for the second number."),
       ([v + 1, len(s) - v - 1], "Counted one letter too many as a vowel.")],
      ["Count a, e, i, o, u.", "The second number is the rest.", f"\"{s}\" has {len(s)} letters."],
      f"\"{s}\" has {v} vowels and {len(s) - v} other letters.",
      "Count the vowels; the rest is length minus that.")


def arr_prefix(vals):
    n = len(vals)
    lit = ", ".join(map(str, vals))
    pre = [sum(vals[: i + 1]) for i in range(n)]
    code = L(f"Integer a[{n}] = {{{lit}}}", "Integer i", f"for (each i from 1 to {n - 1})", "    a[i] = a[i] + a[i - 1]",
             "end for", f"Print a[2], a[{n - 1}]")
    py = L(f"a = [{lit}]", f"for i in range(1, {n - 1} + 1):", "    a[i] = a[i] + a[i - 1]", f"show(a[2], a[{n - 1}])")
    Q("m", "arrays-strings", code, py, [pre[2], pre[-1]],
      [([vals[2] + vals[1], vals[-1] + vals[-2]], "Added the original neighbour; a[i - 1] has already been updated."),
       ([pre[1], pre[-2]], "Counted from 1."),
       ([pre[3] if n > 3 else pre[2] + 1, pre[-1]], "Took a[3] for a[2]."),
       ([vals[2], vals[-1]], "Thought the array does not change.")],
      ["a[i - 1] already holds its new value when a[i] is updated.", "So a[i] becomes the sum of a[0] to a[i].",
       "These are running totals."],
      f"The running totals are {' '.join(map(str, pre))}. a[2] = {pre[2]}, a[{n - 1}] = {pre[-1]}.",
      "In-place a[i] += a[i - 1] turns the array into running totals.")


def arr_rotate(vals, right):
    n = len(vals)
    lit = ", ".join(map(str, vals))
    if right:
        code = L(f"Integer a[{n}] = {{{lit}}}", "Integer i, t", f"t = a[{n - 1}]", f"for (each i from {n - 1} down to 1)",
                 "    a[i] = a[i - 1]", "end for", "a[0] = t", f"for (each i from 0 to {n - 1})", "    Print a[i]", "end for")
        py = L(f"a = [{lit}]", f"t = a[{n - 1}]", f"for i in range({n - 1}, 1 - 1, -1):", "    a[i] = a[i - 1]", "a[0] = t",
               f"for i in range(0, {n - 1} + 1):", "    show(a[i])")
        want = vals[-1:] + vals[:-1]
        bad = [vals[-1]] + [vals[0]] * (n - 1)
        bad_why = "Walked up from 1; the loop goes down, so values are not overwritten."
    else:
        code = L(f"Integer a[{n}] = {{{lit}}}", "Integer i, t", "t = a[0]", f"for (each i from 0 to {n - 2})",
                 "    a[i] = a[i + 1]", "end for", f"a[{n - 1}] = t", f"for (each i from 0 to {n - 1})", "    Print a[i]", "end for")
        py = L(f"a = [{lit}]", "t = a[0]", f"for i in range(0, {n - 2} + 1):", "    a[i] = a[i + 1]", f"a[{n - 1}] = t",
               f"for i in range(0, {n - 1} + 1):", "    show(a[i])")
        want = vals[1:] + vals[:1]
        bad = vals[1:] + [vals[-1]]
        bad_why = "Forgot the last line that puts the first value at the end."
    Q("m", "arrays-strings", code, py, want,
      [(vals[1:] + vals[:1] if right else vals[-1:] + vals[:-1], "Rotated the other way."),
       (bad, bad_why),
       (vals, "Thought nothing moves."),
       (vals[::-1], "Reversed the array.")],
      ["t saves the value that would be lost.", "The loop shifts every other value by one place.",
       "t goes into the empty end."],
      f"Every element moves one place {'right' if right else 'left'} and the saved value wraps round: {' '.join(map(str, want))}.",
      "Save one end, shift, then put it at the other end.")


def str_palindrome(s):
    n = len(s)
    mism = sum(s[i] != s[n - 1 - i] for i in range(n // 2))
    code = L("String s", f"Set s = \"{s}\"", "Integer i, n, bad = 0", "n = length(s)", "for (each i from 0 to n / 2 - 1)",
             "    if (s[i] != s[n - 1 - i])", "        bad = bad + 1", "    end if", "end for", "Print bad")
    py = L(f"s = \"{s}\"", "bad = 0", "n = len(s)", "for i in range(0, (div(n, 2) - 1) + 1):", "    if s[i] != s[n - 1 - i]:",
           "        bad = bad + 1", "show(bad)")
    Q("m", "arrays-strings", code, py, mism,
      [(2 * mism, "Counted each pair twice; the loop stops at the middle."),
       (sum(s[i] != s[n - 1 - i] for i in range(n // 2 + 1)), "Ran the loop one step further, to n / 2."),
       (n // 2, "Counted every pair."),
       (0, "Thought the word is a palindrome."),
       (n // 2 - mism, "Counted the matching pairs.")],
      ["Pair the first letter with the last, the second with the second-last, ...", f"There are {n // 2} pairs.",
       "Count the pairs that differ."],
      f"The pairs of \"{s}\": " + ", ".join(f"{s[i]}-{s[n - 1 - i]}" for i in range(n // 2)) + f". {mism} differ.",
      "It counts the letter changes needed to make a palindrome.")


def arr_matrix(n, kind):
    m = [[i * n + j for j in range(n)] for i in range(n)]
    diag = sum(m[i][i] for i in range(n))
    anti = sum(m[i][n - 1 - i] for i in range(n))
    if kind == "diag":
        line, pyline, want, other = "s = s + m[i][i]", "s = s + m[i][i]", diag, anti
    else:
        line, pyline, want, other = f"s = s + m[i][{n - 1} - i]", f"s = s + m[i][{n - 1} - i]", anti, diag
    code = L(f"Integer m[{n}][{n}], i, j, s = 0", f"for (each i from 0 to {n - 1})", f"    for (each j from 0 to {n - 1})",
             f"        m[i][j] = i * {n} + j", "    end for", "end for", f"for (each i from 0 to {n - 1})", f"    {line}",
             "end for", "Print s")
    py = L(f"m = [[0] * {n} for _ in range({n})]; s = 0", f"for i in range(0, {n - 1} + 1):",
           f"    for j in range(0, {n - 1} + 1):", f"        m[i][j] = i * {n} + j", f"for i in range(0, {n - 1} + 1):",
           f"    {pyline}", "show(s)")
    one = want + n
    Q("h", "arrays-strings", code, py, want,
      [(other if other != want else want + m[n // 2][n // 2], "Took the other diagonal." if other != want
        else "Added the middle cell twice; both diagonals share it, but each loop pass adds one cell."),
       (sum(range(n * n)), "Added every element."),
       (one, "Numbered the cells from 1 instead of 0."),
       (want - m[n - 1][n - 1 if kind == "diag" else 0], "Missed the last row.")],
      [f"m[i][j] = i * {n} + j numbers the cells 0, 1, 2, ... row by row.", "Pick the cells on the line asked for.",
       f"For i = 0 to {n - 1}."],
      f"The cells added are {', '.join(str(m[i][i] if kind == 'diag' else m[i][n - 1 - i]) for i in range(n))}; sum = {want}.",
      "Write out the grid; then add along the line.")


def arr_bubble(vals, passes):
    n = len(vals)
    lit = ", ".join(map(str, vals))
    a = list(vals)
    for _ in range(passes):
        for j in range(n - 1):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
    one_less = list(vals)
    for _ in range(passes - 1):
        for j in range(n - 1):
            if one_less[j] > one_less[j + 1]:
                one_less[j], one_less[j + 1] = one_less[j + 1], one_less[j]
    code = L(f"Integer a[{n}] = {{{lit}}}", "Integer p, j, t", f"for (each p from 1 to {passes})",
             f"    for (each j from 0 to {n - 2})", "        if (a[j] > a[j + 1])", "            t = a[j]",
             "            a[j] = a[j + 1]", "            a[j + 1] = t", "        end if", "    end for", "end for",
             f"for (each j from 0 to {n - 1})", "    Print a[j]", "end for")
    py = L(f"a = [{lit}]", f"for p in range(1, {passes} + 1):", f"    for j in range(0, {n - 2} + 1):",
           "        if a[j] > a[j + 1]:", "            t = a[j]", "            a[j] = a[j + 1]", "            a[j + 1] = t",
           f"for j in range(0, {n - 1} + 1):", "    show(a[j])")
    Q("h", "arrays-strings", code, py, a,
      [(sorted(vals) if sorted(vals) != a else sorted(vals, reverse=True),
        f"Assumed the array ends up sorted; {passes} pass{'es' if passes > 1 else ''} may not be enough." if sorted(vals) != a
        else "Sorted from largest to smallest."),
       (one_less, "Did one pass too few."),
       (sorted(vals, reverse=True), "Sorted from largest to smallest."),
       (a[::-1], "Read the result backwards.")],
      ["Each pass compares neighbours and swaps when the left one is bigger.",
       "After pass 1 the largest value is at the end.", f"Do exactly {passes} pass{'es' if passes > 1 else ''}."],
      f"After {passes} pass{'es' if passes > 1 else ''} of bubble sort: {' '.join(map(str, a))}.",
      "Each pass bubbles the next largest value to its place at the end.")


def arr_digit_freq(n):
    s = str(n)
    freq = [s.count(str(d)) for d in range(10)]
    best = max(range(10), key=lambda d: (freq[d], -d))
    code = L("Integer f[10], i, n, best", f"Set n = {n}", "for (each i from 0 to 9)", "    f[i] = 0", "end for",
             "while (n > 0)", "    f[n mod 10] = f[n mod 10] + 1", "    n = n / 10", "end while", "best = 0",
             "for (each i from 1 to 9)", "    if (f[i] > f[best])", "        best = i", "    end if", "end for",
             "Print best, f[best]")
    py = L("f = [0] * 10", f"n = {n}", "for i in range(0, 9 + 1):", "    f[i] = 0", "while n > 0:",
           "    f[mod(n, 10)] = f[mod(n, 10)] + 1", "    n = div(n, 10)", "best = 0", "for i in range(1, 9 + 1):",
           "    if f[i] > f[best]:", "        best = i", "show(best, f[best])")
    tie_last = max(range(10), key=lambda d: (freq[d], d))
    Q("h", "arrays-strings", code, py, [best, freq[best]],
      [([tie_last, freq[tie_last]] if tie_last != best else [best, freq[best] + 1],
        "Let a later digit with the same count win; > keeps the first one." if tie_last != best else "Counted one digit twice."),
       ([freq[best], best], "Printed the count and the digit the other way round."),
       ([int(s[0]), freq[int(s[0])]], "Took the first digit of the number."),
       ([best, len(s)], "Printed the number of digits.")],
      ["f[d] counts how often digit d appears.", "best keeps the digit with the highest count.",
       "Only a strictly higher count replaces best."],
      f"Digit counts in {n}: " + ", ".join(f"{d}: {freq[d]}" for d in range(10) if freq[d]) + f". The first digit with the top count is {best}.",
      "Count the digits; ties go to the smaller digit because the loop uses >.")


for v_ in [[12, 45, 7, 45, 30], [8, 3, 19, 6], [5, 22, 14, 9, 31, 2], [40, 15, 40, 8]]:
    arr_max(v_)
for v_, i_, j_ in [([3, 0, 4, 1, 2], 2, 4), ([4, 2, 3, 1, 0], 2, 1), ([2, 0, 3, 4, 1], 2, 3)]:
    arr_index(v_, i_, j_)
for s_, k_ in [("PLACEMENT", 3), ("CAMPUS", 2), ("COMPILER", 5)]:
    str_len_char(s_, k_)
for s_ in ["CODE", "APTITUDE", "LOGIC", "BINARY"]:
    str_reverse(s_)
for v_, f_ in [([1, 2, 3, 4, 5], True), ([9, 7, 5, 3, 1, 0], False), ([4, 8, 15, 16], True)]:
    arr_reverse(v_, f_)
for s_ in ["education", "placement", "algorithm"]:
    str_vowels(s_)
for v_ in [[3, 1, 4, 1, 5], [2, 7, 1, 8, 2, 8], [10, 20, 30, 40], [6, 2, 9, 4, 3]]:
    arr_prefix(v_)
for v_, r_ in [([1, 2, 3, 4, 5], True), ([6, 7, 8, 9], False)]:
    arr_rotate(v_, r_)
for s_ in ["letter", "madman"]:
    str_palindrome(s_)
for n_, k_ in [(3, "diag"), (4, "anti"), (4, "diag")]:
    arr_matrix(n_, k_)
for v_, p_ in [([5, 1, 4, 2, 8], 1), ([9, 7, 5, 3, 1], 2), ([3, 8, 2, 7, 1], 2)]:
    arr_bubble(v_, p_)
for n_ in [1223334, 9007700]:
    arr_digit_freq(n_)


# ================================================================ 6. bitwise

def b4(x):
    return format(x, "b")


def bit_and_or(a, b):
    code = L("Integer a, b", f"Set a = {a}, b = {b}", "Print a & b, a | b")
    py = L(f"a = {a}; b = {b}", "show(a & b, a | b)")
    Q("e", "bitwise", code, py, [a & b, a | b],
      [([a | b, a & b], "Swapped & and |."),
       ([a & b, a ^ b], "Took | as XOR; | keeps a bit set in either number."),
       ([a ^ b, a | b], "Took & as XOR."),
       ([min(a, b), a + b], "Used the smaller number and the sum.")],
      ["Write both numbers in binary.", f"{a} = {b4(a)}, {b} = {b4(b)}.", "& keeps bits set in both; | keeps bits set in either."],
      f"{a} = {b4(a)} and {b} = {b4(b)} in binary. a & b = {b4(a & b)} = {a & b}; a | b = {b4(a | b)} = {a | b}.",
      "a | b = a + b - (a & b).")


def bit_shift(a, sl, r):
    code = L("Integer a", f"Set a = {a}", f"Print a << {sl}, a >> {r}")
    py = L(f"a = {a}", f"show(a << {sl}, a >> {r})")
    Q("e", "bitwise", code, py, [a << sl, a >> r],
      [([a * sl, a // r if r else a], "Multiplied and divided by the shift count instead of by a power of 2."),
       ([a >> sl, a << r], "Swapped the directions of the shifts."),
       ([a << (sl + 1), a >> (r + 1)], "Shifted one place too far."),
       ([a * 2, a // 2], "Shifted by one place only.")],
      ["a << n multiplies by 2 to the n.", "a >> n divides by 2 to the n and drops the fraction.",
       f"2 to the {sl} is {2 ** sl}, 2 to the {r} is {2 ** r}."],
      f"{a} << {sl} = {a} x {2 ** sl} = {a << sl}. {a} >> {r} = {a} / {2 ** r} = {a >> r} (fraction dropped).",
      "Left shift doubles per place; right shift halves per place.")


def bit_xor_swap(a, b):
    code = L("Integer a, b", f"Set a = {a}, b = {b}", "a = a ^ b", "b = a ^ b", "a = a ^ b", "Print a, b")
    py = L(f"a = {a}; b = {b}", "a = a ^ b", "b = a ^ b", "a = a ^ b", "show(a, b)")
    Q("e", "bitwise", code, py, [b, a],
      [([a, b], "Thought the three lines cancel out; they swap the two numbers."),
       ([a ^ b, a], "Stopped after the second line."),
       ([b, a ^ b], "Got the last line wrong."),
       ([a ** b if a ** b < 10 ** 6 else a * b, b], "Read ^ as a power.")],
      ["^ is XOR.", "x ^ x = 0 and x ^ 0 = x.", "Track the values line by line."],
      f"a = {a} ^ {b} = {a ^ b}; b = {a ^ b} ^ {b} = {a}; a = {a ^ b} ^ {a} = {b}. The numbers are swapped.",
      "Three XORs in this pattern swap two variables.")


def bit_not(a):
    code = L("Integer a, b", f"Set a = {a}", "b = ~a", "Print b, a + b")
    py = L(f"a = {a}", "b = ~a", "show(b, a + b)")
    Q("e", "bitwise", code, py, [~a, -1],
      [([-a, 0], "Took ~a as -a; ~a is -(a + 1)."),
       ([-a + 1, 1], "Took ~a as 1 - a."),
       ([a - 1, 2 * a - 1], "Took ~a as a - 1."),
       ([0, a], "Thought ~ turns any number into 0.")],
      ["~ flips every bit.", "In two's complement ~a = -(a + 1).", f"So ~{a} = {~a}."],
      f"~{a} = -({a} + 1) = {~a}, and {a} + ({~a}) = -1.",
      "a + ~a is always -1.")


def bit_count(n):
    code = L("Integer n, c", f"Set n = {n}, c = 0", "while (n > 0)", "    c = c + (n & 1)", "    n = n >> 1", "end while",
             "Print c")
    py = L(f"n = {n}; c = 0", "while n > 0:", "    c = c + (n & 1)", "    n = n >> 1", "show(c)")
    ones = bin(n).count("1")
    Q("m", "bitwise", code, py, ones,
      [(n.bit_length(), "Counted the binary digits; only the 1s are added."),
       (n.bit_length() - ones, "Counted the 0s."),
       (sum(int(d) for d in str(n)), "Added the decimal digits."),
       (ones + 1, "Counted one bit too many.")],
      ["n & 1 is the last bit.", "n >> 1 drops the last bit.", f"{n} = {b4(n)} in binary."],
      f"{n} = {b4(n)} in binary, which has {ones} ones.",
      "This loop counts the 1 bits.")


def bit_lowest(n):
    code = L("Integer n, x, y", f"Set n = {n}", "x = n & (n - 1)", "y = n & (-n)", "Print x, y")
    py = L(f"n = {n}", "x = n & (n - 1)", "y = n & (-n)", "show(x, y)")
    x, y = n & (n - 1), n & -n
    Q("m", "bitwise", code, py, [x, y],
      [([y, x], "Swapped the two results."),
       ([n - 1, y], "Thought n & (n - 1) is n - 1."),
       ([x, 1], "Thought n & -n is always 1."),
       ([x, n], "Thought n & -n is n.")],
      ["n - 1 flips the lowest 1 bit and the 0s after it.", "-n is ~n + 1.", f"{n} = {b4(n)} in binary."],
      f"{n} = {b4(n)}. n & (n - 1) clears the lowest 1 bit: {b4(x) if x else '0'} = {x}. n & -n keeps only that bit: {y}.",
      "n & (n - 1) drops the lowest set bit; n & -n is the lowest set bit.")


def bit_set_clear(x, k, j, m):
    v = x | (1 << k)
    v = v & ~(1 << j)
    v = v ^ (1 << m)
    code = L("Integer x", f"Set x = {x}", f"x = x | (1 << {k})", f"x = x & ~(1 << {j})", f"x = x ^ (1 << {m})", "Print x")
    py = L(f"x = {x}", f"x = x | (1 << {k})", f"x = x & ~(1 << {j})", f"x = x ^ (1 << {m})", "show(x)")
    v2 = (x | (1 << k)) & ~(1 << j)
    Q("m", "bitwise", code, py, v,
      [(v2, "Missed the last line; ^ flips the bit."),
       (((x | (1 << k)) | (1 << j)) ^ (1 << m), "Set bit j instead of clearing it."),
       ((x + k - j) ^ m, "Used the bit numbers as values instead of 1 << n."),
       (v ^ (1 << m) ^ (1 << (m + 1)), "Flipped the wrong bit.")],
      ["1 << n is the number with only bit n set.", "| sets a bit, & ~ clears it, ^ flips it.", f"Start: {x} = {b4(x)}."],
      f"{x} = {b4(x)}. Set bit {k}: {b4(x | (1 << k))}. Clear bit {j}: {b4(v2)}. Flip bit {m}: {b4(v)} = {v}.",
      "Work in binary and change one bit per line.")


def bit_xor_unique(vals):
    lit = ", ".join(map(str, vals))
    want = reduce(lambda p, q: p ^ q, vals)
    odd = [v for v in set(vals) if vals.count(v) % 2]
    code = L(f"Integer a[{len(vals)}] = {{{lit}}}", "Integer i, r = 0", f"for (each i from 0 to {len(vals) - 1})",
             "    r = r ^ a[i]", "end for", "Print r")
    py = L(f"a = [{lit}]", "r = 0", f"for i in range(0, {len(vals) - 1} + 1):", "    r = r ^ a[i]", "show(r)")
    assert odd == [want]
    Q("h", "bitwise", code, py, want,
      [(sum(vals), "Added the numbers; ^ is XOR."),
       (0, "Thought everything cancels; one number appears an odd number of times."),
       (max(vals), "Took the largest number."),
       (vals[0], "Took the first number.")],
      ["x ^ x = 0, and order does not matter.", "Pairs cancel out.", "Find the number that appears an odd number of times."],
      f"Every number that appears twice cancels; {want} appears an odd number of times, so r = {want}.",
      "XOR of a list keeps only the values that appear an odd number of times.")


def bit_prec(a, b, c):
    code = L("Integer a, b, c, x", f"Set a = {a}, b = {b}, c = {c}", "x = a & b << 1 | c", "Print x")
    py = L(f"a = {a}; b = {b}; c = {c}", "x = (a & (b << 1)) | c", "show(x)")
    want = (a & (b << 1)) | c
    Q("h", "bitwise", code, py, want,
      [(((a & b) << 1) | c, "Worked left to right; << comes before &."),
       (a & ((b << 1) | c), "Did | before &; & comes first."),
       ((a & b) << (1 | c), "Read it as (a & b) << (1 | c)."),
       ((a & (b << 1)) ^ c, "Read | as XOR."),
       (want + 1, "Slipped on the last bit.")],
      ["<< comes before &, and & before |.", f"b << 1 = {b << 1}.", f"a & {b << 1} = {a & (b << 1)}."],
      f"b << 1 = {b << 1} ({b4(b << 1)}). a & {b << 1} = {a & (b << 1)}. Then | c: {a & (b << 1)} | {c} = {want}.",
      "Shift, then &, then ^, then |.")


def bit_gray(n):
    g = n ^ (n >> 1)
    back, t = 0, g
    code = L("Integer n, g, b", f"Set n = {n}", "g = n ^ (n >> 1)", "b = 0", "while (g > 0)", "    b = b ^ g",
             "    g = g >> 1", "end while", "Print n ^ (n >> 1), b")
    py = L(f"n = {n}", "g = n ^ (n >> 1)", "b = 0", "while g > 0:", "    b = b ^ g", "    g = g >> 1",
           "show(n ^ (n >> 1), b)")
    while t > 0:
        back ^= t
        t >>= 1
    assert back == n
    Q("h", "bitwise", code, py, [g, n],
      [([n >> 1, n], "Gave n >> 1 for the first value; it is XORed with n."),
       ([g, g], "Thought the loop leaves b equal to g."),
       ([n | (n >> 1), n], "Read ^ as |."),
       ([g, 0], "Thought the loop clears b.")],
      ["n ^ (n >> 1) is the Gray code of n.", "XOR of all right shifts of the Gray code undoes it.",
       f"{n} = {b4(n)}, n >> 1 = {b4(n >> 1)}."],
      f"g = {b4(n)} ^ {b4(n >> 1)} = {b4(g)} = {g}. XORing g, g >> 1, g >> 2, ... gives back {n}.",
      "The loop decodes the Gray code back to n.")


for a_, b_ in [(12, 10), (9, 5), (14, 7), (6, 3)]:
    bit_and_or(a_, b_)
for a_, l_, r_ in [(5, 2, 1), (13, 3, 2), (40, 1, 3), (7, 4, 1)]:
    bit_shift(a_, l_, r_)
for a_, b_ in [(6, 9), (12, 5)]:
    bit_xor_swap(a_, b_)
for a_ in [5, 12]:
    bit_not(a_)
for n_ in [29, 100, 255, 18]:
    bit_count(n_)
for n_ in [12, 40, 22, 28]:
    bit_lowest(n_)
for args in [(8, 0, 3, 2), (21, 1, 4, 3), (0, 3, 0, 1), (15, 5, 2, 0)]:
    bit_set_clear(*args)
for v_ in [[4, 7, 4, 9, 7], [11, 3, 11, 3, 6, 8, 8]]:
    bit_xor_unique(v_)
for args in [(14, 5, 1), (13, 6, 4)]:
    bit_prec(*args)
for n_ in [11, 6]:
    bit_gray(n_)


# ================================================================ 7. integer division and modulo

def dm_basic(a, b):
    code = L("Integer a, b", f"Set a = {a}, b = {b}", "Print a / b, a mod b")
    py = L(f"a = {a}; b = {b}", "show(div(a, b), mod(a, b))")
    Q("e", "division-modulo", code, py, [a // b, a % b],
      [([f"{a / b:g}", a % b], "Kept the fraction; / between integers drops it."),
       ([a % b, a // b], "Swapped the quotient and the remainder."),
       ([a // b + 1, a % b], "Rounded the quotient up."),
       ([a // b, b - a % b], "Gave what is missing to the next multiple instead of the remainder.")],
      ["Integer / gives the whole quotient.", "mod gives what is left over.", f"{b} x {a // b} = {b * (a // b)}."],
      f"{a} = {b} x {a // b} + {a % b}, so a / b = {a // b} and a mod b = {a % b}.",
      "a = b x quotient + remainder.")


def dm_average(a, b, c):
    s = a + b + c
    code = L("Integer a, b, c, avg", f"Set a = {a}, b = {b}, c = {c}", "avg = (a + b + c) / 3", "Print avg")
    py = L(f"a = {a}; b = {b}; c = {c}", "avg = div(a + b + c, 3)", "show(avg)")
    Q("e", "division-modulo", code, py, s // 3,
      [(f"{s / 3:.2f}".rstrip("0").rstrip("."), f"Kept the fraction; {s} / 3 in integers is {s // 3}."),
       (round(s / 3) if round(s / 3) != s // 3 else s // 3 + 1, "Rounded to the nearest whole number; integer / just drops the fraction."
        if round(s / 3) != s // 3 else "Rounded up; integer / drops the fraction."),
       (a + b + c // 3, "Divided only c by 3; the brackets add first."),
       (s, "Forgot to divide.")],
      ["Brackets first: the sum.", f"The sum is {s}.", f"{s} / 3 drops the fraction."],
      f"a + b + c = {s}; {s} / 3 = {s // 3} (the remainder {s % 3} is dropped).",
      "Integer average = sum / count, rounded down for positive numbers.")


def dm_time(s):
    h, m, sec = s // 3600, (s % 3600) // 60, s % 60
    code = L("Integer s, h, m, x", f"Set s = {s}", "h = s / 3600", "m = (s mod 3600) / 60", "x = s mod 60", "Print h, m, x")
    py = L(f"s = {s}", "h = div(s, 3600)", "m = div(mod(s, 3600), 60)", "x = mod(s, 60)", "show(h, m, x)")
    Q("e", "division-modulo", code, py, [h, m, sec],
      [([h, s // 60, sec], "Took s / 60 for the minutes; the hours have to come out first."),
       ([h, m, s % 3600], "Used the leftover of the hour as the seconds."),
       ([h + 1, m, sec] if m >= 30 else [h, m + 1, sec], "Rounded up."),
       ([h, sec, m], "Swapped minutes and seconds.")],
      ["3600 seconds in an hour, 60 in a minute.", f"{s} / 3600 = {h}.", f"{s} mod 3600 = {s % 3600}."],
      f"h = {s} / 3600 = {h}; {s} mod 3600 = {s % 3600}, so m = {s % 3600} / 60 = {m}; x = {s} mod 60 = {sec}.",
      "Split seconds into h:m:s with / and mod.")


def dm_digits(n):
    code = L("Integer n, t, u", f"Set n = {n}", "u = n mod 10", "t = (n / 10) mod 10", "Print t, u, n / 100")
    py = L(f"n = {n}", "u = mod(n, 10)", "t = mod(div(n, 10), 10)", "show(t, u, div(n, 100))")
    t, u, hh = (n // 10) % 10, n % 10, n // 100
    Q("e", "division-modulo", code, py, [t, u, hh],
      [([u, t, hh], "Swapped the tens and units digits."),
       ([n // 10, u, hh], "Forgot the mod 10 after dividing."),
       ([t, u, n % 100], "Took n mod 100 for the last value."),
       ([t, u, f"{n / 100:g}"], "Kept the fraction in n / 100.")],
      ["n mod 10 is the units digit.", "n / 10 drops the units digit.", "n / 100 drops the last two digits."],
      f"u = {n} mod 10 = {u}; {n} / 10 = {n // 10}, and mod 10 gives t = {t}; {n} / 100 = {hh}.",
      "/ 10 removes digits from the right; mod 10 reads the last one.")


def dm_negative(a, b):
    code = L("Integer a, b", f"Set a = {a}, b = {b}", "Print a / b, a mod b")
    py = L(f"a = {a}; b = {b}", "show(div(a, b), mod(a, b))")
    want = [tdiv(a, b), tmod(a, b)]
    floor = [a // b, a % b]
    Q("m", "division-modulo", code, py, want,
      [(floor, "Rounded down (floor); here / rounds toward zero and mod takes the sign of a."),
       ([abs(tdiv(a, b)), abs(tmod(a, b))], "Dropped the minus signs."),
       ([tdiv(a, b), -tmod(a, b)], "Gave the remainder the wrong sign; it takes the sign of a."),
       ([f"{a / b:g}", tmod(a, b)], "Kept the fraction.")],
      ["/ rounds toward zero here.", "a = b x (a / b) + (a mod b) always holds.", f"|{a}| / |{b}| = {abs(a) // abs(b)}."],
      f"{a} / {b}: the true value is {a / b:g}, rounded toward zero to {want[0]}. Then {a} - ({b} x {want[0]}) = {want[1]}.",
      "Work with the sizes; the quotient is negative when exactly one number is, and the remainder has the sign of a.")


def dm_identity(a, b):
    x = (a // b) * b
    code = L("Integer a, b, x, y", f"Set a = {a}, b = {b}", "x = a / b * b", "y = a - x", "Print x, y")
    py = L(f"a = {a}; b = {b}", "x = div(a, b) * b", "y = a - x", "show(x, y)")
    Q("m", "division-modulo", code, py, [x, a - x],
      [([a, 0], "Thought / b * b cancels; the fraction is dropped first."),
       ([a // (b * b), a - a // (b * b)], "Did b * b first; / and * go left to right."),
       ([x, a % b + 1], "Slipped in the subtraction."),
       ([a // b, a - a // b], "Forgot to multiply back by b.")],
      ["Left to right: a / b first.", f"{a} / {b} = {a // b}.", "y is then the remainder."],
      f"a / b = {a // b}, times {b} = {x}. y = {a} - {x} = {a - x}, which is {a} mod {b}.",
      "a / b * b rounds a down to a multiple of b; a minus that is a mod b.")


def dm_count_div(n, a, b):
    want = n // a + n // b - n // math.lcm(a, b)
    code = L("Integer i, c = 0", f"for (each i from 1 to {n})", f"    if (i mod {a} == 0 || i mod {b} == 0)",
             "        c = c + 1", "    end if", "end for", "Print c")
    py = L("c = 0", f"for i in range(1, {n} + 1):", f"    if mod(i, {a}) == 0 or mod(i, {b}) == 0:", "        c = c + 1",
           "show(c)")
    Q("m", "division-modulo", code, py, want,
      [(n // a + n // b, "Counted the common multiples twice."),
       (n // math.lcm(a, b), "Counted only numbers divisible by both (that would be &&)."),
       (n // a, f"Counted only multiples of {a}."),
       (want - 1, "Missed one multiple.")],
      [f"Multiples of {a}: {n} / {a} = {n // a}.", f"Multiples of {b}: {n // b}.",
       f"Both: multiples of {math.lcm(a, b)}, counted twice: {n // math.lcm(a, b)}."],
      f"{n // a} + {n // b} - {n // math.lcm(a, b)} = {want}.",
      "Inclusion and exclusion: A + B - both.")


def dm_mod_loop(lo, hi, m):
    want = sum(tmod(i, m) for i in range(lo, hi + 1))
    pyfloor = sum(i % m for i in range(lo, hi + 1))
    code = L("Integer i, s = 0", f"for (each i from {lo} to {hi})", f"    s = s + i mod {m}", "end for", "Print s")
    py = L("s = 0", f"for i in range({lo}, {hi} + 1):", f"    s = s + mod(i, {m})", "show(s)")
    Q("h", "division-modulo", code, py, want,
      [(pyfloor, "Gave negative numbers a positive remainder (the floor rule); here mod takes the sign of i."),
       (sum(abs(i) % m for i in range(lo, hi + 1)), "Dropped the signs of the remainders."),
       (sum(range(lo, hi + 1)) % m, "Added first and took mod once; the mod applies to each i."),
       (sum(tmod(i, m) for i in range(0, hi + 1)), "Left out the negative values of i."),
       (want + m, "Slipped on one term.")],
      ["mod is done before +, on each i.", f"For negative i, i mod {m} is 0 or negative.", f"For example -1 mod {m} = {tmod(-1, m)}."],
      f"The remainders are {', '.join(str(tmod(i, m)) for i in range(lo, hi + 1))}; their sum is {want}.",
      "Negative remainders mirror the positive ones, so symmetric ranges cancel.")


def dm_mixed_neg(a, b, c, d, e):
    want = tdiv(-a, b) * c + tmod(d, -e)
    code = L("Integer x", f"x = -{a} / {b} * {c} + {d} mod -{e}", "Print x")
    py = L(f"x = div(-{a}, {b}) * {c} + mod({d}, -{e})", "show(x)")
    flo = ((-a) // b) * c + d % -e
    Q("h", "division-modulo", code, py, want,
      [(flo, "Used floor division and a remainder with the sign of the divisor."),
       (-(tdiv(a, b * c)) + tmod(d, -e), f"Did {b} * {c} first; / and * go left to right."),
       (tdiv(-a, b) * c - tmod(d, e), "Gave the remainder the sign of the divisor."),
       (tdiv(-a, b) * c + tdiv(d, -e), "Took the quotient for mod.")],
      ["Unary minus first, then / * mod left to right, then +.", f"-{a} / {b} rounds toward zero: {tdiv(-a, b)}.",
       f"{d} mod -{e} takes the sign of {d}: {tmod(d, -e)}."],
      f"-{a} / {b} = {tdiv(-a, b)}; times {c} = {tdiv(-a, b) * c}. {d} mod -{e} = {tmod(d, -e)}. Sum = {want}.",
      "Truncate toward zero; the remainder follows the left number's sign.")


for a_, b_ in [(29, 6), (47, 5), (100, 7), (63, 8)]:
    dm_basic(a_, b_)
for args in [(10, 15, 21), (7, 9, 11), (40, 45, 51), (3, 4, 6)]:
    dm_average(*args)
for s_ in [3725, 7384, 5000, 12345]:
    dm_time(s_)
for n_ in [4729, 805, 1360, 9071]:
    dm_digits(n_)
for a_, b_ in [(-7, 2), (-17, 5), (23, -4), (-29, 6)]:
    dm_negative(a_, b_)
for a_, b_ in [(47, 5), (100, 8), (59, 7), (83, 9)]:
    dm_identity(a_, b_)
for args in [(30, 3, 5), (50, 4, 6), (100, 6, 9), (60, 7, 4)]:
    dm_count_div(*args)
for args in [(-4, 4, 3), (-5, 3, 4), (-6, 2, 4)]:
    dm_mod_loop(*args)
for args in [(17, 5, 3, 14, 4), (23, 4, 2, 19, 5), (9, 2, 7, 11, 3)]:
    dm_mixed_neg(*args)


# ================================================================ 8. static and global scope

def sc_shadow(g, lv, k):
    code = L(f"Integer x = {g}", "fun()", f"    Integer x = {lv}", f"    x = x + {k}", "    Print x", "end function",
             "fun()", "Print x")
    py = L(f"x = {g}", "def fun():", f"    x = {lv}", f"    x = x + {k}", "    show(x)", "fun()", "show(x)")
    Q("e", "scope", code, py, [lv + k, g],
      [([lv + k, lv + k], "Thought the local x is the global one; the local declaration hides the global."),
       ([g + k, g], "Added to the global x inside the function."),
       ([lv, g], f"Forgot the + {k}."),
       ([lv + k, g + k], "Thought the change also reaches the global x.")],
      ["Integer x inside the function makes a new local x.", "The global x is hidden inside fun.", "Outside, the global x is unchanged."],
      f"Inside fun the local x = {lv} + {k} = {lv + k}. The global x is still {g}.",
      "A local variable with the same name hides the global one only inside its function.")


def sc_global_add(t, a, b):
    code = L(f"Integer total = {t}", "add(Integer v)", "    total = total + v", "end function", f"add({a})", f"add({b})",
             "Print total")
    py = L(f"total = {t}", "def add(v):", "    global total", "    total = total + v", f"add({a})", f"add({b})", "show(total)")
    Q("e", "scope", code, py, t + a + b,
      [(t, "Thought the function changes only a copy; total is global and is not redeclared."),
       (t + b, "Thought each call starts again from the first value."),
       (a + b, f"Started total at 0 instead of {t}."),
       (t + 2 * b, "Added the last value twice.")],
      ["total is declared outside every function, so it is global.", "add changes the global total.", "Both calls add up."],
      f"total = {t} + {a} + {b} = {t + a + b}.",
      "No local declaration means the global variable is used.")


def sc_static_counter(start, step, calls):
    vals = [start + step * i for i in range(1, calls + 1)]
    code = L("Integer counter()", f"    static Integer c = {start}", f"    c = c + {step}", "    return c", "end function",
             "Integer i", f"for (each i from 1 to {calls})", "    Print counter()", "end for")
    py = L(f"_c = {start}", "def counter():", "    global _c", f"    _c = _c + {step}", "    return _c",
           f"for i in range(1, {calls} + 1):", "    show(counter())")
    Q("e", "scope", code, py, vals,
      [([start + step] * calls, "Thought c starts again every call; a static variable keeps its value."),
       ([start + step * i for i in range(calls)], "Printed c before adding to it."),
       ([step * i for i in range(1, calls + 1)], f"Started c at 0 instead of {start}."),
       ([start + step * (i + 1) for i in range(1, calls + 1)], "Counted one call too many.")],
      ["A static variable is set only once.", "It keeps its value between calls.", f"Each call adds {step}."],
      f"c starts at {start} once; the calls return {', '.join(map(str, vals))}.",
      "static = remembered between calls.")


def sc_static_sum(vals):
    run = [sum(vals[: i + 1]) for i in range(len(vals))]
    code = L("Integer f(Integer n)", "    static Integer s = 0", "    s = s + n", "    return s", "end function",
             "Integer a, b, c", f"a = f({vals[0]})", f"b = f({vals[1]})", f"c = f({vals[2]})", "Print a, b, c")
    py = L("_s = 0", "def f(n):", "    global _s", "    _s = _s + n", "    return _s", f"a = f({vals[0]})", f"b = f({vals[1]})",
           f"c = f({vals[2]})", "show(a, b, c)")
    Q("m", "scope", code, py, run,
      [(vals, "Thought s starts at 0 every call; it is static."),
       ([run[-1]] * 3, "Thought a and b change when s changes later."),
       ([0] + run[:2], "Returned s before adding n."),
       ([run[0], run[1], run[1] + run[2]], "Added the running total twice in the last call.")],
      ["s is static: set to 0 once.", "Each call adds n to the same s.", "a and b keep the values they got."],
      f"s goes {run[0]}, {run[1]}, {run[2]}; so a = {run[0]}, b = {run[1]}, c = {run[2]}.",
      "The static variable makes f return a running total.")


def sc_param_global(x, y):
    xp = y * 2
    y2 = y + xp
    r = xp + y2
    code = L(f"Integer x = {x}, y = {y}", "Integer fun(Integer x)", "    x = x * 2", "    y = y + x", "    return x + y",
             "end function", "Integer r", "r = fun(y)", "Print x, y, r")
    py = L(f"x = {x}; y = {y}", "def fun(x):", "    global y", "    x = x * 2", "    y = y + x", "    return x + y",
           "r = fun(y)", "show(x, y, r)")
    Q("m", "scope", code, py, [x, y2, r],
      [([xp, y2, r], "Thought the parameter x is the global x; it hides it."),
       ([x, y, r], "Thought y does not change; there is no local y, so the global y changes."),
       ([x, y + x * 2, x * 2 + y + x * 2], "Used the global x inside the function."),
       ([x, y2, xp + y], "Used the old y in the return.")],
      ["The parameter x is a local copy of the global y.", "y has no local copy, so y = y + x changes the global y.",
       "The global x is never touched."],
      f"Inside: x = {y} x 2 = {xp}; global y = {y} + {xp} = {y2}; return {xp} + {y2} = {r}. Global x stays {x}.",
      "Parameters hide globals of the same name; other globals are shared.")


def sc_static_local(n):
    want = sum(2 ** k + 2 for k in range(1, n + 1))
    code = L("Integer f()", "    static Integer a = 1", "    Integer b = 1", "    a = a * 2", "    b = b * 2",
             "    return a + b", "end function", "Integer i, s = 0", f"for (each i from 1 to {n})", "    s = s + f()",
             "end for", "Print s")
    py = L("_a = 1", "def f():", "    global _a", "    b = 1", "    _a = _a * 2", "    b = b * 2", "    return _a + b", "s = 0",
           f"for i in range(1, {n} + 1):", "    s = s + f()", "show(s)")
    Q("m", "scope", code, py, want,
      [(4 * n, "Treated a as a normal local; static a keeps doubling."),
       (sum(2 ** k + 2 ** k for k in range(1, n + 1)), "Treated b as static too; b starts at 1 every call."),
       (want - 2 ** n - 2, "Ran the loop one time too few."),
       (sum(2 ** k + 2 for k in range(0, n)), "Returned the values before doubling.")],
      ["a is static: 2, 4, 8, ... over the calls.", "b is local: always 2.", "Each call returns a + 2."],
      f"The calls return {', '.join(str(2 ** k + 2) for k in range(1, n + 1))}; s = {want}.",
      "Only the static variable remembers; the local one starts over.")


def sc_static_recursion(n, m):
    first = n * (n + 1) // 2
    second = first + m * (m + 1) // 2
    code = L("Integer f(Integer n)", "    static Integer c = 0", "    c = c + n", "    if (n == 0)", "        return c",
             "    end if", "    return f(n - 1)", "end function", f"Print f({n})", f"Print f({m})")
    py = L("_c = 0", "def f(n):", "    global _c", "    _c = _c + n", "    if n == 0:", "        return _c", "    return f(n - 1)",
           f"show(f({n}))", f"show(f({m}))")
    Q("h", "scope", code, py, [first, second],
      [([first, m * (m + 1) // 2], "Thought c is back to 0 for the second call; static keeps it."),
       ([n, m], "Thought c only holds the last n added."),
       ([first - n, second - n - m], "Did not add n in the first call of each run."),
       ([first, second + first], "Added the first run twice.")],
      ["c is static: one c for every call, including recursive ones.", f"f({n}) adds {n} + {n - 1} + ... + 0.",
       "The second top-level call keeps adding to the same c."],
      f"f({n}) leaves c = {first} and prints it. f({m}) adds {m * (m + 1) // 2} more: {second}.",
      "A static variable is shared by every call, recursive or not, and is never reset.")


def sc_hide_param(g):
    g1 = g * 2
    want_h = g1 + 1
    code = L(f"Integer g = {g}", "Integer h(Integer g)", "    g = g + 1", "    return g", "end function", "Integer k()",
             "    g = g * 2", "    return h(g) + g", "end function", "Integer r", "r = k()", "Print r, g")
    py = L(f"g = {g}", "def h(g):", "    g = g + 1", "    return g", "def k():", "    global g", "    g = g * 2",
           "    return h(g) + g", "r = k()", "show(r, g)")
    Q("h", "scope", code, py, [want_h + g1, g1],
      [([want_h + want_h, want_h], "Thought h changes the global g; its parameter g hides the global."),
       ([want_h + g1, g], "Thought k changes a local g; there is no local g in k."),
       ([g + 1 + g, g], "Missed the doubling in k."),
       ([want_h + g1 + 1, g1 + 1], "Added 1 to the global g as well.")],
      ["k has no local g: it doubles the global g.", "h's parameter g is a copy.", "h returns the copy plus 1."],
      f"k: global g = {g} x 2 = {g1}. h({g1}) returns {want_h}; global g stays {g1}. r = {want_h} + {g1} = {want_h + g1}.",
      "Mark each g as global or local before you trace.")


for args in [(10, 5, 1), (3, 8, 4), (20, 2, 7)]:
    sc_shadow(*args)
for args in [(100, 25, 40), (7, 3, 9), (50, -20, 15)]:
    sc_global_add(*args)
for args in [(0, 1, 3), (5, 5, 3), (10, -2, 4), (1, 3, 3)]:
    sc_static_counter(*args)
for v_ in [(4, 6, 10), (3, 7, 2), (10, 5, 1), (8, 8, 8)]:
    sc_static_sum(v_)
for x_, y_ in [(5, 3), (10, 4), (2, 7), (6, 1)]:
    sc_param_global(x_, y_)
for n_ in [3, 4, 5, 2]:
    sc_static_local(n_)
for n_, m_ in [(3, 2), (4, 1), (2, 3)]:
    sc_static_recursion(n_, m_)
for g_ in [5, 9, 12]:
    sc_hide_param(g_)


# ================================================================ 9. OOP basics

def oop_area(w, h):
    code = L("class Box", "    Integer w, h", "    Box(Integer x, Integer y)", "        w = x", "        h = y", "    end",
             "    Integer area()", "        return w * h", "    end", "    Integer perimeter()", "        return 2 * (w + h)",
             "    end", "end class", f"Box b = new Box({w}, {h})", "Print b.area(), b.perimeter()")
    py = L("class Box:", "    def __init__(self, x, y):", "        self.w = x", "        self.h = y", "    def area(self):",
           "        return self.w * self.h", "    def perimeter(self):", "        return 2 * (self.w + self.h)",
           f"b = Box({w}, {h})", "show(b.area(), b.perimeter())")
    Q("e", "oop", code, py, [w * h, 2 * (w + h)],
      [([2 * (w + h), w * h], "Swapped area and perimeter."),
       ([w * h, w + h], "Forgot the 2 in the perimeter."),
       ([w * h, 2 * w + h], "Read 2 * (w + h) as 2 * w + h."),
       ([w + h, 2 * w * h], "Mixed up + and *.")],
      ["The constructor stores x in w and y in h.", f"area = {w} x {h}.", f"perimeter = 2 x ({w} + {h})."],
      f"b.w = {w}, b.h = {h}. area = {w * h}, perimeter = {2 * (w + h)}.",
      "The constructor sets the fields; each method uses them.")


def oop_alias(w, nw):
    code = L("class Box", "    Integer w", "    Box(Integer x)", "        w = x", "    end", "end class",
             f"Box p = new Box({w})", "Box q = p", f"q.w = {nw}", "Print p.w, q.w")
    py = L("class Box:", "    def __init__(self, x):", "        self.w = x", f"p = Box({w})", "q = p", f"q.w = {nw}",
           "show(p.w, q.w)")
    Q("e", "oop", code, py, [nw, nw],
      [([w, nw], "Thought q = p makes a copy; p and q refer to the same object."),
       ([w, w], "Thought the change is lost."),
       ([nw, w], "Thought only p changed."),
       ([w + nw, nw], "Added the two values.")],
      ["new makes an object; q = p copies the reference.", "p and q point to one object.", "Changing q.w changes it for p too."],
      f"There is only one Box. q.w = {nw} changes it, so p.w and q.w are both {nw}.",
      "Assigning an object variable shares the object; it does not copy it.")


def oop_static_count(n):
    code = L("class Counter", "    static Integer count = 0", "    Integer id", "    Counter()", "        count = count + 1",
             "        id = count", "    end", "end class", "Counter c1 = new Counter()", "Counter c2 = new Counter()")
    lines = [f"Counter c{i} = new Counter()" for i in range(3, n + 1)]
    code = L(code, *lines, "Print c1.id, c2.id, Counter.count") if lines else L(code, "Print c1.id, c2.id, Counter.count")
    py = L("class Counter:", "    count = 0", "    def __init__(self):", "        Counter.count = Counter.count + 1",
           "        self.id = Counter.count", *[f"c{i} = Counter()" for i in range(1, n + 1)], "show(c1.id, c2.id, Counter.count)")
    Q("e", "oop", code, py, [1, 2, n],
      [([1, 1, 1], "Thought each object has its own count; static means one count for the class."),
       ([n, n, n], "Thought id changes with count; id is stored once in each object."),
       ([0, 1, n - 1], "Stored id before adding 1."),
       ([1, 2, n + 1], "Counted one object too many.")],
      ["count is static: shared by all objects.", "Each constructor adds 1 to count, then stores it in id.",
       f"{n} objects are made."],
      f"Each new object takes the next count: c1.id = 1, c2.id = 2. After {n} objects count = {n}.",
      "A static field is shared; an ordinary field belongs to one object.")


def _acct(bal, ws):
    for w in ws:
        if bal >= w:
            bal -= w
    return bal


def oop_account(start, dep, w1, w2):
    bal = start + dep
    taken = 0
    for w in (w1, w2):
        if bal >= w:
            bal -= w
            taken += 1
    code = L("class Account", "    Integer balance", "    Account(Integer b)", "        balance = b", "    end",
             "    deposit(Integer x)", "        balance = balance + x", "    end", "    withdraw(Integer x)",
             "        if (balance >= x)", "            balance = balance - x", "        end if", "    end", "end class",
             f"Account a = new Account({start})", f"a.deposit({dep})", f"a.withdraw({w1})", f"a.withdraw({w2})",
             "Print a.balance")
    py = L("class Account:", "    def __init__(self, b):", "        self.balance = b", "    def deposit(self, x):",
           "        self.balance = self.balance + x", "    def withdraw(self, x):", "        if self.balance >= x:",
           "            self.balance = self.balance - x", f"a = Account({start})", f"a.deposit({dep})", f"a.withdraw({w1})",
           f"a.withdraw({w2})", "show(a.balance)")
    Q("e", "oop", code, py, bal,
      [(start + dep - w1 - w2, "Took out both amounts; withdraw does nothing when the balance is too low."),
       (_acct(start, (w1, w2)), "Forgot the deposit."),
       (start + dep, "Thought nothing was withdrawn."),
       (bal + dep, "Added the deposit twice.")],
      ["deposit always adds.", "withdraw only takes money out if there is enough.", f"After the deposit: {start + dep}."],
      f"Balance {start} + {dep} = {start + dep}. Withdraw {w1}: {'done' if start + dep >= w1 else 'refused'}. "
      f"Withdraw {w2}: {'done' if taken == 2 or (taken == 1 and start + dep < w1) else 'refused'}. Final balance {bal}.",
      "Check the if inside withdraw for each call.")


def oop_override(x, y):
    code = L("class Base", "    Integer f()", f"        return {x}", "    end", "    Integer g()", "        return f() + 1",
             "    end", "end class", "class Derived extends Base", "    Integer f()", f"        return {y}", "    end",
             "end class", "Base obj = new Derived()", "Print obj.g(), obj.f()")
    py = L("class Base:", "    def f(self):", f"        return {x}", "    def g(self):", "        return self.f() + 1",
           "class Derived(Base):", "    def f(self):", f"        return {y}", "obj = Derived()", "show(obj.g(), obj.f())")
    Q("m", "oop", code, py, [y + 1, y],
      [([x + 1, y], "Thought g calls Base's f; the object is a Derived, so its f is used."),
       ([x + 1, x], "Went by the variable's type (Base); the object's type decides."),
       ([y, y], "Forgot the + 1 in g."),
       ([y + 1, x], "Used Base's f for the direct call.")],
      ["The object is a Derived.", "Derived overrides f.", "g is inherited, but its call to f picks Derived's f."],
      f"obj is a Derived, so f() returns {y} everywhere, even inside the inherited g: g() = {y} + 1 = {y + 1}.",
      "Overridden methods are chosen by the object, not the variable.")


def oop_ctor_chain(p, q):
    code = L("class Base", "    Integer v", "    Base()", f"        v = {p}", "    end", "end class",
             "class Derived extends Base", "    Derived()", "        super()", f"        v = v * {q}", "    end",
             "    Integer get()", "        return v + 1", "    end", "end class", "Derived d = new Derived()",
             "Print d.v, d.get()")
    py = L("class Base:", "    def __init__(self):", f"        self.v = {p}", "class Derived(Base):", "    def __init__(self):",
           "        super().__init__()", f"        self.v = self.v * {q}", "    def get(self):", "        return self.v + 1",
           "d = Derived()", "show(d.v, d.get())")
    Q("m", "oop", code, py, [p * q, p * q + 1],
      [([p, p + 1], "Stopped after super(); Derived's constructor carries on afterwards."),
       ([0, 1], f"Thought v starts at 0; super() sets it to {p}."),
       ([p * q + 1, p * q + 1], "Thought get() changes v."),
       ([p + q, p + q + 1], "Added instead of multiplying.")],
      ["super() runs Base's constructor first.", f"Then v = v * {q}.", "get() returns v + 1 without changing v."],
      f"super() sets v = {p}; then v = {p} x {q} = {p * q}. get() = {p * q + 1}.",
      "The parent constructor runs first, then the rest of the child's.")


def oop_pass_object(w, k):
    code = L("class Box", "    Integer w", "    Box(Integer x)", "        w = x", "    end", "end class", "change(Box b)",
             f"    b.w = b.w + {k}", "    b = new Box(1)", "    b.w = 100", "end function", f"Box x = new Box({w})", "change(x)",
             "Print x.w")
    py = L("class Box:", "    def __init__(self, x):", "        self.w = x", "def change(b):", f"    b.w = b.w + {k}",
           "    b = Box(1)", "    b.w = 100", f"x = Box({w})", "change(x)", "show(x.w)")
    Q("m", "oop", code, py, w + k,
      [(100, "Thought b = new Box(1) replaces x; it only points the local b at a new object."),
       (w, "Thought the function changes a copy of the object; it gets a reference to the same object."),
       (1, "Thought x now refers to the new Box."),
       (w + k + 100, "Added both changes.")],
      ["The function gets a reference to x's object.", f"b.w = b.w + {k} changes that object.",
       "b = new Box(1) points b somewhere else; x is not affected."],
      f"b.w + {k} changes x's object to {w + k}. After that b refers to a new Box, so the 100 goes there. x.w = {w + k}.",
      "Changing a field through a reference sticks; reassigning the reference does not.")


def oop_shapes(sides, r):
    code = ["class Shape", "    Integer area()", "        return 0", "    end", "end class", "class Square extends Shape",
            "    Integer s", "    Square(Integer x)", "        s = x", "    end", "    Integer area()", "        return s * s",
            "    end", "end class", "class Rect extends Shape", "    Integer w, h", "    Rect(Integer x, Integer y)",
            "        w = x", "        h = y", "    end", "    Integer area()", "        return w * h", "    end", "end class",
            "Shape list[3]", f"list[0] = new Square({sides[0]})", f"list[1] = new Rect({r[0]}, {r[1]})",
            f"list[2] = new Square({sides[1]})", "Integer i, t = 0", "for (each i from 0 to 2)",
            "    t = t + list[i].area()", "end for", "Print t"]
    py = ["class Shape:", "    def area(self):", "        return 0", "class Square(Shape):", "    def __init__(self, x):",
          "        self.s = x", "    def area(self):", "        return self.s * self.s", "class Rect(Shape):",
          "    def __init__(self, x, y):", "        self.w = x", "        self.h = y", "    def area(self):",
          "        return self.w * self.h", "lst = [None] * 3", f"lst[0] = Square({sides[0]})", f"lst[1] = Rect({r[0]}, {r[1]})",
          f"lst[2] = Square({sides[1]})", "t = 0", "for i in range(0, 2 + 1):", "    t = t + lst[i].area()", "show(t)"]
    want = sides[0] ** 2 + r[0] * r[1] + sides[1] ** 2
    Q("h", "oop", L(*code), L(*py), want,
      [(0, "Used Shape's area for every element; each object's own area runs."),
       (sides[0] ** 2 + sides[1] ** 2, "Missed the rectangle."),
       (sides[0] * 4 + 2 * (r[0] + r[1]) + sides[1] * 4, "Added perimeters instead of areas."),
       (want - sides[1] ** 2, "Stopped before the last element.")],
      ["list holds Shape references to different objects.", "Each call runs the area of the object's own class.",
       f"Squares: {sides[0]} x {sides[0]} and {sides[1]} x {sides[1]}; rectangle {r[0]} x {r[1]}."],
      f"{sides[0] ** 2} + {r[0] * r[1]} + {sides[1] ** 2} = {want}.",
      "Polymorphism: the object decides which area() runs.")


def oop_static_super(n, k):
    code = L("class A", "    static Integer made = 0", "    Integer v", "    A()", "        made = made + 1", f"        v = {k}",
             "    end", "    Integer get()", "        return v", "    end", "end class", "class B extends A",
             "    Integer get()", "        return super.get() * 2 + made", "    end", "end class",
             "A x = new A()", f"for (each i from 1 to {n - 2})", "    x = new A()", "end for", "A y = new B()",
             "Print x.get(), y.get()")
    py = L("class A:", "    made = 0", "    def __init__(self):", "        A.made = A.made + 1", f"        self.v = {k}",
           "    def get(self):", "        return self.v", "class B(A):", "    def get(self):",
           "        return super().get() * 2 + A.made", "x = A()", f"for i in range(1, {n - 2} + 1):", "    x = A()",
           "y = B()", "show(x.get(), y.get())")
    Q("h", "oop", code, py, [k, 2 * k + n],
      [([k, 2 * k + n - 1], "Did not count the B object; B's constructor is A's, so made goes up for it too."),
       ([k, 2 * k + 1], "Thought each object has its own made."),
       ([2 * k + n, 2 * k + n], "Thought x.get() also doubles; x is an A."),
       ([k, k + n], "Missed the * 2 on super.get().")],
      ["made is static: it counts every object made, including the B.", "B has no constructor, so A's runs.",
       "super.get() returns v."],
      f"{n - 1} A objects and one B: made = {n}. x.get() = {k}; y.get() = {k} x 2 + {n} = {2 * k + n}.",
      "Count every constructor run for the static field, then follow super.")


def oop_stack(a, b, c, d):
    code = L("class Stack", "    Integer items[10], top", "    Stack()", "        top = -1", "    end", "    push(Integer v)",
             "        top = top + 1", "        items[top] = v", "    end", "    Integer pop()", "        top = top - 1",
             "        return items[top + 1]", "    end", "end class", "Stack s = new Stack()", "Integer x, y",
             f"s.push({a})", f"s.push({b})", f"s.push({c})", "x = s.pop()", f"s.push({d})", "y = s.pop()",
             "Print x, y, s.top + 1")
    py = L("class Stack:", "    def __init__(self):", "        self.items = [0] * 10", "        self.top = -1",
           "    def push(self, v):", "        self.top = self.top + 1", "        self.items[self.top] = v", "    def pop(self):",
           "        self.top = self.top - 1", "        return self.items[self.top + 1]", "s = Stack()", f"s.push({a})",
           f"s.push({b})", f"s.push({c})", "x = s.pop()", f"s.push({d})", "y = s.pop()", "show(x, y, s.top + 1)")
    Q("m", "oop", code, py, [c, d, 2],
      [([a, b, 2], "Took values from the front like a queue; pop takes the last one pushed."),
       ([c, b, 2], f"Forgot the push of {d} before the second pop."),
       ([c, d, 3], "Took top + 1 as counting the popped values too."),
       ([c, d, 1], "Counted top itself; top is the index of the last item, so the size is top + 1.")],
      ["A stack is last in, first out.", "top is the index of the last item; it starts at -1.", "Track top after every call."],
      f"After three pushes top = 2. pop gives {c} (top 1). push {d} (top 2), pop gives {d} (top 1). Size = top + 1 = 2.",
      "Last in, first out: pop returns the most recent push.")


for w_, h_ in [(3, 4), (7, 2), (5, 5)]:
    oop_area(w_, h_)
for w_, n_ in [(2, 10), (8, 3), (15, 4)]:
    oop_alias(w_, n_)
for n_ in [3, 4, 5]:
    oop_static_count(n_)
for args in [(100, 50, 120, 40), (500, 200, 800, 100), (60, 40, 30, 90)]:
    oop_account(*args)
for x_, y_ in [(5, 9), (2, 7), (10, 3), (4, 11)]:
    oop_override(x_, y_)
for p_, q_ in [(3, 4), (5, 2), (7, 3)]:
    oop_ctor_chain(p_, q_)
for w_, k_ in [(10, 5), (3, 4), (20, 7)]:
    oop_pass_object(w_, k_)
oop_pass_object(0, 9)
for args in [(4, 7, 1, 9), (12, 30, 25, 8), (6, 2, 15, 11)]:
    oop_stack(*args)
for s_, r_ in [((2, 3), (4, 5)), ((5, 1), (2, 6)), ((3, 4), (3, 7))]:
    oop_shapes(s_, r_)
for n_, k_ in [(4, 5), (3, 6), (5, 2)]:
    oop_static_super(n_, k_)


# ================================================================ ids and similar questions

def _finish():
    """Fixed ids in order per level, and 2 similar questions from the same subtopic (the nearest before / after)."""
    count = {"easy": 0, "medium": 0, "hard": 0}
    for q in QUESTIONS:
        count[q["level"]] += 1
        q["id"] = f"{q['level'][0]}{count[q['level']]}"
    for k, q in enumerate(QUESTIONS):
        same = [x for x in QUESTIONS if x["subtopic"] == q["subtopic"] and x is not q]
        same.sort(key=lambda x: (x["level"] != q["level"], abs(QUESTIONS.index(x) - k)))
        q["similar"] = [x["id"] for x in same[:2]]


_finish()
