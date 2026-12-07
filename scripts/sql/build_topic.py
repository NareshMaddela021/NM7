#!/usr/bin/env python3
"""Builds one Nm7 SQL Practice topic file from a Python source file, checking every problem in SQLite.

    python3 scripts/sql/build_topic.py <topic-id> scripts/sql/topics/<topic-id>.py

The source defines PROBLEMS, a list of 50 dicts in order E1-E20, M1-M20, H1-H10:
    code, title, text, dataset (a family in frontend/src/content/sql/datasets), tables [names shown with sample rows],
    examples [(input, output, explanation)] x3, hints [3, gentle to direct], answer (the model SQL),
    how, commonMistake, similar [codes], checks [(base, extra_sql)] (2 to 4 hidden runs: base is h1, h2, h3 or
    visible; extra_sql is run after the base rows, "" for none)
The source may also define MORE_CHECKS {code: (base, extra_sql)}, one more hidden check for that problem (when it
already has 4, the extra rows join its last check), and MORE_EQUIVALENT {code: {mutant description: why}}: hidden
rows and equivalents added after a problem was written, kept together at the end of the file.
  optional: ordered (True when the question asks for an order: rows are compared in order), after (for DELETE /
    UPDATE / CREATE / INSERT problems: the SELECT whose result is compared after the statements run),
    mysql (a one-line note on how MySQL differs), equivalent {mutant description: why it is not a bug},
    empty_ok (True if the visible answer may have no rows).

Checks (nothing is written unless all pass): 20 Easy, 20 Medium, 10 Hard; every field there; the answer runs on the
visible rows and on every hidden run (Python sqlite3, and again in sql.js through node, the app's own engine, with
the same answers); the visible answer has rows; a query that hard-codes the visible answer fails at least one hidden
run; mutants of the answer (< vs <=, INNER vs LEFT JOIN one by one and all at once, COUNT(*) vs COUNT(col), no
DISTINCT, ASC vs DESC, LIMIT and OFFSET +-1, dates +-1 day, RANK / DENSE_RANK vs ROW_NUMBER, ROUND taken away, and on
ordered problems the final ORDER BY taken away) all give a wrong answer somewhere, unless listed in `equivalent`; no
outside practice sites are named.
"""

import datetime as dt
import json
import re
import runpy
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend/src/content/sql"
LIB = ROOT / "frontend/src/lib/sql"
BANNED = re.compile(r"leetcode|hackerrank|geeksforgeeks|geeks for geeks|interviewbit|codechef|codeforces|hackerearth|"
                    r"stratascratch|sqlbolt|neetcode|datalemur|sqlzoo|w3schools|mode analytics|\bresume\b|\bcv\b",
                    re.IGNORECASE)
LEVEL = {"E": "easy", "M": "medium", "H": "hard"}
KEYS = ["code", "title", "text", "dataset", "tables", "examples", "hints", "answer", "how", "commonMistake",
        "similar", "checks"]
NUM = re.compile(r"^\s*[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?\s*$")


# ---- comparing results: the same rules as frontend/src/lib/sql/compare.js ----
def as_num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str) and NUM.match(v):
        return float(v)
    return None


def same_cell(a, b):
    if a is None or b is None:
        return a is None and b is None
    x, y = as_num(a), as_num(b)
    if x is not None and y is not None:
        return abs(x - y) <= 1e-6 * max(1.0, abs(x), abs(y))
    return str(a) == str(b)


def key(row):
    out = []
    for v in row:
        n = as_num(v)
        out.append((0, "") if v is None else (1, f"{n:.6g}") if n is not None else (2, str(v)))
    return out


def same_result(got, exp, ordered):
    """got / exp = (columns, rows) or None."""
    if got is None or exp is None:
        return False
    (gc, gr), (ec, er) = got, exp
    if len(gc) != len(ec) or len(gr) != len(er):
        return False
    if not ordered:
        gr, er = sorted(gr, key=key), sorted(er, key=key)
    return all(len(a) == len(b) and all(same_cell(x, y) for x, y in zip(a, b)) for a, b in zip(gr, er))


# ---- running ----
def dataset(name):
    return json.loads((CONTENT / "datasets" / f"{name}.json").read_text(encoding="utf-8"))


def setup_sql(ds, base, extra=""):
    rows = ds["visible"] if base == "visible" else ds["hidden"][base]
    return f"{ds['schema']}\n{rows}\n{extra or ''}"


RUN_LIMIT_S = 5  # a query (or a mutant of one) that runs longer is stopped, as the app stops it after 10 s


def run(setup, sql, after=None):
    db = sqlite3.connect(":memory:")
    deadline = time.monotonic() + RUN_LIMIT_S
    db.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
    try:
        db.executescript(setup)
        last = None
        cur = db.cursor()
        for stmt in split(sql):
            cur.execute(stmt)
            if cur.description:
                last = ([d[0] for d in cur.description], [list(r) for r in cur.fetchall()])
        if after:
            cur.execute(after)
            last = ([d[0] for d in cur.description], [list(r) for r in cur.fetchall()])
        return last
    finally:
        db.close()


def split(sql):
    out, cur, i, s = [], "", 0, sql
    while i < len(s):
        c, two = s[i], s[i:i + 2]
        if two == "--":
            j = s.find("\n", i); j = len(s) if j < 0 else j; cur += s[i:j]; i = j; continue
        if two == "/*":
            j = s.find("*/", i + 2); j = len(s) if j < 0 else j + 2; cur += s[i:j]; i = j; continue
        if c in "'\"":
            j = i + 1
            while j < len(s):
                if s[j] == c:
                    if s[j + 1:j + 2] == c:
                        j += 2; continue
                    break
                j += 1
            cur += s[i:j + 1]; i = j + 1; continue
        if c == ";":
            if re.sub(r"--[^\n]*|/\*.*?\*/", "", cur, flags=re.S).strip():
                out.append(cur.strip())
            cur = ""; i += 1; continue
        cur += c; i += 1
    if re.sub(r"--[^\n]*|/\*.*?\*/", "", cur, flags=re.S).strip():
        out.append(cur.strip())
    return out


# ---- mutants ----
def outside_quotes(sql):
    """Spans of sql that are not inside '...' strings."""
    spans, i, start = [], 0, 0
    while i < len(sql):
        if sql[i] == "'":
            spans.append((start, i))
            j = i + 1
            while j < len(sql):
                if sql[j] == "'":
                    if sql[j + 1:j + 2] == "'":
                        j += 2; continue
                    break
                j += 1
            i = start = j + 1
            continue
        i += 1
    spans.append((start, len(sql)))
    return spans


def subs(sql, pattern, repl, kind, flags=re.IGNORECASE, quoted=False):
    """One mutant per match of pattern (outside quotes, or inside when quoted=True)."""
    out = []
    spans = outside_quotes(sql)
    for m in re.finditer(pattern, sql, flags):
        inside = not any(a <= m.start() and m.end() <= b for a, b in spans)
        if inside != quoted:
            continue
        new = repl(m) if callable(repl) else m.expand(repl)
        if new is None or new == m.group(0):
            continue
        line = sql.count("\n", 0, m.start()) + 1
        out.append((f"L{line} {kind}: {m.group(0).strip()} -> {new.strip()}", sql[:m.start()] + new + sql[m.end():]))
    return out


def shift_date(s, days):
    try:
        return (dt.date.fromisoformat(s) + dt.timedelta(days=days)).isoformat()
    except ValueError:
        return None


def depth_map(sql):
    """For each character of sql: its parenthesis depth, or -1 inside a '...' string or a -- / /* */ comment."""
    out, depth, i = [-1] * len(sql), 0, 0
    while i < len(sql):
        c, two = sql[i], sql[i:i + 2]
        if c == "'":
            j = i + 1
            while j < len(sql):
                if sql[j] == "'":
                    if sql[j + 1:j + 2] == "'":
                        j += 2; continue
                    break
                j += 1
            i = j + 1; continue
        if two == "--":
            j = sql.find("\n", i); i = len(sql) if j < 0 else j; continue
        if two == "/*":
            j = sql.find("*/", i + 2); i = len(sql) if j < 0 else j + 2; continue
        if c == "(":
            out[i] = depth; depth += 1
        elif c == ")":
            depth -= 1; out[i] = depth
        else:
            out[i] = depth
        i += 1
    return out


def flat(s):
    return re.sub(r"\s+", " ", s).strip()


def no_order_by(sql):
    """The final top-level ORDER BY removed (up to a top-level LIMIT, a ; or the end), for ordered problems."""
    dm = depth_map(sql)
    starts = [m for m in re.finditer(r"\bORDER\s+BY\b", sql, re.I) if dm[m.start()] == 0]
    if not starts:
        return []
    m = starts[-1]
    end = len(sql)
    for e in re.finditer(r"\bLIMIT\b|;", sql[m.end():], re.I):
        if dm[m.end() + e.start()] == 0:
            end = m.end() + e.start(); break
    clause = sql[m.start():end]
    line = sql.count("\n", 0, m.start()) + 1
    tail = "\n" if clause.endswith("\n") else ""
    return [(f"L{line} order: {flat(clause)} -> no ORDER BY", sql[:m.start()].rstrip() + tail + sql[end:])]


def no_round(sql):
    """One mutant per ROUND(x[, n]) with the ROUND taken away: (x)."""
    out, dm = [], depth_map(sql)
    for m in re.finditer(r"\bROUND\s*\(", sql, re.I):
        if dm[m.start()] < 0:
            continue
        d0, comma, j = dm[m.end() - 1], None, m.end()
        while j < len(sql) and not (sql[j] == ")" and dm[j] == d0):
            if sql[j] == "," and dm[j] == d0 + 1:
                comma = j
            j += 1
        if j >= len(sql):
            continue
        arg = sql[m.end():comma if comma is not None else j].strip()
        line = sql.count("\n", 0, m.start()) + 1
        out.append((f"L{line} round: {flat(sql[m.start():j + 1])} -> ({flat(arg)})", sql[:m.start()] + f"({arg})" + sql[j + 1:]))
    return out


INNER_JOIN = r"(?<!LEFT )(?<!RIGHT )(?<!CROSS )(?<!FULL )(?<!OUTER )(?<!NATURAL )\b(INNER\s+)?JOIN\b"


def all_left(sql):
    """Every inner join made a LEFT JOIN at once (a single join is already covered one by one)."""
    spans = outside_quotes(sql)
    hits = [m for m in re.finditer(INNER_JOIN, sql, re.I) if any(a <= m.start() and m.end() <= b for a, b in spans)]
    if len(hits) < 2:
        return []
    new = sql
    for m in reversed(hits):
        new = new[:m.start()] + "LEFT JOIN" + new[m.end():]
    return [("all joins: JOIN -> LEFT JOIN", new)]


def mutants(sql, ordered=False):
    m = []
    m += subs(sql, r"<=", "<", "cmp")
    m += subs(sql, r">=", ">", "cmp")
    m += subs(sql, r"(?<![<>!=])<(?![=>])", "<=", "cmp")
    m += subs(sql, r"(?<![<>!=-])>(?!=)", ">=", "cmp")
    m += subs(sql, r"\bLEFT\s+(OUTER\s+)?JOIN\b", "JOIN", "join")
    m += subs(sql, INNER_JOIN, "LEFT JOIN", "join")
    m += all_left(sql)
    m += subs(sql, r"\bCOUNT\(\s*(?!\*)(?!DISTINCT\b)([^()]+?)\s*\)", "COUNT(*)", "count")
    m += subs(sql, r"\bCOUNT\(\s*DISTINCT\s+([^()]+?)\s*\)", r"COUNT(\1)", "count")
    m += subs(sql, r"\bDISTINCT\s+", "", "distinct")
    m += subs(sql, r"\bDESC\b", "ASC", "order")
    m += subs(sql, r"\bASC\b", "DESC", "order")
    m += subs(sql, r"\bORDER\s+BY\s+([\w.]+(\([^()]*\))?)(?!\s+(ASC|DESC)\b)", r"ORDER BY \1 DESC", "order")
    m += subs(sql, r"\bLIMIT\s+(\d+)", lambda x: f"LIMIT {int(x.group(1)) + 1}", "limit")
    m += subs(sql, r"\bLIMIT\s+(\d+)", lambda x: f"LIMIT {int(x.group(1)) - 1}" if int(x.group(1)) > 1 else None, "limit")
    m += subs(sql, r"\bOFFSET\s+(\d+)", lambda x: f"OFFSET {int(x.group(1)) + 1}", "limit")
    m += subs(sql, r"\bOFFSET\s+(\d+)", lambda x: f"OFFSET {int(x.group(1)) - 1}" if int(x.group(1)) > 0 else None, "limit")
    m += subs(sql, r"\b(DENSE_)?RANK\(\s*\)", "ROW_NUMBER()", "rank")
    m += no_round(sql)
    if ordered:
        m += no_order_by(sql)
    m += subs(sql, r"\d{4}-\d{2}-\d{2}", lambda x: shift_date(x.group(0), 1), "date", quoted=True)
    m += subs(sql, r"\d{4}-\d{2}-\d{2}", lambda x: shift_date(x.group(0), -1), "date", quoted=True)
    m += subs(sql, r"([-+]?)(\d+)( days?| months?)", lambda x: f"{x.group(1)}{int(x.group(2)) + 1}{x.group(3)}", "date", quoted=True)
    m += subs(sql, r"([-+]?)(\d+)( days?| months?)", lambda x: f"{x.group(1)}{int(x.group(2)) - 1}{x.group(3)}" if int(x.group(2)) > 0 else None, "date", quoted=True)
    seen, out = set(), []
    for d, s in m:
        if s not in seen and s != sql:
            seen.add(s); out.append((d, s))
    return out


JS_CHECK = r"""
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { runAll } from '%(lib)s/sqlcore.js';
const require = createRequire(import.meta.url);
const initSqlJs = require('%(root)s/frontend/node_modules/sql.js/dist/sql-wasm.js');
const SQL = await initSqlJs({ locateFile: (f) => '%(root)s/frontend/node_modules/sql.js/dist/' + f });
const jobs = JSON.parse(readFileSync(0, 'utf8'));
const out = jobs.map((j) => { const db = new SQL.Database(); try { return runAll(db, j.setup, j.sql, j.after); } finally { db.close(); } });
console.log(JSON.stringify(out));
"""


def build(topic, problems):
    errors, out, jobs, pyres = [], [], [], []
    codes = [p.get("code") for p in problems]
    want = [f"E{i}" for i in range(1, 21)] + [f"M{i}" for i in range(1, 21)] + [f"H{i}" for i in range(1, 11)]
    if codes != want:
        errors.append(f"codes must be E1-E20, M1-M20, H1-H10 in order; got {codes}")
    cache = {}
    for p in problems:
        c = p.get("code", "?")
        miss = [k for k in KEYS if not p.get(k)]
        if miss:
            errors.append(f"{c}: missing {miss}"); continue
        if len(p["examples"]) != 3 or len(p["hints"]) != 3:
            errors.append(f"{c}: needs 3 examples and 3 hints")
        if not 2 <= len(p["checks"]) <= 4:
            errors.append(f"{c}: needs 2-4 hidden checks")
        blob = json.dumps({k: v for k, v in p.items() if k != "answer"}, ensure_ascii=False)
        if BANNED.search(blob):
            errors.append(f"{c}: names an outside site or banned word: {BANNED.search(blob).group(0)}")
        if p["dataset"] not in cache:
            try:
                cache[p["dataset"]] = dataset(p["dataset"])
            except FileNotFoundError:
                errors.append(f"{c}: no dataset {p['dataset']}"); continue
        ds = cache[p["dataset"]]
        ordered, after = bool(p.get("ordered")), p.get("after")
        runs = [("visible", "")] + [(b, e) for b, e in p["checks"]]
        try:
            res = [run(setup_sql(ds, b, e), p["answer"], after) for b, e in runs]
        except Exception as e:  # noqa: BLE001
            errors.append(f"{c}: the answer fails in SQLite: {e}"); continue
        if any(r is None for r in res):
            errors.append(f"{c}: the answer returns no result set (add `after` for statements)"); continue
        if not res[0][1] and not p.get("empty_ok"):
            errors.append(f"{c}: the answer has no rows on the visible data")
        if all(same_result(r, res[0], ordered) for r in res[1:]):
            errors.append(f"{c}: every hidden run gives the visible answer, so hard-coding it would pass")
        names = set(re.findall(r"CREATE TABLE\s+(\w+)", ds["schema"], re.I))
        bad = [t for t in p["tables"] if t not in names]
        if bad:
            errors.append(f"{c}: tables {bad} are not in {p['dataset']}")
        eq = p.get("equivalent") or {}
        for desc, msql in mutants(p["answer"], ordered and not after):
            killed = False
            for (b, e), r in zip(runs, res):
                try:
                    g = run(setup_sql(ds, b, e), msql, after)
                except Exception:  # noqa: BLE001
                    killed = True; break
                if not same_result(g, r, ordered):
                    killed = True; break
            if not killed and desc not in eq:
                errors.append(f"{c}: mutant survives (add hidden rows that catch it, or list it in equivalent): {desc}")
        for b, e in runs:
            jobs.append({"setup": setup_sql(ds, b, e), "sql": p["answer"], "after": after, "code": c, "ordered": ordered})
        pyres.extend(res)
        ex = p["examples"]
        item = {
            "id": f"sql-{topic}-{c.lower()}", "code": c, "level": LEVEL[c[0]], "title": p["title"], "text": p["text"],
            "dataset": p["dataset"], "tables": list(p["tables"]),
            "examples": [{"input": i, "output": o, "explanation": x} for i, o, x in ex],
            "hints": list(p["hints"]), "answer": p["answer"].strip() + ("\n" if not p["answer"].endswith("\n") else ""),
            "how": p["how"], "commonMistake": p["commonMistake"],
            "similar": [f"sql-{topic}-{s.lower()}" for s in p["similar"]],
            "checks": [{"base": b, "extra": e} for b, e in p["checks"]],
        }
        for k in ("ordered", "after", "mysql"):
            if p.get(k):
                item[k] = p[k]
        out.append(item)
    if jobs and not errors:
        script = JS_CHECK % {"lib": LIB.as_posix(), "root": ROOT.as_posix()}
        r = subprocess.run(["node", "--input-type=module", "-e", script], input=json.dumps(jobs), capture_output=True,
                           text=True, timeout=900, check=False)
        if r.returncode != 0:
            errors.append("node failed: " + r.stderr[-2000:])
        else:
            for j, py, js in zip(jobs, pyres, json.loads(r.stdout.strip().splitlines()[-1])):
                if js.get("error"):
                    errors.append(f"{j['code']}: sql.js error: {js['error']}")
                elif not same_result((js["columns"], js["rows"]), py, j["ordered"]):
                    errors.append(f"{j['code']}: sql.js and Python sqlite3 disagree")
    return out, errors


def load(src):
    """PROBLEMS of a topic source, with its MORE_CHECKS and MORE_EQUIVALENT merged in."""
    ns = runpy.run_path(str(src))
    problems = ns["PROBLEMS"]
    by = {p.get("code"): p for p in problems}
    for code, (base, extra) in (ns.get("MORE_CHECKS") or {}).items():
        p = by[code]
        checks = list(p["checks"])
        if len(checks) < 4:
            checks.append((base, extra))
        else:
            b, e = checks[-1]
            checks[-1] = (b, f"{e}\n{extra}" if e else extra)
        p["checks"] = checks
    for code, eq in (ns.get("MORE_EQUIVALENT") or {}).items():
        by[code]["equivalent"] = {**(by[code].get("equivalent") or {}), **eq}
    return problems


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    topic, src = argv[1], argv[2]
    problems = load(src)
    out, errors = build(topic, problems)
    if errors:
        print("\n".join(errors))
        raise SystemExit(f"{len(errors)} problem(s); nothing written")
    path = CONTENT / "problems" / f"{topic}.json"
    items = []
    for p in out:
        items.append(" {\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in p.items()) + "\n }")
    path.write_text("[\n" + ",\n".join(items) + "\n]\n", encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}: {len(out)} problems")


if __name__ == "__main__":
    main(sys.argv)
