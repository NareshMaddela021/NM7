// @vitest-environment happy-dom
// nm7 Courses, Git and GitHub basics on the real pages: the Courses page's card with Start, and the lesson page on the
// sample lesson (Branches: work on a copy without breaking main): New words under the title, the Git scene (command
// bar, commit graph, tracker, file box) in Step through, the Guess step waiting for its answer, Try it in the safe
// practice terminal (the common mistake of committing on main is called out, then the goals tick), and Practise as 3
// Git tasks. The lesson completes only once one of them is solved. Reduced motion is on, so every step shows its end.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
const git = { solved: [] };
vi.mock('../../../../lib/lessons/git/store', () => ({ useGitTasks: () => ({ solved: git.solved, reload() {} }), saveGitTask: vi.fn(async () => ({ solved: true, first: true })) }));
vi.mock('../../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));

const { default: CoursesHome } = await import('../CoursesHome');
const { default: LessonPage } = await import('../LessonPage');
const store = await import('../../../../lib/lessons/store');
const { default: lesson } = await import('../../../../content/courses/git/lessons/git-4-1.json');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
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
const type = async (line) => {
  const input = q('gx-input');
  await act(async () => {
    const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    set.call(input, line);
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });
  await act(async () => { input.form.requestSubmit(); });
};

beforeEach(() => {
  progress.done = {};
  git.solved = [];
  store.finishLesson.mockClear();
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the Git and GitHub basics course', () => {
  it('has its card on the Courses page with Start', async () => {
    await show('/me/courses', '[data-testid="cx-card-git"]');
    const card = q('cx-card-git');
    expect(card.textContent).toContain('Git and GitHub basics');
    expect(card.textContent).toContain('of 32');
    const start = card.querySelector('[data-testid="cx-continue"]');
    expect(start.textContent).toContain('Start');
    expect(start.getAttribute('href')).toMatch(/^\/me\/courses\/git\/git-\d+-\d+$/);
  });

  it('plays the sample lesson: New words, the Git scene, the Guess, Try it and Practise', async () => {
    await show('/me/courses/git/git-4-1', '[data-testid="gx-scene"]');
    expect(q('gx-new-words').textContent).toContain('git switch');
    expect(q('gx-cmd').textContent).toContain('git log --oneline');
    expect(q('gx-graph').querySelectorAll('.gx-node')).toHaveLength(2);
    expect(q('gx-trk-head').textContent).toBe('main');
    expect(q('gx-site').textContent).toContain('Asha Reddy');
    await ready('[data-testid="ls-playlist"] [aria-current="step"]');
    expect(q('cx-part-practise').textContent).toBe('Practice15 min');
    await click('cx-next');
    expect(q('gx-trk-branches').textContent).toBe('main, contact-page');
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Your guess');
    expect(q('cx-next').disabled).toBe(true);
    await click('cx-opt-1'); // contact-page: not quite
    expect(q('cx-feedback').textContent).toContain('does not move you');
    expect(q('gx-out').textContent).toContain('On branch main');
    await click('cx-next');
    expect(q('gx-trk-head').textContent).toBe('contact-page');
    await click('cx-next');
    expect(q('gx-graph').querySelector('[data-testid="gx-lane-contact-page"]')).not.toBeNull();
    expect(q('gx-state-index.html').textContent).toBe('committed');
    expect(q('dx-where').textContent).toContain('Teams never edit main directly');
    await click('cx-next');
    expect(q('cx-label').textContent).toBe('Common mistake');
    await click('cx-nav-next');
    await ready('[data-testid="gx-try"]');
    expect(q('ls-practise-sub').textContent).toContain('the practice terminal');
    // the common mistake first: committing on main
    await type('echo "<p>Contact: message me on nm7</p>" >> index.html');
    await type('git commit -am "Add contact"');
    expect(q('gx-term-screen').textContent).toContain('common mistake');
    await click('gx-hint');
    expect(q('gx-hint-text').textContent).toContain('That commit went on main');
    await click('gx-reset');
    for (const line of ['git branch contact', 'git switch contact', 'echo "<p>Contact: message me on nm7</p>" >> index.html', 'git add index.html', 'git commit -m "Add contact line"']) await type(line);
    expect(q('gx-goal-3').getAttribute('data-done')).toBe('true');
    expect(q('gx-solved')).not.toBeNull();
    await ready('[data-testid="ip-solve-1"] [data-testid="gx-term-screen"]'); // PR L7: the Git tasks in the terminal here
    expect([1, 2, 3].slice(0, lesson.practice.length).map((n) => q(`ip-tab-${n}`).textContent)).toEqual(lesson.practice.map((_, k) => `Problem ${k + 1}`));
    expect(host.querySelector('a[href^="/me/practice"]')).toBeNull();
    expect(store.finishLesson).not.toHaveBeenCalled();
  });

  it('completes once every linked Git task is solved', async () => {
    localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ 'git-4-1': { watched: true, tried: true, tries: 5 } }));
    git.solved = [...lesson.practice];
    await show('/me/courses/git/git-4-1', '[data-testid="cx-complete"]');
    expect(store.finishLesson).toHaveBeenCalledWith('git-4-1', 5);
  });
});
