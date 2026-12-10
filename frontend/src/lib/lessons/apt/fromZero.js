// nm7 Courses, Aptitude visually: the "from zero" rule. A course glossary (content/courses/aptitude/glossary/*.json)
// lists each method or term with the words that name it and the lesson that teaches it. No lesson may use a word
// before the lesson that teaches it: every step's title and text, Guess, tracker line, Shortcut panel line, recap, key
// point, New word and Try it text is read (lessonTexts in ./index.js); chapter quizzes may use only the terms taught
// up to the end of their chapter. Matching is on whole words, in any case; the glossary's small `allow` list removes
// phrases that contain a term's word but are not that term ("multiple choice"). Used by fromZero.test.js only.
import { lessonTexts } from './index.js';

const esc = (s) => s.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');
/** A regex for a word: whole word, any case ("%" matches anywhere). */
export const wordRe = (w) => (/^[A-Za-z0-9]/.test(w) ? new RegExp(`(?<![A-Za-z0-9])${esc(w)}(?![A-Za-z0-9])`, 'i') : new RegExp(esc(w), 'i'));

/** The text with every allowed phrase taken out (any case). */
export function withoutAllowed(text, allow = []) {
  let t = String(text || '');
  for (const a of allow) t = t.replace(new RegExp(esc(a.phrase), 'gi'), ' ');
  return t;
}

/** The first of the words used in the text (null when none is). */
export function usedWord(text, words, allow) {
  const t = withoutAllowed(text, allow);
  return words.find((w) => wordRe(w).test(t)) || null;
}

/** Problems with the from-zero rule for a set of lessons:
 *  order: lesson id -> its place in the course (every planned lesson); lessons: the lesson files;
 *  glossary: { terms: [{ id, words, lesson }], allow: [{ phrase, why }] }; quizzes: [{ id, chapter, questions }];
 *  chapterEnd: chapter number -> the place of its last planned lesson. */
export function fromZeroProblems({ order, lessons, glossary, quizzes = [], chapterEnd = {} }) {
  const out = [];
  const terms = glossary.terms || [];
  const allow = glossary.allow || [];
  for (const t of terms) if (order[t.lesson] === undefined) out.push(`term ${t.id}: lesson ${t.lesson} is not planned`);
  for (const lesson of lessons) {
    const here = order[lesson.id];
    const later = terms.filter((t) => order[t.lesson] > here);
    for (const { where, text } of lessonTexts(lesson)) {
      for (const t of later) {
        const w = usedWord(text, t.words, allow);
        if (w) out.push(`${lesson.id} ${where}: uses "${w}" (${t.id}) before ${t.lesson} teaches it: "${text}"`);
      }
    }
    // a teaching lesson lists its term in New words
    const mine = terms.filter((t) => t.lesson === lesson.id);
    const listed = (lesson.newWords || []).map((w) => String(w.word).toLowerCase());
    for (const t of mine) if (!t.words.some((w) => listed.includes(w.toLowerCase()))) out.push(`${lesson.id}: teaches ${t.id} but its New words do not list ${t.words[0]}`);
  }
  for (const q of quizzes) {
    const end = chapterEnd[q.chapter];
    const later = terms.filter((t) => order[t.lesson] > end);
    (q.questions || []).forEach((item, k) => {
      for (const text of [item.q, item.code, ...(item.options || [])]) {
        for (const t of later) {
          const w = usedWord(text, t.words, allow);
          if (w) out.push(`${q.id} question ${k + 1}: uses "${w}" (${t.id}) before ${t.lesson} teaches it`);
        }
      }
    });
  }
  return out;
}
