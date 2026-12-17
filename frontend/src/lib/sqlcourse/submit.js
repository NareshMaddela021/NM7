// SQL course mode (PR CM4): course coding question progress, saved to the account. The server runs the query and the
// question's solution on a fresh copy of its sample database, applies the same 3 checks and the score out of 10
// (backend app/lessons/sqlcourse.py), keeps the best score, the checks, solved, tries and the last 20 submissions on
// the lesson's steps record, and marks the lesson's Practise step (every practice question solved) and Assignment
// step (its assignment solved). Course questions are a separate set: Practice > SQL progress is never touched.
// The preview build (no API) checks in the browser instead (`check`, e.g. checker.js checkQuestion) and keeps the
// progress in this browser.
import { LIVE, http } from '../../services/http';
import { loadQuestions } from './questions';

const KEY = 'nm7-sqlcourse-questions-v1'; // the preview build only: { questionId: { best, checks, solved, tries, ... } }
const KEPT = 20;
const local = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* ignore */ } },
};

export const lessonOf = (questionId) => String(questionId).replace(/-q\d+$/, '');

const blank = () => ({ best: 0, checks: 0, solved: false, tries: 0, solvedAt: null, submissions: [] });

async function localProgress(lessonId) {
  const file = await loadQuestions(lessonId);
  const all = local.get();
  const qs = file?.questions || [];
  const questions = Object.fromEntries(qs.map((q) => [q.id, { ...blank(), ...(all[q.id] || {}) }]));
  const practice = qs.filter((q) => q.kind === 'practice');
  const assignment = qs.find((q) => q.kind === 'assignment');
  const practiceDone = practice.length > 0 && practice.every((q) => questions[q.id].solved);
  const assignmentDone = !!assignment && questions[assignment.id].solved;
  const steps = [...(practiceDone ? ['practise'] : []), ...(assignmentDone ? ['assignment'] : [])];
  return { lesson: lessonId, questions, practiceDone, assignmentDone, steps };
}

/** My course question progress for a lesson: { lesson, questions: { id: { best, checks, solved, tries, solvedAt,
 *  submissions: [{ at, sql, checks, score }] } }, practiceDone, assignmentDone, steps }. */
export async function loadCourseProgress(lessonId) {
  if (LIVE) return http(`/api/me/sqlcourse/lessons/${encodeURIComponent(lessonId)}`);
  return localProgress(lessonId);
}

/** Submit my SQL for a course question. -> { questionId, checks: [{ id, label, ok }], passed, score, solved, error,
 *  got, progress } (progress as loadCourseProgress). `check(sql)`: the preview build only (no server), the browser's
 *  own marking, -> { checks, passed, score, solved, error, got }. */
export async function submitCourseQuestion(questionId, sql, { check } = {}) {
  if (LIVE) return http(`/api/me/sqlcourse/questions/${encodeURIComponent(questionId)}/submit`, { method: 'POST', body: { sql } });
  if (!check) throw new Error('No server here: pass check(sql) to mark it in the browser.');
  const r = await check(sql);
  const all = local.get();
  const was = { ...blank(), ...(all[questionId] || {}) };
  const now = Date.now();
  const sub = { at: now, sql, checks: (r.checks || []).map((c) => !!c.ok), score: r.score || 0 };
  all[questionId] = {
    best: Math.max(was.best, r.score || 0), checks: Math.max(was.checks, r.passed || 0), solved: was.solved || !!r.solved,
    tries: was.tries + 1, solvedAt: was.solvedAt || (r.solved ? now : null), submissions: [...was.submissions, sub].slice(-KEPT),
  };
  local.set(all);
  return { questionId, ...r, progress: await localProgress(lessonOf(questionId)) };
}
