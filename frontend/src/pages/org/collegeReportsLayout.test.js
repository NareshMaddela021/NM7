// Reports and exports on a laptop (1366 x 768): no sideways page scroll, the numbers and the Monday email sit side by
// side and both number tables fit their box. Read from the stylesheets the page uses, like collegeSprintsLayout.test.js:
// the app's wide frame padding, the organization side menu and gap, the card padding, then the reports rules.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const read = (p) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8');
const css = read('../../styles/college-reports.css');
const base = read('../../styles/base.css');
const org = read('../../styles/org.css');
const kit = read('../../styles/me-kit.css');
const rule = (src, sel) => { const i = src.indexOf(`${sel} {`); return i < 0 ? '' : src.slice(i, src.indexOf('}', i)); };
const px = (s, re) => Number((s.match(re) || [])[1]);

const LAPTOP = 1366;
const SCROLLBAR = 17;
const frame = px(rule(base, '.app-wide'), /padding-inline: (\d+)px/);
const side = Number(org.match(/@media \(min-width: (\d+)px\) \{ \.og-shell \{ grid-template-columns: (\d+)px minmax\(0, 1fr\); \} \}/)[2]);
const gap = px(rule(org, '.og-shell'), /gap: (\d+)px/);
const cardPad = px(rule(kit, '.mcard'), /padding: \d+px (\d+)px/);
const card = LAPTOP - SCROLLBAR - 2 * frame - side - gap - 2 * cardPad;

describe('reports and exports on a 1366 x 768 laptop', () => {
  it('the card can shrink with the main column and never scrolls sideways', () => {
    expect(card).toBeGreaterThan(950);
    expect(rule(css, '.rp')).toContain('min-width: 0');
    expect(rule(css, '.rp-box')).toContain('max-width: 100%');
    expect(css).not.toContain('overflow-x');
  });

  it('the numbers and the Monday email side by side; both number tables fit next to each other', () => {
    const two = rule(css, '.rp-two');
    const emailW = px(two, /minmax\(0, (\d+)px\)/);
    const left = card - emailW - px(two, /gap: (\d+)px/);
    expect(emailW).toBeGreaterThanOrEqual(280);
    const box = left - 2 * px(rule(css, '.rp-box'), /padding: \d+px (\d+)px/) - 2;
    const tables = rule(css, '.rp-tables');
    expect(2 * px(tables, /minmax\((\d+)px, 1fr\)/) + px(tables, /gap: (\d+)px/)).toBeLessThanOrEqual(box);
    const table = rule(css, '.rp-table');
    expect(table).toContain('table-layout: fixed');
    expect(table).toContain('width: 100%');
    expect(table).not.toContain('min-width');
    expect(rule(css, '.rp-table th, .rp-table td')).toContain('overflow-wrap: anywhere');
    // the measure column (the longest label: "Practice activities, this academic year") and the value
    expect((box - px(tables, /gap: (\d+)px/)) / 2 * (px(rule(css, '.rp-col-m'), /width: (\d+)%/) / 100)).toBeGreaterThanOrEqual(200);
  });

  it('stacks only below a laptop', () => {
    const m = css.match(/@media \(max-width: (\d+)px\) \{\s*\.rp-two \{ grid-template-columns: minmax\(0, 1fr\); \}/);
    expect(m).not.toBeNull();
    expect(Number(m[1])).toBeLessThan(LAPTOP);
  });
});
