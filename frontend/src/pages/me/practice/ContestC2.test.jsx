// @vitest-environment happy-dom
// Contest PR C2, the Aptitude Sprint and SQL Challenge pages against a fake server (fake people and data): nothing of
// the questions before the start; the Sprint on the mock-test screen (answers saved, never marked right or wrong while
// it runs, Clear sends no answer, the honesty warning, Submit test locks the sheet) and its results (score, right /
// wrong / skipped, explanations); the SQL Challenge's tabs, tables, Run and Submit judged by the server (a wrong
// submit's penalty line, an error free), paste blocked, and the ended view (reference query, practice submits); and
// the Contests page's kind list (the right page for each kind).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { C2_KINDS, _setApiForTests, duration, kindPage, phaseLine, signed, sprintItems } from '../../../lib/contests/c2';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: ContestSprint } = await import('./ContestSprint');
const { default: ContestSql, NO_PASTE, tabState } = await import('./ContestSql');
const { default: MockFocusLayout } = await import('./MockFocusLayout');

const QS = [
  { qid: 'q1', letter: 'A', level: 'easy', points: 4, topic: 'percentages', text: 'Fake question one?', options: ['10', '20', '30', '40'] },
  { qid: 'q2', letter: 'B', level: 'medium', points: 4, topic: 'series', text: 'Fake question two?', options: ['1', '2', '3', '4'] },
];
const ANSWERS = { q1: 1, q2: 3 };
const TABLE = { name: 'pets', columns: ['id', 'name'], types: ['INTEGER', 'TEXT'], rows: [[1, 'Bholu'], [2, null]] };
const PROBS = [
  { id: 'p1', letter: 'A', level: 'easy', points: 3, title: 'Named pets', statement: 'Return the names of pets with a name.', tables: [TABLE], samples: [{ name: 'Sample rows', note: '' }], ordered: false, languages: [{ key: 'sql', label: 'SQL (SQLite)', starter: '-- Write your SQL here (SQLite)\n' }], hiddenCount: 3 },
  { id: 'p2', letter: 'B', level: 'hard', points: 7, title: 'Pet count', statement: 'Count the pets.', tables: [TABLE], samples: [], ordered: false, languages: [{ key: 'sql', label: 'SQL (SQLite)', starter: '' }], hiddenCount: 2 },
];

function fakeServer() {
  const calls = [];
  const st = { phase: 'upcoming', registered: true, finished: false, answers: {}, honesty: { tab: 0, fullscreen: 0 }, status: {} };
  const head = (kind) => ({ id: `${kind}-x`, kind, title: kind === 'aptitude' ? 'Aptitude Sprint, 16 Dec 2026' : 'SQL Challenge, 19 Dec 2026', phase: st.phase, registered: st.registered, remainingMs: st.phase === 'live' ? 600000 : 0, startsInMs: st.phase === 'upcoming' ? 3600000 : 0, honesty: { ...st.honesty } });
  const over = () => st.phase === 'ended';
  const sprint = () => {
    const base = { ...head('aptitude'), count: 2, rules: { right: 4, wrong: -1, skipped: 0 }, finished: st.finished, outline: QS.map((x) => ({ id: x.qid, letter: x.letter, level: x.level, points: 4 })), questions: [], items: [] };
    if (st.phase === 'upcoming' || (st.phase === 'live' && !st.registered)) return base;
    const questions = QS.map((x) => (over() ? { ...x, answer: ANSWERS[x.qid], explanation: `Because of ${x.qid}.` } : { ...x }));
    const items = QS.map((x) => ({ qid: x.qid, choice: st.answers[x.qid] ?? null, ...(over() ? { right: st.answers[x.qid] === ANSWERS[x.qid] } : {}) }));
    return { ...base, questions, items, ...(over() ? { result: { score: 3, right: 1, wrong: 1, skipped: 0, time: 125, max: 8 } } : {}) };
  };
  const sql = () => {
    const base = { ...head('sql'), outline: PROBS.map((p) => ({ id: p.id, letter: p.letter, level: p.level, points: p.points })), problems: [], status: {} };
    if (st.phase === 'upcoming' || (st.phase === 'live' && !st.registered)) return base;
    return { ...base, problems: PROBS.map((p) => (over() ? { ...p, solutions: { sql: 'SELECT name FROM pets WHERE name IS NOT NULL;' }, explanation: 'IS NOT NULL keeps named pets.' } : { ...p })), status: { ...st.status } };
  };
  const sample = (ok) => ({ passed: ok, name: 'Sample rows', got: ok ? { columns: ['name'], rows: [['Bholu']], total: 1 } : { columns: ['name'], rows: [['Bholu'], [null]], total: 2 }, expected: { columns: ['name'], rows: [['Bholu']], total: 1 } });
  const api = async (path, { method = 'GET', body } = {}) => {
    const p = path.replace('/api/me/contests', '');
    calls.push([method, p, body]);
    if (p === '/aptitude-x/sprint') return sprint();
    if (p === '/aptitude-x/sprint/answers') {
      if (st.phase !== 'live' || st.finished) throw Object.assign(new Error('Time is up.'), { status: 409 });
      st.answers[body.pid] = body.choice;
      return { saved: true, qid: body.pid, choice: body.choice };
    }
    if (p === '/aptitude-x/sprint/finish') { st.finished = true; return sprint(); }
    if (p.endsWith('/honesty')) { st.honesty[body.kind] += 1; return { honesty: { ...st.honesty } }; }
    if (p === '/sql-x/sql') return sql();
    const m = /^\/sql-x\/sql\/(p\d)\/(run|submit)$/.exec(p);
    if (m) {
      const code = body.code || '';
      if (/SELEC /.test(code)) return { verdict: 'compile_error', passed: 0, total: 4, samples: [{ passed: false, name: 'Sample rows', got: { error: 'near "SELEC": syntax error' }, expected: sample(true).expected }], error: 'near "SELEC": syntax error', ...(m[2] === 'submit' ? { practice: over() } : {}) };
      const ok = /IS NOT NULL/i.test(code);
      if (m[2] === 'run') return { verdict: ok ? 'accepted' : 'wrong', passed: ok ? 1 : 0, total: 1, samples: [sample(ok)], error: '' };
      if (!over()) {
        const s = st.status[m[1]] || { solved: false, wrong: 0, last: null };
        st.status[m[1]] = { ...s, solved: s.solved || ok, wrong: s.wrong + (ok || s.solved ? 0 : 1), last: ok ? 'accepted' : 'wrong' };
      }
      return { verdict: ok ? 'accepted' : 'wrong', passed: ok ? 4 : 2, total: 4, samples: [sample(ok)], error: '', practice: over() };
    }
    throw new Error(`no route ${method} ${p}`);
  };
  return { api, calls, st };
}

let host; let root; let server;
const q = (sel) => host.querySelector(sel);
const qa = (sel) => [...host.querySelectorAll(sel)];
const settle = async () => { for (let i = 0; i < 8; i += 1) await act(async () => { await Promise.resolve(); }); };
const Editor = ({ files, onChange, label }) => <textarea aria-label={label} data-testid="cq-fake-editor" value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />;
const show = async (path) => {
  act(() => root.unmount()); root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route element={<MockFocusLayout />}>
            <Route path="/me/practice/contests/:id/sprint" element={<ContestSprint />} />
          </Route>
          <Route path="/me/practice/contests/:id/sql" element={<ContestSql Editor={Editor} />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await settle();
};
const click = async (sel) => { const el = typeof sel === 'string' ? q(sel) : sel; expect(el, String(sel)).toBeTruthy(); await act(async () => { el.click(); }); await settle(); };
const type = async (el, text) => {
  const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
  await act(async () => { set.call(el, text); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await settle();
};
const answers = () => server.calls.filter(([m, p]) => m === 'PUT' && p.endsWith('/answers')).map(([, , b]) => b);

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'Date'] });
  vi.setSystemTime(new Date('2026-12-16T14:35:00Z'));
  server = fakeServer();
  _setApiForTests(server.api);
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); _setApiForTests(null); });

describe('the Contests page kinds', () => {
  it('lists both kinds with their times and opens the right page for each', () => {
    expect(C2_KINDS.aptitude.label).toBe('Aptitude Sprint');
    expect(C2_KINDS.aptitude.when).toBe('Every Wednesday, 8:00-8:30 pm IST');
    expect(C2_KINDS.aptitude.scoring).toContain('+4 for a right answer, -1 for a wrong one, 0 for a skipped one');
    expect(C2_KINDS.sql.when).toBe('Every 2nd Saturday, 8:00-9:00 pm IST');
    expect(kindPage('aptitude', 'aptitude-2026-12-16')).toBe('/me/practice/contests/aptitude-2026-12-16/sprint');
    expect(kindPage('sql', 'sql-2026-12-19')).toBe('/me/practice/contests/sql-2026-12-19/sql');
    expect(kindPage('coding', 'coding-2026-12-13')).toBe(''); // C1's own page
    expect([signed(4), signed(-1), signed(0)]).toEqual(['+4', '-1', '0']);
    expect([duration(125), duration(3725)]).toEqual(['2:05', '1:02:05']);
    expect(sprintItems({ items: [{ qid: 'a', choice: 2 }, { qid: 'b', choice: null }] }).map((x) => [x.choice, x.visited])).toEqual([[2, true], [null, false]]);
    expect(phaseLine({ phase: 'live', registered: true })).toBe('');
    expect(tabState({ solved: false, wrong: 2, last: 'wrong' })).toBe('2 wrong');
  });
  it('says the preview build cannot run a contest', async () => {
    _setApiForTests(null);
    await show('/me/practice/contests/aptitude-x/sprint');
    expect(q('[data-testid="cs-unavailable"]')).toBeTruthy();
  });
});

describe('the Aptitude Sprint', () => {
  it('shows only the rules and the countdown before the start', async () => {
    await show('/me/practice/contests/aptitude-x/sprint');
    expect(q('[data-testid="cs-rules"]').textContent).toContain('2 questions. +4 for a right answer, -1 for a wrong one, 0 for a skipped one.');
    expect(q('[data-testid="cs-start-left"]')).toBeTruthy();
    expect(host.textContent).not.toContain('Fake question');
    expect(q('[data-testid="mk-question"]')).toBeNull();
  });
  it('runs on the mock-test screen: answers saved, never marked, Clear sends no answer, honesty is a warning', async () => {
    server.st.phase = 'live';
    await show('/me/practice/contests/aptitude-x/sprint');
    expect(q('[data-testid="cs-run"]')).toBeTruthy();
    expect(q('[data-testid="mk-question"]').textContent).toContain('Fake question one?');
    expect(q('[data-testid="cs-left"]').textContent).toBe('10:00');
    await click('[data-testid="mk-opt-2"]');
    expect(answers()).toEqual([{ pid: 'q1', choice: 2 }]);
    expect(q('[data-state="right"]')).toBeNull(); // nothing says right or wrong while it runs
    expect(q('[data-state="wrong"]')).toBeNull();
    await click('[data-testid="mk-clear"]');
    expect(answers()[1]).toEqual({ pid: 'q1', choice: null });
    await click('[data-testid="mk-flag"]'); // a flag stays on this screen
    expect(answers()).toHaveLength(2);
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
    await act(async () => { document.dispatchEvent(new Event('visibilitychange')); });
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
    await settle();
    expect(q('[data-testid="cs-warn"]').textContent).toContain('You left the contest tab (1 time)');
    expect(server.st.honesty.tab).toBe(1);
    expect(q('[data-testid="cs-run"]')).toBeTruthy(); // the Sprint goes on
    await click('[data-testid="mk-next"]');
    await click('[data-testid="mk-opt-0"]');
    await click('[data-testid="cs-submit"]');
    expect(q('[data-testid="cs-confirm"]').textContent).toContain('1 of 2 answered');
    await click('[data-testid="cs-confirm-yes"]');
    expect(q('[data-testid="cs-finished"]').textContent).toContain('You submitted your Sprint');
    expect(q('[data-testid="mk-question"]')).toBeNull();
  });
  it('asks the server again when the time is up and shows the results', async () => {
    server.st.phase = 'live';
    await show('/me/practice/contests/aptitude-x/sprint');
    await click('[data-testid="mk-opt-1"]');
    server.st.phase = 'ended';
    await act(async () => { vi.advanceTimersByTime(600 * 1000); });
    await settle();
    expect(q('[data-testid="cs-results"]')).toBeTruthy();
    expect(q('[data-testid="cs-score"]').textContent).toContain('Your score: 3 of 8');
    expect(q('[data-testid="cs-score"]').textContent).toContain('1 right, 1 wrong, 0 skipped. Time: 2:05');
    expect(q('[data-testid="cs-tag-0"]').textContent).toBe('Right');
    expect(q('[data-testid="cs-tag-1"]').textContent).toBe('Skipped');
    expect(q('[data-testid="cs-explain-0"]').textContent).toBe('Because of q1.');
    expect(q('[data-testid="cs-phase"]').textContent).toContain('is practice and is not ranked');
  });
  it('shows nothing of the questions to someone who did not register', async () => {
    server.st.phase = 'live'; server.st.registered = false;
    await show('/me/practice/contests/aptitude-x/sprint');
    expect(q('[data-testid="cs-run"]')).toBeNull();
    expect(host.textContent).not.toContain('Fake question');
    expect(q('[data-testid="cs-phase"]').textContent).toContain('Registration closed');
  });
});

describe('the SQL Challenge', () => {
  it('shows only the outline before the start', async () => {
    await show('/me/practice/contests/sql-x/sql');
    expect(qa('[data-testid="cq-outline"] li').map((li) => li.textContent)).toEqual(['Problem A · Easy · 3 points', 'Problem B · Hard · 7 points']);
    expect(host.textContent).not.toContain('Named pets');
    expect(q('[data-testid="cq-statement"]')).toBeNull();
  });
  it('runs and submits on the server: rows next to the expected ones, a wrong submit costs time, an error is free', async () => {
    server.st.phase = 'live';
    await show('/me/practice/contests/sql-x/sql');
    expect(q('[data-testid="cq-left"]').textContent).toBe('10:00');
    expect(q('[data-testid="cq-text"]').textContent).toBe('Return the names of pets with a name.');
    expect(qa('[data-testid="cq-table-pets"] td').map((td) => td.textContent)).toEqual(['1', 'Bholu', '2', 'NULL']);
    const ed = q('[data-testid="cq-fake-editor"]');
    await type(ed, 'SELECT name FROM pets');
    await click('[data-testid="cq-run"]');
    expect(q('[data-testid="cq-result"]').textContent).toContain('Wrong answer');
    expect(q('[data-testid="sq-got"]')).toBeTruthy();
    expect(q('[data-testid="sq-expected"]')).toBeTruthy();
    await click('[data-testid="cq-submit"]');
    expect(q('[data-testid="cq-result"]').textContent).toContain('Wrong answer: 2 of 4 datasets');
    expect(q('[data-testid="cq-result"]').textContent).toContain('adds 5 minutes');
    expect(q('[data-testid="cq-tab-A"]').textContent).toContain('(1 wrong)');
    await type(q('[data-testid="cq-fake-editor"]'), 'SELEC name FROM pets');
    await click('[data-testid="cq-submit"]');
    expect(q('[data-testid="cq-result"]').textContent).toContain('An error in the query costs nothing');
    await type(q('[data-testid="cq-fake-editor"]'), 'SELECT name FROM pets WHERE name IS NOT NULL');
    await click('[data-testid="cq-submit"]');
    expect(q('[data-testid="cq-result"]').textContent).toContain('Accepted: 4 of 4 datasets');
    expect(q('[data-testid="cq-tab-A"]').textContent).toContain('(Solved)');
    const sent = server.calls.filter(([m, p]) => m === 'POST' && p.endsWith('/submit')).map(([, , b]) => b.code);
    expect(sent).toEqual(['SELECT name FROM pets', 'SELEC name FROM pets', 'SELECT name FROM pets WHERE name IS NOT NULL']);
    await click('[data-testid="cq-tab-B"]');
    expect(q('[data-testid="cq-text"]').textContent).toBe('Count the pets.');
  });
  it('blocks paste in the editor (a warning, nothing else)', async () => {
    server.st.phase = 'live';
    await show('/me/practice/contests/sql-x/sql');
    const ev = new Event('paste', { bubbles: true, cancelable: true });
    await act(async () => { q('[data-testid="cq-fake-editor"]').dispatchEvent(ev); });
    await settle();
    expect(ev.defaultPrevented).toBe(true);
    expect(q('[data-testid="cq-warn"]').textContent).toContain(NO_PASTE);
  });
  it('after the end: the reference query and practice submits that are not ranked', async () => {
    server.st.phase = 'ended';
    await show('/me/practice/contests/sql-x/sql');
    expect(q('[data-testid="cq-solution"]').textContent).toContain('SELECT name FROM pets WHERE name IS NOT NULL;');
    expect(q('[data-testid="cq-submit"]').textContent).toBe('Submit (practice)');
    await type(q('[data-testid="cq-fake-editor"]'), 'SELECT name FROM pets WHERE name IS NOT NULL');
    await click('[data-testid="cq-submit"]');
    expect(q('[data-testid="cq-practice"]').textContent).toContain('not ranked');
  });
});
