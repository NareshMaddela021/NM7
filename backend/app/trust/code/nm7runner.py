"""Nm7's own runner (Code Playground step B, app/runner) as a T14 code sandbox, next to Judge0: Admin → Skill checks →
Vetting Trust → Coding tasks → Code sandbox "Nm7 runner". Each test case is one signed run in a fresh Piston sandbox
on Nm7's runner server, with the task's limits (the runner caps them at 10 s and 256 MB; never network).

Languages: Python, JavaScript (Node), Java and C++ (the runner has Python for this). SQL isn't on the runner: a SQL
problem keeps Judge0 or the written task."""

from app.runner import client as RC
from app.trust.code.providers import Case, CaseResult, Health, Limits, ProviderDown, cap

KEYS = {"python": "python", "javascript": "javascript", "java": "java", "cpp": "cpp"}  # T14 key → runner key
STATUS = {"ok": "ran", "output_limit": "ran", "compile_error": "compile_error", "runtime_error": "runtime_error",
          "time_limit": "time_limit", "memory_limit": "memory_limit"}  # fmt: skip


class Nm7Runner:
    key = "nm7runner"
    label = "Nm7 runner (Nm7's own server, Piston)"
    test = False

    def keys(self) -> dict[str, bool]:
        from app.core.config import get_settings

        s = get_settings()
        return {"RUNNER_URL": bool(s.runner_url), "RUNNER_SECRET": len(s.runner_secret) >= 32}

    def ready(self) -> bool:
        return RC.configured()

    async def run(self, source: str, language: str, cases: list[Case], limits: Limits) -> list[CaseResult]:
        if not self.ready():
            raise ProviderDown("not configured")
        lang = KEYS.get(language)
        if not lang:
            return [CaseResult("runtime_error", "", "This language isn’t on Nm7’s runner.") for _ in cases]
        out = []
        for c in cases:
            try:
                r = await RC.execute(lang, source, c.stdin, int(limits.wall_s * 1000), int(limits.memory_mb))
            except RC.RunnerDown as e:
                raise ProviderDown(e.kind) from None
            text = r.compile_output if r.status == "compile_error" else r.stderr
            secs = r.time_ms / 1000 if r.time_ms is not None else None
            stdout, cut = cap(r.stdout, limits.output_kb)
            out.append(CaseResult(STATUS[r.status], stdout, text[:4096], secs, r.memory_kb, cut or r.truncated))
        return out

    async def health(self) -> Health:
        h = await RC.health()
        return Health(bool(h["ok"]), h["detail"], {"runtimes": h.get("runtimes", [])})
