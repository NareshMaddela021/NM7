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

/** PLAN PY: the same loaders for any code course's files ({ LESSONS, GRAND, START, ORDER } globs under `dir`, the
 *  folder as the globs name it: '../../content/dsacourse'). lib/pycourse/load.js makes the Python course's. */
export function makeLoad({ LESSONS: lessons, GRAND: grand, START: start, ORDER: order }, dir) {
  return {
    /** A lesson's course file, only once it is finished (a draft is not shown to students). */
    loadCourseFile: (lessonId) => load(lessons, `${dir}/lessons/${lessonId}.json`).then((x) => (x?.finished === true ? x : null)),
    /** A chapter's grand assignment ({ chapter, finished, problem }), only once finished. */
    loadGrand: (chapterId) => load(grand, `${dir}/grand/${chapterId}.json`).then((x) => (x?.finished === true ? x : null)),
    /** A Start here item's file. */
    loadStartItem: (id) => load(start, `${dir}/start/${id}.json`),
    /** The course order (order.json). */
    loadOrder: () => load(order, `${dir}/order.json`),
    /** Is there a course file for this lesson? (No loading: the file list only.) */
    hasCourseFile: (lessonId) => !!lessons[`${dir}/lessons/${lessonId}.json`],
  };
}

const DSA = makeLoad({ LESSONS, GRAND, START, ORDER }, '../../content/dsacourse');
export const { loadCourseFile, loadGrand, loadStartItem, hasCourseFile } = DSA;
export const loadDsaOrder = DSA.loadOrder;
/** For tests. */
export const _resetDsaLoad = () => cache.clear();
