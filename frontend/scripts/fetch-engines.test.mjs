import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { CORE, PACKAGES, closure } from './fetch-engines.mjs';

const lock = JSON.parse(readFileSync(new URL('../node_modules/pyodide/pyodide-lock.json', import.meta.url), 'utf8'));

describe('fetch-engines (Pyodide for /playground)', () => {
  it('hosts the data-science packages and everything they need, nothing else', () => {
    const names = closure(lock);
    for (const p of PACKAGES) expect(names).toContain(p);
    for (const n of names) for (const d of lock.packages[n].depends) expect(names, `${n} needs ${d}`).toContain(d);
    expect(names).not.toContain('micropip');
    expect(names.length).toBeLessThan(30);
    for (const n of names) expect(lock.packages[n].sha256, n).toMatch(/^[0-9a-f]{64}$/); // every file is checked
  });
  it('copies the core files the browser loads', () => {
    expect(CORE).toEqual(['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip']);
  });
  it('an unknown package is an error, not a silent skip', () => {
    expect(() => closure(lock, ['no-such-package'])).toThrow(/no package/);
  });
  it('every production build runs it first: npm run build and the CSP test build (else Python cannot start)', () => {
    const pkg = JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8'));
    expect(pkg.scripts.build).toMatch(/^node scripts\/fetch-engines\.mjs && /);
    const cspBuild = readFileSync(new URL('../e2e-live/build-with-blog.mjs', import.meta.url), 'utf8');
    expect(cspBuild.indexOf("'scripts/fetch-engines.mjs'")).toBeGreaterThan(-1);
    expect(cspBuild.indexOf("'scripts/fetch-engines.mjs'")).toBeLessThan(cspBuild.indexOf("'vite', 'build'"));
  });
});
