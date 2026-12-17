// @vitest-environment happy-dom
// nm7 Courses (PR L3): the course exam page (the rules and Start; the running try with the server's timer, answers
// saved as they are picked; time up submits by itself; the result with the chapters to revise; the certificate with its
// verify code; the next try's wait) and the grand assignment page (the server's checks, pass or not each). The server
// calls are mocked; fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const api = { loadExam: vi.fn(), startExam: vi.fn(), saveAnswer: vi.fn(), submitExam: vi.fn(), loadGrand: vi.fn(), checkGrand: vi.fn() };
vi.mock('../../../lib/lessons/exam', async (orig) => ({ ...(await orig()), ...Object.fromEntries(Object.keys(api).map((k) => [k, (...a) => api[k](...a)])) }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title }) => <h1>{title}</h1> }));

const { default: CourseExam } = await import('./CourseExam');
const { default: GrandAssignment } = await import('./GrandAssignment');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const flush = async () => { for (let i = 0; i < 8; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const show = async (path) => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses/:course/exam" element={<CourseExam />} />
          <Route path="/me/courses/:course/grand/:chapter" element={<GrandAssignment />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await flush();
};

const NOW = Date.UTC(2027, 2, 1, 5, 0);
const summary = (over = {}) => ({ course: 'sql', title: 'SQL, step by step', minutes: 60, count: 3, practicalMarks: 2, passMark: 85, tries: 3, used: 0, left: 3,
  canStart: true, why: '', nextAt: null, waitHours: 24, passed: false, best: null, last: null, results: [], certificate: null, paper: null, ...over });
const paper = {
  n: 1, startedAt: NOW, deadline: NOW + 60 * 60 * 1000, serverNow: NOW, answers: {},
  questions: [
    { id: 'sql-ch1-m1', type: 'mcq', chapter: 'sql-ch1', q: 'Which keyword picks columns?', options: ['FROM', 'SELECT', 'WHERE'] },
    { id: 'sql-ch2-m1', type: 'mcq', chapter: 'sql-ch2', q: 'What does NULL mean?', options: ['Zero', 'No value is known'] },
    { id: 'sql-ch3-p1', type: 'practical', chapter: 'sql-ch3', engine: 'sql', prompt: 'Return every name.', starter: 'SELECT ', checks: ['One column'],
      tables: [{ name: 'students', columns: [['id', 'INTEGER'], ['name', 'TEXT']], rows: [[1, 'Asha']] }] },
  ],
};

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] });
  vi.setSystemTime(NOW);
  Object.values(api).forEach((f) => f.mockReset());
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; vi.useRealTimers(); });

describe('course exam', () => {
  it('shows the rules and starts only once I say I am ready', async () => {
    api.loadExam.mockResolvedValue(summary());
    api.startExam.mockResolvedValue(summary({ used: 1, left: 2, canStart: false, why: 'open', paper }));
    await show('/me/courses/sql/exam');
    expect(q('ex-rules').textContent).toContain('Pass mark 85%');
    expect(q('ex-rules').textContent).toContain('60 minutes');
    expect(q('ex-start').disabled).toBe(true);
    await click(q('ex-ready'));
    await click(q('ex-start'));
    expect(api.startExam).toHaveBeenCalledWith('sql');
    expect(q('ex-clock').textContent).toBe('1:00:00');
    expect(q('ex-answered').textContent).toBe('0 of 3 answered');
    expect(host.textContent).not.toMatch(/answer"|solution/i);
  });

  it('saves a pick at once, counts down with the server clock and submits by itself at time up', async () => {
    api.loadExam.mockResolvedValue(summary({ used: 1, canStart: false, why: 'open', paper }));
    api.saveAnswer.mockResolvedValue({ saved: true, serverNow: NOW });
    const last = { n: 1, percent: 33.3, passed: false, earned: 1, total: 4, auto: true, revise: ['sql-ch3', 'sql-ch2'] };
    api.submitExam.mockResolvedValue(summary({ used: 1, left: 2, canStart: false, why: 'wait', nextAt: NOW + 25 * 3600 * 1000, last, results: [last] }));
    await show('/me/courses/sql/exam');
    await click(q('ex-q-1-o1'));
    expect(api.saveAnswer).toHaveBeenCalledWith('sql', { id: 'sql-ch1-m1', choice: 1 });
    expect(q('ex-answered').textContent).toBe('1 of 3 answered');
    await act(async () => { vi.advanceTimersByTime(55 * 60 * 1000 + 1000); });
    expect(q('ex-clock').textContent).toBe('4:59');
    expect(q('ex-bar').dataset.low).toBe('true');
    expect(api.submitExam).not.toHaveBeenCalled();
    await act(async () => { vi.advanceTimersByTime(5 * 60 * 1000); });
    await flush();
    expect(api.submitExam).toHaveBeenCalledTimes(1);
    expect(q('ex-note').textContent).toContain('Time is up');
    expect(q('ex-result').textContent).toContain('Try 1: 33.3%');
    expect(q('ex-result').textContent).toContain('You need 85% to pass');
    const revise = q('ex-revise').textContent;
    expect(revise.indexOf('Chapter 3')).toBeGreaterThan(-1);
    expect(revise.indexOf('Chapter 3')).toBeLessThan(revise.indexOf('Chapter 2'));
    expect(q('ex-wait')).toBeTruthy();
    expect(q('ex-start')).toBeNull();
  });

  it('Submit asks first, then shows a pass and the certificate with its verify code', async () => {
    api.loadExam.mockResolvedValue(summary({ used: 1, canStart: false, why: 'open', paper }));
    const last = { n: 1, percent: 100, passed: true, earned: 4, total: 4, auto: false, revise: [] };
    api.submitExam.mockResolvedValue(summary({ used: 1, left: 2, canStart: false, why: 'passed', passed: true, last, results: [last],
      certificate: { code: 'NMC-ABCD-EFGH', verifyUrl: 'https://nm7.example/verify/NMC-ABCD-EFGH', percent: 100, at: NOW } }));
    await show('/me/courses/sql/exam');
    await click(q('ex-submit'));
    expect(api.submitExam).not.toHaveBeenCalled();
    await click(q('ex-submit-yes'));
    expect(api.submitExam).toHaveBeenCalledTimes(1);
    expect(q('ex-result').dataset.passed).toBe('true');
    expect(q('ex-revise')).toBeNull();
    expect(q('ex-cert').textContent).toContain('NMC-ABCD-EFGH');
    expect(q('ex-passed-already')).toBeTruthy();
  });

  it('is locked until every chapter is complete: progress, the next item to finish and no usable Start', async () => {
    const next = { kind: 'lesson', id: 'sql-8-3', chapter: 'sql-ch8', path: '/me/courses/sql/sql-8-3', title: null };
    api.loadExam.mockResolvedValue(summary({ canStart: false, why: 'locked', locked: true, chapters_done: 7, chapters_total: 10, next }));
    await show('/me/courses/sql/exam');
    expect(q('ex-locked').textContent).toContain('Locked: finish all chapters to open the exam');
    expect(q('ex-locked-progress').textContent).toBe('7 of 10 chapters complete');
    expect(q('ex-locked').querySelector('progress').value).toBe(7);
    expect(q('ex-locked-next').getAttribute('href')).toBe('/me/courses/sql/sql-8-3');
    expect(q('ex-locked-next').textContent).toBe('Lesson: All types of keys');
    expect(q('ex-start').disabled).toBe(true);
    expect(q('ex-ready')).toBeNull();
    await click(q('ex-start'));
    expect(api.startExam).not.toHaveBeenCalled();
  });

  it('names a grand assignment or chapter quiz as the next item', async () => {
    const next = { kind: 'quiz', id: 'sql-q4', chapter: 'sql-ch4', path: '/me/courses/sql', title: null };
    api.loadExam.mockResolvedValue(summary({ canStart: false, why: 'locked', locked: true, chapters_done: 3, chapters_total: 10, next }));
    await show('/me/courses/sql/exam');
    expect(q('ex-locked-next').textContent).toMatch(/^Chapter quiz 4: /);
    expect(q('ex-locked-next').getAttribute('href')).toBe('/me/courses/sql');
  });

  it('unlocked: no lock, and Start is there', async () => {
    api.loadExam.mockResolvedValue(summary({ locked: false, chapters_done: 10, chapters_total: 10, next: null }));
    await show('/me/courses/sql/exam');
    expect(q('ex-locked')).toBeNull();
    expect(q('ex-ready')).toBeTruthy();
    await click(q('ex-ready'));
    expect(q('ex-start').disabled).toBe(false);
  });

  it('says when all tries are used, and when a course has no exam', async () => {
    api.loadExam.mockResolvedValue(summary({ used: 3, left: 0, canStart: false, why: 'no_tries' }));
    await show('/me/courses/sql/exam');
    expect(q('ex-no-tries').textContent).toContain('all 3 tries');
    api.loadExam.mockRejectedValue(Object.assign(new Error('none'), { status: 404 }));
    act(() => root.unmount());
    root = createRoot(host);
    await show('/me/courses/dsa/exam');
    expect(q('ex-none')).toBeTruthy();
  });
});

describe('grand assignment', () => {
  const task = { chapter: 'sql-ch2', course: 'sql', title: 'Orders that need a call', prompt: 'Find the orders.', engine: 'sql', starter: 'SELECT id FROM orders',
    tables: [{ name: 'orders', columns: [['id', 'INTEGER']], rows: [[1]] }], checks: ['Uses IS NULL', 'The right orders'], points: 10, mine: { passed: false, tries: 0 } };
  it('sends my query to the server and shows each check', async () => {
    api.loadGrand.mockResolvedValue(task);
    api.checkGrand.mockResolvedValueOnce({ results: [{ label: 'Uses IS NULL', pass: true }, { label: 'The right orders', pass: false }], passed: false, got: { columns: ['id'], rows: [[1]] }, points: 0 })
      .mockResolvedValueOnce({ results: [{ label: 'Uses IS NULL', pass: true }, { label: 'The right orders', pass: true }], passed: true, got: { columns: ['id'], rows: [[1]] }, points: 10, first: true });
    await show('/me/courses/sql/grand/sql-ch2');
    expect(q('ga-prompt').textContent).toBe('Find the orders.');
    expect(q('ga-sql').value).toBe('SELECT id FROM orders');
    await click(q('ga-check'));
    expect(api.checkGrand).toHaveBeenCalledWith('sql-ch2', 'SELECT id FROM orders');
    expect(q('ga-check-0').dataset.pass).toBe('true');
    expect(q('ga-check-1').dataset.pass).toBe('false');
    expect(q('ga-some').textContent).toContain('1 of 2 checks passed');
    await click(q('ga-check'));
    expect(q('ga-all').textContent).toContain('+10 points');
    expect(q('ga-passed')).toBeTruthy();
  });
});

describe('on the course page', () => {
  it('a chapter ends with its grand assignment row, and the exam card says the time, pass mark and tries left', async () => {
    const { GrandRow, ExamCard } = await import('./CourseTests');
    const ch = { id: 'sql-ch2', n: 2, title: 'Filtering and NULL' };
    await act(async () => {
      root.render(
        <MemoryRouter>
          <ol><GrandRow course="sql" chapter={ch} g={{ title: 'Orders that need a call', passed: false, tries: 0 }} points={10} /></ol>
          <ExamCard course="sql" exam={summary({ used: 1, left: 2, canStart: false, why: 'wait', nextAt: NOW + 3600 * 1000, best: 62.5 })} />
        </MemoryRouter>,
      );
    });
    await flush();
    expect(q('cx-grand-2').getAttribute('href')).toBe('/me/courses/sql/grand/sql-ch2');
    expect(q('cx-grand-2').textContent).toContain('+10 points');
    expect(q('cx-exam').textContent).toContain('60 minutes. Pass mark 85%. 2 of 3 tries left.');
    expect(q('cx-exam').textContent).toContain('Best: 62.5%');
    expect(q('cx-exam-open').getAttribute('href')).toBe('/me/courses/sql/exam');
  });
});
