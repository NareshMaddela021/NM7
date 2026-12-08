// @vitest-environment happy-dom
// Share after practice: the server's share block decides. The "Today's set done" panel (Day N streak, All 5 done,
// points, with the Activity streak named; Share my streak, Send to friends, Back to Daily practice) shows once and never comes back after Close; the
// first practice of the day gets only the small "Activity streak: day N - Share" note; the Share button shows only on a first solve.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../services/http', async (real) => ({ ...(await real()), LIVE: true, http: vi.fn(async () => ({ milestone: null })) }));
vi.mock('./SharePrompt', () => ({ default: ({ what, label, testid }) => <button type="button" data-testid={testid} data-what={JSON.stringify(what)}>{label}</button> }));
vi.mock('./ShareCardSheet', () => ({ default: ({ what, start }) => <div data-testid="sheet" data-what={JSON.stringify(what)} data-start={start || ''} /> }));

const { default: PracticeShare, FirstSolveShare } = await import('./PracticeShare');

let host; let root;
const q = (sel) => document.querySelector(sel);
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const show = async (el) => { await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); }); await flush(); };
const click = async (sel) => { await act(async () => { q(sel).click(); }); await flush(); };

const PANEL = { panel: true, note: false, firstSolve: true, streak: 9, points: 64 };
const NOTE = { panel: false, note: true, firstSolve: true, streak: 3, points: 2 };
const NOTHING = { panel: false, note: false, firstSolve: false, streak: 0, points: 0 };

beforeEach(() => {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(async () => { await act(async () => root.unmount()); host.remove(); document.body.innerHTML = ''; });

describe('PracticeShare', () => {
  it('shows the panel when the server says so, with its three actions', async () => {
    await show(<PracticeShare share={PANEL} />);
    const panel = q('[data-testid="ps-panel"]');
    expect(panel.textContent).toContain('All 5 done today - Activity streak: day 9 - +64 points');
    expect(panel.querySelector('svg')).not.toBeNull(); // the fire icon, never an emoji
    expect(q('[data-testid="ps-back-daily"]').getAttribute('href')).toBe('/me/practice/daily');
    await click('[data-testid="ps-send-friends"]');
    expect(q('[data-testid="sheet"]').dataset.start).toBe('friends');
    expect(JSON.parse(q('[data-testid="sheet"]').dataset.what)).toEqual({ kind: 'daily' });
  });

  it('the panel shows once: it stays through the next answer and never comes back after Close', async () => {
    await show(<PracticeShare share={PANEL} />);
    await show(<PracticeShare share={{ ...NOTHING }} />); // the next answer: the server offers nothing
    expect(q('[data-testid="ps-panel"]')).not.toBeNull();
    await click('[data-testid="ps-close"]');
    expect(q('[data-testid="ps-panel"]')).toBeNull();
    await show(<PracticeShare share={{ ...NOTHING, firstSolve: true }} />);
    expect(q('[data-testid="ps-panel"]')).toBeNull();
  });

  it('nothing when the server offers nothing', async () => {
    await show(<PracticeShare share={NOTHING} />);
    expect(host.textContent).toBe('');
    await show(<PracticeShare share={null} />);
    expect(host.textContent).toBe('');
  });

  it('the first practice of the day: only the small note, no panel', async () => {
    await show(<PracticeShare share={NOTE} />);
    expect(q('[data-testid="ps-panel"]')).toBeNull();
    expect(q('[data-testid="ps-note"]').textContent).toContain('Activity streak: day 3 -');
    expect(q('[data-testid="ps-note"] [title]').getAttribute('title')).toBe('Days in a row with any practice.');
    expect(q('[data-testid="ps-note"] svg')).not.toBeNull();
    await click('[data-testid="ps-note-share"]');
    expect(JSON.parse(q('[data-testid="sheet"]').dataset.what)).toEqual({ kind: 'streak' });
  });

  it('the panel replaces the note when the set is finished later the same visit', async () => {
    await show(<PracticeShare share={NOTE} />);
    await show(<PracticeShare share={PANEL} />);
    expect(q('[data-testid="ps-note"]')).toBeNull();
    expect(q('[data-testid="ps-panel"]')).not.toBeNull();
  });
});

describe('FirstSolveShare', () => {
  it('the Share button only on the first solve', async () => {
    const what = { kind: 'answer', item: 'apt-percentages-e1' };
    await show(<FirstSolveShare share={{ ...NOTHING, firstSolve: true }} what={what} testid="ap-share" />);
    expect(JSON.parse(q('[data-testid="ap-share"]').dataset.what)).toEqual(what);
    await show(<FirstSolveShare share={{ ...NOTHING, firstSolve: false }} what={what} testid="ap-share" />);
    expect(q('[data-testid="ap-share"]')).toBeNull();
    await show(<FirstSolveShare share={null} what={what} testid="ap-share" />);
    expect(q('[data-testid="ap-share"]')).toBeNull();
  });
});
