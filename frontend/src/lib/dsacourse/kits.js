// Code courses in course mode (PLAN DSA-BEGINNER, PLAN PY): the DSA, Python and JavaScript courses share their screens
// (pages/me/courses/mode/dsa). What differs between them is here, one kit per course, never copied into the screens:
//   brand          the course's name (titles, the cheat sheet PDF)
//   load           its files (lib/dsacourse/load.js, lib/pycourse/load.js, lib/jscourse/load.js, lib/pecourse/load.js,
//                  lib/pmcourse/load.js)
//   api            its server calls (/api/me/dsacourse, /api/me/pycourse, /api/me/jscourse, /api/me/pecourse,
//                  /api/me/pmcourse)
//   quickCheckId   the Start here quick check; skipChapter: the chapter a pass counts as done (DSA 1, Python 0);
//                  both null in a course with no quick check (Prompt engineering, AI product management)
//   pythonOnly     every chapter is Python (the Python course): no language switch anywhere
//   onlyLang       the one language of a one-language course (Python, JavaScript); null for DSA
//   inputLabel     the Testcase box's label for a program's input (what input() or prompt() reads)
//   listName       the Practise list's name in a question's back link (Prompt engineering: Prompt challenges; AI product
//                  management: Practice tasks)
//   kind           the prefix of its Discuss threads and My notes ('dsa:<id>', 'py:<id>', 'js:<id>', 'pe:<id>', 'pm:<id>')
import { loadCourseFile, loadDsaOrder, loadGrand, hasCourseFile, loadStartItem } from './load';
import { loadMine, loadStart, sendCheck, sendGrand, sendResult } from './api';
import { apiOf } from './apiOf';
import { PY_LOAD } from '../pycourse/load';
import { JS_LOAD } from '../jscourse/load';
import { PE_LOAD } from '../pecourse/load';
import { PM_LOAD } from '../pmcourse/load';

const PY_API = apiOf('pycourse');
const JS_API = apiOf('jscourse');
const PE_API = apiOf('pecourse');
const PM_API = apiOf('pmcourse');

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
  // the AI product management course: built like the Prompt engineering course (no quick check, no Chapter 0, no code);
  // every practice item is a prompt or a short written PM task, scored by its checklist (PeWorkspace)
  pm: {
    id: 'pm', brand: 'AI product management, step by step', kind: 'pm', quickCheckId: null, skipChapter: null, pythonOnly: false, onlyLang: null,
    listName: 'Practice tasks',
    load: PM_LOAD,
    api: PM_API,
  },
};
/** The kit of a code course ('dsa' for anything else, as before). */
export const kitOf = (courseId) => KITS[courseId] || KITS.dsa;
/** "Chapter 1" / "Chapter 0": the chapter a passed quick check skips, as students read it. */
export const skipName = (kit) => `Chapter ${kit.skipChapter}`;
