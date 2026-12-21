// The practice problem pages on a computer (coding, Programming basics and SQL problems): the page fits the window
// with no page scroll, Run and Submit stay in view, and the dashboard's side menu folds to icons so the editor gets
// the width. The CSS is in styles/practice.css (.pp-fit); these are the numbers and rules it follows, kept here so
// they can be tested.

/** The problem pages: /me/practice/coding/<id>, /me/practice/basics/<id> (not a checkpoint) and /me/practice/sql/<id>. */
const PROBLEM = /^\/me\/practice\/(coding|sql|basics)\/(?!checkpoint(\/|$))[^/]+\/?$/;
export const isProblemPage = (pathname) => PROBLEM.test(String(pathname || ''));
/** A course coding question or assignment open in the coding layout: /me/courses/<course>/<lesson>?part=practise|assignment&q=... */
export function isCourseQuestion(pathname, search) {
  if (!/^\/me\/courses\/[^/]+\/[^/]+\/?$/.test(String(pathname || ''))) return false;
  const q = new URLSearchParams(search || '');
  return !!q.get('q') && ['practise', 'assignment'].includes(q.get('part'));
}

/**
 * Whether the side menu shows folded. On a problem page it folds by itself unless the person used the menu button
 * there (`pageFold`, this visit only); everywhere else it is the person's saved "Collapse menu" choice, which a problem
 * page never changes.
 */
export function shownFolded(saved, onProblem, pageFold) {
  if (!onProblem) return !!saved;
  return pageFold === null || pageFold === undefined ? true : !!pageFold;
}

/** The code / Testcase split on the coding page: the editor's share (%) of the height the two panels have. */
export const CODE_SPLIT = { min: 30, max: 85, def: 66, step: 2 };
export const clampCodeSplit = (n) => {
  const v = Number(n);
  return Math.min(CODE_SPLIT.max, Math.max(CODE_SPLIT.min, Math.round(Number.isFinite(v) && n !== null && n !== '' ? v : CODE_SPLIT.def)));
};
/** grid-template-rows for the code panel, the drag handle and the Testcase panel. */
export const codeRows = (split) => {
  const s = clampCodeSplit(split);
  return `minmax(0, ${s}fr) 10px minmax(0, ${100 - s}fr)`;
};
/** The pointer's y as a % of the box's height (for the code / Testcase handle). */
export const percentY = (ev, box) => ((ev.clientY - box.top) / box.height) * 100;

/** The heights the fitted page is built from, in px (the same numbers as .pp-fit in practice.css). */
export const FIT = { top: 64, pad: 12, nav: 44, gap: 8, toolbar: 52, handle: 10, actions: 44 };

/**
 * The fitted coding page in a window `height` px tall: { grid, editor, tests, actionsBottom }. editor is the code
 * box's height under its toolbar; actionsBottom is where the Debug / Run / Submit row ends (it must be inside the
 * window). Used by the tests to check a 1366 x 650 window.
 */
export function fitHeights(height, split = CODE_SPLIT.def) {
  const page = height - FIT.top - 2 * FIT.pad;
  const grid = page - FIT.nav - FIT.gap;
  const panels = grid - FIT.actions - FIT.gap - FIT.handle;
  const s = clampCodeSplit(split) / 100;
  const codePane = panels * s;
  return { grid, editor: Math.floor(codePane - FIT.toolbar), tests: Math.floor(panels - codePane), actionsBottom: FIT.top + FIT.pad + page };
}
