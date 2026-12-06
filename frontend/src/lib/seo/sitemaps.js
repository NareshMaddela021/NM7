// The sitemaps (Search Console fix, Dec 1). nm7.si/sitemap.xml is a sitemap INDEX written at build time
// (scripts/sitemaps.mjs) that lists the real sitemap files, each with its lastmod:
//   /sitemap-pages.xml      the site's own pages and every blog article and category in use (built here)
//   /sitemap-jobs.xml       every open job (the API: /api/jobs/sitemap.xml)
//   /sitemap-salaries.xml   the salary guide, only while it is shown (the API; 404 while hidden, so not listed)
//   /sitemap-landing.xml    the job search guides but the city pages (the API; listed only while it has pages)
//   /sitemap-cities.xml     one /jobs/in/<city> per city page that exists now, with lastmod (the API: the same index
//                           the city page answers from, so a city below the jobs threshold is never listed)
//   /sitemap-reports.xml    a slot for the Fresher Hiring Reports (PR #354, on the API): listed only once it has URLs
// A sitemap is never written or listed empty (Search Console calls an empty <urlset> an error). Every URL has a
// lastmod from real data. robots.txt lists ROBOTS_SITEMAPS.
import { LEGAL, LEGAL_UPDATED } from '../legal.js';

export const ORIGIN = 'https://nm7.si';
/** Under the 50,000 URLs a sitemap file may hold (and far under 50 MB at about 150 bytes a URL). */
export const MAX_URLS = 45_000;

export const SITEMAP = { index: '/sitemap.xml', pages: '/sitemap-pages.xml', jobs: '/sitemap-jobs.xml', salaries: '/sitemap-salaries.xml', landing: '/sitemap-landing.xml', cities: '/sitemap-cities.xml', reports: '/sitemap-reports.xml' };
/** The Sitemap: lines of robots.txt: the index, the files that always have URLs, then the API's salaries and reports
 * sitemaps (listed in robots.txt on main; the index lists them only while they have URLs). */
export const ROBOTS_SITEMAPS = [SITEMAP.index, SITEMAP.pages, SITEMAP.jobs, SITEMAP.salaries, SITEMAP.landing, SITEMAP.cities, SITEMAP.reports].map((p) => `${ORIGIN}${p}`);

/** Sitemaps that other steps serve from the API: the build reads each one and lists it only when it has URLs (its
 * newest lastmod is the index entry's). A 404 or an empty <urlset> (nothing published yet) is left out. */
// the job search guides (/jobs/<role>-jobs-in-<city>...: app/jobs/landing.py), the city pages (/jobs/in/<city>, the
// same file) and the Fresher Hiring Reports
export const API_SLOTS = [{ path: SITEMAP.landing, api: '/api/public/landing/sitemap.xml' }, { path: SITEMAP.cities, api: '/api/public/landing/sitemap-cities.xml' }, { path: SITEMAP.reports, api: '/api/public/reports/sitemap.xml' }];

/** Landing pages for /sitemap-landing.xml: [path, lastmod (YYYY-MM-DD)]. Empty until the landing-pages step. */
export const LANDING = [];

const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
/** "24 November 2026" -> "2026-11-24" ('' if it can't be read). */
export function isoDay(text) {
  const m = String(text || '').trim().match(/^(\d{1,2}) ([a-z]+) (\d{4})$/i);
  const mon = m ? MONTHS.indexOf(m[2].toLowerCase()) : -1;
  return mon < 0 ? '' : `${m[3]}-${String(mon + 1).padStart(2, '0')}-${m[1].padStart(2, '0')}`;
}

/** When each page's words last changed: the legal pages' own "Last updated" dates; the others the day their page
 * last changed in git. Change a date when you change a page's words. /blog and /jobs come from their data. */
export const PAGE_UPDATED = {
  // the pages about Nm7: their own "Last updated" date (src/content/featurePages.js UPDATED_ISO; the sitemap test
  // checks they match, so change both together)
  '/about': '2026-12-01',
  '/auto-apply': '2026-12-01',
  '/chrome-helper': '2026-12-01',
  '/skill-checks': '2026-12-01',
  '/playground': '2026-12-01',
  '/ready-resumes': '2026-12-04',
  '/accessibility': '2026-11-15',
  '/grievance': '2026-11-28',
  '/': '2026-11-19',
  '/builder': '2026-11-20',
  '/templates': '2026-11-07',
  '/for-companies': '2026-11-28',
  '/contact': '2026-12-01',
  '/for-orgs': '2026-11-24',
  '/partners': '2026-11-28',
  '/pricing': '2026-12-04',
  '/terms': isoDay(LEGAL_UPDATED),
  '/privacy': isoDay(LEGAL_UPDATED),
  '/refund-policy': isoDay(LEGAL_UPDATED),
  '/company-terms': isoDay(LEGAL_UPDATED),
  '/delivery-policy': isoDay(LEGAL.updated),
  '/expert-terms': isoDay(LEGAL.updated),
};

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const newest = (dates) => dates.filter(Boolean).sort().pop() || '';
const postDay = (p) => p.updatedAt || p.publishedAt || '';

/** [url, lastmod] for /sitemap-pages.xml: the static pages, the blog categories in use and every article. */
export function pageEntries(staticPages, posts, categories, { jobsLastmod = '', now = Date.now() } = {}) {
  const blogDay = newest(posts.map(postDay));
  const byCat = new Map();
  for (const p of posts) if (p.category?.slug) byCat.set(p.category.slug, newest([byCat.get(p.category.slug), postDay(p)]));
  const special = { '/blog': blogDay || new Date(now).toISOString(), '/jobs': jobsLastmod || new Date(now).toISOString().slice(0, 10) };
  return [
    ...staticPages.map((path) => [`${ORIGIN}${path}`, special[path] || PAGE_UPDATED[path] || '']),
    ...categories.filter((c) => byCat.has(c.slug)).map((c) => [`${ORIGIN}/blog/category/${c.slug}`, byCat.get(c.slug)]),
    ...posts.map((p) => [`${ORIGIN}/blog/${p.slug}`, postDay(p)]),
  ];
}

/** A <urlset>, or null when there is nothing to list (never written then). */
export function urlset(entries) {
  if (!entries.length) return null;
  if (entries.length > MAX_URLS) throw new Error(`a sitemap may hold ${MAX_URLS} URLs here, not ${entries.length}: split it`);
  return ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...entries.map(([loc, day]) => `  <url><loc>${esc(loc)}</loc>${day ? `<lastmod>${esc(day)}</lastmod>` : ''}</url>`), '</urlset>', ''].join('\n');
}

/** A <sitemapindex> of [path, lastmod]. */
export const sitemapIndex = (files) => ['<?xml version="1.0" encoding="UTF-8"?>', '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
  ...files.map(([path, day]) => `  <sitemap><loc>${esc(`${ORIGIN}${path}`)}</loc>${day ? `<lastmod>${esc(day)}</lastmod>` : ''}</sitemap>`), '</sitemapindex>', ''].join('\n');

/** The newest lastmod in a list of entries. */
export const newestOf = (entries) => newest(entries.map(([, d]) => d));
