// nm7 Courses layout rules, checked in courses.css itself (happy-dom does no layout):
// Step through: the result table sits to the right of the input tables and wraps under them only when there is no
// room; phones stack. Try it: Your result and Expected result share one wrapping row; phones stack.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const css = readFileSync(fileURLToPath(new URL('../../../styles/courses.css', import.meta.url)), 'utf8');
/** The declarations of the first top-level rule whose selector is exactly `sel`. */
const rule = (sel, src = css) => {
  const m = src.match(new RegExp(`(?:^|\\n)${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`));
  return m ? m[1] : '';
};
const phone = (max) => {
  const out = [];
  for (const m of css.matchAll(new RegExp(`@media \\(max-width: ${max}px\\) \\{([\\s\\S]*?)\\n?\\}\\s*(?=\\n|$)`, 'g'))) out.push(m[1]);
  return out.join('\n');
};

describe('Step through: result beside the input tables', () => {
  it('the stage is a wrapping row (result to the right, under only when there is no room)', () => {
    const r = rule('.cx-stage');
    expect(r).toMatch(/display:\s*flex/);
    expect(r).toMatch(/flex-direction:\s*row/);
    expect(r).toMatch(/flex-wrap:\s*wrap/);
  });
  it('phones stack the stage', () => {
    expect(phone(640)).toMatch(/\.cx-stage\s*\{[^}]*flex-direction:\s*column/);
  });
});

describe('Try it: Your result and Expected result', () => {
  it('share one wrapping row; each takes at least 240 px before wrapping', () => {
    expect(rule('.cx-results')).toMatch(/flex-wrap:\s*wrap/);
    expect(rule('.cx-results > *')).toMatch(/flex:\s*1 1 240px/);
  });
});

describe('Step chips: the step title, shortened with an ellipsis', () => {
  it('cuts long titles on one line', () => {
    const r = rule('.cx-chip-l');
    expect(r).toMatch(/text-overflow:\s*ellipsis/);
    expect(r).toMatch(/white-space:\s*nowrap/);
    expect(r).toMatch(/overflow:\s*hidden/);
    expect(r).toMatch(/max-width:\s*\d+ch/);
  });
});

describe('Step through: steady height', () => {
  it('the off-screen copies are hidden and take no clicks', () => {
    const r = rule('.cx-measure');
    expect(r).toMatch(/visibility:\s*hidden/);
    expect(r).toMatch(/pointer-events:\s*none/);
    expect(r).toMatch(/position:\s*absolute/);
  });
});
