// SQL course mode (PR CM1): what the course mode keeps in this browser only (nothing here reaches the server or
// anyone else): the Start here items read or passed, the Start here quick check's attempts, the chapter Introductions
// read where a chapter has no topic intro file, and each course coding question's code, checks and score (CM4's
// questions are a separate set from Practice: nothing here is written into Practice progress). Every read and write is
// wrapped: a private window or blocked storage just does not remember, and the pages still work.
// Pages re-render when it changes (useLocalCourse, useSyncExternalStore), so the sidebar's ticks follow at once.
import { useSyncExternalStore } from 'react';

const SUBS_KEPT = 20;

/** One course's store in this browser (PLAN DSA-BEGINNER: SQL keeps nm7-sqlcourse-v1, DSA has nm7-dsacourse-v1). */
export function createLocalStore(KEY) {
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
  const store = {
    /** The whole store ({ start, intro, quiz, q }), re-rendering on change. */
    useLocalCourse: () => useSyncExternalStore(subscribe, read, read),
    localCourse: read,
    /** A Start here item read (or the quick check passed). */
    markStart: (id) => { const s = read(); if (!s.start[id]) write({ ...s, start: { ...s.start, [id]: Date.now() } }); },
    /** A chapter's Introduction read (a chapter without a topic intro file). */
    markIntro: (n) => { const s = read(); if (!s.intro[n]) write({ ...s, intro: { ...s.intro, [n]: Date.now() } }); },
    /** One attempt of a quiz kept here (the Start here quick check): { at, right, total, results, answers }. */
    addQuizAttempt(id, attempt) {
      const s = read();
      const list = [...(s.quiz[id] || []), { at: Date.now(), ...attempt }].slice(-SUBS_KEPT);
      write({ ...s, quiz: { ...s.quiz, [id]: list } });
      return list;
    },
    /** Keep the editor's code for a question. */
    saveCode(qid, code) {
      const s = read();
      const was = s.q[qid] || {};
      if (was.code === code) return;
      write({ ...s, q: { ...s.q, [qid]: { ...was, code } } });
    },
    /** A Submit of a course coding question: { checks (0-3), score (0-10), verdict }. Solved once every check passed
     *  (or, a DSA problem, once `solved` says so: every test passed). */
    saveSubmit(qid, sub) {
      const s = read();
      const was = s.q[qid] || {};
      const best = !was.best || sub.score > was.best.score ? { checks: sub.checks, score: sub.score } : was.best;
      const subs = [...(was.subs || []), { at: Date.now(), ...sub }].slice(-SUBS_KEPT);
      write({ ...s, q: { ...s.q, [qid]: { ...was, best, subs, solved: !!was.solved || sub.checks === 3 || sub.solved === true } } });
    },
    _reset: () => { cache = null; },
  };
  return store;
}

const SQL = createLocalStore('nm7-sqlcourse-v1');
export const DSA_STORE = createLocalStore('nm7-dsacourse-v1');
/** The store of a course (SQL's for any other id). */
export const PY_STORE = createLocalStore('nm7-pycourse-v1'); // PLAN PY: the Python course
export const JS_STORE = createLocalStore('nm7-jscourse-v1'); // the JavaScript course
export const PE_STORE = createLocalStore('nm7-pecourse-v1'); // the Prompt engineering course
export const GE_STORE = createLocalStore('nm7-gecourse-v1'); // the GenAI engineering course
export const AG_STORE = createLocalStore('nm7-agcourse-v1'); // the Agentic AI course
export const PM_STORE = createLocalStore('nm7-pmcourse-v1'); // the AI product management course
export const DA_STORE = createLocalStore('nm7-dacourse-v1'); // the Data analysis course
export const ST_STORE = createLocalStore('nm7-stcourse-v1'); // the Statistics course
export const PB_STORE = createLocalStore('nm7-pbcourse-v1'); // the Power BI course
export const EXCEL_STORE = createLocalStore('nm7-excelcourse-v1'); // the Excel course (PR EXCEL-L)
export const APT_STORE = createLocalStore('nm7-aptitudecourse-v1'); // the Aptitude course (PR APT-L)
export const ML_STORE = createLocalStore('nm7-mlcourse-v1'); // the Machine learning course
export const DL_STORE = createLocalStore('nm7-dlcourse-v1'); // the Deep learning course
export const NL_STORE = createLocalStore('nm7-nlcourse-v1'); // the NLP course
export const MLOPS_STORE = createLocalStore('nm7-mlopscourse-v1'); // the MLOps course
const STORES = { dsa: DSA_STORE, py: PY_STORE, js: JS_STORE, pe: PE_STORE, ge: GE_STORE, ag: AG_STORE, pm: PM_STORE, da: DA_STORE, st: ST_STORE, pb: PB_STORE, excel: EXCEL_STORE, aptitude: APT_STORE, ml: ML_STORE, dl: DL_STORE, nl: NL_STORE, mlops: MLOPS_STORE };
export const storeOf = (courseId) => STORES[courseId] || SQL;

/** The whole store ({ start, intro, quiz, q }), re-rendering on change. */
export const useLocalCourse = SQL.useLocalCourse;
export const localCourse = SQL.localCourse;
export const { markStart, markIntro, addQuizAttempt, saveCode, saveSubmit } = SQL;
/** A course coding question as saved here: { code, solved, best: { checks, score }, subs: [...] } or {}. */
export const questionState = (s, qid) => s.q[qid] || {};

/** For tests: forget the copy read. */
export const _resetLocalCourse = () => { SQL._reset(); DSA_STORE._reset(); };
