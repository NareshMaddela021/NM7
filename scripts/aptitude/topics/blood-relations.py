"""Blood relations: 40 easy, 40 medium, 20 hard.

Each entry is written with the right option first; build with --balance to spread the answers.

Every question is checked by brute force. The statements become facts about a small family model: each person
has a gender, a spouse (or none) and a parent couple (two people of the model, one person of the model and one
unnamed parent, an unnamed couple shared with siblings, or no family in the model). A few unnamed extra people
are available for in-between relatives (a parent's parent, say). The search below tries every value of every
variable a fact or an option looks at, keeps every complete family tree in which all the facts hold (genders,
marriages and generations consistent, nobody their own ancestor, no marriage between siblings), and records which
options are true in each tree. An option is the answer only if it holds in every consistent tree. "Cannot be
determined" is the answer only if no listed relation holds in every tree while some listed relation holds in some tree
(so the statements really leave it open). A described person who might be one of the named people ("my mother's only
daughter") is tried as each of them. Family puzzles that list every member are closed: no unnamed extras.
"""

# ------------------------------------------------------------------------------------------------ the engine


class _Unknown(Exception):
    def __init__(self, key):
        super().__init__(key)
        self.key = key


class _World:
    """Read access to a (partial) assignment; reading an unassigned variable raises _Unknown."""

    def __init__(self, a):
        self.a = a

    def _get(self, key):
        if key not in self.a:
            raise _Unknown(key)
        return self.a[key]

    def g(self, p):
        return self._get(("g", p))

    def pc(self, p):
        return self._get(("pc", p))

    def sp(self, p):
        return self._get(("sp", p))


def _male(w, a):
    return w.g(a) == "M"


def _female(w, a):
    return w.g(a) == "F"


def _parents(w, a):
    v = w.pc(a)
    if v is None or v[0] == "u":
        return []
    return [x for x in v if x is not None]


def _father(w, a):
    v = w.pc(a)
    return None if v is None or v[0] == "u" else v[0]


def _mother(w, a):
    v = w.pc(a)
    return None if v is None or v[0] == "u" else v[1]


def _sibling(w, a, b):
    if a == b:
        return False
    v = w.pc(a)
    return v is not None and v == w.pc(b)


def _child(w, a, b):
    """a is a child of b."""
    return b in _parents(w, a)


def _grandparent(w, a, b):
    """a is a grandparent of b."""
    return any(_child(w, p, a) for p in _parents(w, b))


def _uncle_aunt(w, a, b):
    """a is a sibling of a parent of b, or married to one."""
    for p in _parents(w, b):
        if _sibling(w, a, p):
            return True
        s = w.sp(a)
        if s is not None and _sibling(w, s, p):
            return True
    return False


def _cousin(w, a, b):
    return any(_sibling(w, x, y) for x in _parents(w, a) for y in _parents(w, b))


def _parent_in_law(w, a, b):
    s = w.sp(b)
    return s is not None and _child(w, s, a)


def _child_in_law(w, a, b):
    s = w.sp(a)
    return s is not None and _child(w, s, b)


def _sibling_in_law(w, a, b):
    s = w.sp(b)
    if s is not None and s != a and _sibling(w, a, s):
        return True
    t = w.sp(a)
    return t is not None and t != b and _sibling(w, t, b)


def _great_gp(w, a, b):
    return any(_grandparent(w, a, p) for p in _parents(w, b))


def _gendered(sex, fn):
    test = _male if sex == "M" else _female
    return lambda w, a, b: test(w, a) and fn(w, a, b)


REL = {
    "father": _gendered("M", lambda w, a, b: _child(w, b, a)),
    "mother": _gendered("F", lambda w, a, b: _child(w, b, a)),
    "parent": lambda w, a, b: _child(w, b, a),
    "son": _gendered("M", _child),
    "daughter": _gendered("F", _child),
    "child": _child,
    "brother": _gendered("M", _sibling),
    "sister": _gendered("F", _sibling),
    "sibling": _sibling,
    "husband": _gendered("M", lambda w, a, b: w.sp(a) == b),
    "wife": _gendered("F", lambda w, a, b: w.sp(a) == b),
    "spouse": lambda w, a, b: w.sp(a) == b,
    "grandfather": _gendered("M", _grandparent),
    "grandmother": _gendered("F", _grandparent),
    "grandparent": _grandparent,
    "grandson": _gendered("M", lambda w, a, b: _grandparent(w, b, a)),
    "granddaughter": _gendered("F", lambda w, a, b: _grandparent(w, b, a)),
    "grandchild": lambda w, a, b: _grandparent(w, b, a),
    "great-grandfather": _gendered("M", _great_gp),
    "great-grandmother": _gendered("F", _great_gp),
    "great-grandson": _gendered("M", lambda w, a, b: _great_gp(w, b, a)),
    "great-granddaughter": _gendered("F", lambda w, a, b: _great_gp(w, b, a)),
    "uncle": _gendered("M", _uncle_aunt),
    "aunt": _gendered("F", _uncle_aunt),
    "nephew": _gendered("M", lambda w, a, b: _uncle_aunt(w, b, a)),
    "niece": _gendered("F", lambda w, a, b: _uncle_aunt(w, b, a)),
    "cousin": _cousin,
    "father-in-law": _gendered("M", _parent_in_law),
    "mother-in-law": _gendered("F", _parent_in_law),
    "son-in-law": _gendered("M", _child_in_law),
    "daughter-in-law": _gendered("F", _child_in_law),
    "brother-in-law": _gendered("M", _sibling_in_law),
    "sister-in-law": _gendered("F", _sibling_in_law),
    "maternal uncle": _gendered("M", lambda w, a, b: _mother(w, b) is not None and _sibling(w, a, _mother(w, b))),
    "paternal uncle": _gendered("M", lambda w, a, b: _father(w, b) is not None and _sibling(w, a, _father(w, b))),
    "maternal aunt": _gendered("F", lambda w, a, b: _mother(w, b) is not None and _sibling(w, a, _mother(w, b))),
    "paternal aunt": _gendered("F", lambda w, a, b: _father(w, b) is not None and _sibling(w, a, _father(w, b))),
    "maternal grandfather": _gendered("M", lambda w, a, b: _mother(w, b) is not None and _child(w, _mother(w, b), a)),
    "maternal grandmother": _gendered("F", lambda w, a, b: _mother(w, b) is not None and _child(w, _mother(w, b), a)),
    "paternal grandfather": _gendered("M", lambda w, a, b: _father(w, b) is not None and _child(w, _father(w, b), a)),
    "paternal grandmother": _gendered("F", lambda w, a, b: _father(w, b) is not None and _child(w, _father(w, b), a)),
    "self": lambda w, a, b: a == b,
}
# option texts that name the same relation
ALIAS = {
    "mother's brother": "maternal uncle",
    "father's brother": "paternal uncle",
    "father's sister": "paternal aunt",
    "mother's sister": "maternal aunt",
    "his son": "son",
    "his nephew": "nephew",
    "his father": "father",
    "his brother": "brother",
    "his own": "self",
    "her own": "self",
}
CBD = {"cannot be determined", "data inadequate", "none of these"}


def _fact(f, everyone=(), extras=()):
    """A fact (tuple) -> a test w -> bool."""
    if callable(f):
        return f
    kind = f[0]
    if kind == "male":
        return lambda w: _male(w, f[1])
    if kind == "female":
        return lambda w: _female(w, f[1])
    if kind == "not":
        inner = _fact(f[1], everyone, extras)
        return lambda w: not inner(w)
    if kind == "or":
        parts = [_fact(x, everyone, extras) for x in f[1:]]
        return lambda w: any(p(w) for p in parts)
    if kind == "and":
        parts = [_fact(x, everyone, extras) for x in f[1:]]
        return lambda w: all(p(w) for p in parts)
    if kind == "same":
        return lambda w: f[1] == f[2]
    if kind in ("only", "none"):
        # ("only", kind, a, b): a (or each of a tuple of people) is a <kind> of b and nobody else in the tree is;
        # ("none", kind, b): nobody in the tree is a <kind> of b
        rel = REL[f[1]]
        if kind == "only":
            allowed = f[2] if isinstance(f[2], tuple) else (f[2],)
            b = f[3]
        else:
            allowed, b = (), f[2]

        def only(w):
            if not all(rel(w, a, b) for a in allowed):
                return False
            used = _used(w.a, extras)
            # an unnamed extra nobody has placed yet has no family in the tree, so it cannot be another one
            return not any(rel(w, q, b) for q in everyone if q not in allowed and q != b and (q not in extras or q in used))

        return only
    rel = REL[kind]
    return lambda w: rel(w, f[1], f[2])


def _set(a, key, val):
    if key in a:
        return a[key] == val
    a[key] = val
    if key[0] == "sp" and val is not None:
        return _set(a, ("sp", val), key[1])
    if key[0] == "pc" and val is not None and val[0] != "u":
        h, wf = val
        if h is not None and not (_set(a, ("g", h), "M") and _set(a, ("sp", h), wf)):
            return False
        if wf is not None and not (_set(a, ("g", wf), "F") and _set(a, ("sp", wf), h)):
            return False
    return True


def _structure_ok(a, people):
    """Genders of spouses, no sibling marriages, generations consistent (no cycles, spouses level)."""
    for p in people:
        s = a.get(("sp", p))
        if s is not None and s != "?":
            if ("g", p) in a and ("g", s) in a and a[("g", p)] == a[("g", s)]:
                return False
            vp, vs = a.get(("pc", p), "?"), a.get(("pc", s), "?")
            if vp not in ("?", None) and vp == vs:
                return False
    parent = {}

    def find(x):
        off = 0
        while parent.get(x, (x, 0))[0] != x:
            nxt, d = parent[x]
            off += d
            x = nxt
        return x, off

    def join(x, y, d):  # gen(y) = gen(x) + d
        rx, ox = find(x)
        ry, oy = find(y)
        if rx == ry:
            return oy - ox == d
        parent[ry] = (rx, ox + d - oy)
        return True

    for p in people:
        s = a.get(("sp", p))
        if s is not None and not join(p, s, 0):
            return False
        v = a.get(("pc", p))
        if v is None:
            continue
        if v[0] == "u":
            if not join(("tok", v[1]), p, 1):
                return False
            continue
        for x in v:
            if x is not None and not join(x, p, 1):
                return False
    return True


def _used(a, extras):
    seen = set()
    for (kind, p), v in a.items():
        seen.add(p)
        if kind == "sp" and v is not None:
            seen.add(v)
        if kind == "pc" and v is not None and v[0] != "u":
            seen.update(x for x in v if x is not None)
    return seen


def _domain(a, key, people, extras):
    kind, p = key
    if kind == "g":
        return ["M", "F"]
    used = _used(a, extras)
    allowed = [x for x in people if x not in extras]
    for x in extras:  # unnamed extras are alike: bring in the next one only after the previous is in use
        allowed.append(x)
        if x not in used:
            break
    others = [x for x in allowed if x != p]
    if kind == "sp":
        return [None] + others
    toks = sorted({v[1] for (k, _), v in a.items() if k == "pc" and v is not None and v[0] == "u"})
    nxt = (max(toks) + 1) if toks else 0
    out = [None] + [("u", t) for t in toks] + [("u", nxt)]
    for h in [None] + others:
        for wf in [None] + others:
            if h != wf and not (h is None and wf is None):
                out.append((h, wf))
    return out


def _complete(a, people):
    b = dict(a)
    for p in people:
        b.setdefault(("sp", p), None)
        b.setdefault(("pc", p), None)
    for p in people:
        if ("g", p) not in b:
            s = b[("sp", p)]
            b[("g", p)] = ("F" if b.get(("g", s)) == "M" else "M") if s is not None else "M"
    return b if _structure_ok(b, people) else None


def trees(facts, opts, people, extras=2, limit=400000):
    """Every consistent family tree (up to irrelevant details): a list of tuples, one bool per option test."""
    ex = [f"_x{k}" for k in range(extras)]
    everyone = list(people) + ex
    tests = [_fact(f, everyone, ex) for f in facts]
    otests = [(_fact(o, everyone, ex) if o is not None else (lambda w: False)) for o in opts]
    leaves, count = [], [0]

    def search(a):
        count[0] += 1
        if count[0] > limit:
            raise RuntimeError("search too large")
        if not _structure_ok(a, everyone):
            return
        w = _World(a)
        want = None
        for t in tests + otests:
            try:
                v = t(w)
            except _Unknown as u:
                want = want or u.key
                continue
            if t in tests and not v:
                return
        if want is None:
            if _complete(a, everyone) is not None:
                leaves.append(tuple(t(w) for t in otests))
                return
            want = next(k for p in everyone for k in (("g", p), ("sp", p), ("pc", p)) if k not in a)
        for val in _domain(a, want, everyone, ex):
            b = dict(a)
            if _set(b, want, val):
                search(b)

    search({})
    return leaves


def verdict(leaves, opts, cbd=None):
    """The option indices that hold in every tree; else the 'cannot be determined' option if the trees disagree."""
    if not leaves:
        return set()
    valid = {i for i, o in enumerate(opts) if o is not None and all(lf[i] for lf in leaves)}
    if valid:
        return valid
    # no listed relation is certain, yet at least one is possible in some tree: the statements leave it open
    if cbd is not None and any(any(lf) for lf in leaves):
        return {cbd}
    return set()


def _key(option):
    k = option.strip().lower().rstrip(".")
    return ALIAS.get(k, k)


def _names(f, out):
    if f is None or callable(f):
        return out
    if f[0] in ("not", "or", "and"):
        for x in f[1:]:
            _names(x, out)
    elif f[0] == "only":
        out.update(f[2] if isinstance(f[2], tuple) else (f[2],))
        out.add(f[3])
    elif f[0] == "none":
        out.add(f[2])
    elif f[0] == "same":
        pass
    else:
        out.update(f[1:3])
    return out


def _sub(f, old, new):
    if f is None or callable(f):
        return f
    return tuple(_sub(x, old, new) if isinstance(x, tuple) else (new if x == old else x) for x in f)


BUMP = [0]  # raised by a stability test: more unnamed extras must not change any verdict


def S(facts, ask, alts=None, extras=2, closed=False):
    """A solve function for a question.

    ask: ("rel", x, y[, keys])    options are relation words of x to y (or "Cannot be determined"); keys gives
                                  the relation each option names when the text is not a plain relation word
         ("who", kind, y, map)    options are people; map turns an option's text into a person (optional)
         ("facts", [f, ...])      one fact per option (None for "Cannot be determined")
    alts: {person: [names]} a described person who may turn out to be one of the named people (tries each).
    closed: the question lists the whole family, so there are no unnamed extras."""

    def solve(q):
        opts, cbd = [], None
        for i, o in enumerate(q["options"]):
            if ask[0] == "facts":
                f = ask[1][i]
            elif o.strip().lower() in CBD:
                f = None
            elif ask[0] == "rel":
                k = ask[3][i] if len(ask) > 3 else _key(o)  # ask[3]: the relation each option names
                f = None if k is None else (k, ask[1], ask[2])
            else:
                mp = ask[3] if len(ask) > 3 else {}
                f = (ask[1], mp.get(o, o), ask[2])
            if f is None:
                cbd = i
            opts.append(f)
        leaves = []
        choices = [[]]
        for var, names in (alts or {}).items():
            choices = [c + [(var, n)] for c in choices for n in names]
        for c in choices:
            fs, os_ = list(facts), list(opts)
            for var, n in c:
                fs = [_sub(f, var, n) for f in fs]
                os_ = [_sub(f, var, n) for f in os_]
            people = set()
            for f in fs + os_:
                _names(f, people)
            leaves += trees(fs, os_, sorted(people), 0 if closed else extras + BUMP[0])
        return verdict(leaves, opts, cbd)

    return solve


def decode(expr, codes):
    """'P + Q * R' with codes {'+': 'brother', ...} -> facts [('brother','P','Q'), ('father','Q','R')]."""
    tok = expr.split()
    facts = []
    for k in range(1, len(tok), 2):
        rel = codes[tok[k]]
        if isinstance(rel, tuple):  # (relation, gender of the left person)
            facts.append((rel[0], tok[k - 1], tok[k + 1]))
            facts.append((rel[1], tok[k - 1]))
        else:
            facts.append((rel, tok[k - 1], tok[k + 1]))
    return facts


def expr_people(expr):
    return expr.split()[0::2]


def which_expr_solver(codes, target, extra_facts=(), extras=2):
    """Options are coded expressions; the answer is the one whose every tree makes `target` true."""

    def solve(q):
        good = set()
        for i, o in enumerate(q["options"]):
            facts = decode(o, codes) + list(extra_facts)
            people = set()
            for f in facts + [target]:
                _names(f, people)
            lv = trees(facts, [target], sorted(people), extras + BUMP[0])
            if lv and all(lf[0] for lf in lv):
                good.add(i)
        return good

    return solve


def C(codes, expr, x, y, extra_facts=(), extras=2):
    """'How is x related to y?' for a coded expression."""
    return S(decode(expr, codes) + list(extra_facts), ("rel", x, y), extras=extras)


# ------------------------------------------------------------------------------------------------ the questions

QUESTIONS = []
_count = {"easy": 0, "medium": 0, "hard": 0}
_plan = {"easy": 40, "medium": 40, "hard": 20}
E, M, H = "easy", "medium", "hard"


def Q(level, text, options, solve, hints, solution, shortcut, wrong, sim=None, seconds=None, mistake=1):
    """options[0] is right; wrong = [why option 1, why option 2, why option 3]."""
    _count[level] += 1
    n = _count[level]
    p = level[0]
    src = {"options": list(options)}

    def bound(fn=solve):  # indices refer to the options as written here; --balance remaps them itself
        return fn(src)

    if sim is None:
        last = _plan[level]
        sim = [f"{p}{n - 1 if n > 1 else n + 2}", f"{p}{n + 1 if n < last else n - 2}"]
    q = {
        "level": level,
        "text": text,
        "options": options,
        "answer": 0,
        "solve": lambda: bound(),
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


def m(*names):
    return [("male", n) for n in names]


def f(*names):
    return [("female", n) for n in names]


# ---------------------------------------------------------------------------------------------------------- easy

Q(E, "Ravi is the brother of Meena. Meena is the mother of Kiran. How is Ravi related to Kiran?",
  ["Uncle", "Father", "Brother", "Cousin"],
  S([("brother", "Ravi", "Meena"), ("mother", "Meena", "Kiran")], ("rel", "Ravi", "Kiran")),
  ["Start from Kiran and go one step up.", "Meena is Kiran's mother.", "Ravi is the brother of Kiran's mother."],
  "Meena is Kiran's mother.\nRavi is Meena's brother, so Ravi is the brother of Kiran's mother: Kiran's (maternal) uncle.",
  "Mother's brother = uncle (mama).",
  ["Read 'brother of the mother' as 'husband of the mother'.",
   "Put Ravi in Kiran's generation instead of one generation up.",
   "Took 'brother of a parent' to be a cousin; the cousin is that brother's child."])

Q(E, "Sunil is the father of Anita. Anita is the sister of Rohan. How is Sunil related to Rohan?",
  ["Father", "Uncle", "Grandfather", "Brother"],
  S([("father", "Sunil", "Anita"), ("sister", "Anita", "Rohan")], ("rel", "Sunil", "Rohan")),
  ["Anita and Rohan are brother and sister.", "Brother and sister share the same parents.", "Anita's father is Rohan's father too."],
  "Anita and Rohan are siblings, so they have the same father.\nSunil is Anita's father, so he is Rohan's father too.",
  "A sibling's father is your own father.",
  ["Thought a sister's father is a different man from one's own father.",
   "Went up two generations instead of one.",
   "Put Sunil in the same generation as Anita and Rohan."])

Q(E, "Lata is married to Prakash. Prakash is the son of Govind. How is Lata related to Govind?",
  ["Daughter-in-law", "Daughter", "Wife", "Sister-in-law"],
  S(m("Prakash") + [("wife", "Lata", "Prakash"), ("son", "Prakash", "Govind")], ("rel", "Lata", "Govind")),
  ["Lata is Prakash's wife.", "Govind is Prakash's father.", "The wife of one's son is one's ..."],
  "Prakash is Govind's son and Lata is Prakash's wife.\nThe wife of Govind's son is Govind's daughter-in-law.",
  "Son's wife = daughter-in-law.",
  ["Dropped the 'in-law': Lata is not Govind's own child.",
   "Mixed up the son with the father.",
   "Sister-in-law is a husband's sister or a brother's wife, a relation in the same generation."])

Q(E, "Pointing to a boy, Sunita said, \"He is the son of my only brother.\" How is the boy related to Sunita?",
  ["Nephew", "Son", "Brother", "Cousin"],
  S(f("Sunita") + [("only", "brother", "Bro", "Sunita"), ("son", "Boy", "Bro")], ("rel", "Boy", "Sunita")),
  ["Who is Sunita's only brother? Call him B.", "The boy is B's son.", "The son of one's brother is one's ..."],
  "Let B be Sunita's brother. The boy is B's son.\nA brother's son is a nephew, so the boy is Sunita's nephew.",
  "Brother's son = nephew; brother's daughter = niece.",
  ["Lost a step: the boy is the brother's son, not Sunita's own son.",
   "Stopped at 'my only brother' and forgot the 'son of'.",
   "A cousin is the child of a parent's sibling, not of one's own sibling."])

Q(E, "Amit's mother is the sister of Deepak. How is Deepak related to Amit?",
  ["Maternal uncle", "Father", "Paternal uncle", "Grandfather"],
  S(m("Deepak", "Amit") + [("mother", "AM", "Amit"), ("sister", "AM", "Deepak")], ("rel", "Deepak", "Amit")),
  ["Find Amit's mother first.", "Deepak is her brother.", "Mother's brother on which side of the family?"],
  "Amit's mother is Deepak's sister, so Deepak is the brother of Amit's mother.\nMother's brother = maternal uncle.",
  "Mother's side = maternal; father's side = paternal.",
  ["Read 'brother of the mother' as 'husband of the mother'.",
   "Paternal means the father's side; Deepak is on the mother's side.",
   "Went one generation too high."])

Q(E, "Kavya is the daughter of Ramesh. Ramesh is the husband of Usha. How is Usha related to Kavya?",
  ["Mother", "Aunt", "Grandmother", "Sister"],
  S([("daughter", "Kavya", "Ramesh"), ("husband", "Ramesh", "Usha")], ("rel", "Usha", "Kavya")),
  ["Ramesh is Kavya's father.", "Usha is Ramesh's wife.", "A father's wife is the child's ..."],
  "Ramesh is Kavya's father and Usha is his wife.\nSo Usha is Kavya's mother.",
  "Father's wife = mother (in these questions, one marriage per person).",
  ["An aunt is a parent's sister or a parent's brother's wife, not the father's own wife.",
   "Went up two generations instead of one.",
   "Put Usha in Kavya's generation."])

Q(E, "Rahul is the son of Mohan's only brother. How is Mohan related to Rahul?",
  ["Uncle", "Father", "Cousin", "Grandfather"],
  S(m("Mohan") + [("only", "brother", "Bro", "Mohan"), ("son", "Rahul", "Bro")], ("rel", "Mohan", "Rahul")),
  ["Mohan's brother is Rahul's father.", "So Mohan is the brother of Rahul's father.", "Father's brother is ..."],
  "Rahul's father is Mohan's brother.\nSo Mohan is the brother of Rahul's father: Rahul's (paternal) uncle.",
  "Father's brother = uncle (chacha or tau).",
  ["Mohan is the brother of the father, not the father himself.",
   "Mixed up Mohan with Mohan's son, who would be Rahul's cousin.",
   "Went one generation too high."])

Q(E, "Neha's father is the only son of Hari. How is Hari related to Neha?",
  ["Grandfather", "Father", "Uncle", "Great-grandfather"],
  S(f("Neha") + m("Hari") + [("father", "NF", "Neha"), ("only", "son", "NF", "Hari")], ("rel", "Hari", "Neha")),
  ["Neha's father is Hari's son.", "So Hari is the father of Neha's father.", "Father's father is ..."],
  "Neha's father is Hari's son, so Hari is the father of Neha's father.\nThat makes Hari Neha's (paternal) grandfather.",
  "Two steps up through fathers = grandfather.",
  ["Stopped one step short: Hari is the father of Neha's father.",
   "Took Hari to be a brother of Neha's father.",
   "Counted one generation too many."])

Q(E, "Introducing a girl, Arun said, \"She is the daughter of my wife's only sister.\" How is the girl related to Arun?",
  ["Niece", "Daughter", "Sister-in-law", "Cousin"],
  S(m("Arun") + f("Girl") + [("wife", "Wife", "Arun"), ("only", "sister", "Sis", "Wife"), ("daughter", "Girl", "Sis")],
    ("rel", "Girl", "Arun")),
  ["Arun's wife's sister is the girl's mother.", "So Arun is married to the sister of the girl's mother.",
   "The husband of one's mother's sister is an uncle; the girl is his ..."],
  "The girl's mother is the sister of Arun's wife.\nSo Arun is the husband of the girl's aunt, which makes him her uncle, and the girl is Arun's niece.",
  "Wife's sister's daughter = niece.",
  ["Missed the step through the wife's sister.",
   "The sister-in-law is the wife's sister herself, not her daughter.",
   "A cousin would be in the girl's own generation on Arun's side; Arun is one generation above her."])

Q(E, "Pooja is the sister of Manoj. Manoj is the husband of Rekha. How is Pooja related to Rekha?",
  ["Sister-in-law", "Sister", "Mother-in-law", "Cousin"],
  S(f("Pooja") + [("sister", "Pooja", "Manoj"), ("husband", "Manoj", "Rekha")], ("rel", "Pooja", "Rekha")),
  ["Rekha is Manoj's wife.", "Pooja is Manoj's sister.", "Husband's sister is ..."],
  "Pooja is the sister of Rekha's husband.\nA husband's sister is a sister-in-law (nanad).",
  "Husband's sister = sister-in-law.",
  ["Dropped the 'in-law': Pooja and Rekha are not born of the same parents.",
   "Mother-in-law is the husband's mother, one generation up.",
   "Cousins are children of siblings; this is a marriage link."])

Q(E, "A is the mother of B. B is the brother of C. C is the daughter of D. How is D related to A?",
  ["Husband", "Brother", "Son", "Father"],
  S([("mother", "A", "B"), ("brother", "B", "C"), ("daughter", "C", "D")], ("rel", "D", "A")),
  ["B and C are siblings, so A is C's mother too.", "D is the other parent of C.", "The other parent of A's child is A's ..."],
  "B and C are siblings, so A (the mother of B) is also C's mother.\nD is a parent of C and is not A, so D is C's father, the husband of A.",
  "Two different parents of the same child are husband and wife.",
  ["Took D to be A's sibling instead of the other parent.",
   "Put D in the children's generation.",
   "Put D one generation above A."])

Q(E, "Vinod is the father of Sneha and Kunal. Kunal is married to Tara. How is Vinod related to Tara?",
  ["Father-in-law", "Father", "Brother-in-law", "Uncle"],
  S(m("Kunal") + [("father", "Vinod", "Sneha"), ("father", "Vinod", "Kunal"), ("husband", "Kunal", "Tara")],
    ("rel", "Vinod", "Tara")),
  ["Tara is Kunal's wife.", "Vinod is Kunal's father.", "Husband's father is ..."],
  "Vinod is Kunal's father and Tara is Kunal's wife.\nA husband's father is a father-in-law.",
  "Husband's father = father-in-law.",
  ["Dropped the 'in-law': Vinod is Tara's husband's father, not her own.",
   "A brother-in-law is in Tara's generation (her husband's brother).",
   "An uncle is a parent's brother; Vinod is linked through Tara's marriage."])

Q(E, "Pointing to a photograph, Ajay said, \"This man is the only son of my father's father.\" Who is in the photograph?",
  ["Ajay's father", "Ajay's uncle", "Ajay's brother", "Ajay's grandfather"],
  S(m("Ajay") + [("father", "AF", "Ajay"), ("father", "GF", "AF"), ("only", "son", "Photo", "GF")],
    ("rel", "Photo", "Ajay", ["father", "uncle", "brother", "grandfather"]), alts={"Photo": ["AF", "Photo"]}),
  ["Ajay's father's father is Ajay's grandfather.", "Ajay's father is one son of that grandfather.",
   "If the grandfather has only one son, who must it be?"],
  "Ajay's father is a son of Ajay's father's father.\nThat man has only one son, so the son is Ajay's father himself.",
  "The only son of my father's father = my father.",
  ["An uncle would be another son; the grandfather has only one.",
   "Ajay's brother is a grandson of that man, not his son.",
   "Stopped at 'my father's father'."])

Q(E, "Seema is the daughter-in-law of Kamla. Kamla has only one child, her son Vijay. How is Vijay related to Seema?",
  ["Husband", "Brother-in-law", "Father-in-law", "Brother"],
  S(f("Seema", "Kamla") + [("daughter-in-law", "Seema", "Kamla"), ("only", "child", "Vijay", "Kamla"), ("son", "Vijay", "Kamla")],
    ("rel", "Vijay", "Seema")),
  ["A daughter-in-law is the wife of one's child.", "Kamla has just one child.", "So Seema must be married to that child."],
  "Seema is Kamla's daughter-in-law, so Seema is married to a child of Kamla.\nKamla's only child is Vijay, so Vijay is Seema's husband.",
  "Daughter-in-law of a person with one son = that son's wife.",
  ["A brother-in-law would need a second child of Kamla; she has only one.",
   "Kamla's husband would be the father-in-law; Vijay is her son.",
   "Seema is not born of Kamla, so Vijay is not her brother."])

Q(E, "Gopal is the paternal grandfather of Tanya. Suresh is Tanya's father. How is Suresh related to Gopal?",
  ["Son", "Son-in-law", "Brother", "Nephew"],
  S(m("Gopal") + [("paternal grandfather", "Gopal", "Tanya"), ("father", "Suresh", "Tanya")], ("rel", "Suresh", "Gopal")),
  ["Paternal means on the father's side.", "A paternal grandfather is the father's father.", "So Gopal is Suresh's father."],
  "Gopal is Tanya's paternal grandfather, that is, the father of Tanya's father.\nTanya's father is Suresh, so Suresh is Gopal's son.",
  "Paternal grandfather = father's father.",
  ["Son-in-law would fit a maternal grandfather; this one is paternal.",
   "Put Suresh in Gopal's generation.",
   "A nephew is a sibling's son; Suresh is Gopal's own son."])

Q(E, "In a code, P + Q means P is the father of Q, P - Q means P is the sister of Q, and P × Q means P is the mother of Q. "
     "If A - B + C, how is A related to C?",
  ["Aunt", "Mother", "Sister", "Grandmother"],
  C({"+": "father", "-": "sister", "×": "mother"}, "A - B + C", "A", "C"),
  ["Decode one sign at a time.", "A - B: A is B's sister. B + C: B is C's father.", "The sister of one's father is ..."],
  "A - B: A is the sister of B.\nB + C: B is the father of C.\nSo A is the sister of C's father: C's aunt (bua).",
  "Father's sister = aunt.",
  ["Read the first sign as 'mother' instead of 'sister'.",
   "Kept A in C's generation.",
   "Went up two generations."])

Q(E, "In a code, X $ Y means X is the husband of Y and X # Y means X is the son of Y. If L # M $ N, how is L related to N?",
  ["Son", "Husband", "Brother", "Nephew"],
  C({"$": "husband", "#": "son"}, "L # M $ N", "L", "N"),
  ["L # M: L is M's son.", "M $ N: M is N's husband.", "The son of a woman's husband is her ..."],
  "L # M: L is the son of M.\nM $ N: M is the husband of N, so N is M's wife.\nL is the son of M and his wife N: L is N's son.",
  "Son of the husband = son of the wife (one marriage each).",
  ["Carried the 'husband' sign over to L.",
   "Put L in N's generation.",
   "A nephew is a sibling's son; M and N are husband and wife."])

Q(E, "Ritu is the only daughter of Mr. and Mrs. Iyer. Karthik is Ritu's husband. How is Mr. Iyer related to Karthik?",
  ["Father-in-law", "Father", "Brother-in-law", "Uncle"],
  S(m("MrIyer", "Karthik") + f("MrsIyer") + [("only", "daughter", "Ritu", "MrIyer"), ("daughter", "Ritu", "MrsIyer"),
                                             ("husband", "Karthik", "Ritu")], ("rel", "MrIyer", "Karthik")),
  ["Mr. Iyer is Ritu's father.", "Karthik is Ritu's husband.", "A wife's father is ..."],
  "Mr. Iyer is Ritu's father and Karthik is married to Ritu.\nA wife's father is a father-in-law.",
  "Wife's father = father-in-law (sasur).",
  ["Dropped the 'in-law': Karthik is not Mr. Iyer's son.",
   "A brother-in-law is in Karthik's generation.",
   "An uncle is a parent's brother."])

Q(E, "Deepa's brother Vikas has a son named Tushar. How is Deepa related to Tushar?",
  ["Aunt", "Mother", "Sister", "Grandmother"],
  S(f("Deepa") + [("brother", "Vikas", "Deepa"), ("son", "Tushar", "Vikas")], ("rel", "Deepa", "Tushar")),
  ["Vikas is Tushar's father.", "Deepa is Vikas's sister.", "Father's sister is ..."],
  "Tushar's father is Vikas, and Deepa is Vikas's sister.\nSo Deepa is Tushar's father's sister: his aunt (bua).",
  "Father's sister = aunt.",
  ["Took the brother's son to be Deepa's own son.",
   "Kept Deepa in Tushar's generation.",
   "Went up two generations."])

Q(E, "Bhavna is the mother of Sameer. Sameer's sister is Ira, and Ira's son is Dev. How is Bhavna related to Dev?",
  ["Grandmother", "Mother", "Aunt", "Great-grandmother"],
  S(f("Bhavna", "Ira") + [("mother", "Bhavna", "Sameer"), ("sister", "Ira", "Sameer"), ("son", "Dev", "Ira")],
    ("rel", "Bhavna", "Dev")),
  ["Sameer and Ira have the same mother.", "So Bhavna is Ira's mother.", "Mother's mother is ..."],
  "Sameer and Ira are siblings, so Bhavna is Ira's mother too.\nIra is Dev's mother, so Bhavna is Dev's (maternal) grandmother.",
  "Mother's mother = grandmother (nani).",
  ["Stopped one step short.",
   "Treated Bhavna as a sister of Dev's parent.",
   "Counted three generations instead of two."])

Q(E, "Pointing to a man, Leela said, \"His wife is my mother's only daughter.\" How is the man related to Leela?",
  ["Husband", "Brother-in-law", "Father", "Brother"],
  S(f("Leela") + m("Man") + [("mother", "LM", "Leela"), ("only", "daughter", "D", "LM"), ("wife", "D", "Man")],
    ("rel", "Man", "Leela"), alts={"D": ["Leela", "D"]}),
  ["Leela is herself a daughter of her mother.", "If her mother has only one daughter, that daughter is Leela.",
   "So the man's wife is Leela."],
  "Leela is a daughter of her mother, and her mother has only one daughter, so that daughter is Leela.\nThe man's wife is Leela: he is Leela's husband.",
  "A woman speaking of 'my mother's only daughter' means herself.",
  ["Imagined a second daughter (a sister) married to the man.",
   "Took 'mother's' to point at Leela's father.",
   "The man's wife is Leela, so he cannot be her brother."])

Q(E, "Harish and Girish are brothers. Girish's daughter is Anu. How is Anu related to Harish?",
  ["Niece", "Daughter", "Cousin", "Sister"],
  S(m("Girish") + [("brother", "Harish", "Girish"), ("daughter", "Anu", "Girish")], ("rel", "Anu", "Harish")),
  ["Anu's father is Girish.", "Harish is Girish's brother.", "A brother's daughter is a ..."],
  "Girish is Anu's father and Harish is Girish's brother, so Harish is Anu's uncle.\nAnu is Harish's niece.",
  "Brother's daughter = niece.",
  ["Took Anu to be Harish's own daughter.",
   "Anu would be a cousin of Harish's children, not of Harish.",
   "Put Anu in Harish's generation."])

Q(E, "Mahesh is the father of Ankit. Ankit's wife is Simran, and Simran's son is Yash. How is Mahesh related to Yash?",
  ["Grandfather", "Father", "Uncle", "Great-grandfather"],
  S(m("Ankit") + [("father", "Mahesh", "Ankit"), ("wife", "Simran", "Ankit"), ("son", "Yash", "Simran")],
    ("rel", "Mahesh", "Yash")),
  ["Simran is Ankit's wife, so her son is Ankit's son.", "Mahesh is Ankit's father.", "Father's father is ..."],
  "Yash is the son of Simran and her husband Ankit.\nMahesh is Ankit's father, so Mahesh is Yash's (paternal) grandfather.",
  "Two generations up through fathers = grandfather.",
  ["Stopped one generation short.",
   "Took Mahesh to be a brother of Ankit.",
   "Counted three generations."])

Q(E, "Prerna has a brother Aakash. Aakash's father is Dinesh, and Dinesh's wife is Shalini. How is Shalini related to Prerna?",
  ["Mother", "Aunt", "Grandmother", "Sister"],
  S(f("Prerna") + [("brother", "Aakash", "Prerna"), ("father", "Dinesh", "Aakash"), ("wife", "Shalini", "Dinesh")],
    ("rel", "Shalini", "Prerna")),
  ["Prerna and Aakash have the same parents.", "Dinesh is their father.", "The father's wife is the ..."],
  "Aakash is Prerna's brother, so Dinesh is Prerna's father too.\nShalini is Dinesh's wife, so she is Prerna's mother.",
  "Father's wife = mother.",
  ["An aunt is a parent's sister, not the father's wife.",
   "Went up two generations.",
   "Kept Shalini in Prerna's generation."])

Q(E, "M is the son of N. N is the sister of O. O is the father of P. How is M related to P?",
  ["Cousin", "Brother", "Nephew", "Uncle"],
  S([("son", "M", "N"), ("sister", "N", "O"), ("father", "O", "P")], ("rel", "M", "P")),
  ["M's mother is N.", "P's father is O.", "N and O are siblings, so their children are ..."],
  "N is M's mother and O is P's father.\nN and O are sister and brother, so their children M and P are cousins.",
  "Children of two siblings are cousins.",
  ["Took M and P as children of the same parents.",
   "M is the nephew of O, not of P.",
   "Put M one generation above P."])

Q(E, "Pointing to a girl in a photograph, Sanjay said, \"Her father is the only son of my mother.\" How is the girl related to Sanjay?",
  ["Daughter", "Niece", "Sister", "Cousin"],
  S(m("Sanjay") + f("Girl") + [("mother", "SM", "Sanjay"), ("only", "son", "S", "SM"), ("father", "S", "Girl")],
    ("rel", "Girl", "Sanjay"), alts={"S": ["Sanjay", "S"]}),
  ["Sanjay is a son of his mother.", "She has only one son.", "So the girl's father is Sanjay himself."],
  "Sanjay is his mother's son, and she has only one son, so that son is Sanjay.\nThe girl's father is Sanjay: she is his daughter.",
  "A man saying 'my mother's only son' means himself.",
  ["Imagined a brother of Sanjay; his mother has only one son.",
   "Treated the girl as Sanjay's sibling.",
   "A cousin would be a child of a parent's sibling."])

Q(E, "Ishaan's father has only one brother, Pranav. Pranav's wife is Chitra. How is Chitra related to Ishaan?",
  ["Aunt", "Mother", "Sister-in-law", "Cousin"],
  S(m("Ishaan") + [("father", "IF", "Ishaan"), ("only", "brother", "Pranav", "IF"), ("wife", "Chitra", "Pranav")],
    ("rel", "Chitra", "Ishaan")),
  ["Pranav is Ishaan's uncle.", "Chitra is Pranav's wife.", "The wife of an uncle is ..."],
  "Pranav is the brother of Ishaan's father, so he is Ishaan's uncle.\nHis wife Chitra is Ishaan's aunt (chachi).",
  "Uncle's wife = aunt.",
  ["Mixed up the father with his brother.",
   "Chitra is the sister-in-law of Ishaan's father, not of Ishaan.",
   "Cousins are the children of Pranav and Chitra."])

Q(E, "In a code, X @ Y means X is the brother of Y, and X % Y means X is the daughter of Y. If P % Q @ R, how is P related to R?",
  ["Niece", "Daughter", "Sister", "Cousin"],
  C({"@": "brother", "%": "daughter"}, "P % Q @ R", "P", "R"),
  ["P % Q: P is Q's daughter.", "Q @ R: Q is R's brother.", "A brother's daughter is a ..."],
  "P % Q: P is the daughter of Q.\nQ @ R: Q is the brother of R.\nSo P is the daughter of R's brother: R's niece.",
  "Brother's daughter = niece.",
  ["Stopped at the first sign.",
   "Put P in R's generation.",
   "Cousins share grandparents but come from different parents in the same generation."])

Q(E, "Rohit is married to Nisha. Nisha's brother is Anand. How is Rohit related to Anand?",
  ["Brother-in-law", "Brother", "Cousin", "Uncle"],
  S(m("Rohit") + [("husband", "Rohit", "Nisha"), ("brother", "Anand", "Nisha")], ("rel", "Rohit", "Anand")),
  ["Anand is Nisha's brother.", "Rohit is Nisha's husband.", "A sister's husband is a ..."],
  "Rohit is the husband of Anand's sister.\nA sister's husband is a brother-in-law (jijaji).",
  "Sister's husband = brother-in-law.",
  ["Dropped the 'in-law'.",
   "Cousins are children of siblings, not linked by marriage.",
   "Kept the generations wrong; they are the same generation."])

Q(E, "Uma is the grandmother of Riya. Riya's mother Leena is Uma's only child. How is Leena related to Uma?",
  ["Daughter", "Daughter-in-law", "Sister", "Niece"],
  S(f("Uma") + [("grandmother", "Uma", "Riya"), ("mother", "Leena", "Riya"), ("only", "child", "Leena", "Uma")],
    ("rel", "Leena", "Uma")),
  ["Leena is Uma's only child.", "A woman's child who is female is her ...", "Leena is a woman (she is Riya's mother)."],
  "Leena is Uma's only child, and Leena is a woman, so Leena is Uma's daughter.",
  "Only child + female = daughter.",
  ["Without the 'only child' clue Leena could be a daughter-in-law; the clue settles it.",
   "Put Leena in Uma's generation.",
   "A niece is a sibling's daughter."])

Q(E, "P and Q are siblings. R is the son of Q. How is P related to R?",
  ["Cannot be determined", "Uncle", "Aunt", "Father"],
  S([("sibling", "P", "Q"), ("son", "R", "Q")], ("rel", "P", "R")),
  ["P is a sibling of R's parent.", "A parent's sibling is an uncle or an aunt.", "Is P's gender given anywhere?"],
  "Q is R's parent and P is Q's sibling, so P is R's uncle if P is a man and R's aunt if P is a woman.\nP's gender is not given, so the relation cannot be fixed.",
  "Uncle or aunt depends on gender; if the statements never give it, the answer is open.",
  ["Assumed P is a man.",
   "Assumed P is a woman.",
   "P is a sibling of the parent, not the parent."], mistake=1)

Q(E, "Kamal's mother Gita has only one daughter, Rina. Rina is married to Sunny. How is Gita related to Sunny?",
  ["Mother-in-law", "Mother", "Aunt", "Sister-in-law"],
  S(f("Gita") + m("Kamal") + [("mother", "Gita", "Kamal"), ("only", "daughter", "Rina", "Gita"), ("husband", "Sunny", "Rina")],
    ("rel", "Gita", "Sunny")),
  ["Gita is Rina's mother.", "Sunny is Rina's husband.", "A wife's mother is ..."],
  "Gita is Rina's mother and Sunny is Rina's husband.\nA wife's mother is a mother-in-law (saas).",
  "Wife's mother = mother-in-law.",
  ["Dropped the 'in-law'.",
   "An aunt is a parent's sister.",
   "Sister-in-law is in Sunny's own generation."])

Q(E, "Pointing to a boy, Farah said, \"He is the son of my husband's only sister.\" How is the boy related to Farah?",
  ["Nephew", "Son", "Cousin", "Brother-in-law"],
  S(f("Farah") + m("Boy") + [("husband", "Hub", "Farah"), ("only", "sister", "Sis", "Hub"), ("son", "Boy", "Sis")],
    ("rel", "Boy", "Farah")),
  ["Farah's husband's sister is the boy's mother.", "So Farah's husband is the boy's uncle.", "Farah is then the boy's aunt, and he is her ..."],
  "The boy's mother is the sister of Farah's husband, so the husband is the boy's uncle and Farah is his aunt (mami).\nThe boy is Farah's nephew.",
  "Husband's sister's son = nephew.",
  ["Missed the husband's sister in between.",
   "Cousins are in the same generation; the boy is a generation below Farah.",
   "A brother-in-law is the husband's brother or the sister's husband."])

Q(E, "Tarun's father is Ved. Ved's father is Shyam, and Shyam's wife is Kusum. How is Kusum related to Tarun?",
  ["Grandmother", "Mother", "Aunt", "Great-grandmother"],
  S([("father", "Ved", "Tarun"), ("father", "Shyam", "Ved"), ("wife", "Kusum", "Shyam")], ("rel", "Kusum", "Tarun")),
  ["Shyam is Tarun's grandfather.", "Kusum is Shyam's wife.", "The grandfather's wife is the ..."],
  "Shyam is the father of Tarun's father, so he is Tarun's grandfather.\nHis wife Kusum is Ved's mother and Tarun's (paternal) grandmother (dadi).",
  "Grandfather's wife = grandmother (one marriage each).",
  ["Stopped one generation short.",
   "Treated Kusum as a sister of Ved.",
   "Counted three generations."])

Q(E, "In a code, A & B means A is the wife of B, and A ^ B means A is the father of B. If L & M ^ N, how is L related to N?",
  ["Mother", "Wife", "Sister", "Aunt"],
  C({"&": "wife", "^": "father"}, "L & M ^ N", "L", "N"),
  ["L & M: L is M's wife.", "M ^ N: M is N's father.", "The father's wife is the ..."],
  "L & M: L is the wife of M.\nM ^ N: M is the father of N.\nSo L is the wife of N's father: N's mother.",
  "Father's wife = mother.",
  ["Copied the first sign's meaning as the answer.",
   "Kept L in N's generation.",
   "An aunt is a parent's sister."])

Q(E, "Varun is the son of Kishore. Kishore is the brother of Mala, and Mala is the mother of Tina. How is Varun related to Tina?",
  ["Cousin", "Brother", "Nephew", "Uncle"],
  S(m("Varun") + [("son", "Varun", "Kishore"), ("brother", "Kishore", "Mala"), ("mother", "Mala", "Tina")],
    ("rel", "Varun", "Tina")),
  ["Varun's father is Kishore.", "Tina's mother is Mala.", "Kishore and Mala are siblings."],
  "Kishore (Varun's father) and Mala (Tina's mother) are brother and sister.\nTheir children Varun and Tina are cousins.",
  "Children of two siblings = cousins.",
  ["Took Varun and Tina to share parents.",
   "Varun is Mala's nephew, not Tina's.",
   "Put Varun a generation above Tina."])

Q(E, "Introducing Prakash, Meera said, \"His father is the only son of my father.\" How is Prakash related to Meera?",
  ["Nephew", "Son", "Brother", "Cousin"],
  S(f("Meera") + m("Prakash") + [("father", "MF", "Meera"), ("only", "son", "S", "MF"), ("father", "S", "Prakash")],
    ("rel", "Prakash", "Meera")),
  ["Meera is a woman, so she is not her father's son.", "Her father's only son is her brother.", "Prakash's father is Meera's brother."],
  "Meera is a woman, so her father's only son is her brother.\nThat brother is Prakash's father, so Prakash is Meera's nephew.",
  "A woman's 'father's only son' is her brother.",
  ["Treated Meera like a man speaking of himself.",
   "Prakash's father is Meera's brother, so Prakash is a generation below her.",
   "A cousin would be a child of a parent's sibling."])

Q(E, "Ashok has two children, Ritesh and Komal. Komal's son is Aryan. How is Ritesh related to Aryan?",
  ["Maternal uncle", "Paternal uncle", "Father", "Grandfather"],
  S(m("Ashok", "Ritesh") + f("Komal") + [("child", "Ritesh", "Ashok"), ("child", "Komal", "Ashok"), ("son", "Aryan", "Komal")],
    ("rel", "Ritesh", "Aryan")),
  ["Ritesh and Komal are brother and sister.", "Komal is Aryan's mother.", "Mother's brother is ..."],
  "Ritesh and Komal are both Ashok's children, so they are siblings.\nKomal is Aryan's mother, so Ritesh is the brother of Aryan's mother: his maternal uncle (mama).",
  "Mother's brother = maternal uncle.",
  ["Paternal would mean the father's brother; Ritesh is on the mother's side.",
   "Ritesh is Komal's brother, not her husband.",
   "Ashok is the grandfather, not Ritesh."])

Q(E, "Gauri's mother is the sister of Hemant's mother. How is Gauri related to Hemant?",
  ["Cousin", "Sister", "Niece", "Aunt"],
  S(f("Gauri") + [("mother", "GM", "Gauri"), ("mother", "HM", "Hemant"), ("sister", "GM", "HM")], ("rel", "Gauri", "Hemant")),
  ["The two mothers are sisters.", "Gauri and Hemant are their children.", "Children of two sisters are ..."],
  "Gauri's mother and Hemant's mother are sisters.\nTheir children are cousins (mausi's daughter).",
  "Children of siblings = cousins.",
  ["Took the two mothers to be one person.",
   "A niece is a sibling's daughter; Gauri is the daughter of Hemant's aunt.",
   "Put Gauri a generation above Hemant."])

Q(E, "Om is the son of Ram and Sita. Lakshmi is Ram's mother. How is Om related to Lakshmi?",
  ["Grandson", "Son", "Nephew", "Great-grandson"],
  S(m("Om", "Ram") + f("Sita") + [("son", "Om", "Ram"), ("son", "Om", "Sita"), ("mother", "Lakshmi", "Ram")],
    ("rel", "Om", "Lakshmi")),
  ["Ram is Om's father.", "Lakshmi is Ram's mother.", "A son's son is a ..."],
  "Om is Ram's son and Ram is Lakshmi's son.\nSo Om is Lakshmi's grandson.",
  "Son's son = grandson.",
  ["Stopped one generation short.",
   "A nephew is a sibling's son.",
   "Counted three generations."])

# ---------------------------------------------------------------------------------------------------------- medium

Q(M, "Gopal is a grandfather of Tanya. Suresh is Tanya's father. How is Suresh related to Gopal?",
  ["Cannot be determined", "Son", "Son-in-law", "Nephew"],
  S(m("Gopal") + [("grandfather", "Gopal", "Tanya"), ("father", "Suresh", "Tanya")], ("rel", "Suresh", "Gopal")),
  ["A grandfather can be on the father's side or the mother's side.", "If Gopal is the father's father, Suresh is his son.",
   "If Gopal is the mother's father, Suresh is his son-in-law."],
  "Gopal is either Tanya's father's father or her mother's father; the statements do not say which.\n"
  "Father's side: Suresh is Gopal's son. Mother's side: Suresh is Gopal's son-in-law.\nBoth fit, so the relation cannot be determined.",
  "'Grandfather' without 'paternal' or 'maternal' leaves the side open.",
  ["Assumed the grandfather is on the father's side.",
   "Assumed the grandfather is on the mother's side.",
   "A nephew is a sibling's son; that does not fit either side."], mistake=1)

Q(M, "Pointing to a photograph of a boy, Suresh said, \"He is the son of the only son of my mother.\" How is the boy related to Suresh?",
  ["Son", "Nephew", "Brother", "Cousin"],
  S(m("Suresh", "Boy") + [("mother", "SM", "Suresh"), ("only", "son", "S", "SM"), ("son", "Boy", "S")],
    ("rel", "Boy", "Suresh"), alts={"S": ["Suresh", "S"]}),
  ["Who is the only son of Suresh's mother?", "Suresh is a son of his mother.", "So the boy's father is Suresh."],
  "Suresh is his mother's son, and she has only one son, so 'the only son of my mother' is Suresh.\nThe boy is Suresh's son.",
  "Man + 'my mother's only son' = the man himself.",
  ["Gave Suresh a brother; his mother has only one son.",
   "The boy is the son of that son, a generation below.",
   "A cousin needs two siblings in the parents' generation."])

Q(M, "Pointing to a young man, a woman said, \"His mother is the only daughter of my mother.\" How is the woman related to the young man?",
  ["Mother", "Sister", "Aunt", "Grandmother"],
  S(f("Woman") + m("Man") + [("mother", "WM", "Woman"), ("only", "daughter", "D", "WM"), ("mother", "D", "Man")],
    ("rel", "Woman", "Man"), alts={"D": ["Woman", "D"]}),
  ["The woman is a daughter of her own mother.", "Her mother has just one daughter.", "So the young man's mother is the woman herself."],
  "The speaker is a woman, so she is a daughter of her mother, and her mother has only one daughter.\nThat daughter is the speaker, and she is the young man's mother.",
  "A woman's 'my mother's only daughter' is herself.",
  ["Pictured the woman as a sister of the young man.",
   "Imagined a second daughter of the woman's mother; there is only one.",
   "Went a generation too high."])

Q(M, "A is the father of B. B is the sister of C. C is the husband of D, and E is the son of D. How is A related to E?",
  ["Grandfather", "Father", "Uncle", "Great-grandfather"],
  S([("father", "A", "B"), ("sister", "B", "C"), ("husband", "C", "D"), ("son", "E", "D")], ("rel", "A", "E")),
  ["B and C are siblings, so A is C's father.", "D is C's wife, so E is C's son.", "Father's father is ..."],
  "B and C are siblings, so A is C's father.\nD is C's wife and E is D's son, so E is C's son.\nA is the father of E's father: E's grandfather.",
  "Chain the generations: A, then C, then E.",
  ["Missed the generation of C in between.",
   "Took A as a brother of C instead of his father.",
   "Counted one generation too many."])

Q(M, "Pointing to a lady, Rakesh said, \"She is the daughter of the only child of my grandmother.\" How is the lady related to Rakesh?",
  ["Sister", "Cousin", "Niece", "Mother"],
  S(m("Rakesh") + f("Lady") + [("grandmother", "GM", "Rakesh"), ("only", "child", "C", "GM"), ("daughter", "Lady", "C")],
    ("rel", "Lady", "Rakesh")),
  ["Rakesh's grandmother is the mother of one of Rakesh's parents.", "She has only one child, so that child is Rakesh's parent.",
   "The lady is a daughter of Rakesh's parent."],
  "The grandmother is a parent of one of Rakesh's parents, and she has only one child, so that child is Rakesh's own parent.\n"
  "The lady is a daughter of that parent, so she is Rakesh's sister.",
  "The only child of my grandparent = my parent.",
  ["Took the grandmother's only child to be an uncle or aunt; there is no other child.",
   "The lady is the daughter of Rakesh's parent, so she is in his generation, not below it.",
   "The grandmother's child is the parent; the lady is that parent's daughter."])

Q(M, "X is the brother of Y. Y is the wife of Z. Z is the father of W, a girl. How is X related to W?",
  ["Maternal uncle", "Father", "Paternal uncle", "Brother"],
  S(f("W") + [("brother", "X", "Y"), ("wife", "Y", "Z"), ("father", "Z", "W")], ("rel", "X", "W")),
  ["Z is W's father, and Y is Z's wife.", "So Y is W's mother.", "X is the brother of W's mother."],
  "Y is the wife of W's father Z, so Y is W's mother.\nX is Y's brother, so X is W's maternal uncle.",
  "Mother's brother = maternal uncle.",
  ["X is Y's brother, not her husband.",
   "Paternal means the father's side; X is on the mother's side.",
   "Put X in W's generation."])

Q(M, "A is the sister of B. B is the father of C. C has a sibling D. How is D related to A?",
  ["Cannot be determined", "Nephew", "Niece", "Son"],
  S([("sister", "A", "B"), ("father", "B", "C"), ("sibling", "D", "C")], ("rel", "D", "A")),
  ["D is a child of B too.", "A is B's sister, so A is D's aunt.", "Is D a boy or a girl?"],
  "C and D are siblings, so B is D's father, and A (B's sister) is D's aunt.\nD is A's nephew if a boy and niece if a girl; D's gender is not given.",
  "When the answer word depends on a gender that is never given, it cannot be determined.",
  ["Assumed D is a boy.",
   "Assumed D is a girl.",
   "D is the child of A's brother, not of A."], mistake=1)

Q(M, "Kavita's husband is Raman. Raman's sister is Jyoti, and Jyoti's husband is Anil. How is Anil related to Raman?",
  ["Brother-in-law", "Brother", "Cousin", "Uncle"],
  S(m("Raman") + [("husband", "Raman", "Kavita"), ("sister", "Jyoti", "Raman"), ("husband", "Anil", "Jyoti")],
    ("rel", "Anil", "Raman")),
  ["Ignore Kavita for this question.", "Anil is married to Raman's sister.", "A sister's husband is ..."],
  "Anil is the husband of Raman's sister Jyoti.\nA sister's husband is a brother-in-law.",
  "Sister's husband = brother-in-law.",
  ["Dropped the 'in-law'.",
   "Cousins are children of siblings.",
   "Anil is in Raman's generation."])

Q(M, "Pointing to a girl, Abhishek said, \"She is the daughter of my father's mother's only son.\" How is Abhishek related to the girl?",
  ["Brother", "Cousin", "Uncle", "Father"],
  S(m("Abhishek") + f("Girl") + [("father", "AF", "Abhishek"), ("mother", "FM", "AF"), ("only", "son", "S", "FM"),
                                 ("daughter", "Girl", "S")], ("rel", "Abhishek", "Girl"), alts={"S": ["AF", "S"]}),
  ["Abhishek's father's mother is his grandmother.", "Her only son must be Abhishek's father.", "The girl is a daughter of Abhishek's father."],
  "Abhishek's father is a son of his own mother, and she has only one son, so that son is Abhishek's father.\n"
  "The girl is his father's daughter, so Abhishek is her brother.",
  "My father's mother's only son = my father.",
  ["Gave the grandmother a second son.",
   "Treated the father as the girl's uncle.",
   "Mixed up Abhishek with his father."])

Q(M, "P is the mother of Q. Q is the sister of R. R is the father of S, and T is the wife of R. How is T related to P?",
  ["Daughter-in-law", "Daughter", "Sister-in-law", "Niece"],
  S([("mother", "P", "Q"), ("sister", "Q", "R"), ("father", "R", "S"), ("wife", "T", "R")], ("rel", "T", "P")),
  ["Q and R are siblings, so P is R's mother.", "T is R's wife.", "A son's wife is ..."],
  "P is the mother of Q, and Q and R are siblings, so P is R's mother.\nT is R's wife, so T is P's daughter-in-law.",
  "Son's wife = daughter-in-law.",
  ["Dropped the 'in-law'.",
   "T is the sister-in-law of Q, not of P.",
   "A niece is a sibling's daughter."])

Q(H, "Introducing a man, Priya said, \"He is the son of the only son of my grandmother's husband.\" How is the man related to Priya?",
  ["Cannot be determined", "Brother", "Cousin", "Nephew"],
  S(f("Priya") + m("Man") + [("grandmother", "GM", "Priya"), ("husband", "GF", "GM"), ("only", "son", "S", "GF"),
                             ("son", "Man", "S")], ("rel", "Man", "Priya")),
  ["The grandmother's husband is a grandfather of Priya.", "Is he the father's father or the mother's father?",
   "His only son is Priya's father on one side and her maternal uncle on the other."],
  "Priya's grandmother's husband is her grandfather, but he can be her father's father or her mother's father.\n"
  "Father's side: his only son is Priya's father, so the man is her brother.\n"
  "Mother's side: his only son is Priya's maternal uncle, so the man is her cousin.\nBoth fit: cannot be determined.",
  "Without 'paternal' or 'maternal', a grandparent's side is open.",
  ["Assumed the grandfather is on the father's side.",
   "Assumed the grandfather is on the mother's side.",
   "A nephew is a sibling's son; the man is in Priya's generation."], mistake=1)

Q(M, "In a code, A + B means A is the son of B, A - B means A is the wife of B, A × B means A is the brother of B, and A ÷ B means "
     "A is the mother of B. If P ÷ Q × R - S, how is P related to S?",
  ["Mother-in-law", "Mother", "Grandmother", "Sister-in-law"],
  C({"+": "son", "-": "wife", "×": "brother", "÷": "mother"}, "P ÷ Q × R - S", "P", "S"),
  ["P ÷ Q: P is Q's mother. Q × R: Q is R's brother.", "So P is R's mother too.", "R - S: R is S's wife."],
  "P ÷ Q: P is the mother of Q.\nQ × R: Q is the brother of R, so P is R's mother too.\nR - S: R is the wife of S.\nP is the mother of S's wife: S's mother-in-law.",
  "Wife's mother = mother-in-law.",
  ["Dropped the last link: S is R's husband, not her child.",
   "Counted two generations instead of a marriage link.",
   "Sister-in-law is in S's own generation."])

Q(M, "In a code, M @ N means M is the daughter of N, M # N means M is the father of N, and M $ N means M is the sister of N. "
     "If J @ K # L $ T, how is J related to T?",
  ["Sister", "Daughter", "Cousin", "Niece"],
  C({"@": "daughter", "#": "father", "$": "sister"}, "J @ K # L $ T", "J", "T"),
  ["J @ K: J is K's daughter. K # L: K is L's father.", "So J and L are children of K.", "L $ T: L is T's sister, so T is K's child too."],
  "J @ K: J is the daughter of K.\nK # L: K is the father of L, so J and L are siblings.\nL $ T: L is the sister of T, so T is K's child too.\nJ is T's sister.",
  "All three are children of K, and J is a girl.",
  ["Stopped at J @ K.",
   "Cousins have different parents; all three share K.",
   "A niece is a generation below."])

Q(M, "J is the son of K. K is the husband of L. L is the sister of M. Which of the following is definitely true?",
  ["L is the mother of J", "M is the father of J", "K is the brother of M", "J is the grandson of M"],
  S([("son", "J", "K"), ("husband", "K", "L"), ("sister", "L", "M")],
    ("facts", [("mother", "L", "J"), ("father", "M", "J"), ("brother", "K", "M"), ("grandson", "J", "M")])),
  ["K is J's father and L is K's wife.", "So L is J's mother.", "M is L's sibling, so M is J's uncle or aunt."],
  "K is J's father and L is K's wife, so L is J's mother.\nM is L's sibling: J's uncle or aunt, not a parent or grandparent. K is M's brother-in-law, not brother.",
  "Father's wife = mother; mother's sibling = uncle or aunt.",
  ["Took M, L's sibling, as J's father.",
   "K is married to M's sister, so he is M's brother-in-law.",
   "M is one generation above J, not two."])

Q(M, "Q is the son of P. R is the daughter of P. S is a child of R. How is S related to Q?",
  ["Cannot be determined", "Nephew", "Niece", "Son"],
  S([("son", "Q", "P"), ("daughter", "R", "P"), ("child", "S", "R")], ("rel", "S", "Q")),
  ["Q and R are brother and sister.", "Q is S's maternal uncle.", "Is S a boy or a girl?"],
  "Q and R are both P's children, so Q is S's maternal uncle.\nS is Q's nephew or niece depending on S's gender, which is not given.",
  "Uncle's side is fixed, but nephew or niece needs the child's gender.",
  ["Assumed S is a boy.",
   "Assumed S is a girl.",
   "S is R's child, not Q's."], mistake=1)

Q(M, "Kajal is the only daughter of Rajesh's mother's brother. How is Kajal related to Rajesh?",
  ["Cousin", "Sister", "Niece", "Aunt"],
  S(f("Kajal") + [("mother", "RM", "Rajesh"), ("brother", "MB", "RM"), ("only", "daughter", "Kajal", "MB")],
    ("rel", "Kajal", "Rajesh")),
  ["Rajesh's mother's brother is his maternal uncle.", "Kajal is that uncle's daughter.", "An uncle's daughter is a ..."],
  "Rajesh's mother's brother is his maternal uncle (mama), and Kajal is that uncle's daughter.\nSo Kajal is Rajesh's cousin.",
  "Uncle's child = cousin.",
  ["Lost the uncle in the middle.",
   "A niece is a sibling's daughter.",
   "Put Kajal a generation above Rajesh."])

Q(M, "Arvind said, \"Mr. Bose is the husband of my father's only sister.\" How is Mr. Bose related to Arvind?",
  ["Uncle", "Father-in-law", "Cousin", "Brother-in-law"],
  S(m("Arvind", "Bose") + [("father", "AF", "Arvind"), ("only", "sister", "Sis", "AF"), ("husband", "Bose", "Sis")],
    ("rel", "Bose", "Arvind")),
  ["Arvind's father's sister is his aunt.", "Mr. Bose is her husband.", "An aunt's husband is ..."],
  "Arvind's father's sister is his aunt (bua). Her husband, Mr. Bose, is Arvind's uncle (phupha).",
  "Aunt's husband = uncle.",
  ["A father-in-law is a wife's father.",
   "Cousins are the children of Mr. Bose and the aunt.",
   "Mr. Bose is the brother-in-law of Arvind's father."], mistake=3)

Q(M, "Varsha is Kunal's mother-in-law, and Neelam is Varsha's only child. Kunal and Neelam have a son, Rudra. How is Varsha related to Rudra?",
  ["Grandmother", "Mother", "Aunt", "Great-grandmother"],
  S(f("Varsha") + m("Kunal") + [("mother-in-law", "Varsha", "Kunal"), ("only", "child", "Neelam", "Varsha"),
                                ("son", "Rudra", "Kunal"), ("son", "Rudra", "Neelam")], ("rel", "Varsha", "Rudra")),
  ["Varsha is the mother of Kunal's wife.", "Her only child is Neelam, so Neelam is Kunal's wife.", "Rudra's mother's mother is ..."],
  "Varsha is the mother of Kunal's wife, and her only child is Neelam, so Neelam is Kunal's wife.\nRudra is Neelam's son, so Varsha is his (maternal) grandmother (nani).",
  "Mother's mother = grandmother.",
  ["Stopped one generation short.",
   "An aunt is a parent's sister.",
   "Counted three generations."])

Q(M, "Q is the son of P. P is the wife of R. S is the brother of R, and T is the daughter of S. Who is a cousin of Q?",
  ["T", "S", "R", "P"],
  S([("son", "Q", "P"), ("wife", "P", "R"), ("brother", "S", "R"), ("daughter", "T", "S")], ("who", "cousin", "Q")),
  ["R is Q's father.", "S is R's brother: Q's uncle.", "The uncle's child is a cousin."],
  "P is Q's mother and R, her husband, is Q's father.\nS is R's brother (Q's uncle), so S's daughter T is Q's cousin.",
  "Uncle's daughter = cousin.",
  ["S is Q's uncle, not a cousin.",
   "R is Q's father.",
   "P is Q's mother."])

Q(M, "In a code, P # Q means P is a parent of Q, P @ Q means P is a sibling of Q, and P $ Q means P is the spouse of Q. "
     "If A # B @ C and A is a man, how is A related to C?",
  ["Father", "Uncle", "Grandfather", "Cannot be determined"],
  C({"#": "parent", "@": "sibling", "$": "spouse"}, "A # B @ C", "A", "C", m("A")),
  ["A # B: A is B's parent.", "B @ C: B and C are siblings.", "A sibling's parent is one's own parent; A is a man."],
  "A # B: A is a parent of B.\nB @ C: C is B's sibling, so A is C's parent as well.\nA is a man, so A is C's father.",
  "A sibling's parent is your parent; the gender clue finishes it.",
  ["Took A as the parent's brother.",
   "Counted two generations.",
   "Missed the clue that A is a man."], mistake=3)

Q(M, "In a code, P # Q means P is a parent of Q, P @ Q means P is a sibling of Q, and P $ Q means P is the spouse of Q. "
     "If K # L @ M $ N, how is K related to N?",
  ["Cannot be determined", "Father-in-law", "Mother-in-law", "Grandfather"],
  C({"#": "parent", "@": "sibling", "$": "spouse"}, "K # L @ M $ N", "K", "N"),
  ["K is a parent of L, and so of M too.", "N is M's spouse.", "Is K a man or a woman?"],
  "K # L and L @ M: K is a parent of M.\nM $ N: N is M's spouse, so K is N's parent-in-law.\nK's gender is never given, so father-in-law or mother-in-law cannot be decided.",
  "Neutral codes (parent, sibling, spouse) give no genders unless stated.",
  ["Assumed K is a man.",
   "Assumed K is a woman.",
   "K is one generation above N, not two."], mistake=1)

Q(M, "Pointing to a woman, Nakul said, \"Her granddaughter is the only daughter of my brother.\" How is the woman related to Nakul's brother?",
  ["Cannot be determined", "Mother", "Mother-in-law", "Grandmother"],
  S(m("Nakul") + f("Woman") + [("brother", "B", "Nakul"), ("only", "daughter", "D", "B"), ("granddaughter", "D", "Woman")],
    ("rel", "Woman", "B")),
  ["The brother's daughter has two grandmothers.", "One is the brother's mother.", "The other is the mother of the brother's wife."],
  "The girl is the daughter of Nakul's brother, so her grandmothers are her father's mother and her mother's mother.\n"
  "The woman is either the brother's mother or his wife's mother (his mother-in-law). Both fit, so it cannot be determined.",
  "A child has two grandmothers: the clue does not say which side.",
  ["Took only the father's side.",
   "Took only the mother's side.",
   "The woman is the girl's grandmother, which is one generation above the brother."], mistake=1)

Q(M, "Lalit's wife Parul has a brother, Mukesh. Mukesh's son is Ronak. How is Ronak related to Lalit?",
  ["Nephew", "Son", "Brother-in-law", "Cousin"],
  S(m("Lalit", "Ronak") + [("wife", "Parul", "Lalit"), ("brother", "Mukesh", "Parul"), ("son", "Ronak", "Mukesh")],
    ("rel", "Ronak", "Lalit")),
  ["Mukesh is Lalit's brother-in-law.", "Ronak is Mukesh's son.", "Lalit is the husband of Ronak's aunt."],
  "Ronak's father Mukesh is the brother of Lalit's wife, so Parul is Ronak's aunt (bua) and Lalit, her husband, is his uncle.\nRonak is Lalit's nephew.",
  "Wife's brother's son = nephew.",
  ["Ronak's father is Mukesh, not Lalit.",
   "Mukesh is the brother-in-law; Ronak is his son.",
   "Ronak is a generation below Lalit."])

Q(M, "Neeraj's father's father has only one son, and that son's wife is Kamini. How is Kamini related to Neeraj?",
  ["Mother", "Aunt", "Grandmother", "Sister-in-law"],
  S(m("Neeraj") + [("father", "NF", "Neeraj"), ("father", "GF", "NF"), ("only", "son", "S", "GF"), ("wife", "Kamini", "S")],
    ("rel", "Kamini", "Neeraj"), alts={"S": ["NF", "S"]}),
  ["Neeraj's father is a son of his own father.", "The grandfather has only one son.", "So that son's wife is the wife of Neeraj's father."],
  "Neeraj's father is a son of Neeraj's grandfather, who has only one son; so the son is Neeraj's father.\nKamini is his wife: Neeraj's mother.",
  "The only son of my father's father = my father.",
  ["Gave the grandfather another son.",
   "Took Kamini as the grandfather's wife.",
   "A sister-in-law is a sibling's wife or a spouse's sister."])

Q(M, "In a code, A = B means A is the brother of B, A ! B means A is the daughter of B, and A ? B means A is the husband of B. "
     "If X = Y ! Z ? W, how is X related to W?",
  ["Son", "Brother", "Nephew", "Husband"],
  C({"=": "brother", "!": "daughter", "?": "husband"}, "X = Y ! Z ? W", "X", "W"),
  ["X = Y: X is Y's brother. Y ! Z: Y is Z's daughter.", "So X is Z's son.", "Z ? W: Z is W's husband."],
  "X = Y: X is the brother of Y.\nY ! Z: Y is the daughter of Z, so X is Z's son.\nZ ? W: Z is W's husband, so W is the mother of Z's children: X is W's son.",
  "Son of the husband = son of the wife.",
  ["Copied the first sign.",
   "A nephew is a sibling's son.",
   "Read the last sign as X's relation."])

Q(M, "P is the husband of Q. R is the mother of S. R is the sister of P. How is S related to Q?",
  ["Cannot be determined", "Nephew", "Niece", "Son"],
  S([("husband", "P", "Q"), ("mother", "R", "S"), ("sister", "R", "P")], ("rel", "S", "Q")),
  ["R, S's mother, is P's sister.", "Q is P's wife, so Q is S's aunt.", "Is S a boy or a girl?"],
  "R is S's mother and P's sister, so P is S's uncle and Q (P's wife) is S's aunt.\nS is Q's nephew or niece; S's gender is not given.",
  "The aunt is fixed, the child's gender is not.",
  ["Assumed S is a boy.",
   "Assumed S is a girl.",
   "S is R's child, not Q's."], mistake=1)

Q(M, "Pointing to a man on the stage, Rita said, \"He is the brother of the daughter of the wife of my husband.\" How is the man related to Rita?",
  ["Son", "Brother", "Nephew", "Husband"],
  S(f("Rita") + m("Man") + [("husband", "Hub", "Rita"), ("wife", "Wi", "Hub"), ("daughter", "Dau", "Wi"), ("brother", "Man", "Dau")],
    ("rel", "Man", "Rita"), alts={"Wi": ["Rita", "Wi"]}),
  ["Work from the inside: the wife of Rita's husband.", "That is Rita herself.", "The brother of Rita's daughter is Rita's ..."],
  "The wife of Rita's husband is Rita. Rita's daughter's brother is also Rita's child.\nThe man is Rita's son.",
  "Peel the phrase from the speaker outwards; 'wife of my husband' is the speaker.",
  ["Stopped at 'brother'.",
   "Imagined another wife of the husband.",
   "Stopped at 'my husband'."])

Q(M, "M is the wife of N. O is the son of M. P is the father of N, and Q is the sister of O. Which of the following is definitely true?",
  ["P is the grandfather of Q", "M is the daughter of P", "Q is the niece of N", "O is the nephew of P"],
  S([("wife", "M", "N"), ("son", "O", "M"), ("father", "P", "N"), ("sister", "Q", "O")],
    ("facts", [("grandfather", "P", "Q"), ("daughter", "M", "P"), ("niece", "Q", "N"), ("nephew", "O", "P")])),
  ["O is the son of M and her husband N.", "Q is O's sister, so N is Q's father too.", "P is N's father."],
  "O is the son of M and N, and Q is O's sister, so both are children of N.\nP is N's father, so P is the grandfather of Q (and of O).\nM is P's daughter-in-law; Q is N's daughter; O is P's grandson.",
  "Map it as three generations: P, then N with M, then O and Q.",
  ["M is married to P's son: a daughter-in-law, not a daughter.",
   "Q is N's own daughter.",
   "O is P's grandson, not his nephew."])

Q(M, "A woman introduces a man as the son of the brother of her mother. How is the man related to the woman?",
  ["Cousin", "Nephew", "Brother", "Uncle"],
  S(f("Woman") + m("Man") + [("mother", "WM", "Woman"), ("brother", "MB", "WM"), ("son", "Man", "MB")], ("rel", "Man", "Woman")),
  ["Her mother's brother is her maternal uncle.", "The man is that uncle's son.", "An uncle's son is ..."],
  "The brother of the woman's mother is her maternal uncle, and the man is his son.\nSo the man is her cousin.",
  "Mother's brother's son = cousin.",
  ["A nephew is a sibling's son.",
   "The man has different parents from the woman.",
   "Stopped at 'brother of her mother'."], mistake=3)

Q(M, "Kartik is the brother of Pallavi. Pallavi is the daughter of Mohini. Mohini is the wife of Yogesh, and Yogesh's mother is Sharda. "
     "How is Kartik related to Sharda?",
  ["Grandson", "Son", "Nephew", "Great-grandson"],
  S(m("Kartik") + [("brother", "Kartik", "Pallavi"), ("daughter", "Pallavi", "Mohini"), ("wife", "Mohini", "Yogesh"),
                   ("mother", "Sharda", "Yogesh")], ("rel", "Kartik", "Sharda")),
  ["Kartik's mother is Mohini.", "So his father is Yogesh, Mohini's husband.", "Sharda is Yogesh's mother."],
  "Kartik and Pallavi are Mohini's children, and Yogesh is Mohini's husband, so Yogesh is Kartik's father.\nSharda is Yogesh's mother, so Kartik is her grandson.",
  "Son's son = grandson.",
  ["Stopped one generation short.",
   "A nephew is a sibling's son.",
   "Counted three generations."])

Q(M, "In a code, A × B means A is the sister of B, A + B means A is the son of B, and A - B means A is the father of B. "
     "If D - E × F + G, how is D related to G?",
  ["Husband", "Father", "Brother", "Son"],
  C({"×": "sister", "+": "son", "-": "father"}, "D - E × F + G", "D", "G"),
  ["D - E: D is E's father. E × F: E and F are siblings.", "So D is F's father.", "F + G: G is F's parent, and G is not D."],
  "D - E: D is the father of E.\nE × F: F is E's sibling, so D is F's father.\nF + G: G is a parent of F. G is a different person from D, so G is F's mother, the wife of D.\nD is G's husband.",
  "Two different parents of one child are husband and wife.",
  ["Took G as F's father, but D already is.",
   "Put D and G in the same family line as siblings.",
   "Read the chain backwards."])

Q(M, "Pointing to a girl, Hema said, \"She is the daughter of the only brother of my mother's only daughter.\" How is the girl related to Hema?",
  ["Niece", "Daughter", "Sister", "Cousin"],
  S(f("Hema", "Girl") + [("mother", "HM", "Hema"), ("only", "daughter", "D1", "HM"), ("only", "brother", "B", "D1"),
                         ("daughter", "Girl", "B")], ("rel", "Girl", "Hema"), alts={"D1": ["Hema", "D1"]}),
  ["Hema's mother's only daughter is Hema.", "So 'the only brother' is Hema's brother.", "The girl is that brother's daughter."],
  "Hema is a daughter of her mother, who has only one daughter, so that daughter is Hema.\nHema's only brother is the girl's father, so the girl is Hema's niece.",
  "Reduce the phrase from the inside: 'my mother's only daughter' is the speaker.",
  ["Mixed up Hema with her brother.",
   "Took the girl as the brother herself or a sibling.",
   "A cousin is an uncle's or aunt's child."])

Q(M, "Ajit and Bina are a married couple. Chetan and Divya are their children; Divya is married to Eshan, and Farhan is Eshan's brother. "
     "How is Farhan related to Divya?",
  ["Brother-in-law", "Brother", "Cousin", "Husband"],
  S(f("Divya") + [("husband", "Ajit", "Bina"), ("child", "Chetan", "Ajit"), ("child", "Divya", "Ajit"),
                  ("husband", "Eshan", "Divya"), ("brother", "Farhan", "Eshan")], ("rel", "Farhan", "Divya")),
  ["Eshan is Divya's husband.", "Farhan is Eshan's brother.", "A husband's brother is ..."],
  "Farhan is the brother of Divya's husband Eshan, so he is Divya's brother-in-law (devar or jeth).",
  "Husband's brother = brother-in-law.",
  ["Chetan is Divya's brother; Farhan is not.",
   "Cousins are children of siblings.",
   "Eshan is the husband; Farhan is his brother."])

Q(M, "Raghav is Tanu's maternal uncle, and Sohan is Tanu's father. How is Raghav related to Sohan?",
  ["Brother-in-law", "Brother", "Cousin", "Uncle"],
  S(m("Sohan") + [("maternal uncle", "Raghav", "Tanu"), ("father", "Sohan", "Tanu")], ("rel", "Raghav", "Sohan")),
  ["A maternal uncle is the mother's brother.", "Tanu's mother is Sohan's wife.", "A wife's brother is ..."],
  "Raghav is the brother of Tanu's mother, and Tanu's mother is Sohan's wife.\nSo Raghav is the brother of Sohan's wife: his brother-in-law (saala).",
  "Wife's brother = brother-in-law.",
  ["A paternal uncle would be Sohan's brother; this one is maternal.",
   "Cousins are children of siblings.",
   "Raghav is in Sohan's generation."])

Q(M, "Gajanan has a son Hemant and a daughter Indu. Hemant's son is Jatin, and Indu's daughter is Kalyani. How is Kalyani related to Hemant?",
  ["Niece", "Daughter", "Cousin", "Granddaughter"],
  S(f("Indu", "Kalyani") + m("Hemant") + [("son", "Hemant", "Gajanan"), ("daughter", "Indu", "Gajanan"), ("son", "Jatin", "Hemant"),
                                          ("daughter", "Kalyani", "Indu")], ("rel", "Kalyani", "Hemant")),
  ["Hemant and Indu are siblings.", "Kalyani is Indu's daughter.", "A sister's daughter is ..."],
  "Hemant and Indu are Gajanan's children, so they are siblings.\nKalyani is Indu's daughter, so she is Hemant's niece (bhanji).",
  "Sister's daughter = niece.",
  ["Took Kalyani to be Hemant's own daughter.",
   "Kalyani is Jatin's cousin, not Hemant's.",
   "Gajanan is the grandfather."], mistake=2)

Q(M, "A is the brother of B. C is the sister of A. D is the brother of E, and E is the daughter of B. Who is an uncle of D?",
  ["A", "C", "B", "E"],
  S([("brother", "A", "B"), ("sister", "C", "A"), ("brother", "D", "E"), ("daughter", "E", "B")], ("who", "uncle", "D")),
  ["E is B's daughter, so D is B's child too.", "A and C are B's siblings.", "Which sibling of B is a man?"],
  "D and E are siblings and E is B's daughter, so B is D's parent.\nA and C are B's siblings; A is a man, so A is D's uncle. C is a woman: D's aunt.",
  "Uncle = male sibling of a parent.",
  ["C is a woman: an aunt, not an uncle.",
   "B is D's parent.",
   "E is D's sister."])

Q(M, "Pointing to a photograph, a man said, \"I have no brother or sister, but that man's father is my father's son.\" Whose photograph is it?",
  ["His son", "His nephew", "His own", "His father"],
  S(m("Me", "Photo") + [("father", "MF", "Me"), ("only", "child", "Me", "MF"), ("son", "S", "MF"), ("father", "S", "Photo")],
    ("rel", "Photo", "Me"), alts={"S": ["Me", "S"]}),
  ["The speaker has no siblings.", "So 'my father's son' is the speaker himself.", "The man in the photo has the speaker as his father."],
  "The speaker has no brothers or sisters, so his father's son is the speaker himself.\nThe photographed man's father is the speaker: it is his son.",
  "No siblings + 'my father's son' = me.",
  ["A nephew needs a brother or sister; there is none.",
   "His father's son is the speaker, but the photo shows that person's son.",
   "Read it as 'my father is that man's son'."])

Q(M, "Pointing to Vinay, Asha said, \"His father is the son-in-law of my mother, and I am my mother's only daughter.\" How is Vinay related to Asha?",
  ["Son", "Nephew", "Brother", "Grandson"],
  S(f("Asha") + m("Vinay") + [("mother", "AM", "Asha"), ("only", "daughter", "Asha", "AM"), ("son-in-law", "VF", "AM"),
                              ("father", "VF", "Vinay")], ("rel", "Vinay", "Asha")),
  ["A son-in-law of Asha's mother is married to one of her daughters.", "Asha is the only daughter.", "So Vinay's father is Asha's husband."],
  "The son-in-law of Asha's mother is the husband of her daughter, and Asha is her only daughter, so Vinay's father is Asha's husband.\nVinay is Asha's son.",
  "My mother's son-in-law (with me as the only daughter) = my husband.",
  ["Imagined a sister of Asha; she is the only daughter.",
   "Vinay's father is Asha's husband, so Vinay is a generation below her.",
   "Asha's mother is Vinay's grandmother, not Asha."])

Q(M, "In a code, A * B means A is the daughter of B, A & B means A is the son of B, and A % B means A is the wife of B. "
     "If T * U % V & W, how is W related to T?",
  ["Cannot be determined", "Grandfather", "Grandmother", "Father"],
  C({"*": "daughter", "&": "son", "%": "wife"}, "T * U % V & W", "W", "T"),
  ["T is the daughter of U, and U is V's wife.", "So V is T's father, and V is W's son.", "W is T's grandparent, but is W a man or a woman?"],
  "T * U: T is U's daughter. U % V: U is V's wife, so V is T's father.\nV & W: V is W's son, so W is T's (paternal) grandparent.\nW's gender is not given: grandfather or grandmother cannot be decided.",
  "'A is the son of W' says nothing about W's gender.",
  ["Assumed W is a man.",
   "Assumed W is a woman.",
   "W is the father of V, a generation further up."], mistake=1)

Q(M, "Sapna is the daughter-in-law of Mohan. Mohan has only two children, his sons Ankur and Bhuvan, and Bhuvan is unmarried. "
     "How is Sapna related to Bhuvan?",
  ["Sister-in-law", "Wife", "Sister", "Cousin"],
  S(f("Sapna") + [("daughter-in-law", "Sapna", "Mohan"), ("only", "child", ("Ankur", "Bhuvan"), "Mohan"), ("son", "Ankur", "Mohan"),
                  ("son", "Bhuvan", "Mohan"), lambda w: w.sp("Bhuvan") is None], ("rel", "Sapna", "Bhuvan")),
  ["Sapna is married to one of Mohan's children.", "Bhuvan is unmarried.", "So Sapna is Ankur's wife."],
  "Sapna is married to a child of Mohan: Ankur or Bhuvan. Bhuvan is unmarried, so Sapna is Ankur's wife.\nShe is the wife of Bhuvan's brother: his sister-in-law (bhabhi).",
  "Brother's wife = sister-in-law.",
  ["Bhuvan is unmarried, so Sapna is not his wife.",
   "Sapna is not Mohan's own child.",
   "Cousins are children of siblings."])

Q(M, "Rajat said, \"Ruchi's mother is the only daughter of my mother.\" How is Rajat related to Ruchi?",
  ["Maternal uncle", "Father", "Brother", "Grandfather"],
  S(m("Rajat") + [("mother", "RM", "Rajat"), ("only", "daughter", "D", "RM"), ("mother", "D", "Ruchi")], ("rel", "Rajat", "Ruchi")),
  ["Rajat is a man, so he is not his mother's daughter.", "His mother's only daughter is his sister.", "Ruchi's mother is Rajat's sister."],
  "Rajat's mother's only daughter is Rajat's sister, and she is Ruchi's mother.\nRajat is the brother of Ruchi's mother: her maternal uncle.",
  "Compare: a woman saying this would mean herself; a man means his sister.",
  ["Took Rajat as the husband of the sister.",
   "Ruchi is a generation below Rajat.",
   "Rajat's mother is Ruchi's grandmother, not Rajat."])

# ---------------------------------------------------------------------------------------------------------- hard

_C1 = {"+": "mother", "-": "brother", "×": "wife", "÷": "father"}
Q(H, "In a code, P + Q means P is the mother of Q, P - Q means P is the brother of Q, P × Q means P is the wife of Q, and "
     "P ÷ Q means P is the father of Q. Which expression means that J is the grandmother of N?",
  ["J + K ÷ N", "J ÷ K + N", "J × K ÷ N", "J - K + N"],
  which_expr_solver(_C1, ("grandmother", "J", "N")),
  ["J must be a woman, two generations above N.", "Look for J as the mother of N's parent.", "J + K ÷ N: J is K's mother and K is N's father."],
  "J + K ÷ N: J is the mother of K, and K is the father of N, so J is N's grandmother.\n"
  "J ÷ K + N makes J the grandfather; J × K ÷ N makes J the wife of N's father (the mother); J - K + N makes J the brother of N's mother (an uncle).",
  "Write the target as a path: grandmother = mother of a parent; then find that path in the codes.",
  ["Here J is the father of N's mother: a grandfather, not a grandmother.",
   "Here J is the wife of N's father: the mother.",
   "Here J is the brother of N's mother: a maternal uncle."])

_C2 = {"@": "son", "#": "daughter", "$": "husband", "%": "sister"}
Q(H, "In a code, A @ B means A is the son of B, A # B means A is the daughter of B, A $ B means A is the husband of B, and "
     "A % B means A is the sister of B. Which expression shows that R is the niece of T?",
  ["R # S % T", "R @ S % T", "R # S $ T", "R % S @ T"],
  which_expr_solver(_C2, ("niece", "R", "T")),
  ["A niece is a daughter of one's sibling.", "So R should be a daughter, and her parent a sibling of T.", "Check R # S % T."],
  "R # S % T: R is the daughter of S, and S is the sister of T, so R is T's niece.\n"
  "R @ S % T makes R a son (a nephew). R # S $ T makes R the daughter of T. R % S @ T makes R the sister of T's son, so T's daughter.",
  "Niece = daughter of a sibling: look for 'daughter' then 'sibling'.",
  ["Here R is a son: a nephew.",
   "Here S is T's husband, so R is T's own daughter.",
   "Here R is the sister of T's son: T's daughter."])

Q(H, "In a code, P × Q means P is the brother of Q, P + Q means P is the mother of Q, P ÷ Q means P is the father of Q, and "
     "P - Q means P is the sister of Q. If A + B ÷ C - D × E, how is A related to E?",
  ["Grandmother", "Mother", "Great-grandmother", "Aunt"],
  C({"×": "brother", "+": "mother", "÷": "father", "-": "sister"}, "A + B ÷ C - D × E", "A", "E"),
  ["A + B: A is B's mother. B ÷ C: B is C's father.", "C, D and E are siblings.", "So B is E's father, and A is B's mother."],
  "A + B: A is the mother of B.\nB ÷ C: B is the father of C.\nC - D and D × E: C, D and E are siblings, so B is E's father too.\nA is the mother of E's father: E's grandmother.",
  "Siblings share parents, so the chain C, D, E collapses to one generation.",
  ["Lost the generation of B.",
   "Counted the sibling links as generations.",
   "Took A as a sibling of B."])

Q(H, "In a code, K $ L means K is a child of L, K # L means K is a sibling of L, and K @ L means K is the spouse of L. "
     "If A $ B # C @ D, how is D related to A?",
  ["Cannot be determined", "Uncle", "Aunt", "Father"],
  C({"$": "child", "#": "sibling", "@": "spouse"}, "A $ B # C @ D", "D", "A"),
  ["A is a child of B, and C is B's sibling.", "So C is A's uncle or aunt, and D is married to C.", "Is any gender given?"],
  "A $ B: B is A's parent. B # C: C is a sibling of A's parent.\nC @ D: D is married to C, so D is A's uncle or aunt by marriage.\nNo gender is given for anyone, so uncle or aunt cannot be decided.",
  "With only child, sibling and spouse codes, uncle versus aunt stays open.",
  ["Assumed D is a man.",
   "Assumed D is a woman.",
   "D is married to the sibling of A's parent, not to the parent."], mistake=1)

Q(H, "A family has exactly six members: A, B, C, D, E and F. D is the grandmother of A and the mother of B. C is the wife of B and the mother of F. "
     "F is the granddaughter of D. E is the husband of D. A is a boy. How is A related to F?",
  ["Brother", "Cousin", "Uncle", "Son"],
  S(m("A") + [("grandmother", "D", "A"), ("mother", "D", "B"), ("wife", "C", "B"), ("mother", "C", "F"), ("granddaughter", "F", "D"),
              ("husband", "E", "D")], ("rel", "A", "F"), closed=True),
  ["A's parent must be one of the six and a child of D.", "The only child of D in the family is B.", "So A and F are both children of B and C."],
  "D is A's grandmother, so one of A's parents is D's child. Among the six, D's only child is B (C married into the family; E is D's husband).\n"
  "So A is a child of B and C, like F. A is a boy: F's brother.",
  "In a closed family, each needed parent must be one of the members.",
  ["A cousin would need another child of D in the family.",
   "A is in F's generation.",
   "A is B's son, not F's."])

Q(H, "A family of seven, P, Q, R, S, T, U and V, has three married couples. S is the mother-in-law of both P and Q. T is the brother of U. "
     "P is the wife of T. V is the only child of P. Q is a man, and R is the husband of S. How is Q related to V?",
  ["Uncle", "Father", "Cousin", "Brother-in-law"],
  S(m("Q") + [("mother-in-law", "S", "P"), ("mother-in-law", "S", "Q"), ("brother", "T", "U"), ("wife", "P", "T"),
              ("only", "child", "V", "P"), ("husband", "R", "S")], ("rel", "Q", "V"), closed=True),
  ["P's husband T is S's son, so U is S's child too.", "Q is a man married to a child of S: who can it be?", "Q's wife is U, the sister of V's father."],
  "S is P's mother-in-law and P is T's wife, so T is S's son, and U (T's sibling) is S's child too.\n"
  "Q is a man married to a child of S; T is a man, so Q's wife is U.\nV is the child of T and P, so U is V's aunt and Q, her husband, is V's uncle.",
  "Find each spouse among the members; the three couples are R and S, T and P, Q and U.",
  ["V is the child of T and P.",
   "Q is a generation above V.",
   "Q is the brother-in-law of T, V's father, not of V."])

Q(H, "A's mother is a sister-in-law of B. B is a man, and A's father has no brothers. How is B related to A?",
  ["Uncle", "Father", "Brother-in-law", "Cousin"],
  S(m("B") + [("mother", "AM", "A"), ("sister-in-law", "AM", "B"), ("father", "AF", "A"), ("none", "brother", "AF")], ("rel", "B", "A")),
  ["A sister-in-law of a man is his wife's sister or his brother's wife.", "If A's mother were B's brother's wife, A's father would be B's brother.",
   "A's father has no brothers, so A's mother is B's wife's sister."],
  "A's mother is either B's brother's wife or B's wife's sister.\nIf she were B's brother's wife, her husband (A's father) would be B's brother, but A's father has no brothers.\n"
  "So she is B's wife's sister: B is married to A's aunt, which makes B A's uncle (mausa).",
  "Rule out the case the extra clue forbids, then read off the one left.",
  ["B is not married to A's mother; she is his sister-in-law.",
   "B is the brother-in-law of A's mother, not of A.",
   "A cousin would be a child of B."], mistake=3)

Q(H, "Pointing to a man, Kunal said, \"His only brother is the father of my daughter's father.\" How is the man related to Kunal?",
  ["Uncle", "Father", "Grandfather", "Brother"],
  S(m("Kunal", "Man") + [("daughter", "Dau", "Kunal"), ("father", "DF", "Dau"), ("only", "brother", "Bro", "Man"), ("father", "Bro", "DF")],
    ("rel", "Man", "Kunal"), alts={"DF": ["Kunal", "DF"]}),
  ["Kunal is a man, so 'my daughter's father' is Kunal himself.", "So the man's brother is Kunal's father.", "Father's brother is ..."],
  "Kunal is the father of his daughter, so 'my daughter's father' is Kunal.\nThe man's only brother is Kunal's father, so the man is Kunal's (paternal) uncle.",
  "Replace each phrase by the person it names, starting from the speaker.",
  ["The man is the brother of Kunal's father, not the father.",
   "Went up one generation too many.",
   "Took 'my daughter's father' as Kunal's father."])

Q(H, "Pointing to a woman, Tanvi said, \"She is the wife of a grandson of my grandmother.\" How is the woman related to Tanvi?",
  ["Cannot be determined", "Sister-in-law", "Cousin", "Aunt"],
  S(f("Tanvi", "Woman") + [("grandmother", "GM", "Tanvi"), ("grandson", "GS", "GM"), ("wife", "Woman", "GS")], ("rel", "Woman", "Tanvi")),
  ["A grandson of Tanvi's grandmother could be Tanvi's brother.", "He could also be Tanvi's cousin.", "What is his wife in each case?"],
  "The grandson of Tanvi's grandmother is either Tanvi's brother or her cousin.\nIf he is her brother, the woman is Tanvi's sister-in-law (bhabhi); if he is a cousin, she is a cousin's wife.\nThe statements allow both, so it cannot be determined.",
  "'A grandson of my grandmother' covers brothers and cousins.",
  ["Assumed the grandson must be Tanvi's brother.",
   "The woman married the grandson; she is not a grandchild of the grandmother herself.",
   "The woman is in Tanvi's generation, not a generation above."], mistake=1)

Q(H, "Pointing to a lady, Om said, \"Her mother's husband's only sister is my mother.\" How is the lady related to Om?",
  ["Cousin", "Sister", "Niece", "Aunt"],
  S(m("Om") + f("Lady") + [("mother", "LM", "Lady"), ("husband", "LH", "LM"), ("only", "sister", "OM", "LH"), ("mother", "OM", "Om")],
    ("rel", "Lady", "Om")),
  ["The lady's mother's husband is the lady's father.", "His sister is Om's mother.", "So Om's mother and the lady's father are siblings."],
  "The lady's mother's husband is her father, and his only sister is Om's mother.\nOm's mother and the lady's father are siblings, so Om and the lady are cousins.",
  "Children of a brother and a sister are cousins.",
  ["Took Om's mother as the lady's mother.",
   "The lady is the daughter of Om's mother's brother: same generation as Om.",
   "Went a generation too high."])

Q(H, "In a code, A + B means A is the father of B, A - B means A is the mother of B, A × B means A is the sister of B, A ÷ B means A is the brother of B, "
     "and A = B means A is the wife of B. If P = Q + R × S ÷ T, which of the following is definitely true?",
  ["P is the mother of T", "T is the son of Q", "S is the daughter of P", "R is the niece of P"],
  S(decode("P = Q + R × S ÷ T", {"+": "father", "-": "mother", "×": "sister", "÷": "brother", "=": "wife"}),
    ("facts", [("mother", "P", "T"), ("son", "T", "Q"), ("daughter", "S", "P"), ("niece", "R", "P")])),
  ["Q is the father of R, and R, S and T are siblings.", "P is Q's wife, so P is the mother of all three.", "What is known about T's gender?"],
  "P = Q: P is Q's wife. Q + R: Q is R's father. R × S and S ÷ T: R, S and T are siblings.\nSo P is the mother of R, S and T.\n"
  "T's gender is never given, so 'T is the son of Q' is not certain. S is a brother, not a daughter, and R is P's daughter, not her niece.",
  "Only a statement true in every possible family counts as 'definitely true'.",
  ["T could be a girl: the code gives S as T's brother but nothing about T.",
   "S ÷ T says S is a brother, so S is a son.",
   "R is P's own daughter."])

_C3 = {"$": "brother", "@": "daughter", "#": "husband", "&": "son"}
Q(H, "In a code, A $ B means A is the brother of B, A @ B means A is the daughter of B, A # B means A is the husband of B, and "
     "A & B means A is the son of B. Which expression means that M is the son-in-law of Q?",
  ["M # N @ Q", "M & N # Q", "M $ N @ Q", "Q # N @ M"],
  which_expr_solver(_C3, ("son-in-law", "M", "Q")),
  ["A son-in-law is the husband of a daughter.", "So M should be the husband of someone who is Q's daughter.", "Check M # N @ Q."],
  "M # N @ Q: M is the husband of N, and N is the daughter of Q, so M is Q's son-in-law.\n"
  "M & N # Q makes M the son of Q. M $ N @ Q makes M the brother of Q's daughter, so Q's son. Q # N @ M makes Q the son-in-law of M.",
  "Son-in-law = husband of a daughter: 'husband' then 'daughter'.",
  ["Here N is Q's husband, so M is Q's son.",
   "Here M is the brother of Q's daughter: Q's son.",
   "The roles are swapped: Q is M's son-in-law."])

Q(H, "A family has exactly five members: A, B, C, D and E. A is the husband of B. C is a child of A. D is a sibling of C. "
     "E is the spouse of D, and E is a woman. How is C related to E?",
  ["Cannot be determined", "Sister-in-law", "Brother-in-law", "Sister"],
  S(f("E") + [("husband", "A", "B"), ("child", "C", "A"), ("sibling", "D", "C"), ("spouse", "E", "D")], ("rel", "C", "E"), closed=True),
  ["E is a woman, so D is her husband.", "C is D's sibling.", "Is C a man or a woman?"],
  "E is a woman, so her spouse D is a man. C is D's sibling: E's husband's sibling.\nC is E's brother-in-law if a man and sister-in-law if a woman; C's gender is not given.",
  "Spouse's sibling = brother-in-law or sister-in-law, by that sibling's gender.",
  ["Assumed C is a woman.",
   "Assumed C is a man.",
   "C is E's husband's sibling, not E's own."], mistake=2)

Q(H, "Pointing to a man, Juhi said, \"He is the only son of the father-in-law of my husband's only sister.\" How is the man related to Juhi's husband?",
  ["Brother-in-law", "Brother", "Father-in-law", "Cousin"],
  S(f("Juhi") + m("Man") + [("husband", "Hub", "Juhi"), ("only", "sister", "Sis", "Hub"), ("father-in-law", "FIL", "Sis"),
                            ("only", "son", "Man", "FIL")], ("rel", "Man", "Hub")),
  ["The father-in-law of the husband's sister is her husband's father.", "His only son is her husband.", "So the man is married to Juhi's husband's sister."],
  "The father-in-law of Juhi's husband's sister is the father of that sister's husband, and his only son is the sister's husband himself.\n"
  "So the man is married to the sister of Juhi's husband: he is her husband's brother-in-law (jija).",
  "My father-in-law's only son is my husband; apply that to the sister.",
  ["The man married into the family; he is not a son of Juhi's husband's parents.",
   "Stopped at 'the father-in-law'.",
   "Cousins are children of siblings."])

Q(H, "In a code, P # Q means P is the brother of Q, P @ Q means P is the mother of Q, and P $ Q means P is a child of Q. "
     "If X $ Y # Z @ W, how is X related to W?",
  ["Cousin", "Brother", "Nephew", "Cannot be determined"],
  C({"#": "brother", "@": "mother", "$": "child"}, "X $ Y # Z @ W", "X", "W"),
  ["Y is X's parent, Z is W's mother.", "Y and Z are siblings.", "Does the word for the children of siblings depend on gender?"],
  "X $ Y: Y is X's parent. Y # Z: Y is Z's brother. Z @ W: Z is W's mother.\nX's father and W's mother are siblings, so X and W are cousins, whatever X's gender.",
  "'Cousin' needs no gender, so missing genders do not matter here.",
  ["X is the child of Y, not of W's parents.",
   "X is W's cousin; a nephew would be the son of W's sibling.",
   "Thought the missing gender of X blocks the answer; 'cousin' is the same for both."], mistake=3)

Q(H, "A family has exactly seven members: K, L, M, N, O, P and R. N is the father of K, and R is N's wife. L is a sister-in-law of N. "
     "O is a grandmother of K and the mother of M. P is O's husband, and M is a man. How is L related to K?",
  ["Aunt", "Mother", "Sister", "Grandmother"],
  S(m("M") + [("father", "N", "K"), ("wife", "R", "N"), ("sister-in-law", "L", "N"), ("grandmother", "O", "K"), ("mother", "O", "M"),
              ("husband", "P", "O")], ("rel", "L", "K"), closed=True),
  ["L is N's wife's sister or N's brother's wife.", "Either way, what is she to N's child?", "Check that both cases give the same word."],
  "L is a sister-in-law of N: either the sister of R (K's mother) or the wife of N's brother.\n"
  "As R's sister she is K's mausi; as the wife of N's brother she is K's chachi. Both are 'aunt', so the answer is aunt in every case that fits.",
  "When the cases differ but give the same answer word, the answer is determined.",
  ["K's mother is R, not L.",
   "L is a generation above K.",
   "O is the grandmother."])

Q(H, "Pointing to a man in a photo, Devika said, \"He is the father-in-law of the wife of my mother's only son.\" How is the man related to Devika?",
  ["Father", "Father-in-law", "Grandfather", "Uncle"],
  S(f("Devika") + m("Man") + [("mother", "DM", "Devika"), ("only", "son", "Bro", "DM"), ("wife", "BW", "Bro"), ("father-in-law", "Man", "BW")],
    ("rel", "Man", "Devika")),
  ["Devika's mother's only son is Devika's brother.", "His wife's father-in-law is his father.", "His father is Devika's father too."],
  "Devika is a woman, so her mother's only son is her brother.\nThe father-in-law of his wife is his father, who is also Devika's father.",
  "A wife's father-in-law = her husband's father.",
  ["He is the father-in-law of Devika's brother's wife, not of Devika.",
   "Went a generation too high.",
   "An uncle is a parent's brother."])

Q(H, "In a code, A + B means A is a parent of B, A - B means A is the spouse of B, A × B means A is a sibling of B, and A ÷ B means A is a son of B. "
     "If S ÷ T - U × V + W, which of the following is definitely true?",
  ["S is a cousin of W", "U is the mother of S", "W is the nephew of T", "T is the father of S"],
  S(decode("S ÷ T - U × V + W", {"+": "parent", "-": "spouse", "×": "sibling", "÷": "son"}),
    ("facts", [("cousin", "S", "W"), ("mother", "U", "S"), ("nephew", "W", "T"), ("father", "T", "S")])),
  ["S is a son of T, and U is T's spouse.", "So U is S's other parent, and V (U's sibling) is a parent of W.", "Which statement needs no genders of T, U or W?"],
  "S ÷ T and T - U: S is the son of T and U. U × V: V is U's sibling. V + W: W is V's child.\nSo S and W are cousins.\n"
  "The genders of T, U and W are never given, so mother, father and nephew are not certain.",
  "Prefer the gender-free statement when the code gives no genders.",
  ["U is a parent of S, but U could be the father.",
   "W's gender is unknown, and so is T's role as uncle or aunt.",
   "T is a parent of S, but T could be the mother."])

Q(H, "Pointing to a boy, Geeta said, \"He is a grandson of the only son of my father's father, and I have no brothers.\" How is the boy related to Geeta?",
  ["Cannot be determined", "Son", "Nephew", "Brother"],
  S(f("Geeta") + m("Boy") + [("father", "GF1", "Geeta"), ("father", "GGF", "GF1"), ("only", "son", "S", "GGF"), ("grandson", "Boy", "S"),
                             ("none", "brother", "Geeta")], ("rel", "Boy", "Geeta"), alts={"S": ["GF1", "S"]}),
  ["The only son of Geeta's father's father is Geeta's father.", "A grandson of her father is the son of one of his children.",
   "Geeta has no brothers, but could she have a sister?"],
  "The only son of Geeta's father's father is Geeta's father. A grandson of his is the son of one of his children.\n"
  "Geeta has no brothers, so the boy's parent is Geeta herself or a sister of hers. He is her son or her nephew: it cannot be determined.",
  "'No brothers' still leaves sisters.",
  ["Assumed Geeta is the boy's mother.",
   "Assumed the boy's parent is a sister of Geeta.",
   "The boy is a grandson of Geeta's father, a generation below Geeta."], mistake=1)
