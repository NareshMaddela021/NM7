# SQL Practice in Pandas: the practice tables as DataFrames, running the person's solve(...) on them, and the result
# as {columns, rows} for the same comparison as SQL. The browser (engine-sql-pandas.js, in Pyodide) and the content
# builder (scripts/sql/build_dialects.py) both run this file, so both build the tables the same way.
import datetime as _nm7_dt
import json as _nm7_json
import math as _nm7_math
import sys as _nm7_sys
import traceback as _nm7_tb

import pandas as pd


def _nm7_frames(tables):
    """{name: {columns, types, rows}} -> {name: DataFrame}. REAL columns are floats even when every value is whole."""
    out = {}
    for name, t in tables.items():
        df = pd.DataFrame(t["rows"], columns=t["columns"])
        for col, ty in zip(t["columns"], t.get("types") or []):
            if str(ty).upper() == "REAL":
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
        out[name] = df
    return out


def _nm7_cell(v):
    if v is None or v is pd.NaT:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(v, bool) or type(v).__name__ == "bool_":
        return 1 if v else 0
    if isinstance(v, pd.Timestamp) or isinstance(v, _nm7_dt.datetime):
        ts = pd.Timestamp(v)
        return ts.strftime("%Y-%m-%d") if ts == ts.normalize() else ts.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, _nm7_dt.date):
        return v.isoformat()
    if isinstance(v, pd.Timedelta):
        days = v.total_seconds() / 86400
        return int(days) if days == int(days) else days
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            v = v.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(v, float):
        return v if _nm7_math.isfinite(v) else str(v)
    if isinstance(v, (int, str)):
        return v
    return str(v)


def _nm7_result(r):
    """A DataFrame (or Series, or one value) -> {columns, rows, indexed}. The index is not part of the result."""
    if isinstance(r, pd.Series):
        r = r.to_frame()
    if not isinstance(r, pd.DataFrame):
        if isinstance(r, (list, tuple, dict)) or r is None:
            return {"error": f"solve returned {type(r).__name__}, not a DataFrame. Return a DataFrame."}
        r = pd.DataFrame({"value": [r]})
    indexed = not isinstance(r.index, pd.RangeIndex) and any(n is not None for n in r.index.names)
    rows = [[_nm7_cell(v) for v in row] for row in r.itertuples(index=False, name=None)]
    return {"columns": [str(c) for c in r.columns], "rows": rows, "indexed": indexed}


def _nm7_error(e):
    line = 0
    for fr in _nm7_tb.extract_tb(e.__traceback__):
        if fr.filename == "solution.py":
            line = fr.lineno
    if isinstance(e, SyntaxError) and e.filename == "solution.py":
        line = e.lineno or line
    msg = f"{type(e).__name__}: {e}"
    return f"Line {line}: {msg}" if line else msg


def _nm7_solve(code, names, frames):
    """Runs code (which defines solve) on copies of the tables, in this order. -> {columns, rows, indexed} | {error}."""
    scope = {"pd": pd, "__name__": "solution"}
    try:
        exec(compile(code, "solution.py", "exec"), scope)  # noqa: S102 - the person's own code, in their browser
    except BaseException as e:  # noqa: BLE001
        return {"error": _nm7_error(e)}
    f = scope.get("solve")
    if not callable(f):
        return {"error": "Write a function solve(...) that takes the tables and returns a DataFrame."}
    try:
        return _nm7_result(f(*[frames[n].copy() for n in names]))
    except BaseException as e:  # noqa: BLE001
        return {"error": _nm7_error(e)}


def _nm7_check(job_json):
    """Browser entry: {runs: [{tables}], names, answer, user} -> JSON [{expected, got}]."""
    job = _nm7_json.loads(job_json)
    out = []
    for run in job["runs"]:
        frames = _nm7_frames(run["tables"])
        out.append({"expected": _nm7_solve(job["answer"], job["names"], frames), "got": _nm7_solve(job["user"], job["names"], frames)})
    _nm7_sys.stdout.flush()
    return _nm7_json.dumps(out)
