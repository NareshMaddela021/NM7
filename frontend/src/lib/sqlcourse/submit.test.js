// @vitest-environment happy-dom
import { beforeEach, describe, expect, it, vi } from 'vitest';

const h = vi.hoisted(() => ({ live: false, calls: [] }));
vi.mock('../../services/http', () => ({
  get LIVE() { return h.live; },
  http: (path, opts = {}) => { h.calls.push({ path, ...opts }); return Promise.resolve({ ok: true, path }); },
}));

const { loadCourseProgress, submitCourseQuestion, lessonOf } = await import('./submit');
const lesson11 = (await import('../../content/sqlcourse/questions/sql-1-1.json')).default;
const practice11 = lesson11.questions.filter((q) => q.kind === 'practice').map((q) => q.id);

const right = { checks: [{ id: 'columns', ok: true }, { id: 'rows', ok: true }, { id: 'exact', ok: true }], passed: 3, score: 10, solved: true, error: null };
const half = { checks: [{ id: 'columns', ok: true }, { id: 'rows', ok: true }, { id: 'exact', ok: false }], passed: 2, score: 6, solved: false, error: null };

beforeEach(() => { h.live = false; h.calls = []; localStorage.clear(); });

describe('course question submit helper', () => {
  it('knows the lesson of a question', () => {
    expect(lessonOf('sql-3-2-q4')).toBe('sql-3-2');
    expect(lessonOf('sql-10-1-q1')).toBe('sql-10-1');
  });

  it('sends the SQL to the server and reads progress from it when there is an API', async () => {
    h.live = true;
    await submitCourseQuestion('sql-3-2-q1', 'SELECT 1;');
    await loadCourseProgress('sql-3-2');
    expect(h.calls).toEqual([
      { path: '/api/me/sqlcourse/questions/sql-3-2-q1/submit', method: 'POST', body: { sql: 'SELECT 1;' } },
      { path: '/api/me/sqlcourse/lessons/sql-3-2' },
    ]);
  });

  it('never calls Practice > SQL', async () => {
    h.live = true;
    await submitCourseQuestion('sql-1-1-q1', 'SELECT 1;');
    expect(h.calls.every((c) => !/practice|coding/.test(c.path))).toBe(true);
  });

  it('in the preview, marks in the browser and keeps the best, the tries and the steps here', async () => {
    let r = await submitCourseQuestion('sql-1-1-q1', 'SELECT name FROM students;', { check: async () => half });
    expect(r.score).toBe(6);
    r = await submitCourseQuestion('sql-1-1-q1', 'SELECT name FROM students;', { check: async () => right });
    r = await submitCourseQuestion('sql-1-1-q1', 'SELECT 1;', { check: async () => half });
    const q = r.progress.questions['sql-1-1-q1'];
    expect(q).toMatchObject({ best: 10, checks: 3, solved: true, tries: 3 });
    expect(q.submissions.map((s) => s.score)).toEqual([6, 10, 6]);
    expect(r.progress.practiceDone).toBe(false);
    for (const id of practice11.filter((x) => x !== 'sql-1-1-q1')) await submitCourseQuestion(id, 'x', { check: async () => right });
    const p = await loadCourseProgress('sql-1-1');
    expect(p.practiceDone).toBe(true);
    expect(p.steps).toEqual(['practise']);
    expect(p.assignmentDone).toBe(false);
    expect(h.calls).toEqual([]);
  });

  it('keeps the last 20 submissions in the preview', async () => {
    for (let i = 0; i < 23; i += 1) await submitCourseQuestion('sql-1-1-q4', `SELECT ${i};`, { check: async () => half });
    const q = (await loadCourseProgress('sql-1-1')).questions['sql-1-1-q4'];
    expect(q.submissions).toHaveLength(20);
    expect(q.tries).toBe(23);
  });

  it('needs a browser check in the preview', async () => {
    await expect(submitCourseQuestion('sql-1-1-q1', 'SELECT 1;')).rejects.toThrow(/check/);
  });
});
