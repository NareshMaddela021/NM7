import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { describe, expect, it } from 'vitest';
import { SAMPLE_POSTGRES, SAMPLE_SQLITE, SAMPLE_TABLES } from './samples';
import { TEMPLATES } from './templates';
import { pythonError } from './engine-py-error';

const require = createRequire(import.meta.url);

describe('sample databases', () => {
  it('the SQLite sample loads and the starter query runs on it', async () => {
    const initSqlJs = require('sql.js/dist/sql-wasm.js');
    const SQL = await initSqlJs({ wasmBinary: readFileSync(require.resolve('sql.js/dist/sql-wasm.wasm')) });
    const db = new SQL.Database();
    db.run(SAMPLE_SQLITE);
    for (const t of SAMPLE_TABLES) expect(db.exec(`SELECT COUNT(*) FROM ${t}`)[0].values[0][0], t).toBeGreaterThan(0);
    const res = db.exec(TEMPLATES.sqlite[0].text);
    expect(res).toHaveLength(2);
    expect(res[0].columns).toEqual(['name', 'title', 'company', 'status']);
  });
  it('the PostgreSQL sample uses a DATE column; both have the same rows', () => {
    expect(SAMPLE_POSTGRES).toContain('applied_on DATE');
    expect(SAMPLE_SQLITE.split('INSERT').length).toBe(SAMPLE_POSTGRES.split('INSERT').length);
  });
});

describe('Python errors', () => {
  it("start at the visitor's code, without Pyodide's own frames", () => {
    const msg = 'Traceback (most recent call last):\n  File "/lib/python314.zip/_pyodide/_base.py", line 597, in eval_code_async\n    await CodeRunner(\n  File "<exec>", line 2, in <module>\nZeroDivisionError: division by zero';
    expect(pythonError(msg)).toBe('Traceback (most recent call last):\n  File "<exec>", line 2, in <module>\nZeroDivisionError: division by zero');
    expect(pythonError('SyntaxError: bad')).toBe('SyntaxError: bad');
  });
});
