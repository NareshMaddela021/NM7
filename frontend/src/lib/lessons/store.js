// nm7 Courses: my lesson progress. Saved to the account (GET /api/me/lessons, POST /api/me/lessons/<id>/done,
// backend app/lessons/router.py), which gives the 5 points once per lesson and counts the activity; the preview build
// (no API) keeps it in this browser, without points.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';

const KEY = 'nm7-lessons-v1';
const local = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

/** { loading, error, done: { lessonId: ms }, quizzes: { quizId: { passed, best, tries } }, certificates: { course:
 *  { earned, at, lessons, quizzes, showOnJobProfile } }, reload } */
export function useLessons() {
  const [state, setState] = useState({ loading: true, error: '', done: {}, quizzes: {}, certificates: {} });
  const load = useCallback(() => {
    if (!LIVE) { setState({ loading: false, error: '', done: local.get().done || {} }); return; }
    http('/api/me/lessons').then((r) => setState({ loading: false, error: '', done: r.done || {}, quizzes: r.quizzes || {}, certificates: r.certificates || {} }),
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
  const first = !done[id];
  if (first) local.set({ ...l, done: { ...done, [id]: Date.now() } });
  return { first, points: 0 };
}
