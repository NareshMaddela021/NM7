// Practice on a phone: the Run / Debug / Submit bar sits above the dashboard's bottom menu (not behind it), code never
// wraps, the Question tabs scroll with a fade and a short "Submissions" name, and the level cards share one layout.
// Mock tests: the focused test screen (its own layout route, no dashboard menu), fixed to the window with a side panel
// at 1024px and up, stacked with a scrolling page below it (360px phones included).
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const css = readFileSync(fileURLToPath(new URL('../../../styles/practice.css', import.meta.url)), 'utf8');
const base = readFileSync(fileURLToPath(new URL('../../../styles/base.css', import.meta.url)), 'utf8');
const app = readFileSync(fileURLToPath(new URL('../../../App.jsx', import.meta.url)), 'utf8');
/** The body of the first `@media (<query>) {` block after `from` (to its closing brace at the line start). */
const mediaBlock = (query, from = 0) => { const m = css.slice(css.indexOf(`@media (${query}) {`, from)); return m.slice(0, m.indexOf('\n}')); };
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
  it('the SQL page is the coding page\'s fixed height on a wide screen and stacks with a scrolling page at 900px and under', () => {
    // the coding page: .pp-grid fills the window under the header, panels clip and .pp-body scrolls inside
    expect(rule('.pp-grid')).toContain('height: calc(100vh - 150px)');
    expect(rule('.pp-pane')).toMatch(/min-height: 0;[^}]*overflow: hidden/);
    expect(rule('.pp-body')).toMatch(/overflow: auto; flex: 1; min-height: 0/);
    // SQL reuses .pp-grid (SqlProblem.jsx), so its grid rows stretch instead of growing with the question
    expect(rule('.sq-grid')).not.toContain('align-items: start');
    const wide = css.slice(css.indexOf('@media (min-width: 901px) {'));
    const wideBlock = wide.slice(0, wide.indexOf('\n}'));
    expect(wideBlock).toContain('.sq-right { min-height: 0; grid-template-rows: minmax(0, auto) auto minmax(140px, 1fr);');
    expect(wideBlock).toContain('.sq-right.sq-three { grid-template-rows: minmax(0, 1fr);');
    // stacked: the page scrolls as before (no fixed height), and the editor is its stacked height
    const at = css.indexOf('.sq-grid.sq-split { grid-template-columns');
    const media = css.slice(css.indexOf('@media (max-width: 900px)', at));
    const block = media.slice(0, media.indexOf('\n}'));
    expect(block).toContain('.sq-grid.pp-grid { height: auto; min-height: 0; }');
    expect(block).toContain('.sq-editor.sq-sized { height: auto; min-height: 260px; }');
    expect(css.indexOf('.sq-grid.pp-grid { height: auto')).toBeGreaterThan(css.indexOf('.pp-full .pp-grid {'));
  });
  it('the SQL page hides both drag handles where its panels stack (900px and under)', () => {
    const at = css.indexOf('.sq-grid.sq-split { grid-template-columns');
    expect(at).toBeGreaterThan(0);
    const media = css.slice(css.indexOf('@media (max-width: 900px)', at));
    const block = media.slice(0, media.indexOf('\n}'));
    expect(block).toContain('.sq-grid > .pp-divider, .sq-right > .pp-divider-y { display: none; }');
    expect(block).toMatch(/\.sq-grid\.sq-split \{ grid-template-columns: minmax\(0, 1fr\)/);
  });
  it('mock company tests: the coding section stacks at 900px and under, and the test bar wraps on a phone', () => {
    expect(rule('.mk-coding')).toContain('grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr)');
    const at = css.indexOf('.mk-coding {');
    const media = css.slice(css.indexOf('@media (max-width: 900px)', at));
    expect(media.slice(0, media.indexOf('\n}'))).toContain('.mk-coding { grid-template-columns: minmax(0, 1fr); }');
    expect(rule('.mk-bar')).toContain('flex-wrap: wrap');
    const phone = css.slice(css.indexOf('@media (max-width: 520px)', at));
    expect(phone.slice(0, phone.indexOf('\n}'))).toContain('.mk-hide-phone { display: none; }');
    expect(rule('.mk-x')).toContain('min-height: 44px'); // touch-size close button
  });
  it('mock company tests: the running test has its own layout route (no dashboard menu), the report keeps the dashboard', () => {
    expect(app).toMatch(/<Route element=\{C\(<MeMockFocus \/>\)\}>\s*<Route path="\/me\/practice\/mock\/attempt\/:id" element=\{<MeMockAttempt \/>\} \/>\s*<\/Route>/);
    const meBlock = app.slice(app.indexOf('<Route path="/me" element={C(<MeLayout />)}>'));
    const me = meBlock.slice(0, meBlock.indexOf('\n        </Route>'));
    expect(me).not.toContain('mock/attempt');
    expect(me).toContain('<Route path="practice/mock/report/:id" element={<MeMockReport />} />');
  });
  it('mock company tests: at 1024px and up the test fits the window, the question scrolls left and the palette panel stays right', () => {
    const wide = mediaBlock('min-width: 1024px', css.indexOf('.mk-focus {'));
    expect(wide).toContain('.mk-focus { height: 100vh; height: 100dvh; min-height: 0; overflow: hidden; display: flex; flex-direction: column;');
    expect(wide).toContain('.mk-focus > .mk-run { flex: 1; min-height: 0; }');
    expect(wide).toContain('.mk-run > .mk-mcq, .mk-run > .mk-codingsec { flex: 1 1 0; min-height: 0; }');
    expect(wide).toMatch(/\.mk-run > \.mk-mcq \{ display: grid; grid-template-columns: minmax\(0, 1fr\) minmax\(280px, 340px\); grid-template-rows: minmax\(0, 1fr\);/);
    expect(wide).toContain('.mk-mcq > .mk-main { min-height: 0; overflow: auto;');
    expect(wide).toMatch(/\.mk-mcq > \.mk-side \{ min-height: 0; overflow: auto;/);
    // coding and SQL sections: the statement and the code each scroll inside the window, never the page
    expect(wide).toContain('.mk-codingsec .mk-coding { flex: 1 1 0; min-height: 0; grid-template-rows: minmax(0, 1fr); align-items: stretch; }');
    expect(wide).toContain('.mk-codingsec .mk-statement { max-height: none; }');
    expect(wide).toContain('.mk-codingsec .mk-code { min-height: 0; overflow: auto; }');
  });
  it('mock company tests: under 1024px the focused screen stacks and the page scrolls, with a 16px gutter for 360px phones', () => {
    const base = rule('.mk-focus');
    expect(base).toContain('min-height: 100vh');
    expect(base).toContain('padding: 12px 16px 24px');
    expect(base).toContain('box-sizing: border-box');
    expect(base).not.toContain('overflow: hidden');
    expect(base).not.toMatch(/(^|[ ;{])height: 100vh/); // only min-height: the page grows and scrolls
    // the side-by-side grid and the fixed height only exist inside the 1024px media query
    const outside = css.replace(mediaBlock('min-width: 1024px', css.indexOf('.mk-focus {')), '');
    expect(outside).not.toContain('.mk-run > .mk-mcq { display: grid');
    expect(outside).not.toContain('.mk-mcq > .mk-main { min-height: 0; overflow: auto');
    expect(rule('.mk-main, .mk-side')).toContain('min-width: 0');
    expect(rule('.mk-bar')).toContain('flex-wrap: wrap'); // name, timer, Saved, Full screen and Submit test wrap at 360px
  });
});
