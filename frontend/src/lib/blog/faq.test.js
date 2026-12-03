import { describe, expect, it } from 'vitest';
import { faqFromContent, faqHtmlFor, hasFaqSection } from './faq';
import { faqToHtml } from './richtext';
import { postJsonLd } from './seo';

const t = (text) => ({ text });
const h = (type, text) => ({ type, children: [t(text)] });
const para = (text) => ({ type: 'paragraph', children: [t(text)] });
const BODY = { children: [
  h('heading-two', 'Intro'), para('Not a question.'),
  h('heading-two', 'Frequently asked questions'),
  h('heading-three', 'How many projects?'), para('Two to four.'), { type: 'bulleted-list', children: [{ type: 'list-item', children: [{ type: 'list-item-child', children: [t('Pick relevant ones.')] }] }] },
  h('heading-three', 'Empty one?'),
  h('heading-three', 'GitHub link?'), para('It helps.'),
  h('heading-two', 'Sources'), para('GitHub Docs.'),
] };

describe('FAQ written in a post body', () => {
  it('reads questions (H3) and answers until the next H2', () => {
    expect(faqFromContent(BODY)).toEqual([
      { question: 'How many projects?', answer: 'Two to four. Pick relevant ones.' },
      { question: 'GitHub link?', answer: 'It helps.' }, // a question without an answer is skipped
    ]);
  });
  it('accepts "FAQ" / "FAQs" and the raw wrapper; nothing without the heading', () => {
    expect(faqFromContent({ raw: { children: [h('heading-two', 'FAQs'), h('heading-three', 'Q?'), para('A.')] } })).toEqual([{ question: 'Q?', answer: 'A.' }]);
    expect(faqFromContent({ children: [h('heading-two', 'Questions about pay'), h('heading-three', 'Q?'), para('A.')] })).toEqual([]);
    expect(faqFromContent(null)).toEqual([]);
    expect(hasFaqSection(BODY)).toBe(true);
    expect(hasFaqSection({ children: [para('Frequently asked questions')] })).toBe(false); // a paragraph is not a heading
  });
  it('the site\'s own posts get FAQPage JSON-LD from the body', () => {
    const ld = postJsonLd({ slug: 'projects-on-resume', title: 'Projects', excerpt: 'x', publishedAt: '2026-10-16T05:00:00Z', content: BODY });
    const faq = ld.find((x) => x['@type'] === 'FAQPage');
    expect(faq.mainEntity[0]).toEqual({ '@type': 'Question', name: 'How many projects?', acceptedAnswer: { '@type': 'Answer', text: 'Two to four. Pick relevant ones.' } });
  });
  it('the faq field wins for JSON-LD, and is not printed twice when the body has its own FAQ', () => {
    const p = { slug: 's', title: 'T', excerpt: 'x', content: BODY, faq: [{ question: 'Field Q?', answer: 'Field A.' }] };
    expect(postJsonLd(p).find((x) => x['@type'] === 'FAQPage').mainEntity.map((q) => q.name)).toEqual(['Field Q?']);
    expect(faqHtmlFor(p, faqToHtml)).toBe('');
    expect(faqHtmlFor({ ...p, content: { children: [para('Body.')] } }, faqToHtml)).toContain('Field Q?');
  });
  it('no FAQ anywhere: no FAQPage', () => {
    expect(postJsonLd({ slug: 's', title: 'T', content: { children: [para('x')] } }).map((x) => x['@type'])).not.toContain('FAQPage');
  });
});
