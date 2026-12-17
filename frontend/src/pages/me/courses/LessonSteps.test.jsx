// @vitest-environment happy-dom
// nm7 Courses, the 6-step lesson (PR L1) on a lesson with extras (sql-3-2, INNER JOIN): the step bar with done ticks
// (Watch "No video"), Next always going on, the Cheat sheet (key points, syntax, Common mistakes, Download PDF) counted
// once opened, the Quiz (the explanation after each answer, then the score; recorded with its answers), the Assignment
// (each check shown Passed or Not yet; the runner is stubbed), the lesson completing only once every step is done,
// a lesson completed before the 6 steps staying complete, and My notes saved. Fake data only; reduced motion on.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const steps = { saved: [], calls: [], note: null };
vi.mock('../../../lib/lessons/stepStore', () => ({
  loadLessonState: vi.fn(async () => ({ steps: [...steps.saved], quiz: null, assignment: null, note: steps.note })),
  saveStep: vi.fn(async (id, step, body) => {
    steps.calls.push([id, step, body]);
    const ok = step !== 'assignment' || body.results.every(Boolean);
    if (ok && !steps.saved.includes(step)) steps.saved.push(step);
    return { steps: [...steps.saved], quiz: null, assignment: step === 'assignment' ? { passed: ok, results: body.results, tries: 1 } : null };
  }),
  saveNote: vi.fn(async (id, text) => ({ note: { text, updatedAt: 1 } })),
}));
const coding = { solved: [] };
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => coding }));
vi.mock('./TryIt', () => ({ default: ({ onSolved }) => <div data-testid="tryit-mock"><button type="button" data-testid="tryit-right" onClick={() => onSolved(0)}>right</button></div> }));
vi.mock('./Practise', () => ({ default: ({ lesson }) => <div data-testid="practise-mock">{lesson.practice.join(',')}</div> }));
const reply = { current: null };
vi.mock('../../../lib/sql/run', () => ({ runSql: () => ({ done: Promise.resolve(reply.current), stop() {} }) }));
vi.mock('../../playground/CodeEditor', () => ({
  default: ({ files, onChange, label }) => <textarea data-testid="editor-stub" aria-label={label} value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />,
}));

const { default: LessonPage } = await import('./LessonPage');
const { default: extras } = await import('../../../content/courses/sql/extras/sql-3-2.json');
const store = await import('../../../lib/lessons/store');
const stepStore = await import('../../../lib/lessons/stepStore');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async (path, sel = '[data-testid="cx-label"]') => {
  await act(async () => {
    root.render(<MemoryRouter initialEntries={[path]}><Routes><Route path="/me/courses/:course/:lesson" element={<LessonPage />} /></Routes></MemoryRouter>);
  });
  await ready(sel);
};
const type = async (el, text) => {
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, text);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const done = (k) => q(`cx-part-${k}`).hasAttribute('data-done');
const OK = { columns: ['student', 'problem'], rows: [['Asha', 'Busy days'], ['Asha', 'Late fees'], ['Divya', 'Repeat buyers']] };

beforeEach(() => {
  progress.done = {};
  progress.quizzes = {};
  coding.solved = [];
  steps.saved = []; steps.calls = []; steps.note = null;
  store.finishLesson.mockClear();
  stepStore.saveNote.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the 6-step lesson with extras', () => {
  it('the step bar: 6 steps, Watch skipped without a video, the extras steps there, Next always goes on', async () => {
    await show('/me/courses/sql/sql-3-2');
    const texts = [...q('ls-bar').querySelectorAll('button')].map((b) => b.textContent);
    expect(texts).toEqual(['1Introwhat it is, in a minute', '2WatchNo video', '3Understandstep through', '4Cheat sheetone page', '5Quiz5 questions', '6PractiseTry it and problems', '7Assignment1 task, checked']); // the intro card first (PR L6-SQL)
    expect(q('cx-steps-done').textContent).toBe('0 of 6 steps in this lesson');
    expect(q('cx-nav-next').textContent).toBe('Next: Cheat sheet'); // before Step through is done
    await click('cx-nav-next');
    await ready('[data-testid="ls-cheat"]');
    expect(q('cx-nav-back').textContent).toBe('Back: Understand');
    expect(q('cx-nav-next').textContent).toBe('Next: Quiz');
  });

  it('Cheat sheet: key points, syntax, Common mistakes with the fix, a PDF button; opening it counts the step', async () => {
    await show('/me/courses/sql/sql-3-2');
    await click('cx-part-cheatsheet');
    await ready('[data-testid="ls-cheat"]');
    expect(q('ls-cheat').textContent).toContain(extras.cheatSheet.keyPoints[0]);
    expect(host.querySelectorAll('.ls-code')).toHaveLength(extras.cheatSheet.syntax.length);
    expect(q('ls-mistakes').querySelectorAll('li')).toHaveLength(extras.cheatSheet.mistakes.length);
    expect(q('ls-cheat').textContent).toContain('Common mistakes');
    expect(q('ls-pdf').textContent).toBe('Download PDF');
    await ready('[data-testid="cx-part-cheatsheet"][data-done]');
    expect(steps.calls.filter((c) => c[1] === 'cheatsheet')).toHaveLength(1);
    expect(q('cx-part-cheatsheet').querySelector('.cx-part-n svg')).not.toBeNull(); // the done tick is drawn (SVG)
  });

  it('Quiz: an explanation after each answer, the first pick counts, then the score; the answers are recorded', async () => {
    await show('/me/courses/sql/sql-3-2');
    await click('cx-part-quiz');
    await ready('[data-testid="ls-quiz"]');
    const picks = [extras.quiz[0].answer, (extras.quiz[1].answer + 1) % 4, extras.quiz[2].answer, extras.quiz[3].answer, extras.quiz[4].answer];
    for (let k = 0; k < 5; k += 1) {
      expect(q('ls-quiz-of').textContent).toBe(`Question ${k + 1} of 5`);
      expect(q('ls-quiz-next').disabled).toBe(true);
      expect(q('ls-quiz-explain')).toBeNull();
      await click(`ls-opt-${picks[k]}`);
      await click(`ls-opt-${(picks[k] + 1) % 4}`); // a second pick changes nothing
      expect(q('ls-quiz-explain').textContent).toContain(extras.quiz[k].explain);
      expect(q('ls-quiz-explain').textContent).toMatch(picks[k] === extras.quiz[k].answer ? /^Right/ : /^Not quite/);
      expect(q(`ls-opt-${extras.quiz[k].answer}`).getAttribute('data-state')).toBe('right');
      await click('ls-quiz-next');
    }
    expect(q('ls-quiz-score').textContent).toBe('You got 4 of 5 right.');
    await ready('[data-testid="cx-part-quiz"][data-done]');
    expect(steps.calls.find((c) => c[1] === 'quiz')[2]).toEqual({ answers: picks });
    await click('ls-quiz-again');
    expect(q('ls-quiz-of').textContent).toBe('Question 1 of 5');
  });

  it('Assignment: every check shown Passed or Not yet; done only when all pass', async () => {
    await show('/me/courses/sql/sql-3-2');
    await click('cx-part-assignment');
    await ready('[data-testid="ls-asg"]');
    expect(q('ls-asg-prompt').textContent).toBe(extras.assignment.prompt);
    expect([...q('ls-checks').querySelectorAll('li')].map((li) => li.dataset.state)).toEqual(['none', 'none', 'none', 'none']);
    // the starter: wrong key, so the rows are mixed up and the columns are not renamed
    reply.current = { status: 'ok', runs: [{ expected: OK, got: { columns: ['name', 'problem'], rows: [['Asha', 'Busy days'], ['Ravi', 'Repeat buyers'], ['Divya', 'Late fees']] } }] };
    await click('ls-asg-check');
    await ready('[data-testid="ls-asg-some"]');
    expect([...q('ls-checks').querySelectorAll('li')].map((li) => li.dataset.state)).toEqual(['fail', 'fail', 'pass', 'fail']);
    expect(q('ls-check-0').textContent).toContain('Not yet');
    expect(q('ls-check-2').textContent).toContain('Passed');
    expect(q('ls-asg-some').textContent).toContain('1 of 4 checks passed');
    expect(done('assignment')).toBe(false);
    expect(steps.calls.at(-1)).toEqual(['sql-3-2', 'assignment', { results: [false, false, true, false] }]);
    // my query: the solution (the stub returns its rows); every check passes and the step is done
    await type(q('editor-stub'), extras.assignment.solution);
    reply.current = { status: 'ok', runs: [{ expected: OK, got: OK }] };
    await click('ls-asg-check');
    await ready('[data-testid="ls-asg-done"]');
    expect([...q('ls-checks').querySelectorAll('li')].map((li) => li.dataset.state)).toEqual(['pass', 'pass', 'pass', 'pass']);
    expect(q('ls-asg-done').textContent).toBe('Every check passed. Assignment done.');
    await ready('[data-testid="cx-part-assignment"][data-done]');
  });

  it('completes only once every step is done (5 points once), not when Practise alone is done', async () => {
    localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ 'sql-3-2': { watched: true, tried: true, tries: 1 } }));
    coding.solved = ['sql-joins-e3'];
    steps.saved = ['intro', 'understand', 'cheatsheet', 'quiz'];
    await show('/me/courses/sql/sql-3-2', '[data-testid="ls-bar"]');
    await ready('[data-testid="cx-part-practise"][data-done]');
    expect(store.finishLesson).not.toHaveBeenCalled(); // the Assignment is still to do
    expect(q('ls-count').textContent).toContain('5 of 6 steps done');
    expect(q('cx-part-assignment').getAttribute('aria-current')).toBe('step'); // it opens on the first step not done
    steps.saved.push('assignment'); // the server has the passed Assignment
    await act(async () => { root.unmount(); });
    root = createRoot(host);
    await show('/me/courses/sql/sql-3-2', '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledTimes(1);
    expect(store.finishLesson).toHaveBeenCalledWith('sql-3-2', 1);
    expect(['cheatsheet', 'quiz', 'practise', 'assignment'].every(done)).toBe(true);
    expect(q('cx-steps-done').textContent).toBe('6 of 6 steps in this lesson');
  });

  it('a lesson completed before the 6 steps stays complete: no new points, the new steps still open', async () => {
    progress.done = { 'sql-3-2': 1700000000000 };
    await show('/me/courses/sql/sql-3-2', '[data-testid="ls-bar"]');
    expect(done('understand') && done('practise')).toBe(true);
    expect(done('quiz')).toBe(false); // not done, and not needed
    expect(store.finishLesson).not.toHaveBeenCalled();
    expect(q('ls-count')).toBeNull();
    await click('cx-part-quiz');
    await ready('[data-testid="ls-quiz"]');
  });

  it('My notes: open, write, save to the account', async () => {
    await show('/me/courses/sql/sql-3-2');
    await ready('[data-testid="ls-notes"]');
    expect(q('ls-notes-text')).toBeNull(); // closed until opened (no note yet)
    await click('ls-notes-toggle');
    await type(q('ls-notes-text'), 'Join on student_id.');
    await click('ls-notes-save');
    expect(stepStore.saveNote).toHaveBeenCalledWith('sql-3-2', 'Join on student_id.');
    expect(q('ls-notes-state').textContent).toBe('Saved');
  });
});
