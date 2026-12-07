// Practice on a phone: the Run / Debug / Submit bar sits above the dashboard's bottom menu (not behind it), code never
// wraps, the Question tabs scroll with a fade and a short "Submissions" name, and the level cards share one layout.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const css = readFileSync(fileURLToPath(new URL('../../../styles/practice.css', import.meta.url)), 'utf8');
const base = readFileSync(fileURLToPath(new URL('../../../styles/base.css', import.meta.url)), 'utf8');
const rule = (sel) => { const i = css.indexOf(`${sel} {`); return i < 0 ? '' : css.slice(i, css.indexOf('}', i)); };

describe('practice on a phone', () => {
  it('puts the action bar right above the bottom menu, with room for both under the content', () => {
    const menu = base.match(/\.me-tabs \{ display: flex;[^}]*\}/)[0];
    expect(menu).toMatch(/bottom: 0/); expect(menu).toMatch(/padding: 6px 4px calc\(6px \+ env\(safe-area-inset-bottom/);
    expect(base).toMatch(/\.me-tabs a, \.me-tabs button \{[^}]*min-height: 52px/); // 6 + 52 + 6 = 64px tall
    const bar = rule('body:has(.me-tabs) .pp-phone .pp-actions');
    expect(bar).toContain('bottom: calc(64px + env(safe-area-inset-bottom, 0px))');
    expect(rule('body:has(.me-tabs) .pp-phone')).toContain('padding-bottom: calc(150px + env(safe-area-inset-bottom, 0px))');
    // body:has(.me-tabs) makes this rule more specific than .pp-phone .pp-actions, so it wins wherever it sits
  });
  it('code scrolls sideways instead of wrapping', () => {
    expect(rule('.px-code')).toMatch(/white-space: pre;/);
    expect(rule('.px-code')).toMatch(/overflow-x: auto/);
  });
  it('the Question tabs fade at the right edge and say "Submissions" on a phone', () => {
    expect(css).toMatch(/\.pp-tabs-wrap::after \{[^}]*linear-gradient/);
    expect(css).toMatch(/\.pp-lt-short \{ display: inline; \}/);
  });
  it('the SQL page hides both drag handles where its panels stack (900px and under)', () => {
    const at = css.indexOf('.sq-grid.sq-split { grid-template-columns');
    expect(at).toBeGreaterThan(0);
    const media = css.slice(css.indexOf('@media (max-width: 900px)', at));
    const block = media.slice(0, media.indexOf('\n}'));
    expect(block).toContain('.sq-grid > .pp-divider, .sq-right > .pp-divider-y { display: none; }');
    expect(block).toMatch(/\.sq-grid\.sq-split \{ grid-template-columns: minmax\(0, 1fr\)/);
  });
});
