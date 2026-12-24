// The home page's words for robots that don't run scripts (AI search crawlers), and the brand facts AI tools read.
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { homeHtml, withHomeSsr } from './homeSsr.js';
import { FAQ, HERO_HEADLINE, SUMMARY } from '../../pages/newhome/content.js';
import { FOUNDER_LINKEDIN, organizationJsonLd } from '../structuredData.js';

const shell = '<html><head><title>x</title></head><body><div id="root"></div></body></html>';

describe('home page text for robots', () => {
  it('says what Nm7 is, who it is for and answers the FAQ, in plain HTML', () => {
    const h = homeHtml();
    expect(h).toContain(`<h1>${HERO_HEADLINE}</h1>`);
    expect(h).toContain('Nm7 is a hiring and career platform for India');
    expect(SUMMARY).toMatch(/hiring and career platform for India/);
    expect(h).toContain('AsuraaX AI Private Limited');
    for (const [, qs] of FAQ) for (const [q] of qs) expect(h).toContain(q.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'));
    expect(h).not.toContain('href="/linkedin'); // the LinkedIn page is gone (Dec 2026)
    expect(h).not.toMatch(/Telugu|Hindi/); // the site is English only (Dec 2026)
  });

  it('goes inside #root, hidden while scripts run, with one FAQPage in the head', () => {
    const out = withHomeSsr(shell);
    expect(out).toMatch(/<div id="root"><div class="nm7-ssr">/);
    expect(out).toContain('@media (scripting:none){.nm7-ssr{display:block}}');
    expect(out.match(/data-nm7="home-faq"/g)).toHaveLength(1);
    expect(out).toContain('"@type":"FAQPage"');
  });

  it('only the home page is served index.html: other app routes get the plain app shell', () => {
    const v = JSON.parse(readFileSync(new URL('../../../vercel.json', import.meta.url), 'utf8'));
    const toIndex = v.rewrites.filter((r) => r.destination === '/index.html').map((r) => r.source);
    expect(toIndex).toEqual(['/']);
  });
});

describe('the brand as AI tools see it', () => {
  it('Organization names every spelling of the brand and its founder', () => {
    const o = organizationJsonLd();
    expect(o.alternateName).toEqual(expect.arrayContaining(['NM7', 'nm7.si']));
    expect(o.founder).toMatchObject({ '@type': 'Person', name: 'Naresh Maddela', sameAs: [FOUNDER_LINKEDIN] });
  });

  it('llms.txt has no link to a page that is gone', () => {
    const t = readFileSync(new URL('../../../public/llms.txt', import.meta.url), 'utf8');
    expect(t).not.toContain('/linkedin');
  });
});
