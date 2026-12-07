"""Directions and distance: 40 easy, 40 medium, 20 hard.

Each entry is written with the right option first; build with --balance to spread the answers.

Every walk is written once, as steps, and both the question text and the check come from those steps, so they
cannot drift apart. The check simulates the walk on a grid (east = +x, north = +y) with exact numbers: Fractions,
and a + b*sqrt(2) for 45 degree moves, with distances compared through their squares. Each option is read back as a
distance, a direction or both, and exactly one must match the simulation. Wrong options come from simulating a real
mistake (turning the wrong way, adding every leg, dropping the last leg, ...), and their explanations say so.
Shadow, compass-rotation and coded-direction questions try every facing / every rotation and reflection of the
compass / every placement, and keep only those that fit.
"""

import random
import re
from fractions import Fraction as F

# ------------------------------------------------------------------------------------------------ exact numbers


class R2:
    """a + b*sqrt(2) with Fraction a, b."""

    def __init__(self, a=0, b=0):
        self.a, self.b = F(a), F(b)

    def __add__(self, o):
        o = _r2(o)
        return R2(self.a + o.a, self.b + o.b)

    __radd__ = __add__

    def __neg__(self):
        return R2(-self.a, -self.b)

    def __sub__(self, o):
        return self + (-_r2(o))

    def __rsub__(self, o):
        return _r2(o) - self

    def __mul__(self, o):
        o = _r2(o)
        return R2(self.a * o.a + 2 * self.b * o.b, self.a * o.b + self.b * o.a)

    __rmul__ = __mul__

    def __eq__(self, o):
        o = _r2(o)
        return self.a == o.a and self.b == o.b

    def __hash__(self):
        return hash((self.a, self.b))

    def sign(self):
        """Exact sign of a + b*sqrt(2)."""
        a, b = self.a, self.b
        if b == 0:
            return (a > 0) - (a < 0)
        if a == 0:
            return (b > 0) - (b < 0)
        if a > 0 and b > 0:
            return 1
        if a < 0 and b < 0:
            return -1
        # opposite signs: compare a^2 with 2 b^2
        bigger_a = a * a > 2 * b * b
        return (1 if a > 0 else -1) if bigger_a else (1 if b > 0 else -1)

    def __abs__(self):
        return self if self.sign() >= 0 else -self


def _r2(x):
    return x if isinstance(x, R2) else R2(x, 0)


HALF_ROOT2 = R2(0, F(1, 2))  # 1/sqrt(2)
DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
NAME = {"N": "North", "NE": "North-East", "E": "East", "SE": "South-East", "S": "South", "SW": "South-West",
        "W": "West", "NW": "North-West"}  # fmt: skip
LOWER = {k: v.lower() for k, v in NAME.items()}
UNIT = {0: (0, 1), 2: (1, 0), 4: (0, -1), 6: (-1, 0)}


def unit(d):
    """Unit vector for facing d (0 = north, clockwise in steps of 45 degrees)."""
    d %= 8
    if d in UNIT:
        x, y = UNIT[d]
        return R2(x), R2(y)
    sx = 1 if d in (1, 3) else -1
    sy = 1 if d in (1, 7) else -1
    return HALF_ROOT2 * sx, HALF_ROOT2 * sy


def classify(x, y):
    """8-way direction of the vector (x, y); None for the zero vector. Off-axis vectors take the quadrant name."""
    sx, sy = _r2(x).sign(), _r2(y).sign()
    if sx == 0 and sy == 0:
        return None
    if sx == 0:
        return "N" if sy > 0 else "S"
    if sy == 0:
        return "E" if sx > 0 else "W"
    return ("N" if sy > 0 else "S") + ("E" if sx > 0 else "W")


# ------------------------------------------------------------------------------------------------ walking


def parse(steps):
    """'N 5 R 3 L45 2 U 4' -> tokens. A direction faces it; a number walks forward; R / L turn 90 degrees,
    R45 / L135 turn that many degrees; U turns back."""
    out = []
    for t in steps.split():
        if t in DIRS:
            out.append(("face", DIRS.index(t)))
        elif re.fullmatch(r"[RL]\d*", t):
            deg = int(t[1:] or 90)
            out.append(("turn", (deg // 45) * (1 if t[0] == "R" else -1)))
        elif t == "U":
            out.append(("turn", 4))
        else:
            out.append(("go", F(t)))
    return out


def simulate(steps, swap=False, drop_last=False, face=0):
    """-> (x, y, facing, path length). swap: every left / right turn the other way (a common slip)."""
    toks = parse(steps) if isinstance(steps, str) else steps
    if drop_last and any(t[0] == "go" for t in toks):
        k = max(i for i, t in enumerate(toks) if t[0] == "go")
        toks = toks[:k] + toks[k + 1 :]
    x, y, d, length = R2(), R2(), face, F(0)
    for kind, v in toks:
        if kind == "face":
            d = v  # a stated compass direction is not affected by mixing up left and right
        elif kind == "turn":
            d = (d + (-v if swap else v)) % 8
        else:
            ux, uy = unit(d)
            x, y, length = x + ux * v, y + uy * v, length + v
    return x, y, d, length


def legs(steps):
    """[(direction index, distance)] for each forward move."""
    d, out = 0, []
    for kind, v in parse(steps):
        if kind == "face":
            d = v
        elif kind == "turn":
            d = (d + v) % 8
        else:
            out.append((d, v))
    return out


# ------------------------------------------------------------------------------------------------ formatting


def num(q):
    q = F(q)
    if q.denominator == 1:
        return str(q.numerator)
    if (q * 10).denominator == 1 or (q * 100).denominator == 1:
        return f"{float(q):g}"
    return f"{q.numerator}/{q.denominator}"


def surd(sq):
    """The square root of a non-negative Fraction, as 'k' or 'k√m'."""
    sq = F(sq)
    if sq == 0:
        return "0"
    n, d = sq.numerator, sq.denominator
    # sqrt(n/d) = sqrt(n*d)/d
    m = n * d
    k, r = 1, m
    i = 2
    while i * i <= r:
        while r % (i * i) == 0:
            r //= i * i
            k *= i
        i += 1
    coef = F(k, d)
    if r == 1:
        return num(coef)
    return f"{num(coef) if coef != 1 else ''}√{r}"


def r2s(v):
    v = _r2(v)
    if v.b == 0:
        return num(v.a)
    b = "√2" if v.b == 1 else ("-√2" if v.b == -1 else f"{num(v.b)}√2")
    if v.a == 0:
        return b
    return f"{num(v.a)} {'+' if v.b > 0 else '-'} {b.lstrip('-')}"


def sq_len(x, y):
    return _r2(x) * _r2(x) + _r2(y) * _r2(y)


def length_text(x, y, unit_):
    s = sq_len(x, y)
    if s.b != 0:
        raise ValueError("distance is not a plain surd")
    return f"{surd(s.a)} {unit_}"


def read_length(text):
    """'13 km' / '5√2 m' / '√41 km' / '2.5 km' -> the squared length (Fraction), or None."""
    m = re.match(r"^\s*(\d+(?:\.\d+)?(?:/\d+)?)?\s*(?:√\s*(\d+))?\s*(?:km|m|metres|kilometres)?\b", text)
    if not m or (m.group(1) is None and m.group(2) is None):
        return None
    a = F(m.group(1)) if m.group(1) else F(1)
    b = F(m.group(2)) if m.group(2) else F(1)
    return a * a * b


def read_dir(text):
    """The direction named in an option ('North-East', 'south west', ...), or 'start', or None."""
    t = text.lower().replace("-", " ")
    if "starting point" in t or "same place" in t or "start" in t.split():
        return "start"
    for k in sorted(NAME, key=len, reverse=True):
        if re.search(rf"\b{LOWER[k].replace('-', ' ')}\b", t):
            return k
    return None


# ------------------------------------------------------------------------------------------------ narration

_rng = random.Random(7)
DIRWORD = [lambda d: f"towards the {LOWER[d]}", lambda d: f"{LOWER[d]}", lambda d: f"due {LOWER[d]}",
           lambda d: f"in the {LOWER[d]} direction"]  # fmt: skip


def _turn_text(v, rng):
    if v == 4:
        return rng.choice(["turns back", "turns around", "makes an about-turn"])
    side = "right" if v > 0 else "left"
    deg = abs(v) * 45
    if deg == 90:
        return rng.choice([f"turns {side}", f"turns to the {side}", f"takes a {side} turn", f"turns to his {side}"])
    clock = "clockwise" if v > 0 else "anticlockwise"
    return rng.choice([f"turns {deg}° {clock}", f"turns {deg}° to the {side}"])


def _join(items, last=" and "):
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + last + items[-1]


def narrate(steps, who, verb="walks", unit_="km", start="", pron="he", seed=0, poss="his"):
    """English for a walk, made from the same steps the check simulates."""
    rng = random.Random(seed)
    toks = parse(steps)
    clauses, pending, i = [], [], 0
    go_words = [verb, verb, "goes", "covers", "moves"] if verb not in ("drives", "cycles", "swims", "rides") else [verb]
    first = True
    while i < len(toks):
        kind, v = toks[i]
        if kind == "go":
            word = verb if first else rng.choice(go_words)
            clauses.append(_join(pending + [f"{word} {num(v)} {unit_}"]))
            pending = []
            first = False
        elif kind == "face":
            nxt = toks[i + 1] if i + 1 < len(toks) else None
            if nxt and nxt[0] == "go":
                word = verb if first else rng.choice(go_words)
                clauses.append(_join(pending + [f"{word} {num(nxt[1])} {unit_} {rng.choice(DIRWORD)(DIRS[v])}"]))
                pending = []
                first = False
                i += 1
            else:
                pending.append(f"faces {LOWER[DIRS[v]]}")
        else:
            pending.append(_turn_text(v, rng).replace("his", poss))
        i += 1
    if pending:
        clauses.append(_join(pending, " and then "))
    lead = f"{who} {start} " if start else f"{who} "
    if len(clauses) <= 3:
        body = clauses[0] + "".join(
            (", then " if k < len(clauses) - 1 else (", and finally " if len(clauses) > 2 else " and then ")) + c
            for k, c in enumerate(clauses[1:], 1))
        return (lead + body).strip() + "."
    half = (len(clauses) + 1) // 2
    one = clauses[0] + "".join(", then " + c for c in clauses[1:half])
    two = clauses[half] + "".join((", and finally " if k == len(clauses) - 1 else ", then ") + c
                                  for k, c in enumerate(clauses[half + 1 :], half + 1))
    return (lead + one).strip() + f". {pron.capitalize()} then " + two + "."


# ------------------------------------------------------------------------------------------------ the questions

QUESTIONS = []
_count = {"easy": 0, "medium": 0, "hard": 0}
_plan = {"easy": 40, "medium": 40, "hard": 20}
E, M, H = "easy", "medium", "hard"


def _sim_text(steps, unit_):
    """Step-by-step coordinates for the solution."""
    lines = ["Take the start as (0, 0), with east as +x and north as +y."]
    x, y, d = R2(), R2(), 0
    for kind, v in parse(steps):
        if kind == "face":
            d = v
        elif kind == "turn":
            d = (d + v) % 8
        else:
            ux, uy = unit(d)
            x, y = x + ux * v, y + uy * v
            lines.append(f"{num(v)} {unit_} {LOWER[DIRS[d]]}: now at ({r2s(x)}, {r2s(y)}).")
    return lines, x, y, d


def _sq(v):
    t = r2s(abs(_r2(v)))
    return f"({t})²" if ("√" in t or " " in t) else f"{t}²"


def _gap_text(x, y, unit_):
    parts = []
    if _r2(x).sign():
        parts.append(f"{r2s(abs(_r2(x)))} {unit_} {'east' if _r2(x).sign() > 0 else 'west'}")
    if _r2(y).sign():
        parts.append(f"{r2s(abs(_r2(y)))} {unit_} {'north' if _r2(y).sign() > 0 else 'south'}")
    return " and ".join(parts) if parts else "no gap at all"


def Q(level, text, options, solve, hints, solution, shortcut, wrong, sim=None, seconds=None, mistake=1):
    """options[0] is right; wrong = [why option 1, why option 2, why option 3]."""
    _count[level] += 1
    n = _count[level]
    p = level[0]
    if sim is None:
        last = _plan[level]
        sim = [f"{p}{n - 1 if n > 1 else n + 2}", f"{p}{n + 1 if n < last else n - 2}"]
    src = list(options)
    q = {
        "level": level,
        "text": text,
        "options": options,
        "answer": 0,
        "solve": lambda: solve(src),  # indices refer to the options as written; --balance remaps them itself
        "hints": hints,
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": mistake, "text": wrong[mistake - 1]},
        "distractors": {1: wrong[0], 2: wrong[1], 3: wrong[2]},
        "similar": sim,
    }
    if seconds:
        q["seconds"] = seconds
    QUESTIONS.append(q)


def _match_options(opts, ok):
    return {i for i, o in enumerate(opts) if ok(o)}


def solver(steps, ask, face=0, extra=None):
    """A solve(options) for a single walk.
    ask: 'dist' (from the start), 'dir' (of the end point from the start), 'back' (of the start from the end point),
         'facing' (at the end), 'dd' (distance and direction from the start)."""

    def solve(opts):
        x, y, d, _ = simulate(steps, face=face)
        s = sq_len(x, y)
        where = classify(x, y) or "start"
        if ask == "dist":
            return _match_options(opts, lambda o: s.b == 0 and read_length(o) == s.a)
        if ask == "dir":
            return _match_options(opts, lambda o: read_dir(o) == where)
        if ask == "back":
            back = classify(-x, -y) or "start"
            return _match_options(opts, lambda o: read_dir(o) == back)
        if ask == "facing":
            return _match_options(opts, lambda o: read_dir(o) == DIRS[d])
        if ask == "dd":
            return _match_options(opts, lambda o: s.b == 0 and read_length(o) == s.a and read_dir(o) == where)
        raise ValueError(ask)

    return solve


def _fmt_dist(sq, unit_):
    return f"{surd(sq)} {unit_}"


def auto_wrong(steps, ask, face=0):
    """Wrong answers from simulated mistakes: [(key, value, why), ...]. Values are squared lengths for distances
    and direction keys for directions."""
    x, y, d, length = simulate(steps, face=face)
    sx, sy, sd, _ = simulate(steps, swap=True, face=face)
    lx, ly, _, _ = simulate(steps, drop_last=True, face=face)
    out = []
    if ask in ("dist", "dd"):
        lg = legs(steps)
        absx = sum((abs(unit(dd)[0] * v) for dd, v in lg), R2())
        absy = sum((abs(unit(dd)[1] * v) for dd, v in lg), R2())
        bx, by = abs(_r2(x)), abs(_r2(y))
        big = bx if (bx - by).sign() >= 0 else by
        cands = [
            ("sum", _r2(length * length), "Added up every distance walked; the question asks for the straight-line distance from the start."),
            ("comp", (bx + by) * (bx + by), "Added the east-west gap and the north-south gap instead of using Pythagoras."),
            ("nolast", sq_len(lx, ly), "Left out the last part of the walk."),
            ("noopp", absx * absx + absy * absy, "Added distances walked in opposite directions instead of subtracting them."),
            ("big", big * big, "Kept only the larger of the two gaps and ignored the other."),
            ("diff", (bx - by) * (bx - by), "Subtracted the two gaps instead of combining them with Pythagoras."),
        ]
        out += [(k, v.a, why) for k, v, why in cands if v.b == 0 and v.a > 0]
    if ask in ("dir", "dd", "back"):
        flip = (lambda vx, vy: classify(-vx, -vy)) if ask == "back" else classify
        dirs = [
            ("swap", flip(sx, sy), "Turned the wrong way: a right turn was taken as a left turn (or the other way)."),
            ("opp", classify(-x, -y) if ask != "back" else classify(x, y),
             "Gave the direction the other way round (the start as seen from the end point)." if ask != "back"
             else "Gave the direction of the end point from the start, not the way back to the start."),
            ("nolast", flip(lx, ly), "Left out the last part of the walk."),
            ("ew", flip(-x, y), "Mixed up east and west."),
            ("ns", flip(x, -y), "Mixed up north and south."),
            ("lastleg", legs(steps)[-1][0] if legs(steps) else None,
             "Gave the direction of the last leg walked, not where the end point lies."),
            ("firstleg", legs(steps)[0][0] if legs(steps) else None, "Went by the first leg only."),
        ]
        out += [(k, v if isinstance(v, str) else DIRS[v], why) for k, v, why in dirs if v is not None]
    if ask == "facing":
        turns = [v for k, v in parse(steps) if k == "turn"]
        last = turns[-1] if turns else 0
        out += [("swap", DIRS[sd], "Turned the wrong way at a left or right turn."),
                ("opp", DIRS[(d + 4) % 8], "Gave the direction behind instead of the direction faced."),
                ("lastmissed", DIRS[(d - last) % 8], "Missed the last turn."),
                ("extra", DIRS[(d + last) % 8], "Counted the last turn twice."),
                ("ew", DIRS[(-d) % 8], "Mixed up east and west."),
                ("ns", DIRS[(4 - d) % 8], "Mixed up north and south.")]
    return out


DEFAULT_HINTS = {
    "dist": [["Draw the walk with north at the top.", "Draw a rough sketch, north up and east to the right.",
              "Mark the start, then each leg of the walk."],
             ["Cancel the legs that go in opposite directions.", "Keep one running total east-west and one north-south.",
              "Add up the east-west moves and the north-south moves separately."]],
    "dir": [["Sketch the walk: north up, east right.", "Mark the start and follow each turn carefully.",
             "Draw it, turning on the paper as the walker turns."],
            ["Only the net east-west and north-south movement matter.", "Work out where the end point is compared with the start.",
             "Is the end point east or west of the start? North or south?"]],
    "facing": [["Turn your own body along with the walker.", "Start from the first direction faced.",
                "Write down the facing after every turn."],
               ["A right turn moves the facing clockwise.", "Right is clockwise, left is anticlockwise.",
                "Each 90° turn moves a quarter of the way round the compass."]],
}


def W(level, intro, steps, ask, question, unit_="km", who="He", verb="walks", start="", pron="he", poss="his", seed=0,
      face=0, prefer=None, hints=None, shortcut=None, note="", sim=None, seconds=None, mistake=1, wrong_text=None):
    """A single-walk question; the walk text, options, check, solution and wrong options all come from `steps`."""
    walk = narrate(steps, who, verb=verb, unit_=unit_, start=start, pron=pron, seed=seed + 101 * len(QUESTIONS), poss=poss)
    text = (intro + " " if intro else "") + walk + "\n" + question
    x, y, d, _ = simulate(steps, face=face)
    s = sq_len(x, y)
    where = classify(x, y)
    trace, _, _, _ = _sim_text(steps, unit_)
    wrongs = auto_wrong(steps, ask, face=face)
    if prefer:
        wrongs.sort(key=lambda o: prefer.index(o[0]) if o[0] in prefer else len(prefer))
    gap = _gap_text(x, y, unit_)
    if ask == "dist":
        right = _fmt_dist(s.a, unit_)
        fmt = lambda v: _fmt_dist(v, unit_)
        end = (f"The end point is {gap} from the start.\n"
               + (f"Distance = √({_sq(x)} + {_sq(y)}) = {right}." if _r2(x).sign() and _r2(y).sign()
                  else f"Distance = {right}."))
        near = f"The net gap is {gap}."
        cut = "Cancel opposite legs first; then a right triangle (often 3-4-5 or 5-12-13) gives the distance."
    elif ask in ("dir", "back"):
        target = where if ask == "dir" else classify(-x, -y)
        right = NAME[target]
        fmt = lambda v: NAME[v]
        if ask == "dir":
            end = f"The end point is {gap} from the start, so it is to the {LOWER[where]} of the start."
        else:
            end = f"The end point is {gap} from the start, so the start lies to the {LOWER[target]} of the end point."
        near = f"Net movement: {gap}."
        cut = "Only the signs matter: net east or west, net north or south."
    elif ask == "dd":
        dist, dname = _fmt_dist(s.a, unit_), NAME[where]
        right = f"{dist} to the {dname}"
        dw = [w for w in wrongs if w[0] in ("sum", "comp", "noopp", "big", "diff", "nolast") and isinstance(w[1], F)
              and w[1] != s.a]
        rw = [w for w in wrongs if isinstance(w[1], str) and w[1] != where]
        if prefer:
            dw.sort(key=lambda o: prefer.index(o[0]) if o[0] in prefer else len(prefer))
            rw.sort(key=lambda o: prefer.index(o[0]) if o[0] in prefer else len(prefer))
        a, b = rw[0], dw[0]
        c_d = dw[1] if len(dw) > 1 else dw[0]
        c_r = rw[1] if len(rw) > 1 else rw[0]
        opts = [right, f"{dist} to the {NAME[a[1]]}", f"{_fmt_dist(b[1], unit_)} to the {dname}",
                f"{_fmt_dist(c_d[1], unit_)} to the {NAME[c_r[1]]}"]
        why = [f"Right distance, wrong direction. {a[2]}", f"Right direction, wrong distance. {b[2]}",
               f"Both parts wrong. {c_d[2]} {c_r[2]}"]
        if len(set(opts)) < 4:
            raise ValueError(f"dd options clash: {opts}")
        end = (f"The end point is {gap} from the start: to the {LOWER[where]}.\n"
               + (f"Distance = √({_sq(x)} + {_sq(y)}) = {dist}." if _r2(x).sign() and _r2(y).sign()
                  else f"Distance = {dist}."))
        hs = hints or ["Find the net east-west and north-south movement.", "The direction comes from the signs, the distance from Pythagoras.",
                       f"Net movement: {gap}."]
        solution = "\n".join(trace) + "\n" + end + (("\n" + note) if note else "")
        if wrong_text:
            why = [wrong_text.get(k, w) for k, w in zip(range(1, 4), why)]
        Q(level, text, opts, solver(steps, ask, face=face), hs, solution,
          shortcut or "Cancel opposite legs, then read the direction from the signs and the distance from a right triangle.",
          why, sim=sim, seconds=seconds, mistake=mistake)
        return
    elif ask == "facing":
        right = NAME[DIRS[d]]
        fmt = lambda v: NAME[v]
        end = f"Facing at the end: {LOWER[DIRS[d]]}."
        near = "Add up the turns: right is +, left is -."
        cut = "Add the turns as angles (right +, left -) and turn the first facing by the total."
        trace = _facing_trace(steps, face)
    else:
        raise ValueError(ask)
    seen, opts, why = {right}, [right], []
    for key, v, w in wrongs:
        t = fmt(v)
        if t not in seen:
            seen.add(t)
            opts.append(t)
            why.append(w)
        if len(opts) == 4:
            break
    if len(opts) < 4:
        raise ValueError(f"not enough distinct wrong options for: {intro[:40]}")
    if wrong_text:
        why = [wrong_text.get(k, w) for k, w in zip(range(1, 4), why)]
    kind = "dir" if ask == "back" else ask
    hs = hints or [DEFAULT_HINTS["dist" if kind == "dist" else kind][0][len(QUESTIONS) % 3],
                   DEFAULT_HINTS["dist" if kind == "dist" else kind][1][(len(QUESTIONS) // 3) % 3], near]
    solution = "\n".join(trace) + "\n" + end + (("\n" + note) if note else "")
    Q(level, text, opts, solver(steps, ask, face=face), hs, solution, shortcut or cut, why, sim=sim, seconds=seconds, mistake=mistake)


def _facing_trace(steps, face):
    d = face
    lines = [] if parse(steps)[0][0] == "face" else [f"Start facing {LOWER[DIRS[d]]}."]
    for kind, v in parse(steps):
        if kind == "face":
            d = v
            lines.append(f"Faces {LOWER[DIRS[d]]}.")
        elif kind == "turn":
            d = (d + v) % 8
            how = "turns back" if v == 4 else f"turns {abs(v) * 45}° {'right' if v > 0 else 'left'}"
            lines.append(f"{how.capitalize()}: now facing {LOWER[DIRS[d]]}.")
    return lines


# ------------------------------------------------------------------------------------------------ other kinds

SIDES = {0: "front", 2: "right", 4: "behind", 6: "left"}  # where the shadow falls, as the option words say it


def shadow_solver(sun, clue_side, turns, ask):
    """Try every facing. sun: 'E' (morning) or 'W' (evening). clue_side: where the shadow falls at first, relative to
    the person (0 front, 2 right, 4 behind, 6 left). turns: steps after that (only turns matter).
    ask: 'start' (first facing), 'end' (facing after the turns) or 'side' (where the shadow falls at the end)."""
    shadow = (DIRS.index(sun) + 4) % 8

    def solve(opts):
        found = set()
        for f in range(0, 8, 2):
            if (shadow - f) % 8 != clue_side:
                continue
            _, _, d, _ = simulate(turns, face=f) if turns else (0, 0, f, 0)
            if ask == "start":
                found.add(DIRS[f])
            elif ask == "end":
                found.add(DIRS[d])
            else:
                found.add(SIDES[(shadow - d) % 8])
        if len(found) != 1:
            return set()
        (val,) = found
        if ask == "side":
            return {i for i, o in enumerate(opts) if re.search(rf"\b{val}\b", o.lower())}
        return {i for i, o in enumerate(opts) if read_dir(o) == val}

    return solve


def place(facts):
    """facts: [(A, dir, dist, B)] = A is dist units in direction dir from B (dir may be 'NE' etc.).
    -> {name: (x, y)}, placing the first B at the origin; raises if two facts disagree."""
    pts = {facts[0][3]: (R2(), R2())}
    todo = list(facts)
    while todo:
        progress = False
        for fct in list(todo):
            a, dname, dist, b = fct
            ux, uy = unit(DIRS.index(dname))
            if b in pts and a not in pts:
                pts[a] = (pts[b][0] + ux * F(dist), pts[b][1] + uy * F(dist))
            elif a in pts and b not in pts:
                pts[b] = (pts[a][0] - ux * F(dist), pts[a][1] - uy * F(dist))
            elif a in pts and b in pts:
                if not (pts[a][0] == pts[b][0] + ux * F(dist) and pts[a][1] == pts[b][1] + uy * F(dist)):
                    raise ValueError(f"inconsistent fact {fct}")
            else:
                continue
            todo.remove(fct)
            progress = True
        if not progress:
            raise ValueError(f"cannot place {todo}")
    return pts


def pts_solver(build, ask, a, b):
    """ask about point a relative to point b: 'dist', 'dir' (a from b) or 'dd'. build() -> {name: (x, y)}."""

    def solve(opts):
        pts = build()
        x, y = pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]
        s = sq_len(x, y)
        where = classify(x, y) or "start"
        if ask == "dist":
            return {i for i, o in enumerate(opts) if s.b == 0 and read_length(o) == s.a}
        if ask == "dir":
            return {i for i, o in enumerate(opts) if read_dir(o) == where}
        return {i for i, o in enumerate(opts) if s.b == 0 and read_length(o) == s.a and read_dir(o) == where}

    return solve


def walkers(starts=None, **walks):
    """build() for people walking from the origin (or from starts[name] = (x, y))."""

    def build():
        out = {"O": (R2(), R2())}
        for name, steps in walks.items():
            x, y, _, _ = simulate(steps)
            sx, sy = (starts or {}).get(name, (0, 0))
            out[name] = (x + sx, y + sy)
        return out

    return build


def compass_maps(clues):
    """Every relabelling of the compass that keeps it a compass (rotation, maybe a mirror image) and fits the clues
    {old: new}."""
    out = []
    for sgn in (1, -1):
        for r in range(8):
            mp = {d: DIRS[(sgn * DIRS.index(d) + r) % 8] for d in DIRS}
            if all(mp[o] == n for o, n in clues.items()):
                out.append(mp)
    return out


def compass_solver(clues, asked, inverse=False):
    """'If <clues>, what does <asked> become?' (or, inverse, which direction becomes <asked>)."""

    def solve(opts):
        vals = set()
        for mp in compass_maps(clues):
            vals.add({v: k for k, v in mp.items()}[asked] if inverse else mp[asked])
        if len(vals) != 1:
            return set()
        (v,) = vals
        return {i for i, o in enumerate(opts) if read_dir(o) == v}

    return solve


def coded_facts(expr, codes):
    """'A @ B # C' with codes {'@': ('N', 4), ...}: A is 4 north of B, B is ... of C."""
    tok = expr.split()
    return [(tok[k - 1], codes[tok[k]][0], codes[tok[k]][1], tok[k + 1]) for k in range(1, len(tok), 2)]


def more_solver(steps, extra_dir, goal):
    """'How much further must he walk <extra_dir> so that he is <goal> of the start?' Tries every option's distance.
    goal: a direction key ('N', 'NE', ...) meaning exactly on that line (for 'NE': as far east as north)."""

    def solve(opts):
        good = set()
        for i, o in enumerate(opts):
            sq = read_length(o)
            if sq is None:
                continue
            m = re.match(r"^\s*(\d+(?:\.\d+)?(?:/\d+)?)", o)
            dist = F(m.group(1))
            x, y, _, _ = simulate(steps + f" {extra_dir} {dist}")
            ux, uy = unit(DIRS.index(goal))
            # on the ray from the start in direction goal: (x, y) = t * (ux, uy) with t > 0
            if goal in ("N", "S"):
                ok = x.sign() == 0 and y.sign() == uy.sign()
            elif goal in ("E", "W"):
                ok = y.sign() == 0 and x.sign() == ux.sign()
            else:
                ok = x.sign() == ux.sign() and y.sign() == uy.sign() and abs(x) == abs(y)
            if ok:
                good.add(i)
        return good

    return solve


# ---------------------------------------------------------------------------------------------------------- easy

W(E, "Ravi goes for a walk before his college opens.", "N 4 R 3", "dist",
  "How far is Ravi from his house now?", who="He", start="leaves his house and")

W(E, "Priya cycles out of her hostel gate on a Sunday morning.", "E 6 L 8", "dist",
  "What is the straight-line distance between Priya and the hostel gate?", who="She", verb="cycles", pron="she", poss="her")

W(E, "A food delivery rider in Pune picks up an order at a restaurant.", "S 12 L 5", "dist",
  "How far is the rider from the restaurant when the order is handed over?", who="The rider", verb="rides")

W(E, "Kabir is a security guard on his round of a factory compound.", "W 30 R 40", "dist",
  "How far is Kabir from the main gate at the end of the round?", who="Starting at the main gate, he", unit_="m")

W(E, "Meera is looking for a medical shop in a new town.", "N 10 R 6 R 4", "dist",
  "How far is she from where she started?", who="She", pron="she", poss="her", prefer=["sum", "comp", "big"])

W(E, "During a school treasure hunt, Arjun follows the clue card.", "E 7 L 4 L 7", "dist",
  "How far is Arjun from his starting point?", who="He", unit_="m", prefer=["sum", "nolast", "noopp"])

W(E, "A tractor leaves a farmhouse near Nashik.", "S 3 R 4 R 6", "dist",
  "How far is the tractor from the farmhouse now?", who="It", verb="moves", pron="it", poss="its")

W(E, "Sana jogs around her housing society.", "N 8 L 6 L 16", "dist",
  "How far is Sana from where she began?", who="She", verb="jogs", pron="she", poss="her", unit_="m")

W(E, "A boy is sent to buy milk from the dairy.", "W 15 L 12 L 10", "dist",
  "How far is he from home when he reaches the dairy?", who="He", unit_="m", start="leaves home and")

W(E, "Imran drives out of the parking lot of a mall in Hyderabad.", "E 2 L 3 R 2", "dist",
  "How far is Imran from the parking lot?", who="He", verb="drives")

W(E, "A drone is being tested on an open ground.", "N 9 R 12 R 18", "dist",
  "How far is the drone from the launch point (ignore height)?", who="The drone", verb="flies", pron="it", poss="its", unit_="m")

W(E, "A cricket coach makes a player run between markers.", "S 20 L 15 L 20", "dist",
  "How far is the player from the first marker at the end?", who="The player", verb="runs", unit_="m", prefer=["sum", "noopp", "nolast"])

W(E, "Neha leaves her office for lunch.", "N 6 R 4", "dir",
  "In which direction is Neha from her office?", who="She", pron="she", poss="her")

W(E, "A postman starts his delivery round from the post office.", "E 5 R 3 R 8", "dir",
  "In which direction is the postman from the post office now?", who="He")

W(E, "Tara goes to the stationery shop.", "S 4 L 6 L 10", "dir",
  "In which direction is the shop from Tara's house, if the walk ends at the shop?", who="She", pron="she", poss="her",
  start="leaves her house and")

W(E, "Vikram walks around a lake in Bhopal.", "W 3 R 5 R 3", "dir",
  "In which direction is Vikram from his starting point?", who="He", prefer=["swap", "opp", "ew", "ns"])

W(E, "Rohini is out on an evening walk.", "N 2 L 7 L 5", "dir",
  "In which direction is she from the starting point now?", who="She", pron="she", poss="her")

W(E, "An autorickshaw leaves the railway station.", "E 10 L 10 L 15", "dir",
  "In which direction is the autorickshaw from the station?", who="It", verb="drives", pron="it", poss="its")

W(E, "Kunal searches for his lost cricket ball.", "S 8 R 3 R 8", "dir",
  "In which direction is Kunal from where he started?", who="He", unit_="m", prefer=["swap", "opp", "nolast"])

W(E, "A tea seller pushes his cart from his home.", "N 5 R 5 R 10", "dir",
  "In which direction is the cart from his home now?", who="He")

W(E, "Pooja goes to meet a friend.", "E 4 L 4", "back",
  "In which direction must Pooja walk to go straight back to her starting point?", who="She", pron="she", poss="her")

W(E, "A school bus leaves the school gate.", "S 6 R 2", "back",
  "Which way must the bus head to go straight back to the school gate?", who="It", verb="drives", pron="it", poss="its")

W(E, "Sameer takes a stroll in a park.", "N 3 L 8 R 3", "back",
  "In which direction should Sameer walk to return straight to where he began?", who="He", unit_="m")

W(E, "Anil follows directions to a friend's new flat.", "N 5 R 3 L 2 L 1", "facing",
  "Which direction is Anil facing at the end?", who="He", unit_="m")

W(E, "On the parade ground during an NCC drill,", "E L L L", "facing",
  "Which direction does the cadet face after the three turns?", who="a cadet")

W(E, "Gita walks to the bus stop.", "S 10 R 4 R 6 R", "facing",
  "Which direction is Gita facing now?", who="She", pron="she", poss="her", unit_="m")

W(E, "Rahul stands at the window of his room.", "W U R", "facing",
  "Which direction is Rahul facing now?", who="He")

W(E, "In a yoga class, the instructor asks everyone to change position.", "N R45 R", "facing",
  "Which direction is Divya facing at the end?", who="Divya", pron="she", poss="her")

W(E, "At a Republic Day rehearsal, a soldier gets three commands.", "W R R R45", "facing",
  "Which direction is the soldier facing after these turns?", who="He")

Q(E, "Early one morning, Ajay walks along a road with his shadow falling exactly behind him. Which direction is he walking in?",
  ["East", "West", "North", "South"],
  shadow_solver("E", 4, "", "start"),
  ["In the morning the sun rises in the east.", "A shadow falls on the side away from the sun.", "If the shadow is behind him, the sun is in front of him."],
  "In the morning the sun is in the east, so shadows fall towards the west.\nAjay's shadow is behind him, so he faces away from the west: he walks towards the east.",
  "Morning shadow points west; evening shadow points east.",
  ["Gave the direction of the shadow, not of the walk.",
   "Took the shadow as falling to one side.",
   "Took the shadow as falling to the other side."])

Q(E, "One evening, Kavya stands in a field and notices that her shadow falls exactly to her right. Which direction is she facing?",
  ["North", "South", "East", "West"],
  shadow_solver("W", 2, "", "start"),
  ["In the evening the sun is in the west.", "So shadows point east.", "Her right hand is towards the east: which way is she facing?"],
  "In the evening the sun is in the west, so shadows fall towards the east.\nThe shadow is on her right, so east is on her right: she is facing north.",
  "Facing north, east is on the right.",
  ["Put east on the left instead of the right.",
   "Gave the direction of the shadow.",
   "Gave the direction of the sun."])

Q(E, "At 7 am, Mohan stands with his shadow falling to his left. He then turns right. Where does his shadow fall now?",
  ["Behind him", "In front of him", "To his left", "To his right"],
  shadow_solver("E", 6, "R", "side"),
  ["At 7 am the shadow points west.", "Shadow on his left means west is on his left, so he faces north.", "After a right turn he faces east."],
  "At 7 am the sun is in the east and the shadow points west.\nWest on his left means he is facing north. After turning right he faces east, so the west-pointing shadow is behind him.",
  "Turning right by 90° moves the shadow from his left to behind him.",
  ["Turned the shadow along with him.",
   "Forgot that he turned.",
   "Turned the wrong way."])

Q(E, "Late in the afternoon, Ravi and Sita stand facing each other. Ravi's shadow falls exactly to his left. Which direction is Sita facing?",
  ["North", "South", "East", "West"],
  shadow_solver("W", 6, "U", "end"),
  ["Late afternoon: the sun is in the west and shadows point east.", "East is on Ravi's left, so Ravi faces south.", "Sita faces Ravi, so she faces the opposite way."],
  "In the late afternoon shadows point east. East is on Ravi's left, so Ravi faces south.\nSita faces him, so she faces north.",
  "Two people facing each other face opposite directions.",
  ["Gave Ravi's direction instead of Sita's.",
   "Gave the direction of the shadow.",
   "Gave the direction of the sun."])

Q(E, "The library is 4 km north of the bus stand. The post office is 3 km east of the library. How far is the post office from the bus stand?",
  ["5 km", "7 km", "1 km", "12 km"],
  pts_solver(lambda: place([("L", "N", 4, "B"), ("P", "E", 3, "L")]), "dist", "P", "B"),
  ["Put the bus stand at the origin.", "The post office is 3 km east and 4 km north of it.", "Use a 3-4-5 triangle."],
  "Bus stand (0, 0); library (0, 4); post office (3, 4).\nDistance = √(3² + 4²) = 5 km.",
  "3, 4, 5 is the commonest right triangle in these questions.",
  ["Added the two distances.",
   "Subtracted the two distances.",
   "Multiplied the two distances."])

Q(E, "Village A is 6 km west of village B. Village C is 6 km south of village B. In which direction is C from A?",
  ["South-East", "North-West", "South-West", "North-East"],
  pts_solver(lambda: place([("A", "W", 6, "B"), ("C", "S", 6, "B")]), "dir", "C", "A"),
  ["Put B at the origin.", "A is at (-6, 0) and C at (0, -6).", "From A, C is to the east and to the south."],
  "B (0, 0); A (-6, 0); C (0, -6).\nFrom A to C: 6 km east and 6 km south, so C is south-east of A.",
  "From A, read the direction you would travel to reach C.",
  ["Gave the direction of A from C.",
   "Mixed up east and west.",
   "Mixed up north and south."])

Q(E, "P is 10 m east of Q. R is 10 m north of P. S is 10 m west of R. In which direction is S from Q?",
  ["North", "East", "North-East", "South"],
  pts_solver(lambda: place([("P", "E", 10, "Q"), ("R", "N", 10, "P"), ("S", "W", 10, "R")]), "dir", "S", "Q"),
  ["Put Q at the origin.", "P (10, 0), R (10, 10), S (0, 10).", "S is straight above Q."],
  "Q (0, 0); P (10, 0); R (10, 10); S (0, 10).\nS is 10 m north of Q.",
  "The east and west moves cancel; only the 10 m north is left.",
  ["Stopped at P.",
   "Stopped at R.",
   "Mixed up north and south."])

Q(E, "A temple is 8 km south of a school. A market is 6 km east of the temple. How far is the market from the school?",
  ["10 km", "14 km", "2 km", "√28 km"],
  pts_solver(lambda: place([("T", "S", 8, "Sc"), ("Mk", "E", 6, "T")]), "dist", "Mk", "Sc"),
  ["Put the school at the origin.", "The market is 6 km east and 8 km south of it.", "6-8-10 is twice 3-4-5."],
  "School (0, 0); temple (0, -8); market (6, -8).\nDistance = √(6² + 8²) = √100 = 10 km.",
  "6-8-10 is a doubled 3-4-5.",
  ["Added the two distances.",
   "Subtracted the two distances.",
   "Subtracted the squares instead of adding them."])

Q(E, "Ram's house is 2 km east of the bank, and Shyam's house is 2 km west of the same bank. How far apart are the two houses?",
  ["4 km", "2 km", "0 km", "2√2 km"],
  pts_solver(lambda: place([("R", "E", 2, "B"), ("S", "W", 2, "B")]), "dist", "R", "S"),
  ["The bank is between the houses.", "They are on one east-west line.", "Add the two 2 km gaps."],
  "Bank (0, 0); Ram (2, 0); Shyam (-2, 0).\nThe houses are 4 km apart.",
  "Points on opposite sides of a common point: add the distances.",
  ["Gave only one house's distance from the bank.",
   "Thought the opposite directions cancel each other.",
   "Used Pythagoras for two points on one straight line."])

Q(E, "Asha and Bina start from the same tea stall. Asha walks 3 km north and Bina walks 4 km east. How far apart are they now?",
  ["5 km", "7 km", "1 km", "12 km"],
  pts_solver(walkers(A="N 3", B="E 4"), "dist", "A", "B"),
  ["Put the tea stall at the origin.", "Asha (0, 3), Bina (4, 0).", "The gap is the long side of a right triangle."],
  "Asha is at (0, 3) and Bina at (4, 0).\nDistance = √(4² + 3²) = 5 km.",
  "Paths at right angles: use Pythagoras on the two distances.",
  ["Added the two walks.",
   "Subtracted the two walks.",
   "Multiplied the two walks."])

Q(E, "Two friends leave a college gate together. One walks 6 km north and the other walks 2 km south. How far apart are they?",
  ["8 km", "4 km", "2√10 km", "6 km"],
  pts_solver(walkers(A="N 6", B="S 2"), "dist", "A", "B"),
  ["They walk in opposite directions.", "One is 6 km on one side of the gate, the other 2 km on the other side.", "Add the distances."],
  "One friend is at (0, 6) and the other at (0, -2): 8 km apart.",
  "Opposite directions: add.",
  ["Subtracted, as if they walked the same way.",
   "Used Pythagoras for walks along one line.",
   "Gave only the longer walk."])

# ---------------------------------------------------------------------------------------------------------- medium

W(M, "Harish is trying to find a friend's farmhouse outside Mysuru.", "N 10 R 5 R 4 L 3 R 6", "dist",
  "How far is he from where he started?", who="He", verb="drives", prefer=["sum", "nolast", "comp"])

W(M, "A ward boy carries files across a large hospital campus.", "E 12 L 6 L 4 R 3 L 8", "dist",
  "At the end, how far is he from the room where he started?", who="He", unit_="m", prefer=["sum", "comp", "nolast"])

W(M, "Lakshmi takes a long route home from the vegetable market.", "S 7 L 9 L 3 R 3 L 12", "dist",
  "How far is she from the market at the end?", who="She", pron="she", poss="her", prefer=["sum", "comp", "noopp"])

W(M, "A surveyor marks points on a plot of land.", "W 25 R 10 R 15 L 30", "dist",
  "How far is the last point from the first?", who="Starting from the first point, she", pron="she", poss="her", unit_="m",
  prefer=["sum", "comp", "nolast"])

W(M, "Arif walks around his neighbourhood looking for his cat.", "N 3 R 4 R 6 R 8 R 3", "dist",
  "How far is Arif from his door when he finds the cat?", who="He", start="steps out of his door and", unit_="m",
  prefer=["sum", "noopp", "nolast"])

W(M, "Swati goes from her hostel to the exam centre.", "E 2.5 L 4 L 5.5 L 8", "dist",
  "How far is the exam centre from the hostel in a straight line?", who="She", pron="she", poss="her",
  prefer=["sum", "comp", "nolast"])

W(M, "A traffic police jeep patrols the roads of a planned city.", "S 15 R 20 R 30 R 20 R 5", "dist",
  "How far is the jeep from its starting point when the patrol ends?", who="It", verb="drives", pron="it", poss="its",
  prefer=["sum", "noopp", "nolast"])

W(M, "Gaurav goes for a long walk on the beach road in Chennai.", "N 6 L 4 L 9 L 7 R 2", "dir",
  "In which direction is Gaurav from his starting point now?", who="He", prefer=["swap", "nolast", "opp"])

W(M, "A courier van makes a few stops in an industrial area.", "E 8 R 5 R 12 R 9 L 4", "dir",
  "In which direction is the van from the warehouse it started from?", who="It", verb="drives", pron="it", poss="its",
  prefer=["swap", "opp", "nolast"])

W(M, "Mahima loses her way in a new campus.", "W 4 L 6 L 9 R 2 R 3", "dir",
  "In which direction is she from the gate she entered?", who="She", pron="she", poss="her", unit_="m",
  prefer=["swap", "nolast", "opp"])

W(M, "A street dog follows a boy home from school.", "S 5 L 5 L 10 L 10 L 3", "dir",
  "In which direction is the boy's home from the school?", who="Leaving the school gate, the boy", unit_="m",
  note="The walk ends at the boy's home.", prefer=["swap", "opp", "nolast"])

W(M, "Deepak goes cycling one Sunday.", "N 7 R 7 R 3 L 2", "back",
  "Which way must he cycle to return straight to his starting point?", who="He", verb="cycles", prefer=["opp", "swap", "nolast"])

W(M, "A delivery robot is tested in a warehouse.", "E 4 R135 3 L45", "facing",
  "Which direction is the robot facing at the end?", who="It", verb="moves", pron="it", poss="its", unit_="m")

W(M, "In a dance practice, Ritu changes her position three times.", "S L45 L U", "facing",
  "Which direction is Ritu facing at the end?", who="She", pron="she", poss="her")

W(M, "The needle of a broken compass in a science lab moves twice.", "W R135 R135", "facing",
  "Which direction does the needle point at the end?", who="It", pron="it", poss="its")

W(M, "Kishore walks through a maze at a fair.", "N 2 L135 3 R 4", "facing",
  "Which direction is Kishore facing when he stops?", who="He", unit_="m")

W(M, "A camera on a pole turns on a timer.", "NE R R45", "facing",
  "Which direction does the camera face after both turns?", who="It", pron="it", poss="its")

W(M, "Anjali goes out to buy flowers for a puja.", "N 8 R 6", "dd",
  "How far, and in which direction, is Anjali from her house?", who="She", pron="she", poss="her", start="leaves her house and")

W(M, "A fishing boat leaves a jetty in Kochi.", "W 9 L 8 L 3", "dd",
  "Where is the boat now with respect to the jetty?", who="It", verb="sails", pron="it", poss="its")

W(M, "Prakash jogs around a sports complex.", "E 15 R 4 R 3 L 4 R 4", "dd",
  "Where is Prakash at the end, with respect to where he began?", who="He", verb="jogs", unit_="m")

W(M, "Rekha walks from her office to a bank.", "S 6 L 3 L 14 R 3", "dd",
  "Where is the bank with respect to her office?", who="She", pron="she", poss="her", note="The walk ends at the bank.")

W(M, "A scooter rider takes a detour because of road work.", "N 5 L 12 L 10 L 7", "dd",
  "Where is the rider at the end, with respect to the starting point?", who="He", verb="rides")

Q(M, "In the morning, Farhan stands with his shadow falling in front of him. He then turns right, turns right again, and then turns left. "
     "Which direction is he facing now?",
  ["North", "South", "East", "West"],
  shadow_solver("E", 0, "R R L", "end"),
  ["Morning shadows point west.", "Shadow in front: he faces west.", "Right, right, left from west."],
  "Morning: the sun is in the east, so shadows point west. The shadow is in front, so Farhan faces west.\n"
  "Right: north. Right: east. Left: north.",
  "Two rights and a left add up to one right turn: west turned right is north.",
  ["Turned the wrong way at a turn.",
   "Took the first facing as east (towards the sun).",
   "Stopped after the first two turns."])

Q(M, "One evening, Nisha's shadow falls exactly behind her. She then turns to her right. Where does her shadow fall now?",
  ["To her right", "To her left", "In front of her", "Behind her"],
  shadow_solver("W", 4, "R", "side"),
  ["Evening shadows point east.", "Shadow behind her: she faces west.", "After turning right she faces north. Where is east?"],
  "Evening: the sun is in the west, so shadows point east. The shadow is behind her, so she faces west.\n"
  "After a right turn she faces north, and east is on her right: the shadow falls to her right.",
  "Facing north, east is on the right.",
  ["Turned the wrong way.",
   "Took the shadow as pointing west in the evening.",
   "Forgot that she turned."])

Q(M, "At sunrise, Varun stands with his shadow to his right. He turns left and then left again. Which direction is he facing now?",
  ["North", "South", "East", "West"],
  shadow_solver("E", 2, "L L", "end"),
  ["At sunrise shadows point west.", "West on his right: he faces south.", "Two left turns make an about-turn."],
  "At sunrise the shadow points west. West is on his right, so Varun faces south.\nTwo left turns turn him round: he faces north.",
  "Two left turns (or two right turns) = about-turn.",
  ["Did not turn him round.",
   "Took east as being on his right.",
   "Made only one turn."])

Q(M, "In the evening, Om and Raj stand back to back. Om's shadow falls in front of him. Raj then turns to his right. Which direction is Raj facing now?",
  ["North", "South", "East", "West"],
  shadow_solver("W", 0, "U R", "end"),
  ["Evening shadows point east.", "Om's shadow is in front, so Om faces east.", "Raj, back to back with Om, faces west; then he turns right."],
  "Evening: shadows point east. Om's shadow is in front of him, so Om faces east.\nRaj stands back to back, so he faces west; after a right turn he faces north.",
  "Back to back = opposite directions.",
  ["Turned Raj the wrong way.",
   "Gave Om's direction.",
   "Forgot Raj's turn."])

Q(M, "A is 3 km north of B. C is 4 km east of B. D is 3 km north of C. How far is D from A, and in which direction?",
  ["4 km to the East", "4 km to the West", "5 km to the East", "3 km to the North"],
  pts_solver(lambda: place([("A", "N", 3, "B"), ("C", "E", 4, "B"), ("D", "N", 3, "C")]), "dd", "D", "A"),
  ["Put B at the origin.", "A (0, 3), C (4, 0), D (4, 3).", "D and A are on one east-west line."],
  "B (0, 0); A (0, 3); C (4, 0); D (4, 3).\nD is 4 km east of A.",
  "A and D are both 3 km north of the line B-C, so the gap is just B to C.",
  ["Gave the direction of A from D.",
   "Used the diagonal from A to C instead.",
   "Gave the gap between C and D."])

Q(M, "P is 5 m west of Q. R is 12 m south of P. S is 5 m east of R. How far is S from P, and in which direction?",
  ["13 m to the South-East", "13 m to the South-West", "12 m to the South", "17 m to the South-East"],
  pts_solver(lambda: place([("P", "W", 5, "Q"), ("R", "S", 12, "P"), ("S", "E", 5, "R")]), "dd", "S", "P"),
  ["Put Q at the origin.", "P (-5, 0), R (-5, -12), S (0, -12).", "From P, S is 5 m east and 12 m south."],
  "Q (0, 0); P (-5, 0); R (-5, -12); S (0, -12).\nFrom P to S: 5 m east and 12 m south.\nDistance = √(5² + 12²) = 13 m, to the south-east.",
  "5-12-13 is another common triangle.",
  ["Mixed up east and west.",
   "Gave S from Q instead of from P.",
   "Added the two gaps instead of using Pythagoras."])

Q(M, "The hospital is 6 km south of the stadium. The college is 8 km west of the hospital, and the mall is 6 km north of the college. "
     "How far is the mall from the stadium, and in which direction?",
  ["8 km to the West", "8 km to the East", "10 km to the North-West", "20 km to the West"],
  pts_solver(lambda: place([("H", "S", 6, "St"), ("C", "W", 8, "H"), ("Ml", "N", 6, "C")]), "dd", "Ml", "St"),
  ["Put the stadium at the origin.", "Hospital (0, -6), college (-8, -6), mall (-8, 0).", "The north and south moves cancel."],
  "Stadium (0, 0); hospital (0, -6); college (-8, -6); mall (-8, 0).\nThe mall is 8 km west of the stadium.",
  "The 6 km south and 6 km north cancel: only 8 km west is left.",
  ["Gave the direction of the stadium from the mall.",
   "Used the distance from the stadium to the college.",
   "Added all three distances."])

Q(M, "K is 2 km east of L. M is 2 km north of L, and N is 2 km west of M. In which direction is K from N?",
  ["South-East", "North-West", "North-East", "East"],
  pts_solver(lambda: place([("K", "E", 2, "L"), ("M", "N", 2, "L"), ("N", "W", 2, "M")]), "dir", "K", "N"),
  ["Put L at the origin.", "K (2, 0), M (0, 2), N (-2, 2).", "From N to K: 4 km east and 2 km south."],
  "L (0, 0); K (2, 0); M (0, 2); N (-2, 2).\nFrom N to K: 4 km east and 2 km south, so K is south-east of N.",
  "Read the direction from the point you stand at (N) to the point asked about (K).",
  ["Gave the direction of N from K.",
   "Mixed up north and south.",
   "Ignored the 2 km north-south gap."])

Q(M, "A flagpole is 9 m north of a tree, and a bench is 12 m west of the tree. What is the distance between the flagpole and the bench?",
  ["15 m", "21 m", "3 m", "√63 m"],
  pts_solver(lambda: place([("F", "N", 9, "T"), ("B", "W", 12, "T")]), "dist", "F", "B"),
  ["Put the tree at the origin.", "Flagpole (0, 9), bench (-12, 0).", "9-12-15 is a scaled 3-4-5."],
  "Tree (0, 0); flagpole (0, 9); bench (-12, 0).\nDistance = √(9² + 12²) = √225 = 15 m.",
  "9-12-15 = 3 x (3-4-5).",
  ["Added the two distances.",
   "Subtracted the two distances.",
   "Subtracted the squares instead of adding them."])

Q(M, "A tower is 5 km east of a temple. A lake is 5 km south of the tower, and a well is 10 km west of the lake. In which direction is the well from the temple?",
  ["South-West", "North-East", "South-East", "West"],
  pts_solver(lambda: place([("Tw", "E", 5, "Te"), ("L", "S", 5, "Tw"), ("Wl", "W", 10, "L")]), "dir", "Wl", "Te"),
  ["Put the temple at the origin.", "Tower (5, 0), lake (5, -5), well (-5, -5).", "The well is west and south of the temple."],
  "Temple (0, 0); tower (5, 0); lake (5, -5); well (-5, -5).\nThe well is 5 km west and 5 km south of the temple: south-west.",
  "10 km west from a point 5 km east leaves you 5 km west.",
  ["Gave the temple from the well.",
   "Did not see that the 10 km west carries past the temple.",
   "Ignored the 5 km south."])

Q(M, "Kiran and Manoj start from the same bus stop. Kiran walks 4 km north and then 3 km east. Manoj walks 4 km south and then 3 km east. "
     "How far apart are they now?",
  ["8 km", "10 km", "6 km", "14 km"],
  pts_solver(walkers(A="N 4 R 3", B="S 4 L 3"), "dist", "A", "B"),
  ["Kiran ends at (3, 4).", "Manoj ends at (3, -4).", "Both are 3 km east: only the north-south gap counts."],
  "Kiran: (0, 4) then (3, 4). Manoj: (0, -4) then (3, -4).\nThey are both 3 km east, so they are 4 + 4 = 8 km apart.",
  "Equal east moves cancel; add the two north-south parts.",
  ["Used Pythagoras with 6 and 8 as if they had gone opposite ways east-west.",
   "Added the east moves as a gap between them.",
   "Added every distance walked by both."])

Q(M, "From the same corner, Alka walks 4 km east and then 6 km north, while Bela walks 4 km west. How far apart are they?",
  ["10 km", "14 km", "6 km", "2√13 km"],
  pts_solver(walkers(A="E 4 L 6", B="W 4"), "dist", "A", "B"),
  ["Alka ends at (4, 6).", "Bela ends at (-4, 0).", "The gaps are 8 km east-west and 6 km north-south."],
  "Alka is at (4, 6), Bela at (-4, 0).\nGap: 8 km east-west and 6 km north-south. Distance = √(8² + 6²) = 10 km.",
  "6-8-10 again.",
  ["Added the gaps instead of using Pythagoras.",
   "Forgot that Bela went the other way, so the east-west gap is 8, not 0.",
   "Measured Alka from the corner and ignored Bela."])

Q(M, "Two scouts leave the camp together. Scout A walks 3 km north and then turns left and walks 5 km. Scout B walks 3 km south and then turns right and walks 5 km. "
     "In which direction is A from B?",
  ["North", "South", "North-West", "East"],
  pts_solver(walkers(A="N 3 L 5", B="S 3 R 5"), "dir", "A", "B"),
  ["A: left from north is west, so A ends at (-5, 3).", "B: right from south is west, so B ends at (-5, -3).", "They line up north-south."],
  "A: 3 km north, then left (west) 5 km: (-5, 3).\nB: 3 km south, then right (west) 5 km: (-5, -3).\nA is 6 km north of B.",
  "Left from north and right from south both point west.",
  ["Gave B's direction from A.",
   "Took both turns as giving opposite directions east and west.",
   "Mixed up the turn for the scout facing south."])

Q(M, "Bus depot Q is 10 km east of bus depot P. A bus leaves P and goes 3 km north. Another bus leaves Q, goes 3 km north and then 4 km west. "
     "How far apart are the two buses?",
  ["6 km", "4 km", "10 km", "14 km"],
  pts_solver(walkers(starts={"B": (10, 0)}, A="N 3", B="N 3 L 4"), "dist", "A", "B"),
  ["Put P at the origin and Q at (10, 0).", "First bus (0, 3), second bus (6, 3).", "Same north distance: just subtract."],
  "P (0, 0), Q (10, 0). The first bus is at (0, 3); the second goes to (10, 3), then (6, 3).\nThey are 6 km apart.",
  "Both went 3 km north, so only the east-west gap matters: 10 - 4.",
  ["Gave the 4 km the second bus drove west.",
   "Used the distance between the depots.",
   "Added the 4 km to the 10 km."])

Q(M, "Suresh walks 5 km north and then 3 km east. How much further must he walk east to be exactly north-east of his starting point?",
  ["2 km", "5 km", "3 km", "8 km"],
  more_solver("N 5 R 3", "E", "NE"),
  ["Exactly north-east means as far east as north.", "He is 5 km north and 3 km east.", "He needs 5 km east in all."],
  "Exactly north-east of the start means the east gap equals the north gap.\nHe is 5 km north and 3 km east, so he needs 5 - 3 = 2 km more east.",
  "On the north-east line, east = north.",
  ["Gave the total east distance needed, not the extra.",
   "Repeated the east distance already walked.",
   "Added the two distances."])

Q(M, "Lata walks 6 km west and then 9 km south. How far must she now walk west to be exactly south-west of her starting point?",
  ["3 km", "9 km", "6 km", "15 km"],
  more_solver("W 6 L 9", "W", "SW"),
  ["South-west exactly: west gap = south gap.", "She is 6 km west and 9 km south.", "She needs 9 km west in all."],
  "Exactly south-west means the west gap equals the south gap: 9 km.\nShe has gone 6 km west, so she needs 3 km more.",
  "On the south-west line, west = south.",
  ["Gave the total west distance needed.",
   "Repeated the west distance already walked.",
   "Added the two distances."])

W(M, "Mohit wanders through the lanes of an old bazaar.", "S 4 R 6 R 10 L 6", "back",
  "In which direction must he walk to reach his starting point by the shortest path?", who="He", unit_="m", prefer=["opp", "swap", "nolast"])

W(M, "An NCC cadet does a map-reading exercise.", "E 0.9 L 1.2", "dist",
  "How far is the cadet from the starting flag?", who="The cadet", prefer=["sum", "nolast", "diff"])

# ---------------------------------------------------------------------------------------------------------- hard


def coded_which_solver(codes, a, b, target):
    """Options are coded expressions; the answer is the one that puts a in direction `target` from b."""

    def solve(opts):
        good = set()
        for i, o in enumerate(opts):
            pts = place(coded_facts(o, codes))
            if classify(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]) == target:
                good.add(i)
        return good

    return solve


def farthest_solver(build):
    """Options are pairs 'A and C': the pair farthest apart (compared through squared distances)."""

    def solve(opts):
        pts = build()
        best, which = None, set()
        names = sorted(pts)
        for i, p in enumerate(names):
            for q in names[i + 1 :]:
                s = sq_len(pts[p][0] - pts[q][0], pts[p][1] - pts[q][1])
                if best is None or (s - best).sign() > 0:
                    best, which = s, {frozenset((p, q))}
                elif s == best:
                    which.add(frozenset((p, q)))
        if len(which) != 1:
            return set()
        (pair,) = which
        return {i for i, o in enumerate(opts) if frozenset(re.findall(r"\b[A-Z]\b", o)) == pair}

    return solve


def clock_solver(known_angle, known_dir, ask_angle):
    """A clock lying face up: a hand at known_angle degrees (clockwise from 12) points known_dir. Try all eight
    turns of the dial and keep those that fit; give the direction of a hand at ask_angle."""

    def solve(opts):
        found = set()
        for r in range(8):  # direction of '12'
            if DIRS[(r + known_angle // 45) % 8] == known_dir:
                found.add(DIRS[(r + ask_angle // 45) % 8])
        if len(found) != 1:
            return set()
        (v,) = found
        return {i for i, o in enumerate(opts) if read_dir(o) == v}

    return solve


Q(H, "On a strange map, the directions are renamed: South-East is called North, North-East is called West, and every other direction "
     "is renamed in the same way. What is West called?",
  ["South-East", "North-East", "South", "North-West"],
  compass_solver({"SE": "N", "NE": "W"}, "W"),
  ["Find how far the compass has been turned.", "South-East to North is a turn of 225° clockwise (or 135° anticlockwise).",
   "Check it with North-East to West, then turn West the same way."],
  "South-East (135°) is renamed North (0° = 360°): a turn of 225° clockwise. North-East (45°) turned 225° is 270°, West, which fits.\n"
  "West (270°) turned 225° is 495° = 135°: South-East.",
  "Work in degrees from north: add the same turn to every direction, and subtract 360 if needed.",
  ["Turned West the wrong way (135° clockwise instead of anticlockwise).",
   "Swapped the two clues around.",
   "Mirrored the compass instead of turning it."])

Q(H, "In a game, every direction is renamed by turning it the same way: North is called East and East is called South. "
     "A player walks in the direction that is called West. Which way is the player really walking?",
  ["South", "North", "East", "West"],
  compass_solver({"N": "E", "E": "S"}, "W", inverse=True),
  ["Each name is the real direction turned 90° clockwise.", "So the real direction is the name turned 90° anticlockwise.",
   "Turn West back by 90°."],
  "North is called East and East is called South: every name is the real direction turned 90° clockwise.\n"
  "The direction called West is really West turned back 90°: South.",
  "Undo the renaming: turn the name back by the same angle.",
  ["Turned the wrong way: applied the renaming again instead of undoing it.",
   "Gave the opposite of the real direction.",
   "Took the name as the real direction."])

Q(H, "On a mirror image of a city map, East and West have swapped places while North and South have not. "
     "A signboard on the mirrored map reads North-East. Which real direction does it show?",
  ["North-West", "South-East", "North-East", "South-West"],
  compass_solver({"E": "W", "N": "N"}, "NE"),
  ["Only east and west swap.", "North stays north.", "North-East becomes north and west."],
  "In the mirror image east and west are swapped, north and south are not.\nNorth-East becomes North-West.",
  "A left-right mirror flips only the east-west part of a direction.",
  ["Swapped north and south too.",
   "Ignored the mirror.",
   "Swapped north and south instead of east and west."])

Q(H, "If North becomes South-East and East becomes South-West, with every direction changing in the same way, what does South-West become?",
  ["North", "West", "South", "East"],
  compass_solver({"N": "SE", "E": "SW"}, "SW"),
  ["North to South-East is a turn of 135° clockwise.", "East to South-West checks: 90° + 135° = 225°.", "Turn South-West by 135° clockwise."],
  "North (0°) becomes South-East (135°): a turn of 135° clockwise. East (90°) turned 135° gives 225°, South-West, which fits.\n"
  "South-West (225°) turned 135° gives 360°: North.",
  "Two clues pin down a turn (not a mirror image); then add the same angle.",
  ["Mirrored the compass; only one clue fits a mirror image, not both.",
   "Turned 135° the wrong way.",
   "Gave the opposite of the answer."])

_CODE = {"#": ("N", 4), "$": ("E", 3), "@": ("S", 4), "%": ("W", 3)}
_CODE_TEXT = "P # Q means P is 4 m north of Q; P $ Q means P is 3 m east of Q; P @ Q means P is 4 m south of Q; P % Q means P is 3 m west of Q."

Q(H, f"In a code, {_CODE_TEXT} If A # B $ C @ D, where is A with respect to D?",
  ["3 m to the East", "3 m to the West", "5 m to the North-East", "8 m to the North"],
  pts_solver(lambda: place(coded_facts("A # B $ C @ D", _CODE)), "dd", "A", "D"),
  ["Put D at the origin and work backwards along the chain.", "C @ D: C is 4 m south of D, at (0, -4).", "B is 3 m east of C, and A is 4 m north of B."],
  "D (0, 0). C @ D: C is at (0, -4). B $ C: B is at (3, -4). A # B: A is at (3, 0).\nA is 3 m east of D.",
  "The 4 m north and 4 m south cancel; only 3 m east is left.",
  ["Mixed up the direction: gave D from A.",
   "Took the 4 m legs as not cancelling.",
   "Added the two 4 m legs instead of cancelling them."])

Q(H, f"In a code, {_CODE_TEXT} If K % L # M $ N, where is N with respect to K?",
  ["4 m to the South", "4 m to the North", "5 m to the South-East", "6 m to the South"],
  pts_solver(lambda: place(coded_facts("K % L # M $ N", _CODE)), "dd", "N", "K"),
  ["Put N at the origin.", "M $ N: M (3, 0). L # M: L (3, 4). K % L: K (0, 4).", "Now read N from K."],
  "N (0, 0); M (3, 0); L (3, 4); K (0, 4).\nN is 4 m south of K.",
  "The 3 m east and 3 m west cancel.",
  ["Gave K from N instead of N from K.",
   "Did not cancel the east and west legs.",
   "Added the two 3 m legs instead of cancelling them."])

_CODE2 = {"&": ("E", 5), "^": ("N", 12), "!": ("W", 5), "~": ("S", 12)}
Q(H, "In a code, A & B means A is 5 km east of B, A ^ B means A is 12 km north of B, A ! B means A is 5 km west of B, and "
     "A ~ B means A is 12 km south of B. If P & Q ^ R, where is P with respect to R?",
  ["13 km to the North-East", "13 km to the North-West", "17 km to the North-East", "13 km to the South-West"],
  pts_solver(lambda: place(coded_facts("P & Q ^ R", _CODE2)), "dd", "P", "R"),
  ["Q ^ R: Q is 12 km north of R.", "P & Q: P is 5 km east of Q.", "5-12-13."],
  "R (0, 0); Q (0, 12); P (5, 12).\nP is 5 km east and 12 km north of R: √(25 + 144) = 13 km to the north-east.",
  "5-12-13 triangle.",
  ["Mixed up east and west.",
   "Added the two distances.",
   "Gave R from P."])

Q(H, f"In a code, {_CODE_TEXT} Which expression means that X is to the south-west of Z?",
  ["X @ Y % Z", "X # Y % Z", "X @ Y $ Z", "X $ Y # Z"],
  coded_which_solver(_CODE, "X", "Z", "SW"),
  ["South-west needs X to be both south and west of Z.", "Look for a south step and a west step.", "X @ Y % Z: X is south of Y, Y is west of Z."],
  "X @ Y % Z: Y is 3 m west of Z and X is 4 m south of Y, so X is south-west of Z.\n"
  "X # Y % Z puts X north-west, X @ Y $ Z puts X south-east, and X $ Y # Z puts X north-east.",
  "Translate each sign into a compass step and add them.",
  ["Here X is north and west of Z: north-west.",
   "Here X is south and east of Z: south-east.",
   "Here X is north and east of Z: north-east."])

W(H, "A drone surveys a field in a straight-line pattern.", "NE 6 R 8", "dist",
  "How far is the drone from its launch point?", who="It", verb="flies", pron="it", poss="its", unit_="m",
  note="The two legs are at right angles to each other, so they form a right triangle with legs 6 m and 8 m.",
  prefer=["sum", "comp", "nolast"])

W(H, "A boat in the Sundarbans follows the creeks.", "NW 5 L 12", "dd",
  "Where is the boat with respect to its starting point?", who="It", verb="sails", pron="it", poss="its",
  note="North-west and south-west are at right angles, so the distance is √(5² + 12²) = 13 km.")

W(H, "A robot vacuum cleaner is tracked on a floor plan.", "SE L135 R45 L U", "facing",
  "Which direction is the robot facing at the end?", who="It", pron="it", poss="its")

W(H, "A hiker crosses open hills.", "SW 4 R 4 R 4", "dd",
  "Where is the hiker with respect to the starting point?", who="She", pron="she", poss="her",
  note="The first and last legs (south-west and north-east) cancel, leaving the 4 km north-west leg.")

Q(H, "Ritu walks 4 km east, turns left and walks 7 km, then turns left and walks 9 km. How far must she now walk south "
     "so that she is exactly south-west of her starting point?",
  ["12 km", "5 km", "7 km", "2 km"],
  more_solver("E 4 L 7 L 9", "S", "SW"),
  ["Find where she is now.", "She is at (-5, 7): 5 km west and 7 km north.", "South-west exactly: she must end 5 km south."],
  "E 4: (4, 0). Left, north 7: (4, 7). Left, west 9: (-5, 7).\nTo be exactly south-west she must be 5 km south as well as 5 km west, so she walks 7 + 5 = 12 km south.",
  "Exactly south-west: south gap = west gap.",
  ["Gave only the 5 km south needed below the start, forgetting she is 7 km north first.",
   "Only came back down to the start's level.",
   "Took the difference 7 - 5."])

Q(H, "Faisal drives 10 km north, turns left and drives 6 km, then turns left again and drives 2 km. "
     "How much further west must he drive to be exactly north-west of where he started?",
  ["2 km", "8 km", "6 km", "4 km"],
  more_solver("N 10 L 6 L 2", "W", "NW"),
  ["Find his position.", "He is 6 km west and 8 km north.", "North-west exactly: west gap = north gap."],
  "N 10: (0, 10). Left, west 6: (-6, 10). Left, south 2: (-6, 8).\nHe needs to be 8 km west, so 8 - 6 = 2 km more.",
  "On the north-west line, west = north.",
  ["Gave the total west distance needed.",
   "Repeated the west distance already driven.",
   "Took 10 - 6 and forgot the 2 km south."])

Q(H, "Manju walks 3 km north, 8 km east and then 5 km south. How far north must she now walk to be exactly east of her starting point?",
  ["2 km", "5 km", "3 km", "8 km"],
  more_solver("N 3 R 8 R 5", "N", "E"),
  ["Exactly east means on the east line through the start: north-south gap zero.", "She is at (8, -2).", "She is 2 km south of that line."],
  "N 3: (0, 3). East 8: (8, 3). South 5: (8, -2).\nTo be exactly east of the start she must come back 2 km north.",
  "Due east of the start = net north-south movement zero.",
  ["Gave the last leg walked.",
   "Gave the first leg walked.",
   "Gave the east distance."])

Q(H, "Four friends stand in a field. B is 6 m east of A. C is 8 m north of B. D is 3 m west of C. Which two friends are the farthest apart?",
  ["A and C", "B and D", "A and D", "B and C"],
  farthest_solver(lambda: place([("B", "E", 6, "A"), ("C", "N", 8, "B"), ("D", "W", 3, "C")])),
  ["Put A at the origin.", "B (6, 0), C (6, 8), D (3, 8).", "Compare the squared distances of the pairs."],
  "A (0, 0); B (6, 0); C (6, 8); D (3, 8).\nSquared distances: AC = 100, BD = 9 + 64 = 73, AD = 9 + 64 = 73, BC = 64, AB = 36, CD = 9.\nA and C are the farthest apart (10 m).",
  "Compare squared distances; no square roots needed.",
  ["Treated ABCD as a rectangle, where the two diagonals would be equal.",
   "√73 is about 8.5, less than 10.",
   "B and C are 8 m apart, the longest side but not the longest gap."])

Q(H, "Ravi and Sohan start from the same point. Ravi walks 5 km east, turns left and walks 3 km. Sohan walks 3 km north, turns right and walks 1 km. "
     "Where is Sohan with respect to Ravi?",
  ["4 km to the West", "4 km to the East", "6 km to the West", "5 km to the North-West"],
  pts_solver(walkers(R="E 5 L 3", S="N 3 R 1"), "dd", "S", "R"),
  ["Ravi ends at (5, 3).", "Sohan ends at (1, 3).", "Same height: compare east-west only."],
  "Ravi: (5, 0), then left (north) 3: (5, 3). Sohan: (0, 3), then right (east) 1: (1, 3).\nSohan is 4 km west of Ravi.",
  "When two points are at the same north-south level, subtract the east-west positions.",
  ["Gave Ravi's direction from Sohan.",
   "Added 5 and 1.",
   "Used Pythagoras for points on one line."])

Q(H, "P and Q start at the same spot. P walks 7 km south, turns left and walks 4 km, then turns left and walks 3 km. "
     "Q walks 2 km west, then turns right and walks 4 km. Where is Q with respect to P?",
  ["10 km to the North-West", "10 km to the South-East", "14 km to the North-West", "10 km to the North-East"],
  pts_solver(walkers(P="S 7 L 4 L 3", Q="W 2 R 4"), "dd", "Q", "P"),
  ["P ends at (4, -4).", "Q ends at (-2, 4).", "From P to Q: 6 km west and 8 km north."],
  "P: (0, -7), then east 4: (4, -7), then north 3: (4, -4). Q: (-2, 0), then north 4: (-2, 4).\nFrom P to Q: 6 km west and 8 km north, √(36 + 64) = 10 km, north-west.",
  "Find both end points, then subtract.",
  ["Gave P from Q.",
   "Added the two gaps instead of using Pythagoras.",
   "Mixed up east and west."])

Q(H, "A wall clock lies face up on a table so that at 3 o'clock its minute hand points north-east. At 9 o'clock, in which direction does the hour hand point?",
  ["North-West", "South-East", "South-West", "North-East"],
  clock_solver(0, "NE", 270),
  ["At 3 o'clock the minute hand points at 12.", "So 12 is towards the north-east.", "9 is three quarters of the way round clockwise from 12."],
  "At 3:00 the minute hand points at 12, so 12 faces north-east.\nAt 9:00 the hour hand points at 9, which is 270° clockwise from 12: north-east turned 270° clockwise is north-west.",
  "9 is 90° anticlockwise from 12: north-east turned 90° anticlockwise is north-west.",
  ["Turned the wrong way round the dial.",
   "Took the 9 as opposite the 12.",
   "Gave the direction of the 12."])

Q(H, "A clock lies face up so that at 4:30 its hour hand points north. In which direction does the minute hand point at 4:30?",
  ["North-East", "South-West", "North-West", "South-East"],
  clock_solver(135, "N", 180),
  ["At 4:30 the hour hand is halfway between 4 and 5: 135° from 12.", "The minute hand points at 6: 180° from 12.", "So the minute hand is 45° clockwise of the hour hand."],
  "At 4:30 the hour hand is at 135° from 12 and the minute hand at 180°: the minute hand is 45° clockwise of the hour hand.\n"
  "The hour hand points north, so the minute hand points north-east.",
  "Only the angle between the hands matters: 45° clockwise of north is north-east.",
  ["Gave the direction of 12 instead of the minute hand.",
   "Turned the 45° the wrong way.",
   "Took the minute hand as 135° away."])
