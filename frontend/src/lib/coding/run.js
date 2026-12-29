// Runs one check of a coding answer and always ends it: a result, an error, Stop or the time limit.
// Python and JavaScript run in a fresh web worker in this browser (the worker is terminated afterwards, so an endless
// loop stops). The 10 second limit starts when the engine says it is ready, so loading it never counts (loading has its
// own, longer limit). warmUp('javascript') starts the next JavaScript worker early, when that language is picked. Java and C++ go to Nm7's code runner (runner.js),
// and so do C, C++ and Java Programming basics programs (runStdio).
//   const { done, stop } = runCases({ lang, code, p, cases }, { onReady })
//   cases = [{ args: [argText...], expected: text | null }]   (null: a case the person typed, no known answer)
//   await done -> { status: 'ok', printed, cases: [{ ok: true | false | null, input, expected, got, out, error }] }
//               | { status: 'error', error, printed } | { status: 'timeout' | 'loadfail' | 'stopped' | 'soon' }
import { PYODIDE_BASE } from '../playground/engines';
import { fnName } from './langs';
import { casesText } from './rawjson';
import { inputText, judge } from './judge';
import { runOnRunner, runStdioOnRunner } from './runner';
import { judgeStdio } from './stdio';

export { inputText, judge };

export const TIME_LIMIT_MS = 10_000;
export const LOAD_LIMIT_MS = 180_000;
export const JS_LOAD_LIMIT_MS = 60_000;

const makePy = () => new Worker(new URL('./engine-coding.js', import.meta.url), { type: 'module' });
const makeJs = () => new Worker(new URL('./engine-coding-js.js', import.meta.url), { type: 'module' });

/** harness.js result text -> { status: 'ok', tests, printed } or { status: 'error', error, printed }. */
export function readResult(json) {
  let r;
  try { r = JSON.parse(json); } catch { return { status: 'error', error: 'The checker sent something it should not.' }; }
  const printed = String(r?.printed ?? '');
  if (r && typeof r.error === 'string') return { status: 'error', error: r.error, printed };
  const tests = Array.isArray(r?.tests) ? r.tests.map((t) => ({ ok: t.ok === true ? true : t.ok === null ? null : false, args: String(t.args ?? ''), expected: String(t.expected ?? ''), got: String(t.got ?? ''), error: String(t.error ?? ''), out: String(t.out ?? '') })) : [];
  return { status: 'ok', tests, printed };
}

/* One JavaScript worker started ahead of time (warmUp), handed to the next JavaScript check. */
let spare = null;

function track(w) {
  const s = { w, ready: false };
  w.onmessage = (e) => { if (e.data?.type === 'ready') s.ready = true; };
  w.onerror = (e) => { e?.preventDefault?.(); if (spare === s) spare = null; };
  return s;
}

/** Starts a JavaScript worker now so the next Run / Submit doesn't wait for it to load. */
export function warmUp(lang, make = makeJs) {
  if (lang !== 'javascript' || spare || typeof Worker === 'undefined') return;
  try { spare = track(make()); } catch { spare = null; }
}

function takeSpare() {
  const s = spare;
  spare = null;
  return s;
}

function inWorker(make, message, { onReady, timeLimit, loadLimit, warm = null }) {
  let finish;
  const done = new Promise((resolve) => {
    let w;
    let timer;
    let over = false;
    finish = (r) => {
      if (over) return;
      over = true;
      clearTimeout(timer);
      try { w?.terminate(); } catch { /* already gone */ }
      resolve(r);
    };
    const started = () => { clearTimeout(timer); timer = setTimeout(() => finish({ status: 'timeout' }), timeLimit); onReady?.(); };
    if (warm) w = warm.w;
    else { try { w = make(); } catch (e) { finish({ status: 'error', error: String(e?.message || e) }); return; } }
    if (warm?.ready) started();
    else timer = setTimeout(() => finish({ status: 'loadfail' }), loadLimit);
    w.onmessage = (e) => {
      const m = e.data || {};
      if (m.type === 'ready') started();
      else if (m.type === 'result') finish({ status: 'raw', json: String(m.json) });
      else if (m.type === 'error') finish({ status: 'error', error: String(m.text || 'Error') });
    };
    w.onerror = (e) => { e?.preventDefault?.(); finish({ status: 'error', error: String(e?.message || 'The engine stopped.') }); };
    w.postMessage(message);
  });
  return { done, stop: () => finish({ status: 'stopped' }) };
}

/** A whole program (Programming basics): each case's input is fed to the program, its output compared (stdio.js).
 *  Python and JavaScript run in this browser (harnessStdio.js, harnessStdioJs.js); C, C++ and Java on Nm7's code
 *  runner like Coding practice's Java and C++ (runner.js), with "coming soon" while it is off. */
export function runStdio({ lang, code, p, cases }, { onReady, makeWorker, timeLimit = TIME_LIMIT_MS, loadLimit = LOAD_LIMIT_MS, runner = runStdioOnRunner } = {}) {
  if (lang === 'c' || lang === 'cpp' || lang === 'java') return runner({ lang, code, p, cases });
  if (lang !== 'python' && lang !== 'javascript') return { done: Promise.resolve({ status: 'soon' }), stop: () => {} };
  // files: the test's own (a hidden test can give other file contents), else the problem's; outFile: read back after the run
  // web (the JavaScript course's Chapters 12-13): the page, timers and fetch from the problem's (or test's) own answers
  // packages (the Data analysis course: ['pandas']): loaded by the Python engine before the program runs
  // tolerance (the Machine learning course): a printed number this close to the expected one passes (stdio.js)
  const list = cases.map((c) => ({ in: String(c.args[0] ?? ''), ...(c.files || p.files ? { files: c.files || p.files } : {}), ...(c.ai || p.ai ? { ai: c.ai || p.ai } : {}), ...(p.outFile ? { outFile: p.outFile } : {}), ...(p.web && (c.fetch || p.fetch) ? { fetch: c.fetch || p.fetch } : {}) }));
  const js = lang === 'javascript';
  const job = js
    ? inWorker(makeWorker || makeJs, { mode: p.web ? 'web' : 'stdio', code, cases: JSON.stringify(list) }, { onReady, timeLimit, loadLimit: Math.min(loadLimit, JS_LOAD_LIMIT_MS) })
    : inWorker(makeWorker || makePy, { mode: 'stdio', code, cases: JSON.stringify(list), base: PYODIDE_BASE, ...(p.packages ? { packages: p.packages } : {}) }, { onReady, timeLimit, loadLimit });
  return {
    stop: job.stop,
    done: job.done.then((r) => {
      if (js && r.status === 'loadfail') return { status: 'error', error: 'JavaScript did not start. Reload the page and try again.' };
      if (r.status !== 'raw') return r;
      let j;
      try { j = JSON.parse(r.json); } catch { return { status: 'error', error: 'The checker sent something it should not.' }; }
      if (typeof j?.error === 'string') return { status: 'error', error: j.error, printed: '' };
      return { status: 'ok', printed: '', cases: judgeStdio(cases, Array.isArray(j?.tests) ? j.tests : [], { tolerance: p.tolerance }) };
    }),
  };
}

export function runCases({ lang, code, p, cases }, { onReady, makeWorker, timeLimit = TIME_LIMIT_MS, loadLimit = LOAD_LIMIT_MS, runner = runOnRunner } = {}) {
  if (p.kind === 'stdio') return runStdio({ lang, code, p, cases }, { onReady, makeWorker, timeLimit, loadLimit });
  if (lang === 'java' || lang === 'cpp') return runner({ lang, code, p, cases });
  const name = fnName(p, lang);
  const text = casesText(cases);
  if (lang === 'javascript') {
    const warm = makeWorker ? null : takeSpare();
    const job = inWorker(makeWorker || makeJs, { code, fn: name, cases: text }, { onReady, timeLimit, loadLimit: Math.min(loadLimit, JS_LOAD_LIMIT_MS), warm });
    if (!makeWorker) job.done.then(() => warmUp('javascript'));
    return {
      stop: job.stop,
      done: job.done.then((r) => {
        if (r.status === 'loadfail') return { status: 'error', error: 'JavaScript did not start. Reload the page and try again.' };
        if (r.status !== 'raw') return r;
        let j;
        try { j = JSON.parse(r.json); } catch { return { status: 'error', error: 'The checker sent something it should not.' }; }
        if (j.error) return { status: 'error', error: j.error, printed: j.printed || '' };
        return { status: 'ok', printed: j.printed || '', cases: judge(p, cases, j.cases || []) };
      }),
    };
  }
  const job = inWorker(makeWorker || makePy, { code, fn: name, tests: text, base: PYODIDE_BASE }, { onReady, timeLimit, loadLimit });
  return {
    stop: job.stop,
    done: job.done.then((r) => {
      if (r.status !== 'raw') return r;
      const out = readResult(r.json);
      if (out.status !== 'ok') return out;
      return { status: 'ok', printed: out.printed, cases: out.tests.map((t, k) => ({ ok: t.ok, input: inputText(p, cases[k]?.args || []), expected: cases[k]?.expected ?? '', got: t.got, out: t.out, error: t.error })) };
    }),
  };
}

/** Did every case with a known answer pass (and at least one ran)? */
export const allPassed = (res) => res?.status === 'ok' && res.cases.length > 0 && res.cases.every((c) => c.ok === true);
