// @vitest-environment happy-dom
// Mock company tests, the company pattern-style tests against a fake server (fake people and answers): the cards (title,
// the not-affiliated note, "Not included yet", a shared block's time, no logos); the shared timer of a block (tabs move
// between its sections through the server, one countdown, Submit ends the whole block, and the next section starts by
// itself when the block's time is up); an SQL question (the SQL practice tables and editor, Run on the sample rows,
// Submit on every dataset with the SQL judge, the result saved with the query, SQLite only); the report's SQL review
// and shared-timer note; and the history's best score and trend per test, with a filter by test.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import FIXTURE from '../../../lib/aptitude/testFixture.json';
import JOINS from '../../../content/sql/problems/joins.json';
import { _setSourcesForTests } from '../../../lib/aptitude';
import { _setApiForTests } from '../../../lib/mock/api';
import { PROBLEMS } from '../../../lib/coding';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: MockHome, History } = await import('./MockHome');
const { default: MockAttempt } = await import('./MockAttempt');
const { default: MockReport } = await import('./MockReport');

const CODE = PROBLEMS.find((p) => p.level === 'medium');
const SQLP = JOINS.find((p) => p.level === 'medium');
const Q = (topic, k) => {
  const q = FIXTURE.questions[topic][k];
  return { qid: q.id, topic: q.topic, level: q.level, text: q.text, options: q.options };
};
const NOTE = (c) => `Pattern-style practice test, not affiliated with ${c}. Based on reported 2026 patterns; real tests may differ.`;

const TESTS = [
  {
    id: 'accenture', name: 'Accenture-style test', company: 'Accenture', line: 'Fake line.', questions: 7, seconds: 300,
    notIncluded: ['Pseudocode', 'MS Office', 'Networking and Cloud MCQs'],
    blocks: [{ id: 'cognitive', name: 'Cognitive and technical', seconds: 180 }],
    sections: [
      { id: 'verbal', name: 'Verbal ability', kind: 'verbal', count: 2, sql: 0, seconds: 180, block: 'cognitive' },
      { id: 'reasoning', name: 'Reasoning ability', kind: 'aptitude', count: 2, sql: 0, seconds: 180, block: 'cognitive' },
      { id: 'numerical', name: 'Numerical ability', kind: 'aptitude', count: 1, sql: 0, seconds: 180, block: 'cognitive' },
      { id: 'coding', name: 'Coding', kind: 'coding', count: 2, sql: 0, seconds: 120, block: null },
    ],
  },
  {
    id: 'cognizant-genc', name: 'Cognizant GenC-style test', company: 'Cognizant', line: 'Fake line.', questions: 3, seconds: 180,
    notIncluded: ['Communication round'], blocks: [],
    sections: [
      { id: 'numerical', name: 'Numerical ability', kind: 'aptitude', count: 1, sql: 0, seconds: 60, block: null },
      { id: 'coding', name: 'Coding and SQL', kind: 'coding', count: 2, sql: 1, seconds: 120, block: null },
    ],
  },
  { id: 'tcs-nqt', name: 'TCS NQT-style test', company: 'TCS', line: '', questions: 1, seconds: 60, notIncluded: [], blocks: [], sections: [{ id: 'numerical', name: 'Numerical ability', kind: 'aptitude', count: 1, sql: 0, seconds: 60, block: null }] },
];

const PLANS = {
  accenture: [
    { id: 'verbal', name: 'Verbal ability', kind: 'verbal', seconds: 180, block: 'cognitive', questions: [Q('reading-comprehension', 0), Q('reading-comprehension', 1)] },
    { id: 'reasoning', name: 'Reasoning ability', kind: 'aptitude', seconds: 180, block: 'cognitive', questions: [Q('seating', 0), Q('seating', 1)] },
    { id: 'numerical', name: 'Numerical ability', kind: 'aptitude', seconds: 180, block: 'cognitive', questions: [Q('percentages', 0)] },
    { id: 'coding', name: 'Coding', kind: 'coding', seconds: 120, block: null, problems: [{ pid: CODE.id, topic: CODE.topic, level: 'medium', type: 'code', lang: null, code: '', result: null }] },
  ],
  'cognizant-genc': [
    { id: 'numerical', name: 'Numerical ability', kind: 'aptitude', seconds: 60, block: null, questions: [Q('percentages', 1)] },
    { id: 'coding', name: 'Coding and SQL', kind: 'coding', seconds: 120, block: null, problems: [
      { pid: CODE.id, topic: CODE.topic, level: 'medium', type: 'code', lang: null, code: '', result: null },
      { pid: SQLP.id, topic: 'joins', level: 'medium', type: 'sql', lang: 'sqlite', code: '', result: null },
    ] },
  ],
};

/** A fake server with the engine's rules for blocks: members start together and share one deadline, `open` moves only
 *  inside the current block, submit and time up end the whole block. */
function fakeServer() {
  const calls = [];
  let a = null;
  const block = (i) => (a.sections[i].block ? a.sections.map((s, k) => (s.block === a.sections[i].block ? k : -1)).filter((k) => k >= 0) : [i]);
  const close = (i, by, t) => {
    const m = block(i);
    for (const k of m) a.sections[k].endedBy = by;
    const n = Math.max(...m) + 1;
    if (n < a.sections.length) { a.current = n; for (const k of block(n)) a.sections[k].startedAt = t; } else a.status = 'finished';
  };
  const advance = () => {
    while (a.status === 'running') {
      const s = a.sections[a.current];
      const d = s.startedAt + s.seconds * 1000;
      if (Date.now() < d) break;
      close(a.current, 'time', d);
    }
  };
  const outline = () => a.sections.map((s, i) => ({ id: s.id, name: s.name, kind: s.kind, seconds: s.seconds, block: s.block, count: (s.items || s.problems).length, state: s.endedBy ? 'done' : block(a.current).includes(i) ? 'current' : 'upcoming' }));
  const blocks = { cognitive: { name: 'Cognitive and technical', seconds: 180 } };
  const view = () => {
    if (a.status === 'finished') return report();
    const s = a.sections[a.current];
    const section = { index: a.current, id: s.id, name: s.name, kind: s.kind, seconds: s.seconds, block: s.block, blockSections: block(a.current), remainingMs: Math.max(0, s.startedAt + s.seconds * 1000 - Date.now()) };
    if (s.kind === 'coding') section.problems = s.problems.map((p) => ({ ...p }));
    else { section.questions = s.questions; section.items = s.items.map((x) => ({ ...x })); }
    return { id: 'att1', testId: a.testId, name: a.name, status: 'running', sections: outline(), blocks, section, passages: FIXTURE.passages['reading-comprehension'], honesty: { tab: 0, fullscreen: 0 } };
  };
  const report = () => ({
    id: 'att1', testId: a.testId, name: a.name, status: 'finished', startedAt: 1, finishedAt: 2, summary: { score: 6, max: 30, pct: 20 }, honesty: { tab: 0, fullscreen: 0 }, blocks,
    sections: a.sections.map((s) => (s.kind === 'coding'
      ? { id: s.id, name: s.name, kind: s.kind, block: s.block, seconds: s.seconds, endedBy: s.endedBy, score: 6, max: 20, accuracy: 0, usedSeconds: 60, avgSeconds: 30, problems: s.problems.map((p) => ({ ...p, marks: p.result ? Math.floor((10 * p.result.passed) / p.result.total) : 0, max: 10 })) }
      : { id: s.id, name: s.name, kind: s.kind, block: s.block, seconds: s.seconds, endedBy: s.endedBy, score: 0, max: s.items.length, accuracy: 0, usedSeconds: 10, avgSeconds: 5, items: s.items.map((x) => ({ ...x, topic: 'percentages', level: 'easy', answer: 0, right: false })) })),
    topics: [{ kind: 'sql', topic: 'joins', right: 0, total: 1, pct: 0, level: 'medium', weak: true }],
  });
  const api = async (path, { method = 'GET', body } = {}) => {
    const p = path.replace('/api/me/mock', '');
    calls.push([method, p, body]);
    if (p === '') return { tests: TESTS, attempts: [], running: null };
    if (p === '/attempts' && method === 'POST') {
      const t = TESTS.find((x) => x.id === body.testId);
      a = { testId: t.id, name: t.name, status: 'running', current: 0, sections: PLANS[t.id].map((s) => ({ ...s, startedAt: null, endedBy: null, ...(s.questions ? { items: s.questions.map((q) => ({ qid: q.qid, choice: null, flagged: false, visited: false, seconds: 0 })) } : {}) })) };
      for (const k of block(0)) a.sections[k].startedAt = Date.now();
      return view();
    }
    advance();
    const rest = p.replace('/attempts/att1', '');
    if (rest === '') return view();
    if (rest === '/answers') {
      if (!block(a.current).includes(body.section)) throw Object.assign(new Error('Time is up for this section.'), { status: 409 });
      const it = a.sections[body.section].items.find((x) => x.qid === body.qid);
      if ('choice' in body) { it.choice = body.choice; it.visited = true; }
      if (body.visited) it.visited = true;
      if ('flagged' in body) it.flagged = body.flagged;
      if ('seconds' in body) it.seconds = body.seconds;
      return { saved: true, item: { ...it }, status: a.status, current: a.current };
    }
    if (rest === '/code') {
      const pr = a.sections[body.section].problems.find((x) => x.pid === body.pid);
      if (body.lang && (body.lang === 'sqlite') !== (pr.type === 'sql')) throw Object.assign(new Error('bad lang'), { status: 400 });
      Object.assign(pr, Object.fromEntries(Object.entries(body).filter(([k, v]) => ['lang', 'code', 'result'].includes(k) && v !== undefined)));
      return { saved: true, result: pr.result, status: a.status, current: a.current };
    }
    if (rest === '/honesty') return { honesty: { tab: 0, fullscreen: 0 }, status: a.status };
    const m = /^\/sections\/(\d+)\/(submit|open)$/.exec(rest);
    if (m) {
      const n = Number(m[1]);
      if (a.status !== 'running' || !block(a.current).includes(n)) throw Object.assign(new Error('no'), { status: 409 });
      if (m[2] === 'open') a.current = n; else close(n, 'submit', Date.now());
      return view();
    }
    throw new Error(`no route ${method} ${p}`);
  };
  return { api, calls, state: () => a };
}

let host; let root; let server; let sqlJobs;
const q = (sel) => host.querySelector(sel);
const qa = (sel) => [...host.querySelectorAll(sel)];
const settle = async () => { for (let i = 0; i < 10; i += 1) await act(async () => { await Promise.resolve(); }); };
const Editor = ({ files, onChange, label }) => <textarea aria-label={label} data-testid="mk-fake-editor" value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />;
/** The SQL worker, faked: the preview tables; a check gets every setup, and the last hidden dataset differs. */
const sqlRun = (job) => {
  sqlJobs.push(job);
  if (job.mode === 'preview') return { done: Promise.resolve({ status: 'preview', tables: [{ name: 'employees', columns: ['id', 'name'], types: ['INTEGER', 'TEXT'], rows: [[1, 'Asha']] }] }), stop: () => {} };
  const runs = job.setups.map((_, k) => ({ got: { columns: ['name'], rows: [[`r${k}`]] }, expected: { columns: ['name'], rows: [[k === 3 ? 'other' : `r${k}`]] } }));
  return { done: Promise.resolve({ status: 'ok', runs }), stop: () => {} };
};
const show = async (path) => {
  act(() => root.unmount()); root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/practice/mock" element={<MockHome />} />
          <Route path="/me/practice/mock/attempt/:id" element={<MockAttempt codingProps={{ run: () => ({ done: Promise.resolve({ status: 'ok', cases: [] }), stop: () => {} }), sqlRun, Editor }} />} />
          <Route path="/me/practice/mock/report/:id" element={<MockReport />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await settle();
};
const click = async (sel) => { const el = typeof sel === 'string' ? q(sel) : sel; expect(el, String(sel)).toBeTruthy(); await act(async () => { el.click(); }); await settle(); };
const tick = async (ms) => { await act(async () => { vi.advanceTimersByTime(ms); }); await settle(); };
const typeIn = async (el, text) => {
  const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
  await act(async () => { set.call(el, text); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await settle();
};
/** Waits (real time: setTimeout is not faked) for something that loads a file, such as the SQL topic's problems. */
const waitFor = async (fn) => {
  for (let i = 0; i < 150 && !fn(); i += 1) await act(async () => { await new Promise((r) => { setTimeout(r, 20); }); });
  await settle();
  expect(fn()).toBeTruthy();
};

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'Date'] });
  vi.setSystemTime(new Date('2026-12-07T10:00:00Z'));
  _setSourcesForTests({ questions: FIXTURE.questions, passages: FIXTURE.passages });
  server = fakeServer();
  sqlJobs = [];
  _setApiForTests(server.api);
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); _setSourcesForTests(); _setApiForTests(null); });

const begin = async (id) => {
  await show('/me/practice/mock');
  await click(`[data-testid="mk-start-${id}"]`);
  await click('[data-testid="mk-start-yes"]');
  expect(q('[data-testid="mk-run"]')).toBeTruthy();
};

describe('company test cards', () => {
  it('show the title, the not-affiliated note and what is not included yet, with no logos', async () => {
    await show('/me/practice/mock');
    for (const [id, company] of [['accenture', 'Accenture'], ['cognizant-genc', 'Cognizant'], ['tcs-nqt', 'TCS']]) {
      const card = q(`[data-testid="mk-test-${id}"]`);
      expect(card.querySelector('.px-card-title').textContent).toBe(TESTS.find((t) => t.id === id).name);
      expect(q(`[data-testid="mk-note-${id}"]`).textContent).toBe(NOTE(company));
      expect(card.querySelector('img, svg[data-logo]')).toBeNull();
    }
    expect(q('[data-testid="mk-missing-accenture"]').textContent).toBe('Not included yet: Pseudocode, MS Office, Networking and Cloud MCQs.');
    expect(q('[data-testid="mk-missing-cognizant-genc"]').textContent).toBe('Not included yet: Communication round.');
    expect(q('[data-testid="mk-missing-tcs-nqt"]')).toBeNull(); // nothing missing: no line
    expect(q('[data-testid="mk-test-tcs-nqt"]').textContent).toContain('TCS NQT-style test');
  });

  it('a shared block shows one time for its sections, and an SQL question is named', async () => {
    await show('/me/practice/mock');
    const rows = qa('[data-testid="mk-test-accenture"] tbody tr');
    expect(rows.map((r) => r.querySelector('th').textContent)).toEqual(['Verbal ability', 'Reasoning ability', 'Numerical ability', 'Coding']);
    const cell = rows[0].querySelectorAll('td')[1];
    expect(cell.getAttribute('rowspan')).toBe('3');
    expect(cell.textContent).toBe('3 min shared: Cognitive and technical');
    expect(rows[1].querySelectorAll('td')).toHaveLength(1);
    const cog = qa('[data-testid="mk-test-cognizant-genc"] tbody tr');
    expect(cog[1].textContent).toContain('1 problem, 1 SQL query');
    expect(q('[data-testid="mk-test-cognizant-genc"]').textContent).toContain('Aptitude, Coding, SQL');
    await click('[data-testid="mk-start-accenture"]');
    expect(q('[data-testid="mk-rules"]').textContent).toContain('Cognitive and technical is one timer of 3 min for Verbal ability, Reasoning ability, Numerical ability');
  });
});

describe('shared timer', () => {
  it('moves between the block sections through the server with one countdown', async () => {
    await begin('accenture');
    expect(q('[data-testid="mk-left"]').textContent).toBe('3:00');
    expect(qa('[data-testid^="mk-block-tab-"]').map((b) => b.textContent)).toEqual(['Verbal ability (2)', 'Reasoning ability (2)', 'Numerical ability (1)']);
    expect(q('[data-testid="mk-block-tab-3"]')).toBeNull(); // coding is not in the block
    await click('[data-testid="mk-opt-1"]');
    await tick(40_000);
    await click('[data-testid="mk-block-tab-2"]');
    expect(server.calls).toContainEqual(['POST', '/attempts/att1/sections/2/open', undefined]);
    expect(q('[data-testid="mk-question"]').textContent).toContain('Question 1 of 1');
    expect(q('[data-testid="mk-block-tab-2"]').getAttribute('aria-selected')).toBe('true');
    expect(q('[data-testid="mk-left"]').textContent).toBe('2:20'); // the same clock: moving does not reset it
    expect(q('[data-testid="mk-note"]')).toBeNull();
    expect(qa('[data-testid="mk-steps"] li').map((li) => li.dataset.state)).toEqual(['current', 'current', 'current', 'upcoming']);
    await click('[data-testid="mk-opt-0"]');
    const saves = server.calls.filter(([m, p]) => m === 'PUT' && p.endsWith('/answers')).map(([, , b]) => b);
    expect(saves).toContainEqual({ section: 0, qid: 'apt-reading-comprehension-e1', choice: 1 });
    expect(saves).toContainEqual({ section: 2, qid: 'apt-percentages-e1', choice: 0 });
    await click('[data-testid="mk-block-tab-0"]');
    expect(q('[data-testid="mk-opt-1"]').getAttribute('aria-checked')).toBe('true'); // the answer is kept
  });

  it('moves on to the next section by itself when the block time is up', async () => {
    await begin('accenture');
    await click('[data-testid="mk-block-tab-1"]');
    await tick(181_000);
    await settle();
    expect(q('[data-testid="mk-note"]').textContent).toBe('Time is up for Cognitive and technical. Your answers are saved. Coding has started.');
    expect(q('[data-testid="mk-codingsec"]')).toBeTruthy();
    expect(q('[data-testid="mk-block"]')).toBeNull();
    expect(server.state().sections.slice(0, 3).map((s) => s.endedBy)).toEqual(['time', 'time', 'time']);
    expect(server.calls.some(([m, p]) => m === 'POST' && p.includes('/submit'))).toBe(false);
  });

  it('Submit ends the whole block after saying so', async () => {
    await begin('accenture');
    expect(q('[data-testid="mk-submit"]').textContent).toBe('Submit all sections');
    await click('[data-testid="mk-submit"]');
    expect(q('[data-testid="mk-confirm"]').textContent).toContain('This ends every section of Cognitive and technical: Verbal ability, Reasoning ability, Numerical ability.');
    await click('[data-testid="mk-confirm-yes"]');
    expect(q('[data-testid="mk-note"]').textContent).toBe('Cognitive and technical is submitted. Coding has started.');
    expect(server.state().sections.slice(0, 3).map((s) => s.endedBy)).toEqual(['submit', 'submit', 'submit']);
  });

  it('a refused move reloads the attempt instead of breaking the page', async () => {
    await begin('accenture');
    vi.setSystemTime(Date.now() + 200_000); // the block is over on the server, the page has not noticed yet
    await click('[data-testid="mk-block-tab-1"]');
    expect(q('[data-testid="mk-codingsec"]')).toBeTruthy();
  });
});

describe('SQL question', () => {
  it('shows the tables and the editor, runs on the sample rows and submits every dataset', async () => {
    await begin('cognizant-genc');
    await click('[data-testid="mk-submit"]'); await click('[data-testid="mk-confirm-yes"]');
    expect(q('[data-testid="mk-sql-rules"]').textContent).toContain('SQLite');
    expect(q('[data-testid="mk-ptab-1"]').textContent).toContain('SQL 2');
    await click('[data-testid="mk-ptab-1"]');
    await waitFor(() => q('[data-testid="sq-tables"]'));
    expect(q('[data-testid="mk-sql-text"]').textContent).toBe(SQLP.text);
    expect(q('[data-testid="sq-tables"]').textContent).toContain('employees');
    expect(host.textContent).not.toContain(SQLP.answer.trim()); // no model answer during the test
    expect(q('[data-testid="pp-hints"]')).toBeNull();
    const query = 'SELECT e.name, m.name FROM employees e LEFT JOIN employees m ON m.id = e.manager_id;';
    await typeIn(q('[data-testid="mk-fake-editor"]'), query);
    await click('[data-testid="mk-sql-run"]');
    const runJob = sqlJobs.filter((j) => j.mode === 'check').pop();
    expect(runJob.setups).toHaveLength(1); // Run: the sample rows only
    expect(runJob.user).toBe(query);
    expect(runJob.dialect).toBeUndefined(); // SQLite
    expect(q('[data-testid="mk-sql-result"]').textContent).toContain('Matches the expected output');
    await click('[data-testid="mk-sql-submit"]');
    const subJob = sqlJobs.filter((j) => j.mode === 'check').pop();
    expect(subJob.setups).toHaveLength(1 + SQLP.checks.length);
    const put = server.calls.filter(([m, p, b]) => m === 'PUT' && p.endsWith('/code') && b.result).pop()[2];
    expect(put).toMatchObject({ section: 1, pid: SQLP.id, lang: 'sqlite', code: query });
    expect(put.result).toMatchObject({ passed: SQLP.checks.length, total: SQLP.checks.length + 1, verdict: 'wrong' });
    expect(put.result.cases.map((c) => c.input)).toEqual(['Sample rows', ...SQLP.checks.map((_, k) => `Hidden test ${k + 1}/${SQLP.checks.length}`)]);
    expect(put.result.cases[3]).toMatchObject({ ok: false, expected: '1 rows, 1 columns', got: '1 rows, 1 columns' });
    expect(q('[data-testid="mk-sql-last"]').textContent).toBe(`Last submit: ${SQLP.checks.length} of ${SQLP.checks.length + 1} datasets passed`);
    expect(q('[data-testid="mk-sql-result"]').textContent).not.toContain('other'); // no hidden expected rows on screen
    // the report: my query and the result per dataset
    vi.setSystemTime(Date.now() + 10 * 60_000);
    await show('/me/practice/mock/report/att1');
    await click(q('[data-testid="mk-review-coding"] summary'));
    const rev = q('[data-testid="mk-sql-review-1"]');
    expect(rev.querySelector('[data-testid="mk-your-query"]').textContent).toBe(query);
    expect(qa('[data-testid="mk-sql-datasets"] li').map((li) => li.dataset.ok)).toEqual(['yes', 'yes', 'yes', 'no']);
    expect(rev.textContent).toContain('Hidden test 3/3');
    expect(rev.textContent).toContain('7 of 10 marks'); // 3 of 4 datasets: floor(10 * 3 / 4)
    expect(q('[data-testid="mk-weak-sql-joins"]').getAttribute('href')).toBe('/me/practice/sql?topic=joins');
  });

  it('a blank query is not run or saved', async () => {
    await begin('cognizant-genc');
    await click('[data-testid="mk-submit"]'); await click('[data-testid="mk-confirm-yes"]');
    await click('[data-testid="mk-ptab-1"]');
    await waitFor(() => q('[data-testid="sq-tables"]'));
    await typeIn(q('[data-testid="mk-fake-editor"]'), '-- nothing yet\n');
    await click('[data-testid="mk-sql-submit"]');
    expect(q('[data-testid="mk-sql-result"]').textContent).toBe('Write a query first.');
    expect(sqlJobs.filter((j) => j.mode === 'check')).toHaveLength(0);
  });
});

describe('report of a block', () => {
  it('marks the sections that shared a timer', async () => {
    await begin('accenture');
    vi.setSystemTime(Date.now() + 10 * 60_000);
    await show('/me/practice/mock/report/att1');
    expect(q('[data-testid="mk-shared-verbal"]').textContent).toBe(' (shared timer: Cognitive and technical)');
    expect(q('[data-testid="mk-shared-coding"]')).toBeNull();
  });
});

describe('history', () => {
  const at = (d) => Date.parse(`2026-12-0${d}T10:00:00Z`);
  const ATTEMPTS = [ // newest first, as the server sends them
    { id: 'h6', testId: 'wipro', name: 'Wipro-style test', status: 'running', score: null, max: null, pct: null, at: at(7) },
    { id: 'h5', testId: 'tcs-nqt', name: 'TCS NQT-style test', status: 'finished', score: 50, max: 100, pct: 50, at: at(6) },
    { id: 'h4', testId: 'wipro', name: 'Wipro-style test', status: 'finished', score: 30, max: 56, pct: 54, at: at(5) },
    { id: 'h3', testId: 'tcs-nqt', name: 'TCS NQT-style test', status: 'finished', score: 70, max: 100, pct: 70, at: at(4) },
    { id: 'h2', testId: 'tcs-nqt', name: 'TCS NQT-style test', status: 'finished', score: 40, max: 100, pct: 40, at: at(3) },
    { id: 'h1', testId: 'wipro', name: 'Wipro-style test', status: 'finished', score: 20, max: 56, pct: 36, at: at(2) },
  ];
  const render = async () => {
    await act(async () => { root.render(<MemoryRouter><History attempts={ATTEMPTS} /></MemoryRouter>); });
    await settle();
  };

  it('shows the best score and the trend per test', async () => {
    await render();
    expect(qa('[data-testid="mk-best"] > li').map((li) => li.dataset.testid)).toEqual(['mk-best-tcs-nqt', 'mk-best-wipro']);
    expect(q('[data-testid="mk-best-score-tcs-nqt"]').textContent).toBe('Best 70/100 (70%)');
    expect(q('[data-testid="mk-best-score-tcs-nqt"]').getAttribute('href')).toBe('/me/practice/mock/report/h3');
    expect(q('[data-testid="mk-best-score-wipro"]').textContent).toBe('Best 30/56 (54%)');
    expect(q('[data-testid="mk-best-tcs-nqt"]').textContent).toContain('3 attempts');
    expect(q('[data-testid="mk-trend-tcs-nqt"]').getAttribute('aria-label')).toBe('Last 3 scores, oldest first: 40%, 70%, 50%; up');
    expect(qa('[data-testid="mk-trend-wipro"] .mk-trend-bar').map((b) => b.dataset.pct)).toEqual(['36', '54']);
  });

  it('filters the attempts by test', async () => {
    await render();
    expect(qa('[data-testid="mk-history"] li')).toHaveLength(6);
    const sel = q('[data-testid="mk-history-filter"]');
    expect([...sel.options].map((o) => o.textContent)).toEqual(['All tests', 'Wipro-style test', 'TCS NQT-style test']);
    await act(async () => { sel.value = 'tcs-nqt'; sel.dispatchEvent(new Event('change', { bubbles: true })); });
    await settle();
    expect(qa('[data-testid="mk-history"] a').map((x) => x.dataset.testid)).toEqual(['mk-hist-h5', 'mk-hist-h3', 'mk-hist-h2']);
  });
});
