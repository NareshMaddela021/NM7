// Notes for one course coding question (the Note-taking layout), kept per person in this browser. Practice problems
// keep their notes with the rest of the problem (useProblem); the courses have no notes store, so these stay local.
import { useCallback, useState } from 'react';
import { currentUser } from './auth';

export const MAX_NOTES = 5000;
export const notesKey = (id, uid = currentUser()?.id) => `nm7-question-notes-v1:${uid || 'guest'}:${id}`;

export function readNotes(id) {
  try { return localStorage.getItem(notesKey(id)) || ''; } catch { return ''; }
}

export function writeNotes(id, text) {
  const v = String(text || '').slice(0, MAX_NOTES);
  try { if (v) localStorage.setItem(notesKey(id), v); else localStorage.removeItem(notesKey(id)); } catch { /* private mode */ }
  return v;
}

/** { value, onChange, where } for CodingLayout's notes. */
export function useQuestionNotes(id) {
  const [state, setState] = useState(() => ({ id, value: readNotes(id) }));
  const value = state.id === id ? state.value : readNotes(id);
  const onChange = useCallback((t) => setState({ id, value: writeNotes(id, t) }), [id]);
  return { value, onChange, where: 'Saved in this browser' };
}
