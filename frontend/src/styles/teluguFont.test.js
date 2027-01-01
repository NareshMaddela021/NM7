// Telugu shows in the Noto Sans Telugu web font (base.css, unicode-range Telugu only) everywhere, code blocks and the
// code editor included: the Telugu-first courses (NLP, Deep learning, Machine learning) put Telugu text inside code
// and printed output. A code font stack without it falls back to a system font that splits Telugu letters apart.
// Every font stack in the app's CSS (and the inline ones in JSX) that names monospace must name Noto Sans Telugu
// before it; the tokens' font variables and the Monaco editor's font do too.
import { describe, expect, it } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const SRC = fileURLToPath(new URL('..', import.meta.url));
/** The app's own files with these endings (read from disk: vitest gives CSS imports no text), content left out. */
const files = (ends) => readdirSync(SRC, { recursive: true })
  .filter((f) => ends.some((e) => f.endsWith(e)) && !f.startsWith('content') && !/\.test\.jsx$/.test(f))
  .map((f) => [f, readFileSync(`${SRC}/${f}`, 'utf8')]);
const CSS = files(['.css']);
const JSX = files(['.jsx']);

/** Every font stack that ends in monospace: font-family / font declarations and fontFamily strings. */
const monoStacks = (text) => {
  const noComments = text.replace(/\/\*[\s\S]*?\*\//g, '');
  return [...noComments.matchAll(/(?:font-family|font|fontFamily)\s*:\s*([^;}\n]*?\bmonospace\b[^;}\n]*)/g)].map((m) => m[1]);
};

describe('Telugu text uses the Noto Sans Telugu web font in code too', () => {
  it('the font is loaded for the Telugu letters, and every font variable falls back to it', () => {
    const base = readFileSync(`${SRC}/styles/base.css`, 'utf8');
    expect(base).toMatch(/font-family: "Noto Sans Telugu";[\s\S]*unicode-range: U\+0C00-0C7F/);
    const tokens = readFileSync(`${SRC}/styles/tokens.css`, 'utf8');
    for (const v of ['--font-display', '--font-body', '--font-mono', '--font-serif']) expect(tokens, v).toMatch(new RegExp(`${v}:[^;]*'Noto Sans Telugu'`));
  });

  it('every monospace font stack names Noto Sans Telugu before monospace', () => {
    const bad = [];
    let seen = 0;
    for (const [file, text] of [...CSS, ...JSX]) {
      for (const stack of monoStacks(text)) {
        seen += 1;
        if (!/Noto Sans Telugu/.test(stack) && !/^\s*var\(--font-mono\)/.test(stack)) bad.push(`${file}: ${stack.trim()}`);
      }
    }
    expect(bad).toEqual([]);
    expect(seen).toBeGreaterThan(30); // the code blocks, editors and outputs of the whole site
    expect(monoStacks('.x { font: 13px ui-monospace, monospace; }')).toEqual(['13px ui-monospace, monospace']);
  });

  it('the code editor (Monaco) uses a font stack with Noto Sans Telugu', () => {
    const editor = readFileSync(`${SRC}/pages/playground/CodeEditor.jsx`, 'utf8');
    expect(editor).toMatch(/EDITOR_FONT = "[^"]*'Noto Sans Telugu', monospace"/);
    expect(editor).toContain('fontFamily: EDITOR_FONT');
  });
});
