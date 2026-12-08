// @vitest-environment happy-dom
// Send to nm7 friends: each friend with our friend streak, pick several, a counter with today's cards left (each
// friend uses one), an optional note with no links, one POST /api/me/friends/cards (never a public share card), and
// with no friends yet "People you may know from your college" with Add. Fake people only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let overview;
vi.mock('../services/http', async (real) => ({
  ...(await real()),
  LIVE: true,
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, method: opts.method || 'GET', body: opts.body });
    if (url === '/api/me/friends') return overview;
    if (url === '/api/me/friends/cards') return { sent: opts.body.to.length, skipped: 0, cardsLeftToday: 18 };
    if (url === '/api/me/friends/unread') return { unread: 0 };
    return { status: 'pending' };
  }),
}));

const { default: FriendPicker } = await import('./FriendPicker');
const { friendCardFor, cardRouteOk, cardButton } = await import('../lib/shareCards');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (el) => { await act(async () => { (typeof el === 'string' ? q(el) : el).click(); }); await flush(); };
const type = async (sel, value) => {
  const el = q(sel);
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const show = async (props) => { await act(async () => { root.render(<MemoryRouter><FriendPicker card={{ kind: 'streak' }} {...props} /></MemoryRouter>); }); await flush(); };
const posts = () => calls.filter((c) => c.method === 'POST');

beforeEach(() => {
  calls.length = 0;
  overview = {
    friends: [
      { id: 'u-asha', name: 'Asha Rao', initials: 'AR', streak: 4 },
      { id: 'u-ravi', name: 'Ravi Kumar', initials: 'RK', streak: 0 },
      { id: 'u-meena', name: 'Meena Iyer', initials: 'MI', streak: 12 },
    ],
    suggestions: [{ id: 'u-kiran', name: 'Kiran Das', initials: 'KD', why: 'Same college' }],
    cardsLeftToday: 20,
  };
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(async () => { await act(async () => root.unmount()); host.remove(); document.body.innerHTML = ''; });

describe('FriendPicker', () => {
  it('shows each friend with the streak and counts cards left', async () => {
    await show();
    const streaks = qa('[data-testid="fp-streak"]').map((e) => e.textContent);
    expect(streaks).toEqual(['4-day friend streak', 'No friend streak yet', '12-day friend streak']);
    expect(q('[data-testid="fp-streak"] svg')).not.toBeNull();
    expect(q('[data-testid="fp-count"]').textContent).toBe('0 selected · 20 cards left today');
    expect(q('[data-testid="fp-send"]').disabled).toBe(true);
    expect(document.body.textContent).toContain('No public link is made');
  });

  it('picks several friends, adds a note and sends one request for all of them', async () => {
    const onDone = vi.fn();
    await show({ onDone });
    const boxes = qa('[data-testid="fp-pick"]');
    await click(boxes[0]);
    await click(boxes[2]);
    expect(q('[data-testid="fp-count"]').textContent).toBe('2 selected · 20 cards left today');
    expect(q('[data-testid="fp-send"]').textContent).toContain('Send to 2 friends');
    await type('[data-testid="fp-note"]', 'see example.com');
    expect(q('[data-testid="fp-note-hint"]').textContent).toContain('can’t have links');
    expect(q('[data-testid="fp-send"]').disabled).toBe(true);
    await type('[data-testid="fp-note"]', 'a'.repeat(201));
    expect(q('[data-testid="fp-send"]').disabled).toBe(true);
    await type('[data-testid="fp-note"]', 'Your turn tomorrow');
    await act(async () => { q('[data-testid="fp"]').requestSubmit(); });
    await flush();
    expect(posts()).toHaveLength(1);
    expect(posts()[0]).toEqual({ url: '/api/me/friends/cards', method: 'POST', body: { to: ['u-asha', 'u-meena'], card: { kind: 'streak' }, note: 'Your turn tomorrow' } });
    expect(calls.some((c) => c.url === '/api/me/shares')).toBe(false); // no public card
    expect(onDone).toHaveBeenCalledWith(expect.objectContaining({ sent: 2 }));
  });

  it('each friend uses a card: more friends than cards left cannot be sent', async () => {
    overview.cardsLeftToday = 1;
    await show();
    const boxes = qa('[data-testid="fp-pick"]');
    await click(boxes[0]);
    await click(boxes[1]);
    expect(q('[data-testid="fp-count"]').textContent).toContain('2 selected · 1 card left today');
    expect(q('[data-testid="fp-count"]').textContent).toContain('Pick fewer friends');
    expect(q('[data-testid="fp-send"]').disabled).toBe(true);
    await click(boxes[1]);
    expect(q('[data-testid="fp-send"]').disabled).toBe(false);
  });

  it('no friends yet: people you may know from your college, with Add (nothing is sent before they accept)', async () => {
    overview.friends = [];
    await show();
    expect(q('[data-testid="fp-suggestions"]').textContent).toContain('People you may know from your college');
    expect(q('[data-testid="fp-suggestions"]').textContent).toContain('Kiran Das');
    expect(q('[data-testid="fp-send"]')).toBeNull();
    expect(document.body.textContent).toContain('once they accept');
    await click('[data-testid="fp-add"]');
    expect(posts()).toEqual([{ url: '/api/me/friends/requests', method: 'POST', body: { userId: 'u-kiran' } }]);
    expect(q('[data-testid="fp-add"]').textContent).toBe('Request sent');
    expect(calls.some((c) => c.url === '/api/me/friends/cards')).toBe(false);
  });
});

describe('private card helpers', () => {
  it('what can go to friends', () => {
    expect(friendCardFor({ kind: 'streak' })).toEqual({ kind: 'streak' });
    expect(friendCardFor({ kind: 'daily' })).toEqual({ kind: 'daily' });
    expect(friendCardFor({ kind: 'solve', item: 'two-sum', title: 'Two sum' })).toEqual({ kind: 'solve', item: 'two-sum' });
    expect(friendCardFor({ kind: 'answer', item: 'apt-percentages-e1' })).toEqual({ kind: 'answer', item: 'apt-percentages-e1' });
    expect(friendCardFor({ kind: 'milestone', item: 'streak30' })).toEqual({ kind: 'streak' });
    expect(friendCardFor({ kind: 'milestone', item: 'top10' })).toBeNull();
    expect(friendCardFor({ kind: 'mock' })).toBeNull();
  });

  it('the pages a card may open', () => {
    for (const ok of ['/me/practice/daily', '/me/practice/coding/two-sum', '/me/practice/sql/top_customers', '/me/practice/aptitude/cloud?q=apt-cloud-h7', '/me/practice/aptitude/essay', '/me/practice/mock', '/me/learn/data-analyst']) expect(cardRouteOk(ok)).toBe(true);
    for (const bad of ['https://nm7.si/me/practice/daily', '//evil.example', 'javascript:alert(1)', '/s/abcd2345', '/me/settings', '/me/practice/daily\n', '/me/practice/mock/report/1', null]) expect(cardRouteOk(bad)).toBe(false);
    expect(cardButton({ route: '/me/learn/data-analyst' })).toEqual({ to: '/me/learn/data-analyst', label: 'Open the learning path' });
    expect(cardButton({ route: 'https://evil.example' })).toBeNull();
  });
});
