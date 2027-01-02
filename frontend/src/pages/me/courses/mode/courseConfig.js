// PLAN DSA-BEGINNER: the course mode serves the courses with the same layout, rules and progress: SQL
// (/me/courses/sql, PR CM1), DSA (/me/courses/dsa) and, PLAN PY, Python (/me/courses/py, the DSA screens),
// JavaScript (/me/courses/js, the same), Prompt engineering (/me/courses/pe, the same), GenAI engineering
// (/me/courses/ge, the same), Agentic AI (/me/courses/ag, the same), AI product management (/me/courses/pm, the
// same), Data analysis (/me/courses/da, the same), Statistics (/me/courses/st), Power BI (/me/courses/pb), Excel
// (/me/courses/excel, PR EXCEL-L) and Aptitude (/me/courses/aptitude, PR APT-L). What differs is here, never copied into the screens:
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
      // exams: the exams a lesson is asked in (the Aptitude course's filter, PR APT-L); other courses have none
      lessons: c.lessons.filter((l) => l && typeof l.id === 'string').map((l) => ({ id: l.id, display: String(l.display || ''), title: String(l.title || l.id), minutes: Number.isFinite(l.minutes) ? l.minutes : null, ...(Array.isArray(l.exams) ? { exams: l.exams.filter((e) => typeof e === 'string') } : {}) })),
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
// the Agentic AI course's order the same way (content/agcourse/order.json)
let agOrder = null;
const loadAg = () => {
  if (!agOrder) agOrder = import('../../../../lib/agcourse/load').then((m) => m.AG_LOAD.loadOrder()).then(dsaOrderOf, () => { agOrder = null; return null; });
  return agOrder;
};
// the AI product management course's order the same way (content/pmcourse/order.json)
let pmOrder = null;
const loadPm = () => {
  if (!pmOrder) pmOrder = import('../../../../lib/pmcourse/load').then((m) => m.PM_LOAD.loadOrder()).then(dsaOrderOf, () => { pmOrder = null; return null; });
  return pmOrder;
};
// the Data analysis course's order the same way (content/dacourse/order.json)
let daOrder = null;
const loadDa = () => {
  if (!daOrder) daOrder = import('../../../../lib/dacourse/load').then((m) => m.DA_LOAD.loadOrder()).then(dsaOrderOf, () => { daOrder = null; return null; });
  return daOrder;
};

// the Statistics course's order the same way (content/stcourse/order.json)
let stOrder = null;
const loadSt = () => {
  if (!stOrder) stOrder = import('../../../../lib/stcourse/load').then((m) => m.ST_LOAD.loadOrder()).then(dsaOrderOf, () => { stOrder = null; return null; });
  return stOrder;
};
// the Power BI course's order the same way (content/pbcourse/order.json)
let pbOrder = null;
const loadPb = () => {
  if (!pbOrder) pbOrder = import('../../../../lib/pbcourse/load').then((m) => m.PB_LOAD.loadOrder()).then(dsaOrderOf, () => { pbOrder = null; return null; });
  return pbOrder;
};
// the Excel course's order the same way (content/excelcourse/order.json)
let excelOrder = null;
const loadExcel = () => {
  if (!excelOrder) excelOrder = import('../../../../lib/excelcourse/load').then((m) => m.EXCEL_LOAD.loadOrder()).then(dsaOrderOf, () => { excelOrder = null; return null; });
  return excelOrder;
};
// the Aptitude course's order the same way (content/aptitudecourse/order.json, PR APT-L)
let aptOrder = null;
const loadApt = () => {
  if (!aptOrder) aptOrder = import('../../../../lib/aptitudecourse/load').then((m) => m.APT_LOAD.loadOrder()).then(dsaOrderOf, () => { aptOrder = null; return null; });
  return aptOrder;
};
// the Machine learning course's order the same way (content/mlcourse/order.json)
let mlOrder = null;
const loadMl = () => {
  if (!mlOrder) mlOrder = import('../../../../lib/mlcourse/load').then((m) => m.ML_LOAD.loadOrder()).then(dsaOrderOf, () => { mlOrder = null; return null; });
  return mlOrder;
};
// the Deep learning course's order the same way (content/dlcourse/order.json)
let dlOrder = null;
const loadDl = () => {
  if (!dlOrder) dlOrder = import('../../../../lib/dlcourse/load').then((m) => m.DL_LOAD.loadOrder()).then(dsaOrderOf, () => { dlOrder = null; return null; });
  return dlOrder;
};
// the MLOps course's order the same way (content/mlopscourse/order.json)
let mlopsOrder = null;
const loadMlops = () => {
  if (!mlopsOrder) mlopsOrder = import('../../../../lib/mlopscourse/load').then((m) => m.MLOPS_LOAD.loadOrder()).then(dsaOrderOf, () => { mlopsOrder = null; return null; });
  return mlopsOrder;
};
// the NLP course's order the same way (content/nlcourse/order.json)
let nlOrder = null;
const loadNl = () => {
  if (!nlOrder) nlOrder = import('../../../../lib/nlcourse/load').then((m) => m.NL_LOAD.loadOrder()).then(dsaOrderOf, () => { nlOrder = null; return null; });
  return nlOrder;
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
  // the Agentic AI course: the same as GenAI engineering (Python practice with a scripted practice LLM and stub tools)
  ag: {
    id: 'ag', base: '/me/courses/ag', brand: 'Agentic AI, step by step', topics: false, startLabel: 'Start here · What an AI agent is',
    sideKey: 'nm7-agcourse-side', narrowKey: 'nm7-agcourse-side-narrow', rowsKey: 'nm7-agcourse-rows', loadOrder: loadAg,
    noGrand: true,
  },
  // the AI product management course: built like the Prompt engineering course (no Chapter 0, no quick check, no grand
  // assignments) and no code at all; its Practise is practice tasks (a prompt or a short written PM task)
  pm: {
    id: 'pm', base: '/me/courses/pm', brand: 'AI product management, step by step', topics: false, startLabel: 'Start here · What an AI product manager does',
    sideKey: 'nm7-pmcourse-side', narrowKey: 'nm7-pmcourse-side-narrow', rowsKey: 'nm7-pmcourse-rows', loadOrder: loadPm,
    noGrand: true, practiseName: 'Practice tasks',
  },
  // the Data analysis course: the same as GenAI engineering (Python practice, here with pandas and CSV files)
  da: {
    id: 'da', base: '/me/courses/da', brand: 'Data analysis with Python, step by step', topics: false, startLabel: 'Start here · What an analyst does with Python',
    sideKey: 'nm7-dacourse-side', narrowKey: 'nm7-dacourse-side-narrow', rowsKey: 'nm7-dacourse-rows', loadOrder: loadDa,
    noGrand: true,
  },
  // the Statistics course: the same as GenAI engineering (plain Python practice, no quick check, no grand assignments)
  st: {
    id: 'st', base: '/me/courses/st', brand: 'Statistics, step by step', topics: false, startLabel: 'Start here · Why analysts need statistics',
    sideKey: 'nm7-stcourse-side', narrowKey: 'nm7-stcourse-side-narrow', rowsKey: 'nm7-stcourse-rows', loadOrder: loadSt,
    noGrand: true,
  },
  // the Power BI course: built like AI product management (no quick check, no Chapter 0, no grand
  // assignments, nothing runs here); its Practise is practice tasks (a DAX measure or a short written design answer)
  pb: {
    id: 'pb', base: '/me/courses/pb', brand: 'Power BI, step by step', topics: false, startLabel: 'Start here · What Power BI is',
    sideKey: 'nm7-pbcourse-side', narrowKey: 'nm7-pbcourse-side-narrow', rowsKey: 'nm7-pbcourse-rows', loadOrder: loadPb,
    noGrand: true, practiseName: 'Practice tasks',
  },
  // the Excel course (PR EXCEL-L): the first Excel course moved into course mode (its 49 lessons keep their ids, so
  // /me/courses/excel/excel-6-4 still opens 6.4); no quick check, no grand assignments, a formula per practice task
  excel: {
    id: 'excel', base: '/me/courses/excel', brand: 'Excel for data analysts', topics: false, startLabel: 'Start here · Why Excel matters',
    sideKey: 'nm7-excelcourse-side', narrowKey: 'nm7-excelcourse-side-narrow', rowsKey: 'nm7-excelcourse-rows', loadOrder: loadExcel,
    noGrand: true, practiseName: 'Practice tasks',
  },
  // the Aptitude course (PR APT-L): no Start here, no Chapter 0, no quick check, no grand assignments; Chapters 1 to 22
  // with 120 lessons. Its Practise is 10 questions (an option or a number) with a worked solution after each, and the
  // menu filters lessons by exam (examFilterKey: the chosen exam, remembered in this browser).
  aptitude: {
    id: 'aptitude', base: '/me/courses/aptitude', brand: 'Aptitude, visually', topics: false, startLabel: null,
    sideKey: 'nm7-aptitudecourse-side', narrowKey: 'nm7-aptitudecourse-side-narrow', rowsKey: 'nm7-aptitudecourse-rows', loadOrder: loadApt,
    noGrand: true, practiseName: 'Practice questions', examFilterKey: 'nm7-aptitudecourse-exam',
  },
  // the Machine learning course: the same as Data analysis (Python practice with numpy, pandas and scikit-learn, no
  // quick check, no grand assignments); Start here is four videos, 0.1 to 0.4
  ml: {
    id: 'ml', base: '/me/courses/ml', brand: 'Machine learning, step by step', topics: false, startLabel: 'Start here · What is machine learning',
    sideKey: 'nm7-mlcourse-side', narrowKey: 'nm7-mlcourse-side-narrow', rowsKey: 'nm7-mlcourse-rows', loadOrder: loadMl,
    noGrand: true,
  },
  // the Deep learning course: the same as Machine learning (Python practice with numpy, no quick check, no grand
  // assignments); Start here is four videos, 0.1 to 0.4
  dl: {
    id: 'dl', base: '/me/courses/dl', brand: 'Deep learning, step by step', topics: false, startLabel: 'Start here · What is deep learning',
    sideKey: 'nm7-dlcourse-side', narrowKey: 'nm7-dlcourse-side-narrow', rowsKey: 'nm7-dlcourse-rows', loadOrder: loadDl,
    noGrand: true,
  },
  // the NLP course: the same as Deep learning (plain Python practice, no quick check, no grand assignments); Start
  // here is three videos, 0.1 to 0.3
  nl: {
    id: 'nl', base: '/me/courses/nl', brand: 'NLP, step by step', topics: false, startLabel: 'Start here · What is NLP',
    sideKey: 'nm7-nlcourse-side', narrowKey: 'nm7-nlcourse-side-narrow', rowsKey: 'nm7-nlcourse-rows', loadOrder: loadNl,
    noGrand: true,
  },
  // the MLOps course: the same as NLP (plain Python, numpy and pandas practice, no quick check, no grand assignments);
  // Start here is three videos, 0.1 to 0.3
  mlops: {
    id: 'mlops', base: '/me/courses/mlops', brand: 'MLOps, step by step', topics: false, startLabel: 'Start here · What is MLOps',
    sideKey: 'nm7-mlopscourse-side', narrowKey: 'nm7-mlopscourse-side-narrow', rowsKey: 'nm7-mlopscourse-rows', loadOrder: loadMlops,
    noGrand: true,
  },
};
/** The course mode courses' addresses (MeLayout: no site menu there). */
export const COURSE_MODE_PATH = /^\/me\/courses\/(sql|dsa|py|js|pe|ge|ag|pm|da|st|pb|excel|aptitude|ml|dl|nl|mlops)(\/|$)/;
export const modeOf = (courseId) => COURSE_MODES[courseId] || COURSE_MODES.sql;
