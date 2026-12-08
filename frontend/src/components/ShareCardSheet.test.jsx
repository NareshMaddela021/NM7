// @vitest-environment happy-dom
// The share sheet: the card is made on the server with the picked look (college only when ticked), then on a phone the
// image goes to the phone's share sheet (navigator.canShare / share with files) with the edited message; on a laptop
// the list shows WhatsApp Web, LinkedIn, X, Telegram, Copy link and Download with the message in the links.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
const CARD = { code: 'abcd2345', action: 'Solved Two sum (Easy)', url: 'https://nm7.si/s/abcd2345?ref=ASHA7', message: 'Solved Two sum (Easy). 3-day practice streak on nm7. Join me:' };
vi.mock('../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: true,
    API_BASE: 'https://api.test',
    http: vi.fn(async (url, opts = {}) => { calls.push({ url, ...opts }); return CARD; }),
  };
});
vi.mock('../lib/profilePhoto', () => ({ useProfilePhoto: () => null, photoFileError: () => null }));
vi.mock('./ShareButton', () => ({ trackShare: vi.fn() }));
vi.mock('./FriendPicker', () => ({ default: ({ card }) => <div data-testid="fp-mock" data-card={JSON.stringify(card)} /> }));

const { default: ShareCardSheet } = await import('./ShareCardSheet');

let host; let root;
const q = (sel) => document.querySelector(sel);
const click = async (sel) => { await act(async () => { q(sel).click(); }); };
const flush = async () => { await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const type = async (sel, value) => {
  const el = q(sel);
  const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  await act(async () => {
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const show = async (nav) => {
  await act(async () => { root.render(<ShareCardSheet what={{ kind: 'solve', item: 'c-1', title: 'Two sum' }} onClose={() => {}} nav={nav} />); });
};

beforeEach(() => {
  calls.length = 0;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  globalThis.fetch = vi.fn(async () => ({ ok: true, blob: async () => new Blob(['png'], { type: 'image/png' }) }));
  URL.createObjectURL = vi.fn(() => 'blob:card');
  URL.revokeObjectURL = vi.fn();
});
afterEach(async () => {
  await act(async () => root.unmount());
  host.remove();
  document.body.innerHTML = '';
});

describe('ShareCardSheet', () => {
  it('makes the card with the picked look; the college only when ticked', async () => {
    await show(null);
    await click('[data-testid="sc-theme-night"]');
    await click('[data-testid="sc-make"]');
    await flush();
    expect(calls[0]).toMatchObject({ url: '/api/me/shares', method: 'POST', body: { kind: 'solve', item: 'c-1', title: 'Two sum', theme: 'night', showCollege: false, photo: 'initials' } });
    expect(calls[0].body.image).toBeUndefined();
    await act(async () => root.unmount());
    root = createRoot(host);
    calls.length = 0;
    await show(null);
    await click('[data-testid="sc-college"]');
    await click('[data-testid="sc-make"]');
    await flush();
    expect(calls[0].body.showCollege).toBe(true);
  });

  it('on a phone: shares the image file with the edited message through the share sheet', async () => {
    const share = vi.fn(async () => {});
    const nav = { canShare: vi.fn(({ files }) => files.length === 1 && files[0].type === 'image/png'), share };
    await show(nav);
    await click('[data-testid="sc-make"]');
    await flush();
    expect(globalThis.fetch).toHaveBeenCalledWith('https://api.test/api/public/s/abcd2345/square.png', { credentials: 'omit' });
    expect(q('[data-testid="sc-img"]').getAttribute('src')).toBe('blob:card');
    expect(q('[data-testid="sc-laptop"]')).toBeNull();
    await type('[data-testid="sc-message"]', 'My streak is going well');
    await click('[data-testid="sc-native"]');
    await flush();
    expect(share).toHaveBeenCalledTimes(1);
    const arg = share.mock.calls[0][0];
    expect(arg.files[0].name).toBe('nm7-card-abcd2345-square.png');
    expect(arg.text).toBe('My streak is going well https://nm7.si/s/abcd2345?ref=ASHA7');
  });

  it('on a laptop: WhatsApp Web, LinkedIn, X, Telegram, Copy link and Download with the message', async () => {
    const writeText = vi.fn(async () => {});
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    await show({ canShare: () => false, share: vi.fn() });
    await click('[data-testid="sc-make"]');
    await flush();
    expect(q('[data-testid="sc-native"]')).toBeNull();
    await type('[data-testid="sc-message"]', 'Day 3 done');
    const href = (k) => q(`[data-testid="sc-${k}"]`).getAttribute('href');
    expect(href('whatsapp')).toBe(`https://web.whatsapp.com/send?text=${encodeURIComponent('Day 3 done https://nm7.si/s/abcd2345?ref=ASHA7')}`);
    expect(href('linkedin')).toContain(encodeURIComponent(CARD.url));
    expect(href('x')).toContain(`text=${encodeURIComponent('Day 3 done')}`);
    expect(href('telegram')).toContain('https://t.me/share/url?url=');
    for (const k of ['whatsapp', 'linkedin', 'x', 'telegram']) expect(q(`[data-testid="sc-${k}"]`).getAttribute('target')).toBe('_blank');
    await click('[data-testid="sc-copy"]');
    expect(writeText).toHaveBeenCalledWith('Day 3 done https://nm7.si/s/abcd2345?ref=ASHA7');
    expect(q('[data-testid="sc-download"]').disabled).toBe(false);
    expect(document.body.textContent).not.toContain('def ');
  });

  it('first option: send to nm7 friends, private, with no public card made', async () => {
    await show(null);
    const first = q('[data-testid="sc-friends"]');
    expect(first.textContent).toBe('Send to nm7 friends (private, no public link)');
    expect(first.compareDocumentPosition(q('[data-testid="sc-make"]')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(q('[data-testid="sc-public-note"]').textContent).toContain('make a public link');
    await click('[data-testid="sc-friends"]');
    expect(JSON.parse(q('[data-testid="fp-mock"]').dataset.card)).toEqual({ kind: 'solve', item: 'c-1' });
    expect(calls).toHaveLength(0); // no POST /api/me/shares: no share record, no /s/ page
  });

  it('opens straight on the friend picker from the practice panel', async () => {
    await act(async () => { root.render(<ShareCardSheet what={{ kind: 'daily' }} start="friends" onClose={() => {}} nav={null} />); });
    expect(JSON.parse(q('[data-testid="fp-mock"]').dataset.card)).toEqual({ kind: 'daily' });
    expect(q('[data-testid="sc-make"]')).toBeNull();
  });

  it('the public card says it has a public link', async () => {
    await show({ canShare: () => false, share: vi.fn() });
    await click('[data-testid="sc-make"]');
    await flush();
    expect(q('[data-testid="sc-public-note"]').textContent).toContain('public link');
  });
});
