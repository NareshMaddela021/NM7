// @vitest-environment happy-dom
// nm7 Courses, the lesson page's view tools (PR L, lessonFocus.js), on a real SQL lesson (sql-1-2; every course
// shares this Step through): Focus mode hides the dashboard's top bar, side menu and
// phone tabs, the breadcrumb and the title (the real courses.css rules, applied to a fake dashboard frame), F toggles it and Esc leaves it, the choice is remembered
// per student and the page still works when storage throws; Full screen opens the full screen layout
// (LessonFullV2.jsx) on the lesson's wrapper and falls back to focus mode when the browser
// refuses or has none; Left and Right arrows move the steps; the keys are ignored while typing (fields, the Try it
// editor, the practice terminal, the live sheet); the step box marks itself while it grows (and clears after 0.35 s).
// Reduced motion is on for the page, so steps show their end state at once.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const progress = { done: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../lib/lessons/store', () => ({ useLessons: () => progress, finishLesson: vi.fn(async () => ({ points: 5 })), loadOverrides: async () => null }));
vi.mock('../../../lib/codingStore', () => ({ useCoding: () => ({ solved: [] }) }));
const auth = { user: null };
vi.mock('../../../lib/auth', () => ({ useAuth: () => auth }));
vi.mock('./TryIt', () => ({ default: () => <div data-testid="tryit-mock"><textarea data-testid="try-text" /></div> }));
vi.mock('./practise/InCoursePractise', () => ({ default: () => <div data-testid="practise-mock" /> }));
// These tests cover the page with and without extras as they were in PR L1, when only SQL 1.1 and 3.2 had them; keep
// that so here. Every SQL lesson has its extras since PR L5-SQL (checked in lib/lessons/extras and LessonSteps.test).
vi.mock('../../../lib/lessons/extras', async (real) => {
  const x = await real();
  const L1 = ['sql-1-1', 'sql-3-2'];
  return { ...x, hasExtrasFile: (c, id) => L1.includes(id) && x.hasExtrasFile(c, id), loadExtras: (c, id) => (L1.includes(id) ? x.loadExtras(c, id) : Promise.resolve(null)) };
});

const { default: LessonPage } = await import('./LessonPage');
const { BODY_CLASS, FOCUS_KEY, TYPING, focusKey, typingIn, useFitHeight } = await import('./lessonFocus');
const css = readFileSync(join(__dirname, '../../../styles/courses.css'), 'utf8');

let host; let root; let frame;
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
const show = async (path = '/me/courses/sql/sql-1-2', sel = '[data-testid="cx-label"]') => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/me/courses/:course/:lesson" element={<LessonPage />} /></Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const nowStep = () => document.querySelector('.cx-chip[aria-current="step"]')?.dataset.testid;
// shown by the real rules: read on a fresh copy in the same place (happy-dom keeps an element's computed style until
// the element itself changes, not when <body> gets a class)
const shown = (el) => {
  const copy = el.cloneNode(false);
  el.parentNode.insertBefore(copy, el);
  const d = getComputedStyle(copy).display;
  copy.remove();
  return d !== 'none';
};

beforeEach(() => {
  progress.done = {};
  auth.user = null;
  try { localStorage.clear(); } catch { /* none */ }
  window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
  // a fake dashboard frame around the lesson (MeLayout: the top bar, the side menu, the phone tabs) with the real rules
  frame = document.createElement('div');
  frame.innerHTML = `<style>${css}</style><header class="site-header" data-testid="top-bar">top</header>
    <div class="app-shell"><nav class="app-side" data-testid="side-menu">menu</nav><main class="app-main" id="lesson-host"></main></div>
    <nav class="me-tabs" data-testid="tabs">tabs</nav>`;
  document.body.appendChild(frame);
  host = frame.querySelector('#lesson-host');
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  frame.remove();
  vi.restoreAllMocks();
});

describe('Focus mode', () => {
  it('the toolbar button hides the top bar, the side menu, the tabs, the breadcrumb and the title; Exit focus brings them back', async () => {
    await show();
    const nav = ['top-bar', 'side-menu', 'cx-crumbs'].map(q).concat(document.querySelector('.cx-h1'));
    nav.forEach((el) => expect(shown(el)).toBe(true));
    const btn = q('cx-focus');
    expect(btn.textContent).toBe('Focus mode');
    expect(btn.getAttribute('aria-pressed')).toBe('false');
    expect(btn.closest('.cx-head-meta').contains(q('cx-head-chips'))).toBe(true); // the lesson toolbar, by the chips
    await click('cx-focus');
    expect(document.body.classList.contains(BODY_CLASS)).toBe(true);
    expect(document.querySelector('.cx-page').dataset.focus).toBe('on');
    nav.concat(q('tabs')).forEach((el) => expect(shown(el)).toBe(false));
    expect(shown(q('cx-step-body'))).toBe(true); // the lesson itself stays
    expect(q('cx-focus').textContent).toBe('Exit focus');
    expect(q('cx-focus').getAttribute('aria-pressed')).toBe('true');
    await click('cx-focus');
    expect(document.body.classList.contains(BODY_CLASS)).toBe(false);
    expect(document.querySelector('.cx-page').hasAttribute('data-focus')).toBe(false);
    nav.forEach((el) => expect(shown(el)).toBe(true));
  });

  it('F toggles it and Esc leaves it', async () => {
    await show();
    await key('f');
    expect(document.body.classList.contains(BODY_CLASS)).toBe(true);
    await key('F');
    expect(document.body.classList.contains(BODY_CLASS)).toBe(false);
    await key('f');
    await key('Escape');
    expect(document.body.classList.contains(BODY_CLASS)).toBe(false);
    expect(q('cx-focus').textContent).toBe('Focus mode');
    await key('Escape'); // Esc without focus mode changes nothing
    expect(document.body.classList.contains(BODY_CLASS)).toBe(false);
    await act(async () => { document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'f', ctrlKey: true, bubbles: true })); }); // Ctrl+F stays the browser's find
    expect(document.body.classList.contains(BODY_CLASS)).toBe(false);
  });

  it('closes the Lesson info column for the full width (without changing its remembered choice); its button opens it again', async () => {
    window.matchMedia = (m) => ({ matches: m.includes('reduce') || m.includes('1200'), media: m, addEventListener() {}, removeEventListener() {} });
    await show();
    expect(q('cx-info').dataset.open).toBe('true');
    await click('cx-focus');
    expect(q('cx-info').dataset.open).toBe('false');
    expect(localStorage.getItem('nm7-lesson-info')).toBeNull();
    await click('cx-info-open');
    expect(q('cx-info').dataset.open).toBe('true');
  });

  it('is remembered per student: the key carries the account id', async () => {
    auth.user = { id: 'u-42' };
    await show();
    await click('cx-focus');
    expect(localStorage.getItem(`${FOCUS_KEY}:u-42`)).toBe('1');
    expect(focusKey('u-42')).toBe('nm7-lesson-focus:u-42');
    act(() => root.unmount());
    root = createRoot(host);
    await show();
    expect(document.querySelector('.cx-page').dataset.focus).toBe('on');
    auth.user = { id: 'u-7' }; // someone else on this browser starts without it
    act(() => root.unmount());
    root = createRoot(host);
    await show();
    expect(document.querySelector('.cx-page').hasAttribute('data-focus')).toBe(false);
  });

  it('works when storage throws (a private window): nothing is remembered, nothing breaks', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    await show();
    expect(document.querySelector('.cx-page').hasAttribute('data-focus')).toBe(false);
    await click('cx-focus');
    expect(document.querySelector('.cx-page').dataset.focus).toBe('on');
    await key('Escape');
    expect(document.querySelector('.cx-page').hasAttribute('data-focus')).toBe(false);
  });
});

describe('Full screen', () => {
  it('asks for full screen on the lesson; the label follows the browser; leaving (Esc) brings it back', async () => {
    let fs = null;
    Object.defineProperty(document, 'fullscreenElement', { configurable: true, get: () => fs });
    const ask = vi.fn(function ask() { fs = this; document.dispatchEvent(new Event('fullscreenchange')); return Promise.resolve(); });
    Element.prototype.requestFullscreen = ask;
    try {
      await show();
      expect(q('cx-full').textContent).toBe('Full screen');
      await click('cx-full');
      expect(ask).toHaveBeenCalledTimes(1);
      expect(ask.mock.instances[0]).toBe(q('cx-fs-host'));
      await ready('[data-testid="cx-fs2"]');
      expect(q('cx-full').textContent).toBe('Exit full screen');
      expect(document.querySelector('.cx-page')).toBeNull(); // the full screen layout instead of the page
      fs = null; // the browser's Esc
      await act(async () => { document.dispatchEvent(new Event('fullscreenchange')); });
      await ready('.cx-page');
      expect(q('cx-full').textContent).toBe('Full screen');
      expect(q('cx-fs2')).toBeNull();
      expect(document.querySelector('.cx-page').hasAttribute('data-focus')).toBe(false);
    } finally {
      delete Element.prototype.requestFullscreen;
      delete document.fullscreenElement;
    }
  });

  it('falls back to focus mode when the browser refuses', async () => {
    Element.prototype.requestFullscreen = vi.fn(() => Promise.reject(new Error('not allowed')));
    try {
      await show();
      await click('cx-full');
      await act(async () => { await Promise.resolve(); });
      expect(document.body.classList.contains(BODY_CLASS)).toBe(true);
      await ready('[data-testid="cx-fs2"]'); // the full screen layout, in focus mode
      expect(q('cx-focus').textContent).toBe('Exit focus');
      expect(q('cx-full').textContent).toBe('Exit full screen');
    } finally {
      delete Element.prototype.requestFullscreen;
    }
  });

  it('falls back to focus mode when the browser has no full screen', async () => {
    await show();
    expect(Element.prototype.requestFullscreen).toBeUndefined();
    await click('cx-full');
    expect(document.body.classList.contains(BODY_CLASS)).toBe(true);
    await ready('[data-testid="cx-fs2"]');
  });
});

describe('Keys', () => {
  it('Left and Right arrows move the steps (only reached ones)', async () => {
    await show();
    expect(nowStep()).toBe('cx-chip-1');
    await key('ArrowLeft'); // nothing before the first step
    expect(nowStep()).toBe('cx-chip-1');
    await key('ArrowRight');
    expect(nowStep()).toBe('cx-chip-2');
    await key('ArrowRight');
    expect(nowStep()).toBe('cx-chip-3');
    await key('ArrowLeft');
    expect(nowStep()).toBe('cx-chip-2');
  });

  it('are ignored while typing: fields, the Try it editor, the practice terminal, the live sheet, contenteditable', async () => {
    await show();
    const places = document.createElement('div');
    places.innerHTML = `<input data-k="input" /><textarea data-k="textarea"></textarea><select data-k="select"><option>a</option></select>
      <div contenteditable="true" data-k="editable">x</div>
      <div class="monaco-editor"><div tabindex="0" data-k="monaco">code</div></div>
      <div class="cm-editor"><div class="cm-content" data-k="codemirror">code</div></div>
      <div class="cx-try-editor"><button type="button" data-k="editor-tools">Format</button></div>
      <div class="gx-term"><span data-k="terminal">$</span></div>
      <div class="xl-live"><button type="button" data-k="sheet">B2</button></div>
      <div role="separator" tabindex="0" data-k="handle"></div>`;
    document.querySelector('.cx-main').appendChild(places);
    for (const el of places.querySelectorAll('[data-k]')) {
      expect(typingIn(el)).toBe(true);
      await key('ArrowRight', el);
      await key('f', el);
      expect(nowStep()).toBe('cx-chip-1');
      expect(document.body.classList.contains(BODY_CLASS)).toBe(false);
    }
    await key('f');
    await key('Escape', places.querySelector('[data-k="monaco"]')); // Esc in the editor is the editor's
    expect(document.body.classList.contains(BODY_CLASS)).toBe(true);
    expect(typingIn(q('cx-next'))).toBe(false); // a plain button is not a typing place
    expect(TYPING).toContain('.monaco-editor');
  });

  it('the arrows do nothing outside Step through', async () => {
    localStorage.setItem('nm7-lesson-steps-v1', JSON.stringify({ 'sql-1-2': { watched: true } })); // it opens on Practise (Try it)
    await show('/me/courses/sql/sql-1-2', '[data-testid="tryit-mock"]');
    await key('ArrowRight');
    await key('ArrowRight');
    await key('f', q('try-text')); // typing in Try it
    expect(document.body.classList.contains(BODY_CLASS)).toBe(false);
    await click('cx-part-understand');
    expect(nowStep()).toBe('cx-chip-1');
  });
});

describe('Fit to step: the box marks itself while it grows', () => {
  function Box({ step }) {
    const inner = useRef(null);
    const fit = useFitHeight(inner, step);
    return <div data-testid="fit" style={fit.h ? { height: fit.h } : undefined} data-moving={fit.moving || undefined}><div ref={inner} data-testid="in" /></div>;
  }
  it('grows with data-moving for 0.35 s (no movement mark with reduced motion), shrinks without clipping', async () => {
    window.matchMedia = (m) => ({ matches: false, media: m, addEventListener() {}, removeEventListener() {} });
    const RO = globalThis.ResizeObserver;
    const rect = Element.prototype.getBoundingClientRect;
    let h = 120;
    const seen = [];
    globalThis.ResizeObserver = class { constructor(cb) { this.cb = cb; seen.push(this); } observe() { this.cb([]); } disconnect() {} };
    Element.prototype.getBoundingClientRect = function box() { const y = this.dataset?.testid === 'in' ? h : 0; return { width: 300, height: y, top: 0, left: 0, right: 300, bottom: y, x: 0, y: 0 }; };
    vi.useFakeTimers();
    try {
      await act(async () => { root.render(<Box step={0} />); });
      expect(q('fit').style.height).toBe('120px');
      expect(q('fit').hasAttribute('data-moving')).toBe(false);
      h = 300;
      await act(async () => { root.render(<Box step={1} />); }); // the next step is taller
      expect(q('fit').style.height).toBe('300px');
      expect(q('fit').hasAttribute('data-moving')).toBe(true);
      await act(async () => { vi.advanceTimersByTime(400); });
      expect(q('fit').hasAttribute('data-moving')).toBe(false);
      h = 90;
      await act(async () => { seen.forEach((o) => o.cb([])); });
      expect(q('fit').style.height).toBe('90px');
      expect(q('fit').hasAttribute('data-moving')).toBe(false);
      window.matchMedia = (m) => ({ matches: m.includes('reduce'), media: m, addEventListener() {}, removeEventListener() {} });
      h = 200;
      await act(async () => { root.render(<Box step={2} />); });
      expect(q('fit').style.height).toBe('200px');
      expect(q('fit').hasAttribute('data-moving')).toBe(false); // reduced motion: no movement
    } finally {
      vi.useRealTimers();
      globalThis.ResizeObserver = RO;
      Element.prototype.getBoundingClientRect = rect;
    }
  });

  it('without ResizeObserver no height is set (the box takes its content height)', async () => {
    const RO = globalThis.ResizeObserver;
    delete globalThis.ResizeObserver;
    try {
      await act(async () => { root.render(<Box step={0} />); });
      expect(q('fit').style.height).toBe('');
    } finally {
      globalThis.ResizeObserver = RO;
    }
  });
});
