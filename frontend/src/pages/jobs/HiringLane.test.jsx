// @vitest-environment happy-dom
// "Companies hiring on Nm7": the lane keeps the server's order (best match first), shows "Usually replies in N days"
// only when the server sent a number, and is not shown at all without such jobs.
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import HiringLane from './HiringLane';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let answer = { items: [] };
vi.mock('../../lib/jobBoard', async (orig) => ({ ...(await orig()), hiringOnNm7: () => Promise.resolve(answer) }));
vi.mock('../../components/JobActions', () => ({ default: () => null }));

const job = (id, title, match, replyDays) => ({ id, slug: id, title, displayTitle: title, company: { name: `Co ${id}` }, locations: ['Hyderabad'], match: match == null ? null : { score: match }, replyDays });

let root; let el;
async function show() {
  el = document.createElement('div');
  document.body.appendChild(el);
  root = createRoot(el);
  await act(async () => { root.render(<MemoryRouter><HiringLane /></MemoryRouter>); });
  await act(async () => {});
}
afterEach(() => { act(() => root.unmount()); el.remove(); });

describe('HiringLane', () => {
  it('is hidden when there are no company jobs', async () => {
    answer = { items: [] };
    await show();
    expect(el.querySelector('[data-testid="hiring-lane"]')).toBeNull();
  });

  it('keeps the order and shows the reply badge only with real data', async () => {
    answer = { items: [job('a', 'Data Analyst', 92, 3), job('b', 'Java Developer', 40, null), job('c', 'Support Lead', 30, 1)] };
    await show();
    expect(el.querySelector('#lane-h').textContent).toBe('Companies hiring on Nm7');
    const cards = [...el.querySelectorAll('[data-testid="lane-job"]')];
    expect(cards.map((c) => c.querySelector('a').textContent)).toEqual(['Data Analyst', 'Java Developer', 'Support Lead']);
    expect(cards[0].textContent).toContain('92% match');
    expect(cards[0].querySelector('[data-testid="reply-badge"]').textContent).toBe('Usually replies in 3 days');
    expect(cards[1].querySelector('[data-testid="reply-badge"]')).toBeNull();
    expect(cards[2].querySelector('[data-testid="reply-badge"]').textContent).toBe('Usually replies in 1 day');
  });
});
