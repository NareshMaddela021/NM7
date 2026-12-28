// @vitest-environment happy-dom
// The Aptitude course in the course mode (/me/courses/aptitude/..., PR APT-L) on the DSA course's screens with its own
// Video and Practice screens: no Start here, Chapters 1 to 22 with the titles of the 120 videos, no Grand Assignment,
// an exam filter in the menu (remembered in this browser). The sample lesson 3.2 (Quadratic equations, bank style): its
// step-through on the Aptitude scenes with the new words in Telugu first, 10 questions and the assignment, each showing
// its worked solution once answered. A lesson of the first course keeps its step-through, its Try it and its 3 old
// Placement aptitude questions; a new lesson shows coming soon; old addresses open; a lesson finished before shows
// every part done.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.setConfig({ testTimeout: 40_000 });
const progress = { loading: false, done: {}, steps: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
const saved = [];
vi.mock('../../../../lib/lessons/stepStore', () => ({
  loadLessonState: vi.fn(async () => ({ steps: [], quiz: null, assignment: null, note: null })),
  saveStep: vi.fn(async (...a) => { saved.push(a); return { steps: [a[1]] }; }),
  saveNote: vi.fn(async () => ({})),
}));
vi.mock('../../../../lib/lessons/exam', async (orig) => ({ ...(await orig()), loadExams: vi.fn(async () => null), loadGrandList: vi.fn(async () => null), loadExam: vi.fn(async () => null) }));
vi.mock('../../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));
const sent = [];
vi.mock('../../../../lib/dsacourse/apiOf', () => ({ apiOf: (name) => ({
  loadStart: vi.fn(async () => null), loadMine: vi.fn(async () => null),
  sendResult: vi.fn(async (...a) => { sent.push([name, ...a]); return null; }), sendGrand: vi.fn(async () => null), sendCheck: vi.fn(async () => null),
}) }));

const { default: CourseMode } = await import('./CourseMode');
const { _resetProgress, _resetLessonData } = await import('./progress');
const { _resetLocalCourse } = await import('./localStore');
const { _resetCourseLang } = await import('../../../../lib/dsacourse/lang');
const FILE = (await import('../../../../content/aptitudecourse/lessons/aptitude-n3-2.json')).default;

let host; let root; let shown = 0;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const wait = async (fn, what) => {
  for (let i = 0; i < 1500 && !fn(); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 4)); });
  if (!fn()) throw new Error(`the page never showed ${what}`);
};
const ready = (id) => wait(() => q(id), id);
let at = '';
function Where() { const l = useLocation(); at = `${l.pathname}${l.search}`; return null; }
const show = async (path, sel = 'course-mode') => {
  await act(async () => {
    root.render(
      <MemoryRouter key={(shown += 1)} initialEntries={[path]}>
        <Where />
        <Routes><Route path="/me/courses/aptitude/*" element={<CourseMode courseId="aptitude" />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const row = (id) => host.querySelector(`[data-testid="cm-item-${id}"]`);

beforeEach(() => {
  progress.done = {}; progress.steps = {}; progress.quizzes = {};
  sent.length = 0; saved.length = 0;
  try { localStorage.clear(); } catch { /* none */ }
  _resetLocalCourse(); _resetProgress(); _resetLessonData(); _resetCourseLang();
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  window.IntersectionObserver = undefined;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the Aptitude course in the course mode', () => {
  it('the menu: no Start here, Chapters 1 to 22 with their names, no grand assignments, the course exam', async () => {
    await show('/me/courses/aptitude/aptitude-n3-2?part=watch', 'dx-through');
    const text = q('cm-sidebar').textContent;
    expect(q('cm-row-start')).toBeNull();
    expect(text).toContain('Chapter 1 · Number basics');
    expect(text).toContain('Chapter 3 · Algebra');
    expect(text).toContain('Chapter 21 · English for aptitude tests');
    expect(text).toContain('Chapter 22 · Test strategy');
    expect(text).not.toContain('Chapter 23');
    expect(text).not.toContain('Grand Assignment');
    expect(q('cm-summary').textContent).toContain('22 chapters');
    expect(q('cm-row-exam')).not.toBeNull();
    expect(row('aptitude-n3-2:watch').textContent).toContain('3.2 Quadratic equations, bank style');
  });

  it('the exam filter shows only the lessons of that exam, and is remembered in this browser', async () => {
    await show('/me/courses/aptitude/aptitude-n3-2?part=watch', 'cm-exam-chips');
    expect([...q('cm-exam-chips').querySelectorAll('button')].map((b) => b.textContent)).toEqual(['All exams', 'Placements', 'Banking', 'SSC', 'Railways']);
    expect(q('cm-exam-all').getAttribute('aria-pressed')).toBe('true');
    expect(q('cm-row-ch:3')).not.toBeNull();
    await act(async () => { q('cm-exam-placements').click(); });
    expect(q('cm-exam-placements').getAttribute('aria-pressed')).toBe('true');
    expect(localStorage.getItem('nm7-aptitudecourse-exam')).toBe('placements');
    expect(row('aptitude-n3-2:watch')).toBeNull(); // 3.2 is a bank exam lesson
    expect(q('cm-row-ch:21')).not.toBeNull(); // English is in every exam
    expect(q('cm-summary').textContent).toContain('22 chapters'); // the header still counts the whole course
    await show('/me/courses/aptitude/aptitude-n3-2?part=watch', 'cm-exam-chips');
    expect(q('cm-exam-placements').getAttribute('aria-pressed')).toBe('true'); // remembered
    await act(async () => { q('cm-exam-banking').click(); });
    expect(row('aptitude-n3-2:watch')).not.toBeNull();
    await act(async () => { q('cm-exam-all').click(); });
    expect(localStorage.getItem('nm7-aptitudecourse-exam')).toBeNull();
  });

  it('3.2 Video: the intro card, the new words in Telugu first, the step-through with the guess and the number line', async () => {
    await show('/me/courses/aptitude/aptitude-n3-2?part=watch', 'dx-through');
    expect(q('apt-intro').textContent).toContain('Quadratic equations, bank style');
    const words = q('apt-words');
    expect(words.querySelector('[lang="te"]').textContent).toBe('వర్గ సమీకరణం');
    expect(words.textContent).toContain('quadratic equation');
    expect(q('ax-quad')).not.toBeNull();
    let guard = 0;
    while (!q('apt-where') && guard < 10) {
      guard += 1;
      if (q('cx-guess') && !q('cx-guess-why')) await act(async () => { q('cx-opt-1').click(); });
      await act(async () => { q('dx-next').click(); });
    }
    expect(q('apt-where').textContent).toContain('IBPS');
    expect(q('apt-keypoints')).not.toBeNull();
  });

  it('3.2 Practise: the 10 questions; a wrong answer and a right one both show the worked solution, and the server is sent the answer', async () => {
    await show('/me/courses/aptitude/aptitude-n3-2?part=practise', 'cm-coding-list');
    expect(host.querySelectorAll('[data-testid^="cm-qrow-aptitude-n3-2-q"][data-testid$="-status"]')).toHaveLength(10);
    expect(host.textContent).toContain('3.2.10');
    const q1 = FILE.questions[0];
    await show('/me/courses/aptitude/aptitude-n3-2?part=practise&q=3.2.1', 'apt-exercise');
    expect(q('apt-eqs').textContent).toContain('x² + 5x + 6 = 0');
    expect(q('apt-solution')).toBeNull();
    const wrong = (q1.answer + 1) % 5;
    await act(async () => { q(`apt-opt-${wrong}`).click(); });
    await act(async () => { q('apt-ex-check').click(); });
    expect(q('apt-ex-wrong')).not.toBeNull();
    expect(q('apt-solution').textContent).toContain(q1.solution[0]);
    expect(sent.at(-1)).toMatchObject(['aptitudecourse', q1.id, { lang: 'aptitude', passed: false, answer: String(wrong) }]);
    await act(async () => { q('apt-ex-again').click(); });
    await act(async () => { q(`apt-opt-${q1.answer}`).click(); });
    await act(async () => { q('apt-ex-check').click(); });
    expect(q('apt-ex-right').textContent).toContain(q1.options[q1.answer]);
    expect(q('apt-trick').textContent).toContain('Speed trick');
    expect(sent.at(-1)).toMatchObject(['aptitudecourse', q1.id, { passed: true, answer: String(q1.answer) }]);
    // a number answer
    const q4 = FILE.questions[3];
    await show('/me/courses/aptitude/aptitude-n3-2?part=practise&q=3.2.4', 'apt-exercise');
    const input = q('apt-num');
    await act(async () => {
      Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(input, ` ${q4.answer} `);
      input.dispatchEvent(new window.Event('input', { bubbles: true }));
    });
    await act(async () => { q('apt-ex-check').click(); });
    expect(q('apt-ex-right')).not.toBeNull();
    expect(sent.at(-1)[2]).toMatchObject({ passed: true, answer: String(q4.answer) });
  });

  it('3.2 Assignment, Cheat sheet and Quiz', async () => {
    await show('/me/courses/aptitude/aptitude-n3-2?part=assignment', 'cm-asg-card');
    expect(q('cm-asg-card').textContent).toContain('HCF of 42 and 56');
    await show('/me/courses/aptitude/aptitude-n3-2?part=cheatsheet', 'cm-cheat');
    expect(host.querySelectorAll('[data-testid="cm-cheat-line"]').length).toBeGreaterThanOrEqual(3);
  });

  it('an old lesson (7.1) keeps its step-through, its Try it and its 3 Placement aptitude questions', async () => {
    await show('/me/courses/aptitude/aptitude-4-1?part=watch', 'dx-through');
    expect(host.textContent).toContain('Two people, one wall');
    expect(q('apt-oldwords').textContent).toContain('Rate');
    await show('/me/courses/aptitude/aptitude-4-1?part=practise', 'apt-old-practise');
    await ready('ip-practise');
    expect(q('ip-count').textContent).toBe('0 of 3 solved');
    await show('/me/courses/aptitude/aptitude-4-1?part=assignment');
    await wait(() => /coming soon/i.test(host.textContent), 'coming soon');
  });

  it('a lesson not written yet shows coming soon; a chapter with no quiz yet says 15 questions are coming', async () => {
    // the first new lesson with no file yet (none once every lesson is written)
    const written = new Set(Object.keys(import.meta.glob('../../../../content/aptitudecourse/lessons/*.json')).map((k) => k.split('/').pop().replace('.json', '')));
    const course = (await import('../../../../content/courses/aptitude/course.json')).default;
    const all = course.chapters.flatMap((c) => c.lessons.map((l) => l.id));
    const missing = all.find((id) => /^aptitude-n/.test(id) && !written.has(id));
    if (missing) {
      await show(`/me/courses/aptitude/${missing}?part=watch`);
      await wait(() => /coming soon/i.test(host.textContent), 'coming soon');
    }
    const noQuiz = course.chapters.find((c) => !c.quiz);
    if (noQuiz) {
      await show(`/me/courses/aptitude/quiz/${noQuiz.id}`, 'cm-chquiz');
      expect(q('cm-chquiz').textContent).toContain('15 questions. Coming soon.');
    }
  });

  it('old addresses open: a lesson of the first course by its id, and the course itself', async () => {
    await show('/me/courses/aptitude/aptitude-0-1');
    await wait(() => at.startsWith('/me/courses/aptitude/aptitude-0-1?part='), 'the lesson\'s first part');
    await wait(() => q('dx-through'), 'the step-through');
    expect(host.textContent).toContain('Fractions as parts');
    expect(q('cm-kicker').textContent).toContain('Chapter 1 · Number basics');
    await show('/me/courses/aptitude');
    await wait(() => at.startsWith('/me/courses/aptitude/aptitude-0-1?part=watch'), 'the first item');
  });

  it('old learners: a lesson finished before shows every part done, also the parts it gained', async () => {
    progress.done = { 'aptitude-0-1': { at: 'x' }, 'aptitude-8-5': { at: 'x' } };
    await show('/me/courses/aptitude/aptitude-0-1?part=watch', 'dx-through');
    await wait(() => row('aptitude-0-1:assignment'), 'the 1.1 items');
    for (const part of ['watch', 'cheatsheet', 'quiz', 'practise', 'assignment']) expect(row(`aptitude-0-1:${part}`).getAttribute('data-done'), part).toBe('true');
    expect(row('aptitude-0-2:watch').getAttribute('data-done')).toBeNull();
    // the old chapter-0 lesson finished before (1.1) and old 8.5 (now 16.1 Linear seating)
    await show('/me/courses/aptitude/aptitude-8-5?part=watch', 'dx-through');
    await wait(() => row('aptitude-8-5:practise'), 'the 16.1 items');
    expect(row('aptitude-8-5:watch').textContent).toContain('16.1 Linear seating');
    expect(row('aptitude-8-5:practise').getAttribute('data-done')).toBe('true');
  });
});
