# ruff: noqa: E501  (starter code)
"""The "basics" problem source (the Beginner Contest, beginner.py): a whole program that reads its input and prints
its answer, like a Programming basics practice problem (#511 / #512), judged on the server.

  judging      through the same T14 sandbox path as the core's "coding" source (sources.Judge(provider, limits):
               app/trust/code/providers.py, mock / Judge0 / Nm7's own runner, chosen in Admin). The program never runs
               on the API server and the hidden tests never leave it.
  compare      the Programming basics rule (scripts/basics/build.py compare and frontend/src/lib/coding/stdio.js
               compareOutput, tested against scripts/basics/compare_cases.json): spaces and tabs at the ends of lines
               and ONE final new line are ignored, a second final new line is a real blank line, and the check is
               case-sensitive. Stricter than the coding source's same_output (which drops every trailing blank line),
               so a beginner learns the exact-output habit the practice pages teach.
  messages     the same plain sentences as practice ("Expected 3 lines but you printed 2 lines. Line 3 should be
               "c"."), for the visible samples only. A hidden test that fails says only that a hidden test failed,
               never its input or output.
  levels       easy or medium only: no Hard problem can be saved or published in a basics contest.
  languages    the sandbox's languages: Python, JavaScript, Java and C++. Practice also offers C, but the T14 sandbox
               has no C (providers.LANGUAGES), so a contest cannot judge it on the server; C is left out rather than
               judged differently.
"""

import re
from dataclasses import dataclass
from typing import Any

from app.contests import sources as SR
from app.trust.code import providers as PV

LEVELS = ("easy", "medium")  # no Hard
LANGS = SR.LANGS  # python, javascript, java, cpp: what the sandbox runs
MAX_POINTS = 10
HIDDEN_FAILED = "Your program passed the sample tests but not every hidden test. Check the edge cases the statement mentions (the smallest and largest values, and ties)."
STATUS_MESSAGE = {
    "compile_error": "Your program did not compile. Read the first error line below, fix it and run again.",
    "runtime_error": "Your program stopped with an error. Read the error below: it names the line.",
    "time_limit": "Your program took too long. Check that every loop ends.",
    "memory_limit": "Your program used too much memory.",
}
COMPARE_RULE = "Spaces at the ends of lines and one final new line are ignored. Capital letters count."

STARTERS = {
    "python": "# Read the input with input(), then print the answer.\n",
    "javascript": "const lines = require('fs').readFileSync(0, 'utf8').split('\\n');\n// lines[0] is the first line of the input. Print the answer with console.log.\n",
    "java": "import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner in = new Scanner(System.in);\n        // Read the input with your Scanner, then print the answer.\n    }\n}\n",
    "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    // Read the input with cin, then print the answer with cout.\n    return 0;\n}\n",
}


# ---------- the output comparison (the same rules as scripts/basics/build.py and lib/coding/stdio.js) ----------


def norm(text: str | None) -> str:
    """Spaces and tabs at the end of each line go; then one final new line goes."""
    s = "\n".join(re.sub(r"[ \t]+$", "", line) for line in str(text or "").replace("\r\n", "\n").split("\n"))
    return s[:-1] if s.endswith("\n") else s


def _lines(n: int) -> str:
    return f"{n} {'line' if n == 1 else 'lines'}"


def _why(want: str, got: str) -> str:
    if want.lower() == got.lower():
        return " Check the capital letters: the check is case-sensitive."
    if re.sub(r"\s+", "", want) == re.sub(r"\s+", "", got):
        return " Check the spaces."
    return ""


def compare(expected: str, got: str) -> tuple[bool, str]:
    """(ok, message): the message a student sees when the output is not right ('' when it is)."""
    e, g = norm(expected), norm(got)
    if e == g:
        return True, ""
    E = e.split("\n") if e else []
    G = g.split("\n") if g else []
    if not G:
        return False, f'Expected "{E[0] if E else ""}" but you printed nothing.'
    at = next((k for k, line in enumerate(E) if k >= len(G) or line != G[k]), -1)
    if len(E) != len(G):
        head = f"Expected {_lines(len(E))} but you printed {_lines(len(G))}."
        if 0 <= at < len(G):
            return False, f'{head} Line {at + 1}: expected "{E[at]}" but you printed "{G[at]}".{_why(E[at], G[at])}'
        if len(G) > len(E):
            extra = G[len(E)]
            return False, f"{head} The extra line {len(E) + 1} is " + (f'"{extra}".' if extra else "a blank line.")
        want = E[len(G)]
        return False, f"{head} Line {len(G) + 1} should be " + (f'"{want}".' if want else "a blank line.")
    if len(E) == 1:
        return False, f'Expected "{E[0]}" but you printed "{G[0]}".{_why(E[0], G[0])}'
    return False, f'Line {at + 1}: expected "{E[at]}" but you printed "{G[at]}".{_why(E[at], G[at])}'


# ---------- the source ----------


@dataclass
class BasicsVerdict(SR.Verdict):
    message: str = ""  # one plain sentence: what to look at first

    def out(self) -> dict[str, Any]:
        return {**super().out(), "message": self.message}


class Basics:
    key = "basics"

    def check(self, p: dict[str, Any]) -> list[str]:
        out = []
        if not 1 <= len(str(p.get("title") or "").strip()) <= 120:
            out.append("A title (at most 120 characters) is needed.")
        if not 1 <= len(str(p.get("statement") or "").strip()) <= 8000:
            out.append("A statement (at most 8000 characters) is needed.")
        if p.get("level") not in LEVELS:
            out.append("Pick a level: easy or medium. A Beginner Contest has no Hard problems.")
        if not 1 <= int(p.get("points") or 0) <= MAX_POINTS:
            out.append(f"Points must be between 1 and {MAX_POINTS}.")
        s, h = p.get("samples") or [], p.get("hidden") or []
        if not 1 <= len(s) <= SR.MAX_SAMPLES:
            out.append(f"Add 1 to {SR.MAX_SAMPLES} sample tests.")
        if not SR.MIN_HIDDEN <= len(h) <= SR.MAX_HIDDEN:
            out.append(f"Add {SR.MIN_HIDDEN} to {SR.MAX_HIDDEN} hidden tests.")
        if not all(SR._io(t) for t in [*s, *h]):
            out.append("Every test needs an expected output, and input / output of at most 20,000 characters.")
        ref = p.get("reference") or {}
        if not str(ref.get("python") or "").strip():
            out.append("A Python reference solution is needed (it is run to check the tests).")
        if any(k not in LANGS or len(str(v or "")) > SR.MAX_CODE for k, v in ref.items()):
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
            "compareRule": COMPARE_RULE,
            "basics": True,
        }

    def solution(self, p: dict[str, Any]) -> dict[str, Any]:
        ref = p.get("reference") or {}
        return {
            "solutions": {k: ref[k] for k in LANGS if ref.get(k)},
            "explanation": p.get("explanation") or "",
            "commonMistake": p.get("mistake") or "",
        }

    def cases(self, p: dict[str, Any], samples_only: bool = False) -> list[PV.Case]:
        tests = list(p.get("samples") or []) + ([] if samples_only else list(p.get("hidden") or []))
        return [PV.Case(t.get("stdin") or "", t.get("expected") or "") for t in tests]

    async def judge(
        self, p: dict[str, Any], answer: dict[str, Any], ctx: SR.Judge, samples_only: bool = False
    ) -> BasicsVerdict:
        """Runs the program on the samples (Run) or on samples + hidden (Submit) in the sandbox. Raises
        PV.ProviderDown when the sandbox can't be reached (nothing is counted then). Only the visible samples' output
        and messages come back."""
        lang, code = answer.get("language"), str(answer.get("code") or "")
        cases = self.cases(p, samples_only)
        if lang not in LANGS or not code.strip():
            msg = "Pick a language and write some code first."
            return BasicsVerdict("compile_error", 0, len(cases), error=msg, message=msg)
        if len(code) > SR.MAX_CODE:
            msg = "Your program is longer than 20,000 characters."
            return BasicsVerdict("compile_error", 0, len(cases), error=msg, message=msg)
        res = await ctx.provider.run(code, lang, cases, ctx.limits)
        n_samples = len(p.get("samples") or [])
        passed, verdict, samples, error, message = 0, "accepted", [], "", ""
        for i, (c, r) in enumerate(zip(cases, res, strict=False)):
            ok, why = compare(c.expected, r.stdout) if r.status == "ran" else (False, STATUS_MESSAGE.get(r.status, ""))
            passed += ok
            if not ok and verdict == "accepted":
                verdict = "wrong" if r.status == "ran" else r.status
            if i < n_samples:
                samples.append({"passed": ok, "got": (r.stdout or "")[: SR.SHOW_OUT], "status": r.status,
                                "message": why})  # fmt: skip
                if not ok and not message:
                    message = f"Sample {i + 1}: {why}" if r.status == "ran" else why
                if not ok and not error and r.status != "ran":
                    error = (r.stderr or "")[: SR.SHOW_OUT]
            elif not ok and not message:
                message = HIDDEN_FAILED if r.status == "ran" else why
        if len(res) < len(cases) and verdict == "accepted":
            verdict, message = "runtime_error", STATUS_MESSAGE["runtime_error"]
        return BasicsVerdict(verdict, passed, len(cases), samples, error, message)

    async def validate(self, p: dict[str, Any], ctx: SR.Judge) -> dict[str, Any]:
        """The publish gate: every reference solution against every sample and hidden test; ok only when all pass."""
        out: dict[str, Any] = {}
        for lang, code in (p.get("reference") or {}).items():
            if not str(code or "").strip():
                continue
            v = await self.judge(p, {"language": lang, "code": code}, ctx)
            out[lang] = {"verdict": v.verdict, "passed": v.passed, "total": v.total}
        ok = bool(out) and "python" in out and all(r["verdict"] == "accepted" for r in out.values())
        return {"ok": ok, "languages": out}


BASICS = SR.register(Basics())
