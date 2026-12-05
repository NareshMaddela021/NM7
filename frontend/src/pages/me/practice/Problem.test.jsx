// Practice problem page 2.0: two panels, the left tabs, the language picker, layouts, Run / Submit / Debug.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { Hints } from './problem/Question';
import { headline } from './problem/TestPanel';
import { LAYOUTS, clampSplit, DEFAULTS } from '../../../lib/practicePrefs';

vi.mock('../../playground/CodeEditor', () => ({ default: () => <div data-testid="code-editor" /> }));
const { default: Problem } = await import('./Problem');

const draw = (id) => renderToStaticMarkup(
  <MemoryRouter initialEntries={[`/me/practice/coding/${id}`]}>
    <Routes><Route path="/me/practice/coding/:id" element={<Problem />} /></Routes>
  </MemoryRouter>,
);

describe('practice problem page 2.0', () => {
  it('shows the question tabs, the language picker and the buttons', () => {
    const out = draw('basics-e1');
    for (const t of ['Description', 'Hints', 'Solution', 'My submissions', 'Testcase', 'Test result']) expect(out).toContain(`>${t}<`);
    expect(out).toContain('Even or odd');
    for (const l of ['Python', 'JavaScript', 'Java', 'C++']) expect(out).toContain(`>${l}<`);
    expect(out).toContain('data-testid="px-run"');
    expect(out).toContain('data-testid="pp-submit"');
    expect(out).toContain('data-testid="pp-debug-btn"');
    expect(out).toContain('Example 1');
  });
  it('layouts, split and headlines', () => {
    expect(LAYOUTS.map((l) => l.id)).toEqual(['default', 'side', 'notes', 'debug']);
    expect(DEFAULTS.lang).toBe('python');
    expect(clampSplit(5)).toBe(25);
    expect(clampSplit(99)).toBe(70);
    expect(headline({ status: 'ok', kind: 'submit', cases: [{ ok: true }, { ok: true }] })).toBe('Accepted');
    expect(headline({ status: 'ok', kind: 'submit', cases: [{ ok: true }, { ok: false }] })).toBe('Wrong answer');
    expect(headline({ status: 'ok', kind: 'run', cases: [{ ok: true }, { ok: null }] })).toBe('All passed');
    expect(headline({ status: 'soon' })).toBe('Coming soon');
  });
  it('hints start closed', () => {
    const out = renderToStaticMarkup(<Hints hints={['a', 'b']} />);
    expect(out).toContain('Hint 1');
    expect(out).toContain('aria-expanded="false"');
  });
});
