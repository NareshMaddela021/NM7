// The PostgreSQL and Pandas model answers (content/sql/dialects/<topic>.json, built and fully checked against SQLite by
// scripts/sql/build_dialects.py): one per problem, solve() takes the problem's tables, and every PostgreSQL answer
// runs in PGlite on every run and gives as many rows and columns as the SQLite answer.
import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { PGlite, types } from '@electric-sql/pglite';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { runAll } from '../../lib/sql/sqlcore';
import { setupsFor } from '../../lib/sql/index';
import { pgSetupsFor } from '../../lib/sql/dialects';
import { PG_TIMESTAMPS, pgParsers, pgRunAll } from '../../lib/sql/pgcore';

const require = createRequire(import.meta.url);
const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), 'utf8'));
const ls = (d) => { try { return readdirSync(join(here, d)).filter((f) => f.endsWith('.json')); } catch { return []; } };
const topics = ls('dialects').map((f) => f.replace(/\.json$/, ''));

let SQL; let pg;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
  pg = await PGlite.create();
}, 60_000);
afterAll(async () => { await pg?.close(); });
const sqlite = (setup, sql, after) => { const db = new SQL.Database(); try { return runAll(db, setup, sql, after); } finally { db.close(); } };

it('has dialect answers only for topics that exist', () => {
  const have = new Set(ls('problems').map((f) => f.replace(/\.json$/, '')));
  for (const t of topics) expect(have.has(t), t).toBe(true);
});

it('keeps date-and-time columns in PG_TIMESTAMPS', () => {
  for (const f of ls('datasets')) {
    const ds = read(`datasets/${f}`);
    for (const col of PG_TIMESTAMPS) {
      if (!new RegExp(`\\b${col}\\s+TEXT\\b`).test(ds.schema || '')) continue;
      expect(/\d{4}-\d\d-\d\d \d\d:\d\d/.test(ds.visible), `${f} ${col}`).toBe(true);
    }
  }
});

describe.each(topics.map((t) => [t]))('SQL dialects %s', (topic) => {
  const list = read(`problems/${topic}.json`);
  const answers = read(`dialects/${topic}.json`);

  it('has a PostgreSQL and a Pandas answer for every problem', () => {
    expect(Object.keys(answers).sort()).toEqual(list.map((p) => p.id).sort());
    for (const p of list) {
      const a = answers[p.id];
      expect(a.postgres?.trim(), p.id).toBeTruthy();
      const sig = /^def solve\(([^)]*)\):/m.exec(a.pandas || '');
      expect(sig?.[1].split(',').map((s) => s.trim()), p.id).toEqual(p.tables);
    }
  });

  it('runs every PostgreSQL answer on every run with the shape of the SQLite answer', async () => {
    for (const p of list) {
      const ds = read(`datasets/${p.dataset}.json`);
      const lite = setupsFor(p, ds, 'submit');
      const pgs = pgSetupsFor(p, ds, 'submit', answers[p.id].pgChecks);
      for (let k = 0; k < lite.length; k += 1) {
        const want = sqlite(lite[k], p.answer, p.after);
        const got = await pgRunAll(pg, pgs[k], answers[p.id].postgres, p.after, { parsers: pgParsers(types) });
        expect(got.error, `${p.id} run ${k}`).toBeFalsy();
        expect([got.columns.length, got.rows.length], `${p.id} run ${k}`).toEqual([want.columns.length, want.rows.length]);
      }
    }
  }, 120_000);
});
