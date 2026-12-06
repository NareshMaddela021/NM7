// Every SQL Practice topic file in the app: complete pages, and every model answer is Accepted by the app's own check
// (sql.js) on the visible rows and on every hidden run. Topics not written yet are skipped.
import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll } from '../../lib/sql/sqlcore';
import { judgeRuns, setupsFor } from '../../lib/sql/index';
import TOPICS from './topics.json';

const require = createRequire(import.meta.url);
const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), 'utf8'));
const files = (() => { try { return readdirSync(join(here, 'problems')).filter((f) => f.endsWith('.json')); } catch { return []; } })();
const BANNED = /leetcode|hackerrank|geeksforgeeks|interviewbit|stratascratch|sqlbolt|datalemur|sqlzoo|w3schools|\bresume\b/i;

let SQL;
/** Runs on a fresh database and closes it (open databases use up sql.js memory). */
const exec = (setup, sql, after) => { const db = new SQL.Database(); try { return runAll(db, setup, sql, after); } finally { db.close(); } };
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});

it('only has files for planned topics', () => {
  const ids = new Set(TOPICS.topics.map((t) => t.id));
  for (const f of files) expect(ids.has(f.replace(/\.json$/, ''))).toBe(true);
});

describe.each(files.map((f) => [f.replace(/\.json$/, '')]))('SQL topic %s', (topic) => {
  const list = read(`problems/${topic}.json`);
  const ids = new Set(list.map((p) => p.id));

  it('has 20 easy, 20 medium and 10 hard problems, each page complete', () => {
    const count = (lv) => list.filter((p) => p.level === lv).length;
    expect([count('easy'), count('medium'), count('hard')]).toEqual([TOPICS.plan.easy, TOPICS.plan.medium, TOPICS.plan.hard]);
    expect(ids.size).toBe(list.length);
    for (const p of list) {
      expect(p.id).toMatch(new RegExp(`^sql-${topic}-[emh]\\d+$`));
      for (const k of ['title', 'text', 'dataset', 'answer', 'how', 'commonMistake']) expect(p[k], `${p.id} ${k}`).toBeTruthy();
      expect(p.examples, p.id).toHaveLength(3);
      expect(p.hints, p.id).toHaveLength(3);
      expect(p.tables.length, p.id).toBeGreaterThan(0);
      expect(p.checks.length, p.id).toBeGreaterThanOrEqual(2);
      for (const s of p.similar) expect(ids.has(s), `${p.id} similar ${s}`).toBe(true);
      expect(BANNED.test(JSON.stringify(p)), p.id).toBe(false);
    }
  });

  it('accepts every model answer on the visible rows and every hidden run', () => {
    for (const p of list) {
      const ds = read(`datasets/${p.dataset}.json`);
      const runs = setupsFor(p, ds, 'submit').map((setup) => {
        const expected = exec(setup, p.answer, p.after);
        return { expected, got: exec(setup, p.answer, p.after) };
      });
      expect(runs[0].expected.error, p.id).toBeFalsy();
      expect(judgeRuns(runs, !!p.ordered).verdict, p.id).toBe('accepted');
    }
  });

  it('rejects a query that only copies the visible answer', () => {
    const lit = (v) => (v == null ? 'NULL' : typeof v === 'number' ? String(v) : `'${String(v).replace(/'/g, "''")}'`);
    for (const p of list.filter((x) => !x.after)) {
      const ds = read(`datasets/${p.dataset}.json`);
      const setups = setupsFor(p, ds, 'submit');
      const seen = exec(setups[0], p.answer);
      if (!seen.rows?.length) continue;
      const copy = seen.rows.map((r) => `SELECT ${r.map(lit).join(', ')}`).join(' UNION ALL ');
      const runs = setups.map((setup) => ({ expected: exec(setup, p.answer), got: exec(setup, copy) }));
      expect(judgeRuns(runs, !!p.ordered).verdict, p.id).not.toBe('accepted');
    }
  });
});
