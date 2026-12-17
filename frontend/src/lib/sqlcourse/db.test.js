// SQL course (PR CM2): the 7 sample databases. Every .sql builds in SQLite (sql.js, the engine the browser uses) with
// foreign keys on and every key resolving; every meta table, column, type and key matches the real schema; every link
// is a real foreign key; chapters.json covers chapters 1-10 with known databases; the data has what the lessons need
// (NULL discharged_on, a manager chain at least 4 deep, timestamps that date functions read); Reset DB (makeSandbox)
// brings back the sample rows; the diagram layout (the mock's style) keeps boxes, lines and verb diamonds apart.
import { createRequire } from 'node:module';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import CHAPTERS from '../../content/sqlcourse/db/chapters.json';
import { DB_IDS, DB_TITLES, dbsForChapter, freshSql, loadDb, loadMeta, makeSandbox, tableLinks } from './db';
import { SHOW_SCALE, drawOrder, erLayout } from './erLayout';

const require = createRequire(import.meta.url);
const DIR = join(__dirname, '../../content/sqlcourse/db');
let SQL;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});

const text = (id) => readFileSync(join(DIR, `${id}.sql`), 'utf8');
const meta = (id) => JSON.parse(readFileSync(join(DIR, `${id}.meta.json`), 'utf8'));
const open = (id) => { const db = new SQL.Database(); db.exec('PRAGMA foreign_keys = ON'); db.exec(text(id)); return db; };
const all = (db, sql) => { const r = db.exec(sql); return r.length ? r[0].values : []; };
const one = (db, sql) => all(db, sql)[0]?.[0];

describe('the sample database files', () => {
  it('has exactly the 7 databases, each a .sql and a .meta.json', () => {
    const files = readdirSync(DIR).sort();
    expect(files.filter((f) => f.endsWith('.sql')).map((f) => f.slice(0, -4)).sort()).toEqual([...DB_IDS].sort());
    expect(files.filter((f) => f.endsWith('.meta.json')).map((f) => f.slice(0, -10)).sort()).toEqual([...DB_IDS].sort());
  });

  it.each(DB_IDS)('%s builds in SQLite with every foreign key resolving and rows in every table', (id) => {
    const db = open(id);
    expect(all(db, 'PRAGMA foreign_key_check')).toEqual([]);
    for (const t of meta(id).tables) expect(one(db, `SELECT COUNT(*) FROM ${t.name}`), t.name).toBeGreaterThan(0);
    db.close();
  });

  it.each(DB_IDS)('%s meta matches the real schema: tables, columns, types, primary and foreign keys', (id) => {
    const db = open(id);
    const m = meta(id);
    expect(m.id).toBe(id);
    expect(m.title).toBe(DB_TITLES[id]);
    expect(m.description.length).toBeGreaterThan(20);
    expect(m.rules.length).toBeGreaterThanOrEqual(3);
    const real = all(db, "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name").map((r) => r[0]);
    expect(m.tables.map((t) => t.name).sort()).toEqual(real);
    for (const t of m.tables) {
      const info = all(db, `SELECT name, type, pk FROM pragma_table_info('${t.name}')`);
      expect(t.columns.map((c) => [c.name, c.type, c.pk ? 1 : 0]), t.name).toEqual(info);
      const fks = all(db, `SELECT "from", "table", "to" FROM pragma_foreign_key_list('${t.name}')`).map(([c, ft, fc]) => [c, `${ft}.${fc}`]).sort();
      expect(t.columns.filter((c) => c.fk).map((c) => [c.name, c.fk]).sort(), t.name).toEqual(fks);
    }
    db.close();
  });

  it.each(DB_IDS)('%s links are exactly its foreign keys, and each one points at a real column', (id) => {
    const m = meta(id);
    const cols = new Set(m.tables.flatMap((t) => t.columns.map((c) => `${t.name}.${c.name}`)));
    const fromCols = m.tables.flatMap((t) => t.columns.filter((c) => c.fk).map((c) => `${t.name}.${c.name}>${c.fk}`)).sort();
    expect(m.links.map((l) => `${l.from}>${l.to}`).sort()).toEqual(fromCols);
    for (const l of m.links) { expect(cols.has(l.from), l.from).toBe(true); expect(cols.has(l.to), l.to).toBe(true); }
    // every table is linked to at least one other, so a JOIN can reach it
    for (const t of m.tables) expect(m.links.some((l) => l.from.startsWith(`${t.name}.`) || l.to.startsWith(`${t.name}.`)), t.name).toBe(true);
  });

  it('keeps every table small enough to read in Show tables, with enough rows for JOIN, GROUP BY and windows', () => {
    // Plan SQLP rule (a): about 6 to 25 rows per table (scores, one row per player per match, has 30)
    for (const id of DB_IDS) {
      const db = open(id);
      for (const t of meta(id).tables) {
        const n = one(db, `SELECT COUNT(*) FROM ${t.name}`);
        expect(n, `${id}.${t.name}`).toBeGreaterThanOrEqual(4);
        expect(n, `${id}.${t.name}`).toBeLessThanOrEqual(30);
      }
      db.close();
    }
  });

  it('has what the lessons need in the data', () => {
    const college = open('college');
    expect(all(college, 'SELECT name, dept FROM students LIMIT 1')[0]).toHaveLength(2); // the Start here first query
    expect(one(college, 'SELECT COUNT(*) FROM departments d WHERE NOT EXISTS (SELECT 1 FROM students s WHERE s.dept = d.dept)')).toBeGreaterThan(0);
    const hospital = open('hospital');
    expect(one(hospital, 'SELECT COUNT(*) FROM admissions WHERE discharged_on IS NULL')).toBeGreaterThanOrEqual(3);
    expect(one(hospital, 'SELECT COUNT(*) FROM admissions WHERE discharged_on IS NOT NULL')).toBeGreaterThanOrEqual(8);
    const company = open('company');
    const depth = one(company, 'WITH RECURSIVE chain(id, lvl) AS (SELECT employee_id, 1 FROM employees WHERE manager_id IS NULL UNION ALL SELECT e.employee_id, lvl + 1 FROM employees e JOIN chain ON e.manager_id = chain.id) SELECT MAX(lvl) FROM chain');
    expect(depth).toBeGreaterThanOrEqual(4);
    expect(one(company, 'SELECT COUNT(*) FROM employees WHERE manager_id IS NULL')).toBe(1);
    expect(one(company, 'SELECT COUNT(*) FROM salaries WHERE ends_on IS NULL')).toBe(one(company, 'SELECT COUNT(*) FROM employees'));
    const food = open('food');
    expect(one(food, "SELECT COUNT(*) FROM deliveries WHERE datetime(placed_at) IS NULL")).toBe(0);
    expect(one(food, "SELECT COUNT(*) FROM deliveries WHERE delivered_at IS NOT NULL AND delivered_at <= placed_at")).toBe(0);
    expect(one(food, "SELECT COUNT(*) FROM deliveries WHERE status = 'Cancelled' AND delivered_at IS NULL AND rider_id IS NULL")).toBeGreaterThan(0);
    const shop = open('shop');
    expect(one(shop, 'SELECT COUNT(*) FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders)')).toBeGreaterThan(0);
    expect(one(shop, 'SELECT COUNT(*) FROM products WHERE product_id NOT IN (SELECT product_id FROM order_items)')).toBeGreaterThan(0);
    const cricket = open('cricket');
    expect(one(cricket, 'SELECT COUNT(*) FROM matches WHERE winner_id IS NULL')).toBeGreaterThan(0);
    expect(one(cricket, 'SELECT COUNT(DISTINCT match_id) FROM scores')).toBeGreaterThanOrEqual(5);
    [college, hospital, company, food, shop, cricket].forEach((d) => d.close());
  });
});

describe('chapters.json', () => {
  it('is the shared contract: chapters 1-10, each with known databases', () => {
    expect(CHAPTERS).toEqual({
      1: ['college'], 2: ['hospital'], 3: ['college', 'company'], 4: ['shop'], 5: ['bank', 'company'], 6: ['cricket'],
      7: ['food'], 8: ['company'], 9: ['shop'], 10: ['college', 'hospital', 'company', 'shop', 'bank', 'food', 'cricket'],
    });
    for (let n = 1; n <= 10; n += 1) {
      expect(dbsForChapter(n).length, `chapter ${n}`).toBeGreaterThan(0);
      for (const id of dbsForChapter(n)) expect(DB_IDS).toContain(id);
    }
    expect(dbsForChapter(11)).toEqual([]);
    expect(dbsForChapter('3')).toEqual(['college', 'company']);
    expect(new Set(Object.values(CHAPTERS).flat())).toEqual(new Set(DB_IDS));
  });
});

describe('the loader', () => {
  it('loads a database lazily as { sql, meta }', async () => {
    const { sql, meta: m } = await loadDb('hospital');
    expect(sql).toBe(text('hospital'));
    expect(m).toEqual(meta('hospital'));
    expect(await loadMeta('bank')).toEqual(meta('bank'));
    await expect(loadDb('nope')).rejects.toThrow(/No sample database/);
  });

  it('Reset DB: a sandbox keeps changes until reset, and the fresh copy is the sample data', async () => {
    const box = makeSandbox('company');
    const count = async () => { const db = new SQL.Database(); db.exec(await box.setup()); const n = one(db, 'SELECT COUNT(*) FROM project_members'); db.close(); return n; };
    const start = await count();
    const seen = [];
    box.onChange((v) => seen.push(v));
    box.keep('DELETE FROM project_members WHERE project_id = 1');
    box.keep('  ');
    expect(box.changed).toBe(true);
    expect(await count()).toBeLessThan(start);
    box.reset();
    expect(box.changed).toBe(false);
    expect(await count()).toBe(start);
    expect(seen).toEqual([1, 0]);
    expect(await freshSql('company')).toBe(text('company'));
  });
});

describe('the diagram layout', () => {
  // does the segment p-q pass through box b (shrunk by 1 px so touching an edge does not count)?
  const crosses = (p, q, b) => {
    const x0 = b.x + 1; const x1 = b.x + b.w - 1; const y0 = b.y + 1; const y1 = b.y + b.h - 1;
    let t0 = 0; let t1 = 1;
    const dx = q.x - p.x; const dy = q.y - p.y;
    for (const [pp, qq] of [[-dx, p.x - x0], [dx, x1 - p.x], [-dy, p.y - y0], [dy, y1 - p.y]]) {
      if (pp === 0) { if (qq < 0) return false; } else {
        const r = qq / pp;
        if (pp < 0) t0 = Math.max(t0, r); else t1 = Math.min(t1, r);
        if (t0 > t1) return false;
      }
    }
    return true;
  };
  const ends = (path) => { const n = path.match(/-?[\d.]+/g).map(Number); return [{ x: n[0], y: n[1] }, { x: n[n.length - 2], y: n[n.length - 1] }]; };

  it.each(DB_IDS)('%s: every table has its own place and every link a short verb', (id) => {
    const m = meta(id);
    expect(Object.keys(m.layout).sort()).toEqual(m.tables.map((t) => t.name).sort());
    const spots = Object.values(m.layout).map((p) => p.join(','));
    expect(new Set(spots).size).toBe(spots.length);
    for (const l of m.links) expect(l.verb, l.from).toMatch(/^[a-z]{2,7}$/);
  });

  it.each(DB_IDS)('%s: boxes fit the drawing and never overlap; lines and diamonds never cross another box', (id) => {
    const m = meta(id);
    const lay = erLayout(m);
    expect(lay.boxes.map((b) => b.name).sort()).toEqual(m.tables.map((t) => t.name).sort());
    for (const b of lay.boxes) {
      expect(b.x).toBeGreaterThanOrEqual(0); expect(b.y).toBeGreaterThanOrEqual(0);
      expect(b.x + b.w).toBeLessThanOrEqual(lay.width); expect(b.y + b.h).toBeLessThanOrEqual(lay.height);
    }
    for (const a of lay.boxes) for (const b of lay.boxes) {
      if (a === b) continue;
      const apart = a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
      expect(apart, `${a.name} / ${b.name}`).toBe(true);
    }
    expect(lay.lines).toHaveLength(tableLinks(m).length);
    for (const l of lay.lines) {
      expect(l.path).toMatch(/^M[\d.]+ [\d.]+ [LC]/);
      expect(l.verb).toBeTruthy();
      const dia = { x: l.mid.x - l.half, y: l.mid.y - 13, w: l.half * 2, h: 26 };
      expect(dia.x).toBeGreaterThanOrEqual(0); expect(dia.y).toBeGreaterThanOrEqual(0);
      expect(dia.x + dia.w).toBeLessThanOrEqual(lay.width);
      for (const b of lay.boxes) {
        const apart = dia.x + dia.w <= b.x || b.x + b.w <= dia.x || dia.y + dia.h <= b.y || b.y + b.h <= dia.y;
        expect(apart, `${l.from}>${l.to} diamond / ${b.name}`).toBe(true);
        if (!l.self && b.name !== l.from && b.name !== l.to) expect(crosses(...ends(l.path), b), `${l.from}>${l.to} / ${b.name}`).toBe(false);
      }
    }
  });

  it('is compact like the mock: College shows in about 270 x 115', () => {
    const lay = erLayout(meta('college'));
    expect(lay.width * SHOW_SCALE).toBeLessThanOrEqual(400);
    expect(lay.height * SHOW_SCALE).toBeLessThanOrEqual(130);
    expect(lay.lines.filter((l) => /^M([\d.]+) ([\d.]+) L(\1 |[\d.]+ \2$)/.test(l.path))).toHaveLength(4); // all straight across or down
  });

  it('draws tables row by row from the layout, and a table linked to itself as a loop with its verb', () => {
    const order = drawOrder(meta('shop'));
    expect(order).toEqual(['customers', 'orders', 'order_items', 'products']);
    const self = erLayout(meta('company')).lines.find((l) => l.self);
    expect(self).toMatchObject({ from: 'employees', to: 'employees', cols: [['manager_id', 'employee_id']], verb: 'manages' });
    expect(self.path).toMatch(/ C/);
  });
});
