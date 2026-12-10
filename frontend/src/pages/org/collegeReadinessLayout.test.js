// College Dashboard readiness parts on a laptop (1366 x 768): no sideways page scroll and the department x skill grid
// fits its card. Read from the stylesheets the page uses (like pages/me/practice/phoneLayout.test.js): the app's wide
// frame padding, the organization side menu and gap, the card padding, then the readiness rules themselves.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const read = (p) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8');
const css = read('../../styles/college-readiness.css');
const base = read('../../styles/base.css');
const org = read('../../styles/org.css');
const kit = read('../../styles/me-kit.css');
const dash = read('../../styles/org-dashboard.css');
const rule = (src, sel) => { const i = src.indexOf(`${sel} {`); return i < 0 ? '' : src.slice(i, src.indexOf('}', i)); };
const px = (s, re) => Number((s.match(re) || [])[1]);
/** Media blocks of the readiness stylesheet: [{ query, body }]. */
const medias = [...css.matchAll(/@media \(([^)]+)\) \{/g)].map((m) => {
  let depth = 1; let i = m.index + m[0].length;
  for (; depth && i < css.length; i += 1) depth += css[i] === '{' ? 1 : css[i] === '}' ? -1 : 0;
  return { query: m[1], body: css.slice(m.index + m[0].length, i - 1) };
});

const LAPTOP = 1366;
const SCROLLBAR = 17; // a classic scrollbar takes this from the page width
// the content box of a readiness card on a laptop
const frame = px(rule(base, '.app-wide'), /padding-inline: (\d+)px/);
const shellMatch = org.match(/@media \(min-width: (\d+)px\) \{ \.og-shell \{ grid-template-columns: (\d+)px minmax\(0, 1fr\); \} \}/);
const side = Number(shellMatch[2]);
const gap = px(rule(org, '.og-shell'), /gap: (\d+)px/);
const cardPad = px(rule(kit, '.mcard'), /padding: \d+px (\d+)px/);
const card = LAPTOP - SCROLLBAR - 2 * frame - side - gap - 2 * cardPad;

describe('readiness parts on a 1366 x 768 laptop', () => {
  it('reads the page frame from the stylesheets', () => {
    expect(frame).toBe(24);
    expect(Number(shellMatch[1])).toBeLessThanOrEqual(LAPTOP); // the side menu layout is the one used at 1366
    expect(side).toBe(248); expect(gap).toBe(20); expect(cardPad).toBe(22);
    expect(card).toBeGreaterThan(950);
    expect(rule(org, '.og-main')).toContain('min-width: 0'); // the main column can shrink: nothing pushes the page wider
    expect(rule(dash, '.pld')).toContain('min-width: 0');
    expect(rule(css, '.cr')).toContain('min-width: 0');
  });

  it('the grid fits its card: fixed layout, full width, no minimum width on a laptop', () => {
    const table = rule(css, '.cr-table');
    expect(table).toContain('table-layout: fixed');
    expect(table).toContain('width: 100%');
    expect(table).not.toContain('min-width');
    expect(rule(css, '.cr-wrap')).toContain('max-width: 100%');
    expect(rule(css, '.cr-wrap')).not.toContain('overflow-x');
    // only phones get a minimum width (and scroll inside the grid's box, never the page)
    const narrow = medias.filter((m) => /min-width: \d+px/.test(m.body) && m.body.includes('.cr-table'));
    expect(narrow.length).toBe(1);
    expect(narrow[0].query).toMatch(/^max-width: (\d+)px$/);
    expect(Number(narrow[0].query.match(/(\d+)/)[1])).toBeLessThan(LAPTOP);
    expect(narrow[0].body).toContain('.cr-wrap { overflow-x: auto; }');
    // 8 columns (department, 5 skills, Overall, Avg points) with the 4 px cell spacing: each skill column keeps room
    // for a 3-digit score and a wrapped "Not enough data" (about 64 px at 11 px text)
    const spacing = px(table, /border-spacing: (\d+)px/);
    const dept = px(rule(css, '.cr-col-dept'), /width: (\d+)%/) / 100;
    const inner = card - spacing * 9;
    const skillCol = (inner * (1 - dept)) / 7;
    expect(skillCol).toBeGreaterThanOrEqual(90);
    expect(inner * dept).toBeGreaterThanOrEqual(150); // department names like "Computer Science"
    // long words break inside a cell instead of widening the table
    for (const sel of ['.cr-td', '.cr-dept', '.cr-table thead th']) expect(rule(css, sel)).toContain('overflow-wrap: anywhere');
  });

  it('six key numbers sit in one row and the ready bar and trend side by side', () => {
    const nums = rule(css, '.cr-nums');
    const min = px(nums, /minmax\((\d+)px, 1fr\)/);
    const g = px(nums, /gap: (\d+)px/);
    expect(6 * min + 5 * g).toBeLessThanOrEqual(card);
    const two = medias.find((m) => m.body.includes('.cr-two'));
    expect(Number(two.query.match(/min-width: (\d+)px/)[1])).toBeLessThanOrEqual(LAPTOP - SCROLLBAR);
    expect(two.body).toContain('repeat(2, minmax(0, 1fr))');
    expect(rule(css, '.cr-svg')).toContain('width: 100%');
    // the filter row wraps instead of pushing the header wider
    expect(rule(dash, '.pld-filters')).toContain('flex-wrap: wrap');
    expect(rule(dash, '.pld-filters')).toContain('min-width: 0');
  });
});
