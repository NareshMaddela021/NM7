"""Coding and decoding: 40 easy, 40 medium, 20 hard.

Every question's solve() searches a library of coding schemes (letter shifts that are constant, alternating or
growing, counted from the front or the back; opposite letters; reversing, swapping pairs or halves, rotating;
letters as numbers, one by one or summed for the whole word; one-to-one symbol tables; word tables for sentence
codes) for every scheme that agrees with all the examples, and returns each option that some such scheme gives.
The builder requires that to be exactly the answer. The codes in the text and options are computed with the
helpers below, so they cannot be mistyped.
"""

# ---------------------------------------------------------------------------------------------------------------
# The code library used by every solve(). It searches every coding scheme of the kinds below that agrees with all
# the given examples, then reports which options agree with at least one such scheme.
#   letters:  a fixed rearrangement of the letters (as is, reversed, pairs swapped, halves reversed, halves swapped,
#             rotated by 1 to 3 either way), optionally each letter first replaced by its opposite (A-Z, B-Y, ...),
#             and a shift that is the same for all letters, alternates between two values, or grows by a fixed step
#             counted from the front or from the back; the shift applied before or after the rearrangement.
#   numbers:  each letter written as m x (its place, or its place from Z) + k, joined as in the example, letters as
#             they are or reversed; or the whole word as a x (sum of places, or of places from Z) + b x length + c,
#             or the sum times the length.
#   symbols:  any one-to-one letter-to-symbol table (letters as they are or reversed) consistent with the examples.
#   words:    any one-to-one word-to-code-word table consistent with the example sentences (code words scrambled).
# ---------------------------------------------------------------------------------------------------------------

import re
from itertools import permutations

A = ord("A")


def _idx(w):
    return [ord(c) - A for c in w]


def _word(xs):
    return "".join(chr(x % 26 + A) for x in xs)


def _perm(kind, n):
    """out[i] = in[p[i]]."""
    h = n // 2
    if kind == "same":
        return list(range(n))
    if kind == "reverse":
        return [n - 1 - i for i in range(n)]
    if kind == "pairs":
        return [i ^ 1 if (i ^ 1) < n else i for i in range(n)]
    if kind == "rev-halves":
        s = n - h
        return [h - 1 - i if i < h else (i if i < s else s + (n - 1 - i)) for i in range(n)]
    if kind == "swap-halves":
        if n % 2 == 0:
            return [(i + h) % n for i in range(n)]
        return [i + h + 1 if i < h else (h if i == h else i - h - 1) for i in range(n)]
    if kind.startswith("rotl"):
        k = int(kind[4:])
        return [(i + k) % n for i in range(n)]
    if kind.startswith("rotr"):
        k = int(kind[4:])
        return [(i - k) % n for i in range(n)]
    raise ValueError(kind)


REARR = ["same", "reverse", "pairs", "rev-halves", "swap-halves", "rotl1", "rotl2", "rotl3", "rotr1", "rotr2", "rotr3"]


def _shift_of(fam, params, i, n):
    if fam == "const":
        return params[0]
    if fam == "alt":
        return params[0] if i % 2 == 0 else params[1]
    if fam == "prog":
        return params[0] + params[1] * i
    if fam == "prog-end":
        return params[0] + params[1] * (n - 1 - i)
    raise ValueError(fam)


def letter_encode(scheme, w):
    rearr, atb, order, fam, params = scheme
    xs = _idx(w)
    n = len(xs)
    if atb:
        xs = [25 - x for x in xs]
    p = _perm(rearr, n)
    if order == "after":
        ys = [xs[p[i]] for i in range(n)]
        ys = [y + _shift_of(fam, params, i, n) for i, y in enumerate(ys)]
    else:
        zs = [x + _shift_of(fam, params, i, n) for i, x in enumerate(xs)]
        ys = [zs[p[i]] for i in range(n)]
    return _word(ys)


def _fam_params(fam, sv):
    """Every parameter tuple of a shift family that gives the shift vector sv (mod 26)."""
    n = len(sv)
    out = set()
    if fam == "const":
        if len(set(sv)) == 1:
            out.add((sv[0],))
    elif fam == "alt":
        ev, od = set(sv[0::2]), set(sv[1::2])
        if len(ev) <= 1 and len(od) <= 1:
            if not od:
                out |= {(sv[0], b) for b in range(26)}
            else:
                out.add((sv[0], sv[1]))
    elif fam in ("prog", "prog-end"):
        for d in range(26):
            for k in range(26):
                if all((_shift_of(fam, (k, d), i, n) - sv[i]) % 26 == 0 for i in range(n)):
                    out.add((k, d))
    return out


def letter_schemes(examples):
    """Every letter scheme consistent with all (word, code) examples."""
    found = []
    for rearr in REARR:
        for atb in (False, True):
            for order in ("after", "before"):
                for fam in ("const", "alt", "prog", "prog-end"):
                    ok = None
                    for w, c in examples:
                        if len(w) != len(c) or not c.isalpha():
                            ok = set()
                            break
                        xs = _idx(w)
                        n = len(xs)
                        if atb:
                            xs = [25 - x for x in xs]
                        p = _perm(rearr, n)
                        cs = _idx(c)
                        if order == "after":
                            sv = [(cs[i] - xs[p[i]]) % 26 for i in range(n)]
                        else:
                            inv = [0] * n
                            for i in range(n):
                                inv[p[i]] = i
                            sv = [(cs[inv[i]] - xs[i]) % 26 for i in range(n)]
                        got = _fam_params(fam, sv)
                        ok = got if ok is None else ok & got
                        if not ok:
                            break
                    for params in sorted(ok or ()):
                        found.append((rearr, atb, order, fam, params))
    return found


# ---- number codes ---------------------------------------------------------------------------------------------------


def _sep(code):
    m = re.search(r"[^0-9]", code)
    return m.group(0) if m else ""


def number_schemes(examples):
    out = []
    if not all(re.fullmatch(r"\d+([- ,]\d+)*", c) for _, c in examples):
        return out
    seps = {_sep(c) for _, c in examples}
    if len(seps) != 1:
        return out
    sep = seps.pop()
    for v in ("place", "from-z"):
        for m in (1, 2, 3):
            for k in range(-10, 31):
                for rev in (False, True):
                    sc = ("each", v, m, k, rev, sep)
                    if all(number_encode(sc, w) == c for w, c in examples):
                        out.append(sc)
    if sep == "":
        for v in ("place", "from-z"):
            for a in (1, 2, 3):
                for b in range(-3, 4):
                    for c0 in range(-30, 31):
                        sc = ("word", v, a, b, c0)
                        if all(number_encode(sc, w) == c for w, c in examples):
                            out.append(sc)
            for c0 in range(-30, 31):
                sc = ("times-len", v, c0)
                if all(number_encode(sc, w) == c for w, c in examples):
                    out.append(sc)
    return out


def _val(v, ch):
    p = ord(ch) - A + 1
    return p if v == "place" else 27 - p


def number_encode(sc, w):
    if sc[0] == "each":
        _, v, m, k, rev, sep = sc
        letters = w[::-1] if rev else w
        nums = [m * _val(v, ch) + k for ch in letters]
        if any(x < 0 for x in nums):
            return None
        return sep.join(str(x) for x in nums)
    if sc[0] == "word":
        _, v, a, b, c0 = sc
        return str(a * sum(_val(v, ch) for ch in w) + b * len(w) + c0)
    if sc[0] == "times-len":
        _, v, c0 = sc
        return str(sum(_val(v, ch) for ch in w) * len(w) + c0)
    raise ValueError(sc)


# ---- symbol tables --------------------------------------------------------------------------------------------------


def _table(examples, rev):
    """The letter -> symbol table forced by the examples, or None if they clash (not one-to-one)."""
    t = {}
    for w, c in examples:
        cs = list(c)
        if len(cs) != len(w):
            return None
        if rev:
            cs = cs[::-1]
        for ch, s in zip(w, cs):
            if t.get(ch, s) != s:
                return None
            t[ch] = s
    if len(set(t.values())) != len(t):
        return None
    return t


def symbol_fits(examples, word, code):
    """True if some one-to-one table (letters as they are or reversed) fits the examples and codes word as code."""
    hits = []
    for rev in (False, True):
        t = _table(list(examples) + [(word, code)], rev)
        if t is not None:
            hits.append(rev)
    return bool(hits)


def symbol_encodings(examples, word):
    """The codes for word under every table that fits and covers its letters (for questions where all are known)."""
    out = set()
    for rev in (False, True):
        t = _table(examples, rev)
        if t is None or any(ch not in t for ch in word):
            continue
        cs = [t[ch] for ch in word]
        out.add("".join(cs[::-1] if rev else cs))
    return out


# ---- word tables (sentences) ----------------------------------------------------------------------------------------


def word_tables(sentences):
    """Every one-to-one map word -> code word such that each sentence's code words are exactly its words' codes.
    sentences: [(['words', ...], ['codes', ...])]. Tries every assignment."""
    words = sorted({w for ws, _ in sentences for w in ws})
    codes = sorted({c for _, cs in sentences for c in cs})
    if len(words) != len(codes):
        return []
    found = []
    for perm in permutations(codes):
        t = dict(zip(words, perm))
        if all(sorted(t[w] for w in ws) == sorted(cs) for ws, cs in sentences):
            found.append(t)
    return found


# ---- the solve ------------------------------------------------------------------------------------------------------


def solve_encode(examples, word, options, kinds=("letters", "numbers", "symbols")):
    """Options equal to the code of word under some scheme consistent with all the examples."""
    codes = set()
    if "letters" in kinds:
        for sc in letter_schemes(examples):
            codes.add(letter_encode(sc, word))
    if "numbers" in kinds:
        for sc in number_schemes(examples):
            codes.add(number_encode(sc, word))
    if "symbols" in kinds and all(len(c) == len(w) and not c.isalpha() for w, c in examples):
        codes |= symbol_encodings(examples, word)
    return {k for k, o in enumerate(options) if o in codes}


def solve_decode(examples, code, options, kinds=("letters", "numbers", "symbols")):
    """Options (words) that some scheme consistent with all the examples codes as code."""
    hits = set()
    ls = letter_schemes(examples) if "letters" in kinds else []
    ns = number_schemes(examples) if "numbers" in kinds else []
    sym = "symbols" in kinds and all(len(c) == len(w) and not c.isalpha() for w, c in examples)
    for k, o in enumerate(options):
        if any(letter_encode(sc, o) == code for sc in ls) or any(number_encode(sc, o) == code for sc in ns):
            hits.add(k)
        elif (sym and len(o) == len(code) and symbol_fits(examples, o, code)
              and all(any(ch in w for w, _ in examples) for ch in o)):
            # a symbol table counts only when every letter of the option is pinned by the examples
            hits.add(k)
    return hits


def solve_words(sentences, ask, options, cannot=None):
    """ask = ("code-of", word) or ("word-of", code). Options matching some consistent table; if the tables
    disagree and an option says it cannot be determined, that option instead."""
    tables = word_tables(sentences)
    if ask[0] == "code-of":
        vals = {t[ask[1]] for t in tables}
    else:
        vals = {w for t in tables for w, c in t.items() if c == ask[1]}
    if len(vals) > 1 and cannot is not None:
        return {cannot}
    return {k for k, o in enumerate(options) if o in vals}

# ---------------------------------------------------------------------------------------------------------------
# Helpers that work out codes (so every code in the text and options is computed, not typed by hand).
# ---------------------------------------------------------------------------------------------------------------


def sh(w, k):
    """Every letter moved k places (wrapping after Z)."""
    return _word([x + k for x in _idx(w)])


def shv(w, ks):
    """Letter i moved ks[i] places."""
    return _word([x + ks[i] for i, x in enumerate(_idx(w))])


def prog(w, k, d):
    return shv(w, [k + d * i for i in range(len(w))])


def alt(w, a, b):
    return shv(w, [a if i % 2 == 0 else b for i in range(len(w))])


def rev(w):
    return w[::-1]


def opp(w):
    """Each letter replaced by its opposite (A-Z, B-Y, ...)."""
    return _word([25 - x for x in _idx(w)])


def arr(w, kind):
    p = _perm(kind, len(w))
    return "".join(w[p[i]] for i in range(len(w)))


def places(w, sep="-", k=0, m=1, z=False):
    return sep.join(str(m * ((26 - x) if z else (x + 1)) + k) for x in _idx(w))


def total(w, z=False):
    return sum((26 - x) if z else (x + 1) for x in _idx(w))


def walk(w, ks):
    """'P + 1 = Q, L + 1 = M, ...' for a shift list."""
    out = []
    for ch, k in zip(w, ks):
        to = _word([ord(ch) - A + k])
        out.append(f"{ch} {'+' if k >= 0 else '-'} {abs(k)} = {to}")
    return ", ".join(out)


def table(w, code, sep=""):
    parts = code.split(sep) if sep else list(code)
    return ", ".join(f"{a} = {b}" for a, b in zip(w, parts))


ALL = ("letters", "numbers", "symbols")


def ENC(ex, word):
    return lambda opts: solve_encode(ex, word, opts)


def DEC(ex, code):
    return lambda opts: solve_decode(ex, code, opts)


def WORDS(sents, ask, cannot=None):
    sents = [(a.split(), b.split()) for a, b in sents]
    return lambda opts: solve_words(sents, ask, opts, cannot)


QUESTIONS = []
_TAGS = []


def _bind(f, opts):
    def solve():
        return f(opts)
    return solve


def C(tag, level, text, options, solver, hints, solution, shortcut, wrong, mistake=1, seconds=None):
    opts = list(options)
    q = {
        "level": level,
        "text": text,
        "options": opts,
        "answer": 0,
        "solve": _bind(solver, opts),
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


def SHIFT(level, text_fmt, ex_words, word, k, wrong_opts, wrong, tag="shift", mistake=1, seconds=None):
    """A constant-shift encode question. text_fmt gets {ex} (examples) and {word}."""
    ex = [(w, sh(w, k)) for w in ex_words]
    exs = " and ".join(f"**{w}** is written as **{c}**" for w, c in ex)
    right = sh(word, k)
    sign = "forward" if k > 0 else "back"
    C(tag, level, text_fmt.format(ex=exs, word=f"**{word}**"), [right] + wrong_opts, ENC(ex, word),
      ["Compare each letter of the word with the letter under it in the code.",
       f"{ex[0][0][0]} becomes {ex[0][1][0]}: that is {abs(k)} place{'s' if abs(k) > 1 else ''} {sign}.",
       f"Move every letter of {word} {abs(k)} place{'s' if abs(k) > 1 else ''} {sign}."],
      f"In the example every letter moves {abs(k)} place{'s' if abs(k) > 1 else ''} {sign}: {walk(ex[0][0], [k] * len(ex[0][0]))}.\n"
      f"So {word}: {walk(word, [k] * len(word))}.\nCode: {right}.",
      f"Check one letter for the shift ({ex[0][0][0]} to {ex[0][1][0]}), then apply {'+' if k > 0 else '-'}{abs(k)} to every letter.",
      wrong, mistake=mistake, seconds=seconds)


# ------------------------------------------------------------------ easy

SHIFT("easy", "In a certain code, {ex}. How is {word} written in that code?", ["TRAIN"], "PLANE", 1,
      [sh("PLANE", -1), "QMBOE", sh("PLANE", 2)],
      ["Moved each letter back instead of forward.", "Forgot to shift the last letter.", "Moved each letter 2 places instead of 1."])

SHIFT("easy", "Riya and Kavya pass notes in class using a code in which {ex}. How would they write {word}?", ["CHAI"], "DOSA", 2,
      [sh("DOSA", 1), sh("DOSA", -2), "FQUB"],
      ["Moved 1 place instead of 2.", "Moved back 2 places instead of forward.", "Moved the last letter A only 1 place."])

SHIFT("easy", "A fruit seller labels his crates in a secret code: {ex}. What label does he write for {word}?", ["MANGO"], "GUAVA", -1,
      [sh("GUAVA", 1), "FTZUA", sh("GUAVA", -2)],
      ["Moved forward instead of back.", "Kept each A as it is instead of wrapping back to Z.", "Moved back 2 places."], mistake=2)

C("shift", "easy",
  f"In a code language **KITE** is written as **{sh('KITE', 3)}**. In the same code, which word is written as **{sh('CHESS', 3)}**?",
  ["CHESS", sh("CHESS", 6), sh("CHESS", 1), "CHEST"],
  DEC([("KITE", sh("KITE", 3))], sh("CHESS", 3)),
  ["Find the shift from KITE.", "K becomes N: 3 places forward.", "To decode, move each code letter 3 places back."],
  f"KITE: {walk('KITE', [3] * 4)}, so the code moves each letter 3 forward.\nDecoding means moving 3 back: "
  f"{walk(sh('CHESS', 3), [-3] * 5)}.\nThe word is CHESS.",
  "Decoding undoes the code: shift the other way.",
  ["Moved the code letters forward again instead of back.", "Moved back only 2 places.", "Decoded the last letter wrongly (V back 3 is S, not T)."])

C("reverse", "easy",
  "In a code, **FIELD** is written as **DLEIF**. How is **SCORE** written in that code?",
  ["EROCS", "EORCS", sh("SCORE", 1), "ERCOS"],
  ENC([("FIELD", "DLEIF")], "SCORE"),
  ["Are the letters of the code the same as the word's?", "DLEIF has the same letters as FIELD.", "The code writes the word backwards."],
  "DLEIF is FIELD read from the end: D, L, E, I, F.\nSo SCORE backwards is E, R, O, C, S: EROCS.",
  "Same letters, reverse order.",
  ["Reversed but swapped O and R back.", "Shifted each letter by 1 instead of reversing.", "Reversed only the last three letters' order wrongly."])

C("opposite", "easy",
  f"In a code, **GOLD** is written as **{opp('GOLD')}**. How is **IRON** written in the same code?",
  [opp("IRON"), sh("IRON", 1), "RILN", rev(opp("IRON"))],
  ENC([("GOLD", opp("GOLD"))], "IRON"),
  ["Pair letters from opposite ends of the alphabet: A with Z, B with Y.", "G is the 7th letter and T the 7th from the end.", "Each letter is replaced by its opposite."],
  f"G (7) and T (20) add to 27, O (15) and L (12) add to 27: each letter becomes its opposite.\nIRON: {table('IRON', opp('IRON'))}. Code: {opp('IRON')}.",
  "Opposite letter = 27 minus the place.",
  ["Shifted each letter by 1.", "Got N's opposite wrong (N pairs with M).", "Reversed the order after replacing."])

C("places", "easy",
  "If each letter is written as its place in the alphabet (A = 1, B = 2, ...), **BAT** is written as **2-1-20**. How is **CUP** written?",
  [places("CUP"), "3-20-16", places("CUP", k=1), places(rev("CUP"))],
  ENC([("BAT", "2-1-20")], "CUP"),
  ["B is 2, A is 1.", "Write the place of C, U and P.", "U is the 21st letter."],
  f"C = 3, U = 21, P = 16.\nCode: {places('CUP')}.",
  "Keep A = 1, E = 5, J = 10, O = 15, T = 20 in mind to count fast.",
  ["Miscounted U as 20 (T is 20).", "Added 1 to every place.", "Wrote the letters in reverse order."])

C("sum", "easy",
  f"In a code, the number for a word is found from its letters. **CAT** is **{total('CAT')}** and **FISH** is **{total('FISH')}**. What is the number for **ROSE**?",
  [str(total("ROSE")), str(total("ROSE") - 1), str(total("ROSE") + 4), str(total("ROSE") + 1)],
  ENC([("CAT", str(total("CAT"))), ("FISH", str(total("FISH")))], "ROSE"),
  ["Add up the places of the letters of CAT.", "C + A + T = 3 + 1 + 20 = 24.", "Add the places of R, O, S, E."],
  f"CAT = 3 + 1 + 20 = 24 and FISH = 6 + 9 + 19 + 8 = 42, so the number is the sum of the letter places.\n"
  f"ROSE = 18 + 15 + 19 + 5 = {total('ROSE')}.",
  "Sum of places; check it on both examples.",
  ["Took R as 17.", "Added the number of letters as well.", "Took E as 6."])

C("symbols", "easy",
  "In a code, **MANGO** is written as **47812** and **GOAT** is written as **1273**. How is **TAN** written?",
  ["378", "387", "873", "478"],
  ENC([("MANGO", "47812"), ("GOAT", "1273")], "TAN"),
  ["Match each letter with its digit, place by place.", "M = 4, A = 7, N = 8, G = 1, O = 2.", "From GOAT, T = 3."],
  "MANGO = 47812 gives M = 4, A = 7, N = 8, G = 1, O = 2. GOAT = 1273 gives T = 3 (and G, O, A agree).\nTAN = 3, 7, 8: 378.",
  "Read off each letter's digit; order follows the word.",
  ["Swapped the digits for A and N.", "Wrote the digits in reverse order.", "Copied the start of MANGO's code."])

C("words", "easy",
  "In a code language, 'tea is hot' is written as 'mo ka ri', 'hot milk is' is written as 'ri lu ka' and 'milk tea' is written as 'lu mo'. Which code means 'tea'?",
  ["mo", "ka", "ri", "lu"],
  WORDS([("tea is hot", "mo ka ri"), ("hot milk is", "ri lu ka"), ("milk tea", "lu mo")], ("code-of", "tea")),
  ["Find a word common to two sentences and the code common to the same two.", "'is' and 'hot' are in the first two: 'ka' and 'ri'.", "'milk tea' leaves 'lu' and 'mo'."],
  "First and second share 'is' and 'hot', and the codes 'ka' and 'ri'. So 'tea' = 'mo' (the leftover in the first).\n"
  "Check: 'milk tea' = 'lu mo', so 'milk' = 'lu'.",
  "Common words match common codes.",
  ["'ka' is one of the codes for 'is' / 'hot'.", "'ri' is one of the codes for 'is' / 'hot'.", "'lu' is the code for 'milk'."], mistake=3)

SHIFT("easy", "At a quiz in Pune, team names are coded so that {ex}. How is {word} coded?", ["LION"], "TIGER", 4,
      [sh("TIGER", 3), sh("TIGER", -4), "XMKIW"],
      ["Moved 3 places instead of 4.", "Moved back instead of forward.", "Moved R 5 places instead of 4."])

SHIFT("easy", "A school's sports day uses a code in which {ex}. What is the code for {word}?", ["RUN"], "JUMP", -2,
      [sh("JUMP", 2), sh("JUMP", -1), "HSKO"],
      ["Moved forward instead of back.", "Moved back only 1.", "Moved back 2 but wrote P - 2 as O."])

C("reverse", "easy",
  "In a certain code, **PILOT** is written as **TOLIP**. How is **DRIVER** written?",
  ["REVIRD", "REVRID", "DRIVER", "RDEIRV"],
  ENC([("PILOT", "TOLIP")], "DRIVER"),
  ["Compare the first letter of PILOT with the last of the code.", "The code is PILOT backwards.", "Write DRIVER from the end."],
  "TOLIP is PILOT reversed.\nDRIVER reversed: R, E, V, I, R, D = REVIRD.",
  "Reverse the whole word.",
  ["Mixed up the order of the middle letters.", "Left the word unchanged.", "Swapped neighbouring letters instead of reversing."])

C("places", "easy",
  "In a code where A = 1, B = 2, ..., Z = 26, **DEAF** is written as **4-5-1-6**. How is **HIGH** written?",
  [places("HIGH"), "8-9-6-8", places("HIGH", k=-1), "9-10-8-9"],
  ENC([("DEAF", "4-5-1-6")], "HIGH"),
  ["D = 4, E = 5, A = 1, F = 6.", "Each letter is its place in the alphabet.", "H is the 8th letter."],
  f"H = 8, I = 9, G = 7, H = 8.\nCode: {places('HIGH')}.",
  "Count from A for each letter.",
  ["Took G as 6.", "Took each place one less.", "Took each place one more."])

C("symbols", "easy",
  "In a code, **RICE** is written as **#@%&** and **CAR** is written as **%$#**. How is **ACE** written?",
  ["$%&", "$&%", "%$&", "@%&"],
  ENC([("RICE", "#@%&"), ("CAR", "%$#")], "ACE"),
  ["Match symbols letter by letter.", "R = #, I = @, C = %, E = &.", "From CAR, A = $."],
  "RICE = #@%& gives R = #, I = @, C = %, E = &. CAR = %$# gives A = $.\nACE = $, %, & = $%&.",
  "Build the letter table, then read ACE.",
  ["Swapped the symbols for C and E.", "Started with C's symbol.", "Used I's symbol for A."])

C("words", "easy",
  "In a code, 'buy fresh fish' is 'zo pa ki', 'fresh red apple' is 'ki mu sa' and 'buy apple' is 'sa zo'. What is the code for 'fish'?",
  ["pa", "zo", "ki", "mu"],
  WORDS([("buy fresh fish", "zo pa ki"), ("fresh red apple", "ki mu sa"), ("buy apple", "sa zo")], ("code-of", "fish")),
  ["'fresh' is in the first two sentences.", "The common code of the first two is 'ki'.", "'buy' is in the first and third: 'zo'."],
  "'fresh' = 'ki' (common to the first two). 'buy' = 'zo' (common to the first and third).\nSo in 'buy fresh fish' = 'zo pa ki', 'fish' = 'pa'.",
  "Remove the known codes from the first sentence.",
  ["'zo' is 'buy'.", "'ki' is 'fresh'.", "'mu' is 'red'."], mistake=2)

SHIFT("easy", "In a cricket club's code, {ex}. How is {word} written?", ["BAT"], "BALL", 5,
      [sh("BALL", 4), sh("BALL", 6), "GFQP"],
      ["Moved 4 places.", "Moved 6 places.", "Moved the second L only 4."])

C("opposite", "easy",
  f"In a code, **CAKE** is written as **{opp('CAKE')}**. How is **MILK** written?",
  [opp("MILK"), "NROQ", sh("MILK", 13), rev(opp("MILK"))],
  ENC([("CAKE", opp("CAKE"))], "MILK"),
  ["C and X are at the same distance from the two ends.", "A becomes Z.", "Replace each letter with its opposite."],
  f"C (3) to X (24), A (1) to Z (26), K (11) to P (16), E (5) to V (22): pairs add to 27.\nMILK: {table('MILK', opp('MILK'))}. Code: {opp('MILK')}.",
  "Opposite of a letter at place n is at 27 - n.",
  ["Took K's opposite as Q (K pairs with P).", "Moved 13 places instead of taking opposites.", "Reversed the order too."])

C("sum", "easy",
  f"If **BAG** is coded as **{total('BAG')}** and **COAT** as **{total('COAT')}**, what is the code for **PEN**?",
  [str(total("PEN")), str(total("PEN") + 3), str(total("PEN") - 2), str(total("PEN") + 1)],
  ENC([("BAG", str(total("BAG"))), ("COAT", str(total("COAT")))], "PEN"),
  ["Try adding the letter places.", "B + A + G = 2 + 1 + 7 = 10.", "P = 16, E = 5, N = 14."],
  f"BAG = 2 + 1 + 7 = 10, COAT = 3 + 15 + 1 + 20 = 39: the code is the sum of places.\nPEN = 16 + 5 + 14 = {total('PEN')}.",
  "Sum of letter places.",
  ["Added the number of letters too.", "Took N as 12.", "Took P as 17."])

C("decode", "easy",
  f"In a code, **SUN** is written as **{sh('SUN', 1)}**. Which word is written as **{sh('STAR', 1)}**?",
  ["STAR", sh("STAR", 2), "STAS", "RTAR"],
  DEC([("SUN", sh("SUN", 1))], sh("STAR", 1)),
  ["Each letter of SUN moved 1 forward.", "To decode, move each letter 1 back.", "T back 1 is S."],
  f"SUN to {sh('SUN', 1)}: +1 each.\nDecode {sh('STAR', 1)}: {walk(sh('STAR', 1), [-1] * 4)}. The word is STAR.",
  "Undo the shift.",
  ["Moved forward again instead of back.", "Did not decode the last letter.", "Moved the first letter back 2."])

C("words", "easy",
  "In a code, 'go to school' is 'pi la tu', 'school is far' is 'tu ne mo' and 'far to go' is 'mo la pi'. What is the code for 'is'?",
  ["ne", "tu", "mo", "la"],
  WORDS([("go to school", "pi la tu"), ("school is far", "tu ne mo"), ("far to go", "mo la pi")], ("code-of", "is")),
  ["'school' is in the first two.", "'school' = 'tu'.", "'far' is in the second and third: 'mo'."],
  "'school' = 'tu' (first and second). 'far' = 'mo' (second and third).\nIn 'school is far' = 'tu ne mo', 'is' = 'ne'.",
  "Strike out the known codes.",
  ["'tu' is 'school'.", "'mo' is 'far'.", "'la' is 'to' or 'go'."])

SHIFT("easy", "In a code used on a railway parcel office, {ex}. How is {word} written?", ["BOX"], "SACK", 3,
      [sh("SACK", 2), sh("SACK", -3), "VDFM"],
      ["Moved 2 places.", "Moved back 3.", "Moved K only 2 places."])

C("places", "easy",
  "Each letter is replaced by its place counted from **Z** (Z = 1, Y = 2, ..., A = 26). **YES** is written as **2-22-8**. How is **NO** written?",
  [places("NO", z=True), places("NO"), "12-13", "13-11"],
  ENC([("YES", "2-22-8")], "NO"),
  ["Count from Z backwards.", "Y = 2, E = 22, S = 8.", "N is the 14th letter from A, so 13th from Z."],
  f"Place from Z = 27 - place from A. N = 27 - 14 = 13, O = 27 - 15 = 12.\nCode: {places('NO', z=True)}.",
  "From Z = 27 - from A.",
  ["Counted from A instead of from Z.", "Swapped the two numbers.", "Took O as 11."])

SHIFT("easy", "A Kolkata sweet shop codes its sweets on the order book: {ex}. How is {word} written?", ["SANDESH"], "RASGULLA", 1,
      [sh("RASGULLA", -1), "SBTHVMMA", sh("RASGULLA", 2)],
      ["Moved back instead of forward.", "Left the last A unchanged.", "Moved 2 places."])

C("symbols", "easy",
  "In a code, **PEN** is **285** and **NET** is **589**. What is the code for **TEN**?",
  ["985", "958", "589", "895"],
  ENC([("PEN", "285"), ("NET", "589")], "TEN"),
  ["Match each letter with a digit.", "P = 2, E = 8, N = 5.", "From NET, T = 9."],
  "PEN = 285: P = 2, E = 8, N = 5. NET = 589: N = 5, E = 8, T = 9.\nTEN = 9, 8, 5 = 985.",
  "Read the digits in the order of TEN.",
  ["Swapped E and N.", "Copied NET's code.", "Swapped the first two digits."])

C("reverse", "easy",
  f"In a code, **RIVER** is written as **{sh(rev('RIVER'), 0)}** and **BOAT** as **{rev('BOAT')}**. How is **SHIP** written?",
  [rev("SHIP"), "PHIS", sh("SHIP", 1), "SPIH"],
  ENC([("RIVER", rev("RIVER")), ("BOAT", rev("BOAT"))], "SHIP"),
  ["Compare the first letter of each code with the last letter of its word.", "RIVER becomes REVIR and BOAT becomes TAOB.", "Reverse SHIP."],
  "RIVER to REVIR and BOAT to TAOB: each word is written backwards.\nSHIP backwards: PIHS.",
  "Reverse the word.",
  ["Swapped only the ends.", "Shifted each letter instead.", "Swapped the middle letters."])

C("words", "easy",
  "In a code, 'big red bus' is 'ta ro si', 'red car' is 'si mu' and 'big car' is 'mu ta'. Which word is coded as 'ro'?",
  ["bus", "big", "red", "car"],
  WORDS([("big red bus", "ta ro si"), ("red car", "si mu"), ("big car", "mu ta")], ("word-of", "ro")),
  ["Find the codes of 'red', 'car' and 'big' first.", "'car' = 'mu', from the last two.", "Then 'red' = 'si' and 'big' = 'ta'."],
  "'car' is in 'red car' and 'big car': 'mu'. So 'red' = 'si', 'big' = 'ta'.\nIn 'big red bus' = 'ta ro si', 'ro' = 'bus'.",
  "The leftover code in the longest sentence.",
  ["'big' = 'ta'.", "'red' = 'si'.", "'car' = 'mu'."])

C("alt", "easy",
  f"In a code, **CODE** is written as **{alt('CODE', 1, -1)}**. How is **MATH** written?",
  [alt("MATH", 1, -1), sh("MATH", 1), alt("MATH", -1, 1), "NZUH"],
  ENC([("CODE", alt("CODE", 1, -1))], "MATH"),
  ["Check each letter separately; they do not all move the same way.", "C to D is +1, O to N is -1.", "+1, -1, +1, -1."],
  f"CODE: {walk('CODE', [1, -1, 1, -1])}.\nMATH: {walk('MATH', [1, -1, 1, -1])}. Code: {alt('MATH', 1, -1)}.",
  "Alternate +1 and -1.",
  ["Moved every letter +1.", "Started with -1 instead of +1.", "Left the last letter unchanged."])

C("sum", "easy",
  f"In a code, **SUN** = **{total('SUN')}** and **MOON** = **{total('MOON')}**. What is the code for **STAR**?",
  [str(total("STAR")), str(total("STAR") + 4), str(total("STAR") - 1), str(total("STAR") - 4)],
  ENC([("SUN", str(total("SUN"))), ("MOON", str(total("MOON")))], "STAR"),
  ["Add the letter places of SUN.", "19 + 21 + 14 = 54.", "S + T + A + R."],
  f"SUN = 19 + 21 + 14 = 54, MOON = 13 + 15 + 15 + 14 = 57: sum of places.\nSTAR = 19 + 20 + 1 + 18 = {total('STAR')}.",
  "Sum of places.",
  ["Added the number of letters.", "Took R as 17.", "Subtracted the number of letters."])

SHIFT("easy", "In a hostel's Wi-Fi password game, {ex}. What is the code for {word}?", ["ROOM"], "BED", 6,
      [sh("BED", 5), sh("BED", -6), "HKK"],
      ["Moved 5 places.", "Moved back 6.", "Moved D 7 places."])

C("decode", "easy",
  f"In a code language **WATER** is written as **{rev('WATER')}**. Which word is written as **{rev('JUICE')}**?",
  ["JUICE", "JUCIE", rev("JUICE"), "EUICJ"],
  DEC([("WATER", rev("WATER"))], rev("JUICE")),
  ["The code reverses the word.", "Reverse the code to get the word.", "ECIUJ backwards."],
  "WATER to RETAW is reversal, so read ECIUJ backwards: JUICE.",
  "Reversing twice gives the word back.",
  ["Mixed up the middle letters.", "Gave the code itself.", "Swapped only the first and last letters."])

C("symbols", "easy",
  "In a code, **HOLI** is written as **5$2@** and **OIL** is written as **$@2**. What is the code for **HILL**?",
  ["5@22", "5@2$", "52@2", "@522"],
  ENC([("HOLI", "5$2@"), ("OIL", "$@2")], "HILL"),
  ["H = 5, O = $, L = 2, I = @.", "OIL confirms O = $, I = @, L = 2.", "HILL = H, I, L, L."],
  "From HOLI: H = 5, O = $, L = 2, I = @. OIL = $@2 agrees.\nHILL = 5, @, 2, 2: 5@22.",
  "Same letter, same symbol.",
  ["Used O's symbol for the last L.", "Swapped I and L.", "Started with I's symbol."])

C("words", "easy",
  "In a code, 'rain is cool' is 'bi ko ne', 'cool wind blows' is 'ne ra su' and 'wind is strong' is 'su ko pa'. What is the code for 'rain'?",
  ["bi", "ko", "ne", "su"],
  WORDS([("rain is cool", "bi ko ne"), ("cool wind blows", "ne ra su"), ("wind is strong", "su ko pa")], ("code-of", "rain")),
  ["'cool' is in the first two: 'ne'.", "'is' is in the first and third: 'ko'.", "What is left in the first?"],
  "'cool' = 'ne' (first and second). 'is' = 'ko' (first and third).\nIn 'rain is cool' = 'bi ko ne', 'rain' = 'bi'.",
  "Two shared words leave one code.",
  ["'ko' is 'is'.", "'ne' is 'cool'.", "'su' is 'wind'."])

SHIFT("easy", "In a Chennai bank's locker labels, {ex}. How is {word} labelled?", ["GOLD", "SAFE"], "CASH", 2,
      [sh("CASH", 1), sh("CASH", -2), "ECUI"],
      ["Moved 1 place.", "Moved back 2.", "Moved H only 1."])

C("places", "easy",
  "In a code where A = 1, ..., Z = 26, **LAMP** is written as **1211316**. How is **KITE** written?",
  [places("KITE", sep=""), "1192015", places("KITE", sep="", k=1), places(rev("KITE"), sep="")],
  ENC([("LAMP", "1211316")], "KITE"),
  ["Split LAMP's code: 12, 1, 13, 16.", "Each letter's place, written one after another.", "K = 11, I = 9, T = 20, E = 5."],
  f"LAMP: L = 12, A = 1, M = 13, P = 16, written together: 1211316.\nKITE: 11, 9, 20, 5: {places('KITE', sep='')}.",
  "Write the places side by side.",
  ["Took E as 15, which is the place of O.", "Added 1 to each place.", "Wrote the letters in reverse order."])

C("opposite", "easy",
  f"In a code, **BOY** is written as **{opp('BOY')}**. How is **GIRL** written?",
  [opp("GIRL"), "TRIP", sh("GIRL", 1), rev(opp("GIRL"))],
  ENC([("BOY", opp("BOY"))], "GIRL"),
  ["B and Y are opposite letters.", "O becomes L.", "Each letter goes to its opposite."],
  f"B to Y, O to L, Y to B: opposites (pairs add to 27).\nGIRL: {table('GIRL', opp('GIRL'))}. Code: {opp('GIRL')}.",
  "27 minus the place.",
  ["Got L's opposite wrong (L pairs with O).", "Shifted by 1.", "Reversed the order too."])

C("decode", "easy",
  f"In a code, **FAN** is written as **{sh('FAN', -1)}**. Which word is written as **{sh('BULB', -1)}**?",
  ["BULB", sh("BULB", -2), "BULA", "CVMB"],
  DEC([("FAN", sh("FAN", -1))], sh("BULB", -1)),
  ["Each letter of FAN moved 1 back.", "To decode, move 1 forward.", "A forward 1 is B."],
  f"FAN to {sh('FAN', -1)}: -1 each.\nDecode {sh('BULB', -1)}: {walk(sh('BULB', -1), [1] * 4)}. The word is BULB.",
  "Undo -1 with +1.",
  ["Moved back again instead of forward.", "Did not decode the last letter.", "Moved the last letter back instead of forward."])

C("words", "easy",
  "In a code, 'eat sweet mango' is 'lo vi ke', 'mango is ripe' is 'ke da po' and 'ripe sweet fruit' is 'po vi ja'. What is the code for 'eat'?",
  ["lo", "vi", "ke", "po"],
  WORDS([("eat sweet mango", "lo vi ke"), ("mango is ripe", "ke da po"), ("ripe sweet fruit", "po vi ja")], ("code-of", "eat")),
  ["'mango' is in the first two.", "'sweet' is in the first and third.", "'mango' = 'ke', 'sweet' = 'vi'."],
  "'mango' = 'ke' (first and second); 'sweet' = 'vi' (first and third).\nSo 'eat' = 'lo'.",
  "Remove the shared codes.",
  ["'vi' is 'sweet'.", "'ke' is 'mango'.", "'po' is 'ripe'."])

SHIFT("easy", "In a game at a Navratri fair, {ex}. How is {word} written?", ["DANDIYA"], "GARBA", -3,
      [sh("GARBA", 3), sh("GARBA", -2), "DXOYW"],
      ["Moved forward 3 instead of back.", "Moved back 2.", "Wrote A - 3 as W instead of X."])

C("symbols", "easy",
  "In a code, **DOSA** is written as **7139** and **SODA** is written as **3179**. How is **ADDS** written?",
  ["9773", "9737", "7793", "3779"],
  ENC([("DOSA", "7139"), ("SODA", "3179")], "ADDS"),
  ["D = 7, O = 1, S = 3, A = 9.", "SODA confirms the same table.", "ADDS = A, D, D, S."],
  "DOSA = 7139: D = 7, O = 1, S = 3, A = 9. SODA = 3179 agrees.\nADDS = 9, 7, 7, 3: 9773.",
  "Fixed table; read in order.",
  ["Swapped the last two digits.", "Started with D's digit.", "Wrote the digits in reverse order."])

C("alt", "medium",
  f"In a code, **RAIN** is written as **{alt('RAIN', 2, 1)}**. How is **SNOW** written?",
  [alt("SNOW", 2, 1), sh("SNOW", 2), alt("SNOW", 1, 2), sh("SNOW", 1)],
  ENC([("RAIN", alt("RAIN", 2, 1))], "SNOW"),
  ["Compare letter by letter.", "R to T is +2, A to B is +1.", "+2, +1, +2, +1."],
  f"RAIN: {walk('RAIN', [2, 1, 2, 1])}.\nSNOW: {walk('SNOW', [2, 1, 2, 1])}. Code: {alt('SNOW', 2, 1)}.",
  "Odd places +2, even places +1.",
  ["Moved every letter 2.", "Started with +1.", "Moved every letter 1."])

# ------------------------------------------------------------------ medium

C("prog", "medium",
  f"In a code, **PAINT** is written as **{prog('PAINT', 1, 1)}**. How is **BRUSH** written?",
  [prog("BRUSH", 1, 1), sh("BRUSH", 1), prog("BRUSH", 0, 1), "CTXWL"],
  ENC([("PAINT", prog("PAINT", 1, 1))], "BRUSH"),
  ["The shift is not the same for every letter.", "P to Q is +1, A to C is +2.", "+1, +2, +3, +4, +5."],
  f"PAINT: {walk('PAINT', [1, 2, 3, 4, 5])}.\nBRUSH: {walk('BRUSH', [1, 2, 3, 4, 5])}. Code: {prog('BRUSH', 1, 1)}.",
  "Shift by the letter's position.",
  ["Moved every letter 1.", "Started the shifts at 0.", "Moved the last letter 4 instead of 5."])

C("prog", "medium",
  f"A spy writes **FLAG** as **{prog('FLAG', -1, -1)}**. How would the spy write **CAMP**?",
  [prog("CAMP", -1, -1), prog("CAMP", 1, 1), sh("CAMP", -1), "BYJM"],
  ENC([("FLAG", prog("FLAG", -1, -1))], "CAMP"),
  ["Each letter moves back.", "F to E is -1, L to J is -2.", "-1, -2, -3, -4."],
  f"FLAG: {walk('FLAG', [-1, -2, -3, -4])}.\nCAMP: {walk('CAMP', [-1, -2, -3, -4])}. Code: {prog('CAMP', -1, -1)}.",
  "Move back by the position number.",
  ["Moved forward instead of back.", "Moved every letter back 1.", "Moved P back 3 instead of 4."])

C("rev-shift", "medium",
  f"In a code, **NIGHT** is written as **{sh(rev('NIGHT'), 1)}**. How is **LIGHT** written?",
  [sh(rev("LIGHT"), 1), sh("LIGHT", 1), rev("LIGHT"), sh(rev("LIGHT"), -1)],
  ENC([("NIGHT", sh(rev("NIGHT"), 1))], "LIGHT"),
  ["The first code letter is close to the last letter of the word.", "Reverse NIGHT: THGIN.", "Then move each letter 1 forward."],
  f"NIGHT reversed is THGIN; each letter +1 gives {sh(rev('NIGHT'), 1)}.\nLIGHT reversed is THGIL; +1 gives {sh(rev('LIGHT'), 1)}.",
  "Reverse, then +1.",
  ["Shifted but did not reverse.", "Reversed but did not shift.", "Shifted back instead of forward."])

C("rev-shift", "medium",
  f"In a code, **CLOUD** is written as **{sh(rev('CLOUD'), 2)}**. How is **STORM** written?",
  [sh(rev("STORM"), 2), sh("STORM", 2), sh(rev("STORM"), 1), rev(sh("STORM", -2))],
  ENC([("CLOUD", sh(rev("CLOUD"), 2))], "STORM"),
  ["Compare the code with CLOUD written backwards.", "DUOLC to FWQNE: +2 each.", "Reverse STORM, then +2."],
  f"CLOUD backwards is DUOLC; +2 gives {sh(rev('CLOUD'), 2)}.\nSTORM backwards is MROTS; +2 gives {sh(rev('STORM'), 2)}.",
  "Reverse and add 2.",
  ["Did not reverse.", "Shifted by 1.", "Shifted back 2."])

C("pairs", "medium",
  f"In a code, **MOTHER** is written as **{arr('MOTHER', 'pairs')}**. How is **FATHER** written?",
  [arr("FATHER", "pairs"), rev("FATHER"), "AFTHRE", "AFHTER"],
  ENC([("MOTHER", arr("MOTHER", "pairs"))], "FATHER"),
  ["Split MOTHER into pairs: MO, TH, ER.", "Each pair is swapped: OM, HT, RE.", "Do the same to FA, TH, ER."],
  f"MO TH ER becomes OM HT RE.\nFA TH ER becomes AF HT RE: {arr('FATHER', 'pairs')}.",
  "Swap each pair of neighbours.",
  ["Reversed the whole word.", "Did not swap the middle pair.", "Did not swap the last pair."])

C("halves", "medium",
  f"In a code, **CANDLE** is written as **{arr('CANDLE', 'rev-halves')}**. How is **BRIGHT** written?",
  [arr("BRIGHT", "rev-halves"), rev("BRIGHT"), arr("BRIGHT", "swap-halves"), "IRBGHT"],
  ENC([("CANDLE", arr("CANDLE", "rev-halves"))], "BRIGHT"),
  ["Split CANDLE into two halves: CAN and DLE.", "Each half is written backwards.", "BRI and GHT backwards."],
  f"CAN | DLE becomes NAC | ELD.\nBRI | GHT becomes IRB | THG: {arr('BRIGHT', 'rev-halves')}.",
  "Reverse each half in place.",
  ["Reversed the whole word.", "Swapped the halves instead of reversing them.", "Reversed only the first half."])

C("halves", "medium",
  f"In a code, **PENCIL** is written as **{arr('PENCIL', 'swap-halves')}**. How is **RUBBER** written?",
  [arr("RUBBER", "swap-halves"), rev("RUBBER"), arr("RUBBER", "rev-halves"), "BERUBR"],
  ENC([("PENCIL", arr("PENCIL", "swap-halves"))], "RUBBER"),
  ["Split PENCIL into PEN and CIL.", "The code puts CIL first, then PEN.", "Swap the halves of RUBBER."],
  f"PEN | CIL becomes CIL | PEN.\nRUB | BER becomes BER | RUB: {arr('RUBBER', 'swap-halves')}.",
  "Swap the two halves.",
  ["Reversed the whole word.", "Reversed each half instead of swapping them.", "Swapped the halves but moved one letter wrongly."])

C("places", "medium",
  f"In a code, **ACE** is written as **{places('ACE', k=2)}**. How is **BID** written?",
  [places("BID", k=2), places("BID"), places("BID", k=1), places("BID", m=2)],
  ENC([("ACE", places("ACE", k=2))], "BID"),
  ["A = 1, C = 3, E = 5. Compare with the code.", "Each number is 2 more than the place.", "B = 2, I = 9, D = 4; add 2."],
  f"ACE places 1, 3, 5 become 3, 5, 7: place + 2.\nBID: 2 + 2 = 4, 9 + 2 = 11, 4 + 2 = 6: {places('BID', k=2)}.",
  "Place + 2.",
  ["Forgot to add 2.", "Added 1.", "Doubled the places."])

C("places", "medium",
  f"In a code, **DIG** is written as **{places('DIG', m=2)}**. How is **HOLE** written?",
  [places("HOLE", m=2), places("HOLE", k=2), places("HOLE"), places("HOLE", m=2, k=1)],
  ENC([("DIG", places("DIG", m=2))], "HOLE"),
  ["D = 4, I = 9, G = 7.", "8, 18, 14 are each double.", "Double each place."],
  f"DIG places 4, 9, 7 become 8, 18, 14: twice the place.\nHOLE: 8, 15, 12, 5 doubled = {places('HOLE', m=2)}.",
  "Double the places.",
  ["Added 2 instead of doubling.", "Forgot to double.", "Doubled and added 1."])

C("sum-len", "medium",
  f"In a code, **TEA** is written as **{total('TEA') + 3}** and **COFFEE** as **{total('COFFEE') + 6}**. What is the code for **MILK**?",
  [str(total("MILK") + 4), str(total("MILK")), str(total("MILK") + 3), str(total("MILK") + 6)],
  ENC([("TEA", str(total("TEA") + 3)), ("COFFEE", str(total("COFFEE") + 6))], "MILK"),
  ["Find the sum of places of TEA.", "TEA = 20 + 5 + 1 = 26, code 29.", "The extra is the number of letters."],
  f"TEA: sum 26, code 29 = 26 + 3. COFFEE: sum {total('COFFEE')}, code {total('COFFEE') + 6} = sum + 6.\n"
  f"So code = sum + number of letters. MILK: 13 + 9 + 12 + 11 = {total('MILK')}, plus 4 = {total('MILK') + 4}.",
  "Sum of places + length.",
  ["Gave only the sum.", "Added 3 as for TEA.", "Added 6 as for COFFEE."])

C("sum", "medium",
  f"A hardware shop codes its tools by number: **AXE** is **{2 * total('AXE')}** and **SPADE** is **{2 * total('SPADE')}**. What is the code for **HOE**?",
  [str(2 * total("HOE")), str(total("HOE")), str(2 * total("HOE") + 3), str(3 * total("HOE"))],
  ENC([("AXE", str(2 * total("AXE"))), ("SPADE", str(2 * total("SPADE")))], "HOE"),
  ["Add the letter places of AXE.", "AXE = 1 + 24 + 5 = 30, and its code is 60.", "SPADE = 45, code 90: twice the sum."],
  f"AXE: sum 30, code 60. SPADE: 19 + 16 + 1 + 4 + 5 = 45, code 90. The code is twice the sum of places "
  f"(it is not the sum times the length: 30 x 3 = 90, not 60).\nHOE: 8 + 15 + 5 = {total('HOE')}; x 2 = {2 * total('HOE')}.",
  "Twice the sum of places.",
  ["Gave only the sum.", "Doubled and added the length.", "Multiplied by the length (3) instead of by 2."], mistake=3)

C("symbols", "medium",
  "In a code, **TEMPLE** is written as **@#$%&#** and **MELT** is written as **$#&@**. How is **PELT** written?",
  ["%#&@", "%#@&", "$#&@", "%&#@"],
  ENC([("TEMPLE", "@#$%&#"), ("MELT", "$#&@")], "PELT"),
  ["Line up TEMPLE with its code.", "T = @, E = #, M = $, P = %, L = &.", "PELT = P, E, L, T."],
  "TEMPLE = @#$%&#: T = @, E = #, M = $, P = %, L = &, E = # (E is # both times). MELT = $#&@ agrees.\nPELT = %, #, &, @.",
  "Repeated letters share a symbol: a good check.",
  ["Swapped L and T.", "Used M's symbol for P.", "Swapped E and L."])

C("words", "medium",
  "In a code, 'sun rises early' is 'ka po ti', 'early morning walk' is 'ti me su' and 'walk in sun' is 'su ra ka'. What is the code for 'rises'?",
  ["po", "ka", "ti", "su"],
  WORDS([("sun rises early", "ka po ti"), ("early morning walk", "ti me su"), ("walk in sun", "su ra ka")], ("code-of", "rises")),
  ["'early' is in the first two.", "'sun' is in the first and third.", "Remove them from the first."],
  "'early' = 'ti' (first and second). 'sun' = 'ka' (first and third).\nIn 'sun rises early' = 'ka po ti', 'rises' = 'po'.",
  "Two shared words pin two codes.",
  ["'ka' is 'sun'.", "'ti' is 'early'.", "'su' is 'walk'."])

C("decode", "medium",
  f"In a code, **PLAY** is written as **{prog('PLAY', 1, 1)}**. Which word is written as **{prog('GAME', 1, 1)}**?",
  ["GAME", prog("GAME", 2, 2), sh(prog("GAME", 1, 1), -1), "GAMF"],
  DEC([("PLAY", prog("PLAY", 1, 1))], prog("GAME", 1, 1)),
  ["PLAY: +1, +2, +3, +4.", "To decode, take away 1, 2, 3, 4.", "H - 1 = G."],
  f"PLAY: {walk('PLAY', [1, 2, 3, 4])}.\nDecode {prog('GAME', 1, 1)}: {walk(prog('GAME', 1, 1), [-1, -2, -3, -4])}. The word is GAME.",
  "Undo the growing shift.",
  ["Added the shifts again instead of taking them away.", "Took 1 from every letter.", "Took 3 from the last letter instead of 4."])

C("alt", "medium",
  f"In a code, **BRAVE** is written as **{alt('BRAVE', 1, -2)}**. How is **SMART** written?",
  [alt("SMART", 1, -2), alt("SMART", -2, 1), sh("SMART", 1), alt("SMART", 1, 2)],
  ENC([("BRAVE", alt("BRAVE", 1, -2))], "SMART"),
  ["Check each letter.", "B to C is +1, R to P is -2.", "+1, -2, +1, -2, +1."],
  f"BRAVE: {walk('BRAVE', [1, -2, 1, -2, 1])}.\nSMART: {walk('SMART', [1, -2, 1, -2, 1])}. Code: {alt('SMART', 1, -2)}.",
  "Alternate +1 and -2.",
  ["Started with -2.", "Moved every letter +1.", "Used +2 instead of -2."])

C("opp-rev", "medium",
  f"In a code, **WORK** is written as **{rev(opp('WORK'))}**. How is **REST** written?",
  [rev(opp("REST")), opp("REST"), rev("REST"), rev(sh("REST", 1))],
  ENC([("WORK", rev(opp("WORK")))], "REST"),
  ["Compare the code with the opposite letters of WORK.", "W, O, R, K have opposites D, L, I, P.", "The code is DLIP backwards."],
  f"Opposites of WORK: {opp('WORK')}. Reversed: {rev(opp('WORK'))}.\nREST: opposites {opp('REST')}, reversed {rev(opp('REST'))}.",
  "Opposite letters, then reverse.",
  ["Did not reverse.", "Only reversed.", "Shifted by 1 instead of taking opposites."])

C("rotate", "medium",
  f"In a code, **PLANET** is written as **{arr('PLANET', 'rotl1')}**. How is **ORBITS** written?",
  [arr("ORBITS", "rotl1"), arr("ORBITS", "rotr1"), rev("ORBITS"), arr("ORBITS", "rotl2")],
  ENC([("PLANET", arr("PLANET", "rotl1"))], "ORBITS"),
  ["Look where P went.", "P moved from the front to the end.", "Move the first letter to the end."],
  f"PLANET to {arr('PLANET', 'rotl1')}: the first letter goes to the end.\nORBITS to {arr('ORBITS', 'rotl1')}.",
  "Rotate by one.",
  ["Moved the last letter to the front.", "Reversed.", "Moved two letters to the end."])

C("places", "medium",
  f"In a code, **CAB** is written as **{places('CAB', sep='', z=True)}**. How is **FED** written?",
  [places("FED", sep="", z=True), places("FED", sep=""), places("FED", sep="", z=True, k=1), places(rev("FED"), sep="", z=True)],
  ENC([("CAB", places("CAB", sep="", z=True))], "FED"),
  ["24, 26, 25: these are big numbers.", "Count from Z: C is 24th from Z.", "Place from Z = 27 - place from A."],
  f"C = 24, A = 26, B = 25 counting from Z: {places('CAB', sep='', z=True)}.\nFED: F = 21, E = 22, D = 23: {places('FED', sep='', z=True)}.",
  "27 minus the place.",
  ["Counted from A.", "Added 1.", "Reversed the order."])

C("words", "medium",
  "In a code, 'river flows fast' is 'ma ti zo', 'fast car runs' is 'zo pu ke' and 'runs to river' is 'ke ba ma'. What is the code for 'flows'?",
  ["ti", "ma", "zo", "ke"],
  WORDS([("river flows fast", "ma ti zo"), ("fast car runs", "zo pu ke"), ("runs to river", "ke ba ma")], ("code-of", "flows")),
  ["'fast' is in the first two.", "'river' is in the first and last.", "What remains in the first?"],
  "'fast' = 'zo' and 'river' = 'ma'.\nSo 'flows' = 'ti'.",
  "Strike out shared codes.",
  ["'ma' is 'river'.", "'zo' is 'fast'.", "'ke' is 'runs'."])

C("rev-shift", "medium",
  f"In a code, **MILK** is written as **{rev(sh('MILK', -1))}**. How is **CURD** written?",
  [rev(sh("CURD", -1)), sh("CURD", -1), rev(sh("CURD", 1)), rev("CURD")],
  ENC([("MILK", rev(sh("MILK", -1)))], "CURD"),
  ["The code letters are near MILK's letters in reverse.", "K to J, L to K: -1.", "Reverse, then -1."],
  f"MILK backwards: KLIM; -1 each: {rev(sh('MILK', -1))}.\nCURD backwards: DRUC; -1 each: {rev(sh('CURD', -1))}.",
  "Reverse and step back 1.",
  ["Did not reverse.", "Moved forward instead of back.", "Did not shift."])

C("decode", "medium",
  f"In a code, **GOA** is written as **{opp('GOA')}**. Which place is written as **{opp('PUNE')}**?",
  ["PUNE", "PUME", sh(opp("PUNE"), 1), "VMFK"],
  DEC([("GOA", opp("GOA"))], opp("PUNE")),
  ["GOA to TLZ: opposite letters.", "Decoding opposites is the same as coding.", "K's opposite is P."],
  f"G to T, O to L, A to Z: opposites. The opposite of an opposite is the letter itself.\n{opp('PUNE')}: {table(opp('PUNE'), 'PUNE')}. The place is PUNE.",
  "Opposites undo themselves.",
  ["Got N's opposite wrong (M's opposite is N).", "Shifted the code by 1.", "Reversed the code instead."])

C("symbols", "medium",
  "In a code, **SPORTS** is written as **728547** and **TOPS** as **4827**. What is the code for **STOP**?",
  ["7482", "7428", "4782", "7842"],
  ENC([("SPORTS", "728547"), ("TOPS", "4827")], "STOP"),
  ["Line up SPORTS with its code.", "S = 7, P = 2, O = 8, R = 5, T = 4.", "STOP = S, T, O, P."],
  "SPORTS = 728547: S = 7, P = 2, O = 8, R = 5, T = 4, S = 7. TOPS = 4827 agrees (and shows the code is read in order).\nSTOP = 7, 4, 8, 2: 7482.",
  "Repeated S checks the table.",
  ["Swapped O and P.", "Swapped S and T.", "Swapped T and O."])

C("prog", "medium",
  f"In a code, **CHAIR** is written as **{prog('CHAIR', 0, 1)}**. How is **TABLE** written?",
  [prog("TABLE", 0, 1), prog("TABLE", 1, 1), sh("TABLE", 1), "TBDOJ"],
  ENC([("CHAIR", prog("CHAIR", 0, 1))], "TABLE"),
  ["The first letter does not change.", "C stays, H to I is +1, A to C is +2.", "0, +1, +2, +3, +4."],
  f"CHAIR: {walk('CHAIR', [0, 1, 2, 3, 4])}.\nTABLE: {walk('TABLE', [0, 1, 2, 3, 4])}. Code: {prog('TABLE', 0, 1)}.",
  "Shift = position - 1.",
  ["Started the shifts at 1.", "Moved every letter 1.", "Moved the last letter 5 places instead of 4."])

C("words", "medium",
  "In a code, 'please give water' is 'ru ko si', 'water is cold' is 'si da ne' and 'give cold tea' is 'ko ne fa'. Which word is coded as 'ru'?",
  ["please", "give", "water", "cold"],
  WORDS([("please give water", "ru ko si"), ("water is cold", "si da ne"), ("give cold tea", "ko ne fa")], ("word-of", "ru")),
  ["'water' is in the first two: 'si'.", "'give' is in the first and third: 'ko'.", "What is left in the first?"],
  "'water' = 'si', 'give' = 'ko'.\nIn 'please give water' = 'ru ko si', 'ru' = 'please'.",
  "Leftover code.",
  ["'give' = 'ko'.", "'water' = 'si'.", "'cold' = 'ne'."])

C("pairs", "medium",
  f"In a code, **SILVER** is written as **{sh(arr('SILVER', 'pairs'), 1)}**. How is **COPPER** written?",
  [sh(arr("COPPER", "pairs"), 1), arr("COPPER", "pairs"), sh("COPPER", 1), sh(arr("COPPER", "pairs"), -1)],
  ENC([("SILVER", sh(arr("SILVER", "pairs"), 1))], "COPPER"),
  ["Swap neighbouring pairs of SILVER: ISVLRE.", "Compare ISVLRE with the code.", "Each letter then moves +1."],
  f"SI LV ER swapped: IS VL RE; +1 each: {sh(arr('SILVER', 'pairs'), 1)}.\nCO PP ER swapped: OC PP RE; +1 each: {sh(arr('COPPER', 'pairs'), 1)}.",
  "Swap pairs, then +1.",
  ["Swapped but did not shift.", "Shifted but did not swap.", "Shifted back instead of forward."])

C("sum", "medium",
  f"In a code, **RED** = **{total('RED', z=True)}** and **BLUE** = **{total('BLUE', z=True)}**. What is **GREEN**?",
  [str(total("GREEN", z=True)), str(total("GREEN")), str(total("GREEN", z=True) - 5), str(total("GREEN", z=True) + 1)],
  ENC([("RED", str(total("RED", z=True))), ("BLUE", str(total("BLUE", z=True)))], "GREEN"),
  ["RED's places sum to 27, but its code is not 27.", "Try counting from Z.", "R = 9, E = 22, D = 23 from Z."],
  f"From Z: RED = 9 + 22 + 23 = 54, BLUE = 25 + 15 + 6 + 22 = 68.\nGREEN = 20 + 9 + 22 + 22 + 13 = {total('GREEN', z=True)}.",
  "Each letter counts 27 - place, so sum = 27 x length - usual sum.",
  ["Counted from A.", "Took off the number of letters.", "Took one letter's value 1 too high."])

C("words", "medium",
  "In a code, 'buy new phone' is 'la mi so', 'new laptop sale' is 'mi ra pe' and 'phone on sale' is 'so ku pe'. What is the code for 'buy'?",
  ["la", "mi", "so", "pe"],
  WORDS([("buy new phone", "la mi so"), ("new laptop sale", "mi ra pe"), ("phone on sale", "so ku pe")], ("code-of", "buy")),
  ["'new' is common to the first two.", "'phone' is common to the first and third.", "The rest is 'buy'."],
  "'new' = 'mi', 'phone' = 'so'.\nSo 'buy' = 'la'.",
  "Strike out the shared codes.",
  ["'mi' is 'new'.", "'so' is 'phone'.", "'pe' is 'sale'."])

C("symbols", "medium",
  "In a code, **LASSI** is written as **4@99%** and **SAIL** is written as **9@%4**. What is the code for **SALSA**?",
  ["9@49@", "9@94@", "9@4@9", "@949@"],
  ENC([("LASSI", "4@99%"), ("SAIL", "9@%4")], "SALSA"),
  ["L = 4, A = @, S = 9, I = %.", "SAIL agrees.", "SALSA = S, A, L, S, A."],
  "LASSI = 4@99%: L = 4, A = @, S = 9, I = %. SAIL = 9@%4 agrees.\nSALSA = 9, @, 4, 9, @.",
  "Fixed table.",
  ["Swapped L and S.", "Swapped the last two letters.", "Started with A's symbol."])

C("rotate", "medium",
  f"In a code, **MARKET** is written as **{arr('MARKET', 'rotr2')}**. How is **SHOPPE** written?",
  [arr("SHOPPE", "rotr2"), arr("SHOPPE", "rotl2"), arr("SHOPPE", "rotr1"), rev("SHOPPE")],
  ENC([("MARKET", arr("MARKET", "rotr2"))], "SHOPPE"),
  ["Where do E and T go?", "The last two letters move to the front.", "Rotate right by two."],
  f"MARKET to {arr('MARKET', 'rotr2')}: the last two letters go to the front.\nSHOPPE to {arr('SHOPPE', 'rotr2')}.",
  "Last two letters to the front.",
  ["Moved the first two letters to the end.", "Moved only one letter.", "Reversed."])

C("places", "medium",
  f"In a code, **JOB** is written as **{places(rev('JOB'))}**. How is **WORK** written?",
  [places(rev("WORK")), places("WORK"), places(rev("WORK"), k=1), places(rev("WORK"), z=True)],
  ENC([("JOB", places(rev("JOB")))], "WORK"),
  ["J = 10, O = 15, B = 2.", "The code lists them from the end.", "Write WORK's places in reverse order."],
  f"JOB places 10, 15, 2 written backwards: 2-15-10.\nWORK: 23, 15, 18, 11 backwards: {places(rev('WORK'))}.",
  "Places in reverse order.",
  ["Did not reverse the order.", "Added 1.", "Counted from Z."])

C("alt", "medium",
  f"In a code, **LEMON** is written as **{alt('LEMON', -1, 2)}**. How is **GRAPE** written?",
  [alt("GRAPE", -1, 2), alt("GRAPE", 2, -1), alt("GRAPE", 1, 2), sh("GRAPE", -1)],
  ENC([("LEMON", alt("LEMON", -1, 2))], "GRAPE"),
  ["L to K: -1. E to G: +2.", "The shifts alternate.", "-1, +2, -1, +2, -1."],
  f"LEMON: {walk('LEMON', [-1, 2, -1, 2, -1])}.\nGRAPE: {walk('GRAPE', [-1, 2, -1, 2, -1])}. Code: {alt('GRAPE', -1, 2)}.",
  "Alternate -1 and +2.",
  ["Started with +2.", "Used +1 instead of -1.", "Moved all -1."])

C("words", "medium",
  "In a code, 'kite flies high' is 'na po ru', 'high wall here' is 'ru ti mo' and 'flies over wall' is 'po ze ti'. Which word is coded as 'mo'?",
  ["here", "high", "wall", "over"],
  WORDS([("kite flies high", "na po ru"), ("high wall here", "ru ti mo"), ("flies over wall", "po ze ti")], ("word-of", "mo")),
  ["'high' is in the first two: 'ru'.", "'wall' is in the last two: 'ti'.", "'high wall here' = 'ru ti mo'."],
  "'high' = 'ru' (first and second), 'wall' = 'ti' (second and third).\nSo in 'high wall here', 'mo' = 'here'.",
  "Leftover code.",
  ["'high' = 'ru'.", "'wall' = 'ti'.", "'over' = 'ze'."])

C("opposite", "medium",
  f"In a code, **HOME** is written as **{sh(opp('HOME'), 1)}**. How is **SWEET** written?",
  [sh(opp("SWEET"), 1), opp("SWEET"), sh(opp("SWEET"), -1), sh("SWEET", 1)],
  ENC([("HOME", sh(opp("HOME"), 1))], "SWEET"),
  ["Find the opposites of HOME: S, L, N, V.", "Compare SLNV with the code.", "Each is moved +1."],
  f"Opposites of HOME: {opp('HOME')}; +1: {sh(opp('HOME'), 1)}.\nSWEET: opposites {opp('SWEET')}; +1: {sh(opp('SWEET'), 1)}.",
  "Opposite, then next letter.",
  ["Took opposites but did not add 1.", "Took 1 away instead.", "Only shifted by 1."])

C("decode", "medium",
  "In a code, **NEST** is written as **3@7#** and **TEN** as **#@3**. Which word is written as **7@#**?",
  ["SET", "TEN", "NET", "STE"],
  DEC([("NEST", "3@7#"), ("TEN", "#@3")], "7@#"),
  ["N = 3, E = @, S = 7, T = #.", "Decode symbol by symbol.", "7 = S, @ = E, # = T."],
  "NEST = 3@7#: N = 3, E = @, S = 7, T = #. TEN = #@3 agrees.\n7@# = S, E, T: SET.",
  "Turn each symbol back into its letter.",
  ["TEN is #@3.", "NET is 3@#.", "STE would be 7#@."])

C("sum-len", "medium",
  f"In a code, **CAT** is **{total('CAT') * 3}** and **MOUSE** is **{total('MOUSE') * 5}**. What is **DOG**?",
  [str(total("DOG") * 3), str(total("DOG")), str(total("DOG") * 3 + 3), str(total("DOG") * 5)],
  ENC([("CAT", str(total("CAT") * 3)), ("MOUSE", str(total("MOUSE") * 5))], "DOG"),
  ["CAT's places sum to 24.", "72 = 24 x 3, and CAT has 3 letters.", "MOUSE: sum x 5."],
  f"CAT: 24 x 3 = 72. MOUSE: {total('MOUSE')} x 5 = {total('MOUSE') * 5}. Code = sum of places x number of letters.\n"
  f"DOG: (4 + 15 + 7) x 3 = 26 x 3 = {total('DOG') * 3}.",
  "Sum x length.",
  ["Gave only the sum.", "Added 3 after multiplying.", "Multiplied by 5 as for MOUSE."])

C("prog", "medium",
  f"In a code, **SEED** is written as **{prog('SEED', 4, -1)}**. How is **TREE** written?",
  [prog("TREE", 4, -1), prog("TREE", 1, 1), sh("TREE", 4), prog("TREE", 4, -1)[:3] + "E"],
  ENC([("SEED", prog("SEED", 4, -1))], "TREE"),
  ["S to W is +4.", "E to H is +3, E to G is +2.", "+4, +3, +2, +1."],
  f"SEED: {walk('SEED', [4, 3, 2, 1])}.\nTREE: {walk('TREE', [4, 3, 2, 1])}. Code: {prog('TREE', 4, -1)}.",
  "Shifts count down 4, 3, 2, 1.",
  ["Used +1, +2, +3, +4 instead.", "Moved every letter 4.", "Left the last letter unshifted."])

C("words", "medium",
  "In a code, 'save more money' is 'pa li zu', 'money is time' is 'zu ko ne' and 'more time now' is 'li ne ga'. What is the code for 'save'?",
  ["pa", "li", "zu", "ne"],
  WORDS([("save more money", "pa li zu"), ("money is time", "zu ko ne"), ("more time now", "li ne ga")], ("code-of", "save")),
  ["'money' = 'zu' (first and second).", "'more' = 'li' (first and third).", "Leftover in the first."],
  "'money' = 'zu', 'more' = 'li'.\nSo 'save' = 'pa'.",
  "Two shared words, one leftover.",
  ["'li' is 'more'.", "'zu' is 'money'.", "'ne' is 'time'."])

C("decode", "medium",
  f"In a code, **TEN** is written as **{places('TEN')}**. Which number word is written as **{places('SIX')}**?",
  ["SIX", "SIT", "RIX", "SJX"],
  DEC([("TEN", places("TEN"))], places("SIX")),
  ["T = 20, E = 5, N = 14.", "Each number is a letter's place.", "19 = S, 9 = I, 24 = X."],
  f"TEN = {places('TEN')}: each letter is its place.\n{places('SIX')} = S (19), I (9), X (24): SIX.",
  "Turn each number into the letter at that place.",
  ["T is 20, not 24.", "Took 19 as R; R is 18.", "Took 9 as J; J is 10."])

C("symbols", "medium",
  "At a Delhi street stall the owner codes orders: **CHAAT** is written as **5%11#** and **HAT** is written as **%1#**. How is **TACH** written?",
  ["#15%", "#1%5", "15%#", "#51%"],
  ENC([("CHAAT", "5%11#"), ("HAT", "%1#")], "TACH"),
  ["C = 5, H = %, A = 1, T = #.", "HAT agrees: H = %, A = 1, T = #.", "TACH = T, A, C, H."],
  "CHAAT = 5%11#: C = 5, H = %, A = 1, T = #. HAT = %1# agrees.\nTACH = #, 1, 5, %.",
  "One symbol per letter, in the word's order.",
  ["Swapped C and H.", "Started with A instead of T.", "Swapped A and C."])

# ------------------------------------------------------------------ hard

C("prog-end", "hard",
  f"In a code, **MOVIE** is written as **{shv('MOVIE', [5, 4, 3, 2, 1])}** and **SHOW** is written as **{shv('SHOW', [4, 3, 2, 1])}**. How is **TICKET** written?",
  [shv("TICKET", [6, 5, 4, 3, 2, 1]), shv("TICKET", [5, 4, 3, 2, 1, 0]), prog("TICKET", 1, 1), shv("TICKET", [5, 4, 3, 2, 1, 1])],
  ENC([("MOVIE", shv("MOVIE", [5, 4, 3, 2, 1])), ("SHOW", shv("SHOW", [4, 3, 2, 1]))], "TICKET"),
  ["MOVIE: +5, +4, +3, +2, +1. SHOW: +4, +3, +2, +1.", "The last letter always moves 1.", "The shift is the position counted from the end."],
  f"MOVIE: {walk('MOVIE', [5, 4, 3, 2, 1])}. SHOW: {walk('SHOW', [4, 3, 2, 1])}.\nThe first letter moves by the word's length and each next letter one less.\n"
  f"TICKET (6 letters): {walk('TICKET', [6, 5, 4, 3, 2, 1])}. Code: {shv('TICKET', [6, 5, 4, 3, 2, 1])}.",
  "Shift = position counted from the end.",
  ["Started at +5 as in MOVIE, ignoring the length.", "Counted the shifts from the front.", "Used +1 for the last two letters."])

C("rev-prog", "hard",
  f"In a code, **BREAD** is written as **{prog(rev('BREAD'), 1, 1)}**. How is **BUTTER** written?",
  [prog(rev("BUTTER"), 1, 1), prog("BUTTER", 1, 1), rev(prog("BUTTER", 1, 1)), sh(rev("BUTTER"), 1)],
  ENC([("BREAD", prog(rev("BREAD"), 1, 1))], "BUTTER"),
  ["Write BREAD backwards: DAERB.", "Compare DAERB with the code.", "+1, +2, +3, +4, +5 on the reversed word."],
  f"BREAD backwards: DAERB; {walk('DAERB', [1, 2, 3, 4, 5])}.\nBUTTER backwards: RETTUB; {walk('RETTUB', [1, 2, 3, 4, 5, 6])}. Code: {prog(rev('BUTTER'), 1, 1)}.",
  "Reverse first, then shift by position.",
  ["Did not reverse.", "Shifted first, then reversed.", "Used +1 for every letter."])

C("opp-shift", "hard",
  f"In a code, **DELHI** is written as **{rev(sh(opp('DELHI'), 2))}**. How is **AGRA** written?",
  [rev(sh(opp("AGRA"), 2)), sh(opp("AGRA"), 2), rev(opp("AGRA")), rev(sh(opp("AGRA"), -2))],
  ENC([("DELHI", rev(sh(opp("DELHI"), 2)))], "AGRA"),
  ["Find the opposites of DELHI: W, V, O, S, R.", "Move each 2 forward: Y, X, Q, U, T.", "Then write them backwards."],
  f"DELHI: opposites {opp('DELHI')}; +2: {sh(opp('DELHI'), 2)}; reversed: {rev(sh(opp('DELHI'), 2))}.\n"
  f"AGRA: opposites {opp('AGRA')}; +2: {sh(opp('AGRA'), 2)}; reversed: {rev(sh(opp('AGRA'), 2))}.",
  "Opposite, +2, reverse.",
  ["Did not reverse.", "Did not add 2.", "Took 2 away."])

C("halves-shift", "hard",
  f"In a code, **SUMMER** is written as **{sh(arr('SUMMER', 'rev-halves'), -1)}**. How is **WINTER** written?",
  [sh(arr("WINTER", "rev-halves"), -1), arr("WINTER", "rev-halves"), sh(rev("WINTER"), -1), sh(arr("WINTER", "rev-halves"), 1)],
  ENC([("SUMMER", sh(arr("SUMMER", "rev-halves"), -1))], "WINTER"),
  ["Halves of SUMMER: SUM and MER.", "Reversed halves: MUS and REM.", "Then each letter moves back 1."],
  f"SUM | MER becomes MUS | REM; -1 each: {sh(arr('SUMMER', 'rev-halves'), -1)}.\nWIN | TER becomes NIW | RET; -1 each: {sh(arr('WINTER', 'rev-halves'), -1)}.",
  "Reverse each half, then step back 1.",
  ["Did not shift.", "Reversed the whole word.", "Moved forward instead of back."])

C("words", "hard",
  "In a code, 'good food here' is 'ta mo pi', 'food is cheap' is 'mo ka ze', 'here is good' is 'pi ka ta' and 'cheap good tea' is 'ze ta lu'. What is the code for 'here'?",
  ["pi", "ta", "mo", "ka"],
  WORDS([("good food here", "ta mo pi"), ("food is cheap", "mo ka ze"), ("here is good", "pi ka ta"), ("cheap good tea", "ze ta lu")], ("code-of", "here")),
  ["'good' is in sentences 1, 3 and 4: the only code in all three is 'ta'.", "'food' is in 1 and 2: 'mo'.", "In 'good food here', the leftover is 'here'."],
  "'good' appears in sentences 1, 3, 4; 'ta' is the only code in all three. 'food' (1 and 2) = 'mo'.\nSo 'here' = 'pi'. Check: 'here is good' = 'pi ka ta' gives 'is' = 'ka'.",
  "Use the word found in the most sentences first.",
  ["'ta' is 'good'.", "'mo' is 'food'.", "'ka' is 'is'."])

C("words", "hard",
  "In a code, 'blue sky above' is 'ri so na', 'clear blue water' is 'so ve mu' and 'water above sand' is 'mu na ko'. Which code means 'sky', or can it not be found?",
  ["ri", "so", "na", "Cannot be determined"],
  WORDS([("blue sky above", "ri so na"), ("clear blue water", "so ve mu"), ("water above sand", "mu na ko")], ("code-of", "sky"), cannot=3),
  ["'blue' is in the first two: 'so'.", "'above' is in the first and third: 'na'.", "One code is left in the first sentence."],
  "'blue' = 'so' (first and second), 'above' = 'na' (first and third).\nIn 'blue sky above' = 'ri so na', 'sky' = 'ri'. It can be found.",
  "Two shared words fix the third.",
  ["'so' is 'blue'.", "'na' is 'above'.", "Gave up; the leftover code is fixed."], mistake=3)

C("words", "hard",
  "In a code, 'fresh green peas' is 'lo ki da', 'green chilli paste' is 'ki mu re' and 'peas and chilli' is 'da mu sa'. What is the code for 'paste'?",
  ["re", "ki", "mu", "Cannot be determined"],
  WORDS([("fresh green peas", "lo ki da"), ("green chilli paste", "ki mu re"), ("peas and chilli", "da mu sa")], ("code-of", "paste"), cannot=3),
  ["'green' is in the first two: 'ki'.", "'chilli' is in the last two: 'mu'.", "What is left in 'green chilli paste'?"],
  "'green' = 'ki', 'chilli' = 'mu'.\nSo in 'green chilli paste' = 'ki mu re', 'paste' = 're'.",
  "Leftover code.",
  ["'ki' is 'green'.", "'mu' is 'chilli'.", "It can be found from the two shared words."], mistake=3)

C("words", "hard",
  "In a code, 'rice and dal' is 'pe zo ka', 'dal is hot' is 'ka mi ru' and 'hot rice please' is 'ru pe la'. What is the code for 'and'?",
  ["zo", "pe", "ka", "Cannot be determined"],
  WORDS([("rice and dal", "pe zo ka"), ("dal is hot", "ka mi ru"), ("hot rice please", "ru pe la")], ("code-of", "and"), cannot=3),
  ["'dal' = 'ka' (first and second).", "'rice' = 'pe' (first and third).", "The leftover in the first."],
  "'dal' = 'ka', 'rice' = 'pe'. So 'and' = 'zo'.",
  "Strike out the shared codes.",
  ["'pe' is 'rice'.", "'ka' is 'dal'.", "It can be found."])

C("words", "hard",
  "In a code, 'happy new year' is 'mo ti la', 'new year party' is 'ti la ze' and 'party time now' is 'ze ku ro'. What is the code for 'year'?",
  ["Cannot be determined", "ti", "la", "mo"],
  WORDS([("happy new year", "mo ti la"), ("new year party", "ti la ze"), ("party time now", "ze ku ro")], ("code-of", "year"), cannot=0),
  ["'new' and 'year' are always together.", "Their codes 'ti' and 'la' are also always together.", "Is there any sentence with only one of them?"],
  "'happy' = 'mo' and 'party' = 'ze', but 'new' and 'year' appear only together, with 'ti' and 'la'.\nEither could be 'year': it cannot be determined.",
  "Two words that always appear together cannot be told apart.",
  ["'ti' might be 'new'.", "'la' might be 'new'.", "'mo' is 'happy'."])

C("symbols", "hard",
  "In a code, **GARDEN** is written as **5#8%$3** and **GRADE** is written as **58#%$**. How is **RANGE** written?",
  ["8#35$", "8#53$", "#835$", "8#3$5"],
  ENC([("GARDEN", "5#8%$3"), ("GRADE", "58#%$")], "RANGE"),
  ["G = 5, A = #, R = 8, D = %, E = $, N = 3.", "GRADE agrees with every letter, read left to right.", "RANGE = R, A, N, G, E."],
  "GARDEN = 5#8%$3: G = 5, A = #, R = 8, D = %, E = $, N = 3. GRADE = 58#%$ agrees.\nRANGE = 8, #, 3, 5, $.",
  "Build the table from GARDEN, check it on GRADE, then read RANGE.",
  ["Swapped N and G.", "Swapped R and A.", "Swapped E and G."])

C("symbols", "hard",
  "In a code, **NOTE** is written as **4%7#** and **TONE** is written as **4#7%**. How is **NET** written?",
  ["%4#", "#4%", "4%#", "%#4"],
  ENC([("NOTE", "4%7#"), ("TONE", "4#7%")], "NET"),
  ["Match letter by letter from the left first: does it work for both words?", "From the left, NOTE gives T = 7 but TONE gives T = 4: a clash.", "Match from the right end instead."],
  "From the left, NOTE says T = 7 but TONE says T = 4, so the code is not read in order.\nRead each code from the right: NOTE = # 7 % 4 gives N = #, O = 7, T = %, E = 4; TONE = % 7 # 4 agrees "
  "(T = %, O = 7, N = #, E = 4).\nNET: N = #, E = 4, T = %, giving # 4 %; written from the right: %4#.",
  "When two words with the same letters clash, try the code backwards.",
  ["Found the symbols but forgot the code is written backwards.", "Took the symbols from NOTE read left to right.", "Reversed only part of the code."])

C("decode", "hard",
  f"In a code, **RAJA** is written as **{prog(rev('RAJA'), 2, 1)}**. Which word is written as **{prog(rev('RANI'), 2, 1)}**?",
  ["RANI", "INAR", "RANJ", sh(prog(rev("RANI"), 2, 1), -2)],
  DEC([("RAJA", prog(rev("RAJA"), 2, 1))], prog(rev("RANI"), 2, 1)),
  ["Reverse RAJA: AJAR.", "AJAR to the code is +2, +3, +4, +5.", "Undo: take away 2, 3, 4, 5, then reverse."],
  f"RAJA: reversed AJAR, then +2, +3, +4, +5 gives {prog(rev('RAJA'), 2, 1)}.\n"
  f"Undo on {prog(rev('RANI'), 2, 1)}: {walk(prog(rev('RANI'), 2, 1), [-2, -3, -4, -5])}, giving INAR; reversed: RANI.",
  "Undo the steps in the opposite order.",
  ["Forgot to reverse at the end.", "Slipped on the last letter.", "Took 2 from every letter."])

C("sum-len", "hard",
  f"In a code, **PEN** = **{total('PEN') + 2 * 3}**, **BOOK** = **{total('BOOK') + 2 * 4}** and **INK** = **{total('INK') + 6}**. What is **PAPER**?",
  [str(total("PAPER") + 10), str(total("PAPER")), str(total("PAPER") + 5), str(total("PAPER") + 6)],
  ENC([("PEN", str(total("PEN") + 6)), ("BOOK", str(total("BOOK") + 8)), ("INK", str(total("INK") + 6))], "PAPER"),
  ["PEN's places add to 35.", "41 - 35 = 6, and BOOK's extra is 8.", "The extra is twice the number of letters."],
  f"PEN: 35 + 6. BOOK: {total('BOOK')} + 8. INK: {total('INK')} + 6. Code = sum of places + 2 x length.\n"
  f"PAPER: 16 + 1 + 16 + 5 + 18 = {total('PAPER')}; + 10 = {total('PAPER') + 10}.",
  "Sum + 2 x length.",
  ["Gave only the sum.", "Added the length once.", "Added 6 as for PEN."])

C("places", "hard",
  f"In a code, **BEE** is written as **{places('BEE', m=3, k=-1)}** and **ANT** is written as **{places('ANT', m=3, k=-1)}**. How is **FLY** written?",
  [places("FLY", m=3, k=-1), places("FLY", m=3), places("FLY", m=2, k=1), places("FLY", m=3, k=1)],
  ENC([("BEE", places("BEE", m=3, k=-1)), ("ANT", places("ANT", m=3, k=-1))], "FLY"),
  ["B = 2, E = 5 give 5 and 14.", "5 = 3 x 2 - 1, 14 = 3 x 5 - 1.", "3 x place - 1."],
  f"BEE: 3 x 2 - 1 = 5, 3 x 5 - 1 = 14. ANT: 3 x 1 - 1 = 2, 3 x 14 - 1 = 41, 3 x 20 - 1 = 59.\n"
  f"FLY: 3 x 6 - 1 = 17, 3 x 12 - 1 = 35, 3 x 25 - 1 = 74: {places('FLY', m=3, k=-1)}.",
  "Triple and subtract 1.",
  ["Forgot to subtract 1.", "Used 2 x place + 1, which fits B = 5 but not E.", "Added 1 instead."])

C("pairs-opp", "hard",
  f"In a code, **CASTLE** is written as **{opp(arr('CASTLE', 'pairs'))}**. How is **PALACE** written?",
  [opp(arr("PALACE", "pairs")), arr("PALACE", "pairs"), opp("PALACE"), rev(opp("PALACE"))],
  ENC([("CASTLE", opp(arr("CASTLE", "pairs")))], "PALACE"),
  ["Swap pairs in CASTLE: ACTSEL.", "Compare ACTSEL with the code.", "Each letter is then replaced by its opposite."],
  f"CA ST LE swapped: AC TS EL; opposites: {opp(arr('CASTLE', 'pairs'))}.\nPA LA CE swapped: AP AL EC; opposites: {opp(arr('PALACE', 'pairs'))}.",
  "Swap pairs, then opposite letters.",
  ["Swapped but did not take opposites.", "Took opposites but did not swap.", "Reversed instead of swapping pairs."])

C("prog", "hard",
  f"In a code, **ORANGE** is written as **{prog('ORANGE', 1, 2)}**. How is **BANANA** written?",
  [prog("BANANA", 1, 2), prog("BANANA", 1, 1), prog("BANANA", 2, 2), sh("BANANA", 1)],
  ENC([("ORANGE", prog("ORANGE", 1, 2))], "BANANA"),
  ["O to P: +1. R to U: +3.", "A to F: +5.", "Odd numbers: +1, +3, +5, +7, +9, +11."],
  f"ORANGE: {walk('ORANGE', [1, 3, 5, 7, 9, 11])}.\nBANANA: {walk('BANANA', [1, 3, 5, 7, 9, 11])}. Code: {prog('BANANA', 1, 2)}.",
  "Shifts are the odd numbers.",
  ["Used +1, +2, +3, ...", "Used the even numbers.", "Moved every letter 1."])

C("rot-shift", "hard",
  f"In a code, **SCHOOL** is written as **{sh(arr('SCHOOL', 'rotl1'), 2)}**. How is **COLLEGE** written?",
  [sh(arr("COLLEGE", "rotl1"), 2), arr("COLLEGE", "rotl1"), sh(arr("COLLEGE", "rotr1"), 2), sh("COLLEGE", 2)],
  ENC([("SCHOOL", sh(arr("SCHOOL", "rotl1"), 2))], "COLLEGE"),
  ["Move S to the end: CHOOLS.", "Compare CHOOLS with the code.", "Each letter is then moved +2."],
  f"SCHOOL: first letter to the end gives CHOOLS; +2 each: {sh(arr('SCHOOL', 'rotl1'), 2)}.\n"
  f"COLLEGE: OLLEGEC; +2 each: {sh(arr('COLLEGE', 'rotl1'), 2)}.",
  "Rotate by one, then +2.",
  ["Did not shift.", "Moved the last letter to the front.", "Did not rotate."])

C("decode", "hard",
  f"In a code, **TRAIN** is written as **{alt(rev('TRAIN'), 1, -1)}** and **BUS** as **{alt(rev('BUS'), 1, -1)}**. Which word is written as **{alt(rev('METRO'), 1, -1)}**?",
  ["METRO", rev("METRO"), "MESRO", alt("METRO", 1, -1)],
  DEC([("TRAIN", alt(rev("TRAIN"), 1, -1)), ("BUS", alt(rev("BUS"), 1, -1))], alt(rev("METRO"), 1, -1)),
  ["Reverse TRAIN: NIART.", "NIART to the code: +1, -1, +1, -1, +1.", "Undo the shifts, then reverse."],
  f"TRAIN: NIART then {walk('NIART', [1, -1, 1, -1, 1])}.\nUndo on {alt(rev('METRO'), 1, -1)}: shifts -1, +1, -1, +1, -1 give ORTEM; reversed: METRO.",
  "Undo shift, undo reverse.",
  ["Forgot to reverse back.", "Slipped on one letter.", "Gave the shifted word without reversing."])

C("symbols", "hard",
  "In a code, **SPICE** is written as **72594** and **PRICE** as **23594**. Which word is written as **3524**?",
  ["RIPE", "PIER", "RICE", "PRIE"],
  DEC([("SPICE", "72594"), ("PRICE", "23594")], "3524"),
  ["S = 7, P = 2, I = 5, C = 9, E = 4.", "From PRICE, R = 3.", "Decode 3, 5, 2, 4."],
  "SPICE = 72594: S = 7, P = 2, I = 5, C = 9, E = 4. PRICE = 23594: R = 3.\n3524 = R, I, P, E: RIPE.",
  "Turn digits back into letters one by one.",
  ["PIER would be 2543.", "RICE would be 3594: it has C (9), not P (2).", "PRIE would be 2354: the first two digits are swapped."])

C("halves-shift", "hard",
  f"In a code, **DIWALI** is written as **{sh(arr('DIWALI', 'swap-halves'), 1)}**. How is **PONGAL** written?",
  [sh(arr("PONGAL", "swap-halves"), 1), arr("PONGAL", "swap-halves"), sh("PONGAL", 1), sh(arr("PONGAL", "rev-halves"), 1)],
  ENC([("DIWALI", sh(arr("DIWALI", "swap-halves"), 1))], "PONGAL"),
  ["Split DIWALI into DIW and ALI.", "ALI DIW, then each letter +1, gives the code.", "Do the same with PON and GAL."],
  f"DIW | ALI becomes ALI | DIW; +1 each: {sh(arr('DIWALI', 'swap-halves'), 1)}.\nPON | GAL becomes GAL | PON; +1 each: {sh(arr('PONGAL', 'swap-halves'), 1)}.",
  "Swap halves, then +1.",
  ["Swapped the halves but did not shift.", "Shifted but did not swap.", "Reversed each half instead of swapping them."])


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
