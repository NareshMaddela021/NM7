// DSA course (PLAN DSA-BEGINNER): the language the student writes in, Python, JavaScript, Java or C++, picked once and
// remembered in this browser for that person (try/catch: blocked storage just means Python). Every code panel and
// the coding workspace follow the same choice at once (useSyncExternalStore). Chapter 1 is Python only: there the
// switch is hidden and Python is used, without changing the choice.
import { useSyncExternalStore } from 'react';
import { currentUser } from '../auth';

export const COURSE_LANGS = [
  { id: 'python', label: 'Python' },
  { id: 'javascript', label: 'JavaScript' },
  { id: 'java', label: 'Java' },
  { id: 'cpp', label: 'C++' },
];
/** Python and JavaScript run in this browser; Java and C++ run later on the code runner. */
export const RUNS_HERE = ['python', 'javascript'];
export const runsHere = (lang) => RUNS_HERE.includes(lang);
export const langLabel = (id) => COURSE_LANGS.find((l) => l.id === id)?.label || id;

const key = () => `nm7-dsacourse-lang:${currentUser()?.id || 'guest'}`;
const listeners = new Set();
let cache = null;
const valid = (v) => (COURSE_LANGS.some((l) => l.id === v) ? v : 'python');
function read() {
  if (cache) return cache;
  try { cache = valid(localStorage.getItem(key())); } catch { cache = 'python'; }
  return cache;
}
/** Remember the student's language. */
export function setCourseLang(v) {
  cache = valid(v);
  try { localStorage.setItem(key(), cache); } catch { /* not remembered */ }
  listeners.forEach((f) => f());
}
const subscribe = (f) => { listeners.add(f); return () => listeners.delete(f); };
/** [lang, setLang]: the remembered language ('python' in a Python-only chapter: `only` = ['python']). */
export function useCourseLang(only = null) {
  const v = useSyncExternalStore(subscribe, read, read);
  const list = Array.isArray(only) && only.length ? only : COURSE_LANGS.map((l) => l.id);
  return [list.includes(v) ? v : list[0], setCourseLang];
}
export const _resetCourseLang = () => { cache = null; };
