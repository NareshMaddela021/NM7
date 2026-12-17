// nm7 Courses, the 6-step lesson (PR L1): my lesson steps and My notes, saved to the account (backend
// app/lessons/steps.py: GET /api/me/lessons/<id>/state, POST .../steps/<step>, PUT .../note, GET /api/me/lessons/notes).
// The preview build (no API) keeps them in this browser. Kept apart from store.js so the pages that only need progress
// do not carry it.
import { LIVE, http } from '../../services/http';
import { publicId, storedId } from './renumber'; // PR L6-SQL: records keep the id they were saved under

const STEPS_KEY = 'nm7-lesson-6steps-v1'; // the preview build only (no API): { lesson: { steps: [], note } }
const stepsLocal = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(STEPS_KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(STEPS_KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

/** A lesson's saved steps and note: { steps: [names], quiz, assignment, note: { text, updatedAt } | null }. */
export async function loadLessonState(id) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/state`);
  const l = stepsLocal.get()[storedId(id)] || {};
  return { steps: Array.isArray(l.steps) ? l.steps : [], quiz: null, assignment: null, note: l.note || null };
}

/** Record a step done (quiz: { answers }, assignment: { results }). -> the lesson's state ({ steps, ... }). On the
 *  server the quiz is marked against its key and Practise needs a solved problem; the preview keeps it here. */
export async function saveStep(id, step, body = {}) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/steps/${encodeURIComponent(step)}`, { method: 'POST', body });
  const all = stepsLocal.get();
  const key = storedId(id);
  const l = all[key] || {};
  const passed = step !== 'assignment' || (Array.isArray(body.results) && body.results.length > 0 && body.results.every(Boolean));
  const steps = Array.isArray(l.steps) ? l.steps : [];
  const next = passed && !steps.includes(step) ? [...steps, step] : steps;
  stepsLocal.set({ ...all, [key]: { ...l, steps: next } });
  return { steps: next, quiz: null, assignment: null };
}

/** Save My notes on a lesson (empty deletes them). -> { note: { text, updatedAt } | null }. */
export async function saveNote(id, text) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/note`, { method: 'PUT', body: { text } });
  const all = stepsLocal.get();
  const clean = String(text || '').trim();
  const note = clean ? { text: clean, updatedAt: Date.now() } : null;
  const key = storedId(id);
  stepsLocal.set({ ...all, [key]: { ...(all[key] || {}), note } });
  return { note };
}

/** All my notes, newest first: [{ lesson, course, text, updatedAt }] (My progress). */
export async function loadNotes() {
  if (LIVE) return (await http('/api/me/lessons/notes')).notes || [];
  return Object.entries(stepsLocal.get()).filter(([, v]) => v?.note?.text)
    .map(([key, v]) => ({ lesson: publicId(key), course: key.split('-')[0], ...v.note }))
    .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
}
