// SQL course mode (PR CM1): where the course mode reads its data. Every source is a shared contract of PLAN CM that
// another PR fills (CM2 the sample databases, CM3 the course order and Start here, CM4 the course coding questions).
// Each is found with import.meta.glob, so a file that is not in the app yet is simply not there (no import fails) and
// the same code reads it once it lands: no change here is needed when the other PRs merge, only data appears.
//   order      content/sqlcourse/order.json (CM3); without it, the order is worked out from the course catalog
//              (content/courses/sql/course.json) with the Start here items listed below
//   questions  lib/sqlcourse/questions.js loadQuestions(lessonId) (CM4), else content/sqlcourse/questions/<id>.json;
//              without either, null (the coding screens show the existing in-course practice)
//   databases  lib/sqlcourse/db.js loadDb(dbId) (CM2), else content/sqlcourse/db/<dbId>.sql + .meta.json; and
//              content/sqlcourse/db/chapters.json for each chapter's databases
//   DatabaseBox.jsx / ShowTables.jsx in this folder (CM2); without them, the small fallbacks in DbFallback.jsx
// Every loader is lazy (its own chunk) and never throws: a file that fails to load counts as not there.
import { courseById } from '../../../../lib/lessons';

const ORDER = import.meta.glob('../../../../content/sqlcourse/order.json', { import: 'default' });
const QUESTIONS_LIB = import.meta.glob('../../../../lib/sqlcourse/questions.js');
const QUESTION_FILES = import.meta.glob('../../../../content/sqlcourse/questions/*.json', { import: 'default' });
const DB_LIB = import.meta.glob('../../../../lib/sqlcourse/db.js');
const DB_SQL = import.meta.glob('../../../../content/sqlcourse/db/*.sql', { query: '?raw', import: 'default' });
const DB_META = import.meta.glob('../../../../content/sqlcourse/db/*.meta.json', { import: 'default' });
const CHAPTER_DBS = import.meta.glob('../../../../content/sqlcourse/db/chapters.json', { import: 'default' });
const BOX = import.meta.glob('./DatabaseBox.jsx');
const TABLES = import.meta.glob('./ShowTables.jsx');

const first = (files) => Object.values(files)[0] || null;
const safe = (load, fallback = null) => (load ? Promise.resolve().then(load).then((x) => x ?? fallback, () => fallback) : Promise.resolve(fallback));

export const COURSE_ID = 'sql';
/** The database names the course uses (CM2), for the line under the coding list before a database's meta loads. */
export const DB_NAMES = { college: 'College', hospital: 'Hospital', company: 'Company', shop: 'Online shop', bank: 'Bank', food: 'Food delivery', cricket: 'Cricket league' };
/** Each chapter's databases (the plan's list, the same as CM2's chapters.json) until that file is in the app. */
export const CHAPTER_DB_DEFAULT = { 1: ['college'], 2: ['hospital'], 3: ['college', 'company'], 4: ['shop'], 5: ['bank', 'company'], 6: ['cricket'], 7: ['food'], 8: ['company'], 9: ['shop'], 10: ['college', 'hospital', 'company', 'shop', 'bank', 'food', 'cricket'] };

/** The Start here section (CM3 lists it in order.json; these are the same four items until then). */
export const START_HERE_DEFAULT = [
  { id: 'what-is-sql', kind: 'video', title: 'What is SQL, where it is used and why', minutes: 6 },
  { id: 'sql-in-real-life', kind: 'reading', title: 'SQL in real life', minutes: 5 },
  { id: 'syllabus', kind: 'syllabus', title: 'Course syllabus', minutes: 3 },
  { id: 'quick-check', kind: 'quiz', title: 'Quick check', minutes: 3 },
];

/** The order worked out from the course catalog: chapters and lessons as course.json lists them. */
export function orderFromCatalog(course = courseById(COURSE_ID)) {
  return {
    fallback: true,
    startHere: START_HERE_DEFAULT,
    chapters: (course?.chapters || []).map((ch) => ({
      n: ch.n,
      title: ch.title,
      db: CHAPTER_DB_DEFAULT[ch.n] || [],
      lessons: ch.lessons.map((l) => ({ id: l.id, display: `${ch.n}.${l.n}`, title: l.title, badge: null, minutes: null })),
    })),
  };
}

/** A usable order.json (the contract's shape), or null. */
export function validOrder(o) {
  if (!o || !Array.isArray(o.chapters) || !o.chapters.length) return null;
  const chapters = o.chapters.filter((c) => Number.isInteger(c?.n) && Array.isArray(c.lessons)).map((c) => ({
    n: c.n, title: String(c.title || `Chapter ${c.n}`), db: Array.isArray(c.db) ? c.db : CHAPTER_DB_DEFAULT[c.n] || [],
    lessons: c.lessons.filter((l) => l && typeof l.id === 'string').map((l) => ({ id: l.id, display: String(l.display || ''), title: String(l.title || l.id), badge: l.badge === 'new' || l.badge === 'moved' ? l.badge : null, minutes: Number.isFinite(l.minutes) ? l.minutes : null })),
  }));
  if (!chapters.length) return null;
  const startHere = Array.isArray(o.startHere) && o.startHere.length ? o.startHere.filter((s) => s && typeof s.id === 'string') : START_HERE_DEFAULT;
  return { ...o, fallback: false, startHere, chapters };
}

let orderPromise = null;
/** The course order: CM3's order.json when it is in the app, else the catalog's. */
export function loadOrder() {
  if (!orderPromise) orderPromise = safe(first(ORDER)).then((o) => validOrder(o) || orderFromCatalog());
  return orderPromise;
}

/** A lesson's course coding questions ({ lesson, questions: [...] }), or null when CM4 has none for it yet. */
export async function loadCourseQuestions(lessonId) {
  const lib = first(QUESTIONS_LIB);
  if (lib) {
    const x = await safe(() => lib().then((m) => m.loadQuestions?.(lessonId)));
    if (x?.questions?.length) return x;
  }
  const file = QUESTION_FILES[`../../../../content/sqlcourse/questions/${lessonId}.json`];
  const x = await safe(file);
  return x?.questions?.length ? x : null;
}

/** One sample database: { sql, meta } (meta may be null), or null when CM2's files are not in the app. */
export async function loadDatabase(dbId) {
  const lib = first(DB_LIB);
  if (lib) {
    const x = await safe(() => lib().then((m) => m.loadDb?.(dbId)));
    if (x?.sql) return x;
  }
  const sql = await safe(DB_SQL[`../../../../content/sqlcourse/db/${dbId}.sql`]);
  if (!sql) return null;
  const meta = await safe(DB_META[`../../../../content/sqlcourse/db/${dbId}.meta.json`]);
  return { sql, meta };
}

/** A chapter's database ids (CM2's chapters.json, else the plan's list), or what order.json says for it. */
export async function chapterDbs(n, fromOrder) {
  const lib = first(DB_LIB);
  if (lib) {
    const x = await safe(() => lib().then((m) => m.dbsForChapter?.(n)));
    if (Array.isArray(x) && x.length) return x;
  }
  const all = await safe(first(CHAPTER_DBS));
  const list = all?.[String(n)];
  if (Array.isArray(list) && list.length) return list;
  return Array.isArray(fromOrder) && fromOrder.length ? fromOrder : CHAPTER_DB_DEFAULT[n] || [];
}

/** CM2's Database box and Show tables components, when they are in the app (else null: the fallbacks draw). */
export const loadDatabaseBox = () => safe(first(BOX) && (() => first(BOX)().then((m) => m.default)));
export const loadShowTables = () => safe(first(TABLES) && (() => first(TABLES)().then((m) => m.default)));

/** For tests: forget the order read. */
export const _resetSources = () => { orderPromise = null; };
