// nm7 Courses, How the web works and APIs: the course glossary and the "from zero" rule. Every new word belongs to the
// lesson that teaches it (content/courses/web/glossary/ch<N>.json: { terms: [{ term, lesson, meaning, aliases? }] },
// one file per chapter so drafts touch their own file). A lesson's New words list is exactly its own terms, and no
// lesson text may use a term before that lesson (webLessons.test.js).
// Matching: whole words and phrases, any letter case, with a plural s or es (aliases add other forms, like queries).
// Words with a slash are left out (an address such as https://practice.nm7.si/api/jobs always holds /api). The small
// allow list (glossary/allow.json) is for everyday words that are also terms (get, post, put, delete): those terms
// count only when written in capitals, the way the method is written (GET), so "get the job" is plain English.
import ALLOW from '../../../content/courses/web/glossary/allow.json';

const FILES = import.meta.glob('../../../content/courses/web/glossary/ch*.json', { eager: true, import: 'default' });

/** Every term, in chapter file order: [{ term, lesson, meaning, aliases }]. */
export const TERMS = Object.keys(FILES).sort((a, b) => Number(a.match(/ch(\d+)/)[1]) - Number(b.match(/ch(\d+)/)[1]))
  .flatMap((k) => FILES[k].terms.map((t) => ({ aliases: [], ...t })));
export const ALLOWED = ALLOW.words;

const byTerm = new Map(TERMS.map((t) => [t.term.toLowerCase(), t]));
export const termInfo = (word) => byTerm.get(String(word).toLowerCase()) || null;
/** A lesson's own terms, in glossary order. */
export const termsOf = (lessonId) => TERMS.filter((t) => t.lesson === lessonId);

const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const exactCase = (t) => Object.prototype.hasOwnProperty.call(ALLOWED, t.term.toLowerCase());
/** The pattern that finds a term in text (plural s/es; capitals only for allow-listed everyday words). */
export function termPattern(t) {
  const forms = [t.term, ...(t.aliases || [])].map(esc).sort((a, b) => b.length - a.length).join('|');
  return new RegExp(`(?<![\\w-])(?:${forms})(?:s|es)?(?![\\w-])`, exactCase(t) ? 'u' : 'iu');
}

/** Text without the words that hold a slash (addresses and paths). */
export const plainText = (text) => String(text || '').split(/\s+/).filter((w) => !w.includes('/')).join(' ');

/** The terms a piece of text uses: [term objects]. */
export function termsIn(text) {
  const s = plainText(text);
  return TERMS.filter((t) => termPattern(t).test(s));
}
