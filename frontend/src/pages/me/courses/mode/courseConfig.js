// PLAN DSA-BEGINNER: the course mode serves two courses with the same layout, rules and progress: SQL
// (/me/courses/sql, PR CM1) and DSA (/me/courses/dsa). What differs is here, never copied into the screens:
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

export const COURSE_MODES = {
  sql: {
    id: 'sql', base: BASE, brand: 'SQL, step by step', topics: true, startLabel: 'Start here · What is SQL?',
    sideKey: 'nm7-sqlcourse-side', narrowKey: 'nm7-sqlcourse-side-narrow', rowsKey: 'nm7-sqlcourse-rows', loadOrder,
  },
  dsa: {
    id: 'dsa', base: '/me/courses/dsa', brand: 'DSA, visually', topics: false, startLabel: 'Start here · What is DSA?',
    sideKey: 'nm7-dsacourse-side', narrowKey: 'nm7-dsacourse-side-narrow', rowsKey: 'nm7-dsacourse-rows', loadOrder: loadDsa,
  },
};
/** The course mode courses' addresses (MeLayout: no site menu there). */
export const COURSE_MODE_PATH = /^\/me\/courses\/(sql|dsa)(\/|$)/;
export const modeOf = (courseId) => COURSE_MODES[courseId] || COURSE_MODES.sql;
