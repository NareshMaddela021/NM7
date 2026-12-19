// @vitest-environment happy-dom
// nm7 Courses, full screen on every course (PR FS-ALL): one real lesson of each of the 7 courses (SQL, DSA, Excel,
// web, Aptitude, AI basics, Git) is opened, put in full screen (the browser says yes), stepped through to its last
// step with Next (Guess steps answered), then Try it and Practise are opened from the 1 2 3 switch. Each time the top
// bar and the toolbar are there, the scene sits in the scaled box, and nothing throws. The code editors (SQL, DSA) and
// the practice lists are stubbed; the other Try it panels (live sheet, request tester, timed question, AI Try it,
// practice terminal) are the real ones. Reduced motion is on, so steps show their end state at once.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
vi.mock('../../../lib/auth', () => ({ useAuth: () => ({ user: null }) }));
vi.mock('../../../lib/excel/store', () => ({ useExcel: () => ({ solved: [], reload() {} }), saveTask: vi.fn(async () => ({ solved: true, first: true })) }));
vi.mock('../../../lib/lessons/git/store', () => ({ useGitTasks: () => ({ solved: [], reload() {} }), saveGitTask: vi.fn(async () => ({ solved: true, first: true })) }));
vi.mock('./apt/useAptSolved', () => ({ default: () => [] }));
vi.mock('../../../services/http', () => ({ LIVE: true, API_BASE: '', http: vi.fn(async () => ({ solved: [] })) }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock"><div className="monaco-editor"><textarea /></div></div> }));
vi.mock('./CodeTryIt', () => ({ default: () => <div data-testid="codetry-mock"><div className="monaco-editor"><textarea /></div></div> }));
vi.mock('./practise/InCoursePractise', () => ({ default: () => <div data-testid="practise-mock" /> }));
// SQL lessons keep their one assignment in the course questions (Plan SQLP): the classic page's browser-checked
// Assignment step is tested with a fixture assignment added to each SQL lesson's extras
vi.mock('../../../lib/lessons/extras', async (importOriginal) => {
  const real = await importOriginal();
  const { default: ASSIGNMENT } = await import('../../../lib/lessons/extras/fixtures/assignment.json');
  return { ...real, loadExtras: async (course, id) => { const x = await real.loadExtras(course, id); return x && course === 'sql' ? { ...x, assignment: ASSIGNMENT } : x; } };
});
vi.mock('../MeLayout', () => ({ MeHead: ({ title }) => <header><h1>{title}</h1></header> }));

const { default: LessonPage } = await import('./LessonPage');

// course, lesson, what its Try it shows
const CONTENT = join(process.cwd(), 'src/content');
const readJson = (p) => JSON.parse(readFileSync(join(CONTENT, p), 'utf8'));
const DSA_CHAPTERS = readJson('courses/dsa/course.json').chapters;
const DSA_ORDER = DSA_CHAPTERS.flatMap((ch) => ch.lessons.map((l) => l.id));
// The first DSA lesson still on the old Coding practice (Try it and 3 problems): the beginner lessons move to course mode chapter by chapter.
const OLD_ID = DSA_ORDER.find((id) => !existsSync(join(CONTENT, `dsacourse/lessons/${id}.json`)) && existsSync(join(CONTENT, `courses/dsa/lessons/${id}.json`)) && readJson(`courses/dsa/lessons/${id}.json`).tryIt);
// (none once every chapter is written: every DSA lesson is then in course mode, mode/dsa/DsaCourseMode.test.jsx)
const ONE_PER_COURSE = [
  ['sql', 'sql-1-1', 'tryit-mock'], ...(OLD_ID ? [['dsa', OLD_ID, 'codetry-mock']] : []), ['excel', 'excel-1-1', 'xl-try'], ['web', 'web-0-1', 'wx-task'],
  ['aptitude', 'aptitude-0-1', 'ax-try'], ['ai', 'ai-1-1', 'ai-try'], ['git', 'git-1-1', 'gx-try'],
];

let host; let root; let fs; let errors;
const q = (id) => document.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const tick = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 5)); }); };
const ready = async (sel) => {
  for (let i = 0; i < 3000 && !document.querySelector(sel); i += 1) await tick();
  if (!document.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const onError = (e) => errors.push(e.message || String(e.error));

beforeEach(() => {
  progress.done = {};
  errors = [];
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  fs = null;
  Object.defineProperty(document, 'fullscreenElement', { configurable: true, get: () => fs });
  Element.prototype.requestFullscreen = vi.fn(function ask() { fs = this; document.dispatchEvent(new Event('fullscreenchange')); return Promise.resolve(); });
  document.exitFullscreen = vi.fn(() => { fs = null; document.dispatchEvent(new Event('fullscreenchange')); return Promise.resolve(); });
  window.addEventListener('error', onError);
  host = document.createElement('main');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  host.remove();
  window.removeEventListener('error', onError);
  delete Element.prototype.requestFullscreen;
  delete document.fullscreenElement;
  delete document.exitFullscreen;
  document.body.classList.remove('cx-focus-on');
  vi.restoreAllMocks();
});

describe('full screen on one lesson of every course', () => {
  it('DSA: a lesson on the old Coding practice is in the list, else every lesson is in course mode', () => {
    if (OLD_ID) expect(ONE_PER_COURSE.map((x) => x[1])).toContain(OLD_ID);
    else expect(DSA_ORDER.every((id) => existsSync(join(CONTENT, `dsacourse/lessons/${id}.json`)))).toBe(true);
  });
  it.each(ONE_PER_COURSE)('%s (%s): every step with Next, then the other steps from the switch', async (course, id, tryId) => {
    localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ [id]: { watched: true, tried: true } })); // Try it and Practise open
    await act(async () => {
      root.render(
        <MemoryRouter initialEntries={[`/me/courses/${course}/${id}`]}>
          <Routes><Route path="/me/courses/:course/:lesson" element={<LessonPage />} /></Routes>
        </MemoryRouter>,
      );
    });
    await ready('[data-testid="cx-full"]');
    await click('cx-full');
    expect(Element.prototype.requestFullscreen.mock.instances[0]).toBe(q('cx-fs-host'));
    await ready('[data-testid="cx-fs2"]');
    await ready('[data-testid="practise-mock"]'); // a lesson with Try it right opens on Practise
    await click('cx-seg-understand');
    await ready('[data-testid="cx-fs2"] [data-testid="cx-label"]');
    const n = document.querySelectorAll('.cx-fs2-dot').length;
    expect(n).toBeGreaterThanOrEqual(3);
    for (let k = 1; k <= n; k += 1) {
      expect(q('cx-fs2-stepof').textContent).toBe(`Step ${k} of ${n}`);
      ['cx-fs2-top', 'cx-fs2-seg', 'cx-focus', 'cx-full', 'cx-fs2-pill', 'cx-back', 'cx-replay', 'cx-zoom-out', 'cx-zoom-fit', 'cx-zoom-in'].forEach((t) => expect(q(t), `${id} step ${k}: ${t}`).not.toBeNull());
      await ready(['cx-scene', 'ax-scene', 'ai-scene', 'gx-scene'].map((t) => `[data-testid="cx-fs2-inner"] [data-testid="${t}"]`).join(', '));
      if (k < n) {
        if (q('cx-opt-0') && !q('cx-opt-0').disabled) await click('cx-opt-0'); // a Guess step: any answer lets Next on
        expect(q('cx-next').disabled, `${id} step ${k}: Next`).toBe(false);
        await click('cx-next');
      }
    }
    const extras = course === 'sql'; // sql-1-1 has its Cheat sheet, Quiz and Assignment (PR L1); the others: Coming soon
    expect(q('cx-to-next').textContent).toBe(extras ? 'Next: Cheat sheet' : 'Next: Practise');
    expect(document.fullscreenElement).toBe(q('cx-fs-host'));
    expect(q('cx-seg-watch').getAttribute('aria-disabled')).toBe('true'); // no video
    if (extras) {
      await click('cx-to-next');
      await ready('[data-testid="cx-fs2-mid"] [data-testid="ls-cheat"]');
      expect(q('cx-v2-next').textContent).toBe('Next: Quiz');
      await click('cx-v2-next');
      await ready('[data-testid="cx-fs2-mid"] [data-testid="ls-quiz"]');
    } else {
      expect(q('cx-seg-cheatsheet').getAttribute('aria-disabled')).toBe('true');
      expect(q('cx-seg-cheatsheet').title).toBe('Cheat sheet: Coming soon');
    }
    await click('cx-seg-practise');
    expect(q('cx-fs2').dataset.part).toBe('practise');
    await ready(`[data-testid="cx-fs2-mid"] [data-testid="${tryId}"]`);
    await ready('[data-testid="practise-mock"]');
    expect(q('cx-v2-back').textContent).toBe(extras ? 'Back: Quiz' : 'Back: Understand');
    if (extras) {
      await click('cx-v2-next');
      expect(q('cx-fs2').dataset.part).toBe('assignment');
      await ready('[data-testid="cx-fs2-mid"] [data-testid="ls-asg"]');
    }
    expect(q('cx-v2-next-lesson').textContent).toMatch(/^Next lesson: /);
    await ready('[data-testid="cx-fs2-mid"] [data-testid="ls-notes"]'); // My notes, in full screen too
    expect(q('cx-fs2-top')).not.toBeNull();
    expect(document.fullscreenElement).toBe(q('cx-fs-host')); // never left full screen
    expect(errors).toEqual([]);
  }, 60000);
});
