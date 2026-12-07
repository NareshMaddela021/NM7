"""Seating arrangement: 40 easy, 40 medium, 20 hard.

Every question is a small seating model: a layout, the people, the clues and the question, all written as data
next to the text. solve() tries every arrangement and keeps the ones in which every clue holds:

  - "row": one straight row, seats numbered 0..n-1 from the west end. Everyone faces north, everyone faces south,
    or ("mixed") each person faces north or south, every combination tried. Facing north, a person's left is west;
    facing south, their left is east.
  - "circle": a round table, seats numbered 0..n-1 clockwise (seen from above). Everyone faces the centre, everyone
    faces outside, or ("mixed") every combination of the two is tried. Facing the centre, a person's left is the
    clockwise neighbour; facing outside, it is the anticlockwise one. A clue never depends on where the table
    starts, so the first person listed is put in seat 0 and every arrangement of the rest is tried (every
    arrangement up to turning the table).
  - "rows2": two rows of k facing each other. Seats 0..k-1 are the north row (facing south), k..2k-1 the south row
    (facing north), each numbered from the west end; seat i of one row faces seat i of the other.

An option is right only if it holds in every arrangement that fits all the clues. "Cannot be determined" is right
only if no other option holds in every fitting arrangement. For "which is NOT true" questions the right option is
the one that is false in every fitting arrangement.
"""

from itertools import permutations, product

# ------------------------------------------------------------------------------------------------ the engine


class _W:
    """One arrangement: seat of each person, person in each seat, the way each person faces."""

    __slots__ = ("at", "face", "seat")

    def __init__(self, seat, at, face):
        self.seat, self.at, self.face = seat, at, face


def _n(sp):
    return len(sp["people"])


def _step(sp, w, p, d, k):
    """The person k places to the left / right (d) of p, as p sees it; None past the end of a row."""
    s, f, n, lay = w.seat[p], w.face[p], _n(sp), sp["layout"]
    if lay == "circle":
        left = 1 if f == "in" else -1
        return w.at[(s + (left if d == "left" else -left) * k) % n]
    if lay == "row":
        left = -1 if f == "N" else 1
        t = s + (left if d == "left" else -left) * k
        return w.at[t] if 0 <= t < n else None
    m = n // 2
    r, i = divmod(s, m)
    left = 1 if r == 0 else -1
    t = i + (left if d == "left" else -left) * k
    return w.at[r * m + t] if 0 <= t < m else None


def _adj(sp, w, a, b):
    return b in (_step(sp, w, a, "left", 1), _step(sp, w, a, "right", 1))


def _gap(sp, w, a, b):
    """People between a and b in the same row (None if in different rows of rows2)."""
    sa, sb = w.seat[a], w.seat[b]
    if sp["layout"] == "rows2":
        m = _n(sp) // 2
        if sa // m != sb // m:
            return None
    return abs(sa - sb) - 1


def _cw(sp, w, a, b):
    """People between a and b going clockwise from a to b (circle)."""
    return (w.seat[b] - w.seat[a]) % _n(sp) - 1


def _opp(sp, w, a):
    n, s = _n(sp), w.seat[a]
    if sp["layout"] == "circle":
        return w.at[(s + n // 2) % n]
    m = n // 2
    return w.at[(s + m) % n]


def _end_seat(sp, w, p, d):
    """The seat at the left / right end of p's row, as p sees it."""
    n = _n(sp)
    if sp["layout"] == "row":
        west = (w.face[p] == "N") == (d == "left")
        return 0 if west else n - 1
    m = n // 2
    r = w.seat[p] // m
    west = (r == 1) == (d == "left")
    return r * m if west else r * m + m - 1


def _side_count(sp, w, p, d):
    """How many people sit to the left / right of p in p's row."""
    k = 0
    while _step(sp, w, p, d, k + 1) is not None:
        k += 1
    return k


def _faces(sp, w, p, d):
    f = w.face[p]
    return {"centre": f == "in", "outside": f == "out", "north": f == "N", "south": f == "S"}[d]


def _holds(sp, w, c):
    t = c[0]
    if t == "imm":  # x sits immediately to the d of y
        return _step(sp, w, c[3], c[2], 1) == c[1]
    if t == "kth":  # x sits k-th to the d of y
        return _step(sp, w, c[4], c[3], c[2]) == c[1]
    if t == "not_imm":
        return _step(sp, w, c[3], c[2], 1) != c[1]
    if t == "adj":
        return _adj(sp, w, c[1], c[2])
    if t == "nadj":
        return not _adj(sp, w, c[1], c[2])
    if t == "between":  # x is next to both y and z
        return _adj(sp, w, c[1], c[2]) and _adj(sp, w, c[1], c[3])
    if t == "gap":  # exactly k people between x and y (same row)
        return _gap(sp, w, c[1], c[2]) == c[3]
    if t == "end":  # x sits at an end of a row
        return _step(sp, w, c[1], "left", 1) is None or _step(sp, w, c[1], "right", 1) is None
    if t == "not_end":
        return _step(sp, w, c[1], "left", 1) is not None and _step(sp, w, c[1], "right", 1) is not None
    if t == "end_side":  # x sits at the left / right end (as x sees it)
        return w.seat[c[1]] == _end_seat(sp, w, c[1], c[2])
    if t == "nth":  # x is k-th from the d end of the row (as the row sees it)
        return _side_count(sp, w, c[1], c[3]) == c[2] - 1
    if t == "count_side":  # exactly k people sit to the d of x
        return _side_count(sp, w, c[1], c[3]) == c[2]
    if t == "middle":
        return w.seat[c[1]] == _n(sp) // 2
    if t == "somewhere":  # x sits somewhere to the d of y (same row, any distance)
        k = 1
        while (q := _step(sp, w, c[2], c[3], k)) is not None:
            if q == c[1]:
                return True
            k += 1
        return False
    if t == "opp":  # x sits opposite / faces y
        return _opp(sp, w, c[2]) == c[1]
    if t == "face":
        return _faces(sp, w, c[1], c[2])
    if t == "sameface":
        return w.face[c[1]] == w.face[c[2]]
    if t == "diffface":
        return w.face[c[1]] != w.face[c[2]]
    if t == "nbrs_face":  # both neighbours of x face d
        return all(_faces(sp, w, q, c[2]) for q in (_step(sp, w, c[1], "left", 1), _step(sp, w, c[1], "right", 1)))
    if t == "row_of":  # x sits in the row facing d (rows2)
        return _faces(sp, w, c[1], c[2])
    if t == "cw":  # exactly k people between x and y going clockwise from x
        return _cw(sp, w, c[1], c[2]) == c[3]
    raise ValueError(f"unknown clue {c}")


def _deps_face(sp, c):
    """Does the clue read anyone's facing (only matters when facing is mixed)?"""
    return c[0] in ("imm", "kth", "not_imm", "end_side", "nth", "count_side", "somewhere", "face", "sameface",
                    "diffface", "nbrs_face")  # fmt: skip


def _face_options(sp):
    lay, f, n = sp["layout"], sp.get("facing"), _n(sp)
    if lay == "rows2":
        m = n // 2
        return [lambda seat: "S" if seat < m else "N"]
    if f == "mixed":
        vals = ("in", "out") if lay == "circle" else ("N", "S")
        return [dict(zip(sp["people"], combo, strict=True)) for combo in product(vals, repeat=n)]
    return [dict.fromkeys(sp["people"], f)]


def worlds(sp, clues=()):
    """Every arrangement (seats, then facings) in which all the clues hold."""
    people, n = sp["people"], _n(sp)
    mixed = sp.get("facing") == "mixed"
    first = [c for c in clues if not (mixed and _deps_face(sp, c))]
    later = [c for c in clues if mixed and _deps_face(sp, c)]
    if sp["layout"] == "circle":
        seatings = ((0, *rest) for rest in permutations(range(1, n)))
    else:
        seatings = permutations(range(n))
    faces = _face_options(sp)
    out = []
    for seats in seatings:
        seat = dict(zip(people, seats, strict=True))
        at = [None] * n
        for p, s in seat.items():
            at[s] = p
        if sp["layout"] == "rows2":
            w = _W(seat, at, {p: faces[0](s) for p, s in seat.items()})
            if all(_holds(sp, w, c) for c in clues):
                out.append(w)
            continue
        probe = _W(seat, at, faces[0])
        if not all(_holds(sp, probe, c) for c in first):
            continue
        for face in faces:
            w = _W(seat, at, face)
            if all(_holds(sp, w, c) for c in later):
                out.append(w)
    return out


def value(sp, w, ask):
    """The answer to a question in one arrangement."""
    t = ask[0]
    if t == "who":  # ("who", x, d, k): the person k places to the d of x
        return _step(sp, w, ask[1], ask[2], ask[3])
    if t == "chain":  # ("chain", x, d1, k1, d2, k2): k2 to the d2 of the person k1 to the d1 of x
        mid = _step(sp, w, ask[1], ask[2], ask[3])
        return None if mid is None else _step(sp, w, mid, ask[4], ask[5])
    if t == "seatk":  # ("seatk", k, d): k-th from the d end (everyone faces the same way)
        p0 = w.at[0]
        s = _end_seat(sp, w, p0, ask[2])
        step = 1 if s == 0 else -1
        return w.at[s + step * (ask[1] - 1)]
    if t == "gap":
        return _gap(sp, w, ask[1], ask[2])
    if t == "cw":
        return _cw(sp, w, ask[1], ask[2])
    if t == "nbrs":
        return tuple(sorted(q for q in (_step(sp, w, ask[1], "left", 1), _step(sp, w, ask[1], "right", 1)) if q))
    if t == "ends":
        return tuple(sorted((w.at[0], w.at[_n(sp) - 1])))
    if t == "opp":
        return _opp(sp, w, ask[1])
    if t == "nface":
        return sum(1 for p in sp["people"] if _faces(sp, w, p, ask[1]))
    if t == "side_count":  # ("side_count", x, d)
        return _side_count(sp, w, ask[1], ask[2])
    if t == "swapwho":  # ("swapwho", a, b, x, d, k): after a and b swap seats (each keeps facing the same way)
        a, b = ask[1], ask[2]
        seat = dict(w.seat)
        seat[a], seat[b] = seat[b], seat[a]
        at = list(w.at)
        at[seat[a]], at[seat[b]] = a, b
        face = w.face if isinstance(w.face, dict) else dict(w.face)
        return _step(sp, _W(seat, at, face), ask[3], ask[4], ask[5])
    raise ValueError(f"unknown question {ask}")


def _true(sp, w, ask, v):
    t = ask[0]
    if t in ("stmt", "notstmt"):
        return _holds(sp, w, v)
    if t == "rel":  # ("rel", y, x): v = (d, k), "y is k-th to the d of x"
        return _step(sp, w, ask[2], v[0], v[1]) == ask[1]
    if t == "pair":  # v = (a, b): a and b sit next to each other
        return _adj(sp, w, v[0], v[1])
    if t in ("nbrs", "ends"):
        return value(sp, w, ask) == tuple(sorted(v))
    return value(sp, w, ask) == v


CBD = "?"


def solve_seating(sp, clues, ask, vals):
    """The option indices that hold in every fitting arrangement (see the module docstring)."""
    ws = worlds(sp, clues)
    if not ws:
        return set()
    if ask[0] == "notstmt":
        return {i for i, v in enumerate(vals) if v != CBD and all(not _holds(sp, w, v) for w in ws)}
    got = {i for i, v in enumerate(vals) if v != CBD and all(_true(sp, w, ask, v) for w in ws)}
    if not got and CBD in vals:
        got = {vals.index(CBD)}
    return got


def S(sp, clues, ask, vals):
    """A solve() for one question (the builder calls it with no arguments)."""
    return lambda: solve_seating(sp, clues, ask, vals)


# ------------------------------------------------------------------------------------------------ questions

QUESTIONS = [
    {
        "level": "easy",
        "text": "Five colleagues sit in a straight row on the panel table of a quiz final in Coimbatore. All of them face north. They are Dipak, Farhan, Jai, Madhu and Suresh.\nExactly two people sit between Madhu and Suresh.\nOnly one person sits between Farhan and Dipak.\nDipak sits exactly in the middle of the row.\nSuresh sits immediately to the left of Farhan.\nWho sits immediately to the right of Dipak?",
        "options": ["Suresh", "Jai", "Farhan", "Madhu"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Farhan", "Madhu", "Jai", "Dipak", "Suresh"], "facing": "N"},
            [
                ("gap", "Madhu", "Suresh", 2),
                ("gap", "Farhan", "Dipak", 1),
                ("middle", "Dipak"),
                ("imm", "Suresh", "left", "Farhan"),
            ],
            ("who", "Dipak", "right", 1),
            ["Suresh", "Jai", "Farhan", "Madhu"],
        ),
        "hints": [
            'Start with the clue "Dipak sits exactly in the middle of the row". Number the places 1 to 5 from the left end.',
            "After the first few clues: Dipak is in place 3; Farhan can only be in place 2 or place 5.",
            "The full order is: Left to right (facing north): Madhu, Jai, Dipak, Suresh, Farhan. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Dipak sits exactly in the middle of the row": Dipak is in place 3.\n"Suresh sits immediately to the left of Farhan": Farhan can only be in place 2 or place 5.\n"Only one person sits between Farhan and Dipak": Farhan is in place 5; Suresh is in place 4.\n"Exactly two people sit between Madhu and Suresh": Madhu is in place 1; Jai is in place 2.\nLeft to right (facing north): Madhu, Jai, Dipak, Suresh, Farhan.\nSuresh sits immediately to the right of Dipak.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Only one person sits between Farhan and Dipak".',
        },
        "similar": ["e5", "e9"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five teammates are seated side by side in one row at a row of seats on a ferry at Kochi. All of them face north. They are Chandni, Diya, Indu, Kabir and Riya.\nRiya is second from the left end of the row.\nIndu sits immediately to the left of Diya.\nChandni does not sit next to Riya.\nWho sits second from the left end of the row?",
        "options": ["Riya", "Diya", "Kabir", "Indu"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Indu", "Chandni", "Kabir", "Riya", "Diya"], "facing": "N"},
            [("nth", "Riya", 2, "left"), ("imm", "Indu", "left", "Diya"), ("nadj", "Chandni", "Riya")],
            ("seatk", 2, "left"),
            ["Riya", "Diya", "Kabir", "Indu"],
        ),
        "hints": [
            'Start with the clue "Riya is second from the left end of the row". Number the places 1 to 5 from the left end.',
            "After the first few clues: Riya is in place 2; Indu can only be in place 3 or place 4.",
            "The full order is: Left to right (facing north): Kabir, Riya, Indu, Diya, Chandni. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Riya is second from the left end of the row": Riya is in place 2.\n"Indu sits immediately to the left of Diya": Indu can only be in place 3 or place 4.\n"Chandni does not sit next to Riya": Indu is in place 3; Chandni is in place 5; Kabir is in place 1; Diya is in place 4.\nLeft to right (facing north): Kabir, Riya, Indu, Diya, Chandni.\nCounting from the left end, the second person is Riya.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Count from the named end, starting at 1.",
        "mistake": {"option": 1, "text": "Counted from the right end."},
        "distractors": {
            1: "Counted from the right end.",
            2: "Counted one place too few.",
            3: "Counted one place too many.",
        },
        "similar": ["e8", "e21"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a bench at Marine Drive, five classmates sit next to one another in a single row. All of them face north. They are Daksh, Harish, Inder, Karan and Uma.\nExactly three people sit between Karan and Harish.\nOnly one person sits between Inder and Harish.\nExactly two people sit between Karan and Uma.\nInder sits immediately to the left of Daksh.\nHow many people sit between Inder and Karan?",
        "options": ["1", "2", "3", "0"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Inder", "Karan", "Harish", "Uma", "Daksh"], "facing": "N"},
            [
                ("gap", "Karan", "Harish", 3),
                ("gap", "Inder", "Harish", 1),
                ("gap", "Karan", "Uma", 2),
                ("imm", "Inder", "left", "Daksh"),
            ],
            ("gap", "Inder", "Karan"),
            [1, 2, 3, 0],
        ),
        "hints": [
            'Start with the clue "Exactly three people sit between Karan and Harish". Number the places 1 to 5 from the left end.',
            "After the first few clues: Karan can only be in place 1 or place 5; Inder is in place 3.",
            "The full order is: Left to right (facing north): Harish, Uma, Inder, Daksh, Karan. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Exactly three people sit between Karan and Harish": Karan can only be in place 1 or place 5.\n"Only one person sits between Inder and Harish": Inder is in place 3.\n"Inder sits immediately to the left of Daksh": Uma is in place 2; Daksh is in place 4.\n"Exactly two people sit between Karan and Uma": Karan is in place 5; Harish is in place 1.\nLeft to right (facing north): Harish, Uma, Inder, Daksh, Karan.\nInder is in place 3 and Karan in place 5, so 1 person sits between them.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. People between = difference of seat numbers minus 1.",
        "mistake": {"option": 1, "text": "Took the difference of the seat numbers; the people between are one fewer."},
        "distractors": {
            1: "Took the difference of the seat numbers; the people between are one fewer.",
            2: "Counted Inder and Karan themselves as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["e16", "e27"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five cousins take seats in one line at the panel table of a quiz final in Coimbatore. All of them face north. They are Arpita, Nikhil, Preeti, Sneha and Zoya.\nPreeti and Zoya sit next to each other.\nPreeti does not sit next to Arpita.\nZoya sits immediately to the left of Nikhil.\nNikhil is second from the right end of the row.\nWho sit at the two ends of the row?",
        "options": ["Arpita and Sneha", "Nikhil and Sneha", "Arpita and Preeti", "Preeti and Sneha"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Preeti", "Nikhil", "Sneha", "Arpita", "Zoya"], "facing": "N"},
            [
                ("adj", "Preeti", "Zoya"),
                ("nadj", "Preeti", "Arpita"),
                ("imm", "Zoya", "left", "Nikhil"),
                ("nth", "Nikhil", 2, "right"),
            ],
            ("ends",),
            [("Arpita", "Sneha"), ("Nikhil", "Sneha"), ("Arpita", "Preeti"), ("Preeti", "Sneha")],
        ),
        "hints": [
            'Start with the clue "Nikhil is second from the right end of the row". Number the places 1 to 5 from the left end.',
            "After the first few clues: Nikhil is in place 4; Zoya is in place 3.",
            "The full order is: Left to right (facing north): Sneha, Preeti, Zoya, Nikhil, Arpita. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Nikhil is second from the right end of the row": Nikhil is in place 4.\n"Zoya sits immediately to the left of Nikhil": Zoya is in place 3.\n"Preeti and Zoya sit next to each other": Preeti is in place 2.\n"Preeti does not sit next to Arpita": Sneha is in place 1; Arpita is in place 5.\nLeft to right (facing north): Sneha, Preeti, Zoya, Nikhil, Arpita.\nArpita and Sneha are at the two ends.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. The ends are the first and last seats; nobody sits beyond them.",
        "mistake": {"option": 1, "text": "Took Nikhil, who sits next to the end seat, as an end."},
        "distractors": {
            1: "Took Nikhil, who sits next to the end seat, as an end.",
            2: "Took Preeti, who sits next to the end seat, as an end.",
            3: 'Possible only if you overlook the clue "Preeti and Zoya sit next to each other".',
        },
        "similar": ["e29", "m29"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five managers sit in a straight row on a row of seats at an IPL fan park in Raipur. All of them face south. They are Aditi, Ganesh, Hemant, Kiran and Ruchi. Left and right are as each person sees them.\nKiran is second from the right end of the row.\nGanesh sits immediately to the right of Kiran.\nHemant sits immediately to the left of Kiran.\nRuchi does not sit next to Hemant.\nWho sits immediately to the left of Aditi?",
        "options": ["Ruchi", "Hemant", "Ganesh", "Kiran"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Ruchi", "Aditi", "Kiran", "Hemant", "Ganesh"], "facing": "S"},
            [
                ("nth", "Kiran", 2, "right"),
                ("imm", "Ganesh", "right", "Kiran"),
                ("imm", "Hemant", "left", "Kiran"),
                ("nadj", "Ruchi", "Hemant"),
            ],
            ("who", "Aditi", "left", 1),
            ["Ruchi", "Hemant", "Ganesh", "Kiran"],
        ),
        "hints": [
            'Start with the clue "Kiran is second from the right end of the row". Number the places 1 to 5 from their left end.',
            "After the first few clues: Kiran is in place 4; Hemant is in place 3.",
            "The full order is: From their left to their right (facing south): Ruchi, Aditi, Hemant, Kiran, Ganesh. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from their left end (they face south, so their left is the east side).\n"Kiran is second from the right end of the row": Kiran is in place 4.\n"Hemant sits immediately to the left of Kiran": Hemant is in place 3.\n"Ganesh sits immediately to the right of Kiran": Ganesh is in place 5.\n"Ruchi does not sit next to Hemant": Ruchi is in place 1; Aditi is in place 2.\nFrom their left to their right (facing south): Ruchi, Aditi, Hemant, Kiran, Ganesh.\nRuchi sits immediately to the left of Aditi.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Took left as the reader's left; facing south, their left is the east side."},
        "distractors": {
            1: "Took left as the reader's left; facing south, their left is the east side.",
            2: 'Possible only if you overlook the clue "Kiran is second from the right end of the row".',
            3: 'Possible only if you overlook the clue "Ganesh sits immediately to the right of Kiran".',
        },
        "similar": ["e1", "e9"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six club members take seats in one line at a long bench at Howrah station. All of them face north. They are Kamal, Lakshmi, Neel, Pallavi, Rani and Sarita.\nSarita does not sit next to Pallavi.\nLakshmi sits at the extreme left end of the row.\nExactly four people sit between Lakshmi and Pallavi.\nLakshmi and Kamal sit next to each other.\nNeel is third from the left end of the row.\nWho are the two people sitting next to Rani?",
        "options": ["Pallavi and Sarita", "Neel and Pallavi", "Neel and Sarita", "Kamal and Pallavi"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Neel", "Lakshmi", "Kamal", "Sarita", "Rani", "Pallavi"], "facing": "N"},
            [
                ("nadj", "Sarita", "Pallavi"),
                ("end_side", "Lakshmi", "left"),
                ("gap", "Lakshmi", "Pallavi", 4),
                ("adj", "Lakshmi", "Kamal"),
                ("nth", "Neel", 3, "left"),
            ],
            ("nbrs", "Rani"),
            [("Pallavi", "Sarita"), ("Neel", "Pallavi"), ("Neel", "Sarita"), ("Kamal", "Pallavi")],
        ),
        "hints": [
            'Start with the clue "Lakshmi sits at the extreme left end of the row". Number the places 1 to 6 from the left end.',
            "After the first few clues: Lakshmi is in place 1; Neel is in place 3.",
            "The full order is: Left to right (facing north): Lakshmi, Kamal, Neel, Sarita, Rani, Pallavi. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from the left end (they face north, so left is west).\n"Lakshmi sits at the extreme left end of the row": Lakshmi is in place 1.\n"Neel is third from the left end of the row": Neel is in place 3.\n"Exactly four people sit between Lakshmi and Pallavi": Pallavi is in place 6.\n"Lakshmi and Kamal sit next to each other": Kamal is in place 2.\n"Sarita does not sit next to Pallavi": Sarita is in place 4; Rani is in place 5.\nLeft to right (facing north): Lakshmi, Kamal, Neel, Sarita, Rani, Pallavi.\nRani sits between Pallavi and Sarita.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Rani's left in place of the immediate neighbour Sarita.",
        },
        "distractors": {
            1: "Took the person two seats to Rani's left in place of the immediate neighbour Sarita.",
            2: 'Possible only if you overlook the clue "Sarita does not sit next to Pallavi".',
            3: 'Possible only if you overlook the clue "Lakshmi and Kamal sit next to each other".',
        },
        "similar": ["e11", "e18"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a row of chairs at a bank branch in Indore, five cousins sit next to one another in a single row. All of them face north. They are Anjali, Gargi, Mridula, Pooja and Raghav.\nExactly two people sit between Mridula and Gargi.\nRaghav sits immediately to the left of Gargi.\nOnly one person sits between Mridula and Raghav.\nMridula does not sit next to Pooja.\nHow many people sit to the left of Mridula?",
        "options": ["0", "4", "1", "2"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Mridula", "Raghav", "Pooja", "Anjali", "Gargi"], "facing": "N"},
            [
                ("gap", "Mridula", "Gargi", 2),
                ("imm", "Raghav", "left", "Gargi"),
                ("gap", "Mridula", "Raghav", 1),
                ("nadj", "Mridula", "Pooja"),
            ],
            ("side_count", "Mridula", "left"),
            [0, 4, 1, 2],
        ),
        "hints": [
            'Start with the clue "Raghav sits immediately to the left of Gargi". Number the places 1 to 5 from the left end.',
            "After the first few clues: so far the block reads Raghav, Gargi (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Mridula, Anjali, Raghav, Gargi, Pooja. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Raghav sits immediately to the left of Gargi": so far the block reads Raghav, Gargi (left to right; _ is a seat not yet known).\n"Exactly two people sit between Mridula and Gargi": note it for now; it does not fix a seat on its own yet.\n"Mridula does not sit next to Pooja": Mridula can only be in place 1 or place 5.\n"Only one person sits between Mridula and Raghav": Mridula is in place 1; Raghav is in place 3; Pooja is in place 5; Anjali is in place 2; Gargi is in place 4.\nLeft to right (facing north): Mridula, Anjali, Raghav, Gargi, Pooja.\nMridula is in place 1, so 0 people sit to Mridula\'s left.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. People on one side = seats on that side, measured from the person's own facing.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Counted Mridula as well.",
            3: "Counted the seat numbers instead of the people.",
        },
        "similar": ["e31", "m25"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six cousins are seated side by side in one row at the front bench of a classroom in Vellore. All of them face south. They are Fatima, Lokesh, Mihir, Pritam, Sudha and Usha. Left and right are as each person sees them.\nFatima sits immediately to the left of Mihir.\nExactly two people sit between Sudha and Pritam.\nOnly one person sits between Usha and Pritam.\nExactly three people sit between Fatima and Pritam.\nWho sits third from the left end of the row?",
        "options": ["Usha", "Sudha", "Lokesh", "Mihir"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Fatima", "Sudha", "Usha", "Lokesh", "Mihir", "Pritam"], "facing": "S"},
            [
                ("imm", "Fatima", "left", "Mihir"),
                ("gap", "Sudha", "Pritam", 2),
                ("gap", "Usha", "Pritam", 1),
                ("gap", "Fatima", "Pritam", 3),
            ],
            ("seatk", 3, "left"),
            ["Usha", "Sudha", "Lokesh", "Mihir"],
        ),
        "hints": [
            'Start with the clue "Exactly three people sit between Fatima and Pritam". Number the places 1 to 6 from their left end.',
            "After the first few clues: so far the block reads Fatima, Mihir (from their left to right; _ is a seat not yet known).",
            "The full order is: From their left to their right (facing south): Pritam, Lokesh, Usha, Sudha, Fatima, Mihir. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from their left end (they face south, so their left is the east side).\n"Exactly three people sit between Fatima and Pritam": note it for now; it does not fix a seat on its own yet.\n"Fatima sits immediately to the left of Mihir": so far the block reads Fatima, Mihir (from their left to right; _ is a seat not yet known).\n"Exactly two people sit between Sudha and Pritam": Fatima is in place 5; Sudha is in place 4; Mihir is in place 6; Pritam is in place 1.\n"Only one person sits between Usha and Pritam": Usha is in place 3; Lokesh is in place 2.\nFrom their left to their right (facing south): Pritam, Lokesh, Usha, Sudha, Fatima, Mihir.\nCounting from the left end, the third person is Usha.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Count from the named end, starting at 1.",
        "mistake": {"option": 1, "text": "Counted from the right end. Facing south, their left end is the east end."},
        "distractors": {
            1: "Counted from the right end. Facing south, their left end is the east end.",
            2: "Counted one place too few.",
            3: 'Possible only if you overlook the clue "Fatima sits immediately to the left of Mihir".',
        },
        "similar": ["e2", "e21"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five chefs sit in a circle at a startup pitch in Pune. All of them face the centre. They are Anil, Hari, Jyoti, Nandini and Vimal. Left and right are as each person sees them.\nJyoti sits second to the right of Hari.\nJyoti sits between Nandini and Anil, next to both.\nNandini sits between Hari and Jyoti, next to both.\nWho sits immediately to the right of Anil?",
        "options": ["Vimal", "Jyoti", "Hari", "Nandini"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Jyoti", "Vimal", "Anil", "Nandini", "Hari"], "facing": "in"},
            [
                ("kth", "Jyoti", 2, "right", "Hari"),
                ("between", "Jyoti", "Nandini", "Anil"),
                ("between", "Nandini", "Hari", "Jyoti"),
            ],
            ("who", "Anil", "right", 1),
            ["Vimal", "Jyoti", "Hari", "Nandini"],
        ),
        "hints": [
            'Start with the clue "Jyoti sits second to the right of Hari". Put Jyoti at position 1 and number the seats clockwise.',
            "After the first few clues: Hari is in position 3; Vimal is in position 4.",
            "The full order is: Clockwise from Jyoti (all facing the centre): Jyoti, Nandini, Hari, Vimal, Anil. Read the answer off it.",
        ],
        "solution": 'Put Jyoti at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Jyoti sits second to the right of Hari": Hari is in position 3.\n"Jyoti sits between Nandini and Anil, next to both": Vimal is in position 4.\n"Nandini sits between Hari and Jyoti, next to both": Anil is in position 5; Nandini is in position 2.\nClockwise from Jyoti (all facing the centre): Jyoti, Nandini, Hari, Vimal, Anil.\nVimal sits immediately to the right of Anil.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Went one seat too far.",
            3: "Nandini is in position 2, which is not the seat asked about.",
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six volunteers sit around a round table at a startup pitch in Pune. All of them face the centre. They are Aakash, Devika, Ila, Kusum, Simran and Ujjwal. Left and right are as each person sees them.\nAakash sits second to the right of Kusum.\nKusum sits immediately to the left of Devika.\nIla sits immediately to the right of Simran.\nSimran sits second to the left of Kusum.\nWho sits directly opposite Ujjwal?",
        "options": ["Kusum", "Ila", "Devika", "Simran"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Kusum", "Devika", "Ujjwal", "Aakash", "Ila", "Simran"], "facing": "in"},
            [
                ("kth", "Aakash", 2, "right", "Kusum"),
                ("imm", "Kusum", "left", "Devika"),
                ("imm", "Ila", "right", "Simran"),
                ("kth", "Simran", 2, "left", "Kusum"),
            ],
            ("opp", "Ujjwal"),
            ["Kusum", "Ila", "Devika", "Simran"],
        ),
        "hints": [
            'Start with the clue "Simran sits second to the left of Kusum". Put Kusum at position 1 and number the seats clockwise.',
            "After the first few clues: Simran is in position 3; Devika is in position 6.",
            "The full order is: Clockwise from Kusum (all facing the centre): Kusum, Ila, Simran, Ujjwal, Aakash, Devika. Read the answer off it.",
        ],
        "solution": 'Put Kusum at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Simran sits second to the left of Kusum": Simran is in position 3.\n"Kusum sits immediately to the left of Devika": Devika is in position 6.\n"Ila sits immediately to the right of Simran": Ila is in position 2.\n"Aakash sits second to the right of Kusum": Ujjwal is in position 4; Aakash is in position 5.\nClockwise from Kusum (all facing the centre): Kusum, Ila, Simran, Ujjwal, Aakash, Devika.\nKusum is in position 1, opposite Ujjwal in position 4.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. In an even circle the opposite seat is half the table away; in facing rows it has the same seat number.",
        "mistake": {"option": 1, "text": "Picked Ila, who sits next to the person opposite Ujjwal."},
        "distractors": {
            1: "Picked Ila, who sits next to the person opposite Ujjwal.",
            2: "Picked Devika, who sits next to the person opposite Ujjwal.",
            3: 'Possible only if you overlook the clue "Kusum sits immediately to the left of Devika".',
        },
        "similar": ["e23", "e28"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five students take their places around a circular table at a kitty party in Agra, with equal gaps between them. All of them face the centre. They are Isha, Kavya, Rajat, Shalini and Tanmay. Left and right are as each person sees them.\nRajat sits second to the right of Isha.\nIsha and Shalini sit next to each other.\nTanmay sits between Isha and Rajat, next to both.\nWho are the two people sitting next to Kavya?",
        "options": ["Rajat and Shalini", "Shalini and Tanmay", "Isha and Rajat", "Isha and Tanmay"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Isha", "Rajat", "Tanmay", "Kavya", "Shalini"], "facing": "in"},
            [("kth", "Rajat", 2, "right", "Isha"), ("adj", "Isha", "Shalini"), ("between", "Tanmay", "Isha", "Rajat")],
            ("nbrs", "Kavya"),
            [("Rajat", "Shalini"), ("Shalini", "Tanmay"), ("Isha", "Rajat"), ("Isha", "Tanmay")],
        ),
        "hints": [
            'Start with the clue "Rajat sits second to the right of Isha". Put Isha at position 1 and number the seats clockwise.',
            "After the first few clues: Rajat is in position 4; Tanmay is in position 5.",
            "The full order is: Clockwise from Isha (all facing the centre): Isha, Shalini, Kavya, Rajat, Tanmay. Read the answer off it.",
        ],
        "solution": 'Put Isha at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Rajat sits second to the right of Isha": Rajat is in position 4.\n"Tanmay sits between Isha and Rajat, next to both": Tanmay is in position 5.\n"Isha and Shalini sit next to each other": Kavya is in position 3; Shalini is in position 2.\nClockwise from Isha (all facing the centre): Isha, Shalini, Kavya, Rajat, Tanmay.\nKavya sits between Rajat and Shalini.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Kavya's left in place of the immediate neighbour Rajat.",
        },
        "distractors": {
            1: "Took the person two seats to Kavya's left in place of the immediate neighbour Rajat.",
            2: "Took the person two seats to Kavya's right in place of the immediate neighbour Shalini.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["e6", "e18"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six teachers sit around a round table at a planning meeting in Visakhapatnam. All of them face the centre. They are Bindu, Elina, Parth, Rahul, Tanvi and Vinay. Left and right are as each person sees them.\nRahul sits immediately to the right of Tanvi.\nVinay sits between Parth and Bindu, next to both.\nElina sits directly opposite Parth.\nVinay sits immediately to the left of Bindu.\nWho sits immediately to the left of Bindu?",
        "options": ["Vinay", "Elina", "Parth", "Tanvi"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Parth", "Vinay", "Elina", "Tanvi", "Bindu", "Rahul"], "facing": "in"},
            [
                ("imm", "Rahul", "right", "Tanvi"),
                ("between", "Vinay", "Parth", "Bindu"),
                ("opp", "Elina", "Parth"),
                ("imm", "Vinay", "left", "Bindu"),
            ],
            ("who", "Bindu", "left", 1),
            ["Vinay", "Elina", "Parth", "Tanvi"],
        ),
        "hints": [
            'Start with the clue "Elina sits directly opposite Parth". Put Parth at position 1 and number the seats clockwise.',
            "After the first few clues: Elina is in position 4; Tanvi can only be in position 3 or position 6.",
            "The full order is: Clockwise from Parth (all facing the centre): Parth, Rahul, Tanvi, Elina, Bindu, Vinay. Read the answer off it.",
        ],
        "solution": 'Put Parth at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Elina sits directly opposite Parth": Elina is in position 4.\n"Rahul sits immediately to the right of Tanvi": Tanvi can only be in position 3 or position 6.\n"Vinay sits between Parth and Bindu, next to both": Vinay can only be in position 2 or position 6.\n"Vinay sits immediately to the left of Bindu": Vinay is in position 6; Tanvi is in position 3; Bindu is in position 5; Rahul is in position 2.\nClockwise from Parth (all facing the centre): Parth, Rahul, Tanvi, Elina, Bindu, Vinay.\nVinay sits immediately to the left of Bindu.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Went one seat too far.",
            3: "Tanvi is in position 3, which is not the seat asked about.",
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six chefs sit in a circle at a Lohri gathering in Ludhiana. All of them face away from the centre. They are Asha, Namita, Prem, Swati, Varun and Yogesh. Left and right are as each person sees them.\nNamita sits between Yogesh and Asha, next to both.\nPrem sits second to the right of Asha.\nSwati and Asha sit next to each other.\nWho sits immediately to the left of Namita?",
        "options": ["Yogesh", "Asha", "Varun", "Prem"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Asha", "Swati", "Prem", "Namita", "Varun", "Yogesh"], "facing": "out"},
            [("between", "Namita", "Yogesh", "Asha"), ("kth", "Prem", 2, "right", "Asha"), ("adj", "Swati", "Asha")],
            ("who", "Namita", "left", 1),
            ["Yogesh", "Asha", "Varun", "Prem"],
        ),
        "hints": [
            'Start with the clue "Prem sits second to the right of Asha". Put Asha at position 1 and number the seats clockwise.',
            "After the first few clues: Prem is in position 3; Namita is in position 6; Yogesh is in position 5.",
            "The full order is: Clockwise from Asha (all facing outside): Asha, Swati, Prem, Varun, Yogesh, Namita. Read the answer off it.",
        ],
        "solution": 'Put Asha at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Prem sits second to the right of Asha": Prem is in position 3.\n"Namita sits between Yogesh and Asha, next to both": Namita is in position 6; Yogesh is in position 5.\n"Swati and Asha sit next to each other": Swati is in position 2; Varun is in position 4.\nClockwise from Asha (all facing outside): Asha, Swati, Prem, Varun, Yogesh, Namita.\nYogesh sits immediately to the left of Namita.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Used the centre-facing rule; facing outside, left is anticlockwise."},
        "distractors": {
            1: "Used the centre-facing rule; facing outside, left is anticlockwise.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Namita sits between Yogesh and Asha, next to both".',
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six engineers are seated side by side in one row at the front row of a cinema hall in Pune. All of them face north. They are Ekta, Lavanya, Mohan, Pankaj, Shobha and Vineeta.\nEkta sits immediately to the right of Lavanya.\nMohan sits at one end of the row.\nPankaj sits between Vineeta and Mohan, next to both.\nVineeta sits between Ekta and Pankaj, next to both.\nWhich of these pairs sit next to each other?",
        "options": ["Ekta and Lavanya", "Pankaj and Shobha", "Lavanya and Pankaj", "Mohan and Shobha"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Vineeta", "Pankaj", "Ekta", "Lavanya", "Shobha", "Mohan"], "facing": "N"},
            [
                ("imm", "Ekta", "right", "Lavanya"),
                ("end", "Mohan"),
                ("between", "Pankaj", "Vineeta", "Mohan"),
                ("between", "Vineeta", "Ekta", "Pankaj"),
            ],
            ("pair",),
            [("Ekta", "Lavanya"), ("Pankaj", "Shobha"), ("Lavanya", "Pankaj"), ("Mohan", "Shobha")],
        ),
        "hints": [
            'Start with the clue "Pankaj sits between Vineeta and Mohan, next to both". Number the places 1 to 6 from the left end.',
            "After the first few clues: Vineeta is in place 4; Pankaj is in place 5; Ekta is in place 3; Lavanya is in place 2.",
            "The full order is: Left to right (facing north): Shobha, Lavanya, Ekta, Vineeta, Pankaj, Mohan. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from the left end (they face north, so left is west).\n"Pankaj sits between Vineeta and Mohan, next to both": note it for now; it does not fix a seat on its own yet.\n"Vineeta sits between Ekta and Pankaj, next to both": note it for now; it does not fix a seat on its own yet.\n"Ekta sits immediately to the right of Lavanya": Vineeta can only be in place 3 or place 4.\n"Mohan sits at one end of the row": Vineeta is in place 4; Pankaj is in place 5; Ekta is in place 3; Lavanya is in place 2; Shobha is in place 1; Mohan is in place 6.\nLeft to right (facing north): Shobha, Lavanya, Ekta, Vineeta, Pankaj, Mohan.\nEkta and Lavanya sit side by side.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Check each pair against the final order; only seat numbers that differ by one (or wrap round a circle) count.",
        "mistake": {"option": 1, "text": "Pankaj and Shobha have 3 people between them."},
        "distractors": {
            1: "Pankaj and Shobha have 3 people between them.",
            2: "Lavanya and Pankaj have 2 people between them.",
            3: "Mohan and Shobha have 4 people between them.",
        },
        "similar": ["e15", "e36"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At an Eid dinner in Lucknow, six club members are seated around a circular table. All of them face the centre. They are Anand, Balraj, Chirag, Dilip, Rohan and Veena. Left and right are as each person sees them.\nRohan sits immediately to the left of Veena.\nBalraj and Dilip sit next to each other.\nBalraj sits directly opposite Rohan.\nBalraj sits immediately to the right of Anand.\nWhich of these pairs sit next to each other?",
        "options": ["Chirag and Rohan", "Dilip and Veena", "Anand and Dilip", "Dilip and Rohan"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Balraj", "Rohan", "Anand", "Dilip", "Chirag", "Veena"], "facing": "in"},
            [
                ("imm", "Rohan", "left", "Veena"),
                ("adj", "Balraj", "Dilip"),
                ("opp", "Balraj", "Rohan"),
                ("imm", "Balraj", "right", "Anand"),
            ],
            ("pair",),
            [("Chirag", "Rohan"), ("Dilip", "Veena"), ("Anand", "Dilip"), ("Dilip", "Rohan")],
        ),
        "hints": [
            'Start with the clue "Balraj sits immediately to the right of Anand". Put Balraj at position 1 and number the seats clockwise.',
            "After the first few clues: Anand is in position 2; Dilip is in position 6.",
            "The full order is: Clockwise from Balraj (all facing the centre): Balraj, Anand, Veena, Rohan, Chirag, Dilip. Read the answer off it.",
        ],
        "solution": 'Put Balraj at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Balraj sits immediately to the right of Anand": Anand is in position 2.\n"Balraj and Dilip sit next to each other": Dilip is in position 6.\n"Balraj sits directly opposite Rohan": Rohan is in position 4.\n"Rohan sits immediately to the left of Veena": Chirag is in position 5; Veena is in position 3.\nClockwise from Balraj (all facing the centre): Balraj, Anand, Veena, Rohan, Chirag, Dilip.\nChirag and Rohan sit side by side.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Check each pair against the final order; only seat numbers that differ by one (or wrap round a circle) count.",
        "mistake": {"option": 1, "text": "Dilip and Veena have 2 people between them on the shorter side."},
        "distractors": {
            1: "Dilip and Veena have 2 people between them on the shorter side.",
            2: "Anand and Dilip have 1 person between them on the shorter side.",
            3: "Dilip and Rohan have 1 person between them on the shorter side.",
        },
        "similar": ["e14", "e36"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five artists are seated side by side in one row at a long bench at Howrah station. All of them face south. They are Chetan, Gurpreet, Imran, Jasmin and Seema. Left and right are as each person sees them.\nImran sits immediately to the right of Gurpreet.\nChetan sits between Seema and Jasmin, next to both.\nGurpreet sits immediately to the right of Jasmin.\nHow many people sit between Chetan and Imran?",
        "options": ["2", "3", "4", "1"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Chetan", "Jasmin", "Gurpreet", "Seema", "Imran"], "facing": "S"},
            [
                ("imm", "Imran", "right", "Gurpreet"),
                ("between", "Chetan", "Seema", "Jasmin"),
                ("imm", "Gurpreet", "right", "Jasmin"),
            ],
            ("gap", "Chetan", "Imran"),
            [2, 3, 4, 1],
        ),
        "hints": [
            'Start with the clue "Chetan sits between Seema and Jasmin, next to both". Number the places 1 to 5 from their left end.',
            "After the first few clues: Chetan can only be in place 3 or place 2.",
            "The full order is: From their left to their right (facing south): Seema, Chetan, Jasmin, Gurpreet, Imran. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from their left end (they face south, so their left is the east side).\n"Chetan sits between Seema and Jasmin, next to both": note it for now; it does not fix a seat on its own yet.\n"Gurpreet sits immediately to the right of Jasmin": Chetan can only be in place 3 or place 2.\n"Imran sits immediately to the right of Gurpreet": Chetan is in place 2; Jasmin is in place 3; Gurpreet is in place 4; Seema is in place 1; Imran is in place 5.\nFrom their left to their right (facing south): Seema, Chetan, Jasmin, Gurpreet, Imran.\nChetan is in place 2 and Imran in place 5, so 2 people sit between them.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. People between = difference of seat numbers minus 1.",
        "mistake": {"option": 1, "text": "Took the difference of the seat numbers; the people between are one fewer."},
        "distractors": {
            1: "Took the difference of the seat numbers; the people between are one fewer.",
            2: "Counted Chetan and Imran themselves as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["e3", "e27"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six colleagues sit in a straight row on a row of stools at a tea stall in Shimla. All of them face north. They are Bhavna, Champa, Harsha, Manoj, Prakash and Ravi.\nHarsha does not sit next to Prakash.\nManoj does not sit next to Prakash.\nHarsha sits immediately to the right of Ravi.\nRavi is third from the left end of the row.\nExactly four people sit between Champa and Manoj.\nWho sits immediately to the left of Bhavna?",
        "options": ["Harsha", "Manoj", "Ravi", "Prakash"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Champa", "Ravi", "Manoj", "Harsha", "Bhavna", "Prakash"], "facing": "N"},
            [
                ("nadj", "Harsha", "Prakash"),
                ("nadj", "Manoj", "Prakash"),
                ("imm", "Harsha", "right", "Ravi"),
                ("nth", "Ravi", 3, "left"),
                ("gap", "Champa", "Manoj", 4),
            ],
            ("who", "Bhavna", "left", 1),
            ["Harsha", "Manoj", "Ravi", "Prakash"],
        ),
        "hints": [
            'Start with the clue "Ravi is third from the left end of the row". Number the places 1 to 6 from the left end.',
            "After the first few clues: Ravi is in place 3; Harsha is in place 4.",
            "The full order is: Left to right (facing north): Champa, Prakash, Ravi, Harsha, Bhavna, Manoj. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from the left end (they face north, so left is west).\n"Ravi is third from the left end of the row": Ravi is in place 3.\n"Harsha sits immediately to the right of Ravi": Harsha is in place 4.\n"Exactly four people sit between Champa and Manoj": Champa can only be in place 1 or place 6.\n"Harsha does not sit next to Prakash": Bhavna is in place 5; Prakash is in place 2.\n"Manoj does not sit next to Prakash": Champa is in place 1; Manoj is in place 6.\nLeft to right (facing north): Champa, Prakash, Ravi, Harsha, Bhavna, Manoj.\nHarsha sits immediately to the left of Bhavna.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Harsha sits immediately to the right of Ravi".',
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five players sit in a circle at a Diwali dinner in Delhi. All of them face away from the centre. They are Dinesh, Esha, Jeevan, Padma and Waseem. Left and right are as each person sees them.\nWaseem sits immediately to the left of Jeevan.\nWaseem sits second to the left of Dinesh.\nWaseem and Esha sit next to each other.\nWho are the two people sitting next to Jeevan?",
        "options": ["Dinesh and Waseem", "Dinesh and Esha", "Padma and Waseem", "Esha and Padma"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Waseem", "Jeevan", "Dinesh", "Padma", "Esha"], "facing": "out"},
            [("imm", "Waseem", "left", "Jeevan"), ("kth", "Waseem", 2, "left", "Dinesh"), ("adj", "Waseem", "Esha")],
            ("nbrs", "Jeevan"),
            [("Dinesh", "Waseem"), ("Dinesh", "Esha"), ("Padma", "Waseem"), ("Esha", "Padma")],
        ),
        "hints": [
            'Start with the clue "Waseem sits second to the left of Dinesh". Put Waseem at position 1 and number the seats clockwise.',
            "After the first few clues: Dinesh is in position 3; Jeevan is in position 2.",
            "The full order is: Clockwise from Waseem (all facing outside): Waseem, Jeevan, Dinesh, Padma, Esha. Read the answer off it.",
        ],
        "solution": 'Put Waseem at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Waseem sits second to the left of Dinesh": Dinesh is in position 3.\n"Waseem sits immediately to the left of Jeevan": Jeevan is in position 2.\n"Waseem and Esha sit next to each other": Padma is in position 4; Esha is in position 5.\nClockwise from Waseem (all facing outside): Waseem, Jeevan, Dinesh, Padma, Esha.\nJeevan sits between Dinesh and Waseem.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Jeevan's left in place of the immediate neighbour Waseem.",
        },
        "distractors": {
            1: "Took the person two seats to Jeevan's left in place of the immediate neighbour Waseem.",
            2: "Took the person two seats to Jeevan's right in place of the immediate neighbour Dinesh.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["e6", "e11"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five teachers are seated side by side in one row at a long bench at Howrah station. All of them face north. They are Bharat, Gautam, Kunal, Mukesh and Tara.\nExactly three people sit between Tara and Kunal.\nGautam sits between Bharat and Mukesh, next to both.\nBharat sits immediately to the right of Kunal.\nWhat is the position of Tara with respect to Gautam?",
        "options": ["Second to the right", "Second to the left", "Third to the right", "Immediately to the right"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Mukesh", "Gautam", "Bharat", "Tara", "Kunal"], "facing": "N"},
            [
                ("gap", "Tara", "Kunal", 3),
                ("between", "Gautam", "Bharat", "Mukesh"),
                ("imm", "Bharat", "right", "Kunal"),
            ],
            ("rel", "Tara", "Gautam"),
            [("right", 2), ("left", 2), ("right", 3), ("right", 1)],
        ),
        "hints": [
            'Start with the clue "Exactly three people sit between Tara and Kunal". Number the places 1 to 5 from the left end.',
            "After the first few clues: Tara can only be in place 1 or place 5; Bharat is in place 2; Tara is in place 5; Kunal is in place 1.",
            "The full order is: Left to right (facing north): Kunal, Bharat, Gautam, Mukesh, Tara. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Exactly three people sit between Tara and Kunal": Tara can only be in place 1 or place 5.\n"Bharat sits immediately to the right of Kunal": Bharat is in place 2; Tara is in place 5; Kunal is in place 1.\n"Gautam sits between Bharat and Mukesh, next to both": Mukesh is in place 4; Gautam is in place 3.\nLeft to right (facing north): Kunal, Bharat, Gautam, Mukesh, Tara.\nStarting from Gautam and moving to Gautam\'s right, Tara is second seat.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Off by one seat in the count.",
            3: "Off by one seat in the count.",
        },
        "similar": ["e20", "e32"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a placement prep session in Warangal, six friends are seated around a circular table. All of them face the centre. They are Aisha, Deepa, Gopal, Keshav, Mahesh and Ritu. Left and right are as each person sees them.\nMahesh sits second to the right of Gopal.\nRitu sits directly opposite Mahesh.\nKeshav sits immediately to the right of Aisha.\nWhat is the position of Gopal with respect to Keshav?",
        "options": ["Second to the right", "Second to the left", "Third to the right", "Immediately to the right"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Mahesh", "Deepa", "Ritu", "Aisha", "Keshav", "Gopal"], "facing": "in"},
            [("kth", "Mahesh", 2, "right", "Gopal"), ("opp", "Ritu", "Mahesh"), ("imm", "Keshav", "right", "Aisha")],
            ("rel", "Gopal", "Keshav"),
            [("right", 2), ("left", 2), ("right", 3), ("right", 1)],
        ),
        "hints": [
            'Start with the clue "Mahesh sits second to the right of Gopal". Put Mahesh at position 1 and number the seats clockwise.',
            "After the first few clues: Gopal is in position 3; Ritu is in position 4.",
            "The full order is: Clockwise from Mahesh (all facing the centre): Mahesh, Deepa, Gopal, Ritu, Keshav, Aisha. Read the answer off it.",
        ],
        "solution": 'Put Mahesh at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Mahesh sits second to the right of Gopal": Gopal is in position 3.\n"Ritu sits directly opposite Mahesh": Ritu is in position 4.\n"Keshav sits immediately to the right of Aisha": Deepa is in position 2; Aisha is in position 6; Keshav is in position 5.\nClockwise from Mahesh (all facing the centre): Mahesh, Deepa, Gopal, Ritu, Keshav, Aisha.\nStarting from Keshav and moving to Keshav\'s right, Gopal is second seat.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Off by one seat in the count.",
            3: "Off by one seat in the count.",
        },
        "similar": ["e19", "e32"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a line of chairs at a passport office in Lucknow, six artists sit next to one another in a single row. All of them face north. They are Ashok, Komal, Lalit, Mamta, Nirmala and Sakshi.\nLalit sits immediately to the left of Nirmala.\nMamta sits at the extreme left end of the row.\nMamta sits immediately to the left of Sakshi.\nNirmala sits immediately to the left of Ashok.\nSakshi and Komal sit next to each other.\nWho sits third from the right end of the row?",
        "options": ["Lalit", "Komal", "Nirmala", "Mamta"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Nirmala", "Lalit", "Mamta", "Sakshi", "Komal", "Ashok"], "facing": "N"},
            [
                ("imm", "Lalit", "left", "Nirmala"),
                ("end_side", "Mamta", "left"),
                ("imm", "Mamta", "left", "Sakshi"),
                ("imm", "Nirmala", "left", "Ashok"),
                ("adj", "Sakshi", "Komal"),
            ],
            ("seatk", 3, "right"),
            ["Lalit", "Komal", "Nirmala", "Mamta"],
        ),
        "hints": [
            'Start with the clue "Mamta sits at the extreme left end of the row". Number the places 1 to 6 from the left end.',
            "After the first few clues: Mamta is in place 1; Sakshi is in place 2.",
            "The full order is: Left to right (facing north): Mamta, Sakshi, Komal, Lalit, Nirmala, Ashok. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from the left end (they face north, so left is west).\n"Mamta sits at the extreme left end of the row": Mamta is in place 1.\n"Mamta sits immediately to the left of Sakshi": Sakshi is in place 2.\n"Sakshi and Komal sit next to each other": Komal is in place 3.\n"Nirmala sits immediately to the left of Ashok": Nirmala can only be in place 4 or place 5.\n"Lalit sits immediately to the left of Nirmala": Nirmala is in place 5; Lalit is in place 4; Ashok is in place 6.\nLeft to right (facing north): Mamta, Sakshi, Komal, Lalit, Nirmala, Ashok.\nCounting from the right end, the third person is Lalit.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Count from the named end, starting at 1.",
        "mistake": {"option": 1, "text": "Counted from the left end."},
        "distractors": {
            1: "Counted from the left end.",
            2: "Counted one place too few.",
            3: 'Possible only if you overlook the clue "Mamta sits at the extreme left end of the row".',
        },
        "similar": ["e2", "e8"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a bench at a bus stand in Madurai, five classmates sit next to one another in a single row. All of them face north. They are Akshay, Chaitra, Kanika, Sanjay and Tushar.\nAkshay sits exactly in the middle of the row.\nSanjay sits immediately to the left of Akshay.\nKanika sits immediately to the right of Tushar.\nWho sits immediately to the right of Tushar?",
        "options": ["Kanika", "Akshay", "Chaitra", "Sanjay"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Akshay", "Kanika", "Chaitra", "Tushar", "Sanjay"], "facing": "N"},
            [("middle", "Akshay"), ("imm", "Sanjay", "left", "Akshay"), ("imm", "Kanika", "right", "Tushar")],
            ("who", "Tushar", "right", 1),
            ["Kanika", "Akshay", "Chaitra", "Sanjay"],
        ),
        "hints": [
            'Start with the clue "Akshay sits exactly in the middle of the row". Number the places 1 to 5 from the left end.',
            "After the first few clues: Akshay is in place 3; Sanjay is in place 2.",
            "The full order is: Left to right (facing north): Chaitra, Sanjay, Akshay, Tushar, Kanika. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Akshay sits exactly in the middle of the row": Akshay is in place 3.\n"Sanjay sits immediately to the left of Akshay": Sanjay is in place 2.\n"Kanika sits immediately to the right of Tushar": Kanika is in place 5; Chaitra is in place 1; Tushar is in place 4.\nLeft to right (facing north): Chaitra, Sanjay, Akshay, Tushar, Kanika.\nKanika sits immediately to the right of Tushar.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: 'Possible only if you overlook the clue "Kanika sits immediately to the right of Tushar".',
            3: 'Possible only if you overlook the clue "Kanika sits immediately to the right of Tushar".',
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six volunteers take their places around a circular table at a Holi party in Mathura, with equal gaps between them. All of them face the centre. They are Aman, Bhumi, Meera, Reena, Shankar and Vivek. Left and right are as each person sees them.\nMeera sits second to the left of Reena.\nAman sits second to the left of Shankar.\nMeera sits immediately to the right of Aman.\nVivek does not sit next to Aman.\nWho sits directly opposite Bhumi?",
        "options": ["Shankar", "Meera", "Reena", "Aman"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Aman", "Reena", "Vivek", "Meera", "Bhumi", "Shankar"], "facing": "in"},
            [
                ("kth", "Meera", 2, "left", "Reena"),
                ("kth", "Aman", 2, "left", "Shankar"),
                ("imm", "Meera", "right", "Aman"),
                ("nadj", "Vivek", "Aman"),
            ],
            ("opp", "Bhumi"),
            ["Shankar", "Meera", "Reena", "Aman"],
        ),
        "hints": [
            'Start with the clue "Aman sits second to the left of Shankar". Put Aman at position 1 and number the seats clockwise.',
            "After the first few clues: Shankar is in position 5; Meera is in position 6.",
            "The full order is: Clockwise from Aman (all facing the centre): Aman, Bhumi, Vivek, Reena, Shankar, Meera. Read the answer off it.",
        ],
        "solution": 'Put Aman at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Aman sits second to the left of Shankar": Shankar is in position 5.\n"Meera sits immediately to the right of Aman": Meera is in position 6.\n"Meera sits second to the left of Reena": Reena is in position 4.\n"Vivek does not sit next to Aman": Vivek is in position 3; Bhumi is in position 2.\nClockwise from Aman (all facing the centre): Aman, Bhumi, Vivek, Reena, Shankar, Meera.\nShankar is in position 5, opposite Bhumi in position 2.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. In an even circle the opposite seat is half the table away; in facing rows it has the same seat number.",
        "mistake": {"option": 1, "text": "Picked Meera, who sits next to the person opposite Bhumi."},
        "distractors": {
            1: "Picked Meera, who sits next to the person opposite Bhumi.",
            2: "Picked Reena, who sits next to the person opposite Bhumi.",
            3: 'Possible only if you overlook the clue "Meera sits second to the left of Reena".',
        },
        "similar": ["e10", "e28"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six interns are seated side by side in one row at a row of desks in a coaching class in Kota. All of them face south. They are Anika, Gagan, Heena, Pranav, Sachin and Tarun. Left and right are as each person sees them.\nTarun sits between Pranav and Gagan, next to both.\nExactly four people sit between Pranav and Heena.\nSachin sits immediately to the right of Gagan.\nWho sits immediately to the right of Pranav?",
        "options": ["Tarun", "Gagan", "Anika", "Sachin"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Gagan", "Pranav", "Sachin", "Anika", "Tarun", "Heena"], "facing": "S"},
            [
                ("between", "Tarun", "Pranav", "Gagan"),
                ("gap", "Pranav", "Heena", 4),
                ("imm", "Sachin", "right", "Gagan"),
            ],
            ("who", "Pranav", "right", 1),
            ["Tarun", "Gagan", "Anika", "Sachin"],
        ),
        "hints": [
            'Start with the clue "Tarun sits between Pranav and Gagan, next to both". Number the places 1 to 6 from their left end.',
            "After the first few clues: Gagan can only be in place 4 or place 3.",
            "The full order is: From their left to their right (facing south): Pranav, Tarun, Gagan, Sachin, Anika, Heena. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from their left end (they face south, so their left is the east side).\n"Tarun sits between Pranav and Gagan, next to both": note it for now; it does not fix a seat on its own yet.\n"Exactly four people sit between Pranav and Heena": Gagan can only be in place 4 or place 3.\n"Sachin sits immediately to the right of Gagan": Gagan is in place 3; Pranav is in place 1; Sachin is in place 4; Anika is in place 5; Tarun is in place 2; Heena is in place 6.\nFrom their left to their right (facing south): Pranav, Tarun, Gagan, Sachin, Anika, Heena.\nTarun sits immediately to the right of Pranav.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went one seat too far."},
        "distractors": {
            1: "Went one seat too far.",
            2: 'Possible only if you overlook the clue "Tarun sits between Pranav and Gagan, next to both".',
            3: "Sachin is in place 4, which is not the seat asked about.",
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a chess club in Chennai, five cousins are seated around a circular table. All of them face the centre. They are Arjun, Dev, Gita, Manav and Urmila. Left and right are as each person sees them.\nArjun does not sit next to Manav.\nUrmila sits immediately to the left of Arjun.\nGita sits between Dev and Manav, next to both.\nWho sits second to the left of Arjun?",
        "options": ["Manav", "Gita", "Urmila", "Dev"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Manav", "Arjun", "Dev", "Gita", "Urmila"], "facing": "in"},
            [("nadj", "Arjun", "Manav"), ("imm", "Urmila", "left", "Arjun"), ("between", "Gita", "Dev", "Manav")],
            ("who", "Arjun", "left", 2),
            ["Manav", "Gita", "Urmila", "Dev"],
        ),
        "hints": [
            'Start with the clue "Gita sits between Dev and Manav, next to both". Put Manav at position 1 and number the seats clockwise.',
            "After the first few clues: Dev can only be in position 3 or position 4; Arjun can only be in position 2 or position 4.",
            "The full order is: Clockwise from Manav (all facing the centre): Manav, Gita, Dev, Arjun, Urmila. Read the answer off it.",
        ],
        "solution": 'Put Manav at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Gita sits between Dev and Manav, next to both": Dev can only be in position 3 or position 4.\n"Urmila sits immediately to the left of Arjun": Arjun can only be in position 2 or position 4.\n"Arjun does not sit next to Manav": Arjun is in position 4; Dev is in position 3; Gita is in position 2; Urmila is in position 5.\nClockwise from Manav (all facing the centre): Manav, Gita, Dev, Arjun, Urmila.\nManav sits second to the left of Arjun.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Stopped one seat short.",
            3: 'Possible only if you overlook the clue "Arjun does not sit next to Manav".',
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five friends are seated side by side in one row at a counter of a chaat shop in Varanasi. All of them face north. They are Jagan, Nakul, Radha, Sameer and Vidya.\nOnly one person sits between Radha and Jagan.\nJagan sits immediately to the right of Sameer.\nNakul sits between Jagan and Vidya, next to both.\nWho are the two people sitting next to Jagan?",
        "options": ["Nakul and Sameer", "Nakul and Radha", "Sameer and Vidya", "Radha and Vidya"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Radha", "Vidya", "Nakul", "Sameer", "Jagan"], "facing": "N"},
            [("gap", "Radha", "Jagan", 1), ("imm", "Jagan", "right", "Sameer"), ("between", "Nakul", "Jagan", "Vidya")],
            ("nbrs", "Jagan"),
            [("Nakul", "Sameer"), ("Nakul", "Radha"), ("Sameer", "Vidya"), ("Radha", "Vidya")],
        ),
        "hints": [
            'Start with the clue "Nakul sits between Jagan and Vidya, next to both". Number the places 1 to 5 from the left end.',
            "After the first few clues: Jagan is in place 3.",
            "The full order is: Left to right (facing north): Radha, Sameer, Jagan, Nakul, Vidya. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Nakul sits between Jagan and Vidya, next to both": note it for now; it does not fix a seat on its own yet.\n"Only one person sits between Radha and Jagan": Jagan is in place 3.\n"Jagan sits immediately to the right of Sameer": Radha is in place 1; Vidya is in place 5; Nakul is in place 4; Sameer is in place 2.\nLeft to right (facing north): Radha, Sameer, Jagan, Nakul, Vidya.\nJagan sits between Nakul and Sameer.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Jagan's left in place of the immediate neighbour Sameer.",
        },
        "distractors": {
            1: "Took the person two seats to Jagan's left in place of the immediate neighbour Sameer.",
            2: "Took the person two seats to Jagan's right in place of the immediate neighbour Nakul.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["e6", "e11"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six managers take seats in one line at the first row of a school auditorium in Mysuru. All of them face north. They are Ambika, Chandan, Juhi, Lata, Nitin and Siddharth.\nLata sits at one end of the row.\nJuhi sits between Lata and Chandan, next to both.\nExactly two people sit between Siddharth and Chandan.\nAmbika sits immediately to the left of Siddharth.\nHow many people sit between Ambika and Juhi?",
        "options": ["2", "3", "4", "1"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Lata", "Siddharth", "Chandan", "Nitin", "Ambika", "Juhi"], "facing": "N"},
            [
                ("end", "Lata"),
                ("between", "Juhi", "Lata", "Chandan"),
                ("gap", "Siddharth", "Chandan", 2),
                ("imm", "Ambika", "left", "Siddharth"),
            ],
            ("gap", "Ambika", "Juhi"),
            [2, 3, 4, 1],
        ),
        "hints": [
            'Start with the clue "Juhi sits between Lata and Chandan, next to both". Number the places 1 to 6 from the left end.',
            "After the first few clues: so far the block reads Ambika, Siddharth (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Lata, Juhi, Chandan, Nitin, Ambika, Siddharth. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from the left end (they face north, so left is west).\n"Juhi sits between Lata and Chandan, next to both": note it for now; it does not fix a seat on its own yet.\n"Ambika sits immediately to the left of Siddharth": so far the block reads Ambika, Siddharth (left to right; _ is a seat not yet known).\n"Exactly two people sit between Siddharth and Chandan": note it for now; it does not fix a seat on its own yet.\n"Lata sits at one end of the row": Lata is in place 1; Siddharth is in place 6; Chandan is in place 3; Nitin is in place 4; Ambika is in place 5; Juhi is in place 2.\nLeft to right (facing north): Lata, Juhi, Chandan, Nitin, Ambika, Siddharth.\nAmbika is in place 5 and Juhi in place 2, so 2 people sit between them.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. People between = difference of seat numbers minus 1.",
        "mistake": {"option": 1, "text": "Took the difference of the seat numbers; the people between are one fewer."},
        "distractors": {
            1: "Took the difference of the seat numbers; the people between are one fewer.",
            2: "Counted Ambika and Juhi themselves as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["e3", "e16"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six teachers sit around a round table at a board meeting in Mumbai. All of them face away from the centre. They are Avni, Charu, Darshan, Kartik, Nisha and Salim. Left and right are as each person sees them.\nDarshan sits immediately to the right of Salim.\nCharu sits immediately to the right of Darshan.\nKartik sits between Charu and Avni, next to both.\nWho sits directly opposite Salim?",
        "options": ["Kartik", "Charu", "Avni", "Nisha"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Darshan", "Salim", "Kartik", "Nisha", "Charu", "Avni"], "facing": "out"},
            [
                ("imm", "Darshan", "right", "Salim"),
                ("imm", "Charu", "right", "Darshan"),
                ("between", "Kartik", "Charu", "Avni"),
            ],
            ("opp", "Salim"),
            ["Kartik", "Charu", "Avni", "Nisha"],
        ),
        "hints": [
            'Start with the clue "Darshan sits immediately to the right of Salim". Put Darshan at position 1 and number the seats clockwise.',
            "After the first few clues: Salim is in position 6; Charu is in position 2.",
            "The full order is: Clockwise from Darshan (all facing outside): Darshan, Charu, Kartik, Avni, Nisha, Salim. Read the answer off it.",
        ],
        "solution": 'Put Darshan at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Darshan sits immediately to the right of Salim": Salim is in position 6.\n"Charu sits immediately to the right of Darshan": Charu is in position 2.\n"Kartik sits between Charu and Avni, next to both": Kartik is in position 3; Nisha is in position 5; Avni is in position 4.\nClockwise from Darshan (all facing outside): Darshan, Charu, Kartik, Avni, Nisha, Salim.\nKartik is in position 3, opposite Salim in position 6.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. In an even circle the opposite seat is half the table away; in facing rows it has the same seat number.",
        "mistake": {"option": 1, "text": "Picked Charu, who sits next to the person opposite Salim."},
        "distractors": {
            1: "Picked Charu, who sits next to the person opposite Salim.",
            2: "Picked Avni, who sits next to the person opposite Salim.",
            3: 'Possible only if you overlook the clue "Kartik sits between Charu and Avni, next to both".',
        },
        "similar": ["e10", "e23"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five colleagues sit in a straight row on a row of chairs at a bank branch in Indore. All of them face south. They are Feroz, Hema, Kishore, Sunil and Uday. Left and right are as each person sees them.\nHema sits at one end of the row.\nUday sits between Feroz and Kishore, next to both.\nKishore sits at one end of the row.\nKishore sits immediately to the right of Uday.\nWho sit at the two ends of the row?",
        "options": ["Hema and Kishore", "Kishore and Sunil", "Hema and Uday", "Hema and Sunil"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Feroz", "Kishore", "Sunil", "Uday", "Hema"], "facing": "S"},
            [
                ("end", "Hema"),
                ("between", "Uday", "Feroz", "Kishore"),
                ("end", "Kishore"),
                ("imm", "Kishore", "right", "Uday"),
            ],
            ("ends",),
            [("Hema", "Kishore"), ("Kishore", "Sunil"), ("Hema", "Uday"), ("Hema", "Sunil")],
        ),
        "hints": [
            'Start with the clue "Uday sits between Feroz and Kishore, next to both". Number the places 1 to 5 from their left end.',
            "After the first few clues: Feroz is in place 3.",
            "The full order is: From their left to their right (facing south): Hema, Sunil, Feroz, Uday, Kishore. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from their left end (they face south, so their left is the east side).\n"Uday sits between Feroz and Kishore, next to both": note it for now; it does not fix a seat on its own yet.\n"Kishore sits at one end of the row": Feroz is in place 3.\n"Kishore sits immediately to the right of Uday": Kishore is in place 5; Uday is in place 4.\n"Hema sits at one end of the row": Sunil is in place 2; Hema is in place 1.\nFrom their left to their right (facing south): Hema, Sunil, Feroz, Uday, Kishore.\nHema and Kishore are at the two ends.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. The ends are the first and last seats; nobody sits beyond them.",
        "mistake": {"option": 1, "text": "Took Sunil, who sits next to the end seat, as an end."},
        "distractors": {
            1: "Took Sunil, who sits next to the end seat, as an end.",
            2: "Took Uday, who sits next to the end seat, as an end.",
            3: 'Possible only if you overlook the clue "Kishore sits at one end of the row".',
        },
        "similar": ["e4", "m29"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six colleagues take their places around a circular table at a kitty party in Agra, with equal gaps between them. All of them face the centre. They are Abhay, Om, Payal, Tejas, Vikram and Yamini. Left and right are as each person sees them.\nOm sits second to the right of Abhay.\nTejas sits second to the left of Vikram.\nYamini sits second to the left of Abhay.\nTejas does not sit next to Abhay.\nWho are the two people sitting next to Payal?",
        "options": ["Abhay and Om", "Om and Vikram", "Abhay and Tejas", "Tejas and Vikram"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Abhay", "Yamini", "Om", "Vikram", "Tejas", "Payal"], "facing": "in"},
            [
                ("kth", "Om", 2, "right", "Abhay"),
                ("kth", "Tejas", 2, "left", "Vikram"),
                ("kth", "Yamini", 2, "left", "Abhay"),
                ("nadj", "Tejas", "Abhay"),
            ],
            ("nbrs", "Payal"),
            [("Abhay", "Om"), ("Om", "Vikram"), ("Abhay", "Tejas"), ("Tejas", "Vikram")],
        ),
        "hints": [
            'Start with the clue "Om sits second to the right of Abhay". Put Abhay at position 1 and number the seats clockwise.',
            "After the first few clues: Om is in position 5; Yamini is in position 3.",
            "The full order is: Clockwise from Abhay (all facing the centre): Abhay, Vikram, Yamini, Tejas, Om, Payal. Read the answer off it.",
        ],
        "solution": 'Put Abhay at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Om sits second to the right of Abhay": Om is in position 5.\n"Yamini sits second to the left of Abhay": Yamini is in position 3.\n"Tejas does not sit next to Abhay": Tejas is in position 4.\n"Tejas sits second to the left of Vikram": Vikram is in position 2; Payal is in position 6.\nClockwise from Abhay (all facing the centre): Abhay, Vikram, Yamini, Tejas, Om, Payal.\nPayal sits between Abhay and Om.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Payal's left in place of the immediate neighbour Abhay.",
        },
        "distractors": {
            1: "Took the person two seats to Payal's left in place of the immediate neighbour Abhay.",
            2: "Took the person two seats to Payal's right in place of the immediate neighbour Om.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["e6", "e11"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a row of desks in a coaching class in Kota, six classmates sit next to one another in a single row. All of them face north. They are Amar, Damini, Hitesh, Omkar, Rupesh and Trisha.\nExactly four people sit between Trisha and Hitesh.\nAmar sits between Damini and Trisha, next to both.\nExactly three people sit between Omkar and Trisha.\nHitesh sits at the extreme left end of the row.\nHow many people sit to the left of Omkar?",
        "options": ["1", "4", "2", "0"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Omkar", "Trisha", "Hitesh", "Amar", "Rupesh", "Damini"], "facing": "N"},
            [
                ("gap", "Trisha", "Hitesh", 4),
                ("between", "Amar", "Damini", "Trisha"),
                ("gap", "Omkar", "Trisha", 3),
                ("end_side", "Hitesh", "left"),
            ],
            ("side_count", "Omkar", "left"),
            [1, 4, 2, 0],
        ),
        "hints": [
            'Start with the clue "Hitesh sits at the extreme left end of the row". Number the places 1 to 6 from the left end.',
            "After the first few clues: Hitesh is in place 1; Trisha is in place 6.",
            "The full order is: Left to right (facing north): Hitesh, Omkar, Rupesh, Damini, Amar, Trisha. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from the left end (they face north, so left is west).\n"Hitesh sits at the extreme left end of the row": Hitesh is in place 1.\n"Exactly four people sit between Trisha and Hitesh": Trisha is in place 6.\n"Amar sits between Damini and Trisha, next to both": Amar is in place 5; Damini is in place 4.\n"Exactly three people sit between Omkar and Trisha": Omkar is in place 2; Rupesh is in place 3.\nLeft to right (facing north): Hitesh, Omkar, Rupesh, Damini, Amar, Trisha.\nOmkar is in place 2, so 1 person sits to Omkar\'s left.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. People on one side = seats on that side, measured from the person's own facing.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Counted Omkar as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["e7", "m25"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five teammates take their places around a circular table at a kitty party in Agra, with equal gaps between them. All of them face the centre. They are Aarav, Divya, Ira, Neha and Sahil. Left and right are as each person sees them.\nIra sits second to the left of Divya.\nSahil and Aarav sit next to each other.\nSahil sits immediately to the right of Divya.\nWhat is the position of Neha with respect to Aarav?",
        "options": ["Second to the right", "Second to the left", "Third to the right", "Immediately to the right"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Sahil", "Divya", "Aarav", "Neha", "Ira"], "facing": "in"},
            [("kth", "Ira", 2, "left", "Divya"), ("adj", "Sahil", "Aarav"), ("imm", "Sahil", "right", "Divya")],
            ("rel", "Neha", "Aarav"),
            [("right", 2), ("left", 2), ("right", 3), ("right", 1)],
        ),
        "hints": [
            'Start with the clue "Sahil sits immediately to the right of Divya". Put Sahil at position 1 and number the seats clockwise.',
            "After the first few clues: Divya is in position 2; Ira is in position 4.",
            "The full order is: Clockwise from Sahil (all facing the centre): Sahil, Divya, Neha, Ira, Aarav. Read the answer off it.",
        ],
        "solution": 'Put Sahil at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Sahil sits immediately to the right of Divya": Divya is in position 2.\n"Ira sits second to the left of Divya": Ira is in position 4.\n"Sahil and Aarav sit next to each other": Aarav is in position 5; Neha is in position 3.\nClockwise from Sahil (all facing the centre): Sahil, Divya, Neha, Ira, Aarav.\nStarting from Aarav and moving to Aarav\'s right, Neha is second seat.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Off by one seat in the count.",
            3: "Off by one seat in the count.",
        },
        "similar": ["e19", "e20"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a line of chairs at a passport office in Lucknow, five interns sit next to one another in a single row. All of them face north. They are Ankit, Girish, Laxman, Rakhi and Umesh.\nOnly one person sits between Laxman and Ankit.\nUmesh sits at one end of the row.\nAnkit and Umesh sit next to each other.\nRakhi sits at the extreme left end of the row.\nWho sits second to the right of Rakhi?",
        "options": ["Girish", "Laxman", "Ankit", "Umesh"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Girish", "Rakhi", "Laxman", "Ankit", "Umesh"], "facing": "N"},
            [("gap", "Laxman", "Ankit", 1), ("end", "Umesh"), ("adj", "Ankit", "Umesh"), ("end_side", "Rakhi", "left")],
            ("who", "Rakhi", "right", 2),
            ["Girish", "Laxman", "Ankit", "Umesh"],
        ),
        "hints": [
            'Start with the clue "Rakhi sits at the extreme left end of the row". Number the places 1 to 5 from the left end.',
            "After the first few clues: Rakhi is in place 1; Umesh is in place 5.",
            "The full order is: Left to right (facing north): Rakhi, Laxman, Girish, Ankit, Umesh. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Rakhi sits at the extreme left end of the row": Rakhi is in place 1.\n"Umesh sits at one end of the row": Umesh is in place 5.\n"Ankit and Umesh sit next to each other": Ankit is in place 4.\n"Only one person sits between Laxman and Ankit": Girish is in place 3; Laxman is in place 2.\nLeft to right (facing north): Rakhi, Laxman, Girish, Ankit, Umesh.\nGirish sits second to the right of Rakhi.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Stopped one seat short."},
        "distractors": {
            1: "Stopped one seat short.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Umesh sits at one end of the row".',
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six volunteers sit in a straight row on a bench outside a clinic in Surat. All of them face south. They are Anusha, Gauri, Jaya, Mayank, Naveen and Yash. Left and right are as each person sees them.\nOnly one person sits between Yash and Jaya.\nGauri and Jaya sit next to each other.\nOnly one person sits between Naveen and Yash.\nYash sits immediately to the right of Anusha.\nJaya and Mayank sit next to each other.\nExactly two people sit between Yash and Mayank.\nWho are the two people sitting next to Gauri?",
        "options": ["Jaya and Yash", "Anusha and Jaya", "Mayank and Yash", "Anusha and Mayank"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Gauri", "Anusha", "Naveen", "Yash", "Jaya", "Mayank"], "facing": "S"},
            [
                ("gap", "Yash", "Jaya", 1),
                ("adj", "Gauri", "Jaya"),
                ("gap", "Naveen", "Yash", 1),
                ("imm", "Yash", "right", "Anusha"),
                ("adj", "Jaya", "Mayank"),
                ("gap", "Yash", "Mayank", 2),
            ],
            ("nbrs", "Gauri"),
            [("Jaya", "Yash"), ("Anusha", "Jaya"), ("Mayank", "Yash"), ("Anusha", "Mayank")],
        ),
        "hints": [
            'Start with the clue "Yash sits immediately to the right of Anusha". Number the places 1 to 6 from their left end.',
            "After the first few clues: so far the block reads Anusha, Yash (from their left to right; _ is a seat not yet known).",
            "The full order is: From their left to their right (facing south): Naveen, Anusha, Yash, Gauri, Jaya, Mayank. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from their left end (they face south, so their left is the east side).\n"Yash sits immediately to the right of Anusha": so far the block reads Anusha, Yash (from their left to right; _ is a seat not yet known).\n"Exactly two people sit between Yash and Mayank": note it for now; it does not fix a seat on its own yet.\n"Gauri and Jaya sit next to each other": note it for now; it does not fix a seat on its own yet.\n"Jaya and Mayank sit next to each other": so far the block reads Gauri, Jaya, Mayank (from their left to right; _ is a seat not yet known).\n"Only one person sits between Yash and Jaya": Gauri can only be in place 4 or place 3.\n"Only one person sits between Naveen and Yash": Gauri is in place 4; Anusha is in place 2; Naveen is in place 1; Yash is in place 3; Jaya is in place 5; Mayank is in place 6.\nFrom their left to their right (facing south): Naveen, Anusha, Yash, Gauri, Jaya, Mayank.\nGauri sits between Jaya and Yash.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Gauri's left in place of the immediate neighbour Yash.",
        },
        "distractors": {
            1: "Took the person two seats to Gauri's left in place of the immediate neighbour Yash.",
            2: "Took the person two seats to Gauri's right in place of the immediate neighbour Jaya.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["e6", "e11"],
        "seconds": 68,
    },
    {
        "level": "easy",
        "text": "At a cooking class in Amritsar, six writers are seated around a circular table. All of them face the centre. They are Akash, Ishaan, Jatin, Kajal, Malini and Vandana. Left and right are as each person sees them.\nIshaan sits second to the right of Akash.\nKajal sits second to the left of Vandana.\nMalini sits immediately to the right of Akash.\nWho sits immediately to the left of Ishaan?",
        "options": ["Malini", "Kajal", "Akash", "Vandana"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Akash", "Jatin", "Vandana", "Kajal", "Malini", "Ishaan"], "facing": "in"},
            [
                ("kth", "Ishaan", 2, "right", "Akash"),
                ("kth", "Kajal", 2, "left", "Vandana"),
                ("imm", "Malini", "right", "Akash"),
            ],
            ("who", "Ishaan", "left", 1),
            ["Malini", "Kajal", "Akash", "Vandana"],
        ),
        "hints": [
            'Start with the clue "Ishaan sits second to the right of Akash". Put Akash at position 1 and number the seats clockwise.',
            "After the first few clues: Ishaan is in position 5; Malini is in position 6.",
            "The full order is: Clockwise from Akash (all facing the centre): Akash, Vandana, Jatin, Kajal, Ishaan, Malini. Read the answer off it.",
        ],
        "solution": 'Put Akash at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Ishaan sits second to the right of Akash": Ishaan is in position 5.\n"Malini sits immediately to the right of Akash": Malini is in position 6.\n"Kajal sits second to the left of Vandana": Jatin is in position 3; Vandana is in position 2; Kajal is in position 4.\nClockwise from Akash (all facing the centre): Akash, Vandana, Jatin, Kajal, Ishaan, Malini.\nMalini sits immediately to the left of Ishaan.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Ishaan sits second to the right of Akash".',
        },
        "similar": ["e1", "e5"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five colleagues take seats in one line at a row of desks in a coaching class in Kota. All of them face north. They are Alka, Hina, Leela, Manju and Vaishali.\nHina sits at the extreme right end of the row.\nAlka sits between Manju and Hina, next to both.\nExactly two people sit between Hina and Vaishali.\nWhich of these pairs sit next to each other?",
        "options": ["Alka and Manju", "Hina and Manju", "Leela and Manju", "Alka and Leela"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Manju", "Hina", "Alka", "Leela", "Vaishali"], "facing": "N"},
            [("end_side", "Hina", "right"), ("between", "Alka", "Manju", "Hina"), ("gap", "Hina", "Vaishali", 2)],
            ("pair",),
            [("Alka", "Manju"), ("Hina", "Manju"), ("Leela", "Manju"), ("Alka", "Leela")],
        ),
        "hints": [
            'Start with the clue "Hina sits at the extreme right end of the row". Number the places 1 to 5 from the left end.',
            "After the first few clues: Hina is in place 5; Manju is in place 3; Alka is in place 4.",
            "The full order is: Left to right (facing north): Leela, Vaishali, Manju, Alka, Hina. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from the left end (they face north, so left is west).\n"Hina sits at the extreme right end of the row": Hina is in place 5.\n"Alka sits between Manju and Hina, next to both": Manju is in place 3; Alka is in place 4.\n"Exactly two people sit between Hina and Vaishali": Leela is in place 1; Vaishali is in place 2.\nLeft to right (facing north): Leela, Vaishali, Manju, Alka, Hina.\nAlka and Manju sit side by side.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Check each pair against the final order; only seat numbers that differ by one (or wrap round a circle) count.",
        "mistake": {"option": 1, "text": "Hina and Manju have 1 person between them."},
        "distractors": {
            1: "Hina and Manju have 1 person between them.",
            2: "Leela and Manju have 1 person between them.",
            3: "Alka and Leela have 2 people between them.",
        },
        "similar": ["e14", "e15"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six club members sit in a circle at a reading group in Puducherry. All of them face away from the centre. They are Babita, Dhruv, Jagdish, Nupur, Rekha and Sapna. Left and right are as each person sees them.\nNupur sits second to the right of Babita.\nJagdish sits immediately to the left of Sapna.\nRekha sits immediately to the right of Nupur.\nWho are the two people sitting next to Jagdish?",
        "options": ["Rekha and Sapna", "Nupur and Sapna", "Babita and Rekha", "Babita and Nupur"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Nupur", "Sapna", "Jagdish", "Babita", "Dhruv", "Rekha"], "facing": "out"},
            [
                ("kth", "Nupur", 2, "right", "Babita"),
                ("imm", "Jagdish", "left", "Sapna"),
                ("imm", "Rekha", "right", "Nupur"),
            ],
            ("nbrs", "Jagdish"),
            [("Rekha", "Sapna"), ("Nupur", "Sapna"), ("Babita", "Rekha"), ("Babita", "Nupur")],
        ),
        "hints": [
            'Start with the clue "Rekha sits immediately to the right of Nupur". Put Nupur at position 1 and number the seats clockwise.',
            "After the first few clues: Rekha is in position 2; Babita is in position 5.",
            "The full order is: Clockwise from Nupur (all facing outside): Nupur, Rekha, Jagdish, Sapna, Babita, Dhruv. Read the answer off it.",
        ],
        "solution": 'Put Nupur at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Rekha sits immediately to the right of Nupur": Rekha is in position 2.\n"Nupur sits second to the right of Babita": Babita is in position 5.\n"Jagdish sits immediately to the left of Sapna": Sapna is in position 4; Jagdish is in position 3; Dhruv is in position 6.\nClockwise from Nupur (all facing outside): Nupur, Rekha, Jagdish, Sapna, Babita, Dhruv.\nJagdish sits between Rekha and Sapna.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Jagdish's left in place of the immediate neighbour Rekha.",
        },
        "distractors": {
            1: "Took the person two seats to Jagdish's left in place of the immediate neighbour Rekha.",
            2: "Took the person two seats to Jagdish's right in place of the immediate neighbour Sapna.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["e6", "e11"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "At a row at a convocation in Roorkee, six teammates sit next to one another in a single row. All of them face north. They are Asha, Bina, Kabir, Mamta, Shreya and Tulsi.\nShreya and Mamta sit next to each other.\nOnly one person sits between Asha and Shreya.\nTulsi sits immediately to the right of Bina.\nMamta and Bina sit next to each other.\nWhich of the following is true?",
        "options": [
            "Bina sits immediately to the left of Tulsi.",
            "Mamta sits third to the right of Kabir.",
            "Exactly four people sit between Asha and Bina.",
            "Bina sits third to the right of Shreya.",
        ],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Tulsi", "Asha", "Kabir", "Shreya", "Mamta", "Bina"], "facing": "N"},
            [
                ("adj", "Shreya", "Mamta"),
                ("gap", "Asha", "Shreya", 1),
                ("imm", "Tulsi", "right", "Bina"),
                ("adj", "Mamta", "Bina"),
            ],
            ("stmt",),
            [
                ("imm", "Bina", "left", "Tulsi"),
                ("kth", "Mamta", 3, "right", "Kabir"),
                ("gap", "Asha", "Bina", 4),
                ("kth", "Bina", 3, "right", "Shreya"),
            ],
        ),
        "hints": [
            'Start with the clue "Tulsi sits immediately to the right of Bina". Number the places 1 to 6 from the left end.',
            "After the first few clues: so far the block reads Bina, Tulsi (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Asha, Kabir, Shreya, Mamta, Bina, Tulsi. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 6 from the left end (they face north, so left is west).\n"Tulsi sits immediately to the right of Bina": so far the block reads Bina, Tulsi (left to right; _ is a seat not yet known).\n"Only one person sits between Asha and Shreya": note it for now; it does not fix a seat on its own yet.\n"Mamta and Bina sit next to each other": Tulsi can only be in place 3 or place 6.\n"Shreya and Mamta sit next to each other": Tulsi is in place 6; Asha is in place 1; Kabir is in place 2; Shreya is in place 3; Mamta is in place 4; Bina is in place 5.\nLeft to right (facing north): Asha, Kabir, Shreya, Mamta, Bina, Tulsi.\n"Bina sits immediately to the left of Tulsi." is the only one that holds.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Build the full order first; then test each statement against it.",
        "mistake": {"option": 1, "text": "False: Mamta is second, not third, to the right of Kabir."},
        "distractors": {
            1: "False: Mamta is second, not third, to the right of Kabir.",
            2: "False: only 3 sit between Asha and Bina.",
            3: "False: Bina is second, not third, to the right of Shreya.",
        },
        "similar": ["e39", "m17"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Six colleagues sit in a circle at a reunion in Dehradun. All of them face the centre. They are Anil, Jai, Kartik, Pritam, Ritu and Samir. Left and right are as each person sees them.\nAnil sits second to the left of Samir.\nSamir sits immediately to the left of Ritu.\nJai sits immediately to the left of Kartik.\nWhich of the following is true?",
        "options": [
            "Ritu sits between Samir and Jai, next to both.",
            "Pritam sits third to the left of Ritu.",
            "Pritam sits between Anil and Kartik, next to both.",
            "Anil sits immediately to the left of Kartik.",
        ],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Samir", "Kartik", "Jai", "Ritu", "Anil", "Pritam"], "facing": "in"},
            [("kth", "Anil", 2, "left", "Samir"), ("imm", "Samir", "left", "Ritu"), ("imm", "Jai", "left", "Kartik")],
            ("stmt",),
            [
                ("between", "Ritu", "Samir", "Jai"),
                ("kth", "Pritam", 3, "left", "Ritu"),
                ("between", "Pritam", "Anil", "Kartik"),
                ("imm", "Anil", "left", "Kartik"),
            ],
        ),
        "hints": [
            'Start with the clue "Samir sits immediately to the left of Ritu". Put Samir at position 1 and number the seats clockwise.',
            "After the first few clues: Ritu is in position 6; Anil is in position 3.",
            "The full order is: Clockwise from Samir (all facing the centre): Samir, Pritam, Anil, Kartik, Jai, Ritu. Read the answer off it.",
        ],
        "solution": 'Put Samir at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Samir sits immediately to the left of Ritu": Ritu is in position 6.\n"Anil sits second to the left of Samir": Anil is in position 3.\n"Jai sits immediately to the left of Kartik": Kartik is in position 4; Jai is in position 5; Pritam is in position 2.\nClockwise from Samir (all facing the centre): Samir, Pritam, Anil, Kartik, Jai, Ritu.\n"Ritu sits between Samir and Jai, next to both." is the only one that holds.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Build the full order first; then test each statement against it.",
        "mistake": {"option": 1, "text": "False: Pritam is second, not third, to the left of Ritu."},
        "distractors": {
            1: "False: Pritam is second, not third, to the left of Ritu.",
            2: "False: Pritam sits between Anil and Samir, not next to Kartik.",
            3: "False: Anil is on Kartik's right, not left; Jai is on that side.",
        },
        "similar": ["e38", "m17"],
        "seconds": 60,
    },
    {
        "level": "easy",
        "text": "Five bank officers are seated side by side in one row at a row of stools at a tea stall in Shimla. All of them face south. They are Avni, Isha, Kishore, Lavanya and Nikhil. Left and right are as each person sees them.\nNikhil sits immediately to the left of Kishore.\nIsha sits immediately to the right of Kishore.\nNikhil sits immediately to the right of Lavanya.\nNikhil is second from the left end of the row.\nWhat is the position of Lavanya with respect to Kishore?",
        "options": ["Second to the left", "Second to the right", "Third to the left", "Immediately to the left"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Isha", "Kishore", "Lavanya", "Avni", "Nikhil"], "facing": "S"},
            [
                ("imm", "Nikhil", "left", "Kishore"),
                ("imm", "Isha", "right", "Kishore"),
                ("imm", "Nikhil", "right", "Lavanya"),
                ("nth", "Nikhil", 2, "left"),
            ],
            ("rel", "Lavanya", "Kishore"),
            [("left", 2), ("right", 2), ("left", 3), ("left", 1)],
        ),
        "hints": [
            'Start with the clue "Nikhil is second from the left end of the row". Number the places 1 to 5 from their left end.',
            "After the first few clues: Nikhil is in place 2; Kishore is in place 3.",
            "The full order is: From their left to their right (facing south): Lavanya, Nikhil, Kishore, Isha, Avni. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 5 from their left end (they face south, so their left is the east side).\n"Nikhil is second from the left end of the row": Nikhil is in place 2.\n"Nikhil sits immediately to the left of Kishore": Kishore is in place 3.\n"Nikhil sits immediately to the right of Lavanya": Lavanya is in place 1.\n"Isha sits immediately to the right of Kishore": Isha is in place 4; Avni is in place 5.\nFrom their left to their right (facing south): Lavanya, Nikhil, Kishore, Isha, Avni.\nStarting from Kishore and moving to Kishore\'s left, Lavanya is second seat.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Took left as the reader's left; facing south, their left is the east side."},
        "distractors": {
            1: "Took left as the reader's left; facing south, their left is the east side.",
            2: "Off by one seat in the count.",
            3: "Off by one seat in the count.",
        },
        "similar": ["e19", "e20"],
        "seconds": 60,
    },
    {
        "level": "medium",
        "text": "At the front row of a cinema hall in Pune, seven cousins sit next to one another in a single row. All of them face north. They are Ambika, Gagan, Hitesh, Jeevan, Komal, Mahesh and Tanmay.\nTanmay sits somewhere to the right of Hitesh (not necessarily next to Hitesh).\nJeevan sits second to the left of Ambika.\nGagan sits third to the left of Tanmay.\nMahesh sits third to the left of Ambika.\nGagan sits immediately to the right of Komal.\nWho sits second to the left of Gagan?",
        "options": ["Hitesh", "Jeevan", "Komal", "Mahesh"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Hitesh", "Ambika", "Tanmay", "Mahesh", "Komal", "Jeevan", "Gagan"],
                "facing": "N",
            },
            [
                ("somewhere", "Tanmay", "Hitesh", "right"),
                ("kth", "Jeevan", 2, "left", "Ambika"),
                ("kth", "Gagan", 3, "left", "Tanmay"),
                ("kth", "Mahesh", 3, "left", "Ambika"),
                ("imm", "Gagan", "right", "Komal"),
            ],
            ("who", "Gagan", "left", 2),
            ["Hitesh", "Jeevan", "Komal", "Mahesh"],
        ),
        "hints": [
            'Start with the clue "Gagan sits third to the left of Tanmay". Number the places 1 to 7 from the left end.',
            "After the first few clues: so far the block reads Gagan, _, _, Tanmay (left to right; _ is a seat not yet known); so far the block reads Jeevan, _, Ambika (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Hitesh, Komal, Gagan, Mahesh, Jeevan, Tanmay, Ambika. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from the left end (they face north, so left is west).\n"Gagan sits third to the left of Tanmay": so far the block reads Gagan, _, _, Tanmay (left to right; _ is a seat not yet known).\n"Jeevan sits second to the left of Ambika": so far the block reads Jeevan, _, Ambika (left to right; _ is a seat not yet known).\n"Gagan sits immediately to the right of Komal": Ambika can only be in place 6 or place 7.\n"Mahesh sits third to the left of Ambika": Hitesh can only be in place 1 or place 7.\n"Tanmay sits somewhere to the right of Hitesh (not necessarily next to Hitesh)": Hitesh is in place 1; Ambika is in place 7; Tanmay is in place 6; Mahesh is in place 4; Komal is in place 2; Jeevan is in place 5; Gagan is in place 3.\nLeft to right (facing north): Hitesh, Komal, Gagan, Mahesh, Jeevan, Tanmay, Ambika.\nHitesh sits second to the left of Gagan.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Stopped one seat short.",
            3: 'Possible only if you overlook the clue "Jeevan sits second to the left of Ambika".',
        },
        "similar": ["m3", "m5"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight trainees are seated side by side in one row at a row of stools at a tea stall in Shimla. All of them face north. They are Alka, Girish, Manoj, Nirmala, Usha, Vikram, Yamini and Zoya.\nManoj sits immediately to the right of Zoya.\nVikram sits immediately to the right of Alka.\nOnly one person sits between Vikram and Yamini.\nUsha sits second to the right of Alka.\nExactly three people sit to the right of Usha.\nOnly one person sits between Usha and Nirmala.\nWho sits third from the left end of the row?",
        "options": ["Alka", "Yamini", "Manoj", "Vikram"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Zoya", "Usha", "Vikram", "Girish", "Yamini", "Manoj", "Nirmala", "Alka"],
                "facing": "N",
            },
            [
                ("imm", "Manoj", "right", "Zoya"),
                ("imm", "Vikram", "right", "Alka"),
                ("gap", "Vikram", "Yamini", 1),
                ("kth", "Usha", 2, "right", "Alka"),
                ("count_side", "Usha", 3, "right"),
                ("gap", "Usha", "Nirmala", 1),
            ],
            ("seatk", 3, "left"),
            ["Alka", "Yamini", "Manoj", "Vikram"],
        ),
        "hints": [
            'Start with the clue "Exactly three people sit to the right of Usha". Number the places 1 to 8 from the left end.',
            "After the first few clues: Usha is in place 5; Alka is in place 3.",
            "The full order is: Left to right (facing north): Zoya, Manoj, Alka, Vikram, Usha, Yamini, Nirmala, Girish. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from the left end (they face north, so left is west).\n"Exactly three people sit to the right of Usha": Usha is in place 5.\n"Usha sits second to the right of Alka": Alka is in place 3.\n"Vikram sits immediately to the right of Alka": Vikram is in place 4.\n"Only one person sits between Usha and Nirmala": Nirmala is in place 7.\n"Manoj sits immediately to the right of Zoya": Zoya is in place 1; Manoj is in place 2.\n"Only one person sits between Vikram and Yamini": Girish is in place 8; Yamini is in place 6.\nLeft to right (facing north): Zoya, Manoj, Alka, Vikram, Usha, Yamini, Nirmala, Girish.\nCounting from the left end, the third person is Alka.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Count from the named end, starting at 1.",
        "mistake": {"option": 1, "text": "Counted from the right end."},
        "distractors": {
            1: "Counted from the right end.",
            2: "Counted one place too few.",
            3: "Counted one place too many.",
        },
        "similar": ["e2", "e8"],
        "seconds": 108,
    },
    {
        "level": "medium",
        "text": "Seven trainees sit in a straight row on the dais of a debate contest in Guwahati. All of them face south. They are Anika, Damini, Farhan, Ganesh, Naveen, Siddharth and Waseem. Left and right are as each person sees them.\nExactly two people sit between Anika and Naveen.\nWaseem sits somewhere to the left of Damini (not necessarily next to Damini).\nExactly three people sit between Farhan and Siddharth.\nFarhan sits somewhere to the left of Naveen (not necessarily next to Naveen).\nAnika and Siddharth sit next to each other.\nWaseem sits second to the left of Siddharth.\nWho sits immediately to the left of Naveen?",
        "options": ["Damini", "Siddharth", "Farhan", "Waseem"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Ganesh", "Damini", "Waseem", "Anika", "Naveen", "Farhan", "Siddharth"],
                "facing": "S",
            },
            [
                ("gap", "Anika", "Naveen", 2),
                ("somewhere", "Waseem", "Damini", "left"),
                ("gap", "Farhan", "Siddharth", 3),
                ("somewhere", "Farhan", "Naveen", "left"),
                ("adj", "Anika", "Siddharth"),
                ("kth", "Waseem", 2, "left", "Siddharth"),
            ],
            ("who", "Naveen", "left", 1),
            ["Damini", "Siddharth", "Farhan", "Waseem"],
        ),
        "hints": [
            'Start with the clue "Waseem sits second to the left of Siddharth". Number the places 1 to 7 from their left end.',
            "After the first few clues: so far the block reads Waseem, _, Siddharth (from their left to right; _ is a seat not yet known).",
            "The full order is: From their left to their right (facing south): Farhan, Ganesh, Waseem, Anika, Siddharth, Damini, Naveen. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from their left end (they face south, so their left is the east side).\n"Waseem sits second to the left of Siddharth": so far the block reads Waseem, _, Siddharth (from their left to right; _ is a seat not yet known).\n"Exactly two people sit between Anika and Naveen": note it for now; it does not fix a seat on its own yet.\n"Exactly three people sit between Farhan and Siddharth": note it for now; it does not fix a seat on its own yet.\n"Anika and Siddharth sit next to each other": Waseem can only be in place 3 or place 1.\n"Farhan sits somewhere to the left of Naveen (not necessarily next to Naveen)": Waseem is in place 3; Anika is in place 4; Naveen is in place 7; Farhan is in place 1; Siddharth is in place 5.\n"Waseem sits somewhere to the left of Damini (not necessarily next to Damini)": Ganesh is in place 2; Damini is in place 6.\nFrom their left to their right (facing south): Farhan, Ganesh, Waseem, Anika, Siddharth, Damini, Naveen.\nDamini sits immediately to the left of Naveen.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went one seat too far."},
        "distractors": {
            1: "Went one seat too far.",
            2: 'Possible only if you overlook the clue "Exactly two people sit between Anika and Naveen".',
            3: 'Possible only if you overlook the clue "Exactly two people sit between Anika and Naveen".',
        },
        "similar": ["m1", "m5"],
        "seconds": 108,
    },
    {
        "level": "medium",
        "text": "Eight teachers are seated side by side in one row at a pew-like bench at a railway waiting room in Itarsi. All of them face north. They are Amar, Balraj, Jyoti, Kamal, Nupur, Pankaj, Sachin and Vimal.\nOnly one person sits between Nupur and Jyoti.\nVimal sits somewhere to the left of Amar (not necessarily next to Amar).\nPankaj sits third to the right of Jyoti.\nJyoti sits somewhere to the right of Kamal (not necessarily next to Kamal).\nVimal sits second to the left of Balraj.\nBalraj sits second to the left of Pankaj.\nSachin and Balraj sit next to each other.\nHow many people sit between Balraj and Vimal?",
        "options": ["1", "2", "3", "0"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Sachin", "Kamal", "Balraj", "Amar", "Nupur", "Jyoti", "Pankaj", "Vimal"],
                "facing": "N",
            },
            [
                ("gap", "Nupur", "Jyoti", 1),
                ("somewhere", "Vimal", "Amar", "left"),
                ("kth", "Pankaj", 3, "right", "Jyoti"),
                ("somewhere", "Jyoti", "Kamal", "right"),
                ("kth", "Vimal", 2, "left", "Balraj"),
                ("kth", "Balraj", 2, "left", "Pankaj"),
                ("adj", "Sachin", "Balraj"),
            ],
            ("gap", "Balraj", "Vimal"),
            [1, 2, 3, 0],
        ),
        "hints": [
            'Start with the clue "Pankaj sits third to the right of Jyoti". Number the places 1 to 8 from the left end.',
            "After the first few clues: so far the block reads Jyoti, _, _, Pankaj (left to right; _ is a seat not yet known); so far the block reads Vimal, _, Balraj (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Kamal, Nupur, Vimal, Jyoti, Balraj, Sachin, Pankaj, Amar. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from the left end (they face north, so left is west).\n"Pankaj sits third to the right of Jyoti": so far the block reads Jyoti, _, _, Pankaj (left to right; _ is a seat not yet known).\n"Vimal sits second to the left of Balraj": so far the block reads Vimal, _, Balraj (left to right; _ is a seat not yet known).\n"Sachin and Balraj sit next to each other": note it for now; it does not fix a seat on its own yet.\n"Balraj sits second to the left of Pankaj": so far the block reads Vimal, Jyoti, Balraj, Sachin, Pankaj (left to right; _ is a seat not yet known).\n"Only one person sits between Nupur and Jyoti": so far the block reads Nupur, Vimal, Jyoti, Balraj, Sachin, Pankaj (left to right; _ is a seat not yet known).\n"Vimal sits somewhere to the left of Amar (not necessarily next to Amar)": Sachin can only be in place 5 or place 6.\n"Jyoti sits somewhere to the right of Kamal (not necessarily next to Kamal)": Sachin is in place 6; Kamal is in place 1; Balraj is in place 5; Amar is in place 8; Nupur is in place 2; Jyoti is in place 4; Pankaj is in place 7; Vimal is in place 3.\nLeft to right (facing north): Kamal, Nupur, Vimal, Jyoti, Balraj, Sachin, Pankaj, Amar.\nBalraj is in place 5 and Vimal in place 3, so 1 person sits between them.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. People between = difference of seat numbers minus 1.",
        "mistake": {"option": 1, "text": "Took the difference of the seat numbers; the people between are one fewer."},
        "distractors": {
            1: "Took the difference of the seat numbers; the people between are one fewer.",
            2: "Counted Balraj and Vimal themselves as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["m33", "m39"],
        "seconds": 116,
    },
    {
        "level": "medium",
        "text": "Eight interns sit in a circle at a Holi party in Mathura. All of them face the centre. They are Arpita, Champa, Divya, Keshav, Leela, Neel, Rekha and Urmila. Left and right are as each person sees them.\nRekha sits second to the left of Champa.\nKeshav sits between Leela and Arpita, next to both.\nArpita sits second to the left of Rekha.\nDivya sits second to the right of Keshav.\nKeshav sits second to the right of Urmila.\nWho sits second to the left of Divya?",
        "options": ["Keshav", "Neel", "Arpita", "Leela"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Keshav", "Arpita", "Rekha", "Urmila", "Champa", "Leela", "Divya", "Neel"],
                "facing": "in",
            },
            [
                ("kth", "Rekha", 2, "left", "Champa"),
                ("between", "Keshav", "Leela", "Arpita"),
                ("kth", "Arpita", 2, "left", "Rekha"),
                ("kth", "Divya", 2, "right", "Keshav"),
                ("kth", "Keshav", 2, "right", "Urmila"),
            ],
            ("who", "Divya", "left", 2),
            ["Keshav", "Neel", "Arpita", "Leela"],
        ),
        "hints": [
            'Start with the clue "Keshav sits second to the right of Urmila". Put Keshav at position 1 and number the seats clockwise.',
            "After the first few clues: Urmila is in position 3; Divya is in position 7.",
            "The full order is: Clockwise from Keshav (all facing the centre): Keshav, Leela, Urmila, Champa, Neel, Rekha, Divya, Arpita. Read the answer off it.",
        ],
        "solution": 'Put Keshav at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Keshav sits second to the right of Urmila": Urmila is in position 3.\n"Divya sits second to the right of Keshav": Divya is in position 7.\n"Keshav sits between Leela and Arpita, next to both": Arpita can only be in position 2 or position 8.\n"Arpita sits second to the left of Rekha": Arpita is in position 8; Rekha is in position 6; Leela is in position 2.\n"Rekha sits second to the left of Champa": Champa is in position 4; Neel is in position 5.\nClockwise from Keshav (all facing the centre): Keshav, Leela, Urmila, Champa, Neel, Rekha, Divya, Arpita.\nKeshav sits second to the left of Divya.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Stopped one seat short.",
            3: "Went one seat too far.",
        },
        "similar": ["m1", "m3"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven friends sit in a circle at a reunion in Dehradun. All of them face the centre. They are Anand, Chandan, Dhruv, Mihir, Rakhi, Shobha and Uma. Left and right are as each person sees them.\nShobha and Uma sit next to each other.\nChandan sits immediately to the left of Shobha.\nChandan sits immediately to the right of Dhruv.\nAnand sits third to the left of Chandan.\nRakhi sits immediately to the right of Anand.\nGoing clockwise from Chandan to Anand, how many people sit between them?",
        "options": ["2", "3", "1", "4"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Chandan", "Dhruv", "Shobha", "Uma", "Anand", "Rakhi", "Mihir"],
                "facing": "in",
            },
            [
                ("adj", "Shobha", "Uma"),
                ("imm", "Chandan", "left", "Shobha"),
                ("imm", "Chandan", "right", "Dhruv"),
                ("kth", "Anand", 3, "left", "Chandan"),
                ("imm", "Rakhi", "right", "Anand"),
            ],
            ("cw", "Chandan", "Anand"),
            [2, 3, 1, 4],
        ),
        "hints": [
            'Start with the clue "Chandan sits immediately to the left of Shobha". Put Chandan at position 1 and number the seats clockwise.',
            "After the first few clues: Shobha is in position 7; Anand is in position 4.",
            "The full order is: Clockwise from Chandan (all facing the centre): Chandan, Dhruv, Rakhi, Anand, Mihir, Uma, Shobha. Read the answer off it.",
        ],
        "solution": 'Put Chandan at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Chandan sits immediately to the left of Shobha": Shobha is in position 7.\n"Anand sits third to the left of Chandan": Anand is in position 4.\n"Rakhi sits immediately to the right of Anand": Rakhi is in position 3.\n"Shobha and Uma sit next to each other": Uma is in position 6.\n"Chandan sits immediately to the right of Dhruv": Dhruv is in position 2; Mihir is in position 5.\nClockwise from Chandan (all facing the centre): Chandan, Dhruv, Rakhi, Anand, Mihir, Uma, Shobha.\nClockwise from Chandan: Chandan, Dhruv, Rakhi, Anand. That is 2 between them.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Walk clockwise from the first person and count only those strictly between.",
        "mistake": {"option": 1, "text": "Counted anticlockwise instead of clockwise."},
        "distractors": {
            1: "Counted anticlockwise instead of clockwise.",
            2: "Missed one person in the count.",
            3: "Counted both Chandan and Anand.",
        },
        "similar": ["m26", "h20"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight managers take their places around a circular table at a puja committee meeting in Bhubaneswar, with equal gaps between them. All of them face away from the centre. They are Gargi, Indu, Kusum, Namita, Prem, Raghav, Shreya and Tushar. Left and right are as each person sees them.\nTushar sits third to the right of Namita.\nTushar sits immediately to the left of Indu.\nGargi sits third to the right of Indu.\nPrem sits immediately to the left of Tushar.\nRaghav sits immediately to the right of Shreya.\nWho sits immediately to the left of Shreya?",
        "options": ["Indu", "Raghav", "Tushar", "Gargi"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Tushar", "Indu", "Gargi", "Shreya", "Raghav", "Namita", "Prem", "Kusum"],
                "facing": "out",
            },
            [
                ("kth", "Tushar", 3, "right", "Namita"),
                ("imm", "Tushar", "left", "Indu"),
                ("kth", "Gargi", 3, "right", "Indu"),
                ("imm", "Prem", "left", "Tushar"),
                ("imm", "Raghav", "right", "Shreya"),
            ],
            ("who", "Shreya", "left", 1),
            ["Indu", "Raghav", "Tushar", "Gargi"],
        ),
        "hints": [
            'Start with the clue "Tushar sits third to the right of Namita". Put Tushar at position 1 and number the seats clockwise.',
            "After the first few clues: Namita is in position 6; Indu is in position 2.",
            "The full order is: Clockwise from Tushar (all facing outside): Tushar, Indu, Shreya, Raghav, Gargi, Namita, Kusum, Prem. Read the answer off it.",
        ],
        "solution": 'Put Tushar at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Tushar sits third to the right of Namita": Namita is in position 6.\n"Tushar sits immediately to the left of Indu": Indu is in position 2.\n"Gargi sits third to the right of Indu": Gargi is in position 5.\n"Prem sits immediately to the left of Tushar": Prem is in position 8.\n"Raghav sits immediately to the right of Shreya": Shreya is in position 3; Raghav is in position 4; Kusum is in position 7.\nClockwise from Tushar (all facing outside): Tushar, Indu, Shreya, Raghav, Gargi, Namita, Kusum, Prem.\nIndu sits immediately to the left of Shreya.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Used the centre-facing rule; facing outside, left is anticlockwise."},
        "distractors": {
            1: "Used the centre-facing rule; facing outside, left is anticlockwise.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Tushar sits third to the right of Namita".',
        },
        "similar": ["m1", "m3"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight volunteers sit in a circle at a hackathon in Bengaluru. All of them face the centre. They are Ankit, Chetan, Deepa, Ira, Karan, Prakash, Rohan and Vineeta. Left and right are as each person sees them.\nVineeta sits third to the left of Deepa.\nDeepa sits immediately to the right of Ankit.\nPrakash sits third to the right of Ira.\nPrakash sits directly opposite Chetan.\nKaran sits immediately to the left of Vineeta.\nWho sits directly opposite Ankit?",
        "options": ["Ira", "Chetan", "Karan", "Vineeta"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Vineeta", "Prakash", "Karan", "Ira", "Chetan", "Rohan", "Ankit", "Deepa"],
                "facing": "in",
            },
            [
                ("kth", "Vineeta", 3, "left", "Deepa"),
                ("imm", "Deepa", "right", "Ankit"),
                ("kth", "Prakash", 3, "right", "Ira"),
                ("opp", "Prakash", "Chetan"),
                ("imm", "Karan", "left", "Vineeta"),
            ],
            ("opp", "Ankit"),
            ["Ira", "Chetan", "Karan", "Vineeta"],
        ),
        "hints": [
            'Start with the clue "Vineeta sits third to the left of Deepa". Put Vineeta at position 1 and number the seats clockwise.',
            "After the first few clues: Deepa is in position 6; Karan is in position 2.",
            "The full order is: Clockwise from Vineeta (all facing the centre): Vineeta, Karan, Ira, Chetan, Rohan, Deepa, Ankit, Prakash. Read the answer off it.",
        ],
        "solution": 'Put Vineeta at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Vineeta sits third to the left of Deepa": Deepa is in position 6.\n"Karan sits immediately to the left of Vineeta": Karan is in position 2.\n"Deepa sits immediately to the right of Ankit": Ankit is in position 7.\n"Prakash sits directly opposite Chetan": Prakash can only be in position 4 or position 8.\n"Prakash sits third to the right of Ira": Prakash is in position 8; Ira is in position 3; Chetan is in position 4; Rohan is in position 5.\nClockwise from Vineeta (all facing the centre): Vineeta, Karan, Ira, Chetan, Rohan, Deepa, Ankit, Prakash.\nIra is in position 3, opposite Ankit in position 7.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. In an even circle the opposite seat is half the table away; in facing rows it has the same seat number.",
        "mistake": {"option": 1, "text": "Picked Chetan, who sits next to the person opposite Ankit."},
        "distractors": {
            1: "Picked Chetan, who sits next to the person opposite Ankit.",
            2: "Picked Karan, who sits next to the person opposite Ankit.",
            3: 'Possible only if you overlook the clue "Vineeta sits third to the left of Deepa".',
        },
        "similar": ["m30", "e10"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "At the stalls of a music concert in Thrissur, seven volunteers sit next to one another in a single row. All of them face north. They are Akash, Ekta, Hema, Nitin, Salim, Trisha and Umesh.\nOnly one person sits between Nitin and Akash.\nTrisha sits somewhere to the left of Hema (not necessarily next to Hema).\nUmesh is second from the left end of the row.\nTrisha sits immediately to the left of Nitin.\nOnly one person sits between Ekta and Nitin.\nNitin sits somewhere to the right of Ekta (not necessarily next to Ekta).\nWho sits second to the right of the person who sits immediately to the left of Nitin?",
        "options": ["Hema", "Trisha", "Umesh", "Akash"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Salim", "Umesh", "Ekta", "Hema", "Trisha", "Nitin", "Akash"], "facing": "N"},
            [
                ("gap", "Nitin", "Akash", 1),
                ("somewhere", "Trisha", "Hema", "left"),
                ("nth", "Umesh", 2, "left"),
                ("imm", "Trisha", "left", "Nitin"),
                ("gap", "Ekta", "Nitin", 1),
                ("somewhere", "Nitin", "Ekta", "right"),
            ],
            ("chain", "Nitin", "left", 1, "right", 2),
            ["Hema", "Trisha", "Umesh", "Akash"],
        ),
        "hints": [
            'Start with the clue "Umesh is second from the left end of the row". Number the places 1 to 7 from the left end.',
            "After the first few clues: Umesh is in place 2; so far the block reads Trisha, Nitin (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Salim, Umesh, Ekta, Trisha, Nitin, Hema, Akash. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from the left end (they face north, so left is west).\n"Umesh is second from the left end of the row": Umesh is in place 2.\n"Trisha sits immediately to the left of Nitin": so far the block reads Trisha, Nitin (left to right; _ is a seat not yet known).\n"Only one person sits between Nitin and Akash": note it for now; it does not fix a seat on its own yet.\n"Only one person sits between Ekta and Nitin": Trisha is in place 4; Nitin is in place 5.\n"Trisha sits somewhere to the left of Hema (not necessarily next to Hema)": Salim is in place 1; Hema is in place 6.\n"Nitin sits somewhere to the right of Ekta (not necessarily next to Ekta)": Ekta is in place 3; Akash is in place 7.\nLeft to right (facing north): Salim, Umesh, Ekta, Trisha, Nitin, Hema, Akash.\nTrisha sits immediately to the left of Nitin, and Hema sits second to the right of Trisha.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Do it in two steps: find the first person, then move from that person.",
        "mistake": {"option": 1, "text": "Stopped at the first step (Trisha) instead of going on from there."},
        "distractors": {
            1: "Stopped at the first step (Trisha) instead of going on from there.",
            2: "Took the second step on the wrong side of Trisha.",
            3: 'Possible only if you overlook the clue "Only one person sits between Nitin and Akash".',
        },
        "similar": ["m10", "m36"],
        "seconds": 108,
    },
    {
        "level": "medium",
        "text": "Eight artists sit in a circle at a Diwali dinner in Delhi. All of them face the centre. They are Bhavna, Diya, Kanika, Mayank, Pranav, Sudha, Tara and Vinay. Left and right are as each person sees them.\nMayank sits immediately to the right of Pranav.\nDiya sits second to the left of Mayank.\nTara sits third to the right of Mayank.\nMayank sits immediately to the left of Kanika.\nVinay sits second to the right of Sudha.\nWho sits immediately to the right of the person who sits second to the right of Sudha?",
        "options": ["Bhavna", "Kanika", "Vinay", "Tara"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Mayank", "Sudha", "Vinay", "Diya", "Kanika", "Pranav", "Bhavna", "Tara"],
                "facing": "in",
            },
            [
                ("imm", "Mayank", "right", "Pranav"),
                ("kth", "Diya", 2, "left", "Mayank"),
                ("kth", "Tara", 3, "right", "Mayank"),
                ("imm", "Mayank", "left", "Kanika"),
                ("kth", "Vinay", 2, "right", "Sudha"),
            ],
            ("chain", "Sudha", "right", 2, "right", 1),
            ["Bhavna", "Kanika", "Vinay", "Tara"],
        ),
        "hints": [
            'Start with the clue "Diya sits second to the left of Mayank". Put Mayank at position 1 and number the seats clockwise.',
            "After the first few clues: Diya is in position 3; Kanika is in position 8.",
            "The full order is: Clockwise from Mayank (all facing the centre): Mayank, Pranav, Diya, Bhavna, Vinay, Tara, Sudha, Kanika. Read the answer off it.",
        ],
        "solution": 'Put Mayank at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Diya sits second to the left of Mayank": Diya is in position 3.\n"Mayank sits immediately to the left of Kanika": Kanika is in position 8.\n"Mayank sits immediately to the right of Pranav": Pranav is in position 2.\n"Tara sits third to the right of Mayank": Tara is in position 6.\n"Vinay sits second to the right of Sudha": Sudha is in position 7; Vinay is in position 5; Bhavna is in position 4.\nClockwise from Mayank (all facing the centre): Mayank, Pranav, Diya, Bhavna, Vinay, Tara, Sudha, Kanika.\nVinay sits second to the right of Sudha, and Bhavna sits immediately to the right of Vinay.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Do it in two steps: find the first person, then move from that person.",
        "mistake": {
            "option": 1,
            "text": "Found the first person on the wrong side of Sudha. Went the wrong way round: facing the centre, left is clockwise.",
        },
        "distractors": {
            1: "Found the first person on the wrong side of Sudha. Went the wrong way round: facing the centre, left is clockwise.",
            2: "Stopped at the first step (Vinay) instead of going on from there.",
            3: "Took the second step on the wrong side of Vinay.",
        },
        "similar": ["m9", "m36"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight volunteers sit in a straight row on a row of seats at an IPL fan park in Raipur. All of them face south. They are Aman, Bindu, Gita, Kiran, Neha, Riya, Sahil and Vandana. Left and right are as each person sees them.\nExactly two people sit between Gita and Aman.\nVandana sits third to the left of Riya.\nKiran sits somewhere to the right of Sahil (not necessarily next to Sahil).\nNeha and Aman sit next to each other.\nSahil sits second to the right of Vandana.\nNeha sits immediately to the left of Vandana.\nGita sits somewhere to the right of Bindu (not necessarily next to Bindu).\nWhat is the position of Vandana with respect to Gita?",
        "options": ["Immediately to the left", "Immediately to the right", "Second to the left", "Third to the left"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Neha", "Vandana", "Riya", "Kiran", "Bindu", "Gita", "Sahil", "Aman"],
                "facing": "S",
            },
            [
                ("gap", "Gita", "Aman", 2),
                ("kth", "Vandana", 3, "left", "Riya"),
                ("somewhere", "Kiran", "Sahil", "right"),
                ("adj", "Neha", "Aman"),
                ("kth", "Sahil", 2, "right", "Vandana"),
                ("imm", "Neha", "left", "Vandana"),
                ("somewhere", "Gita", "Bindu", "right"),
            ],
            ("rel", "Vandana", "Gita"),
            [("left", 1), ("right", 1), ("left", 2), ("left", 3)],
        ),
        "hints": [
            'Start with the clue "Vandana sits third to the left of Riya". Number the places 1 to 8 from their left end.',
            "After the first few clues: so far the block reads Vandana, _, _, Riya (from their left to right; _ is a seat not yet known); so far the block reads Neha, Vandana, _, _, Riya (from their left to right; _ is a seat not yet known).",
            "The full order is: From their left to their right (facing south): Bindu, Aman, Neha, Vandana, Gita, Sahil, Riya, Kiran. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from their left end (they face south, so their left is the east side).\n"Vandana sits third to the left of Riya": so far the block reads Vandana, _, _, Riya (from their left to right; _ is a seat not yet known).\n"Neha sits immediately to the left of Vandana": so far the block reads Neha, Vandana, _, _, Riya (from their left to right; _ is a seat not yet known).\n"Neha and Aman sit next to each other": so far the block reads Aman, Neha, Vandana, _, _, Riya (from their left to right; _ is a seat not yet known).\n"Sahil sits second to the right of Vandana": so far the block reads Aman, Neha, Vandana, _, Sahil, Riya (from their left to right; _ is a seat not yet known).\n"Exactly two people sit between Gita and Aman": so far the block reads Aman, Neha, Vandana, Gita, Sahil, Riya (from their left to right; _ is a seat not yet known).\n"Gita sits somewhere to the right of Bindu (not necessarily next to Bindu)": Neha can only be in place 4 or place 3.\n"Kiran sits somewhere to the right of Sahil (not necessarily next to Sahil)": Neha is in place 3; Vandana is in place 4; Riya is in place 7; Kiran is in place 8; Bindu is in place 1; Gita is in place 5; Sahil is in place 6; Aman is in place 2.\nFrom their left to their right (facing south): Bindu, Aman, Neha, Vandana, Gita, Sahil, Riya, Kiran.\nStarting from Gita and moving to Gita\'s left, Vandana is the very next seat.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Took left as the reader's left; facing south, their left is the east side."},
        "distractors": {
            1: "Took left as the reader's left; facing south, their left is the east side.",
            2: "Off by one seat in the count.",
            3: "Counted the people in between as seats twice.",
        },
        "similar": ["m12", "m34"],
        "seconds": 116,
    },
    {
        "level": "medium",
        "text": "Seven students take their places around a circular table at a seminar in Mangaluru, with equal gaps between them. All of them face away from the centre. They are Bhumi, Harish, Lata, Radha, Suresh, Tulsi and Yash. Left and right are as each person sees them.\nHarish sits third to the right of Radha.\nTulsi and Bhumi sit next to each other.\nHarish sits third to the left of Yash.\nSuresh sits immediately to the right of Radha.\nBhumi and Harish sit next to each other.\nWhat is the position of Harish with respect to Radha?",
        "options": ["Third to the right", "Third to the left", "Fourth to the right", "Second to the right"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Harish", "Tulsi", "Lata", "Radha", "Suresh", "Bhumi", "Yash"],
                "facing": "out",
            },
            [
                ("kth", "Harish", 3, "right", "Radha"),
                ("adj", "Tulsi", "Bhumi"),
                ("kth", "Harish", 3, "left", "Yash"),
                ("imm", "Suresh", "right", "Radha"),
                ("adj", "Bhumi", "Harish"),
            ],
            ("rel", "Harish", "Radha"),
            [("right", 3), ("left", 3), ("right", 4), ("right", 2)],
        ),
        "hints": [
            'Start with the clue "Harish sits third to the left of Yash". Put Harish at position 1 and number the seats clockwise.',
            "After the first few clues: Yash is in position 4; Radha is in position 5.",
            "The full order is: Clockwise from Harish (all facing outside): Harish, Bhumi, Tulsi, Yash, Radha, Suresh, Lata. Read the answer off it.",
        ],
        "solution": 'Put Harish at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Harish sits third to the left of Yash": Yash is in position 4.\n"Harish sits third to the right of Radha": Radha is in position 5.\n"Suresh sits immediately to the right of Radha": Suresh is in position 6.\n"Tulsi and Bhumi sit next to each other": Lata is in position 7.\n"Bhumi and Harish sit next to each other": Tulsi is in position 3; Bhumi is in position 2.\nClockwise from Harish (all facing outside): Harish, Bhumi, Tulsi, Yash, Radha, Suresh, Lata.\nStarting from Radha and moving to Radha\'s right, Harish is third seat.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Used the centre-facing rule; facing outside, left is anticlockwise."},
        "distractors": {
            1: "Used the centre-facing rule; facing outside, left is anticlockwise.",
            2: "Off by one seat in the count.",
            3: "Off by one seat in the count.",
        },
        "similar": ["m11", "m34"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven volunteers are seated side by side in one row at a row of chairs at a job fair in Noida. All of them face north. They are Akshay, Elina, Feroz, Gurpreet, Lalit, Om and Tanvi.\nAkshay sits third to the right of Feroz.\nOnly one person sits between Feroz and Gurpreet.\nLalit sits immediately to the right of Elina.\nOnly one person sits between Om and Lalit.\nAkshay and Lalit sit next to each other.\nIf Feroz and Tanvi swap seats, who will sit immediately to the right of Elina?",
        "options": ["Lalit", "Tanvi", "Om", "Gurpreet"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Om", "Feroz", "Gurpreet", "Elina", "Akshay", "Tanvi", "Lalit"],
                "facing": "N",
            },
            [
                ("kth", "Akshay", 3, "right", "Feroz"),
                ("gap", "Feroz", "Gurpreet", 1),
                ("imm", "Lalit", "right", "Elina"),
                ("gap", "Om", "Lalit", 1),
                ("adj", "Akshay", "Lalit"),
            ],
            ("swapwho", "Feroz", "Tanvi", "Elina", "right", 1),
            ["Lalit", "Tanvi", "Om", "Gurpreet"],
        ),
        "hints": [
            'Start with the clue "Akshay sits third to the right of Feroz". Number the places 1 to 7 from the left end.',
            "After the first few clues: so far the block reads Feroz, _, _, Akshay (left to right; _ is a seat not yet known); so far the block reads Elina, Lalit (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Gurpreet, Tanvi, Feroz, Elina, Lalit, Akshay, Om. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from the left end (they face north, so left is west).\n"Akshay sits third to the right of Feroz": so far the block reads Feroz, _, _, Akshay (left to right; _ is a seat not yet known).\n"Lalit sits immediately to the right of Elina": so far the block reads Elina, Lalit (left to right; _ is a seat not yet known).\n"Only one person sits between Om and Lalit": note it for now; it does not fix a seat on its own yet.\n"Only one person sits between Feroz and Gurpreet": note it for now; it does not fix a seat on its own yet.\n"Akshay and Lalit sit next to each other": Om is in place 7; Feroz is in place 3; Gurpreet is in place 1; Elina is in place 4; Akshay is in place 6; Tanvi is in place 2; Lalit is in place 5.\nLeft to right (facing north): Gurpreet, Tanvi, Feroz, Elina, Lalit, Akshay, Om.\nAfter the swap, Lalit sits immediately to the right of Elina.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Write the order out, swap the two names in place, then read off the seat.",
        "mistake": {"option": 1, "text": "Looked on the wrong side of Elina after the swap."},
        "distractors": {
            1: "Looked on the wrong side of Elina after the swap.",
            2: 'Possible only if you overlook the clue "Lalit sits immediately to the right of Elina".',
            3: 'Possible only if you overlook the clue "Lalit sits immediately to the right of Elina".',
        },
        "similar": ["m14", "h16"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight volunteers sit in a circle at a placement prep session in Warangal. All of them face the centre. They are Aakash, Bharat, Harsha, Jaya, Kavya, Nisha, Rahul and Sneha. Left and right are as each person sees them.\nRahul sits third to the right of Nisha.\nSneha sits third to the left of Harsha.\nKavya sits immediately to the right of Sneha.\nAakash and Nisha sit next to each other.\nRahul sits between Bharat and Sneha, next to both.\nIf Sneha and Rahul swap seats, who will sit immediately to the left of Bharat?",
        "options": ["Aakash", "Sneha", "Nisha", "Harsha"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Sneha", "Aakash", "Kavya", "Harsha", "Nisha", "Bharat", "Jaya", "Rahul"],
                "facing": "in",
            },
            [
                ("kth", "Rahul", 3, "right", "Nisha"),
                ("kth", "Sneha", 3, "left", "Harsha"),
                ("imm", "Kavya", "right", "Sneha"),
                ("adj", "Aakash", "Nisha"),
                ("between", "Rahul", "Bharat", "Sneha"),
            ],
            ("swapwho", "Sneha", "Rahul", "Bharat", "left", 1),
            ["Aakash", "Sneha", "Nisha", "Harsha"],
        ),
        "hints": [
            'Start with the clue "Kavya sits immediately to the right of Sneha". Put Sneha at position 1 and number the seats clockwise.',
            "After the first few clues: Kavya is in position 8; Bharat is in position 3; Rahul is in position 2.",
            "The full order is: Clockwise from Sneha (all facing the centre): Sneha, Rahul, Bharat, Aakash, Nisha, Harsha, Jaya, Kavya. Read the answer off it.",
        ],
        "solution": 'Put Sneha at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Kavya sits immediately to the right of Sneha": Kavya is in position 8.\n"Rahul sits between Bharat and Sneha, next to both": Bharat is in position 3; Rahul is in position 2.\n"Sneha sits third to the left of Harsha": Harsha is in position 6.\n"Aakash and Nisha sit next to each other": Jaya is in position 7.\n"Rahul sits third to the right of Nisha": Aakash is in position 4; Nisha is in position 5.\nClockwise from Sneha (all facing the centre): Sneha, Rahul, Bharat, Aakash, Nisha, Harsha, Jaya, Kavya.\nAfter the swap, Aakash sits immediately to the left of Bharat.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Write the order out, swap the two names in place, then read off the seat.",
        "mistake": {"option": 1, "text": "Looked on the wrong side of Bharat after the swap."},
        "distractors": {
            1: "Looked on the wrong side of Bharat after the swap.",
            2: 'Possible only if you overlook the clue "Rahul sits third to the right of Nisha".',
            3: 'Possible only if you overlook the clue "Sneha sits third to the left of Harsha".',
        },
        "similar": ["m13", "h16"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Six engineers are seated side by side in one row at a bench outside a clinic in Surat. Some of them face north and the rest face south. They are Esha, Hina, Lakshmi, Parth, Seema and Vaishali. Left and right are as each person sees them.\nExactly three people sit between Lakshmi and Hina.\nLakshmi and Parth face the same direction.\nVaishali faces south.\nParth sits immediately to the right of Vaishali.\nVaishali sits between Seema and Parth, next to both.\nParth sits second to the left of Esha.\nLakshmi and Seema face opposite directions.\nParth and Vaishali face the same direction.\nParth sits immediately to the right of Hina.\nWho sits immediately to the left of Vaishali?",
        "options": ["Seema", "Parth", "Lakshmi", "Esha"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Lakshmi", "Seema", "Parth", "Vaishali", "Hina", "Esha"], "facing": "mixed"},
            [
                ("gap", "Lakshmi", "Hina", 3),
                ("sameface", "Lakshmi", "Parth"),
                ("face", "Vaishali", "south"),
                ("imm", "Parth", "right", "Vaishali"),
                ("between", "Vaishali", "Seema", "Parth"),
                ("kth", "Parth", 2, "left", "Esha"),
                ("diffface", "Lakshmi", "Seema"),
                ("sameface", "Parth", "Vaishali"),
                ("imm", "Parth", "right", "Hina"),
            ],
            ("who", "Vaishali", "left", 1),
            ["Seema", "Parth", "Lakshmi", "Esha"],
        ),
        "hints": [
            'Start with the clue "Vaishali faces south". Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.',
            "After the first few clues: Vaishali faces south; Parth faces south; Lakshmi faces south.",
            "The full order is: West to east: Esha (south), Hina (north), Parth (south), Vaishali (south), Seema (north), Lakshmi (south). Read the answer off it.",
        ],
        "solution": 'Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.\n"Vaishali faces south": Vaishali faces south.\n"Parth and Vaishali face the same direction": Parth faces south.\n"Lakshmi and Parth face the same direction": Lakshmi faces south.\n"Lakshmi and Seema face opposite directions": Seema faces north.\n"Vaishali sits between Seema and Parth, next to both": note it for now; it does not fix a seat on its own yet.\n"Parth sits second to the left of Esha": Parth can only be in seat 3 from the west or seat 4 from the west.\n"Parth sits immediately to the right of Vaishali": Esha faces south.\n"Exactly three people sit between Lakshmi and Hina": Seema is in seat 5 from the west; Parth is in seat 3 from the west; Vaishali is in seat 4 from the west; Esha is in seat 1 from the west.\n"Parth sits immediately to the right of Hina": Lakshmi is in seat 6 from the west; Hina is in seat 2 from the west; Hina faces north.\nWest to east: Esha (south), Hina (north), Parth (south), Vaishali (south), Seema (north), Lakshmi (south).\nSeema sits immediately to the left of Vaishali.',
        "shortcut": "Mark an arrow for each person's facing; a left/right clue is always measured from the person named last. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Read left and right without checking which way Vaishali faces."},
        "distractors": {
            1: "Read left and right without checking which way Vaishali faces.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Vaishali sits between Seema and Parth, next to both".',
        },
        "similar": ["m1", "m3"],
        "seconds": 132,
    },
    {
        "level": "medium",
        "text": "At a row of desks in a coaching class in Kota, six doctors sit next to one another in a single row. Some of them face north and the rest face south. They are Aisha, Charu, Darshan, Juhi, Pallavi and Ujjwal. Left and right are as each person sees them.\nAisha does not sit next to Pallavi.\nAisha and Pallavi face the same direction.\nAisha sits immediately to the right of Charu.\nDarshan sits immediately to the left of Ujjwal.\nOnly one person sits between Aisha and Juhi.\nAisha and Darshan face opposite directions.\nUjjwal faces north.\nDarshan sits immediately to the left of Juhi.\nUjjwal and Darshan face the same direction.\nHow many of them face north?",
        "options": ["2", "4", "3", "1"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Aisha", "Ujjwal", "Pallavi", "Darshan", "Juhi", "Charu"], "facing": "mixed"},
            [
                ("nadj", "Aisha", "Pallavi"),
                ("sameface", "Aisha", "Pallavi"),
                ("imm", "Aisha", "right", "Charu"),
                ("imm", "Darshan", "left", "Ujjwal"),
                ("gap", "Aisha", "Juhi", 1),
                ("diffface", "Aisha", "Darshan"),
                ("face", "Ujjwal", "north"),
                ("imm", "Darshan", "left", "Juhi"),
                ("sameface", "Ujjwal", "Darshan"),
            ],
            ("nface", "north"),
            [2, 4, 3, 1],
        ),
        "hints": [
            'Start with the clue "Ujjwal faces north". Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.',
            "After the first few clues: Ujjwal faces north; Darshan faces north; Aisha faces south.",
            "The full order is: West to east: Aisha (south), Charu (south), Juhi (south), Darshan (north), Ujjwal (north), Pallavi (south). Read the answer off it.",
        ],
        "solution": 'Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.\n"Ujjwal faces north": Ujjwal faces north.\n"Ujjwal and Darshan face the same direction": Darshan faces north.\n"Aisha and Darshan face opposite directions": Aisha faces south.\n"Aisha and Pallavi face the same direction": Pallavi faces south.\n"Aisha sits immediately to the right of Charu": note it for now; it does not fix a seat on its own yet.\n"Darshan sits immediately to the left of Ujjwal": so far the block reads Darshan, Ujjwal (west to east; _ is a seat not yet known).\n"Darshan sits immediately to the left of Juhi": Juhi faces south.\n"Only one person sits between Aisha and Juhi": Aisha can only be in seat 1 from the west or seat 2 from the west.\n"Aisha does not sit next to Pallavi": Aisha is in seat 1 from the west; Ujjwal is in seat 5 from the west; Pallavi is in seat 6 from the west; Darshan is in seat 4 from the west; Juhi is in seat 3 from the west; Charu is in seat 2 from the west; Charu faces south.\nWest to east: Aisha (south), Charu (south), Juhi (south), Darshan (north), Ujjwal (north), Pallavi (south).\n2 of them face north: Darshan and Ujjwal.',
        "shortcut": "Mark an arrow for each person's facing; a left/right clue is always measured from the person named last. List the facing of each person as you fix them, then count.",
        "mistake": {"option": 1, "text": "Counted the people facing the other way."},
        "distractors": {
            1: "Counted the people facing the other way.",
            2: "Counted one person who faces the other way.",
            3: "Missed one person in the count.",
        },
        "similar": ["h2", "h19"],
        "seconds": 132,
    },
    {
        "level": "medium",
        "text": "Eight trainees are seated side by side in one row at a long bench at Howrah station. All of them face north. They are Chandni, Dinesh, Jasmin, Madhu, Nakul, Preeti, Reena and Veena.\nMadhu and Preeti sit next to each other.\nExactly three people sit to the left of Madhu.\nVeena sits immediately to the right of Chandni.\nMadhu sits third to the left of Veena.\nJasmin sits second to the left of Reena.\nNakul and Reena sit next to each other.\nWhich of the following is true?",
        "options": [
            "Reena sits second to the right of Jasmin.",
            "Chandni sits third to the left of Reena.",
            "Exactly three people sit between Chandni and Reena.",
            "Preeti sits third to the right of Dinesh.",
        ],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Madhu", "Veena", "Jasmin", "Chandni", "Dinesh", "Nakul", "Reena", "Preeti"],
                "facing": "N",
            },
            [
                ("adj", "Madhu", "Preeti"),
                ("count_side", "Madhu", 3, "left"),
                ("imm", "Veena", "right", "Chandni"),
                ("kth", "Madhu", 3, "left", "Veena"),
                ("kth", "Jasmin", 2, "left", "Reena"),
                ("adj", "Nakul", "Reena"),
            ],
            ("stmt",),
            [
                ("kth", "Reena", 2, "right", "Jasmin"),
                ("kth", "Chandni", 3, "left", "Reena"),
                ("gap", "Chandni", "Reena", 3),
                ("kth", "Preeti", 3, "right", "Dinesh"),
            ],
        ),
        "hints": [
            'Start with the clue "Exactly three people sit to the left of Madhu". Number the places 1 to 8 from the left end.',
            "After the first few clues: Madhu is in place 4; Veena is in place 7.",
            "The full order is: Left to right (facing north): Jasmin, Nakul, Reena, Madhu, Preeti, Chandni, Veena, Dinesh. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from the left end (they face north, so left is west).\n"Exactly three people sit to the left of Madhu": Madhu is in place 4.\n"Madhu sits third to the left of Veena": Veena is in place 7.\n"Veena sits immediately to the right of Chandni": Chandni is in place 6.\n"Jasmin sits second to the left of Reena": Jasmin can only be in place 1 or place 3.\n"Madhu and Preeti sit next to each other": Jasmin is in place 1; Reena is in place 3; Preeti is in place 5.\n"Nakul and Reena sit next to each other": Dinesh is in place 8; Nakul is in place 2.\nLeft to right (facing north): Jasmin, Nakul, Reena, Madhu, Preeti, Chandni, Veena, Dinesh.\n"Reena sits second to the right of Jasmin." is the only one that holds.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Build the full order first; then test each statement against it.",
        "mistake": {"option": 1, "text": "False: Chandni is third to the right of Reena, not to the left."},
        "distractors": {
            1: "False: Chandni is third to the right of Reena, not to the left.",
            2: "False: only 2 sit between Chandni and Reena.",
            3: "False: Preeti is third to the left of Dinesh, not to the right.",
        },
        "similar": ["m18", "e38"],
        "seconds": 108,
    },
    {
        "level": "medium",
        "text": "At a hackathon in Bengaluru, eight chefs are seated around a circular table. All of them face the centre. They are Aditi, Dev, Fatima, Pooja, Rajat, Sapna, Tejas and Yogesh. Left and right are as each person sees them.\nTejas sits third to the right of Aditi.\nSapna sits directly opposite Aditi.\nDev sits third to the left of Yogesh.\nPooja sits second to the right of Yogesh.\nRajat sits directly opposite Dev.\nWhich of the following is true?",
        "options": [
            "Going clockwise from Pooja, exactly one person sits before Yogesh.",
            "Aditi sits second to the right of Dev.",
            "Going clockwise from Yogesh, exactly two people sit before Tejas.",
            "Fatima and Yogesh sit next to each other.",
        ],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Yogesh", "Sapna", "Rajat", "Fatima", "Dev", "Aditi", "Tejas", "Pooja"],
                "facing": "in",
            },
            [
                ("kth", "Tejas", 3, "right", "Aditi"),
                ("opp", "Sapna", "Aditi"),
                ("kth", "Dev", 3, "left", "Yogesh"),
                ("kth", "Pooja", 2, "right", "Yogesh"),
                ("opp", "Rajat", "Dev"),
            ],
            ("stmt",),
            [
                ("cw", "Pooja", "Yogesh", 1),
                ("kth", "Aditi", 2, "right", "Dev"),
                ("cw", "Yogesh", "Tejas", 2),
                ("adj", "Fatima", "Yogesh"),
            ],
        ),
        "hints": [
            'Start with the clue "Pooja sits second to the right of Yogesh". Put Yogesh at position 1 and number the seats clockwise.',
            "After the first few clues: Pooja is in position 7; Dev is in position 4.",
            "The full order is: Clockwise from Yogesh (all facing the centre): Yogesh, Sapna, Tejas, Dev, Fatima, Aditi, Pooja, Rajat. Read the answer off it.",
        ],
        "solution": 'Put Yogesh at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Pooja sits second to the right of Yogesh": Pooja is in position 7.\n"Dev sits third to the left of Yogesh": Dev is in position 4.\n"Rajat sits directly opposite Dev": Rajat is in position 8.\n"Tejas sits third to the right of Aditi": Aditi can only be in position 5 or position 6.\n"Sapna sits directly opposite Aditi": Sapna is in position 2; Fatima is in position 5; Aditi is in position 6; Tejas is in position 3.\nClockwise from Yogesh (all facing the centre): Yogesh, Sapna, Tejas, Dev, Fatima, Aditi, Pooja, Rajat.\n"Going clockwise from Pooja, exactly one person sits before Yogesh." is the only one that holds.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Build the full order first; then test each statement against it.",
        "mistake": {"option": 1, "text": "False: Aditi is second to the left of Dev, not to the right."},
        "distractors": {
            1: "False: Aditi is second to the left of Dev, not to the right.",
            2: "False: going clockwise from Yogesh, 1 sit before Tejas, not 2.",
            3: "False: Fatima and Yogesh are not neighbours.",
        },
        "similar": ["m17", "e38"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven trainees sit in a straight row on a row of chairs at a job fair in Noida. All of them face south. They are Ila, Malini, Nandini, Padma, Rani, Sarita and Tarun. Left and right are as each person sees them.\nRani sits second to the right of Sarita.\nExactly three people sit between Nandini and Tarun.\nNandini is second from the left end of the row.\nSarita sits immediately to the left of Ila.\nOnly one person sits between Rani and Padma.\nWhich of the following is NOT true?",
        "options": [
            "Ila sits immediately to the left of Sarita.",
            "Padma and Tarun sit next to each other.",
            "Exactly three people sit to the left of Ila.",
            "Ila sits second to the right of Nandini.",
        ],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Ila", "Sarita", "Rani", "Padma", "Malini", "Nandini", "Tarun"],
                "facing": "S",
            },
            [
                ("kth", "Rani", 2, "right", "Sarita"),
                ("gap", "Nandini", "Tarun", 3),
                ("nth", "Nandini", 2, "left"),
                ("imm", "Sarita", "left", "Ila"),
                ("gap", "Rani", "Padma", 1),
            ],
            ("notstmt",),
            [
                ("imm", "Ila", "left", "Sarita"),
                ("adj", "Padma", "Tarun"),
                ("count_side", "Ila", 3, "left"),
                ("kth", "Ila", 2, "right", "Nandini"),
            ],
        ),
        "hints": [
            'Start with the clue "Nandini is second from the left end of the row". Number the places 1 to 7 from their left end.',
            "After the first few clues: Nandini is in place 2; Tarun is in place 6.",
            "The full order is: From their left to their right (facing south): Malini, Nandini, Sarita, Ila, Rani, Tarun, Padma. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from their left end (they face south, so their left is the east side).\n"Nandini is second from the left end of the row": Nandini is in place 2.\n"Exactly three people sit between Nandini and Tarun": Tarun is in place 6.\n"Sarita sits immediately to the left of Ila": Ila can only be in place 5 or place 4.\n"Rani sits second to the right of Sarita": Ila is in place 4; Sarita is in place 3; Rani is in place 5.\n"Only one person sits between Rani and Padma": Padma is in place 7; Malini is in place 1.\nFrom their left to their right (facing south): Malini, Nandini, Sarita, Ila, Rani, Tarun, Padma.\n"Ila sits immediately to the left of Sarita." is false: Ila is on Sarita\'s right, not left; Nandini is on that side.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Build the full order first; three statements will check out and one will not.",
        "mistake": {"option": 1, "text": "This one is true, so it is not the answer."},
        "distractors": {
            1: "This one is true, so it is not the answer.",
            2: "This one is true, so it is not the answer.",
            3: "This one is true, so it is not the answer.",
        },
        "similar": ["m20", "h13"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven classmates sit in a circle at a planning meeting in Visakhapatnam. All of them face the centre. They are Anusha, Chaitra, Devika, Kajal, Payal, Ravi and Simran. Left and right are as each person sees them.\nPayal sits second to the left of Kajal.\nAnusha sits immediately to the left of Payal.\nChaitra sits immediately to the left of Anusha.\nKajal sits between Devika and Simran, next to both.\nPayal does not sit immediately to the left of Simran.\nWhich of the following is NOT true?",
        "options": [
            "Kajal sits third to the right of Chaitra.",
            "Chaitra and Anusha sit next to each other.",
            "Going clockwise from Simran, exactly three people sit before Anusha.",
            "Chaitra sits immediately to the right of Ravi.",
        ],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Payal", "Chaitra", "Kajal", "Anusha", "Simran", "Devika", "Ravi"],
                "facing": "in",
            },
            [
                ("kth", "Payal", 2, "left", "Kajal"),
                ("imm", "Anusha", "left", "Payal"),
                ("imm", "Chaitra", "left", "Anusha"),
                ("between", "Kajal", "Devika", "Simran"),
                ("not_imm", "Payal", "left", "Simran"),
            ],
            ("notstmt",),
            [
                ("kth", "Kajal", 3, "right", "Chaitra"),
                ("adj", "Chaitra", "Anusha"),
                ("cw", "Simran", "Anusha", 3),
                ("imm", "Chaitra", "right", "Ravi"),
            ],
        ),
        "hints": [
            'Start with the clue "Payal sits second to the left of Kajal". Put Payal at position 1 and number the seats clockwise.',
            "After the first few clues: Kajal is in position 6; Anusha is in position 2.",
            "The full order is: Clockwise from Payal (all facing the centre): Payal, Anusha, Chaitra, Ravi, Simran, Kajal, Devika. Read the answer off it.",
        ],
        "solution": 'Put Payal at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Payal sits second to the left of Kajal": Kajal is in position 6.\n"Anusha sits immediately to the left of Payal": Anusha is in position 2.\n"Chaitra sits immediately to the left of Anusha": Chaitra is in position 3.\n"Kajal sits between Devika and Simran, next to both": Ravi is in position 4.\n"Payal does not sit immediately to the left of Simran": Simran is in position 5; Devika is in position 7.\nClockwise from Payal (all facing the centre): Payal, Anusha, Chaitra, Ravi, Simran, Kajal, Devika.\n"Kajal sits third to the right of Chaitra." is false: Kajal is third to the left of Chaitra, not to the right.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Build the full order first; three statements will check out and one will not.",
        "mistake": {"option": 1, "text": "This one is true, so it is not the answer."},
        "distractors": {
            1: "This one is true, so it is not the answer.",
            2: "This one is true, so it is not the answer.",
            3: "This one is true, so it is not the answer.",
        },
        "similar": ["m19", "h13"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven teachers are seated side by side in one row at a row at a convocation in Roorkee. All of them face north. They are Hemant, Jagdish, Lokesh, Manav, Omkar, Sunil and Vidya.\nExactly three people sit between Jagdish and Sunil.\nOmkar sits second to the right of Lokesh.\nManav sits third to the right of Vidya.\nJagdish sits at one end of the row.\nJagdish sits second to the left of Vidya.\nWho are the two people sitting next to Omkar?",
        "options": ["Sunil and Vidya", "Lokesh and Sunil", "Manav and Vidya", "Lokesh and Manav"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Omkar", "Manav", "Vidya", "Jagdish", "Hemant", "Lokesh", "Sunil"],
                "facing": "N",
            },
            [
                ("gap", "Jagdish", "Sunil", 3),
                ("kth", "Omkar", 2, "right", "Lokesh"),
                ("kth", "Manav", 3, "right", "Vidya"),
                ("end", "Jagdish"),
                ("kth", "Jagdish", 2, "left", "Vidya"),
            ],
            ("nbrs", "Omkar"),
            [("Sunil", "Vidya"), ("Lokesh", "Sunil"), ("Manav", "Vidya"), ("Lokesh", "Manav")],
        ),
        "hints": [
            'Start with the clue "Manav sits third to the right of Vidya". Number the places 1 to 7 from the left end.',
            "After the first few clues: so far the block reads Vidya, _, _, Manav (left to right; _ is a seat not yet known); so far the block reads Lokesh, _, Omkar (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Jagdish, Lokesh, Vidya, Omkar, Sunil, Manav, Hemant. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from the left end (they face north, so left is west).\n"Manav sits third to the right of Vidya": so far the block reads Vidya, _, _, Manav (left to right; _ is a seat not yet known).\n"Omkar sits second to the right of Lokesh": so far the block reads Lokesh, _, Omkar (left to right; _ is a seat not yet known).\n"Jagdish sits second to the left of Vidya": Manav can only be in place 6 or place 7.\n"Jagdish sits at one end of the row": Manav is in place 6; Vidya is in place 3; Jagdish is in place 1.\n"Exactly three people sit between Jagdish and Sunil": Omkar is in place 4; Hemant is in place 7; Lokesh is in place 2; Sunil is in place 5.\nLeft to right (facing north): Jagdish, Lokesh, Vidya, Omkar, Sunil, Manav, Hemant.\nOmkar sits between Sunil and Vidya.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Omkar's left in place of the immediate neighbour Vidya.",
        },
        "distractors": {
            1: "Took the person two seats to Omkar's left in place of the immediate neighbour Vidya.",
            2: "Took the person two seats to Omkar's right in place of the immediate neighbour Sunil.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["m22", "e6"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight students sit in a circle at a planning meeting in Visakhapatnam. All of them face away from the centre. They are Abhay, Heena, Imran, Jatin, Mukesh, Ruchi, Sakshi and Varun. Left and right are as each person sees them.\nVarun sits second to the left of Jatin.\nVarun sits third to the left of Mukesh.\nSakshi sits third to the right of Ruchi.\nSakshi sits second to the right of Heena.\nAbhay sits third to the right of Sakshi.\nWho are the two people sitting next to Abhay?",
        "options": ["Imran and Mukesh", "Imran and Jatin", "Mukesh and Ruchi", "Jatin and Ruchi"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Sakshi", "Abhay", "Ruchi", "Heena", "Mukesh", "Jatin", "Imran", "Varun"],
                "facing": "out",
            },
            [
                ("kth", "Varun", 2, "left", "Jatin"),
                ("kth", "Varun", 3, "left", "Mukesh"),
                ("kth", "Sakshi", 3, "right", "Ruchi"),
                ("kth", "Sakshi", 2, "right", "Heena"),
                ("kth", "Abhay", 3, "right", "Sakshi"),
            ],
            ("nbrs", "Abhay"),
            [("Imran", "Mukesh"), ("Imran", "Jatin"), ("Mukesh", "Ruchi"), ("Jatin", "Ruchi")],
        ),
        "hints": [
            'Start with the clue "Sakshi sits third to the right of Ruchi". Put Sakshi at position 1 and number the seats clockwise.',
            "After the first few clues: Ruchi is in position 6; Heena is in position 7.",
            "The full order is: Clockwise from Sakshi (all facing outside): Sakshi, Jatin, Mukesh, Abhay, Imran, Ruchi, Heena, Varun. Read the answer off it.",
        ],
        "solution": 'Put Sakshi at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Sakshi sits third to the right of Ruchi": Ruchi is in position 6.\n"Sakshi sits second to the right of Heena": Heena is in position 7.\n"Abhay sits third to the right of Sakshi": Abhay is in position 4.\n"Varun sits second to the left of Jatin": Jatin can only be in position 2 or position 5.\n"Varun sits third to the left of Mukesh": Mukesh is in position 3; Jatin is in position 2; Imran is in position 5; Varun is in position 8.\nClockwise from Sakshi (all facing outside): Sakshi, Jatin, Mukesh, Abhay, Imran, Ruchi, Heena, Varun.\nAbhay sits between Imran and Mukesh.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Abhay's left in place of the immediate neighbour Mukesh.",
        },
        "distractors": {
            1: "Took the person two seats to Abhay's left in place of the immediate neighbour Mukesh.",
            2: "Took the person two seats to Abhay's right in place of the immediate neighbour Imran.",
            3: "Gave the people two seats away on each side.",
        },
        "similar": ["m21", "e6"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight cousins are seated side by side in one row at a bench in a park in Chandigarh. All of them face north. They are Arjun, Dipak, Gopal, Inder, Jagan, Laxman, Rupesh and Shalini.\nShalini sits somewhere to the right of Arjun (not necessarily next to Arjun).\nInder is second from the left end of the row.\nOnly one person sits between Laxman and Rupesh.\nJagan and Arjun sit next to each other.\nExactly two people sit between Rupesh and Gopal.\nExactly three people sit between Arjun and Gopal.\nWhich of these pairs sit next to each other?",
        "options": ["Gopal and Laxman", "Gopal and Jagan", "Jagan and Shalini", "Arjun and Laxman"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Laxman", "Jagan", "Inder", "Dipak", "Arjun", "Rupesh", "Shalini", "Gopal"],
                "facing": "N",
            },
            [
                ("somewhere", "Shalini", "Arjun", "right"),
                ("nth", "Inder", 2, "left"),
                ("gap", "Laxman", "Rupesh", 1),
                ("adj", "Jagan", "Arjun"),
                ("gap", "Rupesh", "Gopal", 2),
                ("gap", "Arjun", "Gopal", 3),
            ],
            ("pair",),
            [("Gopal", "Laxman"), ("Gopal", "Jagan"), ("Jagan", "Shalini"), ("Arjun", "Laxman")],
        ),
        "hints": [
            'Start with the clue "Inder is second from the left end of the row". Number the places 1 to 8 from the left end.',
            "After the first few clues: Inder is in place 2.",
            "The full order is: Left to right (facing north): Dipak, Inder, Jagan, Arjun, Rupesh, Shalini, Laxman, Gopal. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from the left end (they face north, so left is west).\n"Inder is second from the left end of the row": Inder is in place 2.\n"Exactly three people sit between Arjun and Gopal": note it for now; it does not fix a seat on its own yet.\n"Only one person sits between Laxman and Rupesh": note it for now; it does not fix a seat on its own yet.\n"Jagan and Arjun sit next to each other": note it for now; it does not fix a seat on its own yet.\n"Exactly two people sit between Rupesh and Gopal": note it for now; it does not fix a seat on its own yet.\n"Shalini sits somewhere to the right of Arjun (not necessarily next to Arjun)": Laxman is in place 7; Jagan is in place 3; Dipak is in place 1; Arjun is in place 4; Rupesh is in place 5; Shalini is in place 6; Gopal is in place 8.\nLeft to right (facing north): Dipak, Inder, Jagan, Arjun, Rupesh, Shalini, Laxman, Gopal.\nGopal and Laxman sit side by side.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Check each pair against the final order; only seat numbers that differ by one (or wrap round a circle) count.",
        "mistake": {"option": 1, "text": "Gopal and Jagan have 4 people between them."},
        "distractors": {
            1: "Gopal and Jagan have 4 people between them.",
            2: "Jagan and Shalini have 2 people between them.",
            3: "Arjun and Laxman have 2 people between them.",
        },
        "similar": ["m24", "e14"],
        "seconds": 108,
    },
    {
        "level": "medium",
        "text": "At an Eid dinner in Lucknow, seven players are seated around a circular table. All of them face the centre. They are Aarav, Babita, Chirag, Gauri, Hari, Mridula and Samir. Left and right are as each person sees them.\nMridula sits second to the left of Gauri.\nHari sits third to the right of Mridula.\nHari sits immediately to the left of Chirag.\nMridula sits between Babita and Aarav, next to both.\nAarav sits between Mridula and Gauri, next to both.\nWhich of these pairs sit next to each other?",
        "options": ["Babita and Mridula", "Chirag and Gauri", "Hari and Samir", "Chirag and Mridula"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Mridula", "Aarav", "Chirag", "Gauri", "Hari", "Samir", "Babita"],
                "facing": "in",
            },
            [
                ("kth", "Mridula", 2, "left", "Gauri"),
                ("kth", "Hari", 3, "right", "Mridula"),
                ("imm", "Hari", "left", "Chirag"),
                ("between", "Mridula", "Babita", "Aarav"),
                ("between", "Aarav", "Mridula", "Gauri"),
            ],
            ("pair",),
            [("Babita", "Mridula"), ("Chirag", "Gauri"), ("Hari", "Samir"), ("Chirag", "Mridula")],
        ),
        "hints": [
            'Start with the clue "Mridula sits second to the left of Gauri". Put Mridula at position 1 and number the seats clockwise.',
            "After the first few clues: Gauri is in position 6; Hari is in position 5.",
            "The full order is: Clockwise from Mridula (all facing the centre): Mridula, Babita, Samir, Chirag, Hari, Gauri, Aarav. Read the answer off it.",
        ],
        "solution": 'Put Mridula at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Mridula sits second to the left of Gauri": Gauri is in position 6.\n"Hari sits third to the right of Mridula": Hari is in position 5.\n"Hari sits immediately to the left of Chirag": Chirag is in position 4.\n"Mridula sits between Babita and Aarav, next to both": Samir is in position 3.\n"Aarav sits between Mridula and Gauri, next to both": Aarav is in position 7; Babita is in position 2.\nClockwise from Mridula (all facing the centre): Mridula, Babita, Samir, Chirag, Hari, Gauri, Aarav.\nBabita and Mridula sit side by side.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Check each pair against the final order; only seat numbers that differ by one (or wrap round a circle) count.",
        "mistake": {"option": 1, "text": "Chirag and Gauri have 1 person between them on the shorter side."},
        "distractors": {
            1: "Chirag and Gauri have 1 person between them on the shorter side.",
            2: "Hari and Samir have 1 person between them on the shorter side.",
            3: "Chirag and Mridula have 2 people between them on the shorter side.",
        },
        "similar": ["m23", "e14"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven neighbours sit in a straight row on a bench in a park in Chandigarh. All of them face north. They are Anjali, Bina, Daksh, Gautam, Ishaan, Manju and Sameer.\nIshaan sits immediately to the right of Gautam.\nAnjali sits somewhere to the right of Bina (not necessarily next to Bina).\nDaksh sits second to the right of Manju.\nManju sits third to the right of Ishaan.\nSameer sits third to the right of Gautam.\nHow many people sit to the right of Daksh?",
        "options": ["0", "6", "1", "2"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Ishaan", "Bina", "Anjali", "Daksh", "Sameer", "Gautam", "Manju"],
                "facing": "N",
            },
            [
                ("imm", "Ishaan", "right", "Gautam"),
                ("somewhere", "Anjali", "Bina", "right"),
                ("kth", "Daksh", 2, "right", "Manju"),
                ("kth", "Manju", 3, "right", "Ishaan"),
                ("kth", "Sameer", 3, "right", "Gautam"),
            ],
            ("side_count", "Daksh", "right"),
            [0, 6, 1, 2],
        ),
        "hints": [
            'Start with the clue "Manju sits third to the right of Ishaan". Number the places 1 to 7 from the left end.',
            "After the first few clues: so far the block reads Ishaan, _, _, Manju (left to right; _ is a seat not yet known); Ishaan can only be in place 1 or place 2.",
            "The full order is: Left to right (facing north): Gautam, Ishaan, Bina, Sameer, Manju, Anjali, Daksh. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from the left end (they face north, so left is west).\n"Manju sits third to the right of Ishaan": so far the block reads Ishaan, _, _, Manju (left to right; _ is a seat not yet known).\n"Daksh sits second to the right of Manju": Ishaan can only be in place 1 or place 2.\n"Ishaan sits immediately to the right of Gautam": Ishaan is in place 2; Daksh is in place 7; Gautam is in place 1; Manju is in place 5.\n"Sameer sits third to the right of Gautam": Sameer is in place 4.\n"Anjali sits somewhere to the right of Bina (not necessarily next to Bina)": Bina is in place 3; Anjali is in place 6.\nLeft to right (facing north): Gautam, Ishaan, Bina, Sameer, Manju, Anjali, Daksh.\nDaksh is in place 7, so 0 people sit to Daksh\'s right.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. People on one side = seats on that side, measured from the person's own facing.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Counted Daksh as well.",
            3: "Counted the seat numbers instead of the people.",
        },
        "similar": ["m40", "e7"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight teachers take their places around a circular table at a farewell lunch in Nashik, with equal gaps between them. All of them face the centre. They are Ashok, Dilip, Kunal, Mohan, Nikhil, Swati, Uday and Vivek. Left and right are as each person sees them.\nVivek sits third to the left of Dilip.\nVivek sits second to the right of Nikhil.\nAshok sits between Swati and Dilip, next to both.\nUday sits immediately to the left of Nikhil.\nUday sits second to the left of Kunal.\nGoing clockwise from Nikhil to Swati, how many people sit between them?",
        "options": ["4", "2", "5", "3"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Uday", "Kunal", "Dilip", "Mohan", "Swati", "Vivek", "Nikhil", "Ashok"],
                "facing": "in",
            },
            [
                ("kth", "Vivek", 3, "left", "Dilip"),
                ("kth", "Vivek", 2, "right", "Nikhil"),
                ("between", "Ashok", "Swati", "Dilip"),
                ("imm", "Uday", "left", "Nikhil"),
                ("kth", "Uday", 2, "left", "Kunal"),
            ],
            ("cw", "Nikhil", "Swati"),
            [4, 2, 5, 3],
        ),
        "hints": [
            'Start with the clue "Uday sits second to the left of Kunal". Put Uday at position 1 and number the seats clockwise.',
            "After the first few clues: Kunal is in position 7; Nikhil is in position 8.",
            "The full order is: Clockwise from Uday (all facing the centre): Uday, Mohan, Dilip, Ashok, Swati, Vivek, Kunal, Nikhil. Read the answer off it.",
        ],
        "solution": 'Put Uday at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Uday sits second to the left of Kunal": Kunal is in position 7.\n"Uday sits immediately to the left of Nikhil": Nikhil is in position 8.\n"Vivek sits second to the right of Nikhil": Vivek is in position 6.\n"Vivek sits third to the left of Dilip": Dilip is in position 3.\n"Ashok sits between Swati and Dilip, next to both": Mohan is in position 2; Swati is in position 5; Ashok is in position 4.\nClockwise from Uday (all facing the centre): Uday, Mohan, Dilip, Ashok, Swati, Vivek, Kunal, Nikhil.\nClockwise from Nikhil: Nikhil, Uday, Mohan, Dilip, Ashok, Swati. That is 4 between them.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Walk clockwise from the first person and count only those strictly between.",
        "mistake": {"option": 1, "text": "Counted anticlockwise instead of clockwise."},
        "distractors": {
            1: "Counted anticlockwise instead of clockwise.",
            2: "Counted Swati as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["m6", "h20"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight doctors take seats in one line at a row of chairs at a job fair in Noida. All of them face south. They are Charu, Dhruv, Hema, Jasmin, Meera, Padma, Rohan and Sanjay. Left and right are as each person sees them.\nDhruv is third from the left end of the row.\nRohan sits second to the right of Padma.\nDhruv sits between Hema and Sanjay, next to both.\nOnly one person sits between Sanjay and Jasmin.\nHema sits somewhere to the left of Meera (not necessarily next to Meera).\nWho sits second to the left of Padma?",
        "options": ["Dhruv", "Rohan", "Sanjay", "Hema"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Sanjay", "Meera", "Charu", "Hema", "Rohan", "Dhruv", "Jasmin", "Padma"],
                "facing": "S",
            },
            [
                ("nth", "Dhruv", 3, "left"),
                ("kth", "Rohan", 2, "right", "Padma"),
                ("between", "Dhruv", "Hema", "Sanjay"),
                ("gap", "Sanjay", "Jasmin", 1),
                ("somewhere", "Hema", "Meera", "left"),
            ],
            ("who", "Padma", "left", 2),
            ["Dhruv", "Rohan", "Sanjay", "Hema"],
        ),
        "hints": [
            'Start with the clue "Dhruv is third from the left end of the row". Number the places 1 to 8 from their left end.',
            "After the first few clues: Dhruv is in place 3; Sanjay can only be in place 4 or place 2.",
            "The full order is: From their left to their right (facing south): Charu, Hema, Dhruv, Sanjay, Padma, Jasmin, Rohan, Meera. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from their left end (they face south, so their left is the east side).\n"Dhruv is third from the left end of the row": Dhruv is in place 3.\n"Dhruv sits between Hema and Sanjay, next to both": Sanjay can only be in place 4 or place 2.\n"Only one person sits between Sanjay and Jasmin": Sanjay is in place 4; Hema is in place 2; Jasmin is in place 6.\n"Rohan sits second to the right of Padma": Rohan is in place 7; Padma is in place 5.\n"Hema sits somewhere to the left of Meera (not necessarily next to Meera)": Meera is in place 8; Charu is in place 1.\nFrom their left to their right (facing south): Charu, Hema, Dhruv, Sanjay, Padma, Jasmin, Rohan, Meera.\nDhruv sits second to the left of Padma.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Took left as the reader's left; facing south, their left is the east side."},
        "distractors": {
            1: "Took left as the reader's left; facing south, their left is the east side.",
            2: "Stopped one seat short.",
            3: "Went one seat too far.",
        },
        "similar": ["m1", "m3"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven classmates take their places around a circular table at a karaoke night in Goa, with equal gaps between them. All of them face the centre. They are Anusha, Gurpreet, Jai, Karan, Payal, Shankar and Umesh. Left and right are as each person sees them.\nGurpreet sits second to the left of Karan.\nGurpreet sits third to the right of Jai.\nPayal sits immediately to the right of Karan.\nAnusha and Jai sit next to each other.\nGurpreet sits immediately to the right of Umesh.\nWho sits immediately to the left of Karan?",
        "options": ["Shankar", "Payal", "Gurpreet", "Anusha"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Gurpreet", "Payal", "Karan", "Shankar", "Umesh", "Anusha", "Jai"],
                "facing": "in",
            },
            [
                ("kth", "Gurpreet", 2, "left", "Karan"),
                ("kth", "Gurpreet", 3, "right", "Jai"),
                ("imm", "Payal", "right", "Karan"),
                ("adj", "Anusha", "Jai"),
                ("imm", "Gurpreet", "right", "Umesh"),
            ],
            ("who", "Karan", "left", 1),
            ["Shankar", "Payal", "Gurpreet", "Anusha"],
        ),
        "hints": [
            'Start with the clue "Gurpreet sits second to the left of Karan". Put Gurpreet at position 1 and number the seats clockwise.',
            "After the first few clues: Karan is in position 6; Payal is in position 5.",
            "The full order is: Clockwise from Gurpreet (all facing the centre): Gurpreet, Umesh, Anusha, Jai, Payal, Karan, Shankar. Read the answer off it.",
        ],
        "solution": 'Put Gurpreet at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Gurpreet sits second to the left of Karan": Karan is in position 6.\n"Payal sits immediately to the right of Karan": Payal is in position 5.\n"Gurpreet sits immediately to the right of Umesh": Umesh is in position 2.\n"Anusha and Jai sit next to each other": Shankar is in position 7.\n"Gurpreet sits third to the right of Jai": Anusha is in position 3; Jai is in position 4.\nClockwise from Gurpreet (all facing the centre): Gurpreet, Umesh, Anusha, Jai, Payal, Karan, Shankar.\nShankar sits immediately to the left of Karan.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Anusha and Jai sit next to each other".',
        },
        "similar": ["m1", "m3"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven interns are seated side by side in one row at a row in a lecture hall at a Bhopal college. All of them face north. They are Chirag, Damini, Fatima, Kusum, Siddharth, Uma and Vikram.\nFatima sits between Siddharth and Vikram, next to both.\nFatima sits third to the left of Uma.\nDamini sits somewhere to the right of Uma (not necessarily next to Uma).\nChirag sits immediately to the right of Uma.\nExactly two people sit between Chirag and Vikram.\nWho sit at the two ends of the row?",
        "options": ["Damini and Siddharth", "Chirag and Siddharth", "Damini and Fatima", "Fatima and Siddharth"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Fatima", "Kusum", "Chirag", "Vikram", "Uma", "Damini", "Siddharth"],
                "facing": "N",
            },
            [
                ("between", "Fatima", "Siddharth", "Vikram"),
                ("kth", "Fatima", 3, "left", "Uma"),
                ("somewhere", "Damini", "Uma", "right"),
                ("imm", "Chirag", "right", "Uma"),
                ("gap", "Chirag", "Vikram", 2),
            ],
            ("ends",),
            [("Damini", "Siddharth"), ("Chirag", "Siddharth"), ("Damini", "Fatima"), ("Fatima", "Siddharth")],
        ),
        "hints": [
            'Start with the clue "Fatima sits between Siddharth and Vikram, next to both". Number the places 1 to 7 from the left end.',
            "After the first few clues: so far the block reads Fatima, _, _, Uma (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Siddharth, Fatima, Vikram, Kusum, Uma, Chirag, Damini. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from the left end (they face north, so left is west).\n"Fatima sits between Siddharth and Vikram, next to both": note it for now; it does not fix a seat on its own yet.\n"Fatima sits third to the left of Uma": so far the block reads Fatima, _, _, Uma (left to right; _ is a seat not yet known).\n"Chirag sits immediately to the right of Uma": Fatima can only be in place 2 or place 3.\n"Damini sits somewhere to the right of Uma (not necessarily next to Uma)": Fatima is in place 2; Kusum is in place 4; Chirag is in place 6; Uma is in place 5; Damini is in place 7.\n"Exactly two people sit between Chirag and Vikram": Vikram is in place 3; Siddharth is in place 1.\nLeft to right (facing north): Siddharth, Fatima, Vikram, Kusum, Uma, Chirag, Damini.\nDamini and Siddharth are at the two ends.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. The ends are the first and last seats; nobody sits beyond them.",
        "mistake": {"option": 1, "text": "Took Chirag, who sits next to the end seat, as an end."},
        "distractors": {
            1: "Took Chirag, who sits next to the end seat, as an end.",
            2: "Took Fatima, who sits next to the end seat, as an end.",
            3: 'Possible only if you overlook the clue "Fatima sits between Siddharth and Vikram, next to both".',
        },
        "similar": ["e4", "e29"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "At a startup pitch in Pune, eight players are seated around a circular table. All of them face away from the centre. They are Ankit, Chandan, Feroz, Ganesh, Ruchi, Sudha, Tulsi and Zoya. Left and right are as each person sees them.\nZoya and Ankit sit next to each other.\nSudha sits immediately to the left of Chandan.\nGanesh sits second to the right of Ruchi.\nTulsi sits second to the right of Ankit.\nChandan sits second to the left of Ankit.\nWho sits directly opposite Tulsi?",
        "options": ["Chandan", "Sudha", "Zoya", "Ankit"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Ankit", "Feroz", "Ganesh", "Zoya", "Chandan", "Ruchi", "Tulsi", "Sudha"],
                "facing": "out",
            },
            [
                ("adj", "Zoya", "Ankit"),
                ("imm", "Sudha", "left", "Chandan"),
                ("kth", "Ganesh", 2, "right", "Ruchi"),
                ("kth", "Tulsi", 2, "right", "Ankit"),
                ("kth", "Chandan", 2, "left", "Ankit"),
            ],
            ("opp", "Tulsi"),
            ["Chandan", "Sudha", "Zoya", "Ankit"],
        ),
        "hints": [
            'Start with the clue "Tulsi sits second to the right of Ankit". Put Ankit at position 1 and number the seats clockwise.',
            "After the first few clues: Tulsi is in position 3; Chandan is in position 7.",
            "The full order is: Clockwise from Ankit (all facing outside): Ankit, Ruchi, Tulsi, Ganesh, Feroz, Sudha, Chandan, Zoya. Read the answer off it.",
        ],
        "solution": 'Put Ankit at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Tulsi sits second to the right of Ankit": Tulsi is in position 3.\n"Chandan sits second to the left of Ankit": Chandan is in position 7.\n"Sudha sits immediately to the left of Chandan": Sudha is in position 6.\n"Ganesh sits second to the right of Ruchi": Ganesh can only be in position 2 or position 4.\n"Zoya and Ankit sit next to each other": Feroz is in position 5; Ganesh is in position 4; Zoya is in position 8; Ruchi is in position 2.\nClockwise from Ankit (all facing outside): Ankit, Ruchi, Tulsi, Ganesh, Feroz, Sudha, Chandan, Zoya.\nChandan is in position 7, opposite Tulsi in position 3.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. In an even circle the opposite seat is half the table away; in facing rows it has the same seat number.",
        "mistake": {"option": 1, "text": "Picked Sudha, who sits next to the person opposite Tulsi."},
        "distractors": {
            1: "Picked Sudha, who sits next to the person opposite Tulsi.",
            2: "Picked Zoya, who sits next to the person opposite Tulsi.",
            3: 'Possible only if you overlook the clue "Tulsi sits second to the right of Ankit".',
        },
        "similar": ["m8", "e10"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight chefs are seated side by side in one row at a long bench at Howrah station. All of them face north. They are Bindu, Dilip, Ishaan, Kajal, Namita, Pranav, Suresh and Tarun.\nExactly two people sit between Ishaan and Pranav.\nNamita and Tarun sit next to each other.\nNamita sits second to the right of Kajal.\nBindu sits somewhere to the left of Tarun (not necessarily next to Tarun).\nExactly two people sit to the right of Tarun.\nIshaan sits third to the right of Dilip.\nWho sits immediately to the right of Kajal?",
        "options": ["Ishaan", "Bindu", "Namita", "Dilip"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Suresh", "Ishaan", "Namita", "Pranav", "Bindu", "Dilip", "Tarun", "Kajal"],
                "facing": "N",
            },
            [
                ("gap", "Ishaan", "Pranav", 2),
                ("adj", "Namita", "Tarun"),
                ("kth", "Namita", 2, "right", "Kajal"),
                ("somewhere", "Bindu", "Tarun", "left"),
                ("count_side", "Tarun", 2, "right"),
                ("kth", "Ishaan", 3, "right", "Dilip"),
            ],
            ("who", "Kajal", "right", 1),
            ["Ishaan", "Bindu", "Namita", "Dilip"],
        ),
        "hints": [
            'Start with the clue "Exactly two people sit to the right of Tarun". Number the places 1 to 8 from the left end.',
            "After the first few clues: Tarun is in place 6; so far the block reads Kajal, _, Namita (left to right; _ is a seat not yet known).",
            "The full order is: Left to right (facing north): Dilip, Bindu, Kajal, Ishaan, Namita, Tarun, Pranav, Suresh. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from the left end (they face north, so left is west).\n"Exactly two people sit to the right of Tarun": Tarun is in place 6.\n"Namita sits second to the right of Kajal": so far the block reads Kajal, _, Namita (left to right; _ is a seat not yet known).\n"Ishaan sits third to the right of Dilip": so far the block reads Dilip, _, _, Ishaan (left to right; _ is a seat not yet known).\n"Exactly two people sit between Ishaan and Pranav": Ishaan can only be in place 4 or place 5.\n"Namita and Tarun sit next to each other": Ishaan is in place 4; Namita is in place 5; Pranav is in place 7; Dilip is in place 1; Kajal is in place 3.\n"Bindu sits somewhere to the left of Tarun (not necessarily next to Tarun)": Suresh is in place 8; Bindu is in place 2.\nLeft to right (facing north): Dilip, Bindu, Kajal, Ishaan, Namita, Tarun, Pranav, Suresh.\nIshaan sits immediately to the right of Kajal.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Exactly two people sit between Ishaan and Pranav".',
        },
        "similar": ["m1", "m3"],
        "seconds": 108,
    },
    {
        "level": "medium",
        "text": "Seven doctors sit around a round table at a wedding reception in Jaipur. All of them face away from the centre. They are Bina, Diya, Heena, Ila, Kavya, Nirmala and Parth. Left and right are as each person sees them.\nIla sits immediately to the right of Nirmala.\nHeena and Diya sit next to each other.\nHeena sits second to the left of Ila.\nParth sits immediately to the left of Kavya.\nKavya sits immediately to the left of Bina.\nWho sits third to the right of Nirmala?",
        "options": ["Kavya", "Bina", "Parth", "Ila"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Heena", "Nirmala", "Bina", "Kavya", "Parth", "Diya", "Ila"],
                "facing": "out",
            },
            [
                ("imm", "Ila", "right", "Nirmala"),
                ("adj", "Heena", "Diya"),
                ("kth", "Heena", 2, "left", "Ila"),
                ("imm", "Parth", "left", "Kavya"),
                ("imm", "Kavya", "left", "Bina"),
            ],
            ("who", "Nirmala", "right", 3),
            ["Kavya", "Bina", "Parth", "Ila"],
        ),
        "hints": [
            'Start with the clue "Heena sits second to the left of Ila". Put Heena at position 1 and number the seats clockwise.',
            "After the first few clues: Ila is in position 3; Nirmala is in position 2.",
            "The full order is: Clockwise from Heena (all facing outside): Heena, Nirmala, Ila, Parth, Kavya, Bina, Diya. Read the answer off it.",
        ],
        "solution": 'Put Heena at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Heena sits second to the left of Ila": Ila is in position 3.\n"Ila sits immediately to the right of Nirmala": Nirmala is in position 2.\n"Heena and Diya sit next to each other": Diya is in position 7.\n"Parth sits immediately to the left of Kavya": Bina can only be in position 4 or position 6.\n"Kavya sits immediately to the left of Bina": Bina is in position 6; Kavya is in position 5; Parth is in position 4.\nClockwise from Heena (all facing outside): Heena, Nirmala, Ila, Parth, Kavya, Bina, Diya.\nKavya sits third to the right of Nirmala.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Used the centre-facing rule; facing outside, left is anticlockwise."},
        "distractors": {
            1: "Used the centre-facing rule; facing outside, left is anticlockwise.",
            2: "Stopped one seat short.",
            3: 'Possible only if you overlook the clue "Ila sits immediately to the right of Nirmala".',
        },
        "similar": ["m1", "m3"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven bank officers are seated side by side in one row at a bench outside a clinic in Surat. All of them face south. They are Divya, Farhan, Hemant, Jagan, Meera, Shalini and Vaishali. Left and right are as each person sees them.\nJagan sits somewhere to the right of Farhan (not necessarily next to Farhan).\nVaishali sits somewhere to the right of Hemant (not necessarily next to Hemant).\nMeera and Shalini sit next to each other.\nExactly two people sit between Meera and Farhan.\nDivya sits between Vaishali and Meera, next to both.\nVaishali sits immediately to the left of Divya.\nHow many people sit between Jagan and Meera?",
        "options": ["1", "2", "3", "0"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Vaishali", "Jagan", "Meera", "Farhan", "Shalini", "Divya", "Hemant"],
                "facing": "S",
            },
            [
                ("somewhere", "Jagan", "Farhan", "right"),
                ("somewhere", "Vaishali", "Hemant", "right"),
                ("adj", "Meera", "Shalini"),
                ("gap", "Meera", "Farhan", 2),
                ("between", "Divya", "Vaishali", "Meera"),
                ("imm", "Vaishali", "left", "Divya"),
            ],
            ("gap", "Jagan", "Meera"),
            [1, 2, 3, 0],
        ),
        "hints": [
            'Start with the clue "Divya sits between Vaishali and Meera, next to both". Number the places 1 to 7 from their left end.',
            "After the first few clues: Vaishali is in place 3; Jagan is in place 7; Meera is in place 5; Farhan is in place 2.",
            "The full order is: From their left to their right (facing south): Hemant, Farhan, Vaishali, Divya, Meera, Shalini, Jagan. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 7 from their left end (they face south, so their left is the east side).\n"Divya sits between Vaishali and Meera, next to both": note it for now; it does not fix a seat on its own yet.\n"Meera and Shalini sit next to each other": note it for now; it does not fix a seat on its own yet.\n"Exactly two people sit between Meera and Farhan": note it for now; it does not fix a seat on its own yet.\n"Vaishali sits somewhere to the right of Hemant (not necessarily next to Hemant)": note it for now; it does not fix a seat on its own yet.\n"Vaishali sits immediately to the left of Divya": Hemant can only be in place 2 or place 1.\n"Jagan sits somewhere to the right of Farhan (not necessarily next to Farhan)": Vaishali is in place 3; Jagan is in place 7; Meera is in place 5; Farhan is in place 2; Shalini is in place 6; Divya is in place 4; Hemant is in place 1.\nFrom their left to their right (facing south): Hemant, Farhan, Vaishali, Divya, Meera, Shalini, Jagan.\nJagan is in place 7 and Meera in place 5, so 1 person sits between them.',
        "shortcut": "Facing south, their left is your right as you look at the page with north up; flip the row once and work as usual. People between = difference of seat numbers minus 1.",
        "mistake": {"option": 1, "text": "Took the difference of the seat numbers; the people between are one fewer."},
        "distractors": {
            1: "Took the difference of the seat numbers; the people between are one fewer.",
            2: "Counted Jagan and Meera themselves as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["m4", "m39"],
        "seconds": 108,
    },
    {
        "level": "medium",
        "text": "Eight chefs take their places around a circular table at an Onam feast in Thiruvananthapuram, with equal gaps between them. All of them face the centre. They are Balraj, Chandni, Gargi, Jatin, Mridula, Pankaj, Seema and Tara. Left and right are as each person sees them.\nPankaj and Gargi sit next to each other.\nSeema sits between Pankaj and Balraj, next to both.\nMridula sits between Tara and Gargi, next to both.\nMridula sits third to the left of Seema.\nChandni and Tara sit next to each other.\nWhat is the position of Gargi with respect to Pankaj?",
        "options": ["Immediately to the left", "Immediately to the right", "Second to the left", "Third to the left"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Tara", "Jatin", "Seema", "Pankaj", "Mridula", "Gargi", "Chandni", "Balraj"],
                "facing": "in",
            },
            [
                ("adj", "Pankaj", "Gargi"),
                ("between", "Seema", "Pankaj", "Balraj"),
                ("between", "Mridula", "Tara", "Gargi"),
                ("kth", "Mridula", 3, "left", "Seema"),
                ("adj", "Chandni", "Tara"),
            ],
            ("rel", "Gargi", "Pankaj"),
            [("left", 1), ("right", 1), ("left", 2), ("left", 3)],
        ),
        "hints": [
            'Start with the clue "Mridula sits between Tara and Gargi, next to both". Put Tara at position 1 and number the seats clockwise.',
            "After the first few clues: Mridula can only be in position 2 or position 8; Mridula can only be in position 2 or position 8.",
            "The full order is: Clockwise from Tara (all facing the centre): Tara, Chandni, Jatin, Balraj, Seema, Pankaj, Gargi, Mridula. Read the answer off it.",
        ],
        "solution": 'Put Tara at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Mridula sits between Tara and Gargi, next to both": Mridula can only be in position 2 or position 8.\n"Seema sits between Pankaj and Balraj, next to both": Mridula can only be in position 2 or position 8.\n"Pankaj and Gargi sit next to each other": Seema is in position 5.\n"Mridula sits third to the left of Seema": Pankaj is in position 6; Mridula is in position 8; Gargi is in position 7; Balraj is in position 4.\n"Chandni and Tara sit next to each other": Jatin is in position 3; Chandni is in position 2.\nClockwise from Tara (all facing the centre): Tara, Chandni, Jatin, Balraj, Seema, Pankaj, Gargi, Mridula.\nStarting from Pankaj and moving to Pankaj\'s left, Gargi is the very next seat.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Went the wrong way round: facing the centre, left is clockwise."},
        "distractors": {
            1: "Went the wrong way round: facing the centre, left is clockwise.",
            2: "Off by one seat in the count.",
            3: "Counted the people in between as seats twice.",
        },
        "similar": ["m11", "m12"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "At a counter of a chaat shop in Varanasi, eight trainees sit next to one another in a single row. All of them face north. They are Amar, Devika, Gautam, Harsha, Pallavi, Sachin, Tanmay and Yamini.\nAmar is third from the left end of the row.\nDevika and Pallavi sit next to each other.\nHarsha sits between Pallavi and Tanmay, next to both.\nDevika sits immediately to the right of Gautam.\nExactly four people sit between Pallavi and Sachin.\nWhat is the position of Amar with respect to Yamini?",
        "options": ["Immediately to the right", "Immediately to the left", "Second to the right", "Third to the right"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Devika", "Pallavi", "Yamini", "Sachin", "Amar", "Harsha", "Tanmay", "Gautam"],
                "facing": "N",
            },
            [
                ("nth", "Amar", 3, "left"),
                ("adj", "Devika", "Pallavi"),
                ("between", "Harsha", "Pallavi", "Tanmay"),
                ("imm", "Devika", "right", "Gautam"),
                ("gap", "Pallavi", "Sachin", 4),
            ],
            ("rel", "Amar", "Yamini"),
            [("right", 1), ("left", 1), ("right", 2), ("right", 3)],
        ),
        "hints": [
            'Start with the clue "Amar is third from the left end of the row". Number the places 1 to 8 from the left end.',
            "After the first few clues: Amar is in place 3.",
            "The full order is: Left to right (facing north): Sachin, Yamini, Amar, Gautam, Devika, Pallavi, Harsha, Tanmay. Read the answer off it.",
        ],
        "solution": 'Number the places 1 to 8 from the left end (they face north, so left is west).\n"Amar is third from the left end of the row": Amar is in place 3.\n"Harsha sits between Pallavi and Tanmay, next to both": note it for now; it does not fix a seat on its own yet.\n"Exactly four people sit between Pallavi and Sachin": Pallavi can only be in place 6 or place 7.\n"Devika sits immediately to the right of Gautam": Pallavi is in place 6; Yamini is in place 2; Sachin is in place 1.\n"Devika and Pallavi sit next to each other": Devika is in place 5; Harsha is in place 7; Tanmay is in place 8; Gautam is in place 4.\nLeft to right (facing north): Sachin, Yamini, Amar, Gautam, Devika, Pallavi, Harsha, Tanmay.\nStarting from Yamini and moving to Yamini\'s right, Amar is the very next seat.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Swapped left and right."},
        "distractors": {
            1: "Swapped left and right.",
            2: "Off by one seat in the count.",
            3: "Counted the people in between as seats twice.",
        },
        "similar": ["m11", "m12"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight friends sit around a round table at a book club meeting in Kolkata. All of them face away from the centre. They are Bhavna, Dinesh, Hina, Jagdish, Kiran, Manav, Rahul and Vivek. Left and right are as each person sees them.\nRahul sits second to the right of Hina.\nBhavna sits second to the left of Vivek.\nHina sits second to the right of Kiran.\nKiran and Jagdish sit next to each other.\nRahul sits third to the right of Dinesh.\nWho sits immediately to the right of the person who sits second to the right of Rahul?",
        "options": ["Jagdish", "Bhavna", "Manav", "Vivek"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Hina", "Vivek", "Manav", "Kiran", "Jagdish", "Dinesh", "Bhavna", "Rahul"],
                "facing": "out",
            },
            [
                ("kth", "Rahul", 2, "right", "Hina"),
                ("kth", "Bhavna", 2, "left", "Vivek"),
                ("kth", "Hina", 2, "right", "Kiran"),
                ("adj", "Kiran", "Jagdish"),
                ("kth", "Rahul", 3, "right", "Dinesh"),
            ],
            ("chain", "Rahul", "right", 2, "right", 1),
            ["Jagdish", "Bhavna", "Manav", "Vivek"],
        ),
        "hints": [
            'Start with the clue "Rahul sits second to the right of Hina". Put Hina at position 1 and number the seats clockwise.',
            "After the first few clues: Rahul is in position 3; Dinesh is in position 8.",
            "The full order is: Clockwise from Hina (all facing outside): Hina, Bhavna, Rahul, Vivek, Manav, Jagdish, Kiran, Dinesh. Read the answer off it.",
        ],
        "solution": 'Put Hina at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Rahul sits second to the right of Hina": Rahul is in position 3.\n"Rahul sits third to the right of Dinesh": Dinesh is in position 8.\n"Hina sits second to the right of Kiran": Kiran is in position 7.\n"Kiran and Jagdish sit next to each other": Jagdish is in position 6.\n"Bhavna sits second to the left of Vivek": Vivek is in position 4; Manav is in position 5; Bhavna is in position 2.\nClockwise from Hina (all facing outside): Hina, Bhavna, Rahul, Vivek, Manav, Jagdish, Kiran, Dinesh.\nManav sits second to the right of Rahul, and Jagdish sits immediately to the right of Manav.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Do it in two steps: find the first person, then move from that person.",
        "mistake": {
            "option": 1,
            "text": "Found the first person on the wrong side of Rahul. Used the centre-facing rule; facing outside, left is anticlockwise.",
        },
        "distractors": {
            1: "Found the first person on the wrong side of Rahul. Used the centre-facing rule; facing outside, left is anticlockwise.",
            2: "Stopped at the first step (Manav) instead of going on from there.",
            3: "Took the second step on the wrong side of Manav.",
        },
        "similar": ["m9", "m10"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven bank officers sit in a straight row on a counter of a chaat shop in Varanasi. All of them face north. They are Dev, Laxman, Mukesh, Om, Tushar, Urmila and Vandana.\nMukesh sits third to the left of Om.\nMukesh sits third to the right of Dev.\nOnly one person sits between Laxman and Tushar.\nLaxman is third from the left end of the row.\nWho sits immediately to the left of Om?",
        "options": ["Cannot be determined", "Vandana", "Urmila", "Tushar"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Urmila", "Vandana", "Dev", "Laxman", "Om", "Tushar", "Mukesh"],
                "facing": "N",
            },
            [
                ("kth", "Mukesh", 3, "left", "Om"),
                ("kth", "Mukesh", 3, "right", "Dev"),
                ("gap", "Laxman", "Tushar", 1),
                ("nth", "Laxman", 3, "left"),
            ],
            ("who", "Om", "left", 1),
            ["?", "Vandana", "Urmila", "Tushar"],
        ),
        "hints": [
            'Start with the clue "Laxman is third from the left end of the row". Number the places 1 to 7 from the left end.',
            "After the first few clues: Laxman is in place 3; so far the block reads Mukesh, _, _, Om (left to right; _ is a seat not yet known).",
            "Try to finish the order: you will find at least two orders that fit every clue. Do they agree on the answer?",
        ],
        "solution": 'Number the places 1 to 7 from the left end (they face north, so left is west).\n"Laxman is third from the left end of the row": Laxman is in place 3.\n"Mukesh sits third to the left of Om": so far the block reads Mukesh, _, _, Om (left to right; _ is a seat not yet known).\n"Mukesh sits third to the right of Dev": Dev is in place 1; Om is in place 7; Mukesh is in place 4.\n"Only one person sits between Laxman and Tushar": Tushar is in place 5.\nMore than one arrangement fits every clue:\nLeft to right (facing north): Dev, Urmila, Laxman, Mukesh, Tushar, Vandana, Om (answer Vandana).\nLeft to right (facing north): Dev, Vandana, Laxman, Mukesh, Tushar, Urmila, Om (answer Urmila).\nThe clues do not settle the answer, so it cannot be determined.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {
            "option": 1,
            "text": "Fits one arrangement, but another arrangement that fits every clue gives Urmila.",
        },
        "distractors": {
            1: "Fits one arrangement, but another arrangement that fits every clue gives Urmila.",
            2: "Fits one arrangement, but another arrangement that fits every clue gives Vandana.",
            3: "This does not fit any arrangement that satisfies the clues.",
        },
        "similar": ["m1", "m3"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Seven managers take their places around a circular table at a reunion in Dehradun, with equal gaps between them. All of them face the centre. They are Gauri, Indu, Jaya, Keshav, Rani, Vidya and Yash. Left and right are as each person sees them.\nYash sits second to the right of Gauri.\nRani sits third to the right of Gauri.\nRani sits immediately to the left of Vidya.\nGauri sits immediately to the left of Keshav.\nWho sits immediately to the left of Gauri?",
        "options": ["Cannot be determined", "Jaya", "Indu", "Keshav"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Rani", "Keshav", "Yash", "Jaya", "Gauri", "Indu", "Vidya"],
                "facing": "in",
            },
            [
                ("kth", "Yash", 2, "right", "Gauri"),
                ("kth", "Rani", 3, "right", "Gauri"),
                ("imm", "Rani", "left", "Vidya"),
                ("imm", "Gauri", "left", "Keshav"),
            ],
            ("who", "Gauri", "left", 1),
            ["?", "Jaya", "Indu", "Keshav"],
        ),
        "hints": [
            'Start with the clue "Rani sits third to the right of Gauri". Put Rani at position 1 and number the seats clockwise.',
            "After the first few clues: Gauri is in position 4; Yash is in position 2.",
            "Try to finish the order: you will find at least two orders that fit every clue. Do they agree on the answer?",
        ],
        "solution": 'Put Rani at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Rani sits third to the right of Gauri": Gauri is in position 4.\n"Yash sits second to the right of Gauri": Yash is in position 2.\n"Rani sits immediately to the left of Vidya": Vidya is in position 7.\n"Gauri sits immediately to the left of Keshav": Keshav is in position 3.\nMore than one arrangement fits every clue:\nClockwise from Rani (all facing the centre): Rani, Yash, Keshav, Gauri, Jaya, Indu, Vidya (answer Jaya).\nClockwise from Rani (all facing the centre): Rani, Yash, Keshav, Gauri, Indu, Jaya, Vidya (answer Indu).\nThe clues do not settle the answer, so it cannot be determined.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {
            "option": 1,
            "text": "Fits one arrangement, but another arrangement that fits every clue gives Indu.",
        },
        "distractors": {
            1: "Fits one arrangement, but another arrangement that fits every clue gives Indu.",
            2: "Fits one arrangement, but another arrangement that fits every clue gives Jaya.",
            3: "This does not fit any arrangement that satisfies the clues.",
        },
        "similar": ["m1", "m3"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Eight club members sit in a straight row on a line of chairs at a passport office in Lucknow. All of them face north. They are Avni, Bhumi, Harish, Kanika, Prakash, Rupesh, Sakshi and Uday.\nAvni sits immediately to the right of Uday.\nUday sits third to the left of Rupesh.\nRupesh sits somewhere to the right of Prakash (not necessarily next to Prakash).\nExactly four people sit to the right of Uday.\nHarish sits between Bhumi and Uday, next to both.\nHow many people sit between Sakshi and Uday?",
        "options": ["Cannot be determined", "3", "2", "4"],
        "answer": 0,
        "solve": S(
            {
                "layout": "row",
                "people": ["Bhumi", "Uday", "Kanika", "Sakshi", "Prakash", "Avni", "Rupesh", "Harish"],
                "facing": "N",
            },
            [
                ("imm", "Avni", "right", "Uday"),
                ("kth", "Uday", 3, "left", "Rupesh"),
                ("somewhere", "Rupesh", "Prakash", "right"),
                ("count_side", "Uday", 4, "right"),
                ("between", "Harish", "Bhumi", "Uday"),
            ],
            ("gap", "Sakshi", "Uday"),
            ["?", 3, 2, 4],
        ),
        "hints": [
            'Start with the clue "Exactly four people sit to the right of Uday". Number the places 1 to 8 from the left end.',
            "After the first few clues: Uday is in place 4; Avni is in place 5.",
            "Try to finish the order: you will find at least two orders that fit every clue. Do they agree on the answer?",
        ],
        "solution": 'Number the places 1 to 8 from the left end (they face north, so left is west).\n"Exactly four people sit to the right of Uday": Uday is in place 4.\n"Avni sits immediately to the right of Uday": Avni is in place 5.\n"Harish sits between Bhumi and Uday, next to both": Bhumi is in place 2; Harish is in place 3.\n"Uday sits third to the left of Rupesh": Rupesh is in place 7.\n"Rupesh sits somewhere to the right of Prakash (not necessarily next to Prakash)": Prakash can only be in place 1 or place 6.\nMore than one arrangement fits every clue:\nLeft to right (facing north): Kanika, Bhumi, Harish, Uday, Avni, Prakash, Rupesh, Sakshi (answer 3).\nLeft to right (facing north): Sakshi, Bhumi, Harish, Uday, Avni, Prakash, Rupesh, Kanika (answer 2).\nLeft to right (facing north): Prakash, Bhumi, Harish, Uday, Avni, Sakshi, Rupesh, Kanika (answer 1).\nThe clues do not settle the answer, so it cannot be determined.',
        "shortcut": "Facing north, left is west: draw the row with seat 1 on your left and fill fixed seats (ends, middle) first. People between = difference of seat numbers minus 1.",
        "mistake": {"option": 1, "text": "Fits one arrangement, but another arrangement that fits every clue gives 2."},
        "distractors": {
            1: "Fits one arrangement, but another arrangement that fits every clue gives 2.",
            2: "Fits one arrangement, but another arrangement that fits every clue gives 3.",
            3: "This does not fit any arrangement that satisfies the clues.",
        },
        "similar": ["m4", "m33"],
        "seconds": 100,
    },
    {
        "level": "medium",
        "text": "Six engineers sit in a straight row on the front row of a cinema hall in Pune. Some of them face north and the rest face south. They are Aisha, Ekta, Omkar, Salim, Trisha and Vimal. Left and right are as each person sees them.\nEkta sits second to the left of Trisha.\nSalim sits second to the right of Aisha.\nAisha sits immediately to the right of Ekta.\nOmkar and Aisha face opposite directions.\nOmkar sits between Ekta and Vimal, next to both.\nOmkar sits immediately to the right of Vimal.\nOmkar faces south.\nSalim and Ekta face the same direction.\nHow many people sit to the right of Vimal?",
        "options": ["5", "0", "6", "4"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Salim", "Vimal", "Omkar", "Ekta", "Trisha", "Aisha"], "facing": "mixed"},
            [
                ("kth", "Ekta", 2, "left", "Trisha"),
                ("kth", "Salim", 2, "right", "Aisha"),
                ("imm", "Aisha", "right", "Ekta"),
                ("diffface", "Omkar", "Aisha"),
                ("between", "Omkar", "Ekta", "Vimal"),
                ("imm", "Omkar", "right", "Vimal"),
                ("face", "Omkar", "south"),
                ("sameface", "Salim", "Ekta"),
            ],
            ("side_count", "Vimal", "right"),
            [5, 0, 6, 4],
        ),
        "hints": [
            'Start with the clue "Omkar faces south". Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.',
            "After the first few clues: Omkar faces south; Aisha faces north.",
            "The full order is: West to east: Vimal (north), Omkar (south), Ekta (north), Aisha (north), Trisha (north), Salim (north). Read the answer off it.",
        ],
        "solution": 'Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.\n"Omkar faces south": Omkar faces south.\n"Omkar and Aisha face opposite directions": Aisha faces north.\n"Omkar sits between Ekta and Vimal, next to both": note it for now; it does not fix a seat on its own yet.\n"Salim sits second to the right of Aisha": Salim can only be in seat 3 from the west or seat 6 from the west.\n"Aisha sits immediately to the right of Ekta": Salim is in seat 6 from the west; Vimal is in seat 1 from the west; Omkar is in seat 2 from the west; Ekta is in seat 3 from the west; Ekta faces north; Trisha is in seat 5 from the west; Aisha is in seat 4 from the west.\n"Salim and Ekta face the same direction": Salim faces north.\n"Ekta sits second to the left of Trisha": Trisha faces north.\n"Omkar sits immediately to the right of Vimal": Vimal faces north.\nWest to east: Vimal (north), Omkar (south), Ekta (north), Aisha (north), Trisha (north), Salim (north).\nVimal is in seat 1 from the west, so 5 people sit to Vimal\'s right.',
        "shortcut": "Mark an arrow for each person's facing; a left/right clue is always measured from the person named last. People on one side = seats on that side, measured from the person's own facing.",
        "mistake": {"option": 1, "text": "Read left and right without checking which way Vimal faces."},
        "distractors": {
            1: "Read left and right without checking which way Vimal faces.",
            2: "Counted Vimal as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["m25", "e7"],
        "seconds": 124,
    },
    {
        "level": "hard",
        "text": "Six engineers sit around a round table at a seminar in Mangaluru. Some face the centre and the others face away from it. They are Asha, Hari, Kabir, Madhu, Sahil and Veena. Left and right are as each person sees them.\nVeena faces away from the centre.\nKabir sits second to the right of Hari.\nVeena and Madhu face opposite directions.\nHari sits immediately to the left of Veena.\nSahil and Hari face opposite directions.\nSahil sits second to the right of Asha.\nSahil does not sit next to Hari.\nAsha and Kabir face opposite directions.\nHari and Veena face opposite directions.\nWho sits immediately to the right of Kabir?",
        "options": ["Asha", "Sahil", "Hari", "Madhu"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Hari", "Sahil", "Asha", "Kabir", "Veena", "Madhu"], "facing": "mixed"},
            [
                ("face", "Veena", "outside"),
                ("kth", "Kabir", 2, "right", "Hari"),
                ("diffface", "Veena", "Madhu"),
                ("imm", "Hari", "left", "Veena"),
                ("diffface", "Sahil", "Hari"),
                ("kth", "Sahil", 2, "right", "Asha"),
                ("nadj", "Sahil", "Hari"),
                ("diffface", "Asha", "Kabir"),
                ("diffface", "Hari", "Veena"),
            ],
            ("who", "Kabir", "right", 1),
            ["Asha", "Sahil", "Hari", "Madhu"],
        ),
        "hints": [
            'Start with the clue "Veena faces away from the centre". Put Hari at position 1 and number the seats clockwise.',
            "After the first few clues: Veena faces outside; Veena is in position 2; Madhu faces the centre.",
            "The full order is: Clockwise from Hari: Hari (centre), Veena (outside), Madhu (centre), Sahil (outside), Kabir (outside), Asha (centre). Read the answer off it.",
        ],
        "solution": 'Put Hari at position 1 and number the seats clockwise (facing the centre, left is clockwise; facing outside, left is anticlockwise).\n"Veena faces away from the centre": Veena faces outside.\n"Hari sits immediately to the left of Veena": Veena is in position 2.\n"Veena and Madhu face opposite directions": Madhu faces the centre.\n"Hari and Veena face opposite directions": Hari faces the centre.\n"Kabir sits second to the right of Hari": Kabir is in position 5.\n"Sahil sits second to the right of Asha": Madhu is in position 3.\n"Sahil does not sit next to Hari": Sahil is in position 4; Asha is in position 6; Asha faces the centre.\n"Sahil and Hari face opposite directions": Sahil faces outside.\n"Asha and Kabir face opposite directions": Kabir faces outside.\nClockwise from Hari: Hari (centre), Veena (outside), Madhu (centre), Sahil (outside), Kabir (outside), Asha (centre).\nAsha sits immediately to the right of Kabir.',
        "shortcut": "Check each person's facing before every left/right step: centre-facing left is clockwise, outside-facing left is anticlockwise. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Read left and right without checking which way Kabir faces."},
        "distractors": {
            1: "Read left and right without checking which way Kabir faces.",
            2: "Went one seat too far.",
            3: 'Possible only if you overlook the clue "Sahil sits second to the right of Asha".',
        },
        "similar": ["h3", "h6"],
        "seconds": 192,
    },
    {
        "level": "hard",
        "text": "Seven club members take their places around a circular table at a Pongal lunch in Salem, with equal gaps between them. Some face the centre and the others face away from it. They are Inder, Jyoti, Lakshmi, Mahesh, Nupur, Radha and Sunil. Left and right are as each person sees them.\nNupur faces away from the centre.\nJyoti sits immediately to the left of Inder.\nLakshmi sits second to the right of Radha.\nJyoti sits immediately to the left of Nupur.\nNupur sits immediately to the right of Jyoti.\nRadha sits immediately to the left of Mahesh.\nSunil sits immediately to the right of Radha.\nLakshmi and Mahesh face opposite directions.\nInder and Sunil face opposite directions.\nNupur and Lakshmi face the same direction.\nHow many of them face the centre?",
        "options": ["2", "5", "3", "1"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Nupur", "Lakshmi", "Radha", "Inder", "Mahesh", "Jyoti", "Sunil"],
                "facing": "mixed",
            },
            [
                ("face", "Nupur", "outside"),
                ("imm", "Jyoti", "left", "Inder"),
                ("kth", "Lakshmi", 2, "right", "Radha"),
                ("imm", "Jyoti", "left", "Nupur"),
                ("imm", "Nupur", "right", "Jyoti"),
                ("imm", "Radha", "left", "Mahesh"),
                ("imm", "Sunil", "right", "Radha"),
                ("diffface", "Lakshmi", "Mahesh"),
                ("diffface", "Inder", "Sunil"),
                ("sameface", "Nupur", "Lakshmi"),
            ],
            ("nface", "centre"),
            [2, 5, 3, 1],
        ),
        "hints": [
            'Start with the clue "Nupur faces away from the centre". Put Nupur at position 1 and number the seats clockwise.',
            "After the first few clues: Nupur faces outside; Jyoti is in position 7; Inder is in position 6; Inder faces the centre.",
            "The full order is: Clockwise from Nupur: Nupur (outside), Mahesh (centre), Radha (outside), Sunil (outside), Lakshmi (outside), Inder (centre), Jyoti (outside). Read the answer off it.",
        ],
        "solution": 'Put Nupur at position 1 and number the seats clockwise (facing the centre, left is clockwise; facing outside, left is anticlockwise).\n"Nupur faces away from the centre": Nupur faces outside.\n"Jyoti sits immediately to the left of Nupur": Jyoti is in position 7.\n"Jyoti sits immediately to the left of Inder": Inder is in position 6; Inder faces the centre.\n"Nupur sits immediately to the right of Jyoti": Jyoti faces outside.\n"Nupur and Lakshmi face the same direction": Lakshmi faces outside.\n"Inder and Sunil face opposite directions": Sunil faces outside.\n"Lakshmi and Mahesh face opposite directions": Mahesh faces the centre.\n"Lakshmi sits second to the right of Radha": note it for now; it does not fix a seat on its own yet.\n"Radha sits immediately to the left of Mahesh": note it for now; it does not fix a seat on its own yet.\n"Sunil sits immediately to the right of Radha": Lakshmi is in position 5; Radha is in position 3; Radha faces outside; Mahesh is in position 2; Sunil is in position 4.\nClockwise from Nupur: Nupur (outside), Mahesh (centre), Radha (outside), Sunil (outside), Lakshmi (outside), Inder (centre), Jyoti (outside).\n2 of them face the centre: Mahesh and Inder.',
        "shortcut": "Check each person's facing before every left/right step: centre-facing left is clockwise, outside-facing left is anticlockwise. List the facing of each person as you fix them, then count.",
        "mistake": {"option": 1, "text": "Counted the people facing the other way."},
        "distractors": {
            1: "Counted the people facing the other way.",
            2: "Counted one person who faces the other way.",
            3: "Missed one person in the count.",
        },
        "similar": ["h19", "m16"],
        "seconds": 200,
    },
    {
        "level": "hard",
        "text": "At a family lunch in Hyderabad, six students are seated around a circular table. Some face the centre and the others face away from it. They are Aman, Darshan, Komal, Shobha, Usha and Varun. Left and right are as each person sees them.\nShobha and Darshan face opposite directions.\nUsha and Darshan face the same direction.\nUsha and Aman face opposite directions.\nKomal sits second to the left of Varun.\nShobha sits immediately to the right of Komal.\nUsha sits between Aman and Darshan, next to both.\nAman sits second to the left of Shobha.\nVarun and Darshan sit next to each other.\nUsha faces away from the centre.\nWho sits second to the right of Komal?",
        "options": ["Varun", "Usha", "Shobha", "Darshan"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Darshan", "Varun", "Usha", "Komal", "Aman", "Shobha"], "facing": "mixed"},
            [
                ("diffface", "Shobha", "Darshan"),
                ("sameface", "Usha", "Darshan"),
                ("diffface", "Usha", "Aman"),
                ("kth", "Komal", 2, "left", "Varun"),
                ("imm", "Shobha", "right", "Komal"),
                ("between", "Usha", "Aman", "Darshan"),
                ("kth", "Aman", 2, "left", "Shobha"),
                ("adj", "Varun", "Darshan"),
                ("face", "Usha", "outside"),
            ],
            ("who", "Komal", "right", 2),
            ["Varun", "Usha", "Shobha", "Darshan"],
        ),
        "hints": [
            'Start with the clue "Usha faces away from the centre". Put Darshan at position 1 and number the seats clockwise.',
            "After the first few clues: Usha faces outside; Darshan faces outside; Shobha faces the centre.",
            "The full order is: Clockwise from Darshan: Darshan (outside), Varun (centre), Shobha (centre), Komal (centre), Aman (centre), Usha (outside). Read the answer off it.",
        ],
        "solution": 'Put Darshan at position 1 and number the seats clockwise (facing the centre, left is clockwise; facing outside, left is anticlockwise).\n"Usha faces away from the centre": Usha faces outside.\n"Usha and Darshan face the same direction": Darshan faces outside.\n"Shobha and Darshan face opposite directions": Shobha faces the centre.\n"Usha and Aman face opposite directions": Aman faces the centre.\n"Usha sits between Aman and Darshan, next to both": Usha can only be in position 2 or position 6.\n"Aman sits second to the left of Shobha": Usha is in position 6; Aman is in position 5; Shobha is in position 3.\n"Varun and Darshan sit next to each other": Varun is in position 2; Komal is in position 4.\n"Shobha sits immediately to the right of Komal": Komal faces the centre.\n"Komal sits second to the left of Varun": Varun faces the centre.\nClockwise from Darshan: Darshan (outside), Varun (centre), Shobha (centre), Komal (centre), Aman (centre), Usha (outside).\nVarun sits second to the right of Komal.',
        "shortcut": "Check each person's facing before every left/right step: centre-facing left is clockwise, outside-facing left is anticlockwise. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Read left and right without checking which way Komal faces."},
        "distractors": {
            1: "Read left and right without checking which way Komal faces.",
            2: "Stopped one seat short.",
            3: "Went one seat too far.",
        },
        "similar": ["h1", "h6"],
        "seconds": 192,
    },
    {
        "level": "hard",
        "text": "Seven bank officers sit around a round table at a team dinner in Gurugram. Some face the centre and the others face away from it. They are Akshay, Chaitra, Elina, Girish, Riya, Sarita and Tejas. Left and right are as each person sees them.\nTejas and Akshay face opposite directions.\nChaitra sits immediately to the left of Girish.\nElina sits immediately to the right of Tejas.\nGirish and Elina face opposite directions.\nAkshay sits immediately to the right of Sarita.\nTejas sits immediately to the left of Riya.\nTejas and Chaitra face opposite directions.\nSarita faces the centre.\nAkshay sits between Riya and Sarita, next to both.\nGirish and Sarita face opposite directions.\nWho sits immediately to the right of the person who sits second to the left of Girish?",
        "options": ["Akshay", "Elina", "Sarita", "Chaitra"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Sarita", "Tejas", "Chaitra", "Girish", "Riya", "Elina", "Akshay"],
                "facing": "mixed",
            },
            [
                ("diffface", "Tejas", "Akshay"),
                ("imm", "Chaitra", "left", "Girish"),
                ("imm", "Elina", "right", "Tejas"),
                ("diffface", "Girish", "Elina"),
                ("imm", "Akshay", "right", "Sarita"),
                ("imm", "Tejas", "left", "Riya"),
                ("diffface", "Tejas", "Chaitra"),
                ("face", "Sarita", "centre"),
                ("between", "Akshay", "Riya", "Sarita"),
                ("diffface", "Girish", "Sarita"),
            ],
            ("chain", "Girish", "left", 2, "right", 1),
            ["Akshay", "Elina", "Sarita", "Chaitra"],
        ),
        "hints": [
            'Start with the clue "Sarita faces the centre". Put Sarita at position 1 and number the seats clockwise.',
            "After the first few clues: Sarita faces the centre; Akshay is in position 7; Riya is in position 6.",
            "The full order is: Clockwise from Sarita: Sarita (centre), Chaitra (outside), Girish (outside), Elina (centre), Tejas (centre), Riya (outside), Akshay (outside). Read the answer off it.",
        ],
        "solution": 'Put Sarita at position 1 and number the seats clockwise (facing the centre, left is clockwise; facing outside, left is anticlockwise).\n"Sarita faces the centre": Sarita faces the centre.\n"Akshay sits immediately to the right of Sarita": Akshay is in position 7.\n"Akshay sits between Riya and Sarita, next to both": Riya is in position 6.\n"Tejas sits immediately to the left of Riya": Tejas is in position 5; Riya faces outside.\n"Elina sits immediately to the right of Tejas": Tejas faces the centre; Elina is in position 4.\n"Girish and Sarita face opposite directions": Girish faces outside.\n"Chaitra sits immediately to the left of Girish": Chaitra is in position 2; Girish is in position 3.\n"Tejas and Chaitra face opposite directions": Chaitra faces outside.\n"Tejas and Akshay face opposite directions": Akshay faces outside.\n"Girish and Elina face opposite directions": Elina faces the centre.\nClockwise from Sarita: Sarita (centre), Chaitra (outside), Girish (outside), Elina (centre), Tejas (centre), Riya (outside), Akshay (outside).\nSarita sits second to the left of Girish, and Akshay sits immediately to the right of Sarita.',
        "shortcut": "Check each person's facing before every left/right step: centre-facing left is clockwise, outside-facing left is anticlockwise. Do it in two steps: find the first person, then move from that person.",
        "mistake": {
            "option": 1,
            "text": "Found the first person on the wrong side of Girish. Read left and right without checking which way Girish faces.",
        },
        "distractors": {
            1: "Found the first person on the wrong side of Girish. Read left and right without checking which way Girish faces.",
            2: "Stopped at the first step (Sarita) instead of going on from there.",
            3: "Took the second step on the wrong side of Sarita.",
        },
        "similar": ["h9", "h11"],
        "seconds": 200,
    },
    {
        "level": "hard",
        "text": "Eight managers sit at a debate in a Pune college in two rows of four, the rows facing each other. Those in the north row face south and those in the south row face north, so each person faces one person in the other row. They are Aditi, Daksh, Ira, Kamal, Leela, Nitin, Rekha and Shreya. Left and right are as each person sees them.\nLeela and Ira sit next to each other.\nDaksh faces Leela.\nNitin sits second to the right of Rekha.\nDaksh sits in the row that faces north.\nAditi sits second to the left of Ira.\nIra sits immediately to the left of Shreya.\nWho faces Kamal?",
        "options": ["Shreya", "Ira", "Rekha", "Leela"],
        "answer": 0,
        "solve": S(
            {"layout": "rows2", "people": ["Daksh", "Leela", "Shreya", "Nitin", "Aditi", "Ira", "Rekha", "Kamal"]},
            [
                ("adj", "Leela", "Ira"),
                ("opp", "Daksh", "Leela"),
                ("kth", "Nitin", 2, "right", "Rekha"),
                ("row_of", "Daksh", "north"),
                ("kth", "Aditi", 2, "left", "Ira"),
                ("imm", "Ira", "left", "Shreya"),
            ],
            ("opp", "Kamal"),
            ["Shreya", "Ira", "Rekha", "Leela"],
        ),
        "hints": [
            'Start with the clue "Nitin sits second to the right of Rekha". Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.',
            "After the first few clues: Daksh is in south row seat 3; Leela is in north row seat 3; Shreya is in north row seat 1; Nitin is in south row seat 4.",
            "The full order is: North row (facing south), west to east: Shreya, Ira, Leela, Aditi.\nSouth row (facing north), west to east: Kamal, Rekha, Daksh, Nitin. Read the answer off it.",
        ],
        "solution": 'Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.\n"Nitin sits second to the right of Rekha": note it for now; it does not fix a seat on its own yet.\n"Ira sits immediately to the left of Shreya": note it for now; it does not fix a seat on its own yet.\n"Aditi sits second to the left of Ira": Shreya can only be in north row seat 1 or south row seat 4.\n"Daksh faces Leela": Shreya can only be in north row seat 1 or south row seat 4.\n"Leela and Ira sit next to each other": Daksh can only be in north row seat 2 or south row seat 3.\n"Daksh sits in the row that faces north": Daksh is in south row seat 3; Leela is in north row seat 3; Shreya is in north row seat 1; Nitin is in south row seat 4; Aditi is in north row seat 4; Ira is in north row seat 2; Rekha is in south row seat 2; Kamal is in south row seat 1.\nNorth row (facing south), west to east: Shreya, Ira, Leela, Aditi.\nSouth row (facing north), west to east: Kamal, Rekha, Daksh, Nitin.\nShreya is in north row seat 1, opposite Kamal in south row seat 1.',
        "shortcut": "Draw the two rows one above the other: the north row's left is east, the south row's left is west; each pair of facing people shares a seat number. In an even circle the opposite seat is half the table away; in facing rows it has the same seat number.",
        "mistake": {"option": 1, "text": "Picked Ira, who sits next to the person opposite Kamal."},
        "distractors": {
            1: "Picked Ira, who sits next to the person opposite Kamal.",
            2: "Gave Kamal's neighbour in the same row instead of the person in the other row.",
            3: 'Possible only if you overlook the clue "Daksh faces Leela".',
        },
        "similar": ["e10", "e23"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Eight volunteers sit at a mess hall in an IIT hostel in two rows of four, the rows facing each other. Those in the north row face south and those in the south row face north, so each person faces one person in the other row. They are Champa, Dipak, Esha, Isha, Kishore, Manoj, Pritam and Rakhi. Left and right are as each person sees them.\nPritam and Rakhi sit next to each other.\nManoj sits in the row that faces north.\nIsha sits immediately to the right of Esha.\nRakhi sits immediately to the right of Isha.\nDipak sits immediately to the right of Manoj.\nManoj sits second to the right of Kishore.\nWho sits immediately to the left of Isha?",
        "options": ["Esha", "Rakhi", "Champa", "Kishore"],
        "answer": 0,
        "solve": S(
            {"layout": "rows2", "people": ["Pritam", "Isha", "Champa", "Esha", "Kishore", "Rakhi", "Dipak", "Manoj"]},
            [
                ("adj", "Pritam", "Rakhi"),
                ("row_of", "Manoj", "north"),
                ("imm", "Isha", "right", "Esha"),
                ("imm", "Rakhi", "right", "Isha"),
                ("imm", "Dipak", "right", "Manoj"),
                ("kth", "Manoj", 2, "right", "Kishore"),
            ],
            ("who", "Isha", "left", 1),
            ["Esha", "Rakhi", "Champa", "Kishore"],
        ),
        "hints": [
            'Start with the clue "Manoj sits second to the right of Kishore". Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.',
            "After the first few clues: Kishore can only be in north row seat 4 or south row seat 1.",
            "The full order is: North row (facing south), west to east: Pritam, Rakhi, Isha, Esha.\nSouth row (facing north), west to east: Kishore, Champa, Manoj, Dipak. Read the answer off it.",
        ],
        "solution": 'Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.\n"Manoj sits second to the right of Kishore": note it for now; it does not fix a seat on its own yet.\n"Dipak sits immediately to the right of Manoj": Kishore can only be in north row seat 4 or south row seat 1.\n"Manoj sits in the row that faces north": Kishore is in south row seat 1; Dipak is in south row seat 4; Manoj is in south row seat 3.\n"Isha sits immediately to the right of Esha": note it for now; it does not fix a seat on its own yet.\n"Pritam and Rakhi sit next to each other": Champa is in south row seat 2.\n"Rakhi sits immediately to the right of Isha": Pritam is in north row seat 1; Isha is in north row seat 3; Esha is in north row seat 4; Rakhi is in north row seat 2.\nNorth row (facing south), west to east: Pritam, Rakhi, Isha, Esha.\nSouth row (facing north), west to east: Kishore, Champa, Manoj, Dipak.\nEsha sits immediately to the left of Isha.',
        "shortcut": "Draw the two rows one above the other: the north row's left is east, the south row's left is west; each pair of facing people shares a seat number. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {
            "option": 1,
            "text": "Read left and right as if Isha faced the other way; check which row Isha is in.",
        },
        "distractors": {
            1: "Read left and right as if Isha faced the other way; check which row Isha is in.",
            2: 'Possible only if you overlook the clue "Isha sits immediately to the right of Esha".',
            3: "Kishore is in south row seat 1, which is not the seat asked about.",
        },
        "similar": ["h1", "h3"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Eight bank officers sit at a meeting of two project teams in Gandhinagar in two rows of four, the rows facing each other. Those in the north row face south and those in the south row face north, so each person faces one person in the other row. They are Aakash, Gita, Mamta, Neel, Pooja, Simran, Ujjwal and Vineeta. Left and right are as each person sees them.\nAakash sits second to the right of Pooja.\nAakash sits immediately to the left of Neel.\nOnly one person sits between Neel and Gita.\nAakash sits in the row that faces north.\nMamta faces Aakash.\nUjjwal sits second to the left of Vineeta.\nWhich of these pairs sit next to each other?",
        "options": ["Mamta and Vineeta", "Gita and Simran", "Mamta and Pooja", "Neel and Pooja"],
        "answer": 0,
        "solve": S(
            {"layout": "rows2", "people": ["Neel", "Ujjwal", "Pooja", "Mamta", "Simran", "Vineeta", "Aakash", "Gita"]},
            [
                ("kth", "Aakash", 2, "right", "Pooja"),
                ("imm", "Aakash", "left", "Neel"),
                ("gap", "Neel", "Gita", 1),
                ("row_of", "Aakash", "north"),
                ("opp", "Mamta", "Aakash"),
                ("kth", "Ujjwal", 2, "left", "Vineeta"),
            ],
            ("pair",),
            [("Mamta", "Vineeta"), ("Gita", "Simran"), ("Mamta", "Pooja"), ("Neel", "Pooja")],
        ),
        "hints": [
            'Start with the clue "Ujjwal sits second to the left of Vineeta". Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.',
            "After the first few clues: Neel is in south row seat 4; Pooja is in south row seat 1; Aakash is in south row seat 3.",
            "The full order is: North row (facing south), west to east: Simran, Vineeta, Mamta, Ujjwal.\nSouth row (facing north), west to east: Pooja, Gita, Aakash, Neel. Read the answer off it.",
        ],
        "solution": 'Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.\n"Ujjwal sits second to the left of Vineeta": note it for now; it does not fix a seat on its own yet.\n"Aakash sits immediately to the left of Neel": note it for now; it does not fix a seat on its own yet.\n"Aakash sits second to the right of Pooja": Neel can only be in north row seat 1 or south row seat 4.\n"Aakash sits in the row that faces north": Neel is in south row seat 4; Pooja is in south row seat 1; Aakash is in south row seat 3.\n"Mamta faces Aakash": Ujjwal is in north row seat 4; Mamta is in north row seat 3; Vineeta is in north row seat 2.\n"Only one person sits between Neel and Gita": Simran is in north row seat 1; Gita is in south row seat 2.\nNorth row (facing south), west to east: Simran, Vineeta, Mamta, Ujjwal.\nSouth row (facing north), west to east: Pooja, Gita, Aakash, Neel.\nMamta and Vineeta sit side by side.',
        "shortcut": "Draw the two rows one above the other: the north row's left is east, the south row's left is west; each pair of facing people shares a seat number. Check each pair against the final order; only seat numbers that differ by one (or wrap round a circle) count.",
        "mistake": {"option": 1, "text": "Gita and Simran sit in different rows."},
        "distractors": {
            1: "Gita and Simran sit in different rows.",
            2: "Mamta and Pooja sit in different rows.",
            3: "Neel and Pooja have 2 people between them.",
        },
        "similar": ["e14", "e15"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Eight teachers sit at a debate in a Pune college in two rows of four, the rows facing each other. Those in the north row face south and those in the south row face north, so each person faces one person in the other row. They are Aarav, Chetan, Juhi, Lokesh, Mihir, Naveen, Rajat and Tanvi. Left and right are as each person sees them.\nNaveen faces Juhi.\nAarav sits immediately to the left of Naveen.\nLokesh sits second to the right of Naveen.\nRajat sits immediately to the right of Mihir.\nTanvi sits in the row that faces south.\nTanvi sits second to the right of Aarav.\nWhich of the following is true?",
        "options": [
            "Rajat faces Tanvi.",
            "Mihir sits immediately to the right of Rajat.",
            "Chetan sits second to the left of Rajat.",
            "Naveen and Lokesh sit next to each other.",
        ],
        "answer": 0,
        "solve": S(
            {"layout": "rows2", "people": ["Lokesh", "Mihir", "Naveen", "Rajat", "Tanvi", "Juhi", "Chetan", "Aarav"]},
            [
                ("opp", "Naveen", "Juhi"),
                ("imm", "Aarav", "left", "Naveen"),
                ("kth", "Lokesh", 2, "right", "Naveen"),
                ("imm", "Rajat", "right", "Mihir"),
                ("row_of", "Tanvi", "south"),
                ("kth", "Tanvi", 2, "right", "Aarav"),
            ],
            ("stmt",),
            [
                ("opp", "Rajat", "Tanvi"),
                ("imm", "Mihir", "right", "Rajat"),
                ("kth", "Chetan", 2, "left", "Rajat"),
                ("adj", "Naveen", "Lokesh"),
            ],
        ),
        "hints": [
            'Start with the clue "Tanvi sits second to the right of Aarav". Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.',
            "After the first few clues: Lokesh is in north row seat 1; Mihir is in south row seat 1; Naveen is in north row seat 3; Rajat is in south row seat 2.",
            "The full order is: North row (facing south), west to east: Lokesh, Tanvi, Naveen, Aarav.\nSouth row (facing north), west to east: Mihir, Rajat, Juhi, Chetan. Read the answer off it.",
        ],
        "solution": 'Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.\n"Tanvi sits second to the right of Aarav": note it for now; it does not fix a seat on its own yet.\n"Lokesh sits second to the right of Naveen": note it for now; it does not fix a seat on its own yet.\n"Rajat sits immediately to the right of Mihir": note it for now; it does not fix a seat on its own yet.\n"Naveen faces Juhi": note it for now; it does not fix a seat on its own yet.\n"Aarav sits immediately to the left of Naveen": Lokesh can only be in north row seat 1 or south row seat 4.\n"Tanvi sits in the row that faces south": Lokesh is in north row seat 1; Mihir is in south row seat 1; Naveen is in north row seat 3; Rajat is in south row seat 2; Tanvi is in north row seat 2; Juhi is in south row seat 3; Chetan is in south row seat 4; Aarav is in north row seat 4.\nNorth row (facing south), west to east: Lokesh, Tanvi, Naveen, Aarav.\nSouth row (facing north), west to east: Mihir, Rajat, Juhi, Chetan.\n"Rajat faces Tanvi." is the only one that holds.',
        "shortcut": "Draw the two rows one above the other: the north row's left is east, the south row's left is west; each pair of facing people shares a seat number. Build the full order first; then test each statement against it.",
        "mistake": {"option": 1, "text": "False: Mihir is on Rajat's left, not right; Juhi is on that side."},
        "distractors": {
            1: "False: Mihir is on Rajat's left, not right; Juhi is on that side.",
            2: "False: Chetan is second to the right of Rajat, not to the left.",
            3: "False: Naveen and Lokesh are not neighbours.",
        },
        "similar": ["e38", "e39"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Eight interns sit in a circle at a Holi party in Mathura. All of them face the centre. They are Alka, Gopal, Hitesh, Mohan, Neha, Ritu, Sapna and Vinay. Left and right are as each person sees them.\nRitu sits third to the left of Neha.\nGoing clockwise from Alka, exactly one person sits before Sapna.\nMohan does not sit next to Neha.\nVinay sits second to the right of Neha.\nGoing clockwise from Vinay, exactly two people sit before Hitesh.\nGoing clockwise from Hitesh, exactly two people sit before Sapna.\nWho sits immediately to the right of the person who sits second to the right of Gopal?",
        "options": ["Sapna", "Neha", "Mohan", "Vinay"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Neha", "Hitesh", "Alka", "Ritu", "Sapna", "Mohan", "Gopal", "Vinay"],
                "facing": "in",
            },
            [
                ("kth", "Ritu", 3, "left", "Neha"),
                ("cw", "Alka", "Sapna", 1),
                ("nadj", "Mohan", "Neha"),
                ("kth", "Vinay", 2, "right", "Neha"),
                ("cw", "Vinay", "Hitesh", 2),
                ("cw", "Hitesh", "Sapna", 2),
            ],
            ("chain", "Gopal", "right", 2, "right", 1),
            ["Sapna", "Neha", "Mohan", "Vinay"],
        ),
        "hints": [
            'Start with the clue "Ritu sits third to the left of Neha". Put Neha at position 1 and number the seats clockwise.',
            "After the first few clues: Ritu is in position 4; Vinay is in position 7.",
            "The full order is: Clockwise from Neha (all facing the centre): Neha, Hitesh, Alka, Ritu, Sapna, Mohan, Vinay, Gopal. Read the answer off it.",
        ],
        "solution": 'Put Neha at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Ritu sits third to the left of Neha": Ritu is in position 4.\n"Vinay sits second to the right of Neha": Vinay is in position 7.\n"Going clockwise from Vinay, exactly two people sit before Hitesh": Hitesh is in position 2.\n"Going clockwise from Hitesh, exactly two people sit before Sapna": Sapna is in position 5.\n"Going clockwise from Alka, exactly one person sits before Sapna": Alka is in position 3.\n"Mohan does not sit next to Neha": Mohan is in position 6; Gopal is in position 8.\nClockwise from Neha (all facing the centre): Neha, Hitesh, Alka, Ritu, Sapna, Mohan, Vinay, Gopal.\nMohan sits second to the right of Gopal, and Sapna sits immediately to the right of Mohan.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Do it in two steps: find the first person, then move from that person.",
        "mistake": {
            "option": 1,
            "text": "Found the first person on the wrong side of Gopal. Went the wrong way round: facing the centre, left is clockwise.",
        },
        "distractors": {
            1: "Found the first person on the wrong side of Gopal. Went the wrong way round: facing the centre, left is clockwise.",
            2: "Stopped at the first step (Mohan) instead of going on from there.",
            3: "Took the second step on the wrong side of Mohan.",
        },
        "similar": ["h4", "h11"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Eight artists take their places around a circular table at a quiz night in Shillong, with equal gaps between them. All of them face away from the centre. They are Abhay, Babita, Lavanya, Nandini, Prem, Ravi, Swati and Waseem. Left and right are as each person sees them.\nGoing clockwise from Abhay, exactly three people sit before Prem.\nGoing clockwise from Ravi, exactly one person sits before Swati.\nGoing clockwise from Babita, exactly three people sit before Ravi.\nGoing clockwise from Waseem, exactly three people sit before Nandini.\nRavi sits third to the right of Waseem.\nAbhay sits third to the right of Ravi.\nWhat is the position of Babita with respect to Waseem?",
        "options": ["Immediately to the left", "Immediately to the right", "Second to the left", "Third to the left"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Ravi", "Swati", "Waseem", "Prem", "Babita", "Lavanya", "Nandini", "Abhay"],
                "facing": "out",
            },
            [
                ("cw", "Abhay", "Prem", 3),
                ("cw", "Ravi", "Swati", 1),
                ("cw", "Babita", "Ravi", 3),
                ("cw", "Waseem", "Nandini", 3),
                ("kth", "Ravi", 3, "right", "Waseem"),
                ("kth", "Abhay", 3, "right", "Ravi"),
            ],
            ("rel", "Babita", "Waseem"),
            [("left", 1), ("right", 1), ("left", 2), ("left", 3)],
        ),
        "hints": [
            'Start with the clue "Going clockwise from Babita, exactly three people sit before Ravi". Put Ravi at position 1 and number the seats clockwise.',
            "After the first few clues: Babita is in position 5; Abhay is in position 4.",
            "The full order is: Clockwise from Ravi (all facing outside): Ravi, Nandini, Swati, Abhay, Babita, Waseem, Lavanya, Prem. Read the answer off it.",
        ],
        "solution": 'Put Ravi at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Going clockwise from Babita, exactly three people sit before Ravi": Babita is in position 5.\n"Abhay sits third to the right of Ravi": Abhay is in position 4.\n"Going clockwise from Abhay, exactly three people sit before Prem": Prem is in position 8.\n"Ravi sits third to the right of Waseem": Waseem is in position 6.\n"Going clockwise from Ravi, exactly one person sits before Swati": Swati is in position 3.\n"Going clockwise from Waseem, exactly three people sit before Nandini": Lavanya is in position 7; Nandini is in position 2.\nClockwise from Ravi (all facing outside): Ravi, Nandini, Swati, Abhay, Babita, Waseem, Lavanya, Prem.\nStarting from Waseem and moving to Waseem\'s left, Babita is the very next seat.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Used the centre-facing rule; facing outside, left is anticlockwise."},
        "distractors": {
            1: "Used the centre-facing rule; facing outside, left is anticlockwise.",
            2: "Off by one seat in the count.",
            3: "Counted the people in between as seats twice.",
        },
        "similar": ["h14", "e19"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Six interns take seats in one line at the counter of a Udupi hotel. Some of them face north and the rest face south. They are Deepa, Jeevan, Kartik, Lata, Preeti and Sanjay. Left and right are as each person sees them.\nExactly four people sit between Sanjay and Kartik.\nLata and Preeti face the same direction.\nKartik faces north.\nDeepa and Preeti sit next to each other.\nDeepa and Jeevan face opposite directions.\nDeepa and Preeti face opposite directions.\nJeevan sits second to the left of Sanjay.\nKartik sits second to the left of Preeti.\nSanjay and Kartik face opposite directions.\nWho sits second to the left of the person who sits immediately to the left of Preeti?",
        "options": ["Jeevan", "Deepa", "Sanjay", "Lata"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Deepa", "Jeevan", "Sanjay", "Kartik", "Lata", "Preeti"], "facing": "mixed"},
            [
                ("gap", "Sanjay", "Kartik", 4),
                ("sameface", "Lata", "Preeti"),
                ("face", "Kartik", "north"),
                ("adj", "Deepa", "Preeti"),
                ("diffface", "Deepa", "Jeevan"),
                ("diffface", "Deepa", "Preeti"),
                ("kth", "Jeevan", 2, "left", "Sanjay"),
                ("kth", "Kartik", 2, "left", "Preeti"),
                ("diffface", "Sanjay", "Kartik"),
            ],
            ("chain", "Preeti", "left", 1, "left", 2),
            ["Jeevan", "Deepa", "Sanjay", "Lata"],
        ),
        "hints": [
            'Start with the clue "Kartik faces north". Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.',
            "After the first few clues: Kartik faces north; Sanjay faces south; Sanjay can only be in seat 1 from the west or seat 6 from the west.",
            "The full order is: West to east: Sanjay (south), Lata (south), Jeevan (south), Preeti (south), Deepa (north), Kartik (north). Read the answer off it.",
        ],
        "solution": 'Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.\n"Kartik faces north": Kartik faces north.\n"Sanjay and Kartik face opposite directions": Sanjay faces south.\n"Exactly four people sit between Sanjay and Kartik": Sanjay can only be in seat 1 from the west or seat 6 from the west.\n"Jeevan sits second to the left of Sanjay": Jeevan is in seat 3 from the west; Sanjay is in seat 1 from the west; Kartik is in seat 6 from the west.\n"Kartik sits second to the left of Preeti": Preeti is in seat 4 from the west; Preeti faces south.\n"Deepa and Preeti sit next to each other": Deepa is in seat 5 from the west; Lata is in seat 2 from the west.\n"Deepa and Preeti face opposite directions": Deepa faces north.\n"Lata and Preeti face the same direction": Lata faces south.\n"Deepa and Jeevan face opposite directions": Jeevan faces south.\nWest to east: Sanjay (south), Lata (south), Jeevan (south), Preeti (south), Deepa (north), Kartik (north).\nDeepa sits immediately to the left of Preeti, and Jeevan sits second to the left of Deepa.',
        "shortcut": "Mark an arrow for each person's facing; a left/right clue is always measured from the person named last. Do it in two steps: find the first person, then move from that person.",
        "mistake": {
            "option": 1,
            "text": "Found the first person on the wrong side of Preeti. Read left and right without checking which way Preeti faces.",
        },
        "distractors": {
            1: "Found the first person on the wrong side of Preeti. Read left and right without checking which way Preeti faces.",
            2: 'Possible only if you overlook the clue "Exactly four people sit between Sanjay and Kartik".',
            3: 'Possible only if you overlook the clue "Jeevan sits second to the left of Sanjay".',
        },
        "similar": ["h4", "h9"],
        "seconds": 192,
    },
    {
        "level": "hard",
        "text": "Six trainees are seated side by side in one row at a row of seats at a planetarium in Ahmedabad. Some of them face north and the rest face south. They are Akash, Gagan, Kunal, Manju, Nisha and Raghav. Left and right are as each person sees them.\nNisha sits between Gagan and Manju, next to both.\nGagan sits immediately to the left of Raghav.\nNisha and Manju face opposite directions.\nAkash sits second to the right of Nisha.\nNisha sits second to the left of Akash.\nAkash faces south.\nManju sits second to the right of Gagan.\nManju sits second to the left of Kunal.\nWho sits second to the right of Manju?",
        "options": ["Gagan", "Kunal", "Nisha", "Raghav"],
        "answer": 0,
        "solve": S(
            {"layout": "row", "people": ["Nisha", "Akash", "Raghav", "Gagan", "Manju", "Kunal"], "facing": "mixed"},
            [
                ("between", "Nisha", "Gagan", "Manju"),
                ("imm", "Gagan", "left", "Raghav"),
                ("diffface", "Nisha", "Manju"),
                ("kth", "Akash", 2, "right", "Nisha"),
                ("kth", "Nisha", 2, "left", "Akash"),
                ("face", "Akash", "south"),
                ("kth", "Manju", 2, "right", "Gagan"),
                ("kth", "Manju", 2, "left", "Kunal"),
            ],
            ("who", "Manju", "right", 2),
            ["Gagan", "Kunal", "Nisha", "Raghav"],
        ),
        "hints": [
            'Start with the clue "Akash faces south". Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.',
            "After the first few clues: Akash faces south.",
            "The full order is: West to east: Kunal (south), Akash (south), Manju (north), Nisha (south), Gagan (south), Raghav (north). Read the answer off it.",
        ],
        "solution": 'Number the seats 1 to 6 from the west end; a person facing north has west on the left, a person facing south has east on the left.\n"Akash faces south": Akash faces south.\n"Nisha sits between Gagan and Manju, next to both": note it for now; it does not fix a seat on its own yet.\n"Manju sits second to the left of Kunal": Manju can only be in seat 3 from the west or seat 4 from the west.\n"Gagan sits immediately to the left of Raghav": Nisha can only be in seat 3 from the west or seat 4 from the west.\n"Nisha sits second to the left of Akash": Nisha is in seat 4 from the west; Akash is in seat 2 from the west; Raghav is in seat 6 from the west; Raghav faces north; Gagan is in seat 5 from the west; Manju is in seat 3 from the west; Kunal is in seat 1 from the west; Kunal faces south.\n"Manju sits second to the right of Gagan": Gagan faces south.\n"Akash sits second to the right of Nisha": Nisha faces south.\n"Nisha and Manju face opposite directions": Manju faces north.\nWest to east: Kunal (south), Akash (south), Manju (north), Nisha (south), Gagan (south), Raghav (north).\nGagan sits second to the right of Manju.',
        "shortcut": "Mark an arrow for each person's facing; a left/right clue is always measured from the person named last. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {"option": 1, "text": "Read left and right without checking which way Manju faces."},
        "distractors": {
            1: "Read left and right without checking which way Manju faces.",
            2: "Stopped one seat short.",
            3: "Went one seat too far.",
        },
        "similar": ["h1", "h3"],
        "seconds": 184,
    },
    {
        "level": "hard",
        "text": "Eight cousins sit around a round table at a placement prep session in Warangal. All of them face the centre. They are Anil, Bharat, Imran, Lalit, Mayank, Reena, Sneha and Yogesh. Left and right are as each person sees them.\nLalit sits second to the left of Reena.\nGoing clockwise from Sneha, exactly one person sits before Yogesh.\nLalit sits third to the right of Imran.\nGoing clockwise from Lalit, exactly one person sits before Anil.\nGoing clockwise from Sneha, exactly two people sit before Anil.\nAnil sits second to the right of Mayank.\nWhich of the following is NOT true?",
        "options": [
            "Imran sits third to the left of Yogesh.",
            "Imran and Mayank sit next to each other.",
            "Lalit sits second to the right of Anil.",
            "Imran sits between Mayank and Anil, next to both.",
        ],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Lalit", "Sneha", "Anil", "Yogesh", "Bharat", "Reena", "Imran", "Mayank"],
                "facing": "in",
            },
            [
                ("kth", "Lalit", 2, "left", "Reena"),
                ("cw", "Sneha", "Yogesh", 1),
                ("kth", "Lalit", 3, "right", "Imran"),
                ("cw", "Lalit", "Anil", 1),
                ("cw", "Sneha", "Anil", 2),
                ("kth", "Anil", 2, "right", "Mayank"),
            ],
            ("notstmt",),
            [
                ("kth", "Imran", 3, "left", "Yogesh"),
                ("adj", "Imran", "Mayank"),
                ("kth", "Lalit", 2, "right", "Anil"),
                ("between", "Imran", "Mayank", "Anil"),
            ],
        ),
        "hints": [
            'Start with the clue "Lalit sits second to the left of Reena". Put Lalit at position 1 and number the seats clockwise.',
            "After the first few clues: Reena is in position 7; Anil is in position 3.",
            "The full order is: Clockwise from Lalit (all facing the centre): Lalit, Yogesh, Anil, Imran, Mayank, Bharat, Reena, Sneha. Read the answer off it.",
        ],
        "solution": 'Put Lalit at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Lalit sits second to the left of Reena": Reena is in position 7.\n"Going clockwise from Lalit, exactly one person sits before Anil": Anil is in position 3.\n"Lalit sits third to the right of Imran": Imran is in position 4.\n"Anil sits second to the right of Mayank": Mayank is in position 5.\n"Going clockwise from Sneha, exactly two people sit before Anil": Sneha is in position 8.\n"Going clockwise from Sneha, exactly one person sits before Yogesh": Yogesh is in position 2; Bharat is in position 6.\nClockwise from Lalit (all facing the centre): Lalit, Yogesh, Anil, Imran, Mayank, Bharat, Reena, Sneha.\n"Imran sits third to the left of Yogesh." is false: Imran is second, not third, to the left of Yogesh.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Build the full order first; three statements will check out and one will not.",
        "mistake": {"option": 1, "text": "This one is true, so it is not the answer."},
        "distractors": {
            1: "This one is true, so it is not the answer.",
            2: "This one is true, so it is not the answer.",
            3: "This one is true, so it is not the answer.",
        },
        "similar": ["m19", "m20"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Six interns sit in a circle at a family lunch in Hyderabad. Some face the centre and the others face away from it. They are Arpita, Malini, Nakul, Prem, Raghav and Samir. Left and right are as each person sees them.\nSamir sits immediately to the right of Arpita.\nArpita and Raghav face the same direction.\nMalini sits second to the left of Samir.\nNakul sits immediately to the right of Malini.\nPrem sits second to the left of Nakul.\nNakul and Malini face opposite directions.\nSamir faces the centre.\nNakul and Prem face opposite directions.\nWhat is the position of Malini with respect to Samir?",
        "options": ["Second to the left", "Second to the right", "Third to the left", "Immediately to the left"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Nakul", "Arpita", "Samir", "Raghav", "Malini", "Prem"], "facing": "mixed"},
            [
                ("imm", "Samir", "right", "Arpita"),
                ("sameface", "Arpita", "Raghav"),
                ("kth", "Malini", 2, "left", "Samir"),
                ("imm", "Nakul", "right", "Malini"),
                ("kth", "Prem", 2, "left", "Nakul"),
                ("diffface", "Nakul", "Malini"),
                ("face", "Samir", "centre"),
                ("diffface", "Nakul", "Prem"),
            ],
            ("rel", "Malini", "Samir"),
            [("left", 2), ("right", 2), ("left", 3), ("left", 1)],
        ),
        "hints": [
            'Start with the clue "Samir faces the centre". Put Nakul at position 1 and number the seats clockwise.',
            "After the first few clues: Samir faces the centre; going clockwise, the block reads Malini, _, _, _, Samir.",
            "The full order is: Clockwise from Nakul: Nakul (centre), Raghav (centre), Prem (outside), Samir (centre), Arpita (centre), Malini (outside). Read the answer off it.",
        ],
        "solution": 'Put Nakul at position 1 and number the seats clockwise (facing the centre, left is clockwise; facing outside, left is anticlockwise).\n"Samir faces the centre": Samir faces the centre.\n"Malini sits second to the left of Samir": going clockwise, the block reads Malini, _, _, _, Samir.\n"Prem sits second to the left of Nakul": Prem can only be in position 3 or position 5.\n"Samir sits immediately to the right of Arpita": Arpita can only be in position 3 or position 5.\n"Nakul sits immediately to the right of Malini": Arpita can only be in position 3 or position 5.\n"Nakul and Malini face opposite directions": Nakul faces the centre; Arpita is in position 5; Arpita faces the centre; Samir is in position 4; Raghav is in position 2; Malini is in position 6; Malini faces outside; Prem is in position 3.\n"Nakul and Prem face opposite directions": Prem faces outside.\n"Arpita and Raghav face the same direction": Raghav faces the centre.\nClockwise from Nakul: Nakul (centre), Raghav (centre), Prem (outside), Samir (centre), Arpita (centre), Malini (outside).\nStarting from Samir and moving to Samir\'s left, Malini is second seat.',
        "shortcut": "Check each person's facing before every left/right step: centre-facing left is clockwise, outside-facing left is anticlockwise. Start at the reference person and count seats towards the other.",
        "mistake": {"option": 1, "text": "Read left and right without checking which way Samir faces."},
        "distractors": {
            1: "Read left and right without checking which way Samir faces.",
            2: "Off by one seat in the count.",
            3: "Off by one seat in the count.",
        },
        "similar": ["h10", "e19"],
        "seconds": 184,
    },
    {
        "level": "hard",
        "text": "Eight bank officers sit at a panel discussion in Bhopal in two rows of four, the rows facing each other. Those in the north row face south and those in the south row face north, so each person faces one person in the other row. They are Anika, Dhruv, Kunal, Laxman, Payal, Radha, Sameer and Yash. Left and right are as each person sees them.\nAnika sits in the row that faces north.\nYash and Sameer sit next to each other.\nYash faces Anika.\nExactly two people sit between Dhruv and Kunal.\nKunal faces Payal.\nRadha sits second to the left of Yash.\nWho are the two people sitting next to Yash?",
        "options": ["Payal and Sameer", "Payal and Radha", "Laxman and Payal", "Kunal and Sameer"],
        "answer": 0,
        "solve": S(
            {"layout": "rows2", "people": ["Yash", "Dhruv", "Anika", "Sameer", "Kunal", "Payal", "Laxman", "Radha"]},
            [
                ("row_of", "Anika", "north"),
                ("adj", "Yash", "Sameer"),
                ("opp", "Yash", "Anika"),
                ("gap", "Dhruv", "Kunal", 2),
                ("opp", "Kunal", "Payal"),
                ("kth", "Radha", 2, "left", "Yash"),
            ],
            ("nbrs", "Yash"),
            [("Payal", "Sameer"), ("Payal", "Radha"), ("Laxman", "Payal"), ("Kunal", "Sameer")],
        ),
        "hints": [
            'Start with the clue "Radha sits second to the left of Yash". Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.',
            "After the first few clues: Yash is in north row seat 2; Dhruv is in south row seat 4; Anika is in south row seat 2; Kunal is in south row seat 1.",
            "The full order is: North row (facing south), west to east: Payal, Yash, Sameer, Radha.\nSouth row (facing north), west to east: Kunal, Anika, Laxman, Dhruv. Read the answer off it.",
        ],
        "solution": 'Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.\n"Radha sits second to the left of Yash": note it for now; it does not fix a seat on its own yet.\n"Exactly two people sit between Dhruv and Kunal": note it for now; it does not fix a seat on its own yet.\n"Kunal faces Payal": note it for now; it does not fix a seat on its own yet.\n"Yash faces Anika": Yash can only be in north row seat 2 or south row seat 3.\n"Anika sits in the row that faces north": Yash is in north row seat 2; Dhruv is in south row seat 4; Anika is in south row seat 2; Kunal is in south row seat 1; Payal is in north row seat 1; Radha is in north row seat 4.\n"Yash and Sameer sit next to each other": Sameer is in north row seat 3; Laxman is in south row seat 3.\nNorth row (facing south), west to east: Payal, Yash, Sameer, Radha.\nSouth row (facing north), west to east: Kunal, Anika, Laxman, Dhruv.\nYash sits between Payal and Sameer.',
        "shortcut": "Draw the two rows one above the other: the north row's left is east, the south row's left is west; each pair of facing people shares a seat number. Neighbours are the two seats touching the person.",
        "mistake": {
            "option": 1,
            "text": "Took the person two seats to Yash's left in place of the immediate neighbour Sameer.",
        },
        "distractors": {
            1: "Took the person two seats to Yash's left in place of the immediate neighbour Sameer.",
            2: 'Possible only if you overlook the clue "Yash and Sameer sit next to each other".',
            3: 'Possible only if you overlook the clue "Exactly two people sit between Dhruv and Kunal".',
        },
        "similar": ["e6", "e11"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "Eight volunteers sit in a circle at a Holi party in Mathura. All of them face the centre. They are Ambika, Gopal, Hitesh, Jai, Pritam, Shankar, Uma and Vaishali. Left and right are as each person sees them.\nAmbika sits second to the left of Vaishali.\nUma sits third to the right of Shankar.\nVaishali sits third to the left of Jai.\nGopal sits third to the left of Pritam.\nGoing clockwise from Vaishali, exactly three people sit before Pritam.\nVaishali sits second to the left of Shankar.\nIf Pritam and Vaishali swap seats, who will sit immediately to the right of Ambika?",
        "options": ["Hitesh", "Uma", "Pritam", "Jai"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Vaishali", "Hitesh", "Ambika", "Shankar", "Pritam", "Jai", "Uma", "Gopal"],
                "facing": "in",
            },
            [
                ("kth", "Ambika", 2, "left", "Vaishali"),
                ("kth", "Uma", 3, "right", "Shankar"),
                ("kth", "Vaishali", 3, "left", "Jai"),
                ("kth", "Gopal", 3, "left", "Pritam"),
                ("cw", "Vaishali", "Pritam", 3),
                ("kth", "Vaishali", 2, "left", "Shankar"),
            ],
            ("swapwho", "Pritam", "Vaishali", "Ambika", "right", 1),
            ["Hitesh", "Uma", "Pritam", "Jai"],
        ),
        "hints": [
            'Start with the clue "Vaishali sits third to the left of Jai". Put Vaishali at position 1 and number the seats clockwise.',
            "After the first few clues: Jai is in position 6; Ambika is in position 3.",
            "The full order is: Clockwise from Vaishali (all facing the centre): Vaishali, Hitesh, Ambika, Uma, Pritam, Jai, Shankar, Gopal. Read the answer off it.",
        ],
        "solution": 'Put Vaishali at position 1 and number the seats clockwise (facing the centre, left is clockwise).\n"Vaishali sits third to the left of Jai": Jai is in position 6.\n"Ambika sits second to the left of Vaishali": Ambika is in position 3.\n"Going clockwise from Vaishali, exactly three people sit before Pritam": Pritam is in position 5.\n"Gopal sits third to the left of Pritam": Gopal is in position 8.\n"Vaishali sits second to the left of Shankar": Shankar is in position 7.\n"Uma sits third to the right of Shankar": Hitesh is in position 2; Uma is in position 4.\nClockwise from Vaishali (all facing the centre): Vaishali, Hitesh, Ambika, Uma, Pritam, Jai, Shankar, Gopal.\nAfter the swap, Hitesh sits immediately to the right of Ambika.',
        "shortcut": "Facing the centre, left = clockwise and right = anticlockwise. Fix one person and place the rest around them. Write the order out, swap the two names in place, then read off the seat.",
        "mistake": {"option": 1, "text": "Looked on the wrong side of Ambika after the swap."},
        "distractors": {
            1: "Looked on the wrong side of Ambika after the swap.",
            2: 'Possible only if you overlook the clue "Ambika sits second to the left of Vaishali".',
            3: 'Possible only if you overlook the clue "Vaishali sits third to the left of Jai".',
        },
        "similar": ["m13", "m14"],
        "seconds": 168,
    },
    {
        "level": "hard",
        "text": "At a mehendi function in Ajmer, seven doctors are seated around a circular table. Some face the centre and the others face away from it. They are Ashok, Chetan, Imran, Jatin, Meera, Nirmala and Rajat. Left and right are as each person sees them.\nChetan sits second to the left of Meera.\nChetan and Jatin face the same direction.\nBoth neighbours of Ashok face away from the centre.\nRajat sits second to the left of Imran.\nAshok sits immediately to the left of Rajat.\nImran and Ashok face opposite directions.\nRajat sits between Ashok and Chetan, next to both.\nWho sits immediately to the left of Jatin?",
        "options": ["Cannot be determined", "Nirmala", "Meera", "Ashok"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Ashok", "Chetan", "Nirmala", "Meera", "Rajat", "Jatin", "Imran"],
                "facing": "mixed",
            },
            [
                ("kth", "Chetan", 2, "left", "Meera"),
                ("sameface", "Chetan", "Jatin"),
                ("nbrs_face", "Ashok", "outside"),
                ("kth", "Rajat", 2, "left", "Imran"),
                ("imm", "Ashok", "left", "Rajat"),
                ("diffface", "Imran", "Ashok"),
                ("between", "Rajat", "Ashok", "Chetan"),
            ],
            ("who", "Jatin", "left", 1),
            ["?", "Nirmala", "Meera", "Ashok"],
        ),
        "hints": [
            'Start with the clue "Rajat sits between Ashok and Chetan, next to both". Put Ashok at position 1 and number the seats clockwise.',
            "After the first few clues: Chetan can only be in position 3 or position 6; Rajat faces outside.",
            "Try to finish the order: you will find at least two orders that fit every clue. Do they agree on the answer?",
        ],
        "solution": 'Put Ashok at position 1 and number the seats clockwise (facing the centre, left is clockwise; facing outside, left is anticlockwise).\n"Rajat sits between Ashok and Chetan, next to both": Chetan can only be in position 3 or position 6.\n"Both neighbours of Ashok face away from the centre": Rajat faces outside.\n"Ashok sits immediately to the left of Rajat": Chetan is in position 3; Rajat is in position 2.\n"Chetan sits second to the left of Meera": Meera is in position 5; Meera faces outside.\n"Rajat sits second to the left of Imran": Imran is in position 4; Imran faces outside.\n"Imran and Ashok face opposite directions": Ashok faces the centre.\n"Chetan and Jatin face the same direction": Nirmala can only be in position 6 or position 7.\nMore than one arrangement fits every clue:\nClockwise from Ashok: Ashok (centre), Rajat (outside), Chetan (outside), Imran (outside), Meera (outside), Nirmala (centre), Jatin (outside) (answer Nirmala).\nClockwise from Ashok: Ashok (centre), Rajat (outside), Chetan (outside), Imran (outside), Meera (outside), Jatin (outside), Nirmala (outside) (answer Meera).\nThe clues do not settle the answer, so it cannot be determined.',
        "shortcut": "Check each person's facing before every left/right step: centre-facing left is clockwise, outside-facing left is anticlockwise. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {
            "option": 1,
            "text": "Fits one arrangement, but another arrangement that fits every clue gives Meera.",
        },
        "distractors": {
            1: "Fits one arrangement, but another arrangement that fits every clue gives Meera.",
            2: "Fits one arrangement, but another arrangement that fits every clue gives Nirmala.",
            3: "This does not fit any arrangement that satisfies the clues.",
        },
        "similar": ["h1", "h3"],
        "seconds": 176,
    },
    {
        "level": "hard",
        "text": "Eight chefs sit at an interview panel in Hyderabad in two rows of four, the rows facing each other. Those in the north row face south and those in the south row face north, so each person faces one person in the other row. They are Anand, Girish, Kartik, Manav, Nikhil, Rohan, Sanjay and Vivek. Left and right are as each person sees them.\nKartik faces Rohan.\nAnand sits immediately to the right of Sanjay.\nKartik sits in the row that faces north.\nOnly one person sits between Manav and Girish.\nRohan sits second to the right of Anand.\nWho sits immediately to the right of Vivek?",
        "options": ["Cannot be determined", "Girish", "Manav", "Anand"],
        "answer": 0,
        "solve": S(
            {"layout": "rows2", "people": ["Sanjay", "Anand", "Kartik", "Rohan", "Nikhil", "Vivek", "Manav", "Girish"]},
            [
                ("opp", "Kartik", "Rohan"),
                ("imm", "Anand", "right", "Sanjay"),
                ("row_of", "Kartik", "north"),
                ("gap", "Manav", "Girish", 1),
                ("kth", "Rohan", 2, "right", "Anand"),
            ],
            ("who", "Vivek", "right", 1),
            ["?", "Girish", "Manav", "Anand"],
        ),
        "hints": [
            'Start with the clue "Rohan sits second to the right of Anand". Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.',
            "After the first few clues: Sanjay can only be in north row seat 4 or south row seat 1.",
            "Try to finish the order: you will find at least two orders that fit every clue. Do they agree on the answer?",
        ],
        "solution": 'Number each row\'s seats from the west end. The north row faces south, so their left is east; the south row faces north, so their left is west. Seat k of one row faces seat k of the other.\n"Rohan sits second to the right of Anand": note it for now; it does not fix a seat on its own yet.\n"Anand sits immediately to the right of Sanjay": Sanjay can only be in north row seat 4 or south row seat 1.\n"Only one person sits between Manav and Girish": Sanjay can only be in north row seat 4 or south row seat 1.\n"Kartik faces Rohan": Sanjay can only be in north row seat 4 or south row seat 1.\n"Kartik sits in the row that faces north": Sanjay is in north row seat 4; Anand is in north row seat 3; Kartik is in south row seat 1; Rohan is in north row seat 1.\nMore than one arrangement fits every clue:\nNorth row (facing south), west to east: Rohan, Nikhil, Anand, Sanjay.\nSouth row (facing north), west to east: Kartik, Manav, Vivek, Girish (answer Girish).\nNorth row (facing south), west to east: Rohan, Nikhil, Anand, Sanjay.\nSouth row (facing north), west to east: Kartik, Girish, Vivek, Manav (answer Manav).\nNorth row (facing south), west to east: Rohan, Vivek, Anand, Sanjay.\nSouth row (facing north), west to east: Kartik, Manav, Nikhil, Girish (answer Rohan).\nThe clues do not settle the answer, so it cannot be determined.',
        "shortcut": "Draw the two rows one above the other: the north row's left is east, the south row's left is west; each pair of facing people shares a seat number. Anchor on the person named in the question and step one seat in their direction.",
        "mistake": {
            "option": 1,
            "text": "Fits one arrangement, but another arrangement that fits every clue gives Manav.",
        },
        "distractors": {
            1: "Fits one arrangement, but another arrangement that fits every clue gives Manav.",
            2: "Fits one arrangement, but another arrangement that fits every clue gives Girish.",
            3: "This does not fit any arrangement that satisfies the clues.",
        },
        "similar": ["h1", "h3"],
        "seconds": 160,
    },
    {
        "level": "hard",
        "text": "Six trainees sit in a circle at a family lunch in Hyderabad. Some face the centre and the others face away from it. They are Arjun, Diya, Kavya, Mihir, Sahil and Tulsi. Left and right are as each person sees them.\nArjun sits immediately to the left of Tulsi.\nSahil and Kavya face opposite directions.\nSahil sits second to the right of Mihir.\nTulsi faces away from the centre.\nDiya sits between Sahil and Arjun, next to both.\nSahil sits second to the left of Arjun.\nBoth neighbours of Sahil face away from the centre.\nHow many of them face the centre?",
        "options": ["1", "5", "2", "0"],
        "answer": 0,
        "solve": S(
            {"layout": "circle", "people": ["Sahil", "Mihir", "Arjun", "Diya", "Tulsi", "Kavya"], "facing": "mixed"},
            [
                ("imm", "Arjun", "left", "Tulsi"),
                ("diffface", "Sahil", "Kavya"),
                ("kth", "Sahil", 2, "right", "Mihir"),
                ("face", "Tulsi", "outside"),
                ("between", "Diya", "Sahil", "Arjun"),
                ("kth", "Sahil", 2, "left", "Arjun"),
                ("nbrs_face", "Sahil", "outside"),
            ],
            ("nface", "centre"),
            [1, 5, 2, 0],
        ),
        "hints": [
            'Start with the clue "Tulsi faces away from the centre". Put Sahil at position 1 and number the seats clockwise.',
            "After the first few clues: Tulsi faces outside; Arjun can only be in position 3 or position 5.",
            "The full order is: Clockwise from Sahil: Sahil (centre), Diya (outside), Arjun (outside), Tulsi (outside), Mihir (outside), Kavya (outside). Read the answer off it.",
        ],
        "solution": 'Put Sahil at position 1 and number the seats clockwise (facing the centre, left is clockwise; facing outside, left is anticlockwise).\n"Tulsi faces away from the centre": Tulsi faces outside.\n"Diya sits between Sahil and Arjun, next to both": Arjun can only be in position 3 or position 5.\n"Arjun sits immediately to the left of Tulsi": Arjun is in position 3; Diya is in position 2; Tulsi is in position 4.\n"Sahil sits second to the right of Mihir": Mihir is in position 5; Mihir faces outside; Kavya is in position 6.\n"Both neighbours of Sahil face away from the centre": Diya faces outside; Kavya faces outside.\n"Sahil sits second to the left of Arjun": Arjun faces outside.\n"Sahil and Kavya face opposite directions": Sahil faces the centre.\nClockwise from Sahil: Sahil (centre), Diya (outside), Arjun (outside), Tulsi (outside), Mihir (outside), Kavya (outside).\nOnly one of them faces the centre: Sahil.',
        "shortcut": "Check each person's facing before every left/right step: centre-facing left is clockwise, outside-facing left is anticlockwise. List the facing of each person as you fix them, then count.",
        "mistake": {"option": 1, "text": "Counted the people facing the other way."},
        "distractors": {
            1: "Counted the people facing the other way.",
            2: "Counted one person who faces the other way.",
            3: "Missed one person in the count.",
        },
        "similar": ["h2", "m16"],
        "seconds": 176,
    },
    {
        "level": "hard",
        "text": "Eight bank officers sit in a circle at a family lunch in Hyderabad. All of them face away from the centre. They are Anjali, Chandni, Devika, Keshav, Padma, Rakhi, Shankar and Vidya. Left and right are as each person sees them.\nChandni sits third to the right of Keshav.\nChandni sits second to the left of Shankar.\nRakhi sits third to the left of Padma.\nGoing clockwise from Chandni, exactly two people sit before Anjali.\nRakhi sits third to the right of Vidya.\nGoing clockwise from Rakhi, exactly three people sit before Chandni.\nGoing clockwise from Padma to Rakhi, how many people sit between them?",
        "options": ["4", "2", "5", "3"],
        "answer": 0,
        "solve": S(
            {
                "layout": "circle",
                "people": ["Chandni", "Vidya", "Devika", "Shankar", "Rakhi", "Anjali", "Keshav", "Padma"],
                "facing": "out",
            },
            [
                ("kth", "Chandni", 3, "right", "Keshav"),
                ("kth", "Chandni", 2, "left", "Shankar"),
                ("kth", "Rakhi", 3, "left", "Padma"),
                ("cw", "Chandni", "Anjali", 2),
                ("kth", "Rakhi", 3, "right", "Vidya"),
                ("cw", "Rakhi", "Chandni", 3),
            ],
            ("cw", "Padma", "Rakhi"),
            [4, 2, 5, 3],
        ),
        "hints": [
            'Start with the clue "Chandni sits second to the left of Shankar". Put Chandni at position 1 and number the seats clockwise.',
            "After the first few clues: Shankar is in position 3; Keshav is in position 6.",
            "The full order is: Clockwise from Chandni (all facing outside): Chandni, Vidya, Shankar, Anjali, Rakhi, Keshav, Devika, Padma. Read the answer off it.",
        ],
        "solution": 'Put Chandni at position 1 and number the seats clockwise (facing outside, left is anticlockwise).\n"Chandni sits second to the left of Shankar": Shankar is in position 3.\n"Chandni sits third to the right of Keshav": Keshav is in position 6.\n"Going clockwise from Rakhi, exactly three people sit before Chandni": Rakhi is in position 5.\n"Rakhi sits third to the left of Padma": Padma is in position 8.\n"Going clockwise from Chandni, exactly two people sit before Anjali": Anjali is in position 4.\n"Rakhi sits third to the right of Vidya": Vidya is in position 2; Devika is in position 7.\nClockwise from Chandni (all facing outside): Chandni, Vidya, Shankar, Anjali, Rakhi, Keshav, Devika, Padma.\nClockwise from Padma: Padma, Chandni, Vidya, Shankar, Anjali, Rakhi. That is 4 between them.',
        "shortcut": "Facing outside, everything flips: left = anticlockwise, right = clockwise. Fix one person first. Walk clockwise from the first person and count only those strictly between.",
        "mistake": {"option": 1, "text": "Counted anticlockwise instead of clockwise."},
        "distractors": {
            1: "Counted anticlockwise instead of clockwise.",
            2: "Counted Rakhi as well.",
            3: "Missed one person in the count.",
        },
        "similar": ["m6", "m26"],
        "seconds": 168,
    },
]
