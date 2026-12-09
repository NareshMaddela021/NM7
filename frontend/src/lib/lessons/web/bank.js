// nm7 Courses, How the web works and APIs: the API practice bank's words (content/courses/web/practice/<level>.json:
// easy from W1, medium and hard added later). The server keeps each task's check (backend app/practice_api/tasks).
// Loaded only when a page needs it.
const FILES = import.meta.glob('../../../content/courses/web/practice/*.json', { import: 'default' });
export const LEVELS = ['easy', 'medium', 'hard'];

let all = null;
/** Every task in level order: [{ id, level, title, task, start, hint, hints }]. */
export function loadBank() {
  if (!all) {
    all = Promise.all(Object.values(FILES).map((f) => f()))
      .then((files) => files.sort((a, b) => LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level)).flatMap((f) => f.tasks.map((t) => ({ ...t, level: f.level }))))
      .catch((e) => { all = null; throw e; });
  }
  return all;
}
export const taskById = async (id) => (await loadBank()).find((t) => t.id === id) || null;

/** The Networking and security questions a lesson links ({ id, text }), loaded with the questions file. */
export async function loadMcqs(ids) {
  if (!ids?.length) return [];
  const qs = (await import('../../../content/aptitude/questions/networking-security.json')).default;
  return ids.map((id) => qs.find((q) => q.id === id)).filter(Boolean).map((q) => ({ id: q.id, text: q.text }));
}
export const MCQ_TOPIC = 'networking-security';
