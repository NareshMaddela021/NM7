// Search Console fix: the sitemap index (shape, lastmod), the pages sitemap (a lastmod on every URL, nothing that is
// noindex, moved or expired), never an empty sitemap, robots.txt pointing at the index and the real files.
import { mkdtempSync, copyFileSync, existsSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { prerenderBlog, STATIC_PAGES } from './prerender-blog.mjs';
import { fetchSitemapInfo, writeSitemaps } from './sitemaps.mjs';
import { fakeHygraph, fakeOlderApi } from '../src/lib/blog/fixtures/hygraph.js';
import { robotsTxt } from '../src/lib/robots.js';
import { PAGES as FEATURE_PAGES, UPDATED_ISO as FEATURES_UPDATED } from '../src/content/featurePages.js';
import { MAX_URLS, PAGE_UPDATED, ROBOTS_SITEMAPS, isoDay, urlset } from '../src/lib/seo/sitemaps.js';
import { metaFor } from '../src/lib/meta.js';

const quiet = { warn: () => {}, info: () => {} };
const dist = () => { const d = mkdtempSync(join(tmpdir(), 'nm7-sm-')); copyFileSync(new URL('../index.html', import.meta.url), join(d, 'index.html')); return d; };
const read = (d, p) => readFileSync(join(d, p), 'utf8');
const locs = (xml) => [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
const DAY = /^\d{4}-\d{2}-\d{2}(T[\d:.]+Z)?$/;
const INFO = { jobs: { count: 8875, lastmod: '2026-11-30' }, salaries: { count: 0, lastmod: '' } };

describe('the sitemap index (/sitemap.xml)', async () => {
  const d = dist();
  await prerenderBlog({ dist: d, endpoint: 'https://hygraph.test/content', fetchImpl: fakeHygraph(), apiBase: 'https://api.test', apiFetch: fakeOlderApi({ sitemapInfo: INFO }), log: quiet });
  const index = read(d, 'sitemap.xml');
  const pages = read(d, 'sitemap-pages.xml');

  it('is a <sitemapindex> of the pages and jobs sitemaps, each with a real lastmod', () => {
    expect(index).toMatch(/^<\?xml version="1.0" encoding="UTF-8"\?>\n<sitemapindex xmlns="http:\/\/www.sitemaps.org\/schemas\/sitemap\/0.9">/);
    expect(index).not.toContain('<urlset');
    expect(locs(index)).toEqual(['https://nm7.si/sitemap-pages.xml', 'https://nm7.si/sitemap-jobs.xml']);
    expect(index).toContain('<loc>https://nm7.si/sitemap-jobs.xml</loc><lastmod>2026-11-30</lastmod>');
    const pagesDay = index.match(/sitemap-pages.xml<\/loc><lastmod>([^<]+)</)[1];
    expect(pagesDay).toBe([...pages.matchAll(/<lastmod>([^<]+)</g)].map((m) => m[1]).sort().pop()); // the newest page
  });

  it('leaves out the salaries sitemap while it has no pages (the API answers 404 for it then)', () => {
    expect(index).not.toContain('sitemap-salaries.xml');
    expect(index).not.toContain('sitemap-landing.xml'); // the landing-pages slot: empty, so not listed or written
    expect(existsSync(join(d, 'sitemap-landing.xml'))).toBe(false);
  });

  it('gives every URL in the pages sitemap a lastmod', () => {
    const urls = [...pages.matchAll(/<url>(.*?)<\/url>/g)].map((m) => m[1]);
    expect(urls.length).toBeGreaterThan(STATIC_PAGES.length + 3); // + the categories in use and every article
    for (const u of urls) expect(u, u).toMatch(/<loc>[^<]+<\/loc><lastmod>[^<]+<\/lastmod>/);
    for (const m of pages.matchAll(/<lastmod>([^<]+)</g)) expect(m[1]).toMatch(DAY);
    expect(pages).toContain('<loc>https://nm7.si/jobs</loc><lastmod>2026-11-30</lastmod>'); // the newest job
    expect(pages).toContain(`<loc>https://nm7.si/terms</loc><lastmod>${PAGE_UPDATED['/terms']}</lastmod>`);
  });

  it('lists nothing that is noindex, moved, private or a duplicate address', () => {
    for (const loc of locs(pages)) {
      expect(loc).toMatch(/^https:\/\/nm7\.si(\/|(\/[a-z0-9/-]*[a-z0-9]))$/); // https, no www, no trailing slash, no query, lower case
      const path = loc.replace('https://nm7.si', '') || '/';
      if (!path.startsWith('/blog')) expect(metaFor(path).noindex, path).toBe(false);
    }
    // a category without articles has a noindex page: never in the sitemap
    const used = new Set(JSON.parse(read(d, 'blog/data.json')).posts.map((p) => p.category?.slug));
    for (const loc of locs(pages).filter((l) => l.includes('/blog/category/'))) expect(used.has(loc.split('/').pop()), loc).toBe(true);
    expect(pages).not.toContain('/salaries'); // noindex while the guide is hidden; the API's sitemap lists it once shown
    for (const p of ['/me', '/admin', '/login', '/signup', '/checkout', '/r/', '/new-home', '/old-home']) expect(pages).not.toContain(`nm7.si${p}`);
  });

  it('lists an old slug that moved nowhere (it is a redirect, not a page)', async () => {
    const d2 = dist();
    await prerenderBlog({ dist: d2, endpoint: 'https://hygraph.test/content', fetchImpl: fakeHygraph(), apiBase: 'https://api.test', apiFetch: fakeOlderApi({ sitemapInfo: INFO }), log: quiet });
    const xml = read(d2, 'sitemap-pages.xml');
    expect(xml).not.toContain('ats-friendly-resume-guide');
    expect(xml).not.toContain('what-is-asuraa');
  });
});

describe('the salaries sitemap and the landing slot', () => {
  it('the salaries sitemap is listed with its lastmod once it has pages', async () => {
    const d = dist();
    const res = await writeSitemaps({ dist: d, staticPages: ['/'], posts: [], categories: [], apiBase: 'https://api.test', apiFetch: fakeOlderApi({ sitemapInfo: { ...INFO, salaries: { count: 16, lastmod: '2026-11-29' } } }), log: quiet });
    expect(res.files).toEqual(['/sitemap-pages.xml', '/sitemap-jobs.xml', '/sitemap-salaries.xml']);
    expect(read(d, 'sitemap.xml')).toContain('<loc>https://nm7.si/sitemap-salaries.xml</loc><lastmod>2026-11-29</lastmod>');
  });

  it('landing pages get their own sitemap file and index entry once there are some', async () => {
    const d = dist();
    const res = await writeSitemaps({ dist: d, staticPages: ['/'], posts: [], categories: [], log: quiet, landing: [['/jobs-in-pune', '2026-11-20'], ['/fresher-jobs', '2026-11-25']] });
    expect(res.files).toContain('/sitemap-landing.xml');
    expect(read(d, 'sitemap.xml')).toContain('<loc>https://nm7.si/sitemap-landing.xml</loc><lastmod>2026-11-25</lastmod>');
    expect(read(d, 'sitemap-landing.xml')).toContain('<loc>https://nm7.si/jobs-in-pune</loc><lastmod>2026-11-20</lastmod>');
  });

  it('the reports sitemap (#354) is listed only once a report is published: never while empty or missing', async () => {
    const empty = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>\n';
    for (const reportsXml of [null, empty]) {
      const res = await writeSitemaps({ dist: dist(), staticPages: ['/'], posts: [], categories: [], apiBase: 'https://api.test', apiFetch: fakeOlderApi({ sitemapInfo: INFO, reportsXml }), log: quiet });
      expect(res.files).not.toContain('/sitemap-reports.xml');
    }
    const one = '<urlset><url><loc>https://nm7.si/reports</loc><lastmod>2026-12-01</lastmod></url><url><loc>https://nm7.si/reports/fresher-hiring/2026-11</loc><lastmod>2026-12-01</lastmod></url></urlset>';
    const d = dist();
    const res = await writeSitemaps({ dist: d, staticPages: ['/'], posts: [], categories: [], apiBase: 'https://api.test', apiFetch: fakeOlderApi({ sitemapInfo: INFO, reportsXml: one }), log: quiet });
    expect(res.files).toContain('/sitemap-reports.xml');
    expect(read(d, 'sitemap.xml')).toContain('<loc>https://nm7.si/sitemap-reports.xml</loc><lastmod>2026-12-01</lastmod>');
  });

  it('a jobs sitemap with no open jobs is left out; an API problem keeps it (without lastmod) and warns', async () => {
    const d = dist();
    const res = await writeSitemaps({ dist: d, staticPages: ['/'], posts: [], categories: [], apiBase: 'https://api.test', apiFetch: fakeOlderApi({ sitemapInfo: { jobs: { count: 0, lastmod: '' }, salaries: { count: 0, lastmod: '' } } }), log: quiet });
    expect(res.files).toEqual(['/sitemap-pages.xml']);
    const warns = [];
    const res2 = await writeSitemaps({ dist: dist(), staticPages: ['/'], posts: [], categories: [], apiBase: 'https://api.test', apiFetch: fakeOlderApi({ fail: true }), log: { warn: (m) => warns.push(m), info: () => {} } });
    expect(res2.files).toEqual(['/sitemap-pages.xml', '/sitemap-jobs.xml']);
    expect(warns.join('\n')).toMatch(/could not read https:\/\/api\.test\/api\/jobs\/sitemap-info/);
    expect(await fetchSitemapInfo('', { log: quiet })).toBe(null); // no API configured: not asked
  });
});

describe('never an empty sitemap, never too big', () => {
  it('an empty list writes no <urlset> at all', () => {
    expect(urlset([])).toBe(null);
    expect(urlset([['https://nm7.si/', '2026-11-19']])).toContain('<url><loc>https://nm7.si/</loc><lastmod>2026-11-19</lastmod></url>');
  });
  it(`refuses more than ${MAX_URLS} URLs in one file (the limit is 50,000 and 50 MB)`, () => {
    expect(() => urlset(Array.from({ length: MAX_URLS + 1 }, (_, i) => [`https://nm7.si/blog/a-${i}`, '2026-01-01']))).toThrow(/split it/);
    const big = urlset(Array.from({ length: MAX_URLS }, (_, i) => [`https://nm7.si/jobs/a-long-job-title-at-a-company-in-a-city-${i}`, '2026-01-01']));
    expect(Buffer.byteLength(big)).toBeLessThan(50 * 1024 * 1024);
  });
  it('every static page has a lastmod date', () => {
    for (const [p] of STATIC_PAGES) if (!['/blog', '/jobs'].includes(p)) expect(PAGE_UPDATED[p], p).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    // the pages about Nm7 carry their own "Last updated" day (pricing has its own entry: its words change more often)
    for (const pg of Object.values(FEATURE_PAGES)) if (pg.path !== '/pricing' && PAGE_UPDATED[pg.path]) expect(PAGE_UPDATED[pg.path], pg.path).toBe(FEATURES_UPDATED);
    expect(isoDay('24 November 2026')).toBe('2026-11-24');
    expect(isoDay('soon')).toBe('');
  });
});

describe('robots.txt', () => {
  it('points at the sitemap index and the real sitemap files only', () => {
    const robots = robotsTxt();
    expect([...robots.matchAll(/^Sitemap: (.+)$/gm)].map((m) => m[1])).toEqual(ROBOTS_SITEMAPS);
    expect(ROBOTS_SITEMAPS).toEqual(['https://nm7.si/sitemap.xml', 'https://nm7.si/sitemap-pages.xml', 'https://nm7.si/sitemap-jobs.xml', 'https://nm7.si/sitemap-salaries.xml', 'https://nm7.si/sitemap-landing.xml', 'https://nm7.si/sitemap-cities.xml', 'https://nm7.si/sitemap-reports.xml']);
  });
});
