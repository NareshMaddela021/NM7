// Rounds G1/G2: the official pages about Nm7. Checks the words (a 40-60 word answer first, numbered steps, the safety
// facts, a "Last updated" date, real FAQ), the JSON-LD shapes, the files the build writes (/about and the feature pages
// as HTML, /llms-full.txt, /pricing.md) and that those files are made from the same words as the pages.
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  ALWAYS_ON, FEATURES, PAGES, PAGE_ORDER, SAFETY, UPDATED, UPDATED_ISO, isLive, shownFaq, statusNote, wordCount, PRICING_FREE,
} from '../src/content/featurePages.js';
import { llmsFull, pageHtml, pageJsonLd, pageMarkdown, priceRows, pricingMarkdown, statsLine } from '../src/lib/featurePages.js';
import { ROUTE_META, metaFor } from '../src/lib/meta.js';
import { FEATURE_ROUTES, featureFile, prerenderFeatures, readLive } from './prerender-features.mjs';
import { STATIC_PAGES } from './prerender-blog.mjs';
import { TAGLINE } from '../src/pages/newhome/content.js';

const vercel = JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8'));
const ALL_ON = Object.fromEntries(FEATURES.map((f) => [f.key, true]).concat([['codeRunner', true]]));
const ALL_OFF = Object.fromEntries(FEATURES.map((f) => [f.key, false]).concat([['codeRunner', false]]));
const STATS = { openJobs: 1234, companies: 210, experience: { from: 'internship', to: '15_plus', fromLabel: 'Internship', toLabel: '15+ years' }, live: ALL_ON, helperStoreUrl: '', updatedAt: '2026-12-01T05:00:00Z' };
const PRICES = { plans: { diy: { price: 99, active: true }, expert: { price: 999, active: true }, launch: { price: 2999, active: false }, annual_pass: { price: 199, active: true } }, addons: { express: { price: 299, active: true } } };
const CTX = { live: ALL_ON, stats: STATS, prices: PRICES, payMode: 'razorpay', readAt: '2026-12-01' };
const TEMPLATE = '<!doctype html><html lang="en"><head><meta charset="UTF-8" /><title>Nm7 home</title><meta name="description" content="home" /><link rel="canonical" href="https://nm7.si/" /></head><body><div id="root"></div></body></html>';
const ldOf = (html) => [...html.matchAll(/<script type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/g)].map((m) => JSON.parse(m[1]));

describe('the words on each official page', () => {
  it('has the six pages, each with its own path', () => {
    expect(PAGE_ORDER.map((k) => PAGES[k].path)).toEqual(['/about', '/auto-apply', '/chrome-helper', '/skill-checks', '/playground', '/pricing']);
  });

  it.each(PAGE_ORDER)('%s opens with a direct answer of 40-60 words', (k) => {
    const n = wordCount(PAGES[k].answer);
    expect(n).toBeGreaterThanOrEqual(40);
    expect(n).toBeLessThanOrEqual(60);
  });

  it.each(PAGE_ORDER)('%s has numbered steps, the safety facts, real questions and a dated "Last updated"', (k) => {
    const p = PAGES[k];
    expect(p.steps.length).toBeGreaterThanOrEqual(3);
    expect(shownFaq(p, null).length).toBeGreaterThanOrEqual(3);
    for (const [q, a] of p.faq) {
      expect(q.trim().endsWith('?')).toBe(true);
      expect(a.length).toBeGreaterThan(20);
    }
    const md = pageMarkdown(p, CTX);
    expect(md).toContain(`Last updated: ${UPDATED}`);
    expect(md).toMatch(/## How it works\n\n1\. .+\n2\. /);
    for (const s of SAFETY) expect(md).toContain(s);
    const html = pageHtml(p, CTX);
    expect(html).toContain(`<time datetime="${UPDATED_ISO}">${UPDATED}</time>`);
    expect(html.indexOf(p.answer.slice(0, 40))).toBeLessThan(html.indexOf('<h2>')); // the answer comes first
  });

  it('states every safety rule plainly', () => {
    const all = SAFETY.join(' ');
    expect(all).toMatch(/Approve before apply is the default/);
    expect(all).toMatch(/never signs in/);
    expect(all).toMatch(/never presses Submit/);
    expect(all).toMatch(/never solves CAPTCHAs/);
    expect(all).toMatch(/DPDP/);
  });

  it('keeps the app meta table in step with the content (titles and descriptions)', () => {
    for (const k of PAGE_ORDER) {
      const m = metaFor(PAGES[k].path);
      expect(m.title).toBe(PAGES[k].metaTitle);
      expect(m.description).toBe(PAGES[k].description);
      expect(m.noindex).toBe(false);
    }
    expect(metaFor('/auto-apply/confirm').title).toBe('Page not found'); // the one-tap links page keeps its own rule
    expect(metaFor('/playground/s/abc').noindex).toBe(true); // shared snippets are not indexed
    expect(ROUTE_META.length).toBeGreaterThan(10);
  });

  it('never invents numbers: no digits in an answer except dated or product facts', () => {
    for (const k of PAGE_ORDER) {
      const digits = PAGES[k].answer.match(/\d+(?:[.,]\d+)*/g) || [];
      for (const d of digits) expect(['7', '2.0', '10', '60']).toContain(d); // Nm7, Auto Apply 2.0, a 10-minute check, Hire in 60 minutes
    }
  });
});

describe('live features (launch switches)', () => {
  it('lists a switched feature only when its live switch is on', () => {
    expect(isLive('autoApplyV2', null)).toBe(false);
    expect(isLive('autoApplyV2', { autoApplyV2: true })).toBe(true);
    expect(isLive('jobBoard', null)).toBe(true);
    for (const k of ALWAYS_ON) expect(FEATURES.some((f) => f.key === k)).toBe(true);
    const off = pageMarkdown(PAGES.about, { live: ALL_OFF });
    expect(off).not.toContain('Auto Apply 2.0, with approve before apply');
    expect(off).not.toContain('Nm7 Apply helper for Chrome');
    expect(off).toContain('Job board with a match score');
    const on = pageMarkdown(PAGES.about, CTX);
    for (const f of FEATURES) expect(on).toContain(f.name);
  });

  it('says "not open to everyone yet" on a feature page whose switch is off, and nothing when it is not known', () => {
    expect(statusNote(PAGES.autoApply, ALL_OFF)).toMatch(/Not open to everyone yet/);
    expect(statusNote(PAGES.autoApply, ALL_ON)).toBeNull();
    expect(statusNote(PAGES.autoApply, null)).toBeNull();
    expect(statusNote(PAGES.playground, ALL_OFF)).toBeNull(); // always on
  });

  it('hides the Verified badge parts while the vetting switch is off', () => {
    const off = pageMarkdown(PAGES.skillChecks, { live: { ...ALL_ON, verifiedBadge: false } });
    expect(off).not.toContain('Verified badge');
    expect(pageMarkdown(PAGES.skillChecks, CTX)).toContain('Verified badge');
    const ld = pageJsonLd(PAGES.skillChecks, { live: { verifiedBadge: false } }).find((b) => b['@type'] === 'FAQPage');
    expect(ld.mainEntity.map((q) => q.name)).not.toContain('What is the Verified badge?');
  });

  it('shows the live numbers only from the API, dated', () => {
    expect(statsLine(STATS)).toBe('1,234 open jobs from 210 companies, from Internship to 15+ years of experience');
    expect(statsLine(null)).toBeNull();
    expect(pageMarkdown(PAGES.about, CTX)).toContain('Read from the live site on 2026-12-01.');
    expect(pageMarkdown(PAGES.about, { live: null })).not.toContain('## Live numbers');
  });

  it('prices come only from the live API (inactive items left out), else a pointer to the live page', () => {
    const rows = priceRows(PRICES);
    expect(rows.map((r) => r[0])).toEqual(['Fix it yourself', 'Expert rewrite', 'Annual student pass', 'Express delivery (24h)']);
    expect(pricingMarkdown(CTX)).toContain('- Expert rewrite: ₹999.');
    expect(pricingMarkdown({})).toContain('The prices could not be read when this file was made');
    expect(pricingMarkdown({})).not.toMatch(/₹\d/);
    expect(pricingMarkdown({ ...CTX, payMode: 'off' })).toContain('Payments coming soon');
  });

  it('free for now (prices hidden by the Admin switch): no prices, the free-for-now words and FAQ', () => {
    const ctx = { ...CTX, prices: { ...PRICES, visible: false } };
    const md = pricingMarkdown(ctx);
    expect(md).not.toMatch(/₹\d/);
    expect(md).toContain('# Pricing');
    expect(md).toContain('Everything for job seekers on Nm7 is free for now.');
    expect(md).toContain('Expert rewrites and Career Launch are paused.');
    expect(md).toContain('### Is there a limit?');
    expect(llmsFull(ctx)).toContain('Everything for job seekers on Nm7 is free for now.');
    expect(pageHtml(PAGES.pricing, ctx)).not.toMatch(/₹\d/);
    expect(wordCount(PRICING_FREE.answer)).toBeGreaterThanOrEqual(40);
    expect(wordCount(PRICING_FREE.answer)).toBeLessThanOrEqual(60);
  });
});

describe('JSON-LD', () => {
  it.each(PAGE_ORDER)('%s has WebPage, BreadcrumbList and FAQPage in the right shape', (k) => {
    const p = PAGES[k];
    const blocks = pageJsonLd(p, CTX);
    const page = blocks.find((b) => ['WebPage', 'AboutPage'].includes(b['@type']));
    expect(page).toMatchObject({ '@context': 'https://schema.org', url: `https://nm7.si${p.path}`, dateModified: UPDATED_ISO, inLanguage: 'en-IN' });
    const crumbs = blocks.find((b) => b['@type'] === 'BreadcrumbList');
    expect(crumbs.itemListElement).toEqual([
      { '@type': 'ListItem', position: 1, name: 'Home', item: 'https://nm7.si/' },
      { '@type': 'ListItem', position: 2, name: p.h1, item: `https://nm7.si${p.path}` },
    ]);
    const faq = blocks.find((b) => b['@type'] === 'FAQPage');
    expect(faq['@context']).toBe('https://schema.org');
    expect(faq.mainEntity.length).toBe(shownFaq(p, CTX.live).length);
    for (const q of faq.mainEntity) {
      expect(q).toMatchObject({ '@type': 'Question', acceptedAnswer: { '@type': 'Answer' } });
      expect(q.name.length).toBeGreaterThan(5);
      expect(q.acceptedAnswer.text.length).toBeGreaterThan(5);
    }
  });

  it('/about is an AboutPage with the Organization from the company facts', () => {
    const blocks = pageJsonLd(PAGES.about, CTX);
    expect(blocks[0]['@type']).toBe('AboutPage');
    expect(blocks[0].about).toEqual({ '@id': 'https://nm7.si/#organization' });
    const org = blocks.find((b) => b['@type'] === 'Organization');
    expect(org).toMatchObject({ '@id': 'https://nm7.si/#organization', name: 'Nm7', legalName: 'AsuraaX AI Private Limited', email: 'info@nm7.si' });
    expect(org.description).toContain('DPIIT-recognised startup based in Bengaluru');
    expect(org.address).toMatchObject({ addressLocality: 'Bengaluru', addressCountry: 'IN', postalCode: '560066' });
    expect(pageMarkdown(PAGES.about, CTX)).toContain('Legal name: AsuraaX AI Private Limited'); // the page says the same
  });
});

describe('the build output', () => {
  it('writes each page with its title, meta, canonical, JSON-LD and words, and llms-full.txt and pricing.md in sync', async () => {
    const dist = mkdtempSync(join(tmpdir(), 'nm7-feat-'));
    writeFileSync(join(dist, 'index.html'), TEMPLATE);
    const { routes } = await prerenderFeatures({ dist, ctx: CTX, log: {} });
    expect(routes).toEqual(FEATURE_ROUTES);
    for (const k of PAGE_ORDER) {
      const p = PAGES[k];
      const html = readFileSync(join(dist, p.path, 'index.html'), 'utf8');
      expect(html).toContain(`<title>${p.metaTitle.replace(/&/g, '&amp;')} · Nm7</title>`);
      expect(html).toContain(`<link rel="canonical" href="https://nm7.si${p.path}" />`);
      expect(html).toContain('<meta name="robots" content="index, follow" />');
      expect(html).toContain('class="nm7-ssr"');
      expect(html).toContain('Last updated');
      expect(ldOf(html).map((b) => b['@type'])).toEqual(pageJsonLd(p, CTX).map((b) => b['@type']));
    }
    expect(readFileSync(join(dist, 'llms-full.txt'), 'utf8')).toBe(llmsFull(CTX));
    expect(readFileSync(join(dist, 'pricing.md'), 'utf8')).toBe(pricingMarkdown(CTX));
  });

  it('llms-full.txt holds every page answer and question, and pricing.md is its pricing part', () => {
    const txt = llmsFull(CTX);
    for (const k of PAGE_ORDER) {
      expect(txt).toContain(PAGES[k].answer);
      for (const [q, a] of shownFaq(PAGES[k], CTX.live)) { expect(txt).toContain(`### ${q}`); expect(txt).toContain(a); }
    }
    expect(txt).toContain(pricingMarkdown(CTX).trim());
    expect(txt).toContain('AsuraaX AI Private Limited, a DPIIT-recognised startup based in Bengaluru');
  });

  it('reads the live parts from the API, and still builds when the API is down', async () => {
    const answers = { '/api/public/about': STATS, '/api/public/prices': PRICES, '/api/public/payment-mode': { mode: 'off' } };
    const ok = async (url) => ({ ok: true, json: async () => answers[new URL(url).pathname] });
    const ctx = await readLive({ base: 'https://api.example/', fetchImpl: ok, log: {}, now: new Date('2026-12-01T10:00:00Z') });
    expect(ctx).toMatchObject({ live: ALL_ON, prices: PRICES, payMode: 'off', readAt: '2026-12-01' });
    const warned = [];
    const down = await readLive({ base: 'https://api.example', fetchImpl: async () => { throw new Error('down'); }, log: { warn: (m) => warned.push(m) } });
    expect(down).toMatchObject({ live: null, stats: null, prices: null });
    expect(warned.length).toBeGreaterThan(0);
    const none = await readLive({ base: '', log: {} });
    expect(none.live).toBeNull();
    // with nothing live: only the always-on features, no numbers, no switched feature claimed open
    const txt = llmsFull(down);
    expect(txt).not.toContain('Auto Apply 2.0, with approve before apply:');
    expect(txt).toContain('the current list is on https://nm7.si/about');
  });

  it('escapes page words and keeps JSON-LD script-safe', () => {
    const p = { ...PAGES.about, faq: [['Is </script><b> safe?', 'Yes & no.']] };
    const html = featureFile(TEMPLATE, p, CTX);
    expect(html).not.toContain('</script><b>');
    expect(html).toContain('Is &lt;/script&gt;&lt;b&gt; safe?');
  });

  it('is in the sitemap and vercel.json serves each page from its file, and the two text files with their types', () => {
    const inMap = STATIC_PAGES.map(([p]) => p);
    for (const r of FEATURE_ROUTES) {
      if (r === '/playground') expect(inMap).not.toContain(r); // the code playground is not in the sitemap (prerender-static.test.mjs)
      else expect(inMap).toContain(r);
      expect(vercel.rewrites).toContainEqual({ source: r, destination: `${r}/index.html` });
    }
    const type = (src) => vercel.headers.find((h) => h.source === src)?.headers.find((x) => x.key === 'Content-Type')?.value;
    expect(type('/llms-full.txt')).toBe('text/plain; charset=utf-8');
    expect(type('/pricing.md')).toBe('text/markdown; charset=utf-8');
    expect(vercel.rewrites).toContainEqual({ source: '/playground/s/:token', destination: '/index.html' }); // shared snippets stay app-only
  });
});

describe('the brand line (Naresh: "Blink-it for hiring", with the hyphen)', () => {
  it('comes from the one constant and is on every page, its meta description and both text files', () => {
    expect(TAGLINE).toBe('Blink-it for hiring');
    for (const k of PAGE_ORDER) {
      const p = PAGES[k];
      expect(p.description).toContain(TAGLINE);
      expect(metaFor(p.path).description).toContain(TAGLINE);
      expect(pageMarkdown(p, CTX)).toContain(TAGLINE);
      expect(pageHtml(p, CTX)).toContain(TAGLINE);
    }
    expect(llmsFull(CTX).split('\n')[0]).toContain(TAGLINE);
    expect(pricingMarkdown(CTX)).toContain(TAGLINE);
  });

  it('never spells it "Blinkit" on the pages, in the meta, the JSON-LD or the built files', async () => {
    const dist = mkdtempSync(join(tmpdir(), 'nm7-brand-'));
    writeFileSync(join(dist, 'index.html'), TEMPLATE);
    for (const ctx of [CTX, {}]) {
      await prerenderFeatures({ dist, ctx, log: {} });
      const files = [...PAGE_ORDER.map((k) => join(dist, PAGES[k].path, 'index.html')), join(dist, 'llms-full.txt'), join(dist, 'pricing.md')];
      for (const f of files) expect(readFileSync(f, 'utf8'), f).not.toMatch(/blinkit/i);
    }
    const src = readFileSync(new URL('../src/content/featurePages.js', import.meta.url), 'utf8') + readFileSync(new URL('../src/lib/featurePages.js', import.meta.url), 'utf8');
    expect(src).not.toMatch(/blinkit/i);
    for (const k of PAGE_ORDER) expect(JSON.stringify(pageJsonLd(PAGES[k], CTX))).not.toMatch(/blinkit/i);
  });
});
