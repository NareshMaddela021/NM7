// @vitest-environment happy-dom
// SQL Practice pages: the problem page (tables, Run with Expected vs Your output, Submit on hidden datasets) and the
// topic list (Coming soon until a topic's problems are in, "x/50 solved" once they are). Also the editor tools shared
// with the coding page (Format, Dark, font size, Full screen, Layouts, Focus mode) and Previous / Next / Next topic.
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
  done: Promise.resolve(job.mode === 'part'
    ? { status: 'part', result: { columns: ['name'], rows: [['Asha'], ['Ravi']] } }
    : job.mode === 'preview'
    ? { status: 'preview', tables: [{ name: 'customers', columns: ['customer_id', 'name', 'city'], types: ['INTEGER', 'TEXT', 'TEXT'], rows: [[1, 'Asha', 'Pune']] }] }
    : { status: 'ok', runs: job.setups.map((_, k) => ({ expected: table([['Asha']]), got: job.user.includes('Pune') ? table([['Asha']]) : k === 0 ? table([['Asha'], ['Ravi']]) : { error: 'Line 1: near "FORM": syntax error' } })) }),
}));
let codes = { sql: "SELECT name FROM customers WHERE city = 'Pune';" };
const passed = vi.fn(); const submitted = vi.fn(); const setCode = vi.fn();
let solvedIds = [];
let subs = [];
vi.mock('../../../lib/sql/run', () => ({ runSql: (...a) => runSql(...a) }));
let editorProps = null; let editorSel = '';
vi.mock('../../playground/CodeEditor', async () => {
  const { forwardRef, useImperativeHandle } = await import('react');
  return {
    default: forwardRef(function MockEditor(props, ref) {
      editorProps = props;
      useImperativeHandle(ref, () => ({ selectedText: () => editorSel, replaceAll: () => false }));
      return <div data-testid="code-editor" />;
    }),
  };
});
vi.mock('../../../lib/codingStore', () => ({
  useProblem: () => ({ saved: { codes, notes: '', submissions: subs, solved: false }, setCode: (...a) => setCode(...a), setNotes: () => {}, passed, submitted, saving: false, error: '' }),
  useCoding: () => ({ solved: solvedIds, days: [], week: 0, goal: 10 }),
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
const { SQL_TOPICS, loadTopic } = await import('../../../lib/sql');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
const flush = () => act(async () => { await new Promise((r) => { setTimeout(r, 0); }); });
async function mount(id = 'sql-select-e1') {
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  act(() => root.render(<MemoryRouter initialEntries={[`/me/practice/sql/${id}`]}><Routes><Route path="/me/practice/sql/:id" element={<SqlProblem />} /></Routes></MemoryRouter>));
  await flush(); await flush();
}
const $ = (t) => host.querySelector(`[data-testid="${t}"]`);
/** A tool in the toolbar's More panel: opens the panel first when it is shut. */
const tool = (t) => { if (!$(t)) act(() => $('pp-more').click()); return $(t); };
afterEach(() => { act(() => root?.unmount()); host?.remove(); root = null; passed.mockClear(); submitted.mockClear(); setCode.mockClear(); runSql.mockClear(); solvedIds = []; subs = []; localStorage.clear(); });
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

describe('nm7 Courses: Review a lesson', () => {
  it('links the lesson that teaches the idea, and suggests it after 2 wrong Submits', async () => {
    const { reviewLesson } = await import('../../../lib/lessons/links');
    const want = reviewLesson({ topic: 'select', answer: P.answer });
    expect(want?.live).toBe(true); // lesson 1.1 is on select: there is always a live one
    await mount();
    expect($('sq-review-link').textContent).toBe(`Review: ${want.title}`);
    expect($('sq-review-link').getAttribute('href')).toBe(want.to);
    expect($('sq-review-nudge')).toBeNull();
    act(() => root.unmount()); host.remove();
    subs = [{ verdict: 'wrong' }];
    await mount();
    expect($('sq-review-nudge')).toBeNull(); // 1 wrong Submit: not yet
    act(() => root.unmount()); host.remove();
    subs = [{ verdict: 'wrong' }, { verdict: 'error' }];
    await mount();
    expect($('sq-review-nudge').textContent).toContain(`Review: ${want.title}`);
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

describe('SQL Debug and Compare', () => {
  it('the result has Result, Compare and Steps tabs; Steps is disabled and coming soon', async () => {
    await mount();
    expect($('sq-rtab-result').getAttribute('aria-selected')).toBe('true');
    expect($('sq-rtab-compare').getAttribute('aria-selected')).toBe('false');
    expect($('sq-rtab-steps').disabled).toBe(true);
    expect($('sq-rtab-steps').textContent).toContain('Coming soon');
    act(() => $('sq-rtab-compare').click());
    expect($('sq-compare').textContent).toContain('Press Run to compare');
  });
  it('Run shows Compare with the row diff on the sample rows', async () => {
    codes = { sql: 'SELECT name FROM customers;' };
    await mount();
    await act(async () => { $('sq-run').click(); }); await flush();
    act(() => $('sq-rtab-compare').click());
    expect($('sq-compare-name').textContent).toBe('Sample rows');
    expect($('sq-diff-message').textContent).toBe('You returned 2 rows; 1 is expected. 1 row is extra.');
    expect($('sq-cmp-got').querySelector('tr.sq-row-extra').textContent).toBe('Ravi');
    expect($('sq-diff-list').textContent).toContain('Extra');
  });
  it('a wrong Submit opens Compare on the first failing dataset, with a hidden test and its tables', async () => {
    codes = { sql: 'SELECT name FROM customers;' };
    const prev = runSql.getMockImplementation();
    runSql.mockImplementation((job) => (job.mode === 'preview' ? prev(job) : {
      stop: () => {},
      done: Promise.resolve({ status: 'ok', runs: job.setups.map((_, k) => ({ expected: table([['Asha']]), got: k === 2 ? table([]) : table([['Asha']]) })) }),
    }));
    try {
      await mount();
      await act(async () => { $('sq-submit').click(); }); await flush(); await flush();
      expect($('sq-rtab-compare').getAttribute('aria-selected')).toBe('true');
      expect($('sq-verdict').textContent).toBe('Wrong answer');
      expect($('sq-compare-name').textContent).toBe('Hidden test 2/2');
      expect($('sq-diff-message').textContent).toContain('1 expected row is missing');
      expect($('sq-hidden-tables').textContent).toContain('Asha');
      expect(runSql.mock.calls.at(-1)[0].mode).toBe('preview');
    } finally { runSql.mockImplementation(prev); }
  });
  it('Debug opens the Debug layout with Compare, and runs once', async () => {
    codes = { sql: 'SELECT name FROM customers;' };
    await mount();
    await act(async () => { $('sq-debug-btn').click(); }); await flush();
    expect($('sq-workspace').dataset.layout).toBe('debug');
    expect($('sq-rtab-compare').getAttribute('aria-selected')).toBe('true');
    expect($('sq-diff-message')).not.toBeNull();
    expect($('sq-debug-btn').textContent).toBe('Close debug');
    act(() => $('sq-debug-btn').click());
    expect($('sq-workspace').dataset.layout).toBe('default');
  });
  it('a wrong Submit in PostgreSQL or Pandas stays on Result with the verdict and both outputs', async () => {
    const prev = runSql.getMockImplementation();
    runSql.mockImplementation((job) => (job.mode === 'preview' ? prev(job) : {
      stop: () => {},
      done: Promise.resolve({ status: 'ok', runs: job.setups.map(() => ({ expected: table([['Asha']]), got: table([['Ravi']]) })) }),
    }));
    try {
      for (const d of ['postgres', 'pandas']) {
        codes = { [d]: d === 'pandas' ? PANDAS : 'SELECT name FROM customers;' };
        await mount();
        await pickDialect(d);
        await act(async () => { $('sq-submit').click(); }); await flush(); await flush();
        expect($('sq-rtab-result').getAttribute('aria-selected')).toBe('true');
        expect($('sq-rtab-compare').getAttribute('aria-selected')).toBe('false');
        expect($('sq-verdict').textContent).toBe('Wrong answer');
        expect($('sq-compare')).toBeNull();
      }
    } finally { runSql.mockImplementation(prev); }
  });
  it('Compare says Debug works in SQLite for now in PostgreSQL and Pandas', async () => {
    codes = {};
    await mount();
    await pickDialect('postgres');
    act(() => $('sq-rtab-compare').click());
    expect($('sq-compare').textContent).toContain('Debug works in SQLite for now');
  });
});

describe('SQL editor tools', () => {
  it('has the coding page tools in the More menu: Format, Reset, Dark, font size, Full screen, Layouts, Focus mode', async () => {
    await mount();
    expect($('sq-format')).toBeNull(); // the toolbar is one row: the dialect and More
    for (const t of ['sq-format', 'sq-reset', 'pp-dark', 'pp-font', 'pp-full', 'pp-layout-default', 'pp-focus']) expect(tool(t)).not.toBeNull();
  });
  it('Format tidies the SQL and keeps string literals as typed', async () => {
    codes = { sql: "select name from customers where city = 'pune  east'" };
    await mount();
    tool('sq-format'); act(() => $('sq-format').click());
    expect(setCode).toHaveBeenCalledWith('sql', "SELECT name\nFROM customers\nWHERE city = 'pune  east'\n");
    expect($('sq-note').textContent).toContain('Formatted');
  });
  it('Format says so when the SQL is already tidy', async () => {
    codes = { sql: 'SELECT name\nFROM customers\n' };
    await mount();
    tool('sq-format'); act(() => $('sq-format').click());
    expect(setCode).not.toHaveBeenCalled();
    expect($('sq-note').textContent).toBe('Your SQL is already tidy.');
  });
  it('Dark and font size are remembered like on the coding page', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount();
    tool('pp-dark'); act(() => $('pp-dark').click());
    tool('pp-font'); await act(async () => { const sel = $('pp-font'); sel.value = '18'; sel.dispatchEvent(new Event('change', { bubbles: true })); });
    expect(host.querySelector('.sq-editor').className).toContain('dark');
    act(() => root.unmount()); host.remove();
    await mount();
    expect(tool('pp-dark').textContent).toBe('Light');
    expect($('pp-font').value).toBe('18');
  });
  it('Focus mode hides the question; Layouts offers Default, Side by side, Note-taking and Debug', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount();
    tool('pp-focus'); act(() => $('pp-focus').click());
    expect($('sq-text')).toBeNull();
    expect($('sq-workspace').dataset.focus).toBe('1');
    tool('pp-focus'); act(() => $('pp-focus').click());
    expect($('sq-text')).not.toBeNull();
    act(() => $('pp-more').click());
    expect(document.querySelector('[data-testid="pp-layout-debug"]')).not.toBeNull();
    act(() => document.querySelector('[data-testid="pp-layout-notes"]').click());
    expect($('sq-workspace').dataset.layout).toBe('notes');
    expect(host.querySelector('[data-testid="pp-notes"]')).not.toBeNull();
    act(() => root.unmount()); host.remove();
    await mount();
    expect($('sq-workspace').dataset.layout).toBe('notes');
  });
  it('an empty or comment-only editor says Write a query first and runs nothing', async () => {
    codes = { sql: '-- Write your SQL here (SQLite)\n  ' };
    await mount();
    const before = runSql.mock.calls.length;
    await act(async () => { $('sq-run').click(); }); await flush();
    expect($('sq-result').textContent).toBe('Write a query first.');
    await act(async () => { $('sq-submit').click(); }); await flush();
    expect($('sq-result').textContent).toBe('Write a query first.');
    expect(runSql.mock.calls.length).toBe(before);
    expect(submitted).not.toHaveBeenCalled();
  });
});

describe('SQL Previous / Next', () => {
  it('the first problem has Next only', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount('sql-select-e1');
    expect($('px-prev')).toBeNull();
    expect($('px-next').getAttribute('href')).toBe('/me/practice/sql/sql-select-e2');
    expect($('px-next').className).toContain('pp-navbtn');
  });
  it('a middle problem has Previous and Next', async () => {
    await mount('sql-select-e2');
    expect($('px-prev').getAttribute('href')).toBe('/me/practice/sql/sql-select-e1');
    expect($('px-next').getAttribute('href')).toBe('/me/practice/sql/sql-select-e3');
  });
  it('the last problem of a topic leads to the next live topic, the last topic back to all topics', async () => {
    const live = SQL_TOPICS.filter((t) => t.live);
    if (live.length < 2) return;
    const first = await loadTopic(live[0].id);
    const second = await loadTopic(live[1].id);
    await mount(first[first.length - 1].id);
    expect($('px-next')).toBeNull();
    expect($('px-next-topic').getAttribute('href')).toBe(`/me/practice/sql/${second.find((p) => p.level === 'easy').id}`);
    expect($('px-next-topic').getAttribute('aria-label')).toBe(`Next topic: ${live[1].name}`);
    expect($('px-all-topics')).toBeNull();
    act(() => root.unmount()); host.remove();
    const end = await loadTopic(live[live.length - 1].id);
    await mount(end[end.length - 1].id);
    expect($('px-next-topic')).toBeNull();
    expect($('px-all-topics').getAttribute('href')).toBe('/me/practice/sql');
  });
});

describe('SQL topic list', () => {
  it('shows x/50 solved for each live topic from the solved problems', () => {
    const live = SQL_TOPICS.find((t) => t.live);
    if (!live) return;
    solvedIds = [`sql-${live.id}-e1`, `sql-${live.id}-m3`, 'two-sum'];
    const host2 = document.createElement('div');
    host2.innerHTML = renderToStaticMarkup(<MemoryRouter initialEntries={['/me/practice/sql']}><SqlHome /></MemoryRouter>);
    expect(host2.querySelector(`[data-testid="sq-topic-done-${live.id}"]`).textContent).toBe('2/50 solved');
    const other = SQL_TOPICS.find((t) => t.live && t.id !== live.id);
    if (other) expect(host2.querySelector(`[data-testid="sq-topic-done-${other.id}"]`).textContent).toBe('0/50 solved');
    expect(host2.textContent).toContain('500 problems in 10 topics');
    expect(host2.textContent).not.toContain('planned');
  });

  it('lists the 10 topics; a topic without problems says Coming soon', () => {
    const out = renderToStaticMarkup(<MemoryRouter initialEntries={['/me/practice/sql']}><SqlHome /></MemoryRouter>);
    for (const t of ['Select basics', 'Joins', 'Window functions', 'Interview mix']) expect(out).toContain(t);
    const soon = SQL_TOPICS.find((t) => !t.live);
    if (!soon) return;
    const page = renderToStaticMarkup(<MemoryRouter initialEntries={[`/me/practice/sql?topic=${soon.id}`]}><SqlHome /></MemoryRouter>);
    expect(page).toContain('data-testid="sq-soon"');
  });
});

describe('SQL drag handles', () => {
  const fire = (el, type, init = {}) => act(() => { el.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, ...init })); });
  const key = (el, k) => act(() => { el.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true })); });
  const box = (el, r) => { el.getBoundingClientRect = () => ({ left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0, ...r }); };
  afterEach(() => vi.restoreAllMocks());

  it('the question | answer divider drags, takes arrow keys, resets on double-click and is remembered', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount();
    const d = $('sq-divider');
    expect(d.getAttribute('aria-label')).toBe('Resize the question panel');
    expect(d.className).toContain('pp-divider');
    expect(d.getAttribute('aria-valuenow')).toBe('50');
    box(host.querySelector('.sq-grid'), { left: 100, width: 1000 });
    fire(d, 'pointerdown', { clientX: 600 });
    fire(window, 'pointermove', { clientX: 700 });
    fire(window, 'pointerup');
    expect($('sq-divider').getAttribute('aria-valuenow')).toBe('60');
    expect(host.querySelector('.sq-grid').style.getPropertyValue('--sq-split')).toBe('60%');
    fire(window, 'pointermove', { clientX: 300 }); // after pointerup the handle no longer follows
    expect($('sq-divider').getAttribute('aria-valuenow')).toBe('60');
    key($('sq-divider'), 'ArrowRight');
    expect($('sq-divider').getAttribute('aria-valuenow')).toBe('62');
    key($('sq-divider'), 'ArrowLeft'); key($('sq-divider'), 'ArrowLeft');
    expect($('sq-divider').getAttribute('aria-valuenow')).toBe('58');
    act(() => root.unmount()); host.remove();
    await mount();
    expect($('sq-divider').getAttribute('aria-valuenow')).toBe('58');
    fire($('sq-divider'), 'dblclick');
    expect($('sq-divider').getAttribute('aria-valuenow')).toBe('50');
    fire($('sq-divider'), 'pointerdown');
    fire(window, 'pointermove', { clientX: 5000 });
    expect($('sq-divider').getAttribute('aria-valuenow')).toBe('50'); // no size measured: nothing moves
  });

  it('the editor / result handle drags, takes Up / Down, resets on double-click and is remembered', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount();
    const d = $('sq-divider-y');
    expect(d.getAttribute('aria-orientation')).toBe('horizontal');
    expect(d.getAttribute('aria-valuenow')).toBe('320');
    box(host.querySelector('.sq-editor'), { top: 200, height: 320 });
    fire(d, 'pointerdown', { clientY: 520 });
    fire(window, 'pointermove', { clientY: 650 });
    fire(window, 'pointerup');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe('450');
    expect(host.querySelector('.sq-editor').style.getPropertyValue('--sq-editor-h')).toBe('450px');
    key($('sq-divider-y'), 'ArrowDown');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe('470');
    key($('sq-divider-y'), 'ArrowUp'); key($('sq-divider-y'), 'ArrowUp');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe('430');
    fire($('sq-divider-y'), 'pointerdown', { clientY: 630 });
    fire(window, 'pointermove', { clientY: 5000 });
    fire(window, 'pointerup');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe('720'); // kept under the maximum
    act(() => root.unmount()); host.remove();
    await mount();
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe('720');
    fire($('sq-divider-y'), 'dblclick');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe('320');
  });

  it('fixed height like the coding page: the grid is a .pp-grid and the question scrolls in its own .pp-body', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount();
    const grid = host.querySelector('.sq-grid');
    expect(grid.classList.contains('pp-grid')).toBe(true);
    const question = grid.querySelector('section[aria-label="Question"]');
    expect(question.parentElement).toBe(grid);
    expect(question.querySelector(':scope > .pp-body')).not.toBeNull();
    expect(question.querySelector('[data-testid="sq-tables"]').closest('.pp-body')).toBe(question.querySelector('.pp-body'));
  });

  it('the editor handle stops where the result would drop under its minimum in a short column', async () => {
    const { editorRoom, SQL_RESULT_MIN } = await import('./SqlProblem');
    const r = (top, bottom) => ({ getBoundingClientRect: () => ({ top, bottom, height: bottom - top }) });
    // column 100-700, editor starts at 160 and ends at 480, the buttons under it end at 540
    expect(editorRoom(r(100, 700), r(100, 540), r(160, 480))).toBe(700 - 160 - 60 - 22 - SQL_RESULT_MIN);
    expect(editorRoom(r(0, 0), r(0, 0), r(0, 0))).toBe(720); // not laid out (stacked): the plain maximum
    expect(editorRoom(null, null, null)).toBe(720);
    codes = { sql: 'SELECT 1;' };
    await mount();
    box(host.querySelector('.sq-right'), { top: 100, bottom: 700, height: 600 });
    box(host.querySelector('section[aria-label="Your answer"]'), { top: 100, bottom: 540, height: 440 });
    box(host.querySelector('.sq-editor'), { top: 160, bottom: 480, height: 320 });
    const d = $('sq-divider-y');
    fire(d, 'pointerdown', { clientY: 480 });
    fire(window, 'pointermove', { clientY: 5000 });
    fire(window, 'pointerup');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe(String(700 - 160 - 60 - 22 - SQL_RESULT_MIN));
    key($('sq-divider-y'), 'ArrowDown');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe(String(700 - 160 - 60 - 22 - SQL_RESULT_MIN));
    key($('sq-divider-y'), 'ArrowUp');
    expect($('sq-divider-y').getAttribute('aria-valuenow')).toBe(String(700 - 160 - 60 - 22 - SQL_RESULT_MIN - 20));
  });

  it('the editor / result handle is only in the Default layout; Focus mode drops the question divider', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount();
    act(() => $('pp-more').click());
    act(() => document.querySelector('[data-testid="pp-layout-side"]').click());
    expect($('sq-divider-y')).toBeNull();
    expect($('sq-divider')).not.toBeNull();
    tool('pp-focus'); act(() => $('pp-focus').click());
    expect($('sq-divider')).toBeNull();
  });

  it('both handles are hidden when the layout stacks on a phone', async () => {
    vi.spyOn(window, 'matchMedia').mockImplementation((q) => ({ matches: q === '(max-width: 760px)', media: q, addEventListener: () => {}, removeEventListener: () => {} }));
    codes = { sql: 'SELECT 1;' };
    await mount();
    expect($('sq-workspace')).not.toBeNull();
    expect($('sq-divider')).toBeNull();
    expect($('sq-divider-y')).toBeNull();
    expect(host.querySelector('.sq-editor').className).not.toContain('sq-sized');
  });
});

describe('SQL Description: hints and similar questions', () => {
  afterEach(() => { P.similar = []; });
  it('shows the 3 hints under the tables, each closed, and keeps the Hints tab', async () => {
    codes = { sql: 'SELECT 1;' };
    await mount();
    const box = $('sq-desc-hints');
    expect(box).not.toBeNull();
    const btns = [...box.querySelectorAll('button[aria-expanded]')];
    expect(btns.map((b) => b.textContent)).toEqual(['Hint 1', 'Hint 2', 'Hint 3']);
    expect(btns.every((b) => b.getAttribute('aria-expanded') === 'false')).toBe(true);
    expect(box.textContent).not.toContain('h1');
    const page = host.innerHTML;
    expect(page.indexOf('data-testid="sq-tables"')).toBeLessThan(page.indexOf('data-testid="sq-desc-hints"'));
    act(() => btns[1].click());
    expect(box.textContent).toContain('h2');
    expect($('sq-tab-hints')).not.toBeNull();
  });
  it('lists similar questions with title, level and a link; ids that do not resolve are skipped', async () => {
    const list = await loadTopic('select');
    const [a, b] = [list[1], list.find((x) => x.level === 'medium')];
    P.similar = [a.id, 'sql-select-e999', b.id, 'sql-nosuch-m1', 'not-an-id'];
    codes = { sql: 'SELECT 1;' };
    await mount(); await flush();
    const box = $('sq-similar');
    expect(box.textContent).toContain('Similar questions');
    const links = [...box.querySelectorAll('a')];
    expect(links.map((l) => [l.textContent, l.getAttribute('href')])).toEqual([[a.title, `/me/practice/sql/${a.id}`], [b.title, `/me/practice/sql/${b.id}`]]);
    expect(box.textContent).toContain('Easy');
    expect(box.textContent).toContain('Medium');
    const page = host.innerHTML;
    expect(page.indexOf('data-testid="sq-desc-hints"')).toBeLessThan(page.indexOf('data-testid="sq-similar"'));
  });
  it('shows no Similar questions block when none resolve', async () => {
    P.similar = ['sql-select-e999'];
    codes = { sql: 'SELECT 1;' };
    await mount(); await flush();
    expect($('sq-similar')).toBeNull();
  });
});

describe('SQL wrong-answer message', () => {
  it('names the expected columns when the column count differs', async () => {
    const { whyDifferent, columnsMessage } = await import('./SqlProblem');
    const t = (columns, rows = [[1]]) => ({ columns, rows });
    expect(whyDifferent(t(['a', 'b', 'c']), t(['name', 'city']))).toBe('You returned 3 columns; 2 are expected (name, city).');
    expect(whyDifferent(t(['a']), t(['name', 'city']))).toBe('You returned 1 column; 2 are expected (name, city).');
    expect(whyDifferent(t(['a', 'b']), t(['name']))).toBe('You returned 2 columns; 1 is expected (name).');
    expect(columnsMessage(0, ['x', 'y'])).toBe('You returned 0 columns; 2 are expected (x, y).');
    // the other messages stay as they were
    expect(whyDifferent(t(['a'], [[1], [2]]), t(['name']))).toBe('Your query returns 2 rows; the answer has 1.');
    expect(whyDifferent(t(['a']), t(['name']))).toBe('Same size, but some values (or the row order) are different.');
    expect(whyDifferent({ ...t(['a']), indexed: true }, t(['x', 'y']))).toContain('did you forget .reset_index()?');
  });
  it('shows it under Run', async () => {
    const before = runSql.getMockImplementation();
    runSql.mockImplementation((job) => (job.mode === 'preview' ? before(job) : { stop: () => {}, done: Promise.resolve({ status: 'ok', runs: [{ expected: table([['Asha']]), got: { columns: ['name', 'city'], rows: [['Asha', 'Pune']] } }] }) }));
    try {
      codes = { sql: 'SELECT name, city FROM customers;' };
      await mount();
      await act(async () => { $('sq-run').click(); }); await flush();
      expect($('sq-why').textContent).toBe('You returned 2 columns; 1 is expected (name).');
    } finally { runSql.mockImplementation(before); }
  });
});

describe('SQL topic page: solved per level', () => {
  it('shows Easy x/20, Medium x/20, Hard x/10 for the open topic from the solved problems', async () => {
    const live = SQL_TOPICS.find((t) => t.live);
    if (!live) return;
    solvedIds = [`sql-${live.id}-e1`, `sql-${live.id}-e2`, `sql-${live.id}-m3`, `sql-${live.id}-h1`, 'two-sum', 'sql-other-e1'];
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
    act(() => root.render(<MemoryRouter initialEntries={[`/me/practice/sql?topic=${live.id}`]}><SqlHome /></MemoryRouter>));
    await flush(); await flush();
    expect($('sq-level-progress')).not.toBeNull();
    const cell = (l) => $(`sq-level-progress-${l}`).textContent;
    expect(cell('easy')).toBe('Easy2/20');
    expect(cell('medium')).toBe('Medium1/20');
    expect(cell('hard')).toBe('Hard1/10');
    expect($(`sq-topic-done-${live.id}`).textContent).toBe('4/50 solved');
  });
});

describe('SQL Debug: Run selected and Run a CTE', () => {
  const select = (text) => act(() => { editorSel = text; editorProps.onSelection(text); });
  afterEach(() => { editorSel = ''; });
  const partCalls = () => runSql.mock.calls.map((c) => c[0]).filter((j) => j.mode === 'part');

  it('Run selected appears only with a selection, runs only it on the sample rows and does not mark the problem solved', async () => {
    codes = { sql: "SELECT name FROM customers WHERE city IN (SELECT city FROM customers);" };
    await mount();
    expect($('sq-run-selected')).toBeNull();
    select('   ');
    expect($('sq-run-selected')).toBeNull();
    select('(SELECT city FROM customers);');
    expect($('sq-run-selected').textContent).toBe('Run selected');
    expect($('sq-run-selected').getAttribute('aria-keyshortcuts')).toBe('Control+Shift+Enter Meta+Shift+Enter');
    await act(async () => { $('sq-run-selected').click(); }); await flush();
    const job = partCalls().at(-1);
    expect(job.sql).toBe('SELECT city FROM customers');
    expect(job.setup).toContain("'Asha','Pune'");
    expect(job.setups).toBeUndefined(); // never the hidden datasets
    expect($('sq-part-label').textContent).toBe('Selected part');
    expect($('sq-part-rows').textContent).toContain('Ravi');
    expect($('sq-verdict')).toBeNull();
    expect(passed).not.toHaveBeenCalled();
    expect(submitted).not.toHaveBeenCalled();
    expect(setCode).not.toHaveBeenCalled();
    expect(host.querySelector('.px-solved')).toBeNull();
    select('');
    expect($('sq-run-selected')).toBeNull();
  });
  it('a fragment says Select a full SELECT to run and runs nothing', async () => {
    codes = { sql: 'SELECT name FROM customers WHERE city > 1;' };
    await mount();
    select('WHERE city > 1');
    const before = runSql.mock.calls.length;
    await act(async () => { $('sq-run-selected').click(); }); await flush();
    expect($('sq-part-error').textContent).toBe('Select a full SELECT to run.');
    expect(runSql.mock.calls.length).toBe(before);
  });
  it('Ctrl+Shift+Enter runs the selection; Run afterwards shows the run again', async () => {
    codes = { sql: 'SELECT name FROM customers;' };
    await mount();
    select('SELECT name FROM customers');
    await act(async () => { $('sq-workspace').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', ctrlKey: true, shiftKey: true, bubbles: true, cancelable: true })); });
    await flush();
    expect(partCalls()).toHaveLength(1);
    expect($('sq-part-label').textContent).toBe('Selected part');
    await act(async () => { $('sq-run').click(); }); await flush();
    expect($('sq-part')).toBeNull();
    expect($('sq-verdict').textContent).toBe('Does not match yet');
  });
  it('Run a CTE lists the CTE names of a WITH query and runs the CTEs up to the one picked', async () => {
    codes = { sql: "WITH RECURSIVE pune AS (SELECT * FROM customers WHERE city = 'Pune'), names(n) AS (SELECT name FROM pune)\nSELECT n FROM names;" };
    await mount();
    const sel = $('sq-run-cte');
    expect([...sel.options].map((o) => o.textContent)).toEqual(['Run a CTE', 'pune', 'names']);
    await act(async () => { sel.value = '1'; sel.dispatchEvent(new Event('change', { bubbles: true })); }); await flush();
    expect(partCalls().at(-1).sql).toBe("WITH RECURSIVE pune AS (SELECT * FROM customers WHERE city = 'Pune'), names(n) AS (SELECT name FROM pune)\nSELECT * FROM names");
    expect($('sq-part-label').textContent).toBe('CTE: names');
    expect(passed).not.toHaveBeenCalled();
    expect(submitted).not.toHaveBeenCalled();
  });
  it('no Run a CTE without WITH, or when the query cannot be read safely', async () => {
    codes = { sql: 'SELECT name FROM customers;' };
    await mount();
    expect($('sq-run-cte')).toBeNull();
    act(() => root.unmount()); host.remove();
    codes = { sql: 'WITH a AS (SELECT 1 FROM customers SELECT * FROM a;' };
    await mount();
    expect($('sq-run-cte')).toBeNull();
  });
  it('in PostgreSQL it says Debug works in SQLite for now', async () => {
    codes = { postgres: 'SELECT name FROM customers;' };
    await mount();
    await pickDialect('postgres');
    select('SELECT name FROM customers');
    const before = runSql.mock.calls.length;
    await act(async () => { $('sq-run-selected').click(); }); await flush();
    expect($('sq-part-error').textContent).toContain('Debug works in SQLite for now');
    expect(runSql.mock.calls.length).toBe(before);
  });
});
