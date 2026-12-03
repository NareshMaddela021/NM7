// @vitest-environment happy-dom
// pg-fg (f): during a timed coding round or a skill check the tutor shows "Hints are off" and no buttons (the server
// refuses too: backend tests/test_playground_hints.py). In free practice the buttons are there.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../../lib/auth', () => ({ useAuth: () => ({ user: { id: 'u1', role: 'customer' } }), LIVE: true }));
const state = { status: { on: true }, ask: null };
const calls = [];
vi.mock('../../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, ...opts });
      if (url.endsWith('/tutor/status')) return state.status;
      if (state.ask) throw state.ask;
      return { lines: ['Check the variable name.'], ai: true };
    }),
  };
});

const { ApiError } = await import('../../../services/http');
const { default: TutorPanel } = await import('./TutorPanel');
const { learnT } = await import('../ModeNav');
const t = learnT('en');
const OFF = 'Hints are off during this round. The AI tutor comes back when the round ends.';

let host; let root;
const q = (sel) => host.querySelector(sel);
const show = async () => {
  await act(async () => { root.render(<MemoryRouter><TutorPanel language="python" code="print(x)" error="NameError" lang="en" t={t} /></MemoryRouter>); });
};
beforeEach(() => { host = document.createElement('div'); document.body.append(host); root = createRoot(host); calls.length = 0; state.status = { on: true }; state.ask = null; });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the AI tutor and hints off', () => {
  it('in free practice the AI buttons are there and answer', async () => {
    await show();
    expect(q('[data-testid="pgl-tutor-off"]')).toBeNull();
    const review = q('[data-testid="pgl-tutor-review"]');
    expect(review).not.toBeNull();
    await act(async () => { review.click(); });
    expect(q('[data-testid="pgl-tutor-answer"]').textContent).toContain('Check the variable name.');
  });
  it('during a round it shows the plain message and no buttons (the debugger Explain too)', async () => {
    state.status = { on: false, reason: 'round', message: OFF };
    await show();
    expect(q('[data-testid="pgl-tutor-off"]').textContent).toBe(OFF);
    expect(q('[data-testid="pgl-tutor-explain"]')).toBeNull();
    expect(q('[data-testid="pgl-tutor-review"]')).toBeNull();
    expect(host.querySelectorAll('button')).toHaveLength(0);
    expect(calls.filter((c) => c.method === 'POST')).toHaveLength(0);
  });
  it('a round started in another tab: the server refusal hides the buttons', async () => {
    await show();
    state.ask = new ApiError(403, 'hints_off', OFF);
    await act(async () => { q('[data-testid="pgl-tutor-explain"]').click(); });
    expect(q('[data-testid="pgl-tutor-off"]').textContent).toBe(OFF);
    expect(q('[data-testid="pgl-tutor-answer"]')).toBeNull();
    expect(host.querySelectorAll('button')).toHaveLength(0);
  });
});
