// Search Console fix: 301s for old addresses (vercel.json in step with seo/redirects.js, no chains, every target a
// real page), one address per page (canonical), links in articles never pointing at a 404 or a redirect, and search
// titles / descriptions present and within length.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { REDIRECTS, redirectFor } from './redirects';
import { DESC_MAX, POST_SEO, TITLE_MAX, fullTitle } from './titles';
import { ROUTE_META, canonicalUrl, metaFor } from '../meta';
import { BLOG_DESC, BLOG_TITLE, postMeta } from '../blog/seo';
import { TAGLINE } from '../../pages/newhome/content';
import { fixHref, fixLinks } from '../../../scripts/seo-links.mjs';
import { STATIC_PAGES } from '../../../scripts/prerender-blog.mjs';

const vercel = JSON.parse(readFileSync(new URL('../../../vercel.json', import.meta.url), 'utf8'));
const rebrand = readFileSync(new URL('../../../../backend/app/blog/rebrand.py', import.meta.url), 'utf8');
// :name(regex) keeps its regex (the landing pages' /jobs/:slug(...) rule); a bare :name is one path part
const toRe = (src) => new RegExp(`^${src.replace(/:path\*/g, '.*').replace(/:[a-z]+\(/g, '(').replace(/(?<!\?):[a-z]+/g, '[^/]+')}$`);
const rewritten = (path) => vercel.rewrites.some((r) => toRe(r.source).test(path));

describe('redirects for old addresses (404s in Search Console)', () => {
  it('vercel.json has every rule as a permanent 301, and no other rule for those paths', () => {
    for (const [from, to] of REDIRECTS) expect(vercel.redirects, from).toContainEqual({ source: from, destination: to, statusCode: 301 });
    expect(vercel.redirects.filter((r) => r.statusCode === 301)).toHaveLength(REDIRECTS.length);
  });

  it('covers every old About Asuraa slug that was rewritten for Nm7 (backend RENAMED_SLUGS)', () => {
    const block = rebrand.match(/RENAMED_SLUGS = \{([\s\S]*?)\}/)[1];
    const pairs = [...block.matchAll(/"([a-z0-9-]+)": "([a-z0-9-]+)"/g)].map((m) => [m[1], m[2]]);
    expect(pairs.length).toBe(5); // 3 Asuraa renames + 2 merged duplicate articles
    for (const [from, to] of pairs) expect(redirectFor(`/blog/${from}`)).toBe(`/blog/${to}`);
  });

  it('every target is a real page (no 404) and never another redirect (no chains)', () => {
    for (const [, to] of REDIRECTS) {
      const path = to.split(/[?#]/)[0];
      expect(redirectFor(path), `${to} is itself redirected`).toBe(null);
      const real = rewritten(path) || ['/sitemap.xml', '/'].includes(path) || STATIC_PAGES.some(([p]) => p === path);
      expect(real, to).toBe(true);
    }
  });

  it('one address per page: no trailing slash; www and http are sent to https://nm7.si by Vercel', () => {
    expect(vercel.trailingSlash).toBe(false);
    expect(redirectFor('/home/')).toBe('/');
    expect(redirectFor('/blog/tag/ats')).toBe('/blog');
    expect(redirectFor('/jobs')).toBe(null);
    expect(redirectFor('/blog/ai-in-talent-acquisition')).toBe(null);
  });

  it('the canonical URL drops a trailing slash, the query and the #part', () => {
    expect(canonicalUrl('/jobs/')).toBe('https://nm7.si/jobs');
    expect(canonicalUrl('/jobs?q=python&page=2')).toBe('https://nm7.si/jobs');
    expect(canonicalUrl('/blog/x#faq')).toBe('https://nm7.si/blog/x');
    expect(canonicalUrl('/')).toBe('https://nm7.si/');
  });
});

describe('links inside articles', () => {
  const live = new Set(['what-is-nm7', 'projects-on-resume']);
  const aliases = { 'projects-guide-old': 'projects-on-resume' };
  it('point straight at the new address, never at a 404 or a redirect', () => {
    expect(fixHref('/blog/projects-guide-old', live, aliases)).toBe('/blog/projects-on-resume');
    expect(fixHref('https://www.nm7.si/blog/projects-on-resume/', live, aliases)).toBe('https://nm7.si/blog/projects-on-resume');
    expect(fixHref('https://nm7.si/blog/what-is-asuraa', live, aliases)).toBe('https://nm7.si/blog/what-is-nm7');
    expect(fixHref('/blog/no-such-article', live, aliases)).toBe('/blog');
    expect(fixHref('/resume-builder', live, aliases)).toBe('/builder');
    expect(fixHref('/blog/category/ats', live, aliases)).toBe('/blog/category/ats');
    expect(fixHref('/blog/projects-on-resume#examples', live, aliases)).toBe('/blog/projects-on-resume#examples');
  });
  it('leave other sites, mail links and the home page alone', () => {
    for (const h of ['https://asuraa.ai/x', 'https://example.com/blog/nope', 'mailto:info@nm7.si', '#faq', 'https://nm7.si', '/pricing#scan']) expect(fixHref(h, live, aliases)).toBe(h);
  });
  it('fixes links anywhere in an article and says which', () => {
    const posts = [{ slug: 'a', content: { children: [{ type: 'paragraph', children: [{ type: 'link', href: '/blog/gone', children: [{ text: 'x' }] }, { type: 'link', href: '/jobs', children: [] }] }] } }];
    expect(fixLinks(posts, live, aliases)).toEqual([{ slug: 'a', from: '/blog/gone', to: '/blog' }]);
    expect(posts[0].content.children[0].children[0].href).toBe('/blog');
  });
});

describe('search titles and descriptions', () => {
  it('the high-impression articles have their own title (query words first) and description, within length', () => {
    const want = { 'ai-in-talent-acquisition': /^AI in Talent Acquisition/, 'nasscom-nsr-registration-for-it-jobs': /^NSR Registration/, 'projects-on-resume': /^Projects on a Resume/, 'concentrix-hiring-process-for-freshers': /^Concentrix Hiring Process/ };
    for (const [slug, re] of Object.entries(want)) {
      const m = postMeta({ slug, title: 'Old title', excerpt: 'Old.' });
      expect(m.title, slug).toMatch(re);
      expect(m.title).toBe(fullTitle(POST_SEO[slug].title));
      expect(m.description).toBe(POST_SEO[slug].description);
    }
    for (const [slug, o] of Object.entries(POST_SEO)) {
      expect(fullTitle(o.title).length, slug).toBeLessThanOrEqual(TITLE_MAX);
      expect(o.description.length, slug).toBeGreaterThanOrEqual(120);
      expect(o.description.length, slug).toBeLessThanOrEqual(DESC_MAX);
    }
  });

  it('an article without an override keeps its own SEO title', () => {
    expect(postMeta({ slug: 'x', title: 'T', seoTitle: 'Own SEO title', excerpt: 'E.' }).title).toBe('Own SEO title · Nm7');
  });

  it('every public page in the sitemap has a title of at most 60 characters with " · Nm7" and a description', () => {
    for (const [path] of STATIC_PAGES.filter(([p]) => p !== '/' && p !== '/blog')) {
      const m = metaFor(path);
      expect(m.noindex, path).toBe(false);
      expect(fullTitle(m.title).length, `${path}: ${m.title}`).toBeLessThanOrEqual(TITLE_MAX);
      expect(m.description.length, path).toBeGreaterThan(20);
      expect(m.description.length, path).toBeLessThanOrEqual(DESC_MAX);
    }
    expect(ROUTE_META.find(([re]) => re.test('/'))[1].length).toBeLessThanOrEqual(TITLE_MAX); // the home title has no suffix
  });

  it('the brand line is "Blink-it for hiring" (hyphen) wherever a title or description uses it, never "Blinkit"', () => {
    expect(TAGLINE).toBe('Blink-it for hiring');
    expect(metaFor('/for-companies').description.startsWith(`${TAGLINE}:`)).toBe(true);
    const texts = [
      ...ROUTE_META.flatMap(([, t, d]) => [t, d]),
      ...Object.values(POST_SEO).flatMap((o) => [o.title, o.description]),
      BLOG_TITLE, BLOG_DESC,
      readFileSync(new URL('../../../index.html', import.meta.url), 'utf8'), // the first HTML's title and meta tags
    ];
    for (const t of texts) expect(t, t.slice(0, 80)).not.toMatch(/blinkit/i);
  });
});
