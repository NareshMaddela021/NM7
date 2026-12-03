// Questions and answers written inside a post's body (the site's own Hygraph posts have no separate FAQ field):
// a heading "Frequently asked questions" (or "FAQ" / "FAQs"), then each question as a smaller heading with its
// answer below it, up to the next heading of the FAQ heading's level or higher. Used for the FAQPage JSON-LD only;
// the questions are already on the page as part of the body. Plain JS: the build and the browser share it.
import { plainText } from './richtext.js';

const LEVEL = { 'heading-one': 1, 'heading-two': 2, 'heading-three': 3, 'heading-four': 4, 'heading-five': 5, 'heading-six': 6 };
const FAQ_TITLE = /^(frequently asked questions|faqs?)(\s*\(.*\))?[\s:.]*$/i;

/** [{ question, answer }] from the body, or [] when it has no FAQ heading. */
export function faqFromContent(doc) {
  const kids = Array.isArray(doc) ? doc : doc?.children || doc?.raw?.children || [];
  const start = kids.findIndex((n) => LEVEL[n?.type] && FAQ_TITLE.test(plainText([n])));
  if (start < 0) return [];
  const top = LEVEL[kids[start].type];
  const out = [];
  let cur = null;
  for (const n of kids.slice(start + 1)) {
    const lv = LEVEL[n?.type];
    if (lv && lv <= top) break; // the next section
    if (lv) {
      cur = { question: plainText([n]), parts: [] };
      out.push(cur);
    } else if (cur) {
      const t = plainText([n]);
      if (t) cur.parts.push(t);
    }
  }
  return out.map((q) => ({ question: q.question, answer: q.parts.join(' ') })).filter((q) => q.question && q.answer);
}

/** Does the body already have its own FAQ heading? Then the separate `faq` field is not printed a second time. */
export const hasFaqSection = (doc) => {
  const kids = Array.isArray(doc) ? doc : doc?.children || doc?.raw?.children || [];
  return kids.some((n) => LEVEL[n?.type] && FAQ_TITLE.test(plainText([n])));
};

/** The FAQ block under a post body: the `faq` field, unless the body already carries the same questions. */
export const faqHtmlFor = (p, faqToHtml) => (hasFaqSection(p?.content) ? '' : faqToHtml(p?.faq));
