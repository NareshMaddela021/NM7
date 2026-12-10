// Drive prep sprints on a laptop (1366 x 768): no sideways page scroll, the sprint list and the student list fit
// their card. Read from the stylesheets the page uses, like collegeReadinessLayout.test.js: the app's wide frame
// padding, the organization side menu and gap, the card padding, then the sprint rules themselves.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const read = (p) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8');
const css = read('../../styles/college-sprints.css');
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
const side = Number(org.match(/@media \(min-width: (\d+)px\) \{ \.og-shell \{ grid-template-columns: (\d+)px minmax\(0, 1fr\); \} \}/)[2]);
const gap = px(rule(org, '.og-shell'), /gap: (\d+)px/);
const cardPad = px(rule(kit, '.mcard'), /padding: \d+px (\d+)px/);
const card = LAPTOP - SCROLLBAR - 2 * frame - side - gap - 2 * cardPad;
const pct = (sel) => px(rule(css, sel), /width: (\d+)%/) / 100;

describe('drive prep sprints on a 1366 x 768 laptop', () => {
  it('the section can shrink with the main column', () => {
    expect(card).toBeGreaterThan(950);
    expect(rule(css, '.sp')).toContain('min-width: 0');
    expect(rule(css, '.sp-wrap')).toContain('max-width: 100%');
    expect(rule(css, '.sp-wrap')).not.toContain('overflow-x');
  });

  it('both tables fit: fixed layout, full width, no minimum width on a laptop, long words wrap', () => {
    const table = rule(css, '.sp-table');
    expect(table).toContain('table-layout: fixed');
    expect(table).toContain('width: 100%');
    expect(table).not.toContain('min-width');
    for (const sel of ['.sp-table thead th', '.sp-table td, .sp-table tbody th', '.sp-pick']) expect(rule(css, sel)).toContain('overflow-wrap: anywhere');
    const narrow = medias.filter((m) => m.body.includes('.sp-table') && /min-width: \d+px/.test(m.body));
    expect(narrow.length).toBe(1);
    expect(Number(narrow[0].query.match(/max-width: (\d+)px/)[1])).toBeLessThan(LAPTOP);
    expect(narrow[0].body).toContain('.sp-wrap { overflow-x: auto; }');
    // the sprint list: company 30%, progress 22%, next milestone 24%, the other two share the rest
    const listRest = (card * (1 - pct('.sp-col-co') - pct('.sp-col-prog') - pct('.sp-col-next'))) / 2;
    expect(card * pct('.sp-col-co')).toBeGreaterThanOrEqual(260); // company, drive date, groups and the drive link
    expect(card * pct('.sp-col-prog')).toBeGreaterThanOrEqual(200); // the bar and "100%"
    expect(listRest).toBeGreaterThanOrEqual(110); // "Assigned", "Behind"
    // the student list: 7 columns
    const studentRest = (card * (1 - pct('.sp-col-name') - pct('.sp-col-prog') - pct('.sp-col-status'))) / 4;
    expect(card * pct('.sp-col-name')).toBeGreaterThanOrEqual(180);
    expect(card * pct('.sp-col-status')).toBeGreaterThanOrEqual(160); // "Behind" tag and "3 past tasks not done"
    expect(studentRest).toBeGreaterThanOrEqual(90); // roll no., department, group, tasks done
  });

  it('the four numbers, the steps and the form fit in one row', () => {
    for (const sel of ['.sp-nums', '.sp-steps']) {
      const r = rule(css, sel);
      const min = px(r, /minmax\((\d+)px, 1fr\)/);
      const g = px(r, /gap: (\d+)px/);
      expect(4 * min + 3 * g).toBeLessThanOrEqual(card);
    }
    const form = rule(css, '.sp-form');
    expect(4 * px(form, /minmax\((\d+)px, 1fr\)/) + 3 * px(form, /gap: (\d+)px/) + 2 * px(form, /padding: (\d+)px/)).toBeLessThanOrEqual(card);
    expect(form).toContain('min-width: 0');
  });
});
