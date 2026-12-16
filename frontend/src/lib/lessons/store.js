// nm7 Courses: my lesson progress. Saved to the account (GET /api/me/lessons, POST /api/me/lessons/<id>/done,
// backend app/lessons/router.py), which gives the 5 points once per lesson and counts the activity; the preview build
// (no API) keeps it in this browser, without points.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';
import { setOverrides } from './index';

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
  const [state, setState] = useState(() => (LIVE ? { loading: true, error: '', done: {}, quizzes: {}, certificates: {} } : { loading: false, error: '', done: local.get().done || {}, quizzes: {}, certificates: {} }));
  const load = useCallback(() => {
    if (!LIVE) { setState({ loading: false, error: '', done: local.get().done || {}, steps: localSteps() }); return; }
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
  const first = !done[id];
  if (first) local.set({ ...l, done: { ...done, [id]: Date.now() } });
  return { first, points: 0 };
}

/* ---------- PR L1: the 6-step lesson and My notes (backend app/lessons/steps.py) ---------- */

const STEPS_KEY = 'nm7-lesson-6steps-v1'; // the preview build only (no API): { lesson: { steps: [], note } }
const stepsLocal = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(STEPS_KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(STEPS_KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

/** The preview build's steps per lesson ({ lesson: [steps done] }), like GET /api/me/lessons steps (the step dots). */
function localSteps() {
  return Object.fromEntries(Object.entries(stepsLocal.get()).filter(([, v]) => Array.isArray(v?.steps)).map(([k, v]) => [k, v.steps]));
}

/** A lesson's saved steps and note: { steps: [names], quiz, assignment, note: { text, updatedAt } | null }. */
export async function loadLessonState(id) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/state`);
  const l = stepsLocal.get()[id] || {};
  return { steps: Array.isArray(l.steps) ? l.steps : [], quiz: null, assignment: null, note: l.note || null };
}

/** Record a step done (quiz: { answers }, assignment: { results }). -> the lesson's state ({ steps, ... }). On the
 *  server the quiz is marked against its key and Practise needs a solved problem; the preview keeps it here. */
export async function saveStep(id, step, body = {}) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/steps/${encodeURIComponent(step)}`, { method: 'POST', body });
  const all = stepsLocal.get();
  const l = all[id] || {};
  const passed = step !== 'assignment' || (Array.isArray(body.results) && body.results.length > 0 && body.results.every(Boolean));
  const steps = Array.isArray(l.steps) ? l.steps : [];
  const next = passed && !steps.includes(step) ? [...steps, step] : steps;
  stepsLocal.set({ ...all, [id]: { ...l, steps: next } });
  return { steps: next, quiz: null, assignment: null };
}

/** Save My notes on a lesson (empty deletes them). -> { note: { text, updatedAt } | null }. */
export async function saveNote(id, text) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/note`, { method: 'PUT', body: { text } });
  const all = stepsLocal.get();
  const clean = String(text || '').trim();
  const note = clean ? { text: clean, updatedAt: Date.now() } : null;
  stepsLocal.set({ ...all, [id]: { ...(all[id] || {}), note } });
  return { note };
}

/** All my notes, newest first: [{ lesson, course, text, updatedAt }] (My progress). */
export async function loadNotes() {
  if (LIVE) return (await http('/api/me/lessons/notes')).notes || [];
  return Object.entries(stepsLocal.get()).filter(([, v]) => v?.note?.text)
    .map(([lesson, v]) => ({ lesson, course: lesson.split('-')[0], ...v.note }))
    .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
}
