// @vitest-environment happy-dom
// nm7 Courses, the full screen layout (PR FS, LessonFullV2.jsx; every lesson since PR FS-ALL). The real lesson files
// are used; sizes the browser would lay out are faked. Checked:
// - no lesson carries a flag for it any more, and a lesson of another chapter (sql-1-2) gets it too;
// - fit: the scale fits the scene in its box (the math, a real chapter-3 step with two tables and the result at
//   1536x674 and 1366x600, and the scale on the page from faked sizes); the root is 100dvh with overflow hidden;
// - the divider: drag clamps to 18-60%, arrows move it, double-click puts it back at 32%, remembered per student;
// - zoom and pan: 50-250%, Ctrl + wheel, pan only when zoomed in, Fit puts both back;
// - moving between parts inside full screen: Next: Try it on the last step, Back / Next in Try it and Practise (a
//   locked part disabled with its reason), the switch, Next lesson to 3.4 staying in full screen, 3.6 leading to 4.1
//   across the chapter, still in full screen, the course's last lesson offering Back to course, arrows ignored in the editor;
// - the scale correction (sceneScale.js): 1 outside full screen, the transform's scale inside it.
// Reduced motion is on for the page, so steps show their end state at once.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { buildStates, visibleRows } from '../../../lib/lessons/engine';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
const auth = { user: null };
vi.mock('../../../lib/auth', () => ({ useAuth: () => auth }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock"><div className="monaco-editor"><textarea data-testid="try-text" /></div></div> }));
vi.mock('./practise/InCoursePractise', () => ({ default: () => <div data-testid="practise-mock" /> }));
// These tests cover the page with and without extras as they were in PR L1, when only SQL 1.1 and 3.2 had them; keep
// that so here. Every SQL lesson has its extras since PR L5-SQL (checked in lib/lessons/extras and LessonSteps.test).
vi.mock('../../../lib/lessons/extras', async (real) => {
  const x = await real();
  const L1 = ['sql-1-1', 'sql-3-2'];
  return { ...x, hasExtrasFile: (c, id) => L1.includes(id) && x.hasExtrasFile(c, id), loadExtras: (c, id) => (L1.includes(id) ? x.loadExtras(c, id) : Promise.resolve(null)) };
});

const { default: LessonPage } = await import('./LessonPage');
const V2 = await import('./LessonFullV2');
const { SPLIT_DEFAULT, SPLIT_MAX, SPLIT_MIN, ZOOM_MAX, ZOOM_MIN, bestFit, clampPan, clampSplit, clampZoom, fitScale, fs2Key } = V2;
const css = readFileSync(join(__dirname, '../../../styles/courses.css'), 'utf8');
const FILES = import.meta.glob('../../../content/courses/sql/lessons/*.json', { eager: true, import: 'default' });
const LESSONS = Object.values(FILES);
const CH3 = LESSONS.filter((l) => l.chapter === 3).sort((a, b) => a.n - b.n);

let host; let root; let frame; let fs; let loc;
const q = (id) => document.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const key = async (k, target = document.body) => {
  await act(async () => { target.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true })); });
};
const tick = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 5)); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !document.querySelector(sel); i += 1) await tick();
  if (!document.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const ptr = (type, init) => (typeof PointerEvent === 'function'
  ? new PointerEvent(type, { bubbles: true, cancelable: true, pointerId: 1, ...init })
  : new MouseEvent(type, { bubbles: true, cancelable: true, ...init }));
/** A wheel event (happy-dom's WheelEvent leaves ctrlKey out, so it is set here). */
const wheel = (deltaY, ctrl) => {
  const e = new WheelEvent('wheel', { deltaY, bubbles: true, cancelable: true });
  Object.defineProperty(e, 'ctrlKey', { value: ctrl });
  return e;
};
const fire = async (el, ev) => { await act(async () => { el.dispatchEvent(ev); }); };
function Where() { loc = useLocation().pathname; return null; }
const show = async (path) => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Where />
        <Routes><Route path="/me/courses/:course/:lesson" element={<LessonPage />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready('[data-testid="cx-label"], [data-testid="practise-mock"]');
};
/** Opens the lesson and goes full screen (the browser says yes). */
const showFull = async (path) => {
  await show(path);
  await click('cx-full');
  await ready('[data-testid="cx-fs2"], .cx-page[data-full]');
  await ready('[data-testid="cx-label"], [data-testid="practise-mock"]');
};
const marks = (id, m) => localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ [id]: m }));
const transformOf = () => q('cx-fs2-inner').style.transform;
const panOf = () => transformOf().match(/translate\((-?\d+)px, (-?\d+)px\)/).slice(1).map(Number);

beforeEach(() => {
  progress.done = {};
  auth.user = null;
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  fs = null;
  Object.defineProperty(document, 'fullscreenElement', { configurable: true, get: () => fs });
  Element.prototype.requestFullscreen = vi.fn(function ask() { fs = this; document.dispatchEvent(new Event('fullscreenchange')); return Promise.resolve(); });
  document.exitFullscreen = vi.fn(() => { fs = null; document.dispatchEvent(new Event('fullscreenchange')); return Promise.resolve(); });
  frame = document.createElement('div');
  frame.innerHTML = `<style>${css}</style><main class="app-main" id="lesson-host"></main>`;
  document.body.appendChild(frame);
  host = frame.querySelector('#lesson-host');
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  frame.remove();
  delete Element.prototype.requestFullscreen;
  delete document.fullscreenElement;
  delete document.exitFullscreen;
  document.body.classList.remove('cx-focus-on');
  vi.restoreAllMocks();
});

describe('every lesson', () => {
  it('no lesson file carries the old per-lesson flag', () => {
    const ALL = Object.values(import.meta.glob('../../../content/courses/*/lessons/*.json', { eager: true, import: 'default' }));
    expect(ALL.length).toBeGreaterThan(300);
    expect(ALL.filter((l) => 'fsV2' in l).map((l) => l.id)).toEqual([]);
    expect(CH3).toHaveLength(6);
  });

  it.each(['sql-1-2', 'sql-1-3'])('%s (no flag, another chapter) opens in the full screen layout', async (id) => {
    await show(`/me/courses/sql/${id}`);
    const page = document.querySelector('.cx-page');
    expect(page.parentElement).toBe(q('cx-fs-host')); // the wrapper is always there
    expect(q('cx-full').textContent).toBe('Full screen');
    await click('cx-full');
    expect(Element.prototype.requestFullscreen.mock.instances[0]).toBe(q('cx-fs-host'));
    await ready('[data-testid="cx-fs2"] [data-testid="cx-label"]');
    ['cx-fs2-top', 'cx-fs2-seg', 'cx-fs2-divider', 'cx-fs2-stage', 'cx-fs2-pill', 'cx-zoom-in'].forEach((t) => expect(q(t), t).not.toBeNull());
    ['cx-head-chips', 'cx-crumbs', 'cx-dock'].forEach((t) => expect(q(t), t).toBeNull());
    expect(document.querySelector('[data-fs2-scale]')).not.toBeNull();
    expect(getComputedStyle(document.querySelector('.cx-step-title')).fontSize).toBe('22px');
  });
});

describe('fit: the scene is scaled into its box, the page never scrolls', () => {
  it('fitScale takes the tighter side, within its limits', () => {
    expect(fitScale(1000, 500, 800, 600)).toBeCloseTo(0.8);
    expect(fitScale(400, 800, 800, 400)).toBeCloseTo(0.5);
    expect(fitScale(100, 100, 800, 600)).toBe(1.5); // grows, up to 1.5
    expect(fitScale(10000, 100, 800, 600)).toBe(0.2); // never below 0.2
    expect(fitScale(0, 100, 800, 600)).toBe(1); // unknown size: as it is
  });

  it('bestFit picks the layout width that shows the scene biggest (wrapped tables or side by side)', () => {
    // side by side at 1200 px wide (500 tall); wrapped under a 1200 px layout (900 tall)
    const layoutAt = (w) => (w >= 1200 ? { w: 1200, h: 500 } : { w: Math.min(w, 700), h: 900 });
    const b = bestFit(800, 450, layoutAt);
    expect(b.s).toBeCloseTo(Math.min(800 / 1200, 450 / 500));
    expect(b.w * b.s).toBeLessThanOrEqual(800);
    expect(b.h * b.s).toBeLessThanOrEqual(450);
  });

  it('bestFit: a layout that cuts something off loses to one where everything shows; if all cut, the least cut wins', () => {
    // narrow layouts are bigger on screen but cut a table (fixed columns); from 1000 px nothing is cut
    const layoutAt = (w) => (w >= 1000 ? { w: 1000, h: 400 } : { w, h: 400, cut: 1000 - w });
    const b = bestFit(800, 600, layoutAt);
    expect(b.layout).toBeGreaterThanOrEqual(1000);
    expect(b.s).toBeCloseTo(0.8);
    const all = bestFit(800, 600, (w) => ({ w, h: 400, cut: w < 1000 ? 300 : 100 }));
    expect(all.w).toBe(all.layout + 100); // the cut is added to the width it needs
  });

  it('a real chapter-3 step with the most on screen (two input tables and the result) fits at 1536x674 and 1366x600, readable', () => {
    // the step whose end state shows the most cells, over all seven Joins lessons
    let big = null;
    for (const l of CH3) {
      buildStates(l).forEach((st, k) => {
        const s = st.end;
        const tables = s.order.map((n) => s.tables[n]).map((t) => ({ cols: t.columns, rows: t.rows.filter((r) => r.st !== 'gone') }));
        if (s.result) tables.push({ cols: s.result.columns, rows: visibleRows(s.result) });
        const cells = tables.reduce((a, t) => a + t.cols.length * (t.rows.length + 1), 0);
        if (!big || cells > big.cells) big = { id: l.id, k, s, tables, cells };
      });
    }
    expect(big.tables.length).toBeGreaterThanOrEqual(3); // two input tables and the result
    // the scene's natural size, from the real rules (courses.css): cells 12 px padding, 14 px text (~8.4 px a
    // character, mono-ish numbers), rows 33 px, the table head 37 px, 64 px between tables, 22 px between rows of
    // tables, the query block 22 px a line, 18 px scene padding
    const tw = (t) => t.cols.reduce((a, c, j) => a + 24 + 8.4 * Math.max(String(c).length, ...t.rows.map((r) => String(r.cells[j] ?? 'NULL').length)), 0) + 2;
    const th = (t) => 37 + 33 * (t.rows.length + 1) + 2;
    const code = 24 + 22 * String(big.s.query.text || '').split('\n').length;
    const layoutAt = (W) => {
      let x = 0; let rowH = 0; let h = 0; let w = 0;
      for (const t of big.tables) {
        const a = tw(t);
        if (x > 0 && x + 64 + a > W - 36) { h += rowH + 22; x = 0; rowH = 0; }
        x += (x > 0 ? 64 : 0) + a;
        rowH = Math.max(rowH, th(t));
        w = Math.max(w, x);
      }
      return { w: Math.max(w, 280) + 36, h: 36 + code + 16 + h + rowH };
    };
    for (const [vw, vh] of [[1536, 674], [1366, 600]]) {
      const boxW = (vw - 28) * (1 - SPLIT_DEFAULT / 100) - 12; // the scene column next to the 32% words
      const boxH = vh - 48 - 54 - 20; // the top bar, the bottom bar, the padding
      const f = bestFit(boxW, boxH, layoutAt);
      expect(f.w * f.s, `${big.id} at ${vw}x${vh}`).toBeLessThanOrEqual(boxW + 0.5);
      expect(f.h * f.s, `${big.id} at ${vw}x${vh}`).toBeLessThanOrEqual(boxH + 0.5);
      expect(f.s, `${big.id} at ${vw}x${vh}: readable`).toBeGreaterThanOrEqual(0.6);
      expect(f.s * ZOOM_MAX).toBeGreaterThanOrEqual(1.4); // zoom lets small tables be read at full size and more
    }
  });

  it('the root is 100dvh with overflow hidden; on the page the scale comes from the scene and box sizes', async () => {
    const rule = css.match(/\.cx-fs2 \{[^}]*\}/)[0];
    expect(rule).toMatch(/height: 100dvh/);
    expect(rule).toMatch(/overflow: hidden/);
    expect(rule).toMatch(/grid-template-rows: auto minmax\(0, 1fr\) auto/);
    expect(css).toMatch(/\.cx-fs2-mid \{[^}]*overflow: hidden/);
    // faked layout: the box is 800 x 450; the scene is 1200 x 500 laid out wide, 700 x 900 when narrower than 1200
    const props = ['clientWidth', 'clientHeight', 'offsetWidth', 'offsetHeight'];
    const saved = Object.fromEntries(props.map((p) => [p, Object.getOwnPropertyDescriptor(HTMLElement.prototype, p)]));
    const size = (el, p) => {
      if (el.classList?.contains('cx-fs2-stage')) return { clientWidth: 800, clientHeight: 450 }[p] ?? 0;
      if (el.classList?.contains('cx-fs2-inner')) {
        const max = parseFloat(el.style.maxWidth) || 99999;
        return max >= 1200 ? { offsetWidth: 1200, offsetHeight: 500 }[p] : { offsetWidth: Math.min(max, 700), offsetHeight: 900 }[p];
      }
      return 0;
    };
    props.forEach((p) => Object.defineProperty(HTMLElement.prototype, p, { configurable: true, get() { return size(this, p) || 0; } }));
    try {
      await showFull('/me/courses/sql/sql-3-3');
      await click('cx-next'); // a step change refits
      const s = Math.min(800 / 1200, 450 / 500);
      expect(Number(q('cx-fs2-inner').dataset.fs2Scale)).toBeCloseTo(s, 2);
      expect(transformOf()).toContain(`scale(${Math.round(s * 1000) / 1000})`);
      expect(q('cx-fs2-inner').style.maxWidth).not.toBe('');
      await act(async () => { window.dispatchEvent(new Event('resize')); }); // refit on resize: same sizes, same scale
      expect(Number(q('cx-fs2-inner').dataset.fs2Scale)).toBeCloseTo(s, 2);
    } finally {
      props.forEach((p) => (saved[p] ? Object.defineProperty(HTMLElement.prototype, p, saved[p]) : delete HTMLElement.prototype[p]));
    }
  });
});

describe('full screen v2 layout', () => {
  it('a thin top bar (crumbs, the 6 steps switch, Step x of y, Focus mode, a dark Exit full screen); no header, chips or step tabs', async () => {
    await showFull('/me/courses/sql/sql-3-3');
    expect(Element.prototype.requestFullscreen.mock.instances[0]).toBe(q('cx-fs-host')); // the wrapper, kept between lessons
    expect(q('cx-fs2')).not.toBeNull();
    ['cx-head-chips', 'cx-crumbs', 'cx-tools', 'cx-dock'].forEach((id) => expect(q(id)).toBeNull());
    ['.cx-goal', '.cx-h1', '.cx-topbar', '.cx-chips', '.cx-lesson-head'].forEach((s) => expect(document.querySelector(s)).toBeNull());
    expect(q('cx-fs2-crumbs').textContent).toContain('3.3 LEFT JOIN');
    expect([...q('cx-fs2-seg').querySelectorAll('button')].map((b) => b.textContent)).toEqual(['1Intro', '2Watch', '3Understand', '4Cheat sheet', '5Quiz', '6Practise', '7Assignment']); // the intro card first (PR L6-SQL)
    expect(q('cx-fs2-stepof').textContent).toBe('Step 1 of 6');
    expect(q('cx-focus').textContent).toBe('Focus mode');
    expect(q('cx-full').textContent).toBe('Exit full screen');
    expect(q('cx-full').className).toContain('btn-ink');
    // every pill button has a title and an aria-label
    const pill = [...q('cx-fs2-pill').querySelectorAll('button')];
    expect(pill.map((b) => b.dataset.testid)).toEqual(['cx-back', 'cx-playall', 'cx-replay', 'cx-next', 'cx-zoom-out', 'cx-zoom-fit', 'cx-zoom-in']);
    pill.forEach((b) => { expect(b.title).not.toBe(''); expect(b.getAttribute('aria-label')).toBe(b.title); });
    expect(q('cx-next').className).toContain('cx-fs2-ink');
    expect(document.querySelectorAll('.cx-fs2-dot')).toHaveLength(6);
    // Play all toggles to Pause
    await click('cx-playall');
    expect(q('cx-pause')).not.toBeNull();
    await click('cx-pause');
    expect(q('cx-playall')).not.toBeNull();
    // leaving full screen (Exit full screen) brings back the normal page
    await click('cx-full');
    await ready('.cx-page');
    expect(q('cx-fs2')).toBeNull();
    expect(q('cx-head-chips')).not.toBeNull();
  });

  it.each(['sql-3-1', 'sql-1-1'])('22 px titles and 15 px words on every lesson, on the normal page too (%s)', async (id) => {
    expect(css).toMatch(/\.cx-page \.cx-step-title, \.cx-fs2 \.cx-step-title \{ font-size: 22px;/);
    expect(css).toMatch(/\.cx-page \.cx-narration, \.cx-fs2 \.cx-narration \{ font-size: 15px;/);
    await show(`/me/courses/sql/${id}`);
    expect(document.querySelector('.cx-page').hasAttribute('data-fs2')).toBe(false); // no per-lesson marker any more
    expect(getComputedStyle(document.querySelector('.cx-step-title')).fontSize).toBe('22px');
    expect(getComputedStyle(document.querySelector('.cx-narration')).fontSize).toBe('15px');
  });

  it('falls back to the v2 layout in focus mode when the browser refuses full screen; Exit leaves both', async () => {
    Element.prototype.requestFullscreen = vi.fn(() => Promise.reject(new Error('not allowed')));
    await show('/me/courses/sql/sql-3-2');
    await click('cx-full');
    await ready('[data-testid="cx-fs2"]');
    expect(document.body.classList.contains('cx-focus-on')).toBe(true);
    await ready('[data-testid="cx-label"]');
    expect(q('cx-full').textContent).toBe('Exit full screen');
    await click('cx-full');
    await ready('.cx-page');
    expect(q('cx-fs2')).toBeNull();
    expect(document.body.classList.contains('cx-focus-on')).toBe(false);
  });
});

describe('the divider', () => {
  it('drag clamps to 18-60%, arrows move it, double-click resets to 32%; remembered per student and restored', async () => {
    auth.user = { id: 'u-9' };
    await showFull('/me/courses/sql/sql-3-3');
    const d = q('cx-fs2-divider');
    expect(d.getAttribute('role')).toBe('separator');
    expect(d.getAttribute('aria-valuenow')).toBe(String(SPLIT_DEFAULT));
    expect(d.getAttribute('aria-valuemin')).toBe(String(SPLIT_MIN));
    expect(d.getAttribute('aria-valuemax')).toBe(String(SPLIT_MAX));
    vi.spyOn(d.parentElement, 'getBoundingClientRect').mockReturnValue({ left: 0, top: 0, width: 1000, height: 500, right: 1000, bottom: 500, x: 0, y: 0 });
    await fire(d, ptr('pointerdown', { clientX: 320 }));
    await fire(d, ptr('pointermove', { clientX: 50 }));
    expect(d.getAttribute('aria-valuenow')).toBe('18');
    await fire(d, ptr('pointermove', { clientX: 950 }));
    expect(d.getAttribute('aria-valuenow')).toBe('60');
    await fire(d, ptr('pointermove', { clientX: 412 }));
    expect(d.getAttribute('aria-valuenow')).toBe('41');
    await fire(d, ptr('pointerup', { clientX: 412 }));
    await fire(d, ptr('pointermove', { clientX: 700 })); // not dragging any more
    expect(d.getAttribute('aria-valuenow')).toBe('41');
    expect(q('cx-fs2-mid').style.getPropertyValue('--cx-split')).toBe('41%');
    await key('ArrowRight', d);
    expect(d.getAttribute('aria-valuenow')).toBe('43');
    expect(q('cx-fs2-stepof').textContent).toBe('Step 1 of 6'); // the arrows on the divider never move the steps
    await key('ArrowLeft', d);
    await key('ArrowLeft', d);
    expect(d.getAttribute('aria-valuenow')).toBe('39');
    expect(JSON.parse(localStorage.getItem(fs2Key('u-9'))).split).toBe(39);
    expect(fs2Key('u-9')).toBe('nm7-lesson-fs2:u-9');
    // a new visit starts where it was left
    act(() => root.unmount());
    root = createRoot(host);
    fs = null;
    await showFull('/me/courses/sql/sql-3-3');
    expect(q('cx-fs2-divider').getAttribute('aria-valuenow')).toBe('39');
    await fire(q('cx-fs2-divider'), new MouseEvent('dblclick', { bubbles: true }));
    expect(q('cx-fs2-divider').getAttribute('aria-valuenow')).toBe('32');
    expect(clampSplit(5)).toBe(18);
    expect(clampSplit(99)).toBe(60);
  });

  it('works when storage throws: defaults, nothing breaks', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    await showFull('/me/courses/sql/sql-3-3');
    expect(q('cx-fs2-divider').getAttribute('aria-valuenow')).toBe('32');
    await key('ArrowRight', q('cx-fs2-divider'));
    expect(q('cx-fs2-divider').getAttribute('aria-valuenow')).toBe('34');
    await click('cx-zoom-in');
    expect(q('cx-zoom-now').textContent).toBe('125%');
  });
});

describe('zoom and pan', () => {
  it('50-250% by the buttons, Ctrl + wheel zooms (a plain wheel does not), pan only when zoomed in, Fit resets; zoom remembered', async () => {
    auth.user = { id: 'u-3' };
    await showFull('/me/courses/sql/sql-3-3');
    const stage = q('cx-fs2-stage');
    expect(q('cx-zoom-now').textContent).toBe('100%');
    // not zoomed: dragging does not move the scene
    const start = panOf();
    await fire(stage, ptr('pointerdown', { clientX: 100, clientY: 100 }));
    await fire(stage, ptr('pointermove', { clientX: 160, clientY: 140 }));
    await fire(stage, ptr('pointerup', { clientX: 160, clientY: 140 }));
    expect(panOf()).toEqual(start);
    for (let i = 0; i < 10; i += 1) await click('cx-zoom-in');
    expect(q('cx-zoom-now').textContent).toBe('250%');
    expect(q('cx-zoom-in').disabled).toBe(true);
    for (let i = 0; i < 12; i += 1) if (!q('cx-zoom-out').disabled) await click('cx-zoom-out');
    expect(q('cx-zoom-now').textContent).toBe('50%');
    expect(q('cx-zoom-out').disabled).toBe(true);
    await click('cx-zoom-fit');
    expect(q('cx-zoom-now').textContent).toBe('100%');
    await fire(stage, wheel(-100, false));
    expect(q('cx-zoom-now').textContent).toBe('100%');
    const w = wheel(-100, true);
    const stop = vi.spyOn(w, 'preventDefault');
    await fire(stage, w);
    expect(stop).toHaveBeenCalled(); // not the browser's own page zoom
    expect(q('cx-zoom-now').textContent).toBe('110%');
    await fire(stage, wheel(100, true));
    expect(q('cx-zoom-now').textContent).toBe('100%');
    expect(JSON.parse(localStorage.getItem(fs2Key('u-3'))).zoom).toBe(1);
    await click('cx-zoom-in');
    expect(JSON.parse(localStorage.getItem(fs2Key('u-3'))).zoom).toBe(1.25);
    expect(stage.hasAttribute('data-zoomed')).toBe(true);
    expect(clampZoom(0.1)).toBe(ZOOM_MIN);
    expect(clampZoom(9)).toBe(ZOOM_MAX);
  });

  it('the pan is limited to what sticks out of the box and reset by Fit', () => {
    const fit = { s: 0.5, w: 1000, h: 600, bw: 500, bh: 300 };
    expect(clampPan({ x: 400, y: -400 }, fit, 1)).toEqual({ x: 0, y: 0 }); // not zoomed in: no pan
    // zoom 2: the scene is 1000 x 600 on screen, the box 500 x 300: 250 and 150 each way
    expect(clampPan({ x: 400, y: -400 }, fit, 2)).toEqual({ x: 250, y: -150 });
    expect(clampPan({ x: 10, y: 20 }, fit, 2)).toEqual({ x: 10, y: 20 });
  });

  it('dragging the zoomed scene moves it (with faked sizes), Fit puts it back', async () => {
    const props = ['clientWidth', 'clientHeight', 'offsetWidth', 'offsetHeight'];
    const saved = Object.fromEntries(props.map((p) => [p, Object.getOwnPropertyDescriptor(HTMLElement.prototype, p)]));
    const size = (el, p) => (el.classList?.contains('cx-fs2-stage') ? { clientWidth: 800, clientHeight: 450 }[p]
      : el.classList?.contains('cx-fs2-inner') ? { offsetWidth: 800, offsetHeight: 450 }[p] : 0);
    props.forEach((p) => Object.defineProperty(HTMLElement.prototype, p, { configurable: true, get() { return size(this, p) || 0; } }));
    try {
      await showFull('/me/courses/sql/sql-3-3');
      await click('cx-next');
      await click('cx-zoom-in');
      await click('cx-zoom-in'); // 150%: 400 x 225 sticks out, 200 / 112 each way
      const [x0, y0] = panOf();
      const stage = q('cx-fs2-stage');
      await fire(stage, ptr('pointerdown', { clientX: 100, clientY: 100 }));
      await fire(stage, ptr('pointermove', { clientX: 150, clientY: 130 }));
      expect(panOf()).toEqual([x0 + 50, y0 + 30]);
      await fire(stage, ptr('pointermove', { clientX: -900, clientY: -900 })); // held at the edge
      expect(panOf()).toEqual([x0 - 200, Math.round(-112.5 - 112.5)]);
      await fire(stage, ptr('pointerup', {}));
      await click('cx-zoom-fit');
      expect(q('cx-zoom-now').textContent).toBe('100%');
      expect(panOf()).toEqual([0, 0]);
    } finally {
      props.forEach((p) => (saved[p] ? Object.defineProperty(HTMLElement.prototype, p, saved[p]) : delete HTMLElement.prototype[p]));
    }
  });
});

describe('moving between parts without leaving full screen', () => {
  it('the last step offers Next: Practise; the missing steps show why; Practise shows Back: Understand, all without locks', async () => {
    await showFull('/me/courses/sql/sql-3-3');
    // the switch: no video and no extras yet, so Watch, Cheat sheet, Quiz and Assignment say why and do not open
    expect(q('cx-seg-watch').getAttribute('aria-disabled')).toBe('true');
    expect(q('cx-seg-watch').title).toBe('Watch: No video');
    expect(q('cx-seg-quiz').title).toBe('Quiz: Coming soon');
    expect(q('cx-seg-practise').getAttribute('aria-disabled')).toBeNull(); // Next always goes on: nothing is locked
    await click('cx-seg-quiz');
    expect(q('cx-fs2').dataset.part).toBe('understand');
    for (let i = 0; i < 10 && !q('cx-to-next'); i += 1) {
      if (q('cx-opt-0') && !q('cx-opt-0').disabled) await click('cx-opt-0'); // answer a Guess
      if (!q('cx-next')?.disabled) await click('cx-next');
    }
    expect(q('cx-fs2-stepof').textContent).toBe('Step 6 of 6');
    expect(q('cx-to-next').textContent).toBe('Next: Practise');
    expect(q('cx-recap')).not.toBeNull();
    expect(Element.prototype.requestFullscreen).toHaveBeenCalledTimes(1);
    await click('cx-to-next');
    await ready('[data-testid="tryit-mock"]');
    expect(q('cx-fs2')).not.toBeNull(); // still in the v2 layout
    expect(q('cx-fs2').dataset.part).toBe('practise');
    expect(q('cx-v2-back').textContent).toBe('Back: Understand');
    expect(q('cx-v2-next-lesson').textContent).toBe('Next lesson: 3.4'); // the last step: on to the next lesson
    expect(q('cx-fs2-stepof')).toBeNull();
    // arrows do nothing outside Step through, and are ignored in the editor
    await key('ArrowLeft');
    await key('ArrowRight', q('try-text'));
    expect(q('cx-fs2').dataset.part).toBe('practise');
    await click('cx-v2-back');
    expect(q('cx-fs2').dataset.part).toBe('understand');
    // the switch works too
    await click('cx-seg-practise');
    expect(q('cx-fs2').dataset.part).toBe('practise');
  });

  it('arrow keys move the steps in Step through only, never while typing in an editor', async () => {
    await showFull('/me/courses/sql/sql-3-3');
    await key('ArrowRight');
    expect(q('cx-fs2-stepof').textContent).toBe('Step 2 of 6');
    const ed = document.createElement('div');
    ed.innerHTML = '<div class="monaco-editor"><textarea data-k="m"></textarea></div><div contenteditable="true" data-k="c">x</div><input data-k="i" />';
    q('cx-fs2-text').appendChild(ed);
    for (const el of ed.querySelectorAll('[data-k]')) await key('ArrowRight', el);
    expect(q('cx-fs2-stepof').textContent).toBe('Step 2 of 6');
    await key('ArrowLeft');
    expect(q('cx-fs2-stepof').textContent).toBe('Step 1 of 6');
  });

  it('Practise: Back: Understand and Next lesson: 3.4, which opens inside full screen in the v2 layout', async () => {
    marks('sql-3-3', { watched: true, tried: true });
    await showFull('/me/courses/sql/sql-3-3');
    await ready('[data-testid="practise-mock"]');
    expect(q('cx-fs2').dataset.part).toBe('practise');
    expect(q('cx-v2-back').textContent).toBe('Back: Understand');
    const nextLink = q('cx-v2-next-lesson');
    expect(nextLink.textContent).toBe('Next lesson: 3.4');
    expect(nextLink.getAttribute('href')).toBe('/me/courses/sql/sql-3-4');
    const wrapper = q('cx-fs-host');
    await act(async () => { nextLink.click(); });
    expect(loc).toBe('/me/courses/sql/sql-3-4');
    await ready('[data-testid="cx-fs2"] [data-testid="cx-label"]');
    expect(q('cx-fs-host')).toBe(wrapper); // the same element stayed full screen
    expect(document.fullscreenElement).toBe(wrapper);
    expect(q('cx-fs2-crumbs').textContent).toContain('3.4');
    expect(q('cx-fs2').dataset.part).toBe('understand');
    expect(q('cx-full').textContent).toBe('Exit full screen');
  });

  it('3.6 leads to 4.1 across the chapter, still in full screen in the same layout', async () => {
    marks('sql-3-6', { watched: true, tried: true });
    await showFull('/me/courses/sql/sql-3-6');
    await ready('[data-testid="practise-mock"]');
    expect(q('cx-v2-next-lesson').textContent).toBe('Next lesson: 4.1');
    const wrapper = q('cx-fs-host');
    await act(async () => { q('cx-v2-next-lesson').click(); });
    expect(loc).toBe('/me/courses/sql/sql-4-1');
    await ready('[data-testid="cx-fs2"] [data-testid="cx-label"]');
    expect(q('cx-fs-host')).toBe(wrapper);
    expect(document.fullscreenElement).toBe(wrapper);
    expect(q('cx-fs2-crumbs').textContent).toContain('4.1');
    expect(q('cx-fs2').dataset.part).toBe('understand');
  });

  it("the course's last lesson offers Back to course instead of a next lesson", async () => {
    marks('sql-10-5', { watched: true, tried: true });
    await showFull('/me/courses/sql/sql-10-5');
    await ready('[data-testid="practise-mock"]');
    const back = q('cx-v2-next-lesson');
    expect(back.textContent).toBe('Back to course');
    expect(back.getAttribute('href')).toBe('/me/courses/sql');
  });
});

describe('the scale correction (sceneScale.js)', () => {
  it('is 1 outside full screen and the transform scale inside it', async () => {
    const { scaleOf } = await import('./sceneScale');
    const el = document.createElement('div');
    document.body.appendChild(el);
    const ow = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'offsetWidth');
    Object.defineProperty(HTMLElement.prototype, 'offsetWidth', { configurable: true, get() { return 200; } });
    vi.spyOn(el, 'getBoundingClientRect').mockReturnValue({ width: 100, height: 50, left: 0, top: 0, right: 100, bottom: 50 });
    try {
      expect(scaleOf(el)).toBe(1); // not inside a scaled scene
      expect(scaleOf(null)).toBe(1);
      const wrap = document.createElement('div');
      wrap.dataset.fs2Scale = '0.5';
      document.body.appendChild(wrap);
      wrap.appendChild(el);
      expect(scaleOf(el)).toBe(0.5);
      wrap.remove();
    } finally {
      if (ow) Object.defineProperty(HTMLElement.prototype, 'offsetWidth', ow); else delete HTMLElement.prototype.offsetWidth;
    }
  });
});
