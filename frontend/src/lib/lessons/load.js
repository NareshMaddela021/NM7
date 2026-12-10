// nm7 Courses: a lesson's JSON, loaded when its page opens. Kept out of lib/lessons/index.js so the course pages, which
// only need to know which lessons are in the app, don't carry a loader for every lesson file.
import { withLabels } from './labels';

const LESSON_FILES = import.meta.glob('../../content/courses/*/lessons/*.json', { import: 'default' });
const pathOf = (course, id) => `../../content/courses/${course}/lessons/${id}.json`;
const cache = new Map();

/** The lesson's JSON as it is in the file (null when it is not in the app); students get it through withOverrides. */
export function loadLesson(courseId, id) {
  const p = pathOf(courseId, id);
  if (!LESSON_FILES[p]) return Promise.resolve(null);
  if (!cache.has(p)) cache.set(p, LESSON_FILES[p]().then(withLabels, (e) => { cache.delete(p); throw e; }));
  return cache.get(p);
}
