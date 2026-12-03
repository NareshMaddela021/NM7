// Search landing pages (P5): the URL lists match the API's role families and cities and never catch a job page;
// the intro uses only the page's real numbers; the bot-ready HTML has title, meta, canonical, BreadcrumbList and
// ItemList; everything from the API is escaped; old city spellings answer 301; below the threshold 404 + noindex.
import { readFileSync } from 'node:fs';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { handle, landingPage, resetShellCache } from './botReady';
import { CITY_ALIASES, CITY_SLUGS, LEVEL_SLUGS, ROLE_SLUGS, VERCEL_SOURCES, isLandingSlug, landingDescription, landingIntro, landingJsonLd, landingTitle } from './landing';

const SHELL = readFileSync(new URL('../../../index.html', import.meta.url), 'utf8');
const UPDATED = Date.parse('2026-11-30T10:00:00Z');
const job = (i, over = {}) => ({ id: `j${i}`, slug: `data-analyst-acme-${String(i).padStart(6, 'a')}`, title: 'Data Analyst', displayTitle: 'Data Analyst', company: { name: 'Acme' }, locations: ['Bengaluru'], remote: false, experience: 'fresher', jobType: 'full_time', salary: null, ...over });
const PAGE = {
  path: '/jobs/data-analyst-in-bengaluru', kind: 'role_city', title: 'Data analyst jobs in Bengaluru', threshold: 5,
  role: { slug: 'data-analyst', label: 'Data analyst' }, city: { slug: 'bengaluru', name: 'Bengaluru' }, level: null,
  count: 37, companyCount: 12, companies: [{ name: 'Acme Analytics', count: 9 }, { name: 'Bluepeak', count: 4 }, { name: 'Zeta', count: 1 }],
  salary: { min: 18000, max: 52500, jobs: 14, period: 'monthly' },
  experience: [{ band: 'fresher', label: 'Fresher', count: 20 }, { band: '1_3', label: '1–3 years', count: 11 }, { band: 'not_stated', label: 'Experience not stated', count: 6 }],
  remote: 3, updatedAt: UPDATED,
  jobs: [job(1), job(2, { salary: { min: 300000, max: 450000, period: 'yearly' } }), job(3)],
  related: [{ path: '/jobs/data-analyst', title: 'Data analyst jobs', count: 80 }, { path: '/jobs/in/bengaluru', title: 'Jobs in Bengaluru', count: 400 }],
  breadcrumbs: [{ name: 'Jobs', path: '/jobs' }, { name: 'Jobs in Bengaluru', path: '/jobs/in/bengaluru' }, { name: 'Data analyst jobs in Bengaluru', path: '/jobs/data-analyst-in-bengaluru' }],
  searchUrl: '/jobs?q=Data+analyst&city=Bengaluru',
};

function fake(api) {
  return vi.fn(async (url) => {
    if (String(url).endsWith('/app-shell.html')) return new Response(SHELL, { status: 200 });
    if (typeof api === 'number') return new Response('{"error":{}}', { status: api });
    return new Response(JSON.stringify(api), { status: 200, headers: { 'Content-Type': 'application/json' } });
  });
}
const get = (slug, fetchImpl) => handle(new Request(`https://nm7.si/api/page?kind=landing&slug=${encodeURIComponent(slug)}`), { fetchImpl });
const ldOf = (html) => [...html.matchAll(/<script type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/g)].map((m) => JSON.parse(m[1]));

beforeEach(() => resetShellCache());

describe('URLs', () => {
  it('roles are the role families of the search words file, cities the API city list', () => {
    const terms = JSON.parse(readFileSync(new URL('../../../../backend/app/jobs/search_terms.json', import.meta.url), 'utf8'));
    expect(ROLE_SLUGS).toEqual(terms.families.map((f) => f.id.replace(/_/g, '-')));
    const parse = readFileSync(new URL('../../../../backend/app/jobsearch/parse.py', import.meta.url), 'utf8');
    const listed = parse.match(/CITIES = \(([\s\S]*?)\n\)/)[1].match(/"([^"]*)"/g).join('').replace(/"/g, '').split('|').filter(Boolean);
    const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-');
    const notPlaces = ['remote', 'work-from-home', 'wfh', 'hybrid', 'pan-india', 'anywhere-in-india'];
    for (const c of listed.map(slug).filter((s) => !notPlaces.includes(s))) expect(CITY_SLUGS.includes(c) || c in CITY_ALIASES, c).toBe(true);
    for (const [a, c] of Object.entries(CITY_ALIASES)) { expect(CITY_SLUGS).toContain(c); expect(CITY_SLUGS).not.toContain(a); }
  });

  it('vercel.json sends exactly the landing URLs to the landing function, before the job rewrite', () => {
    const v = JSON.parse(readFileSync(new URL('../../../vercel.json', import.meta.url), 'utf8'));
    const i = (src) => v.rewrites.findIndex((r) => r.source === src);
    expect(v.rewrites[i(VERCEL_SOURCES.city)].destination).toBe('/api/page?kind=landing&slug=in/:city');
    expect(v.rewrites[i(VERCEL_SOURCES.one)].destination).toBe('/api/page?kind=landing&slug=:slug');
    expect(i(VERCEL_SOURCES.one)).toBeLessThan(i('/jobs/:slug'));
    expect(v.rewrites[i('/sitemap-landing.xml')].destination).toMatch(/\/api\/public\/landing\/sitemap\.xml$/);
  });

  it('landing slugs vs job slugs: a job slug (always "-" + 6 hex) is never a landing page', () => {
    for (const s of ['data-analyst-in-bengaluru', 'fresher-in-hyderabad', 'internship-in-pune', 'customer-support', 'warehouse', 'in/hyderabad', 'data-analyst-in-bangalore']) expect(isLandingSlug(s), s).toBe(true);
    for (const s of ['python-developer-zensar-rpg-38deed', 'customer-support-executive-acme-abcdef', 'data-analyst-in-pune-abcdef', 'fresher', 'data-analyst-in-mars', '']) expect(isLandingSlug(s), s).toBe(false);
    const all = [...ROLE_SLUGS, ...ROLE_SLUGS.flatMap((r) => CITY_SLUGS.map((c) => `${r}-in-${c}`)), ...LEVEL_SLUGS.flatMap((l) => CITY_SLUGS.map((c) => `${l}-in-${c}`))];
    expect(all.filter((s) => /-[0-9a-f]{6}$/.test(s))).toEqual([]);
    expect(new Set(all).size).toBe(all.length); // no two pages share a URL
  });
});

describe('the intro', () => {
  it('says only the real numbers: count, companies, pay where stated, experience mix, remote, last updated', () => {
    const s = landingIntro(PAGE);
    expect(s[0]).toBe('There are 37 open data analyst jobs in Bengaluru on Nm7 right now, from 12 companies.');
    expect(s[1]).toBe('The most come from Acme Analytics (9) and Bluepeak (4).'); // a company with 1 job is not "the most"
    expect(s[2]).toBe('14 of them state the pay: from ₹18,000 to ₹52,500 a month.');
    expect(s[3]).toBe('Experience asked: Fresher (20), 1–3 years (11) and Experience not stated (6).');
    expect(s[4]).toBe('3 of them can be done from home.');
    expect(s[5]).toBe('Last updated 30 November 2026.');
    expect(landingTitle(PAGE)).toBe('Data analyst jobs in Bengaluru · 37 open · Nm7');
    expect(landingDescription(PAGE)).toBe(`${s[0]} ${s[1]}`);
  });

  it('leaves out a fact the data does not have (no pay stated, no remote job, one company)', () => {
    const s = landingIntro({ ...PAGE, title: 'Fresher jobs in Hyderabad', role: null, level: { slug: 'fresher', label: 'Fresher' }, city: { slug: 'hyderabad', name: 'Hyderabad' }, count: 6, companyCount: 1, companies: [{ name: 'Acme', count: 6 }], salary: null, remote: 0 });
    expect(s[0]).toBe('There are 6 open fresher jobs in Hyderabad on Nm7 right now, all from Acme.');
    expect(s.join(' ')).not.toMatch(/pay|from home|most come/);
    const city = landingIntro({ ...PAGE, kind: 'city', role: null, title: 'Jobs in Pune', city: { slug: 'pune', name: 'Pune' } });
    expect(city[0]).toMatch(/^There are 37 open jobs in Pune on Nm7/);
    const role = landingIntro({ ...PAGE, kind: 'role', role: { slug: 'bpo', label: 'BPO / call centre' }, city: null });
    expect(role[0]).toMatch(/^There are 37 open BPO \/ call centre jobs on Nm7/);
  });

  it('brand: the copy never calls Nm7 "Blinkit" (Blinkit the employer may appear as a company)', () => {
    const plain = [...landingIntro(PAGE), landingTitle(PAGE), landingDescription(PAGE)].join(' ');
    expect(plain).not.toMatch(/blinkit/i);
    const employer = { ...PAGE, companies: [{ name: 'Blinkit', count: 9 }, { name: 'Bluepeak', count: 4 }] };
    const text = landingIntro(employer).join(' ');
    expect(text.replace(/Blinkit \(9\)/, '')).not.toMatch(/blinkit/i); // only as the employer's name
    expect(text).not.toMatch(/Nm7[^.]*Blinkit for hiring/);
  });
});

describe('bot-ready HTML', () => {
  it('has the title, description, canonical, words, job links, related links, BreadcrumbList and ItemList', async () => {
    const res = await get('data-analyst-in-bengaluru', fake(PAGE));
    expect(res.status).toBe(200);
    const html = await res.text();
    expect(html).toContain('<title>Data analyst jobs in Bengaluru · 37 open · Nm7</title>');
    expect(html).toContain('<meta name="description" content="There are 37 open data analyst jobs in Bengaluru on Nm7 right now, from 12 companies.');
    expect(html).toContain('<link rel="canonical" href="https://nm7.si/jobs/data-analyst-in-bengaluru" />');
    expect(html).toContain('<meta name="robots" content="index, follow" />');
    expect(html).toContain('<h1>Data analyst jobs in Bengaluru</h1>');
    expect(html).toContain('<a href="/jobs/data-analyst-acme-aaaaa1">Data Analyst</a> · Acme · Bengaluru');
    expect(html).toContain('₹3,00,000–₹4,50,000 a year');
    expect(html).toContain('<a href="/jobs?q=Data+analyst&amp;city=Bengaluru">See all 37 on the job search</a>');
    expect(html).toContain('<a href="/jobs/in/bengaluru">Jobs in Bengaluru</a> (400)');
    const [crumbs, items] = ldOf(html);
    expect(crumbs['@type']).toBe('BreadcrumbList');
    expect(crumbs.itemListElement.map((c) => c.item)).toEqual(['https://nm7.si/jobs', 'https://nm7.si/jobs/in/bengaluru', 'https://nm7.si/jobs/data-analyst-in-bengaluru']);
    expect(items['@type']).toBe('ItemList');
    expect(items.numberOfItems).toBe(3);
    expect(items.itemListElement[0]).toEqual({ '@type': 'ListItem', position: 1, url: 'https://nm7.si/jobs/data-analyst-acme-aaaaa1', name: 'Data Analyst' });
  });

  it('escapes everything from the API, in the HTML and in the JSON-LD', async () => {
    const evil = '<script>alert(1)</script>';
    const d = { ...PAGE, companies: [{ name: `${evil}&Co`, count: 9 }], jobs: [job(1, { displayTitle: `Analyst ${evil}`, company: { name: '"><img src=x onerror=alert(1)>' } })], related: [{ path: '/jobs/x"onmouseover="alert(1)', title: evil, count: 5 }] };
    const html = await (await get('data-analyst-in-bengaluru', fake(d))).text();
    expect(html).not.toContain('<script>alert(1)');
    expect(html).not.toContain('<img src=x');
    expect(html).not.toContain('"onmouseover="');
    expect(html).toContain('&lt;script&gt;alert(1)&lt;/script&gt;&amp;Co (9)');
    for (const block of html.match(/<script type="application\/ld\+json"[^>]*>[\s\S]*?<\/script>/g)) expect(block.slice(0, -9)).not.toMatch(/<\/script/i);
    expect(ldOf(html)[1].itemListElement[0].name).toBe(`Analyst ${evil}`);
  });

  it('an old city spelling answers 301 to the one URL; the API is asked as typed', async () => {
    const f = fake({ redirect: '/jobs/in/bengaluru' });
    const res = await get('in/bangalore', f);
    expect(res.status).toBe(301);
    expect(res.headers.get('Location')).toBe('https://nm7.si/jobs/in/bengaluru');
    expect(String(f.mock.calls[1][0])).toMatch(/\/api\/public\/landing\?slug=in%2Fbangalore$/);
    expect(landingPage({ redirect: 'https://evil.example/' })).toBeNull(); // only our own /jobs/ paths
  });

  it('below the threshold (the API answers 404): 404 with noindex; a name that is not a page never asks the API', async () => {
    const res = await get('electrician-in-shimla', fake(404));
    expect(res.status).toBe(404);
    expect(res.headers.get('X-Robots-Tag')).toBe('noindex, follow');
    expect(await res.text()).toContain('<meta name="robots" content="noindex, follow" />');
    const f = fake(PAGE);
    expect((await get('nonsense-page', f)).status).toBe(404);
    expect(f.mock.calls.filter(([u]) => String(u).includes('/api/public/landing'))).toHaveLength(0);
  });

  it('the API is down: the plain shell, not indexed', async () => {
    const res = await get('in/hyderabad', fake(503));
    expect(res.status).toBe(200);
    expect(res.headers.get('X-Robots-Tag')).toBe('noindex, follow');
  });
});

describe('JSON-LD', () => {
  it('no jobs listed: only the BreadcrumbList', () => {
    expect(landingJsonLd({ ...PAGE, jobs: [] }).map((x) => x['@type'])).toEqual(['BreadcrumbList']);
  });
});
