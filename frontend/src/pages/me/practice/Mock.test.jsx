// @vitest-environment happy-dom
// Mock company tests, the pages against a fake server (fake people and answers): the list and the rules before the
// start; a section's palette (answered / skipped / flagged / not visited), Skip, Flag and autosave; the section timer
// moving on by itself when the server's time is up (answers kept); resume after a reload with the server's time left;
// the honesty counter (a warning, never a submit); no right answers on the page while the test runs; the submit
// confirm; the coding section's Submit with the hidden tests; and the report (scores, honesty counts, weak topic links,
// review with solutions, code and test results, attempt history). The focused test screen (no dashboard menu or links
// away), the full-screen toggle, Submit test (the server ends every section left) and the leave-page warning.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import FIXTURE from '../../../lib/aptitude/testFixture.json';
import { _setSourcesForTests } from '../../../lib/aptitude';
import { _setApiForTests } from '../../../lib/mock/api';
import { PROBLEMS } from '../../../lib/coding';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: MockHome } = await import('./MockHome');
const { default: MockAttempt } = await import('./MockAttempt');
const { default: MockReport } = await import('./MockReport');
const { submission } = await import('./mock/CodingSection');
const { default: MockFocusLayout } = await import('./MockFocusLayout');
const { LEFT_BY_BUTTON, NO_FULLSCREEN } = await import('./MockAttempt');

const PROBLEM = PROBLEMS.find((p) => p.level === 'easy');
const Q = (topic, k) => {
  const q = FIXTURE.questions[topic][k];
  return { qid: q.id, topic: q.topic, level: q.level, text: q.text, options: q.options, ...(q.passage ? { passage: q.passage } : {}), ...(q.data ? { data: q.data } : {}) };
};
const LEVEL_TOPIC = Object.fromEntries(Object.values(FIXTURE.questions).flat().map((q) => [q.id, { topic: q.topic, level: q.level }]));
const ANSWERS = Object.fromEntries(Object.values(FIXTURE.questions).flat().map((q) => [q.id, q.answer]));

/** A small test: two 60-second question sections and a coding section, run by a fake server on the test's clock. */
function fakeServer() {
  const calls = [];
  const plan = [
    { id: 'numerical', name: 'Numerical', kind: 'aptitude', seconds: 60, questions: [Q('percentages', 0), Q('percentages', 1), Q('di-tables', 0)] },
    { id: 'verbal', name: 'Verbal', kind: 'verbal', seconds: 60, questions: [Q('reading-comprehension', 0), Q('seating', 0)] },
    { id: 'coding', name: 'Coding', kind: 'coding', seconds: 120, problems: [{ pid: PROBLEM.id, topic: PROBLEM.topic, level: 'easy', lang: null, code: '', result: null }] },
  ];
  let a = null;
  const advance = () => {
    const t = Date.now();
    while (a.status === 'running') {
      const s = a.sections[a.current];
      const d = s.startedAt + s.seconds * 1000;
      if (t < d) break;
      s.endedBy = 'time';
      if (a.current + 1 < a.sections.length) { a.current += 1; a.sections[a.current].startedAt = d; } else a.status = 'finished';
    }
  };
  const outline = () => a.sections.map((s, i) => ({ id: s.id, name: s.name, kind: s.kind, seconds: s.seconds, count: (s.items || s.problems).length, state: s.endedBy ? 'done' : i === a.current ? 'current' : 'upcoming' }));
  const view = () => {
    if (a.status === 'finished') return report();
    const s = a.sections[a.current];
    const section = { index: a.current, id: s.id, name: s.name, kind: s.kind, seconds: s.seconds, remainingMs: Math.max(0, s.startedAt + s.seconds * 1000 - Date.now()) };
    if (s.kind === 'coding') section.problems = s.problems.map((p) => ({ ...p }));
    else { section.questions = s.questions; section.items = s.items.map((x) => ({ ...x })); }
    return { id: 'att1', testId: 'general-campus', name: 'General campus test', status: 'running', sections: outline(), section, passages: FIXTURE.passages['reading-comprehension'], honesty: { ...a.honesty } };
  };
  const report = () => ({
    id: 'att1', testId: 'general-campus', name: 'General campus test', status: 'finished', startedAt: 1, finishedAt: 2,
    summary: { score: 3, max: 15, pct: 20 },
    honesty: { ...a.honesty },
    sections: a.sections.map((s) => (s.kind === 'coding'
      ? { id: s.id, name: s.name, kind: s.kind, seconds: s.seconds, endedBy: s.endedBy, score: 5, max: 10, accuracy: 0, usedSeconds: 100, avgSeconds: 100, problems: s.problems.map((p) => ({ ...p, marks: 5, max: 10 })) }
      : { id: s.id, name: s.name, kind: s.kind, seconds: s.seconds, endedBy: s.endedBy, score: 1, max: s.items.length, accuracy: 50, usedSeconds: 40, avgSeconds: 13,
        items: s.items.map((x) => ({ ...x, ...LEVEL_TOPIC[x.qid], answer: ANSWERS[x.qid], right: x.choice === ANSWERS[x.qid] })) })),
    topics: [
      { kind: 'aptitude', topic: 'seating', right: 0, total: 1, pct: 0, level: 'easy', weak: true },
      { kind: 'coding', topic: PROBLEM.topic, right: 0, total: 1, pct: 0, level: 'easy', weak: true },
      { kind: 'aptitude', topic: 'percentages', right: 2, total: 2, pct: 100, level: 'easy', weak: false },
    ],
  });
  const api = async (path, { method = 'GET', body } = {}) => {
    calls.push([method, path.replace('/api/me/mock', ''), body]);
    const p = path.replace('/api/me/mock', '');
    if (p === '') return { tests: [{ id: 'general-campus', name: 'General campus test', line: 'Fake line.', questions: 6, seconds: 240, sections: outlinePlan() }], attempts: a ? [{ id: 'att1', name: 'General campus test', status: a.status, score: 3, max: 15, at: 1 }] : [], running: a?.status === 'running' ? { id: 'att1', name: 'General campus test', testId: 'general-campus', status: 'running' } : null };
    if (p === '/attempts' && method === 'POST') {
      if (!a) {
        a = { status: 'running', current: 0, honesty: { tab: 0, fullscreen: 0 }, sections: plan.map((s) => ({ ...s, startedAt: null, endedBy: null, ...(s.questions ? { items: s.questions.map((q) => ({ qid: q.qid, choice: null, flagged: false, visited: false, seconds: 0 })) } : {}) })) };
        a.sections[0].startedAt = Date.now();
      }
      return view();
    }
    advance();
    const m = /^\/attempts\/att1(\/.*)?$/.exec(p);
    if (!m) throw Object.assign(new Error('not found'), { status: 404 });
    const rest = m[1] || '';
    if (rest === '') return view();
    if (rest === '/answers') {
      const s = a.sections[body.section];
      if (body.section !== a.current) throw Object.assign(new Error('Time is up for this section.'), { status: 409, code: 'time_up' });
      const it = s.items.find((x) => x.qid === body.qid);
      if ('choice' in body) { it.choice = body.choice; it.visited = true; }
      if (body.clear) it.choice = null;
      if ('flagged' in body) it.flagged = body.flagged;
      if (body.visited) it.visited = true;
      if ('seconds' in body) it.seconds = body.seconds;
      return { saved: true, item: { ...it }, status: a.status, current: a.current };
    }
    if (rest === '/code') {
      const pr = a.sections[body.section].problems.find((x) => x.pid === body.pid);
      Object.assign(pr, Object.fromEntries(Object.entries(body).filter(([k, v]) => ['lang', 'code', 'result'].includes(k) && v !== undefined)));
      return { saved: true, result: pr.result, status: a.status, current: a.current };
    }
    if (rest === '/submit') { // the whole test: every section left closes (idempotent)
      if (a.status === 'running') { a.sections.forEach((s) => { if (!s.endedBy) s.endedBy = 'submit'; }); a.status = 'finished'; }
      return view();
    }
    if (rest === '/honesty') { a.honesty[body.kind] += 1; return { honesty: { ...a.honesty }, status: a.status }; }
    const sub = /^\/sections\/(\d+)\/submit$/.exec(rest);
    if (sub) {
      const n = Number(sub[1]);
      if (n !== a.current || a.status !== 'running') throw Object.assign(new Error('over'), { status: 409, code: 'section_closed' });
      a.sections[n].endedBy = 'submit';
      if (n + 1 < a.sections.length) { a.current = n + 1; a.sections[n + 1].startedAt = Date.now(); } else a.status = 'finished';
      return view();
    }
    throw new Error(`no route ${method} ${p}`);
  };
  const outlinePlan = () => plan.map((s) => ({ id: s.id, name: s.name, kind: s.kind, seconds: s.seconds, count: (s.questions || s.problems).length }));
  return { api, calls, state: () => a };
}

let host; let root; let server;
const q = (sel) => host.querySelector(sel);
const qa = (sel) => [...host.querySelectorAll(sel)];
const settle = async () => { for (let i = 0; i < 8; i += 1) await act(async () => { await Promise.resolve(); }); };
const Editor = ({ files, onChange, label }) => <textarea aria-label={label} data-testid="mk-fake-editor" value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />;
let runner;
const show = async (path) => {
  act(() => root.unmount()); root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/practice/mock" element={<MockHome />} />
          <Route element={<MockFocusLayout />}>
            <Route path="/me/practice/mock/attempt/:id" element={<MockAttempt codingProps={{ run: (...a) => runner(...a), Editor }} />} />
          </Route>
          <Route path="/me/practice/mock/report/:id" element={<MockReport />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await settle();
};
const click = async (sel) => { const el = typeof sel === 'string' ? q(sel) : sel; expect(el, String(sel)).toBeTruthy(); await act(async () => { el.click(); }); await settle(); };
const tick = async (ms) => { await act(async () => { vi.advanceTimersByTime(ms); }); await settle(); };
const saves = () => server.calls.filter(([m, p]) => m === 'PUT' && p.endsWith('/answers')).map(([, , b]) => b);

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'Date'] });
  vi.setSystemTime(new Date('2026-12-07T10:00:00Z'));
  _setSourcesForTests({ questions: FIXTURE.questions, passages: FIXTURE.passages });
  server = fakeServer();
  _setApiForTests(server.api);
  runner = () => ({ done: Promise.resolve({ status: 'ok', printed: '', cases: [] }), stop: () => {} });
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); _setSourcesForTests(); _setApiForTests(null); });

const startTest = async () => {
  await show('/me/practice/mock');
  await click('[data-testid="mk-start-general-campus"]');
  expect(q('[data-testid="mk-rules"]').textContent).toContain('it never ends your test');
  await click('[data-testid="mk-start-yes"]');
  expect(q('[data-testid="mk-run"]')).toBeTruthy();
};

describe('mock tests list', () => {
  it('lists the test with its sections and shows the rules before starting', async () => {
    await show('/me/practice/mock');
    const card = q('[data-testid="mk-test-general-campus"]');
    expect(card.textContent).toContain('General campus test');
    expect(qa('.mk-table tbody tr').map((r) => r.querySelector('th').textContent)).toEqual(['Numerical', 'Verbal', 'Coding']);
    expect(q('[data-testid="mk-history-empty"]')).toBeTruthy();
    await startTest();
    expect(server.calls.filter(([m, p]) => m === 'POST' && p === '/attempts')).toHaveLength(1);
  });
  it('says the preview build cannot run a test', async () => {
    _setApiForTests(null);
    await show('/me/practice/mock');
    expect(q('[data-testid="mk-unavailable"]')).toBeTruthy();
  });
});

describe('a question section', () => {
  it('palette: answered, skipped, flagged and not visited, each saved to the server', async () => {
    await startTest();
    const legend = () => Object.fromEntries(qa('[data-testid="mk-legend"] li').map((li) => [li.dataset.state, Number(li.querySelector('strong').textContent)]));
    expect(legend()).toEqual({ answered: 0, skipped: 1, flagged: 0, 'not-visited': 2 }); // question 1 is on screen: seen, no answer
    await click('[data-testid="mk-opt-2"]');
    expect(saves()).toContainEqual({ section: 0, qid: 'apt-percentages-e1', choice: 2 });
    await click('[data-testid="mk-next"]'); // question 2
    await click('[data-testid="mk-next"]'); // Skip question 2
    await click('[data-testid="mk-flag"]'); // flag question 3
    expect(saves()).toContainEqual({ section: 0, qid: 'apt-di-tables-e1', flagged: true });
    expect(legend()).toEqual({ answered: 1, skipped: 1, flagged: 1, 'not-visited': 0 });
    const map = qa('[data-testid="mk-map"] button');
    expect(map.map((b) => b.dataset.state)).toEqual(['answered', 'skipped', 'skipped']);
    expect(map[2].dataset.flag).toBe('true');
    expect(map[2].getAttribute('aria-current')).toBe('true');
    const st = server.state().sections[0].items;
    expect(st.map((x) => [x.choice, x.visited, x.flagged])).toEqual([[2, true, false], [null, true, false], [null, true, true]]);
    expect(st[0].seconds).toBeGreaterThanOrEqual(0);
  });

  it('shows no right answer while the test runs', async () => {
    await startTest();
    await click('[data-testid="mk-opt-0"]');
    expect(qa('.ap-option[data-state]')).toHaveLength(0);
    expect(host.textContent).not.toMatch(/Right answer|Solution|Shortcut/);
    for (const [, , b] of server.calls) expect(b?.right).toBeUndefined();
  });

  it('submit asks first, then moves to the next section', async () => {
    await startTest();
    await click('[data-testid="mk-submit"]');
    expect(q('[data-testid="mk-confirm"]').textContent).toContain('You cannot come back to this section');
    expect(server.calls.some(([m, p]) => m === 'POST' && p.includes('/submit'))).toBe(false);
    await click('[data-testid="mk-confirm-yes"]');
    expect(server.calls.some(([m, p]) => m === 'POST' && p === '/attempts/att1/sections/0/submit')).toBe(true);
    expect(q('[data-testid="mk-question"]').textContent).toContain('Question 1 of 2');
    expect(q('[data-testid="mk-note"]').textContent).toBe('Numerical is submitted. Verbal has started.');
    expect(qa('[data-testid="mk-steps"] li').map((li) => li.dataset.state)).toEqual(['done', 'current', 'upcoming']);
  });
});

describe('section timer', () => {
  it('counts down and moves on by itself when the server says the time is up, keeping the answers', async () => {
    await startTest();
    expect(q('[data-testid="mk-left"]').textContent).toBe('1:00');
    await click('[data-testid="mk-opt-1"]');
    await tick(30_000);
    expect(q('[data-testid="mk-left"]').textContent).toBe('0:30');
    await tick(31_000);
    await settle();
    expect(q('[data-testid="mk-note"]').textContent).toBe('Time is up for Numerical. Your answers are saved. Verbal has started.');
    expect(q('[data-testid="mk-question"]').textContent).toContain('Question 1 of 2');
    expect(q('[data-testid="mk-left"]').textContent).toMatch(/^0:5\d|1:00$/);
    expect(server.state().sections[0].items[0].choice).toBe(1);
    expect(server.state().sections[0].endedBy).toBe('time');
    expect(server.calls.some(([m, p]) => m === 'POST' && p.includes('/submit'))).toBe(false); // the server moved on, not a submit
  });

  it('resumes after a reload with the time left on the server, and the saved answers', async () => {
    await startTest();
    await click('[data-testid="mk-opt-3"]');
    act(() => root.unmount()); root = createRoot(host);
    vi.setSystemTime(Date.now() + 15_000);
    await show('/me/practice/mock/attempt/att1');
    expect(q('[data-testid="mk-left"]').textContent).toBe('0:45');
    expect(q('[data-testid="mk-opt-3"]').getAttribute('aria-checked')).toBe('true');
  });

  it('a finished attempt opens its report instead', async () => {
    await startTest();
    vi.setSystemTime(Date.now() + 10 * 60_000);
    await show('/me/practice/mock/attempt/att1');
    expect(q('[data-testid="mk-report"]')).toBeTruthy();
  });
});

describe('honesty counter', () => {
  it('a tab switch shows a warning and is counted, and the test goes on', async () => {
    await startTest();
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
    await act(async () => { document.dispatchEvent(new Event('visibilitychange')); });
    await settle();
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
    expect(q('[data-testid="mk-warn"]').textContent).toContain('You left the test tab (1 time). This is shown on your report. Your test goes on.');
    expect(server.calls).toContainEqual(['POST', '/attempts/att1/honesty', { kind: 'tab' }]);
    expect(server.state().honesty.tab).toBe(1);
    expect(server.state().status).toBe('running');
    expect(server.calls.some(([m, p]) => m === 'POST' && p.includes('/submit'))).toBe(false);
    expect(q('[data-testid="mk-question"]')).toBeTruthy();
  });
});

describe('coding section', () => {
  it('Submit runs every test (hidden ones too) and saves the result with the code', async () => {
    await startTest();
    await click('[data-testid="mk-submit"]'); await click('[data-testid="mk-confirm-yes"]');
    await click('[data-testid="mk-submit"]'); await click('[data-testid="mk-confirm-yes"]');
    expect(q('[data-testid="mk-codingsec"]')).toBeTruthy();
    expect(q('[data-testid="pp-hints"]')).toBeNull(); // no hints in a timed test
    let seen;
    runner = ({ cases, code }) => {
      seen = { n: cases.length, code };
      return { done: Promise.resolve({ status: 'ok', printed: '', cases: cases.map((c, k) => ({ ok: k > 0, input: `case ${k}`, expected: '1', got: k > 0 ? '1' : '2', out: '', error: '' })) }), stop: () => {} };
    };
    await click('[data-testid="mk-code-submit"]');
    const { allCases, testCount } = await import('../../../lib/coding/cases');
    expect(seen.n).toBe(testCount(PROBLEM));
    expect(allCases(PROBLEM).length).toBe(seen.n);
    const put = server.calls.filter(([m, p]) => m === 'PUT' && p.endsWith('/code')).pop()[2];
    expect(put.result).toMatchObject({ passed: seen.n - 1, total: seen.n, verdict: 'wrong' });
    expect(put.code).toBe(seen.code);
    expect(q('[data-testid="mk-last"]').textContent).toBe(`Last submit: ${seen.n - 1} of ${seen.n} tests passed`);
  });

  it('keeps a Submit result short and honest', () => {
    const cases = Array.from({ length: 40 }, () => ({ ok: true, input: 'x'.repeat(500), expected: '1', got: '1', error: '' }));
    const r = submission({ status: 'ok', cases }, 40);
    expect(r).toMatchObject({ passed: 40, total: 40, verdict: 'accepted' });
    expect(r.cases).toHaveLength(30);
    expect(r.cases[0].input).toHaveLength(300);
    expect(submission({ status: 'ok', cases: cases.slice(0, 3) }, 5).verdict).toBe('wrong'); // a test that did not run is not passed
    expect(submission({ status: 'timeout' }, 5)).toMatchObject({ passed: 0, verdict: 'error' });
    expect(submission({ status: 'soon' }, 5)).toBeNull();
  });
});

describe('report', () => {
  it('shows scores, honesty counts, weak topic links, the review and the history', async () => {
    await startTest();
    await click('[data-testid="mk-opt-1"]');
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
    await act(async () => { document.dispatchEvent(new Event('visibilitychange')); });
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
    await settle();
    vi.setSystemTime(Date.now() + 10 * 60_000);
    await show('/me/practice/mock/report/att1');
    expect(q('[data-testid="mk-total"]').textContent).toBe('3/15');
    expect(q('[data-testid="mk-tabs"]').textContent).toBe('1');
    expect(q('[data-testid="mk-fullscreen"]').textContent).toBe('0');
    expect(qa('[data-testid^="mk-sec-"]').map((r) => r.dataset.testid)).toEqual(['mk-sec-numerical', 'mk-sec-verbal', 'mk-sec-coding']);
    expect(q('[data-testid="mk-sec-numerical"]').textContent).toContain('50%');
    expect(q('[data-testid="mk-sec-numerical"]').textContent).toContain('0:13');
    expect(q('[data-testid="mk-weak-aptitude-seating"]').getAttribute('href')).toBe('/me/practice/aptitude/seating?level=easy');
    expect(q(`[data-testid="mk-weak-coding-${PROBLEM.topic}"]`).getAttribute('href')).toBe(`/me/practice/coding?topic=${PROBLEM.topic}`);
    expect(q('[data-testid="mk-weak-aptitude-percentages"]')).toBeNull();
    // review: the question with my answer, the right one and its solution
    await click('[data-testid="mk-r-numerical-0"]');
    for (let i = 0; i < 20 && q('[data-testid="mk-review"]').textContent.includes('Loading'); i += 1) await settle();
    const review = q('[data-testid="mk-review"]');
    expect(review.textContent).toContain(FIXTURE.questions.percentages[0].solution.slice(0, 20));
    expect(review.querySelector('.ap-option[data-state="right"]')).toBeTruthy();
    // coding: my code and its tests
    expect(q('[data-testid="mk-code-review-0"]').textContent).toContain('Not submitted');
    expect(q('[data-testid="mk-history"]').textContent).toContain('General campus test');
    expect(q('[data-testid="mk-hist-att1"]').getAttribute('aria-current')).toBe('page');
  });
});

describe('focused test screen', () => {
  it('has no dashboard menu, bar or links while the test runs: only the test name, timer, Saved, steps, section and controls', async () => {
    await startTest();
    const focus = q('[data-testid="mk-focus"]');
    expect(focus.tagName).toBe('MAIN');
    expect(host.querySelectorAll('nav, header, .me-side, .me-tabs, .app-side')).toHaveLength(0);
    expect(host.querySelectorAll('a[href]')).toHaveLength(0);
    expect(host.textContent).not.toMatch(/Open builder|Edit menu|My dashboard/);
    expect(q('[data-testid="mk-test-name"]').textContent).toBe('General campus test');
    for (const id of ['mk-left', 'mk-saved', 'mk-steps', 'mk-question', 'mk-full-toggle', 'mk-submit-test']) expect(q(`[data-testid="${id}"]`), id).toBeTruthy();
  });

  it('wide screens: the question scrolls on the left, the palette, counts and Submit section sit in the side panel', async () => {
    await startTest();
    const main = q('[data-testid="mk-main"]');
    const side = q('[data-testid="mk-side"]');
    expect(main.contains(q('[data-testid="mk-question"]'))).toBe(true);
    for (const id of ['mk-prev', 'mk-next', 'mk-flag']) expect(main.contains(q(`[data-testid="${id}"]`)), id).toBe(true);
    for (const id of ['mk-map', 'mk-legend', 'mk-submit']) expect(side.contains(q(`[data-testid="${id}"]`)), id).toBe(true);
    await click('[data-testid="mk-submit"]');
    expect(side.contains(q('[data-testid="mk-confirm"]'))).toBe(true); // the confirm opens next to the button
  });
});

describe('full screen toggle', () => {
  let fsEl;
  const fire = async () => { await act(async () => { document.dispatchEvent(new Event('fullscreenchange')); }); await settle(); };
  const honestyCalls = () => server.calls.filter(([m, p, b]) => m === 'POST' && p.endsWith('/honesty') && b.kind === 'fullscreen');
  beforeEach(() => {
    fsEl = null;
    Object.defineProperty(document, 'fullscreenElement', { configurable: true, get: () => fsEl });
    document.documentElement.requestFullscreen = vi.fn(async () => { fsEl = document.documentElement; document.dispatchEvent(new Event('fullscreenchange')); });
    document.exitFullscreen = vi.fn(async () => { fsEl = null; document.dispatchEvent(new Event('fullscreenchange')); });
  });
  afterEach(() => { delete document.fullscreenElement; delete document.documentElement.requestFullscreen; delete document.exitFullscreen; });
  const toggle = () => q('[data-testid="mk-full-toggle"]');

  it('the label and state follow fullscreenchange, however full screen starts or ends', async () => {
    await startTest();
    expect(toggle().textContent).toBe('Full screen');
    expect(toggle().getAttribute('aria-pressed')).toBe('false');
    fsEl = document.documentElement; await fire(); // full screen from the browser's own menu
    expect(toggle().textContent).toBe('Exit full screen');
    expect(toggle().getAttribute('aria-label')).toBe('Exit full screen');
    expect(toggle().getAttribute('aria-pressed')).toBe('true');
    fsEl = null; await fire(); // Esc
    expect(toggle().textContent).toBe('Full screen');
    expect(q('[data-testid="mk-warn"]').textContent).toContain('You left full screen (1 time). This is shown on your report. Your test goes on.');
    expect(honestyCalls()).toHaveLength(1);
  });

  it('the button enters full screen, and its exit calls exitFullscreen and counts one exit, never a submit', async () => {
    await startTest();
    await click(toggle());
    expect(document.documentElement.requestFullscreen).toHaveBeenCalledTimes(1);
    await settle();
    expect(toggle().textContent).toBe('Exit full screen');
    expect(honestyCalls()).toHaveLength(0);
    await click(toggle());
    await settle();
    expect(document.exitFullscreen).toHaveBeenCalledTimes(1);
    expect(toggle().textContent).toBe('Full screen');
    expect(q('[data-testid="mk-warn"]').textContent).toContain(LEFT_BY_BUTTON);
    expect(honestyCalls()).toHaveLength(1);
    expect(server.state().honesty.fullscreen).toBe(1);
    // the next exit, by Esc, is the second one
    await click(toggle()); await settle();
    fsEl = null; await fire();
    expect(honestyCalls()).toHaveLength(2);
    expect(q('[data-testid="mk-warn"]').textContent).toContain('You left full screen (2 times).');
    expect(server.state().status).toBe('running');
    expect(server.calls.some(([m, p]) => m === 'POST' && p.includes('submit'))).toBe(false);
  });

  it('says so when the browser has no full screen', async () => {
    delete document.documentElement.requestFullscreen;
    const had = Object.getOwnPropertyDescriptor(Element.prototype, 'requestFullscreen');
    if (had) delete Element.prototype.requestFullscreen;
    try {
      await startTest();
      expect(typeof document.documentElement.requestFullscreen).not.toBe('function');
      await click(toggle());
      expect(q('[data-testid="mk-warn"]').textContent).toContain(NO_FULLSCREEN);
    } finally { if (had) Object.defineProperty(Element.prototype, 'requestFullscreen', had); }
  });
});

describe('submit test', () => {
  it('asks with the sections left, saves what is pending, ends the test on the server and opens the report', async () => {
    await startTest();
    await click('[data-testid="mk-submit-test"]');
    expect(q('[data-testid="mk-test-confirm"]').textContent).toContain('You have 3 sections left. Unanswered questions score 0. Submit the whole test now?');
    await click('[data-testid="mk-test-no"]');
    expect(q('[data-testid="mk-test-confirm"]')).toBeNull();
    await click('[data-testid="mk-submit"]'); await click('[data-testid="mk-confirm-yes"]');
    await click('[data-testid="mk-submit"]'); await click('[data-testid="mk-confirm-yes"]');
    expect(q('[data-testid="mk-codingsec"]')).toBeTruthy();
    // code typed a moment ago (its autosave has not gone yet) is saved before the test ends
    const ed = q('[data-testid="mk-fake-editor"]');
    const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
    await act(async () => { set.call(ed, 'def solve(n):\n    return 42\n'); ed.dispatchEvent(new Event('input', { bubbles: true })); });
    await settle();
    expect(server.calls.some(([m, p]) => m === 'PUT' && p.endsWith('/code'))).toBe(false);
    await click('[data-testid="mk-submit-test"]');
    expect(q('[data-testid="mk-test-confirm"]').textContent).toContain('You have 1 section left.');
    await click('[data-testid="mk-test-yes"]');
    for (let i = 0; i < 10 && !q('[data-testid="mk-report"]'); i += 1) await settle();
    const codeAt = server.calls.findIndex(([m, p, b]) => m === 'PUT' && p.endsWith('/code') && b.code?.includes('return 42'));
    const submitAt = server.calls.findIndex(([m, p]) => m === 'POST' && p === '/attempts/att1/submit');
    expect(codeAt).toBeGreaterThan(-1);
    expect(submitAt).toBeGreaterThan(codeAt);
    expect(server.state().status).toBe('finished');
    expect(q('[data-testid="mk-report"]')).toBeTruthy();
  });

  it('counts the current section and every later one (a fresh test has them all)', async () => {
    const { sectionsLeft, submitTestText } = await import('../../../lib/mock');
    expect(sectionsLeft([{ state: 'done' }, { state: 'current' }, { state: 'current' }, { state: 'upcoming' }])).toBe(3);
    expect(submitTestText(1)).toBe('You have 1 section left. Unanswered questions score 0. Submit the whole test now?');
    expect(submitTestText(2)).toBe('You have 2 sections left. Unanswered questions score 0. Submit the whole test now?');
  });
});

describe('leave-page warning', () => {
  const leave = () => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; };
  it('is on only while the test runs, and off once it is submitted or the page closes', async () => {
    const add = vi.spyOn(window, 'addEventListener');
    const remove = vi.spyOn(window, 'removeEventListener');
    try {
      expect(leave()).toBe(false);
      await show('/me/practice/mock');
      expect(add.mock.calls.filter(([t]) => t === 'beforeunload')).toHaveLength(0);
      await click('[data-testid="mk-start-general-campus"]');
      await click('[data-testid="mk-start-yes"]');
      expect(add.mock.calls.filter(([t]) => t === 'beforeunload')).toHaveLength(1);
      expect(leave()).toBe(true);
      await click('[data-testid="mk-submit-test"]');
      await click('[data-testid="mk-test-yes"]');
      for (let i = 0; i < 10 && !q('[data-testid="mk-report"]'); i += 1) await settle();
      expect(q('[data-testid="mk-report"]')).toBeTruthy();
      expect(remove.mock.calls.filter(([t]) => t === 'beforeunload')).toHaveLength(1);
      expect(leave()).toBe(false);
      // a running test whose page closes (unmount) removes it too
      server = fakeServer(); _setApiForTests(server.api);
      await startTest();
      expect(leave()).toBe(true);
      act(() => root.unmount()); root = createRoot(host);
      expect(leave()).toBe(false);
    } finally { add.mockRestore(); remove.mockRestore(); }
  });
});
