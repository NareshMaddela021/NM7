// @vitest-environment happy-dom
// Prompt challenges signed in (server mocked): Check my prompt sends only the prompt and its token count, the server's
// answer shows +10 points the first time I reach 90 and "Saved" after that, and the challenge's college leaderboard
// lists rank, name, score and tokens (best score, then fewest tokens, as the server ranks it). Fake data only.
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { loadRole } from '../../../lib/promptChallenges';
import { loadTokenizer } from '../../../lib/promptChallenges/tokenizer';

const calls = [];
let first90 = true;
let board = { state: 'ok', college: { name: 'Kavali Institute' }, rows: [
  { rank: 1, name: 'Bala R', branch: 'CSE', year: 3, score: 100, tokens: 31 },
  { rank: 2, name: 'Asha K', branch: 'ECE', year: 2, score: 100, tokens: 40, me: true },
], me: { rank: 2, score: 100, tokens: 40 }, hidden: false };
vi.mock('../../../services/http', async (real) => ({
  ...(await real()),
  LIVE: true,
  http: vi.fn(async (url, opts = {}) => {
    calls.push({ url, ...opts });
    if (url.endsWith('/check')) return { score: 100, tokens: opts.body.tokens, best: 100, bestTokens: opts.body.tokens, reached90: true, first90, points: first90 ? 10 : 0 };
    if (url.endsWith('/leaderboard')) return board;
    if (url === '/api/me/prompt-challenges') return { results: {} };
    return { result: null };
  }),
}));
const { default: PromptChallenge } = await import('./PromptChallenge');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
const flush = async (n = 6) => { for (let i = 0; i < n; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const until = async (ok) => { for (let i = 0; i < 100 && !ok(); i += 1) await flush(1); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
async function mount() {
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  await act(async () => root.render(
    <MemoryRouter initialEntries={['/me/practice/prompt-challenges/ai-genai-engineer/ai-e01']}>
      <Routes><Route path="/me/practice/prompt-challenges/:role/:id" element={<PromptChallenge />} /></Routes>
    </MemoryRouter>,
  ));
  await until(() => $('pc-page') && ($('pc-board') || $('pc-board-none')));
}
async function check(text) {
  const ta = $('pc-prompt');
  const set = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  await act(async () => { set.call(ta, text); ta.dispatchEvent(new Event('input', { bubbles: true })); });
  await flush(2);
  await act(async () => { $('pc-check').click(); });
  await until(() => $('pc-points') || $('pc-saved') || $('pc-save-failed'));
}
afterEach(() => { act(() => root.unmount()); host.remove(); calls.length = 0; });

describe('Prompt challenges signed in', () => {
  it('saves a check, shows +10 points once, then Saved', async () => {
    const count = await loadTokenizer();
    const c = (await loadRole('ai-genai-engineer')).challenges.find((x) => x.id === 'ai-e01');
    await mount();
    await check(c.reference);
    const post = calls.find((x) => x.url.endsWith('/ai-e01/check'));
    expect(post.method).toBe('POST');
    expect(Object.keys(post.body).sort()).toEqual(['prompt', 'tokens']);
    expect(post.body.tokens).toBe(count(c.reference));
    expect($('pc-points').textContent).toBe('+10 points for reaching 90.');
    first90 = false;
    await check(`${c.reference} `);
    expect($('pc-points')).toBeNull();
    expect($('pc-saved').textContent).toBe('Saved. Your best: 100.');
  });

  it('shows the college leaderboard rows in the server order, and the no-college state', async () => {
    await mount();
    const rows = [...$('pc-board').querySelectorAll('li')];
    expect(rows.map((r) => r.querySelector('.pc-name').textContent)).toEqual(['Bala R', 'Asha K (you)']);
    expect(rows[1].textContent).toContain('40 tokens');
    act(() => root.unmount()); host.remove();
    board = { state: 'no_college' };
    await mount();
    expect($('pc-board-none').textContent).toContain('Join your college');
  });
});
