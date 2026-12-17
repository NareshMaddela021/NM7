// @vitest-environment happy-dom
// nm7 Courses (PR L7), Coding practice solved inside the lesson, SQL: Problem 1 / 2 / 3 tabs with a tick on each solved,
// the question and the tables on the left, the SQL practice editor with Run and Check on the right; Check is the
// Practice submission (useProblem: passed / submitted, so it counts in Practice once), "Correct, problem solved" or
// "Not yet", and the part done once every problem is solved. The SQL engine and judge are stubbed; fake problems only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const PROBLEMS = {
  p1: { id: 'p1', title: 'Busy days', text: 'List the busy days.', tables: ['orders'], dataset: 'shop', answer: 'SELECT 1', checks: [{}, {}] },
  p2: { id: 'p2', title: 'Late fees', text: 'Find the late fees.', tables: ['orders'], dataset: 'shop', answer: 'SELECT 2' },
};
vi.mock('../../../../lib/sql', () => ({
  loadProblem: async (id) => PROBLEMS[id] || null,
  loadDataset: async () => ({ id: 'shop' }),
  setupOf: () => 'setup',
  setupsFor: (p, ds, kind) => [kind],
  judgeRuns: (runs) => (runs.right
    ? { verdict: 'accepted', passed: 3, total: 3, cases: [{ got: { columns: ['n'], rows: [[1]] }, expected: { columns: ['n'], rows: [[1]] } }] }
    : { verdict: 'wrong', passed: 1, total: 3, cases: [{ got: { columns: ['n'], rows: [[9]] }, expected: { columns: ['n'], rows: [[1]] } }] }),
}));
const runs = [];
vi.mock('../../../../lib/sql/run', () => ({
  runSql: (job) => {
    runs.push(job);
    if (job.mode === 'preview') return { done: Promise.resolve({ status: 'preview', tables: [{ name: 'orders', columns: ['id'], rows: [[1], [2]] }] }), stop() {} };
    return { done: Promise.resolve({ status: 'ok', runs: { right: /good/.test(job.user) } }), stop() {} };
  },
}));
const saves = { codes: {}, passed: [], submitted: [] };
vi.mock('../../../../lib/codingStore', () => ({
  useProblem: (id) => ({
    saved: { codes: { sql: saves.codes[id] || 'SELECT 0' }, solved: false },
    setCode: (lang, v) => { saves.codes[id] = v; },
    passed: vi.fn((...a) => saves.passed.push([id, ...a])),
    submitted: vi.fn((...a) => saves.submitted.push([id, ...a])),
    error: '',
  }),
}));
vi.mock('../../practice/problem/PracticeEditor', () => ({ default: () => <div data-testid="editor-stub" /> }));

const { default: InCoursePractise } = await import('./InCoursePractise');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  if (!host.querySelector(sel)) throw new Error(`never showed ${sel}`);
};
const t = (k) => k;
const LESSON = { id: 'sql-3-2', course: 'sql', practice: ['p1', 'p2'] };
const render = async (solved, onSolved) => {
  await act(async () => root.render(<MemoryRouter><InCoursePractise lesson={LESSON} t={t} solved={solved} onSolved={onSolved} /></MemoryRouter>));
};

beforeEach(() => {
  runs.length = 0;
  saves.codes = {}; saves.passed = []; saves.submitted = [];
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Coding practice inside the course (SQL)', () => {
  it('Problem tabs, the question and tables, Run; Check wrong says Not yet, right says Correct and counts in Practice once', async () => {
    const onSolved = vi.fn();
    await render([], onSolved);
    expect([...host.querySelectorAll('[role="tab"]')].map((b) => b.textContent)).toEqual(['Problem 1', 'Problem 2']);
    expect(q('ip-count').textContent).toBe('0 of 2 solved');
    await ready('[data-testid="ip-table-orders"]');
    expect(q('ip-title').textContent).toBe('Busy days');
    expect(q('ip-q').textContent).toBe('List the busy days.');
    expect(q('editor-stub')).toBeTruthy();
    expect(host.querySelector('a[href^="/me/practice"]')).toBeNull();

    await click('ip-run');
    await ready('[data-testid="ip-got"]');
    expect(runs.at(-1)).toMatchObject({ mode: 'check', setups: ['run'] });
    expect(q('ip-verdict')).toBeNull(); // Run is not a submission
    expect(saves.passed.length + saves.submitted.length).toBe(0);

    await click('ip-check');
    await ready('[data-testid="ip-verdict"]');
    expect(runs.at(-1).setups).toEqual(['submit']); // every set of rows, hidden ones too
    expect(q('ip-verdict').dataset.state).toBe('wrong');
    expect(q('ip-verdict').textContent).toContain('Not yet.');
    expect(saves.submitted).toHaveLength(1);
    expect(onSolved).not.toHaveBeenCalled();

    saves.codes.p1 = 'SELECT good';
    await render([], onSolved);
    await ready('[data-testid="ip-table-orders"]');
    await click('ip-check');
    await ready('[data-testid="ip-verdict"][data-state="right"]');
    expect(q('ip-verdict').textContent).toContain('Correct, problem solved.');
    expect(saves.passed).toEqual([['p1', 'sql', 'SELECT good', expect.objectContaining({ verdict: 'accepted', passed: 3, total: 3 })]]);
    expect(onSolved).toHaveBeenCalledWith('p1');
  });

  it('a tick on each solved problem; the part is done only when every problem is solved', async () => {
    await render(['p1']);
    expect(q('ip-tab-1').hasAttribute('data-solved')).toBe(true);
    expect(q('ip-tab-1').querySelector('[aria-label="Solved"]')).toBeTruthy();
    expect(q('ip-tab-2').getAttribute('aria-selected')).toBe('true'); // opens on the first not solved
    expect(q('ip-count').textContent).toBe('1 of 2 solved');
    expect(q('ip-all')).toBeNull();
    await render(['p1', 'p2']);
    expect(q('ip-count').textContent).toBe('2 of 2 solved');
    expect(q('ip-all').textContent).toContain('Every problem solved.');
  });
});
