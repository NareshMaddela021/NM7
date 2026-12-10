// @vitest-environment happy-dom
// PR F item 12: the editor toolbar's More menu (Format, Reset, Dark, font size, Full screen, Layouts, Focus mode).
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import MoreMenu from './MoreMenu';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
afterEach(() => { act(() => root.unmount()); host.remove(); });
const $ = (t) => host.querySelector(`[data-testid="${t}"]`);
function mount(props = {}) {
  const p = { dark: false, fontSize: 14, setPrefs: vi.fn(), phone: false, full: false, onFullscreen: vi.fn(), layout: 'default', setLayout: vi.fn(), focus: false, setFocus: vi.fn(), format: vi.fn(), ...props };
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  act(() => root.render(<MoreMenu {...p} tools={(close) => <button type="button" data-testid="pp-format" onClick={() => { p.format(); close(); }}>Format</button>} />));
  return p;
}
const open = () => act(() => $('pp-more').click());

describe('More menu', () => {
  it('is shut at first, opens as a labelled panel and closes with Esc, giving focus back', () => {
    mount();
    expect($('pp-more-panel')).toBeNull();
    expect($('pp-more').getAttribute('aria-expanded')).toBe('false');
    open();
    expect($('pp-more').getAttribute('aria-expanded')).toBe('true');
    expect($('pp-more-panel').getAttribute('role')).toBe('dialog');
    for (const t of ['pp-format', 'pp-dark', 'pp-font', 'pp-full', 'pp-layout-default', 'pp-layout-side', 'pp-layout-notes', 'pp-layout-debug', 'pp-focus']) expect($(t)).not.toBeNull();
    act(() => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })));
    expect($('pp-more-panel')).toBeNull();
    expect(document.activeElement).toBe($('pp-more'));
  });
  it('Dark and font size keep it open; Format, a layout and Focus mode close it', () => {
    const p = mount();
    open();
    act(() => $('pp-dark').click());
    expect(p.setPrefs).toHaveBeenCalledWith({ dark: true });
    act(() => { const s = $('pp-font'); s.value = '18'; s.dispatchEvent(new Event('change', { bubbles: true })); });
    expect(p.setPrefs).toHaveBeenCalledWith({ fontSize: 18 });
    expect($('pp-more-panel')).not.toBeNull();
    act(() => $('pp-format').click());
    expect(p.format).toHaveBeenCalled();
    expect($('pp-more-panel')).toBeNull();
    open();
    act(() => $('pp-layout-side').click());
    expect(p.setLayout).toHaveBeenCalledWith('side');
    expect(p.setFocus).toHaveBeenCalledWith(false);
    expect($('pp-more-panel')).toBeNull();
    open();
    act(() => $('pp-focus').click());
    expect(p.setFocus).toHaveBeenCalledWith(true);
    expect($('pp-more-panel')).toBeNull();
  });
  it('a click outside closes it; on a phone it has no layouts, focus or full screen', () => {
    mount({ phone: true });
    open();
    expect($('pp-layout-default')).toBeNull();
    expect($('pp-focus')).toBeNull();
    expect($('pp-full')).toBeNull();
    act(() => document.body.dispatchEvent(new Event('pointerdown', { bubbles: true })));
    expect($('pp-more-panel')).toBeNull();
  });
});
