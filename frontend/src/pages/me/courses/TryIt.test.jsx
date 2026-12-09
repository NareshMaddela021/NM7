// @vitest-environment happy-dom
// nm7 Courses, Try it's layout: the editor on the left; on the right the lesson's table(s) and "Your result" (empty
// until a run); Run and check, and Hint, which shows the lesson's hint. A right run (the runner is stubbed: it answers
// at once with the solution's rows) says Correct and tells the page, which opens Practise.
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
  it('shows the lesson table and an empty Your result, Run and check, and Hint', async () => {
    const onSolved = vi.fn();
    await act(async () => { root.render(<TryIt lesson={lesson} t={t} onSolved={onSolved} solved={false} Editor={Editor} />); });
    expect(q('editor-stub').textContent).toBe('Your SQL');
    expect(q('cx-table-products').querySelectorAll('[role="row"]')).toHaveLength(lesson.tables[0].rows.length + 1);
    expect(q('cx-got-empty').textContent).toContain('Your result');
    expect(q('cx-run').textContent).toBe('Run and check');
    expect(q('cx-hint-text')).toBeNull();
    await click('cx-hint');
    expect(q('cx-hint-text').textContent).toBe(lesson.tryIt.hint);

    const exp = { columns: lesson.tryIt.expect.columns, rows: lesson.tryIt.expect.rows };
    reply.current = { status: 'ok', runs: [{ expected: exp, got: { columns: ['price'], rows: lesson.tables[0].rows.map((r) => [r[1]]) } }] };
    await click('cx-run');
    await ready('[data-testid="cx-try-hint"]');
    expect(q('cx-got').textContent).toContain('Your result');
    expect(q('cx-expected')).toBeTruthy();
    expect(onSolved).not.toHaveBeenCalled();

    reply.current = { status: 'ok', runs: [{ expected: exp, got: exp }] };
    await click('cx-run');
    await ready('[data-testid="cx-try-right"]');
    expect(q('cx-try-right').textContent).toBe('Correct. Practise is open now.');
    expect(q('cx-got').querySelectorAll('[role="row"]')).toHaveLength(exp.rows.length + 1);
    expect(q('cx-expected')).toBeNull();
    expect(onSolved).toHaveBeenCalledWith(1);
  });
});
