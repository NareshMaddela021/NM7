// The share images (Open Graph / Twitter cards): every public page's head has the full set of tags, the images are
// 1200 x 630 PNG under 300 KB, the per-job card falls back to the default image for a missing or closed job, text from
// outside is escaped and shortened, and the brand is spelled "Blink-it for hiring".
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { page } from './page.js';
import { companyPage, jobPage, salaryPage } from './botReady.js';
import { OG_FILES, OG_HEIGHT, OG_WIDTH, card, cleanText, fitHeadline, jobCard, roundedCount, countFoot } from './ogCard.js';
import { OG_ALTS, imageKeyFor, staticCard, staticImage } from './ogStatic.js';
import { handleOg, jobCardData, resetFontCache, slugOf } from './ogImage.js';
import { listMeta, postMeta } from '../blog/seo.js';
import { staticMeta, STATIC_ROUTES } from '../../../scripts/prerender-static.mjs';
import { TAGLINE } from '../../pages/newhome/content.js';
import { liveJobCount } from '../../../scripts/og-images.mjs';

const ROOT = new URL('../../../', import.meta.url).pathname;
const PUBLIC = join(ROOT, 'public');
const MAX_BYTES = 300 * 1024;
const SHELL = '<!doctype html><html lang="en"><head><meta charset="UTF-8" /><title>x</title></head><body><div id="root"></div></body></html>';

/** [width, height] from a PNG's IHDR chunk. */
const pngSize = (b) => {
  const u = new Uint8Array(b);
  expect([...u.slice(0, 8)]).toEqual([137, 80, 78, 71, 13, 10, 26, 10]);
  const v = new DataView(u.buffer, u.byteOffset);
  return [v.getUint32(16), v.getUint32(20)];
};

const TAGS = ['og:title', 'og:description', 'og:url', 'og:type', 'og:site_name', 'og:image', 'og:image:width', 'og:image:height', 'og:image:alt', 'og:image:type'];
const TWITTER = ['twitter:card', 'twitter:title', 'twitter:description', 'twitter:image', 'twitter:image:alt'];
/** Checks the whole OpenGraph / Twitter set; returns the og:image URL. */
function expectFullSet(html, label = '') {
  const get = (attr, name) => html.match(new RegExp(`<meta ${attr}="${name.replace(/[.:]/g, '\\$&')}" content="([^"]*)"`))?.[1];
  for (const t of TAGS) expect(get('property', t), `${label} ${t}`).toBeTruthy();
  for (const t of TWITTER) expect(get('name', t), `${label} ${t}`).toBeTruthy();
  for (const t of [...TAGS, ...TWITTER]) expect(html.split(`"${t}"`).length - 1, `${label} one ${t}`).toBe(1);
  expect(get('property', 'og:image')).toMatch(/^https:\/\/nm7\.si\/.+\.png$/);
  expect(get('name', 'twitter:image')).toBe(get('property', 'og:image'));
  expect(get('property', 'og:image:width')).toBe('1200');
  expect(get('property', 'og:image:height')).toBe('630');
  expect(get('property', 'og:image:type')).toBe('image/png');
  expect(get('name', 'twitter:card')).toBe('summary_large_image');
  return get('property', 'og:image');
}

const job = (over = {}) => ({
  slug: 'python-developer-acme-1a2b3c', title: 'Python Developer', company: { name: 'Acme' }, locations: ['Pune'], experience: '1_3',
  jobType: 'full_time', status: 'active', description: 'Build things.', postedAt: Date.parse('2026-11-20'), ...over,
});

describe('every public page head has the full OpenGraph / Twitter set', () => {
  it('the home page (index.html, also the shell of every other page)', () => {
    const html = readFileSync(join(ROOT, 'index.html'), 'utf8');
    expect(expectFullSet(html, 'home')).toBe('https://nm7.si/og-home-v2.png');
    expect(html).toContain(`content="Nm7, ${TAGLINE}. Hire in 60 minutes. Get hired fast."`);
  });
  it('each pre-rendered static route, with its own image', () => {
    for (const route of STATIC_ROUTES) {
      const img = expectFullSet(page(SHELL, staticMeta(route, staticImage(imageKeyFor(route))), ''), route);
      expect(img).toBe(`https://nm7.si${OG_FILES[imageKeyFor(route)]}`);
    }
    expect(imageKeyFor('/for-orgs')).toBe('colleges');
    expect(imageKeyFor('/jobs')).toBe('jobs');
    expect(imageKeyFor('/for-companies')).toBe('companies');
  });
  it('the blog: a post has its own card, lists the blog card', () => {
    const post = { slug: 'ats-tips', title: 'ATS tips', excerpt: 'x', publishedAt: '2026-11-01', cover: { url: 'https://media.graphassets.com/a.jpg' } };
    expect(expectFullSet(page(SHELL, postMeta(post), ''), 'post')).toBe('https://nm7.si/og/blog/ats-tips.png');
    expect(expectFullSet(page(SHELL, listMeta(), ''), 'list')).toBe('https://nm7.si/og-blog-v2.png');
  });
  it('the bot-ready job, company and salary pages (#347)', () => {
    const now = Date.parse('2026-12-01');
    const open = jobPage(job(), now);
    expect(expectFullSet(page(SHELL, open.meta, ''), 'job')).toBe('https://nm7.si/og/job/python-developer-acme-1a2b3c.png');
    expect(open.meta.imageAlt).toBe('Python Developer at Acme. Apply on Nm7');
    // a closed job never points at a per-job card
    const closed = jobPage(job({ status: 'closed' }), now);
    expect(expectFullSet(page(SHELL, closed.meta, ''), 'closed')).toBe('https://nm7.si/og-jobs-v2.png');
    expectFullSet(page(SHELL, companyPage({ slug: 'acme', name: 'Acme', jobs: [] }).meta, ''), 'company');
    expectFullSet(page(SHELL, salaryPage({ roles: [], visible: true }).meta, ''), 'salaries');
  });
});

describe('the image files', () => {
  it('every fixed image is in public/, 1200 x 630 PNG, under 300 KB', () => {
    for (const file of Object.values(OG_FILES)) {
      const b = readFileSync(join(PUBLIC, file));
      expect(pngSize(b), file).toEqual([OG_WIDTH, OG_HEIGHT]);
      expect(b.length, file).toBeLessThan(MAX_BYTES);
    }
    // the old picture ("Resumes for every job seeker...") is gone
    expect(() => statSync(join(PUBLIC, 'og-image.png'))).toThrow();
  });
  it('the fixed cards say what Naresh approved', () => {
    const text = (node) => (typeof node === 'string' ? node : Array.isArray(node) ? node.map(text).join(' ') : node?.props ? text(node.props.children) : '');
    const home = text(staticCard('home', { count: 8875 }));
    for (const w of [TAGLINE, 'Hire in', '60', 'minutes.', 'Get hired fast.', 'Job seekers', 'Companies', 'Colleges', 'Students', 'nm7.si', '8,000+', 'freshers to 15+ years']) expect(home).toContain(w);
    expect(text(staticCard('jobs', { count: 8875 }))).toContain('Jobs on Nm7');
    expect(text(staticCard('companies'))).toContain('minutes.');
    expect(text(staticCard('colleges'))).toContain('placements.');
    expect(Object.keys(OG_ALTS).sort()).toEqual(Object.keys(OG_FILES).sort());
  });
});

describe('the live jobs number is never invented', () => {
  it('rounds down, never up', () => {
    expect(roundedCount(8875)).toBe('8,000+');
    expect(roundedCount(10000)).toBe('10,000+');
    expect(roundedCount(12999)).toBe('12,000+');
    expect(roundedCount(999)).toBe('900+');
    expect(roundedCount(99)).toBe('');
    expect(roundedCount(null)).toBe('');
    expect(roundedCount('x')).toBe('');
  });
  it('reads the live total from the public jobs API, or nothing', async () => {
    const calls = [];
    const ok = async (url) => { calls.push(url); return Response.json({ total: 8875, items: [] }); };
    expect(await liveJobCount({ apiBase: 'https://api.test/', fetchImpl: ok })).toBe(8875);
    expect(calls).toEqual(['https://api.test/api/jobs']);
    expect(await liveJobCount({ apiBase: 'https://api.test', fetchImpl: async () => new Response('', { status: 503 }) })).toBeNull();
    expect(await liveJobCount({ apiBase: 'https://api.test', fetchImpl: async () => { throw new Error('down'); } })).toBeNull();
    expect(await liveJobCount({ apiBase: 'https://api.test', fetchImpl: async () => Response.json({ total: 'lots' }) })).toBeNull();
  });
  it('shows no number at all when the count is unknown', () => {
    expect(countFoot(null).map(([t]) => t).join('')).not.toMatch(/\d,\d/);
    expect(countFoot(8875)[0]).toEqual(['8,000+', true]);
  });
});

describe('text from outside is cleaned, shrunk and cut', () => {
  it('cleans control characters and characters the fonts cannot draw', () => {
    expect(cleanText('Data\u0000 Analyst\n\t  (Hindi: डेटा)')).toBe('Data Analyst (Hindi: )');
    expect(cleanText('<script>alert(1)</script>')).toBe('<script>alert(1)</script>'); // only ever text in the picture
  });
  it('fits a short title big and a long one on at most 3 lines with an ellipsis', () => {
    expect(fitHeadline('Python Developer')).toMatchObject({ size: 92 });
    const long = fitHeadline('Senior Principal Software Development Engineer, Distributed Systems and Cloud Infrastructure Platform (Payments) and more words here');
    expect(long.lines.length).toBeLessThanOrEqual(3);
    expect(long.size).toBe(50);
    expect(long.lines.at(-1).at(-1)[0]).toMatch(/…$/);
    const oneWord = fitHeadline('A'.repeat(300));
    expect(oneWord.lines.flat()[0][0].length).toBeLessThan(40);
  });
  it('escapes a job title in every head tag', () => {
    const p = jobPage(job({ title: 'Data <script>alert(1)</script> "Analyst" & Co' }), Date.parse('2026-12-01'));
    const html = page(SHELL, p.meta, '');
    expect(html).not.toContain('<script>alert(1)</script>');
    expect(html).toContain('<meta property="og:image:alt" content="Data &lt;script&gt;alert(1)&lt;/script&gt; &quot;Analyst&quot; &amp; Co at Acme. Apply on Nm7" />');
  });
  it('only takes real slugs for the image address', () => {
    expect(slugOf('python-dev-1a2b.png')).toBe('python-dev-1a2b');
    expect(slugOf('../../etc/passwd')).toBe('');
    expect(slugOf('a"onload=1.png')).toBe('');
    expect(slugOf('')).toBe('');
  });
});

describe('the per-job and per-post card (api/og.js)', () => {
  const fonts = Object.fromEntries(readdirSync(join(PUBLIC, 'fonts/og')).map((f) => [`/fonts/og/${f}`, readFileSync(join(PUBLIC, 'fonts/og', f))]));
  const files = { [OG_FILES.jobs]: readFileSync(join(PUBLIC, OG_FILES.jobs)), [OG_FILES.blog]: readFileSync(join(PUBLIC, OG_FILES.blog)) };
  /** A fake network: the deploy's files, and the API answering `api(path)`. */
  const net = (api) => {
    const calls = [];
    const fetchImpl = async (url) => {
      calls.push(url);
      const u = new URL(url);
      if (u.host === 'api.test') return api(u.pathname);
      const b = fonts[u.pathname] || files[u.pathname];
      if (u.pathname.endsWith('/post.json')) return api(u.pathname);
      return b ? new Response(b) : new Response('no', { status: 404 });
    };
    return { fetchImpl, calls };
  };
  const env = { NM7_API_BASE: 'https://api.test' };
  const req = (q) => new Request(`https://nm7.si/api/og?${q}`);
  const now = Date.parse('2026-12-01');
  const isDefault = async (res, file) => {
    expect(res.status).toBe(200);
    expect(res.headers.get('X-Nm7-Og')).toBe('default');
    expect(Buffer.from(await res.arrayBuffer()).equals(files[file])).toBe(true);
  };

  it('draws an open job’s card: 1200 x 630 PNG under 300 KB, cached by the CDN', async () => {
    resetFontCache();
    const long = job({ title: 'Senior Principal Software Development Engineer, Distributed Systems and Cloud Infrastructure Platform <script>', company: { name: 'A Very Long Company Name Private Limited & Associates <b>' } });
    const { fetchImpl, calls } = net((p) => (p === `/api/jobs/${long.slug}` ? Response.json(long) : new Response('', { status: 404 })));
    const res = await handleOg(req(`kind=job&slug=${long.slug}.png`), { fetchImpl, env, now });
    expect(res.status).toBe(200);
    expect(res.headers.get('Content-Type')).toBe('image/png');
    expect(res.headers.get('Cache-Control')).toContain('s-maxage=86400');
    expect(res.headers.get('X-Nm7-Og')).toBeNull();
    const b = await res.arrayBuffer();
    expect(pngSize(b)).toEqual([1200, 630]);
    expect(b.byteLength).toBeLessThan(MAX_BYTES);
    expect(calls).toContain(`https://api.test/api/jobs/${long.slug}`);
  }, 30000);
  it('falls back to the default image for a missing job', async () => {
    const { fetchImpl } = net(() => new Response('{"detail":"Not found"}', { status: 404 }));
    await isDefault(await handleOg(req('kind=job&slug=no-such-job.png'), { fetchImpl, env, now }), OG_FILES.jobs);
  });
  it('falls back for a closed or expired job, a bad slug, a slow API and the off switch', async () => {
    const render = () => { throw new Error('must not draw'); };
    const closed = net(() => Response.json(job({ status: 'closed' })));
    await isDefault(await handleOg(req('kind=job&slug=python-developer-acme-1a2b3c.png'), { fetchImpl: closed.fetchImpl, env, now, render }), OG_FILES.jobs);
    const expired = net(() => Response.json(job({ closesAt: now - 1000 })));
    await isDefault(await handleOg(req('kind=job&slug=python-developer-acme-1a2b3c.png'), { fetchImpl: expired.fetchImpl, env, now, render }), OG_FILES.jobs);
    const bad = net(() => { throw new Error('must not ask the API'); });
    await isDefault(await handleOg(req('kind=job&slug=..%2Fsecret'), { fetchImpl: bad.fetchImpl, env, now, render }), OG_FILES.jobs);
    const down = net(() => { throw new Error('timeout'); });
    await isDefault(await handleOg(req('kind=job&slug=python-developer-acme-1a2b3c.png'), { fetchImpl: down.fetchImpl, env, now, render }), OG_FILES.jobs);
    const open = net(() => Response.json(job()));
    await isDefault(await handleOg(req('kind=job&slug=python-developer-acme-1a2b3c.png'), { fetchImpl: open.fetchImpl, env: { ...env, OG_CARDS: 'off' }, now, render }), OG_FILES.jobs);
  });
  it('a drawing problem still answers the default image', async () => {
    const { fetchImpl } = net(() => Response.json(job()));
    const render = async () => { throw new Error('wasm'); };
    await isDefault(await handleOg(req('kind=job&slug=python-developer-acme-1a2b3c.png'), { fetchImpl, env, now, render }), OG_FILES.jobs);
  });
  it('draws a blog post’s card from the deploy’s post.json; an unknown post gets the blog card', async () => {
    const { fetchImpl } = net((p) => (p === '/blog/ats-tips/post.json' ? Response.json({ title: 'How to beat the ATS as a fresher', category: { name: 'ATS' } }) : new Response('', { status: 404 })));
    const res = await handleOg(req('kind=blog&slug=ats-tips.png'), { fetchImpl, env, now });
    expect(res.headers.get('X-Nm7-Og')).toBeNull();
    expect(pngSize(await res.arrayBuffer())).toEqual([1200, 630]);
    await isDefault(await handleOg(req('kind=blog&slug=nope.png'), { fetchImpl, env, now }), OG_FILES.blog);
  }, 30000);
  it('says city, experience and work type on the card', () => {
    expect(jobCardData(job(), now)).toEqual({ title: 'Python Developer', company: 'Acme', city: 'Pune', experience: '1–3 years', workType: 'Full-time' });
    expect(jobCardData(job({ locations: [], remote: true }), now)).toMatchObject({ city: 'Remote' });
    expect(jobCardData(job({ status: 'closed' }), now)).toBeNull();
    expect(jobCardData(null, now)).toBeNull();
    expect(JSON.stringify(jobCard(jobCardData(job(), now)))).toContain('Apply on');
    expect(JSON.stringify(card({ chips: ['a', 'b', 'c', 'd', 'e'] })).match(/"borderRadius":18/g)).toHaveLength(4);
  });
});

describe('the brand', () => {
  it('is spelled "Blink-it for hiring", never "Blinkit"', () => {
    expect(TAGLINE).toBe('Blink-it for hiring');
    const walk = (dir) => readdirSync(dir).flatMap((f) => {
      const p = join(dir, f);
      if (statSync(p).isDirectory()) return f === 'node_modules' || f === 'dist' ? [] : walk(p);
      return /\.(js|jsx|mjs|html|json|txt)$/.test(f) && !/\.test\./.test(f) ? [p] : [];
    });
    const files = [join(ROOT, 'index.html'), ...walk(join(ROOT, 'src')), ...walk(join(ROOT, 'api')), ...walk(join(ROOT, 'scripts'))]; // robots.txt is made by src/lib/robots.js (api/robots.js)
    // the resume spell-check word list knows the delivery company's own name; that is not our tagline
    const words = join(ROOT, 'src/lib/summary/dictionary.json');
    for (const f of files.filter((x) => x !== words)) expect(readFileSync(f, 'utf8'), f).not.toMatch(/blinkit/i);
  });
});
