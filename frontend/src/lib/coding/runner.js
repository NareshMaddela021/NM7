// Java and C++ practice answers run on Nm7's code runner (POST /api/runner/run) when GET /api/runner/status says it
// is on and set up; until then the page says they are coming soon (the code is still saved).
// Programming basics (whole programs) in C, C++ and Java go the same way (runStdioOnRunner): one request with every
// test as a case, so the runner runs the program once per test with that test's input on stdin, and the output is
// compared here with the same rules as Python and JavaScript (stdio.js). A problem's files are written by a few lines
// put before main (withFiles, the same text as scripts/basics/langrun.py), keeping the person's line numbers.
import { LIVE, http } from '../../services/http';
import { checkArg, driver, readDriverOutput, signature } from './langs';
import { judge } from './judge';
import { judgeStdio } from './stdio';

export const SOON = 'Java and C++ tests are coming soon. Your code is saved. Try Python or JavaScript now.';

export const BASICS_SOON = 'C, C++ and Java tests are coming soon. Your code is saved. Try Python or JavaScript now.';

let status;
/** The runner's status (asked once per page load; the preview build has no runner): null when it can't run code. */
function runnerStatus() {
  if (!LIVE) return Promise.resolve(null);
  status ||= http('/api/runner/status').then((r) => (r?.ready === true ? r : null), () => { status = undefined; return null; });
  return status;
}
/** true when the code runner can run Java and C++ now (or the one language asked for). */
export function runnerReady(lang) {
  return runnerStatus().then((r) => !!r && (r.languages || []).some((l) => (lang ? l.key === lang : l.key === 'java' || l.key === 'cpp')));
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

/* ---------- Programming basics: whole programs on the runner ---------- */

const cStr = (s) => JSON.stringify(String(s));

/** The program the runner gets when the problem has files: they are written before main runs. C / C++: a constructor
 *  function before the code and #line 1 (error lines stay the person's); Java: a call at the start of main, on main's
 *  own line, and a small class after the code. Same text as scripts/basics/langrun.py (with_files). */
export function withFiles(lang, code, files) {
  const list = Object.entries(files || {});
  if (!list.length) return code;
  if (lang === 'c' || lang === 'cpp') {
    const body = list.map(([n, t]) => `nm7_put(${cStr(n)}, ${cStr(t)}); `).join('');
    return '#include <stdio.h>\n'
      + 'static void nm7_put(const char *n, const char *t) { FILE *f = fopen(n, "w"); if (f) { fputs(t, f); fclose(f); } }\n'
      + `__attribute__((constructor)) static void nm7_files(void) { ${body}}\n#line 1\n${code}`;
  }
  if (lang === 'java') {
    const m = /static\s+void\s+main\s*\([^)]*\)\s*(throws\s+[\w.,\s]+)?\{/.exec(code);
    if (!m) return code;
    const end = m.index + m[0].length;
    const body = list.map(([n, t]) => `put(${cStr(n)}, ${cStr(t)}); `).join('');
    const tail = '\nclass Nm7Files {\n    static void put(String n, String t) { try (java.io.FileWriter w = new java.io.FileWriter(n)) { w.write(t); } '
      + 'catch (java.io.IOException e) { throw new RuntimeException(e); } }\n'
      + `    static void write() { ${body}}\n}\n`;
    return `${code.slice(0, end)} Nm7Files.write();${code.slice(end)}${tail}`;
  }
  return code;
}

/** A runtime error as one line, with the line number when the runner's message has it. */
export function runtimeError(lang, stderr, exitCode) {
  const text = String(stderr || '').trim();
  if (lang === 'java') {
    const ex = /Exception in thread "main" ([^\n]+)/.exec(text);
    const at = /at Main\.\w+\(Main\.java:(\d+)\)/.exec(text);
    if (ex) return `${at ? `Line ${at[1]}: ` : ''}${ex[1].replace(/^java\.(lang|util|io)\./, '')}`;
  }
  if (text) return text.split('\n').slice(-3).join('\n').slice(0, 600);
  return exitCode != null && exitCode !== 0 ? `Your program stopped with an error (exit code ${exitCode}).` : 'Your program stopped with an error.';
}

/** Same shape as runStdio (run.js): { done, stop }. cases: [{ args: [inputText], expected }]. */
export function runStdioOnRunner({ lang, code, p, cases }, { ready = runnerReady, post = (body) => http('/api/runner/run', { method: 'POST', body, timeout: 120_000 }) } = {}) {
  let stopped = false;
  let finish;
  const done = new Promise((resolve) => {
    finish = resolve;
    (async () => {
      if (!(await ready(lang))) { resolve({ status: 'soon', error: BASICS_SOON }); return; }
      if (!String(code).trim()) { resolve({ status: 'error', error: 'Write some code first.' }); return; }
      let r;
      try {
        r = await post({ language: lang, source: withFiles(lang, code, p.files), cases: cases.map((c) => ({ stdin: String(c.args[0] ?? '') })) });
      } catch (e) {
        resolve({ status: 'error', error: e?.status === 503 ? String(e?.message || BASICS_SOON) : e?.status === 429 ? String(e?.message || 'Please wait a little and try again.') : String(e?.message || e) });
        return;
      }
      if (stopped) return;
      if (r?.status === 'compile_error') { resolve({ status: 'error', error: String(r.compileOutput || 'Your code did not compile.').slice(0, 4000) }); return; }
      const rows = (r?.results || []).map((x) => ({
        out: String(x.stdout || ''),
        error: x.status === 'ok' ? '' : MESSAGES[x.status] || runtimeError(lang, x.stderr, x.exitCode),
      }));
      resolve({ status: 'ok', printed: '', cases: judgeStdio(cases, rows) });
    })();
  });
  return { done, stop: () => { stopped = true; finish({ status: 'stopped' }); } };
}
