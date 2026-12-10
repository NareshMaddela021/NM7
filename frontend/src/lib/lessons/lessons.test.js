// nm7 Courses: every lesson file, checked against its own sample tables in sql.js (the same SQLite build the Try it
// editor runs in the browser: lib/sql/engine-sql-check.js). For each lesson:
//   - its place in course.json (id, chapter, number, title), its steps (4 to 7, labels, Guess options), no links out;
//   - the engine plays every step without an error, and no step changes the result table without a check;
//   - every check: the result on screen at that moment is exactly the rows of the step's SQL (columns too);
//   - every table on screen holds the real rows (after the step's UPDATE, if it has one);
//   - a Guess with `verify`: its right option is the value the query returns;
//   - Try it: the solution gives the expected rows, the starter runs and is wrong, and the common mistake has its hint;
//   - Practise: 3 existing nm7 SQL problems;
//   - Key points: 2 to 4 per lesson (the lesson page's right column).
// K2 adds its lessons as files; this test picks them up with no change.
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll, sameResult, sameRow, sameCell } from '../sql/sqlcore';
import { LABELS, buildStates, labelOf, checksOf, setupSql, uncheckedResults } from './engine';
import { hintFor, tryItRight } from './index';
import COURSE from '../../content/courses/sql/course.json';
import TOPICS from '../../content/sql/topics.json';

const require = createRequire(import.meta.url);
// SQL lessons only: DSA lessons (scene "dsa") are checked by lib/lessons/dsa/dsaLessons.test.js.
const FILES = import.meta.glob('../../content/courses/sql/lessons/*.json', { eager: true, import: 'default' });
const LESSONS = Object.entries(FILES).map(([path, lesson]) => ({ path, file: path.split('/').pop().replace(/\.json$/, ''), lesson }));
const COURSES = { sql: COURSE };
const bank = (topic) => JSON.parse(readFileSync(fileURLToPath(new URL(`../../content/sql/problems/${topic}.json`, import.meta.url)), 'utf8'));
const BANK = new Map(TOPICS.topics.flatMap((t) => bank(t.id).map((p) => [p.id, { ...p, topic: t.id }])));

let SQL;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});

/** Runs `sql` on a fresh database: the lesson's tables, then the data changes so far. */
function query(lesson, execs, sql) {
  const db = new SQL.Database();
  try { return runAll(db, [setupSql(lesson), ...execs.map((x) => `${x};`)].join('\n'), sql); } finally { db.close(); }
}
const lower = (cols) => cols.map((c) => String(c).toLowerCase());

describe('the lesson files', () => {
  it('every lesson file is planned in its course.json', () => {
    const planned = new Set(Object.values(COURSES).flatMap((c) => c.chapters.flatMap((ch) => ch.lessons.map((l) => l.id))));
    expect(LESSONS.length).toBeGreaterThan(0);
    for (const x of LESSONS) expect(planned.has(x.file), x.file).toBe(true);
  });

  it('has all of SQL chapters 1 to 3 (21 lessons)', () => {
    const want = COURSE.chapters.slice(0, 3).flatMap((ch) => ch.lessons.map((l) => l.id));
    expect(want).toHaveLength(21);
    const have = new Set(LESSONS.map((x) => x.file));
    for (const id of want) expect(have.has(id), id).toBe(true);
  });
});

describe.each(LESSONS.map((x) => [x.file, x]))('%s', (_, { file, lesson }) => {
  it('sits in its course where course.json says, with 4 to 7 steps', () => {
    expect(lesson.id).toBe(file);
    const course = COURSES[lesson.course];
    expect(course, lesson.course).toBeTruthy();
    const ch = course.chapters[lesson.chapter - 1];
    expect(ch.lessons[lesson.n - 1]).toEqual({ id: lesson.id, title: lesson.title });
    expect(lesson.steps.length).toBeGreaterThanOrEqual(4);
    expect(lesson.steps.length).toBeLessThanOrEqual(7);
    expect(['tables', 'arch']).toContain(lesson.scene);
    expect(TOPICS.topics.map((t) => t.id)).toContain(lesson.topic);
    expect(lesson.goal?.length).toBeGreaterThan(20);
    expect(lesson.recap?.length).toBeGreaterThan(0);
  });

  it('has 2 to 4 key points (the lesson page\'s Key points), an optional level, and a video only in its shape', () => {
    expect(Array.isArray(lesson.keyPoints), 'keyPoints').toBe(true);
    expect(lesson.keyPoints.length).toBeGreaterThanOrEqual(2);
    expect(lesson.keyPoints.length).toBeLessThanOrEqual(4);
    expect(new Set(lesson.keyPoints).size).toBe(lesson.keyPoints.length);
    for (const k of lesson.keyPoints) {
      expect(typeof k).toBe('string');
      expect(k.trim().length, k).toBeGreaterThan(15);
      expect(k.length, k).toBeLessThanOrEqual(140);
    }
    if (lesson.level !== undefined) expect(['beginner', 'intermediate', 'advanced']).toContain(lesson.level);
    if (lesson.video) {
      expect(typeof lesson.video.src).toBe('string');
      expect(lesson.video.src.startsWith('/'), 'a video is served by nm7').toBe(true);
    }
  });

  it('has a label, title and text on every step, and at least one Guess with 2 to 4 options', () => {
    for (const st of lesson.steps) {
      expect(Object.keys(LABELS)).toContain(labelOf(st.label));
      expect(st.title?.length).toBeGreaterThan(2);
      expect(st.text?.length).toBeGreaterThan(20);
      expect(!!st.guess, `${st.title}: label guess goes with a guess`).toBe(st.label === 'guess');
      if (st.reveal) expect(st.guess, 'only a Guess step has a reveal').toBeTruthy();
      if (st.guess) {
        expect(st.guess.options.length).toBeGreaterThanOrEqual(2);
        expect(st.guess.options.length).toBeLessThanOrEqual(4);
        expect(st.guess.options[st.guess.answer]).toBeDefined();
        expect(st.guess.question.length).toBeGreaterThan(10);
        expect(st.guess.right.length).toBeGreaterThan(10);
        expect(st.guess.wrong.length).toBeGreaterThan(10);
      }
    }
    expect(lesson.steps.some((s) => s.guess)).toBe(true);
  });

  it('keeps all learning inside nm7: no links out', () => {
    expect(JSON.stringify(lesson)).not.toMatch(/https?:|www\.|\.com\b/i);
  });

  it('plays every step, and never changes the result table without a check', () => {
    expect(() => buildStates(lesson)).not.toThrow();
    expect(uncheckedResults(lesson)).toEqual([]);
  });

  it('shows exactly what the SQL returns, on the tables as they are', () => {
    const execs = [];
    const events = checksOf(lesson);
    expect(events.some((e) => e.kind === 'check') || lesson.scene === 'arch').toBe(true);
    for (const e of events) {
      const where = `step ${e.step + 1}`;
      if (e.kind === 'exec') {
        const r = query(lesson, execs, `${e.sql};\nSELECT 1`);
        expect(r.error, where).toBeUndefined();
        execs.push(e.sql);
      } else if (e.kind === 'check') {
        const want = query(lesson, execs, e.sql);
        expect(want.error, `${where}: ${e.sql}`).toBeUndefined();
        expect(e.result, `${where}: a check needs a result table on screen`).toBeTruthy();
        expect(lower(e.result.columns), where).toEqual(lower(want.columns));
        expect(sameResult(e.result, want, e.ordered), `${where}: on screen ${JSON.stringify(e.result.rows)}, SQL ${JSON.stringify(want.rows)}`).toBe(true);
      } else if (e.kind === 'table') {
        const want = query(lesson, execs, `SELECT * FROM ${e.name}`);
        expect(lower(e.columns), `${where} ${e.name}`).toEqual(lower(want.columns));
        expect(e.rows.length, `${where} ${e.name}`).toBe(want.rows.length);
        e.rows.forEach((row, k) => expect(sameRow(row, want.rows[k]), `${where} ${e.name} row ${k + 1}`).toBe(true));
      } else if (e.kind === 'guess') {
        const got = query(lesson, execs, e.sql);
        expect(got.error, where).toBeUndefined();
        expect(sameCell(got.rows[0]?.[0], e.answer), `${where}: the guess answer ${e.answer}, SQL ${got.rows[0]?.[0]}`).toBe(true);
      }
    }
  });

  it('Try it: the solution gives the expected rows, the starter is the common mistake and has its hint', () => {
    const t = lesson.tryIt;
    expect(t.task.length).toBeGreaterThan(20);
    const exp = query(lesson, [], t.solution);
    expect(exp.error).toBeUndefined();
    expect(lower(t.expect.columns)).toEqual(lower(exp.columns));
    expect(sameResult(t.expect, exp, !!t.ordered)).toBe(true);
    expect(tryItRight(t, exp, t.expect)).toBe(true);
    const start = query(lesson, [], t.starter);
    expect(tryItRight(t, start, exp), 'the starter must not already be right').toBe(false);
    const hint = hintFor(t, t.starter, start, exp);
    expect(hint).not.toBe(t.hint);
    expect(t.hints.length).toBeGreaterThan(0);
    for (const h of t.hints) expect(() => new RegExp(h.when.sql || '.', 'i')).not.toThrow();
  });

  it('Practise: 3 different existing nm7 SQL problems', () => {
    expect(lesson.practice).toHaveLength(3);
    expect(new Set(lesson.practice).size).toBe(3);
    for (const id of lesson.practice) expect(BANK.has(id), id).toBe(true);
  });
});
