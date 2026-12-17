// SQL course mode (PR CM3): the Start here section (content/sqlcourse/start/): the video item with its placeholder,
// the In this video list and the preloaded query, the SQL in real life reading, the syllabus and the 5-question
// beginner quick check (no JOINs).
import { describe, expect, it } from 'vitest';
import ORDER from '../../content/sqlcourse/order.json';

const FILES = import.meta.glob('../../content/sqlcourse/start/*.json', { eager: true, import: 'default' });
const byId = Object.fromEntries(Object.values(FILES).map((f) => [f.id, f]));
const EMOJI = /\p{Extended_Pictographic}/u;

describe('Start here', () => {
  it('has one file for each Start here item in order.json, with the same title, kind and minutes', () => {
    expect(Object.keys(byId).sort()).toEqual(ORDER.startHere.map((x) => x.id).sort());
    for (const x of ORDER.startHere) expect(byId[x.id]).toMatchObject({ id: x.id, kind: x.kind, title: x.title, minutes: x.minutes });
  });

  it('the video waits for its recording, says what it covers and opens the playground with its first query', () => {
    const v = byId['start-video'];
    expect(v.video).toBeNull();
    expect(v.placeholder.length).toBeGreaterThan(10);
    expect(v.inThisVideo.length).toBeGreaterThanOrEqual(3);
    expect(v.playground).toEqual({ db: 'college', query: 'SELECT name, dept FROM students;' });
  });

  it('the reading and the syllabus have their sections', () => {
    expect(byId['start-reading'].sections.length).toBeGreaterThanOrEqual(3);
    const s = byId['start-syllabus'];
    expect(s.examRules).toBeTruthy();
    expect(JSON.stringify(s)).toMatch(/85%/);
  });

  it('the quick check has 5 beginner questions, one right answer each and no JOINs', () => {
    const q = byId['start-quiz'];
    expect(q.questions).toHaveLength(5);
    for (const x of q.questions) {
      expect(x.options.length).toBeGreaterThanOrEqual(3);
      expect(Number.isInteger(x.answer) && x.answer >= 0 && x.answer < x.options.length).toBe(true);
      expect(x.explain.length).toBeGreaterThan(10);
    }
    expect(JSON.stringify(q)).not.toMatch(/join/i);
  });

  it('is plain English with no emojis and no links out of nm7', () => {
    for (const f of Object.values(byId)) {
      const text = JSON.stringify(f);
      expect(EMOJI.test(text), f.id).toBe(false);
      expect(text).not.toMatch(/https?:\/\//);
    }
  });
});
