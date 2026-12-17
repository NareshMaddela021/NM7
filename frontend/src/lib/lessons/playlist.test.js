// nm7 Courses, the lesson playlist's rows (PR L7, lib/lessons/playlist.js): only the parts a lesson has (Video only with
// a video), the done count ("4/6"; a lesson complete before the steps: all done), the chapter's time, the rows in order
// (Topic intro, each lesson's parts, Grand assignment, Chapter quiz) and Next / Previous. Fake data only.
import { describe, expect, it } from 'vitest';
import { PART_MINUTES, READ_PARTS, aboutTime, chapterRows, isPart, lessonDoneCount, lessonParts, nextRow, partsMinutes, prevRow, rowIdOf } from './playlist';

import sql32 from '../../content/courses/sql/extras/sql-3-2.json';
import ASSIGNMENT from './extras/fixtures/assignment.json';

// a lesson with every extra (SQL lessons keep their assignment in the course questions since Plan SQLP: a fixture here)
const EXTRAS = { ...sql32, assignment: ASSIGNMENT, lessonIntro: { definition: 'd' } };

describe('the parts of a lesson', () => {
  it('only the parts it has, in order; Video only with a video; never Topic (the chapter row)', () => {
    const lesson = { id: 'sql-3-2', practice: ['a', 'b'] };
    const parts = lessonParts(lesson, { ...EXTRAS, topicIntro: { what: 'x' } });
    expect(parts).not.toContain('topic');
    expect(parts).not.toContain('watch');
    expect(parts).toEqual(['intro', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment']);
    expect(lessonParts(lesson, null)).toEqual(['understand', 'practise']); // nothing else yet: only what is there
    expect(lessonParts({ ...lesson, video: { src: 'v1.mp4' } }, EXTRAS)).toContain('watch');
  });

  it('the done count: parts done of parts there; a lesson complete before the steps counts all done', () => {
    const parts = ['intro', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment'];
    expect(lessonDoneCount(parts, new Set(['intro', 'quiz', 'other']))).toEqual({ done: 2, total: 6 });
    expect(lessonDoneCount(parts, new Set(), true)).toEqual({ done: 6, total: 6 });
  });

  it('times: each part has minutes; the chapter reads "about X"', () => {
    for (const k of ['topic', 'intro', 'watch', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment', 'grand', 'chquiz']) expect(PART_MINUTES[k]).toBeGreaterThan(0);
    expect(partsMinutes(['intro', 'quiz'])).toBe(4);
    expect(aboutTime(42)).toBe('about 40 minutes');
    expect(aboutTime(2)).toBe('about 5 minutes');
    expect(aboutTime(60)).toBe('about 1 hour');
    expect(aboutTime(95)).toBe('about 1.5 hours');
    expect(aboutTime(118)).toBe('about 2 hours');
  });

  it('Mark as done is for the parts you read or watch only', () => {
    expect(READ_PARTS).toEqual(['topic', 'intro', 'watch', 'understand', 'cheatsheet']);
    for (const k of ['quiz', 'practise', 'assignment', 'grand', 'chquiz']) expect(READ_PARTS).not.toContain(k);
  });
});

describe('the chapter rows', () => {
  const lessons = [{ id: 'l1', live: true }, { id: 'l2', live: true }, { id: 'l3', live: false }];
  const info = { l1: { parts: ['intro', 'quiz'] }, l2: { parts: ['understand', 'practise'] } };
  const rows = chapterRows({ lessons, info, topicOf: 'l1', grand: true, chquiz: true });

  it('Topic intro, each live lesson\'s parts, then Grand assignment and Chapter quiz', () => {
    expect(rows.map((r) => r.id)).toEqual(['l1:topic', 'l1:intro', 'l1:quiz', 'l2:understand', 'l2:practise', 'grand', 'chquiz']);
    expect(chapterRows({ lessons, info }).map((r) => r.id)).toEqual(['l1:intro', 'l1:quiz', 'l2:understand', 'l2:practise']);
  });

  it('Next is always the next row (across lessons too); Previous the row before', () => {
    expect(nextRow(rows, 'l1:quiz').id).toBe('l2:understand');
    expect(nextRow(rows, 'l2:practise').id).toBe('grand');
    expect(nextRow(rows, 'chquiz')).toBeNull();
    expect(prevRow(rows, 'l2:understand').id).toBe('l1:quiz');
    expect(prevRow(rows, 'l1:topic')).toBeNull();
    expect(rowIdOf('l2', 'quiz')).toBe('l2:quiz');
    expect(rowIdOf('l2', 'chquiz')).toBe('chquiz');
    expect(isPart('grand')).toBe(true);
    expect(isPart('nope')).toBe(false);
  });
});
