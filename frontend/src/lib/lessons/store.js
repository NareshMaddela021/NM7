// nm7 Courses: my lesson progress. Saved to the account (GET /api/me/lessons, POST /api/me/lessons/<id>/done,
// backend app/lessons/router.py), which gives the 5 points once per lesson and counts the activity; the preview build
// (no API) keeps it in this browser, without points.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';
import { setOverrides } from './index';
import { byPublicId, storedId } from './renumber';

const KEY = 'nm7-lessons-v1';
const local = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

let overrides = null;
/** Admin's hidden lessons and edited words (GET /api/me/lessons/overrides, the same for everyone), read once per page
 *  load and set in lib/lessons (setOverrides). Never fails: without them the lesson files show as they are. */
export function loadOverrides() {
  if (!LIVE) return Promise.resolve(null);
  if (!overrides) {
    overrides = http('/api/me/lessons/overrides').then((o) => { setOverrides(o); return o; }, () => { overrides = null; return null; });
  }
  return overrides;
}
/** For tests: forget the overrides read. */
export function resetOverrides() { overrides = null; setOverrides(null); }

/** { loading, error, done: { lessonId: ms }, quizzes: { quizId: { passed, best, tries } }, certificates: { course:
 *  { earned, at, lessons, quizzes, showOnJobProfile } }, steps: { lessonId: [the 6-step lesson's steps done] }, reload }. Waits for the overrides too, so hidden lessons are
 *  never shown. */
export function useLessons() {
  // loading until the account's progress arrives: the pages show a skeleton, never "0 of 60" and Start first (the
  // preview build reads this browser at once)
  const [state, setState] = useState(() => (LIVE ? { loading: true, error: '', done: {}, quizzes: {}, certificates: {} } : { loading: false, error: '', done: byPublicId(local.get().done), quizzes: {}, certificates: {} }));
  const load = useCallback(() => {
    if (!LIVE) { setState({ loading: false, error: '', done: byPublicId(local.get().done), steps: byPublicId(localSteps()) }); return; }
    Promise.all([http('/api/me/lessons'), loadOverrides()]).then(([r]) => setState({ loading: false, error: '', done: r.done || {}, quizzes: r.quizzes || {}, certificates: r.certificates || {}, steps: r.steps || {} }),
      (e) => setState((s) => ({ ...s, loading: false, error: e.message })));
  }, []);
  useEffect(load, [load]);
  return { ...state, reload: load };
}

/** A lesson finished: { first, points }. */
export async function finishLesson(id, tries = 0) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/done`, { method: 'POST', body: { tries } });
  const l = local.get();
  const done = l.done || {};
  const key = storedId(id); // the preview keeps progress under the stored id too (renumber.js)
  const first = !done[key];
  if (first) local.set({ ...l, done: { ...done, [key]: Date.now() } });
  return { first, points: 0 };
}

/** The preview build's steps per lesson ({ lesson: [steps done] }), like GET /api/me/lessons steps (the course page's
 *  step dots). stepStore.js keeps them in this browser under this key. */
const STEPS_KEY = 'nm7-lesson-6steps-v1';
function localSteps() {
  try {
    const v = JSON.parse(localStorage.getItem(STEPS_KEY) || '{}');
    return Object.fromEntries(Object.entries(v && typeof v === 'object' ? v : {}).filter(([, x]) => Array.isArray(x?.steps)).map(([k, x]) => [k, x.steps]));
  } catch {
    return {};
  }
}
