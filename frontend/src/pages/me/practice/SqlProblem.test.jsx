// @vitest-environment happy-dom
// SQL Practice pages: the problem page (tables, Run with Expected vs Your output, Submit on hidden datasets) and the
// topic list (Coming soon until a topic's problems are in).
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

const P = {
  id: 'sql-select-e1', code: 'E1', level: 'easy', title: 'Customers from Pune', text: 'Return the names of customers who live in Pune.',
  dataset: 'food', tables: ['customers'], examples: [{ input: 'customers', output: 'Asha', explanation: 'Only Asha lives in Pune.' }, { input: 'a', output: 'b', explanation: '' }, { input: 'c', output: 'd', explanation: '' }],
  hints: ['h1', 'h2', 'h3'], answer: "SELECT name FROM customers WHERE city = 'Pune';", how: 'Filter by city.', commonMistake: 'Quotes.', mysql: 'Same in MySQL.', similar: [],
  checks: [{ base: 'h1', extra: '' }, { base: 'h2', extra: '' }],
};
const DS = { id: 'food', schema: 'CREATE TABLE customers (customer_id INTEGER, name TEXT, city TEXT);', visible: "INSERT INTO customers VALUES (1,'Asha','Pune');", hidden: { h1: '', h2: '' } };
const table = (rows) => ({ columns: ['name'], rows });
const runSql = vi.fn((job) => ({
  stop: () => {},
  done: Promise.resolve(job.mode === 'preview'
    ? { status: 'preview', tables: [{ name: 'customers', columns: ['customer_id', 'name', 'city'], types: ['INTEGER', 'TEXT', 'TEXT'], rows: [[1, 'Asha', 'Pune']] }] }
    : { status: 'ok', runs: job.setups.map((_, k) => ({ expected: table([['Asha']]), got: job.user.includes('Pune') ? table([['Asha']]) : k === 0 ? table([['Asha'], ['Ravi']]) : { error: 'Line 1: near "FORM": syntax error' } })) }),
}));
let codes = { sql: "SELECT name FROM customers WHERE city = 'Pune';" };
const passed = vi.fn(); const submitted = vi.fn();
vi.mock('../../../lib/sql/run', () => ({ runSql: (...a) => runSql(...a) }));
vi.mock('../../playground/CodeEditor', () => ({ default: () => <div data-testid="code-editor" /> }));
vi.mock('../../../lib/codingStore', () => ({
  useProblem: () => ({ saved: { codes, notes: '', submissions: [], solved: false }, setCode: () => {}, setNotes: () => {}, passed, submitted, saving: false, error: '' }),
  useCoding: () => ({ solved: [], days: [], week: 0, goal: 10 }),
}));
vi.mock('../../../lib/sql', async (orig) => ({ ...(await orig()), loadProblem: async () => P, loadDataset: async () => DS }));
const PANDAS = "def solve(customers):\n    return customers[customers.city == 'Pune'][['name']]\n";
vi.mock('../../../lib/sql/dialects', async (orig) => ({
  ...(await orig()),
  hasDialects: () => true,
  loadDialectAnswers: async () => ({ 'sql-select-e1': { postgres: "SELECT name FROM customers WHERE city = 'Pune';", pandas: PANDAS, pandasNote: 'Return the names.' } }),
}));
const { default: SqlProblem } = await import('./SqlProblem');
const { default: SqlHome } = await import('./SqlHome');
const { SQL_TOPICS } = await import('../../../lib/sql');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
const flush = () => act(async () => { await new Promise((r) => { setTimeout(r, 0); }); });
async function mount() {
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  act(() => root.render(<MemoryRouter initialEntries={['/me/practice/sql/sql-select-e1']}><Routes><Route path="/me/practice/sql/:id" element={<SqlProblem />} /></Routes></MemoryRouter>));
  await flush(); await flush();
}
const $ = (t) => host.querySelector(`[data-testid="${t}"]`);
afterEach(() => { act(() => root?.unmount()); host?.remove(); root = null; passed.mockClear(); submitted.mockClear(); localStorage.clear(); });
const pickDialect = async (id) => {
  await act(async () => { const sel = $('sq-dialect'); sel.value = id; sel.dispatchEvent(new Event('change', { bubbles: true })); });
  await flush();
};

describe('SQL problem page', () => {
  it('shows the task, the table with its sample rows and the examples', async () => {
    await mount();
    expect($('sq-text').textContent).toContain('customers who live in Pune');
    expect($('sq-tables').textContent).toContain('customers');
    expect($('sq-tables').textContent).toContain('Asha');
    expect(host.textContent).toContain('Example 3');
  });
  it('Run shows Your output next to Expected, and why they differ', async () => {
    codes = { sql: 'SELECT name FROM customers;' };
    await mount();
    await act(async () => { $('sq-run').click(); }); await flush();
    expect($('sq-verdict').textContent).toBe('Does not match yet');
    expect($('sq-got').textContent).toContain('Ravi');
    expect($('sq-expected').textContent).toContain('Asha');
    expect($('sq-why').textContent).toBe('Your query returns 2 rows; the answer has 1.');
  });
  it('Submit checks the hidden datasets and records the verdict', async () => {
    codes = { sql: "SELECT name FROM customers WHERE city = 'Pune';" };
    await mount();
    await act(async () => { $('sq-submit').click(); }); await flush();
    expect($('sq-verdict').textContent).toBe('Accepted');
    expect(runSql.mock.calls.at(-1)[0].setups).toHaveLength(3);
    expect(passed).toHaveBeenCalledWith('sql', codes.sql, expect.objectContaining({ lang: 'sql', verdict: 'accepted', passed: 3, total: 3 }));
  });
  it('shows a SQL error with its line', async () => {
    codes = { sql: 'SELECT name FORM customers;' };
    await mount();
    await act(async () => { $('sq-submit').click(); }); await flush();
    expect($('sq-verdict').textContent).toBe('Wrong answer');
    expect(submitted).toHaveBeenCalled();
  });
  it('the model answer stays hidden until asked for', async () => {
    await mount();
    act(() => $('sq-tab-solution').click());
    expect($('sq-answer')).toBeNull();
    act(() => $('sq-show-answer').click());
    expect($('sq-answer').textContent).toContain("WHERE city = 'Pune'");
  });
});

describe('SQL dialects', () => {
  it('lists SQLite, PostgreSQL and Pandas; MySQL, SQL Server and Oracle are coming soon', async () => {
    codes = {};
    await mount();
    const opts = [...$('sq-dialect').options].map((o) => [o.textContent, o.disabled]);
    expect(opts).toEqual([['SQLite', false], ['PostgreSQL', false], ['Pandas', false], ['MySQL (coming soon)', true], ['MS SQL Server (coming soon)', true], ['Oracle (coming soon)', true]]);
    expect($('sq-dialect').value).toBe('sqlite');
    expect($('sq-dialect-note').textContent).toBe('Close to MySQL for most everyday queries');
  });
  it('PostgreSQL runs in its own engine with its model answer and saves under postgres', async () => {
    codes = { postgres: "SELECT name FROM customers WHERE city = 'Pune';" };
    await mount();
    await pickDialect('postgres');
    expect($('sq-dialect-note')).toBeNull();
    await act(async () => { $('sq-submit').click(); }); await flush(); await flush();
    const job = runSql.mock.calls.at(-1)[0];
    expect(job.dialect).toBe('postgres');
    expect(job.answer).toContain("city = 'Pune'");
    expect(job.setups).toHaveLength(3);
    expect(job.tables).toEqual(['customers']);
    expect(passed).toHaveBeenCalledWith('postgres', codes.postgres, expect.objectContaining({ lang: 'postgres', verdict: 'accepted' }));
  });
  it('Pandas starts from solve(<tables>), runs with the table names and remembers the choice', async () => {
    codes = {};
    await mount();
    await pickDialect('pandas');
    await act(async () => { $('sq-run').click(); }); await flush(); await flush();
    const job = runSql.mock.calls.at(-1)[0];
    expect(job.dialect).toBe('pandas');
    expect(job.names).toEqual(['customers']);
    expect(job.answer).toBe(PANDAS);
    expect(job.user).toContain('def solve(customers):');
    expect($('sq-pandas-how').textContent).toContain('solve(customers)');
    act(() => root.unmount()); host.remove();
    await mount();
    expect($('sq-dialect').value).toBe('pandas');
  });
  it('offers a one-click switch when the code looks like the other kind', async () => {
    codes = { pandas: 'SELECT name FROM customers;' };
    await mount();
    await pickDialect('pandas');
    expect($('sq-other-lang').textContent).toContain('This looks like SQL.');
    await act(async () => { $('sq-other-lang-yes').click(); }); await flush();
    expect($('sq-dialect').value).toBe('sqlite');
  });
  it('shows the model answer of the chosen dialect', async () => {
    codes = {};
    await mount();
    await pickDialect('pandas');
    act(() => $('sq-tab-solution').click());
    act(() => $('sq-show-answer').click());
    expect($('sq-answer-code').textContent).toBe(PANDAS);
    expect($('sq-answer').textContent).toContain('Return the names.');
  });
});

describe('SQL topic list', () => {
  it('lists the 10 topics; a topic without problems says Coming soon', () => {
    const out = renderToStaticMarkup(<MemoryRouter initialEntries={['/me/practice/sql']}><SqlHome /></MemoryRouter>);
    for (const t of ['Select basics', 'Joins', 'Window functions', 'Interview mix']) expect(out).toContain(t);
    const soon = SQL_TOPICS.find((t) => !t.live);
    if (!soon) return;
    const page = renderToStaticMarkup(<MemoryRouter initialEntries={[`/me/practice/sql?topic=${soon.id}`]}><SqlHome /></MemoryRouter>);
    expect(page).toContain('data-testid="sq-soon"');
  });
});
