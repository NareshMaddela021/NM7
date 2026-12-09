# ruff: noqa: E501  (starter code)
"""Problem sources: one per kind of contest problem. A source checks a problem before it can be published, says what
of it a student may see (public / solution: rules.problem_view decides WHEN), and judges an answer.

  key        stored on the problem ("coding")
  check(p)   problems that stop it being saved or published (empty when fine)
  public(p)  what a student sees while the contest is live (never the hidden tests)
  solution(p) what unlocks at the end (reference solutions, explanation)
  judge(p, answer, ctx, samples_only)   -> Verdict
  validate(p, ctx)  the publish gate: every reference solution must pass every test

Registered here: "coding": stdin / stdout programs, judged through the T14 code sandbox (app/trust/code/providers.py:
mock, Judge0 or Nm7's own runner, chosen in Admin -> Vetting Trust -> Coding tasks), the same limits and the same
output comparison (providers.same_output). The program never runs on the API server. Later PRs register "sql" (an
SQLite judge), "aptitude" (multiple choice, answers server-side) and "basics" with register(...).

ctx is a Judge(provider, limits): sources never pick the sandbox themselves, so tests pass their own.
"""

from dataclasses import dataclass, field
from typing import Any, Protocol

from app.trust.code import providers as PV

LEVELS = ("easy", "medium", "hard")
LANGS = ("python", "javascript", "java", "cpp")  # the T14 sandbox languages (SQL is a source of its own later)
MIN_HIDDEN = 3
MAX_HIDDEN = 40
MAX_SAMPLES = 5
MAX_IO = 60_000  # characters per test: the runner takes at most 64 KB of input
MAX_CODE = 20_000
SHOW_OUT = 2000  # characters of a visible sample's output shown back after Run
# A verdict that is not accepted counts as a wrong submit (scoring.PENALTY each, on problems solved later), except a
# program that did not compile: nothing was judged, so it costs nothing (the kinder, common judge rule).
NOT_PENALISED = frozenset({"accepted", "compile_error"})

STARTERS = {
    "python": "import sys\n\n\ndef main():\n    data = sys.stdin.read().split()\n    # read the input, then print the answer\n\n\nmain()\n",
    "javascript": "const data = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/);\n// read the input, then print the answer\n",
    "java": "import java.util.*;\nimport java.io.*;\n\npublic class Main {\n    public static void main(String[] args) throws IOException {\n        BufferedReader in = new BufferedReader(new InputStreamReader(System.in));\n        // read the input, then print the answer\n    }\n}\n",
    "cpp": "#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    // read the input, then print the answer\n    return 0;\n}\n",
}


@dataclass
class Judge:
    provider: PV.Provider
    limits: PV.Limits = field(default_factory=PV.Limits)


@dataclass
class Verdict:
    verdict: str  # accepted | wrong | compile_error | runtime_error | time_limit | memory_limit
    passed: int
    total: int
    samples: list[dict[str, Any]] = field(default_factory=list)  # visible samples only: {passed, got, error}
    error: str = ""  # a compile or runtime error's first lines (from a visible sample only)

    @property
    def accepted(self) -> bool:
        return self.verdict == "accepted"

    @property
    def penalised(self) -> bool:
        return self.verdict not in NOT_PENALISED

    def out(self) -> dict[str, Any]:
        return {"verdict": self.verdict, "passed": self.passed, "total": self.total, "samples": self.samples,
                "error": self.error}  # fmt: skip


class Source(Protocol):
    key: str

    def check(self, p: dict[str, Any]) -> list[str]: ...

    def public(self, p: dict[str, Any]) -> dict[str, Any]: ...

    def solution(self, p: dict[str, Any]) -> dict[str, Any]: ...

    async def judge(
        self, p: dict[str, Any], answer: dict[str, Any], ctx: Judge, samples_only: bool = False
    ) -> Verdict: ...

    async def validate(self, p: dict[str, Any], ctx: Judge) -> dict[str, Any]: ...


def _io(t: dict[str, Any]) -> bool:
    return (
        isinstance(t, dict)
        and len(str(t.get("stdin") or "")) <= MAX_IO
        and 0 < len(str(t.get("expected") or "").strip()) <= MAX_IO
    )


class Coding:
    key = "coding"

    def check(self, p: dict[str, Any]) -> list[str]:
        out = []
        if not 1 <= len(str(p.get("title") or "").strip()) <= 120:
            out.append("A title (at most 120 characters) is needed.")
        if not 1 <= len(str(p.get("statement") or "").strip()) <= 8000:
            out.append("A statement (at most 8000 characters) is needed.")
        if p.get("level") not in LEVELS:
            out.append("Pick a level: easy, medium or hard.")
        if not 1 <= int(p.get("points") or 0) <= 20:
            out.append("Points must be between 1 and 20.")
        s, h = p.get("samples") or [], p.get("hidden") or []
        if not 1 <= len(s) <= MAX_SAMPLES:
            out.append(f"Add 1 to {MAX_SAMPLES} sample tests.")
        if not MIN_HIDDEN <= len(h) <= MAX_HIDDEN:
            out.append(f"Add {MIN_HIDDEN} to {MAX_HIDDEN} hidden tests.")
        if not all(_io(t) for t in [*s, *h]):
            out.append("Every test needs an expected output, and input / output of at most 60,000 characters.")
        ref = p.get("reference") or {}
        if not str(ref.get("python") or "").strip():
            out.append("A Python reference solution is needed (it is run to check the tests).")
        if any(k not in LANGS or len(str(v or "")) > MAX_CODE for k, v in ref.items()):
            out.append("Reference solutions must be in " + ", ".join(LANGS) + " and at most 20,000 characters.")
        if not str(p.get("explanation") or "").strip():
            out.append("An explanation (shown after the contest) is needed.")
        return out

    def public(self, p: dict[str, Any]) -> dict[str, Any]:
        starter = {**STARTERS, **(p.get("starter") or {})}
        return {
            "title": p["title"],
            "statement": p["statement"],
            "inputFormat": p.get("input_format") or "",
            "outputFormat": p.get("output_format") or "",
            "constraints": p.get("constraints") or "",
            "samples": [
                {"stdin": t["stdin"], "expected": t["expected"], "note": t.get("note") or ""}
                for t in p.get("samples") or []
            ],  # fmt: skip
            "languages": [{"key": k, "label": PV.LANGUAGES[k]["label"], "starter": starter[k]} for k in LANGS],
            "hiddenCount": len(p.get("hidden") or []),
        }

    def solution(self, p: dict[str, Any]) -> dict[str, Any]:
        ref = p.get("reference") or {}
        return {"solutions": {k: ref[k] for k in LANGS if ref.get(k)}, "explanation": p.get("explanation") or ""}

    def cases(self, p: dict[str, Any], samples_only: bool = False) -> list[PV.Case]:
        tests = list(p.get("samples") or []) + ([] if samples_only else list(p.get("hidden") or []))
        return [PV.Case(t.get("stdin") or "", t.get("expected") or "") for t in tests]

    async def judge(self, p: dict[str, Any], answer: dict[str, Any], ctx: Judge, samples_only: bool = False) -> Verdict:
        """Runs the code on the samples (Run) or on samples + hidden (Submit). Raises PV.ProviderDown when the sandbox
        can't be reached (nothing is counted then). Only the visible samples' outputs come back."""
        lang, code = answer.get("language"), str(answer.get("code") or "")
        cases = self.cases(p, samples_only)
        if lang not in LANGS or not code.strip():
            return Verdict("compile_error", 0, len(cases), error="Pick a language and write some code first.")
        res = await ctx.provider.run(code, lang, cases, ctx.limits)
        n_samples = len(p.get("samples") or [])
        passed, verdict, samples, error = 0, "accepted", [], ""
        for i, (c, r) in enumerate(zip(cases, res, strict=False)):
            ok = r.status == "ran" and PV.same_output(r.stdout, c.expected)
            passed += ok
            if not ok and verdict == "accepted":
                verdict = "wrong" if r.status == "ran" else r.status
            if i < n_samples:
                samples.append({"passed": ok, "got": (r.stdout or "")[:SHOW_OUT], "status": r.status})
                if not ok and not error and r.status != "ran":
                    error = (r.stderr or "")[:SHOW_OUT]
        if len(res) < len(cases) and verdict == "accepted":
            verdict = "runtime_error"
        return Verdict(verdict, passed, len(cases), samples, error)

    async def validate(self, p: dict[str, Any], ctx: Judge) -> dict[str, Any]:
        """Every reference solution against every sample and hidden test. ok only when all of them pass."""
        out: dict[str, Any] = {}
        for lang, code in (p.get("reference") or {}).items():
            if not str(code or "").strip():
                continue
            v = await self.judge(p, {"language": lang, "code": code}, ctx)
            out[lang] = {"verdict": v.verdict, "passed": v.passed, "total": v.total}
        ok = bool(out) and "python" in out and all(r["verdict"] == "accepted" for r in out.values())
        return {"ok": ok, "languages": out}


SOURCES: dict[str, Source] = {}


def register(src: Source) -> Source:
    SOURCES[src.key] = src
    return src


def get(key: str) -> Source:
    s = SOURCES.get(key)
    if not s:
        raise KeyError(f"unknown problem source {key!r}")
    return s


register(Coding())
