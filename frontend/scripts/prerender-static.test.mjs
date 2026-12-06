import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { metaFor } from '../src/lib/meta.js';
import { describe, expect, it } from 'vitest';
import { prerenderStatic, STATIC_ROUTES, staticMeta } from './prerender-static.mjs';
import { STATIC_PAGES } from './prerender-blog.mjs';

const TEMPLATE = '<!doctype html><html lang="en"><head><meta charset="UTF-8" /><meta name="description" content="home" /><meta property="og:title" content="home" /><link rel="canonical" href="https://nm7.si/" /><title>Home | Nm7</title></head><body><div id="root"></div><script type="module" src="/assets/index-abc.js"></script></body></html>';

describe('static routes get their own head', () => {
  it('covers the builder, /templates, contact, /for-orgs, /partners and the legal pages, never the home page or the blog', () => {
    // /about and the feature pages: scripts/prerender-features.mjs (it also writes /pricing and /playground again, with their words)
    expect(STATIC_ROUTES).toEqual(['/builder', '/templates', '/jobs', '/for-companies', '/contact', '/for-orgs', '/partners', '/pricing', '/playground', '/ready-resumes', '/accessibility', '/grievance', '/terms', '/privacy', '/refund-policy', '/delivery-policy', '/expert-terms', '/company-terms', '/reports', '/status']);
  });
  it('writes one file per route with that route’s title, description, canonical and OpenGraph tags', async () => {
    const dist = mkdtempSync(join(tmpdir(), 'nm7-static-'));
    writeFileSync(join(dist, 'index.html'), TEMPLATE);
    expect(await prerenderStatic({ dist, log: {} })).toHaveLength(20);
    const html = readFileSync(join(dist, 'builder', 'index.html'), 'utf8');
    expect(html).toContain('<title>Free Resume Builder: ATS-Safe, PDF and Word · Nm7</title>');
    expect(html).toContain('<link rel="canonical" href="https://nm7.si/builder" />');
    expect(html).toContain('<meta property="og:title" content="Free Resume Builder: ATS-Safe, PDF and Word · Nm7" />');
    expect(html).toContain('<meta property="og:url" content="https://nm7.si/builder" />');
    expect(html).toContain('<meta name="robots" content="index, follow" />');
    expect(html).not.toContain('content="home"');
    expect(html.match(/<title>/g)).toHaveLength(1);
    expect(html).toContain('/assets/index-abc.js'); // the app shell is kept
    const gallery = readFileSync(join(dist, 'templates', 'index.html'), 'utf8'); // no personal data: the shell and its meta
    expect(gallery).toContain('<link rel="canonical" href="https://nm7.si/templates" />');
    expect(gallery).toContain('<meta property="og:image" content="https://nm7.si/og-home-v2.png" />');
    expect(gallery).toContain('<meta property="og:image:alt" content="Nm7, Blink-it for hiring. Hire in 60 minutes. Get hired fast." />');
    // their own share images: /jobs, /for-companies and /for-orgs (the colleges page)
    const img = (route) => readFileSync(join(dist, route, 'index.html'), 'utf8').match(/property="og:image" content="([^"]+)"/)[1];
    expect(img('jobs')).toBe('https://nm7.si/og-jobs-v2.png');
    expect(img('for-companies')).toBe('https://nm7.si/og-companies-v2.png');
    expect(img('for-orgs')).toBe('https://nm7.si/og-colleges-v2.png');
    expect(img('pricing')).toBe('https://nm7.si/og-home-v2.png');
    const legal = readFileSync(join(dist, 'refund-policy', 'index.html'), 'utf8');
    expect(legal).toContain('<title>Refund &amp; cancellation policy · Nm7</title>');
    const pg = readFileSync(join(dist, 'playground', 'index.html'), 'utf8'); // was served the home page's head
    expect(pg).toContain('<title>Code playground');
    expect(pg).toContain('<link rel="canonical" href="https://nm7.si/playground" />');
    expect(pg).toContain('<meta name="robots" content="index, follow" />');
    expect(pg).not.toContain('Page not found');
  });
  it('the code playground has its own page title, never "Page not found", and is in the sitemap', () => {
    for (const p of ['/playground', '/playground/s/abc123']) expect(staticMeta(p).title, p).not.toMatch(/Page not found/);
    expect(staticMeta('/playground')).toMatchObject({ noindex: false, canonical: 'https://nm7.si/playground' });
    expect(STATIC_PAGES.map(([p]) => p)).toContain('/playground');
  });
  it('ready resumes, accessibility, grievance, reports and status had the home page head: now their own, in the sitemap or noindex', () => {
    const listed = STATIC_PAGES.map(([p]) => p);
    for (const p of ['/ready-resumes', '/accessibility', '/grievance']) {
      expect(staticMeta(p), p).toMatchObject({ title: `${metaFor(p).title} · Nm7`, canonical: `https://nm7.si${p}`, noindex: false });
      expect(listed).toContain(p);
    }
    // /reports: hidden until a report is published (the API's sitemap-reports.xml lists it then); /status: an ops page
    for (const p of ['/reports', '/status']) {
      expect(staticMeta(p), p).toMatchObject({ canonical: `https://nm7.si${p}`, noindex: true });
      expect(staticMeta(p).title, p).not.toMatch(/Page not found|Hire in 60 minutes/);
      expect(listed).not.toContain(p);
    }
  });
  it('uses the same text the app sets in the browser', () => {
    expect(staticMeta('/contact')).toMatchObject({ title: 'Contact us · Nm7', description: metaFor('/contact').description, canonical: 'https://nm7.si/contact', noindex: false });
  });
});

describe('vercel.json serves the pre-rendered static routes', () => {
  const v = JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8'));
  it('rewrites each static route to its own file, before the app’s catch-all rewrites', () => {
    const catchAll = v.rewrites.findIndex((r) => r.destination === '/index.html' && r.source !== '/');
    for (const route of STATIC_ROUTES) {
      const i = v.rewrites.findIndex((r) => r.source === route);
      expect(i, route).toBeGreaterThanOrEqual(0);
      expect(v.rewrites[i].destination).toBe(`${route}/index.html`);
      expect(i).toBeLessThan(catchAll);
    }
  });
});
