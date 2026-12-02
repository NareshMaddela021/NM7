// Python for the code playground (Pyodide, open source), put into public/engines/pyodide/<version>/ before the build so
// nm7.si serves it itself (nothing is loaded from another site when someone runs code):
//   - the core (Python 3, its standard library, the WebAssembly runtime) is copied from the `pyodide` npm package
//   - the data-science packages people may import (NumPy, pandas, Matplotlib, scikit-learn and what they need) are
//     downloaded here, at build time, from Pyodide's release files, and each file's SHA-256 is checked against the
//     package's own pyodide-lock.json (a changed file fails the check and is not used)
// A trimmed pyodide-lock.json lists only the packages that are really there, so importing anything else is a plain
// "No module named ..." error. The folder is not in git (.gitignore); `npm run build` runs this first.
//   npm run fetch-engines
//   PYODIDE_PACKAGES_DIR=/path/to/pyodide-<v>/pyodide   use files already on disk (e.g. the release .tar.bz2)
//   PYODIDE_PACKAGES_URL=https://.../                    another mirror of the release's files
// If a package can't be downloaded, the build still goes on (with a warning) and Python works without it.
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const NM = join(here, '..', 'node_modules', 'pyodide');
export const PACKAGES = ['numpy', 'pandas', 'matplotlib', 'scikit-learn'];
export const CORE = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip'];

/** The packages to host: the wanted ones and everything they depend on, from the lock file. */
export function closure(lock, wanted = PACKAGES) {
  const out = new Set();
  const add = (n) => {
    if (out.has(n)) return;
    const p = lock.packages[n];
    if (!p) throw new Error(`pyodide-lock.json has no package ${n}`);
    out.add(n);
    p.depends.forEach(add);
  };
  wanted.forEach(add);
  return [...out].sort();
}

export const sha256 = (buf) => createHash('sha256').update(buf).digest('hex');

async function fetchFile(base, name, tries = 3) {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(new URL(name, base));
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return Buffer.from(await r.arrayBuffer());
    } catch (e) {
      if (i >= tries) throw e;
      await new Promise((ok) => setTimeout(ok, 1000 * i));
    }
  }
}

export async function fetchEngines({ outRoot = join(here, '..', 'public', 'engines', 'pyodide'), log = console.log } = {}) {
  const version = JSON.parse(readFileSync(join(NM, 'package.json'), 'utf8')).version;
  const out = join(outRoot, version);
  mkdirSync(out, { recursive: true });
  for (const old of existsSync(outRoot) ? readdirSync(outRoot) : []) if (old !== version) rmSync(join(outRoot, old), { recursive: true, force: true });
  for (const f of CORE) copyFileSync(join(NM, f), join(out, f));
  const lock = JSON.parse(readFileSync(join(NM, 'pyodide-lock.json'), 'utf8'));
  const dir = process.env.PYODIDE_PACKAGES_DIR;
  const base = process.env.PYODIDE_PACKAGES_URL || `https://cdn.jsdelivr.net/pyodide/v${version}/full/`;
  const have = [];
  const missing = [];
  for (const name of closure(lock)) {
    const p = lock.packages[name];
    const dest = join(out, p.file_name);
    try {
      if (existsSync(dest) && sha256(readFileSync(dest)) === p.sha256) { have.push(name); continue; }
      const buf = dir ? readFileSync(join(dir, p.file_name)) : await fetchFile(base, p.file_name);
      if (sha256(buf) !== p.sha256) throw new Error('SHA-256 does not match pyodide-lock.json');
      writeFileSync(dest, buf);
      have.push(name);
    } catch (e) {
      missing.push(name);
      log(`[engines] WARNING: ${name} (${p.file_name}) not added: ${e.message}`);
    }
  }
  // a package whose dependency is missing can't load: leave it out too
  const ok = new Set(have);
  let changed = true;
  while (changed) {
    changed = false;
    for (const n of [...ok]) if (lock.packages[n].depends.some((d) => !ok.has(d))) { ok.delete(n); changed = true; }
  }
  for (const f of readdirSync(out)) if (f.endsWith('.whl') && ![...ok].some((n) => lock.packages[n].file_name === f)) rmSync(join(out, f));
  const trimmed = { ...lock, packages: Object.fromEntries([...ok].sort().map((n) => [n, lock.packages[n]])) };
  writeFileSync(join(out, 'pyodide-lock.json'), JSON.stringify(trimmed));
  log(`[engines] Pyodide ${version}: core + ${ok.size} packages in public/engines/pyodide/${version}${missing.length ? ` (missing: ${missing.join(', ')})` : ''}`);
  return { version, packages: [...ok], missing };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) await fetchEngines();
