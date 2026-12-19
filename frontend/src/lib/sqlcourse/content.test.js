// SQL course (Plan SQLP, rule d): the checks over all course content that content/sqlcourse/WRITING.md (section 7)
// promises.
//   - the 7 databases: ids 1 to n in order (text keys unique), every table and column described, lower_snake_case
//     names, dates as YYYY-MM-DD (times HH:MM, timestamps YYYY-MM-DD HH:MM:SS), edge rows listed, a readable size,
//     and the rows copied in WRITING.md equal to the database;
//   - db/lessons.json: one database per lesson, inside the chapter's databases, and each questions file's db agrees;
//   - no two problems share a solution or a prompt (and no two in a lesson share a title);
//   - the spelling and term check over every course text (row and column, never record or field; British spelling;
//     no emojis, arrows or ticks);
//   - a finished lesson ("finished": true in its questions file): every table and column named in its steps, intro
//     card, cheat sheet, quiz and problems exists in its database; every slice table (lesson tables, intro picture) is
//     real rows of a real table; every example names rows for each table it uses and its input and output are exactly
//     what scripts/sqlcourse-examples.mjs writes (the solution run on those rows, same row order).
// The 4/4/2 + 1 shape of a finished lesson is in questions.test.js; rule 2 in rule2.test.js.
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { sameCell } from '../sql/sqlcore';
import { cellText, makeExample, pkOf, shownColumns } from './examples';
import { REAL_COLUMNS, cellText as courseCell, realColumns } from '../lessons/engine';
import { CHEAT_ROWS, cheatResults, hasParam } from './cheats';
import { buildMinutes } from './minutes';
import MINUTES from '../../content/sqlcourse/minutes.json';
import COURSE from '../../content/courses/sql/course.json';
import { nameProblems, proseNames, spellingProblems, sqlNames, textsOf } from './contentCheck';
import CHAPTERS from '../../content/sqlcourse/db/chapters.json';
import LESSON_DB from '../../content/sqlcourse/db/lessons.json';
import ORDER from '../../content/sqlcourse/order.json';

const require = createRequire(import.meta.url);
const DB_IDS = ['college', 'hospital', 'company', 'shop', 'bank', 'food', 'cricket'];
const read = (rel) => readFileSync(fileURLToPath(new URL(rel, import.meta.url)), 'utf8');
const SQLS = Object.fromEntries(DB_IDS.map((id) => [id, read(`../../content/sqlcourse/db/${id}.sql`)]));
const METAS = Object.fromEntries(DB_IDS.map((id) => [id, JSON.parse(read(`../../content/sqlcourse/db/${id}.meta.json`))]));
const WRITING = read('../../content/sqlcourse/WRITING.md');

const QUESTIONS = import.meta.glob('../../content/sqlcourse/questions/*.json', { eager: true, import: 'default' });
const COURSE_TEXT = import.meta.glob(['../../content/courses/sql/**/*.json', '../../content/sqlcourse/**/*.json'], { eager: true, import: 'default' });
const LESSONS = import.meta.glob('../../content/courses/sql/lessons/*.json', { eager: true, import: 'default' });
const INTROS = import.meta.glob('../../content/courses/sql/intros/*.json', { eager: true, import: 'default' });
const EXTRAS = import.meta.glob('../../content/courses/sql/extras/*.json', { eager: true, import: 'default' });
const GRANDS = import.meta.glob('../../content/courses/sql/grand/*.json', { eager: true, import: 'default' });
const CHQUIZZES = import.meta.glob('../../content/courses/sql/quizzes/*.json', { eager: true, import: 'default' });
const byName = (files) => Object.fromEntries(Object.entries(files).map(([p, f]) => [p.split('/').pop().replace(/\.json$/, ''), f]));
const QFILES = byName(QUESTIONS);
const LESSON_FILES = byName(LESSONS);
const INTRO_FILES = byName(INTROS);
const EXTRAS_FILES = byName(EXTRAS);
const ORDERED = ORDER.chapters.flatMap((c) => c.lessons.map((l) => ({ ...l, chapter: c.n ?? Number(String(l.display).split('.')[0]) })));
const FINISHED = Object.values(QFILES).filter((f) => f.finished === true);

let SQL;
const open = (id) => { const db = new SQL.Database(); db.exec(SQLS[id]); return db; };
const all = (db, sql) => { const r = db.exec(sql); return r.length ? r[0] : { columns: [], values: [] }; };
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});

describe.each(DB_IDS)('the %s database', (id) => {
  const meta = METAS[id];

  it('describes itself, every table and every column, and lists its edge rows', () => {
    expect(meta.description?.trim(), id).toBeTruthy();
    expect(Array.isArray(meta.edgeRows) && meta.edgeRows.length > 0, `${id} edgeRows`).toBe(true);
    const names = meta.tables.map((t) => t.name);
    for (const e of meta.edgeRows) expect(names, `edge row "${e}" starts with its table`).toContain(e.split(':')[0]);
    for (const t of meta.tables) {
      expect(t.description?.trim(), `${id}.${t.name}`).toBeTruthy();
      expect(t.name, 'lower_snake_case').toMatch(/^[a-z][a-z0-9_]*$/);
      for (const c of t.columns) {
        expect(c.description?.trim(), `${id}.${t.name}.${c.name}`).toBeTruthy();
        expect(c.name, 'lower_snake_case').toMatch(/^[a-z][a-z0-9_]*$/);
      }
    }
  });

  it('numbers its rows from 1 with no gaps, in order; text keys are unique; a readable size', () => {
    const db = open(id);
    try {
      for (const t of meta.tables) {
        const pk = pkOf(meta, t.name);
        const ids = all(db, `SELECT ${pk} FROM ${t.name} ORDER BY rowid`).values.map((r) => r[0]);
        expect(ids.length, `${t.name}: 4 to 30 rows`).toBeGreaterThanOrEqual(4);
        expect(ids.length, `${t.name}: 4 to 30 rows`).toBeLessThanOrEqual(30);
        const type = t.columns.find((c) => c.name === pk).type;
        if (type === 'INTEGER') expect(ids, `${t.name}.${pk}`).toEqual(ids.map((_, i) => i + 1));
        else {
          expect(new Set(ids).size, `${t.name}.${pk} unique`).toBe(ids.length);
          expect(ids.every((v) => v != null && String(v).trim() === String(v)), `${t.name}.${pk} set`).toBe(true);
        }
      }
    } finally { db.close(); }
  });

  it('writes dates as YYYY-MM-DD, times as HH:MM and timestamps as YYYY-MM-DD HH:MM:SS', () => {
    const db = open(id);
    try {
      for (const t of meta.tables) {
        for (const c of t.columns) {
          const re = c.name.endsWith('_on') ? /^\d{4}-\d{2}-\d{2}$/ : c.name.endsWith('_at') ? /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/
            : c.name.endsWith('_time') ? /^\d{2}:\d{2}$/ : null;
          if (!re) continue;
          for (const [v] of all(db, `SELECT ${c.name} FROM ${t.name} WHERE ${c.name} IS NOT NULL`).values) expect(String(v), `${t.name}.${c.name}`).toMatch(re);
          const bad = all(db, `SELECT ${c.name} FROM ${t.name} WHERE ${c.name} IS NOT NULL AND date(${c.name}) IS NULL AND ${c.name} NOT GLOB '[0-9][0-9]:[0-9][0-9]'`).values;
          expect(bad, `${t.name}.${c.name}: a real date`).toEqual([]);
        }
      }
    } finally { db.close(); }
  });

  it('matches the rows WRITING.md copies', () => {
    const start = WRITING.indexOf(`(\`${id}\`)`);
    expect(start, `WRITING.md has a section for ${id}`).toBeGreaterThan(0);
    const next = WRITING.indexOf('\n### ', start);
    const part = WRITING.slice(start, next < 0 ? undefined : next);
    const blocks = [...part.matchAll(/^`(\w+)` \(([^)]*)\):\n\n```\n([\s\S]*?)\n```/gm)];
    expect(blocks.length, `${id}: copied tables`).toBeGreaterThan(0);
    const db = open(id);
    try {
      for (const [, table, cols, body] of blocks) {
        const r = all(db, `SELECT ${cols} FROM ${table} ORDER BY rowid`);
        const real = realColumns(r.columns, r.values);
        expect(body.split('\n'), `WRITING.md ${id}.${table}`).toEqual(r.values.map((row) => row.map((v, j) => cellText(v, real[j])).join(' | ')));
      }
    } finally { db.close(); }
  });
});

describe('the columns an example shows', () => {
  const m = METAS.company;
  it('every column when the solution selects * from that table', () => {
    expect(shownColumns(m, 'employees', 'SELECT * FROM employees;')).toEqual(m.tables.find((t) => t.name === 'employees').columns.map((c) => c.name));
  });
  it('only the key and the named columns when the * is on a new table', () => {
    const sql = "CREATE TABLE hyd AS SELECT employee_id, name FROM employees WHERE city = 'Hyderabad';\nSELECT * FROM hyd;";
    expect(shownColumns(m, 'employees', sql)).toEqual(['employee_id', 'name', 'city']);
    expect(shownColumns(m, 'employees', 'SELECT name, salary * 12 FROM employees')).not.toContain('email');
  });
});

describe('the course number rule (lib/lessons/engine.js cellText)', () => {
  it('knows every REAL column of the 7 databases, and no other column has one of those names', () => {
    const real = new Set();
    const other = new Set();
    for (const id of DB_IDS) for (const t of METAS[id].tables) for (const c of t.columns) (c.type === 'REAL' ? real : other).add(c.name);
    expect([...real].sort()).toEqual([...REAL_COLUMNS].sort());
    expect(REAL_COLUMNS.filter((c) => other.has(c))).toEqual([]);
  });

  it('shows a whole number in a REAL column as SQLite prints it (9.0), the rest as it is', () => {
    const db = open('college');
    try {
      const r = all(db, "SELECT name, cgpa, year FROM students WHERE cgpa IN (9.0, 9.4) ORDER BY cgpa DESC");
      const real = realColumns(r.columns, r.values);
      expect(real).toEqual([false, true, false]);
      expect(r.values.map((row) => row.map((v, j) => courseCell(v, real[j])))).toEqual([['Lakshmi Devi', '9.4', '3'], ['Anjali Nair', '9.0', '3']]);
      // SQLite itself keeps the decimal: what the course shows is what SQLite prints
      expect(all(db, "SELECT CAST(cgpa AS TEXT) FROM students WHERE name = 'Anjali Nair'").values[0][0]).toBe('9.0');
    } finally { db.close(); }
  });
});

// Every cheat sheet query's result: the rows SQLite gives on the lesson's database, in order (lib/sqlcourse/cheats.js).
describe.each(ORDERED.map((l) => [l.id, l]))('the cheat sheet of %s', (id, l) => {
  it('shows under each query exactly the rows it returns on the lesson database', () => {
    const sheet = EXTRAS_FILES[id]?.cheatSheet;
    expect(sheet?.syntax?.length, `${id}: a cheat sheet`).toBeGreaterThan(0);
    const want = cheatResults(SQL, SQLS[LESSON_DB[id]], sheet.syntax);
    sheet.syntax.forEach((s, k) => {
      const where = `${id} (${l.display}) cheat sheet query ${k + 1}: run node scripts/sqlcourse-cheats.mjs ${id}`;
      if (!want[k]) { expect(s.result, where).toBeUndefined(); return; }
      expect(s.result, where).toEqual(want[k]);
      expect(s.result.total, where).toBeLessThanOrEqual(CHEAT_ROWS); // every row is shown
    });
  });
});

describe('the cheat sheet results', () => {
  it('1.5 The top three: the three highest cgpas, highest first (not every student)', () => {
    const top = EXTRAS_FILES['sql-1-4'].cheatSheet.syntax.find((s) => s.note === 'The top three.');
    expect(top.result.columns).toEqual(['name', 'cgpa']);
    expect(top.result.total).toBe(3);
    const db = open('college');
    try {
      expect(top.result.rows).toEqual(all(db, 'SELECT name, cgpa FROM students ORDER BY cgpa DESC').values.slice(0, 3));
    } finally { db.close(); }
    const cg = top.result.rows.map((r) => r[1]);
    expect(cg).toEqual([...cg].sort((a, b) => b - a));
  });

  it('gives no result to a query with a ? an app would fill in, or to a fragment', () => {
    expect(hasParam('SELECT name FROM students WHERE name = ?;')).toBe(true);
    expect(hasParam("SELECT 'who?' FROM students; -- why?")).toBe(false);
    const sheet = EXTRAS_FILES['sql-10-1'].cheatSheet.syntax;
    expect(sheet.find((s) => s.code.includes('= ?')).result).toBeUndefined();
    expect(EXTRAS_FILES['sql-1-1'].cheatSheet.syntax.find((s) => s.code.includes('...')).result).toBeUndefined();
  });

  it('most queries show their rows (at least 120 of them)', () => {
    const n = ORDERED.reduce((a, l) => a + (EXTRAS_FILES[l.id]?.cheatSheet?.syntax || []).filter((s) => s.result).length, 0);
    expect(n).toBeGreaterThanOrEqual(120);
  });
});

describe('the course times (lib/sqlcourse/minutes.js)', () => {
  it('content/sqlcourse/minutes.json is what the content gives (run node scripts/sqlcourse-minutes.mjs)', () => {
    const files = { extras: EXTRAS_FILES, questions: QFILES, grand: byName(GRANDS), quiz: byName(CHQUIZZES) };
    expect(MINUTES).toEqual(buildMinutes(ORDER, COURSE, (kind, id) => files[kind][id] || null));
    expect(Object.keys(MINUTES.lessons).sort()).toEqual(ORDERED.map((l) => l.id).sort());
    expect(Object.keys(MINUTES.chapters).map(Number).sort((a, b) => a - b)).toEqual(ORDER.chapters.map((c) => c.n));
  });
});

describe('one database per lesson', () => {
  it('db/lessons.json names one database for every lesson of the course, inside its chapter', () => {
    const map = Object.fromEntries(Object.entries(LESSON_DB).filter(([k]) => !k.startsWith('_')));
    expect(Object.keys(map).sort()).toEqual(ORDERED.map((l) => l.id).sort());
    for (const l of ORDERED) {
      const chapter = Number(String(l.display).split('.')[0]);
      expect(CHAPTERS[chapter], `${l.id} (${l.display}) uses ${map[l.id]}`).toContain(map[l.id]);
    }
  });

  it("every questions file names its lesson's database", () => {
    for (const [name, f] of Object.entries(QFILES)) {
      expect(f.db, `${name}: db`).toBe(LESSON_DB[name]);
      if (f.finished === true) for (const q of f.questions) expect(q.db, q.id).toBe(f.db);
    }
  });
});

describe('the problems', () => {
  const norm = (s) => String(s || '').toLowerCase().replace(/\s+/g, ' ').replace(/\s*([(),;=<>])\s*/g, '$1').replace(/;+$/, '').trim();
  const qs = Object.values(QFILES).flatMap((f) => f.questions.map((q) => ({ ...q, lesson: f.lesson })));

  it('no two problems share a solution or a prompt', () => {
    for (const key of ['solution', 'prompt']) {
      const seen = new Map();
      for (const q of qs) {
        const k = norm(q[key]);
        expect(seen.get(k), `${q.id} has the same ${key} as ${seen.get(k)}`).toBeUndefined();
        seen.set(k, q.id);
      }
    }
  });

  it('no two problems of a lesson share a title', () => {
    for (const f of Object.values(QFILES)) {
      const titles = f.questions.map((q) => norm(q.title));
      expect(new Set(titles).size, `${f.lesson} titles`).toBe(titles.length);
    }
  });
});

describe('the spelling and term check', () => {
  it('knows what it looks for', () => {
    expect(spellingProblems('Each record has a field.')).toHaveLength(2);
    expect(spellingProblems('the favorite color, analyzed and canceled')).toHaveLength(4);
    expect(spellingProblems('EXPLAIN ANALYZE runs the query; we practise; a practice problem; it was recorded')).toEqual([]);
    expect(spellingProblems('first \u2192 then')).toHaveLength(1);
  });

  it('finds nothing in the course text', () => {
    const out = [];
    for (const [path, file] of Object.entries(COURSE_TEXT)) {
      for (const t of textsOf(file)) for (const p of spellingProblems(t.text)) out.push(`${path.replace('../../content/', '')}${t.path}: ${p}`);
    }
    for (const id of DB_IDS) {
      for (const t of textsOf(METAS[id])) for (const p of spellingProblems(t.text)) out.push(`db/${id}.meta.json${t.path}: ${p}`);
    }
    expect(out).toEqual([]);
  });
});

describe('the name check', () => {
  const meta = METAS.college;
  it('knows tables, columns, aliases and names a query makes up', () => {
    const ok = [
      { path: 'a', sql: true, text: 'SELECT s.name, d.name AS department\nFROM students s\nJOIN departments d ON d.dept = s.dept;' },
      { path: 'b', sql: true, text: 'WITH top AS (SELECT student_id FROM marks) SELECT top.student_id FROM top;' },
      { path: 'c', sql: false, text: 'Join `students` to `departments` on students.dept; dept_id is not here but `department` is an alias.' },
      { path: 'd', sql: true, text: 'SELECT ROW_NUMBER() OVER (ORDER BY cgpa) AS rn FROM students, marks m;' },
    ];
    expect(nameProblems(meta, ok)).toEqual(['c: no table or column dept_id in college']);
    const bad = [
      { path: 'x', sql: true, text: 'SELECT s.id FROM students s JOIN submissions x ON x.student_id = s.student_id;' },
      { path: 'y', sql: false, text: 'Use `title` from courses.title and submissions.student_id.' },
    ];
    expect(nameProblems(meta, bad)).toEqual([
      'x: no table submissions in college',
      'x: s.id: no such column in students',
      'y: courses has no column title',
      'y: submissions.student_id: submissions is not a table of college or an alias',
      'y: no table or column title in college',
    ]);
    expect(sqlNames("SELECT 'a.b_c' FROM t").pairs).toEqual([]);
    expect(proseNames('Write to asha.reddy@college.in').pairs).toEqual([]);
  });
});

// A finished lesson's own texts: steps, intro card, cheat sheet, quiz and problems (the slice tables apart, checked as
// rows below; example input and output are data).
function lessonTexts(name, file) {
  const texts = [];
  const lesson = LESSON_FILES[name];
  if (lesson) texts.push(...textsOf({ ...lesson, tables: undefined, practice: undefined, video: undefined }, 'lesson'));
  const intro = INTRO_FILES[name];
  if (intro) texts.push(...textsOf({ ...intro, picture: intro.picture && { ...intro.picture, tables: undefined } }, 'intro'));
  const ex = EXTRAS_FILES[name];
  // a cheat sheet query's result is data (the rows SQLite gives), not text
  if (ex) texts.push(...textsOf({ cheatSheet: { ...ex.cheatSheet, syntax: ex.cheatSheet.syntax?.map(({ result: _result, ...x }) => x) }, quiz: ex.quiz }, 'extras'));
  texts.push(...textsOf(file.questions.map((q) => ({ ...q, examples: q.examples.map((e) => ({ why: e.why })) })), 'problems'));
  return texts;
}

const slicesOf = (name) => [
  ...(LESSON_FILES[name]?.tables || []).map((t) => ['lesson', t]),
  ...(INTRO_FILES[name]?.picture?.tables || []).map((t) => ['intro', t]),
];

describe.skipIf(!FINISHED.length).each(FINISHED.map((f) => [f.lesson, f]))('finished lesson %s', (name, file) => {
  const meta = METAS[file.db];

  it('names only tables and columns its database has', () => {
    expect(nameProblems(meta, lessonTexts(name, file), file.names || [])).toEqual([]);
    for (const q of file.questions) for (const t of q.tables) expect(meta.tables.map((x) => x.name).concat(file.names || []), `${q.id} tables`).toContain(t);
  });

  it('shows real rows of real tables in its slices', () => {
    const db = open(file.db);
    try {
      for (const [where, t] of slicesOf(name)) {
        const real = meta.tables.find((x) => x.name === t.name);
        if (!real && (file.names || []).includes(t.name)) continue; // a table the lesson makes (8.1)
        expect(real, `${where} slice ${t.name}: a table of ${file.db}`).toBeTruthy();
        for (const [c, type] of t.columns) {
          const col = real.columns.find((x) => x.name === c);
          expect(col, `${where} slice ${t.name}: column ${c}`).toBeTruthy();
          expect(String(type).toUpperCase(), `${where} slice ${t.name}.${c} type`).toBe(col.type);
        }
        const rows = all(db, `SELECT ${t.columns.map((c) => c[0]).join(', ')} FROM ${t.name}`).values;
        for (const row of t.rows) {
          const hit = rows.some((r) => r.every((v, i) => sameCell(v, row[i] == null ? null : String(row[i]))));
          expect(hit, `${where} slice ${t.name}: ${JSON.stringify(row)} is a row of ${file.db}.${t.name}`).toBe(true);
        }
      }
    } finally { db.close(); }
  });

  it('has examples made from named rows, exactly as the script writes them', () => {
    for (const q of file.questions) {
      let shown = 0;
      q.examples.forEach((ex, k) => {
        const where = `${q.id} example ${k + 1}`;
        expect(ex.rows && typeof ex.rows === 'object', `${where}: rows`).toBe(true);
        expect(Object.keys(ex.rows).sort(), `${where}: rows for every table in tables`).toEqual([...q.tables].sort());
        const db = open(file.db);
        try {
          for (const [t, ids] of Object.entries(ex.rows)) {
            const pk = pkOf(meta, t);
            const have = new Set(all(db, `SELECT ${pk} FROM ${t}`).values.map((r) => String(r[0])));
            for (const v of ids) expect(have.has(String(v)), `${where}: ${t} has no row ${v}`).toBe(true);
          }
        } finally { db.close(); }
        const made = makeExample(SQL, SQLS[file.db], meta, q, ex);
        expect(made.error, `${where}: ${made.error}`).toBeUndefined();
        expect(ex.input, `${where} input: run node scripts/sqlcourse-examples.mjs ${name}`).toBe(made.input);
        expect(ex.output, `${where} output: run node scripts/sqlcourse-examples.mjs ${name}`).toBe(made.output);
        if (made.output.split('\n')[1] !== '(no rows)') shown += 1;
      });
      expect(shown, `${q.id}: at least one example has result rows`).toBeGreaterThan(0);
    }
  });
});

it('reports the lessons still to finish', () => {
  const left = ORDERED.filter((l) => QFILES[l.id]?.finished !== true).map((l) => l.display);
  if (left.length) console.info(`SQL course: ${ORDERED.length - left.length} of ${ORDERED.length} lessons finished; still to do: ${left.join(', ')}`);
  expect(left.length + FINISHED.length).toBe(ORDERED.length);
});
