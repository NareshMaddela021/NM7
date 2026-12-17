// @vitest-environment happy-dom
// nm7 Courses, the side playground bodies (PR L2, pg/): SQL runs anything on the lesson's own tables and shows the rows
// (the runner is a stand-in that records the job); the code playground runs a whole program with an optional input and
// shows what it printed; the Excel playground works out a formula typed in any cell of the lesson's sheet (the real
// engine); the Git playground is the practice terminal with no goals, starting where Try it starts (the real pretend
// Git); the web playground is the request tester starting from Try it's request. Nothing here is judged or saved.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../../lib/lessons/strings';
import { PLAYGROUND_STRINGS } from '../../../../lib/lessons/playgroundStrings';
import { translate } from '../../../../lib/i18n';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../../../services/http', () => ({ LIVE: false, http: vi.fn() }));

const { default: SqlPlayground, startSql } = await import('./SqlPlayground');
const { default: CodePlayground, startCode } = await import('./CodePlayground');
const { default: ExcelPlayground, picture } = await import('./ExcelPlayground');
const { snap } = await import('../../../../lib/excel/recorder');
const { makeSheet } = await import('../../../../lib/excel/sheet');
const { default: GitPlayground, freeTask } = await import('./GitPlayground');
const { default: WebPlayground } = await import('./WebPlayground');
const { default: sql13 } = await import('../../../../content/courses/sql/lessons/sql-1-3.json');
const { default: dsa22 } = await import('../../../../content/courses/dsa/lessons/dsa-2-2.json');
const { default: xl21 } = await import('../../../../content/courses/excel/lessons/excel-2-1.json');
const { default: git21 } = await import('../../../../content/courses/git/lessons/git-2-1.json');
const { default: web21 } = await import('../../../../content/courses/web/lessons/web-2-1.json');

const base = ct('en');
const t = (k, v) => (k.startsWith('pg.') ? translate('en', k, v, PLAYGROUND_STRINGS) : base(k, v)); // as PlaygroundPanel passes it
const Editor = ({ files, onChange }) => <textarea data-testid="editor-stub" value={files[0].text} onChange={(e) => onChange(files[0].name, e.target.value)} />;
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const setValue = async (el, v) => {
  const proto = el.tagName === 'TEXTAREA' ? window.HTMLTextAreaElement.prototype : el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype;
  await act(async () => {
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v);
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  });
};
const show = (el) => act(() => { root.render(el); });

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('SQL playground', () => {
  it('starts from Try it, runs anything on the lesson tables and shows the rows', async () => {
    const jobs = [];
    const run = (job) => { jobs.push(job); return { done: Promise.resolve({ status: 'ok', runs: [{ expected: {}, got: { columns: ['name'], rows: [['Pen'], ['Bag']] } }] }), stop() {} }; };
    await show(<SqlPlayground lesson={sql13} t={t} Editor={Editor} run={run} />);
    expect(q('editor-stub').value).toBe(startSql(sql13));
    expect(q('pg-empty')).not.toBeNull();
    const t0 = sql13.tables[0].name;
    expect(host.querySelector(`[data-testid="pg-table-${t0}"]`)).not.toBeNull();
    await setValue(q('editor-stub'), 'SELECT name FROM products WHERE price > 100;');
    await click('pg-run');
    expect(jobs[0].user).toBe('SELECT name FROM products WHERE price > 100;');
    expect(jobs[0].setups[0]).toContain(`CREATE TABLE ${t0}`);
    expect(q('pg-result').textContent).toContain('Pen');
    expect(q('pg-result').textContent).toContain('2 rows');
    await click('pg-reset');
    expect(q('editor-stub').value).toBe(startSql(sql13));
  });
  it('shows an error in plain words', async () => {
    const run = () => ({ done: Promise.resolve({ status: 'ok', runs: [{ got: { error: 'no such table: nope' } }] }), stop() {} });
    await show(<SqlPlayground lesson={sql13} t={t} Editor={Editor} run={run} />);
    await click('pg-run');
    expect(host.textContent).toContain('no such table: nope');
  });
});

describe('code playground', () => {
  it('starts with the lesson function in Python, runs the program with the input and shows the output', async () => {
    const jobs = [];
    const run = (job) => { jobs.push(job); return { done: Promise.resolve({ status: 'ok', cases: [{ got: '12\n', error: '' }] }), stop() {} }; };
    await show(<CodePlayground lesson={dsa22} t={t} Editor={Editor} run={run} />);
    expect(q('editor-stub').value).toBe(startCode(dsa22, 'python'));
    expect(q('editor-stub').value).toContain('def biggest(nums)');
    await setValue(q('pg-input'), '3 12 5');
    await click('pg-run');
    expect(jobs[0]).toMatchObject({ lang: 'python', cases: [{ args: ['3 12 5'] }] });
    expect(q('pg-out').textContent).toBe('12\n');
    await setValue(q('pg-lang'), 'javascript');
    expect(q('editor-stub').value).toContain('function biggest(nums)');
  });
  it('says when nothing was printed, and shows errors', async () => {
    const run = () => ({ done: Promise.resolve({ status: 'ok', cases: [{ got: '', error: 'NameError: x' }] }), stop() {} });
    await show(<CodePlayground lesson={dsa22} t={t} Editor={Editor} run={run} />);
    await click('pg-run');
    expect(q('pg-error').textContent).toBe('NameError: x');
  });
});

describe('Excel playground', () => {
  it('draws the same picture as the lesson recorder', () => {
    const sheet = makeSheet(xl21.tryIt.sheet).put('D2', '=B2-C2');
    const mine = picture(sheet, 'D3', '=B3-C3');
    const theirs = snap({ sheet, ov: { sel: 'D3', bar: { cell: 'D3', text: '=B3-C3' }, marks: {}, arrows: [] } });
    for (const k of ['g', 'k', 'f', 'sel', 'bar', 'refs']) expect(mine[k], k).toEqual(theirs[k]);
  });
  it('works out a formula typed in any cell of the lesson sheet', async () => {
    await show(<ExcelPlayground lesson={xl21} t={t} />);
    const cellOf = (a) => host.querySelector(`[data-testid="pg-xl-grid"] [data-cell="${a}"]`);
    expect(cellOf('B2').textContent).toContain('32,000');
    await act(async () => { cellOf('D2').click(); });
    await setValue(q('pg-xl-input'), '=B2-C2');
    await act(async () => { q('pg-xl-input').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); });
    expect(cellOf('D2').textContent).toContain('7,500');
    expect(cellOf('D2').dataset.formula).toBe('yes');
    expect(q('pg-xl-input').getAttribute('aria-label')).toContain('D3'); // the next cell down
    // a spare row below the sheet to try things in
    const rows = xl21.tryIt.sheet.rows.length;
    expect(cellOf(`A${rows + 1}`)).not.toBeNull();
    await click('pg-reset');
    expect(cellOf('D2').textContent).not.toContain('7,500');
  });
});

describe('Git playground', () => {
  it('the practice terminal with no goals, starting where Try it starts', async () => {
    expect(freeTask(git21)).toMatchObject({ goals: [], start: git21.tryIt.start });
    await show(<GitPlayground lesson={git21} t={t} />);
    expect(host.querySelector('.gx-goals')).toBeNull();
    await setValue(q('gx-input'), 'git init');
    await act(async () => { q('gx-input').form.requestSubmit(); });
    expect(q('gx-term-screen').textContent).toContain('git init');
    expect(q('gx-solved')).toBeNull();
  });
});

describe('web playground', () => {
  it('the request tester, starting from the Try it request', async () => {
    await show(<WebPlayground lesson={web21} t={t} />);
    expect(q('wx-url').value).toBe(web21.tryIt.start.url);
    expect(q('wx-method').value).toBe('GET');
  });
});
