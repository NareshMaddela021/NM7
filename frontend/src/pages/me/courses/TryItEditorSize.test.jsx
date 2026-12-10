// @vitest-environment happy-dom
// nm7 Courses, Try it's code editor must be visible and tall (#544, kept with the shared practice editor). The editor
// box rules must reach every lesson page by the lesson's own CSS imports, never by luck of which chunk the editor lands
// in (the bug: the box was 5 px tall on every live lesson, so the starter query was hidden). The test follows
// LessonPage.jsx's static imports, loads exactly the CSS they import (the shared practice editor brings practice.css),
// renders the SQL and DSA Try it with the real editor (Monaco itself never loads here) and checks the editor box's
// computed styles: either it fills a sized frame (a plain .cx-editor) or it grows in the practice editor's column.
import { readFileSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../lib/lessons/strings';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../playground/monaco', () => ({ default: new Promise(() => {}) })); // Monaco never arrives: the box stays
vi.mock('../../../lib/coding/run', async (orig) => ({ ...(await orig()), warmUp: () => {} }));
const { default: TryIt } = await import('./TryIt');
const { default: CodeTryIt } = await import('./CodeTryIt');
const { default: sqlLesson } = await import('../../../content/courses/sql/lessons/sql-1-1.json');
const { default: dsaLesson } = await import('../../../content/courses/dsa/lessons/dsa-1-1.json');

const here = dirname(fileURLToPath(import.meta.url));
const SPEC = /(?:^|[\s;])import\s+(?:[^'"]*?\sfrom\s+)?['"](\.[^'"]+)['"]/gm;
/** Every CSS file reachable from `entry` through static relative imports (lazy import() calls are not followed). */
export function cssOf(entry) {
  const seen = new Set();
  const css = new Set();
  const walk = (file) => {
    if (seen.has(file)) return;
    seen.add(file);
    const src = readFileSync(file, 'utf8');
    for (const m of src.matchAll(SPEC)) {
      const base = resolve(dirname(file), m[1]);
      if (base.endsWith('.css')) { css.add(base); continue; }
      if (base.endsWith('.json')) continue;
      const hit = [base, `${base}.js`, `${base}.jsx`, `${base}/index.js`, `${base}/index.jsx`].find((f) => existsSync(f) && /\.jsx?$/.test(f));
      if (hit) walk(hit);
    }
  };
  walk(entry);
  return [...css];
}

const t = ct('en');
let host; let root; let style;
beforeAll(() => {
  style = document.createElement('style');
  style.textContent = cssOf(resolve(here, 'LessonPage.jsx')).map((f) => readFileSync(f, 'utf8')).join('\n');
  document.head.appendChild(style);
});
afterAll(() => style.remove());
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const px = (v) => Number.parseFloat(v) || 0;
/** The editor box is visible and over 150 px: either it fills a sized frame (absolutely placed, inset 0, in a frame
 *  over 150 px) or it grows in the practice editor's column with a min-height over 150 px. */
function expectTallEditor() {
  const frame = host.querySelector('[data-testid="pp-editor-box"]');
  expect(frame).not.toBeNull();
  const editor = frame.querySelector('.pg-editor');
  const box = frame.querySelector('.pg-editor-box');
  expect(editor).not.toBeNull();
  expect(box).not.toBeNull();
  const b = getComputedStyle(box);
  if (b.position === 'absolute') {
    expect(Math.max(px(getComputedStyle(frame).height), px(getComputedStyle(frame).minHeight))).toBeGreaterThan(150);
    const sides = ['top', 'right', 'bottom', 'left'].map((k) => b[k] || b.inset);
    expect(sides.every((v) => /^0(px)?$/.test(String(v).trim()))).toBe(true);
  } else {
    expect(getComputedStyle(editor).display).toBe('flex');
    expect(px(b.minHeight)).toBeGreaterThan(150);
    expect(px(getComputedStyle(editor).minHeight)).toBeGreaterThan(150);
    expect(px(getComputedStyle(frame).minHeight)).toBeGreaterThan(150);
  }
}

describe('Try it editor size', () => {
  it('the lesson page itself imports the editor box rules (never only by luck of chunks)', () => {
    const files = cssOf(resolve(here, 'LessonPage.jsx'));
    expect(files.some((f) => f.endsWith('courses.css'))).toBe(true);
    expect(files.some((f) => f.endsWith('playground.css'))).toBe(false); // so the rules must come from the lesson's own CSS
    expect(files.some((f) => f.endsWith('practice.css'))).toBe(true); // the shared practice editor brings its own
    const all = files.map((f) => readFileSync(f, 'utf8')).join('\n');
    expect(all).toMatch(/\.pp-editor \.pg-editor-box\s*\{[^}]*min-height:\s*2\d\dpx/);
    expect(all).toMatch(/\.pg-editor-box\s*\{[^}]*position:\s*absolute[^}]*inset:\s*0/); // a plain .cx-editor frame (#544)
  });
  it('SQL Try it: the editor is visible and over 150 px tall', async () => {
    await act(async () => { root.render(<TryIt lesson={sqlLesson} t={t} onSolved={() => {}} solved={false} />); });
    expectTallEditor();
  });
  it('DSA Try it: the editor is visible and over 150 px tall', async () => {
    await act(async () => { root.render(<CodeTryIt lesson={dsaLesson} t={t} onSolved={() => {}} solved={false} />); });
    expectTallEditor();
  });
});
