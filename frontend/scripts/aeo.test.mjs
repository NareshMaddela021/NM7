// Round P4 (AI search / AEO): the sitewide and per-page JSON-LD shapes, robots.txt (AI search crawlers on public pages,
// AI training crawlers by Admin's setting, private paths closed to every bot in both states, sitemaps kept, served by
// a Vercel function with a fallback) and /llms.txt (every link it gives is a real route).
import { describe, expect, it } from 'vitest';
import { readFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  LOGO, ORIGIN, breadcrumbJsonLd, faqPageJsonLd, howToJsonLd, jsonForScript, jsonLdTags, organizationJsonLd, sameAsLinks, siteJsonLd, websiteJsonLd,
} from '../src/lib/structuredData.js';
import { companyBreadcrumbJsonLd, jobBreadcrumbJsonLd, salaryBreadcrumbJsonLd } from '../src/lib/pageJsonLd.js';
import { postJsonLd } from '../src/lib/blog/seo.js';
import { LEGAL } from '../src/lib/legal.js';
import { SOCIAL } from '../src/lib/social.js';
import { fromQuery } from '../src/lib/jobSearch.js';
import { withSiteJsonLd } from '../vite.config.js';
import { TAGLINE } from '../src/pages/newhome/content.js';
import { SEARCH_BOTS, SITEMAPS, TRAINING_BOTS, robotsTxt } from '../src/lib/robots.js';
import { readSetting, robotsResponse } from '../api/robots.js';

const root = resolve(import.meta.dirname, '..');
const read = (p) => readFileSync(resolve(root, p), 'utf8');

/* ---------- JSON-LD ---------- */

describe('sitewide Organization and WebSite JSON-LD', () => {
  it('Organization: the company facts from the legal page, the real logo, contact', () => {
    const o = organizationJsonLd();
    expect(o).toMatchObject({ '@context': 'https://schema.org', '@type': 'Organization', '@id': 'https://nm7.si/#organization', name: 'Nm7', legalName: 'AsuraaX AI Private Limited', url: 'https://nm7.si/', email: LEGAL.email });
    expect(o.legalName).toBe(LEGAL.company);
    expect(o.description).toMatch(/DPIIT-recognised startup/);
    expect(o.description).toMatch(/Bengaluru/);
    expect(o.logo.url).toBe(LOGO);
    expect(existsSync(resolve(root, 'public/logo-512.png'))).toBe(true);
    expect(o.address).toMatchObject({ '@type': 'PostalAddress', addressLocality: 'Bengaluru', addressRegion: 'Karnataka', addressCountry: 'IN' });
    expect(LEGAL.address).toContain(o.address.streetAddress); // the same registered office as the legal pages
    expect(LEGAL.address).toContain(o.address.postalCode);
  });

  it('sameAs only lists real footer profiles: none while the footer links are empty', () => {
    expect(sameAsLinks(SOCIAL)).toEqual(Object.values(SOCIAL).filter(Boolean));
    if (!Object.values(SOCIAL).some(Boolean)) expect(organizationJsonLd()).not.toHaveProperty('sameAs');
    const filled = organizationJsonLd({ social: { linkedin: 'https://www.linkedin.com/company/nm7', x: '', instagram: 'javascript:alert(1)', youtube: ' ' } });
    expect(filled.sameAs).toEqual(['https://www.linkedin.com/company/nm7']);
  });

  it('WebSite: a SearchAction on the real /jobs search URL (the page reads ?q=)', () => {
    const w = websiteJsonLd();
    expect(w).toMatchObject({ '@type': 'WebSite', url: 'https://nm7.si/', publisher: { '@id': 'https://nm7.si/#organization' } });
    const tpl = w.potentialAction.target.urlTemplate;
    expect(tpl).toBe('https://nm7.si/jobs?q={search_term_string}');
    expect(w.potentialAction['query-input']).toBe('required name=search_term_string');
    const url = new URL(tpl.replace('{search_term_string}', 'python developer'));
    expect(url.pathname).toBe('/jobs');
    expect(fromQuery(url.search).q).toBe('python developer');
  });

  it('the build puts both blocks in the raw HTML once (also on pages made from index.html)', () => {
    const html = '<html><head><title>x</title></head><body><div id="root"></div></body></html>';
    const out = withSiteJsonLd(html);
    expect(withSiteJsonLd(out)).toBe(out); // not doubled
    const blocks = [...out.matchAll(/<script type="application\/ld\+json" data-nm7-ld="site">([\s\S]*?)<\/script>/g)].map((m) => JSON.parse(m[1]));
    expect(blocks.map((b) => b['@type'])).toEqual(['Organization', 'WebSite']);
    expect(blocks).toEqual(siteJsonLd());
    expect(out.indexOf('ld+json')).toBeLessThan(out.indexOf('</head>'));
  });

  it('script-safe JSON: no way to close the script tag', () => {
    const s = jsonForScript({ a: '</script><script>alert(1)</script>', b: '<!--' });
    expect(s).not.toMatch(/<|>/);
    expect(JSON.parse(s)).toEqual({ a: '</script><script>alert(1)</script>', b: '<!--' });
    expect(jsonLdTags([null, { x: 1 }])).toBe('<script type="application/ld+json">{"x":1}</script>');
  });
});

describe('BreadcrumbList', () => {
  const valid = (b) => {
    expect(b['@type']).toBe('BreadcrumbList');
    b.itemListElement.forEach((it, i) => {
      expect(it).toMatchObject({ '@type': 'ListItem', position: i + 1 });
      expect(it.name.length).toBeGreaterThan(0);
      expect(it.item).toMatch(/^https:\/\/nm7\.si\//);
    });
    expect(b.itemListElement[0]).toMatchObject({ name: 'Home', item: 'https://nm7.si/' });
  };

  it('builder: absolute URLs, positions from 1, empty names dropped', () => {
    const b = breadcrumbJsonLd([['Home', '/'], ['', '/x'], ['Jobs', 'jobs'], ['Full', 'https://nm7.si/blog']]);
    valid(b);
    expect(b.itemListElement.map((i) => i.item)).toEqual(['https://nm7.si/', 'https://nm7.si/jobs', 'https://nm7.si/blog']);
  });

  it('job page: Home > Jobs > the job (the JobPosting itself stays in jobBoard.js)', () => {
    const b = jobBreadcrumbJsonLd({ slug: 'python-developer-zensar-rpg-38deed', title: 'Python Developer Pune', displayTitle: 'Python Developer' });
    valid(b);
    expect(b.itemListElement.map((i) => i.name)).toEqual(['Home', 'Jobs', 'Python Developer']);
    expect(b.itemListElement[2].item).toBe('https://nm7.si/jobs/python-developer-zensar-rpg-38deed');
    expect(jobBreadcrumbJsonLd(null)).toBeNull();
    expect(JSON.stringify(b)).not.toMatch(/JobPosting/);
  });

  it('company page and salary guide', () => {
    const c = companyBreadcrumbJsonLd({ name: 'Acme Analytics' }, 'acme-analytics');
    valid(c);
    expect(c.itemListElement[2]).toMatchObject({ name: 'Acme Analytics', item: 'https://nm7.si/companies/acme-analytics' });
    expect(companyBreadcrumbJsonLd(null, 'x')).toBeNull();
    valid(salaryBreadcrumbJsonLd(null));
    const s = salaryBreadcrumbJsonLd({ id: 'data-analyst', title: 'Data Analyst' });
    valid(s);
    expect(s.itemListElement.map((i) => i.name)).toEqual(['Home', 'Salary guide', 'Data Analyst']);
  });

  it('blog article: BlogPosting + BreadcrumbList, and FAQPage only from the article’s own FAQ', () => {
    const p = { slug: 'ats-resume', title: 'ATS resume guide', excerpt: 'How ATS reads a resume.', publishedAt: '2026-01-01', category: { slug: 'ats', name: 'ATS' } };
    const [post, crumbs, ...rest] = postJsonLd(p);
    expect(post['@type']).toBe('BlogPosting');
    valid(crumbs);
    expect(crumbs.itemListElement.map((i) => i.name)).toEqual(['Home', 'Blog', 'ATS', 'ATS resume guide']);
    expect(rest).toEqual([]); // no FAQ in the article: no FAQPage invented
    const withFaq = postJsonLd({ ...p, faq: [{ question: 'Is it free?', answer: 'Yes, the scan is free.' }] });
    expect(withFaq[2]).toMatchObject({ '@type': 'FAQPage', mainEntity: [{ '@type': 'Question', name: 'Is it free?', acceptedAnswer: { '@type': 'Answer', text: 'Yes, the scan is free.' } }] });
  });
});

describe('FAQPage and HowTo only from content that exists', () => {
  it('FAQPage: null without Q&A; blank pairs dropped', () => {
    expect(faqPageJsonLd([])).toBeNull();
    expect(faqPageJsonLd([['', 'a'], ['q', ' ']])).toBeNull();
    const f = faqPageJsonLd([['Is posting a job free?', 'Yes. Verified companies post jobs free.'], ['', 'x']]);
    expect(f.mainEntity).toHaveLength(1);
    expect(f.mainEntity[0]).toMatchObject({ '@type': 'Question', name: 'Is posting a job free?', acceptedAnswer: { '@type': 'Answer' } });
  });
  it('HowTo: needs a name and at least 2 real steps', () => {
    expect(howToJsonLd('Sign up', [['Email check', 'Confirm your work email.']])).toBeNull();
    expect(howToJsonLd('', [['a', 'b'], ['c', 'd']])).toBeNull();
    const h = howToJsonLd('Sign up your company', [['Company details', 'Name and website.'], ['Registration', 'GSTIN or CIN.']]);
    expect(h.step.map((s) => [s['@type'], s.position, s.name])).toEqual([['HowToStep', 1, 'Company details'], ['HowToStep', 2, 'Registration']]);
  });
});

/* ---------- robots.txt ---------- */

/** robots.txt -> { groups: [{ agents, rules: [[allow, path]] }], sitemaps } (RFC 9309). */
function parseRobots(text) {
  const groups = [];
  const sitemaps = [];
  let cur = null;
  let lastWasAgent = false;
  for (const raw of text.split('\n')) {
    const line = raw.replace(/#.*/, '').trim();
    if (!line) continue;
    const [k, ...v] = line.split(':');
    const key = k.trim().toLowerCase();
    const val = v.join(':').trim();
    if (key === 'user-agent') {
      if (!lastWasAgent) { cur = { agents: [], rules: [] }; groups.push(cur); }
      cur.agents.push(val.toLowerCase());
      lastWasAgent = true;
    } else {
      lastWasAgent = false;
      if (key === 'allow' || key === 'disallow') cur.rules.push([key === 'allow', val]);
      else if (key === 'sitemap') sitemaps.push(val);
    }
  }
  return { groups, sitemaps };
}
const toRe = (p) => {
  const end = p.endsWith('$');
  const body = (end ? p.slice(0, -1) : p).replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*');
  return new RegExp(`^${body}${end ? '$' : ''}`);
};
/** Google's rule: the group for the most specific agent (else *), the longest matching rule wins, Allow wins ties. */
function allowed(robots, agent, path) {
  const g = robots.groups.find((x) => x.agents.includes(agent.toLowerCase())) || robots.groups.find((x) => x.agents.includes('*'));
  let best = null;
  for (const [allow, p] of g.rules) {
    if (!p || !toRe(p).test(path)) continue;
    if (!best || p.length > best[1].length || (p.length === best[1].length && allow)) best = [allow, p];
  }
  return best ? best[0] : true;
}

const PRIVATE = ['/me', '/me/jobs', '/me/simple', '/admin', '/admin/orders', '/api/jobs', '/api/public/crawlers', '/company', '/company/jobs', '/org', '/org/abc/dashboard', '/partner', '/partner/home',
  '/expert', '/expert/orders', '/checkout', '/orders/1', '/editor', '/r/someone', '/recruiter', '/recruiter/tok', '/join/abc', '/groups/stop', '/checkin', '/continue',
  '/review/org1', '/college-group/1', '/alumni/join/t', '/verify/t', '/hire/walkin/t', '/auto-apply/confirm', '/stop-alerts', '/reference', '/welcome', '/login', '/signup', '/signup/company', '/forgot-password'];
const PUBLIC = ['/', '/jobs', '/jobs?q=python', '/jobs/python-developer-zensar-rpg-38deed', '/companies/acme', '/salaries', '/salaries/data-analyst', '/blog', '/blog/ats-resume', '/blog/category/ats', '/pricing', '/for-companies',
  '/for-orgs', '/partners', '/builder', '/templates', '/linkedin', '/contact', '/terms', '/privacy', '/refund-policy', '/delivery-policy', '/expert-terms', '/company-terms', '/accessibility', '/status',
  '/llms.txt', '/sitemap.xml', '/media/hero.webp', '/og-image.png', '/logo-512.png',
  '/demo/apply/framed-portal', '/start/x', '/verified/t']; // the last three send their own noindex header: crawlable to read it
const SEARCH = ['*', 'Googlebot', 'OAI-SearchBot', 'ChatGPT-User', 'PerplexityBot', 'Perplexity-User', 'Claude-SearchBot', 'Claude-User', 'Bingbot'];
const TRAINING = ['GPTBot', 'ClaudeBot', 'Google-Extended', 'CCBot', 'Applebot-Extended'];

describe.each([true, false])('robots.txt with "Allow AI training crawlers" %s', (aiTraining) => {
  const text = robotsTxt({ aiTraining });
  const robots = parseRobots(text);

  it('names every AI search and training crawler in its own group', () => {
    expect(SEARCH_BOTS).toEqual(SEARCH.slice(2));
    expect(TRAINING_BOTS).toEqual(TRAINING);
    [...SEARCH.slice(2), ...TRAINING].forEach((a) => expect(robots.groups.some((g) => g.agents.includes(a.toLowerCase())), a).toBe(true));
  });
  it.each([...SEARCH, ...TRAINING])('%s: private paths blocked', (bot) => {
    PRIVATE.forEach((p) => expect(allowed(robots, bot, p), `${bot} ${p}`).toBe(false));
  });
  it.each(SEARCH)('%s: public pages allowed', (bot) => {
    PUBLIC.forEach((p) => expect(allowed(robots, bot, p), `${bot} ${p}`).toBe(true));
  });
  it.each(TRAINING)(`%s: public pages ${aiTraining ? 'allowed' : 'blocked'}`, (bot) => {
    PUBLIC.forEach((p) => expect(allowed(robots, bot, p), `${bot} ${p}`).toBe(aiTraining));
  });
  it('the * and search groups have the same rules (a named bot ignores the * group)', () => {
    const star = robots.groups.find((g) => g.agents.includes('*'));
    const search = robots.groups.find((g) => g.agents.includes('oai-searchbot'));
    expect(search.rules).toEqual(star.rules);
    const train = robots.groups.find((g) => g.agents.includes('gptbot'));
    expect(train.rules).toEqual(aiTraining ? star.rules : [[false, '/']]);
    expect(text).toContain(`"Allow AI training crawlers" is ${aiTraining ? 'ON' : 'OFF'}`);
  });
  it('keeps the sitemap lines (on nm7.si, the main sitemap first)', () => {
    expect(robots.sitemaps).toEqual(SITEMAPS);
    expect(robots.sitemaps[0]).toBe('https://nm7.si/sitemap.xml');
    robots.sitemaps.forEach((u) => expect(u).toMatch(/^https:\/\/nm7\.si\/sitemap[\w-]*\.xml$/));
  });
});

describe('robots.txt is served by a Vercel function from the Admin setting, with a fallback', () => {
  const vercel = JSON.parse(read('vercel.json'));
  const ok = (body) => async () => ({ ok: true, json: async () => body });

  it('vercel.json sends /robots.txt to the function and no static file shadows it', () => {
    expect(vercel.rewrites[0]).toEqual({ source: '/robots.txt', destination: '/api/robots' });
    expect(existsSync(resolve(root, 'public/robots.txt'))).toBe(false);
    expect(existsSync(resolve(root, 'api/robots.js'))).toBe(true);
  });
  it('setting OFF from the API: training crawlers blocked; cached at the CDN', async () => {
    const r = await robotsResponse({ fetchImpl: ok({ aiTraining: false }) });
    expect(r.status).toBe(200);
    expect(r.headers.get('content-type')).toMatch(/^text\/plain/);
    expect(r.headers.get('cache-control')).toMatch(/s-maxage=600/);
    expect(await r.text()).toBe(robotsTxt({ aiTraining: false }));
  });
  it('setting ON from the API: training crawlers allowed', async () => {
    expect(await (await robotsResponse({ fetchImpl: ok({ aiTraining: true }) })).text()).toBe(robotsTxt({ aiTraining: true }));
  });
  it.each([
    ['API down', async () => { throw new Error('ECONNREFUSED'); }],
    ['API error', async () => ({ ok: false, status: 503, json: async () => ({}) })],
    ['bad JSON', async () => ({ ok: true, json: async () => { throw new Error('bad'); } })],
    ['odd value', ok({ aiTraining: 'no' })],
  ])('%s: the fallback (training allowed, private paths closed), still 200', async (_, fetchImpl) => {
    const r = await robotsResponse({ fetchImpl });
    expect(r.status).toBe(200);
    const text = await r.text();
    expect(text).toBe(robotsTxt());
    const robots = parseRobots(text);
    PRIVATE.forEach((p) => expect(allowed(robots, 'GPTBot', p)).toBe(false));
  });
  it('a slow API (sleeping server) times out to the fallback quickly', async () => {
    const hang = (_, { signal }) => new Promise((_r, rej) => signal.addEventListener('abort', () => rej(new Error('aborted'))));
    const t = Date.now();
    expect(await readSetting({ fetchImpl: hang, timeoutMs: 50 })).toEqual({ aiTraining: true, source: 'fallback' });
    expect(Date.now() - t).toBeLessThan(1000);
  });
  it('asks the public API endpoint', async () => {
    let url = '';
    await readSetting({ fetchImpl: async (u) => { url = u; return { ok: true, json: async () => ({ aiTraining: true }) }; }, base: 'https://api.example' });
    expect(url).toBe('https://api.example/api/public/crawlers');
  });
});

/* ---------- llms.txt ---------- */

describe('llms.txt', () => {
  const text = read('public/llms.txt');
  const vercel = JSON.parse(read('vercel.json'));
  const app = read('src/App.jsx');
  const links = [...text.matchAll(/\]\((https:\/\/nm7\.si[^)\s]*)\)/g)].map((m) => new URL(m[1]));

  /** A path Vercel serves: a public file, the home page, or a rewrite source (":param", ":param(regex)" and "(a|b)" patterns). */
  const served = (path) => {
    if (path === '/') return true;
    if (existsSync(resolve(root, `public${path}`)) && !path.endsWith('/')) return true;
    if (path === '/sitemap.xml') return read('scripts/sitemaps.mjs').includes('SITEMAP.index'); // the index, written by the build
    return vercel.rewrites.some(({ source }) => new RegExp(`^${source.replace(/(?<!\?):\w+(?=\()/g, '').replace(/(?<!\?):\w+\*/g, '.*').replace(/(?<!\?):\w+/g, '[^/]+')}$`).test(path));
  };
  const routed = (path) => path === '/' || app.includes(`path="${path}"`) || /\.xml$/.test(path);

  it('says what Nm7 is, who it is for, and how to reach it', () => {
    expect(text.startsWith('# Nm7\n')).toBe(true);
    expect(text).toMatch(/^> Nm7 \(nm7\.si\) is a hiring and career platform for India/m);
    expect(text).toContain('AsuraaX AI Private Limited');
    expect(text).toContain('DPIIT-recognised');
    expect(text).toContain(`Email: ${LEGAL.email}`);
    expect(text).toMatch(/## Sitemaps/);
    ['/sitemap.xml', '/sitemap-jobs.xml', '/sitemap-salaries.xml'].forEach((s) => expect(links.map((u) => u.pathname)).toContain(s));
  });

  it('has the key public pages', () => {
    ['/', '/jobs', '/for-companies', '/for-orgs', '/pricing', '/blog', '/contact', '/privacy'].forEach((p) => expect(links.map((u) => u.pathname), p).toContain(p));
  });

  it('every link is a real route that Vercel serves and robots.txt lets bots read', () => {
    const robots = parseRobots(robotsTxt());
    expect(links.length).toBeGreaterThan(15);
    links.forEach((u) => {
      expect(u.origin).toBe(ORIGIN);
      expect(served(u.pathname), `served ${u.pathname}`).toBe(true);
      expect(routed(u.pathname), `app route ${u.pathname}`).toBe(true);
      ['*', 'GPTBot', 'ClaudeBot', 'PerplexityBot'].forEach((b) => expect(allowed(robots, b, u.pathname), `${b} ${u.pathname}`).toBe(true));
    });
  });

  it('the jobs search pattern matches the WebSite SearchAction', () => {
    expect(text).toContain('https://nm7.si/jobs?q={query}');
    expect(websiteJsonLd().potentialAction.target.urlTemplate.split('?')[0]).toBe('https://nm7.si/jobs');
  });
});

/* ---------- the brand line ---------- */

describe('the tagline is "Blink-it for hiring", never "Blinkit"', () => {
  const NEW_COPY = ['public/llms.txt', 'src/lib/structuredData.js', 'src/lib/pageJsonLd.js', 'src/lib/robots.js', 'api/robots.js', 'src/pages/newhome/tagline.js'];
  it('llms.txt and the Organization JSON-LD use the TAGLINE constant', () => {
    expect(TAGLINE).toBe('Blink-it for hiring');
    expect(read('public/llms.txt')).toContain(TAGLINE);
    const o = organizationJsonLd();
    expect(o.slogan).toBe(TAGLINE);
    expect(o.description).toContain(TAGLINE);
  });
  it('no new copy says "Blinkit"', () => {
    NEW_COPY.forEach((f) => expect(read(f), f).not.toMatch(/blinkit/i));
    const out = [JSON.stringify(siteJsonLd()), robotsTxt({ aiTraining: true }), robotsTxt({ aiTraining: false }), withSiteJsonLd('<head></head>')].join('\n');
    expect(out).not.toMatch(/blinkit/i);
    ['jobs.sub', 'co.sub', 'orgs.hero.lead'].forEach((k) => expect(JSON.parse(read('src/i18n/pages.json')).en[k]).not.toMatch(/blinkit/i));
  });
});
