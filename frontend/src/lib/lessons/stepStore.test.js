// @vitest-environment happy-dom
// Plan SQL-COURSE-FIX A2 in the preview build (no API): the Watch of an uploaded video keeps the seconds really watched
// (they only grow, never past the length) and is done only when completed with 90 per cent watched, like the server
// (app/lessons/steps.py). Fake lesson ids only.
import { beforeEach, describe, expect, it } from 'vitest';
import { loadLessonState, saveStep } from './stepStore';
import { watchRecord } from './stepLocal';

beforeEach(() => { try { localStorage.clear(); } catch { /* none */ } });

describe('the Watch step in the preview', () => {
  it('counts up, never down, and is done only when complete at 90%', async () => {
    let r = await saveStep('sql-3-2', 'watch', { watchedS: 60, durationS: 300, complete: false });
    expect(r.watch).toEqual({ watchedS: 60, durationS: 300, pct: 20, done: false });
    expect(r.steps).toEqual([]);
    r = await saveStep('sql-3-2', 'watch', { watchedS: 30, durationS: 300, complete: true });
    expect(r.watch.watchedS).toBe(60);
    expect(r.steps).toEqual([]);
    r = await saveStep('sql-3-2', 'watch', { watchedS: 269, durationS: 300, complete: true });
    expect(r.watch.pct).toBe(89);
    expect(r.steps).toEqual([]);
    r = await saveStep('sql-3-2', 'watch', { watchedS: 999, durationS: 300, complete: true });
    expect(r.watch).toEqual({ watchedS: 300, durationS: 300, pct: 100, done: true });
    expect(r.steps).toEqual(['watch']);
    expect((await loadLessonState('sql-3-2')).watch.pct).toBe(100);
    // other steps keep their rule
    expect((await saveStep('sql-3-2', 'cheatsheet')).steps).toEqual(['watch', 'cheatsheet']);
  });
  it('watchRecord: no length is 0 per cent; done stays done', () => {
    expect(watchRecord(null, { watchedS: 5 }, false).watch.pct).toBe(0);
    expect(watchRecord({ watchedS: 10, durationS: 100 }, { watchedS: 0, durationS: 100 }, true).passed).toBe(true);
  });
});
