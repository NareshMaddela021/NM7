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

/** Every block of `@media <query>` (braces counted, so a block of many rules is read whole). */
const media = (query) => {
  const out = [];
  let at = css.indexOf(`@media ${query} {`);
  while (at !== -1) {
    let i = css.indexOf('{', at) + 1;
    const from = i;
    for (let depth = 1; depth > 0 && i < css.length; i += 1) {
      if (css[i] === '{') depth += 1;
      else if (css[i] === '}') depth -= 1;
    }
    out.push(css.slice(from, i - 1));
    at = css.indexOf(`@media ${query} {`, i);
  }
  return out.join('\n');
};
const inside = (src, sel) => {
  const m = src.match(new RegExp(`(?:^|[\\s}])${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`));
  return m ? m[1] : '';
};

describe('Step through: fits the step on screen (no reserved height)', () => {
  it('the box moves its height in about 0.35 s, clips only while it grows, and sets no min-height', () => {
    expect(rule('.cx-fit')).toMatch(/transition:\s*height \.35s/);
    expect(rule('.cx-fit')).not.toMatch(/min-height/);
    expect(rule('.cx-step-body')).not.toMatch(/min-height/);
    expect(rule('.cx-fit[data-moving]')).toMatch(/overflow:\s*hidden/);
    expect(css).not.toMatch(/\.cx-measure/); // the off-screen copies are gone
  });
  it('prefers-reduced-motion: no height animation', () => {
    expect(inside(media('(prefers-reduced-motion: reduce)'), '.cx-fit')).toMatch(/transition:\s*none/);
  });
});

describe('Step through: the bar at the bottom', () => {
  it('Back, Next, Replay, Play all and the chips stick to the bottom of the screen', () => {
    const r = rule('.cx-dock');
    expect(r).toMatch(/position:\s*sticky/);
    expect(r).toMatch(/bottom:\s*0/);
    expect(r).toMatch(/min-width:\s*0/);
  });
  it('phones: above the dashboard tabs, at the very bottom in focus mode and full screen', () => {
    const m = media('(max-width: 900px)');
    expect(inside(m, '.cx-dock')).toMatch(/bottom:\s*calc\(66px/);
    expect(m).toMatch(/body\.cx-focus-on \.cx-dock, \.cx-page\[data-full\] \.cx-dock \{ bottom: 0; \}/);
  });
});

describe('390 px phones: no sideways page scroll (focus mode and the bar included)', () => {
  const m = media('(max-width: 560px)');
  it('the bar is exactly the card wide: its side margins undo the card padding (16 px on phones, 22 px wider)', () => {
    expect(rule('.cx-watch')).toMatch(/--cx-pad-x:\s*22px/);
    expect(inside(m, '.cx-watch')).toMatch(/--cx-pad-x:\s*16px/);
    expect(rule('.cx-dock')).toMatch(/margin:\s*0 calc\(-1 \* var\(--cx-pad-x\)\)/);
    expect(rule('.cx-dock')).toMatch(/padding:\s*10px var\(--cx-pad-x\)/);
  });
  it('the chips scroll sideways inside the bar, the buttons stay on one row with icon-only small buttons', () => {
    const chips = inside(m, '.cx-dock .cx-chips');
    expect(chips).toMatch(/flex-wrap:\s*nowrap/);
    expect(chips).toMatch(/overflow-x:\s*auto/);
    expect(inside(m, '.cx-dock .cx-controls')).toMatch(/flex-wrap:\s*nowrap/);
    expect(inside(m, '.cx-dock .cx-controls .btn:not(.cx-next)')).toMatch(/width:\s*44px/);
    expect(inside(m, '.cx-dock .cx-btn-l')).toMatch(/clip:\s*rect\(0 0 0 0\)/); // words kept for screen readers
    expect(inside(m, '.cx-dock .cx-next')).toMatch(/min-width:\s*0/);
  });
  it('focus mode: full width without a fixed width, the scene zoomed only on computers', () => {
    const f = rule('.cx-page[data-focus="on"]');
    expect(f).toMatch(/max-width:\s*none/);
    expect(f).toMatch(/min-width:\s*0/);
    expect(f).not.toMatch(/(?:^|;)\s*width:/);
    expect(css).not.toMatch(/\n\.cx-page\[data-focus="on"\] \.cx-scene-box \{/); // never outside the computer rule
    expect(inside(media('(min-width: 900px)'), '.cx-page[data-focus="on"] .cx-scene-box')).toMatch(/zoom:\s*1\.12/);
    expect(inside(m, '.cx-page[data-focus="on"]')).toMatch(/--cx-fs:\s*1\.06/);
    expect(rule('.cx-tools')).toMatch(/flex-wrap:\s*wrap/);
    expect(rule('body.cx-focus-on .app-shell')).toMatch(/grid-template-columns:\s*minmax\(0, 1fr\)/);
  });
  it('words grow through --cx-fs, not a transform', () => {
    expect(rule('.cx-step-title')).toMatch(/font-size:\s*calc\(28px \* var\(--cx-fs, 1\)\)/);
    expect(rule('.cx-narration')).toMatch(/font-size:\s*calc\(16px \* var\(--cx-fs, 1\)\)/);
    expect(css).not.toMatch(/cx-focus[^{]*\{[^}]*transform:\s*scale/);
  });
});
