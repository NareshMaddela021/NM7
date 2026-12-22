// Code courses in course mode (PLAN DSA-BEGINNER, PLAN PY): the DSA course and the Python course share their screens
// (pages/me/courses/mode/dsa). What differs between them is here, one kit per course, never copied into the screens:
//   brand          the course's name (titles, the cheat sheet PDF)
//   load           its files (lib/dsacourse/load.js, lib/pycourse/load.js)
//   api            its server calls (/api/me/dsacourse, /api/me/pycourse)
//   quickCheckId   the Start here quick check; skipChapter: the chapter a pass counts as done (DSA 1, Python 0)
//   pythonOnly     every chapter is Python (the Python course): no language switch anywhere
//   kind           the prefix of its Discuss threads and My notes ('dsa:<id>', 'py:<id>')
import { loadCourseFile, loadDsaOrder, loadGrand, hasCourseFile, loadStartItem } from './load';
import { loadMine, loadStart, sendCheck, sendGrand, sendResult } from './api';
import { apiOf } from './apiOf';
import { PY_LOAD } from '../pycourse/load';

const PY_API = apiOf('pycourse');

export const KITS = {
  dsa: {
    id: 'dsa', brand: 'DSA, visually', kind: 'dsa', quickCheckId: 'dsa-start-check', skipChapter: 1, pythonOnly: false,
    load: { loadCourseFile, loadGrand, loadStartItem, loadOrder: loadDsaOrder, hasCourseFile },
    api: { loadMine, loadStart, sendCheck, sendGrand, sendResult },
  },
  py: {
    id: 'py', brand: 'Python, step by step', kind: 'py', quickCheckId: 'py-start-check', skipChapter: 0, pythonOnly: true, noCode: [0], // Chapter 0: Exercises, no Python
    load: PY_LOAD,
    api: PY_API,
  },
};
/** The kit of a code course ('dsa' for anything else, as before). */
export const kitOf = (courseId) => KITS[courseId] || KITS.dsa;
/** "Chapter 1" / "Chapter 0": the chapter a passed quick check skips, as students read it. */
export const skipName = (kit) => `Chapter ${kit.skipChapter}`;
