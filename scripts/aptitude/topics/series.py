"""Number and letter series: 40 easy, 40 medium, 20 hard.

Every question's solve() brute-forces a library of simple rules (equal gaps, gaps in a pattern, ratios, x k + c,
growing multipliers, added squares / cubes / primes, Fibonacci-type, products, powers, primes, factorials,
alternating operations, two interleaved series; letters by their places with wrap-round after Z; each letter or
number inside a term fitted on its own) against the terms shown. It returns every option that some fitting rule
gives for the "?" (or, for "which term is wrong", every term that some rule fits once that term is replaced).
The builder requires that to be exactly the answer, so no second simple rule can also give another option.
"""

# ---------------------------------------------------------------------------------------------------------------
# The rule library used by every solve(): it brute-forces many simple rules against the shown terms.
# A term is a number, or a string of letters / digits ("J", "AZ", "B3"); each letter or number is a component and
# each component is fitted separately (letters as their places 1..26, wrapping round after Z).
# ---------------------------------------------------------------------------------------------------------------

import re
from fractions import Fraction as F
from itertools import product

PRIMES = [p for p in range(2, 2000) if all(p % d for d in range(2, int(p ** 0.5) + 1))]
GRID_K = sorted({F(p, q) for p in range(-12, 13) for q in (1, 2, 3, 4) if p} | {F(1, 5), F(1, 6), F(-1, 5)})
MULS = [k for k in range(-6, 13) if k]


def _close(seq, known):
    return all(seq.get(i) == v for i, v in known.items())


def _closed(fn, known, n, params):
    """A closed-form rule x(i) = fn(i): every known term must match. -> full sequence or None."""
    if len(known) < params + 2:
        return None
    try:
        seq = {i: fn(i) for i in range(n)}
    except (ZeroDivisionError, IndexError, ValueError, OverflowError):
        return None
    return seq if _close(seq, known) else None


def _propagate(known, n, fwd, back, order=1):
    """Fills a sequence from a step rule. fwd(i, prev...) gives x(i+order); back(i, ...) gives x(i). None if stuck."""
    seq = dict(known)
    changed = True
    while changed:
        changed = False
        for i in range(n - order):
            idx = list(range(i, i + order + 1))
            have = [j in seq for j in idx]
            try:
                if all(have[:-1]) and not have[-1]:
                    seq[idx[-1]] = fwd(i, *[seq[j] for j in idx[:-1]])
                    changed = True
                elif all(have[1:]) and not have[0] and back is not None:
                    v = back(i, *[seq[j] for j in idx[1:]])
                    if v is None:
                        return None
                    seq[i] = v
                    changed = True
            except (ZeroDivisionError, OverflowError):
                return None
    if len(seq) < n:
        return None
    for i in range(n - order):
        try:
            if fwd(i, *[seq[j] for j in range(i, i + order)]) != seq[i + order]:
                return None
        except (ZeroDivisionError, OverflowError):
            return None
    return seq


def _lagrange(points):
    def fn(x):
        tot = F(0)
        for j, (xj, yj) in enumerate(points):
            t = F(yj)
            for m, (xm, _) in enumerate(points):
                if m != j:
                    t *= F(x - xm, xj - xm)
            tot += t
        return tot
    return fn


def fits(known, n):
    """Yields (rule name, full sequence) for every library rule that matches all the known terms."""
    ks = sorted(known)
    nk = len(ks)
    # polynomials of degree 0..3 (constant, equal differences, differences in AP, third differences equal)
    for deg in range(4):
        if nk >= deg + 3:
            s = _closed(_lagrange([(i, known[i]) for i in ks[: deg + 1]]), known, n, deg + 1)
            if s:
                yield f"poly{deg}", s
    # geometric a * r^i
    a0 = ks[0]
    for r in GRID_K:
        if r == 1:
            continue
        a = F(known[a0]) / r ** a0
        s = _closed(lambda i, a=a, r=r: a * r ** i, known, n, 2)
        if s:
            yield f"geom r={r}", s
    # x(i+1) = k x(i) + c, and x(i+1) = k x(i) + c (-1)^i, and x(i+1) = k x(i) + c + d i
    cons = [i for i in ks if i + 1 in known]
    if cons and nk >= 5:
        for k in GRID_K:
            i0 = cons[0]
            c = known[i0 + 1] - k * known[i0]
            s = _propagate(known, n, lambda i, x, k=k, c=c: k * x + c, lambda i, y, k=k, c=c: (y - c) / k)
            if s:
                yield f"lin k={k} c={c}", s
            sg = 1 if i0 % 2 == 0 else -1
            c2 = (known[i0 + 1] - k * known[i0]) * sg
            if c2:
                s = _propagate(known, n, lambda i, x, k=k, c=c2: k * x + c * (1 if i % 2 == 0 else -1),
                               lambda i, y, k=k, c=c2: (y - c * (1 if i % 2 == 0 else -1)) / k)
                if s:
                    yield f"lin-alt k={k} c={c2}", s
        if nk >= 6:
            pairs = [i for i in cons]
            if len(pairs) >= 2:
                for k in MULS:
                    i0, i1 = pairs[0], pairs[1]
                    c0 = known[i0 + 1] - k * known[i0]
                    c1 = known[i1 + 1] - k * known[i1]
                    d = F(c1 - c0, i1 - i0)
                    c = c0 - d * i0
                    if d == 0:
                        continue
                    s = _propagate(known, n, lambda i, x, k=k, c=c, d=d: k * x + c + d * i,
                                   lambda i, y, k=k, c=c, d=d: (y - c - d * i) / k)
                    if s:
                        yield f"lin-grow k={k} c={c} d={d}", s
    # x(i+1) = x(i) * (s + t i) [+ e (s + t i)] : times 1, 2, 3 ... ; times 1 plus 1, times 2 plus 2 ...
    if nk >= 5:
        for s0 in range(-3, 13):
            for t in (1, 2, -1, F(1, 2)):
                for e in (0, 1, -1):
                    def fw(i, x, s0=s0, t=t, e=e):
                        m = s0 + t * i
                        return x * m + e * m
                    def bk(i, y, s0=s0, t=t, e=e):
                        m = s0 + t * i
                        return None if m == 0 else (y - e * m) / m
                    s = _propagate(known, n, fw, bk)
                    if s:
                        yield f"mul-grow s={s0} t={t} e={e}", s
                    def fw2(i, x, s0=s0, t=t, e=e):  # divide by s + t i
                        m = s0 + t * i
                        return x / m + e
                    def bk2(i, y, s0=s0, t=t, e=e):
                        return (y - e) * (s0 + t * i)
                    if e == 0:
                        s = _propagate(known, n, fw2, bk2)
                        if s:
                            yield f"div-grow s={s0} t={t}", s
        # x(i+1) = x(i) * k + (s + t i)^p and x(i+1) = x(i) + k (s + t i)^p   (add squares, cubes)
        for p in (1, 2, 3):
            for s0 in range(-2, 16):
                for t in (1, 2):
                    for k in (1, 2, -1, 3):
                        for sign in (1, -1):
                            if p == 1 and k == 1:
                                continue
                            s = _propagate(known, n, lambda i, x, s0=s0, t=t, k=k, p=p, g=sign: k * x + g * (s0 + t * i) ** p,
                                           lambda i, y, s0=s0, t=t, k=k, p=p, g=sign: F(y - g * (s0 + t * i) ** p) / k)
                            if s:
                                yield f"add-pow k={k} p={p} s={s0} t={t} sign={sign}", s
        # x(i+1) = x(i) + (s + i)th prime, and x(i+1) = x(i) + sign * (-1)^i * ...
        for s0 in range(15):
            for g in (1, -1):
                s = _propagate(known, n, lambda i, x, s0=s0, g=g: x + g * PRIMES[s0 + i],
                               lambda i, y, s0=s0, g=g: y - g * PRIMES[s0 + i])
                if s:
                    yield f"add-primes s={s0}", s
        # differences in GP: x(i+1) = x(i) + d r^i
        if cons:
            for r in GRID_K:
                if r in (0, 1):
                    continue
                i0 = cons[0]
                d = F(known[i0 + 1] - known[i0]) / r ** i0
                if d == 0:
                    continue
                s = _propagate(known, n, lambda i, x, d=d, r=r: x + d * r ** i, lambda i, y, d=d, r=r: y - d * r ** i)
                if s:
                    yield f"diff-geom d={d} r={r}", s
    # Fibonacci-like: x(i+2) = x(i+1) + x(i) + c ;  x(i+2) = x(i+1) * x(i) ;  x(i+3) = sum of the three before
    trip = [i for i in ks if i + 1 in known and i + 2 in known]
    if trip and nk >= 5:
        i0 = trip[0]
        c = known[i0 + 2] - known[i0 + 1] - known[i0]
        s = _propagate(known, n, lambda i, a, b, c=c: a + b + c, lambda i, b, cc, c=c: cc - b - c, order=2)
        if s:
            yield f"fib c={c}", s
        s = _propagate(known, n, lambda i, a, b: a * b, lambda i, b, cc: None if b == 0 else F(cc) / b, order=2)
        if s:
            yield "fib-mul", s
        for k in (2, 3):
            c = known[i0 + 2] - known[i0 + 1] - k * known[i0]
            s = _propagate(known, n, lambda i, a, b, c=c, k=k: b + k * a + c, lambda i, b, cc, c=c, k=k: F(cc - b - c) / k, order=2)
            if s:
                yield f"fib2 k={k} c={c}", s
            c = known[i0 + 2] - k * known[i0 + 1] - known[i0]
            s = _propagate(known, n, lambda i, a, b, c=c, k=k: k * b + a + c, lambda i, b, cc, c=c, k=k: cc - k * b - c, order=2)
            if s:
                yield f"fib3 k={k} c={c}", s
        s = _propagate(known, n, lambda i, a, b: b - a, lambda i, b, cc: b - cc, order=2)
        if s:
            yield "fib-sub", s
    quad = [i for i in ks if all(i + j in known for j in range(4))]
    if quad and nk >= 6:
        s = _propagate(known, n, lambda i, a, b, c: a + b + c, lambda i, b, c, d: d - b - c, order=3)
        if s:
            yield "trib", s
    # powers: x(i) = (s + t i)^p + c, and (s+t i)^p + e (s + t i)^q
    for p in (2, 3):
        for s0 in range(-3, 31):
            for t in (1, 2, 3):
                m0 = s0 + t * a0
                c = known[a0] - m0 ** p
                s = _closed(lambda i, s0=s0, t=t, c=c, p=p: (s0 + t * i) ** p + c, known, n, 3)
                if s:
                    yield f"pow p={p} s={s0} t={t} c={c}", s
                for q in (0, 1, 2):
                    if q >= p:
                        continue
                    for e in (1, -1, 2, -2):
                        s = _closed(lambda i, s0=s0, t=t, p=p, q=q, e=e: (s0 + t * i) ** p + e * (s0 + t * i) ** q,
                                    known, n, 3)
                        if s:
                            yield f"pow2 p={p} q={q} e={e} s={s0} t={t}", s
                s = _closed(lambda i, s0=s0, t=t, p=p: (s0 + t * i) ** p + (-1) ** i, known, n, 3)
                if s:
                    yield f"pow-alt p={p} s={s0} t={t}", s
                s = _closed(lambda i, s0=s0, t=t, p=p: (s0 + t * i) ** p - (-1) ** i, known, n, 3)
                if s:
                    yield f"pow-alt2 p={p} s={s0} t={t}", s
    # n (n + 1) style and n^n
    for s0 in range(25):
        for g in (1, 2, -1):
            s = _closed(lambda i, s0=s0, g=g: (s0 + i) * (s0 + i + g), known, n, 2)
            if s:
                yield f"prod s={s0} g={g}", s
    # primes: p(s + t i) + c, p^2, p * next prime, p^3
    for s0 in range(40):
        for t in (1, 2):
            c = known[a0] - PRIMES[s0 + t * a0]
            s = _closed(lambda i, s0=s0, t=t, c=c: PRIMES[s0 + t * i] + c, known, n, 2)
            if s:
                yield f"prime s={s0} t={t} c={c}", s
            for k in (2, -2, 3):
                s = _closed(lambda i, s0=s0, t=t, k=k: PRIMES[s0 + t * i] * k if k > 0 else PRIMES[s0 + t * i] * -k - 1,
                            known, n, 2)
                if s:
                    yield f"prime-mul s={s0} k={k}", s
            for p in (2, 3):
                for c in (0, 1, -1):
                    s = _closed(lambda i, s0=s0, t=t, p=p, c=c: PRIMES[s0 + t * i] ** p + c, known, n, 2)
                    if s:
                        yield f"prime-pow s={s0} t={t} p={p} c={c}", s
            s = _closed(lambda i, s0=s0, t=t: PRIMES[s0 + t * i] * PRIMES[s0 + t * i + 1], known, n, 2)
            if s:
                yield f"prime-prod s={s0}", s
    # factorials and n! style: (s+i)! + c
    import math
    for s0 in range(9):
        c = known[a0] - math.factorial(s0 + a0)
        s = _closed(lambda i, s0=s0, c=c: math.factorial(s0 + i) + c, known, n, 2)
        if s:
            yield f"fact s={s0} c={c}", s
    # alternating operations: x(i+1) = op_even(x(i)) / op_odd(x(i)), each op "+ c" or "x k" or "x k + c"
    if nk >= 5:
        ev = [i for i in cons if i % 2 == 0]
        od = [i for i in cons if i % 2 == 1]
        if ev and od:
            for ka, kb in product(("add", "mul", "lin"), repeat=2):
                if (ka == "lin" or kb == "lin") and nk < 7:
                    continue
                for k1 in (GRID_K if ka != "add" else [1]):
                    for k2 in (GRID_K if kb != "add" else [1]):
                        if ka == "mul":
                            c1 = 0
                            if known[ev[0] + 1] != k1 * known[ev[0]]:
                                continue
                        else:
                            c1 = known[ev[0] + 1] - k1 * known[ev[0]]
                        if kb == "mul":
                            c2 = 0
                            if known[od[0] + 1] != k2 * known[od[0]]:
                                continue
                        else:
                            c2 = known[od[0] + 1] - k2 * known[od[0]]
                        def fw(i, x, k1=k1, k2=k2, c1=c1, c2=c2):
                            return k1 * x + c1 if i % 2 == 0 else k2 * x + c2
                        def bk(i, y, k1=k1, k2=k2, c1=c1, c2=c2):
                            return (y - c1) / k1 if i % 2 == 0 else (y - c2) / k2
                        s = _propagate(known, n, fw, bk)
                        if s:
                            yield f"alt-ops {ka} {k1} {c1} / {kb} {k2} {c2}", s
    # two interleaved series (odd places and even places), each fitted on its own
    if nk >= 6:
        subs = []
        for par in (0, 1):
            kn = {i // 2: v for i, v in known.items() if i % 2 == par}
            m = len([i for i in range(n) if i % 2 == par])
            opts = []
            for name, s in fits_simple(kn, m):
                opts.append((name, s))
            subs.append(opts)
        for (na, sa), (nb, sb) in product(*subs):
            seq = {}
            for i in range(n):
                seq[i] = sa[i // 2] if i % 2 == 0 else sb[i // 2]
            yield f"interleave [{na}] [{nb}]", seq


def fits_simple(known, n):
    """Rules for one half of an interleaved series: constant, AP, GP, AP of differences, powers, primes."""
    ks = sorted(known)
    if not ks:
        return
    nk = len(ks)
    if nk >= 2:
        i0, i1 = ks[0], ks[1]
        d = F(known[i1] - known[i0], i1 - i0)
        seq = {i: known[i0] + d * (i - i0) for i in range(n)}
        if _close(seq, known) and nk >= 3:
            yield f"ap d={d}", seq
        if known[i0] != 0 and nk >= 3:
            for r in GRID_K:
                if r == 1:
                    continue
                seq = {i: F(known[i0]) * r ** (i - i0) for i in range(n)}
                if _close(seq, known):
                    yield f"gp r={r}", seq
    if nk >= 4:
        s = _closed(_lagrange([(i, known[i]) for i in ks[:3]]), known, n, 1)
        if s:
            yield "ap2", s
    if nk >= 3:
        for p in (2, 3):
            for s0 in range(25):
                c = known[ks[0]] - (s0 + ks[0]) ** p
                s = _closed(lambda i, s0=s0, c=c, p=p: (s0 + i) ** p + c, known, n, 1)
                if s:
                    yield f"pow{p}", s
        for s0 in range(30 if nk >= 4 else 0):
            c = known[ks[0]] - PRIMES[s0 + ks[0]]
            s = _closed(lambda i, s0=s0, c=c: PRIMES[s0 + i] + c, known, n, 1)
            if s:
                yield "primes", s


# ---- terms ----------------------------------------------------------------------------------------------------------


def parse_term(t):
    """'AZ' -> (('L', 1), ('L', 26)); 'B3' -> (('L', 2), ('N', 3)); 27 or '27' or '3/4' -> (('N', 27),)."""
    if isinstance(t, (int, F)):
        return (("N", F(t)),)
    t = str(t).strip().replace(" ", "")
    if re.fullmatch(r"-?\d+(\.\d+)?(/\d+)?", t):
        return (("N", F(t)),)
    out = []
    for tok in re.findall(r"[A-Za-z]|-?\d+", t):
        out.append(("L", ord(tok.upper()) - 64) if tok.isalpha() else ("N", F(int(tok))))
    if "".join(re.findall(r"[A-Za-z]|-?\d+", t)) != t:
        return None
    return tuple(out)


def _letter_views(known):
    """Letter places can wrap after Z: try the raw places, and the places unwrapped upwards and downwards."""
    views = [dict(known)]
    for sign in (1, -1):
        v, prev, off = {}, None, 0
        for i in sorted(known):
            x = known[i] + off
            while prev is not None and (x - prev) * sign < 0:
                off += 26 * sign
                x += 26 * sign
            v[i] = x
            prev = x
        views.append(v)
    out = []
    for v in views:
        if v not in out:
            out.append(v)
    return out


def predictions(terms, n=None, extra=None):
    """terms: list with None at the unknown places. -> {place: set of predicted terms} over every fitting rule.
    Each predicted term is a tuple of components like parse_term gives."""
    n = n or len(terms)
    parsed = [None if t is None else parse_term(t) for t in terms]
    shape = {tuple(c[0] for c in p) for p in parsed if p is not None}
    if len(shape) != 1:
        raise ValueError(f"terms do not share one shape: {terms}")
    shape = shape.pop()
    unknown = [i for i in range(n) if parsed[i] is None]
    per_comp = []
    for ci, kind in enumerate(shape):
        known = {i: p[ci][1] for i, p in enumerate(parsed) if p is not None}
        found = set()
        views = _letter_views(known) if kind == "L" else [known]
        for v in views:
            for _name, s in fits(v, n):
                found.add(tuple(s[i] for i in unknown))
        per_comp.append(found)
    res = set()
    for combo in product(*per_comp):
        vals = []
        for j in range(len(unknown)):
            term = []
            for ci, kind in enumerate(shape):
                x = combo[ci][j]
                if kind == "L":
                    if x.denominator != 1:
                        break
                    x = (int(x) - 1) % 26 + 1
                term.append((kind, F(x)))
            else:
                vals.append(tuple(term))
                continue
            break
        else:
            res.add(tuple(vals))
    if extra:
        for seq in extra(terms, n):
            res.add(tuple(parse_term(seq[i]) for i in unknown))
    return res


def rule_names(terms, n=None):
    """For checking by hand: the names of the rules that fit each component."""
    n = n or len(terms)
    parsed = [None if t is None else parse_term(t) for t in terms]
    shape = [c[0] for c in next(p for p in parsed if p)]
    out = []
    for ci, kind in enumerate(shape):
        known = {i: p[ci][1] for i, p in enumerate(parsed) if p is not None}
        views = _letter_views(known) if kind == "L" else [known]
        names = []
        for v in views:
            names += [nm for nm, _ in fits(v, n)]
        out.append(names)
    return out


def solve_next(terms, options, extra=None):
    """Options consistent with some library rule for the unknown term (None in terms; may be past the end)."""
    preds = predictions(terms, extra=extra)
    hits = set()
    for k, o in enumerate(options):
        po = parse_term(o)
        if po is not None and (po,) in preds:
            hits.add(k)
    return hits


def solve_wrong(terms, options, extra=None):
    """Options naming a term that, once replaced, lets some library rule fit every other term.
    If a rule fits every shown term as it stands, there is no wrong term and every option is returned (a broken
    question fails the build)."""
    parsed = [parse_term(t) for t in terms]
    if _fits_all(terms, extra):
        return set(range(4))
    hits = set()
    for k, o in enumerate(options):
        po = parse_term(o)
        places = [i for i, p in enumerate(parsed) if p == po]
        if len(places) != 1:
            continue
        i = places[0]
        masked = list(terms)
        masked[i] = None
        preds = predictions(masked, extra=extra)
        if any(p[0] != po for p in preds):
            hits.add(k)
    return hits


def _fits_all(terms, extra):
    """True when some rule reproduces every shown term (checked by hiding each term in turn)."""
    for i in range(len(terms)):
        masked = list(terms)
        orig = parse_term(masked[i])
        masked[i] = None
        if (orig,) in predictions(masked, extra=extra):
            return True
    return False

# ---------------------------------------------------------------------------------------------------------------
# The questions. Each is written with the right option first; build with --balance to spread the answer slots.
# S(tag, level, lead, terms, options, hints, solution, shortcut, wrong[1..3], mistake=..., kind="next" | "wrong")
# terms: the series as shown, None for the "?" (for kind="wrong", every term is shown and the options are terms).
# solve() runs the whole rule library above on the shown terms and returns every option some rule allows.
# ---------------------------------------------------------------------------------------------------------------

QUESTIONS = []
_TAGS = []


def S(tag, level, lead, terms, options, hints, solution, shortcut, wrong, mistake=1, kind="next", seconds=None):
    shown = ", ".join("?" if t is None else str(t) for t in terms)
    terms = list(terms)
    opts = list(options)
    fn = solve_next if kind == "next" else solve_wrong

    def solve():
        return fn(terms, opts)
    q = {
        "level": level,
        "text": f"{lead}\n**{shown}**",
        "options": opts,
        "answer": 0,
        "solve": solve,
        "hints": list(hints),
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": mistake, "text": wrong[mistake - 1]},
        "distractors": {1: wrong[0], 2: wrong[1], 3: wrong[2]},
    }
    if seconds:
        q["seconds"] = seconds
    QUESTIONS.append(q)
    _TAGS.append(tag)


# ------------------------------------------------------------------ easy

S("ap", "easy",
  "Token numbers at a ration shop counter in Madurai are called in this order. Which token is called next?",
  [4, 11, 18, 25, 32, None], ["39", "38", "40", "46"],
  ["Look at the gap between neighbouring tokens.", "Each gap is the same.", "Every token is 7 more than the one before."],
  "Differences: 11 - 4 = 7, 18 - 11 = 7, 25 - 18 = 7, 32 - 25 = 7.\nThe gap is always 7, so the next token is 32 + 7 = 39.",
  "Equal gaps: last term + common difference = 32 + 7.",
  ["Took the gap as 6 by misreading one subtraction.", "Took the gap as 8.", "Added 14, jumping two steps at once."])

S("ap", "easy",
  "A water tank is drained a little every hour. The litres left at each hourly reading are below. What is the next reading?",
  [95, 87, 79, 71, 63, None], ["55", "57", "53", "54"],
  ["Is the series going up or down?", "Find how much it falls each time.", "It falls by 8 every step."],
  "95 - 87 = 8, 87 - 79 = 8, 79 - 71 = 8, 71 - 63 = 8.\nThe fall is 8 each time: 63 - 8 = 55.",
  "Constant fall of 8: 63 - 8 = 55.",
  ["Took the fall as 6.", "Took the fall as 10.", "Subtracted 9 instead of 8 at the last step."])

S("gp", "easy",
  "The number of people who forwarded a festival greeting grows like this, round by round. How many in the next round?",
  [2, 6, 18, 54, 162, None], ["486", "324", "216", "488"],
  ["Gaps grow fast, so try dividing.", "Each term divided by the one before.", "Every term is 3 times the previous one."],
  "6 / 2 = 3, 18 / 6 = 3, 54 / 18 = 3, 162 / 54 = 3.\nSo the next term is 162 x 3 = 486.",
  "Common ratio 3: 162 x 3 = 486.",
  ["Multiplied by 2 instead of 3.", "Added 54 (the term before) instead of multiplying by 3.", "Slipped in the multiplication 162 x 3."])

S("gp", "easy",
  "A mobile game doubles your coins at every level you clear. Your coins after each level are shown. What comes next?",
  [7, 14, 28, 56, 112, None], ["224", "168", "226", "244"],
  ["Compare each term with the one before.", "The ratio is the same each time.", "Each term is twice the last."],
  "14 = 7 x 2, 28 = 14 x 2, 56 = 28 x 2, 112 = 56 x 2.\nNext = 112 x 2 = 224.",
  "Doubling series: 112 x 2 = 224.",
  ["Added 56 (the last gap) instead of doubling.", "Doubled and then added 2.", "Wrote 112 x 2 as 244, a slip in the tens digit."])

S("squares", "easy",
  "Square tiles are laid in larger and larger square patterns on a temple floor. The tile counts so far are below. How many tiles in the next pattern?",
  [1, 4, 9, 16, 25, None], ["36", "34", "49", "30"],
  ["Each count is a special kind of number.", "1 = 1 x 1, 4 = 2 x 2.", "The counts are 1², 2², 3², 4², 5²."],
  "1, 4, 9, 16, 25 are 1², 2², 3², 4², 5².\nThe next is 6² = 36. (The gaps 3, 5, 7, 9 also give 25 + 11 = 36.)",
  "Perfect squares: next is 6² = 36.",
  ["Added 9 again instead of the next odd number 11.", "Skipped 6² and gave 7².", "Added 5, the position, instead of the next odd gap."])

S("cubes", "easy",
  "Small cubes are stacked into bigger solid cubes. The number of small cubes used in each model is listed. What is the next count?",
  [1, 8, 27, 64, 125, None], ["216", "196", "225", "343"],
  ["These grow faster than squares.", "8 = 2 x 2 x 2.", "They are 1³, 2³, 3³, 4³, 5³."],
  "1 = 1³, 8 = 2³, 27 = 3³, 64 = 4³, 125 = 5³.\nNext = 6³ = 216.",
  "Perfect cubes: 6³ = 6 x 36 = 216.",
  ["Gave 14², confusing squares with cubes.", "Gave 15², again a square, not a cube.", "Skipped 6³ and gave 7³."])

S("primes", "easy",
  "A teacher writes these numbers on the board and asks the class for the next one. What should it be?",
  [2, 3, 5, 7, 11, None], ["13", "15", "12", "17"],
  ["What do these numbers have in common?", "Each has no factor other than 1 and itself.", "They are the prime numbers in order."],
  "2, 3, 5, 7, 11 are the first five prime numbers.\nThe next prime after 11 is 13.",
  "Next prime after 11: 12 is even, 13 is prime.",
  ["Took the next odd number; 15 = 3 x 5 is not prime.", "Took 11 + 1, but 12 is even.", "Skipped 13, the very next prime."])

S("diff-ap", "easy",
  "The runs Rohit scored in his last five net sessions rise in a pattern. Following the same pattern, what will his next score be?",
  [3, 5, 9, 15, 23, None], ["33", "31", "35", "30"],
  ["Write down the gaps between the scores.", "The gaps are 2, 4, 6, 8.", "The next gap is 10."],
  "Gaps: 5 - 3 = 2, 9 - 5 = 4, 15 - 9 = 6, 23 - 15 = 8.\nThe gaps go up by 2, so the next gap is 10: 23 + 10 = 33.",
  "Gaps are even numbers in order; next gap 10.",
  ["Added 8 again instead of the next gap 10.", "Added 12, skipping a gap.", "Added 7, guessing an odd gap."])

S("interleave", "easy",
  "Two counters in a bus depot write their numbers alternately on one sheet. What is the next number on the sheet?",
  [2, 20, 4, 18, 6, 16, None], ["8", "14", "10", "12"],
  ["Look at every other number.", "The 1st, 3rd and 5th numbers are 2, 4, 6.", "The odd places go up by 2; the next place is an odd place."],
  "Odd places: 2, 4, 6 (up by 2). Even places: 20, 18, 16 (down by 2).\nThe 7th number is in the odd places, so it is 6 + 2 = 8.",
  "Split into two series; the 7th term belongs to 2, 4, 6, ...",
  ["Continued the even places (20, 18, 16) instead of the odd places.", "Added 4 to 6, mixing up the step.", "Took the even-place series down by 4."])

S("letters", "easy",
  "Seats in a cinema hall are labelled with rows as shown, skipping some letters. Which row label comes next?",
  ["B", "D", "F", "H", "J", None], ["L", "K", "M", "N"],
  ["Write each letter's place in the alphabet.", "B = 2, D = 4, F = 6.", "The places go up by 2."],
  "Places: B = 2, D = 4, F = 6, H = 8, J = 10.\nNext place 12 is L.",
  "Skip one letter each time: after J skip K, so L.",
  ["Did not skip a letter after J.", "Skipped two letters instead of one.", "Skipped three letters."])

S("letters", "easy",
  "A puzzle in the school magazine runs backwards through the alphabet. Which letter comes next?",
  ["Z", "W", "T", "Q", "N", None], ["K", "J", "L", "M"],
  ["The letters move backwards.", "Z = 26, W = 23, T = 20.", "Each step goes back 3 places."],
  "Places: 26, 23, 20, 17, 14, each 3 less.\nNext place 11 is K.",
  "Go back 3 letters from N: M, L, K.",
  ["Went back 4 places.", "Went back 2 places.", "Went back only 1 place."])

S("letters", "easy",
  "Find the letter that continues this pattern.",
  ["A", "B", "D", "G", "K", None], ["P", "O", "Q", "N"],
  ["Count the letters skipped between neighbours.", "Gaps in places are 1, 2, 3, 4.", "The next gap is 5 places."],
  "Places: A = 1, B = 2, D = 4, G = 7, K = 11. Gaps 1, 2, 3, 4.\nNext gap 5: 11 + 5 = 16, which is P.",
  "Growing gaps: K plus 5 letters is P.",
  ["Moved 4 letters again instead of 5.", "Moved 6 letters.", "Moved 3 letters."])

S("lin", "easy",
  "Each day a viral cooking clip is shared by everyone who saw it the day before, and one more person. The totals so far are below. What is the next total?",
  [3, 7, 15, 31, 63, None], ["127", "126", "95", "128"],
  ["Compare each term with twice the one before.", "7 = 2 x 3 + 1.", "Each term is double the last plus 1."],
  "7 = 3 x 2 + 1, 15 = 7 x 2 + 1, 31 = 15 x 2 + 1, 63 = 31 x 2 + 1.\nNext = 63 x 2 + 1 = 127.",
  "Each term is one less than a power of 2: 4, 8, 16, 32, 64, so next is 128 - 1.",
  ["Doubled but forgot the + 1.", "Added 32, the last gap, instead of doubling it.", "Gave the power of 2 instead of one less than it."])

S("product", "easy",
  "A stall sells packets with 2, 6, 12, ... sweets, following a fixed rule. How many sweets in the next packet?",
  [2, 6, 12, 20, 30, None], ["42", "40", "36", "44"],
  ["Gaps are 4, 6, 8, 10.", "Or write each as a product of two consecutive numbers.", "2 = 1 x 2, 6 = 2 x 3, 12 = 3 x 4."],
  "2 = 1 x 2, 6 = 2 x 3, 12 = 3 x 4, 20 = 4 x 5, 30 = 5 x 6.\nNext = 6 x 7 = 42. (Gaps 4, 6, 8, 10, so the next gap is 12.)",
  "n(n + 1): 6 x 7 = 42.",
  ["Added 10 again instead of the next gap 12.", "Gave 6 x 6, a square, not 6 x 7.", "Added 14, skipping a gap."])

S("gp", "easy",
  "A medicine's strength in the blood halves every few hours. The readings in milligrams are below. What is the next reading?",
  [1600, 800, 400, 200, 100, None], ["50", "25", "0", "75"],
  ["Each reading is a fraction of the one before.", "800 is half of 1600.", "Halve 100."],
  "Each term is half of the one before: 1600, 800, 400, 200, 100.\nNext = 100 / 2 = 50.",
  "Halving series: 100 / 2 = 50.",
  ["Divided by 4 instead of 2.", "Subtracted 100 as if the fall were constant.", "Took off a quarter instead of a half."])

S("squares", "easy",
  "Plot numbers in a new housing colony follow a pattern. What is the next plot number?",
  [2, 5, 10, 17, 26, None], ["37", "36", "35", "38"],
  ["Gaps are 3, 5, 7, 9.", "Each number is one more than a square.", "2 = 1² + 1, 5 = 2² + 1."],
  "2 = 1² + 1, 5 = 2² + 1, 10 = 3² + 1, 17 = 4² + 1, 26 = 5² + 1.\nNext = 6² + 1 = 37.",
  "Square plus one: 36 + 1 = 37 (or gaps 3, 5, 7, 9, 11).",
  ["Gave 6² and forgot the + 1.", "Added 9 again instead of 11.", "Added 12 instead of the next odd gap 11."])

S("letter-groups", "easy",
  "Lockers in a college corridor are tagged with letter pairs in order. Which tag comes next?",
  ["AB", "CD", "EF", "GH", "IJ", None], ["KL", "JK", "LM", "KM"],
  ["Each tag uses two letters in a row.", "No letter is used twice.", "After IJ come the next two letters."],
  "The tags take the alphabet two letters at a time: AB, CD, EF, GH, IJ.\nNext are K and L: KL.",
  "Each letter moves 2 places: I to K, J to L.",
  ["Reused J, moving only 1 place.", "Skipped K and started from L.", "Moved the second letter 3 places."])

S("alnum", "easy",
  "A parking lot marks its slots as shown. What is the next slot code?",
  ["A1", "C3", "E5", "G7", "I9", None], ["K11", "J10", "K10", "L11"],
  ["The letter and the number move together.", "The number is the letter's place: C = 3.", "Both go up by 2."],
  "Letters skip one: A, C, E, G, I, so next K. Numbers 1, 3, 5, 7, 9, so next 11.\nAnswer K11 (K is the 11th letter).",
  "Number = place of the letter; next odd place 11 is K.",
  ["Moved only 1 step for both.", "Moved the letter 2 but the number only 1.", "Moved the letter 3 places."])

S("mul-grow", "easy",
  "Find the next number in this series.",
  [1, 2, 6, 24, 120, None], ["720", "600", "240", "840"],
  ["Divide each term by the one before.", "Ratios are 2, 3, 4, 5.", "Multiply 120 by 6."],
  "2 = 1 x 2, 6 = 2 x 3, 24 = 6 x 4, 120 = 24 x 5.\nNext = 120 x 6 = 720.",
  "Factorials: 6! = 720.",
  ["Multiplied by 5 again.", "Doubled 120.", "Multiplied by 7, skipping 6."])

S("alt-ops", "easy",
  "A lift in an office block goes up 5 floors, then down 2, and so on. Starting from floor 10, these are its stops. Where does it stop next?",
  [10, 15, 13, 18, 16, 21, None], ["19", "26", "23", "17"],
  ["The steps alternate.", "+5, -2, +5, -2, +5.", "The next step is -2."],
  "10 + 5 = 15, 15 - 2 = 13, 13 + 5 = 18, 18 - 2 = 16, 16 + 5 = 21.\nNext step is -2: 21 - 2 = 19.",
  "Two steps net +3: every other stop goes 10, 13, 16, 19.",
  ["Added 5 again instead of alternating.", "Added 2 instead of subtracting.", "Subtracted 4."])

S("missing", "easy",
  "One page number is smudged in this list of pages a student marked for revision. Which number is missing?",
  [12, 19, None, 33, 40, 47], ["26", "25", "27", "28"],
  ["Find the common gap from the clear numbers.", "40 - 33 = 7.", "12 + 7 + 7."],
  "Gaps 19 - 12 = 7, 40 - 33 = 7, 47 - 40 = 7.\nMissing = 19 + 7 = 26 (and 26 + 7 = 33 checks).",
  "Equal gaps of 7: 19 + 7 = 26.",
  ["Added 6 to 19.", "Took the midpoint of 19 and 33 wrongly as 27.", "Added 9 to 19."])

S("missing", "easy",
  "A seed company's packets multiply in sales each year. One year's figure is missing. Find it.",
  [5, 15, None, 135, 405, 1215], ["45", "75", "60", "90"],
  ["Check the ratio between neighbours you can see.", "405 / 135 = 3.", "15 x 3."],
  "Ratios 15 / 5 = 3, 405 / 135 = 3, 1215 / 405 = 3.\nMissing = 15 x 3 = 45 (and 45 x 3 = 135 checks).",
  "Common ratio 3: 15 x 3 = 45.",
  ["Took the average of 15 and 135.", "Multiplied 15 by 4.", "Multiplied 15 by 6."])

S("wrong", "easy",
  "Ticket numbers handed out at a railway enquiry counter should follow a rule, but one was printed wrongly. Which one?",
  [4, 8, 12, 17, 20, 24], ["17", "12", "20", "24"],
  ["Find the gap that most numbers follow.", "Most gaps are 4.", "Which number breaks the pattern of +4?"],
  "The rule is +4: 4, 8, 12, 16, 20, 24.\n17 should be 16.",
  "Multiples of 4: 17 is the only one that is not.",
  ["Saw the gap 12 to 17 but blamed the term before it.", "Saw the gap 17 to 20 but blamed the term after it.", "Picked the last term without checking the rule."], kind="wrong")

S("wrong", "easy",
  "Which number does not belong in this doubling series?",
  [3, 6, 12, 24, 46, 96], ["46", "24", "12", "96"],
  ["Each term should be double the one before.", "24 x 2 = 48.", "96 is 48 x 2, so the slip is just before it."],
  "Doubling: 3, 6, 12, 24, 48, 96.\n46 should be 48.",
  "Halve 96 to get 48: the term before it should be 48.",
  ["Blamed the term before the break.", "Blamed an early term that fits.", "Blamed the last term; 96 is 48 x 2, so it is right."], kind="wrong")

S("letters", "easy",
  "Answer sheets in an exam hall are sorted into boxes marked as below. Which letter marks the next box?",
  ["C", "F", "I", "L", "O", None], ["R", "S", "Q", "P"],
  ["Find the places of the letters.", "C = 3, F = 6, I = 9.", "They are multiples of 3."],
  "Places 3, 6, 9, 12, 15 go up by 3.\nNext place 18 is R.",
  "Skip two letters after O (P, Q): R.",
  ["Moved 4 places.", "Moved only 2 places.", "Moved only 1 place."])

S("letter-groups", "easy",
  "A codebook pairs letters from both ends of the alphabet. Which pair comes next?",
  ["AZ", "BY", "CX", "DW", "EV", None], ["FU", "FT", "GU", "EU"],
  ["The first letters go forward, the second backward.", "A, B, C, D, E and Z, Y, X, W, V.", "Next are F and U."],
  "First letters: A, B, C, D, E, so next F. Second letters: Z, Y, X, W, V, so next U.\nAnswer FU (F and U are opposite letters: 6 + 21 = 27).",
  "Opposite pairs add to 27: F (6) pairs with U (21).",
  ["Moved the second letter back 2.", "Moved the first letter 2 places.", "Kept the first letter unchanged."])

S("fib", "easy",
  "The number of rabbit pairs on a farm grows by the old rule where each month is the sum of the two months before. What is the next count?",
  [1, 1, 2, 3, 5, 8, None], ["13", "11", "12", "16"],
  ["Add two neighbouring terms.", "2 = 1 + 1, 3 = 1 + 2.", "Add 5 and 8."],
  "Each term is the sum of the two before: 1 + 1 = 2, 1 + 2 = 3, 2 + 3 = 5, 3 + 5 = 8.\nNext = 5 + 8 = 13.",
  "Fibonacci: 5 + 8 = 13.",
  ["Added 3 (the gap before) to 8.", "Added 4, guessing a growing gap.", "Doubled 8."])

S("primes", "easy",
  "Which number comes next?",
  [13, 17, 19, 23, 29, None], ["31", "33", "39", "37"],
  ["Are any of these divisible by something?", "They are all primes.", "Find the prime after 29."],
  "13, 17, 19, 23, 29 are consecutive primes.\n30 is even, so the next prime is 31.",
  "Next prime after 29 is 31.",
  ["33 = 3 x 11 is not prime.", "Added 10, as if the gaps were growing; 39 = 3 x 13 is not prime.", "Skipped 31, the very next prime."])

S("diff-ap", "easy",
  "A cyclist slows down on a climb. The metres covered in each minute are listed. What is the next figure?",
  [50, 41, 33, 26, 20, None], ["15", "14", "16", "13"],
  ["Find each drop.", "Drops are 9, 8, 7, 6.", "The next drop is 5."],
  "50 - 41 = 9, 41 - 33 = 8, 33 - 26 = 7, 26 - 20 = 6.\nNext drop 5: 20 - 5 = 15.",
  "Drops shrink by 1: next drop is 5.",
  ["Dropped 6 again.", "Dropped 4.", "Dropped 7."])

S("lin", "easy",
  "A school's science club doubles its members each term but one founder leaves every time. The member counts are below. How many next term?",
  [6, 11, 21, 41, 81, None], ["161", "162", "121", "160"],
  ["Try doubling each term.", "6 x 2 = 12, then 1 less.", "Double and subtract 1."],
  "11 = 6 x 2 - 1, 21 = 11 x 2 - 1, 41 = 21 x 2 - 1, 81 = 41 x 2 - 1.\nNext = 81 x 2 - 1 = 161.",
  "Gaps double (5, 10, 20, 40), so next gap is 80: 81 + 80 = 161.",
  ["Doubled without taking 1 away.", "Added 40 again.", "Doubled and took 2 away."])

S("cubes", "easy",
  "A builder's order of bricks follows the pattern below. What is the next order?",
  [0, 7, 26, 63, 124, None], ["215", "216", "217", "185"],
  ["Each is close to a cube.", "7 = 8 - 1, 26 = 27 - 1.", "Cube minus 1."],
  "0 = 1³ - 1, 7 = 2³ - 1, 26 = 3³ - 1, 63 = 4³ - 1, 124 = 5³ - 1.\nNext = 6³ - 1 = 215.",
  "n³ - 1: 216 - 1 = 215.",
  ["Gave 6³ without the - 1.", "Added 1 to 6³ instead of taking 1 away.", "Added 61 (the last gap) to 124."])

S("letters", "easy",
  "Which letter should come next?",
  ["Y", "U", "Q", "M", "I", None], ["E", "F", "D", "G"],
  ["The letters go backwards.", "Y = 25, U = 21, Q = 17.", "Each step goes back 4."],
  "Places 25, 21, 17, 13, 9 fall by 4.\nNext place 5 is E.",
  "Count back 4 from I: H, G, F, E.",
  ["Went back 3 places.", "Went back 5 places.", "Went back 2 places."])

S("diff-ap", "easy",
  "Students arriving at a morning assembly are counted every minute. The running totals are below. What is the next total?",
  [10, 11, 13, 16, 20, None], ["25", "24", "26", "30"],
  ["Look at the gaps.", "Gaps are 1, 2, 3, 4.", "Next gap 5."],
  "11 - 10 = 1, 13 - 11 = 2, 16 - 13 = 3, 20 - 16 = 4.\nNext = 20 + 5 = 25.",
  "Gaps go 1, 2, 3, 4, so add 5.",
  ["Added 4 again.", "Added 6.", "Added 10, the first term."])

S("squares", "easy",
  "Find the next number in this series of odd squares.",
  [1, 9, 25, 49, 81, None], ["121", "100", "111", "144"],
  ["Take the square root of each.", "1, 3, 5, 7, 9.", "Next odd number is 11."],
  "1 = 1², 9 = 3², 25 = 5², 49 = 7², 81 = 9².\nNext = 11² = 121.",
  "Squares of odd numbers: 11² = 121.",
  ["Gave 10², using the next whole number, not the next odd one.", "Added 30, guessing the gap.", "Gave 12²."])

S("alnum", "easy",
  "Batches in a coaching centre are named as below. What is the next batch name?",
  ["2B", "4D", "6F", "8H", "10J", None], ["12L", "12K", "11L", "14L"],
  ["The number is the place of the letter.", "B = 2, D = 4, F = 6.", "Both go up by 2."],
  "Numbers 2, 4, 6, 8, 10, so next 12. Letters B, D, F, H, J skip one, so next L (the 12th letter).\nAnswer 12L.",
  "Number = letter's place: 12 goes with L.",
  ["Moved the letter only one place.", "Moved the number only 1.", "Moved the number by 4."])

S("lin", "easy",
  "A rumour about a surprise holiday spreads through a hostel as shown. What is the next count?",
  [2, 5, 14, 41, 122, None], ["365", "366", "244", "363"],
  ["Try multiplying by 3.", "2 x 3 = 6, then 1 less is 5.", "Triple and subtract 1."],
  "5 = 2 x 3 - 1, 14 = 5 x 3 - 1, 41 = 14 x 3 - 1, 122 = 41 x 3 - 1.\nNext = 122 x 3 - 1 = 365.",
  "Gaps 3, 9, 27, 81, so next gap 243: 122 + 243 = 365.",
  ["Tripled and added 1 instead of subtracting 1.", "Doubled 122.", "Tripled and took away 3."])

S("gp", "easy",
  "A shopkeeper cuts the stock of a slow item to a third every week. The stock counts are below. What is the next count?",
  [729, 243, 81, 27, 9, None], ["3", "1", "6", "0"],
  ["Each count is a fraction of the last.", "243 is one third of 729.", "Divide 9 by 3."],
  "Each term is the previous divided by 3.\nNext = 9 / 3 = 3.",
  "Powers of 3 going down: 3⁶, 3⁵, ..., 3¹ = 3.",
  ["Divided by 9 instead of 3.", "Subtracted 3.", "Subtracted 9, as if the fall were constant."])

S("wrong", "easy",
  "One letter in this series is out of place. Which one?",
  ["C", "E", "G", "J", "K", "M"], ["J", "K", "G", "M"],
  ["The letters should skip one each time.", "C, E, G, then I.", "Which letter is not where it should be?"],
  "Places should go 3, 5, 7, 9, 11, 13: C, E, G, I, K, M.\nJ (10) should be I (9).",
  "Odd places only: J is the 10th letter, even.",
  ["Blamed K because the gap J to K is 1; but K fits the rule.", "Blamed G, which fits.", "Blamed the last letter."], kind="wrong")

S("interleave", "easy",
  "Two letter series are woven together. Which letter comes next?",
  ["A", "Z", "B", "Y", "C", "X", None], ["D", "W", "E", "C"],
  ["Split into odd and even places.", "Odd places: A, B, C. Even places: Z, Y, X.", "The 7th place is an odd place."],
  "Odd places go forward: A, B, C, so next D. Even places go back: Z, Y, X.\nThe 7th letter is in the odd places: D.",
  "7th term continues A, B, C: D.",
  ["Continued the even places (Z, Y, X) instead.", "Skipped a letter in A, B, C.", "Repeated C."])

S("missing", "easy",
  "A notice board lists bus bay letters, but one has peeled off. Which letter is missing?",
  ["P", None, "L", "J", "H", "F"], ["N", "M", "O", "K"],
  ["The letters go backwards.", "L, J, H, F step back 2 each time.", "Two letters before P."],
  "Places: P = 16, L = 12, J = 10, H = 8, F = 6. The step is -2.\nMissing = 16 - 2 = 14, which is N (and N - 2 = L checks).",
  "Every other letter going back: P, (O), N, (M), L.",
  ["Stepped back only 1 from P.", "Took the letter just before P, O, stepping back 1.", "Stepped back 3."])

# ------------------------------------------------------------------ medium

S("alt-ops", "medium",
  "A savings game doubles your balance one day and adds 3 rupees the next. Your balances are below. What is the next balance?",
  [3, 6, 9, 18, 21, 42, None], ["45", "84", "48", "63"],
  ["The operations alternate.", "x 2, + 3, x 2, + 3, x 2.", "The next step is + 3."],
  "3 x 2 = 6, 6 + 3 = 9, 9 x 2 = 18, 18 + 3 = 21, 21 x 2 = 42.\nNext step is + 3: 42 + 3 = 45.",
  "Steps alternate: after a doubling comes + 3.",
  ["Doubled again instead of alternating.", "Added 6.", "Added 21, the term before."])

S("mul-grow", "medium",
  "A puzzle in a newspaper's Sunday page gives these numbers. Which number continues it?",
  [1, 2, 6, 21, 88, None], ["445", "440", "534", "450"],
  ["Compare each term with a multiple of the one before.", "2 = 1 x 1 + 1, 6 = 2 x 2 + 2.", "Then x 3 + 3, x 4 + 4, ..."],
  "1 x 1 + 1 = 2, 2 x 2 + 2 = 6, 6 x 3 + 3 = 21, 21 x 4 + 4 = 88.\nNext = 88 x 5 + 5 = 445.",
  "x n + n with n = 1, 2, 3, 4, 5.",
  ["Did x 5 but forgot + 5.", "Used x 6 + 6, skipping 5.", "Did x 5 + 10."])

S("add-pow", "medium",
  "The visitors to a new library grow as shown. Find the next figure.",
  [5, 6, 10, 19, 35, None], ["60", "51", "55", "61"],
  ["Find the gaps.", "Gaps are 1, 4, 9, 16.", "The gaps are squares; next gap is 25."],
  "Gaps: 1, 4, 9, 16 are 1², 2², 3², 4².\nNext gap 5² = 25: 35 + 25 = 60.",
  "Add squares: 35 + 25 = 60.",
  ["Added 16 again.", "Took the gaps as 1, 4, 9, 16 growing by the last jump again, adding 20 instead of 25.", "Added 26."])

S("add-pow", "medium",
  "A tank leaks faster each minute. The litres left are shown. What is the next reading?",
  [300, 299, 291, 264, 200, None], ["75", "100", "64", "136"],
  ["Find each drop.", "Drops are 1, 8, 27, 64.", "The drops are cubes; the next is 125."],
  "Drops: 1, 8, 27, 64 are 1³, 2³, 3³, 4³.\nNext drop 5³ = 125: 200 - 125 = 75.",
  "Subtract cubes: 200 - 125 = 75.",
  ["Took 100 off, rounding the next drop instead of finding 5³.", "Subtracted 64 again instead of the next cube.", "Gave the drop 64 itself as the reading."], mistake=2)

S("primes", "medium",
  "The square plots in a farm survey have these areas in square metres. Which area comes next in the pattern?",
  [4, 9, 25, 49, 121, None], ["169", "144", "81", "289"],
  ["Take square roots.", "2, 3, 5, 7, 11.", "Square the next prime."],
  "4 = 2², 9 = 3², 25 = 5², 49 = 7², 121 = 11².\nNext prime is 13: 13² = 169.",
  "Squares of primes: 13² = 169.",
  ["Gave 12², but 12 is not prime.", "Gave 9², but 9 is not prime.", "Skipped 13 and gave 17²."])

S("cubes", "medium",
  "Each cube-shaped gift box at a Diwali stall holds one more chocolate than the number of small cubes that make it. The counts are below. What comes next?",
  [2, 9, 28, 65, 126, None], ["217", "216", "215", "225"],
  ["Each is close to a cube.", "9 = 8 + 1.", "Cube plus 1."],
  "2 = 1³ + 1, 9 = 2³ + 1, 28 = 3³ + 1, 65 = 4³ + 1, 126 = 5³ + 1.\nNext = 6³ + 1 = 217.",
  "n³ + 1: 216 + 1 = 217.",
  ["Gave the cube without + 1.", "Took 1 away instead of adding.", "Gave 15²."])

S("div-grow", "medium",
  "A large stock of 5040 marbles is shared again and again: first among 7, then 6, then 5 and so on, one share being kept each time. What is the next share?",
  [5040, 720, 120, 24, 6, None], ["2", "1", "3", "0"],
  ["Divide each term by the next.", "5040 / 720 = 7, 720 / 120 = 6.", "Divisors go 7, 6, 5, 4, 3, so next is 2."],
  "5040 / 7 = 720, 720 / 6 = 120, 120 / 5 = 24, 24 / 4 = 6.\nNext: 6 / 3 = 2.",
  "Factorials backwards: 7!, 6!, 5!, 4!, 3!, 2! = 2.",
  ["Divided 6 by 6.", "Divided 6 by 2.", "Subtracted 6."])

S("diff-geom", "medium",
  "The daily downloads of a new UPI app in a small town grew like this. What is the next figure?",
  [7, 8, 10, 14, 22, None], ["38", "30", "36", "44"],
  ["Gaps are 1, 2, 4, 8.", "The gaps double.", "Next gap is 16."],
  "Gaps: 8 - 7 = 1, 10 - 8 = 2, 14 - 10 = 4, 22 - 14 = 8.\nThe gaps double, so the next is 16: 22 + 16 = 38.",
  "Doubling gaps: add 16.",
  ["Added 8 again.", "Added 14.", "Doubled 22."])

S("interleave", "medium",
  "Two series are mixed in one list. Find the next term.",
  [1, 3, 4, 9, 7, 27, 10, None], ["81", "13", "54", "30"],
  ["Split odd and even places.", "Odd: 1, 4, 7, 10. Even: 3, 9, 27.", "The 8th term is in the even places."],
  "Odd places: 1, 4, 7, 10 (+3). Even places: 3, 9, 27 (x 3).\nThe 8th term is even-placed: 27 x 3 = 81.",
  "8th term continues 3, 9, 27: 81.",
  ["Continued the odd places.", "Doubled 27.", "Added 3 to 27."])

S("cubes", "medium",
  "A mathematics olympiad warm-up sheet shows this list. Which number continues it?",
  [0, 6, 24, 60, 120, None], ["210", "180", "216", "240"],
  ["Each is a cube minus something.", "6 = 8 - 2, 24 = 27 - 3.", "n³ - n."],
  "0 = 1 - 1, 6 = 8 - 2, 24 = 27 - 3, 60 = 64 - 4, 120 = 125 - 5.\nNext = 216 - 6 = 210. (Also (n - 1) n (n + 1): 5 x 6 x 7.)",
  "Product of three consecutive numbers: 5 x 6 x 7 = 210.",
  ["Added 60, the last gap.", "Gave 6³ without taking 6 away.", "Doubled 120."])

S("fib", "medium",
  "Each term is built from the two before it. Find the next term.",
  [4, 7, 11, 18, 29, None], ["47", "40", "46", "58"],
  ["Add two neighbours.", "4 + 7 = 11.", "18 + 29."],
  "4 + 7 = 11, 7 + 11 = 18, 11 + 18 = 29.\nNext = 18 + 29 = 47.",
  "Fibonacci-type: add the last two.",
  ["Added 11 (the gap before) to 29.", "Off by one in 18 + 29.", "Doubled 29."])

S("wrong", "medium",
  "One number in this series is wrong. Find it.",
  [1, 4, 9, 16, 24, 36], ["24", "16", "36", "9"],
  ["Most terms are squares.", "1, 4, 9, 16, ?, 36.", "5² = 25."],
  "The series is 1², 2², 3², 4², 5², 6².\n24 should be 25.",
  "Spot the non-square: 24.",
  ["Blamed the square before the slip.", "Blamed the last term, which is 6².", "Blamed 9, which is 3²."], kind="wrong")

S("wrong", "medium",
  "In this series each term is twice the previous one plus one. Which term is wrong?",
  [2, 5, 11, 23, 47, 96], ["96", "47", "23", "11"],
  ["Double and add 1 at each step.", "47 x 2 + 1 = 95.", "Check the last term."],
  "2 x 2 + 1 = 5, 5 x 2 + 1 = 11, 11 x 2 + 1 = 23, 23 x 2 + 1 = 47, 47 x 2 + 1 = 95.\nSo 96 is wrong.",
  "Every right term is odd: 96 is even.",
  ["Blamed 47; but 23 x 2 + 1 = 47.", "Blamed 23, which fits.", "Blamed 11, which fits."], kind="wrong")

S("missing", "medium",
  "One term is missing from this series. Find it.",
  [-2, 5, None, 61, 122, 213], ["24", "22", "27", "31"],
  ["Each term is near a cube.", "5 = 8 - 3, 61 = 64 - 3.", "Cube minus 3."],
  "-2 = 1 - 3, 5 = 8 - 3, ? = 27 - 3, 61 = 64 - 3, 122 = 125 - 3, 213 = 216 - 3.\nMissing = 24.",
  "n³ - 3 with n = 3: 27 - 3 = 24.",
  ["Used n³ - 5 for this term instead of the fixed n³ - 3 (27 - 5 = 22).", "Gave 3³, forgetting the - 3.", "Added 26 to 5, guessing an even gap."])

S("letters", "medium",
  "Find the next letter. (After Z, count on from A again.)",
  ["A", "D", "I", "P", "Y", None], ["J", "K", "I", "Z"],
  ["Write the places: 1, 4, 9, 16, 25.", "They are squares; next is 36.", "36 - 26 = 10."],
  "Places 1, 4, 9, 16, 25 are squares. Next square is 36.\nPast Z, 36 - 26 = 10, which is J.",
  "Squares; wrap round: 36 - 26 = 10 = J.",
  ["Took 36 - 25 = 11, subtracting the wrong number.", "Counted only 10 steps from Y.", "Stopped at Z instead of wrapping round."])

S("letter-groups", "medium",
  "Find the next group of letters.",
  ["BCD", "FGH", "JKL", "NOP", "RST", None], ["VWX", "UVW", "WXY", "VXZ"],
  ["Each group is three letters in a row.", "B, F, J, N, R start the groups.", "Each group starts 4 letters later."],
  "Starting letters B, F, J, N, R go up by 4 (one letter skipped after each group).\nNext group starts at V: VWX.",
  "Skip one letter after RST (U): VWX.",
  ["Did not skip a letter.", "Skipped two letters.", "Moved each letter by a different amount."])

S("letter-groups", "medium",
  "Find the next pair.",
  ["AZ", "CX", "EV", "GT", "IR", None], ["KP", "KQ", "JP", "LP"],
  ["Track each letter separately.", "First letters: A, C, E, G, I.", "Second letters: Z, X, V, T, R."],
  "First letters go forward 2: next K. Second letters go back 2: next P.\nAnswer KP.",
  "Each pair adds to 27; K (11) pairs with P (16).",
  ["Moved the second letter back only 1.", "Moved the first letter only 1.", "Moved the first letter 3 places."])

S("alnum", "medium",
  "Exam roll codes at a coaching institute run in this pattern. What is the next roll code?",
  ["Z1", "X4", "V9", "T16", "R25", None], ["P36", "Q36", "P35", "P49"],
  ["Treat the letter and the number separately.", "Letters go back 2. Numbers are squares.", "Next: 2 back from R, and 6²."],
  "Letters Z, X, V, T, R go back 2: next P. Numbers 1, 4, 9, 16, 25: next 36.\nAnswer P36.",
  "Letter back 2, number next square.",
  ["Moved the letter back only 1.", "Gave 36 - 1.", "Gave 7² for the number."])

S("lin", "medium",
  "A pump fills a village tank faster each hour. The levels in centimetres are below. What is the next level?",
  [3, 4, 6, 10, 18, None], ["34", "26", "32", "36"],
  ["Gaps are 1, 2, 4, 8.", "Or: double and subtract 2.", "18 x 2 - 2."],
  "4 = 3 x 2 - 2, 6 = 4 x 2 - 2, 10 = 6 x 2 - 2, 18 = 10 x 2 - 2.\nNext = 18 x 2 - 2 = 34. (Gaps 1, 2, 4, 8, 16.)",
  "Doubling gaps: 18 + 16 = 34.",
  ["Added 8 again.", "Doubled and took 4 away.", "Doubled 18."])

S("lin", "medium",
  "A street food vendor's daily customers grow by the rule shown in the first few days. What is the next figure?",
  [2, 4, 10, 28, 82, None], ["244", "246", "164", "242"],
  ["Try x 3.", "2 x 3 - 2 = 4.", "Triple and subtract 2."],
  "4 = 2 x 3 - 2, 10 = 4 x 3 - 2, 28 = 10 x 3 - 2, 82 = 28 x 3 - 2.\nNext = 82 x 3 - 2 = 244.",
  "Gaps 2, 6, 18, 54 triple: next 162, so 82 + 162 = 244.",
  ["Tripled 82 without the - 2.", "Doubled 82.", "Tripled and took 4."])

S("alt-ops", "medium",
  "A child's game alternates two moves on a number. The numbers called out so far are below. What is the next number?",
  [1, 4, 2, 8, 4, 16, None], ["8", "32", "12", "64"],
  ["Steps alternate.", "x 4, / 2, x 4, / 2, x 4.", "Next is / 2."],
  "1 x 4 = 4, 4 / 2 = 2, 2 x 4 = 8, 8 / 2 = 4, 4 x 4 = 16.\nNext: 16 / 2 = 8.",
  "Alternate x 4 and / 2.",
  ["Doubled instead of halving.", "Subtracted 4.", "Multiplied by 4 again."])

S("add-primes", "medium",
  "Runs scored by a batting side after each over rise as shown. What is the next total?",
  [10, 12, 15, 20, 27, None], ["38", "36", "37", "40"],
  ["Find the gaps.", "Gaps: 2, 3, 5, 7.", "The gaps are primes; next is 11."],
  "Gaps 2, 3, 5, 7 are primes. Next prime is 11.\n27 + 11 = 38.",
  "Add the next prime: 27 + 11.",
  ["Added 9, taking the next odd number.", "Added 10.", "Added 13, skipping 11."])

S("interleave", "medium",
  "A quiz master reads out this mixed list in a college fest. What number comes next?",
  [1, 1, 4, 8, 9, 27, 16, None], ["64", "25", "81", "32"],
  ["Odd places and even places differ.", "Odd: 1, 4, 9, 16. Even: 1, 8, 27.", "The 8th term is an even place: a cube."],
  "Odd places are squares 1, 4, 9, 16. Even places are cubes 1, 8, 27.\nThe 8th term is the next cube: 4³ = 64.",
  "Even places are cubes: 4³ = 64.",
  ["Continued the squares instead.", "Gave 3⁴.", "Doubled 16."])

S("letters", "medium",
  "Rooms on a hostel floor carry the letters below, following a rule. What is the next room letter?",
  ["C", "D", "F", "I", "M", None], ["R", "Q", "S", "P"],
  ["Count the gaps in places.", "Gaps 1, 2, 3, 4.", "Next gap 5."],
  "Places 3, 4, 6, 9, 13. Gaps 1, 2, 3, 4.\nNext: 13 + 5 = 18, which is R.",
  "Growing gaps: M plus 5 is R.",
  ["Moved 4 places again.", "Moved 6 places.", "Moved 3 places."])

S("wrong", "medium",
  "One letter does not fit. Which one?",
  ["D", "H", "L", "P", "U", "X"], ["U", "P", "L", "X"],
  ["The letters should move by a fixed number of places.", "D, H, L, P go up by 4.", "After P should come T."],
  "Places should go 4, 8, 12, 16, 20, 24: D, H, L, P, T, X.\nU (21) should be T (20).",
  "Multiples of 4: U is the 21st letter.",
  ["Blamed P because the gap P to U is 5.", "Blamed L, which fits.", "Blamed X, the last letter, which fits."], kind="wrong")

S("missing", "medium",
  "Fill the gap. (After Z, count on from A.)",
  ["B", "E", None, "N", "T", "A"], ["I", "H", "J", "K"],
  ["Gaps grow by 1.", "B to E is +3.", "Then +4, +5, +6, +7."],
  "Places: B = 2, E = 5, then +4 gives 9 (I), +5 gives 14 (N), +6 gives 20 (T), +7 gives 27, which wraps to 1 (A).\nMissing letter: I.",
  "2, 5, 9, 14, 20, 27: the missing place is 9, I.",
  ["Added 3 again.", "Added 5.", "Added 6."])

S("gp", "medium",
  "A thermometer experiment records changes that flip sign and grow. What is the next value?",
  [-1, 2, -4, 8, -16, None], ["32", "-32", "24", "-24"],
  ["Watch the signs.", "Each term is -2 times the last.", "-16 x -2."],
  "2 = -1 x -2, -4 = 2 x -2, 8 = -4 x -2, -16 = 8 x -2.\nNext = -16 x -2 = 32.",
  "Ratio -2: signs alternate, sizes double.",
  ["Doubled but kept the minus sign.", "Added 40, the size of the last jump from -16, giving 24.", "Gave -24 by adding -8."])

S("pow-alt", "medium",
  "A placement test shows this series. What comes next?",
  [0, 5, 8, 17, 24, 37, None], ["48", "50", "49", "47"],
  ["Compare with squares.", "1 - 1, 4 + 1, 9 - 1, 16 + 1.", "n² minus 1 and plus 1 in turn."],
  "0 = 1² - 1, 5 = 2² + 1, 8 = 3² - 1, 17 = 4² + 1, 24 = 5² - 1, 37 = 6² + 1.\nNext = 7² - 1 = 48.",
  "Squares with -1, +1 in turn; 7th is 49 - 1.",
  ["Gave 7² + 1, not alternating the sign.", "Gave 7² with no change.", "Took 2 away from 49."])

S("squares", "medium",
  "The seats left in a theatre after each booking round are below. What is the next figure?",
  [120, 99, 80, 63, 48, None], ["35", "36", "33", "37"],
  ["Add 1 to each.", "121, 100, 81, 64, 49.", "Squares going down; next 36."],
  "120 = 11² - 1, 99 = 10² - 1, 80 = 9² - 1, 63 = 8² - 1, 48 = 7² - 1.\nNext = 6² - 1 = 35.",
  "Gaps 21, 19, 17, 15, so next 13: 48 - 13 = 35.",
  ["Gave 6² without - 1.", "Subtracted 15 again.", "Gave 6² + 1."])

S("alnum", "medium",
  "Stalls at a Pongal fair are coded as below. What is the next stall code?",
  ["1A", "3C", "6F", "10J", "15O", None], ["21U", "21T", "20U", "22V"],
  ["The number is the letter's place.", "1, 3, 6, 10, 15 are triangular numbers.", "Next gap is 6."],
  "Numbers 1, 3, 6, 10, 15 grow by 2, 3, 4, 5, so next is 15 + 6 = 21. The letter is the 21st letter, U.\nAnswer 21U.",
  "Triangular numbers; 21st letter is U.",
  ["Took the 20th letter.", "Added 5 to the number again.", "Added 7."])

S("fib-mul", "medium",
  "Each term is made from the two before it. Find the next term.",
  [1, 2, 2, 4, 8, 32, None], ["256", "64", "128", "40"],
  ["Try multiplying neighbours.", "1 x 2 = 2, 2 x 2 = 4.", "Multiply 8 and 32."],
  "1 x 2 = 2, 2 x 2 = 4, 2 x 4 = 8, 4 x 8 = 32.\nNext = 8 x 32 = 256.",
  "Product of the last two terms.",
  ["Doubled 32.", "Multiplied 32 by 4 (the term two places back) instead of by 8.", "Added 8 and 32."])

S("lin-grow", "medium",
  "A savings scheme doubles a box of coins every week and the child adds a growing number of extra coins. The totals are below. What is the next total?",
  [1, 3, 8, 19, 42, None], ["89", "85", "88", "90"],
  ["Compare with twice the term before.", "3 = 2 + 1, 8 = 6 + 2, 19 = 16 + 3.", "Double and add 1, 2, 3, 4, 5."],
  "1 x 2 + 1 = 3, 3 x 2 + 2 = 8, 8 x 2 + 3 = 19, 19 x 2 + 4 = 42.\nNext = 42 x 2 + 5 = 89.",
  "x 2 then add the step number.",
  ["Doubled and added 1.", "Doubled and added 4 again.", "Doubled and added 6."])

S("wrong", "medium",
  "Which term breaks the pattern?",
  [6, 12, 21, 33, 48, 64], ["64", "48", "33", "21"],
  ["Find the gaps.", "Gaps 6, 9, 12, 15.", "The next gap should be 18."],
  "Gaps should be 6, 9, 12, 15, 18. 48 + 18 = 66.\nSo 64 is wrong.",
  "Gaps go up by 3; the last gap 16 breaks it.",
  ["Blamed 48; but 33 + 15 = 48.", "Blamed 33, which fits.", "Blamed 21, which fits."], kind="wrong")

S("wrong", "medium",
  "A sequence of products of consecutive numbers has one error. Find it.",
  [2, 6, 12, 20, 31, 42], ["31", "20", "42", "12"],
  ["Write each as n(n + 1).", "1 x 2, 2 x 3, 3 x 4, 4 x 5.", "5 x 6 = 30."],
  "Terms should be 2, 6, 12, 20, 30, 42.\n31 should be 30.",
  "All right terms are even; 31 is odd.",
  ["Blamed 20, which is 4 x 5.", "Blamed 42 = 6 x 7.", "Blamed 12 = 3 x 4."], kind="wrong")

S("missing", "medium",
  "The first term is missing. Find it.",
  [None, 9, 28, 65, 126, 217], ["2", "1", "3", "0"],
  ["Each term is close to a cube.", "9 = 8 + 1.", "The first term is 1³ + 1."],
  "9 = 2³ + 1, 28 = 3³ + 1, 65 = 4³ + 1, 126 = 5³ + 1, 217 = 6³ + 1.\nFirst term = 1³ + 1 = 2.",
  "n³ + 1 with n = 1.",
  ["Gave 1³ without + 1.", "Gave 1³ + 2.", "Gave 0³."])

S("letter-groups", "medium",
  "Find the next pair. (After Z, count on from A.)",
  ["KM", "NP", "QS", "TV", "WY", None], ["ZB", "ZA", "YA", "AB"],
  ["Each letter moves forward 3.", "K, N, Q, T, W and M, P, S, V, Y.", "Wrap round after Z."],
  "First letters: K, N, Q, T, W, +3 each: next Z. Second letters: M, P, S, V, Y: Y + 3 = 25 + 3 = 28, which wraps to 2, B.\nAnswer ZB.",
  "Both letters +3; Y + 3 wraps to B.",
  ["Wrapped Y + 3 to A, counting one short.", "Moved the first letter only 2.", "Moved both letters 4."])

S("prime-prod", "medium",
  "A cryptography club uses these key numbers. Which key continues the list?",
  [6, 15, 35, 77, 143, None], ["221", "187", "169", "195"],
  ["Factorise each term.", "6 = 2 x 3, 15 = 3 x 5, 35 = 5 x 7.", "Products of consecutive primes."],
  "2 x 3 = 6, 3 x 5 = 15, 5 x 7 = 35, 7 x 11 = 77, 11 x 13 = 143.\nNext = 13 x 17 = 221.",
  "Next pair of primes is 13 and 17.",
  ["Used 11 x 17, skipping 13.", "Gave 13 x 13.", "Used 13 x 15, but 15 is not prime."])

S("squares", "medium",
  "The area of a row of rectangular kolam designs grows as shown. What is the next area?",
  [3, 12, 27, 48, 75, None], ["108", "100", "96", "105"],
  ["Divide each term by 3.", "1, 4, 9, 16, 25.", "3 times the squares."],
  "3 = 3 x 1², 12 = 3 x 2², 27 = 3 x 3², 48 = 3 x 4², 75 = 3 x 5².\nNext = 3 x 6² = 108.",
  "Gaps 9, 15, 21, 27, so next 33: 75 + 33 = 108.",
  ["Gave 10².", "Added 21 to 75, reusing an older gap, giving 96.", "Added 30, treating the gaps as rising by 3."])

S("gp", "medium",
  "The weight in kilograms of grain stored by a co-operative in its first few months is listed. Following the pattern, what is the next figure?",
  ["0.5", "1.5", "4.5", "13.5", "40.5", None], ["121.5", "81", "120.5", "54"],
  ["Divide each term by the one before.", "1.5 / 0.5 = 3.", "Multiply 40.5 by 3."],
  "Each term is 3 times the one before: 0.5 x 3 = 1.5, 1.5 x 3 = 4.5, 4.5 x 3 = 13.5, 13.5 x 3 = 40.5.\nNext = 40.5 x 3 = 121.5.",
  "Ratio 3: 40 x 3 = 120 and 0.5 x 3 = 1.5, total 121.5.",
  ["Doubled 40.5.", "Tripled 40 and added only 0.5.", "Added 13.5, the term before."])

S("wrong", "medium",
  "One pair of letters breaks the rule in this list of locker tags. Which pair?",
  ["AC", "BE", "CG", "DI", "EJ", "FM"], ["EJ", "DI", "CG", "FM"],
  ["Track each letter of the pair.", "First letters A, B, C, D, E, F go up by 1.", "Second letters C, E, G, I should go up by 2."],
  "Second letters should be C, E, G, I, K, M. The fifth pair should be EK, not EJ.\nSo EJ is wrong.",
  "Second letter = 2 x first letter's place + 1: E (5) needs the 11th letter, K.",
  ["Blamed DI, which fits (D = 4, I = 9).", "Blamed CG, which fits.", "Blamed FM because the jump J to M is 3; but M is right."], kind="wrong")

# ------------------------------------------------------------------ hard

S("add-pow", "hard",
  "A bacteria culture in a college lab grows by a two-part rule. The counts are below. What is the next count?",
  [1, 3, 10, 29, 74, None], ["173", "148", "164", "170"],
  ["Compare each term with twice the one before.", "3 = 2 + 1, 10 = 6 + 4, 29 = 20 + 9.", "Double and add a square."],
  "1 x 2 + 1 = 3, 3 x 2 + 4 = 10, 10 x 2 + 9 = 29, 29 x 2 + 16 = 74.\nNext = 74 x 2 + 25 = 173.",
  "x 2 plus 1², 2², 3², ...",
  ["Doubled without adding 25.", "Doubled and added 16 again.", "Doubled and added 22."])

S("alnum", "hard",
  "Shelves in a Jaipur library are labelled in this pattern. Which label comes next?",
  ["B2", "E6", "H12", "K20", "N30", None], ["Q42", "Q40", "R42", "P42"],
  ["Split letters and numbers.", "Letters go up by 3.", "Numbers are 1 x 2, 2 x 3, 3 x 4, ..."],
  "Letters B, E, H, K, N go up by 3: next Q. Numbers 2, 6, 12, 20, 30 = n(n + 1): next 6 x 7 = 42.\nAnswer Q42.",
  "Letter +3, number n(n + 1).",
  ["Added 10 to the number again.", "Moved the letter 4.", "Moved the letter 2."])

S("trib", "hard",
  "Each term is the sum of the three terms before it. Find the next term.",
  [1, 1, 2, 4, 7, 13, 24, None], ["44", "37", "41", "48"],
  ["Add three neighbours.", "1 + 1 + 2 = 4.", "7 + 13 + 24."],
  "1 + 1 + 2 = 4, 1 + 2 + 4 = 7, 2 + 4 + 7 = 13, 4 + 7 + 13 = 24.\nNext = 7 + 13 + 24 = 44.",
  "Sum of the last three.",
  ["Added only the last two terms.", "Added 17 (13 + 4).", "Doubled 24."])

S("wrong", "hard",
  "Find the wrong term.",
  [3, 10, 29, 66, 127, 220], ["220", "127", "66", "29"],
  ["Each term is near a cube.", "3 = 1 + 2, 10 = 8 + 2.", "Cube plus 2."],
  "Terms should be n³ + 2: 3, 10, 29, 66, 127, 218.\n220 should be 218.",
  "6³ + 2 = 218, not 220.",
  ["Blamed 127 = 5³ + 2.", "Blamed 66 = 4³ + 2.", "Blamed 29 = 3³ + 2."], kind="wrong")

S("wrong", "hard",
  "Squares are adjusted by one in a fixed way, but one term is wrong. Which?",
  [2, 3, 10, 15, 26, 37, 50], ["37", "26", "15", "10"],
  ["Compare with 1, 4, 9, 16, 25, 36, 49.", "+1, -1, +1, -1 in turn.", "The 6th term should be 36 - 1."],
  "Pattern: 1 + 1 = 2, 4 - 1 = 3, 9 + 1 = 10, 16 - 1 = 15, 25 + 1 = 26, 36 - 1 = 35, 49 + 1 = 50.\n37 should be 35.",
  "Even places are square minus 1; 37 is 36 + 1.",
  ["Blamed 26 = 25 + 1, which fits.", "Blamed 15 = 16 - 1, which fits.", "Blamed 10 = 9 + 1."], kind="wrong")

S("interleave", "hard",
  "Two series are woven together. Find the missing term.",
  [2, 3, 6, 8, 18, 13, None, 18], ["54", "36", "23", "72"],
  ["Split odd and even places.", "Odd: 2, 6, 18, ?. Even: 3, 8, 13, 18.", "Odd places x 3."],
  "Odd places 2, 6, 18 multiply by 3: next 54. Even places 3, 8, 13, 18 add 5.\nThe missing 7th term is odd-placed: 54.",
  "7th term continues 2, 6, 18: x 3.",
  ["Doubled 18.", "Continued the even places (+5).", "Multiplied 18 by 4."])

S("letters", "hard",
  "A secret word game in a classroom uses the letters below. Which letter comes next?",
  ["B", "C", "E", "G", "K", "M", None], ["Q", "P", "O", "R"],
  ["Write the places.", "2, 3, 5, 7, 11, 13.", "Next prime is 17."],
  "Places 2, 3, 5, 7, 11, 13 are primes. Next prime 17 is Q.",
  "Prime places: 17th letter Q.",
  ["Took 16th letter.", "Added 2, taking 15.", "Took 18th."])

S("letter-groups", "hard",
  "Find the next group.",
  ["AYB", "CWD", "EUF", "GSH", "IQJ", None], ["KOL", "KPL", "LOM", "KOM"],
  ["Each position follows its own rule.", "1st: A, C, E, G, I. 2nd: Y, W, U, S, Q. 3rd: B, D, F, H, J.", "+2, -2, +2."],
  "1st letters +2: next K. 2nd letters -2: next O. 3rd letters +2: next L.\nAnswer KOL.",
  "Track the three positions separately.",
  ["Moved the middle letter back only 1.", "Moved the outer letters 3.", "Moved the last letter 3."])

S("alt-ops", "hard",
  "A shopkeeper doubles his stock of a hot item, then sells 2 pieces, and repeats. The counts are below. What is the next count?",
  [4, 8, 6, 12, 10, 20, 18, None], ["36", "16", "40", "34"],
  ["Steps alternate.", "x 2, - 2, x 2, - 2.", "The 8th step is x 2."],
  "4 x 2 = 8, 8 - 2 = 6, 6 x 2 = 12, 12 - 2 = 10, 10 x 2 = 20, 20 - 2 = 18.\nNext: 18 x 2 = 36.",
  "Alternate x 2 and - 2.",
  ["Subtracted 2 again.", "Doubled 20 instead of 18.", "Doubled 18 and took 2."])

S("fib", "hard",
  "Each month a cricket academy's intake is the sum of the two months before, plus one new scholarship. What is the next intake?",
  [2, 3, 6, 10, 17, 28, None], ["46", "45", "39", "47"],
  ["Add the two terms before.", "2 + 3 = 5, but the term is 6.", "Sum of the two before, plus 1."],
  "2 + 3 + 1 = 6, 3 + 6 + 1 = 10, 6 + 10 + 1 = 17, 10 + 17 + 1 = 28.\nNext = 17 + 28 + 1 = 46.",
  "Fibonacci plus one each time.",
  ["Forgot the + 1.", "Added 11 (the last gap).", "Added 2 instead of 1."])

S("cubes", "hard",
  "The number of tiles on stepped stage platforms for a dance show follows this list. What comes next?",
  [2, 12, 36, 80, 150, None], ["252", "216", "245", "210"],
  ["Factorise: 12 = 4 x 3, 36 = 9 x 4.", "n² x (n + 1).", "6² x 7."],
  "2 = 1² x 2, 12 = 2² x 3, 36 = 3² x 4, 80 = 4² x 5, 150 = 5² x 6.\nNext = 6² x 7 = 252 (that is n³ + n²).",
  "n³ + n²: 216 + 36 = 252.",
  ["Gave only 6³.", "Gave 7² x 5.", "Gave 6 x 35."])

S("alnum", "hard",
  "Find the next code. (After Z, count on from A.)",
  ["C4", "F7", "J11", "O16", "U22", None], ["B29", "A29", "C29", "B28"],
  ["Letters: 3, 6, 10, 15, 21.", "Numbers: 4, 7, 11, 16, 22.", "Both gaps grow by 1."],
  "Letter places 3, 6, 10, 15, 21: next gap 7 gives 28, which wraps to 2, B. Numbers 4, 7, 11, 16, 22: next 29.\nAnswer B29.",
  "Number = letter place + 1; 28 wraps to B.",
  ["Wrapped 28 to A.", "Wrapped 28 to C.", "Added 6 to the number."])

S("diff-geom", "hard",
  "A chain message is passed on in waves as shown. What is the next total?",
  [2, 3, 6, 15, 42, None], ["123", "126", "105", "120"],
  ["Gaps 1, 3, 9, 27.", "Gaps x 3.", "Next gap 81."],
  "Gaps 1, 3, 9, 27 triple. Next gap 81: 42 + 81 = 123.",
  "Also x 3 - 3: 42 x 3 - 3 = 123.",
  ["Tripled 42 without - 3.", "Added 63.", "Tripled and subtracted 6."])

S("alt-ops", "hard",
  "The load on a lift is halved at one floor and tripled at the next, again and again. What is the next load?",
  [64, 32, 96, 48, 144, 72, None], ["216", "36", "288", "108"],
  ["Steps alternate.", "/ 2, x 3, / 2, x 3, / 2.", "Next x 3."],
  "64 / 2 = 32, 32 x 3 = 96, 96 / 2 = 48, 48 x 3 = 144, 144 / 2 = 72.\nNext: 72 x 3 = 216.",
  "Alternate halving and tripling.",
  ["Halved again.", "Multiplied by 4.", "Added 36."])

S("wrong", "hard",
  "One letter is wrong. Find it. (After Z, count on from A.)",
  ["D", "G", "K", "P", "U", "C"], ["U", "P", "K", "C"],
  ["Gaps should grow.", "3, 4, 5, 6, 7.", "P + 6 = V."],
  "Places 4, 7, 11, 16, then 22 (V), then 29, which wraps to 3 (C).\nU should be V.",
  "Gaps 3, 4, 5, 6, 7: the 5th letter should be V.",
  ["Blamed P = 16.", "Blamed K = 11.", "Blamed C, missing the wrap after Z."], kind="wrong")

S("fib-mul", "hard",
  "A number puzzle builds each term from the two before it. What is the next term?",
  [2, 3, 6, 18, 108, None], ["1944", "648", "216", "1296"],
  ["Multiply the two terms before.", "2 x 3 = 6, 3 x 6 = 18.", "18 x 108."],
  "2 x 3 = 6, 3 x 6 = 18, 6 x 18 = 108.\nNext = 18 x 108 = 1944.",
  "Product of the last two terms.",
  ["Multiplied 108 by 6.", "Doubled 108.", "Multiplied 108 by 12."])

S("mul-grow", "hard",
  "A trick on a calculator turns one number into the next. The results so far are below. What is the next result?",
  [5, 4, 6, 15, 56, None], ["275", "280", "330", "285"],
  ["Compare with multiples of the term before.", "5 x 1 - 1 = 4.", "x n - n."],
  "5 x 1 - 1 = 4, 4 x 2 - 2 = 6, 6 x 3 - 3 = 15, 15 x 4 - 4 = 56.\nNext = 56 x 5 - 5 = 275.",
  "x n - n.",
  ["Did x 5 but forgot - 5.", "Used x 6 - 6.", "Did x 5 + 5."])

S("primes", "hard",
  "A placement brochure's puzzle corner shows this list. Which number comes next?",
  [3, 8, 24, 48, 120, None], ["168", "143", "224", "195"],
  ["Add 1 to each.", "4, 9, 25, 49, 121.", "Prime squares minus 1."],
  "3 = 2² - 1, 8 = 3² - 1, 24 = 5² - 1, 48 = 7² - 1, 120 = 11² - 1.\nNext = 13² - 1 = 168.",
  "p² - 1 for primes p.",
  ["Used 12² - 1.", "Used 15² - 1.", "Used 14² - 1."])

S("missing", "hard",
  "Find the missing term.",
  [2, 10, 30, None, 130, 222], ["68", "64", "60", "70"],
  ["Compare with cubes.", "2 = 1 + 1, 10 = 8 + 2, 30 = 27 + 3.", "n³ + n."],
  "2 = 1³ + 1, 10 = 2³ + 2, 30 = 3³ + 3, ? = 4³ + 4, 130 = 5³ + 5, 222 = 6³ + 6.\nMissing = 68.",
  "n³ + n with n = 4.",
  ["Gave 4³ alone.", "Doubled 30.", "Added 40."])

S("alt-ops", "hard",
  "A machine applies two different steps in turn to a counter. The readings are below. What is the next reading?",
  [1, 3, 8, 17, 50, 101, 302, None], ["605", "604", "906", "603"],
  ["Steps alternate.", "x 2 + 1, x 3 - 1, x 2 + 1, ...", "Next is x 2 + 1."],
  "1 x 2 + 1 = 3, 3 x 3 - 1 = 8, 8 x 2 + 1 = 17, 17 x 3 - 1 = 50, 50 x 2 + 1 = 101, 101 x 3 - 1 = 302.\nNext: 302 x 2 + 1 = 605.",
  "Alternate x 2 + 1 and x 3 - 1.",
  ["Doubled without + 1.", "Used x 3 again.", "Doubled and took 1."])


# ------------------------------------------------------------------ similar: same kind of question, nearest first


def _ids():
    count = {"easy": 0, "medium": 0, "hard": 0}
    out = []
    for q in QUESTIONS:
        count[q["level"]] += 1
        out.append(q["level"][0] + str(count[q["level"]]))
    return out


def _link():
    ids = _ids()
    order = {"easy": 0, "medium": 1, "hard": 2}
    for i, q in enumerate(QUESTIONS):
        same = [j for j in range(len(QUESTIONS)) if j != i and _TAGS[j] == _TAGS[i]]
        same.sort(key=lambda j: (abs(order[QUESTIONS[j]["level"]] - order[q["level"]]), abs(j - i)))
        pick = same[:3]
        k = 1
        while len(pick) < 2:
            for j in (i + k, i - k):
                if 0 <= j < len(QUESTIONS) and j != i and j not in pick and len(pick) < 2:
                    pick.append(j)
            k += 1
        q["similar"] = [ids[j] for j in pick]


_link()
