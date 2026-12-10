// nm7 Courses, Git and GitHub basics: the course glossary (content/courses/git/glossary.json) and the New words list at
// the top of each lesson. Order from zero: a lesson, its Try it and its practice tasks may use only the glossary terms
// taught in that lesson or before it (gitLessons.test.js checks every word a student reads, with termRegex below).
// Commands typed in the terminal (run, solution, a goal's cmd) are code, not reading, and are not checked.
import GLOSSARY from '../../../content/courses/git/glossary.json';

export const TERMS = GLOSSARY.terms;

/** The New words of a lesson: [{ term, means }], in the order the lesson lists them (unknown ones left out). */
export const newWordsOf = (lesson) => (lesson?.newWords || [])
  .map((w) => TERMS.find((x) => x.term === w))
  .filter(Boolean)
  .map((x) => ({ term: x.term, means: x.means }));

const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/[\s-]+/g, '[\\s-]+');
/** A term and its forms as whole words (any case unless the term says case: true; "fast-forward" also matches "fast forward"). */
export const termRegex = (t) => new RegExp(`(?<![\\w.-])(${[t.term, ...(t.forms || [])].map(esc).join('|')})(?![\\w-])`, t.case ? '' : 'i');

/** Every string a student reads in a lesson or task, as [{ path, text }] (commands, ids, checks and data keys left out). */
const SKIP = new Set(['id', 'course', 'topic', 'level', 'practice', 'label', 'run', 'revealRun', 'start', 'solution', 'wrong', 'check',
  'when', 'focus', 'show', 'scene', 'video', 'newWords', 'verify', 'cmd', 'chapter', 'n', 'minutes', 'allowError', 'site', 'after',
  'branchFirst', 'hubTab', 'answer']);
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
