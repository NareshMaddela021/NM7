// @vitest-environment happy-dom
// /playground/project, Run and Run tests on the sample Python project (main.py imports lib/greet.py; Input "Asha")
// and the sample JavaScript project (main.js imports lib/greet.js; Input "Ravi"): Run sends every file and the Input
// box to the engine and shows what the program prints; Run tests shows the score in the Tests panel and says so in
// the Output pane (not "Nothing was printed": PM reports for Python and JavaScript, the test output is hidden).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { MARK } from '../../../lib/playground/project/testrun';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> })); // Monaco loads in the browser only
vi.mock('../../../lib/auth', async (real) => ({ ...(await real()), useAuth: () => ({ user: null }), LIVE: false }));
const jobs = [];
// the engine. JavaScript really runs, the way engine-js.js runs it (console and readLine passed in), so the bundled
// project and the test wrapper are the real ones; Python answers as Python would: Run prints hello(input()), Run
// tests prints one marked line per test
const runJs = async (code, stdin, onOut) => {
  const lines = String(stdin).split('\n');
  let at = 0;
  const readLine = () => (at < lines.length ? lines[at++] : null);
  const log = (...a) => onOut({ stream: 'stdout', text: a.join(' ') });
  const AsyncFunction = Object.getPrototypeOf(async () => {}).constructor;
  try { await new AsyncFunction('console', 'prompt', 'readLine', code)({ log, info: log, warn: () => {}, error: () => {} }, readLine, readLine); return { status: 'ok', ms: 5 }; } catch (e) { return { status: 'error', error: String(e), ms: 5 }; }
};
vi.mock('../../../lib/playground/run', () => ({
  runWorker: (make, payload, { onOut, onReady }) => {
    jobs.push(payload);
    onReady?.();
    if (!payload.code.includes('import json as _j')) return { done: runJs(payload.code, payload.stdin, onOut), stop: () => {} };
    const tests = payload.code.includes(MARK);
    if (tests) onOut({ stream: 'stdout', text: `${MARK}{"i": 0, "out": "Hello, ${payload.stdin || 'Asha'}!\\n", "err": ""}` });
    else onOut({ stream: 'stdout', text: `Hello, ${payload.stdin.split('\n')[0]}!` });
    return { done: Promise.resolve({ status: 'ok', ms: 25 }), stop: () => {} };
  },
}));
const { default: ProjectPage } = await import('./ProjectPage');

let box;
let root;
beforeEach(async () => {
  jobs.length = 0;
  box = document.createElement('div');
  document.body.append(box);
  root = createRoot(box);
  await act(async () => root.render(
    <MemoryRouter initialEntries={['/playground/project']}><Routes><Route path="/playground/*" element={<ProjectPage />} /></Routes></MemoryRouter>,
  ));
});
afterEach(() => { act(() => root.unmount()); box.remove(); });

const click = (el) => act(async () => { el.click(); });
const output = () => box.querySelector('[data-testid=pg-out]').textContent;
const pickJs = () => act(async () => {
  const sel = box.querySelector('[data-testid=pgl-language]');
  Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set.call(sel, 'javascript');
  sel.dispatchEvent(new Event('change', { bubbles: true }));
});
const runTests = () => [...box.querySelectorAll('button')].find((b) => b.textContent === 'Run tests');

describe('/playground/project: Run and Run tests', () => {
  it('Run sends main.py, lib/greet.py and the Input box to the engine and shows what it prints', async () => {
    expect(box.querySelector('[data-testid=pg-stdin]').value).toBe('Asha');
    await click(box.querySelector('[data-testid=pg-run]'));
    expect(jobs).toHaveLength(1);
    expect(jobs[0].stdin).toBe('Asha');
    expect(jobs[0].code).toContain('lib/greet.py');
    expect(jobs[0].code).toContain('from lib.greet import hello');
    expect(jobs[0].code).toContain('_r.run_path("main.py", run_name="__main__")');
    expect(output()).toBe('Hello, Asha!');
  });

  it('Run tests: the score in the Tests panel, and the Output pane says where the results are', async () => {
    await click(runTests());
    expect(box.querySelector('[data-testid=pgl-tests]').textContent).toContain('1 of 1 tests passed');
    expect(output()).toContain('the Tests panel');
    expect(output()).not.toContain('Nothing was printed');
    // and Run afterwards prints again
    await click(box.querySelector('[data-testid=pg-run]'));
    expect(output()).toBe('Hello, Asha!');
  });

  it('JavaScript project: Run prints what main.js prints for the Input box (PM report: "Nothing was printed")', async () => {
    await pickJs();
    expect(box.querySelector('[data-testid=pg-stdin]').value).toBe('Ravi');
    await click(box.querySelector('[data-testid=pg-run]'));
    // the JavaScript project is bundled before it runs: wait for the job (one act() tick is not enough on a busy machine)
    await act(() => vi.waitFor(() => expect(jobs).toHaveLength(1)));
    expect(jobs[0].code).toContain('lib/greet.js');
    await act(() => vi.waitFor(() => expect(output()).toBe('Hello, Ravi!')));
  });

  it('JavaScript project: Run tests passes and says where the results are, then Run prints again', async () => {
    await pickJs();
    await click(runTests());
    await act(() => vi.waitFor(() => expect(box.querySelector('[data-testid=pgl-tests]').textContent).toContain('1 of 1 tests passed')));
    expect(output()).toContain('the Tests panel');
    expect(output()).not.toContain('Nothing was printed');
    await act(async () => {
      const box2 = box.querySelector('[data-testid=pg-stdin]');
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(box2, 'Asha');
      box2.dispatchEvent(new Event('input', { bubbles: true }));
    });
    await click(box.querySelector('[data-testid=pg-run]'));
    await act(() => vi.waitFor(() => expect(output()).toBe('Hello, Asha!')));
  });
});
