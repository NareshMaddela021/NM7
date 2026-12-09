"""The SQL Challenge (contest PR C2): every 2nd Saturday, 8:00-9:00 pm IST, 4 SQL problems, scored like the Weekly
Coding Contest ("solved_time": the problem's points when solved, ties by time, +5 minutes per wrong submit on a
problem solved later). It plugs into the contest core with its extension points only:

  Fortnightly       a Weekly slot that runs on alternate weeks, counted from a fixed anchor day
  SQL_SLOT          Saturday 20:00 IST for 60 minutes, on the anchor's weeks (the first one: Saturday 19 Dec 2026)
  Sql               the "sql" problem source (sources.register): SQLite queries judged ON THE SERVER (sqljudge.py) on
                    the problem's sample and hidden datasets against its reference query; the publish gate (validate)
                    runs the reference on every dataset
  SQL               the kind (kinds.register)

"Every 2nd Saturday" means alternate Saturdays (fortnightly), not "the 2nd Saturday of the month": nothing in the repo
words it either way, and alternate Saturdays give a steady rhythm (26 a year, never two in a row, never a 5-week gap)
that a test can pin from one anchor day. To move the rhythm, change ANCHOR to another Saturday.

A problem (contest_problems, source "sql"):
  title, statement, level, points        as a coding problem
  schema                                 CREATE TABLE statements (SQLite)
  samples   [{name, setup, note?}]       visible datasets: INSERT statements; their tables and rows are shown and Run
                                         answers with your rows next to the expected ones
  hidden    [{name, setup}]              hidden datasets (Submit only; never leave the server)
  ordered                                row order counts (the statement asks for an ORDER BY)
  reference {sql}                        the reference query (unlocks after the end with the explanation)
  explanation

Verdicts: accepted; wrong (a different result: a wrong submit, +5 minutes if solved later); time_limit (also
penalised); compile_error for an SQL error or a query that isn't a read-only SELECT (free, like a program that doesn't
compile: nothing was judged).
"""

import asyncio
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from app.contests import kinds as K
from app.contests import sources as SR
from app.contests import sqljudge as J
from app.contests.schedule import Weekly, utc
from app.core.time import IST
from app.trust.code import providers as PV

MIN_HIDDEN = 2
MAX_HIDDEN = 12
MAX_SAMPLES = 3
MAX_SETUP = 60_000
STARTER = "-- Write your SQL here (SQLite)\n"


@dataclass(frozen=True)
class Fortnightly(Weekly):
    """A Weekly slot on alternate weeks: the weeks a whole number of fortnights from `anchor` (an IST day on the slot's
    weekday). Days before the anchor follow the same rhythm."""

    anchor: date = date(2026, 12, 19)

    def on(self, d: date) -> bool:
        return d.weekday() == self.weekday and (d - self.anchor).days % 14 == 0

    def at(self, day: str | date) -> tuple[datetime, datetime]:
        d = date.fromisoformat(day) if isinstance(day, str) else day
        if d.weekday() == self.weekday and not self.on(d):
            raise ValueError(f"{d} is an off week of the slot")
        return super().at(d)

    def next_start(self, at: datetime) -> tuple[datetime, datetime]:
        t = utc(at)
        d = t.astimezone(IST).date()
        d += timedelta(days=(self.weekday - d.weekday()) % 7)
        while True:  # at most three steps: this week, next week, the week after
            if self.on(d):
                start, end = self.at(d)
                if start >= t:
                    return start, end
            d += timedelta(days=7)


ANCHOR = date(2026, 12, 19)  # Saturday: the first SQL Challenge
SQL_SLOT = Fortnightly(weekday=5, hour=20, minute=0, minutes=60, anchor=ANCHOR)  # alternate Saturdays 8-9 pm IST


def _rows_ok(t: Any) -> bool:
    return isinstance(t, dict) and 0 < len(str(t.get("setup") or "")) <= MAX_SETUP


class Sql:
    key = "sql"
    sandbox = False  # judged on this server (sqljudge.py): Validate needs no code sandbox
    lang = "sql"

    def check(self, p: dict[str, Any]) -> list[str]:
        out = []
        if not 1 <= len(str(p.get("title") or "").strip()) <= 120:
            out.append("A title (at most 120 characters) is needed.")
        if not 1 <= len(str(p.get("statement") or "").strip()) <= 8000:
            out.append("A statement (at most 8000 characters) is needed.")
        if p.get("level") not in SR.LEVELS:
            out.append("Pick a level: easy, medium or hard.")
        if not 1 <= int(p.get("points") or 0) <= 20:
            out.append("Points must be between 1 and 20.")
        if not 1 <= len(str(p.get("schema") or "").strip()) <= MAX_SETUP:
            out.append("The tables (CREATE TABLE statements) are needed.")
        s, h = p.get("samples") or [], p.get("hidden") or []
        if not 1 <= len(s) <= MAX_SAMPLES:
            out.append(f"Add 1 to {MAX_SAMPLES} sample datasets.")
        if not MIN_HIDDEN <= len(h) <= MAX_HIDDEN:
            out.append(f"Add {MIN_HIDDEN} to {MAX_HIDDEN} hidden datasets.")
        if not all(_rows_ok(t) for t in [*s, *h]):
            out.append(f"Every dataset needs its rows (INSERT statements, at most {MAX_SETUP:,} characters).")
        ref = str((p.get("reference") or {}).get("sql") or "")
        if not ref.strip() or len(ref) > J.MAX_SQL:
            out.append("A reference query is needed (it is run on every dataset to check them).")
        if not str(p.get("explanation") or "").strip():
            out.append("An explanation (shown after the contest) is needed.")
        return out

    def public(self, p: dict[str, Any]) -> dict[str, Any]:
        samples = p.get("samples") or []
        return {
            "title": p["title"],
            "statement": p["statement"],
            "tables": J.tables(p.get("schema") or "", samples[0]["setup"]) if samples else [],
            "samples": [
                {"name": t.get("name") or f"Sample {i + 1}", "note": t.get("note") or ""} for i, t in enumerate(samples)
            ],  # fmt: skip
            "ordered": bool(p.get("ordered")),
            "languages": [{"key": self.lang, "label": PV.LANGUAGES["sql"]["label"], "starter": STARTER}],
            "hiddenCount": len(p.get("hidden") or []),
        }

    def solution(self, p: dict[str, Any]) -> dict[str, Any]:
        ref = (p.get("reference") or {}).get("sql") or ""
        return {"solutions": {self.lang: ref} if ref else {}, "explanation": p.get("explanation") or ""}

    def datasets(self, p: dict[str, Any], samples_only: bool = False) -> list[dict[str, Any]]:
        return list(p.get("samples") or []) + ([] if samples_only else list(p.get("hidden") or []))

    def _judge_sync(self, p: dict[str, Any], query: str, samples_only: bool, wall_s: float) -> SR.Verdict:
        schema, ref = p.get("schema") or "", (p.get("reference") or {}).get("sql") or ""
        sets = self.datasets(p, samples_only)
        n_samples = len(p.get("samples") or [])
        ordered = bool(p.get("ordered"))
        passed, verdict, shown, error = 0, "accepted", [], ""
        for i, ds in enumerate(sets):
            got = J.run_guarded(schema, ds["setup"], query, wall_s=wall_s)
            exp = J.run(schema, ds["setup"], ref, wall_s=max(wall_s, J.WALL_S), trusted=True)
            ok = J.same_result(got, exp, ordered)
            passed += ok
            if not ok and verdict == "accepted":
                verdict = {"ok": "wrong", "too_many_rows": "wrong", "time_limit": "time_limit"}.get(
                    got.status, "compile_error"
                )
            if not got.ok and not error and got.status != "too_many_rows":
                error = got.error  # an SQL error says nothing about a hidden dataset's rows
            if i < n_samples:
                shown.append({"passed": ok, "name": ds.get("name") or f"Sample {i + 1}", "got": got.show(),
                              "expected": exp.show()})  # fmt: skip
        return SR.Verdict(verdict, passed, len(sets), shown, error)

    async def judge(
        self, p: dict[str, Any], answer: dict[str, Any], ctx: SR.Judge | None = None, samples_only: bool = False
    ) -> SR.Verdict:
        """Run (samples_only): the sample datasets, with the rows shown. Submit: samples + hidden; only how many
        passed and the samples' rows come back. Raises PV.ProviderDown when every runner is busy (nothing counted)."""
        code = str(answer.get("code") or "")
        lang = answer.get("language") or self.lang
        n = len(self.datasets(p, samples_only))
        if lang not in (self.lang, "sqlite") or not J.clean(code):
            return SR.Verdict("compile_error", 0, n, error="Write a query first.")
        wall = ctx.limits.wall_s if ctx else J.WALL_S
        try:
            return await asyncio.to_thread(self._judge_sync, p, code, samples_only, min(wall, J.WALL_S))
        except J.SqlBusy as e:
            raise PV.ProviderDown(str(e)) from None

    async def validate(self, p: dict[str, Any], ctx: SR.Judge | None = None) -> dict[str, Any]:
        """The publish gate: the problem passes check(); the reference query runs read-only on every dataset and
        returns at least one row on each; the sample and hidden datasets don't all give the same result (so a query
        that ignores the data can't pass); and any stored `expected` rows match."""
        issues = self.check(p)
        if issues:
            return {"ok": False, "issues": issues, "languages": {}}
        ref = (p.get("reference") or {}).get("sql") or ""
        results = []
        for ds in self.datasets(p):
            o = await asyncio.to_thread(J.run_guarded, p.get("schema") or "", ds["setup"], ref)
            if not o.ok:
                issues.append(f"The reference query fails on {ds.get('name') or 'a dataset'}: {o.error}")
            elif not o.rows:
                issues.append(f"The reference query returns no rows on {ds.get('name') or 'a dataset'}.")
            elif "expected" in ds and not J.same_result(o, J.Outcome("ok", o.columns, ds["expected"]),
                                                        bool(p.get("ordered"))):  # fmt: skip
                issues.append(f"The reference result on {ds.get('name') or 'a dataset'} isn't the stored one.")
            results.append(o)
        if len(results) > 1 and all(r.ok and J.same_result(r, results[0], True) for r in results[1:]):
            issues.append("Every dataset gives the same result: make the hidden datasets differ.")
        v = await self.judge(p, {"language": self.lang, "code": ref}, ctx)
        ok = not issues and v.accepted
        return {"ok": ok, "issues": issues, "languages": {self.lang: {"verdict": v.verdict, "passed": v.passed,
                                                                      "total": v.total}}}  # fmt: skip


SOURCE = SR.register(Sql())


def _title(day: str) -> str:
    d = date.fromisoformat(day)
    return f"SQL Challenge, {d.day} {d:%b} {d.year}"


SQL = K.register(
    K.Kind(
        key="sql",
        label="SQL Challenge",
        source="sql",
        scoring="solved_time",
        schedule=SQL_SLOT,
        minutes=SQL_SLOT.minutes,
        problems=4,
        title=_title,
        extra={"page": "sql", "every": "Every 2nd Saturday, 8:00-9:00 pm IST", "anchor": ANCHOR.isoformat()},
    )
)
