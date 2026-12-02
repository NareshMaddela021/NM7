// Bot-ready first HTML (api/page.js -> src/lib/seo/botReady.js): real head tags, the full job text and Google
// JobPosting data in the HTML; closed jobs 410 + noindex; everything from the API escaped; no private data.
import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { CACHE, handle, jobPage, resetShellCache, salaryPage } from './botReady';
import { jobPostingProblems, jobPostingWarnings } from './jobPosting';

const SHELL = readFileSync(new URL('../../../index.html', import.meta.url), 'utf8');
const NOW = Date.parse('2026-12-01T06:00:00Z');
const JOB = {
  id: 'job_123', slug: 'python-developer-zensar-rpg-38deed', title: 'Python Developer - Pune', displayTitle: 'Python Developer',
  company: { name: 'Zensar', website: 'https://www.zensar.com', logo: '' }, locations: ['Pune', 'Bengaluru'], remote: false,
  workType: 'onsite', jobType: 'full_time', experience: '3_5', salary: { min: 600000, max: 900000, period: 'yearly' },
  education: 'B.Tech', skills: ['Python', 'Django'], status: 'active', postedAt: Date.parse('2026-11-20T04:00:00Z'),
  closesAt: Date.parse('2026-12-20T18:29:59Z'), apply: { method: 'link', url: 'https://careers.example/1' },
  description: 'Build APIs in Python.\nUse Django & SQL.\n\nWork with a friendly team in Pune.',
  similar: [], moreFromCompany: [], matchState: 'signed_out',
};

/** fetch stand-in: the shell from the site, the API's answer from `api` (an object, a status, or a function). */
function fake(api) {
  const calls = [];
  const fn = vi.fn(async (url, init = {}) => {
    calls.push({ url: String(url), init });
    if (String(url).endsWith('/app-shell.html')) return new Response(SHELL, { status: 200 });
    if (typeof api === 'function') return api(url, init);
    if (typeof api === 'number') return new Response('{"detail":"x"}', { status: api });
    return new Response(JSON.stringify(api), { status: 200, headers: { 'Content-Type': 'application/json' } });
  });
  fn.calls = calls;
  return fn;
}
const get = (q, fetchImpl, env = {}, headers = {}) => handle(new Request(`https://nm7.si/api/page?${q}`, { headers }), { fetchImpl, env, now: NOW });
const ldOf = (html) => [...html.matchAll(/<script type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/g)].map((m) => JSON.parse(m[1]));

beforeEach(() => resetShellCache());
afterEach(() => vi.restoreAllMocks());

describe('an open job', () => {
  it('first HTML has the real title, description, canonical, full job text and valid JobPosting', async () => {
    const f = fake(JOB);
    const res = await get(`kind=job&slug=${JOB.slug}`, f);
    expect(res.status).toBe(200);
    expect(res.headers.get('Cache-Control')).toBe(CACHE.ok);
    expect(res.headers.get('Cache-Control')).toMatch(/s-maxage=\d+, stale-while-revalidate=\d+/);
    expect(res.headers.get('X-Robots-Tag')).toBeNull();
    const html = await res.text();
    expect(html).toContain('<title>Python Developer · Zensar · Nm7</title>');
    expect(html).toContain('<meta name="robots" content="index, follow" />');
    expect(html).toContain(`<link rel="canonical" href="https://nm7.si/jobs/${JOB.slug}" />`);
    expect(html).toMatch(/<meta name="description" content="Python Developer at Zensar, Pune, Bengaluru\. Build APIs/);
    expect(html.match(/<title>/g)).toHaveLength(1); // the home page's title is gone
    expect(html).not.toContain('Hire in 60 minutes');
    // the whole job text, in the HTML (escaped)
    expect(html).toContain('Build APIs in Python.<br>Use Django &amp; SQL.');
    expect(html).toContain('Work with a friendly team in Pune.');
    expect(html).toContain('<h1>Python Developer</h1>');
    // the app still starts as usual
    expect(html).toContain('<script type="module" src="/src/main.jsx"></script>');
    expect(html).toContain('<div id="root"><div class="nm7-ssr">');
    expect(html).toContain('@media (scripting:none){.nm7-ssr{display:block}}');
    const [ld, ...more] = ldOf(html);
    expect(more).toHaveLength(0);
    expect(html).toContain('data-nm7="jobposting"'); // the app replaces this block instead of adding a second
    expect(jobPostingProblems(ld)).toEqual([]);
    expect(jobPostingWarnings(ld)).toEqual([]);
    expect(ld).toMatchObject({
      '@type': 'JobPosting', title: 'Python Developer', datePosted: '2026-11-20T04:00:00.000Z', validThrough: '2026-12-20T18:29:59.000Z',
      employmentType: 'FULL_TIME', directApply: false, identifier: { '@type': 'PropertyValue', name: 'Nm7', value: 'job_123' },
      hiringOrganization: { '@type': 'Organization', name: 'Zensar', sameAs: 'https://www.zensar.com' },
      baseSalary: { '@type': 'MonetaryAmount', currency: 'INR', value: { minValue: 600000, maxValue: 900000, unitText: 'YEAR' } },
    });
    expect(ld.jobLocation[0].address).toEqual({ '@type': 'PostalAddress', addressLocality: 'Pune', addressRegion: 'Maharashtra', addressCountry: 'IN' });
    expect(ld.jobLocation[1].address.addressRegion).toBe('Karnataka');
  });

  it('remote job: TELECOMMUTE + applicantLocationRequirements; no salary -> no baseSalary', async () => {
    const res = await get('kind=job&slug=r-1', fake({ ...JOB, slug: 'r-1', locations: [], remote: true, salary: null }));
    const [ld] = ldOf(await res.text());
    expect(jobPostingProblems(ld)).toEqual([]);
    expect(ld).toMatchObject({ jobLocationType: 'TELECOMMUTE', applicantLocationRequirements: { '@type': 'Country', name: 'India' } });
    expect(ld.baseSalary).toBeUndefined();
    expect(ld.jobLocation).toBeUndefined();
  });

  it('asks the API signed out: no cookie or token is passed on, and nothing private is in the page', async () => {
    const f = fake({ ...JOB, application: { status: 'applied' }, apply: { method: 'email', url: '' }, email: 'hr@secret.example' });
    const res = await get(`kind=job&slug=${JOB.slug}`, f, {}, { Cookie: 'nm7_session=abc', Authorization: 'Bearer t' });
    const api = f.calls.find((c) => c.url.includes('/api/jobs/'));
    expect(api.url).toBe(`https://nm7-api.onrender.com/api/jobs/${JOB.slug}`);
    const sent = new Headers(api.init.headers || {});
    expect(sent.get('cookie')).toBeNull();
    expect(sent.get('authorization')).toBeNull();
    expect(api.init.credentials).toBeUndefined();
    const html = await res.text();
    expect(html).not.toContain('hr@secret.example');
    expect(html).not.toContain('applied');
  });

  it('reads the API from NM7_API_BASE when set', async () => {
    const f = fake(JOB);
    await get(`kind=job&slug=${JOB.slug}`, f, { NM7_API_BASE: 'https://api.nm7.si/' });
    expect(f.calls.some((c) => c.url === `https://api.nm7.si/api/jobs/${JOB.slug}`)).toBe(true);
  });
});

describe('closed, expired and missing jobs', () => {
  it('a closed job answers 410 Gone, noindex, "this job has closed", and no JobPosting', async () => {
    const res = await get(`kind=job&slug=${JOB.slug}`, fake({ ...JOB, status: 'closed' }));
    expect(res.status).toBe(410);
    expect(res.headers.get('X-Robots-Tag')).toBe('noindex, follow');
    expect(res.headers.get('Cache-Control')).toBe(CACHE.gone);
    const html = await res.text();
    expect(html).toContain('<meta name="robots" content="noindex, follow" />');
    expect(html).toContain('This job has closed');
    expect(html).toContain('<title>Closed: Python Developer · Zensar · Nm7</title>');
    expect(ldOf(html)).toEqual([]);
  });

  it('an active job past its closing date is expired: 410 too', async () => {
    const res = await get(`kind=job&slug=${JOB.slug}`, fake({ ...JOB, closesAt: NOW - 1000 }));
    expect(res.status).toBe(410);
    expect(ldOf(await res.text())).toEqual([]);
  });

  it('a job the API does not know: 404, noindex', async () => {
    const res = await get('kind=job&slug=nope-1', fake(404));
    expect(res.status).toBe(404);
    expect(res.headers.get('X-Robots-Tag')).toBe('noindex, follow');
    expect(await res.text()).toContain('This job isn’t on Nm7 any more');
  });

  it('a slug that is not a slug never reaches the API', async () => {
    const f = fake(JOB);
    const res = await get(`kind=job&slug=${encodeURIComponent('../admin<script>')}`, f);
    expect(res.status).toBe(404);
    expect(f.calls.some((c) => c.url.includes('/api/jobs/'))).toBe(false);
    expect(await res.text()).not.toContain('<script>');
  });
});

describe('HTML escaping (job text is never HTML)', () => {
  const EVIL = {
    ...JOB,
    displayTitle: '</title><script>alert(1)</script>',
    company: { name: 'Acme"><img src=x onerror=alert(2)>', website: 'javascript:alert(3)', logo: 'data:image/png;base64,AAAA' },
    description: '<img src=x onerror=alert(4)></script><script>alert(5)</script> costs $& and $\' and $1   end',
    skills: ['<b>bold</b>'],
    locations: ['<svg onload=alert(6)>'],
  };
  it('no tag from the API reaches the page, and the JSON-LD cannot close its script', async () => {
    const res = await get(`kind=job&slug=${JOB.slug}`, fake(EVIL));
    const html = await res.text();
    expect(html).not.toMatch(/<script>alert/);
    expect(html).not.toMatch(/<img src=x/);
    expect(html).not.toMatch(/<svg/);
    expect(html).not.toContain('<b>bold</b>');
    expect(html).not.toContain('javascript:alert');
    expect(html).toContain('&lt;/title&gt;&lt;script&gt;alert(1)&lt;/script&gt;');
    expect(html).toContain("costs $&amp; and $' and $1"); // "$&" and "$'" are not replacement patterns here
    const blocks = [...html.matchAll(/<script type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
    expect(blocks).toHaveLength(1);
    expect(blocks[0]).not.toMatch(/<|>/);
    const ld = JSON.parse(blocks[0]);
    expect(ld.title).toBe('</title><script>alert(1)</script>'); // the data is intact, only encoded
    expect(ld.hiringOrganization.sameAs).toBeUndefined(); // not an https link
    expect(ld.hiringOrganization.logo).toBeUndefined(); // a data: logo is not a crawlable image
    // the page still has exactly one <title> and the app's script
    expect(html.match(/<title>/g)).toHaveLength(1);
    expect(html).toContain('src="/src/main.jsx"');
  });
});

describe('when things go wrong', () => {
  it('the API is down or slow: the plain app shell, as before, with a short cache', async () => {
    for (const api of [500, () => Promise.reject(new Error('timeout'))]) {
      resetShellCache();
      const res = await get(`kind=job&slug=${JOB.slug}`, fake(api));
      expect(res.status).toBe(200);
      expect(res.headers.get('Cache-Control')).toBe(CACHE.fallback);
      const html = await res.text();
      expect(html).toContain('<title>Job · Nm7</title>');
      expect(html).toContain('<div id="root"></div>');
      expect(ldOf(html)).toEqual([]);
    }
  });

  it('the off switch (BOT_READY_PAGES=off) sends the plain shell without asking the API', async () => {
    const f = fake(JOB);
    const res = await get(`kind=job&slug=${JOB.slug}`, f, { BOT_READY_PAGES: 'off' });
    expect(res.status).toBe(200);
    expect(f.calls.some((c) => c.url.includes('/api/jobs/'))).toBe(false);
  });

  it('no app shell: a small page that tries again, never cached', async () => {
    const res = await handle(new Request('https://nm7.si/api/page?kind=job&slug=a-1'), { fetchImpl: async () => new Response('nope', { status: 401 }), now: NOW });
    expect(res.status).toBe(503);
    expect(res.headers.get('Cache-Control')).toBe('no-store');
  });
});

describe('company and salary pages', () => {
  const CO = { slug: 'acme', name: 'Acme Analytics', about: 'We build dashboards.', website: 'https://acme.example', industry: 'IT', kind: 'company', logo: '', trust: 'verified', jobs: [{ ...JOB, description: undefined }] };
  it('company: title, canonical, about, open jobs as links, Organization JSON-LD', async () => {
    const f = fake(CO);
    const res = await get('kind=company&slug=acme', f);
    expect(res.status).toBe(200);
    expect(f.calls.some((c) => c.url.endsWith('/api/companies/acme'))).toBe(true);
    const html = await res.text();
    expect(html).toContain('<title>Jobs at Acme Analytics · Nm7</title>');
    expect(html).toContain('<link rel="canonical" href="https://nm7.si/companies/acme" />');
    expect(html).toContain('We build dashboards.');
    expect(html).toContain(`<a href="/jobs/${JOB.slug}">Python Developer</a>`);
    expect(ldOf(html)[0]).toMatchObject({ '@type': 'Organization', name: 'Acme Analytics', sameAs: 'https://acme.example' });
  });

  const GUIDE = { minJobs: 20, days: 90, visible: true, roles: [
    { id: 'data-analyst', title: 'Data Analyst', domain: 'Data', ready: true, levels: { start: { min: 22500, max: 27000, jobs: 31, days: 90, city: '' } } },
    { id: 'tester', title: 'Software Tester', domain: 'IT', ready: false, levels: {} },
  ] };
  it('salary guide: indexed while shown, with each role and its ranges in the HTML', async () => {
    const res = await get('kind=salaries', fake(GUIDE));
    const html = await res.text();
    expect(res.status).toBe(200);
    expect(html).toContain('<title>Salary guide for freshers and experienced job seekers · Nm7</title>');
    expect(html).toContain('<meta name="robots" content="index, follow" />');
    expect(html).toContain('₹22,500–₹27,000 a month across India · based on 31 jobs');
    expect(html).toContain('<a href="/salaries/tester">Software Tester</a>');
  });
  it('one role: its own title; noindex while it lacks data or the guide is hidden; unknown role 404', async () => {
    expect(salaryPage(GUIDE, 'data-analyst').meta).toMatchObject({ title: 'Data Analyst salary for freshers in India · Nm7', noindex: false, canonical: 'https://nm7.si/salaries/data-analyst' });
    expect(salaryPage(GUIDE, 'tester').meta.noindex).toBe(true);
    expect(salaryPage({ ...GUIDE, visible: false }).meta.noindex).toBe(true);
    const res = await get('kind=salaries&slug=astronaut', fake(GUIDE));
    expect(res.status).toBe(404);
  });
});

describe('jobPage()', () => {
  it('builds the same JobPosting the app adds (one source: src/lib/seo/jobPosting.js)', async () => {
    const { jobPostingJsonLd } = await import('../jobBoard');
    expect(jobPage(JOB, NOW).jsonLd[0]).toEqual(jobPostingJsonLd(JOB, 'https://nm7.si', NOW));
  });
});
