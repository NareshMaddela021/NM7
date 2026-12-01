// The fixed share images (1200 × 630 PNG, src/lib/seo/ogStatic.js): og-home-v2.png, og-jobs-v2.png, ...
//   node scripts/og-images.mjs [--count 8875]   writes all of them into public/ (the copies kept in git)
// The build (vite.config.js) calls buildOgImages(): it reads the live open-jobs total from the public jobs API and
// draws the two cards that show it (home, /jobs) again into dist/, so the number is never older than the last
// deploy. The number is rounded DOWN ("8,000+" for 8,875); if the API can't be read, those two cards show no
// number at all rather than an old one. Never fails the build.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { build } from 'esbuild';
import { OG_FILES, OG_FONTS } from '../src/lib/seo/ogCard.js';
import { renderPng } from '../src/lib/seo/ogImage.js';
import { API_DEFAULT } from '../src/lib/seo/botReady.js';

const ROOT = resolve(import.meta.dirname, '..');
const PUBLIC = join(ROOT, 'public');

let staticMod = null;
/** src/lib/seo/ogStatic.js (it reads the home page's words from content.js, which plain Node can't import: the app
 * code has extensionless imports and JSON), bundled with esbuild into node_modules/.cache first. */
export async function loadStatic() {
  if (staticMod) return staticMod;
  const outfile = join(ROOT, 'node_modules', '.cache', 'nm7-og', 'ogStatic.mjs');
  mkdirSync(join(outfile, '..'), { recursive: true });
  await build({ entryPoints: [join(ROOT, 'src/lib/seo/ogStatic.js')], bundle: true, platform: 'node', format: 'esm', outfile, external: ['react', 'react-dom', '@vercel/og'], logLevel: 'error' });
  staticMod = await import(`${pathToFileURL(outfile).href}?t=${Date.now()}`);
  return staticMod;
}
/** The card fonts from public/fonts/og/. */
export const diskFonts = () => OG_FONTS.map((f) => ({ ...f, data: readFileSync(join(PUBLIC, f.file)) }));

/** The live open-jobs total from GET /api/jobs (signed out), or null. The free Render API can take ~40 s to wake. */
export async function liveJobCount({ apiBase = process.env.NM7_API_BASE || process.env.VITE_API_BASE || API_DEFAULT, fetchImpl = globalThis.fetch, timeoutMs = 45000 } = {}) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const res = await fetchImpl(`${String(apiBase).replace(/\/+$/, '')}/api/jobs`, { headers: { Accept: 'application/json' }, signal: ctl.signal });
    if (!res.ok) return null;
    const n = Number((await res.json())?.total);
    return Number.isFinite(n) && n >= 0 ? n : null;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/** Draws the given cards into `dir`. Returns { key: bytes }. */
export async function writeStaticImages(dir, { keys = null, count = null, fonts = diskFonts() } = {}) {
  const { STATIC_KEYS, staticCard } = await loadStatic();
  const out = {};
  for (const key of keys || STATIC_KEYS) {
    const bytes = await renderPng(staticCard(key, { count }), fonts);
    writeFileSync(join(dir, OG_FILES[key].slice(1)), bytes);
    out[key] = bytes.length;
  }
  return out;
}

/** Build step: the home and /jobs cards again, with today's live count. */
export async function buildOgImages({ dist, log = console, fetchImpl = globalThis.fetch } = {}) {
  try {
    const count = await liveJobCount({ fetchImpl });
    const sizes = await writeStaticImages(dist, { keys: ['home', 'jobs'], count });
    log.info?.(`[og] live open jobs: ${count ?? 'not readable (the cards show no number)'}; drew ${Object.entries(sizes).map(([k, n]) => `${k} ${Math.round(n / 1024)} KB`).join(', ')}`);
    return { count, sizes };
  } catch (e) {
    log.warn?.(`[og] WARNING: the share images were not redrawn (${e.message}); the copies in public/ are used`);
    return { count: null, sizes: {} };
  }
}

if (process.argv[1] && resolve(process.argv[1]) === resolve(import.meta.filename)) {
  const i = process.argv.indexOf('--count');
  const count = i > 0 ? Number(process.argv[i + 1]) : await liveJobCount();
  const sizes = await writeStaticImages(PUBLIC, { count });
  console.log(`count ${count}:`, sizes);
}
