// @vitest-environment happy-dom
// Python typed with JavaScript picked: a hint with a one-click switch that keeps the code.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

const setCode = vi.fn();
const setPrefs = vi.fn();
let prefs = { lang: 'javascript', layout: 'default', split: 42, dark: false, fontSize: 14 };
let codes = { javascript: 'def top_score(nums):\n    return max(nums)\n' };
vi.mock('../../playground/CodeEditor', () => ({ default: () => <div data-testid="code-editor" /> }));
vi.mock('../../../lib/codingStore', () => ({
  useProblem: () => ({ saved: { codes, notes: '', submissions: [], solved: false }, setCode, setNotes: () => {}, passed: () => {}, submitted: () => {}, saving: false, savedOnce: true, error: '' }),
}));
vi.mock('../../../lib/practicePrefs', async (orig) => ({ ...(await orig()), usePracticePrefs: () => [prefs, setPrefs] }));
const { default: Problem } = await import('./Problem');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
const mount = () => {
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  act(() => root.render(
    <MemoryRouter initialEntries={['/me/practice/coding/arrays-e1']}>
      <Routes><Route path="/me/practice/coding/:id" element={<Problem />} /></Routes>
    </MemoryRouter>,
  ));
};
afterEach(() => { act(() => root.unmount()); host.remove(); setCode.mockClear(); setPrefs.mockClear(); });

describe('code in the other language', () => {
  it('offers to switch to Python and keeps the code', () => {
    mount();
    const hint = host.querySelector('[data-testid="pp-other-lang"]');
    expect(hint.textContent).toContain('This looks like Python. Switch the language to Python?');
    act(() => host.querySelector('[data-testid="pp-other-lang-yes"]').click());
    expect(setCode).toHaveBeenCalledWith('python', codes.javascript);
    expect(setPrefs).toHaveBeenCalledWith({ lang: 'python' });
  });
  it('says nothing when the code matches the language', () => {
    prefs = { ...prefs, lang: 'python' }; codes = { python: 'def top_score(nums):\n    return max(nums)\n' };
    mount();
    expect(host.querySelector('[data-testid="pp-other-lang"]')).toBeNull();
  });
});
