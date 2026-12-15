// @vitest-environment happy-dom
// Ready resumes with no login (PR RR): a guest finishes the four steps and downloads straight away, with no redirect
// to sign in and no server call that saves anything; after a download "Save it free" offers a free account. If they
// sign up (or sign in), the resume they made is saved once into My resumes and the tab's copy is cleared.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
globalThis.ResizeObserver ||= class { observe() {} disconnect() {} };

const calls = [];
vi.mock('../../services/http', async (real) => ({ ...(await real()), http: vi.fn(async (url, opts = {}) => { calls.push({ url, method: opts.method || 'GET' }); throw Object.assign(new Error('offline'), { status: 0 }); }) }));
const authState = vi.hoisted(() => ({ user: null }));
vi.mock('../../lib/auth', async (orig) => ({ ...(await orig()), useAuth: () => ({ ready: true, user: authState.user }) }));
vi.mock('../../lib/profileStore', async (orig) => ({ ...(await orig()), useJobProfile: () => ({ loading: false, available: true, data: null }), setJobProfile: vi.fn() }));
vi.mock('../../lib/customerStore', async (orig) => ({
  ...(await orig()),
  useMe: () => ({ loading: false, account: { name: 'New Person', email: 'new@example.com' }, resumes: [] }),
  addResume: vi.fn(() => 'r1'), openInBuilder: vi.fn(), setResumeData: vi.fn(), updateResume: vi.fn(),
}));
const guestResult = vi.hoisted(() => ({ value: 'saved' }));
vi.mock('../me/shared', async (orig) => ({ ...(await orig()), downloadResume: vi.fn(async () => true), downloadGuestResume: vi.fn(async () => guestResult.value) }));

const { default: ReadyWizard } = await import('./ReadyWizard');
const CS = await import('../../lib/customerStore');
const { downloadGuestResume, downloadResume } = await import('../me/shared');
const { sampleById } = await import('../../lib/readyResumes');
const { carry } = await import('../../lib/guestDownloads');

const S = sampleById('bcom-accounting-finance');
let where = '';
function Where() { const l = useLocation(); where = l.pathname + l.search; return null; }
let box; let root;
function mount(at = `/ready-resumes/${S.id}`) {
  box = document.createElement('div');
  document.body.appendChild(box);
  root = createRoot(box);
  act(() => root.render(<MemoryRouter initialEntries={[at]}><Where /><Routes><Route path="*" element={<ReadyWizard s={S} live onExit={() => {}} />} /></Routes></MemoryRouter>));
}
const $ = (id) => box.querySelector(`[data-testid="${id}"]`);
const type = (id, v) => {
  const el = $(id);
  const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  act(() => { Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); });
};
const click = (id) => act(() => { $(id).click(); });
const flush = () => act(async () => { await new Promise((r) => setTimeout(r, 0)); });

/** A guest's four steps, with their own project and objective so no sample text is left. */
function walk() {
  type('ready-name', 'Priya Sharma'); type('ready-email', 'priya@example.com'); type('ready-phone', '9876543210');
  type('ready-linkedin', 'linkedin.com/in/priya-sharma');
  click('ready-next');
  type('ready-college', 'Lakeview Degree College'); click('ready-next');
  type('ready-work-title', 'GST tracker in Excel'); type('ready-summary', 'My own objective for accounts roles.'); click('ready-next');
  click('ready-next');
}

beforeEach(() => { calls.length = 0; authState.user = null; guestResult.value = 'saved'; vi.clearAllMocks(); sessionStorage.clear(); localStorage.clear(); });
afterEach(() => { act(() => root.unmount()); box.remove(); });

describe('ready resume, no login', () => {
  it('a guest finishes the steps and sees the result: no sign-in redirect, nothing saved, no server call', () => {
    mount();
    expect($('ready-from-profile').textContent).toContain('No login needed');
    walk();
    expect(where).toBe(`/ready-resumes/${S.id}`);
    expect($('ready-done')).not.toBeNull();
    expect($('ready-done').textContent).toContain('Your resume is ready');
    expect($('ready-not-saved').textContent).toContain('Nothing was saved, because you are not signed in');
    expect($('ready-builder')).toBeNull();
    expect(CS.addResume).not.toHaveBeenCalled();
    expect(CS.setResumeData).not.toHaveBeenCalled();
    expect(calls).toEqual([]);
    expect(sessionStorage.length + localStorage.length).toBe(0); // nothing kept unless they choose "Save it free"
  });

  it('downloads PDF and Word straight away in the browser (never the signed-in path), then offers "Save it free"', async () => {
    mount();
    walk();
    expect($('ready-save-box')).toBeNull(); // shown after a download
    click('ready-pdf'); await flush();
    click('ready-docx'); await flush();
    expect(downloadGuestResume.mock.calls.map((c) => c[1])).toEqual(['pdf', 'docx']);
    expect(downloadGuestResume.mock.calls[0][0].personal.name).toBe('Priya Sharma');
    expect(downloadResume).not.toHaveBeenCalled();
    expect(calls).toEqual([]);
    expect($('ready-save-box').textContent).toContain('Save it free');
    expect($('ready-save-join').textContent).toBe('Create free account');
    click('ready-save-later');
    expect($('ready-save-box')).toBeNull();
    expect($('ready-not-saved')).not.toBeNull();
  });

  it('after the day’s guest downloads it says so and offers a free account', async () => {
    guestResult.value = 'limit';
    mount();
    walk();
    click('ready-pdf'); await flush();
    expect($('ready-guest-limit').textContent).toContain('10 resumes on this device today');
    expect($('ready-save-box')).toBeNull();
  });

  it('a full counter stops the download before the file is made', async () => {
    const { GUEST_DAILY_LIMIT, countGuestDownload } = await import('../../lib/guestDownloads');
    for (let i = 0; i < GUEST_DAILY_LIMIT; i += 1) countGuestDownload();
    mount();
    walk();
    click('ready-pdf'); await flush();
    expect(downloadGuestResume).not.toHaveBeenCalled();
    expect($('ready-guest-limit')).not.toBeNull();
  });

  it('"Create free account" carries the resume in this tab to sign-up and back', async () => {
    mount();
    walk();
    click('ready-pdf'); await flush();
    click('ready-save-join');
    expect(where).toBe(`/signup?next=${encodeURIComponent(`/ready-resumes/${S.id}?create=1`)}`);
    const k = carry.get();
    expect(k.id).toBe(S.id);
    expect(k.a.name).toBe('Priya Sharma');
    expect(calls).toEqual([]);
  });
});

describe('save after sign-up', () => {
  it('back from sign-up (email or Google) with ?create=1: saved once into My resumes, then the tab copy is cleared', async () => {
    mount(); walk();
    click('ready-pdf'); await flush();
    click('ready-save-join'); // the answers wait in this tab while they sign up
    act(() => root.unmount()); box.remove();
    authState.user = { id: 'c1', role: 'customer', name: 'Priya Sharma' }; // signed up (the code or Google)
    mount(`/ready-resumes/${S.id}?create=1`);
    expect(CS.addResume).toHaveBeenCalledTimes(1);
    expect(CS.addResume.mock.calls[0][1].personal.name).toBe('Priya Sharma');
    expect(CS.addResume.mock.calls[0][1].proj[0].title).toBe('GST tracker in Excel');
    expect(carry.get()).toBeNull();
    expect(sessionStorage.getItem('nm7-ready-answers-v2')).toBeNull();
    expect($('ready-done').textContent).toContain('Saved in My resumes');
    act(() => root.unmount()); box.remove();
    mount(`/ready-resumes/${S.id}?create=1`); // a reload of the same page saves nothing more
    expect(CS.addResume).toHaveBeenCalledTimes(1);
  });

  it('a copy for another ready resume, or an old one, is not saved here', () => {
    authState.user = { id: 'c1', role: 'customer', name: 'Priya' };
    sessionStorage.setItem('nm7-ready-answers-v2', JSON.stringify({ id: 'btech-ece', a: { name: 'X' }, at: Date.now() }));
    mount(`/ready-resumes/${S.id}?create=1`);
    expect(CS.addResume).not.toHaveBeenCalled();
    act(() => root.unmount()); box.remove();
    sessionStorage.setItem('nm7-ready-answers-v2', JSON.stringify({ id: S.id, a: { name: 'X' }, at: Date.now() - 2 * 24 * 3600 * 1000 }));
    mount(`/ready-resumes/${S.id}?create=1`);
    expect(CS.addResume).not.toHaveBeenCalled();
  });
});
