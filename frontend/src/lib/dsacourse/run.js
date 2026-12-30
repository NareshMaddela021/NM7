// DSA course (PLAN DSA-BEGINNER): a course problem in the shape the practice engines run (lib/coding/run.js). The
// tests are the same in every language: a whole program (chapter 1) gets each test's input and its output is
// compared; a function gets each test's arguments and its answer is compared. Python and JavaScript run in this
// browser; Java and C++ are never sent anywhere from the course (they will run on the code runner later).
import { starterFor } from '../coding/langs';
import { RUN_LANGS } from './check';
import { examplesFor } from './describe';

/** The problem as the engines know it. */
export const engineProblem = (q) => (q.type === 'program'
  ? { id: q.id, kind: 'stdio', ...(q.files ? { files: q.files } : {}), ...(q.ai ? { ai: q.ai } : {}), ...(q.outFile ? { outFile: q.outFile } : {}), ...(q.packages ? { packages: q.packages } : {}), ...(q.tolerance ? { tolerance: q.tolerance } : {}), ...(q.web ? { web: true } : {}), ...(q.fetch ? { fetch: q.fetch } : {}) }
  : { id: q.id, fn: q.fn, params: q.params, returns: q.returns });

/** The tests as engine cases: [{ args: [text...], expected: text }] (only: the test indexes to run, e.g. the examples). */
export function engineCases(q, only = null) {
  const list = (q.tests || []).map((t, k) => [t, k]).filter(([, k]) => !only || only.includes(k));
  return list.map(([t]) => (q.type === 'program'
    ? { args: [t.in], expected: t.out, ...(t.files || q.files ? { files: t.files || q.files } : {}), ...(t.ai || q.ai ? { ai: t.ai || q.ai } : {}), ...(t.fetch ? { fetch: t.fetch } : {}) }
    : { args: t[0].map((a) => JSON.stringify(a)), expected: JSON.stringify(t[1]) }));
}

/**
 * The cases the Testcase panel starts with: the shown examples' inputs, with a test's own page and fetch answers
 * (so Run sends an example's data exactly as Submit does).
 */
export const startCasesOf = (q) => examplesFor(q).map((e) => {
  const { args, files, fetch, ai } = engineCases(q, [e.test])[0];
  return { args, ...(files ? { files } : {}), ...(fetch ? { fetch } : {}), ...(ai ? { ai } : {}) };
});

/** The example tests' indexes (Run checks these; Submit checks every test). */
export const exampleTests = (q) => (q.examples || []).map((e) => e.test);

/** What the editor starts with in a language: the problem's starter, else the empty function (or program). */
export function starterCode(q, lang) {
  if (typeof q.starter?.[lang] === 'string') return q.starter[lang];
  if (q.type === 'function') return starterFor(engineProblem(q), lang);
  return lang === 'python' ? '# Write your program below\n' : '';
}

/** Does this language run here (Python, JavaScript)? */
export const runsHere = (lang) => RUN_LANGS.includes(lang);
