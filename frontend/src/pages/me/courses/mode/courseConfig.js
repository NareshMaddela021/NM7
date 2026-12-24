// PLAN DSA-BEGINNER: the course mode serves the courses with the same layout, rules and progress: SQL
// (/me/courses/sql, PR CM1), DSA (/me/courses/dsa) and, PLAN PY, Python (/me/courses/py, the DSA screens),
// JavaScript (/me/courses/js, the same), Prompt engineering (/me/courses/pe, the same) and GenAI engineering
// (/me/courses/ge, the same). What differs is here, never copied into the screens:
//   base, brand          the course's address and its name in the title line
//   topics               SQL chapters open with an Introduction (topic intro); DSA chapters do not
//   keys                 the sidebar's remembered choices in this browser, one set per course
//   loadOrder            the course order (content/sqlcourse/order.json, content/dsacourse/order.json)
//   redirects            lesson ids folded into another (DSA order.json redirects): the old address opens the new one
// The SQL-only parts (the database box, SQLite, the SQL workspace) stay in the SQL screens; the DSA screens are in
// ./dsa (the code panel with the language switch and the Python / JavaScript workspace).
import { BASE } from './items';
import { loadOrder } from './sources';

/** The DSA order in the course mode's shape (chapters keep their lang; no databases). */
export function dsaOrderOf(o) {
  if (!o || !Array.isArray(o.chapters) || !o.chapters.length) return null;
  return {
    ...o,
    fallback: false,
    startHere: (o.startHere || []).filter((s) => s && typeof s.id === 'string'),
    chapters: o.chapters.filter((c) => Number.isInteger(c?.n) && Array.isArray(c.lessons)).map((c) => ({
      n: c.n, id: c.id, title: String(c.title || `Chapter ${c.n}`), lang: c.lang || 'any', db: [],
      lessons: c.lessons.filter((l) => l && typeof l.id === 'string').map((l) => ({ id: l.id, display: String(l.display || ''), title: String(l.title || l.id), minutes: Number.isFinite(l.minutes) ? l.minutes : null })),
    })),
  };
}
let dsaOrder = null;
const loadDsa = () => {
  if (!dsaOrder) dsaOrder = import('../../../../lib/dsacourse/load').then((m) => m.loadDsaOrder()).then(dsaOrderOf, () => { dsaOrder = null; return null; });
  return dsaOrder;
};
// PLAN PY: the Python course's order, the same shape as DSA's (content/pycourse/order.json)
let pyOrder = null;
const loadPy = () => {
  if (!pyOrder) pyOrder = import('../../../../lib/pycourse/load').then((m) => m.PY_LOAD.loadOrder()).then(dsaOrderOf, () => { pyOrder = null; return null; });
  return pyOrder;
};
// the JavaScript course's order the same way (content/jscourse/order.json)
let jsOrder = null;
const loadJs = () => {
  if (!jsOrder) jsOrder = import('../../../../lib/jscourse/load').then((m) => m.JS_LOAD.loadOrder()).then(dsaOrderOf, () => { jsOrder = null; return null; });
  return jsOrder;
};
// the Prompt engineering course's order the same way (content/pecourse/order.json)
let peOrder = null;
const loadPe = () => {
  if (!peOrder) peOrder = import('../../../../lib/pecourse/load').then((m) => m.PE_LOAD.loadOrder()).then(dsaOrderOf, () => { peOrder = null; return null; });
  return peOrder;
};
// the GenAI engineering course's order the same way (content/gecourse/order.json)
let geOrder = null;
const loadGe = () => {
  if (!geOrder) geOrder = import('../../../../lib/gecourse/load').then((m) => m.GE_LOAD.loadOrder()).then(dsaOrderOf, () => { geOrder = null; return null; });
  return geOrder;
};

// the Statistics course's order the same way (content/stcourse/order.json)
let stOrder = null;
const loadSt = () => {
  if (!stOrder) stOrder = import('../../../../lib/stcourse/load').then((m) => m.ST_LOAD.loadOrder()).then(dsaOrderOf, () => { stOrder = null; return null; });
  return stOrder;
};

export const COURSE_MODES = {
  sql: {
    id: 'sql', base: BASE, brand: 'SQL, step by step', topics: true, startLabel: 'Start here · What is SQL?',
    sideKey: 'nm7-sqlcourse-side', narrowKey: 'nm7-sqlcourse-side-narrow', rowsKey: 'nm7-sqlcourse-rows', loadOrder,
  },
  dsa: {
    id: 'dsa', base: '/me/courses/dsa', brand: 'DSA, visually', topics: false, startLabel: 'Start here · What is DSA?',
    sideKey: 'nm7-dsacourse-side', narrowKey: 'nm7-dsacourse-side-narrow', rowsKey: 'nm7-dsacourse-rows', loadOrder: loadDsa,
  },
  // PLAN PY: Chapter 0 (Before you code) has no code: no Assignment, Exercises for Practise, no Grand Assignment
  py: {
    id: 'py', base: '/me/courses/py', brand: 'Python, step by step', topics: false, startLabel: 'Start here · What is Python?',
    sideKey: 'nm7-pycourse-side', narrowKey: 'nm7-pycourse-side-narrow', rowsKey: 'nm7-pycourse-rows', loadOrder: loadPy, noCode: [0],
    // the two ways in (PLAN PY), under the course's name in the menu
    start: { note: 'No coding before? Start with Chapter 0.', first: '/me/courses/py/py-0-3', check: '/me/courses/py/start/py-start-check' },
  },
  // the JavaScript course: the same as Python's
  js: {
    id: 'js', base: '/me/courses/js', brand: 'JavaScript, step by step', topics: false, startLabel: 'Start here · What is JavaScript?',
    sideKey: 'nm7-jscourse-side', narrowKey: 'nm7-jscourse-side-narrow', rowsKey: 'nm7-jscourse-rows', loadOrder: loadJs, noCode: [0],
    start: { note: 'No coding before? Start with Chapter 0.', first: '/me/courses/js/js-0-3', check: '/me/courses/js/start/js-start-check' },
  },
  // the Prompt engineering course: the same screens, but no Chapter 0 and no quick check (no start note: nothing to
  // skip), no grand assignments, and its Practise is prompt challenges (Chapter 7: Python with a stub ask_ai())
  pe: {
    id: 'pe', base: '/me/courses/pe', brand: 'Prompt engineering, step by step', topics: false, startLabel: 'Start here · What AI and LLMs are',
    sideKey: 'nm7-pecourse-side', narrowKey: 'nm7-pecourse-side-narrow', rowsKey: 'nm7-pecourse-rows', loadOrder: loadPe,
    noGrand: true, practiseName: 'Prompt challenges',
  },
  // the GenAI engineering course: like Prompt engineering (no Chapter 0, no quick check, no grand assignments), and
  // every Practise is Python with stubs in place of the AI (Coding Practice)
  ge: {
    id: 'ge', base: '/me/courses/ge', brand: 'GenAI engineering, step by step', topics: false, startLabel: 'Start here · What a GenAI engineer builds',
    sideKey: 'nm7-gecourse-side', narrowKey: 'nm7-gecourse-side-narrow', rowsKey: 'nm7-gecourse-rows', loadOrder: loadGe,
    noGrand: true,
  },
  // the Statistics course: the same as GenAI engineering (plain Python practice on lists of made-up college data)
  st: {
    id: 'st', base: '/me/courses/st', brand: 'Statistics, step by step', topics: false, startLabel: 'Start here · Why analysts need statistics',
    sideKey: 'nm7-stcourse-side', narrowKey: 'nm7-stcourse-side-narrow', rowsKey: 'nm7-stcourse-rows', loadOrder: loadSt,
    noGrand: true,
  },
};
/** The course mode courses' addresses (MeLayout: no site menu there). */
export const COURSE_MODE_PATH = /^\/me\/courses\/(sql|dsa|py|js|pe|ge|st)(\/|$)/;
export const modeOf = (courseId) => COURSE_MODES[courseId] || COURSE_MODES.sql;
