// nm7 Practice, Excel: the practice tasks (content/excel/tasks/<level>.json, format in content/courses/README.md,
// Excel section). Each task is a small sheet, a cell to write a formula in, an optional fill down or right, and the
// right formula; the live sheet judges it (lib/excel/judge.js). E1 has the Easy tasks, E2 adds medium.json, E3
// hard.json. Task files load only on the Excel pages.
const FILES = import.meta.glob('../../content/excel/tasks/*.json', { import: 'default' });

export const LEVELS = ['easy', 'medium', 'hard'];
export const LEVEL_KEY = { easy: 'xl.easy', medium: 'xl.medium', hard: 'xl.hard' };
export const TASK_ID = /^excel-[emh][0-9]{1,3}$/;
export const PRACTICE_PATH = '/me/practice/excel';
export const taskPath = (id) => `${PRACTICE_PATH}/${id}`;

let all = null;
/** Every task, Easy first, in file order. */
export function loadTasks() {
  if (!all) {
    all = Promise.all(Object.entries(FILES).map(([p, load]) => load().then((f) => ({ p, f }))))
      .then((xs) => xs.flatMap(({ f }) => f.tasks || []).sort((a, b) => LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level) || num(a.id) - num(b.id)))
      .catch((e) => { all = null; throw e; });
  }
  return all;
}
const num = (id) => Number(String(id).replace(/^excel-[emh]/, '')) || 0;

export async function loadTask(id) {
  return (await loadTasks()).find((t) => t.id === id) || null;
}
