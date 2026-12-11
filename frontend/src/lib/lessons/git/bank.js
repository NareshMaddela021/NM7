// nm7 Practice, Git: the practice tasks (content/git/tasks/<level>.json, the task format in content/courses/README.md,
// "Git and GitHub basics"). Each task runs in the safe practice terminal (pages/me/courses/git/GitTerminal.jsx) and is
// judged there on the simulated Git. G1 has the Easy tasks; G2 and G3 add medium.json and hard.json. Task files load
// only on the Git pages.
const FILES = import.meta.glob('../../../content/git/tasks/*.json', { import: 'default' });

export const LEVELS = ['easy', 'medium', 'hard'];
export const TASK_ID = /^git-[emh][0-9]{1,3}$/;
export const PRACTICE_PATH = '/me/practice/git';
export const taskPath = (id) => `${PRACTICE_PATH}/${id}`;
const num = (id) => Number(String(id).replace(/^git-[emh]/, '')) || 0;

let all = null;
/** Every task, Easy first, in id order. */
export function loadTasks() {
  if (!all) {
    all = Promise.all(Object.values(FILES).map((load) => load()))
      .then((fs) => fs.flatMap((f) => f.tasks || []).sort((a, b) => LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level) || num(a.id) - num(b.id)))
      .catch((e) => { all = null; throw e; });
  }
  return all;
}
export async function loadTask(id) {
  return (await loadTasks()).find((t) => t.id === id) || null;
}
