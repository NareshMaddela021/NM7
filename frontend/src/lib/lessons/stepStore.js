// nm7 Courses, the 6-step lesson (PR L1): my lesson steps and My notes, saved to the account (backend
// app/lessons/steps.py: GET /api/me/lessons/<id>/state, POST .../steps/<step>, PUT .../note, GET /api/me/lessons/notes).
// The preview build (no API) keeps them in this browser. Kept apart from store.js so the pages that only need progress
// do not carry it.
import { LIVE, http } from '../../services/http';
import { storedId } from './renumber'; // PR L6-SQL: records keep the id they were saved under

// the preview build's own copy (no API) is in stepLocal.js, loaded only there (the lesson page's size budget)
const local = () => import('./stepLocal');

/** A lesson's saved steps and note: { steps: [names], quiz, assignment, note: { text, updatedAt } | null }. */
export async function loadLessonState(id) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/state`);
  return (await local()).loadLocal(storedId(id));
}

/** Record a step done (quiz: { answers }, assignment: { results }, watch of an uploaded video: { watchedS, durationS,
 *  complete }: done only when complete with 90 per cent really watched, Plan SQL-COURSE-FIX A2). -> the lesson's state ({ steps, ... }). On the
 *  server the quiz is marked against its key (done only at full marks, every attempt kept, PR L7) and Practise needs a
 *  solved problem; the preview keeps it here. `mark`: the preview build only (no server to mark the quiz): the quiz
 *  attempt's { right, total, results } as the page marked it. */
export async function saveStep(id, step, body = {}, mark = null) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/steps/${encodeURIComponent(step)}`, { method: 'POST', body });
  return (await local()).saveLocal(storedId(id), step, body, mark);
}

/** Save My notes on a lesson (empty deletes them). -> { note: { text, updatedAt } | null }. */
export async function saveNote(id, text) {
  if (LIVE) return http(`/api/me/lessons/${encodeURIComponent(id)}/note`, { method: 'PUT', body: { text } });
  return (await local()).noteLocal(storedId(id), text);
}

/** All my notes, newest first: [{ lesson, course, text, updatedAt }] (My progress). */
export async function loadNotes() {
  if (LIVE) return (await http('/api/me/lessons/notes')).notes || [];
  return (await local()).notesLocal();
}
