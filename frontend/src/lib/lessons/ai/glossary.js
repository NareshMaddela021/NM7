// nm7 Courses, AI basics for everyone: the course glossary (content/courses/ai/glossary.json) and the New words list at
// the top of each lesson. Order from zero: a lesson may use only the glossary terms introduced in it or in a lesson
// before it (aiLessons.test.js checks every word a student reads, with termRegex below).
import GLOSSARY from '../../../content/courses/ai/glossary.json';

export const TERMS = GLOSSARY.terms;

/** The New words of a lesson: [{ term, means }], in the order the lesson lists them (unknown ones left out). */
export const newWordsOf = (lesson) => (lesson?.newWords || [])
  .map((w) => TERMS.find((x) => x.term === w))
  .filter(Boolean)
  .map((x) => ({ term: x.term, means: x.means }));

const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/[\s-]+/g, '[\\s-]+');
/** A term and its forms as whole words, any case ("cut-off date" also matches "cut off date"). */
export const termRegex = (t) => new RegExp(`(?<!\\w)(${[t.term, ...(t.forms || [])].map(esc).join('|')})(?!\\w)`, 'i');

/** Every string a student reads in a lesson, as [{ path, text }] (ids, practice ids and data keys left out). */
const SKIP = new Set(['id', 'course', 'topic', 'level', 'practice', 'type', 'label', 'tone', 'from', 'video', 'newWords', 'bin', 'good', 'made', 'pass', 'hold', 'loop', 'chapter', 'n', 'minutes']);
export function lessonStrings(lesson) {
  const out = [];
  const walk = (x, path, key) => {
    if (SKIP.has(key)) return;
    if (typeof x === 'string') { out.push({ path, text: x }); return; }
    if (Array.isArray(x)) x.forEach((v, i) => walk(v, `${path}.${i}`, key));
    else if (x && typeof x === 'object') Object.entries(x).forEach(([k, v]) => walk(v, path ? `${path}.${k}` : k, k));
  };
  walk(lesson, '', '');
  return out;
}
