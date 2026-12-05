// Runs one check of a coding answer and always ends it: a result, an error, Stop or the time limit.
// Python and JavaScript run in a fresh web worker in this browser (the worker is terminated afterwards, so an endless
// loop stops; loading Python has its own, longer limit). Java and C++ go to Nm7's code runner (runner.js).
//   const { done, stop } = runCases({ lang, code, p, cases }, { onReady })
//   cases = [{ args: [argText...], expected: text | null }]   (null: a case the person typed, no known answer)
//   await done -> { status: 'ok', printed, cases: [{ ok: true | false | null, input, expected, got, out, error }] }
//               | { status: 'error', error, printed } | { status: 'timeout' | 'loadfail' | 'stopped' | 'soon' }
import { PYODIDE_BASE } from '../playground/engines';
import { fnName } from './langs';
import { casesText } from './rawjson';
import { inputText, judge } from './judge';
import { runOnRunner } from './runner';

export { inputText, judge };

export const TIME_LIMIT_MS = 10_000;
export const LOAD_LIMIT_MS = 180_000;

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

function inWorker(make, message, { onReady, needsReady, timeLimit, loadLimit }) {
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
    try { w = make(); } catch (e) { finish({ status: 'error', error: String(e?.message || e) }); return; }
    timer = needsReady ? setTimeout(() => finish({ status: 'loadfail' }), loadLimit) : setTimeout(() => finish({ status: 'timeout' }), timeLimit);
    w.onmessage = (e) => {
      const m = e.data || {};
      if (m.type === 'ready') { clearTimeout(timer); timer = setTimeout(() => finish({ status: 'timeout' }), timeLimit); onReady?.(); }
      else if (m.type === 'result') finish({ status: 'raw', json: String(m.json) });
      else if (m.type === 'error') finish({ status: 'error', error: String(m.text || 'Error') });
    };
    w.onerror = (e) => { e?.preventDefault?.(); finish({ status: 'error', error: String(e?.message || 'The engine stopped.') }); };
    w.postMessage(message);
  });
  return { done, stop: () => finish({ status: 'stopped' }) };
}

export function runCases({ lang, code, p, cases }, { onReady, makeWorker, timeLimit = TIME_LIMIT_MS, loadLimit = LOAD_LIMIT_MS, runner = runOnRunner } = {}) {
  if (lang === 'java' || lang === 'cpp') return runner({ lang, code, p, cases });
  const name = fnName(p, lang);
  const text = casesText(cases);
  if (lang === 'javascript') {
    const job = inWorker(makeWorker || makeJs, { code, fn: name, cases: text }, { onReady, needsReady: false, timeLimit, loadLimit });
    onReady?.();
    return {
      stop: job.stop,
      done: job.done.then((r) => {
        if (r.status !== 'raw') return r;
        let j;
        try { j = JSON.parse(r.json); } catch { return { status: 'error', error: 'The checker sent something it should not.' }; }
        if (j.error) return { status: 'error', error: j.error, printed: j.printed || '' };
        return { status: 'ok', printed: j.printed || '', cases: judge(p, cases, j.cases || []) };
      }),
    };
  }
  const job = inWorker(makeWorker || makePy, { code, fn: name, tests: text, base: PYODIDE_BASE }, { onReady, needsReady: true, timeLimit, loadLimit });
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
