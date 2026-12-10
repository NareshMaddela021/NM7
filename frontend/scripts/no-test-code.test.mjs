import { describe, it, expect } from 'vitest';
import { mkdtempSync, writeFileSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { findTestCode } from './no-test-code.mjs';

const SRC = join(dirname(fileURLToPath(import.meta.url)), '..', 'src');

function walk(dir, out = []) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (/\.(js|jsx)$/.test(e.name) && !/\.test\./.test(e.name)) out.push(p);
  }
  return out;
}

describe('no test code in the production build', () => {
  it('flags a chunk that contains vitest and passes a clean one', () => {
    const d = mkdtempSync(join(tmpdir(), 'ntc-'));
    writeFileSync(join(d, 'Clean-abc.js'), 'export const a = 1;');
    writeFileSync(join(d, 'Topics-ghi.js'), 'export const t = "Unit tests with Vitest or Jest";');
    writeFileSync(join(d, 'Bad-def.js'), 'globalThis.__vitest_worker__ = {};');
    expect(findTestCode(d)).toEqual(['Bad-def.js: contains "__vitest_worker__"']);
  });

  it('every import.meta.glob of code files excludes test files', () => {
    const bad = [];
    for (const f of walk(SRC)) {
      const text = readFileSync(f, 'utf8');
      for (const m of text.matchAll(/import\.meta\.glob\(([^)]*)\)/g)) {
        const arg = m[1];
        if (/\*\.(js|jsx|ts|tsx|mjs)['"]/.test(arg) && !/!\S*\.test\./.test(arg)) bad.push(`${f}: ${arg.slice(0, 80)}`);
      }
    }
    expect(bad).toEqual([]);
  });
});
