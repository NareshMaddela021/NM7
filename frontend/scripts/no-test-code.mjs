// Fails the build if test code (vitest) got into the production bundle. A test file picked up by an import.meta.glob (as
// scenes/*.test.jsx once was) ships vitest into a page, and that page then crashes with "Vitest failed to find the
// runner". Runs at the end of `npm run build`, so CI and Vercel both refuse such a build.
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const ASSETS = join(here, '..', 'dist', 'assets');
// vitest's runtime globals: lesson text may mention Vitest by name, so match these, not the bare word.
const MARKER = /__vitest_[a-z_]+__/;

export function findTestCode(dir = ASSETS) {
  const bad = [];
  for (const f of readdirSync(dir)) {
    if (!f.endsWith('.js')) continue;
    const text = readFileSync(join(dir, f), 'utf8');
    const m = text.match(MARKER);
    if (m) bad.push(`${f}: contains "${m[0]}"`);
  }
  return bad;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (!existsSync(ASSETS)) { console.error('no-test-code: dist/assets not found; run vite build first'); process.exit(1); }
  const bad = findTestCode();
  if (bad.length) {
    console.error('Test code found in the production build (check import.meta.glob patterns exclude *.test.* files):');
    for (const b of bad) console.error('  ' + b);
    process.exit(1);
  }
  console.log('no-test-code: no test code in dist/assets');
}
