// @vitest-environment happy-dom
// The lesson page's Lesson info panel (Plan L), on a real lesson: open by default from 1200 px with its close button,
// closing it shows the Lesson info button by the chips and gives the lesson the full width, the choice remembered in
// this browser (and the page still working when storage throws), and below 1200 px a slide-over that starts closed,
// opens from the button, and closes on Escape or a tap outside with focus back on the button.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => ({ done: {}, quizzes: {}, reload() {} }), finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: () => Promise.resolve(null) }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock" /> }));
vi.mock('./practise/InCoursePractise', () => ({ default: () => <div data-testid="practise-mock" /> }));

const { default: LessonPage } = await import('./LessonPage');
const { INFO_KEY } = await import('./LessonInfoPanel');

let host; let root; let wide;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async () => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={['/me/courses/sql/sql-1-1']}>
        <Routes><Route path="/me/courses/:course/:lesson" element={<LessonPage />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready('[data-testid="cx-info"]');
};
const panel = () => q('cx-info');
const page = () => host.querySelector('.cx-page');

beforeEach(() => {
  wide = true;
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce') || (m.includes('min-width: 1200px') && wide), media: m, addEventListener() {}, removeEventListener() {} });
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.restoreAllMocks(); });

describe('Lesson info panel, 1200 px and wider', () => {
  it('is open by default beside the lesson, with the progress, the chapter lessons and Key points inside', async () => {
    await show();
    expect(panel().dataset.open).toBe('true');
    expect(panel().dataset.mode).toBe('dock');
    expect(page().dataset.info).toBe('open');
    expect(panel().querySelector('#cx-info-h').textContent).toBe('Lesson info');
    expect(panel().querySelector('[data-testid="cx-progress"]')).toBeTruthy();
    expect(panel().querySelector('[data-testid="cx-side-lessons"]')).toBeTruthy();
    expect(panel().querySelector('[data-testid="cx-keypoints"]')).toBeTruthy();
    expect(q('cx-info-open')).toBeNull();
    const close = q('cx-info-close');
    expect(close.getAttribute('aria-label')).toBe('Close lesson info');
    expect(close.getAttribute('aria-expanded')).toBe('true');
    expect(close.getAttribute('aria-controls')).toBe('cx-info');
  });

  it('closes to a Lesson info button by the chips (full width), opens again, and moves focus between them', async () => {
    await show();
    await click(q('cx-info-close'));
    expect(panel().dataset.open).toBe('false');
    expect(page().dataset.info).toBe('closed');
    const open = q('cx-info-open');
    expect(open.textContent).toBe('Lesson info');
    expect(open.getAttribute('aria-expanded')).toBe('false');
    expect(open.getAttribute('aria-controls')).toBe('cx-info');
    expect(open.closest('.cx-head-meta').contains(q('cx-head-chips'))).toBe(true); // next to the level / minutes / points chips
    expect([...q('cx-head-chips').children]).toHaveLength(3);
    expect(document.activeElement).toBe(open);
    await click(open);
    expect(panel().dataset.open).toBe('true');
    expect(q('cx-info-open')).toBeNull();
    expect(document.activeElement).toBe(q('cx-info-close'));
  });

  it('remembers the choice in this browser', async () => {
    await show();
    await click(q('cx-info-close'));
    expect(localStorage.getItem(INFO_KEY)).toBe('0');
    act(() => root.unmount());
    root = createRoot(host);
    await show();
    expect(panel().dataset.open).toBe('false');
    expect(q('cx-info-open')).toBeTruthy();
    await click(q('cx-info-open'));
    expect(localStorage.getItem(INFO_KEY)).toBe('1');
  });

  it('still opens and closes when this browser blocks storage', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    await show();
    expect(panel().dataset.open).toBe('true');
    await click(q('cx-info-close'));
    expect(panel().dataset.open).toBe('false');
  });
});

describe('Lesson info panel, narrower screens and phones', () => {
  beforeEach(() => { wide = false; });

  it('starts closed (even when it was left open on a wide screen) and slides in over the page', async () => {
    localStorage.setItem(INFO_KEY, '1');
    await show();
    expect(panel().dataset.mode).toBe('over');
    expect(panel().dataset.open).toBe('false');
    expect(q('cx-info-scrim')).toBeNull();
    await click(q('cx-info-open'));
    expect(panel().dataset.open).toBe('true');
    expect(q('cx-info-scrim')).toBeTruthy();
    expect(document.activeElement).toBe(q('cx-info-close'));
    await click(q('cx-info-close'));
    expect(panel().dataset.open).toBe('false');
    expect(localStorage.getItem(INFO_KEY)).toBe('1'); // the wide screen's choice is left alone
  });

  it('closes on Escape and on a tap outside, with focus back on the Lesson info button', async () => {
    await show();
    await click(q('cx-info-open'));
    await act(async () => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); });
    expect(panel().dataset.open).toBe('false');
    expect(document.activeElement).toBe(q('cx-info-open'));
    await click(q('cx-info-open'));
    await click(q('cx-info-scrim'));
    expect(panel().dataset.open).toBe('false');
    expect(q('cx-info-scrim')).toBeNull();
  });
});
