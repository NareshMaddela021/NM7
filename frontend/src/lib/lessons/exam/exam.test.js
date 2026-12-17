// nm7 Courses (PR L3): the course exam's browser rules: the 85% pass mark at its edges, the timer from the server's
// deadline and clock (not this device's), the clock text, the chapters to revise and the answered count.
import { describe, expect, it } from 'vitest';
import { PASS_MARK, answeredCount, clockOffset, clockText, examPath, grandPath, lockedNext, lowTime, msLeft, passes, reviseChapters } from './index';
import { courseById } from '../index';

describe('the pass mark', () => {
  it('is 85%: 84.9 fails, 85.0 passes', () => {
    expect(PASS_MARK).toBe(85);
    expect(passes(84.9)).toBe(false);
    expect(passes(85.0)).toBe(true);
    expect(passes(85)).toBe(true);
    expect(passes(100)).toBe(true);
    expect(passes(0)).toBe(false);
    expect(passes(Number.NaN)).toBe(false);
  });
});

describe('the timer', () => {
  it('counts down to the server deadline with the server clock', () => {
    const deadline = 1_000_000 + 60 * 60 * 1000;
    // this device's clock is 5 minutes behind the server's
    const offset = clockOffset(1_000_000, 1_000_000 - 5 * 60 * 1000);
    expect(offset).toBe(5 * 60 * 1000);
    expect(msLeft(deadline, offset, 1_000_000 - 5 * 60 * 1000)).toBe(60 * 60 * 1000);
    expect(msLeft(deadline, offset, 1_000_000 + 55 * 60 * 1000)).toBe(0); // the server's deadline, not the device's
    expect(msLeft(deadline, 0, deadline + 10_000)).toBe(0); // never below 0
    expect(clockOffset(undefined)).toBe(0);
  });
  it('shows m:ss, or h:mm:ss over an hour, rounded up', () => {
    expect(clockText(90 * 60 * 1000)).toBe('1:30:00');
    expect(clockText(60 * 60 * 1000)).toBe('1:00:00');
    expect(clockText(59 * 60 * 1000 + 5_000)).toBe('59:05');
    expect(clockText(4_001)).toBe('0:05');
    expect(clockText(0)).toBe('0:00');
    expect(clockText(-5)).toBe('0:00');
  });
  it('warns in the last 5 minutes', () => {
    expect(lowTime(5 * 60 * 1000)).toBe(true);
    expect(lowTime(5 * 60 * 1000 + 1)).toBe(false);
  });
});

describe('after a try', () => {
  it('lists the chapters to revise with their numbers and titles, in the server order', () => {
    const sql = courseById('sql');
    expect(reviseChapters(sql, ['sql-ch3', 'sql-ch1', 'sql-ch99'])).toEqual([
      { id: 'sql-ch3', n: 3, title: sql.chapters[2].title },
      { id: 'sql-ch1', n: 1, title: sql.chapters[0].title },
    ]);
    expect(reviseChapters(sql, undefined)).toEqual([]);
  });
  it('counts the answered questions', () => {
    const qs = [{ id: 'a', type: 'mcq' }, { id: 'b', type: 'mcq' }, { id: 'c', type: 'practical' }, { id: 'd', type: 'practical' }];
    expect(answeredCount(qs, { a: 0, b: null, c: 'SELECT 1', d: '   ' })).toBe(2);
  });
  it('has the page addresses', () => {
    expect(examPath('sql')).toBe('/me/courses/sql/exam');
    expect(grandPath('sql', 'sql-ch1')).toBe('/me/courses/sql/grand/sql-ch1');
  });
});

describe('the exam lock', () => {
  it('names the next unfinished item from course.json when the server sends no title', () => {
    const sql = courseById('sql');
    expect(lockedNext(sql, { kind: 'lesson', id: 'sql-1-1', chapter: 'sql-ch1', path: '/me/courses/sql/sql-1-1', title: null }))
      .toEqual({ kind: 'lesson', n: 1, title: sql.chapters[0].lessons[0].title, path: '/me/courses/sql/sql-1-1' });
    expect(lockedNext(sql, { kind: 'quiz', id: 'sql-q2', chapter: 'sql-ch2', path: '/me/courses/sql', title: null }))
      .toEqual({ kind: 'quiz', n: 2, title: sql.chapters[1].title, path: '/me/courses/sql' });
    expect(lockedNext(sql, { kind: 'grand', id: 'sql-ch3', chapter: 'sql-ch3', path: '/me/courses/sql/grand/sql-ch3', title: 'Every student and their club' }).title)
      .toBe('Every student and their club');
    expect(lockedNext(sql, null)).toBeNull();
  });
});
