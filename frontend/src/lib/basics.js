// Programming basics: 25 topics, 471 whole-program problems for people new to coding, on the same problem page and
// engine as Coding practice (pages/me/practice/Problem.jsx). Content: content/basics/topics.json (the topics and their
// counts) and content/basics/topics/<topic>.json, written by scripts/basics/build.py, which runs every reference
// solution and refuses to write a topic unless each one passes its tests (CI runs it with --verify).
//
// A topic file: { id, n, name, learn, checkpoint, problems }
//   learn       { lines: [3 to 6 short lines], example: { python: code } }: shown on the topic's first problem
//   checkpoint  { python: [5 x { kind: 'predict' | 'bug', q, code, options: [4], answer, why }] } (per language)
//   problems    [{ id, n, type: 'type' | 'fix' | 'change' | 'write', level, title, text, hints: [2], mistake,
//                  tests: [{ in, out }], files?: { name: text }, langs: { python: { starter, solution, notes? } } }]
// Per language (P3 adds c, cpp, java, javascript next to python): langs.<lang> may also carry text, hints or mistake
// where that language differs; learn.example and checkpoint are keyed by language too.
import TOPICS_FILE from '../content/basics/topics.json';

const FILES = import.meta.glob('../content/basics/topics/*.json', { eager: true, import: 'default' });
const byId = Object.fromEntries(Object.values(FILES).map((t) => [t.id, t]));

export const BASICS_BASE = '/me/practice/basics';
export const TYPE_NAME = { type: 'Type it', fix: 'Fix it', change: 'Change it', write: 'Write it' };
export const PASS_MARK = 4; // right answers of 5 that pass a checkpoint (the server checks it again: app/seek/basics.py)
export const POINTS = 5; // a basics problem's first solve (app/seek/points_rules.py)
export const CHECKPOINT_POINTS = 10;
export const TRIES_FOR_SOLUTION = 2; // wrong submits before the solution can be opened

/** One problem in the shape the problem page reads (lib/coding.js), in a language. */
function shape(p, t, lang = 'python') {
  const own = p.langs?.[lang] || {};
  const solution = Object.fromEntries(Object.entries(p.langs || {}).map(([l, x]) => [l, x.solution]));
  return {
    ...p,
    group: 'basics',
    kind: 'stdio',
    topic: t.id,
    code: String(p.n),
    text: own.text || p.text,
    hints: own.hints || p.hints || [],
    mistake: own.mistake || p.mistake || '',
    solution: { ...solution, how: own.notes || '', commonMistake: own.mistake || p.mistake || '' },
    first: p.n === 1,
  };
}

export const BASICS_TOPICS = TOPICS_FILE.topics.map((t) => {
  const file = byId[t.id] || { problems: [] };
  const problems = file.problems.map((p) => shape(p, t));
  return { ...t, learn: file.learn || null, checkpoint: file.checkpoint || {}, problems, live: problems.length > 0 };
});
export const BASICS_PROBLEMS = BASICS_TOPICS.flatMap((t) => t.problems);
export const BASICS_TOTAL = BASICS_PROBLEMS.length;
const INDEX = Object.fromEntries(BASICS_PROBLEMS.map((p, i) => [p.id, i]));

export const basicsTopicById = (id) => BASICS_TOPICS.find((t) => t.id === id) || null;
export const basicsProblemById = (id) => (id in INDEX ? BASICS_PROBLEMS[INDEX[id]] : null);
export const isBasics = (p) => p?.group === 'basics';

/** The topic's 5 checkpoint questions in a language (Python until P3 adds the others). */
export const checkpointOf = (t, lang = 'python') => (t?.checkpoint?.[lang] || t?.checkpoint?.python || []);
/** The Learn box: { lines, example } in a language. */
export function learnOf(t, lang = 'python') {
  if (!t?.learn) return null;
  return { lines: t.learn.lines || [], example: t.learn.example?.[lang] || t.learn.example?.python || '' };
}

/** Wrong submits so far (the solution opens after TRIES_FOR_SOLUTION of them). */
export const wrongTries = (subs) => (subs || []).filter((s) => s.verdict && s.verdict !== 'accepted').length;
export const solutionOpen = ({ solved, submissions }) => !!solved || wrongTries(submissions) >= TRIES_FOR_SOLUTION;

/** Marks a checkpoint in the browser (the preview build; the server marks it again for points and the badge). */
export function markCheckpoint(questions, answers) {
  const results = questions.map((q, k) => answers[k] === q.answer);
  const right = results.filter(Boolean).length;
  return { results, right, total: questions.length, passed: questions.length > 0 && right >= Math.min(PASS_MARK, questions.length) };
}

/** Topics whose checkpoint is passed, and whether all of them are (the Programming basics certificate). */
export function badgesOf(checkpoints) {
  const passed = BASICS_TOPICS.filter((t) => checkpoints?.[t.id]?.passed).map((t) => t.id);
  return { passed, count: passed.length, total: BASICS_TOPICS.length, certificate: passed.length === BASICS_TOPICS.length };
}

/** Bits of a problem's text: paragraphs, ```code blocks``` and `inline code`. */
export function textParts(text) {
  const out = [];
  String(text || '').split(/```(?:\w+)?\n?/).forEach((chunk, k) => {
    if (k % 2) { out.push({ code: chunk.replace(/\n$/, '') }); return; }
    chunk.split(/\n\s*\n/).map((s) => s.trim()).filter(Boolean).forEach((para) => out.push({ para: para.split(/(`[^`]+`)/).filter(Boolean).map((x) => (x.startsWith('`') && x.endsWith('`') && x.length > 1 ? { code: x.slice(1, -1) } : { text: x })) }));
  });
  return out;
}
