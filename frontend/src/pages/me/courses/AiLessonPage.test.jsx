// @vitest-environment happy-dom
// nm7 Courses, AI basics for everyone on the real pages: the Courses page's card with Start, and the lesson page on the
// reference lesson (New words under the title, the AI scene in Step through, the Guess step waiting for its answer and
// then showing the picked word, Try it as Think like an LLM, and Practise as 3 AI literacy questions that open in
// Placement aptitude). The lesson completes only once one of them is answered right. Reduced motion is on, so every
// step shows its end state at once.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
const apt = { answers: {} };
vi.mock('./apt/useAptSolved', () => ({ default: (ids) => (ids || []).filter((id) => apt.answers[id]?.solved) }));
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: CoursesHome } = await import('./CoursesHome');
const { default: LessonPage } = await import('./LessonPage');
const store = await import('../../../lib/lessons/store');
const { default: lesson } = await import('../../../content/courses/ai/lessons/ai-2-1.json');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
/** Waits until the course's own pieces (scene, Try it, Practise: loaded per course) have arrived. */
const settle = async () => {
  for (let i = 0; i < 2000 && host.querySelector('.cx-wait-part'); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
};
const click = async (id) => { await act(async () => { q(id).click(); }); await settle(); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
  await settle();
};
const show = async (path, sel) => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/courses" element={<CoursesHome />} />
          <Route path="/me/courses/:course/:lesson" element={<LessonPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};

beforeEach(() => {
  progress.done = {};
  apt.answers = {};
  store.finishLesson.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the AI basics course', () => {
  it('has its card on the Courses page with Start', async () => {
    await show('/me/courses', '[data-testid="cx-card-ai"]');
    const card = q('cx-card-ai');
    expect(card.textContent).toContain('AI basics for everyone');
    expect(card.textContent).toContain('0 of 34');
    const start = card.querySelector('[data-testid="cx-continue"]');
    expect(start.textContent).toContain('Start');
    expect(start.getAttribute('href')).toBe('/me/courses/ai/ai-1-1');
    expect(start.textContent).toContain('Rules vs learning from examples');
  });

  it('plays the reference lesson: New words, the scene, the Guess, Try it and Practise', async () => {
    await show('/me/courses/ai/ai-2-1', '[data-testid="cx-label"]');
    expect(q('ai-new-words').textContent).toContain('predict');
    expect(q('ai-phone')).not.toBeNull();
    await ready('[data-testid="ls-playlist"] [aria-current="step"]');
    expect(q('cx-part-practise').textContent).toBe('Practice15 min');
    await click('cx-next');
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Your guess');
    expect(q('cx-next').disabled).toBe(true);
    expect([...q('ai-chips').querySelectorAll('.ai-chip')].map((c) => c.textContent)).not.toContain('New');
    await click('cx-opt-0'); // Delhi
    expect(q('cx-feedback').textContent).toContain('New Delhi');
    await ready('[data-testid="ai-bar-New"][data-picked]');
    expect([...q('ai-chips').querySelectorAll('.ai-chip')].at(-1).textContent).toBe('New');
    for (let k = 0; k < 4; k += 1) await click('cx-next');
    expect(q('cx-label').textContent).toBe('Common mistake');
    await click('cx-next');
    expect(q('dx-where').textContent).toContain('Phone keyboards');
    await click('cx-nav-next');
    await ready('[data-testid="ai-try"]');
    expect(q('ls-practise-sub').textContent).toContain('3 quick rounds');
    for (const w of ['attached', 'query', 'four']) { await click(`ai-opt-${w}`); await click('ai-next-round'); }
    await ready('[data-testid="ip-solve-1"] [data-testid="ip1-opt-0"]'); // PR L7: the AI literacy questions answered here
    expect(host.querySelector('a[href^="/me/practice"]')).toBeNull();
    expect(store.finishLesson).not.toHaveBeenCalled();
  });

  it('completes once every linked AI literacy question is answered right', async () => {
    localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ 'ai-2-1': { watched: true, tried: true, tries: 0 } }));
    apt.answers = Object.fromEntries(lesson.practice.map((id) => [id, { solved: true }]));
    await show('/me/courses/ai/ai-2-1', '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledWith('ai-2-1', 0);
  });
});
