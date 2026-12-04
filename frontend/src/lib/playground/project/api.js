// Project mode and hidden tests (backend app/playground/projects.py and checks.py).
import { http } from '../../../services/http';

const BASE = '/api/me/playground/projects';
const enc = encodeURIComponent;

export const listProjects = () => http(BASE);
export const getProject = (id) => http(`${BASE}/${enc(id)}`).then((r) => r.item);
export const createProject = (body) => http(BASE, { method: 'POST', body }).then((r) => r.item);
export const saveProject = (id, body) => http(`${BASE}/${enc(id)}`, { method: 'PUT', body }).then((r) => r.item);
export const deleteProject = (id) => http(`${BASE}/${enc(id)}`, { method: 'DELETE' });
export const publishProject = (id, on, consent = false) => http(`${BASE}/${enc(id)}/publish`, { method: 'POST', body: { on, consent } }).then((r) => r.item);
export const forkProject = (pub, consent = false) => http(`${BASE}/fork`, { method: 'POST', body: { pub, consent } }).then((r) => r.item);
export const publishedProject = (pub) => http(`/api/public/playground/projects/${enc(pub)}`).then((r) => r.item);
export const profileProjects = (slug) => http(`/api/public/playground/profile/${enc(slug)}`).then((r) => r.items);

/** Hidden tests on the server: { problem } or { project: pub }, the language and the code -> the score. */
export const checkHidden = (body) => http('/api/me/playground/check', { method: 'POST', body });
export const problems = (lang) => http(`/api/public/playground/problems?lang=${enc(lang)}`).then((r) => r.items);
export const problem = (id, lang) => http(`/api/public/playground/problems/${enc(id)}?lang=${enc(lang)}`).then((r) => r.item);

/** The published project's read-only address. */
export const publishedLink = (pub, origin = typeof location === 'undefined' ? 'https://nm7.si' : location.origin) => `${origin}/playground/p/${enc(pub)}`;

/** The AI tutor: { mode: 'explain' | 'hint' | 'review', language, code, error?, problem?, lang } -> { lines }. */
export const askTutor = (body) => http('/api/me/playground/tutor', { method: 'POST', body });
/** Whether the tutor may answer me now: { on } or { on: false, reason: 'round' | 'skill_check', message } (hints off). */
export const tutorStatus = () => http('/api/me/playground/tutor/status');
/** Today's challenge for a role, my streak, and checking today's challenge on the server. */
export const todayChallenge = (role, lang) => http(`/api/public/playground/challenges/today?role=${enc(role || '')}&lang=${enc(lang)}`);
export const myStreak = () => http('/api/me/playground/challenges');
export const checkChallenge = (body) => http('/api/me/playground/challenges/check', { method: 'POST', body });
