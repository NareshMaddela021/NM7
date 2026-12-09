// @vitest-environment happy-dom
// A contest problem (/me/practice/contests/:cid/:pid): the editor gets blockPaste and shows the short message when
// someone tries to paste (the plain box fallback blocks paste and drop too), Run and Submit go to the server, the
// editor locks and Submit goes away when the server's time runs out (and a 409 from a late submit reloads), leaving
// the tab is counted only while live, and after the end it is practice mode (no rank, no points) with the solutions.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let problem;
let answer;
const ed = vi.hoisted(() => ({ props: null }));

const CID = 'coding-2026-12-13';
const PID = `${CID}:p1`;
const card = (over = {}) => ({ id: CID, title: 'Weekly Coding Contest', phase: 'live', secondsToStart: 0, secondsLeft: 3000, registered: true, ...over });
const PROB = {
  id: PID, letter: 'A', level: 'easy', points: 3, title: 'Fake sum', statement: 'Print the sum of two numbers.', inputFormat: 'Two numbers.',
  outputFormat: 'One number.', constraints: 'Small numbers.', hiddenCount: 6,
  samples: [{ stdin: '1 2\n', expected: '3\n', note: '' }],
  languages: [{ key: 'python', label: 'Python 3', starter: '# your code\n' }, { key: 'java', label: 'Java', starter: 'class Main {}\n' }],
};
const resp = (over = {}) => ({ contest: card(), problem: PROB, pasteBlocked: true, submissions: [], others: [{ id: PID, letter: 'A' }, { id: `${CID}:p2`, letter: 'B' }], ...over });

vi.mock('../../../services/http', async (real) => ({
  ...(await real()),
  LIVE: true,
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, method: opts.method || 'GET', body: opts.body });
    if (url.endsWith('/run') || url.endsWith('/submit')) return answer(url, opts);
    if (url.endsWith('/honesty')) return {};
    if (url.includes('/problems/')) return problem();
    return {};
  }),
}));
vi.mock('../../playground/CodeEditor', () => ({
  default: (props) => { ed.props = props; return <div data-testid="code-editor" data-readonly={String(!!props.readOnly)} />; },
}));

const { default: ContestProblem } = await import('./ContestProblem');

let host; let root;
const q = (sel) => document.querySelector(sel);
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (sel) => { await act(async () => { q(sel).click(); }); await flush(); await flush(); };
const show = async () => {
  await act(async () => {
    root.render(<MemoryRouter initialEntries={[`/me/practice/contests/${CID}/${encodeURIComponent(PID)}`]}><Routes><Route path="/me/practice/contests/:cid/:pid" element={<ContestProblem />} /></Routes></MemoryRouter>);
  });
  await flush(); await flush();
};

beforeEach(() => {
  calls.length = 0;
  ed.props = null;
  try { localStorage.clear(); } catch { /* fine */ }
  problem = () => resp();
  answer = (url) => (url.endsWith('/run') ? { kind: 'run', verdict: 'accepted', passed: 1, total: 1, samples: [{ passed: true, got: '3\n' }] } : { kind: 'submit', verdict: 'accepted', passed: 7, total: 7, samples: [], counted: true });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Contest problem page', () => {
  it('shows the statement and samples, and blocks paste in the editor with a short message', async () => {
    await show();
    expect(q('.ct-statement').textContent).toContain('Print the sum of two numbers.');
    expect(q('[data-testid="ct-sample"]').textContent).toContain('1 2');
    expect(q('[data-testid="ct-timeleft"]').textContent).toBe('Time left 50:00');
    expect(ed.props.blockPaste).toBe(true);
    expect(ed.props.readOnly).toBe(false);
    expect(ed.props.files[0].text).toBe('# your code\n');
    await act(async () => { ed.props.onPasteBlocked(); });
    expect(q('[data-testid="ct-paste-note"]').textContent).toBe('Pasting is turned off in contests. Please type your code.');
  });

  it('blocks paste and drop in the plain box when the editor does not load', async () => {
    await show();
    await act(async () => { ed.props.onState('failed'); });
    const box = q('[data-testid="ct-code"]');
    const paste = new Event('paste', { bubbles: true, cancelable: true });
    await act(async () => { box.dispatchEvent(paste); });
    expect(paste.defaultPrevented).toBe(true);
    expect(q('[data-testid="ct-paste-note"]')).not.toBeNull();
    const drop = new Event('drop', { bubbles: true, cancelable: true });
    await act(async () => { box.dispatchEvent(drop); });
    expect(drop.defaultPrevented).toBe(true);
  });

  it('runs the samples and submits my code in contest mode', async () => {
    await show();
    await act(async () => { ed.props.onChange('main.py', 'print(3)'); });
    await click('[data-testid="ct-run"]');
    expect(calls.find((c) => c.url.endsWith('/run')).body).toEqual({ language: 'python', code: 'print(3)' });
    expect(q('[data-testid="ct-result"]').textContent).toContain('Accepted: 1 of 1 sample tests passed');
    await click('[data-testid="ct-submit"]');
    expect(calls.find((c) => c.url.endsWith('/submit')).body).toEqual({ language: 'python', code: 'print(3)', mode: 'contest' });
    expect(q('[data-testid="ct-result"]').textContent).toContain('Accepted: all 7 tests passed');
    expect(localStorage.getItem(`nm7.contest.${CID}.${PID}.python`)).toBe('print(3)');
  });

  it('locks the editor and removes Submit when the server\'s time runs out', async () => {
    let first = true;
    problem = () => (first ? ((first = false), resp({ contest: card({ secondsLeft: 1 }) })) : new Promise(() => {}));
    await show();
    expect(q('[data-testid="ct-submit"]')).not.toBeNull();
    await act(async () => { await new Promise((r) => setTimeout(r, 1200)); });
    await flush();
    expect(q('[data-testid="ct-locked"]').textContent).toContain('Time is up');
    expect(q('[data-testid="ct-submit"]')).toBeNull();
    expect(q('[data-testid="ct-run"]')).toBeNull();
    expect(ed.props.readOnly).toBe(true);
  });

  it('a late submit refused with 409 shows the server\'s message and asks again', async () => {
    answer = () => { const e = new Error('The contest is over. Submissions are closed.'); e.status = 409; throw e; };
    await show();
    const before = calls.filter((c) => c.method === 'GET').length;
    await click('[data-testid="ct-submit"]');
    expect(q('[data-testid="ct-result"]').textContent).toBe('The contest is over. Submissions are closed.');
    expect(calls.filter((c) => c.method === 'GET').length).toBe(before + 1);
  });

  it('counts leaving the tab only while the contest is live', async () => {
    await show();
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
    await act(async () => { document.dispatchEvent(new Event('visibilitychange')); });
    delete document.visibilityState;
    expect(calls.filter((c) => c.url.endsWith('/honesty')).map((c) => c.body)).toEqual([{ kind: 'tab' }]);
  });

  it('after the end it is practice mode with the solutions', async () => {
    problem = () => resp({ contest: card({ phase: 'ended', secondsLeft: 0 }), problem: { ...PROB, solutions: { python: 'print(sum(map(int, input().split())))' }, explanation: 'Add them.' } });
    await show();
    expect(q('[data-testid="ct-practice"]').textContent).toContain('do not change ranks or points');
    expect(ed.props.readOnly).toBe(false);
    expect(q('[data-testid="ct-solution"]').textContent).toContain('Add them.');
    expect(q('[data-testid="ct-solution"]').textContent).toContain('print(sum(map(int, input().split())))');
    await click('[data-testid="ct-submit"]');
    expect(calls.find((c) => c.url.endsWith('/submit')).body.mode).toBe('practice');
  });
});
