// College Dashboard at-risk list on a laptop (1366 x 768): no sideways page scroll and the nine-column table fits its
// card. Read from the stylesheets the page uses, like collegeReadinessLayout.test.js: the app's wide frame padding,
// the organization side menu and gap, the card padding, then the at-risk rules themselves.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const read = (p) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8');
const css = read('../../styles/college-atrisk.css');
const base = read('../../styles/base.css');
const org = read('../../styles/org.css');
const kit = read('../../styles/me-kit.css');
const rule = (src, sel) => { const i = src.indexOf(`${sel} {`); return i < 0 ? '' : src.slice(i, src.indexOf('}', i)); };
const px = (s, re) => Number((s.match(re) || [])[1]);
const medias = [...css.matchAll(/@media \(([^)]+)\) \{/g)].map((m) => {
  let depth = 1; let i = m.index + m[0].length;
  for (; depth && i < css.length; i += 1) depth += css[i] === '{' ? 1 : css[i] === '}' ? -1 : 0;
  return { query: m[1], body: css.slice(m.index + m[0].length, i - 1) };
});

const LAPTOP = 1366;
const SCROLLBAR = 17;
const frame = px(rule(base, '.app-wide'), /padding-inline: (\d+)px/);
const shellMatch = org.match(/@media \(min-width: (\d+)px\) \{ \.og-shell \{ grid-template-columns: (\d+)px minmax\(0, 1fr\); \} \}/);
const side = Number(shellMatch[2]);
const gap = px(rule(org, '.og-shell'), /gap: (\d+)px/);
const cardPad = px(rule(kit, '.mcard'), /padding: \d+px (\d+)px/);
const card = LAPTOP - SCROLLBAR - 2 * frame - side - gap - 2 * cardPad;
const COLS = { name: 'ar-c-name', dept: 'ar-c-dept', id: 'ar-c-id', score: 'ar-c-score', num: 'ar-c-num', last: 'ar-c-last', why: 'ar-c-why', act: 'ar-c-act' };
const share = (k) => px(rule(css, `.${COLS[k]}`), /width: (\d+)%/) / 100;

describe('at-risk list on a 1366 x 768 laptop', () => {
  it('reads the page frame from the stylesheets', () => {
    expect(card).toBeGreaterThan(950);
    expect(rule(css, '.ar')).toContain('min-width: 0');
    expect(rule(css, '.ar-wrap')).toContain('max-width: 100%');
  });

  it('the table fits its card: fixed layout, full width, column shares add up to 100%', () => {
    const table = rule(css, '.ar-table');
    expect(table).toContain('table-layout: fixed');
    expect(table).toContain('width: 100%');
    expect(table).not.toContain('min-width');
    expect(rule(css, '.ar-wrap')).not.toContain('overflow-x');
    const total = share('name') + share('dept') + share('id') + share('score') + 2 * share('num') + share('last') + share('why') + share('act');
    expect(Math.round(total * 100)).toBe(100);
    // room for what each column holds, at the laptop card width (cell padding 6 px each side)
    const room = (k) => card * share(k) - 12;
    expect(room('name')).toBeGreaterThanOrEqual(130); // a name like "Sai Krishna Reddy" in two lines at most
    expect(room('why')).toBeGreaterThanOrEqual(180); // "Inactive 12 days" and "Mock test missed" chips
    expect(room('act')).toBeGreaterThanOrEqual(120); // the "Assign plan" button
    expect(room('id')).toBeGreaterThanOrEqual(80); // an nm7 ID
    expect(room('num')).toBeGreaterThanOrEqual(50); // "12,450"
    // long words and chips wrap inside a cell instead of widening the table
    expect(rule(css, '.ar-table td, .ar-table tbody th')).toContain('overflow-wrap: anywhere');
    expect(rule(css, '.ar-chips')).toContain('flex-wrap: wrap');
    expect(rule(css, '.ar-acts .btn-sm')).toContain('max-width: 100%');
  });

  it('only phones scroll the table, inside its own box', () => {
    const narrow = medias.filter((m) => m.body.includes('.ar-table'));
    expect(narrow.length).toBe(1);
    expect(narrow[0].query).toMatch(/^max-width: (\d+)px$/);
    expect(Number(narrow[0].query.match(/(\d+)/)[1])).toBeLessThan(LAPTOP);
    expect(narrow[0].body).toContain('.ar-wrap { overflow-x: auto; }');
    // the header row (title and the two "for everyone" buttons) wraps instead of pushing the card wider
    expect(rule(css, '.ar-head')).toContain('flex-wrap: wrap');
    expect(rule(css, '.ar-bulk')).toContain('flex-wrap: wrap');
  });
});
