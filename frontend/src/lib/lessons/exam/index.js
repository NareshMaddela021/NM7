// nm7 Courses (PR L3): the course exam and the grand assignments, browser side. The questions come from the server
// (backend app/lessons/exams.py) without their answers; it keeps the clock, marks every answer and checks every query.
// The browser only shows the time left (from the server's deadline and clock), saves answers as they are picked, lets
// the student run a query on the question's own tables (sql.js, nothing judged) and asks for the result.
// Live API only: the preview build (no API) has no exams (the e2e phone check gives it a fake server).
import { LIVE, http } from '../../../services/http';

export const PASS_MARK = 85; // backend exam_rules.PASS_MARK
export const examPath = (course) => `/me/courses/${course}/exam`;
export const grandPath = (course, chapter) => `/me/courses/${course}/grand/${chapter}`;

/** 85% or more (84.9 fails, 85.0 passes), as the server decides. */
export const passes = (percent) => Number.isFinite(percent) && Math.round(percent * 10) >= PASS_MARK * 10;

/** The server's clock minus this browser's, from a reply's serverNow: add it to Date.now() for the server's time. */
export const clockOffset = (serverNow, at = Date.now()) => (Number.isFinite(serverNow) ? serverNow - at : 0);

/** Milliseconds left until the server's deadline (never below 0). */
export const msLeft = (deadline, offset = 0, at = Date.now()) => Math.max(0, deadline - (at + offset));

/** 59:05 or 1:02:03 (rounded up, so it shows 0:00 only at the end). */
export function clockText(ms) {
  const s = Math.max(0, Math.ceil(ms / 1000));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
}

/** Five minutes or less: the timer turns to a warning. */
export const lowTime = (ms) => ms <= 5 * 60 * 1000;

/** The chapters to revise, as [{ id, n, title }] in the server's order (most wrong first); unknown ids are skipped. */
export function reviseChapters(course, ids) {
  const chapters = course?.chapters || [];
  return (ids || []).map((id) => chapters.find((c) => c.id === id)).filter(Boolean).map((c) => ({ id: c.id, n: c.n, title: c.title }));
}

/** The exam lock's next unfinished item (the server's next: { kind: lesson | grand | quiz, id, chapter, path, title })
 *  as { kind, n, title, path }: n is the chapter's number, title the lesson's or chapter's title from course.json when the
 *  server sends none. null when there is nothing left (or no next). */
export function lockedNext(course, next) {
  if (!next?.path) return null;
  const ch = (course?.chapters || []).find((c) => c.id === next.chapter);
  const lesson = next.kind === 'lesson' ? ch?.lessons.find((l) => l.id === next.id) : null;
  return { kind: next.kind, n: ch?.n ?? null, title: next.title || lesson?.title || ch?.title || next.id, path: next.path };
}

/** How many questions of the paper have an answer saved. */
export const answeredCount = (questions, answers) => (questions || []).filter((q) => {
  const a = answers?.[q.id];
  return q.type === 'mcq' ? Number.isInteger(a) : typeof a === 'string' && a.trim().length > 0;
}).length;

/** A date and time in India, for "Your next try opens on ...". */
export function whenText(ms) {
  try { return new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }); } catch { return ''; }
}

const enc = encodeURIComponent;
let fake = null; // tests only: a fake server in place of the API
/** Tests only (e2e on the preview build, which has no API): a fake server, (path, { method, body }) => reply. */
export function _setExamApiForTests(fn) { fake = fn; }
const call = (path, opts) => (fake ? Promise.resolve(fake(path, opts || {})).then((r) => { if (r?.error) throw Object.assign(new Error(r.error.message), r.error); return r; }) : http(path, opts));
const read = (path) => (fake || LIVE ? call(path) : Promise.resolve(null));

/** { exams: { course: summary } } (only courses with an exam), or null in the preview. */
export const loadExams = () => read('/api/me/course-exams');
export const loadExam = (course) => read(`/api/me/course-exams/${enc(course)}`);
export const startExam = (course) => call(`/api/me/course-exams/${enc(course)}/start`, { method: 'POST', body: {} });
/** body: { id, choice } | { id, sql } */
export const saveAnswer = (course, body) => call(`/api/me/course-exams/${enc(course)}/answers`, { method: 'PUT', body });
export const submitExam = (course) => call(`/api/me/course-exams/${enc(course)}/submit`, { method: 'POST', body: {} });

/** { chapters: { chapter: { title, passed, tries } }, pointsPerTask }, or null in the preview. */
export const loadGrandList = (course) => read(`/api/me/grand-assignments?course=${enc(course)}`);
export const loadGrand = (chapter) => read(`/api/me/grand-assignments/${enc(chapter)}`);
export const checkGrand = (chapter, sql) => call(`/api/me/grand-assignments/${enc(chapter)}/check`, { method: 'POST', body: { sql } });
