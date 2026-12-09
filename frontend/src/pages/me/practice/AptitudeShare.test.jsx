// @vitest-environment happy-dom
// Share after practice on the aptitude page (live): the server's reply to a right answer decides. The first right
// answer to a question shows its Share button, a repeat never does; the first practice of the day shows only the
// small note; the answer that finishes today's set shows the "Today's set done" panel. Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import FIXTURE from '../../../lib/aptitude/testFixture.json';
import { _setSourcesForTests } from '../../../lib/aptitude';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const replies = [];
vi.mock('../../../services/http', async (real) => ({
  ...(await real()),
  LIVE: true,
  http: vi.fn(async (url, opts = {}) => {
    if (url.startsWith('/api/me/aptitude/topics/')) return { answers: {} };
    if (url.startsWith('/api/me/aptitude/answers/') && opts.method === 'PUT') {
      const right = opts.body.right;
      return { choice: opts.body.choice, right, solved: right, tries: 1, seconds: 0, hints: 0, at: 1, ...(right ? { share: replies.shift() } : {}) };
    }
    if (url === '/api/me/shares/prompt') return { milestone: null };
    return {};
  }),
}));

const { default: AptitudeTopic } = await import('./AptitudeTopic');

let host; let root;
const q = (sel) => document.querySelector(sel);
const settle = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const click = async (sel) => { await act(async () => { q(sel).click(); }); await settle(); };
const show = async () => {
  await act(async () => {
    root.render(<MemoryRouter initialEntries={['/me/practice/aptitude/percentages']}><Routes><Route path="/me/practice/aptitude/:topic" element={<AptitudeTopic />} /></Routes></MemoryRouter>);
  });
  await settle();
};
const answerRight = async () => { await click('[data-testid="ap-opt-0"]'); await click('[data-testid="ap-check"]'); };

beforeEach(() => {
  replies.length = 0;
  _setSourcesForTests({ questions: FIXTURE.questions, passages: FIXTURE.passages });
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); _setSourcesForTests(); });

describe('share after an aptitude answer', () => {
  it('the first right answer of the day: the small note and the Share button, then never on a repeat', async () => {
    replies.push({ panel: false, note: true, firstSolve: true, streak: 2, points: 2 });
    replies.push({ panel: false, note: false, firstSolve: false, streak: 0, points: 4 });
    await show();
    await answerRight();
    expect(q('[data-testid="ap-verdict"]').textContent).toContain('Right.');
    expect(q('[data-testid="ap-share-btn"]')).not.toBeNull();
    expect(q('[data-testid="ps-note"]').textContent).toContain('Activity streak: day 2 -');
    expect(q('[data-testid="ps-panel"]')).toBeNull();
    await click('[data-testid="ap-again"]');
    await answerRight();
    expect(q('[data-testid="ap-share-btn"]')).toBeNull(); // a repeat: no Share button
  });

  it('the answer that finishes today’s set shows the panel', async () => {
    replies.push({ panel: true, note: false, firstSolve: true, streak: 5, points: 40 });
    await show();
    await answerRight();
    expect(q('[data-testid="ps-panel"]').textContent).toContain('All 5 done today - Activity streak: day 5 - +40 points');
    expect(q('[data-testid="ps-note"]')).toBeNull();
  });

  it('nothing to share after a wrong answer', async () => {
    await show();
    await click('[data-testid="ap-opt-1"]');
    await click('[data-testid="ap-check"]');
    expect(q('[data-testid="ap-share-btn"]')).toBeNull();
    expect(q('[data-testid="ps-panel"]')).toBeNull();
    expect(q('[data-testid="ps-note"]')).toBeNull();
  });
});
