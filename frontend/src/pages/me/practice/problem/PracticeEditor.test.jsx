// @vitest-environment happy-dom
// The shared practice editor: one component for Coding practice, SQL practice and Courses' Try it (SQL and DSA). Its
// toolbar (picker, Format, Reset, the view tools), the notes under it, the editor, and the plain box when the editor
// can't load. The four pages import it, so they cannot drift apart.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import PracticeEditor from './PracticeEditor';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const view = { dark: false, fontSize: 14, setPrefs: () => {}, phone: false, full: false, onFullscreen: () => {}, layout: 'default', setLayout: () => {}, focus: false, setFocus: () => {} };

describe('PracticeEditor', () => {
  it('draws the picker, Format, Reset, the view tools, the notes and the editor', async () => {
    const onPick = vi.fn(); const onFormat = vi.fn(); const onReset = vi.fn(); const onChange = vi.fn();
    const Editor = ({ files, label, fontSize, onChange: ch }) => <textarea data-testid="ed" aria-label={label} data-size={fontSize} value={files[0].text} onChange={(e) => ch(files[0].name, e.target.value)} />;
    await act(async () => {
      root.render(
        <PracticeEditor picker={{ label: 'Language', value: 'b', options: [{ id: 'a', label: 'A' }, { id: 'b', label: 'B' }, { id: 'c', label: 'C', disabled: true }], onChange: onPick, testid: 'pick' }}
          onFormat={onFormat} onReset={onReset} view={view} file="x.py" text="print(1)" docKey="k" onChange={onChange} label="Your code" Editor={Editor}>
          <p data-testid="note">a note</p>
        </PracticeEditor>,
      );
    });
    expect(q('pick').value).toBe('b');
    expect(q('pick').options[2].disabled).toBe(true);
    for (const id of ['pp-format', 'pp-reset', 'pp-dark', 'pp-font', 'pp-full', 'pp-layouts', 'pp-focus', 'note']) expect(q(id), id).toBeTruthy();
    expect(q('ed').value).toBe('print(1)');
    expect(q('ed').dataset.size).toBe('14');
    await act(async () => { q('pp-format').click(); q('pp-reset').click(); });
    expect(onFormat).toHaveBeenCalled();
    expect(onReset).toHaveBeenCalled();
    await act(async () => { const s = q('pick'); s.value = 'a'; s.dispatchEvent(new Event('change', { bubbles: true })); });
    expect(onPick).toHaveBeenCalledWith('a');
  });

  it('shows the waiting note until the code is ready, and the plain box when the editor fails', async () => {
    const Failing = ({ onState }) => { onState?.('failed'); return null; };
    const onState = vi.fn();
    await act(async () => { root.render(<PracticeEditor ready={false} waiting="Loading your SQL..." file="q.sql" text="" onChange={() => {}} label="SQL" Editor={Failing} />); });
    expect(host.textContent).toContain('Loading your SQL...');
    await act(async () => { root.render(<PracticeEditor file="q.sql" text="SELECT 1" onChange={() => {}} label="SQL" Editor={Failing} onState={onState} plain={{ testid: 'plain' }} />); });
    expect(q('plain').value).toBe('SELECT 1');
    expect(onState).toHaveBeenCalledWith('failed');
  });

  it('SQL practice and both Try its use it; every coding question uses the one coding layout', () => {
    for (const f of ['../Problem.jsx', '../../courses/mode/Workspace.jsx', '../../courses/mode/dsa/DsaWorkspace.jsx']) {
      const src = readFileSync(fileURLToPath(new URL(f, import.meta.url)), 'utf8');
      expect(src, f).toMatch(/import CodingLayout from '[./]+(problem|practice\/problem)\/CodingLayout'/);
      expect(src, f).toContain('<CodingLayout');
    }
    for (const f of ['../SqlProblem.jsx', '../../courses/TryIt.jsx', '../../courses/CodeTryIt.jsx']) {
      const src = readFileSync(fileURLToPath(new URL(f, import.meta.url)), 'utf8');
      expect(src, f).toMatch(/import PracticeEditor from '[./]+(problem|practice\/problem)\/PracticeEditor'/);
      expect(src, f).toContain('<PracticeEditor');
    }
  });
  it('more: a one-row toolbar, the picker and a More menu with Format, Reset and the view tools', async () => {
    const onFormat = vi.fn(); const onReset = vi.fn();
    const Editor = () => <div data-testid="ed" />;
    await act(async () => {
      root.render(
        <PracticeEditor more picker={{ label: 'Language', value: 'a', options: [{ id: 'a', label: 'A' }], onChange: () => {}, testid: 'pick' }}
          onFormat={onFormat} onReset={onReset} view={view} file="x.py" text="" docKey="k" onChange={() => {}} label="Your code" Editor={Editor} />,
      );
    });
    const bar = host.querySelector('.pp-bar');
    expect(bar.querySelector('[data-testid="pick"]')).not.toBeNull();
    expect(bar.querySelector('[data-testid="pp-more"]')).not.toBeNull();
    for (const t of ['pp-format', 'pp-reset', 'pp-dark', 'pp-layout-default', 'pp-focus']) expect(q(t)).toBeNull();
    act(() => q('pp-more').click());
    for (const t of ['pp-reset', 'pp-dark', 'pp-font', 'pp-full', 'pp-layout-default', 'pp-focus']) expect(q(t)).not.toBeNull();
    act(() => q('pp-format').click());
    expect(onFormat).toHaveBeenCalled();
    expect(q('pp-more-panel')).toBeNull(); // used once, the menu shuts
  });
});
