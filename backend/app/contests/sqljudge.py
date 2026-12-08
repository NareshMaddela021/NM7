"""The SQL Challenge's server-side judge: one student query on one dataset in a throwaway SQLite database, then the
result compared with the reference query's on the same dataset.

Why SQLite in the API process. SQL practice and the SQL questions in mock tests run in the browser (sql.js, SQLite as
WebAssembly), which is fine for practice but can't decide a contest: the browser's verdict could be forged. The T14
code sandbox lists an "sql" language, but only Judge0 runs it (Nm7's runner has no SQL and the mock sandbox runs
nothing), so a contest would depend on which sandbox Admin picked. A query is not a program: SQLite gives the
tools to run one locked down, so the safest server-side choice is SQLite here, with every lever pulled:

  * a fresh in-memory database per run, built from the problem's schema and one dataset (server data, trusted);
    nothing on disk, temp_store in memory, nothing shared between runs
  * PRAGMA query_only and an authorizer that allows only SELECT, reading columns and plain functions: no writes, no
    PRAGMA, no ATTACH, no transactions, no recursive CTEs (a runaway recursion is the one way a short query can eat
    memory fast), and a deny list of functions that touch files or extensions
  * exactly one statement (sqlite3 refuses a second one)
  * a wall-clock limit (a progress handler interrupts the query: WALL_S), length limits on the SQL, strings, columns,
    expression depth and compound selects, and at most MAX_ROWS rows read back
  * SQLite's process-wide hard heap limit (HEAP_MB): a query that would need more memory fails instead
  * at most RUNNERS queries at once, each in a worker thread so the event loop never waits on SQLite; when all are
    busy for BUSY_WAIT_S the run is refused as "judge busy" (raised as the T14 ProviderDown: nothing is counted)

Comparison (same rules as SQL practice, frontend/src/lib/sql/sqlcore.js sameResult): the same number of columns
(names don't matter) and rows; cells match when both are NULL, both are numbers (or numeric text) within 1e-6, or
the same text; row order matters only when the problem says "ordered".
"""

import math
import re
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from typing import Any

WALL_S = 2.0
MAX_ROWS = 1000
SHOW_ROWS = 50  # rows of a visible sample's result shown back
MAX_SQL = 10_000
HEAP_MB = 64
RUNNERS = 2
BUSY_WAIT_S = 10.0
PROGRESS_EVERY = 2000  # SQLite VM steps between clock checks

# sqlite3 authorizer action codes (sqlite.org/c3ref/c_alter_table.html)
_READ, _SELECT, _FUNCTION, _RECURSIVE = 20, 21, 31, 33
_ALLOWED = {_READ, _SELECT, _FUNCTION}
DENIED_FUNCTIONS = frozenset({"load_extension", "readfile", "writefile", "edit", "fts3_tokenizer", "zeroblob",
                              "randomblob", "sqlite_compileoption_get", "sqlite_offset"})  # fmt: skip

_slots = threading.BoundedSemaphore(RUNNERS)
_NUM = re.compile(r"^\s*[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?\s*$")


class SqlBusy(Exception):
    """Every runner is busy: nothing was judged."""


@dataclass
class Outcome:
    status: str  # ok | error | time_limit | denied | too_many_rows
    columns: list[str] = field(default_factory=list)
    rows: list[list[Any]] = field(default_factory=list)
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"

    def show(self, n: int = SHOW_ROWS) -> dict[str, Any]:
        if not self.ok:
            return {"error": self.error or self.status}
        return {"columns": self.columns, "rows": self.rows[:n], "total": len(self.rows)}


def _authorizer(action: int, arg1: str | None, arg2: str | None, _db: str | None, _trigger: str | None) -> int:
    if action not in _ALLOWED:
        return sqlite3.SQLITE_DENY
    if action == _FUNCTION and (arg2 or "").lower() in DENIED_FUNCTIONS:
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _cell(v: Any) -> Any:
    if isinstance(v, bytes):
        return f"[{len(v)} bytes]"
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def _limits(con: sqlite3.Connection) -> None:
    con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    con.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL)
    con.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 100)
    con.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 100)
    con.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 20)
    con.setlimit(sqlite3.SQLITE_LIMIT_LIKE_PATTERN_LENGTH, 1000)
    con.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
    con.setlimit(sqlite3.SQLITE_LIMIT_TRIGGER_DEPTH, 1)


def clean(query: str) -> str:
    """The query without trailing semicolons and blank space (one statement is run)."""
    q = str(query or "").strip()
    while q.endswith(";"):
        q = q[:-1].rstrip()
    return q


def run(schema: str, setup: str, query: str, *, wall_s: float = WALL_S, trusted: bool = False) -> Outcome:
    """Runs one query on a fresh database made from schema + setup. Blocking: call it in a worker thread (judge)."""
    q = clean(query)
    if not q:
        return Outcome("error", error="Write a query first.")
    if len(q) > MAX_SQL:
        return Outcome("error", error=f"A query can be at most {MAX_SQL:,} characters.")
    con = sqlite3.connect(":memory:", isolation_level=None)
    try:
        con.execute(f"PRAGMA hard_heap_limit = {HEAP_MB * 1024 * 1024}")
        con.execute("PRAGMA temp_store = MEMORY")
        con.executescript(f"{schema or ''}\n{setup or ''}")  # the problem's own data: trusted
        con.execute("PRAGMA query_only = ON")
        if not trusted:
            _limits(con)
            con.set_authorizer(_authorizer)
        deadline = time.monotonic() + wall_s
        con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, PROGRESS_EVERY)
        try:
            cur = con.execute(q)
            if cur.description is None:
                return Outcome("denied", error="Only a SELECT query is judged here.")
            cols = [d[0] for d in cur.description]
            rows = cur.fetchmany(MAX_ROWS + 1)
        except sqlite3.DatabaseError as e:
            msg = str(e)
            if "interrupted" in msg:
                return Outcome("time_limit", error=f"Your query took longer than {wall_s:g} seconds and was stopped.")
            if "not authorized" in msg or "prohibited" in msg or "readonly" in msg:
                return Outcome("denied", error="Only a read-only SELECT query is allowed (no changes, PRAGMA, ATTACH "
                                               "or recursive CTEs).")  # fmt: skip
            return Outcome("error", error=msg[:300])
        except (sqlite3.Warning, sqlite3.ProgrammingError) as e:
            return Outcome("error", error=str(e)[:300])
        except MemoryError:
            return Outcome("error", error="Your query needed too much memory.")
        if len(rows) > MAX_ROWS:
            return Outcome("too_many_rows", cols, [], f"Your query returned more than {MAX_ROWS} rows.")
        return Outcome("ok", cols, [[_cell(v) for v in r] for r in rows])
    finally:
        con.close()


def run_guarded(schema: str, setup: str, query: str, *, wall_s: float = WALL_S) -> Outcome:
    """run() under the RUNNERS limit (blocking). Raises SqlBusy when no runner frees up in time."""
    if not _slots.acquire(timeout=BUSY_WAIT_S):
        raise SqlBusy("every SQL runner is busy")
    try:
        return run(schema, setup, query, wall_s=wall_s)
    finally:
        _slots.release()


def tables(schema: str, setup: str) -> list[dict[str, Any]]:
    """Every table of a dataset with its columns and rows (the problem's own data; for the statement)."""
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(f"{schema or ''}\n{setup or ''}")
        q = "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid"
        names = [r[0] for r in con.execute(q)]
        out = []
        for n in names:
            info = con.execute(f'PRAGMA table_info("{n}")').fetchall()
            rows = con.execute(f'SELECT * FROM "{n}"').fetchall()
            out.append({"name": n, "columns": [c[1] for c in info], "types": [c[2] for c in info],
                        "rows": [[_cell(v) for v in r] for r in rows]})  # fmt: skip
        return out
    finally:
        con.close()


# --- comparison (as SQL practice: sqlcore.js) -----------------------------------------------------------------------


def as_num(v: Any) -> float | None:
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, int | float):
        return float(v) if math.isfinite(v) else None
    if isinstance(v, str) and _NUM.match(v):
        return float(v)
    return None


def same_cell(a: Any, b: Any) -> bool:
    if a is None or b is None:
        return a is None and b is None
    x, y = as_num(a), as_num(b)
    if x is not None and y is not None:
        return abs(x - y) <= 1e-6 * max(1.0, abs(x), abs(y))
    return str(a) == str(b)


def _key(row: list[Any]) -> str:
    out = []
    for v in row:
        if v is None:
            out.append("0")
            continue
        n = as_num(v)
        out.append(f"1{float(f'{n:.6g}')!r}" if n is not None else f"2{v}")
    return "\x01".join(out)


def same_result(got: Outcome, exp: Outcome, ordered: bool = False) -> bool:
    if not got.ok or not exp.ok:
        return False
    if len(got.columns) != len(exp.columns) or len(got.rows) != len(exp.rows):
        return False
    g = got.rows if ordered else sorted(got.rows, key=_key)
    e = exp.rows if ordered else sorted(exp.rows, key=_key)
    pairs = zip(g, e, strict=True)
    return all(len(a) == len(b) and all(same_cell(x, y) for x, y in zip(a, b, strict=True)) for a, b in pairs)
