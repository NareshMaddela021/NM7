import { describe, expect, it } from 'vitest';
import { LEVELS, PLANNED, PROBLEMS, TOPICS, filterProblems, lastWeek, levelProgress, streak, todaysChallenge } from './coding';
import { readResult } from './coding/run';

describe('coding practice', () => {
  it('plans 20 topics of 50 problems', () => {
    expect(TOPICS).toHaveLength(20);
    expect(PLANNED).toBe(1000);
    expect(TOPICS[0]).toMatchObject({ n: 1, id: 'basics', name: 'Basics & math' });
  });

  it('has Topic 1 live: 50 problems, 20 Easy, 20 Medium, 10 Hard, every one complete', () => {
    const basics = TOPICS[0];
    expect(basics.live).toBe(true);
    expect(basics.problems).toHaveLength(50);
    expect(levelProgress(basics.problems, []).hard.total).toBe(10);
    expect(levelProgress(basics.problems, []).easy.total).toBe(20);
    expect(new Set(PROBLEMS.map((p) => p.id)).size).toBe(PROBLEMS.length);
    for (const p of PROBLEMS) {
      expect(LEVELS).toContain(p.level);
      for (const k of ['id', 'code', 'title', 'text', 'example', 'constraints', 'hint', 'fn', 'sig']) expect(typeof p[k], `${p.id} ${k}`).toBe('string');
      expect(p.fn).toMatch(/^[a-z_][a-z0-9_]*$/);
      expect(typeof p.tests).toBe('string'); // raw JSON text: never parsed in the app (big numbers)
      expect(p.tests.trim().startsWith('[[[')).toBe(true);
    }
    expect(TOPICS.slice(18).every((t) => !t.live)).toBe(true);
  });

  it('keeps numbers above 2^53 exact in the test data', () => {
    const h8 = PROBLEMS.find((p) => p.code === 'H8');
    expect(h8.tests).toContain('822467033425357340138978');
  });

  it('finds problems by words and level', () => {
    expect(filterProblems({ q: 'prime' }).map((p) => p.code)).toEqual(expect.arrayContaining(['M1', 'M3', 'M13', 'M14']));
    expect(filterProblems({ topic: 'basics', level: 'hard' })).toHaveLength(10);
  });

  it('counts a streak back from today, or from yesterday when today has none yet', () => {
    expect(streak(['2026-12-02', '2026-12-03', '2026-12-04'], '2026-12-04')).toBe(3);
    expect(streak(['2026-12-02', '2026-12-03'], '2026-12-04')).toBe(2);
    expect(streak(['2026-12-01', '2026-12-03'], '2026-12-04')).toBe(1);
    expect(streak([], '2026-12-04')).toBe(0);
  });

  it('shows the last 7 days ending today', () => {
    const w = lastWeek(['2026-11-28', '2026-12-04'], '2026-12-04');
    expect(w).toHaveLength(7);
    expect(w[0]).toEqual({ day: '2026-11-28', done: true, today: false });
    expect(w[6]).toEqual({ day: '2026-12-04', done: true, today: true });
    expect(w.filter((d) => d.done)).toHaveLength(2);
  });

  it('counts solved per level', () => {
    const ps = [{ id: 'a', level: 'easy' }, { id: 'b', level: 'easy' }, { id: 'c', level: 'hard' }];
    expect(levelProgress(ps, ['a', 'c'])).toEqual({ easy: { done: 1, total: 2 }, medium: { done: 0, total: 0 }, hard: { done: 1, total: 1 } });
    expect(LEVELS).toEqual(['easy', 'medium', 'hard']);
  });

  it('picks the same challenge all day and never a Hard one', () => {
    const a = todaysChallenge('2026-12-04');
    if (!a) return; // no problems yet
    expect(todaysChallenge('2026-12-04')).toBe(a);
    expect(a.level).not.toBe('hard');
  });

  it('reads the checker result as text only (big numbers stay exact)', () => {
    const big = '{"tests": [{"args": "2, 64", "expected": "18446744073709551616", "got": "18446744073709551616", "error": "", "ok": true, "out": ""}]}';
    const r = readResult(big);
    expect(r.status).toBe('ok');
    expect(r.tests[0]).toMatchObject({ ok: true, expected: '18446744073709551616', got: '18446744073709551616' });
    expect(readResult('{"error": "Line 1: SyntaxError: expected \':\'"}')).toMatchObject({ status: 'error', error: "Line 1: SyntaxError: expected ':'" });
    expect(readResult('not json').status).toBe('error');
  });
});
