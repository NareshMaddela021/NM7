// Placement aptitude store on the live site: answers and tests go to /api/me/aptitude (the preview build keeps them
// in this browser; that path is covered by pages/me/practice/Aptitude.test.jsx).
import { describe, expect, it, vi } from 'vitest';

const calls = [];
vi.mock('../../services/http', () => ({
  LIVE: true,
  http: vi.fn(async (url, opts = {}) => { calls.push({ url, ...opts }); return { id: 't1', ...(opts.body || {}) }; }),
}));
const { loadTest, saveTest } = await import('./store');

describe('aptitude store (live)', () => {
  it('posts a finished test and reads one back', async () => {
    const body = { kind: 'topic', topic: 'seating', limitSeconds: 720, usedSeconds: 300, items: [{ qid: 'apt-seating-e1', choice: 0, right: true, seconds: 40, flagged: false }] };
    expect((await saveTest(body)).id).toBe('t1');
    expect(calls[0]).toEqual({ url: '/api/me/aptitude/tests', method: 'POST', body });
    await loadTest('abc');
    expect(calls[1].url).toBe('/api/me/aptitude/tests/abc');
  });
});
