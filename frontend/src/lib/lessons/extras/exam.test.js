// nm7 Courses (PR L3): every course exam bank (content/courses/<course>/exam.json) and grand assignment
// (content/courses/<course>/grand/<chapter>.json) keeps the format (content/courses/EXTRAS.md): 40 to 60 questions,
// multiple-choice ones with exactly one right answer, practical ones whose checks all pass on the reference solution
// while the starter fails one (run here in sql.js, the browser's SQLite; the server runs them again in its own SQLite,
// backend tests/test_course_exams.py), exam settings of 60 to 90 minutes and a mix that adds up and leaves room for a
// different paper per try. The sample bank (exam/fixtures) is made-up test data, not live content.
import { readFileSync, readdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll } from '../../sql/sqlcore';
import { setupSql } from '../engine';
import { runSqlChecks } from './sqlChecks';
import { BANK_MAX, BANK_MIN, validateBank, validateGrand } from './examValidate';
import SAMPLE from '../exam/fixtures/sql-sample-bank.json';

const require = createRequire(import.meta.url);
const COURSES = import.meta.glob('../../../content/courses/*/course.json', { eager: true, import: 'default' });
const BANKS = import.meta.glob('../../../content/courses/*/exam.json', { eager: true, import: 'default' });
const GRAND = import.meta.glob('../../../content/courses/*/grand/*.json', { eager: true, import: 'default' });
const chaptersOf = (course) => (COURSES[`../../../content/courses/${course}/course.json`]?.chapters || []).map((c) => c.id);
const courseOf = (path) => path.match(/courses\/([^/]+)\//)[1];

const BANK_FILES = [
  ['sample (test data): sql', 'sql', SAMPLE],
  ...Object.entries(BANKS).map(([p, x]) => [`${courseOf(p)}/exam.json`, courseOf(p), x]),
];
const GRAND_FILES = Object.entries(GRAND).map(([p, x]) => [`${courseOf(p)}/grand/${p.match(/([^/]+)\.json$/)[1]}`, courseOf(p), p.match(/([^/]+)\.json$/)[1], x]);

let SQL;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});
const run = (task, sql) => {
  const db = new SQL.Database();
  try { return runAll(db, setupSql({ tables: task.tables }), sql); } finally { db.close(); }
};
const judge = (task, sql) => runSqlChecks(task.checks, { sql, got: run(task, sql), expected: run(task, task.solution) });
const verifyTask = (task) => {
  const good = judge(task, task.solution);
  expect(good.filter((c) => !c.pass).map((c) => c.label), 'checks failing on the reference solution').toEqual([]);
  expect(judge(task, task.starter).some((c) => !c.pass), 'the starter must not already pass every check').toBe(true);
};

describe('grand assignments', () => {
  it('there are some for SQL (chapters 1 to 3 are the examples)', () => {
    expect(GRAND_FILES.map((g) => g[2])).toEqual(expect.arrayContaining(['sql-ch1', 'sql-ch2', 'sql-ch3']));
  });
  describe.each(GRAND_FILES)('%s', (_, course, chapter, x) => {
    it('keeps the format and belongs to a chapter of its course', () => {
      expect(validateGrand(x, chapter, chaptersOf(course))).toEqual([]);
    });
    it('every check passes on the solution and the starter fails one', () => verifyTask(x));
  });
});

describe.each(BANK_FILES)('exam bank %s', (_, course, x) => {
  it('keeps the format', () => {
    expect(validateBank(x, course, chaptersOf(course))).toEqual([]);
    expect(x.questions.length).toBeGreaterThanOrEqual(BANK_MIN);
    expect(x.questions.length).toBeLessThanOrEqual(BANK_MAX);
  });
  it('every multiple-choice question has exactly one right answer', () => {
    for (const q of x.questions.filter((y) => y.type === 'mcq')) {
      expect(Number.isInteger(q.answer)).toBe(true);
      expect(q.options.filter((_o, k) => k === q.answer)).toHaveLength(1);
    }
  });
  it('every practical question: each check passes on the solution, the starter fails one', () => {
    const prac = x.questions.filter((q) => q.type === 'practical');
    // a bank whose papers take practical questions has some; a multiple-choice-only bank (DSA: practical 0 in every
    // mix rule, WRITING.md) has none
    const takesPractical = x.settings.mix.some((r) => (r.practical ?? 0) > 0);
    expect(prac.length > 0).toBe(takesPractical);
    for (const q of prac) verifyTask(q);
  });
});

// PR L5-SQL: the SQL course is complete: a grand assignment for every chapter and a 50-question bank whose right
// answers are spread over the option places (never mostly one letter, not usually the longest option).
describe('the SQL course: grand assignments and exam bank', () => {
  const bank = BANKS['../../../content/courses/sql/exam.json'];
  it('every chapter has its grand assignment', () => {
    expect(GRAND_FILES.filter((g) => g[1] === 'sql').map((g) => g[2]).sort()).toEqual([...chaptersOf('sql')].sort());
  });
  it('the bank has 53 questions and every chapter has some', () => {
    expect(bank.questions).toHaveLength(53);
    for (const ch of chaptersOf('sql')) expect(bank.questions.some((q) => q.chapter === ch), ch).toBe(true);
  });
  it('each of the 4 places holds 15% or more of the right answers', () => {
    const four = bank.questions.filter((q) => q.type === 'mcq' && q.options.length === 4);
    expect(four.length).toBeGreaterThanOrEqual(20);
    for (const k of [0, 1, 2, 3]) expect(four.filter((q) => q.answer === k).length / four.length).toBeGreaterThanOrEqual(0.15);
  });
  it('the right answer is the longest option in under 45% of questions', () => {
    const mcq = bank.questions.filter((q) => q.type === 'mcq');
    const longest = mcq.filter((q) => {
      const len = q.options.map((o) => o.length);
      const max = Math.max(...len);
      return len[q.answer] === max && len.filter((n) => n === max).length === 1;
    });
    expect(longest.length / mcq.length).toBeLessThan(0.45);
  });
});

describe('the exam validator', () => {
  const good = () => JSON.parse(JSON.stringify(SAMPLE));
  const ch = chaptersOf('sql');
  it('accepts the sample and only its own course', () => {
    expect(validateBank(good(), 'sql', ch)).toEqual([]);
    expect(validateBank(good(), 'dsa', ch)).toContain('course must be "dsa"');
  });
  it('wants 40 to 60 questions', () => {
    const x = good();
    x.questions = x.questions.slice(0, 39);
    expect(validateBank(x, 'sql', ch)).toContain('questions: 40 to 60');
  });
  it('wants exactly one right answer: a single option index', () => {
    for (const answer of [[0, 1], 9, -1, '1', null]) {
      const x = good();
      x.questions[0].answer = answer;
      expect(validateBank(x, 'sql', ch)).toContain('questions[0].answer: one option index');
    }
  });
  it('wants 60 to 90 minutes, a mix that adds up, and room for a different paper per try', () => {
    const x = good();
    x.settings.minutes = 45;
    x.settings.mix[0].mcq = 4;
    expect(validateBank(x, 'sql', ch)).toEqual(expect.arrayContaining(['settings.minutes: 60 to 90', 'settings.mix: adds up to 19, not settings.count 20']));
    const y = good();
    y.settings.mix[0].practical = 2; y.settings.mix[0].mcq = 4; // the pool has exactly 2 practical questions
    expect(validateBank(y, 'sql', ch).some((s) => s.startsWith('settings.mix[0].practical: needs more than 2'))).toBe(true);
  });
  it('takes no go-live date: the server stores when the exam goes live', () => {
    const x = good();
    x.settings.since = '2027-01-01';
    expect(validateBank(x, 'sql', ch)).toContain('settings.since: not used (the server stores when the exam goes live)');
  });
  it('wants questions tagged with a real chapter, unique ids and known check types', () => {
    const x = good();
    x.questions[1].chapter = 'sql-ch99';
    x.questions[2].id = x.questions[3].id;
    const p = x.questions.findIndex((q) => q.type === 'practical');
    x.questions[p].checks[0].type = 'vibes';
    expect(validateBank(x, 'sql', ch)).toEqual(expect.arrayContaining(['questions[1].chapter: a chapter of the course', 'questions[3].id: no two the same', `questions[${p}].checks[0].type`]));
  });
  it('a grand assignment needs its own tables and checks', () => {
    const g = JSON.parse(JSON.stringify(GRAND['../../../content/courses/sql/grand/sql-ch1.json']));
    expect(validateGrand(g, 'sql-ch1', ch)).toEqual([]);
    delete g.tables;
    g.checks = [];
    expect(validateGrand(g, 'sql-ch1', ch)).toEqual(expect.arrayContaining(['grand.tables: [{ name, columns: [[name, type]], rows }]', 'grand.checks: 1 or more']));
    expect(validateGrand({ ...g, chapter: 'sql-ch2' }, 'sql-ch1', ch)).toContain('chapter must be "sql-ch1"');
  });
});

describe('the answers never reach the browser', () => {
  it('no app code imports an exam bank or a grand assignment (the server sends the questions)', () => {
    const src = fileURLToPath(new URL('../../../', import.meta.url));
    const files = readdirSync(src, { recursive: true }).filter((f) => /\.(js|jsx)$/.test(f) && !/\.test\.(js|jsx)$/.test(f));
    const loads = /(?:import\s*\(|glob\(|from\s+)\s*['"`[][^'"`\n]*(?:\/grand\/|exam\.json|sample-bank)/;
    // PLAN DSA-BEGINNER: the one exception, the DSA grand assignments, which run in the browser: only their loader reads
    // them, and every build takes the answer out of them (vite.config.js dsaGrandPlugin, checked below); PLAN PY: the
    // Python course's the same way, and the JavaScript course's
    expect(files.filter((f) => loads.test(readFileSync(join(src, f), 'utf8'))).sort()).toEqual([join('lib', 'dsacourse', 'load.js'), join('lib', 'jscourse', 'load.js'), join('lib', 'pycourse', 'load.js')]);
    expect(readFileSync(join(src, 'lib/jscourse/load.js'), 'utf8').match(/glob\([^)]*\/grand\//g)).toEqual(["glob('../../content/jscourse/grand/"]);
    expect(readFileSync(join(src, 'lib/pycourse/load.js'), 'utf8').match(/glob\([^)]*\/grand\//g)).toEqual(["glob('../../content/pycourse/grand/"]);
    expect(readFileSync(join(src, 'lib/dsacourse/load.js'), 'utf8').match(/glob\([^)]*\/grand\//g)).toEqual(["glob('../../content/dsacourse/grand/"]);
  });

  it('a build takes the answer out of a DSA grand assignment', async () => {
    const { DSA_GRAND, withoutGrandAnswer, dsaGrandPlugin } = await import('../../../../vite.config.js');
    expect(DSA_GRAND.test('/x/src/content/dsacourse/grand/dsa-ch1.json')).toBe(true);
    expect(DSA_GRAND.test('/x/src/content/jscourse/grand/js-ch1.json')).toBe(true);
    expect(dsaGrandPlugin().apply).toBe('build');
    const file = { chapter: 'dsa-ch1', finished: true, problem: { id: 'dsa-ch1-grand', prompt: 'p', tests: [{ in: '', out: 'x' }], hints: { idea: 'i' }, solution: { python: 'print("x")' }, tutorial: { steps: ['a'], why: 'w' } } };
    const out = JSON.parse(withoutGrandAnswer(JSON.stringify(file)));
    expect(out.problem).toEqual({ id: 'dsa-ch1-grand', prompt: 'p', tests: [{ in: '', out: 'x' }], hints: { idea: 'i' } });
  });
});
