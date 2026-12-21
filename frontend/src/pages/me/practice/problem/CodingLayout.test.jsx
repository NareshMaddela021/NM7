// @vitest-environment happy-dom
// The one coding layout (Practice, course coding questions, course assignments): the five left tabs in order, the
// More menu (Editor, Code, View), the always-there footer (Saved, language, Ln / Col, Debug, Run, Submit), Run switching
// to Test result, the editor settings remembered per person, the keyboard shortcuts and the phone stack.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../../../playground/CodeEditor', () => ({
  default: (props) => <textarea data-testid="stub-editor" data-font={props.fontSize} data-tab={props.tabSize} data-dark={String(!!props.dark)} data-wrap={String(props.wordWrap)} data-ac={String(props.autocomplete)} value={props.files[0].text} onChange={(e) => props.onChange(props.files[0].name, e.target.value)} />,
}));
let phone = false;
vi.mock('./EditorTools', async (orig) => ({ ...(await orig()), usePhone: () => phone }));

const { default: CodingLayout, CODING_TABS, SHORTCUTS, fitHeight } = await import('./CodingLayout');
const { prefsKey } = await import('../../../../lib/editorPrefs');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
beforeEach(() => { localStorage.clear(); phone = false; });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const $ = (t) => document.querySelector(`[data-testid="${t}"]`);
function mount(extra = {}) {
  const p = {
    tabs: { desc: <p>The problem</p>, tutorial: <p>Steps</p>, hints: <p>Hint</p>, discuss: <p>Thread</p>, subs: <p>Subs</p> },
    picker: { value: 'python', options: [{ id: 'python', label: 'Python' }, { id: 'java', label: 'Java (coming soon)', disabled: true }], onChange: vi.fn() },
    ed: { file: 'main.py', text: 'print(1)\n', docKey: 'k', onChange: vi.fn(), label: 'Code' },
    testcase: <p data-testid="t-cases">Cases</p>, result: <p data-testid="t-result">Result</p>,
    onRun: vi.fn(), onSubmit: vi.fn(), onDebug: vi.fn(), onReset: vi.fn(), onFormat: vi.fn(), langLabel: 'Python',
    ...extra,
  };
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  act(() => root.render(<CodingLayout {...p} />));
  return p;
}

describe('CodingLayout', () => {
  it('has exactly the five left tabs in order, Description first', () => {
    mount();
    const tabs = [...document.querySelectorAll('.cl-left [role="tab"]')].map((b) => b.textContent);
    expect(tabs).toEqual(['Description', 'Tutorial', 'Hints', 'Discuss', 'My submissions']);
    expect(CODING_TABS.map(([, l]) => l)).toEqual(tabs);
    expect($('cl-body-desc').textContent).toBe('The problem');
    act(() => $('cl-tab-discuss').click());
    expect($('cl-body-discuss').textContent).toBe('Thread');
  });

  it('shows the footer with Saved, the language, Ln / Col and Debug, Run, Submit', () => {
    mount();
    expect($('cl-status').textContent).toContain('Saved');
    expect($('cl-status').textContent).toContain('Python');
    expect($('cl-status').textContent).toContain('Ln 1, Col 1');
    for (const t of ['cl-debug', 'cl-run', 'cl-submit']) expect($(t)).not.toBeNull();
  });

  it('Run, Debug and Submit switch to Test result and call the page', () => {
    const p = mount();
    expect($('t-cases')).not.toBeNull();
    act(() => $('cl-run').click());
    expect(p.onRun).toHaveBeenCalledTimes(1);
    expect($('cl-btab-result').getAttribute('aria-selected')).toBe('true');
    expect($('t-result')).not.toBeNull();
    act(() => $('cl-btab-cases').click());
    act(() => $('cl-submit').click());
    expect(p.onSubmit).toHaveBeenCalledTimes(1);
    expect($('t-result')).not.toBeNull();
    act(() => $('cl-debug').click());
    expect(p.onDebug).toHaveBeenCalledTimes(1);
  });

  it('Ctrl + Enter runs and Ctrl + Shift + Enter submits', () => {
    const p = mount();
    act(() => $('stub-editor').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', ctrlKey: true, bubbles: true })));
    expect(p.onRun).toHaveBeenCalledTimes(1);
    act(() => $('stub-editor').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', ctrlKey: true, shiftKey: true, bubbles: true })));
    expect(p.onSubmit).toHaveBeenCalledTimes(1);
  });

  it('a disabled language shows in the picker but cannot be chosen', () => {
    mount();
    const java = [...$('cl-lang').options].find((o) => o.value === 'java');
    expect(java.textContent).toBe('Java (coming soon)');
    expect(java.disabled).toBe(true);
  });

  it('More has Editor, Code and View; settings reach the editor and are remembered per person', () => {
    const p = mount();
    act(() => $('cl-more').click());
    const panel = $('cl-more-panel');
    expect([...panel.querySelectorAll('.cl-mh')].map((x) => x.textContent)).toEqual(['Editor', 'Code', 'View']);
    for (const t of ['cl-font', 'cl-tabsize', 'cl-theme', 'cl-autocomplete', 'cl-wrap', 'cl-format', 'cl-copy', 'cl-reset', 'cl-full', 'cl-shortcuts']) expect($(t)).not.toBeNull();
    expect([...$('cl-font').options].map((o) => Number(o.value))).toEqual([12, 13, 14, 15, 16, 17, 18]);
    expect([...$('cl-tabsize').options].map((o) => Number(o.value))).toEqual([2, 4]);
    act(() => { const s = $('cl-font'); s.value = '17'; s.dispatchEvent(new Event('change', { bubbles: true })); });
    act(() => { const s = $('cl-tabsize'); s.value = '2'; s.dispatchEvent(new Event('change', { bubbles: true })); });
    act(() => { const s = $('cl-theme'); s.value = 'dark'; s.dispatchEvent(new Event('change', { bubbles: true })); });
    act(() => $('cl-autocomplete').click());
    act(() => $('cl-wrap').click());
    const ed = $('stub-editor');
    expect(ed.dataset.font).toBe('17');
    expect(ed.dataset.tab).toBe('2');
    expect(ed.dataset.dark).toBe('true');
    expect(ed.dataset.ac).toBe('false');
    expect(ed.dataset.wrap).toBe('false');
    const saved = JSON.parse(localStorage.getItem(prefsKey()));
    expect(saved).toMatchObject({ fontSize: 17, tabSize: 2, theme: 'dark', autocomplete: false, wordWrap: false });
    act(() => $('cl-reset').click());
    expect(p.onReset).toHaveBeenCalled();
    expect($('cl-more-panel')).toBeNull();
  });

  it('Keyboard shortcuts opens a dialog that Esc closes', () => {
    mount();
    act(() => $('cl-more').click());
    act(() => $('cl-shortcuts').click());
    const d = $('cl-shortcuts-dialog');
    expect(d.getAttribute('aria-modal')).toBe('true');
    expect(d.textContent).toContain('Ctrl + Enter');
    expect(SHORTCUTS.length).toBeGreaterThan(4);
    act(() => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })));
    expect($('cl-shortcuts-dialog')).toBeNull();
  });

  it('has drag handles between the panes on a computer, and stacks problem over code on a phone', () => {
    mount();
    expect($('cl-divider')).not.toBeNull();
    expect($('cl-divider-y')).not.toBeNull();
    act(() => root.unmount()); host.remove();
    phone = true;
    mount();
    const lay = $('cl-layout');
    expect(lay.hasAttribute('data-phone')).toBe(true);
    expect($('cl-divider')).toBeNull();
    const kids = [...lay.children].map((e) => e.className);
    expect(kids[0]).toContain('cl-left');
    expect(kids[1]).toContain('cl-right');
    expect($('cl-foot')).not.toBeNull();
  });

  it('fits the window from its top, never below a usable height', () => {
    expect(fitHeight(120, 674)).toBe(542);
    expect(fitHeight(120, 300)).toBe(420);
  });

  it('has Layouts and Focus mode beside Previous / Next, and remembers the layout', () => {
    mount({ top: <nav data-testid="t-top">Previous Next</nav>, notes: { value: 'my idea', onChange: vi.fn(), where: 'Saved in this browser' }, debugPanel: <section data-testid="t-debug">Steps</section> });
    const bar = document.querySelector('.cl-topbar');
    expect(bar.contains($('t-top'))).toBe(true);
    expect(bar.contains($('pp-layouts'))).toBe(true);
    expect(bar.contains($('pp-focus'))).toBe(true);
    expect($('pp-workspace') || $('cl-layout')).not.toBeNull();
    expect($('cl-layout').dataset.layout).toBe('default');
    act(() => $('pp-layouts').click());
    expect([...document.querySelectorAll('[data-testid^="pp-layout-"]')].map((b) => b.dataset.testid))
      .toEqual(['pp-layout-menu', 'pp-layout-default', 'pp-layout-side', 'pp-layout-notes', 'pp-layout-debug', 'pp-layout-focus']);
    act(() => $('pp-layout-notes').click());
    expect($('cl-layout').dataset.layout).toBe('notes');
    expect($('pp-notes').textContent).toContain('Saved in this browser');
    expect($('pp-notes').querySelector('textarea').value).toBe('my idea');
    expect($('cl-divider-y')).toBeNull();
    expect(JSON.parse(localStorage.getItem(prefsKey())).layout).toBe('notes');
    act(() => $('pp-layouts').click());
    act(() => $('pp-layout-debug').click());
    expect($('t-debug')).not.toBeNull();
    expect($('cl-run')).not.toBeNull();
    act(() => $('pp-layouts').click());
    act(() => $('pp-layout-side').click());
    expect($('cl-three')).not.toBeNull();
    expect($('pp-notes')).toBeNull();
    expect($('t-cases')).not.toBeNull();
    act(() => $('pp-layouts').click());
    act(() => $('pp-layout-default').click());
    expect($('cl-divider-y')).not.toBeNull();
  });

  it('Focus mode hides the question and the divider; pressing it again brings them back', () => {
    mount();
    expect($('cl-tab-desc')).not.toBeNull();
    act(() => $('pp-focus').click());
    expect($('cl-layout').dataset.focus).toBe('1');
    expect($('cl-tab-desc')).toBeNull();
    expect($('cl-divider')).toBeNull();
    expect($('pp-focus').textContent).toBe('Exit focus');
    expect($('cl-submit')).not.toBeNull();
    act(() => $('pp-focus').click());
    expect($('cl-tab-desc')).not.toBeNull();
    act(() => $('pp-layouts').click());
    act(() => $('pp-layout-focus').click());
    expect($('cl-tab-desc')).toBeNull();
  });

  it('has no Layouts or Focus mode on a phone', () => {
    phone = true;
    localStorage.setItem(prefsKey(), JSON.stringify({ layout: 'notes' }));
    mount();
    expect($('pp-layouts')).toBeNull();
    expect($('pp-focus')).toBeNull();
    expect($('pp-notes')).toBeNull();
  });
});
