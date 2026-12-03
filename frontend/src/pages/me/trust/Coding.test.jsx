// @vitest-environment happy-dom
// pg-fg (g): the skill check's coding task uses the playground's Monaco editor (lazy, its own chunk), keeps the plain
// text box while it loads, if it fails and on request, and sends the answer exactly as before (same API, same body,
// the T14 typing replay included).
import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const ed = { mode: 'ready' };
vi.mock('../../playground/CodeEditor', async () => {
  const React = await import('react');
  const Fake = React.forwardRef(function Fake({ files, onChange, onState, label, docKey }, ref) {
    React.useImperativeHandle(ref, () => ({ focus: () => {} }));
    React.useEffect(() => { onState?.(ed.mode); }, []); // eslint-disable-line react-hooks/exhaustive-deps
    const [v, setV] = React.useState(files[0].text);
    React.useEffect(() => { setV(files[0].text); }, [docKey]); // eslint-disable-line react-hooks/exhaustive-deps
    if (ed.mode !== 'ready') return <div data-testid="pg-editor" data-state={ed.mode} />;
    return <div data-testid="pg-editor" data-state="ready" data-file={files[0].name}><textarea aria-label={label} data-testid="fake-monaco" value={v} onChange={(e) => { setV(e.target.value); onChange(files[0].name, e.target.value); }} /></div>;
  });
  return { default: Fake };
});
const calls = [];
vi.mock('../../../services/http', async (real) => ({
  ...(await real()),
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, ...opts });
    if (url.endsWith('/submit')) return { submission: { status: 'done', line: '5 of 5 hidden tests passed' } };
    return {};
  }),
}));

const { default: Coding } = await import('./Coding');

const cv = {
  languages: [{ key: 'python', label: 'Python 3', starter: '# start\n' }, { key: 'java', label: 'Java', starter: 'public class Main {}\n' }],
  draft: null, runsLeft: 5, submission: null, consent: { given: true, title: 'Coding replay' }, replayMax: { events: 20000, bytes: 200000 },
  samples: [{ name: 'Sample 1', stdin: '1', expected: '1' }], hiddenCount: 5, limits: { cpuS: 2, memoryMb: 256 },
};
let host; let root; let done;
const q = (sel) => host.querySelector(sel);
const setValue = (el, v) => {
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, v);
  el.dispatchEvent(new Event('input', { bubbles: true }));
};
const flush = async () => { for (let i = 0; i < 5; i += 1) await act(async () => { await Promise.resolve(); }); };
const show = async () => {
  await act(async () => { root.render(<Coding attempt={{ id: 'a1' }} task={{ coding: cv }} left={600} onDone={(x) => { done = x; }} onCancel={() => {}} />); });
  await flush();
};
const submitBody = () => calls.find((c) => c.url === '/api/me/trust/code/a1/submit');

beforeEach(() => {
  host = document.createElement('div'); document.body.append(host); root = createRoot(host);
  calls.length = 0; ed.mode = 'ready'; done = null;
  window.confirm = () => true;
  try { localStorage.clear(); } catch { /* none */ }
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the skill check coding task editor', () => {
  it('uses the Monaco editor, and the answer and the typing replay go to the same API as before', async () => {
    await show();
    expect(q('[data-testid="ct-monaco"]')).not.toBeNull();
    expect(q('[data-testid="ct-code-input"]')).toBeNull(); // the plain box gives way once the editor is ready
    const box = q('[data-testid="fake-monaco"]');
    expect(box.getAttribute('aria-label')).toContain('Ctrl+M');
    await act(async () => { setValue(box, '# start\nprint(1)\n'); });
    await act(async () => { box.dispatchEvent(new Event('paste', { bubbles: true })); setValue(box, '# start\nprint(1)\nprint(2)\n'); });
    await act(async () => { q('[data-testid="ct-submit"]').click(); });
    await flush();
    const s = submitBody();
    expect(s.method).toBe('POST');
    expect(Object.keys(s.body).sort()).toEqual(['blurMs', 'blurs', 'language', 'replay', 'source', 'stats']);
    expect(s.body.language).toBe('python');
    expect(s.body.source).toBe('# start\nprint(1)\nprint(2)\n');
    expect(s.body.stats).toEqual({ typed: 9, pasted: 9, largestPaste: 9 });
    const r = s.body.replay;
    expect(r.v).toBe(1);
    expect(r.start).toBe('# start\n');
    expect(r.events.map((e) => e[1])).toEqual(['e', 'p']);
    expect(r.events[1][4]).toBe('print(2)\n');
    expect(calls.some((c) => c.url === '/api/me/skill-checks/a1')).toBe(true);
    expect(done).not.toBeNull();
  });

  it('a language switch puts the new starter in the editor and the replay', async () => {
    await show();
    const sel = q('[data-testid="ct-lang"]');
    await act(async () => { sel.value = 'java'; sel.dispatchEvent(new Event('change', { bubbles: true })); });
    expect(q('[data-testid="pg-editor"]').getAttribute('data-file')).toBe('Main.java');
    expect(q('[data-testid="fake-monaco"]').value).toBe('public class Main {}\n');
    await act(async () => { q('[data-testid="ct-submit"]').click(); });
    await flush();
    const s = submitBody();
    expect(s.body.language).toBe('java');
    expect(s.body.source).toBe('public class Main {}\n');
    expect(s.body.replay.events.map((e) => e[1])).toEqual(['s']);
  });

  it('if the editor fails to load, the plain text box stays and works the same', async () => {
    ed.mode = 'failed';
    await show();
    expect(q('[data-testid="ct-editor-failed"]')).not.toBeNull();
    const box = q('[data-testid="ct-code-input"]');
    expect(box).not.toBeNull();
    await act(async () => { setValue(box, '# start\nx = 1\n'); });
    await act(async () => { q('[data-testid="ct-submit"]').click(); });
    await flush();
    expect(submitBody().body.source).toBe('# start\nx = 1\n');
    expect(submitBody().body.replay.events.map((e) => e[1])).toEqual(['e']);
  });

  it('while the editor loads, the plain box is there to type in', async () => {
    ed.mode = 'loading';
    await show();
    expect(q('[data-testid="ct-code-input"]')).not.toBeNull();
    expect(q('[data-testid="ct-editor-mode"]').textContent).toContain('You can type here meanwhile');
  });

  it('a keyboard button switches to the plain text box and back, remembered on this device', async () => {
    await show();
    const btn = q('[data-testid="ct-use-plain"]');
    expect(btn.tagName).toBe('BUTTON');
    await act(async () => { btn.click(); });
    expect(q('[data-testid="ct-code-input"]')).not.toBeNull();
    expect(q('[data-testid="ct-monaco"]')).toBeNull();
    expect(localStorage.getItem('nm7.code.plain')).toBe('1');
    await act(async () => { root.unmount(); });
    root = createRoot(host);
    await show();
    expect(q('[data-testid="ct-code-input"]')).not.toBeNull(); // still the plain box
    await act(async () => { q('[data-testid="ct-use-editor"]').click(); });
    await flush();
    expect(q('[data-testid="ct-monaco"]')).not.toBeNull();
    expect(localStorage.getItem('nm7.code.plain')).toBeNull();
  });

  it('the editor is never in the coding task chunk itself (loaded on demand)', () => {
    const src = readFileSync('src/pages/me/trust/Coding.jsx', 'utf8') // vitest runs from frontend/;
    expect(src).toMatch(/import\('\.\.\/\.\.\/playground\/CodeEditor'\)/);
    expect(src).not.toMatch(/from '\.\.\/\.\.\/playground\/CodeEditor'/);
    expect(src).not.toMatch(/monaco-editor/);
  });
});
