// @vitest-environment happy-dom
// nm7 Courses, Try it's layout: the SQL practice editor on the left (its toolbar: database picker, Format, Reset, Dark,
// font size, Full screen, Layouts, Focus mode); on the right the lesson's table(s) and "Your result" (empty until a
// run); Run (my rows only, nothing judged), Submit (checks them) and Hint. A right Submit (the runner is stubbed: it
// answers at once with the solution's rows) says Correct and tells the page, which opens Practise.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../lib/lessons/strings';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const reply = { current: null };
vi.mock('../../../lib/sql/run', () => ({ runSql: () => ({ done: Promise.resolve(reply.current), stop() {} }) }));
const { default: TryIt } = await import('./TryIt');
const { default: lesson } = await import('../../../content/courses/sql/lessons/sql-1-3.json');

const t = ct('en');
const Editor = ({ label }) => <div data-testid="editor-stub">{label}</div>;
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) {
    await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  }
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Try it', () => {
  it('shows the lesson table and an empty Your result, Run, Submit and Hint', async () => {
    const onSolved = vi.fn();
    await act(async () => { root.render(<TryIt lesson={lesson} t={t} onSolved={onSolved} solved={false} Editor={Editor} />); });
    expect(q('editor-stub').textContent).toBe('Your SQL');
    expect(q(`cx-table-${lesson.tables[0].name}`).querySelectorAll('[role="row"]')).toHaveLength(lesson.tables[0].rows.length + 1);
    expect(q('cx-got-empty').textContent).toContain('Your result');
    expect(q('cx-run').textContent).toBe('Run');
    expect(q('cx-submit').textContent).toBe('Submit');
    expect(q('cx-db').value).toBe('sqlite'); // the practice editor's database picker; lessons run on SQLite
    expect([...q('cx-db').options].filter((o) => !o.disabled).map((o) => o.value)).toEqual(['sqlite']);
    await click('pp-more'); // the practice editor's one-row toolbar: the rest is in More
    for (const id of ['cx-format', 'cx-reset', 'pp-dark', 'pp-font', 'pp-full', 'pp-layout-default', 'pp-layout-side', 'pp-focus']) expect(document.querySelector(`[data-testid="${id}"]`), id).toBeTruthy();
    await click('pp-more');
    expect(q('cx-hint-text')).toBeNull();
    await click('cx-hint');
    expect(q('cx-hint-text').textContent).toBe(lesson.tryIt.hint);

    const exp = { columns: lesson.tryIt.expect.columns, rows: lesson.tryIt.expect.rows };
    const wrongRows = { columns: ['price'], rows: lesson.tables[0].rows.map((r) => [r[1]]) };
    reply.current = { status: 'ok', runs: [{ expected: exp, got: wrongRows }] };
    await click('cx-run'); // Run: my rows, no verdict, no expected rows
    await ready('[data-testid="cx-got"]');
    expect(q('cx-try-hint')).toBeNull();
    expect(q('cx-expected')).toBeNull();
    await click('cx-submit');
    await ready('[data-testid="cx-try-hint"]');
    expect(q('cx-got').textContent).toContain('Your result');
    expect(q('cx-expected')).toBeTruthy();
    expect(onSolved).not.toHaveBeenCalled();

    reply.current = { status: 'ok', runs: [{ expected: exp, got: exp }] };
    await click('cx-submit');
    await ready('[data-testid="cx-try-right"]');
    expect(q('cx-try-right').textContent).toBe('Correct. Practise is open now.');
    expect(q('cx-got').querySelectorAll('[role="row"]')).toHaveLength(exp.rows.length + 1);
    expect(q('cx-expected')).toBeNull();
    expect(onSolved).toHaveBeenCalledWith(1);
  });

  it('Your result and Expected result share one wrapping row (side by side when there is room)', async () => {
    await act(async () => { root.render(<TryIt lesson={lesson} t={t} onSolved={() => {}} solved={false} Editor={Editor} />); });
    const exp = { columns: lesson.tryIt.expect.columns, rows: lesson.tryIt.expect.rows };
    reply.current = { status: 'ok', runs: [{ expected: exp, got: { columns: ['x'], rows: [[1]] } }] };
    await click('cx-submit');
    await ready('[data-testid="cx-expected"]');
    expect(q('cx-got').parentElement).toBe(q('cx-results'));
    expect(q('cx-expected').parentElement).toBe(q('cx-results'));
  });

  it('Focus mode hides the lesson tables; Side by side is remembered with practice', async () => {
    await act(async () => { root.render(<TryIt lesson={lesson} t={t} onSolved={() => {}} solved={false} Editor={Editor} />); });
    expect(q('cx-try-tables')).toBeTruthy();
    const menu = async (id) => { await click('pp-more'); await act(async () => { document.querySelector(`[data-testid="${id}"]`).click(); }); };
    await menu('pp-focus');
    expect(q('cx-try-tables')).toBeNull();
    expect(q('cx-try').dataset.focus).toBe('1');
    await menu('pp-focus');
    await menu('pp-layout-side');
    expect(q('cx-try').dataset.layout).toBe('side');
    await click('pp-more');
    expect(document.querySelector('[data-testid="pp-layout-notes"]')).toBeNull();
  });
});
