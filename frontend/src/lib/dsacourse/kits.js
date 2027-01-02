// Code courses in course mode (PLAN DSA-BEGINNER, PLAN PY): the DSA, Python and JavaScript courses share their screens
// (pages/me/courses/mode/dsa). What differs between them is here, one kit per course, never copied into the screens:
//   brand          the course's name (titles, the cheat sheet PDF)
//   load           its files (lib/dsacourse/load.js, lib/pycourse/load.js, lib/jscourse/load.js, lib/pecourse/load.js,
//                  lib/gecourse/load.js, lib/agcourse/load.js, lib/pmcourse/load.js, lib/dacourse/load.js,
//                  lib/stcourse/load.js, lib/pbcourse/load.js, lib/excelcourse/load.js,
//                  lib/aptitudecourse/load.js, lib/mlcourse/load.js, lib/dlcourse/load.js,
//                  lib/nlcourse/load.js, lib/mlopscourse/load.js)
//   api            its server calls (/api/me/dsacourse, /api/me/pycourse, /api/me/jscourse, /api/me/pecourse,
//                  /api/me/gecourse, /api/me/agcourse, /api/me/pmcourse, /api/me/dacourse,
//                  /api/me/stcourse, /api/me/pbcourse, /api/me/excelcourse,
//                  /api/me/aptitudecourse, /api/me/mlcourse, /api/me/dlcourse, /api/me/nlcourse,
//                  /api/me/mlopscourse)
//   quickCheckId   the Start here quick check; skipChapter: the chapter a pass counts as done (DSA 1, Python 0);
//                  both null in a course with no quick check (Prompt engineering, GenAI engineering, Agentic AI,
//                  AI product management, Data analysis)
//   pythonOnly     every chapter is Python (the Python course): no language switch anywhere
//   onlyLang       the one language of a one-language course (Python, JavaScript); null for DSA
//   inputLabel     the Testcase box's label for a program's input (what input() or prompt() reads)
//   listName       the Practise list's name in a question's back link (Prompt engineering: Prompt challenges; AI product
//                  management: Practice tasks)
//   kind           the prefix of its Discuss threads and My notes ('dsa:<id>', 'py:<id>', 'js:<id>', 'pe:<id>', 'ge:<id>',
//                  'ag:<id>', 'pm:<id>', 'da:<id>', 'st:<id>', 'pb:<id>', 'excel:<id>', 'aptitude:<id>', 'ml:<id>', 'dl:<id>', 'nl:<id>',
//                  'mlops:<id>')
//   downloads      files a student downloads to try the lesson on their own computer ([{ href, label }]; the Power BI
//                  course's sample dataset), shown above a lesson's Practise list and on its assignment card
import { loadCourseFile, loadDsaOrder, loadGrand, hasCourseFile, loadStartItem } from './load';
import { loadMine, loadStart, sendCheck, sendGrand, sendResult } from './api';
import { apiOf } from './apiOf';
import { PY_LOAD } from '../pycourse/load';
import { JS_LOAD } from '../jscourse/load';
import { PE_LOAD } from '../pecourse/load';
import { GE_LOAD } from '../gecourse/load';
import { AG_LOAD } from '../agcourse/load';
import { PM_LOAD } from '../pmcourse/load';
import { DA_LOAD } from '../dacourse/load';
import { ST_LOAD } from '../stcourse/load';
import { PB_LOAD } from '../pbcourse/load';
import { PB_DOWNLOADS } from '../pbcourse/downloads';
import { EXCEL_LOAD } from '../excelcourse/load';
import { APT_LOAD } from '../aptitudecourse/load';
import { ML_LOAD } from '../mlcourse/load';
import { DL_LOAD } from '../dlcourse/load';
import { NL_LOAD } from '../nlcourse/load';
import { MLOPS_LOAD } from '../mlopscourse/load';

const PY_API = apiOf('pycourse');
const JS_API = apiOf('jscourse');
const PE_API = apiOf('pecourse');
const GE_API = apiOf('gecourse');
const AG_API = apiOf('agcourse');
const PM_API = apiOf('pmcourse');
const DA_API = apiOf('dacourse');
const ST_API = apiOf('stcourse');
const PB_API = apiOf('pbcourse');
const EXCEL_API = apiOf('excelcourse');
const APT_API = apiOf('aptitudecourse');
const ML_API = apiOf('mlcourse');
const DL_API = apiOf('dlcourse');
const NL_API = apiOf('nlcourse');
const MLOPS_API = apiOf('mlopscourse');

export const KITS = {
  dsa: {
    id: 'dsa', brand: 'DSA, visually', kind: 'dsa', quickCheckId: 'dsa-start-check', skipChapter: 1, pythonOnly: false, onlyLang: null,
    load: { loadCourseFile, loadGrand, loadStartItem, loadOrder: loadDsaOrder, hasCourseFile },
    api: { loadMine, loadStart, sendCheck, sendGrand, sendResult },
  },
  py: {
    id: 'py', brand: 'Python, step by step', kind: 'py', quickCheckId: 'py-start-check', skipChapter: 0, pythonOnly: true, onlyLang: 'python', noCode: [0], // Chapter 0: Exercises, no Python
    load: PY_LOAD,
    api: PY_API,
  },
  // the JavaScript course: built like the Python course, every chapter JavaScript (prompt() reads the input)
  js: {
    id: 'js', brand: 'JavaScript, step by step', kind: 'js', quickCheckId: 'js-start-check', skipChapter: 0, pythonOnly: false, onlyLang: 'javascript', noCode: [0],
    inputLabel: 'Input (what prompt() reads, one line each)',
    load: JS_LOAD,
    api: JS_API,
  },
  // the Prompt engineering course: no quick check and no Chapter 0; its practice items are prompt challenges (scored in
  // the browser, PeWorkspace) and, in Chapter 7, Python with a stub ask_ai()
  pe: {
    id: 'pe', brand: 'Prompt engineering, step by step', kind: 'pe', quickCheckId: null, skipChapter: null, pythonOnly: false, onlyLang: null,
    listName: 'Prompt challenges',
    load: PE_LOAD,
    api: PE_API,
  },
  // the GenAI engineering course: no quick check and no Chapter 0, like Prompt engineering; every practice item is
  // Python in the browser, with ask_ai() and small stub modules (files) in place of an LLM, a PDF loader, an embedding
  // model or a vector store
  ge: {
    id: 'ge', brand: 'GenAI engineering, step by step', kind: 'ge', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: GE_LOAD,
    api: GE_API,
  },
  // the Agentic AI course: built like GenAI engineering; every practice item is Python in the browser, with a scripted
  // practice LLM (llm.py) and small stub tools (tools.py) as files, so the student writes the agent's logic around them
  ag: {
    id: 'ag', brand: 'Agentic AI, step by step', kind: 'ag', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: AG_LOAD,
    api: AG_API,
  },
  // the AI product management course: built like the Prompt engineering course (no quick check, no Chapter 0, no code);
  // every practice item is a prompt or a short written PM task, scored by its checklist (PeWorkspace)
  pm: {
    id: 'pm', brand: 'AI product management, step by step', kind: 'pm', quickCheckId: null, skipChapter: null, pythonOnly: false, onlyLang: null,
    listName: 'Practice tasks',
    load: PM_LOAD,
    api: PM_API,
  },
  // the Data analysis course: built like GenAI engineering; every practice item is Python with pandas in the browser
  // (the problem's "packages": ["pandas"]), reading the problem's CSV files
  da: {
    id: 'da', brand: 'Data analysis with Python, step by step', kind: 'da', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: DA_LOAD,
    api: DA_API,
  },
  // the Statistics course: built like GenAI engineering; every practice item is plain Python in the browser on small
  // lists of made-up college data (the statistics module and the standard library, no numpy or pandas)
  st: {
    id: 'st', brand: 'Statistics, step by step', kind: 'st', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: ST_LOAD,
    api: ST_API,
  },
  // the Power BI course: built like the AI product management course (no quick check, no Chapter 0, nothing runs: Power
  // BI is a desktop app); every practice item is a DAX measure or a short written design answer, scored by its
  // checklist (PeWorkspace). downloads: the course's sample dataset (public/downloads/pb/), linked above the Practise list.
  pb: {
    id: 'pb', brand: 'Power BI, step by step', kind: 'pb', quickCheckId: null, skipChapter: null, pythonOnly: false, onlyLang: null,
    listName: 'Practice tasks',
    downloads: PB_DOWNLOADS,
    load: PB_LOAD,
    api: PB_API,
  },
  // the Excel course (PR EXCEL-L): the first Excel course moved into course mode. Every practice item is one formula
  // typed into a small sheet, judged in the browser by nm7's own spreadsheet engine (lib/excelcourse/judge.js, the
  // Excel workspace, mode/dsa/XlWorkspace.jsx). A lesson not upgraded yet keeps its 3 old Practise tasks (excel_tasks).
  excel: {
    id: 'excel', brand: 'Excel for data analysts', kind: 'excel', quickCheckId: null, skipChapter: null, pythonOnly: false, onlyLang: 'excel',
    listName: 'Practice tasks',
    load: EXCEL_LOAD,
    api: EXCEL_API,
  },
  // the Aptitude course (PR APT-L): Aptitude, visually moved into course mode. Every practice item is a test question
  // (one of the options, or a number typed in), marked again on the server (app/lessons/aptitudecourse.py), with its
  // worked solution shown once answered (AptExercise). A lesson of the first course keeps its 3 Placement aptitude
  // questions (aptitude_answers).
  aptitude: {
    id: 'aptitude', brand: 'Aptitude, visually', kind: 'aptitude', quickCheckId: null, skipChapter: null, pythonOnly: false, onlyLang: 'aptitude',
    listName: 'Practice questions',
    load: APT_LOAD,
    api: APT_API,
  },
  // the Machine learning course: built like Data analysis; every practice item is Python with numpy, pandas and
  // scikit-learn in the browser (the problem's "packages"), reading the problem's CSV files, numbers checked with the
  // problem's "tolerance"
  ml: {
    id: 'ml', brand: 'Machine learning, step by step', kind: 'ml', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: ML_LOAD,
    api: ML_API,
  },
  // the Deep learning course: built like Machine learning; every practice item is Python with numpy (pandas for a
  // course CSV) in the browser, a deep learning step worked out by hand; PyTorch is shown in the lessons to read
  dl: {
    id: 'dl', brand: 'Deep learning, step by step', kind: 'dl', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: DL_LOAD,
    api: DL_API,
  },
  // the NLP course: built like Deep learning; every practice item is plain Python (re, numpy or scikit-learn where a
  // lesson needs them) in the browser, an NLP step worked out by hand; spaCy and Hugging Face are shown to read
  nl: {
    id: 'nl', brand: 'NLP, step by step', kind: 'nl', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: NL_LOAD,
    api: NL_API,
  },
  // the MLOps course: built like NLP; every practice item is plain Python, numpy and pandas in the browser, the MLOps
  // logic written by the student; MLflow, DVC, FastAPI, Docker and GitHub Actions are shown to read
  mlops: {
    id: 'mlops', brand: 'MLOps, step by step', kind: 'mlops', quickCheckId: null, skipChapter: null, pythonOnly: true, onlyLang: 'python',
    load: MLOPS_LOAD,
    api: MLOPS_API,
  },
};
/** The kit of a code course ('dsa' for anything else, as before). */
export const kitOf = (courseId) => KITS[courseId] || KITS.dsa;
/** "Chapter 1" / "Chapter 0": the chapter a passed quick check skips, as students read it. */
export const skipName = (kit) => `Chapter ${kit.skipChapter}`;
