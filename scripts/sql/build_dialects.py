#!/usr/bin/env python3
"""Builds the PostgreSQL and Pandas answers of one SQL Practice topic, checking each against the SQLite answer.

    python3 scripts/sql/build_dialects.py <topic-id> scripts/sql/dialects/<topic-id>.py

The topic must already be built (frontend/src/content/sql/problems/<topic-id>.json). The source defines ANSWERS,
{code: {...}} with one entry for each of the topic's 50 problems:
    postgres: the model answer in PostgreSQL (run on the PostgreSQL tables: lib/sql/pgcore.js pgSchema, so *_date /
              *_on columns are DATE, *_time / *_at are TIMESTAMP and REAL is NUMERIC)
    pandas:   Python defining solve(<one DataFrame per table, named like the problem's tables, in that order>) that
              returns a DataFrame (the index is ignored; column names need not match)
  optional:
    pg_checks {check number (1 = the first hidden check): extra SQL for PostgreSQL}, when a check's extra SQL uses
              SQLite-only syntax
    pandas_note  one line shown under the Pandas answer (e.g. for statement problems: what solve should return)
    pandas_equivalent {mutant description: why it gives the same answer on any data}
    round_ok {"tolerance": 0.01, "reason": "..."}: numbers may differ from SQLite by up to the tolerance in this
              problem (only for a ROUND of a value exactly halfway, where SQLite's floating point rounds the other way
              than exact decimals; in the app each dialect is judged against its own model answer). Counted in the report.
    pandas_not_caught {mutant description: why the shared hidden rows can't catch it} (only when it is a real
              difference the SQL problem's data does not cover; counted in the report, never silent)

Checks (nothing is written unless all pass), on the visible rows and every hidden run of each problem:
  - the PostgreSQL answer (PGlite, the app's own engine, through node) gives the SQLite answer's result
  - the Pandas answer (lib/sql/pandas_harness.py, the same code the browser runs in Pyodide) gives the same result
  - a solve() that returns the visible result as a fixed DataFrame fails at least one hidden run
  - mutants of the Pandas answer (< vs <=, > vs >=, ascending flipped, inner vs left merge, nunique vs count,
    count vs size, drop_duplicates removed, head/nlargest/nsmallest +1, keep first vs last, days +-1) all give a
    wrong answer somewhere, unless listed in pandas_equivalent
Results compare as in the app (lib/sql/sqlcore.js sameResult): same number of columns, every value equal (numbers
within 1e-6), row order only when the problem is ordered.
"""

import json
import re
import runpy
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_topic as bt

ROOT = bt.ROOT
CONTENT = bt.CONTENT
HARNESS = ROOT / "frontend/src/lib/sql/pandas_harness.py"
H = runpy.run_path(str(HARNESS))

PG_CHECK = r"""
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pgRunAll, pgParsers } from '%(lib)s/pgcore.js';
const require = createRequire('%(root)s/frontend/package.json');
const { PGlite, types } = await import(require.resolve('@electric-sql/pglite'));
const db = await PGlite.create();
const parsers = pgParsers(types);
const jobs = JSON.parse(readFileSync(0, 'utf8'));
const out = [];
for (const j of jobs) {
  const t = Date.now();
  out.push(await pgRunAll(db, j.setup, j.sql, j.after, { parsers, tables: j.tables }));
  if (Date.now() - t > 5000) out[out.length - 1] = { error: 'took more than 5 seconds' };
}
console.log(JSON.stringify(out));
"""


PG_TIMESTAMPS = ["added_on"]  # as in lib/sql/pgcore.js


def pg_schema(schema):
    """Mirrors lib/sql/pgcore.js pgSchema (a test checks the two agree)."""

    def typed(m):
        col = m.group(1)
        if col in PG_TIMESTAMPS or re.search(r"_(?:time|at)$", col):
            return f"{col} TIMESTAMP"
        return f"{col} DATE" if re.search(r"_(?:date|on)$", col) else m.group(0)

    return re.sub(r"\b(\w+)\s+TEXT\b", typed, re.sub(r"\bREAL\b", "NUMERIC", schema))


def pg_setup(ds, base, extra):
    rows = ds["visible"] if base == "visible" else ds["hidden"][base]
    return f"{pg_schema(ds['schema'])}\n{rows}\n{extra or ''}"


def tables_of(setup, names):
    """The problem's tables after setup, as the browser sends them to Pandas: {name: {columns, types, rows}}."""
    import sqlite3

    db = sqlite3.connect(":memory:")
    try:
        db.executescript(setup)
        out = {}
        for n in names:
            info = db.execute(f"SELECT name, type FROM pragma_table_info('{n}')").fetchall()
            rows = [list(r) for r in db.execute(f'SELECT * FROM "{n}"').fetchall()]
            out[n] = {"columns": [i[0] for i in info], "types": [i[1] for i in info], "rows": rows}
        return out
    finally:
        db.close()


def same_tol(got, exp, ordered, tol):
    """bt.same_result, with numbers allowed to differ by up to tol (round_ok)."""
    if not tol:
        return bt.same_result(got, exp, ordered)
    (gc, gr), (ec, er) = got, exp
    if len(gc) != len(ec) or len(gr) != len(er):
        return False
    if not ordered:
        gr, er = sorted(gr, key=bt.key), sorted(er, key=bt.key)

    def cell(a, b):
        x, y = bt.as_num(a), bt.as_num(b)
        return abs(x - y) <= tol + 1e-9 if x is not None and y is not None else bt.same_cell(a, b)

    return all(len(a) == len(b) and all(cell(x, y) for x, y in zip(a, b)) for a, b in zip(gr, er))


def pandas_mutants(code):
    m = []

    def each(pattern, repl, kind):
        for x in re.finditer(pattern, code):
            r = repl(x)
            if r is not None:
                m.append((f"{kind}: {x.group(0).strip()} -> {r.strip()} at {x.start()}", code[: x.start()] + r + code[x.end():]))

    each(r"(?<![<>=!])<(?![<=])", lambda x: "<=", "cmp")
    each(r"<=", lambda x: "<", "cmp")
    each(r"(?<![<>=!-])>(?![>=])", lambda x: ">=", "cmp")
    each(r">=", lambda x: ">", "cmp")
    each(r"ascending\s*=\s*True", lambda x: "ascending=False", "order")
    each(r"ascending\s*=\s*False", lambda x: "ascending=True", "order")
    each(r"how\s*=\s*([\"'])inner\1", lambda x: 'how="left"', "merge")
    each(r"how\s*=\s*([\"'])left\1", lambda x: 'how="inner"', "merge")
    each(r"\.nunique\(\)", lambda x: ".count()", "count")
    each(r"\.count\(\)", lambda x: ".size()", "count")
    each(r"\.drop_duplicates\([^()]*\)", lambda x: "", "distinct")
    each(r"\.(head|nlargest|nsmallest)\((\d+)", lambda x: f".{x.group(1)}({int(x.group(2)) + 1}", "limit")
    each(r"keep\s*=\s*([\"'])first\1", lambda x: 'keep="last"', "keep")
    each(r"keep\s*=\s*([\"'])last\1", lambda x: 'keep="first"', "keep")
    each(r"days\s*=\s*(\d+)", lambda x: f"days={int(x.group(1)) + 1}", "date")
    each(r"days\s*=\s*(\d+)", lambda x: f"days={int(x.group(1)) - 1}" if int(x.group(1)) > 0 else None, "date")
    seen, out = set(), []
    for d, s in m:
        if s not in seen and s != code:
            seen.add(s)
            out.append((d, s))
    return out


def solve_names(code):
    m = re.search(r"^def\s+solve\s*\(([^)]*)\)", code, re.MULTILINE)
    return [a.strip().split("=")[0].split(":")[0].strip() for a in m.group(1).split(",") if a.strip()] if m else None


def build(topic, answers):
    problems = json.loads((CONTENT / "problems" / f"{topic}.json").read_text(encoding="utf-8"))
    errors, out, jobs, meta, not_caught, round_ok = [], {}, [], [], [], []
    want = [p["code"] for p in problems]
    if sorted(answers) != sorted(want):
        missing = [c for c in want if c not in answers]
        extra = [c for c in answers if c not in want]
        errors.append(f"ANSWERS must have every code once; missing {missing}, unknown {extra}")
    cache = {}
    for p in problems:
        c = p["code"]
        a = answers.get(c)
        if not a:
            continue
        if not a.get("postgres") or not a.get("pandas"):
            errors.append(f"{c}: needs postgres and pandas")
            continue
        if bt.BANNED.search(json.dumps(a, ensure_ascii=False)):
            errors.append(f"{c}: names an outside site or banned word")
        names = solve_names(a["pandas"])
        if names != p["tables"]:
            errors.append(f"{c}: Pandas answer must be def solve({', '.join(p['tables'])}): (got {names})")
            continue
        if p["dataset"] not in cache:
            cache[p["dataset"]] = bt.dataset(p["dataset"])
        ds = cache[p["dataset"]]
        runs = [("visible", "")] + [(ch["base"], ch["extra"]) for ch in p["checks"]]
        ordered, after = bool(p.get("ordered")), p.get("after")
        tol = float((a.get("round_ok") or {}).get("tolerance") or 0)
        if tol:
            if not (a["round_ok"].get("reason") and tol <= 0.01):
                errors.append(f"{c}: round_ok needs a reason and a tolerance of at most 0.01")
            round_ok.append(f"{c}: {a['round_ok'].get('reason')}")
        pg_extra = {int(k): v for k, v in (a.get("pg_checks") or {}).items()}
        exp, frames_list = [], []
        for k, (b, e) in enumerate(runs):
            setup = bt.setup_sql(ds, b, e)
            exp.append(bt.run(setup, p["answer"], after))
            frames_list.append(H["_nm7_frames"](tables_of(setup, p["tables"])))
            jobs.append({"setup": pg_setup(ds, b, pg_extra.get(k, e)), "sql": a["postgres"], "after": after, "tables": p["tables"]})
        meta.append((c, len(runs), exp, ordered, tol))
        # Pandas: the answer, a hard-coded copy, and mutants
        got = [H["_nm7_solve"](a["pandas"], p["tables"], f) for f in frames_list]
        for k, (g, x) in enumerate(zip(got, exp)):
            if g.get("error"):
                errors.append(f"{c} run {k}: Pandas error: {g['error']}")
            elif not same_tol((g["columns"], g["rows"]), x, ordered, tol):
                errors.append(f"{c} run {k}: Pandas gives {g['columns']} {g['rows'][:5]}, SQLite gives {x[0]} {x[1][:5]}")
        vis = exp[0]
        fixed = f"def solve({', '.join(p['tables'])}):\n    return pd.DataFrame({json.dumps(vis[1])}, columns={json.dumps([f'c{i}' for i in range(len(vis[0]))])})\n"
        if all(not g.get("error") and bt.same_result((g["columns"], g["rows"]), x, ordered)
               for g, x in zip([H["_nm7_solve"](fixed, p["tables"], f) for f in frames_list], exp)):
            errors.append(f"{c}: a solve() that returns the visible answer as a fixed table passes every run")
        eq = a.get("pandas_equivalent") or {}
        nc = a.get("pandas_not_caught") or {}
        for desc, mcode in pandas_mutants(a["pandas"]):
            key = desc.rsplit(" at ", 1)[0]
            if key in eq or desc in eq:
                continue
            if key in nc or desc in nc:
                not_caught.append(f"{c}: {key}")
                continue
            killed = False
            for f, x in zip(frames_list, exp):
                g = H["_nm7_solve"](mcode, p["tables"], f)
                if g.get("error") or not bt.same_result((g["columns"], g["rows"]), x, ordered):
                    killed = True
                    break
            if not killed:
                errors.append(f"{c}: Pandas mutant survives (list it in pandas_equivalent with the reason if it is truly the same): {key}")
        entry = {"postgres": a["postgres"], "pandas": a["pandas"]}
        if pg_extra:
            entry["pgChecks"] = {str(k): v for k, v in pg_extra.items()}
        if a.get("pandas_note"):
            entry["pandasNote"] = a["pandas_note"]
        out[p["id"]] = entry
    if jobs:
        script = PG_CHECK % {"lib": bt.LIB.as_posix(), "root": ROOT.as_posix()}
        r = subprocess.run(["node", "--input-type=module", "-e", script], input=json.dumps(jobs), capture_output=True,
                           text=True, timeout=1800, check=False)
        if r.returncode != 0:
            errors.append("node (PGlite) failed: " + r.stderr[-2000:])
        else:
            res = json.loads(r.stdout.strip().splitlines()[-1])
            i = 0
            for c, n, exp, ordered, tol in meta:
                for k in range(n):
                    g = res[i]
                    i += 1
                    if g.get("error"):
                        errors.append(f"{c} run {k}: PostgreSQL error: {g['error']}")
                    elif not same_tol((g["columns"], g["rows"]), exp[k], ordered, tol):
                        errors.append(f"{c} run {k}: PostgreSQL gives {g['rows'][:5]}, SQLite gives {exp[k][1][:5]}")
    return out, errors, not_caught + [f"rounding: {x}" for x in round_ok]


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    topic, src = argv[0], Path(argv[1])
    out, errors, not_caught = build(topic, runpy.run_path(str(src))["ANSWERS"])
    if errors:
        print("\n".join(errors))
        raise SystemExit(f"{len(errors)} problem(s); nothing written")
    dest = CONTENT / "dialects" / f"{topic}.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {dest.relative_to(ROOT)}: {len(out)} problems, PostgreSQL and Pandas agree with SQLite on every run; "
          f"Pandas mutants the data can't catch: {len(not_caught)}")
    for x in not_caught:
        print("  not caught:", x)


if __name__ == "__main__":
    main(sys.argv[1:])
