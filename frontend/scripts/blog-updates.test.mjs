// The CMS paste docs for the Search Console guides (docs/seo/blog-updates/<slug>.md): each one is a valid,
// answer-first article with a named author, dates, an FAQ whose FAQPage JSON-LD the site builds, checked links,
// and exactly one page per search query.
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DEFAULT_AUTHOR } from '../src/lib/blog/byline.js';
import { postJsonLd } from '../src/lib/blog/seo.js';
import { TAGLINE } from '../src/pages/newhome/content.js';

const DIR = join(import.meta.dirname, '../../docs/seo/blog-updates');
const REBRAND = readFileSync(join(import.meta.dirname, '../../backend/app/blog/rebrand.py'), 'utf8');
const RENAMED = Object.fromEntries([...REBRAND.matchAll(/^\s+"([a-z0-9-]+)": "([a-z0-9-]+)",$/gm)].map((m) => [m[1], m[2]]));

/** The text between two marker lines (a marker quoted inside a sentence does not count). */
const between = (s, a, b) => { const i = s.indexOf(`\n${a}`); const j = s.indexOf(`\n${b}`, i + 1); return i >= 0 && j > i ? s.slice(i + 1 + a.length, j + 1) : null; };
function parse(file) {
  const src = readFileSync(join(DIR, file), 'utf8');
  const fm = src.match(/^---\n([\s\S]*?)\n---\n/);
  const meta = Object.fromEntries((fm?.[1] || '').split('\n').map((l) => [l.slice(0, l.indexOf(':')), l.slice(l.indexOf(':') + 1).trim()]));
  const body = between(src, '<!-- body:start -->\n', '<!-- body:end -->');
  const faqBlock = between(src, '<!-- faq:start -->\n', '<!-- faq:end -->') || '';
  const faq = [...faqBlock.matchAll(/^- Q: (.+)\n {2}A: (.+)$/gm)].map((m) => ({ question: m[1], answer: m[2] }));
  const ld = JSON.parse(src.match(/```json\n([\s\S]*?)\n```/)?.[1] || 'null');
  return { file, src, meta, body, faq, ld };
}
/** The FAQ written in the body: "## Frequently asked questions", then "### question" + answer paragraphs. */
function bodyFaq(body) {
  const lines = body.split('\n');
  const start = lines.indexOf('## Frequently asked questions');
  if (start < 0) return [];
  const out = [];
  for (const l of lines.slice(start + 1)) {
    if (/^## /.test(l)) break;
    if (/^### /.test(l)) out.push({ question: l.slice(4), answer: '' });
    else if (l.trim() && out.length) out[out.length - 1].answer = `${out[out.length - 1].answer} ${l.trim()}`.trim();
  }
  return out;
}
const words = (s) => s.split(/\s+/).filter(Boolean).length;
const DOCS = readdirSync(DIR).filter((f) => f.endsWith('.md')).map(parse);

describe('Search Console guide paste docs', () => {
  it('there is one doc per updated page', () => {
    expect(DOCS.length).toBeGreaterThanOrEqual(7);
  });

  for (const d of DOCS) {
    describe(d.file, () => {
      it('front matter: slug, queries, CMS, named author, published and updated dates', () => {
        expect(d.meta.slug).toBe(d.file.replace(/\.md$/, ''));
        expect(d.meta.url).toBe(`https://nm7.si/blog/${d.meta.slug}`);
        expect(JSON.parse(d.meta.queries).length).toBeGreaterThan(0);
        expect(['legacy', 'own']).toContain(d.meta.cms);
        expect(d.meta.author).toBe(DEFAULT_AUTHOR);
        for (const k of ['published', 'updated']) expect(d.meta[k]).toMatch(/^\d{4}-\d{2}-\d{2}$/);
        expect(d.meta.updated >= d.meta.published).toBe(true);
      });

      it('the body opens with a 40-60 word direct answer', () => {
        expect(d.body).toBeTruthy();
        const first = d.body.split('\n\n')[0];
        expect(first.startsWith('> **Quick answer:** ')).toBe(true);
        const n = words(first.replace('> **Quick answer:** ', ''));
        expect(n, `${n} words`).toBeGreaterThanOrEqual(40);
        expect(n, `${n} words`).toBeLessThanOrEqual(60);
        expect(d.body).not.toMatch(/^\*?\s*Last updated:/i); // the site prints the dates; the API would strip it anyway
      });

      it('has sections, and the FAQ in the body matches the FAQ entries', () => {
        expect(d.body.match(/^## /gm).length).toBeGreaterThanOrEqual(4);
        expect(d.faq.length).toBeGreaterThanOrEqual(4);
        expect(bodyFaq(d.body)).toEqual(d.faq);
      });

      it('the FAQPage JSON-LD the site builds has the right shape and matches the doc', () => {
        const ld = postJsonLd({ slug: d.meta.slug, title: 'x', faq: d.faq }).find((x) => x['@type'] === 'FAQPage');
        expect(ld['@context']).toBe('https://schema.org');
        for (const q of ld.mainEntity) {
          expect(q['@type']).toBe('Question');
          expect(q.name.endsWith('?')).toBe(true);
          expect(q.acceptedAnswer['@type']).toBe('Answer');
          expect(q.acceptedAnswer.text.length).toBeGreaterThan(20);
        }
        expect(d.ld).toEqual(ld);
      });

      it('every outside link was checked, and none points to a dead domain', () => {
        const ext = [...new Set([...d.body.matchAll(/\]\((https?:\/\/[^)]+)\)/g)].map((m) => m[1]).filter((u) => !/^https?:\/\/(www\.)?nm7\.si/.test(u)))];
        const table = d.src.slice(d.src.indexOf('## Links checked'));
        for (const u of ext) expect(table, u).toContain(`| ${u} |`);
        expect(d.src).not.toMatch(/concentrixcareers\.com\/|careers\.concentrix\.com/); // these hosts no longer resolve
      });

      it('brand: never "Blinkit" for Nm7; the tagline, if used, is spelled exactly', () => {
        expect(d.src).not.toMatch(/\bblink\s?it\b/i);
        if (/blink-it/i.test(d.src)) expect(d.src).toContain(TAGLINE);
      });
    });
  }

  it('one page per query: no two docs target the same query, and merged duplicates redirect', () => {
    const owner = new Map();
    for (const d of DOCS) {
      for (const q of JSON.parse(d.meta.queries)) {
        const key = q.toLowerCase().trim();
        expect(owner.has(key), `"${q}" is targeted by ${owner.get(key)} and ${d.meta.slug}`).toBe(false);
        owner.set(key, d.meta.slug);
      }
    }
    const slugs = DOCS.map((d) => d.meta.slug);
    expect(new Set(slugs).size).toBe(slugs.length);
    for (const d of DOCS) {
      for (const old of JSON.parse(d.meta.merged_from || '[]')) {
        expect(slugs).not.toContain(old);
        expect(RENAMED[old], `${old} must redirect in backend/app/blog/rebrand.py`).toBe(d.meta.slug);
      }
      expect(RENAMED[d.meta.slug], `${d.meta.slug} is a guide, it must not redirect away`).toBeUndefined();
    }
  });
});
