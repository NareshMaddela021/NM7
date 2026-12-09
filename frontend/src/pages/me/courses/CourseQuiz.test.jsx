// @vitest-environment happy-dom
// nm7 Courses course page, K2 parts: the chapter quiz row opens the quiz, "Check my answers" waits for all 5 answers,
// the server's reply (right or wrong per question, the right options and notes) is shown, and the certificate row says
// what is left or, once earned, shows the certificate with Share and the Job Profile note.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, certificates: {}, reload: vi.fn() };
const submit = vi.fn();
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn() }));
vi.mock('../../../lib/lessons/quiz', async (orig) => ({ ...(await orig()), submitQuiz: (...a) => submit(...a) }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title }) => <h1>{title}</h1> }));
vi.mock('../../../components/ShareCardSheet', () => ({ default: ({ what }) => <div data-testid="share-mock">{what.kind}:{what.item}</div> }));

const { default: CoursePage } = await import('./CoursePage');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const flush = async () => { for (let i = 0; i < 8; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const until = async (sel) => { for (let i = 0; i < 100 && !document.querySelector(sel); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 20)); }); return document.querySelector(sel); };
const show = async (course = 'sql') => {
  await act(async () => {
    root.render(<MemoryRouter initialEntries={[`/me/courses/${course}`]}><Routes><Route path="/me/courses/:course" element={<CoursePage />} /></Routes></MemoryRouter>);
  });
  await flush();
};

beforeEach(() => {
  progress.done = {}; progress.quizzes = {}; progress.certificates = {};
  submit.mockReset();
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; });

describe('chapter quiz', () => {
  it('opens from the quiz row, needs every answer, then shows the marks from the server', async () => {
    submit.mockResolvedValue({ results: [true, true, true, false, true], right: 4, total: 5, passed: true, first: true, points: 10, key: [1, 1, 1, 1, 0], why: ['a1 note here', 'a2', 'a3', 'a4', 'a5'], quizzes: { 'sql-q1': { passed: true, best: 4, tries: 1 } }, certificates: {} });
    await show();
    expect(q('cx-quiz-1').tagName).toBe('BUTTON');
    await click(q('cx-quiz-1'));
    const dlg = () => document.querySelector('[data-testid="cx-quiz-dialog"]');
    expect(await until('[data-testid="cx-quiz-q5"]')).toBeTruthy();
    expect(dlg().querySelectorAll('li')).toHaveLength(5);
    await click(document.querySelector('[data-testid="cx-quiz-check"]'));
    expect(submit).not.toHaveBeenCalled();
    expect(dlg().textContent).toContain('Answer all 5');
    for (let k = 1; k <= 5; k += 1) await click(document.querySelector(`[data-testid="cx-quiz-q${k}"] input`));
    await click(document.querySelector('[data-testid="cx-quiz-check"]'));
    expect(submit).toHaveBeenCalledWith('sql-q1', [0, 0, 0, 0, 0]);
    expect(document.querySelector('[data-testid="cx-quiz-result"]').textContent).toContain('Passed: 4 of 5');
    expect(document.querySelector('[data-testid="cx-quiz-q4"]').dataset.right).toBe('false');
    expect(dlg().textContent).toContain('a1 note here');
    expect(q('cx-quiz-1').textContent).toContain('Passed, best 4 of 5');
  });
});

describe('Excel chapter quiz (E3)', () => {
  it('a wrong answer links Review: its lesson, when that lesson is live', async () => {
    submit.mockResolvedValue({ results: [true, false, true, true, true], right: 4, total: 5, passed: true, first: true, points: 10, key: [0, 0, 0, 0, 0], why: ['n1', 'n2', 'n3', 'n4', 'n5'], quizzes: { 'excel-q9': { passed: true, best: 4, tries: 1 } }, certificates: {} });
    await show('excel');
    await click(q('cx-quiz-9'));
    expect(await until('[data-testid="cx-quiz-q5"]')).toBeTruthy();
    for (let k = 1; k <= 5; k += 1) await click(document.querySelector(`[data-testid="cx-quiz-q${k}"] input`));
    await click(document.querySelector('[data-testid="cx-quiz-check"]'));
    expect(submit).toHaveBeenCalledWith('excel-q9', [0, 0, 0, 0, 0]);
    expect(document.querySelector('[data-testid="cx-quiz-review2"]').getAttribute('href')).toBe('/me/courses/excel/excel-9-1');
    expect(document.querySelector('[data-testid="cx-quiz-review1"]')).toBeNull();
  });
});

describe('certificate row', () => {
  it('says what is left', async () => {
    progress.done = { 'sql-1-1': 1 };
    progress.quizzes = { 'sql-q1': { passed: true, best: 5, tries: 1 } };
    await show();
    expect(q('cx-cert-needs').textContent).toContain('Lessons 1 of 60, quizzes 1 of 10');
  });
  it('once earned: the certificate, the Job Profile note and Share', async () => {
    progress.certificates = { sql: { earned: true, at: Date.UTC(2026, 11, 8), lessons: 60, quizzes: 10, showOnJobProfile: false } };
    await show();
    expect(q('cx-cert-earned').textContent).toContain('Show my course certificates');
    await click(q('cx-cert-share'));
    await until('[data-testid="share-mock"]');
    expect(q('share-mock').textContent).toBe('course:sql');
  });
});
