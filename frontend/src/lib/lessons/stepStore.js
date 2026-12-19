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
  return { steps: Array.isArray(l.steps) ? l.steps : [], quiz: l.quiz || null, assignment: null, note: l.note || null, watch: l.watch || null };
}

/** Record a step done (quiz: { answers }, assignment: { results }, watch of an uploaded video: { watchedS, durationS,
 *  complete }: done only when complete with 90 per cent really watched, Plan SQL-COURSE-FIX A2). -> the lesson's state ({ steps, ... }). On the
 *  server the quiz is marked against its key (done only at full marks, every attempt kept, PR L7) and Practise needs a
 *  solved problem; the preview keeps it here. `mark`: the preview build only (no server to mark the quiz): the quiz
 *  attempt's { right, total, results } as the page marked it. The preview's own rules are in stepLocal.js, loaded only
 *  there (the lesson page's size budget). */
export async function saveStep(id, step, body = {}, mark = null) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/steps/${encodeURIComponent(step)}`, { method: 'POST', body });
  return (await import('./stepLocal')).saveLocal(stepsLocal, storedId(id), step, body, mark); // the preview build only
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
