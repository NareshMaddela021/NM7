#!/usr/bin/env node
// A read-only check of the LIVE site's sitemaps (after a deploy, or by hand): reads https://nm7.si/sitemap.xml, then
// every page in /sitemap-pages.xml (all site pages and blog categories, and a sample of the blog articles) and in
// /sitemap-cities.xml (the /jobs/in/<city> pages), one GET at a time with a pause between, and checks each one with
// scripts/lib/page-check.mjs: 200 without a redirect (never to /login), its own <title>, its own canonical, not
// "noindex". GETs only, nothing is written anywhere. Exit code 1 when a page fails (the workflow that runs it,
// .github/workflows/sitemap-smoke.yml, runs after a deploy and never blocks or undoes one).
//
//   node scripts/sitemap-smoke.mjs [--base https://nm7.si] [--blog 10] [--delay 500]
// --base checks another copy of the site (a preview): the sitemap's https://nm7.si URLs are fetched there instead.
import { appendFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { locsOf, pageProblems, titleOf } from './lib/page-check.mjs';

const ORIGIN = 'https://nm7.si';
const UA = 'nm7-sitemap-smoke (read-only check)';

export function parseArgs(argv) {
  const o = { base: ORIGIN, blog: 10, delay: 500 };
  for (let i = 0; i < argv.length; i += 1) {
    const [k, v] = [argv[i], argv[i + 1]];
    if (k === '--base') { o.base = String(v).replace(/\/+$/, ''); i += 1; }
    else if (k === '--blog') { o.blog = Math.max(0, Number(v) || 0); i += 1; }
    else if (k === '--delay') { o.delay = Math.max(200, Number(v) || 0); i += 1; } // never faster than 5 a second
  }
  return o;
}

/** Which pages to check from the pages sitemap: every page that is not a blog article, plus `blog` articles spread
 * over the list (the newest first). */
export function pickPages(locs, blog) {
  const isPost = (u) => /^https:\/\/[^/]+\/blog\/(?!category\/)[^/]+$/.test(u);
  const posts = locs.filter(isPost);
  const step = posts.length > blog && blog > 0 ? posts.length / blog : 1;
  const sample = blog > 0 ? Array.from({ length: Math.min(blog, posts.length) }, (_, i) => posts[Math.floor(i * step)]) : [];
  return [...locs.filter((u) => !isPost(u)), ...sample];
}

const sleep = (ms) => new Promise((r) => { setTimeout(r, ms); });

async function get(url, { fetchImpl = globalThis.fetch, timeout = 30_000 } = {}) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), timeout);
  try {
    const res = await fetchImpl(url, { redirect: 'manual', headers: { 'User-Agent': UA, Accept: 'text/html,application/xml' }, signal: ctl.signal });
    return { status: res.status, location: res.headers.get('location') || '', text: res.status === 200 ? await res.text() : '' };
  } finally { clearTimeout(t); }
}

/** Runs the check. Returns { checked, failures: [{ loc, problems }] }. */
export async function run({ base = ORIGIN, blog = 10, delay = 500, fetchImpl = globalThis.fetch, log = console } = {}) {
  const at = (loc) => loc.replace(ORIGIN, base);
  const index = await get(`${base}/sitemap.xml`, { fetchImpl });
  if (index.status !== 200) throw new Error(`${base}/sitemap.xml: HTTP ${index.status}`);
  const files = locsOf(index.text);
  const home = await get(`${base}/`, { fetchImpl });
  const homeTitle = titleOf(home.text);
  const targets = [];
  for (const [name, pick] of [['/sitemap-pages.xml', (l) => pickPages(l, blog)], ['/sitemap-cities.xml', (l) => l]]) {
    if (!files.includes(`${ORIGIN}${name}`)) { log.warn(`${name} is not in the sitemap index: skipped`); continue; }
    await sleep(delay);
    const sm = await get(`${base}${name}`, { fetchImpl });
    if (sm.status !== 200) { targets.push({ loc: `${ORIGIN}${name}`, problems: [`HTTP ${sm.status}`] }); continue; }
    targets.push(...pick(locsOf(sm.text)).map((loc) => ({ loc })));
  }
  const failures = targets.filter((t) => t.problems);
  let checked = 0;
  for (const t of targets.filter((x) => !x.problems)) {
    let problems = [];
    for (let attempt = 0; attempt < 2; attempt += 1) { // once more after a pause: a sleeping API makes a city page slow
      await sleep(attempt ? delay * 6 : delay);
      try {
        const r = await get(at(t.loc), { fetchImpl });
        problems = pageProblems({ loc: t.loc, status: r.status, location: r.location, html: r.text, homeTitle });
      } catch (e) { problems = [`could not be read: ${e.message}`]; }
      if (!problems.length) break;
    }
    checked += 1;
    if (problems.length) { failures.push({ loc: t.loc, problems }); log.error(`FAIL ${t.loc}: ${problems.join('; ')}`); }
    else log.info(`ok   ${t.loc}`);
  }
  return { checked, failures };
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const { checked, failures } = await run(opts);
  const summary = [`Sitemap check of ${opts.base}: ${checked} pages checked, ${failures.length} failed.`, ...failures.map((f) => `- ${f.loc}: ${f.problems.join('; ')}`)].join('\n');
  console.log(`\n${summary}`);
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${summary}\n`);
  process.exitCode = failures.length ? 1 : 0;
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  main().catch((e) => { console.error(e.message); process.exitCode = 1; });
}
