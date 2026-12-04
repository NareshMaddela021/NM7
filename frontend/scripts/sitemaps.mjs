// Build step (called by prerender-blog.mjs): writes dist/sitemap-pages.xml and the sitemap index dist/sitemap.xml
// (see src/lib/seo/sitemaps.js). The jobs and salaries sitemaps live on the API; the index lists each one only when
// the API says it has URLs (GET /api/jobs/sitemap-info: count and newest lastmod). If the API can't be read, the jobs
// sitemap is still listed (without lastmod) and the salaries one is left out, with a warning in the build log.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { API_SLOTS, LANDING, ORIGIN, SITEMAP, newestOf, pageEntries, sitemapIndex, urlset } from '../src/lib/seo/sitemaps.js';

/** { jobs: { count, lastmod }, salaries: { count, lastmod } } from the API, or null (with the reason logged). */
export async function fetchSitemapInfo(apiBase, { fetchImpl = globalThis.fetch, timeout = 90_000, log = console } = {}) {
  if (!apiBase) return null;
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), timeout); // a sleeping free Render service can take most of a minute
  try {
    const res = await fetchImpl(`${apiBase.replace(/\/+$/, '')}/api/jobs/sitemap-info`, { headers: { Accept: 'application/json' }, signal: ctl.signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const d = await res.json();
    if (typeof d?.jobs?.count !== 'number' || typeof d?.salaries?.count !== 'number') throw new Error('the answer has no counts');
    return d;
  } catch (e) {
    log.warn(`[sitemap] WARNING: could not read ${apiBase}/api/jobs/sitemap-info (${e.message}): the jobs sitemap is listed without lastmod and the salaries sitemap is left out`);
    return null;
  } finally { clearTimeout(t); }
}

/** [count, newest lastmod] of a sitemap the API serves (0 on a 404, an empty <urlset> or any problem). */
export async function readApiSitemap(apiBase, api, { fetchImpl = globalThis.fetch, timeout = 60_000 } = {}) {
  if (!apiBase) return [0, ''];
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), timeout);
  try {
    const res = await fetchImpl(`${apiBase.replace(/\/+$/, '')}${api}`, { headers: { Accept: 'application/xml' }, signal: ctl.signal });
    if (!res.ok) return [0, ''];
    const xml = await res.text();
    const days = [...xml.matchAll(/<url>[\s\S]*?<\/url>/g)].map((m) => (m[0].match(/<lastmod>([^<]+)<\/lastmod>/) || [])[1] || '');
    return [days.length, days.filter(Boolean).sort().pop() || ''];
  } catch { return [0, '']; } finally { clearTimeout(t); }
}

const write = (file, text) => { mkdirSync(join(file, '..'), { recursive: true }); writeFileSync(file, text); };

/** Writes the pages sitemap, the landing sitemap (only with pages) and the index. Returns what the index lists. */
export async function writeSitemaps({ dist, staticPages, posts, categories, apiBase = '', apiFetch = globalThis.fetch, now = Date.now(), log = console, landing = LANDING, apiSlots = API_SLOTS }) {
  const info = await fetchSitemapInfo(apiBase, { fetchImpl: apiFetch, log });
  const pages = pageEntries(staticPages, posts, categories, { jobsLastmod: info?.jobs?.lastmod || '', now });
  write(join(dist, SITEMAP.pages.slice(1)), urlset(pages));
  const files = [[SITEMAP.pages, newestOf(pages)]];
  if (!info) files.push([SITEMAP.jobs, '']);
  else if (info.jobs.count > 0) files.push([SITEMAP.jobs, info.jobs.lastmod]);
  if (info?.salaries.count > 0) files.push([SITEMAP.salaries, info.salaries.lastmod]);
  const land = landing.map(([path, day]) => [`${ORIGIN}${path}`, day]);
  if (land.length) {
    write(join(dist, SITEMAP.landing.slice(1)), urlset(land));
    files.push([SITEMAP.landing, newestOf(land)]);
  }
  for (const slot of apiSlots.filter((x) => !files.some(([p]) => p === x.path))) { // a file written here wins
    const [count, day] = await readApiSitemap(apiBase, slot.api, { fetchImpl: apiFetch });
    if (count > 0) files.push([slot.path, day]);
  }
  write(join(dist, SITEMAP.index.slice(1)), sitemapIndex(files));
  log.info?.(`[sitemap] index: ${files.map(([p, d]) => `${p}${d ? ` (${d.slice(0, 10)})` : ''}`).join(', ')}; ${pages.length} pages in ${SITEMAP.pages}`);
  return { files: files.map(([p]) => p), pages: pages.length };
}
