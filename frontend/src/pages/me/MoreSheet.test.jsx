// @vitest-environment happy-dom
// The phone "More" sheet: Back and Close buttons in its header, the phone's Back closes it, and links still work.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, Link, Routes, Route, useLocation } from 'react-router-dom';
import MoreSheet from './MoreSheet';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host; let onClose;

function Where() { return <span data-testid="where">{useLocation().pathname}</span>; }

function mount() {
  act(() => root.render(
    <MemoryRouter initialEntries={['/me']}>
      <Routes><Route path="*" element={<Where />} /></Routes>
      <MoreSheet onClose={onClose}><Link to="/me/jobs">Jobs</Link></MoreSheet>
    </MemoryRouter>,
  ));
}
const byLabel = (l) => host.querySelector(`button[aria-label="${l}"]`);

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); onClose = vi.fn(); });
afterEach(async () => {
  act(() => root.unmount()); host.remove(); vi.useRealTimers();
  await new Promise((r) => { setTimeout(r, 20); }); // the closed sheet takes its history entry off on the next tick
  vi.restoreAllMocks();
});

describe('phone More sheet', () => {
  it('has a header with Back and Close buttons that both close it (44px targets)', () => {
    mount();
    const back = byLabel('Back, close the More menu');
    const close = byLabel('Close the More menu');
    expect(host.querySelector('[data-testid="more-sheet-head"]').textContent).toContain('More');
    for (const b of [back, close]) { expect(b.style.minHeight).toBe('44px'); expect(b.style.minWidth).toBe('44px'); }
    act(() => back.click()); act(() => close.click());
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it('pushes a history entry on open, and Back (popstate) closes the sheet', () => {
    const push = vi.spyOn(window.history, 'pushState');
    mount();
    expect(push).toHaveBeenCalledTimes(1);
    expect(window.history.state.nm7Sheet).toMatch(/^sheet-/);
    act(() => { window.dispatchEvent(new PopStateEvent('popstate')); });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('takes its entry back off when it is closed another way', () => {
    vi.useFakeTimers();
    const back = vi.spyOn(window.history, 'back').mockImplementation(() => {});
    mount();
    act(() => root.render(<div />));
    vi.runAllTimers();
    expect(back).toHaveBeenCalledTimes(1);
  });

  it('a link inside the sheet still navigates (replacing the sheet entry)', () => {
    mount();
    act(() => host.querySelector('a').click());
    expect(host.querySelector('[data-testid="where"]').textContent).toBe('/me/jobs');
  });
});
