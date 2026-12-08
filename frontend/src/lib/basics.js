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
// Per language: langs.<lang> may also carry text, hints, mistake or notes where that language differs, and tests when
// it prints something else than Python (own expected output); learn.example, learn.langLines and checkpoint are keyed
// by language too. C, C++, Java and JavaScript come from content/basics/langs/<topic>.json, loaded only when a basics
// problem or checkpoint opens (loadBasicsLangs / useBasicsLangs) and put into that same shape, so the four extra
// languages never weigh on the pages that only need the topic list and Python.
import { useEffect, useState } from 'react';
import TOPICS_FILE from '../content/basics/topics.json';

const FILES = import.meta.glob('../content/basics/topics/*.json', { eager: true, import: 'default' });
const LANG_FILES = import.meta.glob('../content/basics/langs/*.json', { import: 'default' });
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
    langs: { ...p.langs },
    base: { title: p.title, text: p.text, hints: p.hints || [], mistake: p.mistake || '', tests: p.tests },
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

/** The topic's 5 checkpoint questions in a language (Python when that language has not loaded). */
export const checkpointOf = (t, lang = 'python') => (t?.checkpoint?.[lang] || t?.checkpoint?.python || []);
/** The language the checkpoint is actually in (the one asked for once it has loaded, else Python). */
export const checkpointLang = (t, lang = 'python') => (t?.checkpoint?.[lang] ? lang : 'python');
/** The Learn box: { lines, example } in a language. */
export function learnOf(t, lang = 'python') {
  if (!t?.learn) return null;
  const own = !!t.learn.example?.[lang];
  return { lines: (own && t.learn.langLines?.[lang]) || t.learn.lines || [], example: t.learn.example?.[lang] || t.learn.example?.python || '', lang: own ? lang : 'python' };
}

/** A basics problem as the page shows it in one language: that language's text, hints, mistake, expected output
 *  (when it prints its own) and notes; the solution tab gets every language's code and the notes per language. */
export function basicsFor(p, lang = 'python') {
  if (!p || p.group !== 'basics') return p;
  const own = p.langs?.[lang] ? p.langs[lang] : p.langs?.python || {};
  const all = p.langs || {};
  const code = Object.fromEntries(Object.entries(all).map(([l, x]) => [l, x.solution]));
  return {
    ...p,
    title: own.title || p.base.title,
    text: own.text || p.base.text,
    hints: own.hints || p.base.hints,
    mistake: own.mistake || p.base.mistake,
    tests: own.tests || p.base.tests,
    solution: {
      ...code,
      how: own.notes || '',
      commonMistake: own.mistake || p.base.mistake,
      howBy: Object.fromEntries(Object.entries(all).map(([l, x]) => [l, x.notes || ''])),
      mistakeBy: Object.fromEntries(Object.entries(all).map(([l, x]) => [l, x.mistake || p.base.mistake])),
    },
  };
}

const loading = {};
/** Loads a topic's C, C++, Java and JavaScript (once) and puts them into the topic and its problems. */
export function loadBasicsLangs(topicId) {
  const t = basicsTopicById(topicId);
  const load = LANG_FILES[`../content/basics/langs/${topicId}.json`];
  if (!t || !load) return Promise.resolve(t);
  loading[topicId] ||= load().then((d) => {
    t.learn = { ...t.learn, langLines: { ...d.learn.langLines }, example: { ...t.learn.example, ...d.learn.example } };
    t.checkpoint = { ...t.checkpoint, ...d.checkpoint };
    for (const p of t.problems) Object.assign(p.langs, d.problems[p.id] || {});
    t.langsLoaded = true;
    return t;
  }, (e) => { delete loading[topicId]; throw e; });
  return loading[topicId];
}
/** true once the topic's other languages are in (a topic with none, or no topic: true at once). */
export function useBasicsLangs(topicId) {
  const t = topicId ? basicsTopicById(topicId) : null;
  const need = !!t && !t.langsLoaded && !!LANG_FILES[`../content/basics/langs/${topicId}.json`];
  const [, setTick] = useState(0);
  useEffect(() => {
    if (!need) return undefined;
    let live = true;
    loadBasicsLangs(topicId).then(() => { if (live) setTick((k) => k + 1); }, () => {});
    return () => { live = false; };
  }, [need, topicId]);
  return !need;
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
