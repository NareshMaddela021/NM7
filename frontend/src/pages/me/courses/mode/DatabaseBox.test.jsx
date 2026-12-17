// @vitest-environment happy-dom
// SQL course mode (PR CM2): the Database box and the Show tables panel. The box shows the database's description, a
// diagram in the mock style (a box per table, the question's tables highlighted, a line per link with its verb in a
// diamond and 1 / n at the ends), the plain rules, which tables
// the question uses, and Show tables (its own panel, or the page's through onShowTables). The panel has a tab per
// table with its rows, View schema (Primary key / Foreign key -> table.col) and Back to rows, a database picker when
// there are several, and Reset DB with a sandbox. The SQLite worker is stubbed with sql.js run in node, as the worker
// does ('preview': each table's columns, types and rows).
import { createRequire } from 'node:module';
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import DatabaseBox from './DatabaseBox';
import ShowTables, { keyText } from './ShowTables';
import { makeSandbox } from '../../../../lib/sqlcourse/db';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const require = createRequire(import.meta.url);
let SQL;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});

const jobs = [];
const run = (job) => {
  jobs.push(job);
  const db = new SQL.Database();
  db.exec(job.setup);
  const tables = job.tables.map((name) => {
    const types = db.exec(`SELECT name, type FROM pragma_table_info('${name}')`)[0].values;
    const rows = db.exec(`SELECT * FROM "${name}"`)[0]?.values || [];
    return { name, columns: types.map((t) => t[0]), types: types.map((t) => t[1]), rows };
  });
  db.close();
  return { done: Promise.resolve({ status: 'preview', tables }), stop() {} };
};

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const qa = (sel) => [...host.querySelectorAll(sel)];
const settle = async () => { for (let i = 0; i < 20; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 2)); }); };
const click = async (id) => { await act(async () => { q(id).click(); }); await settle(); };
const show = async (el) => { await act(() => { root.render(el); }); await settle(); };
const rowCount = () => q('sdb-rows').querySelectorAll('tbody tr').length;

beforeEach(() => { jobs.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Database box', () => {
  it('shows the description, a diagram with the used tables highlighted, the rules and the tables used', async () => {
    await show(<DatabaseBox dbIds={['college']} tables={['students', 'departments']} />);
    const box = q('sdb-box-college');
    expect(box.textContent).toContain('Database: College');
    expect(box.textContent).toContain('A college: its departments');
    expect(box.textContent).toContain('A department has many students.');
    expect(q('sdb-er-college').getAttribute('aria-label')).toContain('departments has students (students.dept to departments.dept)');
    expect(qa('[data-testid^="sdb-er-box-"]')).toHaveLength(4);
    expect(q('sdb-er-box-students').getAttribute('class')).toContain('sdb-er-used');
    expect(q('sdb-er-box-marks').getAttribute('class')).not.toContain('sdb-er-used');
    expect(q('sdb-er-box-marks').textContent).toBe('marks'); // just the name, as in the mock
    expect(qa('[data-testid="sdb-er-link"]')).toHaveLength(4);
    expect(qa('[data-testid="sdb-er-verb"]').map((v) => v.textContent).sort()).toEqual(['for', 'gets', 'has', 'runs']);
    expect(qa('[data-testid="sdb-er-link"] polygon')).toHaveLength(4);
    expect(qa('[data-testid="sdb-er-link"]').every((g) => [...g.querySelectorAll('text')].map((t) => t.textContent).slice(1).sort().join() === '1,n')).toBe(true);
    expect(q('sdb-uses-college').textContent).toBe('This question uses students and departments. Open Show tables to see every row and column.');
  });

  it('Show tables opens the panel here, or tells the page when it has its own', async () => {
    await show(<DatabaseBox dbIds={['hospital']} tables={['admissions']} run={run} />);
    expect(q('sdb-show')).toBeNull();
    await click('sdb-show-hospital');
    expect(q('sdb-show')).not.toBeNull();
    expect(q('sdb-tab-admissions').getAttribute('aria-selected')).toBe('true');
    expect(q('sdb-show-hospital').textContent).toContain('Hide tables');
    expect(rowCount()).toBe(12);
    const onShowTables = vi.fn();
    await show(<DatabaseBox dbIds={['hospital']} tables={['admissions']} onShowTables={onShowTables} />);
    await click('sdb-show-hospital');
    expect(onShowTables).toHaveBeenCalledWith('hospital', 'admissions');
  });

  it('shows one block per database, and nothing without one', async () => {
    await show(<DatabaseBox dbIds={['college', 'company']} tables={['employees']} />);
    expect(q('sdb-box-college')).not.toBeNull();
    expect(q('sdb-box-company')).not.toBeNull();
    expect(q('sdb-uses-college')).toBeNull();
    expect(q('sdb-uses-company').textContent).toContain('employees');
    await show(<DatabaseBox dbIds={[]} />);
    expect(q('sdb-box')).toBeNull();
  });
});

describe('Show tables', () => {
  it('has a tab per table with its rows, and switches tabs', async () => {
    await show(<ShowTables dbIds={['shop']} run={run} />);
    expect(qa('[role="tab"]').map((t) => t.textContent)).toEqual(['customers', 'products', 'orders', 'order_items']);
    expect(q('sdb-tab-customers').getAttribute('aria-selected')).toBe('true');
    expect(rowCount()).toBe(12);
    expect(q('sdb-rows').querySelector('th').textContent).toBe('customer_id');
    await click('sdb-tab-products');
    expect(q('sdb-tab-products').getAttribute('aria-selected')).toBe('true');
    expect(rowCount()).toBe(12);
    expect(host.textContent).toContain('12 rows');
    await click('sdb-tab-order_items');
    expect(rowCount()).toBe(25);
    expect(host.textContent).not.toContain('Showing the first');
  });

  it('shows at most 100 rows of a big table, with a note', async () => {
    const box = makeSandbox('shop');
    box.keep("WITH RECURSIVE n(x) AS (SELECT 26 UNION ALL SELECT x + 1 FROM n WHERE x < 130) INSERT INTO order_items SELECT x, 1, 1, 1, 699 FROM n");
    await show(<ShowTables dbIds={['shop']} initialTable="order_items" sandbox={box} run={run} />);
    expect(rowCount()).toBe(100); // capped, with a note
    expect(host.textContent).toContain('Showing the first 100 of 130 rows');
  });

  it('View schema lists column, type and key; Back to rows returns', async () => {
    await show(<ShowTables dbIds={['hospital']} initialTable="admissions" run={run} />);
    expect(host.textContent).toContain('NULL'); // a patient still in the ward
    await click('sdb-schema-toggle');
    const cells = qa('[data-testid="sdb-schema"] tbody tr').map((tr) => [...tr.children].map((td) => td.textContent));
    // the table's one-line meaning, then each column with its type, key and plain meaning (from the meta)
    expect(q('sdb-table-desc').textContent).toBe('One row per stay of a patient in a hospital ward.');
    expect(cells[0]).toEqual(['admission_id', 'INTEGER', 'Primary key', 'Number that names one stay']);
    expect(cells[1]).toEqual(['patient_id', 'INTEGER', 'Foreign key -> patients.patient_id', 'The patient who stayed']);
    expect(cells.find((c) => c[0] === 'discharged_on')).toEqual(['discharged_on', 'TEXT', '', 'The day the patient went home (NULL while still in the ward)']);
    expect(q('sdb-schema-toggle').textContent).toBe('Back to rows');
    await click('sdb-schema-toggle');
    expect(q('sdb-schema')).toBeNull();
    expect(q('sdb-rows')).not.toBeNull();
    expect(keyText({ pk: true, fk: 'a.b' })).toBe('Primary key, Foreign key -> a.b');
  });

  it('picks the database first when there are several', async () => {
    await show(<ShowTables dbIds={['bank', 'company']} run={run} />);
    expect(q('sdb-db-bank').getAttribute('aria-pressed')).toBe('true');
    expect(q('sdb-tab-loans')).not.toBeNull();
    await click('sdb-db-company');
    expect(q('sdb-db-company').getAttribute('aria-pressed')).toBe('true');
    expect(q('sdb-tab-loans')).toBeNull();
    expect(q('sdb-tab-departments').getAttribute('aria-selected')).toBe('true');
    expect(rowCount()).toBe(6);
    await click('sdb-tab-employees');
    expect(rowCount()).toBe(16);
  });

  it('Reset DB brings back the sample rows after a change', async () => {
    const box = makeSandbox('company');
    await show(<ShowTables dbIds={['company']} initialTable="projects" sandbox={box} run={run} />);
    expect(rowCount()).toBe(5);
    expect(q('sdb-reset')).toBeNull();
    await act(async () => { box.keep('DELETE FROM project_members WHERE project_id > 3; DELETE FROM projects WHERE project_id > 3'); });
    await settle();
    expect(rowCount()).toBe(3);
    expect(host.textContent).toContain('These rows include your changes');
    await click('sdb-reset');
    expect(rowCount()).toBe(5);
    expect(q('sdb-reset')).toBeNull();
  });

  it('says when the rows did not load, and tries again', async () => {
    let fail = true;
    const flaky = (job) => (fail ? { done: Promise.resolve({ status: 'loadfail' }), stop() {} } : run(job));
    await show(<ShowTables dbIds={['cricket']} run={flaky} />);
    expect(host.querySelector('[role="alert"]').textContent).toMatch(/did not load/);
    fail = false;
    await act(async () => { host.querySelector('.sdb-self').click(); });
    await settle();
    expect(rowCount()).toBe(4);
  });
});
