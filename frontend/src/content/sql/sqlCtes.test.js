// SQL Debug, part 2 on every problem: each model answer that starts with WITH has its CTEs listed by the scanner, and
// Run a CTE runs every one of them on the sample rows without an error (sql.js in node, as the topic tests). The whole
// answer selected also runs as Run selected and gives the same rows as Run.
import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll, runPart } from '../../lib/sql/sqlcore';
import { setupOf } from '../../lib/sql/index';
import { cteNames, cteQuery, normalizeSelection } from '../../lib/sql/sqlParts';

const require = createRequire(import.meta.url);
const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), 'utf8'));
const files = (() => { try { return readdirSync(join(here, 'problems')).filter((f) => f.endsWith('.json')); } catch { return []; } })();
const startsWith = (sql) => /^with\b/i.test(String(sql).replace(/^(\s|--[^\n]*(\n|$)|\/\*[\s\S]*?\*\/)*/, ''));
const all = files.flatMap((f) => read(`problems/${f}`));
const withAnswers = all.filter((p) => startsWith(p.answer));

let SQL;
const db = (fn) => { const d = new SQL.Database(); try { return fn(d); } finally { d.close(); } };
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});

it('finds the model answers that use WITH among the 500 problems', () => {
  expect(all).toHaveLength(500);
  expect(withAnswers.length).toBeGreaterThan(50);
});

describe('Run a CTE on every model answer that starts with WITH', () => {
  it('lists each CTE and runs every one on the sample rows without an error', () => {
    let n = 0;
    for (const p of withAnswers) {
      const setup = setupOf(read(`datasets/${p.dataset}.json`));
      const info = cteNames(p.answer);
      expect(info, p.id).not.toBeNull();
      expect(info.ctes.length, p.id).toBeGreaterThan(0);
      expect(info.recursive, p.id).toBe(/^\s*with\s+recursive\b/i.test(p.answer.replace(/^(\s|--[^\n]*\n|\/\*[\s\S]*?\*\/)*/, '')));
      info.ctes.forEach((c, i) => {
        const r = db((d) => runPart(d, setup, cteQuery(p.answer, info, i), { kind: 'cte' }));
        expect(r.error, `${p.id} CTE ${c.name}`).toBeUndefined();
        expect(r.columns.length, `${p.id} CTE ${c.name}`).toBeGreaterThan(0);
        n += 1;
      });
    }
    expect(n).toBeGreaterThanOrEqual(withAnswers.length);
  });
  it('the whole answer selected runs as Run selected and gives the rows Run gives', () => {
    for (const p of withAnswers) {
      const setup = setupOf(read(`datasets/${p.dataset}.json`));
      const n = normalizeSelection(p.answer);
      expect(n.error, p.id).toBeUndefined();
      const part = db((d) => runPart(d, setup, n.sql));
      const whole = db((d) => runAll(d, setup, p.answer, p.after));
      expect(part, p.id).toEqual(whole);
    }
  });
});
