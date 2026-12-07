// SQL Compare on every problem (all live topics): the model answer compared with the expected result shows no
// differences on the sample rows and on every hidden dataset, with the same sql.js engine the topic tests use. The
// multiset matcher is checked on its own too (not only the judge's shortcut), and with the rows reversed when row
// order does not count.
import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll } from '../../lib/sql/sqlcore';
import { setupsFor } from '../../lib/sql/index';
import { diffResults, matchRows, orderColumns } from '../../lib/sql/diff';

const require = createRequire(import.meta.url);
const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), 'utf8'));
const files = (() => { try { return readdirSync(join(here, 'problems')).filter((f) => f.endsWith('.json')); } catch { return []; } })();

let SQL;
const exec = (setup, sql, after) => { const db = new SQL.Database(); try { return runAll(db, setup, sql, after); } finally { db.close(); } };
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});

it('covers all 500 problems', () => {
  const n = files.reduce((sum, f) => sum + read(`problems/${f}`).length, 0);
  expect(n).toBe(500);
});

describe.each(files.map((f) => [f.replace(/\.json$/, '')]))('SQL Compare, topic %s', (topic) => {
  it('shows zero differences for the model answer on every dataset, sample and hidden', () => {
    for (const p of read(`problems/${topic}.json`)) {
      const ds = read(`datasets/${p.dataset}.json`);
      const ordered = !!p.ordered;
      const setups = setupsFor(p, ds, 'submit');
      expect(setups.length, p.id).toBe(1 + p.checks.length);
      setups.forEach((setup, k) => {
        const where = `${p.id} dataset ${k}`;
        const expected = exec(setup, p.answer, p.after);
        const got = exec(setup, p.answer, p.after);
        expect(expected.error, where).toBeFalsy();
        const d = diffResults(got, expected, { ordered, orderBy: orderColumns(p.answer) });
        expect(d.same, where).toBe(true);
        expect(d.kind, where).toBe('same');
        expect(d.items, where).toEqual([]);
        expect(d.gotMarks.every((m) => m === ''), where).toBe(true);
        expect(d.expMarks.every((m) => m === ''), where).toBe(true);
        expect(matchRows(got.rows, expected.rows), where).toEqual({ missing: [], extra: [] });
        if (!ordered) expect(diffResults({ ...got, rows: [...got.rows].reverse() }, expected).same, where).toBe(true);
      });
    }
  });
});
