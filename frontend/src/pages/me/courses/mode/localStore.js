// SQL course mode (PR CM1): what the course mode keeps in this browser only (nothing here reaches the server or
// anyone else): the Start here items read or passed, the Start here quick check's attempts, the chapter Introductions
// read where a chapter has no topic intro file, and each course coding question's code, checks and score (CM4's
// questions are a separate set from Practice: nothing here is written into Practice progress). Every read and write is
// wrapped: a private window or blocked storage just does not remember, and the pages still work.
// Pages re-render when it changes (useLocalCourse, useSyncExternalStore), so the sidebar's ticks follow at once.
import { useSyncExternalStore } from 'react';

const KEY = 'nm7-sqlcourse-v1';
const SUBS_KEPT = 20;
const listeners = new Set();
let cache = null;

function read() {
  if (cache) return cache;
  let v = {};
  try { v = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch { v = {}; }
  cache = { start: v.start && typeof v.start === 'object' ? v.start : {}, intro: v.intro && typeof v.intro === 'object' ? v.intro : {}, quiz: v.quiz && typeof v.quiz === 'object' ? v.quiz : {}, q: v.q && typeof v.q === 'object' ? v.q : {} };
  return cache;
}
function write(next) {
  cache = next;
  try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* not remembered */ }
  listeners.forEach((f) => f());
}
const subscribe = (f) => { listeners.add(f); return () => listeners.delete(f); };

/** The whole store ({ start, intro, quiz, q }), re-rendering on change. */
export const useLocalCourse = () => useSyncExternalStore(subscribe, read, read);
export const localCourse = read;

/** A Start here item read (or the quick check passed). */
export const markStart = (id) => { const s = read(); if (!s.start[id]) write({ ...s, start: { ...s.start, [id]: Date.now() } }); };
/** A chapter's Introduction read (a chapter without a topic intro file). */
export const markIntro = (n) => { const s = read(); if (!s.intro[n]) write({ ...s, intro: { ...s.intro, [n]: Date.now() } }); };

/** One attempt of a quiz kept here (the Start here quick check): { at, right, total, results, answers }. */
export function addQuizAttempt(id, attempt) {
  const s = read();
  const list = [...(s.quiz[id] || []), { at: Date.now(), ...attempt }].slice(-SUBS_KEPT);
  write({ ...s, quiz: { ...s.quiz, [id]: list } });
  return list;
}

/** A course coding question as saved here: { code, solved, best: { checks, score }, subs: [...] } or {}. */
export const questionState = (s, qid) => s.q[qid] || {};
/** Keep the editor's code for a question. */
export function saveCode(qid, code) {
  const s = read();
  const was = s.q[qid] || {};
  if (was.code === code) return;
  write({ ...s, q: { ...s.q, [qid]: { ...was, code } } });
}
/** A Submit of a course coding question: { checks (0-3), score (0-10), verdict }. Solved once every check passed. */
export function saveSubmit(qid, sub) {
  const s = read();
  const was = s.q[qid] || {};
  const best = !was.best || sub.score > was.best.score ? { checks: sub.checks, score: sub.score } : was.best;
  const subs = [...(was.subs || []), { at: Date.now(), ...sub }].slice(-SUBS_KEPT);
  write({ ...s, q: { ...s.q, [qid]: { ...was, best, subs, solved: !!was.solved || sub.checks === 3 } } });
}

/** For tests: forget the copy read. */
export const _resetLocalCourse = () => { cache = null; };
