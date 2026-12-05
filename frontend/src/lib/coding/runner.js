// Java and C++ practice answers run on Nm7's code runner (POST /api/runner/run) when GET /api/runner/status says it
// is on and set up; until then the page says they are coming soon (the code is still saved).
import { LIVE, http } from '../../services/http';
import { checkArg, driver, readDriverOutput, signature } from './langs';
import { judge } from './judge';

export const SOON = 'Java and C++ tests are coming soon. Your code is saved. Try Python or JavaScript now.';

let status;
/** true when the code runner can run Java and C++ now (asked once per page load; the preview build has no runner). */
export function runnerReady() {
  if (!LIVE) return Promise.resolve(false);
  status ||= http('/api/runner/status').then((r) => r?.ready === true && (r.languages || []).some((l) => l.key === 'java' || l.key === 'cpp'), () => { status = undefined; return false; });
  return status;
}

const MESSAGES = {
  time_limit: 'Your code took too long and was stopped. Look for a loop that never ends.',
  memory_limit: 'Your code used too much memory.',
  output_limit: 'Your code printed too much.',
};

/** Same shape as runCases (run.js): { done, stop }. */
export function runOnRunner({ lang, code, p, cases }, { ready = runnerReady, post = (body) => http('/api/runner/run', { method: 'POST', body, timeout: 70_000 }) } = {}) {
  let stopped = false;
  let finish;
  const done = new Promise((resolve) => {
    finish = resolve;
    (async () => {
      if (!(await ready())) { resolve({ status: 'soon' }); return; }
      const { params } = signature(p);
      for (let k = 0; k < cases.length; k += 1) {
        for (let j = 0; j < params.length; j += 1) {
          const bad = checkArg(params[j].type, cases[k].args[j] ?? '');
          if (bad) { resolve({ status: 'error', error: `Case ${k + 1}: ${params[j].name} ${bad}.` }); return; }
        }
      }
      let r;
      try { r = await post({ language: lang, source: driver(p, lang, code, cases) }); } catch (e) {
        resolve({ status: 'error', error: e?.status === 503 || e?.status === 429 ? SOON : String(e?.message || e) });
        return;
      }
      if (stopped) return;
      if (r.status === 'compile_error') { resolve({ status: 'error', error: String(r.compileOutput || r.stderr || 'Your code did not compile.').slice(0, 4000) }); return; }
      const rows = readDriverOutput(r.stdout, cases.length);
      if (r.status !== 'ok') {
        const why = MESSAGES[r.status] || String(r.stderr || 'Your code stopped with an error.').slice(0, 2000);
        rows.forEach((row) => { if (row.got == null && !row.error) row.error = why; });
      }
      resolve({ status: 'ok', printed: '', cases: judge(p, cases, rows) });
    })();
  });
  return { done, stop: () => { stopped = true; finish({ status: 'stopped' }); } };
}
