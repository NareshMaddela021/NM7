// SQL course mode: the times in the course menu (PLAN SQL-COURSE-FIX 15) come from one place, items.js itemMinutes
// (lib/sqlcourse/minutes.js and content/sqlcourse/minutes.json), so the course total, each chapter and each item agree.
import { describe, expect, it } from 'vitest';
import ORDER from '../../../../content/sqlcourse/order.json';
import MINUTES from '../../../../content/sqlcourse/minutes.json';
import QS from '../../../../content/sqlcourse/questions/sql-1-4.json';
import { courseById } from '../../../../lib/lessons';
import { ASSIGNMENT, EXAM, PROBLEM, VIDEO_PLAN, cheatWords, lessonMinutes, videoMinutes } from '../../../../lib/sqlcourse/minutes';
import { buildItems, buildRows, countOf, itemMinutes, timeText } from './items';
import { validOrder } from './sources';

const order = validOrder(ORDER);
const items = buildItems(order, courseById('sql'));
const sum = (list) => countOf(list, () => false).minutes;

describe('course times', () => {
  it('a lesson: no video counts 0, the cheat sheet by its words, 5 MCQs about 4 minutes, problems by level', () => {
    const l = Object.fromEntries(items.filter((i) => i.lessonId === 'sql-1-4').map((i) => [i.part, i.minutes]));
    expect(l.watch).toBe(0); // nothing uploaded yet: nothing to watch, no time shown (#608's rule)
    expect(l.quiz).toBe(4);
    const practice = QS.questions.filter((q) => q.kind === 'practice');
    expect(l.practise).toBe(practice.reduce((n, q) => n + PROBLEM[q.level], 0));
    expect(l.assignment).toBe(ASSIGNMENT[QS.questions.find((q) => q.kind === 'assignment').level]);
    expect(l.cheatsheet).toBeGreaterThanOrEqual(2);
    expect(sum(items.filter((i) => i.lessonId === 'sql-1-4'))).toBeLessThan(70); // was 106 (45 + 30 + 15 + 10 + 6)
  });

  it('a video takes its uploaded length (GET course-videos?detail=1), rounded to the minute', () => {
    expect(videoMinutes(undefined)).toBe(VIDEO_PLAN);
    expect(videoMinutes(0)).toBe(VIDEO_PLAN);
    expect(videoMinutes(20)).toBe(1);
    expect(videoMinutes(7 * 60 + 40)).toBe(8);
    const vids = { 'sql-1-4': { url: 'https://pub-fake.r2.dev/a.mp4', durationS: 245 }, 'sql-1-5': { url: 'https://pub-fake.r2.dev/b.mp4', durationS: null } };
    expect(itemMinutes('watch', 'sql-1-4', vids)).toBe(4);
    expect(itemMinutes('watch', 'sql-1-5', vids)).toBe(VIDEO_PLAN); // uploaded, length not read: a plan figure
    expect(itemMinutes('watch', 'sql-1-6', vids)).toBe(0);
    const withVideo = buildItems(order, courseById('sql'), vids);
    expect(withVideo.find((i) => i.key === 'sql-1-4:watch')).toMatchObject({ minutes: 4, durationS: 245, video: true });
    expect(sum(withVideo)).toBe(sum(items) + 4 + VIDEO_PLAN);
  });

  it('the exam stays at its time limit; the course total is its chapters plus Start here and the exam', () => {
    expect(items.find((i) => i.kind === 'exam').minutes).toBe(EXAM);
    const rows = buildRows(order, items);
    expect(rows.reduce((n, r) => n + sum(r.items), 0)).toBe(sum(items));
    for (const r of rows.filter((x) => x.n)) {
      const ch = MINUTES.chapters[r.n];
      const lessons = order.chapters.find((c) => c.n === r.n).lessons;
      const want = 3 + ch.grand + ch.chquiz + lessons.reduce((n, l) => n + Object.values(MINUTES.lessons[l.id]).reduce((a, b) => a + b, 0), 0);
      expect(sum(r.items), `chapter ${r.n}`).toBe(want);
    }
    // no longer 128 hours: about 69
    expect(sum(items)).toBeGreaterThan(50 * 60);
    expect(sum(items)).toBeLessThan(80 * 60);
    expect(timeText(sum(items))).toMatch(/^\d+ hrs( \d+ mins?)?$/);
  });

  it('works the parts out from the content', () => {
    expect(cheatWords({ keyPoints: ['one two'], syntax: [{ code: 'SELECT a', note: 'x', result: { rows: [[1, 2], [3, 4]] } }], mistakes: [{ mistake: 'm', fix: 'f g' }] })).toBe(2 + 3 + 4 + 3);
    expect(lessonMinutes({ cheatSheet: { keyPoints: [] }, quiz: [1, 2, 3, 4, 5] }, { questions: [
      { kind: 'practice', level: 'Easy' }, { kind: 'practice', level: 'Hard' }, { kind: 'assignment', level: 'Hard' }] }))
      .toEqual({ cheatsheet: 2, quiz: 4, practise: 9, assignment: 12 });
  });
});
