// Every page the sitemaps list really is a page of its own: the build is run with a made-up blog and a made-up API,
// then each URL of /sitemap-pages.xml (every site page, blog category and article) and of /sitemap-cities.xml (the
// /jobs/in/<city> pages) is answered the way Vercel answers it (vercel.json: redirects first, then the first rewrite
// that matches: a built file, or the bot-ready page function) and checked with scripts/lib/page-check.mjs: 200, no
// redirect (never to /login), its own title (not the home page's, except /), its own canonical, not noindex.
// scripts/sitemap-smoke.mjs runs the same check on the live site.
import { copyFileSync, existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, describe, expect, it } from 'vitest';
import { prerenderBlog } from './prerender-blog.mjs';
import { prerenderStatic } from './prerender-static.mjs';
import { prerenderFeatures } from './prerender-features.mjs';
import { locsOf, pageProblems, titleOf } from './lib/page-check.mjs';
import { pickPages, run } from './sitemap-smoke.mjs';
import { handle, resetShellCache } from '../src/lib/seo/botReady.js';
import { CITY_SLUGS } from '../src/lib/seo/landing.js';
import { metaFor } from '../src/lib/meta.js';
import { fakeHygraph } from '../src/lib/blog/fixtures/hygraph.js';

const ORIGIN = 'https://nm7.si';
const API = 'https://api.test';
const quiet = { warn: () => {}, info: () => {}, error: () => {} };
const vercel = JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8'));
// as src/lib/seo/seo.test.js reads vercel.json, with each :name captured: :name(regex) keeps its regex, :path* is
// anything, a bare :name is one path part
const toRe = (src) => new RegExp(`^${src.replace(/:path\*/g, '(.*)').replace(/:[a-z]+\(/g, '(').replace(/(?<!\?):[a-z]+/g, '([^/]+)')}$`);
const fill = (dest, src, path) => {
  const names = [...src.matchAll(/:([a-z]+)/g)].map((m) => m[1]);
  const vals = path.match(toRe(src)).slice(1);
  return names.reduce((d, n, i) => d.replaceAll(`:${n}${n === 'path' ? '*' : ''}`, vals[i] ?? '').replaceAll(`:${n}`, vals[i] ?? ''), dest);
};

// the city pages the made-up API has (a city page exists only with enough jobs: the API decides, as on the site)
const CITIES = ['hyderabad', 'bengaluru', 'pune'];
const cityData = (slug) => {
  const name = slug.charAt(0).toUpperCase() + slug.slice(1);
  return {
    path: `/jobs/in/${slug}`, kind: 'city', title: `Jobs in ${name}`, threshold: 5, role: null, level: null, city: { slug, name },
    count: 12, companyCount: 3, companies: [{ name: 'Acme', count: 6 }], salary: null, experience: [], remote: 0, updatedAt: Date.parse('2026-12-01T10:00:00Z'),
    jobs: [{ id: 'j1', slug: 'data-analyst-acme-a1b2c3', title: 'Data Analyst', company: { name: 'Acme' }, locations: [name] }],
    related: [], breadcrumbs: [{ name: 'Jobs', path: '/jobs' }, { name: `Jobs in ${name}`, path: `/jobs/in/${slug}` }], searchUrl: `/jobs?city=${name}`,
  };
};
const CITIES_XML = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${CITIES.map((c) => `<url><loc>${ORIGIN}/jobs/in/${c}</loc><lastmod>2026-12-01</lastmod></url>`).join('')}</urlset>\n`;

/** The made-up API: the sitemap info, the city pages and their sitemap; everything else 404. */
async function fakeApi(url) {
  const u = new URL(String(url));
  const json = (d) => new Response(JSON.stringify(d), { status: 200, headers: { 'Content-Type': 'application/json' } });
  if (u.pathname === '/api/jobs/sitemap-info') return json({ jobs: { count: 3, lastmod: '2026-12-01' }, salaries: { count: 0, lastmod: '' } });
  if (u.pathname === '/api/public/landing/sitemap-cities.xml') return new Response(CITIES_XML, { status: 200, headers: { 'Content-Type': 'application/xml' } });
  if (u.pathname === '/api/public/landing') {
    const slug = u.searchParams.get('slug') || '';
    const city = slug.startsWith('in/') ? slug.slice(3) : '';
    return CITIES.includes(city) ? json(cityData(city)) : new Response('{"error":{}}', { status: 404 });
  }
  return new Response('not found', { status: 404 });
}

const dist = mkdtempSync(join(tmpdir(), 'nm7-sitemap-pages-'));
afterAll(() => rmSync(dist, { recursive: true, force: true }));
copyFileSync(new URL('../index.html', import.meta.url), join(dist, 'index.html'));
const HOME_TITLE = titleOf(readFileSync(join(dist, 'index.html'), 'utf8'));

/** The answer Vercel gives a GET of `path`: { status, location, html }. */
async function answer(path) {
  const r = vercel.redirects.find((x) => !x.has && toRe(x.source).test(path));
  if (r) return { status: r.statusCode || (r.permanent === false ? 307 : 308), location: fill(r.destination, r.source, path), html: '' };
  const w = vercel.rewrites.find((x) => !x.has && toRe(x.source).test(path));
  const dest = w ? fill(w.destination, w.source, path) : path;
  if (dest.startsWith('/api/page?')) {
    resetShellCache();
    const fetchImpl = async (url) => (String(url).endsWith('/app-shell.html') ? new Response(readFileSync(join(dist, 'index.html'), 'utf8'), { status: 200 }) : fakeApi(url));
    const res = await handle(new Request(`${ORIGIN}${dest}`), { fetchImpl, env: { NM7_API_BASE: API } });
    return { status: res.status, location: res.headers.get('location') || '', html: await res.text() };
  }
  const file = join(dist, dest.endsWith('.html') ? dest : join(dest, 'index.html'));
  return existsSync(file) ? { status: 200, location: '', html: readFileSync(file, 'utf8') } : { status: 404, location: '', html: '' };
}

describe('every page in the sitemaps is its own page', async () => {
  await prerenderBlog({ dist, endpoint: 'https://hygraph.test/content', fetchImpl: fakeHygraph(), apiBase: API, apiFetch: fakeApi, log: quiet });
  await prerenderStatic({ dist, log: quiet });
  await prerenderFeatures({ dist, ctx: { live: null, stats: null, prices: null, payMode: null, readAt: '2026-12-06' }, log: quiet });
  const index = locsOf(readFileSync(join(dist, 'sitemap.xml'), 'utf8'));
  const pages = locsOf(readFileSync(join(dist, 'sitemap-pages.xml'), 'utf8'));

  it('the index lists the pages sitemap and, once the API has city pages, the cities sitemap', () => {
    expect(index).toContain(`${ORIGIN}/sitemap-pages.xml`);
    expect(index).toContain(`${ORIGIN}/sitemap-cities.xml`);
    expect(readFileSync(join(dist, 'sitemap.xml'), 'utf8')).toContain(`<loc>${ORIGIN}/sitemap-cities.xml</loc><lastmod>2026-12-01</lastmod>`);
  });

  it('the pages sitemap has the code playground, ready resumes, accessibility and grievance pages, each with a lastmod; never /reports, /status or the salary guide', () => {
    for (const p of ['/playground', '/ready-resumes', '/accessibility', '/grievance']) expect(pages, p).toContain(`${ORIGIN}${p}`);
    for (const p of ['/reports', '/status', '/salaries']) expect(pages, p).not.toContain(`${ORIGIN}${p}`);
    const xml = readFileSync(join(dist, 'sitemap-pages.xml'), 'utf8');
    for (const loc of pages) expect(xml, loc).toMatch(new RegExp(`<loc>${loc.replace(/[.?*+]/g, '\\$&')}</loc><lastmod>\\d{4}-\\d{2}-\\d{2}`));
    expect(pages.filter((u) => /\/blog\/(?!category\/)/.test(u)).length).toBeGreaterThanOrEqual(3); // the made-up articles
  });

  it('each page (site pages, blog categories and articles) answers 200 with its own title and canonical, never a redirect to /login', async () => {
    const bad = [];
    for (const loc of pages) {
      const a = await answer(new URL(loc).pathname);
      const problems = pageProblems({ loc, status: a.status, location: a.location, html: a.html, homeTitle: HOME_TITLE });
      if (problems.length) bad.push(`${loc}: ${problems.join('; ')}`);
    }
    expect(bad).toEqual([]);
  });

  it('each city page in the cities sitemap answers 200 with its own title and canonical', async () => {
    const cities = locsOf(CITIES_XML);
    expect(cities).toHaveLength(CITIES.length);
    for (const loc of cities) {
      expect(CITY_SLUGS, loc).toContain(loc.split('/').pop());
      const a = await answer(new URL(loc).pathname);
      expect(pageProblems({ loc, status: a.status, location: a.location, html: a.html, homeTitle: HOME_TITLE }), loc).toEqual([]);
    }
  });

  it('/reports and /status have their own title and canonical too, and say noindex (kept out of search)', async () => {
    for (const p of ['/reports', '/status']) {
      const a = await answer(p);
      expect(a.status, p).toBe(200);
      expect(titleOf(a.html), p).toBe(`${metaFor(p).title} · Nm7`);
      expect(titleOf(a.html), p).not.toBe(HOME_TITLE);
      expect(a.html).toContain(`<link rel="canonical" href="${ORIGIN}${p}" />`);
      expect(a.html).toContain('<meta name="robots" content="noindex, follow" />');
    }
  });

  it('the check itself catches the home title, a wrong canonical, noindex and a redirect to /login', () => {
    const home = readFileSync(join(dist, 'index.html'), 'utf8');
    expect(pageProblems({ loc: `${ORIGIN}/grievance`, status: 200, html: home, homeTitle: HOME_TITLE }).join(' ')).toMatch(/home page's title.*canonical is https:\/\/nm7.si\/, not/);
    expect(pageProblems({ loc: `${ORIGIN}/`, status: 200, html: home, homeTitle: HOME_TITLE })).toEqual([]);
    expect(pageProblems({ loc: `${ORIGIN}/x`, status: 302, location: '/login?next=/x' })[0]).toMatch(/sign-in page/);
    expect(pageProblems({ loc: `${ORIGIN}/x`, status: 200, html: '<title>X</title><meta name="robots" content="noindex, follow" /><link rel="canonical" href="https://nm7.si/x" />' })).toEqual(['is "noindex" although the sitemap lists it']);
  });
});

describe('the live check (scripts/sitemap-smoke.mjs)', () => {
  it('checks every site page and a sample of the articles', () => {
    const locs = ['/', '/jobs', '/blog', '/blog/category/ats', ...Array.from({ length: 30 }, (_, i) => `/blog/post-${i}`)].map((p) => `${ORIGIN}${p}`);
    const picked = pickPages(locs, 5);
    expect(picked.slice(0, 4)).toEqual(locs.slice(0, 4));
    expect(picked).toHaveLength(9);
    expect(new Set(picked).size).toBe(9);
  });

  it('reads the sitemaps and pages with GETs only, and reports a page that fails', async () => {
    const methods = new Set();
    const site = {
      '/sitemap.xml': `<sitemapindex><sitemap><loc>${ORIGIN}/sitemap-pages.xml</loc></sitemap><sitemap><loc>${ORIGIN}/sitemap-cities.xml</loc></sitemap></sitemapindex>`,
      '/': '<title>Home</title><link rel="canonical" href="https://nm7.si/" />',
      '/sitemap-pages.xml': `<urlset><url><loc>${ORIGIN}/</loc></url><url><loc>${ORIGIN}/grievance</loc></url></urlset>`,
      '/sitemap-cities.xml': `<urlset><url><loc>${ORIGIN}/jobs/in/pune</loc></url></urlset>`,
      '/grievance': '<title>Home</title><link rel="canonical" href="https://nm7.si/" />',
      '/jobs/in/pune': '<title>Jobs in Pune · Nm7</title><link rel="canonical" href="https://nm7.si/jobs/in/pune" />',
    };
    const fetchImpl = async (url, init = {}) => {
      methods.add(init.method || 'GET');
      expect(init.redirect).toBe('manual');
      const body = site[new URL(url).pathname];
      return new Response(body ?? 'no', { status: body ? 200 : 404 });
    };
    const res = await run({ base: 'https://preview.test', blog: 2, delay: 200, fetchImpl, log: quiet });
    expect([...methods]).toEqual(['GET']);
    expect(res.checked).toBe(3);
    expect(res.failures.map((f) => f.loc)).toEqual([`${ORIGIN}/grievance`]);
  }, 20_000);
});
