// @vitest-environment happy-dom
// Friends (Messages, Friends tab): requests to accept, the friends list with the friend streak, a conversation with
// reactions as icons with words (no emoji), a note of 200 characters or less with no links (hinted here, enforced on
// the server), a card from my own cards, block and report. And Settings, My share cards: every card with Delete.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let overview;
let shares;
let thread;
const ASHA = { id: 'u-asha', name: 'Asha Rao', initials: 'AR', streak: 4, unread: 2, last: 'Note' };
vi.mock('../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: true,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, method: opts.method || 'GET', body: opts.body });
      if (url === '/api/me/friends') return overview;
      if (url === '/api/me/friends/unread') return { unread: 0 };
      if (url === '/api/me/shares' && !opts.method) return shares;
      if (url.startsWith('/api/me/shares/')) return null;
      if (url.endsWith('/messages') && !opts.method) return { messages: thread };
      if (url.endsWith('/messages')) return { id: `m${calls.length}`, mine: true, at: Date.now(), ...opts.body, card: opts.body.share ? { code: opts.body.share, action: 'Solved Two sum (Easy)', url: `/s/${opts.body.share}` } : undefined };
      return {};
    }),
  };
});

const { default: FriendsPanel } = await import('./FriendsPanel');
const { default: MyShares } = await import('./MyShares');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const click = async (el) => { await act(async () => { (typeof el === 'string' ? q(el) : el).click(); }); await flush(); };
const setValue = async (sel, value) => {
  const el = q(sel);
  const proto = el.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
  await act(async () => {
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value);
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  });
};
const show = async (el) => { await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); }); await flush(); };
const sent = (pred) => calls.filter((c) => c.method !== 'GET' && pred(c));

beforeEach(() => {
  calls.length = 0;
  overview = {
    friends: [ASHA],
    incoming: [{ id: 'u-ravi', name: 'Ravi Kumar', initials: 'RK', at: 1, via: 'request' }],
    outgoing: [],
    suggestions: [{ id: 'u-kiran', name: 'Kiran Das', initials: 'KD', why: 'Same college' }],
    blocked: [],
    unread: 2,
    settings: { emailNudges: true, hidden: false },
    cardsLeftToday: 20,
    noteMax: 200,
  };
  thread = [{ id: 'm1', mine: false, kind: 'reaction', reaction: 'fire', at: Date.now() }];
  shares = [{ code: 'abcd2345', action: 'Solved Two sum (Easy)', createdAt: Date.now(), views: 3, url: 'https://nm7.si/s/abcd2345?ref=ASHA7', short: 'https://nm7.si/s/abcd2345' }];
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  window.confirm = vi.fn(() => true);
});
afterEach(async () => { await act(async () => root.unmount()); host.remove(); document.body.innerHTML = ''; });

describe('FriendsPanel', () => {
  it('accepts a request and adds someone from my college', async () => {
    await show(<FriendsPanel />);
    expect(q('[data-testid="fr-incoming"]').textContent).toContain('Ravi Kumar');
    await click('[data-testid="fr-accept"]');
    expect(sent((c) => c.url === '/api/me/friends/requests/u-ravi/accept')).toHaveLength(1);
    expect(q('[data-testid="fr-suggestions"]').textContent).toContain('Same college');
    await click('[data-testid="fr-add"]');
    expect(sent((c) => c.url === '/api/me/friends/requests')[0].body).toEqual({ userId: 'u-kiran' });
  });

  it('a conversation: friend streak, reactions as icons with words, notes with no links, a card', async () => {
    await show(<FriendsPanel />);
    expect(q('[data-testid="fr-friend"]').textContent).toContain('4-day friend streak');
    await click('[data-testid="fr-friend"]');
    expect(q('[data-testid="fr-streak"]').textContent).toContain('4-day friend streak');
    expect(q('[data-testid="fr-msg"]').textContent).toContain('Fire');
    expect(q('[data-testid="fr-msg"] svg')).not.toBeNull();
    await click('[data-testid="fr-react-clap"]');
    expect(sent((c) => c.url === '/api/me/friends/u-asha/messages')[0].body).toEqual({ kind: 'reaction', reaction: 'clap' });

    await setValue('[data-testid="fr-note"]', 'see example.com');
    expect(q('[data-testid="fr-note-hint"]').textContent).toContain('can’t have links');
    expect(q('[data-testid="fr-send"]').disabled).toBe(true);
    await setValue('[data-testid="fr-note"]', 'a'.repeat(201));
    expect(q('[data-testid="fr-note-hint"]').textContent).toContain('200 characters or less');
    expect(q('[data-testid="fr-send"]').disabled).toBe(true);
    await setValue('[data-testid="fr-note"]', 'Well done on the streak');
    expect(q('[data-testid="fr-note-hint"]').textContent).toContain('23/200');
    await act(async () => { q('[data-testid="fr-send"]').closest('form').requestSubmit(); });
    await flush();
    expect(sent((c) => c.url.endsWith('/messages')).at(-1).body).toEqual({ kind: 'note', text: 'Well done on the streak' });
    expect(q('[data-testid="fr-note"]').value).toBe('');

    await act(async () => { q('[data-testid="fr-card"]').focus(); });
    await flush();
    await setValue('[data-testid="fr-card"]', 'abcd2345');
    await click('[data-testid="fr-card-send"]');
    expect(sent((c) => c.url.endsWith('/messages')).at(-1).body).toEqual({ kind: 'card', share: 'abcd2345' });
    expect(qa('[data-testid="fr-msg"]').at(-1).textContent).toContain('Share card');
  });

  it('a private card from a practice page: what they did, a button to the same page, reactions', async () => {
    thread = [
      { id: 'm1', mine: false, kind: 'card', text: 'Your turn', at: Date.now(), card: { kind: 'streak', action: '6-day practice streak', streak: 6, points: 40, route: '/me/practice/daily', private: true } },
      { id: 'm2', mine: false, kind: 'card', at: Date.now(), card: { kind: 'solved', action: 'Solved an aptitude question (Medium)', level: 'medium', route: '/me/practice/aptitude/percentages?q=apt-percentages-m3', private: true } },
      { id: 'm3', mine: false, kind: 'card', at: Date.now(), card: { kind: 'score', action: 'Scored 72% in the TCS mock test', score: 72, outOf: 100, route: 'https://evil.example', private: true } },
    ];
    await show(<FriendsPanel />);
    await click('[data-testid="fr-friend"]');
    const cards = qa('[data-testid="fr-pcard"]');
    expect(cards).toHaveLength(3);
    expect(cards[0].textContent).toContain('Streak card');
    expect(cards[0].textContent).toContain('Day 6 streak · +40 points today');
    expect(cards[0].textContent).toContain('Your turn');
    expect(cards[0].querySelector('[data-testid="fr-pcard-go"]').getAttribute('href')).toBe('/me/practice/daily');
    expect(cards[0].querySelector('[data-testid="fr-pcard-go"]').textContent).toBe('Open Daily practice');
    expect(cards[1].querySelector('[data-testid="fr-pcard-go"]').getAttribute('href')).toBe('/me/practice/aptitude/percentages?q=apt-percentages-m3');
    expect(cards[1].textContent).toContain('Try this problem');
    expect(cards[2].textContent).toContain('72%');
    expect(cards[2].querySelector('[data-testid="fr-pcard-go"]')).toBeNull(); // a page off the allow-list gets no button
    expect(document.body.innerHTML).not.toContain('/s/');
    await click(cards[0].querySelector('[data-testid="fr-pcard-react-clap"]'));
    expect(sent((c) => c.url === '/api/me/friends/u-asha/messages').at(-1).body).toEqual({ kind: 'reaction', reaction: 'clap' });
  });

  it('no card can go once 20 were sent today', async () => {
    overview.cardsLeftToday = 0;
    await show(<FriendsPanel />);
    await click('[data-testid="fr-friend"]');
    await act(async () => { q('[data-testid="fr-card"]').focus(); });
    await flush();
    await setValue('[data-testid="fr-card"]', 'abcd2345');
    expect(q('[data-testid="fr-card-send"]').disabled).toBe(true);
    expect(document.body.textContent).toContain('0 of 20 cards left today');
  });

  it('block and report', async () => {
    await show(<FriendsPanel />);
    await click('[data-testid="fr-friend"]');
    await click('[data-testid="fr-report"]');
    await act(async () => { q('[data-testid="fr-report-form"]').requestSubmit(); });
    await flush();
    expect(sent((c) => c.url === '/api/me/friends/u-asha/report')[0].body).toEqual({ reason: 'spam', note: '', block: true });
    await click('[data-testid="fr-friend"]');
    await click('[data-testid="fr-block"]');
    expect(window.confirm).toHaveBeenCalled();
    expect(sent((c) => c.url === '/api/me/friends/u-asha/block')).toHaveLength(1);
  });

  it('settings: email nudges and hiding from People you may know', async () => {
    await show(<FriendsPanel />);
    await click('[data-testid="fr-hidden"]');
    expect(sent((c) => c.url === '/api/me/friends/settings')[0]).toMatchObject({ method: 'PUT', body: { emailNudges: true, hidden: true } });
  });

  it('no friends yet', async () => {
    overview = { ...overview, friends: [], incoming: [], suggestions: [] };
    await show(<FriendsPanel />);
    expect(q('[data-testid="fr-empty"]')).not.toBeNull();
  });
});

describe('MyShares', () => {
  it('lists my cards and deletes one', async () => {
    await show(<MyShares />);
    expect(qa('[data-testid="share-row"]')).toHaveLength(1);
    expect(q('[data-testid="share-row"]').textContent).toContain('3 views');
    await click('[data-testid="share-delete"]');
    expect(window.confirm).toHaveBeenCalled();
    expect(sent((c) => c.url === '/api/me/shares/abcd2345')[0].method).toBe('DELETE');
    expect(q('[data-testid="share-row"]')).toBeNull();
  });

  it('keeps the card when Delete is cancelled', async () => {
    window.confirm = vi.fn(() => false);
    await show(<MyShares />);
    await click('[data-testid="share-delete"]');
    expect(sent(() => true)).toHaveLength(0);
    expect(qa('[data-testid="share-row"]')).toHaveLength(1);
  });

  it('says so when there are none', async () => {
    shares = [];
    await show(<MyShares />);
    expect(q('[data-testid="shares-empty"]')).not.toBeNull();
  });
});
