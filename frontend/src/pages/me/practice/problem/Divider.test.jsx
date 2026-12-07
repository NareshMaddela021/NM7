// @vitest-environment happy-dom
// The drag handle shared by the coding and SQL problem pages: pointer drag, arrow keys, double-click reset.
import { act, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { describe, expect, it } from 'vitest';
import Divider, { clampTo } from './Divider';
import { DEFAULTS, clampSplit } from '../../../../lib/practicePrefs';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

function Host({ start }) {
  const box = useRef(null);
  const [v, setV] = useState(start);
  return <div ref={box} data-testid="box"><Divider value={v} min={25} max={70} def={DEFAULTS.split} clamp={clampSplit} set={setV} boxRef={box} label="Resize the question panel" testid="d" /></div>;
}

describe('Divider', () => {
  it('clampTo keeps values in range and falls back to the default', () => {
    const fit = clampTo(25, 70, 42);
    expect(fit(10)).toBe(25); expect(fit(99)).toBe(70); expect(fit(50.4)).toBe(50); expect(fit('x')).toBe(42); expect(fit(undefined)).toBe(42);
  });
  it('drags as a % of the box, moves with Left / Right and resets on double-click (the coding page set-up)', () => {
    const host = document.createElement('div'); document.body.appendChild(host);
    const root = createRoot(host);
    act(() => root.render(<Host start={60} />));
    const d = host.querySelector('[data-testid="d"]');
    expect(d.getAttribute('role')).toBe('separator');
    expect(d.getAttribute('aria-orientation')).toBe('vertical');
    expect(d.getAttribute('tabindex')).toBe('0');
    host.querySelector('[data-testid="box"]').getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 400 });
    act(() => { d.dispatchEvent(new MouseEvent('pointerdown', { bubbles: true, cancelable: true })); });
    act(() => { window.dispatchEvent(new MouseEvent('pointermove', { clientX: 240 })); });
    act(() => { window.dispatchEvent(new MouseEvent('pointerup')); });
    expect(d.getAttribute('aria-valuenow')).toBe('30');
    act(() => { d.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); });
    expect(d.getAttribute('aria-valuenow')).toBe('32');
    act(() => { d.dispatchEvent(new MouseEvent('dblclick', { bubbles: true })); });
    expect(d.getAttribute('aria-valuenow')).toBe(String(DEFAULTS.split));
    act(() => root.unmount()); host.remove();
  });
});
