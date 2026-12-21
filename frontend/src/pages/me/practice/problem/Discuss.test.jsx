// @vitest-environment happy-dom
// The Discuss tab: "opens soon" without the discussion server; with it, signed-in students read the thread newest
// first with replies under each post, post a question, reply and report another student's post.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const api = { live: true, posts: [], sent: [], reported: [] };
vi.mock('../../../../lib/discuss', () => ({
  MAX_TEXT: 2000,
  discussLive: () => api.live,
  loadThread: async () => ({ posts: api.posts }),
  sendPost: async (qid, text, parent) => { api.sent.push({ qid, text, parent }); return { post: { id: `n${api.sent.length}`, parent, name: 'Sai', text, at: 3, mine: true, reported: false } }; },
  reportPost: async (id) => { api.reported.push(id); return { ok: true }; },
}));
vi.mock('../../../../lib/auth', () => ({ currentUser: () => ({ id: 'u1' }) }));
const { default: Discuss, SOON_TEXT } = await import('./Discuss');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
const $ = (t) => host.querySelector(`[data-testid="${t}"]`);
const flush = () => act(async () => { await new Promise((r) => setTimeout(r, 0)); });
async function mount() {
  host = document.createElement('div'); document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => root.render(<Discuss qid="dsa:q1" />));
  await flush();
}
beforeEach(() => {
  api.live = true; api.sent = []; api.reported = [];
  api.posts = [
    { id: 'p2', parent: null, name: 'Ravi', text: 'Newest question', at: 2, mine: false, reported: false, replies: [{ id: 'r1', parent: 'p2', name: 'Asha', text: 'A reply', at: 2.5, mine: false, reported: false }] },
    { id: 'p1', parent: null, name: 'Sai', text: 'My older question', at: 1, mine: true, reported: false, replies: [] },
  ];
  window.confirm = () => true;
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('Discuss', () => {
  it('says the discussion opens soon without the server', async () => {
    api.live = false;
    await mount();
    expect($('cl-discuss-soon').textContent).toBe(SOON_TEXT);
  });
  it('shows the thread newest first with replies under the post; no Report on your own post', async () => {
    await mount();
    const texts = [...host.querySelectorAll('.cl-dthread > .cl-dpost .cl-dtext')].map((e) => e.textContent);
    expect(texts).toEqual(['Newest question', 'My older question']);
    expect($('cl-dpost-r1').textContent).toContain('A reply');
    expect($('cl-dreport-p2')).not.toBeNull();
    expect($('cl-dreport-p1')).toBeNull();
  });
  it('posts a new question on top and a reply under its post', async () => {
    await mount();
    const box = $('cl-dnew');
    const ta = box.querySelector('textarea');
    await act(async () => { const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set; set.call(ta, 'How do I start?'); ta.dispatchEvent(new Event('input', { bubbles: true })); });
    await act(async () => { box.querySelector('button[type="submit"]').click(); });
    await flush();
    expect(api.sent[0]).toEqual({ qid: 'dsa:q1', text: 'How do I start?', parent: null });
    expect(host.querySelector('.cl-dthread .cl-dtext').textContent).toBe('How do I start?');
    await act(async () => $('cl-dreply-p2').click());
    const rb = $('cl-dreplybox-p2');
    const rta = rb.querySelector('textarea');
    await act(async () => { const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set; set.call(rta, 'Thanks'); rta.dispatchEvent(new Event('input', { bubbles: true })); });
    await act(async () => { rb.querySelector('button[type="submit"]').click(); });
    await flush();
    expect(api.sent[1]).toEqual({ qid: 'dsa:q1', text: 'Thanks', parent: 'p2' });
  });
  it('reports a post once and says so', async () => {
    await mount();
    await act(async () => $('cl-dreport-p2').click());
    await flush();
    expect(api.reported).toEqual(['p2']);
    expect($('cl-dreported-p2')).not.toBeNull();
  });
});
