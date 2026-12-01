"""PR C: the words of the /jobs search. Tokens, role families, word variants, typo correction and the per-job search
field. Pure functions only (no database): app/jobs/search.py uses them for the query and the ranking, and
app/jobs/service.py / the backfill store `search` on each job.

The words (role families, variants, abbreviations, filter hints, stop words) are in search_terms.json, one file.

A job's `search` field is {"v": VERSION, "k": [tokens], "d": fingerprint}. `k`: every token of its title (as posted
and as shown, PR A's `display_title` when the job has one), skills, company and the known job words of its description
(the words of the families, the variants, the skills dictionary; at most DESC_WORDS), plus a "fam:<id>" token for each
role family the job belongs to. `k` has a multikey index; a search finds candidates with it and ranks them in the app.
`d`: the description's fingerprint (text_key), so identical postings are shown once.

    tokens("Sr. Java Dev (Hyderabad)")      -> ["senior", "java", "developer", "hyderabad"]
    parse_query("fresher accounts tally")   -> concepts accounts|fam:accountant, tally|fam:accountant; fresher filter
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

DATA = Path(__file__).with_name("search_terms.json")
VERSION = 2  # part of each job's search field: a change to how jobs are indexed re-indexes every job
DESC_WORDS = 40  # known job words kept from a description (keeps the index small on the 512 MB database)
FAM = "fam:"
# words never stemmed: "accounts executive" is not "account executive", "sales" is not "sale"
NO_STEM = {"accounts", "sales", "analytics", "logistics", "electronics", "mechanics", "physics", "economics",
           "operations", "goods", "news", "ops", "process", "business", "class", "glass", "press", "ms", "aws",
           "ios", "js", "css", "sass", "devops", "mis", "gis", "pos", "bus", "status", "campus", "bonus", "plus",
           "kubernetes", "jenkins", "windows", "towers", "services"}  # fmt: skip


# --- normalising and tokens -------------------------------------------------------------------------------------------

_SPECIAL = [
    (re.compile(r"c\+\+"), " cplusplus "),
    (re.compile(r"c#"), " csharp "),
    (re.compile(r"(?<![a-z0-9])\.net\b"), " dotnet "),
    (re.compile(r"\bnode\.?js\b"), " nodejs "),
    (re.compile(r"\breact\.?js\b"), " react "),
    (re.compile(r"\bvue\.?js\b"), " vue "),
    (re.compile(r"\bnon[\s-]+voice\b"), " non voice "),
    (re.compile(r"\bui\s*/\s*ux\b"), " ui ux "),
    (re.compile(r"(?<=[a-z])\.(?=[a-z]{1,4}\b)"), ""),  # B.Tech, B.Com, M.B.A
    (re.compile(r"\be-?commerce\b"), " ecommerce "),
    (re.compile(r"\be-?mail\b"), " email "),
]


def fold(text: Any) -> str:
    """Lower case ASCII, with C++ / C# / .NET / Node.js written as one word."""
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    for rx, rep in _SPECIAL:
        t = rx.sub(rep, t)
    return t


_WORD = re.compile(r"[a-z0-9]+")


def stem(w: str) -> str:
    """Plural to singular only (light on purpose): developers -> developer, vacancies -> vacancy."""
    if len(w) <= 3 or w in NO_STEM or w.isdigit():
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith(("sses", "shes", "ches", "xes")):
        return w[:-2]
    if w.endswith("s") and not w.endswith(("ss", "us", "is", "os")):
        return w[:-1]
    return w


@cache
def terms() -> dict[str, Any]:
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    abbr = {k: v for k, v in raw["abbreviations"].items()}
    return {**raw, "abbreviations": abbr, "stop": set(raw["stop"])}


def words(text: Any) -> list[str]:
    """The plain words, folded and singular, nothing expanded (descriptions)."""
    return [stem(w) for w in _WORD.findall(fold(text))]


def expanded(text: Any) -> list[str]:
    """The words, with abbreviations written out ("Sr. Dev" -> senior developer), singular; no senses."""
    abbr = terms()["abbreviations"]
    out: list[str] = []
    for w in _WORD.findall(fold(text)):
        rep = abbr.get(w)
        out += [stem(x) for x in rep.split()] if rep else [stem(w)]
    return out


def tokens(text: Any) -> list[str]:
    """The words, with abbreviations written out ("Sr. Dev" -> senior developer), singular, and a word that means two
    jobs marked with the sense the words around it pick ("data warehouse" -> data, warehouse~it)."""
    return pick_senses(expanded(text))[0]


def content(toks: list[str]) -> list[str]:
    """Without the stop words ("jobs", "in", "for", "hiring")."""
    stop = terms()["stop"]
    return [t for t in toks if t not in stop]


# --- words that mean two different jobs (searchsense) -----------------------------------------------------------------
# "warehouse" is a logistics job, "data warehouse" an IT skill; "sales" vs "Salesforce Sales Cloud"; "support" vs
# "support engineer"; "driver" vs "device driver". The table is search_terms.json "senses". A word in a sense other
# than its plain one is written word~sense ("warehouse~it") in jobs and searches alike, so a plain search for the word
# does not find it. Pure lookups: no AI call, nothing per search beyond a scan of the words.

SENSE = "~"
NEAR = 3  # a plain context word counts within this many words


@dataclass(frozen=True)
class Sense:
    id: str
    families: frozenset[str]
    before: tuple[tuple[str, ...], ...]  # "data _": these words right before the word
    after: tuple[tuple[str, ...], ...]  # "_ engineer": these words right after it
    near: frozenset[str]  # any of these within NEAR words


@dataclass(frozen=True)
class Ambiguous:
    word: str
    senses: tuple[Sense, ...]  # the first is the plain meaning
    other_weight: float  # how much a plain search also counts the other senses

    def tag(self, s: Sense) -> str:
        return self.word if s is self.senses[0] else f"{self.word}{SENSE}{s.id}"

    def sense_for(self, fams: set[str] | frozenset[str]) -> Sense | None:
        """The sense these role families point to, when it is not the plain one (None: keep the plain word)."""
        hits = [s for s in self.senses if s.families & fams]
        if not hits or hits[0] is self.senses[0]:
            return None
        return hits[0]


@cache
def ambiguous() -> dict[str, Ambiguous]:
    raw = terms().get("senses") or {}
    groups = raw.get("groups") or {}
    out = {}
    for item in raw.get("words") or []:
        word = stem(item["word"].lower())
        senses = []
        for s in item["senses"]:
            fams: set[str] = set()
            for f in s.get("families") or []:
                fams |= set(groups.get(f[1:], ())) if f.startswith("@") else {f}
            before, after, near = [], [], set()
            for c in s.get("context") or []:
                if "_" in c.split():
                    left, _, right = c.partition("_")
                    if left.strip():
                        before.append(tuple(expanded(left)))
                    if right.strip():
                        after.append(tuple(expanded(right)))
                else:
                    near.update(expanded(c))
            senses.append(Sense(s["id"], frozenset(fams), tuple(before), tuple(after), frozenset(near)))
        out[word] = Ambiguous(word, tuple(senses), float(item.get("other_weight") or 0))
    return out


def plain(tok: str) -> str:
    """The word without its sense mark: warehouse~it -> warehouse."""
    return tok.split(SENSE, 1)[0]


def pick_senses(toks: list[str]) -> tuple[list[str], list[bool], list[int]]:
    """(the tokens with each two-job word marked by the sense its context picks, whether the context picked it, and
    for each token the position of the two-job word whose sense it picked, else -1). The words right before the word
    count most, then right after it, then the nearest one within NEAR words; with no context the word keeps its plain
    meaning (a tie goes to the earlier sense in the table)."""
    amb = ambiguous()
    out = list(toks)
    decided = [False] * len(toks)
    group = [-1] * len(toks)
    for i, w in enumerate(toks):
        a = amb.get(w)
        if not a:
            continue
        best: tuple[int, Sense, range] | None = None
        for s in a.senses:
            hit: tuple[int, range] | None = None
            if p := next((p for p in s.before if i >= len(p) and tuple(toks[i - len(p) : i]) == p), None):
                hit = (0, range(i - len(p), i))
            elif p := next((p for p in s.after if tuple(toks[i + 1 : i + 1 + len(p)]) == p), None):
                hit = (1, range(i + 1, i + 1 + len(p)))
            else:
                ds = [j for j in range(max(0, i - NEAR), min(len(toks), i + NEAR + 1)) if j != i and toks[j] in s.near]
                if ds:
                    j = min(ds, key=lambda j: abs(j - i))
                    hit = (1 + abs(j - i), range(j, j + 1))
            if hit and (best is None or hit[0] < best[0]):
                best = (hit[0], s, hit[1])
        if best:
            out[i] = a.tag(best[1])
            decided[i] = True
            if best[1] is not a.senses[0]:
                for j in [i, *best[2]]:
                    group[j] = i if group[j] < 0 else group[j]
    return out, decided, group


def job_senses(title: list[str], fams: set[str]) -> dict[str, str]:
    """For a job: the sense each two-job word takes in its skills and description when nothing around it says, from
    the job's title. A sense the title itself uses ("Data Warehouse Engineer"); else the one the title's role family
    points to (a DevOps Architect's "warehouse" is a data warehouse); else the one a context word in the title points
    to ("Salesforce Developer" -> Sales Cloud). A title that uses the plain word, or a family of the plain sense,
    keeps the plain sense. {word: the word as marked}."""
    out: dict[str, str] = {}
    for w, a in ambiguous().items():
        used = [t for t in title if plain(t) == w]
        if used:
            if used[0] != w:
                out[w] = used[0]
            continue
        if a.senses[0].families & fams:
            continue
        s = a.sense_for(fams) or next((x for x in a.senses[1:] if x.near & set(title)), None)
        if s:
            out[w] = a.tag(s)
    return out


def by_job(toks: list[str], senses: dict[str, str]) -> list[str]:
    """The words with each two-job word that has no context of its own in the job's sense (job_senses)."""
    return [senses.get(w, w) for w in toks] if senses else toks


def profile_families(*texts: Any) -> set[str]:
    """The role families of the searcher's own role (their target role, headline or latest job title): the first text
    that names a family."""
    for t in texts:
        fams = family_hits(tokens(t or ""))
        if fams:
            return fams
    return set()


# --- role families and variants ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Family:
    id: str
    label: str
    terms: tuple[tuple[str, ...], ...]
    related: tuple[str, ...]


@cache
def families() -> dict[str, Family]:
    out = {}
    for f in terms()["families"]:
        ts = tuple(dict.fromkeys(tuple(tokens(t)) for t in f["terms"] if tokens(t)))
        out[f["id"]] = Family(f["id"], f["label"], ts, tuple(f.get("related") or ()))
    return out


@cache
def term_index() -> dict[tuple[str, ...], tuple[str, ...]]:
    """A family term's tokens -> the families that have it (most terms are in one; "bpo" is in two)."""
    idx: dict[tuple[str, ...], list[str]] = {}
    for f in families().values():
        for t in f.terms:
            idx.setdefault(t, []).append(f.id)
    return {k: tuple(v) for k, v in idx.items()}


@cache
def names() -> dict[str, tuple[tuple[str, ...], ...]]:
    """A family's own names ("BPO / call centre" -> bpo, call centre): a search for one of them means that family
    most (a term in two families, such as "bpo", counts more for the family it names)."""
    return {f["id"]: tuple(tuple(tokens(p)) for p in f["label"].split("/")) for f in terms()["families"]}


@cache
def max_term_len() -> int:
    return max(len(t) for t in term_index())


@cache
def variants() -> dict[str, tuple[tuple[str, ...], ...]]:
    """A word -> the close words (each a token tuple): developer -> engineer, programmer, coder."""
    out: dict[str, list[tuple[str, ...]]] = {}
    for group in terms()["variants"]:
        toks = [tuple(tokens(x)) for x in group]
        for t in toks:
            if len(t) == 1:
                out.setdefault(t[0], []).extend(o for o in toks if o != t)
    return {k: tuple(dict.fromkeys(v)) for k, v in out.items()}


def family_hits(toks: list[str], single: bool = True) -> set[str]:
    """The families whose terms appear in these tokens, in order. single=False: only terms of 2+ words count (a
    description says "accounts" or "support" about many jobs; "voice process" or "data entry" means the job)."""
    idx = term_index()
    n = max_term_len()
    out: set[str] = set()
    for i in range(len(toks)):
        for k in range(min(n, len(toks) - i), 0, -1):
            if k == 1 and not single:
                break
            fams = idx.get(tuple(toks[i : i + k]))
            if fams:
                out.update(fams)
    return out


@cache
def known_words() -> frozenset[str]:
    """The job words a description's tokens are kept for: family terms, variants and the skills dictionary."""
    from app.jobsearch import skills as dictionary

    out: set[str] = set()
    for t in term_index():
        out.update(t)
    for v in variants():
        out.add(v)
    for name in dictionary.names():
        out.update(tokens(name))
    from app.jobs.titles import role_names

    for name in role_names():
        out.update(tokens(name))
    return frozenset(plain(w) for w in out if w not in terms()["stop"] and len(w) > 1)


# --- one job's fields -------------------------------------------------------------------------------------------------


def shown_title(j: dict[str, Any]) -> str:
    """The title the board shows: PR A's display_title when the job has one, else the cleaned careers-site title."""
    if j.get("display_title"):
        return str(j["display_title"])
    from app.jobs.titles import display_title

    return display_title(j)


@dataclass
class Fields:
    """A job's tokens by field, for the ranking (worked out from the job, cached per job and change)."""

    dt: list[str]  # the title as shown, in order
    t: list[str]  # the title as posted, in order
    s: set[str]  # skills
    c: set[str]  # company
    k: set[str]  # everything (with the description's job words and the families)
    fam_title: set[str] = field(default_factory=set)  # the families of the title as shown
    fam_raw: set[str] = field(default_factory=set)  # the families of the title as posted
    fam_skills: set[str] = field(default_factory=set)
    senior: bool = False


def fields_of(j: dict[str, Any]) -> Fields:
    dt = tokens(shown_title(j))
    t = tokens(j.get("title") or "")
    fam_title = family_hits(dt)
    fam_raw = family_hits(t)
    senses = job_senses(dt + t, fam_title | fam_raw)
    s: set[str] = set()
    skill_toks: list[list[str]] = []
    for x in j.get("skills") or []:
        tk = by_job(tokens(x), senses)
        skill_toks.append(tk)
        s.update(tk)
    c = set(tokens((j.get("company") or {}).get("name") or ""))
    fam_skills: set[str] = set()
    for tk in skill_toks:
        fam_skills |= family_hits(tk)
    k = set((j.get("search") or {}).get("k") or ())
    return Fields(dt, t, s, c, k, {FAM + f for f in fam_title}, {FAM + f for f in fam_raw},
                  {FAM + f for f in fam_skills})  # fmt: skip


def search_field(j: dict[str, Any]) -> dict[str, Any]:
    """What a job stores as `search` (see the module's note)."""
    f = fields_of({**j, "search": None})
    stop = terms()["stop"]
    known = known_words()
    senses = job_senses(f.dt + f.t, {x[len(FAM) :] for x in f.fam_title | f.fam_raw})
    desc = by_job(pick_senses(words(j.get("description") or ""))[0], senses)
    kept: list[str] = []
    seen = set(f.dt) | set(f.t) | f.s | f.c
    for w in desc:
        if plain(w) in known and w not in seen and w not in stop:
            seen.add(w)
            kept.append(w)
            if len(kept) >= DESC_WORDS:
                break
    desc_fams = family_hits(by_job(tokens(j.get("description") or ""), senses), single=False)
    fams = f.fam_title | f.fam_raw | f.fam_skills | {FAM + x for x in desc_fams}
    k = {w for w in [*f.dt, *f.t, *f.s, *f.c, *kept] if w not in stop} | fams
    return {"v": VERSION, "k": sorted(k), "d": text_key(j.get("description"))}


def text_key(text: Any) -> str:
    """A short fingerprint of a description's words (case, spacing and punctuation ignored): two postings with the
    same company, title, places and this are the same posting (app/jobs/search.collapse)."""
    import hashlib

    return hashlib.sha1(" ".join(_WORD.findall(fold(text))).encode()).hexdigest()[:16] if text else ""


# --- the query --------------------------------------------------------------------------------------------------------

W_WORDS, W_FAMILY, W_FAMILY_NAME, W_VARIANT, W_TYPO = 1.0, 0.5, 0.65, 0.7, 0.75
W_RELATED = 0.25  # a family next to the one searched (only for nearby jobs)
W_SENSE_ALONE = 0.8  # "device driver": a job with the word in that sense but not the other words ("Driver Development")


@dataclass
class Alt:
    kind: str  # words | fam | variant | typo | sense (another sense of a two-job word)
    toks: tuple[str, ...]
    weight: float


@dataclass
class Concept:
    text: str  # the words as typed
    alts: list[Alt]

    @property
    def words(self) -> tuple[str, ...]:
        return self.alts[0].toks


@dataclass
class Query:
    raw: str
    concepts: list[Concept]
    cities: list[str] = field(default_factory=list)
    work: list[str] = field(default_factory=list)  # remote / hybrid / onsite from the words
    experience: list[str] = field(default_factory=list)  # fresher / internship from the words
    job_type: list[str] = field(default_factory=list)  # part_time / internship
    typed: bool = False  # something was typed, even if it had no words ("(")
    prefer: frozenset[str] = frozenset()  # the searcher's own role families: the sense of a two-job word on its own

    @property
    def literal(self) -> list[str]:
        return [t for c in self.concepts for t in c.words]


_HINT_TO = {
    "remote": ("work", "remote"), "hybrid": ("work", "hybrid"), "onsite": ("work", "onsite"),
    "fresher": ("experience", "fresher"), "internship": ("experience", "internship"),
    "part_time": ("job_type", "part_time"),
}  # fmt: skip


@cache
def _hints() -> dict[tuple[str, ...], str]:
    out = {}
    for key, phrases in terms()["hints"].items():
        for p in phrases:
            out[tuple(words(p))] = key
    return out


@cache
def _cities() -> dict[tuple[str, ...], str]:
    from app.jobsearch.parse import CITIES, CITY_ALIASES, canonical_city

    out: dict[tuple[str, ...], str] = {}
    for name in [*CITIES.split("|"), *CITY_ALIASES]:
        low = name.lower()
        if low in ("remote", "work from home", "wfh", "hybrid", "pan india", "anywhere in india", "goa"):
            continue  # Goa is also a state; the rest are not places
        out[tuple(words(name))] = canonical_city(name)
    return out


def _match_at(toks: list[str], i: int, table: dict[tuple[str, ...], str], n: int = 3) -> tuple[int, str] | None:
    for k in range(min(n, len(toks) - i), 0, -1):
        v = table.get(tuple(toks[i : i + k]))
        if v:
            return k, v
    return None


def parse_query(q: str, prefer: set[str] | frozenset[str] = frozenset()) -> Query:
    """The search words as concepts (each must match), and the filter words found in them (cities, fresher, work
    from home). Typo fixes are worked out later (they need the jobs): app/jobs/search.typo_fixes. A word that means
    two jobs takes the sense its neighbours pick ("data warehouse"); on its own ("warehouse") the plain sense, or the
    one of the searcher's own role family (`prefer`), and the other senses count only by their other_weight."""
    raw = " ".join(str(q or "").split())[:80]
    out = Query(raw=raw, concepts=[], typed=bool(raw), prefer=frozenset(prefer))
    bare = words(raw)
    # 1. filter words (on the plain words, before stop words go: "work from home")
    rest: list[str] = []
    i = 0
    while i < len(bare):
        hit = _match_at(bare, i, _hints(), 4)
        if hit:
            kind, val = _HINT_TO[hit[1]]
            getattr(out, kind).append(val)
            i += hit[0]
            continue
        city = _match_at(bare, i, _cities())
        if city:
            out.cities.append(city[1])
            i += city[0]
            continue
        rest.append(bare[i])
        i += 1
    # 2. the rest as concepts: abbreviations written out, stop words dropped, the longest family term first
    marked, decided, group = pick_senses(expanded(" ".join(rest)))
    stop = terms()["stop"]
    amb = ambiguous()
    toks: list[str] = []
    groups: list[int] = []
    open_: set[int] = set()  # the two-job words no neighbour decided
    for w, d, g in zip(marked, decided, group, strict=True):
        if w in stop:
            continue
        a = amb.get(w)
        if a and not d:
            s = a.sense_for(out.prefer)
            w = a.tag(s) if s else w
            open_.add(len(toks))
        toks.append(w)
        groups.append(g)
    idx = term_index()
    n = max_term_len()
    i = 0
    while i < len(toks):
        run = 1
        while groups[i] >= 0 and i + run < len(toks) and groups[i + run] == groups[i]:
            run += 1
        if run > 1 and not any(idx.get(tuple(toks[i : i + k])) for k in range(2, min(n, len(toks) - i) + 1)):
            # a two-job word with the words that picked its sense ("device driver", "cyber security"): one concept,
            # met by all of them or by the word in that sense alone ("Driver Development Engineer")
            seg = tuple(toks[i : i + run])
            alts = [Alt("words", seg, W_WORDS)]
            alts += [Alt("sense", (t,), W_SENSE_ALONE) for t in seg if SENSE in t]
            out.concepts.append(Concept(" ".join(map(plain, seg)), alts))
            i += run
            continue
        for k in range(min(n, len(toks) - i), 0, -1):
            seg = tuple(toks[i : i + k])
            fams = idx.get(seg)
            if fams or k == 1:
                alts = [Alt("words", seg, W_WORDS)]
                alts += [Alt("fam", (FAM + f,), W_FAMILY_NAME if seg in names().get(f, ()) else W_FAMILY)
                         for f in fams or ()]  # fmt: skip
                if k == 1:
                    alts += [Alt("variant", v, W_VARIANT) for v in variants().get(seg[0], ())]
                    a = amb.get(plain(seg[0]))
                    if a and i in open_ and a.other_weight > 0:  # the other senses, ranked lower
                        alts += [Alt("sense", (a.tag(x),), W_WORDS * a.other_weight) for x in a.senses
                                 if a.tag(x) != seg[0]]  # fmt: skip
                out.concepts.append(Concept(" ".join(map(plain, seg)), alts))
                i += k
                break
    out.cities = list(dict.fromkeys(out.cities))
    for k in ("work", "experience", "job_type"):
        setattr(out, k, list(dict.fromkeys(getattr(out, k))))
    return out


# --- typo correction --------------------------------------------------------------------------------------------------


def distance(a: str, b: str, limit: int = 2) -> int:
    """Damerau-Levenshtein (optimal string alignment) distance, stopping early above `limit`."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev2: list[int] = []
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        if min(cur) > limit:
            return limit + 1
        prev2, prev = prev, cur
    return prev[-1]


def max_edits(w: str) -> int:
    return 0 if len(w) < 4 else 1 if len(w) < 7 else 2


def _deletes(w: str) -> set[str]:
    return {w[:i] + w[i + 1 :] for i in range(len(w))}


class Speller:
    """Words of the board with how many jobs use each; corrects a word that matches (almost) nothing as typed.
    A symmetric-delete index (one deletion each side), checked with the real distance."""

    def __init__(self, freq: dict[str, int]):
        self.freq = {w: n for w, n in freq.items() if len(w) >= 3 and not any(ch.isdigit() for ch in w)}
        self.deletes: dict[str, list[str]] = {}
        for w in self.freq:
            for d in _deletes(w) | {w}:
                self.deletes.setdefault(d, []).append(w)

    def candidates(self, w: str) -> list[tuple[str, int, int]]:
        """(word, distance, jobs) within max_edits(w), closest then most used first."""
        lim = max_edits(w)
        if not lim or any(ch.isdigit() for ch in w):
            return []
        keys = _deletes(w) | {w}
        if lim >= 2:
            keys |= {d2 for d in _deletes(w) for d2 in _deletes(d)}
        seen: set[str] = set()
        out = []
        for k in keys:
            for c in self.deletes.get(k, ()):
                if c in seen or c == w:
                    continue
                seen.add(c)
                d = distance(w, c, lim)
                if d <= lim:
                    out.append((c, d, self.freq.get(c, 0)))
        out.sort(key=lambda x: (x[1], -x[2], x[0]))
        return out

    def corrections(self, w: str, typed_jobs: int, n: int = 2) -> list[str]:
        """Close words to search too: for a word no job has, the closest ones any job has; for a rare word, only
        far more common close ones ("analist" in 1 job, "analyst" in 300)."""
        out = []
        for c, _d, jobs in self.candidates(w):
            if jobs <= 0:
                continue
            if typed_jobs and jobs < max(5, 10 * typed_jobs):
                continue
            out.append(c)
            if len(out) >= n:
                break
        return out


def related_families(qry: Query) -> list[str]:
    """The families next to the ones searched (customer support -> BPO, telecaller), for "nearby" results."""
    fams = families()
    mine = {a.toks[0][len(FAM) :] for c in qry.concepts for a in c.alts if a.kind == "fam"}
    out = []
    for f in mine:
        out += [r for r in fams[f].related if r not in mine] if f in fams else []
    return list(dict.fromkeys(out))
