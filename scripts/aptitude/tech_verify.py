"""Checks for the Technical topics (MS Office, Networking and security, Cloud, CS fundamentals, AI literacy): the
answers that can be worked out by a program are worked out here, and build_topic.py refuses to write a topic unless
exactly one option equals the result and it is the stored answer. Standard library only (CI runs it with python3).

A question may carry one of these source-only keys (they never reach the app):

  excel       {"cells": {"A1": 10, "A2": "=A1*2", ...}, "formula": "=SUM(A1:A2)"}: the formula is worked out by the
              small spreadsheet evaluator below (cells may hold numbers, text, TRUE / FALSE or formulas), or
              {"copy": ["=A1*$B$1", "C1", "D3"]}: the formula typed in C1, as Excel shows it when copied to D3.
              When the `formulas` package is installed (it is not needed), the value is also checked with it.
  sql         {"setup": "CREATE TABLE ...; INSERT ...;", "query": "SELECT ..."}: run on an in-memory SQLite
              database. One cell is the value itself (NULL reads as "NULL"); one column is its values joined by
              ", "; more columns are rows joined by "; ", each row's cells by ", ". "rows": true counts the rows.
  ip          a function (or a list of them) with no arguments that works the answer out with Python's ipaddress.
  complexity  {"python": "def f(n):\\n    ..."}: f(n) runs for growing n, calling work() once per unit of work; the
              counts must fit exactly one of O(1), O(log n), O(√n), O(n), O(n log n), O(n^2), O(n^3), O(2^n), and
              fit it clearly (the others are far off). Only for code whose growth is unambiguous.

`work_out(q)` returns (kind, value) or None; `matches(value, options)` gives the option indices equal to the value.
"""

import math
import re
import sqlite3
import time

KINDS = ("excel", "sql", "ip", "complexity")


class XlError(Exception):
    """An Excel error value (#DIV/0!, #N/A, #VALUE!, #NAME?, #REF!, #NUM!)."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


# ---- a small spreadsheet evaluator ----------------------------------------------------------------------------------

TOKEN = re.compile(r"""\s*(?:
    (?P<str>"(?:[^"]|"")*")
  | (?P<range>\$?[A-Z]{1,3}\$?\d+:\$?[A-Z]{1,3}\$?\d+)
  | (?P<func>[A-Z][A-Z0-9.]*)\(
  | (?P<bool>TRUE|FALSE)(?![A-Z0-9(])
  | (?P<ref>\$?[A-Z]{1,3}\$?\d+)(?![A-Z0-9(])
  | (?P<num>\d+(?:\.\d+)?(?:E[+-]?\d+)?|\.\d+)
  | (?P<op><>|<=|>=|[-+*/^&=<>%(),:])
)""", re.VERBOSE | re.IGNORECASE)  # fmt: skip
REF = re.compile(r"(\$?)([A-Z]{1,3})(\$?)(\d+)")


def col_num(letters):
    n = 0
    for ch in letters.upper():
        n = n * 26 + ord(ch) - 64
    return n


def col_letters(n):
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def split_ref(ref):
    m = REF.fullmatch(ref.upper())
    if not m:
        raise ValueError(f"not a cell reference: {ref}")
    return col_num(m.group(2)), int(m.group(4))


def tokens(formula):
    s = formula.strip()
    if s.startswith("="):
        s = s[1:]
    out, pos = [], 0
    while pos < len(s):
        if s[pos:].strip() == "":
            break
        m = TOKEN.match(s, pos)
        if not m or m.end() == pos:
            raise ValueError(f"cannot read the formula at {s[pos:]!r}")
        kind = m.lastgroup
        out.append((kind, m.group(kind)))
        pos = m.end()
    return out


class Range:
    def __init__(self, rows):
        self.rows = rows  # a 2D list of values

    def flat(self):
        return [v for r in self.rows for v in r]


class Sheet:
    """Cells {"A1": value or "=formula"}; evaluate(formula) gives a number, text, bool, None (blank) or XlError."""

    def __init__(self, cells):
        self.cells = {k.upper(): v for k, v in (cells or {}).items()}
        self._busy = set()

    def value(self, ref):
        ref = ref.replace("$", "").upper()
        v = self.cells.get(ref)
        if isinstance(v, str) and v.startswith("="):
            if ref in self._busy:
                raise XlError("#REF!")
            self._busy.add(ref)
            try:
                return self.evaluate(v)
            finally:
                self._busy.discard(ref)
        return v

    def range(self, a, b):
        c1, r1 = split_ref(a.replace("$", ""))
        c2, r2 = split_ref(b.replace("$", ""))
        return Range([[self.value(f"{col_letters(c)}{r}") for c in range(min(c1, c2), max(c1, c2) + 1)]
                      for r in range(min(r1, r2), max(r1, r2) + 1)])  # fmt: skip

    def evaluate(self, formula):
        """The formula's value; an Excel error comes back as an XlError value (not raised)."""
        try:
            p = Parser(tokens(formula), self)
            v = p.expr()
            if p.i != len(p.t):
                raise ValueError(f"unexpected {p.t[p.i][1]!r} in {formula}")
            if isinstance(v, Range):
                v = v.rows[0][0]
            return v
        except XlError as e:
            return e


class Parser:
    def __init__(self, toks, sheet):
        self.t, self.i, self.sheet = toks, 0, sheet

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def eat(self, val=None):
        k, v = self.peek()
        if val is not None and (v is None or v.upper() != val):
            raise ValueError(f"expected {val}, got {v}")
        self.i += 1
        return k, v

    # Excel precedence (low to high): comparisons, &, + -, * /, ^, unary minus, %
    def expr(self):
        a = self.concat()
        while self.peek()[1] in ("=", "<>", "<", ">", "<=", ">="):
            op = self.eat()[1]
            a = compare(a, self.concat(), op)
        return a

    def concat(self):
        a = self.add()
        while self.peek()[1] == "&":
            self.eat()
            a = text_of(scalar(a)) + text_of(scalar(self.add()))
        return a

    def add(self):
        a = self.mul()
        while self.peek()[1] in ("+", "-"):
            op = self.eat()[1]
            x, y = num(scalar(a)), num(scalar(self.mul()))
            a = x + y if op == "+" else x - y
        return a

    def mul(self):
        a = self.power()
        while self.peek()[1] in ("*", "/"):
            op = self.eat()[1]
            x, y = num(scalar(a)), num(scalar(self.power()))
            if op == "/" and y == 0:
                raise XlError("#DIV/0!")
            a = x * y if op == "*" else x / y
        return a

    def power(self):
        a = self.unary()
        while self.peek()[1] == "^":
            self.eat()
            a = float(num(scalar(a)) ** num(scalar(self.unary())))
        return a

    def unary(self):
        if self.peek()[1] == "-":
            self.eat()
            return -num(scalar(self.unary()))
        if self.peek()[1] == "+":
            self.eat()
            return self.unary()
        v = self.primary()
        while self.peek()[1] == "%":
            self.eat()
            v = num(scalar(v)) / 100
        return v

    def args(self):
        """The raw argument token lists of a function call (so IF and IFERROR can be lazy)."""
        out, depth, cur = [], 0, []
        while True:
            k, v = self.peek()
            if k is None:
                raise ValueError("a bracket is not closed")
            self.i += 1
            if v == "(" or k == "func":
                depth += 1
            if v == ")":
                if depth == 0:
                    out.append(cur)
                    return [] if out == [[]] else out
                depth -= 1
            if v == "," and depth == 0:
                out.append(cur)
                cur = []
                continue
            cur.append((k, v))

    def sub(self, toks):
        if not toks:
            return None
        p = Parser(toks, self.sheet)
        v = p.expr()
        if p.i != len(toks):
            raise ValueError("bad argument")
        return v

    def primary(self):
        k, v = self.eat()
        if k == "num":
            return float(v)
        if k == "str":
            return v[1:-1].replace('""', '"')
        if k == "bool":
            return v.upper() == "TRUE"
        if k == "ref":
            return self.sheet.value(v)
        if k == "range":
            a, b = v.split(":")
            return self.sheet.range(a, b)
        if v == "(":
            x = self.expr()
            self.eat(")")
            return x
        if k == "func":
            name = v.upper()
            raw = self.args()
            if name == "IF":
                cond = truth(scalar(self.sub(raw[0])))
                if cond:
                    return self.sub(raw[1])
                return self.sub(raw[2]) if len(raw) > 2 else False
            if name == "IFERROR":
                try:
                    x = self.sub(raw[0])
                    if isinstance(x, XlError):
                        raise x
                    return x
                except XlError:
                    return self.sub(raw[1])
            if name == "IFNA":
                try:
                    return self.sub(raw[0])
                except XlError as e:
                    if e.code == "#N/A":
                        return self.sub(raw[1])
                    raise
            vals = [self.sub(a) for a in raw]
            fn = FUNCS.get(name)
            if not fn:
                raise XlError("#NAME?")
            return fn(*vals)
        raise ValueError(f"unexpected {v!r}")


def scalar(v):
    if isinstance(v, Range):
        return v.rows[0][0]
    if isinstance(v, XlError):
        raise v
    return v


def num(v):
    if isinstance(v, XlError):
        raise v
    if v is None:
        return 0.0
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip())
    except ValueError:
        raise XlError("#VALUE!") from None


def truth(v):
    if isinstance(v, str):
        if v.upper() in ("TRUE", "FALSE"):
            return v.upper() == "TRUE"
        raise XlError("#VALUE!")
    return bool(num(v))


def text_of(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float):
        return show_num(v)
    return str(v)


def show_num(x):
    x = round(x, 10)
    return str(int(x)) if x == int(x) else repr(x)


def compare(a, b, op):
    a, b = scalar(a), scalar(b)
    if a is None:
        a = "" if isinstance(b, str) else 0.0
    if b is None:
        b = "" if isinstance(a, str) else 0.0

    def rank(v):  # Excel orders numbers < text < logical values; text compares without case
        if isinstance(v, bool):
            return (2, v)
        if isinstance(v, str):
            return (1, v.lower())
        return (0, float(v))

    x, y = rank(a), rank(b)
    return {"=": x == y, "<>": x != y, "<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]


def values(args, *, numbers_only=True):
    """Numbers from a function's arguments: a range gives its numbers (text, logical values and blanks skipped), a
    value typed as an argument is turned into a number."""
    out = []
    for a in args:
        if isinstance(a, Range):
            for v in a.flat():
                if isinstance(v, XlError):
                    raise v
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    out.append(float(v))
        elif a is not None or not numbers_only:
            out.append(num(a))
    return out


def criteria(c):
    """A COUNTIF-style test: 50, ">50", "<>Pune", "Pune", "A*", "?at"."""
    if isinstance(c, (int, float)) and not isinstance(c, bool):
        return lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) == float(c)
    s = text_of(c)
    m = re.match(r"(<>|<=|>=|=|<|>)?(.*)$", s, re.S)
    op, rest = m.group(1) or "=", m.group(2)
    try:
        target = float(rest)
        is_num = True
    except ValueError:
        is_num = False
    if is_num:

        def test(v):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                return op == "<>"
            return compare(float(v), target, op)

        return test
    pat = re.compile("^" + re.escape(rest.lower()).replace(r"\*", ".*").replace(r"\?", ".") + "$", re.S)

    def ttest(v):
        txt = "" if v is None else text_of(v).lower()
        hit = bool(pat.match(txt)) if isinstance(v, str) or (v is None and rest == "") else False
        return hit if op == "=" else (not hit) if op == "<>" else (isinstance(v, str) and compare(v, rest, op))

    return ttest


def _round(x, d, how):
    x, d = num(x), int(num(d))
    f = 10.0**d
    y = abs(x) * f
    y = round(y, 9)
    if how == "half":
        r = math.floor(y + 0.5)
    elif how == "up":
        r = math.ceil(y)
    else:
        r = math.floor(y)
    return math.copysign(r / f, x) if r else 0.0


def _vlookup(v, table, col, approx=True, *, horizontal=False):
    rows = table.rows if not horizontal else [list(c) for c in zip(*table.rows, strict=False)]
    col = int(num(col))
    if col < 1 or col > len(rows[0]):
        raise XlError("#REF!")
    keys = [r[0] for r in rows]
    if approx is not None and truth(approx):
        best = None
        for k, key in enumerate(keys):
            if key is None:
                continue
            if compare(key, v, "<="):
                best = k
            else:
                break
        if best is None:
            raise XlError("#N/A")
        return rows[best][col - 1]
    for k, key in enumerate(keys):
        if key is not None and compare(key, v, "="):
            return rows[k][col - 1]
    raise XlError("#N/A")


def _match(v, rng, kind=1.0):
    vals = rng.flat()
    kind = int(num(kind))
    if kind == 0:
        wild = isinstance(v, str) and any(c in v for c in "*?")
        for k, x in enumerate(vals):
            if x is not None and (criteria(v)(x) if wild else compare(x, v, "=")):
                return float(k + 1)
        raise XlError("#N/A")
    best = None
    for k, x in enumerate(vals):
        if x is None:
            continue
        if (kind == 1 and compare(x, v, "<=")) or (kind == -1 and compare(x, v, ">=")):
            best = k
        else:
            break
    if best is None:
        raise XlError("#N/A")
    return float(best + 1)


def _index(rng, r, c=None):
    r = int(num(r))
    c = int(num(c)) if c is not None else None
    rows = rng.rows
    if c is None:
        if len(rows) == 1:
            r, c = 1, r
        else:
            c = 1
    if not (1 <= r <= len(rows) and 1 <= c <= len(rows[0])):
        raise XlError("#REF!")
    return rows[r - 1][c - 1]


def _xlookup(v, look, ret, not_found=None):
    keys, out = look.flat(), ret.flat()
    for k, key in enumerate(keys):
        if key is not None and compare(key, v, "="):
            return out[k]
    if not_found is not None:
        return not_found
    raise XlError("#N/A")


def _sumif(rng, crit, sum_rng=None):
    test = criteria(crit)
    src = rng.flat()
    tgt = (sum_rng or rng).flat()
    return sum(
        float(t)
        for s, t in zip(src, tgt, strict=False)
        if test(s) and isinstance(t, (int, float)) and not isinstance(t, bool)
    )


def _ifs_pairs(args):
    pairs = list(zip(args[0::2], args[1::2], strict=False))
    return [criteria(c) for _, c in pairs], [r.flat() for r, _ in pairs]


def _countifs(*args):
    tests, cols = _ifs_pairs(args)
    return float(sum(1 for k in range(len(cols[0])) if all(t(c[k]) for t, c in zip(tests, cols, strict=False))))


def _sumifs(sum_rng, *args):
    tests, cols = _ifs_pairs(args)
    tgt = sum_rng.flat()
    hits = [k for k in range(len(tgt)) if all(t(c[k]) for t, c in zip(tests, cols, strict=False))]
    return sum(float(tgt[k]) for k in hits if isinstance(tgt[k], (int, float)))


def _averageif(rng, crit, avg_rng=None):
    test = criteria(crit)
    src, tgt = rng.flat(), (avg_rng or rng).flat()
    picked = [
        float(t)
        for s, t in zip(src, tgt, strict=False)
        if test(s) and isinstance(t, (int, float)) and not isinstance(t, bool)
    ]
    if not picked:
        raise XlError("#DIV/0!")
    return sum(picked) / len(picked)


def _average(*a):
    v = values(a)
    if not v:
        raise XlError("#DIV/0!")
    return sum(v) / len(v)


def _mod(a, b):
    a, b = num(a), num(b)
    if b == 0:
        raise XlError("#DIV/0!")
    return a - b * math.floor(a / b)


def _find(needle, hay, start=1.0, *, case=True):
    n, h, s = text_of(needle), text_of(hay), int(num(start))
    if not case:
        n, h = n.lower(), h.lower()
    k = h.find(n, s - 1)
    if k < 0:
        raise XlError("#VALUE!")
    return float(k + 1)


def _proper(s):
    return re.sub(r"[A-Za-z]+", lambda m: m.group(0)[0].upper() + m.group(0)[1:].lower(), text_of(s))


def _nth(rng, k, largest):
    v = sorted(values([rng]), reverse=largest)
    k = int(num(k))
    if not 1 <= k <= len(v):
        raise XlError("#NUM!")
    return v[k - 1]


def _median(*a):
    v = sorted(values(a))
    if not v:
        raise XlError("#NUM!")
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def _rank(x, rng, order=0.0):
    v = values([rng])
    x = num(x)
    if x not in v:
        raise XlError("#N/A")
    return float(1 + sum(1 for y in v if (y > x if not num(order) else y < x)))


def _sumproduct(*rngs):
    cols = [r.flat() for r in rngs]
    total = 0.0
    for k in range(len(cols[0])):
        p = 1.0
        for c in cols:
            v = c[k]
            p *= float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0
        total += p
    return total


def _counta(*a):
    n = 0
    for x in a:
        n += sum(1 for v in x.flat() if v is not None and v != "") if isinstance(x, Range) else 1
    return float(n)


def _countblank(r):
    return float(sum(1 for v in r.flat() if v is None or v == ""))


def _sqrt(x):
    x = num(x)
    if x < 0:
        raise XlError("#NUM!")
    return math.sqrt(x)


FUNCS = {
    "SUM": lambda *a: sum(values(a)),
    "AVERAGE": _average,
    "MIN": lambda *a: min(values(a), default=0.0),
    "MAX": lambda *a: max(values(a), default=0.0),
    "COUNT": lambda *a: float(
        sum(
            1
            for x in a
            for v in (x.flat() if isinstance(x, Range) else [x])
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        )
    ),
    "COUNTA": _counta,
    "COUNTBLANK": _countblank,
    "COUNTIF": lambda r, c: float(sum(1 for v in r.flat() if criteria(c)(v))),
    "COUNTIFS": _countifs,
    "SUMIF": _sumif,
    "SUMIFS": _sumifs,
    "AVERAGEIF": _averageif,
    "PRODUCT": lambda *a: math.prod(values(a)),
    "SUMPRODUCT": _sumproduct,
    "AND": lambda *a: all(truth(v) for x in a for v in (x.flat() if isinstance(x, Range) else [x])),
    "OR": lambda *a: any(truth(v) for x in a for v in (x.flat() if isinstance(x, Range) else [x])),
    "NOT": lambda a: not truth(scalar(a)),
    "ROUND": lambda x, d=0.0: _round(scalar(x), d, "half"),
    "ROUNDUP": lambda x, d=0.0: _round(scalar(x), d, "up"),
    "ROUNDDOWN": lambda x, d=0.0: _round(scalar(x), d, "down"),
    "INT": lambda x: float(math.floor(num(scalar(x)))),
    "TRUNC": lambda x, d=0.0: _round(scalar(x), d, "down"),
    "MOD": lambda a, b: _mod(scalar(a), scalar(b)),
    "ABS": lambda x: abs(num(scalar(x))),
    "POWER": lambda a, b: float(num(scalar(a)) ** num(scalar(b))),
    "SQRT": lambda x: _sqrt(scalar(x)),
    "LARGE": lambda r, k: _nth(r, k, True),
    "SMALL": lambda r, k: _nth(r, k, False),
    "MEDIAN": _median,
    "RANK": _rank,
    "LEN": lambda s: float(len(text_of(scalar(s)))),
    "LEFT": lambda s, n=1.0: text_of(scalar(s))[: int(num(n))],
    "RIGHT": lambda s, n=1.0: text_of(scalar(s))[len(text_of(scalar(s))) - int(num(n)) :] if int(num(n)) else "",
    "MID": lambda s, a, n: text_of(scalar(s))[int(num(a)) - 1 : int(num(a)) - 1 + int(num(n))],
    "UPPER": lambda s: text_of(scalar(s)).upper(),
    "LOWER": lambda s: text_of(scalar(s)).lower(),
    "PROPER": lambda s: _proper(scalar(s)),
    "TRIM": lambda s: re.sub(" +", " ", text_of(scalar(s)).strip()),
    "CONCATENATE": lambda *a: "".join(text_of(scalar(x)) for x in a),
    "CONCAT": lambda *a: "".join(text_of(v) for x in a for v in (x.flat() if isinstance(x, Range) else [x])),
    "FIND": lambda n, h, s=1.0: _find(scalar(n), scalar(h), s),
    "SEARCH": lambda n, h, s=1.0: _find(scalar(n), scalar(h), s, case=False),
    "SUBSTITUTE": lambda s, old, new: text_of(scalar(s)).replace(text_of(scalar(old)), text_of(scalar(new))),
    "REPT": lambda s, n: text_of(scalar(s)) * int(num(n)),
    "EXACT": lambda a, b: text_of(scalar(a)) == text_of(scalar(b)),
    "VALUE": lambda s: num(scalar(s)),
    "ISBLANK": lambda v: scalar(v) is None,
    "ISNUMBER": lambda v: isinstance(scalar(v), float) and not isinstance(scalar(v), bool),
    "ISTEXT": lambda v: isinstance(scalar(v), str),
    "VLOOKUP": lambda v, t, c, a=True: _vlookup(scalar(v), t, c, a),
    "HLOOKUP": lambda v, t, c, a=True: _vlookup(scalar(v), t, c, a, horizontal=True),
    "MATCH": lambda v, r, k=1.0: _match(scalar(v), r, k),
    "INDEX": _index,
    "XLOOKUP": lambda v, look, ret, nf=None: _xlookup(scalar(v), look, ret, nf),
}


def shift_formula(formula, from_cell, to_cell):
    """The formula in from_cell as it reads after copying it to to_cell: relative parts move, $ parts stay."""
    c1, r1 = split_ref(from_cell)
    c2, r2 = split_ref(to_cell)
    dc, dr = c2 - c1, r2 - r1
    out, pos = [], 0
    for m in re.finditer(r'"(?:[^"]|"")*"|(\$?)([A-Z]{1,3})(\$?)(\d+)(?![A-Z0-9(])', formula):
        out.append(formula[pos : m.start()])
        if m.group(0).startswith('"'):
            out.append(m.group(0))
        else:
            dcol, col, drow, row = m.groups()
            c = col_num(col) + (0 if dcol else dc)
            r = int(row) + (0 if drow else dr)
            if c < 1 or r < 1:
                raise ValueError(f"{formula} copied to {to_cell} goes off the sheet")
            out.append(f"{dcol}{col_letters(c)}{drow}{r}")
        pos = m.end()
    out.append(formula[pos:])
    return "".join(out)


def excel_value(spec):
    if "copy" in spec:
        f, a, b = spec["copy"]
        return shift_formula(f, a, b)
    v = Sheet(spec.get("cells")).evaluate(spec["formula"])
    if v is None:
        return 0.0  # a formula that ends on a blank cell shows 0
    return v.code if isinstance(v, XlError) else v


def cross_check_excel(spec, got):
    """When the `formulas` package is installed, works the formula out with it too.
    -> "skipped" (not installed, or it cannot read the formula), "same", or a description of the difference."""
    if "copy" in spec:
        return "skipped"
    try:
        import formulas  # noqa: PLC0415  (optional; CI does not install it)
        import numpy as np  # noqa: PLC0415
        import schedula  # noqa: PLC0415
    except ImportError:
        return "skipped"
    cells = {k.upper(): v for k, v in (spec.get("cells") or {}).items()}

    def val(ref):
        ref = ref.split("!")[-1].replace("$", "").upper()
        if ":" in ref:
            (c1, r1), (c2, r2) = (split_ref(x) for x in ref.split(":"))
            return np.array([[val(f"{col_letters(c)}{r}") for c in range(c1, c2 + 1)] for r in range(r1, r2 + 1)],
                            dtype=object)  # fmt: skip
        v = cells.get(ref)
        if isinstance(v, str) and v.startswith("="):
            f = formulas.Parser().ast(v)[1].compile()
            return f(*[val(i) for i in f.inputs])
        return schedula.EMPTY if v is None else v

    try:
        func = formulas.Parser().ast(spec["formula"])[1].compile()
        res = func(*[val(i) for i in func.inputs])
        if isinstance(res, np.ndarray):
            res = res.ravel()[0]
        theirs = str(res)
    except Exception:  # noqa: BLE001  (a function it does not know)
        return "skipped"
    mine = "TRUE" if got is True else "FALSE" if got is False else got
    if isinstance(mine, float):
        try:
            return "same" if abs(float(theirs) - mine) < 1e-9 else f"formulas gives {theirs}, ours {mine}"
        except ValueError:
            return f"formulas gives {theirs}, ours {mine}"
    return "same" if theirs.strip().upper() == str(mine).strip().upper() else f"formulas gives {theirs}, ours {mine}"


# ---- SQL ------------------------------------------------------------------------------------------------------------


def sql_value(spec):
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(spec["setup"])
        rows = con.execute(spec["query"]).fetchall()
    finally:
        con.close()
    if spec.get("rows"):
        return len(rows)
    cell = lambda v: "NULL" if v is None else show_num(float(v)) if isinstance(v, float) else str(v)  # noqa: E731
    if len(rows) == 1 and len(rows[0]) == 1:
        v = rows[0][0]
        return "NULL" if v is None else v
    if rows and len(rows[0]) == 1:
        return ", ".join(cell(r[0]) for r in rows)
    return "; ".join(", ".join(cell(v) for v in r) for r in rows)


def sql_table(name, columns, rows):
    """'CREATE TABLE ...; INSERT ...;' for a small table, and the same table as the text a learner reads."""

    def lit(v):
        if v is None:
            return "NULL"
        if isinstance(v, str):
            return "'" + v.replace("'", "''") + "'"
        return str(v)

    setup = f"CREATE TABLE {name} ({', '.join(columns)});\n"
    setup += "".join(f"INSERT INTO {name} VALUES ({', '.join(lit(v) for v in r)});\n" for r in rows)
    shown = f"{name} ({', '.join(c.split()[0] for c in columns)})\n"
    shown += "\n".join("  " + ", ".join("NULL" if v is None else str(v) for v in r) for r in rows)
    return setup, shown


# ---- complexity -----------------------------------------------------------------------------------------------------

CLASSES = {  # log2 of each growth function
    "O(1)": lambda n: 0.0,
    "O(log n)": lambda n: math.log2(math.log2(n)),
    "O(√n)": lambda n: math.log2(n) / 2,
    "O(n)": lambda n: math.log2(n),
    "O(n log n)": lambda n: math.log2(n) + math.log2(math.log2(n)),
    "O(n^2)": lambda n: 2 * math.log2(n),
    "O(n^3)": lambda n: 3 * math.log2(n),
    "O(2^n)": lambda n: float(n),
}
LIMIT = 300_000  # units of work per run


def complexity_value(spec):
    """Runs f(n) for n = 4, 8, 16, ... (and n = 2, 3, 4, ... for exponential code) while it stays under LIMIT units of
    work, then finds the one class the counts fit: count / g(n) nearly constant over the larger half of the runs."""
    ns_ = {}
    exec(compile(spec["python"], "<complexity>", "exec"), ns_)  # noqa: S102  (our own source files)
    f = ns_["f"]
    counter = [0]

    def work():
        counter[0] += 1
        if counter[0] > LIMIT * 4:
            raise RuntimeError("too much work")

    f.__globals__["work"] = work
    points = []
    started = time.time()
    sizes = [2**k for k in range(2, 22)]
    linear = list(range(3, 40))
    for seq in (sizes, linear):
        points = []
        for n in seq:
            counter[0] = 0
            try:
                f(n)
            except RuntimeError:
                break
            points.append((n, counter[0]))
            if counter[0] > LIMIT or time.time() - started > 20:
                break
        if len(points) >= 8 or seq is linear:
            break
    if len(points) < 6:
        raise ValueError(f"complexity: too few runs ({len(points)})")
    tail = points[len(points) // 2 :]
    spread = {}
    for name, g in CLASSES.items():
        if min(c for _, c in tail) <= 0:
            spread[name] = math.inf
            continue
        r = [math.log2(c) - g(n) for n, c in tail]
        spread[name] = 2 ** min(max(r) - min(r), 60)
    best = min(spread, key=spread.get)
    others = sorted(v for k, v in spread.items() if k != best)
    if spread[best] > 1.25 or others[0] < 1.4:
        raise ValueError(f"complexity is not clear-cut: {sorted(spread.items(), key=lambda x: x[1])[:3]}")
    return best


def norm_big_o(s):
    s = str(s).replace(" ", "").replace("²", "^2").replace("³", "^3").replace("sqrt(n)", "√n").replace("logn", "log n")
    return s.replace("log n", "logn").lower()


# ---- the shared part ------------------------------------------------------------------------------------------------


def work_out(q):
    """(kind, the worked-out answer) for a question with a computable key, else None."""
    present = [k for k in KINDS if k in q]
    if len(present) > 1:
        raise ValueError(f"a question has one check, got {present}")
    if not present:
        return None
    kind = present[0]
    spec = q[kind]
    if kind == "excel":
        return kind, excel_value(spec)
    if kind == "sql":
        return kind, sql_value(spec)
    if kind == "ip":
        fns = spec if isinstance(spec, (list, tuple)) else [spec]
        got = [fn() for fn in fns]
        if len(set(map(str, got))) != 1:
            raise ValueError(f"the ipaddress checks disagree: {got}")
        return kind, got[0]
    return kind, complexity_value(spec)


def same_value(v, option, kind):
    o = str(option).strip()
    if kind == "complexity":
        return norm_big_o(v) == norm_big_o(o)
    if isinstance(v, bool):
        return o.upper() == ("TRUE" if v else "FALSE")
    if isinstance(v, (int, float)):
        t = re.sub(r"(?<=\d),(?=\d)", "", o)
        t = re.sub(r"^₹\s*", "", t)
        try:
            return abs(float(t) - float(v)) < 1e-9
        except ValueError:
            return False
    if v is None:
        return o == "" or o.lower() in ("0", "blank")
    return " ".join(str(v).split()) == " ".join(o.split())


def matches(kind, v, options):
    return [k for k, o in enumerate(options) if same_value(v, o, kind)]
