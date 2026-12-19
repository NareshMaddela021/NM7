// @vitest-environment happy-dom
// PLAN SQL-COURSE-FIX E18: the SQL a student is writing in a course coding question and in the playground beside a
// lesson's video is saved to the account (a moment after typing stops, last write wins, at most 5,000 characters) and
// kept in this browser as the offline copy; opening an editor shows the newer of the two. Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const server = { lessons: {}, puts: [], fail: false };
vi.mock('../../../../services/http', () => ({
  LIVE: true,
  http: vi.fn(async (path, opts) => {
    if (server.fail) throw new Error('offline');
    const lesson = decodeURIComponent(path.split('/').pop());
    if (opts?.method === 'PUT') { server.puts.push([lesson, opts.body.key, opts.body.sql]); return { key: opts.body.key, at: 1 }; }
    return server.lessons[lesson] || { lesson, questions: {}, playground: null };
  }),
}));
const S = await import('./codeStore');
const { http } = await import('../../../../services/http');

beforeEach(() => {
  vi.useFakeTimers();
  server.lessons = {}; server.puts = []; server.fail = false;
  localStorage.clear();
  S._resetCode();
  http.mockClear();
});
afterEach(() => { vi.useRealTimers(); });

describe('codeStore', () => {
  it('opens the account\'s copy on a new device (nothing in this browser)', async () => {
    server.lessons['sql-1-4'] = { questions: { 'sql-1-4-q5': { sql: 'SELECT 1;', at: 1000, from: 'draft' } }, playground: { sql: 'SELECT 2;', at: 900 } };
    expect(await S.loadCode('sql-1-4', 'sql-1-4-q5')).toEqual({ sql: 'SELECT 1;', at: 1000 });
    expect(await S.loadCode('sql-1-4', S.PLAYGROUND)).toEqual({ sql: 'SELECT 2;', at: 900 });
    expect(await S.loadCode('sql-1-4', 'sql-1-4-q6')).toBe(null); // nothing anywhere: the starter
    expect(http).toHaveBeenCalledTimes(1); // one call per lesson per visit
  });
  it('typing keeps a browser copy at once and sends the latest copy once typing stops', async () => {
    S.keepCode('sql-1-4', 'sql-1-4-q5', 'SELECT');
    S.keepCode('sql-1-4', 'sql-1-4-q5', 'SELECT name');
    expect(S.localCode('sql-1-4', 'sql-1-4-q5').sql).toBe('SELECT name');
    expect(server.puts).toEqual([]);
    await vi.advanceTimersByTimeAsync(S.WAIT + 10);
    expect(server.puts).toEqual([['sql-1-4', 'sql-1-4-q5', 'SELECT name']]);
  });
  it('a browser copy newer than the account\'s wins and is sent up; an older one loses', async () => {
    localStorage.setItem('nm7-sqlcourse-code-v1', JSON.stringify({ 'sql-1-4|sql-1-4-q5': { sql: 'offline edit', at: 5000 }, 'sql-1-4|sql-1-4-q6': { sql: 'old', at: 10 } }));
    server.lessons['sql-1-4'] = { questions: { 'sql-1-4-q5': { sql: 'older', at: 4000 }, 'sql-1-4-q6': { sql: 'from the laptop', at: 4000 } }, playground: null };
    expect((await S.loadCode('sql-1-4', 'sql-1-4-q5')).sql).toBe('offline edit');
    expect(server.puts).toEqual([['sql-1-4', 'sql-1-4-q5', 'offline edit']]);
    expect((await S.loadCode('sql-1-4', 'sql-1-4-q6')).sql).toBe('from the laptop');
  });
  it('offline: the browser copy; the Start here playground (no lesson) stays in this browser', async () => {
    server.fail = true;
    S.keepCode('sql-1-4', 'sql-1-4-q5', 'SELECT 3;');
    expect((await S.loadCode('sql-1-4', 'sql-1-4-q5')).sql).toBe('SELECT 3;');
    server.fail = false;
    http.mockClear();
    S.keepCode(null, S.PLAYGROUND, 'SELECT 4;');
    await vi.advanceTimersByTimeAsync(S.WAIT + 10);
    expect((await S.loadCode(null, S.PLAYGROUND)).sql).toBe('SELECT 4;');
    expect(http.mock.calls.filter(([p]) => p.includes('/start'))).toEqual([]);
  });
  it('flushCode sends what waits at once; SQL over the server\'s limit stays in this browser only', async () => {
    S.keepCode('sql-1-4', S.PLAYGROUND, 'SELECT 5;');
    await S.flushCode();
    expect(server.puts).toEqual([['sql-1-4', 'playground', 'SELECT 5;']]);
    S.keepCode('sql-1-4', S.PLAYGROUND, 'x'.repeat(S.MAX + 1));
    await S.flushCode();
    expect(server.puts).toHaveLength(1);
    expect(S.localCode('sql-1-4', S.PLAYGROUND).sql).toHaveLength(S.MAX + 1);
  });
  it('broken browser storage never breaks the editor', async () => {
    localStorage.setItem('nm7-sqlcourse-code-v1', '{nope');
    expect(S.localCode('sql-1-4', 'sql-1-4-q5')).toBe(null);
    expect(await S.loadCode('sql-1-4', 'sql-1-4-q5')).toBe(null);
  });
});
