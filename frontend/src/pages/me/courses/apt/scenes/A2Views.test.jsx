// @vitest-environment happy-dom
// nm7 Courses, Aptitude visually, chapters 4 to 7: the shifts wall, the trip in stretches and the picks draw from their
// data, with the tracker showing the scene's own values. Fake data only.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import AptScene from '../AptScene';
import { ct } from '../../../../../lib/lessons/strings';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = ct('en');
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const draw = (frame) => act(() => { root.render(<AptScene frame={frame} step={{}} t={t} />); });
const tracker = () => Object.fromEntries([...q('ax-tracker').querySelectorAll('.ax-var')].map((d) => [d.querySelector('dt').textContent, d.querySelector('dd').textContent]));

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('chapter 4 to 7 scenes draw', () => {
  it('shifts: strips by who painted them, the stages and the pay', () => {
    draw({ kind: 'shifts', workers: [{ name: 'Ramu', days: 6 }, { name: 'Somu', days: 12 }], pay: 3600, phases: [{ who: ['Ramu', 'Somu'], days: 2 }, { who: ['Somu'] }], day: 3 });
    expect(q('ax-shifts')).toBeTruthy();
    expect(host.querySelectorAll('.ax-strip[data-on]')).toHaveLength(7);
    expect(q('ax-shift-badge-Ramu').getAttribute('data-off')).not.toBeNull();
    expect(tracker()['Working now']).toBe('Somu, 1 unit a day');
    expect(q('ax-shift-pay').textContent).toContain('Ramu: 4 units, ₹1,200');
  });
  it('legs: one bar per stretch, as long as its time', () => {
    draw({ kind: 'legs', legs: [{ label: 'Going', km: 120, speed: 60 }, { label: 'Back', km: 120, speed: 40 }] });
    expect(host.querySelectorAll('.a2-leg')).toHaveLength(2);
    expect(q('ax-legs').textContent).toContain('3 h');
    expect(tracker()['Whole trip']).toBe('240 / 5 = 48 km/h');
  });
  it('picks: every pick in order, then grouped', () => {
    const v = { kind: 'picks', items: ['Ravi', 'Sita', 'Arun'], r: 2 };
    draw(v);
    expect(host.querySelectorAll('.ax-leaf')).toHaveLength(6);
    draw({ ...v, group: true });
    expect(host.querySelectorAll('.a2-group')).toHaveLength(3);
    expect(tracker().Groups).toBe('6 / 2 = 3');
  });
});
