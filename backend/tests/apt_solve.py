"""The Aptitude course's answers worked out again in Python (part 2: the generic verifier).

Every question of content/aptitudecourse/lessons stores a `solve` spec; the browser tests work it out with
frontend/src/lib/aptitudecourse/solve.js and test_aptitudecourse.py works the same spec out here, a second time, with
Python's own parser and fractions, so a mistake in either verifier shows. Kinds (WRITING.md lists them):
expr, each, arrange, count, fig, edit, fill, order, key, and the bank-style compare, sum and coefficient of 3.2
(test_aptitudecourse.py solves those). An expression is Python syntax cut down: numbers, names, + - * / // % **,
comparisons, and / or / not, and the functions in FUNCS; nothing else parses.
"""

import ast
import itertools
import math
import operator
import re
from fractions import Fraction
from typing import Any

Num = Fraction | float

# ---------- the expression language ----------


def _iroot(n: int, k: int) -> int | None:
    """The exact whole k-th root of n, or None."""
    if n < 0:
        if k % 2 == 0:
            return None
        r = _iroot(-n, k)
        return None if r is None else -r
    if n < 2:
        return n
    x = 1 << ((n.bit_length() + k - 1) // k)
    while True:
        y = ((k - 1) * x + n // x ** (k - 1)) // k
        if y >= x:
            break
        x = y
    return x if x**k == n else None


def _root(x: Fraction, k: int) -> Fraction | None:
    n, d = _iroot(x.numerator, k), _iroot(x.denominator, k)
    return None if n is None or d is None else Fraction(n, d)


def _pow(a: Num, b: Num) -> Num:
    if isinstance(a, Fraction) and isinstance(b, Fraction):
        if b.denominator == 1:
            if abs(b.numerator) > 4000:
                raise ValueError("power too big")
            return a**b.numerator
        r = _root(a, b.denominator)
        if r is not None:
            return r**b.numerator
    return float(a) ** float(b)


def _int(x: Num, f: str) -> int:
    if isinstance(x, Fraction) and x.denominator == 1:
        return x.numerator
    if isinstance(x, float) and x.is_integer():
        return int(x)
    raise ValueError(f"{f} takes whole numbers")


def _rnd(x: Num, places: Num = Fraction(0)) -> Num:
    p = _int(places, "rnd")
    s = Fraction(10) ** p
    y = Fraction(x) * s if isinstance(x, Fraction) else x * float(s)
    sign = -1 if y < 0 else 1
    m = math.floor(abs(y) + Fraction(1, 2)) if isinstance(y, Fraction) else math.floor(abs(y) + 0.5)
    return Fraction(sign * m) / s if isinstance(x, Fraction) else sign * m / float(s)


def _log(x: Num, base: Num) -> Num:
    if isinstance(x, Fraction) and isinstance(base, Fraction):
        for e in range(-64, 65):
            if base**e == x:
                return Fraction(e)
    return math.log(float(x)) / math.log(float(base))


def _sqrt(x: Num) -> Num:
    if isinstance(x, Fraction):
        r = _root(x, 2)
        if r is not None:
            return r
    if x < 0:
        raise ValueError("sqrt of a negative")
    return math.sqrt(float(x))


def _cbrt(x: Num) -> Num:
    if isinstance(x, Fraction):
        r = _root(x, 3)
        if r is not None:
            return r
    return math.copysign(abs(float(x)) ** (1 / 3), float(x))


def _ncr(n: Num, r: Num) -> Fraction:
    a, b = _int(n, "nCr"), _int(r, "nCr")
    return Fraction(math.comb(a, b) if 0 <= b <= a else 0)


def _npr(n: Num, r: Num) -> Fraction:
    a, b = _int(n, "nPr"), _int(r, "nPr")
    return Fraction(math.perm(a, b) if 0 <= b <= a else 0)


FUNCS = {
    "sqrt": _sqrt,
    "cbrt": _cbrt,
    "abs": abs,
    "floor": lambda x: Fraction(math.floor(x)),
    "ceil": lambda x: Fraction(math.ceil(x)),
    "rnd": _rnd,
    "min": min,
    "max": max,
    "gcd": lambda *xs: Fraction(math.gcd(*[_int(x, "gcd") for x in xs])),
    "lcm": lambda *xs: Fraction(math.lcm(*[_int(x, "lcm") for x in xs])),
    "fact": lambda x: Fraction(math.factorial(_int(x, "fact"))),
    "nCr": _ncr,
    "nPr": _npr,
    "log": _log,
}
_BIN = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: lambda a, b: Fraction(math.floor(a / b)),
    ast.Mod: lambda a, b: a - b * math.floor(a / b),
    ast.Pow: _pow,
}
_CMP = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def _num(text: str) -> Fraction:
    return Fraction(text)


def evaluate(src: str, names: dict[str, Num] | None = None, funcs: dict | None = None) -> Num:
    """Work out an expression exactly (Fraction), or as a float once a root or power is not exact."""
    names = names or {}
    funcs = {**FUNCS, **(funcs or {})}
    tree = ast.parse(str(src).strip(), mode="eval").body

    def ev(n: ast.AST) -> Num:
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            # the source text of the number, so 0.1 is exactly 1/10
            return _num(ast.get_source_segment(str(src).strip(), n) or repr(n.value))
        if isinstance(n, ast.Name):
            if n.id not in names:
                raise ValueError(f"unknown name {n.id}")
            v = names[n.id]
            return Fraction(v) if isinstance(v, int) else v
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.UAdd):
            return ev(n.operand)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return Fraction(int(not ev(n.operand)))
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Div | ast.FloorDiv | ast.Mod) and b == 0:
                raise ValueError("division by zero")
            if isinstance(a, float) or isinstance(b, float):
                a, b = (float(a), float(b)) if not isinstance(n.op, ast.Pow) else (a, b)
            return _BIN[type(n.op)](a, b)
        if isinstance(n, ast.BoolOp):
            vals = [bool(ev(v)) for v in n.values]
            return Fraction(int(all(vals) if isinstance(n.op, ast.And) else any(vals)))
        if isinstance(n, ast.Compare) and all(type(o) in _CMP for o in n.ops):
            left = ev(n.left)
            for op, right_node in zip(n.ops, n.comparators, strict=True):
                right = ev(right_node)
                if not _CMP[type(op)](left, right):
                    return Fraction(0)
                left = right
            return Fraction(1)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords and n.func.id in funcs:
            return funcs[n.func.id](*[ev(a) for a in n.args])
        raise ValueError(f"not allowed in a solve expression: {ast.dump(n)[:40]}")

    return ev(tree)


def with_vars(spec: dict, funcs: dict | None = None) -> tuple[Num | None, dict[str, Num]]:
    names: dict[str, Num] = {}
    for k, e in (spec.get("vars") or {}).items():
        names[k] = evaluate(e, names, funcs)
    return (evaluate(spec["expr"], names, funcs) if "expr" in spec else None), names


def same(a: Num, b: Num) -> bool:
    if isinstance(a, Fraction) and isinstance(b, Fraction):
        return a == b
    return abs(float(a) - float(b)) <= 1e-9 * max(1, abs(float(a)), abs(float(b)))


# ---------- options as numbers ----------

_OPT = re.compile(
    r"^(-?\d+(?:\.\d+)?)(?:\s+(\d+)/(\d+)|/(\d+(?:\.\d+)?))?\s*(?:√\s*(\d+(?:\.\d+)?))?\s*(%|[A-Za-z][A-Za-z ./²³]*)?$"
)


def option_value(text: str) -> Num | None:
    t = re.sub(r"^(₹|Rs\.?)\s*", "", str(text).strip())
    t = re.sub(r"(\d),(?=\d)", r"\1", t)
    if t.startswith("√"):
        t = "1" + t
    m = _OPT.match(t)
    if not m:
        return None
    v: Num = Fraction(m.group(1))
    if m.group(2):
        v = v + Fraction(int(m.group(2)), int(m.group(3)))
    elif m.group(4):
        v = v / Fraction(m.group(4))
    if m.group(5):
        v = v * _sqrt(Fraction(m.group(5)))
    return v


def option_for(options: list[str], value: Num) -> int:
    vals = [option_value(o) for o in options]
    hits = [k for k, v in enumerate(vals) if v is not None and same(v, value)]
    if len(hits) != 1:
        raise ValueError(f"{len(hits)} options are {value}")
    return hits[0]


def _pick(vals: list[Num], want: str) -> int:
    if want in ("max", "min"):
        best = (max if want == "max" else min)(vals)
        hits = [k for k, v in enumerate(vals) if same(v, best)]
    elif want in ("true", "false"):
        hits = [k for k, v in enumerate(vals) if bool(v) == (want == "true")]
    else:
        raise ValueError("want: max, min, true or false")
    if len(hits) != 1:
        raise ValueError(f"{len(hits)} options are the {want}")
    return hits[0]


def data_funcs(q: dict) -> dict:
    vis = q.get("visuals") or []
    table = next((v["table"] for v in vis if "table" in v), None)
    chart = next((v["chart"] for v in vis if "chart" in v), None)

    def cell(r: Num, c: Num) -> Fraction:
        x = table["rows"][int(r)][int(c)]  # type: ignore[index]
        assert isinstance(x, int | float) and not isinstance(x, bool), (r, c)
        return Fraction(str(x))

    def pt(s: Num, k: Num) -> Fraction:
        return Fraction(str(chart["series"][int(s)]["values"][int(k)]))  # type: ignore[index]

    return {"cell": cell, "pt": pt}


# ---------- arrange ----------


def arrangements(spec: dict) -> tuple[list[dict[str, Fraction]], dict]:
    sets = list(spec["sets"].values())
    slots = spec.get("slots") or len(sets[0])
    circle = bool(spec.get("circle"))
    funcs = {
        "cw": lambda a, b: Fraction((int(b) - int(a)) % slots),
        "near": lambda a, b: Fraction(int(abs(a - b) == 1 or (circle and abs(a - b) == slots - 1))),
    }
    out: dict[tuple, dict[str, Fraction]] = {}
    for combo in itertools.product(*[itertools.permutations(range(1, slots + 1), len(s)) for s in sets]):
        env = {
            name: Fraction(p) for s, places in zip(sets, combo, strict=True) for name, p in zip(s, places, strict=True)
        }
        if all(evaluate(r, env, funcs) for r in spec.get("rules") or []):
            out[tuple(sorted(env.items()))] = env
    return list(out.values()), funcs


# ---------- figures ----------


def _mul(m: list[float], n: list[float]) -> list[float]:
    return [
        m[0] * n[0] + m[2] * n[1],
        m[1] * n[0] + m[3] * n[1],
        m[0] * n[2] + m[2] * n[3],
        m[1] * n[2] + m[3] * n[3],
        m[0] * n[4] + m[2] * n[5] + m[4],
        m[1] * n[4] + m[3] * n[5] + m[5],
    ]


def _about(c: list[float], m: list[float]) -> list[float]:
    return _mul([1, 0, 0, 1, c[0], c[1]], _mul(m, [1, 0, 0, 1, -c[0], -c[1]]))


def matrix_of(t: dict | None, w: float, h: float) -> list[float]:
    m = [1.0, 0, 0, 1, 0, 0]
    if not t:
        return m
    c = t.get("about") or [w / 2, h / 2]
    if t.get("flip") == "lr":
        m = _mul(_about(c, [-1, 0, 0, 1, 0, 0]), m)
    if t.get("flip") == "tb":
        m = _mul(_about(c, [1, 0, 0, -1, 0, 0]), m)
    if t.get("turn"):
        a = math.radians(t["turn"])
        rot = [round(v, 9) for v in (math.cos(a), math.sin(a), -math.sin(a), math.cos(a))]
        m = _mul(_about(c, [*rot, 0, 0]), m)
    if t.get("scale"):
        m = _mul(_about(c, [t["scale"], 0, 0, t["scale"], 0, 0]), m)
    if t.get("move"):
        m = _mul([1, 0, 0, 1, *t["move"]], m)
    return m


def _ap(m: list[float], x: float, y: float) -> tuple[float, float]:
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def _r(x: float) -> float:
    return math.floor(x * 100 + 0.5) / 100 + 0.0


def fig_key(fig: dict, extra: dict | None = None) -> list[str]:
    """A figure as sorted shape keys (the same picture gives the same keys), like fig.js figKey."""
    w, h = fig.get("w", 100), fig.get("h", 100)
    keys: list[str] = []

    def p(pt: tuple[float, float]) -> str:
        return f"{_r(pt[0])},{_r(pt[1])}"

    def style(it: dict) -> str:
        st = {k: it[k] for k in ("fill", "dash", "bold", "arrow", "size", "hand") if k in it}
        if st.get("fill") == "none":
            del st["fill"]
        return ";".join(f"{k}={v}" for k, v in sorted(st.items()))

    def path(pts: list, it: dict) -> str:
        f = " ".join(p(x) for x in pts)
        return f if it.get("arrow") or it.get("hand") else min(f, " ".join(p(x) for x in reversed(pts)))

    def walk(items: list[dict], m: list[float]) -> None:
        for it in items:
            mm = _mul(m, matrix_of(it["t"], w, h)) if it.get("t") else m
            scale = math.sqrt(abs(mm[0] * mm[3] - mm[1] * mm[2]))
            pairs = lambda a: [(a[k], a[k + 1]) for k in range(0, len(a) - 1, 2)]  # noqa: E731
            if "g" in it:
                walk(it["g"], mm)
                continue
            if "text" in it:
                g = f"text {it['text']} {p(_ap(mm, *it['at']))} {','.join(str(_r(v)) for v in mm[:4])}"
            elif "line" in it or "path" in it:
                g = "path " + path([_ap(mm, *q) for q in pairs(it.get("line") or it.get("path"))], it)
            elif "poly" in it or "rect" in it:
                if "rect" in it:
                    x, y, rw, rh = it["rect"]
                    pts = [(x, y), (x + rw, y), (x + rw, y + rh), (x, y + rh)]
                else:
                    pts = pairs(it["poly"])
                ps = [p(_ap(mm, *q)) for q in pts]
                rots = [" ".join(s[k:] + s[:k]) for s in (ps, ps[::-1]) for k in range(len(s))]
                g = "poly " + min(rots)
            elif "circle" in it:
                g = f"circle {p(_ap(mm, it['circle'][0], it['circle'][1]))} {_r(it['circle'][2] * scale)}"
            elif "dot" in it:
                g = f"dot {p(_ap(mm, *it['dot']))}"
            elif "arc" in it:
                cx, cy, r, a1, a2 = it["arc"]
                while a2 <= a1:
                    a2 += 360

                def at(deg: float, cx=cx, cy=cy, r=r, mm=mm) -> tuple[float, float]:
                    return _ap(mm, cx + r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg)))

                ends = [p(at(a1)), p(at(a2))]
                ends_key = min(" ".join(ends), " ".join(ends[::-1]))
                g = f"arc {p(_ap(mm, cx, cy))} {_r(r * scale)} {ends_key} {p(at((a1 + a2) / 2))}"
            elif "clock" in it:
                cx, cy, r = it["clock"]
                hh, mi = (int(x) for x in it["time"].split(":"))
                parts: list[dict] = [{"circle": [cx, cy, r], "fill": it.get("fill", "white")}]
                for k in range(12):
                    a = math.radians(k * 30)
                    inner = 0.8 if k % 3 == 0 else 0.88
                    seg = [
                        cx + inner * r * math.sin(a),
                        cy - inner * r * math.cos(a),
                        cx + r * math.sin(a),
                        cy - r * math.cos(a),
                    ]
                    parts.append({"line": seg, **({"bold": True} if k % 3 == 0 else {})})
                for deg, ln, extra_style in (
                    (((hh % 12) * 30 + mi / 2) % 360, 0.5, {"bold": True, "hand": "hour"}),
                    (mi * 6, 0.78, {"hand": "minute"}),
                ):
                    a = math.radians(deg - 90)
                    parts.append(
                        {"line": [cx, cy, cx + ln * r * math.cos(a), cy + ln * r * math.sin(a)], **extra_style}
                    )
                parts.append({"dot": [cx, cy]})
                walk(parts, mm)
                continue
            else:
                raise ValueError(f"unknown shape {it}")
            st = style(it)
            keys.append(f"{g} [{st}]" if st else g)

    top = matrix_of(fig.get("t"), w, h)
    if extra:
        top = _mul(matrix_of(extra, w, h), top)
    walk(fig["items"], top)
    return sorted(keys)


def _segments(fig: dict) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    raw = []
    flat: list[list[tuple[float, float]]] = []
    closed: list[bool] = []

    def walk(items: list[dict], m: list[float]) -> None:
        w, h = fig.get("w", 100), fig.get("h", 100)
        for it in items:
            mm = _mul(m, matrix_of(it["t"], w, h)) if it.get("t") else m
            pr = lambda a, mm=mm: [_ap(mm, a[k], a[k + 1]) for k in range(0, len(a) - 1, 2)]  # noqa: E731
            if "g" in it:
                walk(it["g"], mm)
            elif "line" in it or "path" in it:
                flat.append(pr(it.get("line") or it.get("path")))
                closed.append(False)
            elif "poly" in it:
                flat.append(pr(it["poly"]))
                closed.append(True)
            elif "rect" in it:
                x, y, rw, rh = it["rect"]
                flat.append(pr([x, y, x + rw, y, x + rw, y + rh, x, y + rh]))
                closed.append(True)

    walk(fig["items"], matrix_of(fig.get("t"), fig.get("w", 100), fig.get("h", 100)))
    for pts, c in zip(flat, closed, strict=True):
        n = len(pts)
        for k in range(n if c else n - 1):
            raw.append((pts[k], pts[(k + 1) % n]))
    return raw


def _cross(o, a, b) -> float:  # noqa: ANN001
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def count_shapes(fig: dict, shape: str) -> int:
    """Triangles, rectangles or squares made by a figure's straight lines (fig.js countShapes, worked again)."""
    segs = [s for s in _segments(fig) if math.dist(*s) > 1e-6]

    def on(pt, s) -> bool:  # noqa: ANN001
        p, q = s
        ln = math.dist(p, q)
        if abs(_cross(p, q, pt)) > 1e-4 * ln:
            return False
        d = (pt[0] - p[0]) * (q[0] - p[0]) + (pt[1] - p[1]) * (q[1] - p[1])
        return -1e-4 * ln <= d <= ln * ln + 1e-4 * ln

    # pieces of one line that overlap or touch count as one piece
    merged: list = []
    for s in segs:
        merged.append(s)
    changed = True
    while changed:
        changed = False
        for i, j in itertools.combinations(range(len(merged)), 2):
            a, b = merged[i], merged[j]
            if all(abs(_cross(a[0], a[1], x)) < 1e-4 * math.dist(*a) for x in b) and (
                on(b[0], a) or on(b[1], a) or on(a[0], b) or on(a[1], b)
            ):
                pts = [*a, *b]
                far = max(itertools.combinations(pts, 2), key=lambda pq: math.dist(*pq))
                merged[i] = far
                del merged[j]
                changed = True
                break
    pts: list = []

    def add(pt) -> None:  # noqa: ANN001
        if not any(math.dist(pt, x) < 1e-4 for x in pts):
            pts.append(pt)

    for p, q in merged:
        add(p)
        add(q)
    for (p, q), (r, s) in itertools.combinations(merged, 2):
        d = (q[0] - p[0]) * (s[1] - r[1]) - (q[1] - p[1]) * (s[0] - r[0])
        if abs(d) < 1e-6:
            continue
        t = ((r[0] - p[0]) * (s[1] - r[1]) - (r[1] - p[1]) * (s[0] - r[0])) / d
        m = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
        if on(m, (p, q)) and on(m, (r, s)):
            add(m)

    def joined(a, b) -> bool:  # noqa: ANN001
        return any(on(a, s) and on(b, s) for s in merged)

    if shape == "triangle":
        return sum(
            1
            for a, b, c in itertools.combinations(pts, 3)
            if abs(_cross(a, b, c)) >= 1e-4 and joined(a, b) and joined(b, c) and joined(a, c)
        )
    n = 0
    for a in pts:
        for b in pts:
            if not (b[0] > a[0] + 1e-4 and b[1] > a[1] + 1e-4):
                continue
            if shape == "square" and abs((b[0] - a[0]) - (b[1] - a[1])) >= 1e-4:
                continue
            c, d = (b[0], a[1]), (a[0], b[1])
            if joined(a, c) and joined(c, b) and joined(b, d) and joined(d, a):
                n += 1
    return n


# ---------- the verifier ----------


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).strip())


def solve(spec: dict, q: dict[str, Any]) -> Any:
    """The answer a spec gives for question q: an option's index (a choice question) or a number. Raises when the spec
    does not give exactly one answer. The 3.2 kinds (compare, sum, coefficient) are solved in test_aptitudecourse.py."""
    kind = spec["kind"]
    choice = q.get("type") == "choice"
    options = q.get("options") or []

    def answer(v: Num) -> Any:
        return option_for(options, v) if choice else v

    if kind == "expr":
        return answer(with_vars(spec, data_funcs(q))[0])
    if kind == "each":
        _, names = with_vars({"vars": spec.get("vars")}, data_funcs(q))
        return _pick([evaluate(e, names, data_funcs(q)) for e in spec["of"]], spec["want"])
    if kind == "arrange":
        found, funcs = arrangements(spec)
        if not found or (len(found) > 1 and spec.get("unique", True)):
            raise ValueError(f"arrange: {len(found)} placements keep every rule")
        if "of" in spec:
            got = {_pick([evaluate(e, env, funcs) for e in spec["of"]], spec["want"]) for env in found}
            assert len(got) == 1, got
            return got.pop()
        vals = [evaluate(spec["expr"], env, funcs) for env in found]
        assert all(same(v, vals[0]) for v in vals)
        return answer(vals[0])
    figs = [v["fig"] for v in q.get("visuals") or [] if "fig" in v]
    if kind == "count":
        return answer(Fraction(count_shapes(figs[spec.get("visual", 0)], spec["shape"])))
    if kind == "fig":
        fig = figs[spec.get("visual", 0)]
        ops = spec["op"] if isinstance(spec["op"], list) else [spec["op"]]
        moved = fig
        for op in ops:
            moved = {"w": fig.get("w", 100), "h": fig.get("h", 100), "items": [{"g": moved["items"], "t": op}]}
        want = fig_key(moved)
        hits = [k for k, f in enumerate(q["optionFigs"]) if fig_key(f) == want]
        assert len(hits) == 1, hits
        return hits[0]
    if kind == "edit":
        parts, fixed = spec["parts"], spec["fixed"]
        assert [_flat(o) for o in options[: len(parts)]] == [_flat(p) for p in parts] and len(options) == len(parts) + 1
        changed = [k for k, (a, b) in enumerate(zip(parts, fixed, strict=True)) if _flat(a) != _flat(b)]
        assert len(changed) <= 1, changed
        return changed[0] if changed else len(parts)
    if kind == "fill":
        hits = []
        for k, o in enumerate(options):
            put = spec.get("orig") if spec.get("none") and _flat(o) == _flat(spec["none"]) else o
            if put is not None and _flat(spec["text"].replace("___", put, 1)) == _flat(spec["fixed"]):
                hits.append(k)
        assert len(hits) == 1, hits
        return hits[0]
    if kind == "order":
        want = re.sub(r"[^A-Z]", "", spec["fixed"])
        hits = [k for k, o in enumerate(options) if re.sub(r"[^A-Z]", "", o) == want]
        assert len(hits) == 1, hits
        return hits[0]
    if kind == "key":
        assert str(spec.get("why") or "").strip(), "key: why"
        hits = [k for k, o in enumerate(options) if _flat(o) == _flat(spec["answer"])]
        assert len(hits) == 1, hits
        return hits[0]
    raise ValueError(f"unknown kind {kind}")
