// SQL course mode (PR CM4, Plan SQLP): every course coding question file in content/sqlcourse/questions/.
//   - the shape: a finished lesson ("finished": true, WRITING.md) has 10 practice problems (4 Easy, 4 Medium, 2 Hard,
//     x.y.1 to x.y.10) and exactly one assignment, last ("Assignment x.y"); the others still have the old 4 (3 practice
//     with an Easy, a Medium and a Hard, then 1 assignment). Every question has exactly 3 examples, hints, a tutorial
//     with steps, why and the full answer, and a common mistake. The display numbers follow the new lesson order and
//     the database is the chapter's (content/sqlcourse/db/chapters.json; 5.8 uses company);
//   - strict rule 2: no SQL keyword before the lesson that teaches it (the map below, by display number);
//   - the course never links to Practice > SQL (/me/practice) and never reuses a Practice problem;
//   - with the sample databases (CM2: content/sqlcourse/db/<dbId>.sql, or SQLCOURSE_DB_DIR): every solution runs and
//     gives rows, every example output is rows of that result, and the starter and the common mistake each fail at
//     least one of the 3 checks (lib/sqlcourse/checker.js).
import { createRequire } from 'node:module';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll, sameCell } from '../sql/sqlcore';
import { grade } from './checker';
import COURSE from '../../content/courses/sql/course.json';
import TOPICS from '../../content/sql/topics.json';

const require = createRequire(import.meta.url);
const FILES = import.meta.glob('../../content/sqlcourse/questions/*.json', { eager: true, import: 'default' });
const ORDER = Object.values(import.meta.glob('../../content/sqlcourse/order.json', { eager: true, import: 'default' }))[0] || null;
const CHAPTERS_JSON = Object.values(import.meta.glob('../../content/sqlcourse/db/chapters.json', { eager: true, import: 'default' }))[0] || null;

// The new lesson order (PLAN CM, PR CM3) for the 61 existing lessons: internal id -> display number. The 3 new lessons
// (1.3 Data types, 5.9 Views, 8.1 CREATE ALTER DROP TABLE) come from CM3 with their own ids; order.json, once it is in
// the app, must agree with this map.
export const NEW_ORDER = {
  'sql-1-1': '1.1', 'sql-1-2': '1.2', 'sql-1-3': '1.4', 'sql-1-4': '1.5', 'sql-1-5': '1.6', 'sql-1-6': '1.7',
  'sql-2-1': '2.1', 'sql-2-2': '2.2', 'sql-2-5': '2.3', 'sql-2-6': '2.4', 'sql-2-3': '2.5', 'sql-2-4': '2.6',
  'sql-1-7': '2.7', 'sql-7-5': '2.8', 'sql-1-8': '2.9',
  'sql-3-1': '3.1', 'sql-3-2': '3.2', 'sql-3-3': '3.3', 'sql-3-4': '3.4', 'sql-3-5': '3.5', 'sql-3-6': '3.6',
  'sql-4-1': '4.1', 'sql-4-2': '4.2', 'sql-4-3': '4.3', 'sql-4-4': '4.4', 'sql-4-5': '4.5', 'sql-4-7': '4.6',
  'sql-5-1': '5.1', 'sql-5-2': '5.2', 'sql-3-7': '5.3', 'sql-5-3': '5.4', 'sql-4-6': '5.5', 'sql-5-5': '5.6',
  'sql-5-6': '5.7', 'sql-5-4': '5.8',
  'sql-6-1': '6.1', 'sql-6-2': '6.2', 'sql-6-3': '6.3', 'sql-6-4': '6.4', 'sql-6-5': '6.5', 'sql-6-6': '6.6',
  'sql-7-1': '7.1', 'sql-4-8': '7.2', 'sql-7-2': '7.3', 'sql-7-3': '7.4', 'sql-7-4': '7.5',
  'sql-8-1': '8.2', 'sql-8-3': '8.3', 'sql-8-2': '8.4', 'sql-8-4': '8.5', 'sql-8-5': '8.6', 'sql-8-6': '8.7',
  'sql-9-1': '9.1', 'sql-9-2': '9.2', 'sql-9-3': '9.3', 'sql-9-4': '9.4',
  'sql-10-1': '10.1', 'sql-10-2': '10.2', 'sql-10-3': '10.3', 'sql-10-4': '10.4', 'sql-10-5': '10.5',
};

// Each chapter's databases (the CM2 contract; checked against chapters.json once it is in the app).
// The 3 new lessons of CM3 (1.3, 5.9, 8.1): their question files come with CM3.
const NEW_LESSONS = ['sql-1-types', 'sql-5-views', 'sql-8-ddl'];

const CHAPTER_DBS = {
  1: ['college'], 2: ['hospital'], 3: ['college', 'company'], 4: ['shop'], 5: ['bank', 'company'], 6: ['cricket'],
  7: ['food'], 8: ['company'], 9: ['shop'], 10: ['college', 'hospital', 'company', 'shop', 'bank', 'food', 'cricket'],
};

// Strict rule 2: the lesson (display number, new order) that teaches each piece of SQL. SQL fields (solution, tutorial
// answer, starter, mistake) are matched in any case; prose (prompt, hints, steps, why) only when the word is
// written in capitals as SQL, so plain-English forward mentions stay allowed.
export const TAUGHT = [
  ['SELECT', /\bSELECT\b/, '1.1'], ['FROM', /\bFROM\b/, '1.1'],
  ['ROUND', /\bROUND\s*\(/, '1.4'],
  ['ORDER BY', /\bORDER\s+BY\b/, '1.5'], ['LIMIT', /\bLIMIT\b/, '1.5'], ['DESC', /\bDESC\b/, '1.5'], ['ASC', /\bASC\b/, '1.5'],
  ['DISTINCT', /\bDISTINCT\b/, '1.6'], ['AS', /\bAS\b/, '1.7'],
  ['WHERE', /\bWHERE\b/, '2.1'], ['AND', /\bAND\b/, '2.2'], ['OR', /\bOR\b/, '2.2'],
  ['NULL', /\bNULL\b/, '2.3'], ['IS', /\bIS\b/, '2.4'],
  ['IN', /\bIN\b/, '2.5'], ['BETWEEN', /\bBETWEEN\b/, '2.5'], ['NOT', /\bNOT\b/, '2.4'], ['LIKE', /\bLIKE\b/, '2.6'],
  ['CASE', /\bCASE\b/, '2.7'], ['WHEN', /\bWHEN\b/, '2.7'], ['THEN', /\bTHEN\b/, '2.7'], ['ELSE', /\bELSE\b/, '2.7'], ['END', /\bEND\b/, '2.7'],
  ['COALESCE', /\bCOALESCE\s*\(/, '2.8'], ['NULLIF', /\bNULLIF\s*\(/, '2.8'], ['IFNULL', /\bIFNULL\s*\(/, '2.8'],
  ['JOIN', /\bJOIN\b/, '3.2'], ['ON', /\bON\b/, '3.2'], ['INNER', /\bINNER\b/, '3.2'], ['LEFT', /\bLEFT\b/, '3.3'],
  ['RIGHT', /\bRIGHT\b/, '3.5'], ['FULL', /\bFULL\b/, '3.5'],
  ['COUNT', /\bCOUNT\s*\(/, '4.1'], ['SUM', /\bSUM\s*\(/, '4.1'], ['AVG', /\bAVG\s*\(/, '4.1'], ['MIN', /\bMIN\s*\(/, '4.1'], ['MAX', /\bMAX\s*\(/, '4.1'],
  ['GROUP BY', /\bGROUP\s+BY\b/, '4.2'], ['HAVING', /\bHAVING\b/, '4.3'],
  ['subquery', /\(\s*SELECT\b/, '5.1'], ['EXISTS', /\bEXISTS\b/, '5.3'], ['WITH', /\bWITH\b/, '5.4'],
  ['UNION', /\bUNION\b/, '5.6'], ['INTERSECT', /\bINTERSECT\b/, '5.7'], ['EXCEPT', /\bEXCEPT\b/, '5.7'],
  ['RECURSIVE', /\bRECURSIVE\b/, '5.8'], ['VIEW', /\bVIEW\b/, '5.9'],
  ['OVER', /\bOVER\b/, '6.1'], ['PARTITION BY', /\bPARTITION\s+BY\b/, '6.2'],
  ['ROW_NUMBER', /\bROW_NUMBER\b/, '6.3'], ['RANK', /\bRANK\b/, '6.3'], ['DENSE_RANK', /\bDENSE_RANK\b/, '6.3'],
  ['ROWS', /\bROWS\b/, '6.5'], ['PRECEDING', /\bPRECEDING\b/, '6.5'], ['UNBOUNDED', /\bUNBOUNDED\b/, '6.5'],
  ['LAG', /\bLAG\b/, '6.6'], ['LEAD', /\bLEAD\b/, '6.6'],
  ['strftime', /\bstrftime\s*\(/i, '7.1'], ['date()', /\bdate\s*\(/i, '7.1'], ['julianday', /\bjulianday\s*\(/i, '7.3'],
  ['substr', /\bsubstr\s*\(/i, '7.4'],
  ['TRIM', /\bTRIM\s*\(/, '7.4'], ['UPPER', /\bUPPER\s*\(/, '7.4'], ['LOWER', /\bLOWER\s*\(/, '7.4'],
  ['REPLACE', /\bREPLACE\s*\(/, '7.4'], ['LENGTH', /\bLENGTH\s*\(/, '7.4'], ['INSTR', /\bINSTR\s*\(/, '7.4'],
  ['CREATE TABLE', /\bCREATE\s+TABLE\b/, '8.1'], ['ALTER', /\bALTER\b/, '8.1'], ['DROP', /\bDROP\b/, '8.1'],
  ['INSERT', /\bINSERT\b/, '8.2'], ['UPDATE', /\bUPDATE\b/, '8.2'], ['DELETE', /\bDELETE\b/, '8.2'], ['SET', /\bSET\b/, '8.2'],
  ['OR IGNORE', /\bOR\s+IGNORE\b/, '8.3'], ['PRIMARY KEY', /\bPRIMARY\s+KEY\b/, '8.3'], ['UNIQUE', /\bUNIQUE\b/, '8.3'],
  ['CHECK', /\bCHECK\b/, '8.4'], ['PRAGMA', /\bPRAGMA\b/, '8.5'], ['FOREIGN KEY', /\bFOREIGN\s+KEY\b/, '8.5'], ['ON CONFLICT', /\bON\s+CONFLICT\b/, '8.6'],
  ['BEGIN', /\bBEGIN\b/, '8.7'], ['COMMIT', /\bCOMMIT\b/, '8.7'], ['ROLLBACK', /\bROLLBACK\b/, '8.7'],
  ['CREATE INDEX', /\bCREATE\s+INDEX\b/, '9.1'], ['EXPLAIN', /\bEXPLAIN\b/, '9.1'], ['sqlite_master', /\bsqlite_master\b/i, '9.3'],
  ['OFFSET', /\bOFFSET\b/, '10.3'],
];
const rank = (display) => { const [c, n] = String(display).split('.').map(Number); return c * 100 + n; };
/** The SQL a text uses before `display`: [keyword names]. sql: match in any case; else only words in capitals. */
export function tooEarly(text, display, { sql = false } = {}) {
  const here = rank(display);
  const plain = String(text || '').replace(/'(?:[^']|'')*'/g, "''"); // the words inside text values are data
  return TAUGHT.filter(([, re, at]) => rank(at) > here && new RegExp(re.source, sql ? 'i' : '').test(sql ? plain : text)).map(([k]) => k);
}

const displayOf = (lessonId) => ORDER?.chapters?.flatMap((c) => c.lessons).find((l) => l.id === lessonId)?.display || NEW_ORDER[lessonId];
const QFILES = Object.entries(FILES).map(([path, file]) => ({ name: path.split('/').pop().replace(/\.json$/, ''), file }));
const PRACTICE_IDS = new Set(TOPICS.topics.flatMap((t) => JSON.parse(readFileSync(fileURLToPath(new URL(`../../content/sql/problems/${t.id}.json`, import.meta.url)), 'utf8')).map((p) => p.id)));
const proseOf = (q) => [q.title, q.prompt, ...q.hints, ...q.tutorial.steps, q.tutorial.why, q.mistake?.why,
  ...q.examples.map((e) => e.why)]; // example inputs and outputs are rows of data (a NULL there is a value)
const sqlOf = (q) => [q.solution, q.tutorial.answer, q.starter, q.mistake?.sql].filter(Boolean);

describe('the course coding question files', () => {
  it('has a file for each of the 61 existing lessons, in the new order', () => {
    // Works before and after CM3: course.json may already hold the 3 new lessons (their files are CM3's).
    const ids = COURSE.chapters.flatMap((ch) => ch.lessons.map((l) => l.id)).filter((id) => !NEW_LESSONS.includes(id));
    expect(ids).toHaveLength(61);
    expect(Object.keys(NEW_ORDER).sort()).toEqual([...ids].sort());
    const have = new Set(QFILES.map((x) => x.name));
    for (const id of ids) expect(have.has(id), id).toBe(true);
    expect(new Set(Object.values(NEW_ORDER)).size).toBe(61);
    // With order.json in the app, every lesson of the course (64) has a question file.
    if (ORDER) for (const l of ORDER.chapters.flatMap((c) => c.lessons)) expect(have.has(l.id), l.id).toBe(true);
  });

  it('agrees with order.json and chapters.json when they are in the app', () => {
    if (ORDER) for (const [id, d] of Object.entries(NEW_ORDER)) expect(displayOf(id), id).toBe(d);
    if (CHAPTERS_JSON) for (const [n, dbs] of Object.entries(CHAPTER_DBS)) expect(CHAPTERS_JSON[n], `chapter ${n}`).toEqual(dbs);
  });
});

describe.each(QFILES.map((x) => [x.name, x]))('%s', (name, { file }) => {
  const display = displayOf(name);
  const chapter = Number(String(display).split('.')[0]);

  it('has a place in the new order', () => {
    expect(display, `${name}: not in the new order`).toBeTruthy();
    expect(file.lesson).toBe(name);
  });

  // Every question, in either shape, has these parts.
  const parts = (q) => {
    const where = q.id;
    expect(q.id, where).toMatch(new RegExp(`^${name}-q\\d+$`));
    expect(['Easy', 'Medium', 'Hard'], where).toContain(q.level);
    for (const f of ['title', 'prompt', 'solution', 'starter']) expect(typeof q[f] === 'string' && q[f].trim().length > 0, `${where} ${f}`).toBe(true);
    expect(Array.isArray(q.tables) && q.tables.length > 0, where).toBe(true);
    for (const t of q.tables) expect(new RegExp(`\\b${t}\\b`, 'i').test(q.solution), `${where} uses ${t}`).toBe(true);
    expect(q.examples, `${where}: 3 examples`).toHaveLength(3);
    for (const e of q.examples) for (const f of ['input', 'output', 'why']) expect(typeof e[f] === 'string' && e[f].trim().length > 0, `${where} example ${f}`).toBe(true);
    expect(q.hints?.length, `${where}: hints`).toBeGreaterThanOrEqual(2);
    expect(q.tutorial?.steps?.length, `${where}: tutorial steps`).toBeGreaterThanOrEqual(2);
    expect(q.tutorial.why?.length, `${where}: tutorial why`).toBeGreaterThan(0);
    expect(q.tutorial.answer, `${where}: tutorial answer`).toBe(q.solution);
    expect(typeof q.orderMatters).toBe('boolean');
    expect(q.orderMatters, `${where}: orderMatters needs ORDER BY`).toBe(q.orderMatters ? /\bORDER\s+BY\b/i.test(q.solution) : false);
    expect(q.mistake && q.mistake.sql && q.mistake.why, `${where} mistake`).toBeTruthy();
    expect(q.starter, `${where}: the starter is not the answer`).not.toBe(q.solution);
    expect(q.mistake.sql, `${where}: the mistake is not the answer`).not.toBe(q.solution);
  };

  if (file.finished === true) {
    // Plan SQLP (WRITING.md section 5): 10 practice problems, 4 Easy, 4 Medium, 2 Hard (x.y.1 to x.y.10), then exactly
    // one assignment, last. Each message names what is missing.
    it('has 10 practice problems (4 Easy, 4 Medium, 2 Hard) and exactly one assignment, last', () => {
      const qs = file.questions;
      const practice = qs.filter((q) => q.kind === 'practice');
      const level = (l) => practice.filter((q) => q.level === l).length;
      expect({ practice: practice.length, easy: level('Easy'), medium: level('Medium'), hard: level('Hard') }, `${name}: the practice problems`)
        .toEqual({ practice: 10, easy: 4, medium: 4, hard: 2 });
      expect(qs.filter((q) => q.kind === 'assignment').length, `${name}: exactly one assignment`).toBe(1);
      expect(qs.length, `${name}: nothing but 10 practice problems and the assignment`).toBe(11);
      expect(qs.at(-1).kind, `${name}: the assignment comes last`).toBe('assignment');
      expect(qs.slice(0, 10).map((q) => q.level), `${name}: Easy, then Medium, then Hard`).toEqual([...Array(4).fill('Easy'), ...Array(4).fill('Medium'), 'Hard', 'Hard']);
      qs.slice(0, 10).forEach((q, k) => expect(q.display, q.id).toBe(`${display}.${k + 1}`));
      expect(qs.at(-1).display).toBe(`Assignment ${display}`);
      expect(new Set(qs.map((q) => q.id)).size, `${name}: ids unique`).toBe(qs.length);
      qs.forEach(parts);
    });
  } else {
    it('has 3 practice questions (Easy, Medium, Hard) and 1 assignment, each in the shared shape', () => {
      expect(file.questions).toHaveLength(4);
      file.questions.forEach((q, k) => {
        expect(q.id).toBe(`${name}-q${k + 1}`);
        expect(q.display).toBe(`${display}.${k + 1}`);
        expect(q.kind).toBe(k === 3 ? 'assignment' : 'practice');
        parts(q);
      });
      expect(file.questions.slice(0, 3).map((q) => q.level).sort()).toEqual(['Easy', 'Hard', 'Medium']);
    });
  }

  it("uses the chapter's database", () => {
    const want = display === '5.8' ? ['company'] : CHAPTER_DBS[chapter];
    expect(want, `${name} db`).toContain(file.db);
    for (const q of file.questions) expect(want, q.id).toContain(q.db);
  });

  it('uses no SQL before the lesson that teaches it (strict rule 2)', () => {
    for (const q of file.questions) {
      for (const s of sqlOf(q)) expect(tooEarly(s, display, { sql: true }), `${q.id} SQL`).toEqual([]);
      for (const p of proseOf(q)) expect(tooEarly(p, display), `${q.id} text: ${p}`).toEqual([]);
    }
  });

  it('never links to Practice > SQL or reuses a Practice problem', () => {
    const text = JSON.stringify(file);
    expect(text).not.toMatch(/\/me\/practice|practice\/sql|https?:\/\//i);
    for (const q of file.questions) expect(PRACTICE_IDS.has(q.id), q.id).toBe(false);
  });
});

// The sample databases (CM2). Until they are in the app the checks below are skipped, with a message.
const DB_DIR = process.env.SQLCOURSE_DB_DIR || fileURLToPath(new URL('../../content/sqlcourse/db/', import.meta.url));
const DB_IDS = ['college', 'hospital', 'company', 'shop', 'bank', 'food', 'cricket'];
const dbPath = (id) => `${DB_DIR.replace(/\/$/, '')}/${id}.sql`;
const HAVE_DBS = DB_IDS.every((id) => existsSync(dbPath(id)));
if (!HAVE_DBS) console.warn(`sqlcourse questions: the sample databases are not in ${DB_DIR}; solution checks skipped (they come with PR CM2).`);

describe.skipIf(!HAVE_DBS)('against the sample databases', () => {
  let SQL;
  const setups = {};
  beforeAll(async () => {
    const init = require('sql.js/dist/sql-wasm.js');
    SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
    for (const id of DB_IDS) setups[id] = readFileSync(dbPath(id), 'utf8');
  });
  const run = (dbId, sql) => { const db = new SQL.Database(); try { return runAll(db, setups[dbId], sql); } finally { db.close(); } };
  const meta = (id) => { const p = dbPath(id).replace(/\.sql$/, '.meta.json'); return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : null; };

  describe.each(QFILES.map((x) => [x.name, x]))('%s', (_, { file }) => {
    it('every solution runs and every example output is rows of its result', () => {
      for (const q of file.questions) {
        const r = run(q.db, q.solution);
        expect(r.error, `${q.id}: ${r.error}`).toBeUndefined();
        expect(r.rows.length, `${q.id} gives rows`).toBeGreaterThan(0);
        const m = meta(q.db);
        const made = [...q.solution.matchAll(/CREATE\s+(?:TABLE|VIEW)\s+(\w+)/gi)].map((x) => x[1].toLowerCase());
        if (m) for (const t of q.tables) expect([...m.tables.map((x) => x.name), ...made], `${q.id} table ${t}`).toContain(t);
        for (const e of q.examples) {
          if (file.finished === true || /^\(no rows?\)$/.test(e.output)) continue; // finished: content.test.js checks them exactly
          for (const line of e.output.split('\n')) {
            const cells = line.split(' | ').map((c) => (c === 'NULL' || c === '(empty)' ? null : c));
            const hit = r.rows.some((row) => row.length === cells.length && row.every((v, i) => sameCell(v, cells[i])));
            expect(hit, `${q.id}: example output "${line}" is not a row of the solution's result`).toBe(true);
          }
        }
      }
    });

    it('the starter and the common mistake each fail at least one check', () => {
      for (const q of file.questions) {
        const exp = run(q.db, q.solution);
        expect(grade(exp, run(q.db, q.starter), q.orderMatters).passed, `${q.id} starter`).toBeLessThan(3);
        expect(grade(exp, run(q.db, q.mistake.sql), q.orderMatters).passed, `${q.id} mistake`).toBeLessThan(3);
        expect(grade(exp, run(q.db, q.solution), q.orderMatters).score, `${q.id} solution scores 10`).toBe(10);
      }
    });
  });
});
