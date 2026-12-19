// DSA course (PLAN DSA-BEGINNER): the course's own files, each loaded only when its screen opens (one small chunk
// per file, never in the course page): a lesson's course file (intro card and the 10 problems and the assignment,
// content/dsacourse/lessons/<id>.json), a chapter's grand assignment (content/dsacourse/grand/<chapter id>.json),
// a Start here item (content/dsacourse/start/<id>.json) and the order (content/dsacourse/order.json). A file that is
// not written yet is simply not there: the loader answers null and the screen says it is coming soon.
const LESSONS = import.meta.glob('../../content/dsacourse/lessons/*.json', { import: 'default' });
const GRAND = import.meta.glob('../../content/dsacourse/grand/*.json', { import: 'default' });
const START = import.meta.glob('../../content/dsacourse/start/*.json', { import: 'default' });
const ORDER = import.meta.glob('../../content/dsacourse/order.json', { import: 'default' });

const cache = new Map();
function load(files, path) {
  if (!files[path]) return Promise.resolve(null);
  if (!cache.has(path)) cache.set(path, files[path]().then((x) => x || null, () => { cache.delete(path); return null; }));
  return cache.get(path);
}

/** A lesson's course file, only once it is finished (a draft is not shown to students). */
export const loadCourseFile = (lessonId) => load(LESSONS, `../../content/dsacourse/lessons/${lessonId}.json`).then((x) => (x?.finished === true ? x : null));
/** A chapter's grand assignment ({ chapter, finished, problem }), only once finished. */
export const loadGrand = (chapterId) => load(GRAND, `../../content/dsacourse/grand/${chapterId}.json`).then((x) => (x?.finished === true ? x : null));
/** A Start here item's file. */
export const loadStartItem = (id) => load(START, `../../content/dsacourse/start/${id}.json`);
/** The course order (order.json). */
export const loadDsaOrder = () => load(ORDER, '../../content/dsacourse/order.json');
/** Is there a finished course file for this lesson? (No loading: the file list only.) */
export const hasCourseFile = (lessonId) => !!LESSONS[`../../content/dsacourse/lessons/${lessonId}.json`];
/** For tests. */
export const _resetDsaLoad = () => cache.clear();
