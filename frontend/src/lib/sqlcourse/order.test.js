// SQL course mode (PR CM3): content/sqlcourse/order.json, the shared order contract of PLAN CM, agrees with the course
// plan the pages read (content/courses/sql/course.json): the same 64 lessons in the same order, display numbers in
// sequence, the New and Moved badges, each chapter's databases, and Start here before chapter 1.
import { describe, expect, it } from 'vitest';
import ORDER from '../../content/sqlcourse/order.json';
import COURSE from '../../content/courses/sql/course.json';
import { CHAPTERS, START_HERE, chapterByNumber, chapterOf, courseTotals, displayNumber, lessonsInOrder, nextInOrder, prevInOrder } from './order';

const CHAPTERS_JSON = Object.values(import.meta.glob('../../content/sqlcourse/db/chapters.json', { eager: true, import: 'default' }))[0] || null;
const LESSON_FILES = import.meta.glob('../../content/courses/sql/lessons/*.json', { eager: true, import: 'default' });
const lessonFile = (id) => LESSON_FILES[`../../content/courses/sql/lessons/${id}.json`];

// The CM2 contract: chapter -> its sample database(s).
const DBS = { 1: ['college'], 2: ['hospital'], 3: ['college', 'company'], 4: ['shop'], 5: ['bank', 'company'], 6: ['cricket'], 7: ['food'], 8: ['company'], 9: ['shop'], 10: ['college', 'hospital', 'company', 'shop', 'bank', 'food', 'cricket'] };
const NEW = ['sql-1-types', 'sql-5-views', 'sql-8-ddl'];
const MOVED = ['sql-1-7', 'sql-7-5', 'sql-1-8', 'sql-3-7', 'sql-4-6', 'sql-4-8'];

describe('order.json', () => {
  it('has the same 10 chapters and 64 lessons, in the same order, as course.json', () => {
    expect(ORDER.chapters).toHaveLength(10);
    expect(ORDER.chapters.map((c) => c.lessons.map((l) => l.id))).toEqual(COURSE.chapters.map((c) => c.lessons.map((l) => l.id)));
    expect(ORDER.chapters.map((c) => c.title)).toEqual(COURSE.chapters.map((c) => c.title));
    const all = lessonsInOrder();
    expect(all).toHaveLength(64);
    expect(new Set(all.map((l) => l.id)).size).toBe(64);
    for (const l of all) expect(l.title).toBe(COURSE.chapters[l.chapter - 1].lessons.find((x) => x.id === l.id).title);
  });

  it('numbers the lessons chapter by chapter, 1.1 to 10.5, as the lesson files say', () => {
    for (const c of ORDER.chapters) c.lessons.forEach((l, i) => {
      expect(l.display).toBe(`${c.n}.${i + 1}`);
      const f = lessonFile(l.id);
      expect(f, l.id).toBeTruthy();
      expect([f.chapter, f.n], l.id).toEqual([c.n, i + 1]);
      expect(l.minutes, l.id).toBe(f.minutes);
    });
    expect(displayNumber('sql-1-1')).toBe('1.1');
    expect(displayNumber('sql-1-types')).toBe('1.3');
    expect(displayNumber('sql-1-7')).toBe('2.7');
    expect(displayNumber('sql-7-5')).toBe('2.8');
    expect(displayNumber('sql-3-7')).toBe('5.3');
    expect(displayNumber('sql-5-views')).toBe('5.9');
    expect(displayNumber('sql-8-ddl')).toBe('8.1');
    expect(displayNumber('sql-8-3')).toBe('8.3');
    expect(displayNumber('sql-10-5')).toBe('10.5');
    expect(displayNumber('nope')).toBe('');
  });

  it('marks the 3 new lessons New and the 6 that changed chapter Moved, nothing else', () => {
    const all = lessonsInOrder();
    expect(all.filter((l) => l.badge === 'new').map((l) => l.id)).toEqual(NEW);
    expect(all.filter((l) => l.badge === 'moved').map((l) => l.id).sort()).toEqual([...MOVED].sort());
    for (const l of all) expect([null, 'new', 'moved']).toContain(l.badge);
  });

  it("gives every chapter its databases (the CM2 contract)", () => {
    for (const c of ORDER.chapters) expect(c.db, `chapter ${c.n}`).toEqual(DBS[c.n]);
    if (CHAPTERS_JSON) for (const c of ORDER.chapters) expect(CHAPTERS_JSON[c.n] || CHAPTERS_JSON[String(c.n)], `chapter ${c.n}`).toEqual(c.db);
  });

  it('starts with Start here: the video, the reading, the syllabus and the quick check', () => {
    expect(START_HERE.map((x) => [x.id, x.kind])).toEqual([['start-video', 'video'], ['start-reading', 'reading'], ['start-syllabus', 'syllabus'], ['start-quiz', 'quiz']]);
    for (const x of START_HERE) expect(x.minutes).toBeGreaterThan(0);
  });
});

describe('order.js', () => {
  it('finds chapters, neighbours and totals in course order', () => {
    expect(chapterOf('sql-3-7').n).toBe(5);
    expect(chapterOf('sql-8-ddl').title).toBe('Changing data');
    expect(chapterOf('nope')).toBeNull();
    expect(chapterByNumber(2).lessons).toHaveLength(9);
    expect(nextInOrder('sql-1-2').id).toBe('sql-1-types');
    expect(nextInOrder('sql-3-6').id).toBe('sql-4-1');
    expect(prevInOrder('sql-1-1')).toBeNull();
    expect(nextInOrder('sql-10-5')).toBeNull();
    expect(prevInOrder('sql-8-1').id).toBe('sql-8-ddl');
    const t = courseTotals();
    expect(t).toMatchObject({ lessons: 64, chapters: 10 });
    expect(t.minutes).toBe(START_HERE.reduce((n, x) => n + x.minutes, 0) + CHAPTERS.flatMap((c) => c.lessons).reduce((n, l) => n + l.minutes, 0));
  });
});
