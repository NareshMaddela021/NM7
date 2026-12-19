// nm7 Courses, lesson extras: every extras file (content/courses/<course>/extras/<lesson>.json) keeps the format
// (content/courses/EXTRAS.md): it belongs to a real lesson, the Cheat sheet has key points, syntax lines and common
// mistakes, the Quiz has exactly 5 questions with exactly one right answer each and an explanation, and the
// Assignment has 1 task with at least 1 check. SQL Assignments run in sql.js (the same SQLite as the browser) on the
// lesson's tables: every check passes on the reference solution, and the starter fails at least one.
import { createRequire } from 'node:module';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll } from '../../sql/sqlcore';
import { setupSql } from '../engine';
import { QUIZ_SIZE, validateExtras } from './validate';
import { extrasParts, hasExtrasFile, loadExtras } from './index';
import { runSqlChecks, sqlCheck } from './sqlChecks';
import ASSIGNMENT from './fixtures/assignment.json';

const require = createRequire(import.meta.url);
const EXTRAS = import.meta.glob('../../../content/courses/*/extras/*.json', { eager: true, import: 'default' });
const LESSONS = import.meta.glob('../../../content/courses/*/lessons/*.json', { eager: true, import: 'default' });
const FILES = Object.entries(EXTRAS).map(([path, x]) => {
  const [, course, , file] = path.match(/courses\/([^/]+)\/(extras)\/([^/]+)\.json$/);
  return { path, course, file, x, lesson: LESSONS[`../../../content/courses/${course}/lessons/${file}.json`] };
});

let SQL;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});
const run = (lesson, a, sql) => {
  const db = new SQL.Database();
  try { return runAll(db, setupSql({ tables: a.tables || lesson.tables }), sql); } finally { db.close(); }
};
export const judge = (lesson, a, sql) => runSqlChecks(a.checks, { sql, got: run(lesson, a, sql), expected: run(lesson, a, a.solution) });

describe('lesson extras files', () => {
  it('there are some (SQL 1.1 and 3.2 were the first examples)', () => {
    expect(FILES.map((f) => f.file)).toEqual(expect.arrayContaining(['sql-1-1', 'sql-3-2']));
    expect(hasExtrasFile('sql', 'sql-1-1')).toBe(true);
    expect(hasExtrasFile('sql', 'sql-9-9')).toBe(false);
  });
  it('loads one lazily, and none for a lesson without a file', async () => {
    expect((await loadExtras('sql', 'sql-3-2')).lesson).toBe('sql-3-2');
    expect(await loadExtras('sql', 'sql-9-9')).toBeNull();
  });
  it('a DSA lesson\'s extras load through the DSA loaders, a chunk of their own (the lesson page budget)', async () => {
    expect((await loadExtras('dsa', 'dsa-b1-1')).lesson).toBe('dsa-b1-1');
    expect(hasExtrasFile('dsa', 'dsa-b1-1')).toBe(true); // known once the DSA loaders have loaded
    expect(await loadExtras('dsa', 'dsa-99-9')).toBeNull();
    const { DSA_FILES } = await import('./dsaFiles.js'); // every DSA extras file, and only those
    expect(Object.keys(DSA_FILES).sort()).toEqual(FILES.filter((f) => f.course === 'dsa').map((f) => f.path).sort());
  });
});

describe.each(FILES.map((f) => [`${f.course}/${f.file}`, f]))('%s', (_, { file, x, lesson }) => {
  it('belongs to a lesson file and keeps the format', () => {
    expect(lesson, 'no lesson file with this id').toBeTruthy();
    expect(validateExtras(x, file)).toEqual([]);
  });
  it('quiz: exactly 5 questions, each with exactly one right answer', () => {
    if (!x.quiz) return;
    expect(x.quiz).toHaveLength(QUIZ_SIZE);
    for (const q of x.quiz) {
      expect(Number.isInteger(q.answer)).toBe(true);
      expect(q.options.filter((_, k) => k === q.answer)).toHaveLength(1);
    }
  });
  it('assignment: 1 task with checks; every check passes on the solution and the starter fails one', () => {
    const a = x.assignment;
    if (!a) return;
    expect(a.checks.length).toBeGreaterThanOrEqual(1);
    expect(extrasParts(x).assignment).toBe(true);
    if (a.engine !== 'sql') return;
    const good = judge(lesson, a, a.solution);
    expect(good.filter((c) => !c.pass).map((c) => c.label), 'checks failing on the reference solution').toEqual([]);
    const start = judge(lesson, a, a.starter);
    expect(start.some((c) => !c.pass), 'the starter must not already pass every check').toBe(true);
  });
});

// PR L5: a course's extras as a whole. Every lesson of a finished course has all three parts, and the right
// answers are spread over the option positions (never always the same letter, not usually the longest option).
const COURSES = import.meta.glob('../../../content/courses/*/course.json', { eager: true, import: 'default' });
const COMPLETE = ['sql']; // courses whose every lesson has its Cheat sheet, Quiz and Assignment
const quizOf = (course) => FILES.filter((f) => f.course === course).flatMap((f) => f.x.quiz || []);
// Plan SQLP: a SQL course lesson's one assignment is the last question of content/sqlcourse/questions/<lesson>.json
const COURSE_QUESTIONS = import.meta.glob('../../../content/sqlcourse/questions/*.json', { eager: true, import: 'default' });
const courseAssignment = (id) => (COURSE_QUESTIONS[`../../../content/sqlcourse/questions/${id}.json`]?.questions || []).filter((q) => q.kind === 'assignment');

describe.each(COMPLETE)('course %s: every lesson has its extras', (course) => {
  const ids = COURSES[`../../../content/courses/${course}/course.json`].chapters.flatMap((c) => c.lessons.map((l) => l.id));
  it.each(ids)('%s has a Cheat sheet, a Quiz and exactly one Assignment', (id) => {
    const f = FILES.find((x) => x.course === course && x.file === id);
    expect(f, `no extras file for ${id}`).toBeTruthy();
    expect(extrasParts(f.x)).toMatchObject({ cheatsheet: true, quiz: true }); // intros: intros.test.js
    // the assignment: the course question, never a second one in the extras file
    expect(courseAssignment(id), `${id}: one course assignment`).toHaveLength(1);
    expect(f.x.assignment, `${id}: the extras file holds no assignment (Plan SQLP)`).toBeUndefined();
  });
});

describe('the browser-checked Assignment format (a test fixture: no course uses it today)', () => {
  it('every check passes on the solution and the starter fails one', () => {
    const x = { lesson: 'sql-3-2', assignment: ASSIGNMENT };
    expect(validateExtras(x, 'sql-3-2')).toEqual([]);
    expect(extrasParts(x).assignment).toBe(true);
    expect(judge(null, ASSIGNMENT, ASSIGNMENT.solution).filter((c) => !c.pass).map((c) => c.label)).toEqual([]);
    expect(judge(null, ASSIGNMENT, ASSIGNMENT.starter).some((c) => !c.pass)).toBe(true);
  });
});

describe('quiz answers are spread over the options', () => {
  it.each(FILES.filter((f) => f.x.quiz).map((f) => [`${f.course}/${f.file}`, f]))('%s: not every answer in the same place', (_, { x }) => {
    expect(new Set(x.quiz.map((q) => q.answer)).size).toBeGreaterThan(1);
  });
  it.each(COMPLETE)('%s: each of the 4 places holds 15% or more of the right answers', (course) => {
    const four = quizOf(course).filter((q) => q.options.length === 4);
    expect(four.length).toBeGreaterThanOrEqual(40);
    for (const k of [0, 1, 2, 3]) expect(four.filter((q) => q.answer === k).length / four.length).toBeGreaterThanOrEqual(0.15);
  });
  it.each(COMPLETE)('%s: the right answer is the longest option in under 45% of questions', (course) => {
    const qs = quizOf(course);
    const longest = qs.filter((q) => {
      const len = q.options.map((o) => o.length);
      const max = Math.max(...len);
      return len[q.answer] === max && len.filter((n) => n === max).length === 1;
    });
    expect(longest.length / qs.length).toBeLessThan(0.45);
  });
});

describe('the validator', () => {
  const good = () => JSON.parse(JSON.stringify({ ...EXTRAS['../../../content/courses/sql/extras/sql-3-2.json'], assignment: ASSIGNMENT }));
  it('accepts a good file and only its own lesson id', () => {
    expect(validateExtras(good(), 'sql-3-2')).toEqual([]);
    expect(validateExtras(good(), 'sql-3-3')).toEqual(['lesson must be "sql-3-3"']);
  });
  it('wants exactly 5 questions', () => {
    const x = good();
    x.quiz.pop();
    expect(validateExtras(x, 'sql-3-2')).toContain('quiz: exactly 5 questions');
  });
  it('wants exactly one right answer: a single option index, inside the options', () => {
    for (const answer of [[0, 1], 7, -1, '1', null]) {
      const x = good();
      x.quiz[0].answer = answer;
      expect(validateExtras(x, 'sql-3-2')).toContain('quiz[0].answer: one option index');
    }
  });
  it('wants different options and an explanation', () => {
    const x = good();
    x.quiz[1].options[1] = x.quiz[1].options[0];
    x.quiz[2].explain = '';
    expect(validateExtras(x, 'sql-3-2')).toEqual(expect.arrayContaining(['quiz[1].options: no two the same', 'quiz[2].explain']));
  });
  it('wants an assignment with at least 1 check, a known engine and check type', () => {
    const x = good();
    x.assignment.checks = [];
    expect(validateExtras(x, 'sql-3-2')).toContain('assignment.checks: 1 or more');
    const y = good();
    y.assignment.checks[0].type = 'vibes';
    expect(validateExtras(y, 'sql-3-2')).toEqual(['assignment.checks[0].type']);
    y.assignment.engine = 'cobol';
    expect(validateExtras(y, 'sql-3-2')).toContain('assignment.engine: one of sql');
  });
  it('wants the cheat sheet parts', () => {
    const x = good();
    x.cheatSheet.mistakes = [{ mistake: 'only this' }];
    expect(validateExtras(x, 'sql-3-2')).toContain('cheatSheet.mistakes: [{ mistake, fix }]');
  });
});

describe('SQL checks', () => {
  const got = { columns: ['name'], rows: [['Asha'], ['Divya']] };
  it('each type passes and fails on its own', () => {
    expect(sqlCheck({ type: 'columns', columns: ['NAME'] }, { got })).toBe(true);
    expect(sqlCheck({ type: 'columns', columns: ['name', 'x'] }, { got })).toBe(false);
    expect(sqlCheck({ type: 'rowCount', n: 2 }, { got })).toBe(true);
    expect(sqlCheck({ type: 'rowCount', n: 3 }, { got })).toBe(false);
    expect(sqlCheck({ type: 'uses', pattern: '\\bwhere\\b' }, { sql: 'select * from t WHERE x' })).toBe(true);
    expect(sqlCheck({ type: 'avoids', pattern: '\\*' }, { sql: 'select * from t' })).toBe(false);
    expect(sqlCheck({ type: 'result' }, { got, expected: { columns: ['n'], rows: [['Divya'], ['Asha']] } })).toBe(true);
    expect(sqlCheck({ type: 'result', ordered: true }, { got, expected: { columns: ['n'], rows: [['Divya'], ['Asha']] } })).toBe(false);
  });
  it('an error fails every result check, and an unknown type never passes', () => {
    const err = { error: 'no such table' };
    expect(sqlCheck({ type: 'rowCount', n: 0 }, { got: err })).toBe(false);
    expect(sqlCheck({ type: 'columns', columns: [] }, { got: err })).toBe(false);
    expect(sqlCheck({ type: 'nope' }, { got })).toBe(false);
  });
});
