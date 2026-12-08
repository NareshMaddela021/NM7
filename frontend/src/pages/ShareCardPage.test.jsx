// @vitest-environment happy-dom
// The public page /s/<code>: only the card image, "Try this problem" (when the card is about one) and "Start your own
// streak"; noindex; a deleted card says so plainly (404).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let reply;
const calls = [];
vi.mock('../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    LIVE: true,
    API_BASE: 'https://api.test',
    http: vi.fn(async (url) => { calls.push(url); if (reply instanceof Error) throw reply; return reply; }),
  };
});

const { default: ShareCardPage } = await import('./ShareCardPage');

let host; let root;
const q = (sel) => document.querySelector(sel);
const show = async (code) => {
  await act(async () => {
    root.render(<MemoryRouter initialEntries={[`/s/${code}`]}><Routes><Route path="/s/:code" element={<ShareCardPage />} /></Routes></MemoryRouter>);
  });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
};

beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(async () => { await act(async () => root.unmount()); host.remove(); document.head.querySelectorAll('meta[name="robots"]').forEach((m) => m.remove()); });

describe('ShareCardPage', () => {
  it('shows the card, Try this problem and Start your own streak, and is not indexed', async () => {
    reply = { code: 'abcd2345', name: 'Asha Rao', action: 'Solved Two sum (Easy)', theme: 'night', images: { square: '/s/abcd2345/square.png', tall: '/s/abcd2345/tall.png' }, problem: '/me/practice/coding/c-1', ref: 'ASHA7', url: 'https://nm7.si/s/abcd2345?ref=ASHA7' };
    await show('abcd2345');
    expect(calls).toEqual(['/api/public/s/abcd2345']);
    const img = q('[data-testid="share-img"]');
    expect(img.getAttribute('src')).toBe('/s/abcd2345/square.png');
    expect(img.getAttribute('alt')).toContain('Asha Rao');
    expect(q('[data-testid="share-try"]').getAttribute('href')).toBe('/me/practice/coding/c-1');
    expect(q('[data-testid="share-start"]').getAttribute('href')).toBe('/signup');
    expect(document.head.querySelector('meta[name="robots"]')?.getAttribute('content')).toContain('noindex');
    await act(async () => { img.dispatchEvent(new Event('error')); });
    expect(q('[data-testid="share-img"]').getAttribute('src')).toBe('https://api.test/api/public/s/abcd2345/square.png');
  });

  it('a streak card has no Try this problem', async () => {
    reply = { code: 'efgh6789', name: 'Ravi Kumar', action: '7-day practice streak', theme: 'violet', images: { square: '/s/efgh6789/square.png' }, problem: null, ref: null, url: 'https://nm7.si/s/efgh6789' };
    await show('efgh6789');
    expect(q('[data-testid="share-try"]')).toBeNull();
    expect(q('[data-testid="share-start"]')).not.toBeNull();
  });

  it('a deleted card is gone', async () => {
    reply = Object.assign(new Error('This share isn’t here any more.'), { status: 404 });
    await show('zzzz2345');
    expect(q('[data-testid="share-gone"]').textContent).toContain('This share isn’t here any more');
    expect(q('[data-testid="share-img"]')).toBeNull();
  });
});
