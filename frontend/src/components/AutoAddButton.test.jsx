// @vitest-environment happy-dom
// PR J "Add to Auto Apply" on a job card: one request that hands the job to the existing Auto Apply queue
// (POST /api/me/auto-apply/v2/add/<id>), a line that says where it went (by the person's approval mode), the
// dashboard's Auto Apply numbers told to reload, and, when Auto Apply is off or paused, the server's words with a
// link to turn it on. Nothing else is sent.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '../services/http';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
let answer = async () => ({ state: 'waiting_approval', mode: 'approve' });
vi.mock('../services/http', async (real) => ({
  ...(await real()),
  http: vi.fn(async (path, opts) => { calls.push([path, opts]); return answer(); }),
}));

const { AutoAddButton, AA_CHANGED_EVENT } = await import('./JobActions');
const { AA_CHANGED } = await import('../pages/me/AutoSummaryCard');
const job = { id: 'j 1', slug: 'qa-trainee-acme-1', title: 'QA Trainee', status: 'active', company: { name: 'Acme' }, apply: { method: 'nm7' } };

let root; let host;
afterEach(() => { act(() => root.unmount()); host.remove(); calls.length = 0; });
async function mount() {
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => { root.render(<MemoryRouter><AutoAddButton job={job} /></MemoryRouter>); });
}
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); };

describe('Add to Auto Apply', () => {
  it('hands the job to the queue once and says it waits in the Approve list (the default mode)', async () => {
    const heard = vi.fn();
    window.addEventListener(AA_CHANGED, heard);
    await mount();
    expect($('card-auto-add').getAttribute('aria-label')).toBe('Add to Auto Apply: QA Trainee');
    await click($('card-auto-add'));
    expect(calls).toEqual([['/api/me/auto-apply/v2/add/j%201', { method: 'POST' }]]);
    expect($('card-auto-in').disabled).toBe(true);
    expect($('card-auto-said').textContent).toBe('Added. It waits in your Approve list.');
    expect(heard).toHaveBeenCalledTimes(1);
    expect(AA_CHANGED_EVENT).toBe(AA_CHANGED);
    window.removeEventListener(AA_CHANGED, heard);
  });
  it('full auto: says it was sent; a company-site job: says it waits in Jobs ready', async () => {
    answer = async () => ({ state: 'applied', mode: 'full_auto' });
    await mount();
    await click($('card-auto-add'));
    expect($('card-auto-said').textContent).toContain('Sent by Auto Apply');
    act(() => root.unmount()); host.remove();
    answer = async () => ({ state: 'ready', mode: 'full_auto' });
    await mount();
    await click($('card-auto-add'));
    expect($('card-auto-said').textContent).toContain('Jobs ready');
  });
  it('Auto Apply off: the server’s words and a Turn on link; already there: just "In Auto Apply"', async () => {
    answer = async () => { throw new ApiError(409, 'not_set_up', 'Turn on Auto Apply first. Then you can add jobs to it.'); };
    await mount();
    await click($('card-auto-add'));
    expect($('card-auto-err').textContent).toContain('Turn on Auto Apply first.');
    expect($('card-auto-turn-on').getAttribute('href')).toBe('/me/auto-apply/v2');
    expect($('card-auto-add')).not.toBeNull(); // can try again
    act(() => root.unmount()); host.remove();
    answer = async () => { throw new ApiError(409, 'already', 'This job is already in Auto Apply or in My applications.'); };
    await mount();
    await click($('card-auto-add'));
    expect($('card-auto-in')).not.toBeNull();
    expect($('card-auto-said')).toBeNull();
    act(() => root.unmount()); host.remove();
    answer = async () => { throw new ApiError(404, 'not_found', 'Not found.'); }; // the launch switch hides it
    await mount();
    await click($('card-auto-add'));
    expect($('card-auto-err').textContent).toBe('Auto Apply isn’t open for your account yet.');
  });
});
