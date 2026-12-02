// @vitest-environment happy-dom
// /playground/project, Run and Run tests on the sample Python project (main.py imports lib/greet.py; Input "Asha"):
// Run sends every file and the Input box to the engine and shows what main.py prints; Run tests shows the score in
// the Tests panel and says so in the Output pane (not "Nothing was printed": PM report, the test output is hidden).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { MARK } from '../../../lib/playground/project/testrun';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> })); // Monaco loads in the browser only
vi.mock('../../../lib/auth', async (real) => ({ ...(await real()), useAuth: () => ({ user: null }), LIVE: false }));
const jobs = [];
// the engine, as Python would answer: Run prints hello(input()); Run tests prints one marked line per test
vi.mock('../../../lib/playground/run', () => ({
  runWorker: (make, payload, { onOut, onReady }) => {
    jobs.push(payload);
    onReady?.();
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
});
