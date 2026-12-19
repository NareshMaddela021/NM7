// nm7 Courses: the preview build's (no API) record of a lesson step, kept in this browser (stepStore.js saveStep loads
// it only there, so the lesson page does not carry it). The same rules as the server (backend app/lessons/steps.py):
// a quiz done only at full marks, an assignment only with every check passed, the Watch of a video only once complete
// with 90 per cent really watched (without the server's clock check). My notes are kept here too.
import { publicId } from './renumber';

const STEPS_KEY = 'nm7-lesson-6steps-v1'; // the preview build only (no API): { lesson: { steps: [], note } }
export const stepsLocal = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(STEPS_KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(STEPS_KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

/** A lesson's saved steps and note (stepStore.js loadLessonState). key: the lesson's stored id. */
export function loadLocal(key) {
  const l = stepsLocal.get()[key] || {};
  return { steps: Array.isArray(l.steps) ? l.steps : [], quiz: l.quiz || null, assignment: null, note: l.note || null, watch: l.watch || null };
}

/** The preview's Watch of a video by the seconds really watched (the server's rule, app/lessons/steps.py, without its
 *  clock check): { watch: { watchedS, durationS, pct, done }, passed }. */
export function watchRecord(was, body, doneBefore) {
  const len = +body.durationS || was?.durationS || 0;
  const watchedS = Math.max(was?.watchedS || 0, Math.min(+body.watchedS || 0, len));
  const pct = len ? Math.min(100, Math.floor((watchedS * 100) / len)) : 0;
  const passed = doneBefore || (!!body.complete && pct >= 90);
  return { watch: { watchedS, durationS: len || null, pct, done: passed }, passed };
}

/** Save one step for lesson `key` (stepStore.js saveStep) and give back its state. */
export function saveLocal(key, step, body = {}, mark = null) {
  const all = stepsLocal.get();
  const l = all[key] || {};
  const steps = Array.isArray(l.steps) ? l.steps : [];
  const watched = step === 'watch' && body.watchedS != null ? watchRecord(l.watch, body, steps.includes('watch')) : null;
  const passed = watched ? watched.passed : step === 'quiz' ? !!mark && mark.total > 0 && mark.right === mark.total
    : step !== 'assignment' || (Array.isArray(body.results) && body.results.length > 0 && body.results.every(Boolean));
  const next = passed && !steps.includes(step) ? [...steps, step] : steps;
  let quiz = l.quiz || null;
  if (step === 'quiz' && mark) {
    const was = quiz || { best: 0, tries: 0, attempts: [] };
    quiz = { best: Math.max(was.best || 0, mark.right), tries: (was.tries || 0) + 1, last: mark.results, attempts: [...(was.attempts || []), { at: Date.now(), ...mark }].slice(-20) };
  }
  const watch = watched ? watched.watch : l.watch || null;
  stepsLocal.set({ ...all, [key]: { ...l, steps: next, ...(quiz ? { quiz } : {}), ...(watch ? { watch } : {}) } });
  return { steps: next, quiz, assignment: null, watch };
}

/** Save My notes on lesson `key` (stepStore.js saveNote). */
export function noteLocal(key, text) {
  const all = stepsLocal.get();
  const clean = String(text || '').trim();
  const note = clean ? { text: clean, updatedAt: Date.now() } : null;
  stepsLocal.set({ ...all, [key]: { ...(all[key] || {}), note } });
  return { note };
}

/** All my notes, newest first (stepStore.js loadNotes). */
export function notesLocal() {
  return Object.entries(stepsLocal.get()).filter(([, v]) => v?.note?.text)
    .map(([key, v]) => ({ lesson: publicId(key), course: key.split('-')[0], ...v.note }))
    .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
}
