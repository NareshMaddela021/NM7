// PR F item 12: the fitted practice problem page's rules and numbers (lib/practiceFit), checked for a 1366 x 650
// window (the browser test is frontend/e2e/practice-fit.spec.mjs), and the CSS that follows them.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { CODE_SPLIT, FIT, clampCodeSplit, codeRows, fitHeights, isProblemPage, percentY, shownFolded } from './practiceFit';

const css = readFileSync(`${process.cwd()}/src/styles/practice.css`, 'utf8'); // vitest runs in frontend/

describe('which pages are problem pages', () => {
  it('coding, Programming basics and SQL problems; not lists or checkpoints', () => {
    for (const p of ['/me/practice/coding/arrays-m1', '/me/practice/basics/basics-e1', '/me/practice/sql/sql-select-e1', '/me/practice/coding/arrays-m1/']) expect(isProblemPage(p)).toBe(true);
    for (const p of ['/me/practice', '/me/practice/coding', '/me/practice/sql', '/me/practice/basics/checkpoint/loops', '/me/practice/coding/a/b', '/me/resumes', '', null]) expect(isProblemPage(p)).toBe(false);
  });
});

describe('the side menu fold', () => {
  it('a problem page folds unless its menu button was used; other pages follow the saved choice', () => {
    expect(shownFolded(false, true, null)).toBe(true);
    expect(shownFolded(true, true, null)).toBe(true);
    expect(shownFolded(false, true, false)).toBe(false);
    expect(shownFolded(true, true, false)).toBe(false);
    expect(shownFolded(false, false, true)).toBe(false); // a problem page's choice never reaches other pages
    expect(shownFolded(true, false, null)).toBe(true);
  });
});

describe('the code / Testcase split', () => {
  it('is kept between its limits and turns into grid rows', () => {
    expect(clampCodeSplit(undefined)).toBe(CODE_SPLIT.def);
    expect(clampCodeSplit('x')).toBe(CODE_SPLIT.def);
    expect(clampCodeSplit(null)).toBe(CODE_SPLIT.def);
    expect(clampCodeSplit(5)).toBe(CODE_SPLIT.min);
    expect(clampCodeSplit(99)).toBe(CODE_SPLIT.max);
    expect(codeRows(70)).toBe('minmax(0, 70fr) 10px minmax(0, 30fr)');
    expect(percentY({ clientY: 150 }, { top: 100, height: 200 })).toBe(25);
  });
});

describe('a 1366 x 650 window', () => {
  const h = fitHeights(650);
  it('keeps Debug / Run / Submit inside the window', () => {
    expect(h.actionsBottom).toBeLessThanOrEqual(650);
  });
  it('gives the editor most of the column: well over the old 200px and more than the Testcase panel', () => {
    expect(h.editor).toBeGreaterThanOrEqual(220);
    expect(h.editor).toBeGreaterThan(h.tests);
    expect(h.tests).toBeGreaterThanOrEqual(120);
  });
  it('still fits at the smallest split and gives more at the 1536 x 674 window from the report', () => {
    expect(fitHeights(650, 0).editor).toBeGreaterThan(80);
    expect(fitHeights(674).editor).toBeGreaterThan(h.editor);
  });
});

describe('the CSS follows the same numbers', () => {
  it('the page is the window less the top bar and padding, the grid fills it, the toolbar never wraps', () => {
    expect(css).toContain(`.stack.pp-fit { height: calc(100dvh - var(--app-top, ${FIT.top}px) - ${2 * FIT.pad}px)`);
    expect(css).toContain(`padding-top: ${FIT.pad}px; padding-bottom: ${FIT.pad}px;`);
    expect(css).toMatch(/\.pp-fit \.pp-grid, \.pp-fit \.pp-full \.pp-grid \{ flex: 1 1 auto; height: auto; min-height: 0; \}/);
    expect(css).toMatch(/\.pp-bar \{ display: flex; flex-wrap: nowrap;/);
    expect(css).toMatch(/\.pp-fit \.pp-actions \{ flex-wrap: nowrap; \}/);
  });
});
