// Suggests where each "Not found (404)" URL from Google Search Console should go (docs/seo/gsc-404-fix.md).
//   node scripts/gsc-404-map.mjs <Table.csv from the Search Console export> [pages sitemap file or URL]
// The second argument defaults to https://nm7.si/sitemap-pages.xml (the live blog slugs to match against).
// Prints one line per URL (what to do) and the lines to paste into src/lib/seo/redirects.js and vercel.json.
// It only suggests: a person checks each one (a wrong redirect is worse than a 404).
import { readFileSync } from 'node:fs';
import { redirectFor } from '../src/lib/seo/redirects.js';

/** The URLs in a Search Console export (first column, header row skipped; quoted or not). */
export function readGscCsv(text) {
  return String(text).replace(/^\uFEFF/, '').split(/\r?\n/).slice(1)
    .map((line) => (line.match(/^"((?:[^"]|"")*)"|^([^,]*)/) || [])).map((m) => (m[1] ?? m[2] ?? '').replace(/""/g, '"').trim())
    .filter((u) => /^https?:\/\//i.test(u));
}

const words = (s) => new Set(String(s).toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 1 && !['the', 'and', 'for', 'in', 'to', 'of', 'a', 'on', 'how', 'with'].includes(w)));
const score = (a, b) => { const x = words(a); const y = words(b); const both = [...x].filter((w) => y.has(w)).length; return both / Math.max(1, new Set([...x, ...y]).size); };

/** One suggestion per URL: { url, path, action, to }. action: redirected | fix-url | job | blog-match | blog-none | check. */
export function suggest(urls, liveSlugs) {
  return urls.map((url) => {
    let u;
    try { u = new URL(url); } catch { return { url, path: '', action: 'check', to: '' }; }
    const path = u.pathname;
    const clean = path.length > 1 ? path.replace(/\/+$/, '') : path;
    if (redirectFor(clean)) return { url, path, action: 'redirected', to: redirectFor(clean) };
    if (clean !== path || clean !== clean.toLowerCase() || /^www\./i.test(u.hostname) || u.protocol === 'http:') {
      const fixed = clean.toLowerCase();
      if (fixed !== clean || clean !== path) return { url, path, action: 'fix-url', to: fixed };
    }
    const job = clean.match(/^\/jobs\/([a-z0-9-]+)$/);
    if (job) {
      const role = job[1].replace(/-[0-9a-f]{6}$/, '').split('-').slice(0, 3).join(' ');
      return { url, path, action: 'job', to: `/jobs?q=${encodeURIComponent(role)}` };
    }
    const blog = clean.match(/^\/blog\/([a-z0-9-]+)$/i);
    if (blog) {
      const best = liveSlugs.map((s) => [s, score(blog[1], s)]).sort((a, b) => b[1] - a[1])[0];
      return best && best[1] >= 0.5 ? { url, path, action: 'blog-match', to: `/blog/${best[0]}` } : { url, path, action: 'blog-none', to: '/blog' };
    }
    return { url, path, action: 'check', to: '' };
  });
}

const SAY = {
  redirected: 'already redirected (301), nothing to do',
  'fix-url': 'a second address of a page (slash, capitals, www or http): Vercel sends it to the real one',
  job: 'a job that closed (the job page answers 410 with similar jobs) or was removed (404 with a link to open jobs); nothing to add',
  'blog-match': 'an old article address: add this redirect if the article is the same topic',
  'blog-none': 'an old article with no close match: leave the 404, or redirect to the nearest article by hand',
  check: 'look at it by hand',
};

async function main([csv, pages = 'https://nm7.si/sitemap-pages.xml']) {
  if (!csv) { console.log('Usage: node scripts/gsc-404-map.mjs <Table.csv> [sitemap-pages.xml file or URL]'); process.exit(1); }
  const xml = /^https?:/.test(pages) ? await (await fetch(pages)).text() : readFileSync(pages, 'utf8');
  const slugs = [...xml.matchAll(/<loc>https:\/\/nm7\.si\/blog\/([a-z0-9-]+)<\/loc>/g)].map((m) => m[1]);
  const rows = suggest(readGscCsv(readFileSync(csv, 'utf8')), slugs);
  for (const r of rows) console.log(`${r.url}\n    ${SAY[r.action]}${r.to ? ` -> ${r.to}` : ''}`);
  const add = rows.filter((r) => r.action === 'blog-match');
  console.log(`\n${rows.length} URLs: ${Object.keys(SAY).map((a) => `${rows.filter((r) => r.action === a).length} ${a}`).join(', ')}`);
  if (add.length) {
    console.log('\nAfter checking each one, add to src/lib/seo/redirects.js:');
    for (const r of add) console.log(`  ['${r.path}', '${r.to}'],`);
    console.log('\n... and to vercel.json "redirects":');
    for (const r of add) console.log(`    { "source": "${r.path}", "destination": "${r.to}", "statusCode": 301 },`);
  }
}

if (process.argv[1] && import.meta.url.endsWith(process.argv[1].split('/').pop())) main(process.argv.slice(2));
