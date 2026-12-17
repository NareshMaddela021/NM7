// @vitest-environment happy-dom
// nm7 Courses, the lesson page's side playground (PR L2, PlaygroundPanel.jsx): on a computer (1024 px and wider) the
// SQL lesson shows its playground beside the lesson; Hide playground hides it, Show playground brings it back, and the
// choice is remembered in this browser (and the page still works when storage throws); the divider changes the width
// with the keys without moving the lesson's steps; Lesson info starts closed while it shows. On a phone the playground
// is a tab next to the lesson. Aptitude and AI basics get none. Focus mode keeps the playground; full screen is the
// lesson alone and the playground is back on leaving it. The playground bodies are stand-ins here (pg/*.test.jsx test
// the real ones).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
vi.mock('../../../lib/auth', () => ({ useAuth: () => ({ user: null }) }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock" /> }));
vi.mock('./practise/InCoursePractise', () => ({ default: () => <div data-testid="practise-mock" /> }));
vi.mock('./pg/SqlPlayground', () => ({ default: ({ lesson }) => <div data-testid="pg-body-sql">{lesson.id}</div> }));

const { default: LessonPage } = await import('./LessonPage');
const { PG_KEY } = await import('../../../lib/lessons/playground');
const { BODY_CLASS } = await import('./lessonFocus');

let host; let root;
const q = (id) => document.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const key = async (k, target = document.body) => {
  await act(async () => { target.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true })); });
};
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !document.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!document.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async (path = '/me/courses/sql/sql-1-2') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/me/courses/:course/:lesson" element={<LessonPage />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready('[data-testid="cx-label"]');
};
const remount = async (path) => { act(() => root.unmount()); root = createRoot(host); await show(path); };
const screenIs = (width) => {
  window.matchMedia = (m) => {
    const min = /min-width:\s*(\d+)px/.exec(m);
    return { matches: m.includes('reduce') || (min ? width >= Number(min[1]) : false), media: m, addEventListener() {}, removeEventListener() {} };
  };
};
const nowStep = () => document.querySelector('.cx-chip[aria-current="step"]')?.dataset.testid;

beforeEach(() => {
  try { localStorage.clear(); } catch { /* none */ }
  screenIs(1280);
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(async () => {
  // let lazy parts still loading (the playground, the lesson's chunks) finish inside act before unmounting: on a busy
  // CI runner one once logged after the test file had closed, which vitest counts as an error
  await act(async () => { await new Promise((r) => setTimeout(r, 30)); });
  act(() => root.unmount());
  host.remove();
  document.body.classList.remove(BODY_CLASS);
  vi.restoreAllMocks();
});

describe('on a computer', () => {
  it('shows the lesson left and the SQL playground right, with a divider', async () => {
    await show();
    await ready('[data-testid="pg-body-sql"]');
    expect(q('pg-panel').dataset.mode).toBe('side');
    expect(q('pg-panel').dataset.kind).toBe('sql');
    expect(q('pg-body-sql').textContent).toBe('sql-1-2');
    expect(q('pg-divider').getAttribute('role')).toBe('separator');
    expect(document.querySelector('.cx-page').dataset.pg).toBe('side');
    expect(q('pg-tabs')).toBeNull();
    expect(q('pg-toggle').textContent).toBe('Hide playground');
    // Lesson info starts closed while the playground shows; its button opens it again
    expect(q('cx-info').dataset.open).toBe('false');
    expect(q('cx-info-open')).not.toBeNull();
  });

  it('Hide playground hides it, Show playground brings it back, and the browser remembers', async () => {
    await show();
    await click('pg-toggle');
    expect(q('pg-panel')).toBeNull();
    expect(q('pg-divider')).toBeNull();
    expect(q('pg-toggle').textContent).toBe('Show playground');
    expect(q('pg-toggle').getAttribute('aria-pressed')).toBe('false');
    expect(JSON.parse(localStorage.getItem(PG_KEY)).hidden).toBe(true);
    await remount('/me/courses/sql/sql-1-3');
    expect(q('pg-panel')).toBeNull();
    await click('pg-toggle');
    expect(q('pg-panel')).not.toBeNull();
    expect(JSON.parse(localStorage.getItem(PG_KEY)).hidden).toBe(false);
    await click('pg-close'); // the panel's own close button hides it too
    expect(q('pg-panel')).toBeNull();
  });

  it('works when storage throws (nothing is remembered)', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    await show();
    expect(q('pg-panel')).not.toBeNull();
    await click('pg-toggle');
    expect(q('pg-panel')).toBeNull();
  });

  it('the divider changes the width with Left and Right, and the lesson steps stay where they are', async () => {
    await show();
    const before = nowStep();
    const div = q('pg-divider');
    expect(div.getAttribute('aria-valuenow')).toBe('45');
    await key('ArrowLeft', div);
    expect(q('pg-divider').getAttribute('aria-valuenow')).toBe('50');
    expect(q('pg-panel').style.getPropertyValue('--pg-w')).toBe('50%');
    for (let i = 0; i < 10; i += 1) await key('ArrowLeft', q('pg-divider'));
    expect(q('pg-divider').getAttribute('aria-valuenow')).toBe('65'); // never wider than 65%
    expect(nowStep()).toBe(before);
    expect(JSON.parse(localStorage.getItem(PG_KEY)).width).toBe(65);
  });

  it('focus mode keeps the playground', async () => {
    await show();
    await key('f');
    expect(document.querySelector('.cx-page').dataset.focus).toBe('on');
    expect(q('pg-panel')).not.toBeNull();
    await key('Escape');
    expect(document.querySelector('.cx-page').hasAttribute('data-focus')).toBe(false);
    expect(q('pg-panel')).not.toBeNull();
  });

  it('full screen shows the lesson alone; leaving it brings the playground back as it was', async () => {
    await show();
    await key('ArrowLeft', q('pg-divider'));
    expect(Element.prototype.requestFullscreen).toBeUndefined(); // no full screen here: the full screen layout in focus mode
    await click('cx-full');
    await ready('[data-testid="cx-fs2"]');
    expect(q('pg-panel')).toBeNull();
    expect(document.querySelector('.cx-page')).toBeNull();
    await key('Escape');
    await ready('.cx-page');
    expect(q('pg-panel')).not.toBeNull();
    expect(q('pg-divider').getAttribute('aria-valuenow')).toBe('50');
  });

  it('typing F inside the playground does not switch focus mode', async () => {
    await show();
    await ready('[data-testid="pg-body-sql"]');
    await key('f', q('pg-body-sql'));
    expect(document.querySelector('.cx-page').hasAttribute('data-focus')).toBe(false);
  });
});

describe('on a phone', () => {
  it('the playground is a tab next to the lesson', async () => {
    screenIs(390);
    await show();
    expect(q('pg-toggle')).toBeNull();
    expect(q('pg-panel')).toBeNull();
    expect(q('pg-tabs').getAttribute('role')).toBe('tablist');
    expect(q('pg-tab-lesson').getAttribute('aria-selected')).toBe('true');
    const main = document.querySelector('.cx-main');
    expect(main.hidden).toBe(false);
    await click('pg-tab-playground');
    expect(q('pg-tab-playground').getAttribute('aria-selected')).toBe('true');
    expect(document.querySelector('.cx-main').hidden).toBe(true);
    expect(q('pg-panel').dataset.mode).toBe('tab');
    expect(q('pg-panel').getAttribute('role')).toBe('tabpanel');
    expect(q('pg-divider')).toBeNull();
    await ready('[data-testid="pg-body-sql"]');
    await click('pg-tab-lesson');
    expect(q('pg-panel')).toBeNull();
    expect(document.querySelector('.cx-main').hidden).toBe(false);
  });
});

describe('courses without a playground', () => {
  it('Aptitude and AI basics offer none', async () => {
    for (const path of ['/me/courses/aptitude/aptitude-0-1', '/me/courses/ai/ai-1-1']) {
      await remount(path);
      expect(q('pg-toggle')).toBeNull();
      expect(q('pg-panel')).toBeNull();
      expect(document.querySelector('.cx-page').dataset.pg).toBe('none');
    }
    screenIs(390);
    await remount('/me/courses/ai/ai-1-1');
    expect(q('pg-tabs')).toBeNull();
  });
});
