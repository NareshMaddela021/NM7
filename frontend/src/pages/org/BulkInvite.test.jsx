// @vitest-environment happy-dom
// Org > Invite students (college bulk invite): upload a CSV, the guessed columns, the server's check shown as red
// problems and orange fixes, fixing a row inline (checked again), "Skip rows with problems", seats warn and block,
// the send (email only, the editable message and expiry), and the tracking list with Resend and Fix email.
// Fake data only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
let seatsLeft = 10;
vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: (path, opts = {}) => { calls.push([opts.method || 'GET', path, opts.body]); return Promise.resolve(answer(path, opts)); } };
});

const { BulkInvite, rowTone, fixText } = await import('./BulkInvite');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const SEATS = () => ({ limit: 50, used: 40, waiting: 0, remaining: seatsLeft });
const OVERVIEW = () => ({
  orgName: 'Test College', seats: SEATS(), maxRows: 5000, fields: [],
  departments: [{ code: 'CSE', name: 'Computer Science and Engineering' }, { code: 'EEE', name: 'Electrical and Electronics' }],
  defaults: { message: 'Dear {name}, join {group}.', expiryDays: 14, minExpiryDays: 3, maxExpiryDays: 30, remindAfterDays: 3, hourlyCap: 300 },
  counts: { joined: 1, opened: 0, not_opened: 1, bounced: 1, queued: 0, expired: 0 },
  consentNote: 'You choose what to share.', limitedGroups: false,
});

// a tiny stand-in for the server's check: a missing email is a problem, "Electrical" is fixed to EEE
function checkRows(rows) {
  const out = rows.map((r, i) => {
    const problems = r.email ? [] : [{ code: 'email_missing', message: 'Email is missing.' }];
    const fixes = r.department === 'Electrical' ? [{ field: 'department', from: 'Electrical', to: 'EEE' }] : [];
    const department = fixes.length ? 'EEE' : r.department;
    return { i, rollNo: r.rollNo, name: r.name, email: r.email, department, batch: Number(r.batch) || null, phone: '', group: `${department} ${r.batch}`, problems, fixes };
  });
  const bad = out.filter((r) => r.problems.length).length;
  const fixed = out.filter((r) => !r.problems.length && r.fixes.length).length;
  return { rows: out, summary: { total: out.length, ok: out.length - bad, problems: bad, fixed, skipped: 0, ready: out.length - bad }, seats: SEATS() };
}

const INVITES = {
  counts: OVERVIEW().counts, total: 3, page: 1, pages: 1,
  rows: [
    { id: 'i1', rollNo: '21A01', name: 'Asha Rao', email: 'asha@example.com', group: 'CSE 2026', state: 'joined', stopped: false },
    { id: 'i2', rollNo: '21A02', name: 'Ravi Kumar', email: 'ravi@example.com', group: 'CSE 2026', state: 'not_opened', stopped: false },
    { id: 'i3', rollNo: '21A03', name: 'Sita Devi', email: 'sita@bad.example.com', group: 'EEE 2026', state: 'bounced', stopped: false },
  ],
};

function answer(path, opts) {
  if (path.endsWith('/check')) return checkRows(opts.body.rows);
  if (path.endsWith('/send')) return { invited: 2, sentNow: 2, queued: 0, skipped: 1, groupsMade: 1, seats: SEATS() };
  if (path.includes('/invites?')) return INVITES;
  if (path.includes('/invites/')) return { ok: true };
  return OVERVIEW();
}

const CSV = 'Roll No,Student Name,Email ID,Branch,Year of Passing\n21A01,Asha Rao,asha@example.com,CSE,2026\n21A02,Ravi Kumar,,Electrical,2026\n21A03,Sita Devi,sita@example.com,Electrical,2026\n';

let root; let host;
beforeEach(() => { calls.length = 0; seatsLeft = 10; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 8; i += 1) await act(async () => { await Promise.resolve(); }); };
const ready = async (sel) => { for (let i = 0; i < 40 && !host.querySelector(sel); i += 1) await flush(); return host.querySelector(sel); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const $$ = (id) => [...host.querySelectorAll(`[data-testid="${id}"]`)];
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const type = async (el, value) => {
  const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : el.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
  await act(async () => { Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value); el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); });
};
const render = async () => { await act(async () => root.render(createElement(MemoryRouter, null, createElement(BulkInvite, { orgId: 'org1' })))); await flush(); };
const upload = async () => {
  const input = await ready('[data-testid="bi-file"]');
  const file = { name: 'students.csv', size: CSV.length, text: async () => CSV };
  Object.defineProperty(input, 'files', { value: [file], configurable: true });
  await act(async () => { input.dispatchEvent(new Event('change', { bubbles: true })); });
  return ready('[data-testid="bi-mapping"]');
};
const checked = async () => { await upload(); await click($('bi-check')); return ready('[data-testid="bi-checked"]'); };

describe('bulk invite page', () => {
  it('shows seats and guesses the columns from the header row', async () => {
    await render();
    expect((await ready('[data-testid="bi-seats"]')).textContent).toContain('Seats left to invite');
    expect($('bi-seats-left').textContent).toBe('10');
    await upload();
    expect($('bi-map-roll_no').value).toBe('0');
    expect($('bi-map-department').value).toBe('3');
    expect($('bi-map-batch').value).toBe('4');
    expect($('bi-map-phone').value).toBe('-1');
  });

  it('checks on the server: red problems, orange fixes, and the upload is named once', async () => {
    await render();
    await checked();
    const post = calls.find(([m, p]) => m === 'POST' && p.endsWith('/check'));
    expect(post[2].fileName).toBe('students.csv');
    expect(post[2].rows[1]).toEqual({ rollNo: '21A02', name: 'Ravi Kumar', email: '', department: 'Electrical', batch: '2026', phone: '' });
    const rows = $$('bi-row');
    expect(rows.map((r) => r.className)).toEqual(['bi-row-ok', 'bi-row-bad', 'bi-row-warn']);
    expect(rows[1].textContent).toContain('Email is missing.');
    expect(rows[2].textContent).toContain('Department “Electrical” read as EEE');
    await click($('bi-filter-bad'));
    expect($$('bi-row')).toHaveLength(1);
  });

  it('fixes a row inline and checks again without logging another upload', async () => {
    await render();
    await checked();
    await click($('bi-filter-bad'));
    await click($('bi-fix'));
    await type($('bi-fix-email'), 'ravi@example.com');
    await act(async () => { $('bi-fix-row').querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    const checks = calls.filter(([m, p]) => m === 'POST' && p.endsWith('/check'));
    expect(checks).toHaveLength(2);
    expect(checks[1][2].fileName).toBeUndefined();
    expect(checks[1][2].rows[1].email).toBe('ravi@example.com');
  });

  it('blocks sending past the remaining seats, and sends email only with skip, message and expiry', async () => {
    seatsLeft = 1;
    await render();
    await checked();
    await click($('bi-next'));
    expect($('bi-over').textContent).toContain('1 seats left');
    expect($('bi-send').disabled).toBe(true);
    seatsLeft = 10;
    await click($('bi-step-check'));
    await click($('bi-filter-all'));
    await click($('bi-filter-bad'));
    await click($('bi-fix'));
    await act(async () => { $('bi-fix-row').querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    await click($('bi-next'));
    expect($('bi-over')).toBeNull();
    expect($('bi-send').disabled).toBe(true); // a row still has a problem
    await click($('bi-skip'));
    await type($('bi-message'), 'Hello {name}, please join {group}.');
    await type($('bi-days'), '7');
    await click($('bi-send'));
    const send = calls.find(([m, p]) => m === 'POST' && p.endsWith('/send'));
    expect(send[2]).toMatchObject({ skipProblems: true, message: 'Hello {name}, please join {group}.', expiryDays: 7, reminder: true });
    expect(JSON.stringify(send[2])).not.toMatch(/whatsapp|sms|channel/i);
    expect(await ready('[data-testid="bi-track"]')).toBeTruthy();
  });

  it('tracks invites: counts, Resend, Fix email for a bounce, Resend to all not joined', async () => {
    await render();
    await click(await ready('[data-testid="bi-step-track"]'));
    await ready('[data-testid="bi-invite-row"]');
    expect($('bi-counts').textContent).toContain('Bounced');
    expect($$('bi-resend')).toHaveLength(1); // not for joined or bounced
    await click($('bi-resend'));
    expect(calls.some(([m, p]) => m === 'POST' && p === '/api/org/org1/bulk-invite/invites/i2/resend')).toBe(true);
    await click($('bi-fix-bounced'));
    await type($('bi-fix-email'), 'sita@example.com');
    await act(async () => { $('bi-fix-email').closest('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    expect(calls.find(([m, p]) => m === 'PATCH' && p.endsWith('/invites/i3'))[2]).toEqual({ email: 'sita@example.com' });
    await click($('bi-resend-all'));
    expect(calls.some(([m, p]) => m === 'POST' && p.endsWith('/resend-not-joined'))).toBe(true);
  });

  it('names row states and fixes in words', () => {
    expect(rowTone({ problems: [{}], fixes: [] })).toBe('bad');
    expect(rowTone({ problems: [], fixes: [{}] })).toBe('warn');
    expect(rowTone({ problems: [], fixes: [], notice: 'already_joined' })).toBe('skip');
    expect(fixText({ field: 'batch', from: '2022-2026', to: '2026' })).toBe('Batch “2022-2026” read as 2026');
    expect(fixText({ field: 'phone', from: '123', to: '' })).toMatch(/left out/);
  });
});
