// DSA course mode (PLAN DSA-BEGINNER): the course order (content/dsacourse/order.json) against course.json and the
// lesson files. Start here has its 3 items; 20 chapters number their lessons x.y in order; every lesson of course.json
// is in the order, in the same chapter and with the same title; a reused slot keeps its old lesson's id and file; an
// old id that was folded into another lesson redirects to it; no lesson file is left out of the order.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/dsa/course.json';
import ORDER from '../../content/dsacourse/order.json';
import { CHAPTERS, START_HERE, chapterOf, courseTotals, displayNumber, lessonLangs, lessonsInOrder, redirectOf } from './order';

const FILES = import.meta.glob('../../content/courses/dsa/lessons/*.json', { eager: true, import: 'default' });
const FILE_IDS = new Set(Object.keys(FILES).map((p) => p.split('/').pop().replace(/\.json$/, '')));
const START = import.meta.glob('../../content/dsacourse/start/*.json', { eager: true, import: 'default' });

describe('the DSA course order', () => {
  it('starts with the 3 Start here items, each with its file', () => {
    expect(START_HERE.map((x) => x.id)).toEqual(['dsa-start-what', 'dsa-start-how', 'dsa-start-check']);
    expect(START_HERE.map((x) => x.kind)).toEqual(['video', 'reading', 'quiz']);
    for (const x of START_HERE) {
      const f = START[`../../content/dsacourse/start/${x.id}.json`];
      expect(f, x.id).toBeTruthy();
      expect(f.id).toBe(x.id);
      expect(f.kind).toBe(x.kind);
      expect(f.title).toBe(x.title);
      expect(f.minutes).toBe(x.minutes);
    }
  });

  it('has 20 chapters with their lessons numbered in order; chapter 1 is Python only', () => {
    expect(CHAPTERS).toHaveLength(20);
    CHAPTERS.forEach((ch, c) => {
      expect(ch.n).toBe(c + 1);
      expect(ch.id).toBe(`dsa-ch${c + 1}`);
      expect(ch.lang).toBe(c === 0 ? 'python' : 'any');
      expect(ch.lessons.length).toBeGreaterThanOrEqual(3);
      ch.lessons.forEach((l, k) => {
        expect(l.display).toBe(`${c + 1}.${k + 1}`);
        expect(l.title.length).toBeGreaterThan(2);
        expect(l.minutes).toBeGreaterThan(0);
        expect(l.id).toMatch(/^dsa-(b\d+-\d+|\d+-\d+)$/);
        if (l.reuses) expect(l.id, 'a reused slot keeps the old id').toBe(l.reuses);
        if (/^dsa-b/.test(l.id)) expect(l.reuses).toBeUndefined();
      });
    });
    const ids = lessonsInOrder().map((l) => l.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(ids).toHaveLength(109);
    expect(courseTotals().lessons).toBe(109);
    expect(displayNumber('dsa-b1-1')).toBe('1.1');
    expect(chapterOf('dsa-1-1').n).toBe(2);
    expect(lessonLangs('dsa-b1-1')).toEqual(['python']);
    expect(lessonLangs('dsa-1-1')).toEqual(['python', 'javascript', 'java', 'cpp']);
  });

  it('is the same as course.json: chapters, lesson ids, titles and chapter quiz ids', () => {
    expect(COURSE.chapters).toHaveLength(CHAPTERS.length);
    COURSE.chapters.forEach((ch, c) => {
      const o = CHAPTERS[c];
      expect(ch.id).toBe(o.id);
      expect(ch.title).toBe(o.title);
      if (ch.quiz !== undefined) expect(ch.quiz, 'a chapter names its quiz when the file arrives').toBe(`dsa-q${20 + o.n}`);
      expect(ch.lessons.map((l) => [l.id, l.title])).toEqual(o.lessons.map((l) => [l.id, l.title]));
    });
  });

  it('keeps every old lesson: each reused lesson has its file, and every file is in the order', () => {
    const reused = lessonsInOrder().filter((l) => l.reuses);
    expect(reused).toHaveLength(82);
    for (const l of reused) expect(FILE_IDS.has(l.id), l.id).toBe(true);
    const planned = new Set(lessonsInOrder().map((l) => l.id));
    for (const id of FILE_IDS) expect(planned.has(id), `${id}: a lesson file not in order.json`).toBe(true);
  });

  it('sends a folded old id to the lesson that holds it now', () => {
    for (const [old, now] of Object.entries(ORDER.redirects)) {
      expect(FILE_IDS.has(old), `${old} has no file of its own`).toBe(false);
      expect(lessonsInOrder().some((l) => l.id === now), now).toBe(true);
      expect(redirectOf(old)).toBe(now);
    }
    expect(redirectOf('dsa-3-5')).toBe('dsa-3-1');
    expect(redirectOf('dsa-1-1')).toBe('dsa-1-1');
  });

  it('never shows students where a lesson came from', () => {
    // reuses and redirects are internal: no student-facing text in the course says New or Moved
    const words = JSON.stringify([COURSE, ORDER.startHere, CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])]);
    expect(words).not.toMatch(/\b(New|Moved|Renamed|Old lesson)\b/);
  });

  it('has the course exam rule: 85 percent, 3 tries, 24 hours', () => {
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });
});
